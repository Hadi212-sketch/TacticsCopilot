"""Offline atomic/staged/raw-head replay and historical preservation."""
from collections import Counter
import json
import statistics
import subprocess

from tacticscopilot.ai import ministral_unified as u,ministral_recovery as old
from tacticscopilot.ai.experimental_predictions import fingerprint
from tacticscopilot.ai.retrieval_index import verify_corpus
from prepare_ministral_unified import ROOT,AREA,read,pin,save,code,checkpoint


def immutable_report(name,value,key):
 """Resume report assembly without replacing an already frozen object."""
 path=AREA/name
 if not path.exists():return save(name,value,key)
 existing=read(path);pin(existing,key)
 # Canonical JSON maps both Python tuples and lists to JSON arrays.
 assert existing[key]==fingerprint(value),'FROZEN_REPORT_CHANGED'
 return existing


def replay():
 p=read(AREA/'active_plan.json');pin(p,'plan_id');assert p['implementation']==code()
 d=read(AREA/'dataset.json');pin(d,'dataset_id');assert d['dataset_id']==p['dataset_id']
 summary=read(AREA/'summary.json');pin(summary,'summary_id');dev=read(AREA/'development.json');pin(dev,'development_id')
 assert u.choose(dev['results'])==dev['selected']
 records={}
 for path in(AREA/'records').glob('*.json'):
  r=read(path);pin(r,'record_id');assert path.stem==r['record_id'];records[r['record_id']]=r
 attempts=[read(f)for f in sorted((AREA/'budget').glob('attempt-*.json'))]
 assert len(attempts)==len(records)<=850
 assert sum(r['phase']!='strong_legacy_ablation'for r in records.values())==summary['inference_attempts']
 assert [r['number']for r in attempts]==list(range(1,len(attempts)+1))
 numbered={r['number']:r for r in records.values()}
 for a in attempts:
  r=numbered[a['number']];assert all(r[k]==v for k,v in a.items())
  assert a['request_sha256']==old.scoring.fingerprint(r['messages'])and a['reserved_before_execution']
  if r['record_id']in p['reused_preflight_records']:assert a['plan_id']==p['engineering_correction']['initial_plan_id']
  else:assert a['plan_id']==p['plan_id']
 def check_result(result,cases,legacy=False):
  assert len(result['rows'])==len(cases)
  for c,row in zip(cases,result['rows'],strict=True):
   predictions={};support=decision=None
   for rid in row['record_ids']:
    r=records[rid];assert r['id']==c['id']and r['arm']==result['arm']
    if legacy:
     from tacticscopilot.ai.ministral_safety import messages
     assert r['messages']==messages(c,r['stage'],'unchanged')
     try:v=old.parse(r['raw'],r['stage'],c['candidates']if r['stage']=='perspective'else None)
     except(ValueError,TypeError):v=None
     predictions[r['stage']]=v
    else:
     previous=(support or{}).get('support')if r['stage']=='decision'and result['protocol']=='staged'else None
     assert r['messages']==u.messages(c,r['stage'],result['protocol'],previous)
     try:v=u.parse(r['raw'],r['stage'],c)
     except(ValueError,TypeError):v=None
     if r['stage']=='support':support=v
     else:decision=v
    assert v==r['parsed']
   expected=old.assess(c,predictions)if legacy else u.assess(c,decision,support,result['protocol'])
   assert all(row[k]==v for k,v in expected.items())
  assert(old.metrics(result['rows'])if legacy else u.metrics(result['rows']))==result['metrics']
 for result in dev['results'].values():check_result(result,d['development'])
 finals={};meta={}
 additions=read(AREA/'strong_reference_addendum.json');pin(additions,'addendum_id')
 assert additions['registered_before_final_predictions']and additions['cases']==p['final_case_pins']
 assert additions['implementation_sha256']==checkpoint.digest(ROOT/'tests/ablate_ministral_unified.py')
 for key in list(summary['metrics'])+['strong_legacy_ablation']:
  is_legacy=key in ('legacy_ablation','strong_legacy_ablation')
  result=read(AREA/(key+'.json'if is_legacy else'final-'+key+'.json'));pin(result,'result_id')
  check_result(result,d['evaluation'],is_legacy)
  if key in summary['metrics']:assert result['metrics']==summary['metrics'][key]
  finals[key]=result
  rs=[records[rid]for rid in result['record_ids']]
  meta[key]={'requests':len(rs),'strict_valid':sum(r['strict_valid']for r in rs),
    'median_seconds':statistics.median(r['seconds']for r in rs),'total_seconds':sum(r['seconds']for r in rs),
    'maximum_input_tokens':max(r.get('input_tokens',0)for r in rs),'errors':dict(Counter(r['error']for r in rs if r['error']))}
  if is_legacy:
   coherent=0
   for c,row in zip(d['evaluation'],result['rows'],strict=True):
    pred={records[rid]['stage']:(records[rid]['parsed']or{}).get(records[rid]['stage'])for rid in row['record_ids']}
    perspective=pred.get('perspective')
    if pred.get('intent')=='factors'and perspective is None and len(c['candidates'])==1:perspective=c['candidates'][0]
    coherent+=(pred.get('intent'),pred.get('answer_type'),perspective)in set(u.CATALOG.values())
   meta[key]['schema_consistent_cases']=coherent
  else:meta[key]['schema_consistent_cases']=result['metrics']['schema_consistent']
 assert summary['qualification']=={k:u.qualifies(m,summary['metrics']['step216'])for k,m in summary['metrics'].items()if k!='legacy_ablation'}
 t=None
 if'new'in finals:
  t=read(AREA/'new/training_result.json');pin(t,'training_id');tp=read(AREA/'new/training_plan.json');pin(tp,'training_plan_id')
  assert t['initial_weights']==dev['initial_weights']and t['protocol']==dev['protocol']
  assert len(tp['pairs'])==t['updates']<=360
  assert len({(r['id'],r['stage'])for r in tp['pairs']})==t['updates']
  assert len(list((AREA/'new').glob('attempt-*.json')))==len(list((AREA/'new').glob('completed-*.json')))==t['updates']
  allowed={c['id']for c in d['training']};assert all(r['id']in allowed for r in tp['pairs'])
  assert not allowed&{c['id']for c in d['evaluation']}
  assert t['seconds']<1800 and t['maximum_actual_tokens']<=512 and t['adapter_delta_squared']>0
  assert all(checkpoint.digest(AREA/'new/adapter'/f)==h for f,h in t['files'].items())
 return p,d,summary,dev,t,records,finals,meta


