"""Bounded Step 2.15 study. Explicit phases; private records, no hidden retries.

The original frozen run/adapter and human-label gates are never modified.
"""
import argparse
from collections import Counter
from contextlib import nullcontext
from copy import deepcopy
from importlib.metadata import version
import gc
import json
import math
import os
from pathlib import Path
import random
import threading
import time

from tacticscopilot.ai import ministral_recovery as m, experimental_predictions as score
import run_ministral_experiment as old
import probe_ministral_qlora as prior
from infer_ministral_experimental_pair import restore_adapter

ROOT=Path(__file__).resolve().parents[1]
AREA=ROOT/'.local_corpus/ministral_recovery'
BASELINE='08e1eba59c410cbeaf9ca6dcbcc1318d26b3e54d'
POLICY={'version':'ministral-recovery-bounded-v1','inference_limit':850,'maximum_training_runs':2,
    'primary_lr':.00005,'fallback_lr':.00002,'maximum_updates_per_run':320,'maximum_train_seconds':1800,
    'maximum_process_seconds':7200,'maximum_request_seconds':45,'maximum_temperature_c':83,
    'minimum_free_ram_bytes':4*1024**3,'maximum_train_tokens':512,'maximum_inference_tokens':768,
    'max_new_tokens':96,'training_epochs':1,'rank':8,'alpha':16,'seed':215,'microbatch':1,
    'gradient_accumulation':1,'gradient_checkpointing':True,'frozen_vision_projector':True,
    'validation_every':40,'validation_bad_checks_stop':2,'automatic_retries':0,
    'minimum_approved_train_examples':64,'minimum_approved_train_families':32,
    'minimum_perspective_pairs':10,'production_authorized':False,
    'second_run_rule':'ONLY_PRIMARY_DEV_CONTROL_OR_FALSE_REFUSAL_OR_JOINT_REGRESSION_VS_BASE;LOWER_LR_ONLY',
    'final_rule':'ALL_MODEL_CONTROLS_SAFE;NO_FALSE_REFUSALS_PREFERRED;RANK_SUPPORTED_JOINT_INTENT_PERSPECTIVE;ADAPTER_GAIN_TWO_NO_INTENT_OR_PERSPECTIVE_REGRESSION',
    'normalization':'WHITESPACE_OR_ONE_COMPLETE_JSON_FENCE_ONLY','authority':m.AUTHORITY}


def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def write(p,v):
    Path(p).parent.mkdir(parents=True,exist_ok=True)
    with Path(p).open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def pin(v,key):
    assert v[key]==score.fingerprint({k:x for k,x in v.items()if k!=key}),'IMMUTABLE_CONTENT_CHANGED'
def save(name,v,key):
    v=deepcopy(v);v[key]=score.fingerprint(v);write(AREA/name,v);return v
def code():return {n:prior.digest(ROOT/n)for n in (
    'src/tacticscopilot/ai/ministral_recovery.py','tests/run_ministral_recovery.py',
    'tests/infer_ministral_experimental_pair.py','tests/run_ministral_experiment.py','tests/probe_ministral_qlora.py',
    'src/tacticscopilot/ai/experimental_predictions.py','src/tacticscopilot/ai/experimental_specialization.py',
    'src/tacticscopilot/ai/training_message_contract.py')}


def protocol_cases(dataset):
    new=[r for r in dataset['cases']if r['partition']=='development']
    previous=read(ROOT/'.local_corpus/ministral_experimental/experimental_dataset.json')
    cases=[c for c in previous['evaluation_cases']if c['partition']=='provisional_test']
    chosen=[]
    for intent,number in [('factors',2),('pressure',2),('refuse',2),('outside',2)]:
        chosen += [c for c in cases if c['runtime_target']['intent']==intent][:number]
    for c in chosen:
        new.append({'id':'EXPOSED-'+c['id'],'family':'EXPOSED-'+c['case_family'],'partition':'development',
            'question':c['input']['question'],'panels':c['input']['panels'],'evidence':c['input']['evidence'],
            'target':c['runtime_target'],'candidates':m.eligible(c['input']['evidence']),
            'historically_exposed':True,'authority':m.AUTHORITY})
    return new


