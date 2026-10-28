"""Explicit, local inference-only diagnostics. No optimizer or model endpoint.

Requests and scoring references live separately outside Git. This script never
reads scoring references, private historical experiments or protected packets.
It reuses the historical native loader, processor and syntax-only grammar.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import importlib.util
import json
import threading
import time

from prepare_balanced_multimodal import ROOT, read, write_new, seal, digest, fingerprint
from tacticscopilot.ai import balanced_recovery as policy, multimodal_qualification as schema


def validate_requests(rows):
    if type(rows) is not list or len(rows) != 24:
        raise ValueError('EXACTLY_24_NEW_DIAGNOSTIC_REQUESTS_REQUIRED')
    seen = set()
    for row in rows:
        if type(row) is not dict or set(row) != {'id','group','track','question','packet','scene_id'}:
            raise ValueError('UNEXPECTED_OR_PRIVILEGED_REQUEST_FIELDS')
        if row['id'] in seen or not row['id'].startswith('S114L-'):
            raise ValueError('NEW_UNIQUE_DIAGNOSTIC_IDS_REQUIRED')
        seen.add(row['id'])
        if row['track'] not in ('text','visual','explain') or not isinstance(row['question'],str) or not row['question'].strip():
            raise ValueError('INVALID_DIAGNOSTIC_REQUEST')
        def reject(value):
            if isinstance(value,dict):
                if set(value) & {'gold','expected','target','answer_key'}:
                    raise ValueError('SCORING_REFERENCE_IN_GENERATION_REQUEST')
                for v in value.values(): reject(v)
            elif isinstance(value,list):
                for v in value: reject(v)
        reject(row)
    return rows


def authenticate_files(directory, expected):
    """Expected hashes come from committed host manifests, not the file producer."""
    for name, entry in expected.items():
        if Path(name).name != name:
            raise ValueError('NONLOCAL_ASSET_NAME')
        path = directory/name
        if path.stat().st_size != entry['bytes'] or digest(path) != entry['sha256']:
            raise ValueError('PINNED_ASSET_MISMATCH')


def main(directory, adapter):
    directory = Path(directory)
    if not directory.is_absolute() or directory.name != 'tc114-local':
        raise ValueError('EXPLICIT_NEW_DIAGNOSTIC_ROOT_REQUIRED')
    assert not (directory/'started.json').exists(), 'NO_AUTOMATIC_RUN_RETRY'
    plan = read(directory/'plan.json')
    assert plan['plan_id'] == fingerprint({k:v for k,v in plan.items() if k!='plan_id'})
    for name, expected in plan['implementation'].items():
        assert digest(ROOT/name) == expected, 'FROZEN_IMPLEMENTATION_CHANGED'
    assert digest(directory/'inputs/requests.json') == plan['requests_sha256']
    cases = validate_requests(read(directory/'inputs/requests.json'))
    model = read(ROOT/'corpus/balanced_multimodal_foundation_manifest.json')['models']['qwen']
    expected = model['weight_shards'] | model['tokenizer_template_config_and_license_declaration']
    authenticate_files(directory/'model',expected)
    adapter = Path(adapter)
    historical = read(ROOT/'corpus/balanced_multimodal_recovery_manifest.json')
    for name, expected_hash in historical['selected_adapter_files'].items():
        assert digest(adapter/name)==expected_hash, 'STEP114_ADAPTER_CHANGED'
    assert plan['optimizer_updates_authorized']==0 and plan['maximum_requests']==len(cases)
    assert model['revision']==plan['foundation_revision']
    assert historical['selected_adapter_parameter_sha256']==plan['adapter_parameter_sha256']
    for sid, image in plan['images'].items():
        assert Path(image['file']).name==image['file']
        assert digest(directory/'inputs'/image['file'])==image['sha256']

    import torch
    from peft import PeftModel
    torch.set_num_threads(plan['cpu_threads'])

    # Owned-process historical loader reuse, never the old check/plan/campaign.
    spec = importlib.util.spec_from_file_location('step114_owned_native', ROOT/'tests/run_balanced_multimodal.py')
    native = importlib.util.module_from_spec(spec); spec.loader.exec_module(native)
    native.AREA = directory; native.b = policy
    native.image_paths = lambda p,c: [directory/'inputs'/p['images'][c['scene_id']]['file']] if c.get('scene_id') else []

    class DiagnosticRuntime(native.Runtime):
        def __init__(self):
            self.plan=plan; self.alias='qwen'; self.path=directory/'model'; self.cases=cases
            assets={'repository':model['repository'],'revision':model['revision'],'files':expected}
            self.assets=assets|{'assets_id':fingerprint(assets)}
            self.samples=[]; self.stop=threading.Event(); self.operation=None; self.operation_start=0
            self.model=None; self.processor=None; self.vision_calls=0

    write_new(directory/'started.json',{'plan_id':plan['plan_id'],'no_training':True,'reserved_before_model_load':True})
    runtime=DiagnosticRuntime(); start=time.monotonic(); completed=0
    try:
        # This compatibility shim is reused only after its local synthetic
        # equivalence check has passed and been pinned in this fresh plan.
        runtime.load()
        runtime.operation='load'; runtime.operation_start=time.monotonic()
        runtime.model=PeftModel.from_pretrained(runtime.model,adapter,is_trainable=False,local_files_only=True).eval()
        assert native.adapter_hash(runtime.model)==historical['selected_adapter_parameter_sha256']
        for parameter in runtime.model.parameters(): parameter.requires_grad_(False)
        assert not any(p.requires_grad for p in runtime.model.parameters())
        seal(directory/'receipts/adapter-load.json',{'actual_parameter_sha256':native.adapter_hash(runtime.model),
             'trainable_parameters':0,'optimizer_updates':0,'plan_id':plan['plan_id']},'receipt_id')
        runtime.operation=None
        grammars={}
        for number, case in enumerate(cases,1):
            if time.monotonic()-start>plan['suite_wall_seconds']:
                raise RuntimeError('DIAGNOSTIC_WALL_TIME_EXHAUSTED')
            seal(directory/'receipts'/f'reservation-{number:03}.json',{'plan_id':plan['plan_id'],
                'number':number,'case_id':case['id'],'request_sha256':fingerprint(case),
                'reserved_before_execution':True,'kind':'generation'},'reservation_id')
            runtime.operation='generation'; runtime.operation_start=time.monotonic(); before=runtime.vision_calls
            messages,batch,info=runtime.prepare(case)
            cap=plan['generation'][case['track']]
            assert info['input_tokens']+cap<=plan['maximum_processed_tokens']
            options={}
            if case['track']!='explain':
                if case['track'] not in grammars:
                    grammars[case['track']]=schema.TokenGrammar(runtime.processor.tokenizer,case['track'])
                options['prefix_allowed_tokens_fn']=grammars[case['track']].callback(info['input_tokens'])
            batch={k:v.to('cuda',dtype=torch.bfloat16) if v.is_floating_point() else v.to('cuda') for k,v in batch.items()}
            torch.cuda.reset_peak_memory_stats()
            with torch.inference_mode():
                output=runtime.model.generate(**batch,max_new_tokens=cap,do_sample=False,num_beams=1,
                    use_cache=True,logits_to_keep=1,**options)
            tokens=output[0,info['input_tokens']:].cpu().tolist()
            raw=runtime.processor.tokenizer.decode(tokens,skip_special_tokens=True)
            try: parsed=schema.parse(raw,case['track'])
            except (ValueError,TypeError): parsed=None
            vision=runtime.vision_calls-before
            assert (vision>0)==bool(case.get('scene_id')), 'PIXEL_FORWARD_BINDING'
            row={'case_id':case['id'],'group':case['group'],'track':case['track'],
                'raw':raw,'parsed':parsed,'plan_id':plan['plan_id'],'request_sha256':fingerprint(case),
                'messages_sha256':fingerprint(messages),'output_token_sha256':fingerprint(tokens),
                'output_tokens':len(tokens),'hit_token_cap':len(tokens)>=cap,
                'seconds':time.monotonic()-runtime.operation_start,'processor':info,
                'vision_forward_calls':vision,'resources':runtime.resources(),
                'peak_allocated_bytes':torch.cuda.max_memory_allocated(),
                'peak_reserved_bytes':torch.cuda.max_memory_reserved(),
                'model_output_status':'UNTRUSTED_DRAFT_REVIEW_REQUIRED'}
            seal(directory/'records'/f'{number:03}.json',row,'record_id')
            completed+=1; runtime.operation=None
            del output,batch
            print(json.dumps({'case_id':case['id'],'completed':completed,'parsed':parsed is not None,
                              'vision_used':vision>0,'seconds':row['seconds']}),flush=True)
        seal(directory/'closed.json',{'status':'COMPLETED_ONCE','completed':completed,'plan_id':plan['plan_id'],
             'seconds':time.monotonic()-start,'optimizer_updates':0,'samples':runtime.samples},'closure_id')
    except BaseException as exc:
        if not (directory/'closed.json').exists():
            seal(directory/'closed.json',{'status':'STOPPED_NO_RETRY','error_type':type(exc).__name__,
                'completed':completed,'plan_id':plan['plan_id'],'optimizer_updates':0},'closure_id')
        raise
    finally:
        runtime.stop.set()


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--root',required=True);parser.add_argument('--adapter',required=True)
    args=parser.parse_args(); main(args.root,args.adapter)
