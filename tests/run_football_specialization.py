"""One bounded Qwen multimodal run and matched private paired inference."""
from __future__ import annotations
from copy import deepcopy
import gc,importlib.util,json,math,threading,time
from pathlib import Path
from prepare_football_specialization import ROOT,AREA,B,read,write_new,seal,digest,fingerprint
from tacticscopilot.ai import football_specialization as f
from tacticscopilot.ai import multimodal_qualification as q

DATA=AREA/'dataset-v5'

def check():
    p=read(AREA/('plan_v3.json'if(AREA/'plan_v3.json').exists()else'plan_v2.json'if(AREA/'plan_v2.json').exists()else'plan.json'));assert p['plan_id']==fingerprint({k:v for k,v in p.items()if k!='plan_id'})
    assert all(digest(ROOT/n)==h for n,h in p['implementation'].items())
    assert digest(ROOT/'tests/run_balanced_multimodal.py')==p['historical_runtime_sha256']
    assert digest(ROOT/'src/tacticscopilot/ai/multimodal_qualification.py')==p['interface_dependency_sha256']
    cases=read(DATA/'cases.json');assert fingerprint(cases)==p['cases_sha256']
    gate=read(AREA/'foundation_gate.json');assert gate['status']=='VALID_AFTER_DOCUMENTED_CORRECTIONS'
    assert gate['gate_id']==p['gate_id']and gate['gate_id']==fingerprint({k:v for k,v in gate.items()if k!='gate_id'})
    extra=read(AREA/'near_duplicate_gate.json')
    assert extra['gate_id']==p['supplementary_gate_id']and extra['passed']
    assert extra['gate_id']==fingerprint({k:v for k,v in extra.items()if k!='gate_id'})
    return p,[c for c in cases if c['id']in p['eligible_ids']]

def reserve(plan,phase,cid,kind,request):
    folder=AREA/'ledger';folder.mkdir(exist_ok=True)
    old=[read(p)for p in sorted(folder.glob('*.json'))]
    assert [r['number']for r in old]==list(range(1,len(old)+1))
    assert not any(r['phase']==phase and r['case_id']==cid for r in old),'NO_RETRY'
    if kind=='optimizer':assert sum(r['kind']=='optimizer'for r in old)<88
    else:assert sum(r['kind']!='optimizer'for r in old)<160
    row={'number':len(old)+1,'phase':phase,'case_id':cid,'kind':kind,'plan_id':plan['plan_id'],
         'request_sha256':fingerprint(request),'reserved_before_execution':True}
    write_new(folder/f"{row['number']:04d}.json",row);return row

spec=importlib.util.spec_from_file_location('football_specialization_owned_native',ROOT/'tests/run_balanced_multimodal.py')
native=importlib.util.module_from_spec(spec);spec.loader.exec_module(native)
native.AREA=AREA;native.b=f;native.check=check
def paths(plan,case):
    sid=case.get('scene_id')
    if sid is None:return []
    assert sid in plan['images']
    p=DATA/'images'/(sid+'.png');assert digest(p)==plan['images'][sid]['sha256']
    return [p]
native.image_paths=paths

