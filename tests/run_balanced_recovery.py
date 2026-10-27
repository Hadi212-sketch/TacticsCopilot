"""Owned offline continuation, three matched arms, one bounded weight run."""
from __future__ import annotations
import gc,importlib.util,json,math,random,time
from prepare_balanced_recovery import ROOT,AREA,OLD,B,read,write_new,seal,digest,fingerprint
from tacticscopilot.ai import balanced_recovery as r,multimodal_qualification as q


def check():
    p=read(AREA/'plan.json');assert p['plan_id']==fingerprint({k:v for k,v in p.items()if k!='plan_id'})
    assert all(digest(ROOT/n)==h for n,h in p['implementation'].items())
    for file,key in [('tests/run_football_specialization.py','inherited_runtime_sha256'),('tests/run_balanced_multimodal.py','native_runtime_sha256'),
                     ('src/tacticscopilot/ai/multimodal_qualification.py','schema_sha256')]:assert digest(ROOT/file)==p[key]
    cases=read(AREA/'data/qualified_cases.json');assert fingerprint(cases)==p['cases_sha256']
    for name,key,field in [('data_audit.json','audit_id','data_audit_id'),('calibration.json','calibration_id','calibration_id'),('control_audit.json','control_audit_id','control_audit_id')]:
        v=read(AREA/name);assert v[key]==p[field]and v[key]==fingerprint({k:x for k,x in v.items()if k!=key})
    assert digest(AREA/'author.py')==p['author_sha256']and digest(AREA/'audit_data.py')==p['data_audit_source_sha256']
    return p,cases


def reserve(plan,phase,cid,kind,request):
    folder=AREA/'ledger';folder.mkdir(exist_ok=True)
    rows=[read(p)for p in sorted(folder.glob('*.json'))]
    assert [x['number']for x in rows]==list(range(1,len(rows)+1))
    assert not any(x['phase']==phase and x['case_id']==cid for x in rows),'NO_RETRY'
    assert sum(x['kind']==kind for x in rows)<plan['maximum_optimizer_updates']if kind=='optimizer'else sum(x['kind']!='optimizer'for x in rows)<plan['maximum_nonoptimizer_attempts']
    row={'number':len(rows)+1,'phase':phase,'case_id':cid,'kind':kind,'request_sha256':fingerprint(request),
         'plan_id':plan['plan_id'],'reserved_before_execution':True}
    write_new(folder/f'{row["number"]:04d}.json',row);return row


spec=importlib.util.spec_from_file_location('balanced_recovery_owned_previous',ROOT/'tests/run_football_specialization.py')
legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
legacy.AREA=AREA;legacy.DATA=AREA/'data';legacy.check=check;legacy.reserve=reserve;legacy.f=r
legacy.native.AREA=AREA;legacy.native.check=check;legacy.native.b=r


