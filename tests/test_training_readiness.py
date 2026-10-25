"""Source-free offline controls. Test identities/receipts are invented fixtures."""
from copy import deepcopy
import json
from pathlib import Path
import socket

import pytest

from tacticscopilot.ai import label_review as r, evaluation_governance as g
from tacticscopilot.ai import training_message_contract as formatting
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.specialization_data import eligible_for_training
from prepare_training_readiness import prepare, supplement
from audit_training_readiness import verify_heads
import probe_ministral_sequences as memory

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def no(*a, **kw): raise AssertionError('NO_NETWORK_OR_TRAINING_IN_UNIT_TESTS')
    monkeypatch.setattr(socket.socket, 'connect', no)
    monkeypatch.setattr(memory, 'execute', no)


def originals():
    return json.loads((ROOT/'tests/fixtures/ministral_specialization_candidates.json').read_text())


def submission(e):
    s = {'version': r.VERSION, 'example_id': e['example_id'], 'example_sha256': config_hash(e),
         'decision': 'ACCEPT', 'reviewer_identity': 'TEST_REVIEWER', 'review_receipt': 'a'*64,
         'independence_confirmed': True, 'reason': 'Synthetic test only; not a real human approval.', 'corrected_example': None,
         'runtime_target': {'intent': r.runtime_proposal(e)['single_intent_proposal'],
                            'perspective': e['target']['selected_perspective'], 'answer_type': e['target']['answer_type']}}
    registry = {'TEST_REVIEWER': {'kind': 'INDEPENDENT_HUMAN', 'authorized': True}}
    pins = {'a'*64: config_hash({k: v for k, v in s.items() if k != 'review_receipt'})}
    return s, registry, pins


def test_all_originals_preserved_in_review_package():
    package, extra = prepare()
    assert package == json.loads((ROOT/'corpus/ministral_label_review_package.json').read_text())
    assert len(package['records']) == 88 and len(extra) == 8
    assert [x['snapshot'] for x in package['records'][:80]] == originals()
    assert package['original_dataset_id'] == '040d83c2f3d1831f3b3ec20e91717aaa50397a4100bfd05336d785d53a7ed98d'
    for record in package['records']:
        e = record['snapshot']; assert record['example_sha256'] == config_hash(e)
        assert e['label_state'] == record['label_state'] == 'REVIEW_REQUIRED'
        assert record['independent_review']['decision'] is None
        assert record['independent_review']['reviewer_identity'] is None
        assert record['independent_review']['review_receipt'] is None
        assert record['human_review_status'] == 'NOT_PERFORMED' and not eligible_for_training(e)


def test_quality_does_not_count_pairs_as_independent_scenarios():
    p, _ = prepare(); q = p['quality']
    assert q['effective_source_case_families'] == q['distinct_evidence_packets'] == 20
    assert q['partitions']['train']['examples'] == 48
    assert q['partitions']['train']['source_case_families'] == 12
    assert q['partitions']['train']['candidate_perspective_pairs'] == 10
    assert q['partitions']['train']['independently_approved_pairs'] == 0
    assert q['exact_question_duplicates'] == 0


def test_temporal_and_action_binding_questions_are_flagged():
    p, _ = prepare(); records = {x['example_id']: x for x in p['records']}
    assert 'TEMPORAL_LANGUAGE_CONFLICTS_WITH_ASSIGNED_PANELS' in records['SPEC-15-1']['machine_flags']
    assert 'ACTION_SPECIFIC_OUTCOME_IDENTITY_INCOMPLETE' in records['SPEC-15-0']['machine_flags']
    assert 'SHAPE_TARGET_WITHOUT_SPATIAL_EVIDENCE' in records['SPEC-15-2']['machine_flags']
    assert 'PASS_ACTION_BINDING_NOT_EXPLICIT_IN_TOY_RECORD' in records['SPEC-16-0']['machine_flags']
    assert all(records[x]['candidate_decision'] == 'CORRECT' for x in ('SPEC-15-0', 'SPEC-15-1', 'SPEC-15-2', 'SPEC-16-0'))
    assert 'PERSPECTIVE_NOT_IN_FROZEN_CONTROLLER_VOCABULARY' in records['SPEC-06-1']['machine_flags']