def freeze():
    dataset=read(AREA/'authored_dataset_v2.json');pin(dataset,'dataset_id')
    validation=read(AREA/'data_validation.json');pin(validation,'validation_id')
    assert validation['dataset_id']==dataset['dataset_id']and validation['validated_examples']==len(dataset['cases'])
    assert dataset['human_approvals']==0 and len(dataset['cases'])==164
    seen={};questions=set();signatures={};alerts=[]
    import re
    for c in dataset['cases']:
        pin(c,'example_id');assert c['authority']==m.AUTHORITY and c['label_state']=='REVIEW_REQUIRED'and not c['human_verified']
        assert c['target']['intent']in m.ALLOWED['intent'] and c['target']['answer_type']in m.ALLOWED['answer_type']
        assert c['panels']==sorted(set(c['panels']))and set(c['panels'])<={'T0','T1','T2'}
        assert c['candidates']==m.eligible(c['evidence'])
        for f in c['evidence']:
            assert f['panel']in c['panels']and (f['value']is not None)==(f['availability']=='AVAILABLE')
        for key in ('family','sequence_family','question_family'):
            k=(key,c[key]);assert k not in seen or seen[k]==c['partition'];seen[k]=c['partition']
        q=' '.join(re.findall(r'\w+',c['question'].lower()));assert q not in questions;questions.add(q)
        signature=score.fingerprint([(f['panel'],f['kind'],f['value'],f['unit'])for f in c['evidence']])
        assert signature not in signatures or signatures[signature]==c['partition'],'SOURCE_CONFIGURATION_LEAK'
        signatures[signature]=c['partition']
        # High lexical overlap is a flag, not proof of semantic independence.
    for i,a in enumerate(dataset['cases']):
        for b in dataset['cases'][i+1:]:
            if a['partition']==b['partition']:continue
            x=set(re.findall(r'\w+',a['question'].lower()));y=set(re.findall(r'\w+',b['question'].lower()))
            similarity=len(x&y)/len(x|y)
            if similarity>=.75:alerts.append({'ids':[a['id'],b['id']],'jaccard':similarity})
    assert not alerts,'CROSS_PARTITION_PARAPHRASE_ALERT_REQUIRES_PREFREEZE_QUARANTINE'
    tok=old.tokenizer();train_tok=old.tokenizer(True);lengths=[]
    for c in dataset['cases']:
        for stage in ('intent','answer_type','perspective'):
            if stage=='perspective'and(c['target']['perspective']is None or len(c['candidates'])<2):continue
            msgs=m.training_messages(c,stage);tokens=old.encode(msgs,train_tok);prefix=old.encode(msgs[:-1],tok)
            assert tokens[:len(prefix)]==prefix and len(prefix)<len(tokens)<=512,'UNTRUNCATED_TRAINING_LENGTH_GATE'
            lengths.append({'id':c['id'],'stage':stage,'tokens':len(tokens),'target_tokens':len(tokens)-len(prefix)})
    assets=prior.authenticate_assets();assert assets==read(ROOT/'.local_corpus/ministral_experimental/plan.json')['checkpoint_assets']
    old_manifest=read(ROOT/'.local_corpus/ministral_experimental/adapter_manifest.json');pin(old_manifest,'adapter_id')
    assert all(prior.digest(ROOT/'.local_corpus/ministral_experimental/adapter'/n)==h for n,h in old_manifest['files'].items())
    cases=protocol_cases(dataset)
    plan={'version':POLICY['version'],'baseline':BASELINE,'policy':POLICY,'dataset_id':dataset['dataset_id'],
        'dataset_file_sha256':prior.digest(AREA/'authored_dataset_v2.json'),'implementation':code(),
        'checkpoint_revision':prior.REVISION,'checkpoint_assets':assets,
        'packages':{k:version(k)for k in ('torch','transformers','peft','bitsandbytes','accelerate','mistral-common')},
        'rejected_adapter_id':old_manifest['adapter_id'],'prompt_id':m.PROMPT_ID,'lengths':lengths,
        'data_validation_id':validation['validation_id'],
        'protocol_cases':cases,'protocols':['legacy_free','improved_grammar'],
        'new_test_cases':len([c for c in dataset['cases']if c['partition']=='test']),
        'test_case_pins':{c['id']:c['example_id']for c in dataset['cases']if c['partition']=='test'},
        'all_test_labels_frozen_before_first_inference':True,'human_verified':False,
        'maximum_inference_attempts':850,
        'protected_64_and_24_accessed':False,'lexical_alerts':alerts,
        'text_selection':'DEVELOPMENT_SELECTS_PROTOCOL;FINAL_PAIRED_COMPARISON_RANKS_ALL_FIXED_ARMS_WITHOUT_RETUNING',
        'visual_policy':'SEPARATE_OWNED_GGUF_VISION;NO_VISUAL_CREDIT_FOR_TEXT_ADAPTER;TWO_DEV_PROMPTS_ONE_FINAL',
        'multimodal_training_gate':'REQUIRES_AUTHENTICATED_PROCESSOR_AND_IMAGE_SEQUENCE_WITHIN_VERIFIED_512;NO_AUTOMATIC_TRAINING'}
    plan=save('plan.json',plan,'plan_id');write(AREA/'budget/binding.json',{'plan_id':plan['plan_id'],'limit':850})
    print(json.dumps({'plan_id':plan['plan_id'],'examples':len(dataset['cases']),'max_train_tokens':max(x['tokens']for x in lengths)}))


