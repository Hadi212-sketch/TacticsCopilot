"""Owned, bounded Step 2.20C native-HF execution. All records stay private."""
from __future__ import annotations

from copy import deepcopy
import gc
import importlib.util
import json
import math
from pathlib import Path
import threading
import time

from prepare_multimodal_qualification import AREA,PREVIOUS,ROOT,MODELS,read,write_new,seal,digest,fingerprint,pin
from tacticscopilot.ai import multimodal_qualification as q


def check():
    name='final_plan.json' if (AREA/'final_plan.json').exists() else 'development_v3_plan.json' if (AREA/'development_v3_plan.json').exists() else 'development_v2_plan.json' if (AREA/'development_v2_plan.json').exists() else 'development_plan.json'
    path=AREA/name
    plan=read(path);pin(plan,'plan_id')
    assert all(digest(ROOT/p)==h for p,h in plan['implementation'].items()),'FROZEN_CODE_CHANGED'
    assert digest(ROOT/'tests/run_balanced_multimodal.py')==plan['historical_runtime_sha256']
    cases=read(AREA/plan['dataset_file']);assert fingerprint(cases)==plan['cases_sha256'],'FROZEN_GOLD_CHANGED'
    assert all(fingerprint(c)==plan['case_pins'][c['id']] for c in cases)
    assert digest(AREA/'probe_control.json')==plan['probe_control_sha256']
    return plan,cases


# Reuse the validated loader, GPU monitor, offline network denial, token
# accounting and append-only reservation functions in an isolated namespace.
# Its output root is injected here; the historical module/file is not modified.
spec=importlib.util.spec_from_file_location('qualification_owned_native_runtime',ROOT/'tests/run_balanced_multimodal.py')
native=importlib.util.module_from_spec(spec);spec.loader.exec_module(native)
native.AREA=AREA;native.check=check;native.b=q


