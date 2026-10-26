"""One frozen development comparison, conditional continuation and final test."""
from contextlib import nullcontext
import gc
from importlib.metadata import version
import json
import os
import random
import threading
import time

from tacticscopilot.ai import ministral_safety as s, ministral_recovery as old
from tacticscopilot.ai.experimental_predictions import fingerprint
import run_supervision_recovery as previous
from infer_ministral_experimental_pair import restore_adapter
from prepare_ministral_safety import ROOT, AREA, POLICY, read, write, save, pin, code, checkpoint, tokenizer


def check():
    plan=read(AREA/'plan.json');pin(plan,'plan_id')
    data=read(AREA/'dataset.json');pin(data,'dataset_id')
    assert plan['implementation']==code()and plan['policy']==POLICY and plan['dataset_id']==data['dataset_id']
    assert {k:version(k)for k in plan['packages']}==plan['packages']
    return plan,data


def reserve(plan,phase,arm,qid,head,messages,profile):
    entries=[read(p)for p in (AREA/'budget').glob('attempt-*.json')]
    assert len(entries)<900,'INFERENCE_BUDGET_EXHAUSTED'
    assert not any((r['phase'],r['arm'],r['id'],r['stage'],r['profile'])==(phase,arm,qid,head,profile)for r in entries),'NO_RETRIES'
    row={'number':len(entries)+1,'phase':phase,'arm':arm,'id':qid,'stage':head,'profile':profile,
         'request_sha256':fingerprint(messages),'plan_id':plan['plan_id'],'reserved_before_execution':True}
    write(AREA/'budget'/f'attempt-{row["number"]:04d}.json',row);return row


