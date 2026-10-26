"""Explicit frozen-config inference. No gold scoring or protected-set discovery."""
import argparse
import json
from pathlib import Path

from tacticscopilot.ai import ministral_unified_interface as interface,ministral_recovery_interface as legacy
from tacticscopilot.ai.experimental_predictions import fingerprint
from infer_ministral_recovery import load_request
from infer_ministral_experimental_pair import restore_adapter
import run_ministral_unified as run
from prepare_ministral_unified import ROOT,AREA,read,pin,checkpoint,write


def check_release():
 r=read(AREA/'release.json');pin(r,'release_id');p,d=run.check()
 assert r['plan_id']==p['plan_id']and r['dataset_id']==d['dataset_id']and not r['production_authorized']
 assert r['inference_interface_sha256']==checkpoint.digest(__file__)
 assert r['transport_sha256']==checkpoint.digest(ROOT/'src/tacticscopilot/ai/ministral_unified_interface.py')
 assert checkpoint.authenticate_assets()==p['checkpoint_assets']
 for directory,key in [(ROOT/'.local_corpus/ministral_supervision_recovery/candidate_c/adapter','step216_adapter_files'),
  (ROOT/'.local_corpus/ministral_safety_qualification/corrective/adapter','step217_adapter_files')]:
  assert all(checkpoint.digest(directory/f)==h for f,h in r[key].items())
 if r['new_adapter_files']:assert all(checkpoint.digest(AREA/'new/adapter'/f)==h for f,h in r['new_adapter_files'].items())
 return r,p


def main(path=None,configuration=None):
 release,p=check_release()
 if path is None:
  print(json.dumps({'check':'PASS','release_id':release['release_id'],'inference_requests':0,
   'independent_evaluation_ready':release['independent_evaluation_ready']}));return
 if configuration is None:raise ValueError('EXPLICIT_FROZEN_CONFIGURATION_REQUIRED')
 assert configuration in release['configurations'];spec=release['configurations'][configuration]
 request=load_request(path);legacy.validate_request(request)
 session=fingerprint({'request':request,'configuration':configuration,'release_id':release['release_id']})
 external=ROOT/'.local_corpus/ministral_unified_inference'/release['release_id']
 directory=external/'sessions'/session;directory.mkdir(parents=True,exist_ok=False)
 (external/'budget').mkdir(exist_ok=True);(external/'records').mkdir(exist_ok=True)
 original=run.reserve;run.AREA=external;run.prior.previous.prior_study.AREA=external
 def reserve(*args,**kwargs):
  assert len(list((external/'budget').glob('attempt-*.json')))<192,'EXTERNAL_REQUEST_LIMIT'
  return original(*args,**kwargs)
 run.reserve=reserve;run.prior.previous.prior_study.reserve=reserve
 external_plan=dict(p);external_plan['reused_preflight_records']=[] # Study-only cache cannot enter a new session.
 rt=run.Runtime(external_plan);rt.load();rt.use('base');weight=spec['weights'];protocol=spec['protocol']
 if weight!='base':
  paths={'step216':ROOT/'.local_corpus/ministral_supervision_recovery/candidate_c/adapter',
   'step217':ROOT/'.local_corpus/ministral_safety_qualification/corrective/adapter','new':AREA/'new/adapter'}
  restore_adapter(rt.model,paths[weight]);rt.arm=weight
 try:
  if protocol=='legacy':
   def predict(c,head):return rt.call(c,head,'unchanged','explicit_gold_free')['parsed']
   result=legacy.decide(request,predict)
  else:
   def predict(c,head,support):return rt.generate_unified(c,head,protocol,'explicit_gold_free',support)['parsed']
   result=interface.decide(request,predict,protocol)
  write(directory/'prediction.json',result)
  print(json.dumps({'session_id':session,'configuration':configuration,'gold_accessed':False,'scored':False,'publication_authorized':False}))
 finally:rt.stop.set()


if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--request-file',type=Path)
 p.add_argument('--configuration');a=p.parse_args();assert a.check!=bool(a.request_file);main(a.request_file,a.configuration)
