import pytest

import prepare_integrity_continuation as prepare
import probe_ministral_qlora as probe


def test_insufficient_free_gpu_memory_blocks_before_model_load(monkeypatch):
    monkeypatch.setattr(prepare.subprocess,'check_output',lambda *args,**kwargs:'2488, 76, 98\n')
    monkeypatch.setattr(probe,'available_ram',lambda:16*1024**3)
    with pytest.raises(RuntimeError,match='RESOURCE_PREFLIGHT_FAILED_NO_MODEL_LOAD'):
        prepare.resource_preflight()


def test_sufficient_headroom_is_reported_not_assumed(monkeypatch):
    monkeypatch.setattr(prepare.subprocess,'check_output',lambda *args,**kwargs:'7956, 46, 0\n')
    monkeypatch.setattr(probe,'available_ram',lambda:16*1024**3)
    result=prepare.resource_preflight()
    assert result['free_vram_mib']==7956 and result['temperature_c']==46


def test_thermal_and_system_memory_limits_block(monkeypatch):
    monkeypatch.setattr(prepare.subprocess,'check_output',lambda *args,**kwargs:'7956, 83, 0\n')
    monkeypatch.setattr(probe,'available_ram',lambda:16*1024**3)
    with pytest.raises(RuntimeError):prepare.resource_preflight()
    monkeypatch.setattr(prepare.subprocess,'check_output',lambda *args,**kwargs:'7956, 46, 0\n')
    monkeypatch.setattr(probe,'available_ram',lambda:7*1024**3)
    with pytest.raises(RuntimeError):prepare.resource_preflight()


def test_historical_screen_question_reuse_is_rejected():
    new=[{'split':'train','track':'text','question':'Report the recorded outcome of the selected pass.'}]
    old=[{'track':'text','question':'Report the recorded outcome of the selected passes.'}]
    assert prepare.historical_wording_overlaps(new,old)==1
