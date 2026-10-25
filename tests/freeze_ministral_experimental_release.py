"""Adapter reload check and frozen gold-free handoff; no model generation.

No evaluator's questions or labels are discovered or read by this command.
"""
import argparse
import json
from pathlib import Path
import time

from tacticscopilot.ai import experimental_predictions as score
import probe_ministral_qlora as prior
import run_ministral_experiment as study

ROOT = Path(__file__).resolve().parents[1]
AREA = ROOT/'.local_corpus/ministral_experimental'
INTERFACES = ('tests/infer_ministral_experimental_pair.py',
              'src/tacticscopilot/ai/experimental_evaluation_interface.py')


def complete():
    plan = study.read(AREA/'plan.json'); study.checked(plan, 'plan_id')
    result = study.read(AREA/'run_result.json'); study.checked(result, 'run_id')
    manifest = study.read(AREA/'adapter_manifest.json'); study.checked(manifest, 'adapter_id')
    assert result['status'] == 'COMPLETE' and result['plan_id'] == plan['plan_id']
    assert result['adapter_id'] == manifest['adapter_id']
    assert study.code() == plan['implementation']
    for name, digest in manifest['files'].items():
        assert Path(name).name == name and prior.digest(AREA/'adapter'/name) == digest
    return plan, result, manifest


def load_only():
    plan, result, manifest = complete()
    from infer_ministral_experimental_pair import GoldFreeRuntime, restore_adapter
    from peft import get_peft_model_state_dict
    from safetensors.torch import load_file
    import torch
    path = AREA/'adapter_load_check-direct-state-v1'; path.mkdir(exist_ok=False)
    runtime = GoldFreeRuntime(plan, path)
    started = time.monotonic()
    try:
        runtime.load()
        restore_adapter(runtime.model, AREA/'adapter')
        actual = get_peft_model_state_dict(runtime.model, adapter_name='default')
        saved = load_file(AREA/'adapter/adapter_model.safetensors')
        assert set(actual) == set(saved) and all(torch.equal(actual[k].detach().cpu(), saved[k]) for k in saved)
        assert all(torch.isfinite(t).all() for t in saved.values())
        assert all('lora_' in k and 'language_model' in k for k in saved)
        nonzero_b = sum(int(torch.count_nonzero(t)) for k, t in saved.items() if 'lora_B' in k)
        assert nonzero_b > 0
        receipt = {'status': 'EXACT_ADAPTER_RELOAD_PASS', 'plan_id': plan['plan_id'], 'run_id': result['run_id'],
            'adapter_id': manifest['adapter_id'], 'tensor_count': len(saved),
            'parameters': sum(t.numel() for t in saved.values()), 'nonzero_lora_b_elements': nonzero_b,
            'seconds': time.monotonic()-started, 'resources': prior.samples(),
            'new_generation_requests': 0, 'new_optimizer_updates': 0,
            'all_saved_tensors_reloaded_exactly': True, 'authority': score.AUTHORITY,
            'human_verified': False, 'production_authorized': False, 'sealed_inputs_accessed': False}
        receipt['receipt_id'] = score.fingerprint(receipt)
        prior.write_new(AREA/'adapter_reload_receipt.json', receipt)
        print(json.dumps(receipt))
    finally:
        runtime.stop.set()


def freeze():
    plan, result, manifest = complete()
    check = study.read(AREA/'adapter_reload_receipt.json'); study.checked(check, 'receipt_id')
    audit = study.read(ROOT/'corpus/ministral_experimental_finetuning_audit.json'); study.checked(audit, 'audit_id')
    assert check['adapter_id'] == manifest['adapter_id'] and check['all_saved_tensors_reloaded_exactly']
    assert audit['run_id'] == result['run_id']
    release = {'version': 'ministral-paired-ai-experimental-release-v1',
        'status': 'FROZEN_PAIRED_EXPERIMENTAL_INFERENCE_ONLY', 'authority': score.AUTHORITY,
        'baseline': audit['baseline'], 'plan_id': plan['plan_id'], 'dataset_id': plan['dataset_id'],
        'run_id': result['run_id'], 'audit_id': audit['audit_id'], 'adapter_id': manifest['adapter_id'],
        'adapter_files': manifest['files'], 'adapter_reload_receipt': check,
        'base_model': audit['model'], 'prompt_id': plan['prompt_id'], 'schema_id': plan['schema_id'],
        'decoding': {k: plan['policy'][k] for k in ('max_new_tokens', 'decoding', 'maximum_sequence_tokens',
            'maximum_generation_seconds', 'seed', 'inference_retries')},
        'executed_implementation': plan['implementation'],
        'external_implementation': {name: prior.digest(ROOT/name) for name in INTERFACES},
        'external_interface_sha256': prior.digest(ROOT/INTERFACES[0]),
        'prediction_heads': ['intent', 'answer_type', 'perspective'], 'scoring_location': 'INDEPENDENT_OWNER_PROCESS_ONLY',
        'paired_base': 'OFFICIAL_BF16_CHECKPOINT_LOADED_NF4_WITH_ADAPTER_DISABLED',
        'paired_adapter': 'IDENTICAL_NF4_BASE_WITH_EXACT_SAVED_LANGUAGE_Q_V_ADAPTER',
        'selection': result['selection'], 'production_authorized': False, 'human_verified': False,
        'provisional_label_authority': 'AI_REVIEWED_NOT_HUMAN_ADJUDICATED',
        'benchmark': 'NOT_ASSESSED', 'human_reviews': 'PENDING',
        'visual_improvement': 'NOT_EVALUATED_TEXT_ONLY', 'independent64_and_original24_accessed': False,
        'original_ollama_gguf_unchanged': True, 'external_restricted_ai_transmission': 'NOT_AUTHORIZED'}
    release['release_id'] = score.fingerprint(release)
    prior.write_new(AREA/'paired_release.json', release)
    prior.write_new(ROOT/'corpus/ministral_experimental_release.json', release)
    print(json.dumps({'release_id': release['release_id'], 'selection': result['selection']}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    g = parser.add_mutually_exclusive_group(required=True)
    g.add_argument('--load-only', action='store_true')
    g.add_argument('--freeze-release', action='store_true')
    args = parser.parse_args()
    load_only() if args.load_only else freeze()
