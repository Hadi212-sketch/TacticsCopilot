"""Invented temporary campaigns only: no private inputs or real child/model runs."""
import subprocess

import pytest

import run_integrity_campaign as campaign


@pytest.fixture
def area(tmp_path, monkeypatch):
    monkeypatch.setattr(campaign, 'AREA', tmp_path)
    plan = {'purpose': 'INVENTED_ORCHESTRATION_TEST_NOT_EXECUTION_AUTHORITY'}
    plan['plan_id'] = campaign.fingerprint(plan)
    campaign.write_new(tmp_path / 'plan.json', plan)

    def forbid(*args, **kwargs):
        raise AssertionError('REAL_SUBPROCESS_FORBIDDEN')

    monkeypatch.setattr(campaign.subprocess, 'Popen', forbid)
    return tmp_path, plan


def child_factory(calls, code=0):
    def factory(command, **kwargs):
        calls.append((command, kwargs))

        class Child:
            def wait(self, timeout=None):
                return code

        return Child()
    return factory


def test_phase_directory_exists_before_first_mock_child_and_failure_seals(area, monkeypatch):
    root, plan = area
    calls = []

    def failed_child(command, **kwargs):
        assert kwargs['stdout'].name == str(root / 'phase_receipts/qualify-base.log')
        return child_factory(calls, code=7)(command, **kwargs)

    monkeypatch.setattr(campaign.subprocess, 'Popen', failed_child)
    assert campaign.run() == 1
    closed = campaign.read(root / 'closed.json')
    assert closed['plan_id'] == plan['plan_id']
    assert closed['failed_phase'] == 'qualify-base' and closed['exit_code'] == 7
    assert closed['status'] == 'STOPPED_NO_RETRY' and len(calls) == 1
    assert (root / 'campaign-start.json').exists()


def test_successful_mock_lifecycle_is_exclusive_and_network_offline(area, monkeypatch):
    root, _ = area
    calls = []
    monkeypatch.setattr(campaign.subprocess, 'Popen', child_factory(calls))
    assert campaign.run() == 0
    assert len(calls) == 10
    assert len(list((root / 'phase_receipts').glob('*.log'))) == 10
    assert campaign.read(root / 'closed.json')['status'] == 'COMPLETED_ONCE'
    for command, kwargs in calls:
        assert kwargs['cwd'] == campaign.ROOT
        assert kwargs['env']['HF_HUB_OFFLINE'] == '1'
        assert kwargs['env']['TRANSFORMERS_OFFLINE'] == '1'
        assert kwargs['env']['HF_DATASETS_OFFLINE'] == '1'
    old = {p: p.read_bytes() for p in root.rglob('*') if p.is_file()}
    with pytest.raises(AssertionError):
        campaign.run()
    assert old == {p: p.read_bytes() for p in root.rglob('*') if p.is_file()}
    assert len(calls) == 10


def test_existing_closed_run_cannot_be_reopened_without_start_marker(area):
    root, _ = area
    campaign.write_new(root / 'closed.json', {'status': 'HISTORICAL_CLOSED_FIXTURE'})
    with pytest.raises(AssertionError, match='CONTINUATION_SEALED_NO_RETRY'):
        campaign.run()
    assert not (root / 'campaign-start.json').exists()
    assert campaign.read(root / 'closed.json') == {'status': 'HISTORICAL_CLOSED_FIXTURE'}


def test_directory_setup_failure_is_recorded_without_overwriting_old_files(area):
    root, _ = area
    (root / 'training_steps').mkdir()
    (root / 'training_steps/prior.txt').write_text('PRESERVE_ME')
    assert campaign.run() == 1
    receipt = campaign.read(root / 'closed.json')
    assert receipt['status'] == 'STOPPED_NO_RETRY'
    assert receipt['failed_phase'] == 'setup' and receipt['error_type'] == 'FileExistsError'
    assert (root / 'training_steps/prior.txt').read_text() == 'PRESERVE_ME'


def test_model_interpreter_launch_failure_has_receipt_and_no_retry(area, monkeypatch):
    root, _ = area
    calls = []

    def missing_interpreter(*args, **kwargs):
        calls.append(1)
        raise FileNotFoundError('INVENTED_MISSING_INTERPRETER')

    monkeypatch.setattr(campaign.subprocess, 'Popen', missing_interpreter)
    assert campaign.run() == 1
    receipt = campaign.read(root / 'closed.json')
    assert receipt['failed_phase'] == 'qualify-base'
    assert receipt['error_type'] == 'FileNotFoundError' and len(calls) == 1
    with pytest.raises(AssertionError):
        campaign.run()
    assert len(calls) == 1


def test_existing_phase_log_is_never_overwritten(area):
    root, _ = area
    (root / 'phase_receipts').mkdir()
    log = root / 'phase_receipts/qualify-base.log'
    log.write_bytes(b'PRIOR_LOG_FIXTURE')
    assert campaign.run() == 1
    assert log.read_bytes() == b'PRIOR_LOG_FIXTURE'
    assert campaign.read(root / 'closed.json')['error_type'] == 'FileExistsError'


@pytest.mark.parametrize('requires_kill', [False, True])
def test_timeout_stops_only_owned_mock_child_and_seals(area, monkeypatch, requires_kill):
    root, _ = area
    actions = []

    class OwnedChild:
        waits = 0

        def wait(self, timeout=None):
            self.waits += 1
            if self.waits == 1 or (requires_kill and self.waits == 2):
                raise subprocess.TimeoutExpired('INVENTED_CHILD', timeout)
            return 0

        def terminate(self):
            actions.append('terminate')

        def kill(self):
            actions.append('kill')

    child = OwnedChild()
    monkeypatch.setattr(campaign.subprocess, 'Popen', lambda *a, **kw: child)
    assert campaign.run() == 1
    assert actions == (['terminate', 'kill'] if requires_kill else ['terminate'])
    receipt = campaign.read(root / 'closed.json')
    assert receipt['failed_phase'] == 'qualify-base' and receipt['exit_code'] == 124


def test_invalid_plan_cannot_create_campaign_or_launch_child(area):
    root, _ = area
    (root / 'plan.json').write_text('{"plan_id":"not-a-valid-content-hash"}')
    with pytest.raises(AssertionError):
        campaign.run()
    assert not (root / 'campaign-start.json').exists()
