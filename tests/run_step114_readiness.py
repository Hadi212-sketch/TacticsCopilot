"""Explicit, bounded local continuation. Nothing runs on import.

The plan, examples, labels and responses remain outside Git. Final labels are
never read here. Original Step-114 and all historical controllers stay sealed.
"""
from pathlib import Path
import argparse
import gc
import importlib.util
import json
import math
import random
import threading
import time

from prepare_balanced_multimodal import ROOT, read, write_new, seal, digest
from run_step114_diagnostics import authenticate_files
from tacticscopilot.ai import balanced_recovery as policy, multimodal_qualification as schema
from tacticscopilot.ai import readiness_experiment as audit


def check(area):
    if not area.is_absolute(): raise ValueError('ABSOLUTE_OWNED_ROOT_REQUIRED')
    plan = read(area/'plan.json')
    assert plan['plan_id'] == audit.fingerprint({k:v for k,v in plan.items() if k!='plan_id'})
    assert all(digest(ROOT/name)==h for name,h in plan['implementation'].items()), 'IMPLEMENTATION_CHANGED'
    assert all(digest(area/name)==h for name,h in plan['private_files'].items()), 'FROZEN_DATA_CHANGED'
    for sid,image in plan['images'].items():
        assert Path(image['file']).name==image['file']
        assert digest(area/'data/images'/image['file'])==image['sha256']
    foundation=read(ROOT/'corpus/balanced_multimodal_foundation_manifest.json')['models']['qwen']
    assets=foundation['weight_shards']|foundation['tokenizer_template_config_and_license_declaration']
    authenticate_files(Path(plan['foundation_path']),assets)
    old=read(ROOT/'corpus/balanced_multimodal_recovery_manifest.json')
    assert all(digest(Path(plan['original_adapter'])/name)==h for name,h in old['selected_adapter_files'].items())
    assert plan['original_parameter_sha256']==old['selected_adapter_parameter_sha256']
    rows=read(area/'data/requests.json');audit.validate_splits(rows)
    assert all(audit.request(c) for c in rows)
    return plan, rows, foundation, assets


