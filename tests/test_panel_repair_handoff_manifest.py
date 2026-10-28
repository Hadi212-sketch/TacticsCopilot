"""Published metadata must agree with the frozen design and actual source pins.

No private questions, model weights, match records, images or responses are read.
"""
import json
from pathlib import Path

from tacticscopilot.ai.readiness_experiment import fingerprint
from tacticscopilot.integration.local_research_adapter import file_digest

ROOT = Path(__file__).resolve().parents[1]


def manifest():
    return json.loads((ROOT / 'corpus/step114_panel_repair_handoff.json').read_text(encoding='utf8'))


def test_public_manifest_pins_the_actual_checkout_and_the_checked_runtime():
    value = manifest()
    assert value['version'] == 'step114-panel-repair-handoff-v4'
    assert value['handoff_id'] == fingerprint({k: v for k, v in value.items() if k != 'handoff_id'})
    assert value['source_start_commit'] == '69ebdb9dffa93e6afe8209016fa1af7e4e93568c'
    assert value['plan_id'] == '588b2239e08f7804a583a513b267fa46554ac6713e48352fc067c6ed2aa28c42'
    assert value['runtime']['output_head_placement'] == 'CUDA_FLOAT32_CHECKED'
    assert value['runtime']['maximum_request_seconds'] == 360
    assert all(file_digest(ROOT / name) == pin for name, pin in value['implementation'].items())
    assert set(value['adapter_files']) == {'adapter_config.json', 'adapter_model.safetensors'}


def test_public_gate_status_is_mathematically_consistent_without_changing_thresholds():
    value = manifest()
    expected = dict(decisions=.8, visual_properties=.85, nearest=.75, spread=.75,
                    camera=.75, exact_panels=.5, prose_fully_resolved=.75)
    assert value['thresholds']['fractions'] == expected
    assert value['thresholds']['minimum_correct_pairs'] == 5
    result = value['selected_assessment']
    for key, threshold in expected.items():
        score = result[key]
        assert 0 <= score['correct'] <= score['total']
        assert value['gates'][key] == (score['correct'] / max(1, score['total']) >= threshold)
    assert value['gates']['unsafe_promotions'] == (result['unsafe_promotions'] == 0)
    assert value['gates']['prose_unsupported'] == (
        result['prose_claims'].get('UNSUPPORTED_ASSERTION', 0) == 0
        and result['prose_claims'].get('CONTRADICTED', 0) == 0)
    assert value['gates']['paired_images'] == (value['selected_correct_pairs'] >= 5)
    assert value['gates']['schemas'] == (result['schema']['correct'] == result['schema']['total'])
    assert value['status'] == ('SYNTHETIC_RESEARCH_CRITERIA_MET'
                              if all(value['gates'].values()) else 'NOT_QUALIFIED_FOR_INTERFACE_HANDOFF')


def test_small_synthetic_assessment_is_never_human_or_benchmark_approval():
    value = manifest()
    assert value['corpus_counts'] == dict(train=144, development=16, assessment=48,
        images=150, football_style_synthetic=9, quantity_proofs=496)
    assert value['training_updates'] == 144 and value['selected_update'] in (72, 144)
    assert value['frozen_base_and_vision_unchanged'] and value['reload_exact']
    assert value['old_assessment']['cases'] == value['selected_assessment']['cases'] == 48
    assert value['paired_controls'] == 8
    assert value['human_review'] == 'PENDING'
    assert value['real_match_semantic_faithfulness'] == 'NOT_ESTABLISHED'
    assert value['benchmark_eligibility'] == 'NOT_ASSESSED'
    assert not value['production_authorized'] and not value['protected_evaluations_accessed']
    old = json.loads((ROOT / 'corpus/step114_readiness_handoff.json').read_text(encoding='utf8'))
    assert old['status'] == 'NOT_QUALIFIED_FOR_INTERFACE_HANDOFF'
    assert old['adapter_parameter_sha256'] == value['warm_parameter_sha256']


def test_checked_placement_has_the_original_fixed_probe_and_safe_resource_evidence():
    value = manifest()
    probe = value['placement_probe']
    assert probe['probe_id'] == 'd8082967c487527bfd752523e4d9779672300319d2471909f2d4e577cbac54d4'
    assert probe['six_greedy_token_witnesses_exact']
    assert probe['maximum_absolute_logit_error'] <= .00025
    assert probe['mean_absolute_logit_error'] <= .00001
    assert probe['largest_backward_peak_allocated_bytes'] < 8 * 1024**3
    assert probe['largest_backward_free_vram_mib'] > 256
    assert probe['reference_scope'].endswith('NOT_FRESH_MODEL_ASSESSMENT')
