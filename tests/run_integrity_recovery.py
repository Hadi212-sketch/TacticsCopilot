"""Single gated Step 2.24 campaign; private append-only reservations, no retry.

Only the pinned local assets are opened. Original scripts and weights are
reused read-only; process-local module wiring does not change their files.
"""
from pathlib import Path
import argparse,gc,json,math,random,time,threading,os
from prepare_integrity_recovery import ROOT,AREA,DATA,existing_geometry_library
from prepare_balanced_multimodal import read,write_new,seal,digest,fingerprint
from tacticscopilot.ai import integrity_workflow as w,integrity_claims as claims,integrity_proofs as proofs
import run_football_specialization as legacy
from evaluate_integrity_recovery import assess,summarize,development_eligible,fraction


def check():
    assert not(AREA/'plan-closed.json').exists(),'EXECUTION_SEALED_AFTER_RESOURCE_STOP_NO_RETRY'
    plan=read(AREA/('plan-v3.json'if(AREA/'plan-v3.json').exists()else'plan-v2.json'if(AREA/'plan-v2.json').exists()else'plan.json'));assert plan['plan_id']==fingerprint({k:v for k,v in plan.items()if k!='plan_id'})
    for name,h in plan['implementation'].items():assert digest(ROOT/name)==h,'IMPLEMENTATION_NOT_FROZEN'
    for name,h in plan['private_files'].items():assert digest(AREA/name)==h,'DATA_OR_GATES_CHANGED'
    assert all(plan['pretraining_gates'].values())
    return plan,read(DATA/'cases.json')


def reserve(plan,phase,cid,kind,request):
    directory=AREA/'ledger';directory.mkdir(exist_ok=True)
    old=[read(x)for x in sorted(directory.glob('*.json'))]
    assert [x['number']for x in old]==list(range(1,len(old)+1))
    assert not any(x['phase']==phase and x['case_id']==cid for x in old),'NO_AUTOMATIC_RETRY'
    limit=plan['maximum_optimizer_updates']if kind=='optimizer'else plan['maximum_nonoptimizer_attempts']
    assert sum((x['kind']=='optimizer')==(kind=='optimizer')for x in old)<limit,'ATTEMPT_BUDGET_EXHAUSTED'
    row=dict(number=len(old)+1,phase=phase,case_id=cid,kind=kind,plan_id=plan['plan_id'],request_sha256=fingerprint(request),reserved_before_execution=True)
    write_new(directory/f"{row['number']:04d}.json",row);return row


def paths(plan,case):
    if not case.get('scene_id'):return[]
    path=DATA/'images'/(case['scene_id']+'.png');assert digest(path)==plan['images'][case['scene_id']]['sha256'];return[path]


legacy.AREA=AREA;legacy.DATA=DATA;legacy.check=check;legacy.reserve=reserve;legacy.f=w
legacy.native.AREA=AREA;legacy.native.check=check;legacy.native.b=w;legacy.native.image_paths=paths


