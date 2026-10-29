"""Host boundary tests without loading weights, source records or images."""
from copy import deepcopy
from contextlib import nullcontext
import json
import socket
from types import SimpleNamespace

import pytest

from tacticscopilot.integration import local_panel_consistency_adapter as w
from tacticscopilot.integration.local_research_adapter import validate_input
from tacticscopilot.ai.readiness_experiment import fingerprint


@pytest.fixture
def manifest(tmp_path, monkeypatch):
    root = tmp_path / 'checkout'
    root.mkdir()
    (root / 'worker.py').write_bytes(b'abc')
    path = root / 'manifest.json'
    monkeypatch.setattr(w, 'ROOT', root)
    monkeypatch.setattr(w, 'MANIFEST', path)
    monkeypatch.setattr(w, 'version', lambda name: '1')
    value = dict(version=w.VERSION, status='SYNTHETIC_RESEARCH_CRITERIA_MET',
        training_policy=w.POLICY_VERSION, training_value_weights=dict(w.VALUE_WEIGHTS),
        runtime={'output_head_placement': 'CUDA_FLOAT32_CHECKED'},
        implementation={'worker.py': 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'},
        packages={'synthetic-package': '1'})

    def save(data):
        data = {k: v for k, v in data.items() if k != 'handoff_id'}
        data['handoff_id'] = fingerprint(data)
        path.write_text(json.dumps(data), encoding='utf8')
        return data
    return value, save, root


def test_committed_host_manifest_is_verified_without_network(manifest, monkeypatch):
    value, save, _ = manifest
    expected = save(value)
    monkeypatch.setattr(socket.socket, 'connect', lambda *args: pytest.fail('network'))
    assert w.verified_manifest() == expected


def test_changed_manifest_cannot_reuse_an_old_fingerprint(manifest):
    value, save, _ = manifest
    save(value)
    data = json.loads(w.MANIFEST.read_text(encoding='utf8'))
    data['status'] = 'different'
    w.MANIFEST.write_text(json.dumps(data), encoding='utf8')
    with pytest.raises(ValueError, match='HANDOFF_MANIFEST_CHANGED'):
        w.verified_manifest()


def test_unqualified_artifact_refused_before_creating_a_work_directory(manifest, tmp_path):
    value, save, _ = manifest
    value['status'] = 'NOT_QUALIFIED_FOR_INTERFACE_HANDOFF'
    save(value)
    with pytest.raises(ValueError, match='ARTIFACT_NOT_QUALIFIED'):
        w.LocalPanelConsistencyAdapter('never-opened', 'never-opened', tmp_path / 'unused')
    assert not (tmp_path / 'unused').exists()
    assert w.verified_manifest(diagnostic_only=True)['status'] == value['status']


def test_package_and_source_changes_fail_closed(manifest, monkeypatch):
    value, save, root = manifest
    save(value)
    (root / 'worker.py').write_bytes(b'changed')
    with pytest.raises(ValueError, match='PINNED_LOADER_CHANGED'):
        w.verified_manifest()
    (root / 'worker.py').write_bytes(b'abc')
    monkeypatch.setattr(w, 'version', lambda name: '2')
    with pytest.raises(ValueError, match='TESTED_MODEL_ENVIRONMENT_REQUIRED'):
        w.verified_manifest()


def test_manifest_paths_cannot_select_an_external_loader(manifest):
    value, save, root = manifest
    (root.parent / 'outside.py').write_bytes(b'abc')
    value['implementation'] = {'../outside.py': next(iter(value['implementation'].values()))}
    save(value)
    with pytest.raises(ValueError, match='PINNED_LOADER_CHANGED'):
        w.verified_manifest()


@pytest.mark.parametrize('mode', [None, 'CPU_FLOAT32_INHERITED'])
def test_handoff_cannot_silently_substitute_an_untested_placement(manifest, mode):
    value, save, _ = manifest
    value['runtime']['output_head_placement'] = mode
    save(value)
    with pytest.raises(ValueError, match='TESTED_OUTPUT_HEAD_PLACEMENT_REQUIRED'):
        w.verified_manifest()


@pytest.mark.parametrize('track', ['attribute', 'training', '', 'unknown'])
def test_auxiliary_training_track_is_never_a_host_request(track):
    with pytest.raises(ValueError, match='INVALID_LOCAL_DRAFT_INPUT'):
        validate_input('unit', 'A question', track, None)


def worker(tmp_path):
    obj = object.__new__(w.LocalPanelConsistencyAdapter)
    obj.area = tmp_path
    obj.manifest = dict(status='SYNTHETIC_RESEARCH_CRITERIA_MET', adapter_parameter_sha256='a'*64)
    obj._active = nullcontext
    return obj


def test_four_modes_share_the_audited_envelope_and_input_protection(tmp_path):
    seen = []
    obj = worker(tmp_path)
    obj.runtime = SimpleNamespace(generate=lambda case, phase: seen.append(case) or
        dict(raw='Untrusted invented draft.', parsed=None, output_token_sha256='b'*64))
    packet = {'scope': ['T0'], 'availability': {'continuous_identity': False}}
    before = deepcopy(packet)
    result = obj.generate('unit', 'Explain the limitation.', 'explain', packet=packet)
    assert packet == before and seen[0]['packet'] == before
    assert result['status'] == 'UNTRUSTED_DRAFT_REVIEW_REQUIRED'
    assert result['human_review'] == 'PENDING'
    assert result['source_authentication'] == 'NOT_ASSESSED_BY_MODEL'
    assert result['benchmark_eligibility'] == 'NOT_ASSESSED'
    assert not result['production_authorized']
    assert not {'packet', 'image', 'image_path', 'raw_frame', 'source'} & result.keys()


@pytest.mark.parametrize('track', ['text', 'visual', 'combined'])
def test_real_storyboard_profile_remains_explanation_only(tmp_path, track):
    obj = worker(tmp_path)
    obj.runtime = SimpleNamespace()
    with pytest.raises(ValueError, match='FOOTBALL_STORYBOARD_REQUIRES'):
        obj.generate('unit', 'Inspect it.', track, image_path='not-opened.png',
                     image_profile='football_storyboard')


def test_closed_worker_never_falls_back_to_a_different_model(tmp_path):
    obj = worker(tmp_path)
    obj.runtime = None
    with pytest.raises(RuntimeError, match='LOCAL_WORKER_CLOSED'):
        obj.generate('unit', 'Inspect it.', 'text')


@pytest.mark.parametrize('key,value', [('training_policy', 'other-version'),
    ('training_value_weights', {'defenders': 1., 'spread': 1., 'nearest': 1.})])
def test_training_policy_metadata_cannot_be_substituted(manifest, key, value):
    data, save, _ = manifest
    data[key] = value
    save(data)
    with pytest.raises(ValueError, match='TESTED_JOINT_TRAINING_POLICY_REQUIRED'):
        w.verified_manifest()