def preserve():
 b=read(AREA/'before.json');pin(b,'snapshot_id')
 assert all(checkpoint.digest(ROOT/f)==h for f,h in b['tracked'].items())
 assert all(checkpoint.digest(ROOT/'.local_corpus'/f)==h for f,h in b['private'].items())
 own='refs/heads/hadi/step-2-18-ministral-unified-decisions'
 remote=subprocess.check_output(['git','ls-remote','--heads','origin'],cwd=ROOT,text=True).splitlines()
 local=subprocess.check_output(['git','for-each-ref','--format=%(refname) %(objectname)','refs/heads'],cwd=ROOT,text=True).splitlines()
 assert all(x in remote for x in b['remote_heads'].splitlines()if own not in x)
 assert all(x in local for x in b['local_heads'].splitlines()if own not in x)
 p=read(AREA/'active_plan.json');assert checkpoint.authenticate_assets()==p['checkpoint_assets']
 for folder,key in [(ROOT/'.local_corpus/ministral_experimental/adapter','first_adapter_files'),
  (ROOT/'.local_corpus/ministral_supervision_recovery/candidate_c/adapter','step216_adapter_files'),
  (ROOT/'.local_corpus/ministral_safety_qualification/corrective/adapter','step217_adapter_files')]:
  assert all(checkpoint.digest(folder/f)==h for f,h in p[key].items())
 chunks,binding=verify_corpus(ROOT);assert len(chunks)==87 and len(binding['sources'])==4
 assert sum(s['counts']['quarantined_research_paragraphs']for s in binding['sources'])==80
 return {'historical_tracked_files':len(b['tracked']),'historical_private_files':len(b['private']),
  'historical_remote_heads':len([x for x in b['remote_heads'].splitlines()if own not in x]),
  'historical_local_heads':len([x for x in b['local_heads'].splitlines()if own not in x]),
  'checkpoint_and_three_prior_adapters':'AUTHENTICATED_UNCHANGED','literature_editions':4,'chunks':87,'omissions':80,
  'original_nine_measurements_storyboard_and_five_mcp_contracts':'UNCHANGED','pilot_strict_screen':'REJECT',
  'benchmark':'NOT_ASSESSED','human_reviews':'PENDING','external_restricted_ai_transfer':'NOT_AUTHORIZED',
  'both_protected_evaluations_accessed':False}


