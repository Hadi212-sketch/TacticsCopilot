"""Synthetic offline controls, independently known numbers and failure states."""
from copy import deepcopy
import json
from pathlib import Path
import socket

import pytest

from tacticscopilot.ai import case_evidence as ce, compact_evidence as c, specialization_data as d
from tacticscopilot.ai import specialization_visual as visual
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.local_llm_context import LocalOllama
from test_football_evidence_adapter import setup as source_setup, CID
from prepare_specialization_data import materialize
import probe_ministral_qlora as probe
from measure_ministral_context import count_ids
from smoke_ministral_specialization import verified_historical_heads

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def no_network_or_model(monkeypatch):
    def forbidden(*a, **kw): raise AssertionError('NO_NETWORK_OR_MODEL_IN_UNIT_TESTS')
    monkeypatch.setattr(socket.socket, 'connect', forbidden)
    monkeypatch.setattr(LocalOllama, 'generate', forbidden)


@pytest.fixture
def case(source_setup):
    from tacticscopilot.selection import TYPES
    for event in source_setup[2][1]: event['type']['name'] = TYPES[event['type']['id']]
    return ce.authenticate_case(source_setup[0], 10, candidate_id=CID)


@pytest.mark.parametrize('panels', [('T0',), ('T1',), ('T2',), ('T0', 'T1'), ('T1', 'T2'), ('T0', 'T1', 'T2')])
def test_exact_scope_and_numbers(case, panels):
    packet = c.build_packet(case, panels)
    model = packet.model_input(); host = packet.host_references()
    assert [p['panel'] for p in model['panels']] == list(panels)
    assert len(model['measurements']) == len(panels)*3
    # Source fixture has three defenders, nearest distance five, triangle area six.
    expected = {'observed_defending_outfield_count': 3, 'nearest_observed_defender_distance': 5,
                'observed_defending_cohort_hull_area': 6}
    for m in model['measurements']:
        assert m['value'] == expected[m['metric']]
        original = c.resolve_reference(packet, m['ref'])['claim']
        assert (original['value'], original['unit'], original['evidence_ids']) == (
            m['value'], m['unit'], c.resolve_reference(packet, m['ref'])['claim']['evidence_ids'])
        assert original['validation']['status'] == 'VERIFIED_DETERMINISTIC_FACT'
        assert set(original['validation']['limitations']) <= set(model['validation_limitations'])
        assert set(original['validation']['warnings']) <= set(model['validation_warnings'])
        assert model['metric_definitions'][m['metric']]['unit'] == m['unit']
        event = c.resolve_reference(packet, m['event_ref'])
        assert original['source']['event_uuid'] == event['source']['event_uuid']
    assert len(host['all_selected_numeric_claims']) == len(panels)*3
    assert c.reauthenticate(packet, case)


@pytest.mark.parametrize('panels', [(), ('T3',), ('T1', 'T0'), ('T0', 'T0'), ['T0'], 'T0'])
def test_invalid_scope(case, panels):
    with pytest.raises(ValueError): c.build_packet(case, panels)


@pytest.mark.parametrize('task,measurements', [('all', 9), ('pressure', 6), ('shape', 6), ('movement', 0), ('outcome', 0), ('passing', 3)])
def test_task_projection_retains_host_facts_and_uncertainty(case, task, measurements):
    packet = c.build_packet(case, ('T0', 'T1', 'T2'), task=task)
    assert len(packet.model_input()['measurements']) == measurements
    assert len(packet.host_references()['all_selected_numeric_claims']) == 9
    assert packet.model_input()['warnings'] == sorted(set(case.summary()['warnings']))
    assert 'task' not in packet.model_input()  # no gold topic in model input
    for p, original in zip(packet.model_input()['panels'], case.summary()['panels']):
        assert p['availability'] == original['availability']
        assert p['pressure_annotation'] == original['pressure']
        assert p['possession_id'] == original['possession']
        assert p['action'] == original['action'] and p['recorded_outcome'] == original['outcome']


def test_authentication_not_caller_dictionary(case):
    with pytest.raises(ValueError): c.build_packet(case.summary(), ('T0',))
    with pytest.raises(ValueError): c.CompactEvidence({}, {})
    with pytest.raises(ValueError): c.build_packet(case, ('T0',), literature=object(), chunk_ids=('invented',))
    with pytest.raises(ValueError): c.build_packet(case, ('T0',), task='causal_proof')


