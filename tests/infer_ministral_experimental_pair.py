"""Future explicit gold-free inference. Never called on a sealed set here.

Requires the completed private frozen release and cached official checkpoint.
Each arm has an append-only 192-call ceiling, separate from the completed study.
No training methods, scoring, discovery of datasets or remote endpoint exist.
"""
import argparse
from importlib.metadata import version
import json
import os
from pathlib import Path
import threading
import time

from tacticscopilot.ai import experimental_evaluation_interface as interface
from tacticscopilot.ai import experimental_predictions as score
import run_ministral_experiment as trained
import probe_ministral_qlora as prior

ROOT=Path(__file__).resolve().parents[1]
AREA=ROOT/'.local_corpus/ministral_experimental'


class GoldFreeRuntime(trained.Runtime):
    def __init__(self,plan,session):
        super().__init__(plan,external=True);self.session=session

    def monitor(self):
        while not self.stop.wait(2):
            r=prior.samples()
            if (r['temperature_c']>=85 or r['available_ram_bytes']<3*1024**3
                or time.monotonic()-self.start>3600
                or self.active_start is not None and time.monotonic()-self.active_start>45):
                prior.write_new(self.session/'safety_stop.json',{'reason':'EXTERNAL_OWNED_PROCESS_RESOURCE_STOP','resources':r})
                os._exit(79)


def restore_adapter(model, directory):
    """Populate the existing language LoRA graph without redispatching NF4.

    PEFT's high-level load_adapter redispatches CPU-offloaded frozen modules;
    that loses their existing meta/offload hooks on this pinned Windows stack.
    State restoration leaves the tested base device map and hooks untouched.
    """
    import torch
    from peft import get_peft_model_state_dict, set_peft_model_state_dict
    from safetensors.torch import load_file
    saved=load_file(Path(directory)/'adapter_model.safetensors')
    current=get_peft_model_state_dict(model,adapter_name='default')
    if (set(saved)!=set(current)or any(saved[k].shape!=current[k].shape for k in saved)
        or any('lora_'not in k or'language_model'not in k for k in saved)
        or not all(torch.isfinite(t).all()for t in saved.values())):
        raise RuntimeError('SAVED_ADAPTER_GRAPH_OR_VALUES_CHANGED')
    set_peft_model_state_dict(model,saved,adapter_name='default')
    model.set_adapter('default')
    actual=get_peft_model_state_dict(model,adapter_name='default')
    if not all(torch.equal(actual[k].detach().cpu(),saved[k])for k in saved):
        raise RuntimeError('ADAPTER_RELOAD_NOT_EXACT')
    for p in model.parameters():p.requires_grad_(False)


def run(request_path,arm):
    release=trained.read(AREA/'paired_release.json');trained.checked(release,'release_id')
    if release['status']!='FROZEN_PAIRED_EXPERIMENTAL_INFERENCE_ONLY':raise RuntimeError('NO_COMPLETED_FROZEN_ADAPTER')
    plan=trained.read(AREA/'plan.json');trained.checked(plan,'plan_id')
    if release['plan_id']!=plan['plan_id']or trained.code()!=plan['implementation']:raise RuntimeError('FROZEN_RUNTIME_CHANGED')
    if prior.digest(__file__)!=release['external_interface_sha256']:raise RuntimeError('INTERFACE_CHANGED')
    if any(prior.digest(ROOT/name)!=pin for name,pin in release['external_implementation'].items()):
        raise RuntimeError('GOLD_FREE_TRANSPORT_CHANGED')
    if prior.authenticate_assets()!=plan['checkpoint_assets']:raise RuntimeError('OFFICIAL_BASE_CHANGED')
    if {k:version(k)for k in plan['packages']}!=plan['packages']:raise RuntimeError('PAIRED_PACKAGES_CHANGED')
    manifest=trained.read(AREA/'adapter_manifest.json');trained.checked(manifest,'adapter_id')
    if manifest['adapter_id']!=release['adapter_id']:raise RuntimeError('ADAPTER_SUBSTITUTED')
    for name,digest in manifest['files'].items():
        if Path(name).name!=name or prior.digest(AREA/'adapter'/name)!=digest:raise RuntimeError('ADAPTER_FILE_CHANGED')
    requests=trained.read(request_path)
    if type(requests)is not list or not 1<=len(requests)<=192:raise RuntimeError('EXTERNAL_REQUEST_LIMIT')
    for request in requests:interface.validate_request(request)
    key=score.fingerprint({'requests':requests,'arm':arm,'release_id':release['release_id']})
    budget=AREA/'independent_inference_budget'/arm;budget.mkdir(parents=True,exist_ok=True)
    session=AREA/'independent_inference_sessions'/key;session.mkdir(parents=True,exist_ok=False)
    runtime=GoldFreeRuntime(plan,session);runtime.load()
    if arm=='adapter':
        restore_adapter(runtime.model,AREA/'adapter')
    results=[]
    def predictor(messages,selected):
        raw,n_in,n_out=runtime.prediction_forward(messages,selected)
        prior.write_new(session/(score.fingerprint({'messages':messages,'arm':arm})+'.json'),
            {'messages':messages,'raw_response':raw,'input_tokens':n_in,'output_tokens':n_out,'arm':arm})
        return raw
    try:
        for request in requests:
            entries=[trained.read(p)for p in sorted(budget.glob('attempt-*.json'))]
            if len(entries)>=192 or any(e['id']==request['id']and e['stage']==request['stage']for e in entries):
                raise RuntimeError('EXTERNAL_BUDGET_OR_NO_RETRY')
            prior.write_new(budget/f'attempt-{len(entries)+1:03d}.json',{'id':request['id'],'stage':request['stage'],
                'input_sha256':score.fingerprint(request),'release_id':release['release_id']})
            runtime.active_start=time.monotonic();reply=interface.predict_only(request,arm,predictor)
            runtime.active_start=None;reply['release_id']=release['release_id'];results.append(reply)
            prior.write_new(session/f'prediction-{len(results):03d}.json',reply)
    finally:runtime.stop.set()
    prior.write_new(session/'predictions.json',results)
    print(json.dumps({'session_id':key,'arm':arm,'predictions':len(results),'gold_read':False,'scored':False}))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--requests',type=Path,required=True)
    p.add_argument('--arm',choices=['base','adapter'],required=True);args=p.parse_args();run(args.requests,args.arm)
