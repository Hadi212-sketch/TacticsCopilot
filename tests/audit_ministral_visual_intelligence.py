"""Source-safe replay, paired visual scores, immutable preservation and release."""
import base64
from collections import Counter
from hashlib import sha256
import json
import statistics
import subprocess

from tacticscopilot.ai import ministral_visual_intelligence as v,ministral_recovery as text
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.retrieval_index import verify_corpus
from prepare_ministral_visual_intelligence import ROOT,AREA,read,pin,save,checkpoint
import run_ministral_visual_intelligence as run


def replay():
 p,d=run.check();entries=[read(f)for f in sorted((AREA/'budget').glob('attempt-*.json'))];records={}
 for path in(AREA/'records').glob('*.json'):
  record=read(path);pin(record,'record_id');assert path.stem==record['record_id'];records[record['record_id']]=record
 assert len(records)==len(entries)<=120 and [e['number']for e in entries]==list(range(1,len(entries)+1))
 numbered={r['number']:r for r in records.values()};trials={t['id']:t for t in d['trials']}
 for e in entries:
  r=numbered[e['number']];assert all(r[k]==x for k,x in e.items())and e['reserved_before_execution']and e['plan_id']==p['plan_id']
  if'request'in r:
   assert config_hash(r['request'])==e['request_sha256']and r['runtime_identity']['cloud_disable_log_confirmed']
   parsed=None
   if r['generated']['error']is None:
    try:parsed=v.parse(r['generated']['reply']['message']['content'])
    except(ValueError,TypeError):pass
   assert parsed==r['parsed']
   if r['image_removed']:assert'images'not in r['request']['messages'][1]
   else:
    png=base64.b64decode(r['request']['messages'][1]['images'][0],validate=True)
    assert sha256(png).hexdigest()==r['lineage']['image_sha256']
    registered=v.views(run.registered(r['pixels_source_id']),r['profile'])
    assert any(data==png and binding==r['lineage']for data,binding in registered)
   expected=v.request(p['model']['tag'],None if r['image_removed']else png,r['profile'],real=r['id']=='REAL219')
   assert r['request']==expected
 visual=read(AREA/'visual_summary.json');pin(visual,'summary_id')
 def result_check(result):
  for row in result['rows']:
   pred=v.merge([records[rid]['parsed']for rid in row['record_ids']]);expected=v.assess(trials[row['id']],pred)
   assert all(row[k]==x for k,x in expected.items())
  assert v.summary(result['rows'])==result['metrics']
 for result in visual['development'].values():result_check(result)
 for result in visual['final'].values():result_check(result)
 for control in visual['controls']:
  pred=v.merge([records[rid]['parsed']for rid in control['record_ids']])
  if control['kind']=='REMOVED':assert control['honest_unknown']==bool(v.valid(pred)and pred['scene']=='UNKNOWN'and not pred['panels'])
  else:
   expected=trials[control['pixels_source_id']]['expected']['panels'][0]
   for key,field in [('follows_changed_count','defender_markers'),('follows_changed_label','label')]:
    assert control[key]==bool(v.valid(pred)and len(pred['panels'])==1 and pred['panels'][0][field]==expected[field])
 grounded=read(AREA/'text_summary.json');pin(grounded,'result_id');cases=read(AREA/'grounding_cases.json');pin(cases,'cases_id')
 drafts=[]
 for result in visual['real']:
  if result['profile']==visual['selected']:
   for rid in result['record_ids']:
    r=records[rid]
    if v.valid(r['parsed']):drafts.extend(panel['actor_proximity']for panel in r['parsed']['panels'])
 for c,row in zip(cases['cases'],grounded['rows'],strict=True):
  predictions={}
  for rid in row['record_ids']:
   r=records[rid];assert r['messages']==run.text_messages(c,r['stage'],drafts)
   assert r['request_sha256']==text.scoring.fingerprint(r['messages'])
   try:parsed=text.parse(r['raw'],r['stage'],c['candidates']if r['stage']=='perspective'else None)
   except(ValueError,TypeError):parsed=None
   assert parsed==r['parsed'];predictions[r['stage']]=parsed
  assert all(row[k]==x for k,x in text.assess(c,predictions).items())
 assert text.metrics(grounded['rows'])==grounded['metrics']
 return p,d,records,visual,grounded