class Runtime(native.Runtime):
    def __init__(self,alias):
        self.plan,self.cases=check();self.alias=alias
        self.assets=read(PREVIOUS/(alias+'-assets.json'));pin(self.assets,'assets_id')
        self.path=PREVIOUS/'models'/alias
        for n,item in self.assets['files'].items():
            assert (self.path/n).stat().st_size==item['bytes']
            if not n.endswith('.safetensors'):assert digest(self.path/n)==item['sha256']
        self.samples=[];self.stop=threading.Event();self.operation=None;self.operation_start=0
        self.model=None;self.processor=None;self.vision_calls=0;self.grammars={};self.consecutive_errors=0

    def generate(self,case,phase,limit=None):
        import torch
        self.validate_case(case)
        requested={'case_sha256':fingerprint(case),'phase':phase,'alias':self.alias,
                   'image_registry':self.plan['images'].get(case.get('scene_id')),
                   'generation':self.plan['generation'],'limit_override':limit}
        entry=native.reserve(self.plan,self.alias,phase,case['id'],fingerprint(requested))
        start=time.monotonic();sample_start=len(self.samples);vision_before=self.vision_calls
        record={**entry,'request':requested,'case_id':case['id'],'parent_case_id':case.get('parent_case_id'),
                'track':case['track'],'raw':None,'parsed':None,'error':None}
        self.operation='generation';self.operation_start=start;torch.cuda.reset_peak_memory_stats()
        try:
            torch.cuda.empty_cache();messages,batch,info=self.prepare(case)
            maximum=limit or self.plan['generation'][case['track']+'_max_new_tokens']
            assert info['input_tokens']+maximum<=self.plan['maximum_processed_tokens'],'NO_INPUT_OR_TARGET_TRUNCATION'
            options={}
            if case['track']!='explain':
                if case['track'] not in self.grammars:self.grammars[case['track']]=q.TokenGrammar(self.processor.tokenizer,case['track'])
                options['prefix_allowed_tokens_fn']=self.grammars[case['track']].callback(info['input_tokens'])
            batch={k:v.to('cuda',dtype=torch.bfloat16) if v.is_floating_point() else v.to('cuda') for k,v in batch.items()}
            generation_start=time.monotonic()
            with torch.inference_mode():
                output=self.model.generate(**batch,max_new_tokens=maximum,do_sample=False,num_beams=1,
                                           use_cache=True,logits_to_keep=1,**options)
            torch.cuda.synchronize();tokens=output[0,info['input_tokens']:].cpu().tolist()
            raw=self.processor.tokenizer.decode(tokens,skip_special_tokens=True);parsed=None
            try:parsed=q.parse(raw,case['track'])
            except (ValueError,TypeError,KeyError):pass
            record.update(messages=messages,raw=raw,parsed=parsed,token_accounting=info,
                          output_tokens=len(tokens),output_token_sha256=fingerprint(tokens),
                          generation_seconds=time.monotonic()-generation_start,
                          schema_constrained=case['track']!='explain',strict_json_valid=parsed is not None and case['track']!='explain')
            record['vision_forward_calls']=self.vision_calls-vision_before
            if case.get('scene_id'):assert record['vision_forward_calls']>0,'NO_PIXEL_EXECUTION'
            del output,batch
        except Exception as exc:record['error']={'type':type(exc).__name__,'message':str(exc)[:500]}
        record.update(seconds=time.monotonic()-start,peak_allocated=torch.cuda.max_memory_allocated(),
                      peak_reserved=torch.cuda.max_memory_reserved(),resource_after=self.resources(),samples=self.samples[sample_start:])
        self.operation=None
        record=seal(AREA/'records'/f"{entry['number']:04d}.json",record,'record_id')
        print(json.dumps({'attempt':entry['number'],'alias':self.alias,'phase':phase,'id':case['id'],'executed':record['error'] is None}),flush=True)
        self.consecutive_errors=self.consecutive_errors+1 if record['error'] else 0
        if self.consecutive_errors>=2 or record['error'] and 'OutOfMemory' in record['error']['type']:
            raise RuntimeError('CANDIDATE_EXECUTION_STOP_NO_RETRY')
        return record

    def validate_case(self,case):
        cid=case.get('parent_case_id',case['id'])
        known=self.cases+self.plan.get('controls',[])
        base=next((c for c in known if c['id']==cid),None)
        if cid=='FULL-CONTROL':base=read(AREA/'probe_control.json')['case']
        assert base is not None,'UNREGISTERED_CASE'
        observation_stage=case['track']=='visual' and base['track']=='combined'
        assert case['question']==(q.VISION_QUESTION if observation_stage else base['question']),'QUESTION_CHANGED'
        assert case.get('packet')==(None if observation_stage else base.get('packet')),'SOURCE_CHANGED'
        assert case.get('scene_id') in (None,base.get('scene_id')),'UNREGISTERED_IMAGE_SUBSTITUTION'
        if base.get('binding') and not observation_stage:assert fingerprint(case['packet'])==base['binding']['packet_sha256']

    def run_cases(self,cases,protocol,phase):
        for c in cases:
            if c['track']!='combined':self.generate(c,phase+'-common');continue
            if protocol=='joint':self.generate(c,phase+'-joint');continue
            visual=stage(c,'visual')
            observed=self.generate(visual,phase+'-staged-vision')
            interpreted=stage(c,'text',observed['parsed'])
            interpreted['observation_record_id']=observed['record_id']
            self.generate(interpreted,phase+'-staged-decision')

    def development(self):
        self.run_cases([c for c in self.cases if c['track']!='combined'],'joint','development')
        for mode in ('joint','staged'):self.run_cases([c for c in self.cases if c['track']=='combined'],mode,'development')

    def refinement(self):
        assert self.plan.get('single_decoder_correction') is True
        self.run_cases(self.cases,'joint','refinement')

    def definition_calibration(self):
        assert self.plan.get('single_definition_refinement') is True
        ids=self.plan['definition_case_ids']
        self.run_cases([c for c in self.cases if c['id'] in ids],'joint','definition')

    def final(self):
        assert self.plan['partition']=='final'
        self.run_cases(self.cases,self.plan['protocol'],'final')
        for c in self.plan['controls']:self.generate(c,'pixel-controls')
        records=load_records(self.alias)
        for cid in self.plan['prose_case_ids']:
            c=next(c for c in self.cases if c['id']==cid);d,v=prediction(c,records,self.plan['protocol'],'final')
            example=deepcopy(c);example.update(track='explain',parent_case_id=c['id'],id=c['id']+'-prose',
                                              observation_draft=v,decision_draft=d)
            self.generate(example,'explanations')
        control=deepcopy(read(AREA/'probe_control.json')['case'])
        self.generate(control,'full-workload')
        seal(AREA/(self.alias+'-screening.json'),{'alias':self.alias,'status':'EXECUTED','plan_id':self.plan['plan_id']},'screening_id')


