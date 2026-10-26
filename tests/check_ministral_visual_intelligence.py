"""Gold-free package authentication only. This command cannot run inference."""
import json
from prepare_ministral_visual_intelligence import ROOT,AREA,read,pin,checkpoint
from tacticscopilot.ai import ministral_visual_intelligence as vision


def check():
 release=read(AREA/'release.json');pin(release,'release_id');registry=read(AREA/'artifact_registry.json');pin(registry,'registry_id')
 assert registry['registry_id']==release['registry_id']and registry['no_questions_or_gold']and release['gold_free']
 for f,h in{**release['interfaces'],**release['original_model_implementation']}.items():assert checkpoint.digest(ROOT/f)==h
 for identifier,metadata in registry['artifacts'].items():
  vision.authenticate((AREA/'images'/(identifier+'.png')).read_bytes(),metadata,_token=vision.TOKEN)
 vision.authenticate((AREA/'real.png').read_bytes(),registry['real']['metadata'],_token=vision.TOKEN)
 import os
 from pathlib import Path
 assert checkpoint.digest(Path(os.environ['LOCALAPPDATA'])/'Programs/Ollama/ollama.exe')==release['runtime_sha256']
 for layer in release['pixel_model']['layers']:
  path=ROOT/'.local_corpus/elite_tournament/models/blobs'/('sha256-'+layer['sha256'])
  assert path.stat().st_size==layer['bytes']and checkpoint.digest(path)==layer['sha256']
 assert checkpoint.authenticate_assets()==release['checkpoint_assets']
 assert all(checkpoint.digest(ROOT/'.local_corpus/ministral_supervision_recovery/candidate_c/adapter'/n)==h for n,h in release['step216_adapter_files'].items())
 assert not release['production_authorized']and not release['protected_evaluations_accessed']
 print(json.dumps({'check':'PASS','release_id':release['release_id'],'model_calls':0,'gold_read':False,
  'recommendation':release['recommendation'],'production_authorized':False}))


if __name__=='__main__':
 import sys
 assert sys.argv[1:]==['--check'];check()