def test_packet_copies_and_tamper_detection(case):
    p = c.build_packet(case, ('T0',)); original = p.packet_id
    model = p.model_input(); model['measurements'][0]['value'] = 999
    host = p.host_references(); host['source_revision'] = 'f'*40
    assert c.build_packet(case, ('T0',)).packet_id == p.packet_id == original
    object.__setattr__(p, '_model', b'{}')
    with pytest.raises(ValueError, match='PACKET_CHANGED'): p.model_input()


def test_unknown_reference_and_context_limit(case):
    p = c.build_packet(case, ('T0',))
    with pytest.raises(ValueError): c.resolve_reference(p, 'external-url')
    with pytest.raises(ValueError, match='NO_TRUNCATION'): c.fit_context(p, 'Question', lambda _: 4000)
    text, n = c.fit_context(p, 'Question', lambda _: 100)
    assert n == 100 and json.loads(text)['evidence'] == p.model_input()


def test_original_registry_mutation_fails(case):
    p = c.build_packet(case, ('T0',))
    object.__setattr__(case, 'case_id', '0'*64)
    with pytest.raises(ValueError): c.reauthenticate(p, case)


def test_standard_projection_no_raw_coordinates_or_paths(case, capsys):
    model = c.build_packet(case, ('T0',)).model_input()
    def keys(value):
        if isinstance(value, dict):
            for k, v in value.items():
                yield k
                yield from keys(v)
        if isinstance(value, list):
            for item in value: yield from keys(item)
    # Definitions can legitimately mention a polygon or location. Raw source
    # fields/arrays and machine paths must never become model inputs.
    assert not set(keys(model)) & {'freeze_frame', 'location', 'polygon', 'base64', 'excerpt'}
    assert 'C:\\' not in json.dumps(model)
    assert capsys.readouterr().out == ''


def test_rights_and_screening_preserved(case):
    model = c.build_packet(case, ('T0',)).model_input()
    assert model['restrictions']['external_ai_transmission'] == 'NOT_AUTHORIZED'
    assert model['restrictions']['benchmark'] == 'NOT_ASSESSED'
    assert model['restrictions']['human_review'] == 'PENDING'
    assert model['screening']['strict_status'] == case.summary()['screening']['strict_status']


def test_dataset_fixture_exact_and_pending():
    examples, split = materialize()
    assert examples == json.loads((ROOT/'tests/fixtures/ministral_specialization_candidates.json').read_text())
    assert split == json.loads((ROOT/'tests/fixtures/ministral_specialization_splits.json').read_text())
    result = d.validate_dataset(examples)
    assert result['examples'] == 80 and result['label_states'] == {'REVIEW_REQUIRED': 80}
    assert result['eligible_without_independent_review'] == 0
    assert split['counts'] == {'train': 48, 'development': 16, 'heldout_candidate': 16}


def test_no_gold_in_model_input():
    examples, _ = materialize()
    for e in examples:
        assert set(d.model_input(e)) == {'question', 'panels', 'evidence'}
        assert not set(d.model_input(e)) & set(d.TARGET)


@pytest.mark.parametrize('change', ['unknown_field', 'duplicate', 'substituted_fact', 'invalid_perspective',
                                  'nan', 'null_available', 'zero_unavailable', 'rights', 'real_source',
                                  'missing_limitations', 'invalid_scope', 'self_approval'])
def test_training_invalid_examples(change):
    e = deepcopy(materialize()[0][0])
    if change == 'unknown_field': e['gold_leaked'] = True
    if change == 'substituted_fact': e['target']['permitted_fact_ids'] = ['OTHER-EVENT']
    if change == 'invalid_perspective': e['target']['selected_perspective'] = 'fabricated'
    if change == 'nan': e['evidence'][0]['value'] = float('nan')
    if change == 'null_available': e['evidence'][0]['value'] = None
    if change == 'zero_unavailable': e['evidence'][0].update(value=0, availability='UNAVAILABLE')
    if change == 'rights': e['provenance']['external_ai_transmission'] = 'AUTHORIZED'
    if change == 'real_source': e['provenance']['origin'] = 'STATSBOMB'
    if change == 'missing_limitations': e['target']['mandatory_limitations'] = []
    if change == 'invalid_scope': e['panels'] = ['T2', 'T0']
    if change == 'self_approval': e['label_state'] = 'VERIFIED_LABEL'
    with pytest.raises(ValueError):
        d.validate_dataset([e, deepcopy(e)]) if change == 'duplicate' else d.validate_example(e)


