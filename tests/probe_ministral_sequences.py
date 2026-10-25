"""Three explicit sequence-memory probes, never semantic-label training.

Controls are project-owned exact record-lookup tasks with mechanically verified
targets. All tokens are actual chat content; no padding or token truncation.
No old artifact is written, no checkpoint download or adapter save is possible.
"""
import argparse
from copy import deepcopy
import gc
from importlib.metadata import version
import json
import os
from pathlib import Path
import socket
import threading
import time

import probe_ministral_qlora as old

ROOT = Path(__file__).resolve().parents[1]
AREA = ROOT/'.local_corpus/training_readiness/memory_study'
CHECKPOINT = old.CHECKPOINT
EXPECTED = {128: {'record_id': 'CONTROL-128', 'value': 17, 'enabled': True, 'unit': 'toy_ticks'},
            256: {'record_id': 'CONTROL-256', 'value': 23, 'enabled': False, 'unit': 'toy_ticks'},
            512: {'record_id': 'CONTROL-512', 'value': 31, 'enabled': True, 'unit': 'toy_ticks'}}
POLICY = {'version': 'ministral-sequence-memory-v1', 'length_caps': [128, 256, 512],
          'maximum_forward_attempts': 3, 'maximum_optimizer_steps': 3, 'rank': 8, 'alpha': 16,
          'learning_rate': .0001, 'microbatch': 1, 'gradient_accumulation': 1,
          'seed': 213,
          'quantization': 'NF4_DOUBLE_QUANT_BF16_COMPUTE', 'gradient_checkpointing': True,
          'target_modules': 'LANGUAGE_Q_V_ONLY', 'frozen_cpu': ['VISION', 'PROJECTOR', 'HEAD'],
          'minimum_free_ram_bytes': 3*1024**3, 'minimum_initial_free_vram_bytes': 6*1024**3,
          'maximum_temperature_c': 85, 'maximum_total_seconds': 1200, 'maximum_step_seconds': 240,
          'on_oom': 'STOP_NO_RETRY_NO_SHRINK_SKIP_LARGER_LENGTHS', 'adapter_saved': False,
          'semantic_labels_used': 0, 'inference_requests': 0, 'full_training': False}


def payload(cap, n, detail):
    records = [{'record_id': f'OTHER-{i:02d}', 'value': i+1} for i in range(n)]
    if records and detail:
        records[-1].update(enabled=bool(n % 2))
        if detail > 1: records[-1]['unit'] = 'toy_ticks'
    target = deepcopy(EXPECTED[cap])
    position = 0 if cap == 128 else len(records)//2 if cap == 256 else len(records)
    records.insert(position, target)
    return {'instruction': 'Copy the requested record exactly as JSON. Project-owned technical lookup control.',
            'requested_record_id': target['record_id'], 'records': records, 'schema_version': 1}, target


def validate_control(control):
    cap = control['cap']; p = control['payload']; target = control['expected']
    if cap not in EXPECTED or target != EXPECTED[cap]: raise ValueError('TECHNICAL_TARGET_CHANGED')
    if len({r['record_id'] for r in p['records']}) != len(p['records']): raise ValueError('DUPLICATE_TECHNICAL_RECORD')
    matches = [r for r in p['records'] if r['record_id'] == p['requested_record_id']]
    if matches != [target]: raise ValueError('TECHNICAL_PROJECTION_TARGET_NOT_EXACT')
    if control.get('label_basis') != 'DETERMINISTIC_EXACT_PROJECT_OWNED_RECORD_LOOKUP':
        raise ValueError('NOT_AN_APPROVED_SEMANTIC_TRAINING_LABEL')
    return True


def tokenizers():
    from mistral_common.tokens.tokenizers.mistral import MistralTokenizer
    from mistral_common.protocol.instruct.validator import ValidationMode
    return (MistralTokenizer.from_file(CHECKPOINT/'tekken.json', mode=ValidationMode.finetuning),
            MistralTokenizer.from_file(CHECKPOINT/'tekken.json', mode=ValidationMode.test))


def encode(p, expected, train, prefix):
    from mistral_common.protocol.instruct.request import ChatCompletionRequest
    user = {'role': 'user', 'content': json.dumps(p, sort_keys=True, separators=(',', ':'))}
    assistant = {'role': 'assistant', 'content': json.dumps(expected, sort_keys=True, separators=(',', ':'))}
    ids = train.encode_chat_completion(ChatCompletionRequest.from_openai([user, assistant])).tokens
    pre = prefix.encode_chat_completion(ChatCompletionRequest.from_openai([user])).tokens
    if ids[:len(pre)] != pre or len(ids) <= len(pre): raise ValueError('ASSISTANT_TARGET_MASK_PREFIX_MISMATCH')
    return ids, pre


