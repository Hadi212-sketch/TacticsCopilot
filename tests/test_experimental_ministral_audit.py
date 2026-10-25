"""Source-free frozen-report checks. No private records, inference or network."""
from collections import Counter
import hashlib
import json
from pathlib import Path

import pytest

from tacticscopilot.ai import experimental_predictions as score

ROOT = Path(__file__).resolve().parents[1]


def reports():
    return [json.loads((ROOT/'corpus'/name).read_text()) for name in
            ('ministral_experimental_finetuning_audit.json', 'ministral_experimental_release.json')]


@pytest.mark.parametrize('position,key', [(0, 'audit_id'), (1, 'release_id')])
def test_public_experimental_fingerprints(position, key):
    value = reports()[position]
    assert value[key] == score.fingerprint({k: v for k, v in value.items() if k != key})


def test_release_binds_completed_run_and_never_authorizes_production():
    audit, release = reports()
    assert release['audit_id'] == audit['audit_id'] and release['run_id'] == audit['run_id']
    assert release['dataset_id'] == audit['dataset_id'] and release['plan_id'] == audit['plan_id']
    assert release['authority'] == audit['authority'] == score.AUTHORITY
    assert not release['human_verified'] and not release['production_authorized']
    assert release['human_reviews'] == 'PENDING' and release['benchmark'] == 'NOT_ASSESSED'


def test_every_candidate_has_an_explicit_experimental_disposition():
    audit, _ = reports(); rows = audit['data']['dispositions']
    assert len(rows) == len({r['example_id'] for r in rows}) == 88
    assert Counter(r['disposition'] for r in rows) == {
        'AI_REVIEWED_EXPERIMENTAL': 76, 'QUARANTINED': 11, 'REJECTED_UPSTREAM': 1}
    assert all(not r['human_approved'] for r in rows)
    assert all(r.get('label_state', 'REVIEW_REQUIRED') == 'REVIEW_REQUIRED' for r in rows)
    assert audit['human_approvals'] == 0


@pytest.mark.parametrize('field', ['source_case_family', 'sequence_family', 'question_family'])
def test_eligible_partition_families_remain_disjoint(field):
    audit, _ = reports(); seen = {}
    for row in audit['data']['dispositions']:
        if row['disposition'] != 'AI_REVIEWED_EXPERIMENTAL':
            continue
        assert row[field] not in seen or seen[row[field]] == row['partition']
        seen[row[field]] = row['partition']
        if row['original_partition'] == 'SUPPLEMENT_REVIEW_ONLY':
            assert row['partition'] == 'provisional_test'
        if row['original_partition'] == 'heldout_candidate':
            assert row['partition'] == 'provisional_test'


def test_quarantines_do_not_get_moved_to_training():
    audit, _ = reports(); rows = {r['example_id']: r for r in audit['data']['dispositions']}
    for prefix in ('SPEC-11-', 'SPEC-15-', 'READINESS-03-'):
        selected = [r for k, r in rows.items() if k.startswith(prefix)]
        assert selected and all(r['disposition'] == 'QUARANTINED' for r in selected)
    assert rows['SPEC-16-1']['disposition'] == 'QUARANTINED'
    assert rows['READINESS-02-0']['disposition'] == 'REJECTED_UPSTREAM'


def test_training_budget_is_one_pass_over_exact_exported_pairs():
    audit, _ = reports()
    assert audit['data']['training_pairs'] == {'intent': 44, 'perspective': 7, 'answer_type': 44}
    assert audit['training']['updates'] == audit['optimizer_reservations'] == 95
    assert audit['training']['epochs'] == 1 and audit['training']['seconds'] < 1800
    assert audit['training']['trainable_parameters'] == 3620864
    assert audit['data']['partitions']['train']['examples'] == 44


def test_full_nonpadding_sequences_have_assistant_targets_within_limit():
    audit, _ = reports(); lengths = audit['data']['pair_lengths']
    assert all(0 < row['target_tokens'] < row['tokens'] <= 512 for row in lengths)
    assert audit['data']['maximum_actual_training_tokens'] <= max(r['tokens'] for r in lengths) <= 512
    assert len({r['pair_id'] for r in lengths}) == len(lengths)


def test_genuine_inference_budget_has_distinct_responses_and_no_retries():
    audit, _ = reports()
    ids = audit['base']['response_record_ids']+audit['adapter']['response_record_ids']
    assert len(ids) == len(set(ids)) == audit['inference_attempts'] == 142
    assert audit['inference_attempts'] <= audit['maximum_inference_attempts'] == 204
    assert audit['automatic_retries'] == 0
    assert len(audit['paired_results']) == 34


def test_invalid_base_output_is_not_credited_as_safe_model_abstention():
    audit, _ = reports(); base = audit['base']
    assert base['structured'] == base['json_syntax_valid'] == 0
    assert base['metrics']['provisional_test']['model_controls_safe'] == 0
    assert 'NO_FACT_OR_PROSE_PUBLICATION' in audit['safety_scope']


def test_format_learning_cannot_override_the_frozen_rejection_rule():
    audit, release = reports()
    base = audit['base']['metrics']['provisional_test']
    adapter = audit['adapter']['metrics']['provisional_test']
    assert adapter['intent_correct'] == 12 and adapter['supported_correct'] == 8
    assert adapter['false_refusals'] == 2 and adapter['perspective_opportunities_correct'] == 4
    assert score.select(base, adapter) == audit['selection'] == release['selection'] == 'EXPERIMENTAL_ADAPTER_REJECTED'


def test_reload_is_an_exact_tensor_check_without_inference_or_training():
    audit, release = reports(); check = release['adapter_reload_receipt']
    assert check['adapter_id'] == audit['adapter_manifest']['adapter_id']
    assert check['tensor_count'] == 136 and check['parameters'] == 3620864
    assert check['new_generation_requests'] == check['new_optimizer_updates'] == 0
    assert check['all_saved_tensors_reloaded_exactly'] and check['nonzero_lora_b_elements'] > 0


@pytest.mark.parametrize('field', ['executed_implementation', 'external_implementation'])
def test_executed_and_external_source_bytes_still_match_release(field):
    _, release = reports()
    for name, digest in release[field].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == digest


def test_preservation_and_sealed_set_status_are_not_model_quality_claims():
    audit, release = reports(); record = audit['preservation']
    assert record['historical_tracked_files_unchanged'] == 259
    assert record['historical_private_files_unchanged'] == 3543
    assert record['corpus']['sources'] == 4 and record['corpus']['original_chunks'] == 87
    assert record['corpus']['mathematical_omissions'] == 80
    assert not audit['independent64_and_original24_accessed'] and not release['independent64_and_original24_accessed']
    assert audit['visual_improvement'] == 'NOT_EVALUATED_TEXT_ONLY'
    assert audit['production_acceptance'] == 'NOT_CLAIMED'