def test_review_receipt_cannot_self_authorize():
    e = deepcopy(materialize()[0][0]); e['label_state'] = 'VERIFIED_LABEL'
    e['provenance']['review_receipt'] = 'a'*64
    assert not d.eligible_for_training(e)
    assert not d.eligible_for_training(e, independently_trusted_receipts={'a'*64: 'b'*64})
    assert d.eligible_for_training(e, independently_trusted_receipts={'a'*64: config_hash(e)})
    e['target']['intent'] = 'shape'
    assert not d.eligible_for_training(e, independently_trusted_receipts={'a'*64: 'b'*64})


def test_training_export_is_denied_until_independently_reviewed():
    e = deepcopy(materialize()[0][0])
    with pytest.raises(ValueError, match='NOT_TRAINABLE'): d.training_pair(e)
    e['label_state'] = 'VERIFIED_LABEL'; e['provenance']['review_receipt'] = 'a'*64
    pair = d.training_pair(e, independently_trusted_receipts={'a'*64: config_hash(e)})
    assert set(pair['input']) == {'question', 'panels', 'evidence'}
    assert pair['target'] == {'intent': e['target']['intent']} and pair['example_sha256'] == config_hash(e)


def test_training_stage_does_not_reintroduce_large_reference_copying():
    e = deepcopy(materialize()[0][1]); e['label_state'] = 'VERIFIED_LABEL'
    e['provenance']['review_receipt'] = 'a'*64
    pins = {'a'*64: config_hash(e)}
    pair = d.training_pair(e, stage='perspective', independently_trusted_receipts=pins)
    assert pair['target'] == {'perspective': 'pressure'}
    assert pair['input']['eligible_perspectives'] == e['target']['eligible_perspectives']
    assert 'selected_perspective' not in pair['input']
    with pytest.raises(ValueError): d.training_pair(e, stage='verified_cause', independently_trusted_receipts=pins)


@pytest.mark.parametrize('link', ['case_family', 'sequence_family', 'question_family'])
def test_split_link_leakage(link):
    examples, split = materialize(); two = [deepcopy(examples[0]), deepcopy(examples[48])]
    two[1]['provenance'][link] = two[0]['provenance'][link]
    with pytest.raises(ValueError, match='LEAKAGE'):
        d.partition_manifest(two, {two[0]['example_id']: 'train', two[1]['example_id']: 'development'})


def test_exposed_cases_never_heldout():
    e = deepcopy(materialize()[0][0]); e['provenance']['historically_exposed'] = True
    with pytest.raises(ValueError, match='EXPOSED'):
        d.partition_manifest([e], {e['example_id']: 'heldout_candidate'})


def test_probe_policy_no_training_on_pending_examples():
    assert probe.POLICY['maximum_optimizer_steps'] == 3
    assert probe.POLICY['primary']['sequence'] <= 512 and probe.POLICY['primary']['rank'] == 8
    assert probe.POLICY['inference_requests'] == 0 and not probe.POLICY['adapter_saved']
    assert probe.POLICY['vision'] == 'FROZEN_CPU_NOT_USED'
    assert len(probe.SHARDS) == 4


def test_checkpoint_gate_fails_without_assets(tmp_path, monkeypatch):
    monkeypatch.setattr(probe, 'AREA', tmp_path)
    (tmp_path/'bf16_tree.json').write_text('[]')
    with pytest.raises((ValueError, StopIteration)): probe.authenticate_assets()


def test_stable_serialization_and_source_free_errors(case):
    p = c.build_packet(case, ('T1',)); q = c.build_packet(case, ('T1',))
    assert p._model == q._model and p._host == q._host and p.packet_id == q.packet_id
    try: c.build_packet({'private_article': 'PRIVATE_SENTINEL'}, ('T0',))
    except ValueError as e: assert 'PRIVATE_SENTINEL' not in str(e)


@pytest.mark.parametrize('encoded', [[1, 2, 3], {'input_ids': [1, 2, 3], 'attention_mask': [1, 1, 1]},
                                     {'input_ids': [[1, 2, 3]], 'attention_mask': [[1, 1, 1]]}])
def test_exact_token_counter_counts_ids_not_dictionary_fields(encoded):
    assert count_ids(encoded) == 3