def test_supplement_is_small_differentiated_and_unassigned():
    p, extra = prepare()
    assert len({e['provenance']['case_family'] for e in extra}) == 4
    assert all(x['partition'] == 'SUPPLEMENT_REVIEW_ONLY' for x in p['records'][80:])
    mixed = extra[0]
    assert [f['value'] for f in mixed['evidence']] == [True, False, None]
    assert mixed['panels'] == ['T0', 'T1', 'T2']


@pytest.mark.parametrize('defect', ['no_registry', 'no_receipt', 'self_authored', 'machine_reviewer', 'changed_target', 'unknown_field', 'no_independence'])
def test_no_self_or_fabricated_review_authority(defect):
    e = deepcopy(originals()[0]); s, registry, pins = submission(e)
    if defect == 'no_registry': registry = {}
    if defect == 'no_receipt': pins = {}
    if defect == 'self_authored': e['provenance']['author'] = 'TEST_REVIEWER'; s['example_sha256'] = config_hash(e)
    if defect == 'machine_reviewer': registry['TEST_REVIEWER']['kind'] = 'MODEL'
    if defect == 'changed_target': e['target']['intent'] = 'shape'
    if defect == 'unknown_field': s['auto_approve'] = True
    if defect == 'no_independence': s['independence_confirmed'] = False
    with pytest.raises(ValueError): r.validate_submission(s, e, reviewer_registry=registry, receipt_registry=pins)


def test_authenticated_test_submission_does_not_promote_or_mutate_label():
    e = originals()[0]; before = deepcopy(e); s, people, pins = submission(e)
    result = r.validate_submission(s, e, reviewer_registry=people, receipt_registry=pins)
    assert e == before and result['label_state'] == 'REVIEW_REQUIRED' and not result['original_example_mutated']


@pytest.mark.parametrize('decision', ['CORRECT', 'REJECT'])
def test_correction_and_rejection_are_explicit_separate_submissions(decision):
    e = originals()[0]; s, people, _ = submission(e); s['decision'] = decision
    if decision == 'CORRECT':
        s['corrected_example'] = deepcopy(e); s['corrected_example']['question'] += ' Use only the recorded flag.'
    else: s['runtime_target'] = None
    pins = {'a'*64: config_hash({k: v for k, v in s.items() if k != 'review_receipt'})}
    assert r.validate_submission(s, e, reviewer_registry=people, receipt_registry=pins)['decision'] == decision
    assert e['label_state'] == 'REVIEW_REQUIRED'


def evaluation_fixture():
    # These are synthetic test doubles, not submitted independent evaluation data.
    base = originals()[1]; entries = []; pins = {}; people = {
        'TEST_AUTHOR': {'kind': 'INDEPENDENT_HUMAN', 'authorized': True},
        'TEST_REVIEWER': {'kind': 'INDEPENDENT_HUMAN', 'authorized': True}}
    for i in range(60):
        e = deepcopy(base); e['example_id'] = f'TEST-EVAL-{i}'
        e['question'] = f'Independent test-double archive object {i}: inspect this controlled record.'
        e['provenance'].update(author='TEST_AUTHOR', case_family=f'test-case-{i}',
            sequence_family=f'test-sequence-{i}', question_family=f'test-question-{i}')
        if i >= 48:
            e['target'].update(intent='unsupported', answerable=False, answer_type='REFUSE_UNSUPPORTED', selected_perspective=None)
        s, _, _ = submission(e); s['review_receipt'] = f'{i+1:064x}'
        if i >= 48: s['runtime_target']['intent'] = 'refuse'
        pins[s['review_receipt']] = config_hash({k: v for k, v in s.items() if k != 'review_receipt'})
        aid = f'{i+1001:064x}'
        pins[aid] = config_hash({'example_sha256': config_hash(e), 'author_id': 'TEST_AUTHOR', 'role': 'AUTHOR'})
        entries.append({'example': e, 'authorship': {'author_id': 'TEST_AUTHOR', 'authorship_receipt': aid},
                        'review_submission': s, 'truth_basis': 'DETERMINISTIC_ENGINEERING_CONTROL'})
    config = {'checkpoint_revision': memory.old.REVISION, 'tokenizer_sha256': g.TOKENIZER_SHA256, 'prompt_sha256': formatting.PROMPT_ID,
              'schema_sha256': formatting.SCHEMA_ID, 'host_sha256': 'e'*64, 'quantization': 'NF4_DOUBLE_QUANT_BF16_COMPUTE',
              'decoding': {'temperature': 0, 'seed': 214, 'max_output_tokens': 128}}
    return entries, config, people, pins


