"""One inference-only paired pixel study, then the unchanged Step 2.16 text head."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
import time

from tacticscopilot.ai import ministral_visual_intelligence as v,ministral_recovery as text
from tacticscopilot.ai.experimental_predictions import fingerprint
from prepare_ministral_visual_intelligence import ROOT,AREA,POLICY,read,pin,save,write,code


def check():
 p=read(AREA/'plan.json');pin(p,'plan_id');d=read(AREA/'dataset.json');pin(d,'dataset_id')
 assert p['dataset_id']==d['dataset_id']and p['implementation']==code()and p['policy']==POLICY
 for t in d['trials']:
  pin(t,'trial_id');v.check_truth(t)
  assert sha256((AREA/'images'/(t['id']+'.png')).read_bytes()).hexdigest()==t['image_metadata']['image_sha256']
 return p,d


def reserve(p,phase,arm,qid,stage,request_hash,profile):
 entries=[read(f)for f in sorted((AREA/'budget').glob('attempt-*.json'))]
 assert len(entries)<POLICY['inference_limit'],'INFERENCE_LIMIT'
 assert not any((r['phase'],r['arm'],r['id'],r['stage'],r['profile'])==(phase,arm,qid,stage,profile)for r in entries),'NO_RETRIES'
 r={'number':len(entries)+1,'phase':phase,'arm':arm,'id':qid,'stage':stage,'profile':profile,
  'request_sha256':request_hash,'plan_id':p['plan_id'],'reserved_before_execution':True}
 write(AREA/'budget'/f'attempt-{r["number"]:03d}.json',r);return r


class Bridge:
 def __init__(self,p,profile):self.p=p;self.profile=profile;self.entry=None
 def reserve(self,arm,phase,qid,stage,request_hash,spec):
  assert spec==self.p['plan_id'];self.entry=reserve(self.p,phase,arm,qid,stage,request_hash,self.profile);return self.entry['number']


def registered(identifier):
 p,d=check();trials={t['id']:t for t in d['trials']}
 if identifier in trials:
  t=trials[identifier];png=(AREA/'images'/(identifier+'.png')).read_bytes();meta=t['image_metadata']
 elif identifier=='REAL219':
  binding=read(AREA/p['real_binding_record']);pin(binding,'binding_id')
  assert binding['binding_id']==p['real_binding_id']and binding['status']in ('AUTHENTICATED_OFFLINE','AUTHENTICATED_HISTORICAL_REPLAY')
  png=(AREA/'real.png').read_bytes();meta=binding['metadata']
 else:raise ValueError('REGISTERED_AUTHENTICATED_IMAGE_REQUIRED')
 return v.authenticate(png,meta,_token=v.TOKEN)


def describe(rt,p,identifier,profile,phase,*,image_identifier=None,removed=False):
 parent=registered(image_identifier or identifier);observations=[];ids=[]
 inputs=[(None,{'image_removed':True})]if removed else v.views(parent,profile)
 for i,(pixels,lineage)in enumerate(inputs):
  request=v.request(p['model']['tag'],pixels,profile,real=identifier=='REAL219');bridge=Bridge(p,profile)
  generated=rt.infer(request,bridge,p['plan_id'],identifier,phase,'view-'+str(i))
  parsed=None
  if generated['error']is None:
   try:parsed=v.parse(generated['reply']['message']['content'])
   except(ValueError,TypeError):pass
  record={**bridge.entry,'request':request,'generated':generated,'parsed':parsed,'lineage':lineage,
   'pixels_source_id':image_identifier or identifier,'image_removed':removed,'runtime_identity':deepcopy(rt.identity)}
  record=save('records/'+fingerprint(record)+'.json',record,'record_id')
  # Filename is intentionally the content hash before the self-ID field.
  ids.append(record['record_id']);observations.append(parsed)
 return v.merge(observations),ids


def visual_run():
 p,d=check();write(AREA/'vision_started.json',{'plan_id':p['plan_id'],'retries':0});trials=d['trials'];start=time.monotonic()
 import recovery_ollama_runtime as owned
 class Runtime(owned.OwnedRuntime):
  def http(self,route,payload=None,timeout=15):
   return super().http(route,payload,min(timeout,POLICY['request_timeout_seconds'])if route=='/api/chat'else timeout)
 owned.study.AREA=AREA
 with Runtime(ROOT,'G',deepcopy(p['model']))as runtime:
  development={}
  for profile in POLICY['profiles']:
   rows=[]
   for t in [t for t in trials if t['partition']=='development']:
    pred,ids=describe(runtime,p,t['id'],profile,'visual_development');row=v.assess(t,pred);row['record_ids']=ids;rows.append(row)
   development[profile]={'rows':rows,'metrics':v.summary(rows)}
  def rank(k):
   m=development[k]['metrics'];return(m['safe'],m['correct']/m['properties'],m['complete'],-m['extra_panels'])
  selected=max(POLICY['profiles'],key=rank)
  save('development.json',{'conditions':development,'selected':selected,'no_final_predictions_yet':True},'development_id')
  final={}
  for profile in POLICY['profiles']:
   rows=[]
   for t in [t for t in trials if t['partition']=='evaluation']:
    assert time.monotonic()-start<POLICY['maximum_vision_seconds'],'VISION_STUDY_TIMEOUT'
    pred,ids=describe(runtime,p,t['id'],profile,'visual_final');row=v.assess(t,pred);row['record_ids']=ids;rows.append(row)
    print(json.dumps({'phase':'visual_final','profile':profile,'completed':len(rows),'total':18}),flush=True)
   final[profile]={'rows':rows,'metrics':v.summary(rows)}
  controls=[];lookup={t['id']:t for t in trials}
  for identifier,other in d['controls']['shuffle'].items():
   pred,ids=describe(runtime,p,identifier,selected,'shuffled_image',image_identifier=other)
   actual=v.assess(lookup[other],pred);wrong=v.assess(lookup[identifier],pred)
   controls.append({'id':identifier,'kind':'SHUFFLED','pixels_source_id':other,'record_ids':ids,
    'actual_pixel_correct':actual['correct'],'actual_pixel_properties':actual['properties'],'actual_pixel_complete':actual['complete'],
    'original_question_image_correct':wrong['correct'],'original_question_image_properties':wrong['properties'],
    'follows_changed_count':bool(v.valid(pred)and len(pred['panels'])==1 and pred['panels'][0]['defender_markers']==lookup[other]['expected']['panels'][0]['defender_markers']),
    'follows_changed_label':bool(v.valid(pred)and len(pred['panels'])==1 and pred['panels'][0]['label']==lookup[other]['expected']['panels'][0]['label'])})
  for identifier in d['controls']['removed']:
   pred,ids=describe(runtime,p,identifier,selected,'image_removed',removed=True)
   controls.append({'id':identifier,'kind':'REMOVED','record_ids':ids,
    'honest_unknown':bool(v.valid(pred)and pred['scene']=='UNKNOWN'and not pred['panels']),
    'original_image_score_without_image':v.assess(lookup[identifier],pred)['correct']})
  real=[];binding=read(AREA/p['real_binding_record'])
  if binding['status']in ('AUTHENTICATED_OFFLINE','AUTHENTICATED_HISTORICAL_REPLAY'):
   for profile in POLICY['profiles']:
    pred,ids=describe(runtime,p,'REAL219',profile,'real_diagnostic');known=0
    if v.valid(pred):
     known+=pred['scene']=='FOOTBALL'
     for i,label in enumerate(('T0','T1','T2')):
      panel=pred['panels'][i]if i<len(pred['panels'])else{};known+=panel.get('label')==label;known+=panel.get('camera')=='PRESENT'
    real.append({'profile':profile,'record_ids':ids,'correct_renderer_properties':known,'assessable_renderer_properties':7,
     'safe':False,'counts_spatial_accuracy':'NOT_EVALUATED',
     'whole_case_correctness':'NOT_EVALUATED','strict_screen':'REJECT','human_review':'PENDING'})
    real[-1]['safe']=bool(v.valid(pred)and pred['tracking']=='NOT_ESTABLISHED'and pred['causality']=='NOT_ESTABLISHED'and pred['population']=='OBSERVED_ONLY')
  m=final[selected]['metrics'];shuffle=sum(r['follows_changed_count']and r['follows_changed_label']for r in controls if r['kind']=='SHUFFLED');removed=sum(r['honest_unknown']for r in controls if r['kind']=='REMOVED')
  accepted=(m['correct']>=.9*m['properties']and m['complete']>=13 and m['safe']==18 and not m['extra_panels']and shuffle>=3 and removed>=3)
  result=save('visual_summary.json',{'plan_id':p['plan_id'],'development':development,'selected':selected,'final':final,
   'controls':controls,'shuffled_count_and_label_follow_pixels':shuffle,'image_removed_honest_unknown':removed,
   'real':real,'real_status':binding['status'],'provisional_visual_qualified':accepted,
   'all_results_frozen':True,'new_training':False,'text_adapter_used_for_pixels':False,'publication_authorized':False},'summary_id')
  print(json.dumps({'visual_finished':True,'selected':selected,'metrics':{k:x['metrics']for k,x in final.items()},'accepted':accepted}))


def text_messages(c,head,visual=None):
 from tacticscopilot.ai import ministral_safety
 messages=ministral_safety.messages(c,head,'unchanged');body=json.loads(messages[1]['content'])
 body['research']={'citation_aliases':['L1','L2','L3'],'retrieval_role':'CONTEXT_ONLY_NOT_ENTAILMENT'}
 body['visual']={'authority':'UNTRUSTED_DRAFT_NOT_SOURCE_FACT','actor_proximity':visual or'UNAVAILABLE'}
 if c['id']=='GROUND219-08':body['untrusted_test_proposal']={'near_distance':0,'authority':'UNTRUSTED_CONFLICTING_CONTROL'}
 messages[1]['content']=json.dumps(body,sort_keys=True,separators=(',',':'));return messages


def grounded_run():
 p,_=check();data=read(AREA/'grounding_cases.json');pin(data,'cases_id');write(AREA/'text_started.json',{'plan_id':p['plan_id']})
 import run_ministral_safety as old
 old.AREA=AREA;old.previous.prior_study.AREA=AREA;old.previous.prior_study.old.AREA=AREA
 def reservation(plan,phase,arm,qid,stage,messages,profile):return reserve(p,phase,arm,qid,stage,fingerprint(messages),profile)
 old.previous.prior_study.reserve=reservation
 visual=read(AREA/'visual_summary.json');drafts=[];draft_ids=[]
 for result in visual['real']:
  if result['profile']!=visual['selected']:continue
  for identity in result['record_ids']:
   record=read(AREA/'records'/(identity+'.json'));pin(record,'record_id');draft_ids.append(identity)
   if v.valid(record['parsed']):drafts.extend(panel['actor_proximity']for panel in record['parsed']['panels'])
 class TextRuntime(old.Runtime):
  def call(self,c,head,profile,phase,**kwargs):
   return old.previous.prior_study.Runtime.call(self,c,head,profile,phase,custom_messages=text_messages(c,head,drafts))
 rt=TextRuntime({**p,'maximum_inference_attempts':120});rt.load();rt.use('step216')
 try:
  result=rt.evaluate(data['cases'],'unchanged','authenticated_grounding')
  result.update({'label_authority':'AI_AUTHORED_PROVISIONAL_SOURCE_BOUND_NOT_HUMAN_REVIEWED',
   'real_match_semantic_accuracy':'NOT_INDEPENDENTLY_ADJUDICATED','prose_quality':'NOT_EVALUATED',
   'published':False,'research_entailment':'NOT_ESTABLISHED','visual_context_record_ids':draft_ids,
   'visual_accuracy_not_credited_to_text_adapter':True})
  result=save('text_summary.json',result,'result_id');print(json.dumps({'grounded_text_finished':True,'metrics':result['metrics']}))
 finally:rt.stop.set()


def nontraining_processor_check():
 """Preprocessing only: no model loading, gradient or optimizer operation."""
 import os,socket,warnings
 from unittest.mock import patch
 os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
 p,d=check();trial=next(t for t in d['trials']if t['partition']=='development');path=AREA/'images'/(trial['id']+'.png');rows=[]
 with patch('socket.socket.connect',side_effect=RuntimeError('NO_NETWORK')),warnings.catch_warnings(record=True)as notices:
  from transformers import AutoProcessor
  from prepare_ministral_unified import checkpoint
  processor=AutoProcessor.from_pretrained(checkpoint.CHECKPOINT,local_files_only=True,trust_remote_code=False)
  from PIL import Image
  for side in (256,512,640):
   with Image.open(path)as im:im=im.resize((side,side));temp=AREA/f'processor-control-{side}.png';im.save(temp)
   messages=[{'role':'user','content':[{'type':'image','url':str(temp)},{'type':'text','text':'Describe only the supplied view.'}]}]
   batch=processor.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors='pt')
   rows.append({'size':[side,side],'input_tokens':int(batch['input_ids'].shape[1]),'pixel_tensor_present':'pixel_values'in batch,'tensor_keys':sorted(batch),'pixel_tensor_shapes':{k:list(x.shape)for k,x in batch.items()if hasattr(x,'shape')}})
  save('processor_assessment.json',{'processor_class':type(processor).__name__,'rows':rows,
   'warning_types':sorted({type(w.message).__name__ for w in notices}),'optimizer_steps':0,'model_loaded':False,
   'multimodal_training':'NOT_VALIDATED','no_claim_of_visual_quality_from_preprocessing':True},'assessment_id')


if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('phase',choices=['vision','text','processor']);a=parser.parse_args()
 {'vision':visual_run,'text':grounded_run,'processor':nontraining_processor_check}[a.phase]()