@pytest.mark.parametrize('bad', [{}, [], {'input_ids': [[1], [2]]}, {'input_ids': ['not-a-token']}])
def test_bad_tokenizer_output_fails(bad):
    with pytest.raises((ValueError, KeyError)): count_ids(bad)


@pytest.mark.parametrize('index', range(12))
def test_visual_candidates_separate_pixels_from_targets(index):
    trials = json.loads((ROOT/'tests/fixtures/ministral_specialization_visual.json').read_text())
    t = trials[index]
    assert visual.validate_trial(t)
    if t['target']['defender_count'] != 'UNKNOWN':
        assert t['target']['defender_count'] == len(t['recipe']['defenders'])
    model = visual.model_input(t, 'a'*64)
    assert set(model) == {'question', 'image_sha256', 'status'}
    assert not any(k in model for k in ('recipe', 'target', 'defenders', 'coordinates', 'count'))
    assert t['label_state'] == 'REVIEW_REQUIRED'


def test_owned_visual_render_and_no_fake_review():
    t = json.loads((ROOT/'tests/fixtures/ministral_specialization_visual.json').read_text())[0]
    assert visual.render_project_owned(t).startswith(b'\x89PNG\r\n\x1a\n')
    t['label_state'] = 'VERIFIED_LABEL'
    with pytest.raises(ValueError): visual.render_project_owned(t)


def test_invalid_image_binding():
    t = json.loads((ROOT/'tests/fixtures/ministral_specialization_visual.json').read_text())[0]
    with pytest.raises(ValueError): visual.model_input(t, '../../elsewhere')


def test_distinct_review_rejection_is_ineligible():
    e = deepcopy(materialize()[0][0]); e['label_state'] = 'REJECTED_INVALID'
    assert not d.eligible_for_training(e)


def test_probe_accepts_decimal_driver_temperature(monkeypatch):
    monkeypatch.setattr(probe.subprocess, 'check_output', lambda *a, **k: '48.82, 232, 8188, 0')
    monkeypatch.setattr(probe, 'available_ram', lambda: 8*1024**3)
    reading = probe.samples()
    assert reading['temperature_c'] == 48.82 and reading['gpu_used_mib'] == 232


@pytest.mark.parametrize('value', [0, 1, 'FALSE', 'missing'])
def test_pressure_boolean_cannot_be_numeric_or_string(value):
    e = deepcopy(materialize()[0][0]); e['evidence'][0]['value'] = value
    with pytest.raises(ValueError): d.validate_example(e)


def test_audit_and_environment_hashes_are_valid():
    from audit_ministral_specialization import checked
    audit = json.loads((ROOT/'corpus/ministral_specialization_audit.json').read_text())
    env = json.loads((ROOT/'corpus/ministral_training_environment.json').read_text())
    checked(audit, 'audit_id'); checked(env, 'environment_id')
    assert audit['environment_id'] == env['environment_id']
    assert audit['dataset']['eligible_without_independent_review'] == 0
    assert audit['new_ollama_inference_requests'] == audit['human_reviews_created'] == 0
    assert len(audit['probe']['steps']) == 3 and audit['probe']['attempts'][0]['adapter_delta_squared'] > 0
    assert audit['probe']['actual_sequence_tokens'] == [34, 38, 48]
    assert not audit['production_adapter_enabled']
    assert env['training_checkpoint']['weight_bytes'] == 17836123192


def test_step214_is_preparation_not_training_permission():
    plan = json.loads((ROOT/'corpus/ministral_step214_plan.json').read_text())
    assert not plan['execution_authorized'] and not plan['sealed_packet_accessed']
    assert plan['candidate_dataset']['verified_new_examples'] == 0
    assert plan['proposed_text_only_settings']['vision_encoder_and_projector'] == 'FROZEN_NOT_USED'


def test_preservation_allows_own_delivered_feature_branch():
    old = 'a'*40 + '\trefs/heads/main\n'
    current = old + 'b'*40 + '\trefs/heads/hadi/step-2-13-ministral-specialization\n'
    assert verified_historical_heads(old, current) == 1


@pytest.mark.parametrize('current', ['b'*40+'\trefs/heads/main\n', '',
    'a'*40+'\trefs/heads/main\n'+'c'*40+'\trefs/heads/unexpected\n'])
def test_preservation_still_rejects_changed_missing_or_unrelated_heads(current):
    with pytest.raises(AssertionError): verified_historical_heads('a'*40+'\trefs/heads/main\n', current)
