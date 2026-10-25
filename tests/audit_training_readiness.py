"""Read-only historical authentication and source-safe Step 2.14A audit.

All new outputs go to this assignment's namespace. Prior audit files are never
rewritten, including when replaying the approved Step 2.13 metadata builder.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import subprocess

from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.local_llm_context import file_hash
from tacticscopilot.ai.retrieval_index import verify_corpus
from prepare_training_readiness import prepare
from audit_ministral_specialization import build as previous_build
import probe_ministral_sequences as study

ROOT = Path(__file__).resolve().parents[1]
AREA = ROOT/'.local_corpus/training_readiness'
BRANCH = 'hadi/step-2-14a-training-readiness'


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def checked(value, key):
    assert value[key] == config_hash({k: v for k, v in value.items() if k != key})


def heads(raw, remote=True):
    rows = [line.split() for line in raw.splitlines() if line.strip()]
    result = {r[1] if remote else r[0]: r[0] if remote else r[1] for r in rows}
    assert len(rows) == len(result)
    return result


def verify_heads(expected, current, *, remote=True):
    old, new = heads(expected, remote), heads(current, remote)
    own = 'refs/heads/'+BRANCH
    for ref, digest in old.items():
        if ref != own: assert new.get(ref) == digest, 'HISTORICAL_BRANCH_CHANGED'
    assert set(new)-set(old) <= {own}, 'UNEXPECTED_BRANCH_ADDED'
    return len([r for r in old if r != own])


def preservation():
    before = read(AREA/'before.json')
    assert all(file_hash(ROOT/k) == v for k, v in before['tracked'].items())
    assert all(file_hash(ROOT/'.local_corpus'/k) == v for k, v in before['private'].items())
    remote = subprocess.check_output(['git', 'ls-remote', '--heads', 'origin'], cwd=ROOT, text=True)
    local = subprocess.check_output(['git', 'for-each-ref', '--format=%(refname) %(objectname)', 'refs/heads'], cwd=ROOT, text=True)
    remote_count = verify_heads(before['remote_heads'], remote)
    local_count = verify_heads(before['local_heads'], local, remote=False)
    # Pure replay; do not invoke the older command that saves into old storage.
    environment, previous = previous_build()
    assert environment == read(ROOT/'corpus/ministral_training_environment.json')
    assert previous == read(ROOT/'corpus/ministral_specialization_audit.json')
    chunks, binding = verify_corpus(ROOT)
    assert len(chunks) == 87 and len(binding['sources']) == 4
    omitted = sum(s['counts']['quarantined_research_paragraphs'] for s in binding['sources'])
    assert omitted == 80
    record = {'baseline': before['baseline'], 'historical_tracked_files_unchanged': len(before['tracked']),
        'historical_private_files_unchanged': len(before['private']), 'historical_remote_heads_unchanged': remote_count,
        'historical_local_heads_unchanged': local_count, 'prior_audit_id': previous['audit_id'],
        'prior_optimizer_steps_unchanged': 3, 'corpus': {'sources': 4, 'chunks': 87, 'omissions': omitted,
            'binding_sha256': config_hash(binding)}, 'human_reviews_created': 0, 'sealed_packet_accessed': False}
    record['preservation_id'] = config_hash(record)
    (AREA/'preservation.json').write_text(json.dumps(record, indent=2)+'\n', encoding='utf-8', newline='\n')
    return record


def build(preserved):
    package, supplement = prepare()
    assert package == read(ROOT/'corpus/ministral_label_review_package.json')
    assert supplement == read(ROOT/'tests/fixtures/ministral_readiness_supplement.json')
    plan = read(study.AREA/'plan.json'); memory = read(study.AREA/'report.json')
    checked(plan, 'plan_id'); checked(memory, 'report_id')
    assert plan['implementation_sha256'] == file_hash(ROOT/'tests/probe_ministral_sequences.py')
    assert memory['plan_id'] == plan['plan_id'] and plan['policy'] == memory['policy'] == study.POLICY
    attempts = [read(p) for p in sorted(study.AREA.glob('attempt-*.json'))]
    completed = [read(p) for p in sorted(study.AREA.glob('*-optimizer-completed.json'))]
    assert len(attempts) == memory['forward_attempts'] <= 3
    assert len(completed) == memory['optimizer_steps'] <= 3
    assert [r['attempt'] for r in attempts] == list(range(1, len(attempts)+1))
    assert all(r['reserved_before_forward_and_optimizer'] and r['plan_id'] == plan['plan_id'] for r in attempts)
    for row in memory['rows']:
        control = next(c for c in plan['controls'] if c['id'] == row['id'])
        study.validate_control(control)
        assert row['tokens'] == control['tokens'] and row['tokens'] == row['prefix_masked_tokens']+row['assistant_tokens']
        assert row['padding_tokens'] == 0 and row['assistant_only_mask_verified']
        if row['status'] == 'PASS':
            assert row['adapter_before_sha256'] != row['adapter_after_sha256'] and row['adapter_delta_squared'] > 0
            assert row['nonzero_gradient_parameters'] > 0 and math.isfinite(row['loss'])
            assert row['optimizer_steps'] == 1
    assert not memory['adapter_saved'] and memory['semantic_labels_trained'] == memory['inference_requests'] == 0
    resources = memory['telemetry']+[r['resources'] for r in memory['rows']]
    report = {'version': 'step214a-training-readiness-v1', 'baseline': preserved['baseline'], 'branch': BRANCH,
        'locked_model': 'ministral-3:8b-instruct-2512-q4_K_M', 'review_package_id': package['package_id'],
        'original_candidate_labels': {'REVIEW_REQUIRED': 80, 'VERIFIED_LABEL': 0, 'REJECTED_INVALID': 0},
        'supplement_candidate_labels': {'REVIEW_REQUIRED': 8, 'VERIFIED_LABEL': 0, 'REJECTED_INVALID': 0},
        'candidate_decisions_not_approvals': package['candidate_decisions_not_approvals'],
        'priority_correction_ids': [r['example_id'] for r in package['records'] if r['candidate_decision'] == 'CORRECT'],
        'runtime_label_compatibility': {
            'unresolved_intent_examples': [r['example_id'] for r in package['records']
                if r['runtime_label_review_proposal']['single_intent_proposal'] is None],
            'unsupported_selected_perspective_examples': [r['example_id'] for r in package['records']
                if not r['runtime_label_review_proposal']['selected_perspective_supported']],
            'automatic_semantic_label_conversion': False,
            'runtime_training_export_requires_independent_human_review': True},
        'quality': package['quality'], 'original_partition_unchanged': True,
        'usable_training_pairs': {'intent': 0, 'perspective': 0, 'answer_type': 0},
        'supplement': {'examples': 8, 'scenario_families': 4, 'partition': 'UNASSIGNED_REVIEW_ONLY'},
        'independent_evaluation': {'status': 'PENDING', 'actual_submissions': 0, 'independent_gold_labels': 0,
            'minimum_questions': 60, 'minimum_perspectives': 16, 'same_author_data_not_independent': True,
            'host_authenticates_actual_human_identities_and_receipts': True},
        'memory': {'plan_id': plan['plan_id'], 'report_id': memory['report_id'],
            'checkpoint_revision': plan['checkpoint_revision'], 'packages': plan['packages'],
            'checkpoint_assets': plan['assets'], 'executed_implementation_sha256': plan['implementation_sha256'],
            'policy': plan['policy'], 'rows': memory['rows'], 'new_optimizer_steps': memory['optimizer_steps'],
            'attempts': memory['forward_attempts'], 'maximum_demonstrated_actual_tokens': memory['maximum_demonstrated_actual_tokens'],
            'seconds': memory['seconds'], 'peak_sampled_gpu_mib': max(r['gpu_used_mib'] for r in resources),
            'peak_sampled_temperature_c': max(r['temperature_c'] for r in resources),
            'minimum_sampled_available_ram_bytes': min(r['available_ram_bytes'] for r in resources),
            'semantic_label_training': False, 'model_accuracy_evaluated': False, 'adapter_saved': False},
        'preservation': preserved, 'downloads': 0, 'new_inference_requests': 0, 'human_reviews_created': 0,
        'benchmark': 'NOT_ASSESSED', 'external_ai_transmission': 'NOT_AUTHORIZED', 'production_acceptance': 'BLOCKED',
        'step214b_readiness': 'CONDITIONAL_ON_INDEPENDENT_LABELS_AND_EVALUATION', 'full_fine_tuning_executed': False,
        'implementation': {n: file_hash(ROOT/n) for n in ('src/tacticscopilot/ai/label_review.py',
            'src/tacticscopilot/ai/evaluation_governance.py', 'tests/probe_ministral_sequences.py',
            'tests/prepare_training_readiness.py', 'tests/measure_readiness_candidates.py',
            'src/tacticscopilot/ai/training_message_contract.py')}}
    tokens = read(AREA/'candidate_token_measurements.json'); checked(tokens, 'measurement_id')
    assert tokens['review_package_id'] == package['package_id'] and tokens['approved_stage_pairs'] == 0
    report['candidate_token_measurements'] = tokens
    report['step214b_plan_id'] = config_hash(read(ROOT/'corpus/ministral_step214b_plan.json'))
    report['audit_id'] = config_hash(report)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--verify-preservation', action='store_true')
    parser.add_argument('--offline-audit', action='store_true'); args = parser.parse_args()
    assert args.verify_preservation != args.offline_audit
    if args.verify_preservation:
        result = preservation(); print(json.dumps(result))
    else:
        result = build(read(AREA/'preservation.json'))
        (ROOT/'corpus/ministral_training_readiness_audit.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8', newline='\n')
        print(json.dumps({'audit_id': result['audit_id'], 'approved_labels': 0,
                          'maximum_actual_tokens': result['memory']['maximum_demonstrated_actual_tokens']}))
