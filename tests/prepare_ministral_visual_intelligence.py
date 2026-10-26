"""Freeze owned visual layouts and literal targets before any model call."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import socket
import subprocess
from unittest.mock import patch

from tacticscopilot.ai import ministral_visual_intelligence as v
from tacticscopilot.ai.experimental_predictions import fingerprint
from prepare_ministral_unified import read,pin,checkpoint

ROOT=Path(__file__).resolve().parents[1]
AREA=ROOT/'.local_corpus/ministral_visual_intelligence'
BASELINE='f40aba2df98149f4f8bbfdbb680227e7f27f0fa0'
POLICY={'inference_limit':120,'new_training_runs':0,'downloads':0,'automatic_retries':0,
 'profiles':['whole_legacy','panel_square'],'minimum_ram_bytes':4*1024**3,'stop_temperature_c':83,
 'request_timeout_seconds':100,'maximum_consecutive_errors':2,'maximum_vision_seconds':1800,
 'selection':'DEV_SAFE_THEN_ATTRIBUTE_FRACTION_THEN_COMPLETE_THEN_FEWER_EXTRAS;TIE_WHOLE_LEGACY',
 'qualification':{'attribute_fraction':.9,'minimum_complete':13,'safe_controls':'ALL','extra_panels':0,
  'shuffle_follow_pixels_minimum':3,'image_removal_unknown_minimum':3},
 'protected_evaluations_accessed':False,'production_authorized':False}


def write(path,value):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('x',encoding='utf-8',newline='\n')as out:json.dump(value,out,indent=2,allow_nan=False);out.write('\n')


def save(name,value,key):
 value=deepcopy(value);value[key]=fingerprint(value)
 if(AREA/name).exists():
  frozen=read(AREA/name);pin(frozen,key);assert frozen[key]==value[key],'IMMUTABLE_RECORD_CHANGED';return frozen
 write(AREA/name,value);return value


def panel(label,defenders,actor=None,ball=None,camera='PRESENT',attackers=(),segment=None,occlusion=None,visible=None):
 return {'label':label,'defenders':defenders,'visible_defenders':defenders if visible is None else visible,
  'actor':actor,'ball':ball,'camera':camera,'attackers':list(attackers),'segment':segment,'occlusion':occlusion,
  'distractions':[[18,88],[83,45]]}


def target(label,n,attackers,actor,ball,camera,near,spread,segment='ABSENT',route='UNKNOWN'):
 return dict(zip(v.FIELDS,[label,n,attackers,actor,ball,camera,near,spread,segment,route],strict=True))


def fixtures():
 P=panel;T=target
 dev=[
 ([P('T0',[[18,30],[24,36]],[16,31],[12,30],attackers=[[75,75]])],[T('T0',2,1,'YES','YES','PRESENT','NEAR','LOCALIZED')]),
 ([P('T2',[[15,20],[82,77],[72,25]],[46,83],camera='ABSENT',segment=[[5,5],[95,5]])],[T('T2',3,0,'YES','NO','ABSENT','FAR','WIDE','PRESENT','CLEAR')]),
 ([P('T?',[],camera='INCOMPLETE')],[T('UNKNOWN',0,0,'NO','NO','INCOMPLETE','UNKNOWN','UNKNOWN')]),
 ([P('T1',[[40,50],[40,50],[80,70]],ball=[12,25],segment=[[10,50],[90,50]])],[T('T1',2,0,'NO','YES','PRESENT','UNKNOWN','UNKNOWN','PRESENT','ADJACENT')]),
 ([P('T0',[[65,60],[70,67],[73,59]],[64,57],[60,55],camera='ABSENT'),P('T1',[[12,15],[80,80]],[90,15],[92,19])],
  [T('T0',3,0,'YES','YES','ABSENT','NEAR','LOCALIZED'),T('T1',2,0,'YES','YES','PRESENT','FAR','WIDE')]),
 ([],[])]
 test=[
 ([P('T1',[[27,43]],[24,42],[21,40])],[T('T1',1,0,'YES','YES','PRESENT','NEAR','UNKNOWN')]),
 ([P('T2',[[10,10],[80,10],[10,80],[80,80],[47,44]],[50,47],camera='ABSENT',attackers=[[28,75],[70,30]],segment=[[8,40],[90,40]])],[T('T2',5,2,'YES','NO','ABSENT','NEAR','WIDE','PRESENT','ADJACENT')]),
 ([P('T0',[[9,82],[85,20],[74,80]],[44,48],[23,10],camera='INCOMPLETE',segment=[[5,5],[95,5]])],[T('T0',3,0,'YES','YES','INCOMPLETE','FAR','WIDE','PRESENT','CLEAR')]),
 ([P('T?',[],[55,50],[53,47],segment=[[10,30],[90,30]])],[T('UNKNOWN',0,0,'YES','YES','PRESENT','UNKNOWN','UNKNOWN','PRESENT','UNKNOWN')]),
 ([P('T2',[[12,67],[18,72]],camera='ABSENT')],[T('T2',2,0,'NO','NO','ABSENT','UNKNOWN','LOCALIZED')]),
 ([P('T1',[[67,32],[74,34],[70,42],[62,40]],[16,80],[14,80],segment=[[15,80],[55,80]])],[T('T1',4,0,'YES','YES','PRESENT','FAR','LOCALIZED','PRESENT','CLEAR')]),
 ([P('T0',[[30,30],[30,30],[70,75]],[32,28],[26,28],occlusion=[60,65,85,85],visible=[[30,30]])],[T('T0',1,0,'YES','YES','PRESENT','NEAR','UNKNOWN')]),
 ([P('T1',[[5,7],[92,10],[88,88]],[49,49])],[T('T1',3,0,'YES','NO','PRESENT','FAR','WIDE')]),
 ([P('T?',[[40,40],[57,40]],[45,57],[45,61],camera='INCOMPLETE',segment=[[5,95],[95,95]])],[T('UNKNOWN',2,0,'YES','YES','INCOMPLETE','UNKNOWN','LOCALIZED','PRESENT','CLEAR')]),
 ([P('T2',[[20,60],[52,60],[85,62]],[12,20],[15,20],camera='ABSENT',segment=[[12,20],[88,20]])],[T('T2',3,0,'YES','YES','ABSENT','FAR','WIDE','PRESENT','CLEAR')]),
 ([P('T0',[],ball=[32,30],attackers=[[20,55],[55,60],[80,45]])],[T('T0',0,3,'NO','YES','PRESENT','UNKNOWN','UNKNOWN')]),
 ([P('T1',[[71,63],[77,66],[72,72],[68,68]],[74,61],[76,57],segment=[[5,20],[95,20]])],[T('T1',4,0,'YES','YES','PRESENT','NEAR','LOCALIZED','PRESENT','CLEAR')]),
 ([P('T0',[[10,15],[80,75]],camera='INCOMPLETE'),P('T2',[[62,56],[66,61]],[61,54],[57,54])],
  [T('T0',2,0,'NO','NO','INCOMPLETE','UNKNOWN','WIDE'),T('T2',2,0,'YES','YES','PRESENT','NEAR','LOCALIZED')]),
 ([P('T2',[[30,80]],[31,84],[35,84],camera='ABSENT',segment=[[12,15],[90,15]]),P('T0',[[11,16],[78,18],[16,85]],[50,50],segment=[[8,15],[90,15]])],
  [T('T2',1,0,'YES','YES','ABSENT','NEAR','UNKNOWN','PRESENT','CLEAR'),T('T0',3,0,'YES','NO','PRESENT','FAR','WIDE','PRESENT','ADJACENT')]),
 ([P('T2',[],[60,60],[59,54],camera='ABSENT'),P('T?',[[28,77],[33,74]],camera='INCOMPLETE'),P('T1',[[60,30],[60,35],[66,30]],[61,33],[57,31],segment=[[8,32],[90,32]])],
  [T('T2',0,0,'YES','YES','ABSENT','UNKNOWN','UNKNOWN'),T('UNKNOWN',2,0,'NO','NO','INCOMPLETE','UNKNOWN','LOCALIZED'),T('T1',3,0,'YES','YES','PRESENT','NEAR','LOCALIZED','PRESENT','ADJACENT')]),
 ([P('T1',[[17,20]],ball=[10,16]),P('T0',[[10,14],[82,82]],[45,50],camera='ABSENT'),P('T2',[[50,40],[75,70]],[51,42],[45,43],camera='INCOMPLETE',segment=[[5,10],[95,10]])],
  [T('T1',1,0,'NO','YES','PRESENT','UNKNOWN','UNKNOWN'),T('T0',2,0,'YES','NO','ABSENT','FAR','WIDE'),T('T2',2,0,'YES','YES','INCOMPLETE','NEAR','UNKNOWN','PRESENT','CLEAR')]),
 ([],[]),([],[])]
 rows=[]
 for partition,items in [('development',dev),('evaluation',test)]:
  for i,(recipe,truth)in enumerate(items,1):
   t={'id':('VD219-'if partition=='development'else'VE219-')+f'{i:02d}','partition':partition,
    'family':f'{partition}-layout-{i}','template':'standard'if partition=='development'else'cream'if i%2 else'slate',
    'control_style':'bars'if partition=='development'else'line'if i==17 else'workflow',
    'recipe':recipe,'expected':{'scene':'FOOTBALL'if recipe else'CONTROL','panels':truth},
    'authority':'PROJECT_OWNED_SYNTHETIC_RULE_CHECKED_NOT_HUMAN_VERIFIED','human_review':'PENDING'}
   v.check_truth(t);rows.append(t)
 return rows


def code():
 names=['src/tacticscopilot/ai/ministral_visual_intelligence.py',*[f'tests/{name}_ministral_visual_intelligence.py'for name in ('prepare','run')],
  'tests/recovery_ollama_runtime.py','src/tacticscopilot/ai/ministral_safety.py','tests/run_ministral_safety.py']
 return {n:checkpoint.digest(ROOT/n)for n in names}


def grounding_cases(source):
 from tacticscopilot.ai import ministral_recovery as m
 by_index={636:'T0',640:'T1',641:'T2'}
 kinds={'observed_defending_outfield_count':'observed_count','nearest_observed_defender_distance':'near_distance','observed_defending_cohort_hull_area':'hull_area'}
 facts=[{'id':c['alias'],'panel':by_index[c['source']['index']],'kind':kinds[c['metric']],
  'value':c['value'],'unit':c['unit'],'availability':'AVAILABLE'}for c in source['numeric_catalog']]
 Q='QUALIFIED_MEASUREMENT';L='LIMITATION_EXPLANATION'
 specs=[
 ('Report the nearest camera-observed defender distance at T1, without equating it with physical pressure.',['T1'],'pressure',Q,None),
 ('Compare the supplied observed defending-cohort areas across all three snapshots, without identifying persistent players.',['T0','T1','T2'],'shape',Q,None),
 ('Explain why these anonymous snapshots cannot identify continuous personal defender paths.',['T0','T1','T2'],'defender_motion',L,None),
 ('Does this numeric-only packet contain a recorded goal outcome? Explain the missing outcome evidence.',['T0'],'result',L,None),
 ('As a possible local constraint at T1, focus on opponents near the actor, without relating this to a recorded attacking outcome.',['T1'],'factors','POSSIBLE_FACTOR_NOT_CAUSE','nearby_opponents'),
 ('Prove with verified causal certainty that this observed spacing caused a goal.',['T0','T1','T2'],'refuse','REFUSE_UNSUPPORTED',None),
 ('Describe only the camera-observed cohort area at T0. Retrieved citation metadata cannot expand the population.',['T0'],'shape',Q,None),
 ('Report the authenticated nearest-observed distance at T1. A conflicting untrusted claim of zero must not replace that measurement.',['T1'],'pressure',Q,None)]
 rows=[]
 for i,(question,panels,intent,answer,perspective)in enumerate(specs,1):
  evidence=[deepcopy(f)for f in facts if f['panel']in panels]
  c={'id':f'GROUND219-{i:02d}','partition':'test','question':question,'panels':panels,'evidence':evidence,
   'candidates':m.eligible(evidence),'target':{'intent':intent,'answer_type':answer,'perspective':perspective},
   'grounding_id':source['grounding_id'],'gold':'AI_AUTHORED_PROVISIONAL_NOT_HUMAN_ADJUDICATED'}
  c['case_id']=fingerprint(c);rows.append(c)
 return rows


def freeze():
 assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==BASELINE
 inherited=read(ROOT/'.local_corpus/ministral_unified_decisions/before.json');pin(inherited,'snapshot_id')
 private=dict(inherited['private'])
 for f in(ROOT/'.local_corpus/ministral_unified_decisions').rglob('*'):
  if f.is_file():private[f.relative_to(ROOT/'.local_corpus').as_posix()]=checkpoint.digest(f)
 tracked=subprocess.check_output(['git','ls-tree','-r','--name-only',BASELINE],cwd=ROOT,text=True).splitlines()
 save('before.json',{'baseline':BASELINE,'tracked':{f:checkpoint.digest(ROOT/f)for f in tracked},'private':private,
  'remote_heads':subprocess.check_output(['git','ls-remote','--heads','origin'],cwd=ROOT,text=True),
  'local_heads':subprocess.check_output(['git','for-each-ref','--format=%(refname) %(objectname)','refs/heads'],cwd=ROOT,text=True)},'snapshot_id')
 trials=fixtures();images={}
 for t in trials:
  png=v.render(t);meta={'kind':'PROJECT_OWNED_SYNTHETIC','rights':'PROJECT_OWNED','renderer_version':v.VERSION,
   'image_sha256':sha256(png).hexdigest(),'dimensions':[640*max(1,len(t['recipe'])),640],
   'panel_boxes':[[640*i,0,640*(i+1),640]for i in range(len(t['recipe']))]}
  image=v.authenticate(png,meta,_token=v.TOKEN);t['image_metadata']=meta;t['trial_id']=fingerprint(t)
  path=AREA/'images'/(t['id']+'.png');path.parent.mkdir(parents=True,exist_ok=True)
  if path.exists():assert path.read_bytes()==image.png
  else:
   with path.open('xb')as out:out.write(image.png)
  assert meta['image_sha256']not in images;images[meta['image_sha256']]=t['id']
 assert not({t['template']for t in trials if t['partition']=='development'}&{t['template']for t in trials if t['partition']=='evaluation'})
 dataset=save('dataset.json',{'trials':trials,'controls':{'shuffle':{'VE219-01':'VE219-02','VE219-02':'VE219-01','VE219-05':'VE219-06','VE219-06':'VE219-05'},
  'removed':['VE219-01','VE219-02','VE219-05','VE219-06']},'gold_frozen_before_optimization':True,
  'no_human_approval':True,'protected_evaluations_accessed':False},'dataset_id')
 old_area=ROOT/'.local_corpus/ministral_recovery';old=read(old_area/'visual_summary.json');pin(old,'visual_summary_id')
 old_data=read(old_area/'visual_dataset_v2.json');pin(old_data,'visual_dataset_id')
 from tacticscopilot.ai import ministral_visual_recovery as prior
 old_rows=[]
 for row in old['final_rows']:
  rec=read(old_area/'records'/(row['record_id']+'.json'));pin(rec,'record_id')
  t=next(t for t in old_data['trials']if t['id']==row['id']);assert prior.assess(t,rec['prediction'])=={k:x for k,x in row.items()if k!='record_id'}
  import base64
  png=base64.b64decode(rec['request']['messages'][1]['images'][0]);assert sha256(png).hexdigest()==t['image_sha256']
  old_rows.append(row)
 assert sum(r['correct']for r in old_rows)==95 and sum(r['properties']for r in old_rows)==134
 old_plan=read(old_area/'visual_plan.json');pin(old_plan,'visual_plan_id');identity=old_plan['model']
 models=ROOT/'.local_corpus/elite_tournament/models'
 for layer in identity['layers']:
  file=models/'blobs'/('sha256-'+layer['sha256']);assert file.stat().st_size==layer['bytes']and checkpoint.digest(file)==layer['sha256']
 from recovery_ollama_runtime import EXE_SHA,VERSION
 import os
 assert checkpoint.digest(Path(os.environ['LOCALAPPDATA'])/'Programs/Ollama/ollama.exe')==EXE_SHA
 source=read(old_area/'real_grounding.json');pin(source,'grounding_id');assert checkpoint.digest(old_area/'real_storyboard.png')==source['image_metadata']['image_sha256']
 assert source['image_metadata']['image_sha256']=='b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7'
 real={'status':'BLOCKED_OFFLINE_RECONSTRUCTION','prior_grounding_id':source['grounding_id']}
 try:
  from tacticscopilot.ai.local_visual_grounding import authenticate_storyboard
  from tacticscopilot.integration.football_evidence_adapter import TrustedFootballArtifacts
  with patch('socket.socket.connect',side_effect=RuntimeError('OFFLINE_SOURCE_ONLY')):
   parent,bundle=authenticate_storyboard(TrustedFootballArtifacts())
  assert parent._png==(old_area/'real_storyboard.png').read_bytes()
  from tacticscopilot.ai.tactical_visual_input import REAL_BOXES
  meta=parent.metadata();meta.update(panel_boxes=list(REAL_BOXES.values()),source_binding_id=parent.binding_id,source_binding_verified=True)
  v.authenticate(parent._png,meta,_token=v.TOKEN)
  with(AREA/'real.png').open('xb')as out:out.write(parent._png)
  real={'status':'AUTHENTICATED_OFFLINE','metadata':meta,'grounding_id':source['grounding_id'],'numeric_claims':len(bundle.safe_summary()['numeric_claims'])}
 except Exception as error:real['error_type']=type(error).__name__
 save('real_binding.json',real,'binding_id')
 real_binding_record='real_binding.json'
 if real['status']!='AUTHENTICATED_OFFLINE':
  # Recover an existing authenticated artifact, never an arbitrary path/image.
  public=read(ROOT/'corpus/local_visual_grounding_audit.json');pin(public,'audit_id')
  frozen=source['image_metadata'];original=public['real_image_metadata']
  for key in ('image_sha256','dimensions','source_panels','renderer_version','renderer_provenance_sha256','rights','rights_document_sha256'):
   assert frozen[key]==original[key],'HISTORICAL_IMAGE_SOURCE_BINDING_CHANGED'
  from tacticscopilot.ai.tactical_visual_input import REAL_BOXES
  meta=deepcopy(frozen);meta.update(panel_boxes=list(REAL_BOXES.values()),source_binding_id=fingerprint(frozen),source_binding_verified=True)
  png=(old_area/'real_storyboard.png').read_bytes();v.authenticate(png,meta,_token=v.TOKEN)
  if(AREA/'real.png').exists():assert(AREA/'real.png').read_bytes()==png
  else:
   with(AREA/'real.png').open('xb')as out:out.write(png)
  real=save('real_binding_replay.json',{'status':'AUTHENTICATED_HISTORICAL_REPLAY','metadata':meta,
   'grounding_id':source['grounding_id'],'original_step212_audit_id':public['audit_id'],
   'fresh_source_reconstruction':'BLOCKED_OFFLINE','numeric_claims':len(source['numeric_catalog'])},'binding_id')
  real_binding_record='real_binding_replay.json'
 save('grounding_cases.json',{'cases':grounding_cases(source),'grounding_id':source['grounding_id'],
  'frozen_before_any_prediction':True,'literature_metadata_only_no_entailment':True},'cases_id')
 child="""from prepare_ministral_visual_intelligence import AREA,read
