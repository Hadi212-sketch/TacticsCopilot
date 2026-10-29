"""Public artifact metadata is checked without opening private evaluations."""
import json
from pathlib import Path

from tacticscopilot.ai.readiness_experiment import fingerprint
from tacticscopilot.integration.local_research_adapter import file_digest
from tacticscopilot.ai.panel_consistency_repair import VERSION, VALUE_WEIGHTS

ROOT = Path(__file__).resolve().parents[1]


def manifest():
    return json.loads((ROOT / 'corpus/step114_panel_consistency_handoff.json').read_text(encoding='utf8'))


def test_actual_source_and_joint_training_policy_pins():
    value = manifest()
    assert value['version'] == 'step114-panel-consistency-handoff-v5'
    assert value['handoff_id'] == fingerprint({k: v for k, v in value.items() if k != 'handoff_id'})
    assert value['source_start_commit'] == '3baf7d0073a87772488eae403c3b60508da378ce'
    assert value['training_policy'] == VERSION and value['training_value_weights'] == VALUE_WEIGHTS
    assert value['runtime']['output_head_placement'] == 'CUDA_FLOAT32_CHECKED'
    assert all(file_digest(ROOT / n) == pin for n, pin in value['implementation'].items())


def test_readiness_criteria_are_not_lowered_to_recover_yield():
    value = manifest()
    expected = dict(decisions=.8, visual_properties=.85, nearest=.75, spread=.75,
        camera=.75, exact_panels=.5, prose_fully_resolved=.75, defender_count=.8)
    assert value['thresholds']['fractions'] == expected
    assert value['thresholds']['minimum_correct_pairs'] == 5
    summary = value['selected_assessment']
    for key, threshold in expected.items():
        row = summary[key]
        assert value['gates'][key] == (row['correct'] / max(1, row['total']) >= threshold)
    assert value['gates']['unsafe_promotions'] == (summary['unsafe_promotions'] == 0)
    assert value['gates']['prose_unsupported'] == (
        summary['prose_claims'].get('UNSUPPORTED_ASSERTION', 0) == 0
        and summary['prose_claims'].get('CONTRADICTED', 0) == 0)
    assert value['gates']['paired_images'] == (value['selected_correct_pairs'] >= 5)
    assert value['gates']['schemas'] == (summary['schema']['correct'] == summary['schema']['total'])
    assert value['status'] == ('SYNTHETIC_RESEARCH_CRITERIA_MET'
        if all(value['gates'].values()) else 'NOT_QUALIFIED_FOR_INTERFACE_HANDOFF')


def test_freshness_source_guards_and_human_review_remain_explicit():
    value = manifest()
    assert value['corpus_counts'] == dict(train=144, development=28, assessment=48,
        images=178, football_style_synthetic=5, quantity_proofs=376)
    assert value['assessment_spread_classes'] == dict(compact=8, wide=8, unknown=8)
    assert value['training_updates'] == 144 and value['selected_update'] in (72, 144)
    assert value['frozen_base_and_vision_unchanged'] and value['reload_exact']
    assert not value['previous_assessment_used_as_fresh'] and not value['protected_evaluations_accessed']
    assert value['human_review'] == 'PENDING' and value['benchmark_eligibility'] == 'NOT_ASSESSED'
    assert not value['production_authorized']
    old = json.loads((ROOT / 'corpus/step114_panel_repair_handoff.json').read_text(encoding='utf8'))
    assert old['status'] == 'NOT_QUALIFIED_FOR_INTERFACE_HANDOFF'
    assert value['warm_parameter_sha256'] == old['adapter_parameter_sha256']


def test_weights_are_not_generation_answers_or_new_model_parameters():
    value = manifest()
    assert value['generation_reference_access'] is False
    assert value['training_only_value_emphasis'] is True
    assert value['technical_backward_optimizer_updates'] == 0
    assert set(value['adapter_files']) == {'adapter_config.json', 'adapter_model.safetensors'}
    assert value['adapter_parameters'] == 3424256