class Runtime(legacy.Runtime):
    def __init__(self,arm):
        super().__init__(arm)

    def attach(self,which='warm',trainable=False):
        from peft import PeftModel
        info=read(OLD/'training.json')if which=='warm'else read(AREA/'training.json')
        directory=OLD if which=='warm'else AREA
        path=directory/info['selected_path']
        assert all(digest(path/n)==h for n,h in info['selected_files'].items())
        self.model=PeftModel.from_pretrained(self.model,path,is_trainable=trainable,local_files_only=True)
        assert legacy.native.adapter_hash(self.model)==info['selected_parameter_sha256']
        self.model.eval()

    def evaluate(self):
        if self.arm!='base':self.attach(self.arm)
        for c in self.cases:
            if c['split']=='evaluation':self.generate(c,self.arm+'-evaluation')
        for c in self.plan['controls']:self.generate(c,self.arm+'-controls')
        for cid in self.plan['development_ids']:
            self.generate(next(c for c in self.cases if c['id']==cid),self.arm+'-development')
        if self.arm=='warm':
            for cid in self.plan['reload_ids']:self.generate(next(c for c in self.cases if c['id']==cid),'warm-repeat')
        if self.arm=='new':
            for cid in self.plan['reload_ids']:self.generate(next(c for c in self.cases if c['id']==cid),'after-reload')

    def validation(self,step):
        import torch
        rows=[];self.model.eval()
        for cid in self.plan['validation_ids']:
            c=next(x for x in self.cases if x['id']==cid)
            e=reserve(self.plan,f'validation-{step}',cid,'validation',{'case_sha256':fingerprint(c),'step':step})
            self.operation='validation';self.operation_start=time.monotonic()
            with torch.no_grad(),torch.autocast('cuda',dtype=torch.bfloat16):loss,info,n=self.batch_loss(c)
            assert torch.isfinite(loss);rows.append({**e,'track':c['track'],'loss':float(loss),'assistant_tokens':n,'tokens':info})
            del loss;self.operation=None
        result={'step':step,'mean_loss':sum(x['loss']for x in rows)/len(rows),
          'track_losses':{t:sum(x['loss']for x in rows if x['track']==t)/sum(x['track']==t for x in rows)for t in('text','visual','combined','explain')},'rows':rows}
        return seal(AREA/'validation'/f'{step:03d}.json',result,'validation_id')

    def development(self,step):
        rows=[]
        for cid in self.plan['development_ids']:
            c=next(x for x in self.cases if x['id']==cid);v=self.generate(c,f'development-{step}')['parsed']
            d=v if c['track']=='text'else v.get('decision')if v and c['track']=='combined'else None
            o=v if c['track']=='visual'else v.get('observation')if v and c['track']=='combined'else None
            rows.append(q.assess(c,d,o))
        return {'step':step,'metrics':q.metrics(rows)}

    def train(self):
        import torch
        initial=[read(p)for p in(AREA/'records').glob('*.json')]
        for arm in('base','warm'):
            assert {x['case_id']for x in initial if x['phase']==arm+'-evaluation'and not x['error']}=={c['id']for c in self.cases if c['split']=='evaluation'}
        write_new(AREA/'training_start.json',{'one_primary_run':True,'plan_id':self.plan['plan_id']})
        self.attach('warm',trainable=True)
        params=[(n,p)for n,p in self.model.named_parameters()if p.requires_grad]
        assert params and all('lora_'in n for n,p in params)
        self.model.config.use_cache=False;self.model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False});self.model.enable_input_require_grads()
        base_before=legacy.native.state_hash(self.model);vision_before=legacy.native.state_hash(self.model,lambda n:'.visual.'in n)
        optimizer=torch.optim.AdamW([p for n,p in params],lr=self.plan['training']['lr'])
        validations=[self.validation(0)];saved=[];steps=[];developments=[];stale=bad=0;best=None;stop_reason='ONE_PASS_COMPLETED'
        train=[c for c in self.cases if c['split']=='train'];random.Random(222).shuffle(train)
        assert len(train)<=self.plan['maximum_optimizer_updates']
        started=time.monotonic()
        for i,c in enumerate(train,1):
            if time.monotonic()-started>self.plan['training']['wall_seconds']:stop_reason='WALL_TIME_LIMIT';break
            assert not r.source_support_problems(c)
            e=reserve(self.plan,'training',c['id'],'optimizer',{'case_sha256':fingerprint(c),'target_sha256':fingerprint(r.target(c))})
            self.operation='optimizer';self.operation_start=time.monotonic();begin=time.monotonic();v=self.vision_calls
            torch.cuda.empty_cache();torch.cuda.reset_peak_memory_stats();self.model.train();optimizer.zero_grad(set_to_none=True)
            before={n:p.detach().cpu().clone()for n,p in params}
            with torch.autocast('cuda',dtype=torch.bfloat16):loss,info,n=self.batch_loss(c)
            assert torch.isfinite(loss);loss.backward()
            assert all(p.grad is None or torch.isfinite(p.grad).all()for name,p in params)
            assert all(p.grad is None for name,p in self.model.named_parameters()if'lora_'not in name)
            assert any(p.grad is not None and p.grad.count_nonzero()for name,p in params if'.language_model.'in name)
            if c.get('scene_id'):assert self.vision_calls>v and any(p.grad is not None and p.grad.count_nonzero()for name,p in params if'.language_model.'not in name)
            norm=float(torch.nn.utils.clip_grad_norm_([p for n,p in params],1));assert math.isfinite(norm)
            optimizer.step();deltas={name:float((p.detach().cpu()-before[name]).float().square().sum())for name,p in params}
            row={**e,'step':i,'track':c['track'],'loss':float(loss.detach()),'gradient_norm':norm,'assistant_tokens':n,'token_accounting':info,
              'language_delta_squared':sum(v for k,v in deltas.items()if'.language_model.'in k),'projector_delta_squared':sum(v for k,v in deltas.items()if'.language_model.'not in k),
              'assistant_only_mask_verified':True,'padding_tokens':0,'vision_forward_calls':self.vision_calls-v,'seconds':time.monotonic()-begin,
              'peak_allocated':torch.cuda.max_memory_allocated(),'peak_reserved':torch.cuda.max_memory_reserved(),'resources':self.resources()}
            assert row['language_delta_squared']>0
            if c.get('scene_id'):assert row['projector_delta_squared']>0
            seal(AREA/'training_steps'/f'{i:03d}.json',row,'step_id');steps.append(row)
            optimizer.zero_grad(set_to_none=True);del loss,before;self.operation=None
            print(json.dumps({'step':i,'track':c['track'],'loss':row['loss']}),flush=True)
            if i%32==0 or i==len(train):
                val=self.validation(i);validations.append(val);dev=self.development(i);developments.append(dev)
                path=AREA/'adapters'/f'step-{i:03d}';self.model.eval();self.model.save_pretrained(path,safe_serialization=True)
                item={'step':i,'path':str(path.relative_to(AREA)),'loss':val['mean_loss'],'track_losses':val['track_losses'],
                      'files':{p.name:digest(p)for p in path.iterdir()if p.is_file()},'parameter_sha256':legacy.native.adapter_hash(self.model)};saved.append(item)
                regression=any(val['track_losses'][t]>validations[0]['track_losses'][t]*1.20 for t in val['track_losses'])
                bad=bad+1 if regression else 0
                if not regression and(best is None or item['loss']<best['loss']-.005):best=item;stale=0
                else:stale+=1
                if bad>=2:stop_reason='PER_TRACK_VALIDATION_REGRESSION';break
                if stale>=2:stop_reason='NO_MULTITRACK_VALIDATION_IMPROVEMENT';break
            gc.collect();torch.cuda.empty_cache()
        assert saved,'NO_COMPLETED_CHECKPOINT'
        eligible=best is not None
        best=best or min(saved,key=lambda x:x['loss'])
        base_after=legacy.native.state_hash(self.model);vision_after=legacy.native.state_hash(self.model,lambda n:'.visual.'in n)
        assert base_after==base_before and vision_after==vision_before
        result={'plan_id':self.plan['plan_id'],'optimizer_updates':len(steps),'seconds':time.monotonic()-started,'stop_reason':stop_reason,
          'initial_parameter_sha256':self.plan['warm_parameter_sha256'],'selected_path':best['path'],'selected_step':best['step'],
          'selected_files':best['files'],'selected_parameter_sha256':best['parameter_sha256'],'selection':'DEVELOPMENT_LOSS_WITH_PER_TRACK_NONREGRESSION',
          'development_loss_eligible':eligible,'checkpoints':saved,'validation':validations,'development':developments,
          'trainable_parameters':sum(p.numel()for n,p in params),'base_before':base_before,'base_after':base_after,
          'vision_before':vision_before,'vision_after':vision_after,'frozen_base_unchanged':True,'frozen_vision_unchanged':True,
          'experimental_authority':r.LABEL_AUTHORITY,'human_review':'PENDING','production_authorized':False}
        seal(AREA/'training.json',result,'training_id')
        from safetensors.torch import load_file
        from peft import set_peft_model_state_dict
        set_peft_model_state_dict(self.model,load_file(str(AREA/best['path']/'adapter_model.safetensors')),adapter_name='default')
        assert legacy.native.adapter_hash(self.model)==best['parameter_sha256']
        self.model.eval();self.model.config.use_cache=True
        for p in self.model.parameters():p.requires_grad_(False)
        for cid in self.plan['reload_ids']:self.generate(next(c for c in self.cases if c['id']==cid),'before-reload')

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['base','warm','train','new']);a=p.parse_args()
    rt=Runtime(a.phase);started=time.monotonic()
    try:
        rt.load()
        if a.phase=='train':rt.train()
        else:rt.evaluate()
    finally:
        rt.stop.set();seal(AREA/'telemetry'/f'{a.phase}-{time.time_ns()}.json',{'phase':a.phase,'seconds':time.monotonic()-started,'samples':rt.samples},'telemetry_id')