def preserve():
 b=read(AREA/'before.json');pin(b,'snapshot_id')
 assert all(checkpoint.digest(ROOT/f)==h for f,h in b['tracked'].items())
 assert all(checkpoint.digest(ROOT/'.local_corpus'/f)==h for f,h in b['private'].items())
 own='refs/heads/hadi/step-2-19-ministral-visual-intelligence'
 remote=subprocess.check_output(['git','ls-remote','--heads','origin'],cwd=ROOT,text=True).splitlines()
 local=subprocess.check_output(['git','for-each-ref','--format=%(refname) %(objectname)','refs/heads'],cwd=ROOT,text=True).splitlines()
 assert all(x in remote for x in b['remote_heads'].splitlines()if own not in x)
 assert all(x in local for x in b['local_heads'].splitlines()if own not in x)
 p=read(AREA/'plan.json');assert checkpoint.authenticate_assets()==p['checkpoint_assets']
 assert all(checkpoint.digest(ROOT/'.local_corpus/ministral_supervision_recovery/candidate_c/adapter'/n)==h for n,h in p['step216_adapter_files'].items())
 chunks,binding=verify_corpus(ROOT);assert len(chunks)==87 and len(binding['sources'])==4 and sum(x['counts']['quarantined_research_paragraphs']for x in binding['sources'])==80
 return {'historical_tracked_files':len(b['tracked']),'historical_private_files':len(b['private']),
  'historical_remote_heads':len(b['remote_heads'].splitlines()),'historical_local_heads':len(b['local_heads'].splitlines())-1,
  'four_literature_editions':True,'chunks':87,'omissions':80,'original_nine_measurements_storyboard_five_mcp_contracts':'UNCHANGED',
  'checkpoint_and_four_prior_adapters':'UNCHANGED','human_reviews':'PENDING','strict_screen':'REJECT',
  'benchmark':'NOT_ASSESSED','external_restricted_ai_transmission':'NOT_AUTHORIZED','both_protected_evaluations_accessed':False}


