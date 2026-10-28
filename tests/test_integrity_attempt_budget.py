import pytest

import run_integrity_continuation as run


def test_importing_budget_helpers_does_not_wire_the_historical_runtime():
    assert run.previous is None and run.legacy is None


def plan():
    return {'plan_id':'p', 'prior_sealed_nonoptimizer_attempts':12,
            'maximum_cumulative_nonoptimizer_attempts':14,'maximum_optimizer_updates':1,
            'phase_budgets':{'qualification':1,'validation':1,'screening':1,'reload':1,'training_development':1},
            'development_ids':['dev'],'validation_ids':['dev'],'screening_ids':['screen'],
            'controls':[],'reload_ids':['dev'],'training_ids':['training']}


def test_reservation_precedes_attempt_and_a_failed_attempt_is_not_retried(tmp_path,monkeypatch):
    (tmp_path/'ledger').mkdir()
    monkeypatch.setattr(run,'AREA',tmp_path)
    first=run.reserve(plan(),'base-development-qualification','dev','generation',{'test':True})
    assert first['reserved_before_execution'] and (tmp_path/'ledger/0001.json').exists()
    with pytest.raises(AssertionError,match='NO_AUTOMATIC_RETRY'):
        run.reserve(plan(),'base-development-qualification','dev','generation',{'test':True})


def test_global_and_phase_budgets_count_reservations_not_successes(tmp_path,monkeypatch):
    (tmp_path/'ledger').mkdir()
    monkeypatch.setattr(run,'AREA',tmp_path)
    run.reserve(plan(),'base-development-qualification','dev','generation',{})
    with pytest.raises(AssertionError,match='PHASE_ATTEMPT_BUDGET'):
        run.reserve(plan(),'step087-development-qualification','dev','generation',{})
    run.reserve(plan(),'validation-0','dev','validation',{})
    with pytest.raises(AssertionError,match='INFERENCE_BUDGET'):
        run.reserve(plan(),'base-evaluation','screen','generation',{})


def test_optimizer_has_separate_predeclared_bound_and_inputs(tmp_path,monkeypatch):
    (tmp_path/'ledger').mkdir()
    monkeypatch.setattr(run,'AREA',tmp_path)
    with pytest.raises(AssertionError,match='UNPLANNED_OPTIMIZER_INPUT'):
        run.reserve(plan(),'training','wrong','optimizer',{})
    run.reserve(plan(),'training','training','optimizer',{})
    with pytest.raises(AssertionError,match='NO_AUTOMATIC_RETRY'):
        run.reserve(plan(),'training','training','optimizer',{})