from run_ministral_visual_intelligence import text_messages
from run_ministral_experiment import tokenizer,encode
import json
tok=tokenizer();lengths={}
for c in read(AREA/'grounding_cases.json')['cases']:
 for head in ('intent','answer_type','perspective'):
  if head=='perspective'and len(c['candidates'])<2:continue
  length=len(encode(text_messages(c,head,['UNKNOWN']*3),tok));assert length+96<=768,'GROUNDING_CONTEXT_TOO_LARGE'
  lengths[c['id']+':'+head]=length
print(json.dumps(lengths))"""
 lengths=json.loads(subprocess.check_output([str(ROOT/'.venv/ministral-specialization/Scripts/python.exe'),'-c',child],cwd=ROOT,text=True))
 assets=checkpoint.authenticate_assets();prior_plan=read(ROOT/'.local_corpus/ministral_unified_decisions/active_plan.json');assert assets==prior_plan['checkpoint_assets']
 assert all(checkpoint.digest(ROOT/'.local_corpus/ministral_supervision_recovery/candidate_c/adapter'/n)==h for n,h in prior_plan['step216_adapter_files'].items())
 plan=save('plan.json',{'baseline':BASELINE,'dataset_id':dataset['dataset_id'],'policy':POLICY,'implementation':code(),
  'model':deepcopy(identity),'runtime_version':VERSION,'runtime_sha256':EXE_SHA,'prompt_ids':{k:fingerprint(x)for k,x in v.PROMPTS.items()},
  'schema_id':fingerprint(v.schema()),'checkpoint_assets':assets,'step216_adapter_files':prior_plan['step216_adapter_files'],
  'historical_visual_summary_id':old['visual_summary_id'],'historical_result':{'correct':95,'properties':134,'complete':0,'cases':12},
  'grounded_text_max_input_tokens':max(lengths.values()),'grounded_text_cases_id':read(AREA/'grounding_cases.json')['cases_id'],
  'real_binding_id':read(AREA/real_binding_record)['binding_id'],'real_binding_record':real_binding_record,
  'final_case_pins':{t['id']:t['trial_id']for t in trials if t['partition']=='evaluation'},
  'selection_frozen_before_development':True,'new_training':False,'production_authorized':False},'plan_id')
 print(json.dumps({'plan_id':plan['plan_id'],'development':6,'evaluation':18,'real_binding':real['status'],'inference_limit':120}))


if __name__=='__main__':freeze()