def controls():
    train, prefix = tokenizers(); results = []
    for cap in POLICY['length_caps']:
        choices = []
        for n in range(45):
            for detail in range(3):
                p, target = payload(cap, n, detail); ids, pre = encode(p, target, train, prefix)
                if len(ids) <= cap:
                    choices.append((len(ids), n, detail, p, target, ids, pre))
        size, _, _, p, target, ids, pre = max(choices, key=lambda x: (x[0], -x[1], -x[2]))
        if cap-size > 12: raise ValueError('CONTROL_TOO_FAR_FROM_REQUESTED_LENGTH')
        control = {'id': f'TECHNICAL-{cap}', 'cap': cap, 'payload': p, 'expected': target,
            'label_basis': 'DETERMINISTIC_EXACT_PROJECT_OWNED_RECORD_LOOKUP',
            'origin': 'PROJECT_OWNED_NONFOOTBALL_TECHNICAL_CONTROL', 'tokens': size,
            'prefix_tokens': len(pre), 'assistant_tokens': size-len(pre),
            'token_ids_sha256': old.hash_object(ids), 'padding_tokens': 0,
            'semantic_training_approval': False}
        validate_control(control); control['control_id'] = old.hash_object(control); results.append(control)
    return results


def freeze():
    AREA.mkdir(parents=True, exist_ok=True)
    if (AREA/'plan.json').exists(): raise RuntimeError('IMMUTABLE_SEQUENCE_PLAN_ALREADY_EXISTS')
    samples = controls(); assets = old.authenticate_assets()
    previous = json.loads((old.AREA/'probe_plan.json').read_text())
    if assets != previous['assets']: raise RuntimeError('STEP213_CHECKPOINT_OR_TOKENIZER_CHANGED')
    packages = {k: version(k) for k in ('torch', 'transformers', 'peft', 'bitsandbytes', 'accelerate', 'mistral-common')}
    if packages != {'torch': '2.9.1+cu128', 'transformers': '5.17.0', 'peft': '0.21.2',
                    'bitsandbytes': '0.50.2', 'accelerate': '1.15.0', 'mistral-common': '1.12.0'}:
        raise RuntimeError('ISOLATED_TRAINING_STACK_CHANGED')
    plan = {'policy': deepcopy(POLICY), 'controls': samples, 'assets': assets, 'packages': packages,
            'previous_probe_report_id': json.loads((old.AREA/'probe_result.json').read_text())['report_id'],
            'implementation_sha256': old.digest(__file__), 'legacy_helper_sha256': old.digest(old.__file__),
            'checkpoint_revision': old.REVISION, 'probes_executed': False}
    plan['plan_id'] = old.hash_object(plan); old.write_new(AREA/'plan.json', plan)
    print(json.dumps({'plan_id': plan['plan_id'], 'controls': [{k: c[k] for k in
        ('id', 'tokens', 'prefix_tokens', 'assistant_tokens', 'padding_tokens')} for c in samples]}))


def reserve_step(path, plan_id, control):
    files = sorted(path.glob('attempt-*.json'))
    if len(files) >= 3: raise RuntimeError('SEQUENCE_PROBE_BUDGET_EXHAUSTED')
    if [p.name for p in files] != [f'attempt-{i:03d}.json' for i in range(1, len(files)+1)]:
        raise RuntimeError('SEQUENCE_LEDGER_GAP')
    if any(json.loads(p.read_text())['control_id'] == control['control_id'] for p in files):
        raise RuntimeError('NO_SEQUENCE_PROBE_RETRY')
    record = {'attempt': len(files)+1, 'plan_id': plan_id, 'control_id': control['control_id'],
              'cap': control['cap'], 'tokens': control['tokens'], 'reserved_before_forward_and_optimizer': True}
    old.write_new(path/f"attempt-{record['attempt']:03d}.json", record)
    return record


def tensor_hash(named):
    import hashlib
    h = hashlib.sha256()
    for name, p in named:
        h.update(name.encode()); h.update(p.detach().float().cpu().numpy().tobytes())
    return h.hexdigest()