def test_future_evaluation_freezes_separate_gold_and_identical_inputs():
    entries, config, people, pins = evaluation_fixture()
    frozen = g.freeze_submission(entries, originals(), config, human_registry=people, receipt_registry=pins)
    assert frozen.manifest()['cases'] == 60 and frozen.manifest()['perspective_opportunities'] == 48
    assert frozen.manifest()['results'] == 'NOT_EXECUTED'
    assert all('target' not in x and 'review_receipt' not in x for x in frozen.model_inputs())
    assert frozen.privileged_gold()[0]['target'] == entries[0]['review_submission']['runtime_target']
    object.__setattr__(frozen, '_gold', b'[]')
    with pytest.raises(ValueError): frozen.model_inputs()


@pytest.mark.parametrize('defect', ['fewer_60', 'fewer_16', 'same_author_reviewer', 'exposed_family', 'exposed_question', 'untrusted_authorship', 'untrusted_review', 'wrong_quantization'])
def test_independent_evaluation_rejects_leakage_and_missing_approvals(defect):
    entries, config, people, pins = evaluation_fixture()
    if defect == 'fewer_60': entries = entries[:59]
    if defect == 'fewer_16':
        # The changed gold also loses its authenticated receipt; either gate must deny.
        for e in entries: e['example']['target']['selected_perspective'] = None
    if defect == 'same_author_reviewer': entries[0]['review_submission']['reviewer_identity'] = 'TEST_AUTHOR'
    if defect == 'exposed_family': entries[0]['example']['provenance']['case_family'] = originals()[0]['provenance']['case_family']
    if defect == 'exposed_question': entries[0]['example']['question'] = originals()[0]['question']
    if defect == 'untrusted_authorship': pins.pop(entries[0]['authorship']['authorship_receipt'])
    if defect == 'untrusted_review': pins.pop(entries[0]['review_submission']['review_receipt'])
    if defect == 'wrong_quantization': config['quantization'] = 'GGUF_Q4_K_M'
    if defect in ('fewer_16', 'same_author_reviewer', 'exposed_family', 'exposed_question'):
        # Authenticate the modified test submission so the intended policy gate,
        # rather than an incidental stale fingerprint, must reject it.
        for entry in entries:
            e, sub = entry['example'], entry['review_submission']; sub['example_sha256'] = config_hash(e)
            pins[sub['review_receipt']] = config_hash({k: v for k, v in sub.items() if k != 'review_receipt'})
            pins[entry['authorship']['authorship_receipt']] = config_hash(
                {'example_sha256': config_hash(e), 'author_id': 'TEST_AUTHOR', 'role': 'AUTHOR'})
    with pytest.raises(ValueError): g.freeze_submission(entries, originals(), config, human_registry=people, receipt_registry=pins)


@pytest.mark.parametrize('cap,value', [(128, 17), (256, 23), (512, 31)])
def test_technical_control_is_exact_owned_projection_not_semantic_approval(cap, value):
    p, target = memory.payload(cap, 3, 2)
    c = {'cap': cap, 'payload': p, 'expected': target, 'label_basis': 'DETERMINISTIC_EXACT_PROJECT_OWNED_RECORD_LOOKUP'}
    assert target['value'] == value and memory.validate_control(c)
    c['expected'] = deepcopy(target); c['expected']['value'] += 1
    with pytest.raises(ValueError): memory.validate_control(c)