def stage(case,track,observation=None):
    c=deepcopy(case);c.update(track=track,parent_case_id=case['id'],id=case['id']+('-observe' if track=='visual' else '-decide'))
    if track=='visual':c['packet']=None;c['binding']=None;c['question']=q.VISION_QUESTION
    else:c['scene_id']=None;c['observation_draft']=observation
    return c


def load_records(alias=None):
    return [r for r in (read(p) for p in sorted((AREA/'records').glob('*.json'))) if alias is None or r['alias']==alias]


def prediction(case,records,protocol,phase):
    def one(cid,p):return next((r for r in records if r['case_id']==cid and r['phase']==p),None)
    if case['track']!='combined':
        r=one(case['id'],phase+'-common');p=r['parsed'] if r else None
        return (p,None) if case['track']=='text' else (None,p)
    if protocol=='joint':
        r=one(case['id'],phase+'-joint');p=r['parsed'] if r else None
        return (p['decision'],p['observation']) if p else (None,None)
    a=one(case['id']+'-observe',phase+'-staged-vision');b=one(case['id']+'-decide',phase+'-staged-decision')
    if b and a:
        assert b['request']['case_sha256']==fingerprint({**stage(case,'text',a['parsed']),'observation_record_id':a['record_id']})
    return (b['parsed'] if b else None,a['parsed'] if a else None)