def execute():
    import torch
    from transformers import AutoModelForImageTextToText, BitsAndBytesConfig
    from peft import get_peft_model, LoraConfig
    plan = json.loads((AREA/'plan.json').read_text())
    if plan['plan_id'] != old.hash_object({k: v for k, v in plan.items() if k != 'plan_id'}):
        raise RuntimeError('SEQUENCE_PLAN_CHANGED')
    if old.digest(__file__) != plan['implementation_sha256'] or old.digest(old.__file__) != plan['legacy_helper_sha256']:
        raise RuntimeError('SEQUENCE_IMPLEMENTATION_CHANGED')
    if {k: version(k) for k in plan['packages']} != plan['packages']:
        raise RuntimeError('SEQUENCE_TRAINING_STACK_CHANGED')
    if (AREA/'started.json').exists(): raise RuntimeError('NO_SEQUENCE_STUDY_RESTART')
    pre = old.samples()
    if (pre['available_ram_bytes'] < POLICY['minimum_free_ram_bytes'] or
        torch.cuda.mem_get_info()[0] < POLICY['minimum_initial_free_vram_bytes'] or pre['gpu_utilization_percent'] > 10):
        raise RuntimeError('RESOURCE_GATE_UNSAFE_NO_MODEL_LOAD')
    old.write_new(AREA/'started.json', {'plan_id': plan['plan_id'], 'resources': pre})
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    def deny(*a, **k): raise RuntimeError('NO_NETWORK_IN_SEQUENCE_PROBE')
    socket.socket.connect = deny
    start = time.monotonic(); step_started = None; monitor_stop = threading.Event(); telemetry = []
    def watch():
        while not monitor_stop.wait(2):
            r = old.samples(); r['seconds'] = time.monotonic()-start; telemetry.append(r)
            if (r['temperature_c'] >= POLICY['maximum_temperature_c'] or
                r['available_ram_bytes'] < POLICY['minimum_free_ram_bytes'] or
                r['seconds'] > POLICY['maximum_total_seconds'] or
                step_started is not None and time.monotonic()-step_started > POLICY['maximum_step_seconds']):
                old.write_new(AREA/'safety_stop.json', {'reason': 'PREREGISTERED_RESOURCE_STOP', 'resources': r})
                os._exit(79)  # this explicitly owned process only
    threading.Thread(target=watch, daemon=True).start(); rows = []; model = None
    try:
        torch.manual_seed(POLICY['seed'])
        quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4', bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.bfloat16, llm_int8_enable_fp32_cpu_offload=True,
            llm_int8_skip_modules=['lm_head', 'model.vision_tower', 'model.multi_modal_projector'])
        model = AutoModelForImageTextToText.from_pretrained(CHECKPOINT, local_files_only=True, trust_remote_code=False,
            quantization_config=quant, dtype=torch.bfloat16, attn_implementation='sdpa',
            device_map={'model.language_model': 0, 'lm_head': 'cpu', 'model.vision_tower': 'cpu', 'model.multi_modal_projector': 'cpu'})
        for p in model.parameters(): p.requires_grad_(False)
        model.config.use_cache = False
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant': False})
        model.enable_input_require_grads()
        targets = [n for n, _ in model.named_modules() if n.startswith('model.language_model.layers.')
                   and (n.endswith('.self_attn.q_proj') or n.endswith('.self_attn.v_proj'))]
        if len(targets) != 68: raise RuntimeError('LANGUAGE_TARGETS_CHANGED')
        model = get_peft_model(model, LoraConfig(r=8, lora_alpha=16, lora_dropout=0, bias='none',
            target_modules=targets, task_type='CAUSAL_LM'))
        named = [(n, p) for n, p in model.named_parameters() if p.requires_grad]
        if any('language_model' not in n or 'lora_' not in n for n, _ in named):
            raise RuntimeError('FROZEN_BASE_OR_VISION_CHANGED')
        optimizer = torch.optim.AdamW([p for _, p in named], lr=POLICY['learning_rate'])
        train, prefix = tokenizers(); model.train()
        for control in plan['controls']:
            validate_control(control)
            if old.hash_object({k: v for k, v in control.items() if k != 'control_id'}) != control['control_id']:
                raise RuntimeError('TECHNICAL_CONTROL_CHANGED')
            ids, pre = encode(control['payload'], control['expected'], train, prefix)
            if len(ids) != control['tokens'] or old.hash_object(ids) != control['token_ids_sha256']:
                raise RuntimeError('TOKENIZER_OR_CHAT_TEMPLATE_CHANGED')
            step = reserve_step(AREA, plan['plan_id'], control); step_started = time.monotonic()
            row = {'id': control['id'], 'cap': control['cap'], 'tokens': len(ids), 'assistant_tokens': len(ids)-len(pre),
                   'prefix_masked_tokens': len(pre), 'padding_tokens': 0, 'reservation': step['attempt'],
                   'optimizer_state_initialized_before': bool(optimizer.state)}
            torch.cuda.reset_peak_memory_stats(); before = {n: p.detach().cpu().clone() for n, p in named}
            row['adapter_before_sha256'] = tensor_hash(named)
            try:
                batch = torch.tensor([ids], dtype=torch.long, device='cuda'); labels = batch.clone(); labels[:, :len(pre)] = -100
                assert torch.all(labels[:, :len(pre)] == -100) and torch.equal(labels[:, len(pre):], batch[:, len(pre):])
                row['assistant_only_mask_verified'] = True
                loss = model(input_ids=batch, labels=labels, use_cache=False).loss
                if not torch.isfinite(loss): raise RuntimeError('NONFINITE_SEQUENCE_LOSS')
                loss.backward()
                if any(p.grad is not None and not torch.isfinite(p.grad).all() for _, p in named):
                    raise RuntimeError('NONFINITE_SEQUENCE_GRADIENT')
                row['nonzero_gradient_parameters'] = sum(p.grad is not None and bool(p.grad.count_nonzero()) for _, p in named)
                optimizer.step()
                old.write_new(AREA/(control['id']+'-optimizer-completed.json'),
                              {'reservation': step['attempt'], 'control_id': control['control_id'], 'loss': loss.item()})
                optimizer.zero_grad(set_to_none=True)
                row.update(status='PASS', optimizer_steps=1, loss=loss.item(),
                    adapter_delta_squared=sum((p.detach().cpu()-before[n]).float().square().sum().item() for n, p in named),
                    adapter_after_sha256=tensor_hash(named))
                if row['adapter_delta_squared'] <= 0 or row['nonzero_gradient_parameters'] == 0:
                    raise RuntimeError('NO_ACTUAL_SEQUENCE_ADAPTER_UPDATE')
            except torch.OutOfMemoryError:
                row.update(status='CUDA_OOM', optimizer_steps=0)
            row.update(seconds=time.monotonic()-step_started, peak_cuda_allocated=torch.cuda.max_memory_allocated(),
                peak_cuda_reserved=torch.cuda.max_memory_reserved(), resources=old.samples())
            rows.append(row); old.write_new(AREA/(control['id']+'-result.json'), row)
            print(json.dumps({k: row[k] for k in ('id', 'tokens', 'status', 'optimizer_steps', 'peak_cuda_allocated')}), flush=True)
            step_started = None
            if row['status'] != 'PASS': break
            del batch, labels, loss, before
            gc.collect(); torch.cuda.empty_cache()
    except Exception as e:
        old.write_new(AREA/'engineering_failure.json', {'type': type(e).__name__, 'code': str(e)[:200]})
    finally:
        monitor_stop.set()
    report = {'policy': POLICY, 'plan_id': plan['plan_id'], 'rows': rows,
        'optimizer_steps': len(list(AREA.glob('*-optimizer-completed.json'))), 'forward_attempts': len(list(AREA.glob('attempt-*.json'))),
        'maximum_demonstrated_actual_tokens': max([r['tokens'] for r in rows if r['status'] == 'PASS'] or [0]),
        'seconds': time.monotonic()-start, 'telemetry': telemetry,
        'trainable_parameters': sum(p.numel() for _, p in named) if model is not None and 'named' in locals() else None,
        'adapter_saved': False, 'semantic_labels_trained': 0, 'accuracy_evaluated': False,
        'historical_213_optimizer_steps_unchanged': 3, 'inference_requests': 0, 'human_reviews_created': 0}
    report['report_id'] = old.hash_object(report); old.write_new(AREA/'report.json', report)
    print(json.dumps({'report_id': report['report_id'], 'optimizer_steps': report['optimizer_steps'],
                      'maximum_demonstrated_actual_tokens': report['maximum_demonstrated_actual_tokens']}))


if __name__ == '__main__':
    p = argparse.ArgumentParser(); group = p.add_mutually_exclusive_group(required=True)
    group.add_argument('--inspect-controls', action='store_true'); group.add_argument('--freeze-controls', action='store_true')
    group.add_argument('--execute-probes', action='store_true'); args = p.parse_args()
    if args.inspect_controls:
        print(json.dumps([{k: c[k] for k in ('id', 'tokens', 'prefix_tokens', 'assistant_tokens')} for c in controls()]))
    elif args.freeze_controls: freeze()
    else: execute()
