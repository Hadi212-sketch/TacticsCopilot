"""Explicit, gold-free A/B/C/D inference; no protected evaluation discovery."""
import argparse
import json
from pathlib import Path

from tacticscopilot.ai import ministral_recovery_interface as transport
from tacticscopilot.ai.experimental_predictions import fingerprint
from infer_ministral_recovery import load_request
from infer_ministral_experimental_pair import restore_adapter
import run_ministral_safety as run
from prepare_ministral_safety import ROOT,AREA,read,pin,write,checkpoint


def check_release():
    release=read(AREA/'release.json');pin(release,'release_id');plan,data=run.check()
    assert release['plan_id']==plan['plan_id']and release['dataset_id']==data['dataset_id']
    assert release['inference_interface_sha256']==checkpoint.digest(__file__)
    assert release['transport_sha256']==checkpoint.digest(ROOT/'src/tacticscopilot/ai/ministral_recovery_interface.py')
    assert not release['production_authorized']and checkpoint.authenticate_assets()==plan['checkpoint_assets']
    for directory,key in [(ROOT/'.local_corpus/ministral_experimental/adapter','first_adapter_files'),
                          (ROOT/'.local_corpus/ministral_supervision_recovery/candidate_c/adapter','step216_adapter_files')]:
        assert all(checkpoint.digest(directory/f)==h for f,h in release[key].items())
    if release['new_adapter_files']:
        assert all(checkpoint.digest(AREA/'corrective/adapter'/f)==h for f,h in release['new_adapter_files'].items())
    return release,plan


def main(path=None,arm=None):
    release,plan=check_release()
    if path is None:
        print(json.dumps({'check':'PASS','release_id':release['release_id'],'new_inference_requests':0,
                          'independent_evaluation_recommended':release['independent_evaluation_recommended']}));return
    selected=arm or release['qualified_experimental']or 'step216'
    assert selected in ('base','rejected','step216','corrective')
    if selected=='corrective':assert release['new_adapter_files'],'NO_TRAINED_CORRECTIVE_ADAPTER'
    request=load_request(path);transport.validate_request(request)
    key=fingerprint({'request':request,'arm':selected,'release_id':release['release_id']})
    external=ROOT/'.local_corpus/ministral_safety_inference'/release['release_id']
    directory=external/'sessions'/key;directory.mkdir(parents=True,exist_ok=False)
    (external/'records').mkdir(exist_ok=True);(external/'budget').mkdir(exist_ok=True)
    original=run.reserve;run.AREA=external;run.previous.prior_study.AREA=external
    def limited(*args,**kwargs):
        assert len(list((external/'budget').glob('attempt-*.json')))<192,'FUTURE_INFERENCE_CAP_EXHAUSTED'
        return original(*args,**kwargs)
    run.previous.prior_study.reserve=limited
    runtime=run.Runtime(plan);runtime.load();runtime.use('base')
    if selected!='base':
        directory_for_arm={'rejected':ROOT/'.local_corpus/ministral_experimental/adapter',
            'step216':ROOT/'.local_corpus/ministral_supervision_recovery/candidate_c/adapter',
            'corrective':AREA/'corrective/adapter'}
        restore_adapter(runtime.model,directory_for_arm[selected]);runtime.arm=selected
    try:
        def predict(c,head):return runtime.call(c,head,release['profile'],'explicit_gold_free_handoff')['parsed']
        result=transport.decide(request,predict)
        write(directory/'prediction.json',result)
        print(json.dumps({'session_id':key,'arm':selected,'scored':False,'gold_accessed':False,
                          'publication_authorized':False}))
    finally:runtime.stop.set()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--request-file',type=Path)
    p.add_argument('--arm',choices=['base','rejected','step216','corrective']);a=p.parse_args()
    assert a.check!=bool(a.request_file);main(a.request_file,a.arm)