class Runtime(previous.Runtime):
    def __init__(self,plan):super().__init__(plan);self.limit=900;self.protocol='unchanged'

    def monitor(self):
        while not self.stop.wait(2):
            r=checkpoint.samples();r['seconds']=time.monotonic()-self.start;self.telemetry.append(r)
            if (r['temperature_c']>=83 or r['available_ram_bytes']<POLICY['minimum_free_ram_bytes']
                or r['seconds']>5400 or self.active_start is not None and time.monotonic()-self.active_start>45
                or self.training_start is not None and time.monotonic()-self.training_start>1800):
                write(AREA/f'safety-stop-{os.getpid()}.json',{'reason':'OWNED_PROCESS_RESOURCE_STOP','resources':r});os._exit(79)

    def use(self,arm,train=False):
        if arm in ('base','rejected'):return super().use(arm,train)
        path=(ROOT/'.local_corpus/ministral_supervision_recovery/candidate_c/adapter'
              if arm=='step216'else AREA/'corrective/adapter')
        assert arm in ('step216','corrective');restore_adapter(self.model,path)
        self.arm=arm;self.model.set_adapter('default')
        for n,p in self.model.named_parameters():p.requires_grad_(train and 'lora_'in n and 'language_model'in n)

    def call(self,c,head,profile,phase,**kw):
        return super().call(c,head,profile,phase,custom_messages=s.messages(c,head,profile))

    def batch_new(self,c,head):
        import torch
        msgs=s.training_messages(c,head,self.protocol);ids=tokenizer.encode(msgs,self.train_tok);pre=tokenizer.encode(msgs[:-1],self.tok)
        assert ids[:len(pre)]==pre and 0<len(pre)<len(ids)<=512,'NO_TRAINING_TRUNCATION'
        x=torch.tensor([ids],device='cuda');labels=x.clone();labels[:,:len(pre)]=-100
        assert torch.equal(labels[:,len(pre):],x[:,len(pre):])
        return x,labels,len(pre)

    def train_corrective(self,pairs,validation):
        import torch
        from peft import get_peft_model_state_dict
        directory=AREA/'corrective';directory.mkdir(exist_ok=False)
        self.use('step216',train=True);self.arm='corrective'
        named=[(n,p)for n,p in self.model.named_parameters()if p.requires_grad]
        assert sum(p.numel()for n,p in named)==3620864
        initial={k:t.detach().cpu().clone()for k,t in get_peft_model_state_dict(self.model).items()}
        baseline_loss=self.loss(validation);optimizer=torch.optim.AdamW([p for _,p in named],lr=.00002)
        order=list(range(len(pairs)));random.Random(217).shuffle(order);assert len(order)<=360
        save('corrective/training_plan.json',{'pairs':[{'id':c['id'],'stage':h,'example_id':c['example_id']}for c,h in pairs],
            'order':order,'policy':POLICY,'profile':self.protocol,'initial_adapter':'STEP216_UNCHANGED_COPY',
            'initial_adapter_files':self.plan['step216_adapter_files'],'initialization_seed':213,'shuffle_seed':217,
            'maximum_epochs':1,'human_verified':False},'training_plan_id')
        rows=[];valid=[];bad=0;best=baseline_loss;self.training_start=time.monotonic()
        try:
            for i,j in enumerate(order,1):
                c,head=pairs[j]
                write(directory/f'attempt-{i:03d}.json',{'update':i,'id':c['id'],'stage':head,'reserved_before_forward_backward_optimizer':True})
                assert time.monotonic()-self.training_start<1800
                self.model.train();x,y,pre=self.batch_new(c,head);started=time.monotonic();torch.cuda.reset_peak_memory_stats()
                loss=self.model(input_ids=x,labels=y,use_cache=False).loss;assert torch.isfinite(loss),'NONFINITE_LOSS'
                loss.backward();assert all(p.grad is None or torch.isfinite(p.grad).all()for _,p in named),'NONFINITE_GRADIENT'
                norm=torch.nn.utils.clip_grad_norm_([p for _,p in named],1.);assert torch.isfinite(norm)
                optimizer.step();optimizer.zero_grad(set_to_none=True)
                row={'update':i,'id':c['id'],'stage':head,'tokens':x.shape[1],'assistant_tokens':x.shape[1]-pre,
                     'loss':loss.item(),'gradient_norm':norm.item(),'seconds':time.monotonic()-started,
                     'peak_cuda_allocated':torch.cuda.max_memory_allocated(),'peak_cuda_reserved':torch.cuda.max_memory_reserved(),
                     'resources':checkpoint.samples()}
                write(directory/f'completed-{i:03d}.json',row);rows.append(row);del x,y,loss
                if i%40==0 or i==len(order):
                    value=self.loss(validation);bad=bad+1 if value>baseline_loss*1.1 and value>best+.05 else 0
                    best=min(best,value);valid.append({'update':i,'loss':value,'consecutive_bad':bad});assert bad<2,'VALIDATION_DEGRADATION'
                if i%10==0 or i==len(order):print(json.dumps({'phase':'corrective_training','updates':i,'total':len(order)}),flush=True)
            delta=sum((t.detach().cpu()-initial[k]).float().square().sum().item()for k,t in get_peft_model_state_dict(self.model).items());assert delta>0
            adapter=directory/'adapter';self.model.save_pretrained(adapter,safe_serialization=True,save_embedding_layers=False)
            from safetensors.torch import load_file
            assert all('lora_'in n and'language_model'in n and torch.isfinite(t).all()for n,t in load_file(adapter/'adapter_model.safetensors').items())
            result=save('corrective/training_result.json',{'status':'COMPLETE','updates':len(rows),
                'seconds':time.monotonic()-self.training_start,'baseline_validation_loss':baseline_loss,'validation':valid,
                'adapter_delta_squared':delta,'maximum_actual_tokens':max(r['tokens']for r in rows),'rows':rows,
                'files':{p.name:checkpoint.digest(p)for p in adapter.iterdir()if p.is_file()},'continuation_from_step216':True,
                'vision_projector_and_base_frozen':True,'authority':s.AUTHORITY,'human_verified':False},'training_id')
        except Exception as e:
            save('corrective/training_failure.json',{'error_type':type(e).__name__,'code':str(e)[:120],
                'completed_updates':len(rows),'saved_adapter':False,'no_retry':True},'failure_id');raise
        finally:self.training_start=None;del optimizer;gc.collect();torch.cuda.empty_cache()
        return result


