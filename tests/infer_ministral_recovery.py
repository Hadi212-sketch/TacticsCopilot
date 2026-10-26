"""Future explicit gold-free model use. No protected set discovery or scoring."""
import argparse
import json
from pathlib import Path
from tacticscopilot.ai import ministral_recovery_interface as interface,experimental_predictions as score
import run_ministral_recovery as r


def check_release():
    release=r.read(r.AREA/'release.json');r.pin(release,'release_id')
    plan,_=r.check()
    assert release['plan_id']==plan['plan_id']and not release['production_authorized']
    assert release['interface_sha256']==r.prior.digest(__file__)
    assert release['transport_sha256']==r.prior.digest(r.ROOT/'src/tacticscopilot/ai/ministral_recovery_interface.py')
    assert r.prior.authenticate_assets()==plan['checkpoint_assets']
    for item in release['adapter_file_pins']:
        assert r.prior.digest(r.ROOT/item['relative_path'])==item['sha256']
    return release,plan


def load_request(path):
    def unique(items):
        value={}
        for k,v in items:
            if k in value:raise ValueError('DUPLICATE_INPUT_KEY')
            value[k]=v
        return value
    def finite(value):raise ValueError('NONFINITE_INPUT')
    return json.loads(Path(path).read_text(encoding='utf-8'),object_pairs_hook=unique,parse_constant=finite)


def main(path=None,arm=None):
    release,plan=check_release()
    if path is None:
        print(r.json.dumps({'release_id':release['release_id'],'check':'PASS','new_inference_requests':0}));return
    selected=arm or release['preferred_text_arm'];assert selected in release['comparison_arms']
    request=load_request(path);interface.validate_request(request)
    key=score.fingerprint({'request':request,'arm':selected,'release_id':release['release_id']})
    original_area=r.AREA
    external=r.ROOT/'.local_corpus/ministral_recovery_inference'/release['release_id']
    directory=external/'sessions'/key;directory.mkdir(parents=True,exist_ok=False)
    (external/'budget').mkdir(exist_ok=True);(external/'records').mkdir(exist_ok=True)
    original_reserve=r.reserve
    def reserve(*args,**kwargs):
        assert len(list((external/'budget').glob('attempt-*.json')))<192,'EXTERNAL_INFERENCE_BUDGET_EXHAUSTED'
        return original_reserve(*args,**kwargs)
    # Only this explicit future process uses its own namespace. The frozen
    # study's ledgers, responses and totals remain untouched.
    r.AREA=external;r.reserve=reserve
    runtime=r.Runtime(plan);runtime.load();runtime.use(selected)
    try:
        def predict(c,stage):
            # Explicit future calls have a separate append-only 192-call cap.
            record=runtime.call(c,stage,release['profile'],'explicit_handoff')
            return record['parsed']
        result=interface.decide(request,predict)
        r.write(directory/'prediction.json',result)
        print(r.json.dumps({'session_id':key,'release_id':release['release_id'],'scored':False,'gold_accessed':False}))
    finally:runtime.stop.set();r.AREA=original_area;r.reserve=original_reserve


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--request-file',type=Path)
    p.add_argument('--arm',choices=['base','rejected'])
    a=p.parse_args();assert a.check != bool(a.request_file);main(a.request_file,a.arm)