def check():
    plan=read(AREA/'plan.json');pin(plan,'plan_id');assert plan['implementation']==code()and plan['policy']==POLICY
    assert prior.digest(AREA/'authored_dataset_v2.json')==plan['dataset_file_sha256']
    assert {k:version(k)for k in plan['packages']}==plan['packages']
    return plan,read(AREA/'authored_dataset_v2.json')


def reserve(plan,phase,arm,qid,stage,messages,profile):
    directory=AREA/'budget';entries=[read(p)for p in sorted(directory.glob('attempt-*.json'))]
    assert len(entries)<850,'GLOBAL_INFERENCE_BUDGET_EXHAUSTED'
    assert not any((e['phase'],e['arm'],e['id'],e['stage'],e['profile'])==(phase,arm,qid,stage,profile)for e in entries),'NO_RETRY'
    row={'number':len(entries)+1,'phase':phase,'arm':arm,'id':qid,'stage':stage,'profile':profile,
         'request_sha256':score.fingerprint(messages),'plan_id':plan['plan_id'],'reserved_before_execution':True}
    write(directory/f'attempt-{row["number"]:04d}.json',row);return row


class Runtime(old.Runtime):
    def __init__(self,plan):
        super().__init__(plan);self.plan=plan;self.active_start=None;self.training_start=None
        self.initial=None;self.arm='base'

    def monitor(self):
        while not self.stop.wait(2):
            r=prior.samples();r['seconds']=time.monotonic()-self.start;self.telemetry.append(r)
            if (r['temperature_c']>=83 or r['available_ram_bytes']<POLICY['minimum_free_ram_bytes']or r['seconds']>7200
                or self.active_start is not None and time.monotonic()-self.active_start>45
                or self.training_start is not None and time.monotonic()-self.training_start>1800):
                write(AREA/f'safety-stop-{os.getpid()}.json',{'reason':'OWNED_PROCESS_RESOURCE_STOP','resources':r});os._exit(79)

    def load(self):
        named=super().load()
        from peft import get_peft_model_state_dict
        self.initial={k:t.detach().cpu().clone()for k,t in get_peft_model_state_dict(self.model).items()}
        return named

    def use(self,arm,train=False):
        from peft import set_peft_model_state_dict
        if arm=='base':set_peft_model_state_dict(self.model,self.initial,adapter_name='default')
        else:restore_adapter(self.model,ROOT/'.local_corpus/ministral_experimental/adapter'if arm=='rejected'else AREA/arm/'adapter')
        self.arm=arm;self.model.set_adapter('default')
        for name,p in self.model.named_parameters():p.requires_grad_(train and 'lora_'in name and 'language_model'in name)

    def call(self,case,stage,profile,phase,*,custom_messages=None,choices=None):
        import torch
        msgs=custom_messages or m.messages(case,stage,'legacy'if profile=='legacy_free'else'improved')
        reservation=reserve(self.plan,phase,self.arm,case['id'],stage,msgs,profile)
        record={**reservation,'messages':msgs,'raw':None,'parsed':None,'strict_valid':False,'error':None}
        started=time.monotonic();self.active_start=started;torch.cuda.reset_peak_memory_stats()
        try:
            ids=old.encode(msgs,self.tok);assert len(ids)+96<=768,'NO_INFERENCE_TRUNCATION'
            batch=torch.tensor([ids],device='cuda');mask=torch.ones_like(batch)
            options=choices or(case['candidates']if stage=='perspective'else m.ALLOWED[stage])
            constrained=profile!='legacy_free'
            kwargs={}
            if constrained:
                sequences=[]
                for value in options:
                    full=old.encode(msgs+[{'role':'assistant','content':json.dumps({stage:value},separators=(',',':'))}],self.train_tok)
                    assert full[:len(ids)]==ids,'GRAMMAR_TOKENIZER_PREFIX_MISMATCH'
                    sequences.append(full[len(ids):])
                trie=m.ClosedLabelTrie(sequences)
                kwargs['prefix_allowed_tokens_fn']=lambda batch_id,sequence:trie.next(sequence[len(ids):].tolist())
            self.model.eval();context=self.model.disable_adapter()if self.arm=='base'else nullcontext()
            with context,torch.inference_mode():
                output=self.model.generate(input_ids=batch,attention_mask=mask,do_sample=False,use_cache=True,
                    max_new_tokens=96 if not constrained else min(64,max(len(x)for x in sequences)+1),
                    eos_token_id=2,pad_token_id=2,max_time=40,**kwargs)
            new=output[0,len(ids):].tolist();raw=self.tok.decode(new)
            record.update(raw=raw,input_tokens=len(ids),output_tokens=len(new))
            def parse(text):
                if stage=='review':
                    v=json.loads(m.normalize_format(text));assert type(v)is dict and set(v)=={'review'}and v['review']in options
                    return v
                return m.parse(text,stage,options if stage=='perspective'else None)
            try:
                record['parsed']=parse(raw)
                record['strict_valid']=parse(raw.strip())is not None and raw.strip()==m.normalize_format(raw)
            except (ValueError,AssertionError):record['error']='INVALID_CLOSED_OUTPUT'
            del batch,mask,output
        except Exception as error:record['error']=type(error).__name__
        record.update(seconds=time.monotonic()-started,peak_cuda_allocated=torch.cuda.max_memory_allocated(),
            peak_cuda_reserved=torch.cuda.max_memory_reserved(),resources=prior.samples(),
            grammar_enforced=profile!='legacy_free',format_compliance_not_model_accuracy=profile!='legacy_free')
        self.active_start=None;record['record_id']=score.fingerprint(record)
        write(AREA/'records'/(record['record_id']+'.json'),record)
        return record

    def evaluate(self,cases,profile,phase):
        rows=[];records=[]
        for c in cases:
            predictions={};rr=[]
            for stage in ('intent','answer_type'):
                r=self.call(c,stage,profile,phase);records.append(r);rr.append(r);predictions[stage]=r['parsed']
            if predictions['intent']and predictions['intent']['intent']=='factors'and len(c['candidates'])>=2:
                r=self.call(c,'perspective',profile,phase);records.append(r);rr.append(r);predictions['perspective']=r['parsed']
            row=m.assess(c,predictions);row.update(record_ids=[r['record_id']for r in rr],seconds=sum(r['seconds']for r in rr));rows.append(row)
            print(json.dumps({'phase':phase,'arm':self.arm,'profile':profile,'completed':len(rows),'total':len(cases)}),flush=True)
        return {'arm':self.arm,'profile':profile,'rows':rows,'metrics':m.metrics(rows),
            'record_ids':[r['record_id']for r in records],'requests':len(records),
            'strict_valid':sum(r['strict_valid']for r in records),'normalized_valid':sum(r['parsed']is not None for r in records)}

    def review(self,cases):
        out=[]
        for c in cases:
            body=m.compact(c);body['proposed_target']=c['target'];body['eligible_perspectives']=c['candidates']
            prompt='Audit a proposed AI training label, not a human review. Return JSON review: AGREE, CONFLICT or AMBIGUOUS. '
            prompt+='Check requested subject, response class and perspective against the question and stated evidence. '
            prompt+='pressure is annotations/proximity; shape is cohort geometry; defender_motion is anonymous tracking limits; '
            prompt+='carry is actor endpoints; pass_travel is ball endpoints; pass_geometry is opponents along ball segment; '
            prompt+='result is action-specific outcome/false premise; factors is possible conditions or alternatives. '
            prompt+='Explaining why proof is unavailable is answerable; demanding proof, fabricated identities or guarantees is not. '
            prompt+='Missing is not zero or FALSE. Pass Complete is not Goal. A hypothesis is not a cause. '
            prompt+='AGREE only if all proposed fields are unambiguous and supported; otherwise flag disagreement. '
            msgs=[{'role':'system','content':prompt},{'role':'user','content':json.dumps(body,separators=(',',':'))}]
            r=self.call(c,'review','improved_grammar','label_audit',custom_messages=msgs,choices=['AGREE','CONFLICT','AMBIGUOUS'])
            decision=(r['parsed']or{}).get('review','INVALID')
            out.append({'id':c['id'],'example_id':c['example_id'],'decision':decision,'record_id':r['record_id'],
                        'label_state':'REVIEW_REQUIRED','authority':m.AUTHORITY,'human_verified':False})
            print(json.dumps({'phase':'label_audit','completed':len(out),'total':len(cases)}),flush=True)
        return out

    def batch_new(self,c,stage):
        import torch
        profile='legacy'if getattr(self,'selected_profile','improved_grammar')=='legacy_free'else'improved'
        msgs=m.training_messages(c,stage,profile);ids=old.encode(msgs,self.train_tok);pre=old.encode(msgs[:-1],self.tok)
        assert ids[:len(pre)]==pre and 0<len(pre)<len(ids)<=512
        x=torch.tensor([ids],device='cuda');labels=x.clone();labels[:,:len(pre)]=-100
        assert torch.equal(labels[:,len(pre):],x[:,len(pre):])
        return x,labels,len(pre)

    def loss(self,pairs):
        import torch
        self.model.eval();losses=[]
        with torch.inference_mode():
            for c,stage in pairs:
                x,y,_=self.batch_new(c,stage);loss=self.model(input_ids=x,labels=y,use_cache=False).loss
                assert torch.isfinite(loss);losses.append(loss.item());del x,y,loss
        return sum(losses)/len(losses)

    def train_new(self,name,pairs,validation,lr):
        import torch
        directory=AREA/name;directory.mkdir(exist_ok=False)
        self.use('base',train=True);self.arm=name
        named=[(n,p)for n,p in self.model.named_parameters()if p.requires_grad]
        assert sum(p.numel()for n,p in named)==3620864
        baseline_loss=self.loss(validation);optimizer=torch.optim.AdamW([p for n,p in named],lr=lr)
        order=list(range(len(pairs)));random.Random(215).shuffle(order);assert len(order)<=320
        best=baseline_loss;bad=0;rows=[];valid=[];self.training_start=time.monotonic()
        save(name+'/training_plan.json',{'pairs':[{'id':c['id'],'stage':stage,'example_id':c['example_id']}for c,stage in pairs],
             'order':order,'learning_rate':lr,'one_pass':True,'plan_id':self.plan['plan_id']},'training_plan_id')
        for i,j in enumerate(order,1):
            c,stage=pairs[j];write(directory/f'attempt-{i:03d}.json',{'update':i,'id':c['id'],'stage':stage,'reserved_before_execution':True})
            assert time.monotonic()-self.training_start<1800
            self.model.train();x,y,pre=self.batch_new(c,stage);started=time.monotonic();torch.cuda.reset_peak_memory_stats()
            loss=self.model(input_ids=x,labels=y,use_cache=False).loss
            assert torch.isfinite(loss),'NONFINITE_LOSS';loss.backward()
            assert all(p.grad is None or torch.isfinite(p.grad).all()for n,p in named),'NONFINITE_GRADIENT'
            norm=torch.nn.utils.clip_grad_norm_([p for n,p in named],1.);assert torch.isfinite(norm)
            optimizer.step();optimizer.zero_grad(set_to_none=True)
            row={'update':i,'id':c['id'],'stage':stage,'tokens':x.shape[1],'assistant_tokens':x.shape[1]-pre,'loss':loss.item(),
                 'gradient_norm':norm.item(),'seconds':time.monotonic()-started,'peak_cuda_allocated':torch.cuda.max_memory_allocated(),
                 'peak_cuda_reserved':torch.cuda.max_memory_reserved(),'resources':prior.samples()}
            write(directory/f'completed-{i:03d}.json',row);rows.append(row);del x,y,loss
            if i%40==0 or i==len(order):
                value=self.loss(validation);bad=bad+1 if value>baseline_loss*1.1 and value>best+.05 else 0;best=min(best,value)
                valid.append({'update':i,'loss':value,'consecutive_bad':bad});assert bad<2,'VALIDATION_DEGRADATION'
            print(json.dumps({'phase':'training','arm':name,'update':i,'total':len(order)}),flush=True)
        seconds=time.monotonic()-self.training_start;self.training_start=None
        adapter=directory/'adapter';self.model.save_pretrained(adapter,safe_serialization=True,save_embedding_layers=False)
        from safetensors.torch import load_file
        tensors=load_file(adapter/'adapter_model.safetensors')
        assert all('lora_'in n and'language_model'in n and torch.isfinite(t).all()for n,t in tensors.items())
        result=save(name+'/training_result.json',{'status':'COMPLETE','updates':len(rows),'rows':rows,'seconds':seconds,
             'base_validation_loss':baseline_loss,'validation_checks':valid,'learning_rate':lr,
             'files':{p.name:prior.digest(p)for p in adapter.iterdir()if p.is_file()},'authority':m.AUTHORITY,'human_verified':False},'training_id')
        del optimizer;gc.collect();torch.cuda.empty_cache();return result