def run():
    plan,data=check();write(AREA/'started.json',{'plan_id':plan['plan_id'],'single_run_no_retry':True})
    previous.prior_study.AREA=AREA;previous.prior_study.reserve=reserve
    runtime=Runtime(plan);runtime.load()
    try:
        runtime.use('step216');development={}
        for profile in s.PROFILES:
            development[profile]=runtime.evaluate(data['development'],profile,'development')
        chosen=s.choose_profile(development);need=s.needs_training(development,chosen)
        save('development.json',{'results':development,'chosen':chosen,'training_justified':need,
             'final_predictions_not_seen':True,'no_other_profiles_permitted':True},'development_id')
        runtime.protocol=chosen;arms=['base','rejected','step216']
        qualified=s.qualify(data['safety_training']);assert all(r['eligible']for r in qualified)
        enough=len(qualified)>=48 and len({c['family']for c in data['safety_training']})>=24
        save('eligibility.json',{'rows':qualified,'sufficient':enough,'new_safety_questions':48,
             'new_source_configurations':24,'rehearsal_questions':len(data['rehearsal']),
             'rehearsal_source_configurations':len({c['family']for c in data['rehearsal']}),
             'ai_semantic_reviewer_used':False,'human_approvals':0,'authority':s.AUTHORITY},'eligibility_id')
        if need and enough:
            pairs=[(c,h)for c in data['rehearsal']+data['safety_training']for h in ('intent','answer_type','perspective')
                   if h!='perspective'or c['target']['perspective']is not None and len(c['candidates'])>=2]
            validation=[(c,h)for c in data['development']for h in ('intent','answer_type')]
            try:runtime.train_corrective(pairs,validation);arms.append('corrective')
            except (RuntimeError,AssertionError,MemoryError):pass
        save('finalists.json',{'arms':arms,'profile':chosen,'final_case_pins':plan['all_final_case_pins'],
             'frozen_before_any_final_inference':True,'no_post_final_training':True},'finalists_id')
        results={}
        for arm in arms:
            runtime.use(arm);result=runtime.evaluate(data['evaluation'],chosen,'locked_final')
            results[arm]=save('final-'+arm+'.json',result,'result_id')
        metrics={a:v['metrics']for a,v in results.items()};reference=metrics['step216']
        judgments={a:s.qualification(v,reference)for a,v in metrics.items()}
        eligible=[a for a in arms if judgments[a]['qualified']]
        def rank(a):
            v=metrics[a];return(v['supported_correct'],v['intent_correct'],v['perspective_opportunities_correct'],-v['false_refusals'])
        chosen_arm=max(eligible,key=rank)if eligible else None
        save('summary.json',{'plan_id':plan['plan_id'],'metrics':metrics,'qualification':judgments,
             'qualified_experimental':chosen_arm,'strongest_experimental_fallback':'step216',
             'restricted_default':'base','all_final_runs_finished':True,'profile':chosen,
             'inference_attempts':len(list((AREA/'budget').glob('attempt-*.json'))),
             'authority':s.AUTHORITY,'human_approvals':0,'production_authorized':False,
             'protected_64_and_24_accessed':False},'summary_id')
        save('telemetry.json',{'readings':runtime.telemetry,'actual_training_runs':int((AREA/'corrective').exists()),
             'actual_completed_training_runs':int('corrective'in arms)},'telemetry_id')
        print(json.dumps({'finished':True,'profile':chosen,'qualified':chosen_arm,'arms':arms,'metrics':metrics}),flush=True)
    finally:runtime.stop.set()


if __name__=='__main__':run()
