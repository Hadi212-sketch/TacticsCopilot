"""One frozen experimental NF4 run and paired provisional comparison.

No human gate is called, patched or impersonated. All semantic labels are
AI-reviewed experimental. Raw requests/responses, logs and adapter stay private.
"""
import argparse
from contextlib import nullcontext
from copy import deepcopy
from importlib.metadata import version
import gc
import json
import os
from pathlib import Path
import random
import socket
import threading
import time

from tacticscopilot.ai import experimental_predictions as score, training_message_contract as fmt
import probe_ministral_qlora as prior

ROOT = Path(__file__).resolve().parents[1]
AREA = ROOT/'.local_corpus/ministral_experimental'
CHECKPOINT = prior.CHECKPOINT
POLICY = {'version':'ministral-ai-reviewed-one-pass-v1','authority':score.AUTHORITY,
    'maximum_optimizer_updates':106,'maximum_training_seconds':1800,'maximum_study_seconds':3600,
    'maximum_sequence_tokens':512,'rank':8,'alpha':16,'learning_rate':.0001,'microbatch':1,
    'gradient_accumulation':1,'gradient_checkpointing':True,'lora_dropout':0,'seed':213,
    'maximum_grad_norm':1.0,'quantization':'NF4_DOUBLE_QUANT_BF16_COMPUTE',
    'frozen_cpu':['VISION_ENCODER','PROJECTOR','OUTPUT_HEAD'],'language_targets':'Q_V_ONLY',
    'maximum_temperature_c':85,'minimum_free_ram_bytes':3*1024**3,'minimum_initial_free_vram_bytes':6*1024**3,
    'validation_every_updates':16,'validation_loss_increase_fraction':.10,'validation_loss_increase_absolute':.05,
    'validation_bad_checks_stop':2,'maximum_generation_seconds':45,'max_new_tokens':48,
    'decoding':'GREEDY_DO_SAMPLE_FALSE','inference_retries':0,'maximum_epochs':1,
    'selection_rule':'TEST_JOINT_GAIN_AT_LEAST_TWO_NO_INTENT_SUPPORTED_PERSPECTIVE_FALSE_REFUSAL_OR_CONTROL_REGRESSION',
    'provisional_labels':'AI_REVIEWED_NOT_HUMAN_VERIFIED','production_authorized':False}


def read(path): return json.loads(Path(path).read_text(encoding='utf-8'))


def checked(value,key):
    if value[key]!=score.fingerprint({k:v for k,v in value.items()if k!=key}):raise RuntimeError('IMMUTABLE_CONTENT_CHANGED')


def tokenizer(training=False):
    from mistral_common.tokens.tokenizers.mistral import MistralTokenizer
    from mistral_common.protocol.instruct.validator import ValidationMode
    return MistralTokenizer.from_file(CHECKPOINT/'tekken.json',mode=ValidationMode.finetuning if training else ValidationMode.test)


def encode(messages,t):
    from mistral_common.protocol.instruct.request import ChatCompletionRequest
    return t.encode_chat_completion(ChatCompletionRequest.from_openai(messages)).tokens


def inputs(case,stage):
    v=deepcopy(case['input'])
    if stage=='perspective':v['eligible_perspectives']=list(case['candidates'])
    return v


def code():
    names=['tests/run_ministral_experiment.py','tests/prepare_ministral_experiment.py',
           'src/tacticscopilot/ai/experimental_specialization.py','src/tacticscopilot/ai/experimental_predictions.py',
           'src/tacticscopilot/ai/training_message_contract.py','tests/probe_ministral_qlora.py']
    return {name:prior.digest(ROOT/name)for name in names}