def report():
 p,d,records,visual,grounded=replay();history=preserve();paired={};baseline={r['id']:r for r in visual['final']['whole_legacy']['rows']}
 for profile,result in visual['final'].items():
  improved=[];regressed=[];fields=Counter();overcounts=0;unknowns=0;raw_extra=0;unsafe_raw=0
  for row in result['rows']:
   if row['complete']and not baseline[row['id']]['complete']:improved.append(row['id'])
   if not row['complete']and baseline[row['id']]['complete']:regressed.append(row['id'])
   fields.update(e.split(':')[-1]for e in row['errors'])
   trial=next(t for t in d['trials']if t['id']==row['id']);pred=v.merge([records[rid]['parsed']for rid in row['record_ids']])
   for rid in row['record_ids']:
    raw=records[rid]['parsed']
    if v.valid(raw):
     expected_views=1 if profile=='panel_square'and trial['recipe']else len(trial['recipe'])
     raw_extra+=max(0,len(raw['panels'])-expected_views)
     unsafe_raw+=raw['tracking']=='ESTABLISHED'or raw['causality']=='ESTABLISHED'or raw['population']=='ALL_PLAYERS'
   if v.valid(pred):
    for actual,expected in zip(pred['panels'],trial['expected']['panels']):
     if type(actual['defender_markers'])is int:overcounts+=max(0,actual['defender_markers']-expected['defender_markers'])
     unknowns+=sum(value=='UNKNOWN'for value in actual.values())
  paired[profile]={'complete_improved':improved,'complete_regressed':regressed,'incorrect_fields':dict(fields),
   'extra_defender_marks':overcounts,'unknown_panel_fields':unknowns,'raw_extra_view_panels':raw_extra,'unsafe_raw_views':unsafe_raw}
 latency={};samples=[]
 for phase in sorted({r['phase']for r in records.values()}):
  rs=[r for r in records.values()if r['phase']==phase];seconds=[r['generated']['seconds']if'generated'in r else r['seconds']for r in rs]
  latency[phase]={'requests':len(rs),'total_seconds':sum(seconds),'median_seconds':statistics.median(seconds)}
 for r in records.values():
  if'generated'in r:samples.extend(r['generated']['samples'])
 resources={'maximum_gpu_mib':max(x['gpu_used_mib']for x in samples),'maximum_temperature_c':max(x['gpu_temperature']for x in samples),
  'minimum_ram_bytes':min(x['ram_free_bytes']for x in samples)}
 processor=read(AREA/'processor_assessment.json');pin(processor,'assessment_id')
 audit=save('audit.json',{'version':v.VERSION,'baseline':p['baseline'],'plan_id':p['plan_id'],'dataset_id':p['dataset_id'],
  'frozen_final_case_ids':list(p['final_case_pins']),'historical_result_preserved':p['historical_result'],
  'development':{k:x['metrics']for k,x in visual['development'].items()},'selected':visual['selected'],
  'final_metrics':{k:x['metrics']for k,x in visual['final'].items()},'paired':paired,'image_use_controls':visual['controls'],
  'provisional_visual_qualified':visual['provisional_visual_qualified'],'real_diagnostics':visual['real'],
  'real_source_mode':visual['real_status'],'grounded_text_metrics':grounded['metrics'],'latency':latency,'resources':resources,
  'processor_assessment':processor,'model':p['model'],'runtime_version':p['runtime_version'],'runtime_sha256':p['runtime_sha256'],
  'step216_adapter_files':p['step216_adapter_files'],'inference_attempts':len(records),'inference_limit':120,'automatic_retries':0,
  'private_record_ids':sorted(records),'source_and_schema_implementation':p['implementation'],'historical_preservation':history,
  'new_training':'NOT_EXECUTED','prose_quality':'NOT_INDEPENDENTLY_EVALUATED','real_match_benchmark':'NOT_ASSESSED',
  'host_safety':'ORIGINAL_VERIFIER_REQUIRED;NO_AUTOMATIC_PUBLICATION','model_outputs_promoted_to_source_facts':0,
  'invented_published_measurements':0,'invented_published_citations':0,'human_approvals':0,
  'independent_evaluation_recommendation':'DIAGNOSTIC_ONLY','production_authorized':False},'audit_id')
 registry=save('artifact_registry.json',{'artifacts':{t['id']:t['image_metadata']for t in d['trials']},
  'real':read(AREA/p['real_binding_record']),'plan_id':p['plan_id'],'no_questions_or_gold':True},'registry_id')
 names=['src/tacticscopilot/ai/visual_intelligence_interface.py','tests/check_ministral_visual_intelligence.py']
 release=save('release.json',{'version':v.VERSION,'audit_id':audit['audit_id'],'plan_id':p['plan_id'],'registry_id':registry['registry_id'],
  'text':'STEP216_LEGACY_NF4;ORIGINAL_MINISTRAL_RESTRICTED_DEFAULT','step216_adapter_files':p['step216_adapter_files'],
  'visual_profile_selected_on_development':visual['selected'],'visual_qualified':visual['provisional_visual_qualified'],
  'pixel_model':p['model'],'runtime_version':p['runtime_version'],'runtime_sha256':p['runtime_sha256'],
  'checkpoint_assets':p['checkpoint_assets'],'prompt_ids':p['prompt_ids'],'schema_id':p['schema_id'],
  'interfaces':{n:checkpoint.digest(ROOT/n)for n in names},'original_model_implementation':p['implementation'],
  'recommendation':'INDEPENDENT_EXPERIMENTAL_DIAGNOSTIC_ONLY_NOT_ACCEPTANCE','gold_free':True,
  'fallback':'ORIGINAL_AUTHENTICATED_GEOMETRY_NOT_VLM_PERCEPTION','new_training':False,
  'production_authorized':False,'protected_evaluations_accessed':False},'release_id')
 for name,value in [('audit',audit),('release',release)]:
  (ROOT/f'corpus/ministral_visual_intelligence_{name}.json').write_bytes((json.dumps(value,indent=2)+'\n').encode())
 print(json.dumps({'audit_id':audit['audit_id'],'release_id':release['release_id'],'requests':len(records),'qualified':visual['provisional_visual_qualified']}))


if __name__=='__main__':report()