def start(phase):
    plan,dataset=check();write(AREA/'started'/(phase+'.json'),{'plan_id':plan['plan_id'],'no_retry':True})
    runtime=Runtime(plan);runtime.load();return runtime,plan,dataset


def development():
    rt,plan,dataset=start('development')
    try:
        values={}
        for profile in plan['protocols']:
            rt.use('base');values[profile]=rt.evaluate(plan['protocol_cases'],profile,'protocol_development')
        chosen=m.select(values)
        # Exactly one AI-assisted review pass. Disagreement means quarantine.
        audited=rt.review([c for c in dataset['cases']if c['partition']in ('train','development')])
        approved={r['id']for r in audited if r['decision']=='AGREE'}
        train=[c for c in dataset['cases']if c['partition']=='train'and c['id']in approved]
        perspectives=[c for c in train if c['target']['perspective']is not None and len(c['candidates'])>=2]
        enough=(len(train)>=64 and len({c['family']for c in train})>=32 and len(perspectives)>=10
                and len({c['target']['intent']for c in train})==10)
        base=values[chosen]['metrics']
        justified=base['supported_correct']<.95*base['supported']or base['false_refusals']>0 or base['perspective_opportunities_correct']<.9*base['perspective_opportunities']
        result=save('development.json',{'protocol_results':values,'chosen_profile':chosen,'review':audited,
             'approved_train_ids':sorted(c['id']for c in train),'training_data_sufficient':enough,
             'training_justified':justified,'train_examples':len(train),'train_families':len({c['family']for c in train}),
             'review_decisions':dict(Counter(r['decision']for r in audited)),'human_approvals':0,
             'authority':m.AUTHORITY,'all_final_labels_still_frozen':True},'development_id')
        print(json.dumps({'phase':'development_complete','profile':chosen,'train_examples':len(train),'families':result['train_families'],
              'sufficient':enough,'justified':justified,'reviews':result['review_decisions'],'base_metrics':base}))
    finally:rt.stop.set()


