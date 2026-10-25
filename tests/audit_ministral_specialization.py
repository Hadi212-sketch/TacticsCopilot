"""Offline metadata replay of Step 2.13. Never loads a model or a source passage."""
import argparse
from collections import Counter
import json
from pathlib import Path

from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.local_llm_context import file_hash
from tacticscopilot.ai.specialization_data import validate_dataset, partition_manifest
import probe_ministral_qlora as probe

ROOT = Path(__file__).resolve().parents[1]
AREA = ROOT/'.local_corpus/ministral_specialization'


def read(name):
    return json.loads((AREA/name).read_text(encoding='utf-8-sig'))


def checked(value, key):
    assert value[key] == config_hash({k: v for k, v in value.items() if k != key})


def build():
    plan = read('probe_plan.json'); result = read('probe_result.json'); token = read('token_counts.json')
    preservation = read('preservation.json'); smoke = read('authenticated_smoke.json')
    for value, key in ((plan, 'plan_id'), (result, 'report_id'), (token, 'report_id'),
                       (preservation, 'report_id'), (smoke, 'report_id')): checked(value, key)
    assert result['plan_id'] == plan['plan_id'] and result['policy'] == plan['policy'] == probe.POLICY
    assert file_hash(ROOT/'tests/probe_ministral_qlora.py') == plan['implementation_sha256']
    reservations = [json.loads(x) for x in (AREA/'optimizer_steps.jsonl').read_text().splitlines()]
    assert len(reservations) == len(result['steps']) == 3
    assert [x['reservation'] for x in reservations] == [1, 2, 3]
    assert all(x['plan_id'] == plan['plan_id'] for x in reservations)
    assert result['functional_training_validated'] and len(result['attempts']) == 1
    assert result['attempts'][0]['status'] == 'PASS' and result['attempts'][0]['adapter_delta_squared'] > 0
    assert not result['adapter_saved'] and not result['multimodal_training_validated']
    assert result['inference_requests'] == result['human_reviews_created'] == 0
    assert all(x['compact_fits_without_truncation'] for x in token['rows'])
    examples = json.loads((ROOT/'tests/fixtures/ministral_specialization_candidates.json').read_text())
    split = json.loads((ROOT/'tests/fixtures/ministral_specialization_splits.json').read_text())
    assert partition_manifest(examples, split['assignment']) == split
    dataset = validate_dataset(examples)
    release = json.loads((ROOT/'corpus/elite_model_release.json').read_text())
    checked(release, 'release_id')
    inventory = json.loads((ROOT/'.local_corpus/elite_tournament/installed_inventory.json').read_text())
    locked = next(x for x in inventory if x['id'] == 'G')
    assert locked['tag'] == 'ministral-3:8b-instruct-2512-q4_K_M' and not release['production_adapter_enabled']
    official = read('official_bf16_info.json')
    assert official['sha'] == probe.REVISION and official['card_data']['license'] == 'apache-2.0'
    packages = (AREA/'training_freeze.txt').read_text(encoding='utf-8-sig').splitlines()
    environment = {'version': 'ministral-training-environment-v1', 'python': '3.12.0', 'platform': 'NATIVE_WINDOWS',
        'isolation': '.venv/ministral-specialization', 'integration_environment_modified': False,
        'kernel_preflight': read('kernel_preflight.json'), 'architecture_preflight': read('architecture_preflight.json'),
        'packages': packages, 'hardware': read('hardware_verified.json'),
        'ollama': {'version': '0.40.8', 'changed': False, 'gguf_model': locked},
        'training_checkpoint': {'repository': 'mistralai/Ministral-3-8B-Instruct-2512-BF16',
            'revision': probe.REVISION, 'architecture': 'Mistral3ForConditionalGeneration',
            'text_model_type': 'ministral3', 'vision_encoder': 'Pixtral', 'license': 'Apache-2.0',
            'assets': plan['assets'], 'weight_bytes': sum(plan['assets'][n]['bytes'] for n in probe.SHARDS),
            'official_fp8_repository_revision': read('official_model_info.json')['sha'],
            'gguf_direct_qlora_supported': False},
        'unsloth': {'documentation_consulted': True, 'installed': False,
            'reason': 'STANDARD_TRANSFORMERS_PEFT_BNB_PATH_VALIDATED_WITHOUT_EXTRA_TRITON_XFORMERS_STACK'},
        'wsl': {'existing': True, 'new_installation': False, 'used_for_probe': False}}
    environment['environment_id'] = config_hash(environment)
    telemetry = result['resources']
    audit = {'version': 'step213-ministral-specialization-v1', 'baseline': preservation['baseline'],
        'branch': 'hadi/step-2-13-ministral-specialization', 'historical_release_id': release['release_id'],
        'locked_model': locked['tag'], 'historical_scores': {'intents': [43, 48], 'supported': [30, 36],
            'perspective_opportunities': [13, 16], 'false_refusals': 1, 'host_controls': [12, 12],
            'visual_properties': [368, 460], 'complete_visual_cases': [0, 18]},
        'evidence': smoke, 'tokenization': token, 'original_runtime_prompt_diagnostics': read('original_prompt_diagnostics.json'),
        'dataset': dataset, 'split_manifest_id': split['manifest_id'], 'split_counts': split['counts'],
        'visual_candidates': {'count': 12, 'label_states': {'REVIEW_REQUIRED': 12}, 'new_inference_requests': 0,
            'fixture_sha256': file_hash(ROOT/'tests/fixtures/ministral_specialization_visual.json')},
        'probe': {'plan_id': plan['plan_id'], 'report_id': result['report_id'], 'executed_implementation_sha256': plan['implementation_sha256'],
            'steps': result['steps'], 'attempts': result['attempts'], 'seconds': result['seconds'],
            'peak_gpu_sample_mib': max(x['gpu_used_mib'] for x in telemetry),
            'peak_temperature_c': max(x['temperature_c'] for x in telemetry),
            'minimum_free_ram_bytes': min(x['available_ram_bytes'] for x in telemetry),
            'adapter_saved': False, 'new_accuracy_result': False, 'fallback_used': False,
            'exposed_approved_engineering_controls': 3, 'new_candidate_labels_used': 0,
            'actual_sequence_tokens': [x['sequence_tokens'] for x in result['steps']],
            'pre_execution_instrumentation_correction': 'DECIMAL_DRIVER_TEMPERATURE_HANDLED_BEFORE_PLAN_OR_MODEL_LOAD'},
        'environment_id': environment['environment_id'], 'preservation': preservation,
        'new_ollama_inference_requests': 0, 'new_model_downloads': 0, 'official_training_checkpoint_acquisitions': 1,
        'human_reviews_created': 0, 'benchmark': 'NOT_ASSESSED', 'external_ai_transmission': 'NOT_AUTHORIZED',
        'human_review': 'PENDING', 'scientific_review': 'REVIEW_REQUIRED', 'production_adapter_enabled': False,
        'verdicts': {'compact_evidence': 'PASS', 'training_foundation': 'PARTIAL',
            'text_qlora': 'GO_SHORT_TEXT_FUNCTIONAL_PROBE_ONLY', 'multimodal_training': 'NOT_VALIDATED',
            'step214': 'CONDITIONAL_ON_LABEL_REVIEW_AND_SEQUENCE_MEMORY_BUDGET', 'production': 'BLOCKED'},
        'implementation': {name: file_hash(ROOT/name) for name in (
            'src/tacticscopilot/ai/compact_evidence.py', 'src/tacticscopilot/ai/specialization_data.py',
            'src/tacticscopilot/ai/specialization_visual.py', 'tests/probe_ministral_qlora.py',
            'tests/measure_ministral_context.py', 'tests/smoke_ministral_specialization.py')}}
    audit['audit_id'] = config_hash(audit)
    return environment, audit


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--offline-audit', action='store_true', required=True)
    parser.parse_args()
    environment, audit = build()
    for name, value in [('ministral_training_environment.json', environment), ('ministral_specialization_audit.json', audit)]:
        (ROOT/'corpus'/name).write_text(json.dumps(value, indent=2, ensure_ascii=False)+'\n', encoding='utf-8', newline='\n')
    print(json.dumps({'audit_id': audit['audit_id'], 'environment_id': environment['environment_id'],
                      'optimizer_steps': len(audit['probe']['steps']), 'eligible_new_training_examples': 0,
                      'new_inference_requests': 0}))