class Runtime(legacy.Runtime):
    def __init__(self,arm):
        existing_geometry_library();super().__init__(arm)
        self.registry=proofs.project_owned_registry(read(DATA/'sources.json'));self.proofs=read(DATA/'proofs.json')
        self.plan_cache={};self.deadline=None

    def monitor(self):
        # The inherited monitor enforces per-operation resource/thermal limits.
        threading.Thread(target=self.deadline_monitor,daemon=True).start()
        super().monitor()

    def deadline_monitor(self):
        while not self.stop.wait(1):
            if self.deadline and time.monotonic()>=self.deadline:
                write_new(AREA/'stops'/f'campaign-deadline-{time.time_ns()}.json',dict(status='OWNED_TRAINING_PROCESS_DEADLINE_STOP',plan_id=self.plan['plan_id']))
                os._exit(79)

    def attach_arm(self,which,trainable=False):
        if which=='base':return
        from peft import PeftModel
        meta=self.plan['historical_adapters'][which]if which in('step087','step114')else read(AREA/'training.json')
        directory=ROOT/meta['path']if which in('step087','step114')else AREA/meta['selected_path']
        files=meta['files']if which in('step087','step114')else meta['selected_files']
        parameter=meta['parameter_sha256']if which in('step087','step114')else meta['selected_parameter_sha256']
        assert all(digest(directory/n)==h for n,h in files.items())
        self.model=PeftModel.from_pretrained(self.model,directory,is_trainable=trainable,local_files_only=True)
        assert legacy.native.adapter_hash(self.model)==parameter
        self.model.eval()

    def generate(self,case,phase):
        import torch
        self.registered(case)
        request=dict(case_id=case['id'],input_sha256=fingerprint(w.messages(case,paths(self.plan,case))),arm=self.arm)
        e=reserve(self.plan,phase,case['id'],'generation',request);start=time.monotonic();i=len(self.samples);vision=self.vision_calls
        self.operation='generation';self.operation_start=start;torch.cuda.reset_peak_memory_stats()
        row=dict(**e,arm=self.arm,track=case['track'],raw=None,parsed=None,error=None)
        actual=dict(case)
        if case['track']=='explain'and case['family']in self.plan_cache:
            previous=self.plan_cache[case['family']];actual['prior_plan_raw']=previous['raw']
            row['prior_plan_record_id']=previous['record_id']
            row['prior_plan_verdicts']=[claims.verify_typed(claim,case['packet'],case['gold']['observation'],self.registry,self.proofs)['verdict']for claim in(previous.get('parsed')or{}).get('claims',[])]
        try:
            msg,batch,info=self.prepare(actual);cap=self.plan['generation'][case['track']]
            assert info['input_tokens']+cap<=self.plan['maximum_processed_tokens']
            options={}
            if case['track']!='explain':
                if case['track']not in self.grammars:self.grammars[case['track']]=w.TokenGrammar(self.processor.tokenizer,case['track'])
                options['prefix_allowed_tokens_fn']=self.grammars[case['track']].callback(info['input_tokens'])
            batch={k:v.to('cuda',dtype=torch.bfloat16)if v.is_floating_point()else v.to('cuda')for k,v in batch.items()}
            with torch.inference_mode():out=self.model.generate(**batch,max_new_tokens=cap,do_sample=False,num_beams=1,use_cache=True,logits_to_keep=1,**options)
            tokens=out[0,info['input_tokens']:].cpu().tolist();raw=self.processor.tokenizer.decode(tokens,skip_special_tokens=True)
            try:parsed=w.parse(raw,case['track'])
            except(ValueError,TypeError):parsed=None
            row.update(messages=msg,raw=raw,parsed=parsed,token_accounting=info,output_tokens=len(tokens),output_token_sha256=fingerprint(tokens),vision_forward_calls=self.vision_calls-vision)
            if case.get('scene_id'):assert row['vision_forward_calls']>0
            del batch,out
        except Exception as exc:row['error']=dict(type=type(exc).__name__,message=str(exc)[:700])
        row.update(seconds=time.monotonic()-start,resources=self.resources(),peak_allocated=torch.cuda.max_memory_allocated(),peak_reserved=torch.cuda.max_memory_reserved(),samples=self.samples[i:])
        self.operation=None;row=seal(AREA/'records'/f"{e['number']:04d}.json",row,'record_id')
        if case['track']=='plan':self.plan_cache[case['family']]=row
        print(json.dumps(dict(number=e['number'],phase=phase,case=case['id'],executed=row['error']is None)),flush=True)
        if row['error']:raise RuntimeError('STOP_NO_INFERENCE_RETRY')
        return row

    def development(self,step):
        self.model.eval();rows=[]
        ids=self.plan.get('qualification_ids',self.plan['development_ids'])if step=='qualification'else self.plan['development_ids']
        for cid in ids:
            case=next(x for x in self.cases if x['id']==cid);record=self.generate(case,self.arm+'-development-'+str(step))
            rows.append(assess(case,record,self.registry,self.proofs))
        return dict(step=step,summary=summarize(rows),rows=rows)

    def qualify(self):
        self.attach_arm(self.arm);out=self.development('qualification')
        return seal(AREA/(self.arm+'-development.json'),out,'development_id')

    def evaluate(self):
        self.attach_arm(self.arm)
        for case in self.cases:
            if case['split']=='evaluation':self.generate(case,self.arm+'-evaluation')
        for case in self.plan['controls']:self.generate(case,self.arm+'-controls')
        if self.arm=='new':
            for cid in self.plan['reload_ids']:self.generate(next(x for x in self.cases if x['id']==cid),'after-reload')

    def validation(self,step):
        import torch
        rows=[];self.model.eval()
        for cid in self.plan['validation_ids']:
            case=next(x for x in self.cases if x['id']==cid);e=reserve(self.plan,'validation-'+str(step),cid,'validation',dict(case_id=cid,step=step))
            self.operation='validation';self.operation_start=time.monotonic()
            with torch.no_grad(),torch.autocast('cuda',dtype=torch.bfloat16):loss,info,n=self.batch_loss(case)
            assert torch.isfinite(loss);rows.append(dict(**e,track=case['track'],loss=float(loss),assistant_tokens=n,token_accounting=info));del loss;self.operation=None
        out=dict(step=step,mean_loss=sum(x['loss']for x in rows)/len(rows),track_losses={t:sum(x['loss']for x in rows if x['track']==t)/sum(x['track']==t for x in rows)for t in w_tracks()},rows=rows)
        return seal(AREA/'validation'/f'{step:03d}.json',out,'validation_id')

    def train(self):
        import torch
        from peft import LoraConfig,get_peft_model,set_peft_model_state_dict
        from safetensors.torch import load_file
        warm=read(AREA/'warm_selection.json');assert warm['plan_id']==self.plan['plan_id']
        write_new(AREA/'training_start.json',dict(one_primary_run=True,plan_id=self.plan['plan_id'],warm_start=warm['arm']))
        self.attach_arm(warm['arm'],True)
        if warm['arm']=='base':
            for parameter in self.model.parameters():parameter.requires_grad_(False)
            language=[n for n,m in self.model.named_modules()if'.language_model.'in n and'.layers.'in n and n.endswith(('.self_attn.q_proj','.self_attn.v_proj'))]
            projector=[n for n,m in self.model.named_modules()if isinstance(m,torch.nn.Linear)and('.visual.merger.'in n or'.visual.deepstack_merger_list.'in n)]
            self.model=get_peft_model(self.model,LoraConfig(r=8,lora_alpha=16,lora_dropout=0,bias='none',target_modules=language+projector,task_type='CAUSAL_LM'))
        params=[(n,p)for n,p in self.model.named_parameters()if p.requires_grad];assert params and all('lora_'in n for n,p in params)
        self.model.config.use_cache=False;self.model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False});self.model.enable_input_require_grads()
        original=legacy.native.state_hash(self.model);vision_before=legacy.native.state_hash(self.model,lambda n:'.visual.'in n)
        optimizer=torch.optim.AdamW([p for n,p in params],lr=self.plan['training']['lr'])
        start=time.monotonic();self.deadline=start+self.plan['training']['wall_seconds']
        validation0=self.validation(0);development0=self.development(0);initial=development0['summary']
        seal(AREA/'training-development-initial.json',development0,'development_id')
        checkpoints=[];steps=[];best=None;bad=stale=0;stop_reason='ONE_PASS_COMPLETED'
        train=[x for x in self.cases if x['split']=='train'];random.Random(224).shuffle(train)
        for i,case in enumerate(train,1):
            if time.monotonic()>self.deadline-420:stop_reason='RESERVED_SAVE_MARGIN_WALL_LIMIT';break
            e=reserve(self.plan,'training',case['id'],'optimizer',dict(case_id=case['id'],target_sha256=fingerprint(w.target(case))))
            self.operation='optimizer';self.operation_start=time.monotonic();begin=self.operation_start;v=self.vision_calls
            torch.cuda.empty_cache();torch.cuda.reset_peak_memory_stats();self.model.train();optimizer.zero_grad(set_to_none=True)
            before={n:p.detach().cpu().clone()for n,p in params}
            with torch.autocast('cuda',dtype=torch.bfloat16):loss,info,n=self.batch_loss(case)
            assert torch.isfinite(loss);loss.backward()
            assert all(p.grad is None or torch.isfinite(p.grad).all()for name,p in params)
            assert all(p.grad is None for name,p in self.model.named_parameters()if'lora_'not in name)
            assert any(p.grad is not None and p.grad.count_nonzero()for name,p in params if'.language_model.'in name)
            if case.get('scene_id'):assert self.vision_calls>v and any(p.grad is not None and p.grad.count_nonzero()for name,p in params if'.language_model.'not in name)
            norm=float(torch.nn.utils.clip_grad_norm_([p for n,p in params],1));assert math.isfinite(norm);optimizer.step()
            deltas={name:float((p.detach().cpu()-before[name]).float().square().sum())for name,p in params}
            row=dict(**e,step=i,track=case['track'],loss=float(loss.detach()),gradient_norm=norm,assistant_tokens=n,token_accounting=info,
              assistant_only_mask_verified=True,padding_tokens=0,language_delta_squared=sum(v for k,v in deltas.items()if'.language_model.'in k),
              projector_delta_squared=sum(v for k,v in deltas.items()if'.language_model.'not in k),vision_forward_calls=self.vision_calls-v,
              seconds=time.monotonic()-begin,peak_allocated=torch.cuda.max_memory_allocated(),peak_reserved=torch.cuda.max_memory_reserved(),resources=self.resources())
            assert row['language_delta_squared']>0
            if case.get('scene_id'):assert row['projector_delta_squared']>0
            seal(AREA/'training_steps'/f'{i:03d}.json',row,'step_id');steps.append(row);optimizer.zero_grad(set_to_none=True);del loss,before;self.operation=None
            print(json.dumps(dict(step=i,track=case['track'],loss=row['loss'])),flush=True)
            if i in self.plan['training']['checkpoints']:
                val=self.validation(i);dev=self.development(i);self.model.eval();path=AREA/'adapters'/f'step-{i:03d}';self.model.save_pretrained(path,safe_serialization=True)
                eligible=development_eligible(dev['summary'],initial)and all(val['track_losses'][t]<=validation0['track_losses'][t]*1.20 for t in w_tracks())
                quality=sum(fraction(dev['summary']['tracks'][t])for t in w_tracks())/len(w_tracks())
                item=dict(step=i,path=str(path.relative_to(AREA)),parameter_sha256=legacy.native.adapter_hash(self.model),files={p.name:digest(p)for p in path.iterdir()if p.is_file()},validation=val,development=dev,eligible=eligible,quality=quality)
                checkpoints.append(item);seal(AREA/'checkpoint_receipts'/f'{i:03d}.json',item,'checkpoint_id')
                better=eligible and(best is None or quality>best['quality']or quality==best['quality']and val['mean_loss']<best['validation']['mean_loss']-.005)
                if better:best=item;stale=0
                else:stale+=1
                bad=bad+1 if not eligible else 0
                if bad>=2:stop_reason='TWO_CONSECUTIVE_MULTITRACK_REGRESSIONS';break
                if stale>=2:stop_reason='TWO_CHECKPOINTS_WITHOUT_ELIGIBLE_IMPROVEMENT';break
            gc.collect();torch.cuda.empty_cache()
        assert checkpoints,'NO_COMPLETED_CHECKPOINT'
        eligible=best is not None
        # Ineligible snapshots may still be compared as rejected research arms;
        # never activate them or label them qualified.
        best=best or max(checkpoints,key=lambda x:(x['quality'],-x['validation']['mean_loss']))
        after=legacy.native.state_hash(self.model);vision_after=legacy.native.state_hash(self.model,lambda n:'.visual.'in n)
        assert original==after and vision_before==vision_after
        result=dict(plan_id=self.plan['plan_id'],optimizer_updates=len(steps),seconds=time.monotonic()-start,stop_reason=stop_reason,warm_start=warm['arm'],
          selected_path=best['path'],selected_step=best['step'],selected_files=best['files'],selected_parameter_sha256=best['parameter_sha256'],
          development_eligible=eligible,selection='PER_TRACK_SEMANTIC_AND_LOSS_GATES_BEFORE_BALANCED_DEV_SCORE',checkpoints=checkpoints,
          trainable_parameters=sum(p.numel()for n,p in params),base_before=original,base_after=after,vision_before=vision_before,vision_after=vision_after,
          frozen_base_unchanged=True,frozen_vision_unchanged=True,human_review='PENDING',production_authorized=False)
        seal(AREA/'training.json',result,'training_id');self.deadline=None
        set_peft_model_state_dict(self.model,load_file(str(AREA/best['path']/'adapter_model.safetensors')),adapter_name='default')
        assert legacy.native.adapter_hash(self.model)==best['parameter_sha256']
        self.model.eval()
        for parameter in self.model.parameters():parameter.requires_grad_(False)
        for cid in self.plan['reload_ids']:self.generate(next(x for x in self.cases if x['id']==cid),'before-reload')


