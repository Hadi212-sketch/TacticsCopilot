"""Explicit future paired inference, gold-free and private. --check loads no model.

No evaluation discovery, gold scoring, training or production authorization.
"""
import argparse
import json
from pathlib import Path

from tacticscopilot.ai import ministral_recovery_interface as interface
from tacticscopilot.ai.experimental_predictions import fingerprint
from infer_ministral_recovery import load_request
from infer_ministral_experimental_pair import restore_adapter
import run_supervision_recovery as run
from prepare_supervision_recovery import ROOT, AREA, read, pin, prior, write


def check_release():
    release = read(AREA/'qualified_release.json'); pin(release, 'release_id')
    plan, dataset = run.check()
    assert release['plan_id'] == plan['plan_id'] and release['dataset_id'] == dataset['dataset_id']
    assert not release['production_authorized']
    assert release['inference_interface_sha256'] == prior.digest(__file__)
    assert release['transport_sha256'] == prior.digest(ROOT/'src/tacticscopilot/ai/ministral_recovery_interface.py')
    assert prior.authenticate_assets() == plan['checkpoint_assets']
    assert all(prior.digest(ROOT/'.local_corpus/ministral_experimental/adapter'/f) == h for f, h in plan['old_adapter_pins'].items())
    if release['new_adapter_files']:
        assert all(prior.digest(AREA/'candidate_c/adapter'/f) == h for f, h in release['new_adapter_files'].items())
    return release, plan


def main(path=None, arm=None):
    release, plan = check_release()
    if path is None:
        print(json.dumps({'check': 'PASS', 'release_id': release['release_id'], 'new_inference_requests': 0})); return
    arm = arm or release['preferred']
    assert arm in ('base', 'rejected', 'candidate_c')
    if arm == 'candidate_c': assert release['new_adapter_files'], 'ADAPTER_NOT_TRAINED'
    request = load_request(path); interface.validate_request(request)
    key = fingerprint({'request': request, 'arm': arm, 'release_id': release['release_id']})
    external = ROOT/'.local_corpus/ministral_supervision_inference'/release['release_id']
    directory = external/'sessions'/key; directory.mkdir(parents=True, exist_ok=False)
    (external/'records').mkdir(exist_ok=True); (external/'budget').mkdir(exist_ok=True)
    run.AREA = external; run.prior_study.AREA = external
    original = run.reserve
    def limited(*args, **kwargs):
        assert len(list((external/'budget').glob('attempt-*.json'))) < 192, 'FUTURE_INFERENCE_BUDGET_EXHAUSTED'
        return original(*args, **kwargs)
    run.prior_study.reserve = limited
    runtime = run.Runtime(plan); runtime.load(); runtime.use('base')
    if arm != 'base':
        restore_adapter(runtime.model, ROOT/'.local_corpus/ministral_experimental/adapter' if arm == 'rejected' else AREA/'candidate_c/adapter')
        runtime.arm = arm
    try:
        def predict(c, stage):
            return runtime.call(c, stage, 'improved_grammar', 'explicit_independent_handoff')['parsed']
        prediction = interface.decide(request, predict)
        write(directory/'prediction.json', prediction)
        print(json.dumps({'session_id': key, 'scored': False, 'gold_accessed': False,
                          'production_authorized': False, 'arm': arm}))
    finally: runtime.stop.set()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--check', action='store_true')
    parser.add_argument('--request-file', type=Path); parser.add_argument('--arm', choices=['base', 'rejected', 'candidate_c'])
    args = parser.parse_args(); assert args.check != bool(args.request_file)
    main(args.request_file, args.arm)