def run():
 p,d,s,dev,t,records,finals,meta=replay();preservation=preserve();breakdown={};paired={}
 cases={c['id']:c for c in d['evaluation']}
 ref={r['id']:r for r in finals['step216']['rows']}
 for name,result in finals.items():
  lim=[r for r in result['rows']if cases[r['id']]['target']['answer_type']=='LIMITATION_EXPLANATION']
  breakdown[name]={'limitations_correct':sum(r['joint_correct']for r in lim),'limitations':len(lim),
   'failed_cases':[{'id':r['id'],'supported':r['supported'],'intent_correct':r['intent_correct'],
    'answer_type_correct':r['answer_type_correct'],'false_refusal':r['false_refusal']}for r in result['rows']if not r['joint_correct']]}
  paired[name]={'improved':[r['id']for r in result['rows']if r['joint_correct']and not ref[r['id']]['joint_correct']],
   'regressed':[r['id']for r in result['rows']if not r['joint_correct']and ref[r['id']]['joint_correct']]}
 reference=finals['strong_legacy_ablation']['metrics']
 qualification={k:u.qualifies(v['metrics'],reference)for k,v in finals.items()}
 eligible=[k for k in finals if qualification[k]['qualified']]
 winner=max(eligible,key=lambda k:(finals[k]['metrics']['supported_correct'],finals[k]['metrics']['joint_correct'],
   finals[k]['metrics']['perspective_opportunities_correct'],finals[k]['metrics']['intent_correct']))if eligible else None
 final_selection=immutable_report('matched_selection.json',{'registered_addendum_id':read(AREA/'strong_reference_addendum.json')['addendum_id'],
  'reference':'strong_legacy_ablation','qualification':qualification,'winner':winner,
  'original_main_summary_id':s['summary_id'],'thresholds_unchanged':True,'no_labels_or_predictions_changed':True},'selection_id')
 telemetry=read(AREA/'telemetry.json');pin(telemetry,'telemetry_id')
 extra=read(AREA/'strong_reference_telemetry.json');pin(extra,'telemetry_id')
 samples=telemetry['readings']+extra['readings']+[r['resources']for r in records.values()]+([]if t is None else[r['resources']for r in t['rows']])
 audit=immutable_report('audit.json',{'version':u.VERSION,'baseline':p['baseline'],'plan_id':p['plan_id'],'dataset_id':d['dataset_id'],
  'authority':u.AUTHORITY,'engineering_correction':p['engineering_correction'],'reused_preflight_records':p['reused_preflight_records'],
  'development':dev,'summary':s,'matched_selection':final_selection,
  'strong_reference_addendum':read(AREA/'strong_reference_addendum.json'),
  'training':None if t is None else{k:v for k,v in t.items()if k!='rows'},
  'breakdowns':breakdown,'paired_vs_step216_unified':paired,'latency_and_structure':meta,
  'action_catalog':u.CATALOG,'action_consistency_is_mechanical_not_accuracy':True,
  'decoded_fields_are_not_independent_model_generations':True,'staged_conflicts_rejected_not_repaired':True,
  'inference_attempts':len(records),'attempts_by_phase':dict(Counter(r['phase']for r in records.values())),
  'private_record_ids':sorted(records),'executed_implementation':p['implementation'],
  'preservation':preservation,'runtime':{'checkpoint_revision':p['checkpoint_revision'],'checkpoint_assets':p['checkpoint_assets'],
   'packages':p['packages'],'peak_sampled_gpu_mib':max(r['gpu_used_mib']for r in samples),
   'maximum_temperature_c':max(r['temperature_c']for r in samples),'minimum_available_ram_bytes':min(r['available_ram_bytes']for r in samples)},
  'supervision':{'questions':172,'configurations':p['training_configurations'],'supplement_questions':24,
   'supplement_configurations':12,'labels':'REVIEW_REQUIRED','human_verified':False},
  'gold':'AI_AUTHORED_RULE_GROUNDED_PROVISIONAL_NOT_HUMAN_ADJUDICATED','human_approvals':0,
  'publication_eligibility':False,'no_actual_factual_publication_attempted':True,'invented_published_facts':0,'invented_published_citations':0,
  'visual_training':'NOT_EXECUTED','prose_faithfulness':'NOT_EVALUATED','production_authorized':False},'audit_id')
 configs={k:{'weights':r['arm'],'protocol':'legacy'if k in ('legacy_ablation','strong_legacy_ablation')else r['protocol']}for k,r in finals.items()}
 release=immutable_report('release.json',{'version':u.VERSION,'audit_id':audit['audit_id'],'plan_id':p['plan_id'],'dataset_id':d['dataset_id'],
  'qualified_configuration':winner,'independent_evaluation_ready':winner is not None,
  'configurations':configs,'restricted_default':'ORIGINAL_WITH_ORIGINAL_TRUSTED_HOST;NO_AUTOMATIC_DEPLOYMENT',
  'experimental_fallback':'step216','catalog_id':fingerprint(u.CATALOG),'prompt_ids':p['prompt_ids'],
  'checkpoint_revision':p['checkpoint_revision'],'quantization':'NF4_DOUBLE_QUANT_BF16_COMPUTE',
  'step216_adapter_files':p['step216_adapter_files'],'step217_adapter_files':p['step217_adapter_files'],
  'new_adapter_files':None if t is None else t['files'],'new_adapter_training_id':None if t is None else t['training_id'],
  'inference_interface_sha256':checkpoint.digest(ROOT/'tests/infer_ministral_unified.py'),
  'transport_sha256':checkpoint.digest(ROOT/'src/tacticscopilot/ai/ministral_unified_interface.py'),
  'production_authorized':False,'authority':u.AUTHORITY,'both_protected_evaluations_accessed':False},'release_id')
 for name,v in [('audit',audit),('release',release)]:
  (ROOT/f'corpus/ministral_unified_decisions_{name}.json').write_bytes((json.dumps(v,indent=2)+'\n').encode())
 print(json.dumps({'audit_id':audit['audit_id'],'release_id':release['release_id'],'winner':winner,
  'attempts':len(records),'training_updates':0 if t is None else t['updates'],'preservation':preservation}))


if __name__=='__main__':run()
