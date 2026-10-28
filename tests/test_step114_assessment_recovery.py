from hashlib import sha256
import json
from types import SimpleNamespace
import pytest
import run_step114_assessment_recovery as r
from prepare_balanced_multimodal import fingerprint


def test_idle_guard_is_thread_local_and_cleared_even_on_failure(monkeypatch):
    calls=[]
    def function(flags):calls.append(flags);return 1
    monkeypatch.setattr(r,'sys',SimpleNamespace(platform='win32'))
    monkeypatch.setattr(r.ctypes,'windll',SimpleNamespace(kernel32=SimpleNamespace(SetThreadExecutionState=function)),raising=False)
    with pytest.raises(RuntimeError,match='independent test error'):
        with r.ActiveComputation():raise RuntimeError('independent test error')
    assert calls==[0x80000001,0x80000000]


def test_failed_idle_guard_cannot_claim_it_was_enabled(monkeypatch):
    def function(flags):return 0
    monkeypatch.setattr(r,'sys',SimpleNamespace(platform='win32'))
    monkeypatch.setattr(r.ctypes,'windll',SimpleNamespace(kernel32=SimpleNamespace(SetThreadExecutionState=function)),raising=False)
    with pytest.raises(RuntimeError,match='IDLE_SLEEP_GUARD_UNAVAILABLE'):
        with r.ActiveComputation():pytest.fail('Guard should fail closed')


def recovery_fixture(area):
    stop=area/'parent-stop.json';stop.write_bytes(b'invented stop metadata')
    training=dict(plan_id='parent',selected=dict(parameter_sha256='a'*64))
    training['training_id']=fingerprint(training)
    (area/'training.json').write_text(json.dumps(training))
    plan=dict(recovery=dict(owner_resumed=True,additional_optimizer_updates=0,maximum_recovery_assessments=1,
        parent_plan_id='parent',training_id=training['training_id'],fixed_selected_parameter_sha256='a'*64,
        parent_stop_sha256=sha256(stop.read_bytes()).hexdigest()))
    plan['plan_id']=fingerprint(plan);(area/'plan.json').write_text(json.dumps(plan))


def test_recovery_binds_parent_training_and_forbids_new_training(tmp_path):
    recovery_fixture(tmp_path);assert r.verify(tmp_path)['recovery']['additional_optimizer_updates']==0
    (tmp_path/'train-started.json').write_text('{}')
    with pytest.raises(AssertionError,match='NO_RECOVERY_TRAINING'):r.verify(tmp_path)


def test_recovery_rejects_substituted_parent_receipt(tmp_path):
    recovery_fixture(tmp_path)
    path=tmp_path/'training.json';x=json.loads(path.read_text());x['selected']['parameter_sha256']='b'*64
    path.write_text(json.dumps(x))
    with pytest.raises(AssertionError):r.verify(tmp_path)
