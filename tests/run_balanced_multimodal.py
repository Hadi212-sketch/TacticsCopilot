"""Owned, offline native-HF inference and at most three optimizer probes/arm.

Outputs and image tensors never go to stdout. No retry, model substitution,
automatic truncation, remote inference or production adapter is implemented.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import gc
import hashlib
from importlib.metadata import version
import inspect
import json
import os
from pathlib import Path
import socket
import subprocess
import threading
import time

from prepare_balanced_multimodal import AREA, ROOT, MODELS, read, write_new, seal, digest, fingerprint
from tacticscopilot.ai import balanced_multimodal as b


def check():
    selected=AREA/'probe_plan.json' if (AREA/'probe_plan.json').exists() else AREA/'qualified_plan.json' if (AREA/'qualified_plan.json').exists() else AREA/'efficient_plan.json' if (AREA/'efficient_plan.json').exists() else AREA/'locked_plan.json' if (AREA/'locked_plan.json').exists() else AREA/'execution_plan-final.json' if (AREA/'execution_plan-final.json').exists() else AREA/'execution_plan-cpu.json' if (AREA/'execution_plan-cpu.json').exists() else AREA/'execution_plan.json'
    plan = read(selected if selected.exists() else AREA/'plan.json')
    assert plan['plan_id'] == fingerprint({k:v for k,v in plan.items() if k!='plan_id'}), 'PLAN_FINGERPRINT_CHANGED'
    assert all(digest(ROOT/p)==h for p,h in plan['implementation'].items()), 'SEALED_IMPLEMENTATION_CHANGED'
    cases=read(AREA/'authored_cases.json')
    assert fingerprint(cases)==plan['dataset_sha256'], 'FROZEN_GOLD_CHANGED'
    assert all(fingerprint(c)==plan['case_pins'][c['id']] for c in cases)
    assert digest(AREA/'author.py')==plan['author_sha256']
    return plan,cases


def reserve(plan, alias, phase, cid, request_id, kind='generation'):
    directory=AREA/'ledger'
    directory.mkdir(exist_ok=True)
    rows=[read(p) for p in sorted(directory.glob('attempt-*.json'))]
    assert [r['number'] for r in rows]==list(range(1,len(rows)+1)), 'LEDGER_GAP'
    same=[r for r in rows if r['alias']==alias and r['kind']==kind]
    if any(r['phase']==phase and r['case_id']==cid for r in same):
        raise RuntimeError('NO_AUTOMATIC_RETRY')
    limit=plan['maximum_generation_per_model'] if kind=='generation' else 1 if kind=='kernel_validation' else plan['maximum_optimizer_updates_per_model']
    if len(same)>=limit:
        raise RuntimeError('MODEL_ATTEMPT_BUDGET_EXHAUSTED')
    if kind!='optimizer' and sum(r['kind']!='optimizer' for r in rows)>=plan['maximum_generation_attempts']:
        raise RuntimeError('GLOBAL_ATTEMPT_BUDGET_EXHAUSTED')
    row={'number':len(rows)+1,'alias':alias,'phase':phase,'case_id':cid,'kind':kind,
         'request_id':request_id,'plan_id':plan['plan_id'],'reserved_before_execution':True}
    write_new(directory/f"attempt-{row['number']:04d}.json",row)
    return row


def owned_offline():
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',
                      DO_NOT_TRACK='1',WANDB_DISABLED='true',TOKENIZERS_PARALLELISM='false')
    def deny(*args,**kwargs):
        raise RuntimeError('NO_NETWORK_OR_REMOTE_INFERENCE')
    socket.socket.connect=deny
    socket.create_connection=deny


def efficient_windows_sdpa():
    """Owned-process compatibility shim, not a change to attention mathematics.

    This Windows wheel lacks FlashAttention. Its fused efficient backend cannot
    accept unequal Q/KV head counts. The official Transformers SDPA function
    already contains the exact repeat_kv implementation; select that branch,
    and disallow the quadratic math/cuDNN fallback. No package file is edited.
    """
    import torch
    import transformers.integrations.sdpa_attention as sdpa
    sdpa.use_gqa_in_sdpa=lambda attention_mask,key,value:False
    torch.backends.cuda.enable_flash_sdp(False)
    torch.backends.cuda.enable_math_sdp(False)
    torch.backends.cuda.enable_cudnn_sdp(False)
    torch.backends.cuda.enable_mem_efficient_sdp(True)


def image_paths(plan,case):
    name=case.get('scene_id')
    if name is None:
        return []
    if name not in plan['images']:
        raise ValueError('IMAGE_NOT_IN_TRUSTED_EXPERIMENT_REGISTRY')
    path=AREA/'images'/(name+'.png')
    if digest(path)!=plan['images'][name]['sha256']:
        raise ValueError('SOURCE_IMAGE_BYTES_CHANGED')
    return [path]


def full_packet():
    """Complete project-owned three-event analogue, not invented StatsBomb data."""
    from uuid import uuid5,NAMESPACE_URL
    facts=[]
    import math
    near=(math.dist((46,45),(24,47)), math.dist((48,39),(73,36)), math.dist((48,48),(70,70)))
    actions=('Pass','Ball Receipt','Carry')
    for i,panel in enumerate(('T0','T1','T2')):
        event=str(uuid5(NAMESPACE_URL,'220b-realistic-'+panel))
        rows=[('action',actions[i],None),('pressure_annotation',('TRUE','FALSE','NOT_RECORDED')[i],None),
              ('observed_defender_count',(2,2,2)[i],'visible_marks'),
              ('nearest_observed_defender',near[i],'diagram_units'),
              ('observed_cohort_hull',None,'diagram_units_squared')]
        for j,(kind,value,unit) in enumerate(rows):
            facts.append({'id':f'F{i}{j}','kind':kind,'value':value,'unit':unit,
                          'event':event,'panel':panel,'possession':31,'availability':'AVAILABLE' if value is not None else 'UNAVAILABLE',
                          'unavailable_reason':None if value is not None else 'FEWER_THAN_THREE_DISTINCT_OBSERVED_DEFENDERS',
                          'limitation':'camera-observed synthetic cohort only; not complete-team or causal evidence'})
    return {'origin':'PROJECT_OWNED_SYNTHETIC_NOT_STATSBOMB','selected_panels':['T0','T1','T2'],
            'facts':facts,'relationships':'authenticated synthetic chronology within one stipulated possession',
            'availability':{'frames':[True,True,True],'actor_correspondence':[True,True,True],
                            'continuous_player_identity':False,'whole_team_observed':False},
            'screening':{'strict':'NOT_APPLICABLE_SYNTHETIC','benchmark':'NOT_ASSESSED'},
            'limitations':['Missing annotation is not FALSE.','A geometric proxy is not verified pressure.',
                          'Separate anonymous rows do not establish persistent identities.',
                          'Source-coordinate geometry is not real-world metres.',
                          'Pass endpoints are ball travel; Carry endpoints are limited actor displacement.',
                          'An authentic citation is not proof of semantic entailment.',
                          'No causal evidence is available.','No external source citations are supplied.']}


def technical_cases():
    minimal={'id':'MINIMAL','track':'visual','question':'Read the actual supplied panel label and visible plotted marks.',
             'scene_id':'PROBE','packet':None}
    full={'id':'FULL','track':'combined','scene_id':'FULL-PROBE','packet':full_packet(),
          'question':'Compare the three selected snapshots and provider annotations. Explain what the observed '
                     'defending distributions can support, without tracking people or claiming physical pressure or causes.'}
    return minimal,full


class Runtime:
    def __init__(self,alias):
        self.plan,self.cases=check()
        self.alias=alias
        self.assets=read(AREA/(alias+'-assets.json'))
        assert self.assets['assets_id']==fingerprint({k:v for k,v in self.assets.items() if k!='assets_id'})
        self.path=AREA/'models'/alias
        for name,entry in self.assets['files'].items():
            assert (self.path/name).stat().st_size==entry['bytes']
            if not name.endswith('.safetensors'):
                assert digest(self.path/name)==entry['sha256']
        self.samples=[]
        self.stop=threading.Event()
        self.operation=None
        self.operation_start=0
        self.model=None
        self.processor=None
        self.vision_calls=0

    def resources(self):
        import probe_ministral_qlora as p
        import torch
        raw=subprocess.check_output(['nvidia-smi','--query-gpu=temperature.gpu,memory.used,memory.total,memory.free,utilization.gpu',
                                     '--format=csv,noheader,nounits'],text=True).strip().splitlines()[0]
        temperature,used,total,free,util=map(float,raw.split(','))
        return {'temperature_c':temperature,'gpu_used_mib':int(used),'gpu_total_mib':int(total),
                'gpu_free_mib':int(free),'gpu_utilization_percent':int(util),
                'available_ram_bytes':p.available_ram(),'cuda_allocated_bytes':torch.cuda.memory_allocated(),
                'cuda_reserved_bytes':torch.cuda.memory_reserved()}

    def monitor(self):
        while not self.stop.wait(1):
            sample=self.resources();sample['monotonic']=time.monotonic()
            # Windows reports reserved driver memory separately. Use actual
            # memory.free, never total-used. Release unused allocator cache first.
            if sample['gpu_free_mib']<self.plan['minimum_free_vram_mib'] and sample['cuda_reserved_bytes']-sample['cuda_allocated_bytes']>512*1024**2:
                import torch
                torch.cuda.empty_cache()
                sample['after_cache_release']=self.resources()
                sample.update({k:v for k,v in sample['after_cache_release'].items() if k!='monotonic'})
            self.samples.append(sample)
            timeout=self.plan['maximum_load_seconds'] if self.operation=='load' else self.plan['maximum_request_seconds']
            unsafe=(sample['temperature_c']>=self.plan['stop_temperature_c'] or
                    sample['available_ram_bytes']<self.plan['minimum_free_ram_bytes'] or
                    sample['gpu_free_mib']<self.plan['minimum_free_vram_mib'] or
                    self.operation and time.monotonic()-self.operation_start>timeout)
            if unsafe:
                path=AREA/'stops'/f'{self.alias}-{time.time_ns()}.json'
                write_new(path,{'status':'PREREGISTERED_OWNED_PROCESS_STOP','operation':self.operation,'resources':sample,
                                'operation_seconds':time.monotonic()-self.operation_start,'samples':self.samples,
                                'plan_id':self.plan['plan_id']})
                os._exit(79)

    def load(self):
        owned_offline()
        import torch
        from transformers import AutoProcessor,AutoModelForImageTextToText,BitsAndBytesConfig
        if self.plan.get('attention_compatibility'):
            proof=read(AREA/'attention_equivalence.json')
            assert proof['equivalence_id']==fingerprint({k:v for k,v in proof.items() if k!='equivalence_id'})
            assert proof['status']=='PASS' and proof['equivalence_id']==self.plan['attention_equivalence_id']
            efficient_windows_sdpa()
        start=time.monotonic();before=self.resources()
        assert torch.cuda.is_available() and torch.cuda.get_device_capability()==(8,9)
        if torch.cuda.mem_get_info()[0]<self.plan['minimum_initial_free_vram_bytes'] or before['available_ram_bytes']<8*1024**3:
            raise RuntimeError('UNSAFE_RESOURCE_PREFLIGHT_NO_LOAD')
        self.processor=AutoProcessor.from_pretrained(self.path,local_files_only=True,trust_remote_code=False)
        self.operation='load';self.operation_start=time.monotonic()
        threading.Thread(target=self.monitor,daemon=True).start()
        skip=['lm_head','model.vision_tower','model.multi_modal_projector'] if self.alias=='internvl' else ['lm_head','model.visual']
        quant=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',
                                bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=torch.bfloat16,
                                llm_int8_skip_modules=skip)
        torch.manual_seed(220)
        torch.cuda.reset_peak_memory_stats()
        self.model=AutoModelForImageTextToText.from_pretrained(self.path,local_files_only=True,
                      trust_remote_code=False,use_safetensors=True,dtype=torch.bfloat16,
                      device_map={'':0},quantization_config=quant,attn_implementation='sdpa').eval()
        # One shared pre-final resource fallback. Embedding lookup and the large
        # vocabulary head live on CPU; vision, projector and decoder remain GPU.
        # FP32 CPU matmuls avoid unsupported/slow laptop BF16 CPU arithmetic.
        if self.plan.get('placement',{}).get(self.alias,'CPU_HEAD_EMBEDDING')=='CPU_HEAD_EMBEDDING':
            embedding=self.model.get_input_embeddings()
            head=self.model.get_output_embeddings()
            embedding.to(device='cpu',dtype=torch.float32)
            head.to(device='cpu',dtype=torch.float32)
            def cpu_indices(module,args):return (args[0].to('cpu'),)+args[1:]
            def gpu_embeddings(module,args,output):return output.to(device='cuda',dtype=torch.bfloat16)
            def cpu_head_input(module,args):return (args[0].to(device='cpu',dtype=torch.float32),)+args[1:]
            embedding.register_forward_pre_hook(cpu_indices)
            embedding.register_forward_hook(gpu_embeddings)
            head.register_forward_pre_hook(cpu_head_input)
            torch.cuda.empty_cache()
        quantized=[n for n,m in self.model.named_modules() if type(m).__name__=='Linear4bit']
        if not quantized or any('vision' in n or '.visual.' in n or 'projector' in n for n in quantized):
            raise RuntimeError('QUANTIZATION_COVERAGE_CHANGED')
        vision=[m for n,m in self.model.named_modules() if n in ('model.vision_tower','model.visual')]
        assert len(vision)==1,'NATIVE_VISION_HOOK_UNAVAILABLE'
        def vision_used(*args):self.vision_calls+=1
        vision[0].register_forward_pre_hook(vision_used)
        self.operation=None
        seal(AREA/'loads'/f'{self.alias}-{time.time_ns()}.json',{
            'alias':self.alias,'assets_id':self.assets['assets_id'],'seconds':time.monotonic()-start,
            'processor_class':type(self.processor).__name__,'model_class':type(self.model).__name__,
            'native_module':type(self.model).__module__,'quantized_linear_count':len(quantized),
            'quantized_names_sha256':fingerprint(quantized),'dtype':'bfloat16','attention':'sdpa',
            'device_map_requested':{'':0},
            'device_map_reported':{k:str(v) for k,v in getattr(self.model,'hf_device_map',{}).items()},
            'actual_parameter_devices':sorted({str(p.device) for p in self.model.parameters()}),
            'actual_model_dtype':str(self.model.dtype),
            'actual_embedding_dtype':str(self.model.get_input_embeddings().weight.dtype),
            'actual_head_dtype':str(self.model.get_output_embeddings().weight.dtype),
            'attention_compatibility':self.plan.get('attention_compatibility'),
            'gpu_allocated':torch.cuda.memory_allocated(),'gpu_reserved':torch.cuda.memory_reserved(),
            'peak_allocated':torch.cuda.max_memory_allocated(),'peak_reserved':torch.cuda.max_memory_reserved(),
            'resource_before':before,'resource_after':self.resources(),'samples':self.samples[:],
            'packages':{p:version(p) for p in ('torch','transformers','peft','bitsandbytes','accelerate')},
            'model_implementation_sha256':digest(inspect.getfile(type(self.model))),
            'processor_implementation_sha256':digest(inspect.getfile(type(self.processor))),
            'network_denied':True,'remote_code':False},'load_id')

    def prepare(self,case,complete=None):
        import torch
        paths=image_paths(self.plan,case)
        messages=b.messages(case,paths)
        if case.get('technical'):
            messages[0]['content']='Project-owned technical extraction control. Use the actual image when supplied. Return only the requested minimal JSON object.'
        if complete is not None:
            messages=messages+[{'role':'assistant','content':complete}]
        start=time.monotonic()
        batch=self.processor.apply_chat_template(messages,tokenize=True,
                add_generation_prompt=complete is None,return_dict=True,return_tensors='pt')
        ids=batch['input_ids']
        assert batch['attention_mask'].sum().item()==ids.numel(), 'UNEXPECTED_PADDING'
        tokens=ids.shape[1]
        if tokens>self.plan['maximum_processed_tokens']:
            raise RuntimeError('FULL_PROCESSED_SEQUENCE_EXCEEDS_FROZEN_CAP_NO_TRUNCATION')
        info={'input_tokens':tokens,'pixel_tensor_shapes':{k:list(v.shape) for k,v in batch.items() if hasattr(v,'shape') and k!='input_ids'},
              'preprocessing_seconds':time.monotonic()-start,'image_bytes_sha256':[digest(p) for p in paths],
              'original_dimensions':[self.plan['images'][case['scene_id']]['dimensions']] if paths else [],
              'actual_pixel_tensor_present':any('pixel' in k for k in batch),
              'literal_text_tokens_without_chat_markup':len(self.processor.tokenizer.encode(
                  '\n'.join(m['content'] if isinstance(m['content'],str) else ' '.join(x['text'] for x in m['content'] if x['type']=='text')
                            for m in messages),add_special_tokens=False))}
        token=self.processor.tokenizer.convert_tokens_to_ids('<IMG_CONTEXT>' if self.alias=='internvl' else '<|image_pad|>')
        info['visual_placeholder_tokens']=int((ids==token).sum().item())
        info['other_tokens_including_chat_markup']=tokens-info['visual_placeholder_tokens']
        if paths and (not info['actual_pixel_tensor_present'] or info['visual_placeholder_tokens']<=0):
            raise RuntimeError('NO_REAL_PIXEL_OR_IMAGE_TOKEN_INPUT')
        return messages,batch,info

    def generate(self,case,phase,limit=None):
        import torch
        requested={'case_sha256':fingerprint(case),'phase':phase,'alias':self.alias,
                   'image_registry':self.plan['images'].get(case.get('scene_id')),
                   'generation':self.plan['generation'],'limit_override':limit}
        reservation=reserve(self.plan,self.alias,phase,case['id'],fingerprint(requested))
        start=time.monotonic();sample_start=len(self.samples)
        vision_before=self.vision_calls
        record={**reservation,'request':requested,'raw':None,'parsed':None,'error':None}
        self.operation='generation';self.operation_start=start
        torch.cuda.reset_peak_memory_stats()
        try:
            torch.cuda.empty_cache()
            messages,batch,info=self.prepare(case)
            maximum=limit or self.plan['generation'][case['track']+'_max_new_tokens']
            if info['input_tokens']+maximum>self.plan['maximum_processed_tokens']:
                raise RuntimeError('COMPLETE_INPUT_PLUS_OUTPUT_EXCEEDS_CAP')
            batch={k:v.to('cuda',dtype=torch.bfloat16) if v.is_floating_point() else v.to('cuda')
                   for k,v in batch.items()}
            generation_start=time.monotonic()
            with torch.inference_mode():
                output=self.model.generate(**batch,max_new_tokens=maximum,do_sample=False,num_beams=1,
                                           use_cache=True,logits_to_keep=1)
            torch.cuda.synchronize()
            generated=output[0,info['input_tokens']:].cpu().tolist()
            raw=self.processor.tokenizer.decode(generated,skip_special_tokens=True)
            parsed=None
            try:parsed=b.parse(raw,case['track'])
            except (ValueError,TypeError,KeyError):pass
            record.update(messages=messages,raw=raw,parsed=parsed,token_accounting=info,
                          output_tokens=len(generated),generation_seconds=time.monotonic()-generation_start,
                          output_token_sha256=fingerprint(generated),strict_json_valid=self.strict(raw,case['track']))
            record['vision_forward_calls']=self.vision_calls-vision_before
            if case.get('scene_id') and record['vision_forward_calls']<=0:
                raise RuntimeError('IMAGE_TENSORS_DID_NOT_EXECUTE_VISION_ENCODER')
            del output,batch
        except Exception as exc:
            record['error']={'type':type(exc).__name__,'message':str(exc)[:500]}
        record.update(seconds=time.monotonic()-start,peak_allocated=torch.cuda.max_memory_allocated(),
                      peak_reserved=torch.cuda.max_memory_reserved(),resource_after=self.resources(),samples=self.samples[sample_start:])
        self.operation=None
        record=seal(AREA/'records'/f"{reservation['number']:04d}.json",record,'record_id')
        print(json.dumps({'attempt':reservation['number'],'model':self.alias,'phase':phase,'id':case['id'],
                          'executed':record['error'] is None}),flush=True)
        return record

    @staticmethod
    def strict(raw,track):
        try:
            json.loads(raw,object_pairs_hook=b.unique_object)
            b.parse(raw,track)
            return True
        except (ValueError,TypeError):return False

    def evaluate(self):
        minimal,full=technical_cases()
        controls=(full,) if self.alias in self.plan.get('minimal_previously_completed',[]) else (minimal,full)
        smoke_phase='smoke_efficient' if self.plan.get('attention_compatibility') else 'smoke_locked_contract' if self.plan.get('common_contract_revision') else 'smoke_gpu_only' if self.plan.get('placement',{}).get(self.alias)=='ALL_GPU' else 'smoke_cpu_offload'
        smokes=[self.generate(c,smoke_phase) for c in controls]
        if any(r['error'] for r in smokes):
            seal(AREA/(self.alias+'-screening.json'),{'alias':self.alias,'status':'BLOCKED_FULL_WORKLOAD',
                 'smoke_record_ids':[r['record_id'] for r in smokes]},'screening_id')
            return
        errors=0
        scheduled=[(c,'development') for c in self.cases if c['partition']=='development' and
                   c['id'] in self.plan.get('development_case_ids',[x['id'] for x in self.cases])]
        scheduled += [(c,'evaluation') for c in self.cases if c['partition']=='evaluation']
        scheduled += [(c,'controls') for c in self.plan['controls']]
        scheduled += [(c,'real_diagnostic') for c in self.plan['real_cases']]
        # No semantic/prompt edits or score-dependent finalist exclusion.
        for c,phase in scheduled:
            record=self.generate(c,phase)
            errors=errors+1 if record['error'] else 0
            if errors>=self.plan['maximum_consecutive_execution_errors']:
                seal(AREA/(self.alias+'-screening.json'),{'alias':self.alias,'status':'STOPPED_UNUSABLE',
                     'smoke_record_ids':[r['record_id'] for r in smokes]},'screening_id')
                return
        seal(AREA/(self.alias+'-screening.json'),{'alias':self.alias,'status':'EXECUTED',
             'smoke_record_ids':[r['record_id'] for r in smokes],'final_results_not_tuned':True},'screening_id')


def state_hash(model,predicate=lambda n:True):
    import torch
    h=hashlib.sha256()
    for name,tensor in sorted(model.state_dict().items()):
        if 'lora_' in name or not predicate(name):continue
        h.update(name.encode());h.update(str(tensor.dtype).encode());h.update(str(list(tensor.shape)).encode())
        raw=tensor.detach().contiguous().cpu().reshape(-1).view(torch.uint8).numpy()
        h.update(raw.tobytes())
    return h.hexdigest()


def adapter_hash(model):
    return fingerprint({n:digest_tensor(p) for n,p in model.named_parameters() if 'lora_' in n})


def digest_tensor(tensor):
    import torch
    return hashlib.sha256(tensor.detach().contiguous().cpu().reshape(-1).view(torch.uint8).numpy().tobytes()).hexdigest()


def probe(rt):
    import torch
    from peft import LoraConfig,get_peft_model
    assert read(AREA/(rt.alias+'-screening.json'))['status']=='EXECUTED','FULL_INFERENCE_NOT_VALIDATED'
    model=rt.model
    for p in model.parameters():p.requires_grad_(False)
    language=[n for n,m in model.named_modules() if '.language_model.' in n and '.layers.' in n
              and n.endswith(('.self_attn.q_proj','.self_attn.v_proj'))]
    projectors=[n for n,m in model.named_modules() if isinstance(m,torch.nn.Linear) and
                ('multi_modal_projector' in n or '.visual.merger.' in n or '.visual.deepstack_merger_list.' in n)]
    assert language and projectors,'AUDITED_LANGUAGE_OR_PROJECTOR_TARGETS_UNAVAILABLE'
    assert all('.visual.blocks.' not in n and '.vision_tower.' not in n for n in language+projectors)
    cfg=LoraConfig(r=8,lora_alpha=16,lora_dropout=0,bias='none',target_modules=language+projectors,task_type='CAUSAL_LM')
    model=get_peft_model(model,cfg);rt.model=model
    model.config.use_cache=False
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
    model.enable_input_require_grads()
    base_before=state_hash(model)
    vision_before=state_hash(model,lambda n:'.vision_tower.' in n or '.visual.' in n)
    rows=[];started=time.monotonic()
    minimal,full=technical_cases()
    text_case={'id':'PROBE-TEXT','track':'text','scene_id':None,'packet':full_packet(),'technical':True,
               'question':'Technical lookup only: return the supplied action at T1 as JSON with key action.'}
    single={**minimal,'id':'PROBE-IMAGE','technical':True,'question':'Technical image control: return only the visible label as JSON with key label.'}
    full={**full,'id':'PROBE-FULL','technical':True,'question':'Technical image control: read the middle visible panel label. Return JSON with key label, while retaining the complete selected event context.'}
    controls=[(text_case,'{"action":"Ball Receipt"}'),(single,'{"label":"T1"}'),(full,'{"label":"T1"}')]
    result={'alias':rt.alias,'base_before_sha256':base_before,'vision_before_sha256':vision_before,
            'language_targets':language,'projector_targets':projectors,'steps':rows,'status':'NOT_COMPLETED',
            'full_training':False,'accuracy_improvement_claimed':False,'vision_encoder_trainable':False}
    for index,(case,target) in enumerate(controls,1):
        if time.monotonic()-started>rt.plan['probe']['maximum_seconds']:break
        reservation=reserve(rt.plan,rt.alias,'probe',case['id'],fingerprint({'case':case,'target':target,'index':index}),'optimizer')
        rt.operation='optimizer';rt.operation_start=time.monotonic()
        row={**reservation,'stage':rt.plan['probe']['steps'][index-1],'target':target,'status':'FAILED'}
        start=time.monotonic();torch.cuda.reset_peak_memory_stats()
        try:
            for name,p in model.named_parameters():
                is_language='.language_model.' in name and 'lora_' in name
                is_projector='lora_' in name and not is_language
                p.requires_grad_(is_language or index==3 and is_projector)
            named=[(n,p) for n,p in model.named_parameters() if p.requires_grad]
            assert all('lora_' in n for n,p in named)
            prefix_messages,prefix,pre_info=rt.prepare(case)
            complete_messages,batch,info=rt.prepare(case,target)
            npre=prefix['input_ids'].shape[1];ids=batch['input_ids']
            assert torch.equal(ids[:,:npre],prefix['input_ids']) and npre<ids.shape[1], 'ASSISTANT_MASK_PREFIX_MISMATCH'
            if index>=2:assert info['actual_pixel_tensor_present'] and info['visual_placeholder_tokens']>0
            labels=ids.clone();labels[:,:npre]=-100
            assert labels[:,npre:].numel()>0 and (labels[:,:npre]==-100).all()
            row.update(token_accounting=info,assistant_tokens=int(labels[:,npre:].numel()),
                       assistant_only_mask_verified=True,padding_tokens=0,complete_input_preserved=True)
            batch={k:v.to('cuda',dtype=torch.bfloat16) if v.is_floating_point() else v.to('cuda') for k,v in batch.items()}
            before={n:p.detach().cpu().clone() for n,p in named}
            row['adapter_before_sha256']=adapter_hash(model)
            optimizer=torch.optim.AdamW([p for _,p in named],lr=.00005)
            model.train()
            # Native logits_to_keep avoids allocating vocabulary logits for masked
            # prompt positions. ALL text/image input tokens still enter the model.
            target_count=ids.shape[1]-npre
            with torch.autocast('cuda',dtype=torch.bfloat16):
                vision_calls_before=rt.vision_calls
                output=model(**batch,use_cache=False,logits_to_keep=target_count+1)
                logits=output.logits[:,:-1,:].float()
                truth=batch['input_ids'][:,npre:].to(logits.device)
                assert logits.shape[:2]==truth.shape
                loss=torch.nn.functional.cross_entropy(logits.reshape(-1,logits.shape[-1]),truth.reshape(-1))
            row['vision_forward_calls']=rt.vision_calls-vision_calls_before
            if index>=2:assert row['vision_forward_calls']>0,'TRAINING_DID_NOT_USE_VISION_ENCODER'
            assert torch.isfinite(loss),'NONFINITE_PROBE_LOSS'
            loss.backward()
            assert all(p.grad is None or torch.isfinite(p.grad).all() for _,p in named),'NONFINITE_PROBE_GRADIENT'
            nonzero=[n for n,p in named if p.grad is not None and bool(torch.count_nonzero(p.grad))]
            assert any('.language_model.' in n for n in nonzero),'NO_LANGUAGE_ADAPTER_GRADIENT'
            if index==3:assert any('.language_model.' not in n for n in nonzero),'NO_PROJECTOR_ADAPTER_GRADIENT'
            assert all(p.grad is None for n,p in model.named_parameters() if 'lora_' not in n),'FROZEN_PARAMETER_RECEIVED_GRADIENT'
            grad_norm=float(torch.nn.utils.clip_grad_norm_([p for _,p in named],1.0))
            assert math_isfinite(grad_norm)
            optimizer.step()
            row.update(status='PASS',loss=float(loss.detach()),nonzero_gradient_parameters=nonzero,gradient_norm=grad_norm,
                       delta_squared=sum(float((p.detach().cpu()-before[n]).float().square().sum()) for n,p in named),
                       adapter_after_sha256=adapter_hash(model))
            assert row['delta_squared']>0
            optimizer.zero_grad(set_to_none=True)
            del output,logits,loss,batch,optimizer,before,prefix,labels
            model.eval();gc.collect();torch.cuda.empty_cache()
            if index>=2:
                save_path=AREA/'probes'/rt.alias/f'adapter-step{index}'
                model.save_pretrained(save_path,safe_serialization=True)
                row['saved_adapter_files']={p.name:digest(p) for p in save_path.iterdir() if p.is_file()}
                row['saved_adapter_path']=str(save_path.relative_to(AREA))
        except Exception as exc:
            row['error']={'type':type(exc).__name__,'message':str(exc)[:600]}
        row.update(seconds=time.monotonic()-start,peak_allocated=torch.cuda.max_memory_allocated(),
                   peak_reserved=torch.cuda.max_memory_reserved(),resources=rt.resources())
        rows.append(row);rt.operation=None
        seal(AREA/'probes'/rt.alias/f'step{index}.json',row,'step_id')
        print(json.dumps({'probe':rt.alias,'stage':index,'status':row['status']}),flush=True)
        if row['status']!='PASS':break
    gc.collect();torch.cuda.empty_cache()
    result['base_after_sha256']=state_hash(model)
    result['vision_after_sha256']=state_hash(model,lambda n:'.vision_tower.' in n or '.visual.' in n)
    result['frozen_base_unchanged']=result['base_after_sha256']==base_before
    result['frozen_vision_unchanged']=result['vision_after_sha256']==vision_before
    result['status']='PASS_PENDING_RELOAD' if len(rows)==3 and all(r['status']=='PASS' for r in rows) and result['frozen_base_unchanged'] and result['frozen_vision_unchanged'] else 'FAIL'
    if rows and any('saved_adapter_path' in r for r in rows):
        saved=next(r for r in reversed(rows) if 'saved_adapter_path' in r)
        result['reload_adapter_path']=saved['saved_adapter_path']
        if rows[-1]['status']=='PASS':
            model.eval();model.config.use_cache=True
            for p in model.parameters():p.requires_grad_(False)
            r=rt.generate(single,'before_reload',limit=48)
            result['before_reload_record_id']=r['record_id']
            result['before_reload_output_token_sha256']=r.get('output_token_sha256')
    result['seconds']=time.monotonic()-started
    seal(AREA/(rt.alias+'-probe.json'),result,'probe_id')


def math_isfinite(x):
    import math
    return math.isfinite(x)


def reload_probe(rt):
    from peft import PeftModel
    result=read(AREA/(rt.alias+'-probe.json'))
    path=AREA/result['reload_adapter_path']
    rt.model=PeftModel.from_pretrained(rt.model,path,is_trainable=False,local_files_only=True).eval()
    single=technical_cases()[0]
    single={**single,'id':'PROBE-IMAGE','technical':True,'question':'Technical image control: return only the visible label as JSON with key label.'}
    r=rt.generate(single,'after_reload',limit=48)
    seal(AREA/(rt.alias+'-reload.json'),{
        'alias':rt.alias,'probe_id':result['probe_id'],'record_id':r['record_id'],
        'output_reproduced':r.get('output_token_sha256')==result.get('before_reload_output_token_sha256') and r['error'] is None,
        'fresh_base_load':True,'adapter_files':{p.name:digest(p) for p in path.iterdir() if p.is_file()},
        'adapter_sha256':adapter_hash(rt.model),'new_optimizer_updates':0},'reload_id')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('alias',choices=list(MODELS));parser.add_argument('phase',choices=['evaluate','probe','reload'])
    args=parser.parse_args();rt=Runtime(args.alias)
    try:
        rt.load()
        {'evaluate':rt.evaluate,'probe':lambda:probe(rt),'reload':lambda:reload_probe(rt)}[args.phase]()
    finally:
        rt.stop.set()