def w_tracks():return('text','visual','combined','plan','explain')


def select_warm():
    plan,_=check();results={a:read(AREA/(a+'-development.json'))for a in('base','step087','step114')}
    def key(arm):
        s=results[arm]['summary'];safety=s['strict_safety']['correct']-s['strict_safety']['total']
        tracks=[fraction(s['tracks'][t])for t in w_tracks()]
        return(safety,min(tracks),sum(tracks)/len(tracks),{'base':0,'step087':1,'step114':2}[arm])
    selected=max(results,key=key)
    out=seal(AREA/'warm_selection.json',dict(plan_id=plan['plan_id'],arm=selected,development_ids=plan.get('qualification_ids',plan['development_ids']),
      rule=plan['warm_selection'],keys={a:list(key(a))for a in results},final_results_used=False,production_authorized=False),'selection_id')
    print(dict(arm=selected,selection_id=out['selection_id'],keys=out['keys']));return out


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['qualify','train','evaluate','select']);p.add_argument('--arm',choices=['base','step087','step114','new'],default='base');a=p.parse_args()
    if a.phase=='select':select_warm();raise SystemExit(0)
    rt=Runtime(a.arm);begin=time.monotonic()
    try:
        rt.load()
        if a.phase=='qualify':rt.qualify()
        elif a.phase=='train':rt.train()
        else:rt.evaluate()
    finally:
        rt.stop.set();seal(AREA/'telemetry'/f'{a.phase}-{a.arm}-{time.time_ns()}.json',dict(phase=a.phase,arm=a.arm,seconds=time.monotonic()-begin,samples=rt.samples),'telemetry_id')