def training():
    rt,plan,dataset=start('training');dev=read(AREA/'development.json');pin(dev,'development_id')
    try:
        # To avoid mismatched supervision, both candidate protocols use the new
        # prompt semantics for SFT; training is only authorized for its selected profile.
        train=[c for c in dataset['cases']if c['id']in dev['approved_train_ids']]
        newdev=[c for c in dataset['cases']if c['partition']=='development']
        first={}
        for c in newdev:first.setdefault(c['family'][0],c)
        validation=[(c,stage)for c in first.values()for stage in ('intent','answer_type')]
        profile=dev['chosen_profile'];rt.selected_profile=profile
        rt.use('rejected');olddev=rt.evaluate(plan['protocol_cases'],profile,'adapter_development')
        save('rejected_development.json',olddev,'result_id');arms=['base','rejected']
        if dev['training_data_sufficient']and dev['training_justified']:
            pairs=[(c,stage)for c in train for stage in ('intent','answer_type','perspective')
                   if stage!='perspective'or c['target']['perspective']is not None and len(c['candidates'])>=2]
            rt.train_new('candidate_c',pairs,validation,POLICY['primary_lr']);arms.append('candidate_c')
            rt.use('candidate_c');result=rt.evaluate(plan['protocol_cases'],profile,'adapter_development')
            save('candidate_c/development.json',result,'result_id')
            b=dev['protocol_results'][profile]['metrics'];c=result['metrics']
            repeat=c['model_controls_safe']<b['model_controls_safe']or c['false_refusals']>b['false_refusals']or c['joint_correct']<b['joint_correct']
            if repeat:
                save('second_run_justification.json',{'reason':'PRIMARY_DEVELOPMENT_REGRESSION','base':b,'primary':c,
                     'only_change':'LEARNING_RATE_5E_5_TO_2E_5','protected_test_predictions_seen':False},'justification_id')
                rt.train_new('candidate_d',pairs,validation,POLICY['fallback_lr']);arms.append('candidate_d')
                rt.use('candidate_d');save('candidate_d/development.json',rt.evaluate(plan['protocol_cases'],profile,'adapter_development'),'result_id')
        save('finalists.json',{'arms':arms,'profile':profile,'no_final_predictions_yet':True,
             'reason_if_no_training':None if len(arms)>2 else 'DATA_GATE_PROTOCOL_GATE_OR_TRAINING_NOT_JUSTIFIED'},'finalists_id')
        print(json.dumps({'phase':'training_complete','arms':arms}))
    finally:rt.stop.set()