class Runtime(native.Runtime):
    def __init__(self,arm):
        self.plan,self.cases=check();self.alias='qwen';self.arm=arm
        self.assets=read(B/'qwen-assets.json');self.path=B/'models/qwen'
        self.samples=[];self.stop=threading.Event();self.operation=None;self.operation_start=0
        self.model=None;self.processor=None;self.vision_calls=0;self.grammars={}
        for name,item in self.assets['files'].items():
            assert (self.path/name).stat().st_size==item['bytes']
            if not name.endswith('.safetensors'):assert digest(self.path/name)==item['sha256']

    def registered(self,c):
        allcases=self.cases+self.plan['controls']
        assert any(fingerprint(c)==fingerprint(x)for x in allcases),'UNREGISTERED_INPUT'

    def generate(self,c,phase):
        import torch
        self.registered(c);request={'case_sha256':fingerprint(c),'arm':self.arm,'model_assets':self.assets['assets_id']}
        e=reserve(self.plan,phase,c['id'],'generation',request)
        row={**e,'arm':self.arm,'track':c['track'],'request':request,'raw':None,'parsed':None,'error':None}
        start=time.monotonic();i=len(self.samples);v=self.vision_calls;torch.cuda.reset_peak_memory_stats()
        self.operation='generation';self.operation_start=start
        try:
            messages,batch,info=self.prepare(c);limit=self.plan['generation'][c['track']]
            assert info['input_tokens']+limit<=self.plan['maximum_processed_tokens']
            options={}
            if c['track']!='explain':
                if c['track']not in self.grammars:self.grammars[c['track']]=q.TokenGrammar(self.processor.tokenizer,c['track'])
                options['prefix_allowed_tokens_fn']=self.grammars[c['track']].callback(info['input_tokens'])
            batch={k:v.to('cuda',dtype=torch.bfloat16)if v.is_floating_point()else v.to('cuda')for k,v in batch.items()}
            with torch.inference_mode():out=self.model.generate(**batch,max_new_tokens=limit,do_sample=False,num_beams=1,use_cache=True,logits_to_keep=1,**options)
            tokens=out[0,info['input_tokens']:].cpu().tolist();raw=self.processor.tokenizer.decode(tokens,skip_special_tokens=True)
            parsed=None
            try:parsed=q.parse(raw,c['track'])
            except (ValueError,TypeError):pass
            row.update(messages=messages,raw=raw,parsed=parsed,token_accounting=info,output_tokens=len(tokens),
                       output_token_sha256=fingerprint(tokens),vision_forward_calls=self.vision_calls-v)
            if c.get('scene_id'):assert row['vision_forward_calls']>0
            del out,batch
        except Exception as exc:row['error']={'type':type(exc).__name__,'message':str(exc)[:600]}
        row.update(seconds=time.monotonic()-start,peak_allocated=torch.cuda.max_memory_allocated(),peak_reserved=torch.cuda.max_memory_reserved(),
                   resources=self.resources(),samples=self.samples[i:]);self.operation=None
        seal(AREA/'records'/f"{e['number']:04d}.json",row,'record_id')
        print(json.dumps({'number':e['number'],'phase':phase,'case':c['id'],'executed':row['error']is None}),flush=True)
        if row['error']:raise RuntimeError('STOP_NO_INFERENCE_RETRY')
        return row

    def attach(self):
        from peft import PeftModel
        selection=read(AREA/'training.json');path=AREA/selection['selected_path']
        assert all(digest(path/n)==h for n,h in selection['selected_files'].items())
        self.model=PeftModel.from_pretrained(self.model,path,is_trainable=False,local_files_only=True).eval()
        assert native.adapter_hash(self.model)==selection['selected_parameter_sha256']

    def evaluate(self):
        if self.arm=='adapter':self.attach()
        for c in self.cases:
            if c['split']=='evaluation':self.generate(c,self.arm+'-evaluation')
        for c in self.plan['controls']:self.generate(c,self.arm+'-controls')
        for cid in self.plan['development_ids']:
            self.generate(next(c for c in self.cases if c['id']==cid),self.arm+'-development')
        if self.arm=='adapter':
            for cid in self.plan['reload_ids']:
                self.generate(next(c for c in self.cases if c['id']==cid),'after-reload')

    def batch_loss(self,c):
        import torch
        _,prefix,a=self.prepare(c);_,batch,info=self.prepare(c,f.target(c))
        npre=prefix['input_ids'].shape[1];n=batch['input_ids'].shape[1]-npre
        assert n>0 and torch.equal(prefix['input_ids'],batch['input_ids'][:,:npre])
        batch={k:v.to('cuda',dtype=torch.bfloat16)if v.is_floating_point()else v.to('cuda')for k,v in batch.items()}
        output=self.model(**batch,use_cache=False,logits_to_keep=n+1)
        logits=output.logits[:,:-1,:].float();truth=batch['input_ids'][:,npre:].to(logits.device)
        assert logits.shape[:2]==truth.shape
        loss=torch.nn.functional.cross_entropy(logits.reshape(-1,logits.shape[-1]),truth.reshape(-1))
        return loss,info,n

    def validation(self,step):
        import torch
        rows=[];self.model.eval()
        for cid in self.plan['validation_ids']:
            c=next(x for x in self.cases if x['id']==cid)
            e=reserve(self.plan,f'validation-{step}',cid,'validation',{'case_sha256':fingerprint(c),'step':step})
            self.operation='validation';self.operation_start=time.monotonic()
            with torch.no_grad(),torch.autocast('cuda',dtype=torch.bfloat16):loss,info,n=self.batch_loss(c)
            assert torch.isfinite(loss);rows.append({**e,'loss':float(loss),'assistant_tokens':n,'token_accounting':info})
            del loss;self.operation=None
        result={'step':step,'mean_loss':sum(r['loss']for r in rows)/len(rows),'rows':rows}
        seal(AREA/'validation'/f'{step:03d}.json',result,'validation_id')
        return result

    def train(self):
        import torch
        from peft import LoraConfig,get_peft_model
        initial=[read(p)for p in(AREA/'records').glob('*.json')]
        expected={'base-evaluation':{c['id']for c in self.cases if c['split']=='evaluation'},
                  'base-controls':{c['id']for c in self.plan['controls']},'base-development':set(self.plan['development_ids'])}
        for phase,ids in expected.items():
            assert {r['case_id']for r in initial if r['phase']==phase and not r['error']}==ids,'INCOMPLETE_BASELINE_NO_TRAINING'
        write_new(AREA/'training_start.json',{'one_primary_run':True,'plan_id':self.plan['plan_id']})
        for p in self.model.parameters():p.requires_grad_(False)
        language=[n for n,m in self.model.named_modules()if'.language_model.'in n and'.layers.'in n and n.endswith(('.self_attn.q_proj','.self_attn.v_proj'))]
        projectors=[n for n,m in self.model.named_modules()if isinstance(m,torch.nn.Linear)and('.visual.merger.'in n or'.visual.deepstack_merger_list.'in n)]
        assert language and projectors
        self.model=get_peft_model(self.model,LoraConfig(r=8,lora_alpha=16,lora_dropout=0,bias='none',target_modules=language+projectors,task_type='CAUSAL_LM'))
        self.model.config.use_cache=False;self.model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False});self.model.enable_input_require_grads()
        params=[(n,p)for n,p in self.model.named_parameters()if p.requires_grad];assert all('lora_'in n for n,p in params)
        base_before=native.state_hash(self.model);vision_before=native.state_hash(self.model,lambda n:'.visual.'in n)
        optimizer=torch.optim.AdamW([p for n,p in params],lr=5e-5)
        validations=[self.validation(0)];steps=[];saved=[];started=time.monotonic();stop_reason='ONE_PASS_COMPLETED'
        best=None;stale=0;bad=0
        train=[c for c in self.cases if c['split']=='train'and c['id']in self.plan['training_eligible_ids']]
        assert all(not f.source_support_problems(c)for c in train),'UNSUPPORTED_SUPERVISION_NO_TRAINING'
        import random
        random.Random(221).shuffle(train)
        for i,c in enumerate(train,1):
            if time.monotonic()-started>2700:stop_reason='WALL_TIME_LIMIT';break
            e=reserve(self.plan,'training',c['id'],'optimizer',{'case_sha256':fingerprint(c),'target_sha256':fingerprint(f.target(c))})
            self.operation='optimizer';self.operation_start=time.monotonic();start=time.monotonic();v=self.vision_calls
            torch.cuda.empty_cache();torch.cuda.reset_peak_memory_stats();self.model.train();optimizer.zero_grad(set_to_none=True)
            before={n:p.detach().cpu().clone()for n,p in params}
            with torch.autocast('cuda',dtype=torch.bfloat16):loss,info,n=self.batch_loss(c)
            assert torch.isfinite(loss);loss.backward()
            assert all(p.grad is None or torch.isfinite(p.grad).all()for name,p in params)
            assert all(p.grad is None for name,p in self.model.named_parameters()if'lora_'not in name)
            assert any(p.grad is not None and p.grad.count_nonzero()for name,p in params if'.language_model.'in name)
            if c.get('scene_id'):assert self.vision_calls>v and any(p.grad is not None and p.grad.count_nonzero()for name,p in params if'.language_model.'not in name)
            norm=float(torch.nn.utils.clip_grad_norm_([p for name,p in params],1.0));assert math.isfinite(norm)
            optimizer.step()
            deltas={name:float((p.detach().cpu()-before[name]).float().square().sum())for name,p in params}
            assert sum(deltas.values())>0
            row={**e,'step':i,'loss':float(loss.detach()),'gradient_norm':norm,'assistant_tokens':n,
                 'token_accounting':info,'assistant_only_mask_verified':True,'padding_tokens':0,
                 'language_delta_squared':sum(v for k,v in deltas.items()if'.language_model.'in k),
                 'projector_delta_squared':sum(v for k,v in deltas.items()if'.language_model.'not in k),
                 'vision_forward_calls':self.vision_calls-v,'seconds':time.monotonic()-start,
                 'peak_allocated':torch.cuda.max_memory_allocated(),'peak_reserved':torch.cuda.max_memory_reserved(),'resources':self.resources()}
            optimizer.zero_grad(set_to_none=True);del loss,before;self.operation=None;steps.append(row)
            seal(AREA/'training_steps'/f'{i:03d}.json',row,'step_id')
            print(json.dumps({'step':i,'loss':row['loss'],'image_used':bool(c.get('scene_id'))}),flush=True)
            if i%22==0 or i==len(train):
                val=self.validation(i);validations.append(val)
                path=AREA/'adapters'/f'step-{i:03d}';self.model.eval();self.model.save_pretrained(path,safe_serialization=True)
                item={'step':i,'path':str(path.relative_to(AREA)),'loss':val['mean_loss'],
                      'files':{p.name:digest(p)for p in path.iterdir()if p.is_file()},'parameter_sha256':native.adapter_hash(self.model)};saved.append(item)
                if best is None or item['loss']<best['loss']-.005:best=item;stale=0
                else:stale+=1
                bad=bad+1 if item['loss']>validations[0]['mean_loss']*1.25 else 0
                if bad>=2:stop_reason='DEVELOPMENT_LOSS_DEGRADATION';break
                if stale>=2:stop_reason='DEVELOPMENT_LOSS_PLATEAU';break
            gc.collect();torch.cuda.empty_cache()
        assert best is not None,'NO_COMPLETED_VALIDATED_CHECKPOINT'
        base_after=native.state_hash(self.model);vision_after=native.state_hash(self.model,lambda n:'.visual.'in n)
        assert base_before==base_after and vision_before==vision_after
        result={'plan_id':self.plan['plan_id'],'optimizer_updates':len(steps),'seconds':time.monotonic()-started,'stop_reason':stop_reason,
             'selected_path':best['path'],'selected_files':best['files'],'selected_parameter_sha256':best['parameter_sha256'],
             'selected_step':best['step'],'selection':'MINIMUM_DEVELOPMENT_LOSS_NO_FINAL_SCORES_USED',
             'checkpoints':saved,'validation':validations,'language_targets':language,'projector_targets':projectors,
             'trainable_parameters':sum(p.numel()for name,p in params),'base_before':base_before,'base_after':base_after,
             'vision_before':vision_before,'vision_after':vision_after,'frozen_base_unchanged':True,'frozen_vision_unchanged':True,
             'experimental_authority':f.LABEL_AUTHORITY,'production_authorized':False,'human_review':'PENDING'}
        seal(AREA/'training.json',result,'training_id')
        # Reload selected state inside this process, then test a genuinely fresh
        # process with the same two development inputs. No extra optimization.
        from safetensors.torch import load_file
        from peft import set_peft_model_state_dict
        state=load_file(str(AREA/best['path']/'adapter_model.safetensors'))
        set_peft_model_state_dict(self.model,state,adapter_name='default')
        assert native.adapter_hash(self.model)==best['parameter_sha256']
        self.model.eval();self.model.config.use_cache=True
        for p in self.model.parameters():p.requires_grad_(False)
        for cid in self.plan['reload_ids']:self.generate(next(c for c in self.cases if c['id']==cid),'before-reload')

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['base','train','adapter']);args=p.parse_args()
    rt=Runtime(args.phase);started=time.monotonic()
    try:
        rt.load()
        if args.phase=='train':rt.train()
        else:rt.evaluate()
    finally:
        rt.stop.set();seal(AREA/'telemetry'/f'{args.phase}-{time.time_ns()}.json',{'phase':args.phase,'seconds':time.monotonic()-started,'samples':rt.samples},'telemetry_id')