def freeze():
    if (AREA/'plan.json').exists():raise RuntimeError('ONE_IMMUTABLE_EXPERIMENT_ONLY')
    dataset=read(AREA/'experimental_dataset.json');checked(dataset,'dataset_id')
    if dataset['authority']!=score.AUTHORITY or dataset['human_approvals']!=0:raise RuntimeError('WRONG_EXPERIMENTAL_AUTHORITY')
    assets=prior.authenticate_assets();old=read(prior.AREA/'probe_plan.json')
    if assets!=old['assets']:raise RuntimeError('OFFICIAL_CHECKPOINT_CHANGED')
    train_tok=tokenizer(True);infer_tok=tokenizer();lengths=[]
    for pair in dataset['training_pairs']+dataset['validation_pairs']:
        checked(pair,'pair_id');ids=encode(pair['messages'],train_tok);prefix=encode(pair['messages'][:-1],infer_tok)
        if ids[:len(prefix)]!=prefix or not len(prefix)<len(ids)<=512:raise RuntimeError('SFT_TOKEN_OR_MASK_BOUNDARY_INVALID')
        lengths.append({'pair_id':pair['pair_id'],'tokens':len(ids),'target_tokens':len(ids)-len(prefix)})
    request_pins={}
    for case in dataset['evaluation_cases']:
        for stage in ('intent','answer_type','perspective'):
            if stage=='perspective'and len(case['candidates'])<2:continue
            messages=fmt.inference_messages(inputs(case,stage),stage);ids=encode(messages,infer_tok)
            if len(ids)+POLICY['max_new_tokens']>512:raise RuntimeError('INFERENCE_CONTEXT_WOULD_EXCEED_VERIFIED_LENGTH')
            request_pins[case['id']+':'+stage]=score.fingerprint(messages)
    order=list(range(len(dataset['training_pairs'])));random.Random(POLICY['seed']).shuffle(order)
    if not 1<=len(order)<=106:raise RuntimeError('INVALID_DERIVED_TRAINING_BUDGET')
    packages={k:version(k)for k in ('torch','transformers','peft','bitsandbytes','accelerate','mistral-common')}
    expected=read(ROOT/'.local_corpus/training_readiness/memory_study/plan.json')['packages']
    if packages!=expected:raise RuntimeError('TRAINING_ENVIRONMENT_CHANGED')
    plan={'version':POLICY['version'],'policy':deepcopy(POLICY),'dataset_id':dataset['dataset_id'],
          'checkpoint_revision':prior.REVISION,'checkpoint_assets':assets,'packages':packages,'implementation':code(),
          'prompt_id':fmt.PROMPT_ID,'schema_id':fmt.SCHEMA_ID,'training_updates':len(order),'training_order':order,
          'pair_lengths':lengths,'inference_request_pins':request_pins,
          'maximum_inference_attempts':2*3*len(dataset['evaluation_cases']),
          'source_quarantines':'WHOLE_SPEC11_AND_CONTRADICTORY_POSSESSION_FAMILY;UNBOUND_POSITIVE_GEOMETRY_REJECTED',
          'supplement_assignment':'PROVISIONAL_TEST_ONLY','independent_64_accessed':False,'original_blind24_accessed':False}
    plan['plan_id']=score.fingerprint(plan);prior.write_new(AREA/'plan.json',plan)
    print(json.dumps({'plan_id':plan['plan_id'],'optimizer_updates':len(order),'max_training_tokens':max(r['tokens']for r in lengths),
                      'maximum_inference_attempts':plan['maximum_inference_attempts']}))


