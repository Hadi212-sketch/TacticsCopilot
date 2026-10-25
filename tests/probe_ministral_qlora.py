"""Explicit isolated, local-only technical probe; never a football training run.

At most three optimizer-step reservations across the primary and sole OOM
fallback. No generation, retries for other errors, adapter saving or deployment.
Run with the isolated training Python, not the integration environment.
"""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
AREA = ROOT/'.local_corpus/ministral_specialization'
CHECKPOINT = AREA/'checkpoint'
REVISION = 'f6fae9795746f63c9be8344932f01275f3c63734'
SHARDS = {
    'model-00001-of-00004.safetensors': '95f4da19c81e6a06d4f0c61cac3dfdd85ef463a7955473dc4c07e570fd2342f9',
    'model-00002-of-00004.safetensors': '18275e4c8413d0ed4b0cb8380fe1fd4faeee34189960fdd92ef5b0d3f4ed1b98',
    'model-00003-of-00004.safetensors': '980d1d3635ae29a6e629e2f7ad589c882eba270c3f66da74da4f8ccb11845687',
    'model-00004-of-00004.safetensors': 'fa80e52af465c5644b18b623eeeebb1d50e47dafbee73816bf26f2473f88d369'}
POLICY = {'version': 'ministral-microprobe-v1', 'checkpoint_revision': REVISION,
          'maximum_optimizer_steps': 3, 'primary': {'sequence': 256, 'rank': 8},
          'oom_fallback_only': {'sequence': 128, 'rank': 4}, 'batch_size': 1,
          'quantization': 'NF4_DOUBLE_QUANT_BF16_COMPUTE', 'vision': 'FROZEN_CPU_NOT_USED',
          'target_modules': 'LANGUAGE_SELF_ATTENTION_Q_AND_V_ONLY',
          'learning_rate': 0.0001, 'seed': 213, 'gradient_checkpointing': True,
          'minimum_free_ram_bytes': 3 * 1024**3, 'minimum_free_vram_bytes': 6 * 1024**3,
          'stop_temperature_c': 85, 'maximum_seconds': 1200,
          'adapter_saved': False, 'inference_requests': 0, 'accuracy_evaluated': False}


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024**2), b''): h.update(block)
    return h.hexdigest()


def hash_object(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False,
                                      allow_nan=False).encode()).hexdigest()