def runtime_class(area, plan, rows, foundation, assets):
    spec=importlib.util.spec_from_file_location('readiness_owned_native',ROOT/'tests/run_balanced_multimodal.py')
    native=importlib.util.module_from_spec(spec);spec.loader.exec_module(native)
    native.AREA=area;native.b=policy
    native.image_paths=lambda p,c:[area/'data/images'/p['images'][c['scene_id']]['file']] if c.get('scene_id') else []

    class Runtime(native.Runtime):
        def __init__(self):
            self.plan=plan;self.alias='qwen';self.path=Path(plan['foundation_path']);self.cases=rows
            a=dict(repository=foundation['repository'],revision=foundation['revision'],files=assets)
            self.assets=a|{'assets_id':audit.fingerprint(a)}
            self.samples=[];self.stop=threading.Event();self.operation=None;self.operation_start=0
            self.model=None;self.processor=None;self.vision_calls=0;self.grammars={}

        def reserve(self,phase,case,kind):
            path=area/'ledger'/f'{phase}-{case["id"]}-{kind}.json'
            write_new(path,dict(plan_id=plan['plan_id'],phase=phase,case_id=case['id'],kind=kind,
                                request_sha256=audit.fingerprint(case),before_execution=True))

        def attach(self, directory, expected, trainable=False):
            from peft import PeftModel
            self.operation='load';self.operation_start=time.monotonic()
            self.model=PeftModel.from_pretrained(self.model,directory,is_trainable=trainable,local_files_only=True)
            assert native.adapter_hash(self.model)==expected,'ADAPTER_PARAMETERS_CHANGED'
            if not trainable:
                for p in self.model.parameters():p.requires_grad_(False)
            self.model.eval();self.operation=None

        def generate(self,case,phase):
            import torch
            self.reserve(phase,case,'generation')
            self.model.eval();self.operation='generation';self.operation_start=time.monotonic();before=self.vision_calls
            messages,batch,info=self.prepare(case);cap=plan['generation'][case['track']]
            assert info['input_tokens']+cap<=plan['maximum_processed_tokens']
            options={}
            if case['track']!='explain':
                if case['track'] not in self.grammars:self.grammars[case['track']]=schema.TokenGrammar(self.processor.tokenizer,case['track'])
                options['prefix_allowed_tokens_fn']=self.grammars[case['track']].callback(info['input_tokens'])
            batch={k:v.to('cuda',dtype=torch.bfloat16) if v.is_floating_point() else v.to('cuda') for k,v in batch.items()}
            torch.cuda.reset_peak_memory_stats()
            with torch.inference_mode():
                output=self.model.generate(**batch,max_new_tokens=cap,do_sample=False,num_beams=1,
                                           use_cache=True,logits_to_keep=1,**options)
            tokens=output[0,info['input_tokens']:].cpu().tolist()
            raw=self.processor.tokenizer.decode(tokens,skip_special_tokens=True)
            try:parsed=schema.parse(raw,case['track'])
            except (ValueError,TypeError):parsed=None
            calls=self.vision_calls-before
            assert bool(calls)==bool(case.get('scene_id')),'PIXELS_NOT_USED'
            record=dict(case_id=case['id'],track=case['track'],raw=raw,parsed=parsed,
                output_token_sha256=audit.fingerprint(tokens),hit_token_cap=len(tokens)>=cap,
                output_tokens=len(tokens),seconds=time.monotonic()-self.operation_start,
                request_sha256=audit.fingerprint(case),messages_sha256=audit.fingerprint(messages),
                vision_forward_calls=calls,processor=info,resources=self.resources(),
                peak_allocated_bytes=torch.cuda.max_memory_allocated(),peak_reserved_bytes=torch.cuda.max_memory_reserved(),
                status='UNTRUSTED_DRAFT_REVIEW_REQUIRED',plan_id=plan['plan_id'])
            seal(area/'records'/f'{phase}-{case["id"]}.json',record,'record_id')
            self.operation=None;del batch,output
            print(json.dumps(dict(phase=phase,case=case['id'],schema=parsed is not None,seconds=record['seconds'])),flush=True)
            return record

        def development(self,phase):
            refs=read(area/'data/dev-references.json');scored=[]
            for c in rows:
                if c['split']=='dev':scored.append(audit.assess(c,self.generate(c,phase),refs[c['id']]))
            summary=audit.summarize(scored)
            seal(area/'receipts'/f'{phase}.json',dict(summary=summary,rows=scored,plan_id=plan['plan_id']),'assessment_id')
            return summary

        def loss(self,case,reference):
            import torch
            _,prefix,_=self.prepare(case);_,batch,info=self.prepare(case,audit.target(reference,case['track']))
            npre=prefix['input_ids'].shape[1];n=batch['input_ids'].shape[1]-npre
            assert n>0 and torch.equal(prefix['input_ids'],batch['input_ids'][:,:npre]),'ASSISTANT_MASK'
            batch={k:v.to('cuda',dtype=torch.bfloat16) if v.is_floating_point() else v.to('cuda') for k,v in batch.items()}
            output=self.model(**batch,use_cache=False,logits_to_keep=n+1)
            logits=output.logits[:,:-1,:].float();truth=batch['input_ids'][:,npre:].to(logits.device)
            assert logits.shape[:2]==truth.shape
            return torch.nn.functional.cross_entropy(logits.reshape(-1,logits.shape[-1]),truth.reshape(-1)),info,n

        def train(self):
            import torch
            start=time.monotonic();baseline=read(area/'receipts/old-dev.json')['summary']
            refs=read(area/'data/train-references.json')
            params=[(n,p) for n,p in self.model.named_parameters() if p.requires_grad]
            assert params and all('lora_' in n for n,p in params),'LORA_ONLY'
            self.model.config.use_cache=False
            self.model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
            self.model.enable_input_require_grads()
            frozen_before=native.state_hash(self.model)
            optimizer=torch.optim.AdamW([p for n,p in params],lr=plan['training']['lr'],weight_decay=0)
            buckets={t:[c for c in rows if c['split']=='train' and c['track']==t] for t in audit.TRACKS}
            rng=random.Random(plan['training']['seed'])
            for values in buckets.values():rng.shuffle(values)
            train=[]
            while any(buckets.values()):
                for t in audit.TRACKS:
                    if buckets[t]:train.append(buckets[t].pop())
            assert len(train)==plan['training']['updates']
            checkpoints=[];steps=[]
            for i,c in enumerate(train,1):
                if time.monotonic()-start>plan['training']['wall_seconds']-360:
                    raise RuntimeError('TRAINING_WALL_LIMIT_NO_AUTOMATIC_RETRY')
                self.reserve('training',c,'optimizer')
                self.operation='optimizer';self.operation_start=time.monotonic();vision=self.vision_calls
                self.model.train();optimizer.zero_grad(set_to_none=True);torch.cuda.empty_cache();torch.cuda.reset_peak_memory_stats()
                before={n:p.detach().cpu().clone() for n,p in params}
                with torch.autocast('cuda',dtype=torch.bfloat16):loss,info,n=self.loss(c,refs[c['id']])
                assert torch.isfinite(loss),'NONFINITE_LOSS'
                loss.backward()
                assert all(p.grad is None or torch.isfinite(p.grad).all() for name,p in params),'NONFINITE_GRADIENT'
                assert all(p.grad is None for name,p in self.model.named_parameters() if 'lora_' not in name),'FROZEN_GRADIENT'
                assert any(p.grad is not None and p.grad.count_nonzero() for name,p in params if '.language_model.' in name)
                if c.get('scene_id'):
                    assert self.vision_calls>vision
                    assert any(p.grad is not None and p.grad.count_nonzero() for name,p in params if '.language_model.' not in name),'PROJECTOR_GRADIENT'
                norm=float(torch.nn.utils.clip_grad_norm_([p for name,p in params],1));assert math.isfinite(norm)
                optimizer.step()
                delta={name:float((p.detach().cpu()-before[name]).float().square().sum()) for name,p in params}
                assert sum(delta.values())>0
                step=dict(step=i,case_id=c['id'],track=c['track'],loss=float(loss.detach()),gradient_norm=norm,
                    assistant_tokens=n,assistant_only_mask=True,padding=0,token_accounting=info,
                    language_delta=sum(v for k,v in delta.items() if '.language_model.' in k),
                    projector_delta=sum(v for k,v in delta.items() if '.language_model.' not in k),
                    seconds=time.monotonic()-self.operation_start,resources=self.resources(),
                    peak_allocated_bytes=torch.cuda.max_memory_allocated(),peak_reserved_bytes=torch.cuda.max_memory_reserved())
                if c.get('scene_id'):assert step['projector_delta']>0
                seal(area/'training_steps'/f'{i:03d}.json',step,'step_id');steps.append(step)
                optimizer.zero_grad(set_to_none=True);del loss,before;self.operation=None
                print(json.dumps(dict(step=i,track=c['track'],loss=step['loss'],seconds=step['seconds'])),flush=True)
                if i in plan['training']['checkpoints']:
                    summary=self.development('dev-'+str(i));directory=area/'adapters'/f'step-{i:03d}'
                    self.model.save_pretrained(directory,safe_serialization=True)
                    item=dict(step=i,path=str(directory.relative_to(area)),summary=summary,
                              parameter_sha256=native.adapter_hash(self.model),files={p.name:digest(p) for p in directory.iterdir() if p.is_file()})
                    checkpoints.append(item)
                    seal(area/'receipts'/f'checkpoint-{i}.json',item,'checkpoint_id')
                gc.collect();torch.cuda.empty_cache()
            frozen_after=native.state_hash(self.model);assert frozen_before==frozen_after,'BASE_OR_VISION_CHANGED'
            selected=max(checkpoints,key=lambda x:(audit.quality(x['summary']),-x['step']))
            result=dict(plan_id=plan['plan_id'],updates=len(steps),seconds=time.monotonic()-start,
                frozen_before=frozen_before,frozen_after=frozen_after,frozen_weights_unchanged=True,
                selected=selected,development_improved=audit.quality(selected['summary'])>audit.quality(baseline),
                human_review='PENDING',production_authorized=False)
            seal(area/'training.json',result,'training_id')
            return result

    return Runtime,native