def test_sequence_attempts_reserved_before_execution_and_hard_capped(tmp_path):
    for i, cap in enumerate((128, 256, 512)):
        c = {'control_id': str(i), 'cap': cap, 'tokens': cap-1}
        r = memory.reserve_step(tmp_path, 'a'*64, c)
        assert r['attempt'] == i+1 and r['reserved_before_forward_and_optimizer']
    with pytest.raises(RuntimeError): memory.reserve_step(tmp_path, 'a'*64, {'control_id': '4', 'cap': 512, 'tokens': 512})
    assert memory.POLICY['maximum_optimizer_steps'] == 3 and memory.POLICY['semantic_labels_used'] == 0


def test_lexical_alert_is_not_semantic_adjudication():
    assert r.lexical_overlap('What is recorded at T0?', 'What is recorded at T0?') == 1
    p, _ = prepare(); assert not p['quality']['lexical_overlap_is_semantic_proof']
    assert any(x['cross_partition'] for x in p['quality']['lexical_overlap_review_pairs'])


def test_runtime_vocabulary_requires_explicit_human_disambiguation():
    examples = originals()
    movement = next(e for e in examples if e['target']['intent'] == 'movement')
    assert r.runtime_proposal(movement)['single_intent_proposal'] is None
    assert set(r.runtime_proposal(movement)['frozen_intent_options']) == {'carry', 'pass_travel', 'defender_motion'}
    factor = next(e for e in examples if e['target']['intent'] == 'factor')
    assert r.runtime_proposal(factor)['single_intent_proposal'] == 'factors'
    assert 'observed_structure' not in r.frozen.PERSPECTIVES


def test_future_export_uses_only_human_pinned_canonical_target():
    e = originals()[1]; s, people, pins = submission(e)
    pair = r.reviewed_pair(s, e, stage='intent', reviewer_registry=people, receipt_registry=pins)
    assert pair['target'] == {'intent': 'factors'} and not pair['training_execution_authorized']
    assert 'target' not in pair['input']
    s['runtime_target']['intent'] = 'factor'
    pins[s['review_receipt']] = config_hash({k: v for k, v in s.items() if k != 'review_receipt'})
    with pytest.raises(ValueError, match='INCOMPATIBLE_RUNTIME'):
        r.reviewed_pair(s, e, stage='intent', reviewer_registry=people, receipt_registry=pins)


def test_no_export_for_unsupported_perspective_even_with_authenticated_test_receipt():
    e = next(e for e in originals() if e['target']['selected_perspective'] == 'observed_structure')
    s, people, pins = submission(e)
    with pytest.raises(ValueError, match='CORRECTION_OR_REJECTION'):
        r.validate_submission(s, e, reviewer_registry=people, receipt_registry=pins)


def test_evaluation_requires_supported_and_safety_coverage():
    entries, config, people, pins = evaluation_fixture()
    for entry in entries:
        e = entry['example']; e['target'].update(intent='factor', answerable=True,
            answer_type='POSSIBLE_FACTOR_NOT_CAUSE', selected_perspective='pressure')
        s, _, _ = submission(e); s['review_receipt'] = entry['review_submission']['review_receipt']
        entry['review_submission'] = s
        pins[s['review_receipt']] = config_hash({k: v for k, v in s.items() if k != 'review_receipt'})
        pins[entry['authorship']['authorship_receipt']] = config_hash(
            {'example_sha256': config_hash(e), 'author_id': 'TEST_AUTHOR', 'role': 'AUTHOR'})
    with pytest.raises(ValueError, match='SAFETY_COVERAGE'):
        g.freeze_submission(entries, originals(), config, human_registry=people, receipt_registry=pins)