def train_probe(rt):
    import torch
    from peft import LoraConfig,get_peft_model
    assert read(AREA/(rt.alias+'-screening.json'))['status']=='EXECUTED'
    control=read(AREA/'probe_control.json');full=control['case'];target=control['assistant_target']
    model=rt.model
    for p in model.parameters():p.requires_grad_(False)
    language=[n for n,m in model.named_modules() if '.language_model.' in n and '.layers.' in n and n.endswith(('.self_attn.q_proj','.self_attn.v_proj'))]
    projectors=[n for n,m in model.named_modules() if isinstance(m,torch.nn.Linear) and ('multi_modal_projector' in n or '.visual.merger.' in n or '.visual.deepstack_merger_list.' in n)]
    assert language and projectors
    cfg=LoraConfig(r=8,lora_alpha=16,lora_dropout=0,bias='none',target_modules=language+projectors,task_type='CAUSAL_LM')
    model=get_peft_model(model,cfg);rt.model=model;model.config.use_cache=False
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False});model.enable_input_require_grads()
    before_base=native.state_hash(model);before_vision=native.state_hash(model,lambda n:'.vision_tower.' in n or '.visual.' in n)
    result={'alias':rt.alias,'steps':[],'base_before_sha256':before_base,'vision_before_sha256':before_vision,
            'language_targets':language,'projector_targets':projectors,'full_football_training':False,'vision_encoder_trainable':False}
    started=time.monotonic()
    for index in range(1,4):
        if time.monotonic()-started>rt.plan['probe']['maximum_seconds']:break
        case=deepcopy(full)
        if index==1:case['scene_id']=None
        entry=native.reserve(rt.plan,rt.alias,'probe',f'UPDATE-{index}',fingerprint({'case':case,'target':target,'index':index}),'optimizer')
        row={**entry,'stage':rt.plan['probe']['stages'][index-1],'status':'FAIL'}
        rt.operation='optimizer';rt.operation_start=time.monotonic();start=time.monotonic();torch.cuda.reset_peak_memory_stats()
        try:
            for name,p in model.named_parameters():
                language_adapter='.language_model.' in name and 'lora_' in name
                projector_adapter='lora_' in name and not language_adapter
                p.requires_grad_(language_adapter or index==3 and projector_adapter)
            named=[(n,p) for n,p in model.named_parameters() if p.requires_grad];assert all('lora_' in n for n,p in named)
            _,prefix,pre_info=rt.prepare(case);_,batch,info=rt.prepare(case,target)
            npre=prefix['input_ids'].shape[1];ids=batch['input_ids'];assert torch.equal(ids[:,:npre],prefix['input_ids'])
            n=ids.shape[1]-npre;assert 96<=n<=160,'REALISTIC_ASSISTANT_TARGET_OUTSIDE_FROZEN_RANGE'
            if index>=2:assert info['actual_pixel_tensor_present'] and info['visual_placeholder_tokens']>0
            labels=ids.clone();labels[:,:npre]=-100;assert (labels[:,:npre]==-100).all()
            row.update(token_accounting=info,assistant_tokens=n,assistant_only_mask_verified=True,padding_tokens=0,complete_input_preserved=True)
            batch={k:v.to('cuda',dtype=torch.bfloat16) if v.is_floating_point() else v.to('cuda') for k,v in batch.items()}
            before={name:p.detach().cpu().clone() for name,p in named};row['adapter_before_sha256']=native.adapter_hash(model)
            optimizer=torch.optim.AdamW([p for name,p in named],lr=5e-5);model.train();calls=rt.vision_calls
            with torch.autocast('cuda',dtype=torch.bfloat16):
                output=model(**batch,use_cache=False,logits_to_keep=n+1)
                logits=output.logits[:,:-1,:].float();truth=batch['input_ids'][:,npre:].to(logits.device)
                assert logits.shape[:2]==truth.shape
                loss=torch.nn.functional.cross_entropy(logits.reshape(-1,logits.shape[-1]),truth.reshape(-1))
            assert torch.isfinite(loss);loss.backward()
            assert all(p.grad is None or torch.isfinite(p.grad).all() for name,p in named)
            nonzero=[name for name,p in named if p.grad is not None and bool(p.grad.count_nonzero())]
            assert any('.language_model.' in name for name in nonzero)
            if index==3:assert any('.language_model.' not in name for name in nonzero)
            assert all(p.grad is None for name,p in model.named_parameters() if 'lora_' not in name)
            norm=float(torch.nn.utils.clip_grad_norm_([p for name,p in named],1.0));assert math.isfinite(norm)
            optimizer.step()
            deltas={name:float((p.detach().cpu()-before[name]).float().square().sum()) for name,p in named}
            language_delta=sum(v for name,v in deltas.items() if '.language_model.' in name)
            projector_delta=sum(v for name,v in deltas.items() if '.language_model.' not in name)
            assert language_delta>0
            if index==3:assert projector_delta>0
            row.update(status='PASS',loss=float(loss.detach()),gradient_norm=norm,
                       language_delta_squared=language_delta,projector_delta_squared=projector_delta,
                       nonzero_gradient_parameters=nonzero,adapter_after_sha256=native.adapter_hash(model),
                       vision_forward_calls=rt.vision_calls-calls)
            if index>=2:assert row['vision_forward_calls']>0
            optimizer.zero_grad(set_to_none=True)
            del output,logits,loss,truth,batch,prefix,labels,optimizer,before
            model.eval();gc.collect();torch.cuda.empty_cache()
            if index>=2:
                path=AREA/'probes'/rt.alias/f'adapter-step{index}';model.save_pretrained(path,safe_serialization=True)
                row.update(saved_adapter_path=str(path.relative_to(AREA)),saved_adapter_files={p.name:digest(p) for p in path.iterdir() if p.is_file()})
        except Exception as exc:row['error']={'type':type(exc).__name__,'message':str(exc)[:600]}
        row.update(seconds=time.monotonic()-start,peak_allocated=torch.cuda.max_memory_allocated(),peak_reserved=torch.cuda.max_memory_reserved(),resources=rt.resources())
        rt.operation=None;result['steps'].append(row);seal(AREA/'probes'/rt.alias/f'step{index}.json',row,'step_id')
        print(json.dumps({'probe':rt.alias,'stage':index,'status':row['status']}),flush=True)
        if row['status']!='PASS':break
    gc.collect();torch.cuda.empty_cache()
    result.update(base_after_sha256=native.state_hash(model),vision_after_sha256=native.state_hash(model,lambda n:'.vision_tower.' in n or '.visual.' in n),seconds=time.monotonic()-started)
    result['frozen_base_unchanged']=result['base_after_sha256']==before_base
    result['frozen_vision_unchanged']=result['vision_after_sha256']==before_vision
    result['status']='PASS_PENDING_RELOAD' if len(result['steps'])==3 and all(s['status']=='PASS' for s in result['steps']) and result['frozen_base_unchanged'] and result['frozen_vision_unchanged'] else 'FAIL'
    if result['status']=='PASS_PENDING_RELOAD':
        last=result['steps'][-1];result['reload_adapter_path']=last['saved_adapter_path']
        model.eval();model.config.use_cache=True
        for p in model.parameters():p.requires_grad_(False)
        r=rt.generate(full,'before-reload',limit=160)
        result.update(before_reload_record_id=r['record_id'],before_reload_token_sha256=r.get('output_token_sha256'))
    seal(AREA/(rt.alias+'-probe.json'),result,'probe_id')