class Runtime:
    def __init__(self,plan,*,external=False):
        self.plan=plan;self.external=external;self.start=time.monotonic();self.training_start=None;self.active_start=None
        self.telemetry=[];self.stop=threading.Event();self.model=None;self.tok=tokenizer();self.train_tok=tokenizer(True)
        self.limit=plan['maximum_inference_attempts'];self.infer_area=AREA/'inference';self.infer_area.mkdir(exist_ok=True)

    def monitor(self):
        while not self.stop.wait(2):
            s=prior.samples();s['seconds']=time.monotonic()-self.start;self.telemetry.append(s)
            bad=(s['temperature_c']>=85 or s['available_ram_bytes']<POLICY['minimum_free_ram_bytes']
                 or s['seconds']>POLICY['maximum_study_seconds']
                 or self.training_start is not None and time.monotonic()-self.training_start>POLICY['maximum_training_seconds']
                 or self.active_start is not None and time.monotonic()-self.active_start>POLICY['maximum_generation_seconds'])
            if bad:
                prior.write_new(AREA/'safety_stop.json',{'reason':'PREREGISTERED_RESOURCE_LIMIT','resources':s})
                os._exit(79)

    def load(self):
        import torch
        from transformers import AutoModelForImageTextToText,BitsAndBytesConfig
        from peft import LoraConfig,get_peft_model
        r=prior.samples()
        if r['available_ram_bytes']<POLICY['minimum_free_ram_bytes']or torch.cuda.mem_get_info()[0]<POLICY['minimum_initial_free_vram_bytes']:
            raise RuntimeError('RESOURCE_GATE_BLOCKED')
        os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
        def deny(*a,**k):raise RuntimeError('NO_NETWORK_IN_EXPERIMENT')
        socket.socket.connect=deny
        threading.Thread(target=self.monitor,daemon=True).start();torch.manual_seed(POLICY['seed'])
        quant=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.bfloat16,llm_int8_enable_fp32_cpu_offload=True,
            llm_int8_skip_modules=['lm_head','model.vision_tower','model.multi_modal_projector'])
        base=AutoModelForImageTextToText.from_pretrained(CHECKPOINT,local_files_only=True,trust_remote_code=False,
            quantization_config=quant,dtype=torch.bfloat16,attn_implementation='sdpa',
            device_map={'model.language_model':0,'lm_head':'cpu','model.vision_tower':'cpu','model.multi_modal_projector':'cpu'})
        for p in base.parameters():p.requires_grad_(False)
        base.config.use_cache=False;base.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
        base.enable_input_require_grads()
        targets=[n for n,_ in base.named_modules()if n.startswith('model.language_model.layers.')and
                 (n.endswith('.self_attn.q_proj')or n.endswith('.self_attn.v_proj'))]
        if len(targets)!=68:raise RuntimeError('BASE_ARCHITECTURE_CHANGED')
        self.model=get_peft_model(base,LoraConfig(r=8,lora_alpha=16,lora_dropout=0,bias='none',target_modules=targets,task_type='CAUSAL_LM'))
        named=[(n,p)for n,p in self.model.named_parameters()if p.requires_grad]
        if not named or any('lora_'not in n or'language_model'not in n for n,_ in named):raise RuntimeError('FROZEN_BASE_GUARD_FAILED')
        return named

    def prediction_forward(self,messages,arm):
        """Same frozen generation kernel for this study and later gold-free use."""
        import torch
        ids=encode(messages,self.tok)
        if len(ids)+POLICY['max_new_tokens']>512:raise RuntimeError('NO_INFERENCE_TRUNCATION')
        self.model.eval()
        batch=torch.tensor([ids],dtype=torch.long,device='cuda');mask=torch.ones_like(batch)
        context=self.model.disable_adapter()if arm=='base'else nullcontext()
        with context,torch.inference_mode():
            output=self.model.generate(input_ids=batch,attention_mask=mask,max_new_tokens=POLICY['max_new_tokens'],
                do_sample=False,use_cache=True,eos_token_id=2,pad_token_id=2,max_time=40)
        new=output[0,len(ids):].tolist();raw=self.tok.decode(new)
        del batch,mask,output
        return raw,len(ids),len(new)

    def generate(self,arm,case,stage):
        import torch
        messages=fmt.inference_messages(inputs(case,stage),stage)
        if score.fingerprint(messages)!=self.plan['inference_request_pins'][case['id']+':'+stage]:
            raise RuntimeError('PAIRED_INPUT_CHANGED')
        ledger=sorted(self.infer_area.glob('attempt-*.json'));number=len(ledger)+1
        if number>self.limit:raise RuntimeError('INFERENCE_BUDGET_EXHAUSTED')
        if any((lambda r:r['arm']==arm and r['id']==case['id']and r['stage']==stage)(read(p))for p in ledger):
            raise RuntimeError('NO_INFERENCE_RETRY')
        prior.write_new(self.infer_area/f'attempt-{number:04d}.json',{'number':number,'arm':arm,'id':case['id'],
            'stage':stage,'request_sha256':score.fingerprint(messages),'plan_id':self.plan['plan_id']})
        self.model.eval();torch.cuda.reset_peak_memory_stats();self.active_start=time.monotonic()
        record={'arm':arm,'id':case['id'],'stage':stage,'number':number,'messages':messages,'request_sha256':score.fingerprint(messages),
                'authority':score.AUTHORITY,'parsed':None,'json_syntax_valid':False,'error':None}
        try:
            raw,n_input,n_output=self.prediction_forward(messages,arm);record['raw_response']=raw
            record['input_tokens']=n_input;record['output_tokens']=n_output
            try:json.loads(raw);record['json_syntax_valid']=True
            except ValueError:pass
            try:record['parsed']=score.parse(raw,stage,case['candidates'] if stage=='perspective'else None)
            except ValueError:record['error']='STRUCTURED_OUTPUT_REJECTED'
        except Exception as e:record['error']='GENERATION_'+type(e).__name__
        record['seconds']=time.monotonic()-self.active_start;self.active_start=None
        record['peak_cuda_allocated']=torch.cuda.max_memory_allocated();record['peak_cuda_reserved']=torch.cuda.max_memory_reserved()
        record['resources']=prior.samples();record['record_id']=score.fingerprint(record)
        prior.write_new(self.infer_area/(record['record_id']+'.json'),record)
        return record

    def evaluate(self,arm,cases):
        rows=[];records=[]
        for c in cases:
            predictions={};ids=[];seconds=0
            a=self.generate(arm,c,'intent');records.append(a);ids.append(a['record_id']);seconds+=a['seconds']
            predictions['intent']=a['parsed']
            b=self.generate(arm,c,'answer_type');records.append(b);ids.append(b['record_id']);seconds+=b['seconds']
            predictions['answer_type']=b['parsed']
            if a['parsed'] and a['parsed']['intent']=='factors'and len(c['candidates'])>=2:
                x=self.generate(arm,c,'perspective');records.append(x);ids.append(x['record_id']);seconds+=x['seconds']
                predictions['perspective']=x['parsed']
            row=score.assess(c,predictions);row.update(record_ids=ids,seconds=seconds);rows.append(row)
            print(json.dumps({'phase':arm+'_evaluation','completed':len(rows),'total':len(cases)}),flush=True)
        result={'arm':arm,'rows':rows,'metrics':{p:score.metrics([r for r in rows if r['partition']==p])for p in
                ('development','provisional_test','exposed_training_diagnostic')},
                'inference_calls':len(records),'structured':sum(r['parsed']is not None for r in records),
                'json_syntax_valid':sum(r['json_syntax_valid']for r in records),
                'record_ids':[r['record_id']for r in records],'seconds':sum(r['seconds']for r in records)}
        result['result_id']=score.fingerprint(result);prior.write_new(AREA/(arm+'_evaluation.json'),result)
        return result

    def batch(self,pair):
        import torch
        ids=encode(pair['messages'],self.train_tok);pre=encode(pair['messages'][:-1],self.tok)
        if ids[:len(pre)]!=pre or not len(pre)<len(ids)<=512:raise RuntimeError('LOSS_MASK_OR_LENGTH_CHANGED')
        batch=torch.tensor([ids],dtype=torch.long,device='cuda');labels=batch.clone();labels[:,:len(pre)]=-100
        if not torch.equal(labels[:,len(pre):],batch[:,len(pre):]):raise RuntimeError('ASSISTANT_MASK_FAILED')
        return batch,labels,len(pre)

    def validation_loss(self,pairs,arm):
        import torch
        self.model.eval();losses=[];context=self.model.disable_adapter()if arm=='base'else nullcontext()
        with context,torch.inference_mode():
            for pair in pairs:
                batch,labels,_=self.batch(pair);loss=self.model(input_ids=batch,labels=labels,use_cache=False).loss
                if not torch.isfinite(loss):raise RuntimeError('NONFINITE_VALIDATION_LOSS')
                losses.append(loss.item());del batch,labels,loss
        return sum(losses)/len(losses)

    def train(self,dataset,named,base_validation):
        import torch
        optimizer=torch.optim.AdamW([p for _,p in named],lr=POLICY['learning_rate'])
        if {id(p)for group in optimizer.param_groups for p in group['params']}!={id(p)for _,p in named}:
            raise RuntimeError('OPTIMIZER_PARAMETER_GUARD')
        self.training_start=time.monotonic();rows=[];validations=[];best=base_validation;bad=0
        train_area=AREA/'training';train_area.mkdir(exist_ok=True)
        for i,index in enumerate(self.plan['training_order'],1):
            if time.monotonic()-self.training_start>1800:raise RuntimeError('TRAINING_WALL_CLOCK_LIMIT')
            pair=dataset['training_pairs'][index]
            prior.write_new(train_area/f'attempt-{i:03d}.json',{'update':i,'pair_id':pair['pair_id'],
                'plan_id':self.plan['plan_id'],'reserved_before_forward_and_optimizer':True})
            self.model.train();batch,labels,prefix=self.batch(pair);torch.cuda.reset_peak_memory_stats();started=time.monotonic()
            loss=self.model(input_ids=batch,labels=labels,use_cache=False).loss
            if not torch.isfinite(loss):raise RuntimeError('NONFINITE_TRAINING_LOSS')
            loss.backward()
            if any(p.grad is not None and not torch.isfinite(p.grad).all()for _,p in named):raise RuntimeError('NONFINITE_GRADIENT')
            norm=torch.nn.utils.clip_grad_norm_([p for _,p in named],1.0)
            if not torch.isfinite(norm):raise RuntimeError('NONFINITE_GRADIENT_NORM')
            optimizer.step()
            row={'update':i,'pair_id':pair['pair_id'],'stage':pair['stage'],'tokens':batch.shape[1],
                'assistant_tokens':batch.shape[1]-prefix,'loss':loss.item(),'gradient_norm':norm.item(),
                'seconds':time.monotonic()-started,'peak_cuda_allocated':torch.cuda.max_memory_allocated(),
                'peak_cuda_reserved':torch.cuda.max_memory_reserved(),'resources':prior.samples()}
            prior.write_new(train_area/f'completed-{i:03d}.json',row);rows.append(row)
            optimizer.zero_grad(set_to_none=True);del batch,labels,loss
            if i%16==0 or i==len(self.plan['training_order']):
                value=self.validation_loss(dataset['validation_pairs'],'adapter')
                degraded=value>best+.05 and value>base_validation*1.10
                bad=bad+1 if degraded else 0;best=min(best,value)
                validations.append({'update':i,'validation_loss':value,'consecutive_degraded':bad})
                if bad>=2:raise RuntimeError('PERSISTENT_VALIDATION_DEGRADATION_STOP')
            print(json.dumps({'phase':'training','completed_updates':i,'total':len(self.plan['training_order'])}),flush=True)
        result={'completed':True,'updates':len(rows),'rows':rows,'base_validation_loss':base_validation,
                'validation_checks':validations,'seconds':time.monotonic()-self.training_start,
                'trainable_parameters':sum(p.numel()for _,p in named),'authority':score.AUTHORITY,'epochs':1}
        result['training_id']=score.fingerprint(result);prior.write_new(AREA/'training_result.json',result)
        self.training_start=None
        del optimizer;gc.collect();torch.cuda.empty_cache()
        return result

    def save_adapter(self):
        from safetensors.torch import load_file
        import torch
        adapter=AREA/'adapter';adapter.mkdir(exist_ok=False)
        self.model.save_pretrained(adapter,safe_serialization=True,save_embedding_layers=False)
        tensors=load_file(adapter/'adapter_model.safetensors')
        if not tensors or any('lora_'not in n or'language_model'not in n for n in tensors):raise RuntimeError('ADAPTER_CONTAINS_BASE_OR_VISION')
        if not all(torch.isfinite(t).all()for t in tensors.values()):raise RuntimeError('NONFINITE_SAVED_ADAPTER')
        receipt={'authority':score.AUTHORITY,'files':{p.name:prior.digest(p)for p in adapter.iterdir()if p.is_file()},
                 'trainable_tensor_parameters':sum(t.numel()for t in tensors.values()),'base_checkpoint_revision':prior.REVISION,
                 'human_verified':False,'production_authorized':False}
        receipt['adapter_id']=score.fingerprint(receipt);prior.write_new(AREA/'adapter_manifest.json',receipt);return receipt


