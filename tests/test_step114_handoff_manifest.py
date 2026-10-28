"""Public metadata integrity only; never loads weights or private questions."""
from hashlib import sha256
import json
from pathlib import Path
import re
from tacticscopilot.ai.readiness_experiment import fingerprint

ROOT=Path(__file__).resolve().parents[1]


def manifest():
    return json.loads((ROOT/'corpus/step114_readiness_handoff.json').read_text(encoding='utf8'))


def test_manifest_matches_actual_source_and_existing_foundation_pins():
    m=manifest()
    assert m['handoff_id']==fingerprint({k:v for k,v in m.items()if k!='handoff_id'})
    for path,pin in m['implementation'].items():
        assert Path(path).suffix=='.py'
        assert sha256((ROOT/path).read_bytes()).hexdigest()==pin
    foundation=json.loads((ROOT/'corpus/balanced_multimodal_foundation_manifest.json').read_text(encoding='utf8'))['models']['qwen']
    assert m['foundation_revision']==foundation['revision']=='ebb281ec70b05090aa6165b016eac8ec08e71b17'
    assert m['original_step114_parameter_sha256']=='0d92122130c81a4370b32f4e7c00245ec313be66af5cd0cc6b8bedf20f11381a'
    assert m['adapter_parameter_sha256']!=m['original_step114_parameter_sha256']


def test_failure_is_reported_honestly_without_human_or_real_world_promotion():
    m=manifest()
    expected='SYNTHETIC_RESEARCH_CRITERIA_MET' if all(m['gates'].values()) else 'NOT_QUALIFIED_FOR_INTERFACE_HANDOFF'
    assert m['status']==expected and m['human_review']=='PENDING'
    assert m['real_match_semantic_faithfulness']=='NOT_ESTABLISHED'
    assert m['benchmark_eligibility']=='NOT_ASSESSED' and not m['production_authorized']
    assert m['original_protected_evaluations_accessed']is False
    assert m['training_updates']==96 and m['selected_update']in(48,96)
    assert m['frozen_base_and_vision_unchanged'] and m['reload_exact']
    assert m['original_assessment']['cases']==m['selected_assessment']['cases']==40


def test_only_bounded_artifact_pins_not_weights_private_paths_or_source_rows():
    m=manifest();assert set(m['adapter_files'])=={'adapter_config.json','adapter_model.safetensors'}
    for pin in m['adapter_files'].values():
        assert re.fullmatch('[0-9a-f]{64}',pin['sha256']) and type(pin['bytes'])is int and pin['bytes']>0
    assert m['adapter_files']['adapter_model.safetensors']['bytes']>1_000_000
    text=json.dumps(m)
    for token in ('C:/','C:\\','freeze_frame','excluded_players','source_coordinates','image_bytes','raw_response','answer_key'):
        assert token not in text