def main(area,phase):
    plan,rows,foundation,assets=check(area)
    assert phase in ('baseline','train','evaluate-old','evaluate-new','reload')
    start_file=area/(phase+'-started.json');assert not start_file.exists(),'PHASE_RESERVED_NO_RETRY'
    for name in ('stops','loads','ledger','records','training_steps','adapters','receipts'):(area/name).mkdir(exist_ok=True)
    import torch
    torch.set_num_threads(plan['cpu_threads'])
    Runtime,native=runtime_class(area,plan,rows,foundation,assets)
    runtime=Runtime();start=time.monotonic()
    write_new(start_file,dict(plan_id=plan['plan_id'],phase=phase,before_model_load=True))
    try:
        runtime.load()
        if phase in ('evaluate-new','reload'):
            selected=read(area/'training.json')['selected'];directory=area/selected['path']
            assert all(digest(directory/name)==h for name,h in selected['files'].items())
            expected=selected['parameter_sha256']
        else:directory=Path(plan['original_adapter']);expected=plan['original_parameter_sha256']
        runtime.attach(directory,expected,phase=='train')
        if phase=='baseline':runtime.development('old-dev')
        elif phase=='train':runtime.train()
        else:
            assert (area/'training.json').exists(),'SELECTION_MUST_PRECEDE_FINAL_EVALUATION'
            selected_rows=[c for c in rows if c['split']=='test']
            if phase=='reload':selected_rows=[c for c in selected_rows if c['id'] in plan['reload_ids']]
            for c in selected_rows:runtime.generate(c,phase)
        seal(area/(phase+'-closed.json'),dict(status='COMPLETED_ONCE',plan_id=plan['plan_id'],seconds=time.monotonic()-start,
             actual_parameter_sha256=native.adapter_hash(runtime.model),samples=runtime.samples),'closure_id')
    except BaseException as exc:
        seal(area/(phase+'-closed.json'),dict(status='STOPPED_NO_RETRY',error_type=type(exc).__name__,plan_id=plan['plan_id']),'closure_id')
        raise
    finally:runtime.stop.set()


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--phase',choices=('baseline','train','evaluate-old','evaluate-new','reload'),required=True)
    args=parser.parse_args();main(args.root,args.phase)