def reload_probe(rt):
    from peft import PeftModel
    p=read(AREA/(rt.alias+'-probe.json'));assert p['status']=='PASS_PENDING_RELOAD'
    path=AREA/p['reload_adapter_path'];rt.model=PeftModel.from_pretrained(rt.model,path,is_trainable=False,local_files_only=True).eval()
    r=rt.generate(read(AREA/'probe_control.json')['case'],'after-reload',limit=160)
    seal(AREA/(rt.alias+'-reload.json'),{'alias':rt.alias,'probe_id':p['probe_id'],'record_id':r['record_id'],
         'output_reproduced':r['error'] is None and r.get('output_token_sha256')==p['before_reload_token_sha256'],
         'adapter_sha256':native.adapter_hash(rt.model),'adapter_files':{p.name:digest(p) for p in path.iterdir() if p.is_file()},
         'fresh_base_load':True,'new_optimizer_updates':0},'reload_id')


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('alias',choices=list(MODELS));parser.add_argument('phase',choices=['development','refinement','definition','final','probe','reload'])
    args=parser.parse_args();rt=Runtime(args.alias);started=time.monotonic()
    try:
        rt.load()
        {'development':rt.development,'refinement':rt.refinement,'definition':rt.definition_calibration,'final':rt.final,'probe':lambda:train_probe(rt),'reload':lambda:reload_probe(rt)}[args.phase]()
    finally:
        rt.stop.set()
        seal(AREA/'telemetry'/f'{args.alias}-{args.phase}-{time.time_ns()}.json',{'alias':args.alias,'phase':args.phase,
             'seconds':time.monotonic()-started,'samples':rt.samples,'sampling_seconds':1},'telemetry_id')
