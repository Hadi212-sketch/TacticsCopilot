"""Research metadata checks only; never reads private gold or real images."""
import json
from pathlib import Path
from tacticscopilot.ai.readiness_experiment import fingerprint
from tacticscopilot.integration.local_research_adapter import file_digest
from tacticscopilot.ai.ambiguity_routing_repair import VERSION, VALUE_WEIGHTS

ROOT = Path(__file__).resolve().parents[1]


def manifest():
    return json.loads((ROOT / 'corpus/step114_ambiguity_routing_handoff.json').read_text())


def test_recorded_artifact_is_pinned_to_actual_tested_implementation():
    value = manifest()
    assert value['version'] == 'step114-ambiguity-routing-handoff-v6'
    assert value['handoff_id'] == fingerprint({k: v for k, v in value.items() if k != 'handoff_id'})
    assert value['source_start_commit'] == '3f3213694b61ef2eb36a4422ceee5ae2da55522f'
    assert value['training_policy'] == VERSION and value['training_value_weights'] == VALUE_WEIGHTS
    assert all(file_digest(ROOT / name) == pin for name, pin in value['implementation'].items())
    assert value['training_updates'] == 192 and value['selected_update'] in (96, 192)
    assert value['corpus_counts']['train'] == 192 and value['corpus_counts']['assessment'] == 72


def test_original_thresholds_remain_and_unknown_spread_is_checked_separately():
    value = manifest()
    expected = dict(decisions=.8, visual_properties=.85, nearest=.75, spread=.75,
        camera=.75, exact_panels=.5, prose_fully_resolved=.75, defender_count=.8, spread_unknown=.75)
    assert value['thresholds']['fractions'] == expected
    assert value['thresholds']['minimum_correct_pairs'] == 5
    assert value['paired_controls'] == 8
    for key, threshold in expected.items():
        row = value['selected_assessment'][key]
        assert value['gates'][key] == (row['correct'] / max(1, row['total']) >= threshold)
    assert value['status'] == ('SYNTHETIC_RESEARCH_CRITERIA_MET' if all(value['gates'].values())
                               else 'NOT_QUALIFIED_FOR_INTERFACE_HANDOFF')


def test_old_scientific_results_and_untrusted_draft_boundary_are_preserved():
    value = manifest()
    old = json.loads((ROOT / 'corpus/step114_panel_consistency_handoff.json').read_text())
    assert value['warm_parameter_sha256'] == old['adapter_parameter_sha256']
    assert old['status'] == 'NOT_QUALIFIED_FOR_INTERFACE_HANDOFF'
    assert value['human_review'] == 'PENDING' and not value['production_authorized']
    assert value['benchmark_eligibility'] == 'NOT_ASSESSED'
    assert not value['protected_evaluations_accessed'] and not value['generation_reference_access']
    assert value['reload_exact'] and value['frozen_base_and_vision_unchanged']