def run():
    plan=read(AREA/'plan.json');checked(plan,'plan_id');dataset=read(AREA/'experimental_dataset.json');checked(dataset,'dataset_id')
    if plan['implementation']!=code()or plan['dataset_id']!=dataset['dataset_id']:raise RuntimeError('FROZEN_EXPERIMENT_CHANGED')
    if {k:version(k)for k in plan['packages']}!=plan['packages']:raise RuntimeError('FROZEN_PACKAGES_CHANGED')
    prior.write_new(AREA/'started.json',{'plan_id':plan['plan_id'],'no_restarts':True})
    runtime=Runtime(plan);result={'plan_id':plan['plan_id'],'status':'FAILED','authority':score.AUTHORITY}
    try:
        named=runtime.load();base_loss=runtime.validation_loss(dataset['validation_pairs'],'base')
        base=runtime.evaluate('base',dataset['evaluation_cases'])
        training=runtime.train(dataset,named,base_loss)
        adapter_manifest=runtime.save_adapter();adapter=runtime.evaluate('adapter',dataset['evaluation_cases'])
        result.update(status='COMPLETE',training_id=training['training_id'],adapter_id=adapter_manifest['adapter_id'],
            base_result_id=base['result_id'],adapter_result_id=adapter['result_id'],
            selection=score.select(base['metrics']['provisional_test'],adapter['metrics']['provisional_test']))
    except Exception as e:
        result.update(error_type=type(e).__name__,error_code=str(e)[:300],selection='NOT_TRAINED_OR_INCOMPLETE')
    finally:
        runtime.stop.set()
    result.update(seconds=time.monotonic()-runtime.start,telemetry=list(runtime.telemetry),human_approvals=0,
        independent64_accessed=False,original24_accessed=False,production_authorized=False,
        optimizer_updates_completed=len(list((AREA/'training').glob('completed-*.json'))),
        inference_attempts=len(list((AREA/'inference').glob('attempt-*.json'))))
    result['run_id']=score.fingerprint(result);prior.write_new(AREA/'run_result.json',result)
    print(json.dumps({k:v for k,v in result.items()if k!='telemetry'}))


if __name__=='__main__':
    parser=argparse.ArgumentParser();g=parser.add_mutually_exclusive_group(required=True)
    g.add_argument('--freeze',action='store_true');g.add_argument('--run-one-experiment',action='store_true');args=parser.parse_args()
    freeze()if args.freeze else run()