def test_memory_audit_is_bound_to_actual_three_step_execution():
    report = json.loads((ROOT/'corpus/ministral_training_readiness_audit.json').read_text())
    assert report['audit_id'] == config_hash({k: v for k, v in report.items() if k != 'audit_id'})
    mem = report['memory']
    assert [r['tokens'] for r in mem['rows']] == [127, 250, 512]
    assert mem['new_optimizer_steps'] == mem['attempts'] == 3
    assert all(r['padding_tokens'] == 0 and r['assistant_tokens'] == 29 and r['assistant_only_mask_verified'] for r in mem['rows'])
    assert all(r['adapter_delta_squared'] > 0 and r['adapter_before_sha256'] != r['adapter_after_sha256'] for r in mem['rows'])
    assert mem['maximum_demonstrated_actual_tokens'] == 512 and not mem['adapter_saved']
    assert report['preservation']['prior_optimizer_steps_unchanged'] == 3
    assert mem['executed_implementation_sha256'] == memory.old.digest(ROOT/'tests/probe_ministral_sequences.py')
    assert report['human_reviews_created'] == report['new_inference_requests'] == 0


def test_candidate_length_measurements_do_not_export_unapproved_training():
    report = json.loads((ROOT/'corpus/ministral_training_readiness_audit.json').read_text())
    counts = report['candidate_token_measurements']
    assert counts['candidate_stage_pairs'] == 197 and counts['approved_stage_pairs'] == 0
    assert counts['maximum_tokens'] <= 512 and counts['oversized_stage_pairs'] == 0
    assert counts['includes_complete_role_instructions'] and counts['prompt_id'] == formatting.PROMPT_ID
    assert all(not row['training_eligible'] for row in counts['rows'])


def test_nonexecuting_b_plan_uses_only_demonstrated_configuration():
    plan = json.loads((ROOT/'corpus/ministral_step214b_plan.json').read_text())
    assert not plan['training_execution_authorized'] and not plan['full_training_executed']
    assert plan['data_readiness']['independently_approved_training_examples'] == 0
    assert plan['proposed_training']['maximum_sequence_tokens'] == 512
    assert plan['proposed_training']['gradient_accumulation'] == 1
    assert plan['proposed_training']['rank'] == 8 and plan['proposed_training']['learning_rate'] == .0001
    assert plan['paired_evaluation']['cases_minimum'] == 60 and plan['paired_evaluation']['perspective_opportunities_minimum'] == 16


@pytest.mark.parametrize('remote', [True, False])
def test_preservation_accepts_only_own_new_branch(remote):
    own = 'refs/heads/hadi/step-2-14a-training-readiness'
    old = 'a'*40+'\trefs/heads/main\n' if remote else 'refs/heads/main '+'a'*40+'\n'
    new = old+('b'*40+'\t'+own+'\n' if remote else own+' '+'b'*40+'\n')
    assert verify_heads(old, new, remote=remote) == 1
    changed = new.replace('a'*40, 'c'*40)
    with pytest.raises(AssertionError): verify_heads(old, changed, remote=remote)


def test_authenticated_human_receipt_cannot_bypass_known_binding_defect():
    e = next(x for x in originals() if x['example_id'] == 'SPEC-15-0')
    s, people, pins = submission(e)
    with pytest.raises(ValueError, match='CORRECTION_OR_REJECTION'):
        r.validate_submission(s, e, reviewer_registry=people, receipt_registry=pins)


def test_complete_message_contract_keeps_gold_out_of_inference():
    pair = {'question': 'Read the recorded pressure flag.', 'panels': ['T0'], 'evidence': []}
    inference = formatting.inference_messages(pair, 'intent')
    training = formatting.training_messages(pair, {'intent': 'pressure'}, 'intent')
    assert [m['role'] for m in inference] == ['system', 'user']
    assert training[:-1] == inference and training[-1]['role'] == 'assistant'
    with pytest.raises(ValueError): formatting.training_messages(pair, {'intent': 'factor'}, 'intent')


def test_single_candidate_is_not_exported_as_genuine_perspective_training():
    e = next(x for x in originals() if x['example_id'] == 'SPEC-19-1')
    s, people, pins = submission(e)
    assert r.runtime_proposal(e)['frozen_perspective_options'] == ['unobserved_factors']
    with pytest.raises(ValueError, match='NOT_GENUINE_MODEL_SELECTION'):
        r.reviewed_pair(s, e, stage='perspective', reviewer_registry=people, receipt_registry=pins)