def write_new(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as f:
        json.dump(value, f, indent=2, allow_nan=False); f.write('\n')


class Memory(ctypes.Structure):
    _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [
        (x, ctypes.c_ulonglong) for x in ('total', 'available', 'page_total', 'page_available',
                                        'virtual_total', 'virtual_available', 'extended')]


def available_ram():
    m = Memory(); m.length = ctypes.sizeof(m)
    if os.name != 'nt' or not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
        raise RuntimeError('NATIVE_WINDOWS_MEMORY_GATE_UNAVAILABLE')
    return m.available


def samples():
    raw = subprocess.check_output(['nvidia-smi', '--query-gpu=temperature.gpu,memory.used,memory.total,utilization.gpu',
                                   '--format=csv,noheader,nounits'], text=True).strip().splitlines()[0]
    temp, used, total, util = map(float, raw.split(','))
    return {'temperature_c': temp, 'gpu_used_mib': int(used), 'gpu_total_mib': int(total),
            'gpu_utilization_percent': int(util), 'available_ram_bytes': available_ram()}


def authenticate_assets():
    tree = json.loads((AREA/'bf16_tree.json').read_text())
    receipts = {}
    for name, expected in SHARDS.items():
        item = next(r for r in tree if r['path'] == name)
        p = CHECKPOINT/name
        if not p.is_file() or p.stat().st_size != item['size'] or digest(p) != expected:
            raise RuntimeError('OFFICIAL_CHECKPOINT_HASH_OR_SIZE_MISMATCH')
        receipts[name] = {'bytes': p.stat().st_size, 'sha256': expected}
    for name in ('config.json', 'tekken.json', 'tokenizer.json', 'tokenizer_config.json',
                 'chat_template.jinja', 'model.safetensors.index.json'):
        item = next(r for r in tree if r['path'] == name)
        data = (CHECKPOINT/name).read_bytes()
        blob = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
        expected_lfs = item.get('lfs', {}).get('oid')
        valid = hashlib.sha256(data).hexdigest() == expected_lfs if expected_lfs else blob == item['oid']
        if len(data) != item['size'] or not valid:
            raise RuntimeError('OFFICIAL_METADATA_GIT_BLOB_MISMATCH')
        receipts[name] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    return receipts


def run():
    import torch
    from transformers import AutoModelForImageTextToText, BitsAndBytesConfig
    from mistral_common.tokens.tokenizers.mistral import MistralTokenizer
    from mistral_common.protocol.instruct.validator import ValidationMode
    from mistral_common.protocol.instruct.request import ChatCompletionRequest
    from peft import LoraConfig, get_peft_model
    import socket
    if (AREA/'probe_plan.json').exists() or (AREA/'probe_result.json').exists():
        raise RuntimeError('ONE_PROBE_ONLY_NO_AUTOMATIC_RESTART')
    assets = authenticate_assets()
    pre = samples()
    if pre['available_ram_bytes'] < POLICY['minimum_free_ram_bytes'] or torch.cuda.mem_get_info()[0] < POLICY['minimum_free_vram_bytes']:
        raise RuntimeError('INSUFFICIENT_FREE_MEMORY_BEFORE_PROBE')
    fixture = ROOT/'tests/fixtures/grounded_answer_recovery.json'
    # Prior independently approved, exposed restricted intent controls only.
    # Never use the newly authored REVIEW_REQUIRED semantic labels for training.
    source = subprocess.check_output(['git', 'show', 'b527cd8bdca174dce4d97f281933362d34c9285d:tests/fixtures/grounded_answer_recovery.json'], cwd=ROOT)
    if json.loads(source) != json.loads(fixture.read_bytes()):
        raise RuntimeError('HISTORICAL_PROBE_CONTROLS_CHANGED')
    controls = json.loads(source)['questions'][:3]
    plan = {'policy': POLICY, 'assets': assets, 'implementation_sha256': digest(__file__),
            'controls': {'origin': 'APPROVED_STEP_2_11R_EXPOSED_RESTRICTED_FIXTURE',
                         'commit': 'b527cd8bdca174dce4d97f281933362d34c9285d',
                         'fixture_sha256': digest(fixture), 'ids': [q['id'] for q in controls],
                         'new_semantic_label_approval': False, 'heldout_evaluation': False}, 'pre_resources': pre}
    plan['plan_id'] = hash_object(plan); write_new(AREA/'probe_plan.json', plan)
    os.environ['HF_HUB_OFFLINE'] = '1'; os.environ['TRANSFORMERS_OFFLINE'] = '1'
    def deny(*args, **kwargs): raise RuntimeError('NO_NETWORK_DURING_MICROPROBE')
    socket.socket.connect = deny
    t = MistralTokenizer.from_file(CHECKPOINT/'tekken.json', mode=ValidationMode.finetuning)
    prefix_tokenizer = MistralTokenizer.from_file(CHECKPOINT/'tekken.json', mode=ValidationMode.test)
    started = time.monotonic(); readings = []; stopped = threading.Event()
    def monitor():
        while not stopped.wait(2):
            s = samples(); readings.append(s)
            if (s['temperature_c'] >= POLICY['stop_temperature_c'] or
                s['available_ram_bytes'] < POLICY['minimum_free_ram_bytes'] or
                time.monotonic() - started > POLICY['maximum_seconds']):
                write_new(AREA/'probe_safety_stop.json', {'reason': 'PREREGISTERED_RESOURCE_STOP', 'resources': s})
                os._exit(79)  # only this explicitly owned probe process
    threading.Thread(target=monitor, daemon=True).start()
    steps = []; attempts = []; model = None
    try:
        for index, setting in enumerate((POLICY['primary'], POLICY['oom_fallback_only'])):
            try:
                torch.manual_seed(POLICY['seed']); torch.cuda.reset_peak_memory_stats()
                quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4',
                    bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.bfloat16,
                    llm_int8_enable_fp32_cpu_offload=True,
                    llm_int8_skip_modules=['lm_head', 'model.vision_tower', 'model.multi_modal_projector'])
                model = AutoModelForImageTextToText.from_pretrained(CHECKPOINT, local_files_only=True,
                    trust_remote_code=False, quantization_config=quant, dtype=torch.bfloat16,
                    attn_implementation='sdpa', device_map={'model.language_model': 0,
                        'lm_head': 'cpu', 'model.vision_tower': 'cpu', 'model.multi_modal_projector': 'cpu'})
                # Freeze base weights without prepare_model_for_kbit_training's
                # blanket FP32 upcast of the enormous embedding/head on 8GB.
                for p in model.parameters(): p.requires_grad_(False)
                model.config.use_cache = False
                model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant': False})
                model.enable_input_require_grads()
                targets = [n for n, _ in model.named_modules() if n.startswith('model.language_model.layers.')
                           and (n.endswith('.self_attn.q_proj') or n.endswith('.self_attn.v_proj'))]
                if len(targets) != 68: raise RuntimeError('LANGUAGE_LORA_TARGET_MISMATCH')
                model = get_peft_model(model, LoraConfig(r=setting['rank'], lora_alpha=2*setting['rank'],
                    lora_dropout=0, bias='none', target_modules=targets, task_type='CAUSAL_LM'))
                trainable = [(n, p) for n, p in model.named_parameters() if p.requires_grad]
                if not trainable or any('lora_' not in n or 'language_model' not in n for n, _ in trainable):
                    raise RuntimeError('FROZEN_VISION_OR_BASE_VIOLATION')
                before = {n: p.detach().cpu().clone() for n, p in trainable}
                optimizer = torch.optim.AdamW([p for _, p in trainable], lr=POLICY['learning_rate'])
                model.train()
                for q in controls[len(steps):]:
                    target = json.dumps({'intent': q['intent'], 'panel': q['panel']}, separators=(',', ':'))
                    messages = [{'role': 'user', 'content': q['question']}, {'role': 'assistant', 'content': target}]
                    encoded = t.encode_chat_completion(ChatCompletionRequest.from_openai(messages)).tokens
                    prefix = prefix_tokenizer.encode_chat_completion(ChatCompletionRequest.from_openai(messages[:1])).tokens
                    if encoded[:len(prefix)] != prefix: raise RuntimeError('CHAT_PREFIX_MISMATCH')
                    tokens = torch.tensor([encoded], dtype=torch.long)
                    if tokens.shape[1] > setting['sequence']: raise RuntimeError('PROBE_SAMPLE_TOO_LONG_NO_TRUNCATION')
                    ids = tokens.to('cuda'); labels = ids.clone(); labels[:, :len(prefix)] = -100
                    loss = model(input_ids=ids, labels=labels, use_cache=False).loss
                    if not torch.isfinite(loss): raise RuntimeError('NONFINITE_TRAINING_LOSS')
                    loss.backward()
                    if any(p.grad is not None and not torch.isfinite(p.grad).all() for _, p in trainable):
                        raise RuntimeError('NONFINITE_ADAPTER_GRADIENT')
                    existing = (AREA/'optimizer_steps.jsonl').read_text().splitlines() if (AREA/'optimizer_steps.jsonl').exists() else []
                    if len(existing) >= 3: raise RuntimeError('OPTIMIZER_STEP_BUDGET_EXHAUSTED')
                    with (AREA/'optimizer_steps.jsonl').open('a', encoding='utf-8') as f:
                        f.write(json.dumps({'reservation': len(existing)+1, 'attempt': index, 'plan_id': plan['plan_id']})+'\n'); f.flush(); os.fsync(f.fileno())
                    optimizer.step(); optimizer.zero_grad(set_to_none=True)
                    steps.append({'step': len(steps)+1, 'loss': loss.item(), 'sequence_tokens': ids.shape[1]})
                delta = sum((p.detach().cpu()-before[n]).float().square().sum().item() for n, p in trainable)
                attempts.append({'setting': setting, 'status': 'PASS', 'optimizer_steps': len(steps),
                    'adapter_delta_squared': delta, 'trainable_parameters': sum(p.numel() for _, p in trainable),
                    'vision_and_projector_frozen': True, 'peak_cuda_allocated': torch.cuda.max_memory_allocated(),
                    'peak_cuda_reserved': torch.cuda.max_memory_reserved()})
                if delta <= 0: raise RuntimeError('NO_ADAPTER_UPDATE')
                break
            except torch.OutOfMemoryError:
                attempts.append({'setting': setting, 'status': 'CUDA_OOM', 'optimizer_steps': len(steps)})
                del model; model = None
                import gc
                gc.collect(); torch.cuda.empty_cache()
                if index == 1 or len(steps) >= 3: break
            except Exception as e:
                attempts.append({'setting': setting, 'status': 'BLOCKED', 'error_type': type(e).__name__,
                                 'error_code': str(e)[:250], 'optimizer_steps': len(steps)})
                break  # no retries for API/engineering/compatibility errors
    finally:
        stopped.set()
    report = {'plan_id': plan['plan_id'], 'policy': POLICY, 'attempts': attempts, 'steps': steps,
              'functional_training_validated': bool(attempts and attempts[-1]['status'] == 'PASS' and len(steps) == 3),
              'seconds': time.monotonic()-started, 'resources': readings,
              'adapter_saved': False, 'model_accuracy_evaluated': False, 'inference_requests': 0,
              'human_reviews_created': 0, 'multimodal_training_validated': False}
    report['report_id'] = hash_object(report); write_new(AREA/'probe_result.json', report)
    print(json.dumps({k: report[k] for k in ('report_id', 'functional_training_validated', 'seconds', 'inference_requests')}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--execute-microprobe', action='store_true', required=True)
    parser.parse_args(); run()