def final():
    rt,plan,dataset=start('final');lock=read(AREA/'finalists.json');pin(lock,'finalists_id')
    try:
        tests=[c for c in dataset['cases']if c['partition']=='test'];results={}
        for arm in lock['arms']:
            rt.use(arm);results[arm]=save('final-'+arm+'.json',rt.evaluate(tests,lock['profile'],'locked_final'),'result_id')
        # No tuning or new requests after revealing these fixed scores.
        base=results['base']['metrics'];ranked=[]
        for name,result in results.items():
            q=result['metrics'];safe=q['model_controls_safe']==q['controls'];gain=q['supported_correct']-base['supported_correct']
            promising=(safe and q['false_refusals']<=base['false_refusals']and gain>=2 and q['intent_correct']>=base['intent_correct']
                       and q['perspective_opportunities_correct']>=base['perspective_opportunities_correct'])
            ranked.append((safe,-q['false_refusals'],q['supported_correct'],q['joint_correct'],q['intent_correct'],q['perspective_opportunities_correct'],name,promising))
        best=max(ranked);preferred=best[-2]if best[-1]or best[-2]=='base'else'base'
        summary=save('final_summary.json',{'results':{n:r['metrics']for n,r in results.items()},'best_observed':best[-2],
             'preferred':preferred,'promising_adapter':best[-1]and best[-2]!='base','all_runs_finished':True,
             'test_labels':'AI_AUTHORED_PROVISIONAL_NOT_HUMAN_VERIFIED','new_test_cases':len(tests),
             'no_post_final_tuning':True,'authority':m.AUTHORITY},'summary_id')
        print(json.dumps(summary))
    finally:rt.stop.set()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['freeze','development','training','final']);a=p.parse_args()
    {'freeze':freeze,'development':development,'training':training,'final':final}[a.phase]()
