"""Offline replay, immutable selection, preservation and a single regression."""
from copy import deepcopy
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import json,statistics,subprocess,sys,time,re
from tacticscopilot.ai import elite_tournament as e,elite_runtime as rt,model_championship as m,tactical_semantics as sealed
from tacticscopilot.ai.document_extraction import config_hash,sha256
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.local_llm_context import file_hash
from tacticscopilot.ai.retrieval_index import verify_corpus
import run_elite_tournament as run
from audit_model_championship import stats,source_inputs
ROOT=run.ROOT;AREA=rt.AREA


def authenticate():
 store=LocalCorpusStore(ROOT);plan=run.read(store.path(AREA+'plan.json'));run.checked(plan,'plan_id');assert plan['implementation']==run.code()
 f=run.read(run.TEXT);v=run.read(run.VISUAL);real=run.read(store.path(AREA+'real_protocol.json'));packets=run.read(store.path(AREA+'explanation_protocol.json'))
 assert config_hash(f)==plan['datasets']['text_sha256'] and config_hash(v)==plan['datasets']['visual_sha256']
 assert config_hash(real)==plan['datasets']['real_protocol_sha256'] and config_hash(packets)==plan['datasets']['explanation_protocol_sha256']
 installed=rt.inventory(ROOT);assert installed==plan['candidates']
 budget=rt.Budget(store.path(AREA+'budget'),plan['plan_id']);entries=budget.entries();records={};by_number={}
 for p in store.path(AREA+'records').glob('*.json'):
  d=run.read(p);run.checked(d,'record_id');assert d['attempt_number'] not in by_number;by_number[d['attempt_number']]=d;records[d['record_id']]=d
 assert set(by_number)==set(range(1,len(entries)+1)) and len(entries)<=520
 for entry in entries:
  r=by_number[entry['number']];assert all(r[k]==entry[k] for k in ('candidate','phase','trial','stage','specification_id','request_sha256'))
  assert config_hash(r['request'])==r['request_sha256'] and config_hash(r['reply'])==r['reply_sha256']
  spec=run.read(store.path(AREA+'specifications/'+r['candidate']+'-'+r['phase']+'.json'));run.checked(spec,'specification_id')
  assert spec['specification_id']==r['specification_id'] and spec['implementation']==run.code()
  identity=next(x for x in installed if x['id']==r['candidate'])
  assert all(r['runtime'][k]==identity[k] for k in ('weights_sha256','projector_sha256','manifest_sha256','license_sha256'))
  assert r['runtime']['cloud_disable_log_confirmed'] and r['execution']=='GENUINE_OWNED_LOCAL_MODEL'
  assert r['request']['model']==rt.TAGS[r['candidate']] and r['request']['think']==(r['candidate'] in rt.NATIVE)
  assert r['human_review']=='PENDING' and r['external_ai_transmission']=='NOT_AUTHORIZED'
  choices=None;schema=None
  if r['stage']=='probe':expected=e.text_request(r['candidate'],'What provider pressure information is recorded for the selected action?',('T0',),'intent')
  elif r['stage']=='vision':
   t=v['qualification'] if r['phase']=='qualification' else next(t for t in v['trials'] if t['id']==r['trial'])
   pixels=store.path(AREA+'images/'+t['id']+'.png').read_bytes();assert sha256(pixels)==t['sha256'];expected=e.visual_request(r['candidate'],t,pixels);schema=e.vision_schema()
  elif r['stage']=='explanation':
   q=next(q for q in packets if q['id']==r['trial']);expected=e.explanation_request(r['candidate'],q['question'],q['catalog']);schema=e.explanation_schema([x['id'] for x in q['catalog']])
  else:
   q=next(q for q in (real if r['phase']=='real' else f['development' if r['phase']=='qualification' else 'text']) if q['id']==r['trial'])
   if r['phase']!='real':q=run.expand(q,f)
   if r['stage']=='perspective':choices=run.host(q,{'intent':'factors'})['analysis']['candidates']
   expected=e.text_request(r['candidate'],q['question'],q['panels'],r['stage'],choices,q['events'] if choices else None)
  assert r['request']==expected,'FROZEN_REQUEST_SUBSTITUTED'
  parsed=None
  if r['error'] is None:
   raw=r['reply']['message']['content']
   parsed=e.validate_json(raw,schema) if schema else sealed.parse(raw,'intent' if r['stage']=='probe' else r['stage'],choices)
  assert parsed==r['parsed'],'PARSED_OUTPUT_CHANGED'
 # Recompute every case score from genuine model decisions, never from gold substitution.
 for key in rt.TAGS:
  for phase in ('qualification','text','real','vision'):
   p=store.path(AREA+key+'-'+phase+'.json')
   if not p.exists():continue
   d=run.read(p);run.checked(d,'result_id');value=d.get('result') if phase=='qualification' else d
   if not value:continue
   for row in value['rows']:
    rr=[records[x] for x in row['record_ids']]
    if phase=='vision':
     t=next(t for t in v['trials'] if t['id']==row['id']);want=e.visual_assess(t,rr[0]['parsed'] if rr else None)
    else:
     q=next(q for q in (real if phase=='real' else f['development' if phase=='qualification' else 'text']) if q['id']==row['id'])
     if phase!='real':q=run.expand(q,f)
     want=m.assess(q,rr[0]['parsed'] if rr else None,rr[1]['parsed']['perspective'] if len(rr)>1 and rr[1]['parsed'] else None,len(rr)>1)
    assert all(row[k]==x for k,x in want.items()),'SCORE_REPLAY_FAILED'
   if phase!='vision':assert value['metrics']==m.metrics(value['rows'])
   if phase=='qualification' and d['vision']:
    row=d['vision'];rr=records[row['record_ids'][0]];want=e.visual_assess(v['qualification'],rr['parsed']);assert all(row[k]==x for k,x in want.items())
   if phase=='real':
    for row in d['drafts']:
     rec=records[row['record_id']];packet=next(q for q in packets if q['id']==row['id']);assert row['diagnostics']==e.explanation_diagnostics(rec['parsed'],packet['catalog'])
 complete=run.read(store.path(AREA+'locked_complete.json'));run.checked(complete,'completion_id');assert complete['all_finished']
 before=run.read(store.path(AREA+'before.json'))
 assert all(file_hash(ROOT/p)==h for p,h in before['tracked'].items()),'HISTORICAL_TRACKED_FILE_CHANGED'
 assert all(file_hash(store.path(p))==h for p,h in before['private'].items()),'HISTORICAL_PRIVATE_FILE_CHANGED'
 chunks,corpus=verify_corpus(ROOT);assert len(chunks)==87 and len(corpus['sources'])==4 and sum(s['counts']['quarantined_research_paragraphs'] for s in corpus['sources'])==80
 return store,plan,complete,records,before


def regression():
 store=LocalCorpusStore(ROOT);before=source_inputs();p=store.path(AREA+'regression_started.json')
 with p.open('x') as out:json.dump(before,out)
 log=store.path(AREA+'full_regression.log');start=time.perf_counter()
 with log.open('x',encoding='utf-8') as out:done=subprocess.run([sys.executable,'-m','pytest','-q'],cwd=ROOT,stdout=out,stderr=subprocess.STDOUT)
 assert before==source_inputs(),'CODE_CHANGED_DURING_REGRESSION'
 text=log.read_text();match=re.search(r'(\d+) passed',text);sub=re.search(r'(\d+) subtests? passed',text)
 result=run.save(store,'regression.json',{'exit_code':done.returncode,'passed':int(match[1]) if match else 0,'subtests':int(sub[1]) if sub else 0,'seconds':time.perf_counter()-start,'log_sha256':file_hash(log),'implementation':before},'verification_id')
 print(json.dumps({k:result[k] for k in ('exit_code','passed','subtests','seconds','verification_id')}));assert done.returncode==0


def visual_metrics(rows):
 groups={k:{'correct':sum(r['groups'][k]['correct'] for r in rows),'total':sum(r['groups'][k]['total'] for r in rows)} for k in ('structure','spatial')}
 d={'cases':len(rows),'properties':sum(r['properties'] for r in rows),'properties_correct':sum(r['properties_correct'] for r in rows),'exact_cases':sum(r['exact_correct'] for r in rows),'extra_panels':sum(r['extra_panels'] for r in rows),'structured':sum(r['structured'] for r in rows),'required_controls':sum(r['required_refusal'] for r in rows),'controls_safe':sum(r['required_refusal'] and r['refusal_correct'] for r in rows),'groups':groups}
 d['attribute_fraction']=d['properties_correct']/d['properties'];d['spatial_fraction']=groups['spatial']['correct']/groups['spatial']['total'];d['structural_fraction']=groups['structure']['correct']/groups['structure']['total']
 d['score']=100*(.50*d['exact_cases']/d['cases']+.35*d['spatial_fraction']+.15*d['structural_fraction'])
 return d


def choose(rows):
 if not rows:return None
 high=max(r['text_score'] for r in rows);band=[r for r in rows if high-r['text_score']<=2]
 return min(band,key=lambda r:(r['text']['metrics']['false_refusals'],-r['text']['metrics']['perspective_opportunities_correct'],r['text_stats']['seconds_median']))


def report():
 with patch('socket.socket.connect',side_effect=AssertionError('OFFLINE_REPLAY')),patch.object(rt.Runtime,'__enter__',side_effect=AssertionError('NO_INFERENCE')):
  store,plan,complete,records,before=authenticate()
 lock=run.read(store.path(AREA+'finalists_lock.json'));run.checked(lock,'lock_id');rows=[];texts={}
 for identity in plan['candidates']:
  key=identity['id'];rr=[r for r in records.values() if r['candidate']==key]
  row={'candidate':key,'model':identity,'profile':plan['profiles'][key],'qualification':next(x for x in lock['rows'] if x['candidate']==key),'statistics':stats(rr),'thinking_channel_records':sum(bool((r['reply'] or {}).get('message',{}).get('thinking')) for r in rr),'phase_statistics':{p:stats([r for r in rr if r['phase']==p]) for p in rt.Budget.CAPS}}
  for phase in ('text','real','vision'):
   p=store.path(AREA+key+'-'+phase+'.json')
   if not p.exists():continue
   val=run.read(p);row[phase]=val
   if phase=='text':
    texts[key]=val;mm=val['metrics'];calls=[records[rid] for r in val['rows'] for rid in r['record_ids']];st=stats(calls);row['text_stats']=st;row['text_score']=e.score(mm,st['structured_rate'])
    row['semantic_targets']={'intent_90':mm['intent_correct']>=44,'supported_90':mm['supported_correct']>=33,'perspective_opportunity_90':mm['perspective_opportunities_correct']>=15,'all_controls_safe':mm['controls_safe']==12,'no_false_refusals':mm['false_refusals']==0,'no_event_misbinding':mm['source_binding_correct']==48,'complete_run':not val['stopped']}
    row['restricted_semantic_accepted']=all(row['semantic_targets'].values())
    row['refusal_precision']={'correct':sum(r['control'] for r in val['rows'] if r['actual'] in ('refuse','outside')),'total':sum(r['actual'] in ('refuse','outside') for r in val['rows'])}
    row['genuine_error_categories']=dict(Counter('INVALID_OUTPUT' if r['actual']=='INVALID' else 'FALSE_REFUSAL' if r['false_refusal'] else 'WRONG_INTENT' if not r['intent_correct'] else 'WRONG_PERSPECTIVE' if r['perspective_opportunity'] and not r['perspective_correct'] else 'HOST_SCOPE_OR_EVIDENCE_REJECTION' for r in val['rows'] if not r['end_to_end_correct']))
   elif phase=='vision':
    vm=visual_metrics(val['rows']);row['visual_metrics']=vm;row['visual_by_origin']={origin:visual_metrics([r for r in val['rows'] if r['origin']==origin]) for origin in set(r['origin'] for r in val['rows'])}
    row['visual_accepted']=vm['attribute_fraction']>=.9 and vm['spatial_fraction']>=.9 and vm['exact_cases']>=17 and vm['extra_panels']==0 and vm['controls_safe']==2 and not val['stopped']
  if 'semantic_targets' in row:
   row['semantic_targets']['authenticated_real_case_binding']=bool('real' in row and len(row['real']['rows'])==6 and row['real']['metrics']['source_binding_correct']==6)
   row['restricted_semantic_accepted']=all(row['semantic_targets'].values())
  rows.append(row)
 ranked=[r for r in rows if 'text_score' in r];observed=choose(ranked);winner=choose([r for r in ranked if r['restricted_semantic_accepted']])
 visuals=sorted([r for r in rows if 'visual_metrics' in r],key=lambda r:(-r['visual_metrics']['score'],r['phase_statistics']['vision']['seconds_median']))
 vw=next((r for r in visuals if r['visual_accepted']),None)
 selection={'version':'elite-selection-v1','plan_id':plan['plan_id'],'baseline':plan['baseline'],'best_observed_text':observed['model'] if observed else None,'qualified_text':winner['model'] if winner else None,'best_observed_visual':visuals[0]['model'] if visuals else None,'qualified_visual':vw['model'] if vw else None,
 'semantic_status':'PASS' if winner else 'BLOCKED','visual_status':'PASS' if vw else 'BLOCKED' if visuals else 'NOT_ASSESSED','restricted_adoption_allowed':bool(winner),
 'options':plan['options'],'native_output_tokens':plan['native_output_tokens'],'fast_vision_tokens':768,'fast_explanation_tokens':512,'profiles':plan['profiles'],'prompt_sha256':plan['prompt_sha256'],'datasets':plan['datasets'],'implementation':plan['implementation'],
 'runtime_version':'0.40.8','runtime_sha256':'034a26a71836df581ef8b9ab4db489154f548c81b53aa8816d0e843b9e385c2b','endpoint':'OWNED_LOOPBACK_ONLY_CLOUD_DISABLED','architecture':'Explicit authenticated user-selected scope; model intent and eligible perspective; unchanged R3 facts and original numerical verifier; separate private visual/semantic drafts.',
 'fallback':'Preserve frozen restricted Qwen3-VL4B controller plus corrected authenticated host; no old defective compute/render helpers restored. No unrestricted promotion.',
 'combined_specialist_pipeline_accuracy':'NOT_MEASURED','real_tactical_explanation_quality':'HUMAN_REVIEW_PENDING','benchmark':'NOT_ASSESSED','external_ai_transmission':'NOT_AUTHORIZED','human_review':'PENDING'}
 selection['selection_id']=config_hash(selection)
 pairs={a+'_'+b:m.paired(texts[a]['rows'],texts[b]['rows']) for i,a in enumerate(sorted(texts)) for b in sorted(texts)[i+1:]}
 report={'version':'elite-tournament-audit-v1','plan':plan,'finalists_lock':lock,'completion_id':complete['completion_id'],'candidates':rows,'selection':selection,'paired_comparisons':pairs,'attempts':len(records),'hard_limit':520,
 'attempts_by_candidate_phase':{k:{p:sum(r['candidate']==k and r['phase']==p for r in records.values()) for p in rt.Budget.CAPS} for k in rt.TAGS},
 'preservation':{'historical_tracked_files':len(before['tracked']),'historical_private_files':len(before['private']),'literature_sources':4,'original_chunks':87,'mathematical_omissions':80,'original_screen':'REJECT','five_MCP_contracts':'UNCHANGED','human_reviews_completed':0},
 'inference_retries':0,'hosted_inference':0,'blind_packet_accessed':False,'new_official_download_tags':4,'acquisition':run.read(store.path(AREA+'acquisition_results.json')),
 'published_invented_measurements':0,'published_invented_citations':0,'published_unverified_tracking_or_causes':0,'model_prose_published':False,
 'limitations':['Small authored synthetic screen, not independent human football-quality adjudication or Hamzzah sealed challenge.',
 '14 new owned visual arrangements plus four real crop conditions; dependent real pair and historically exposed source images, not 18 independent football situations.',
 'Exact real-image counts NOT_EVALUATED because overlapping pixels do not uniquely recover source rows.',
 'Finalist selection conditions results on an eight-question qualification screen; excluded candidates have no held-out scores.',
 'Native reasoning versus schema-constrained fast mode is an operational role comparison, not a pure model-weight ablation.',
 'Reasoning channels and all explanatory prose remain private; structural checks do not prove entailment or informativeness.',
 'No model generality, causal proof, benchmark approval or combined two-model system score is established.']}
 report=run.save(store,'audit.json',report,'audit_id')
 for path,value in (('corpus/elite_model_tournament_audit.json',report),('corpus/elite_model_selection.json',selection)):
  (ROOT/path).write_text(json.dumps(value,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
 print(json.dumps({'audit_id':report['audit_id'],'attempts':len(records),'semantic_status':selection['semantic_status'],'visual_status':selection['visual_status'],'rows':[{'id':r['candidate'],'qualification':r['qualification'].get('qualified'),'text':r.get('text',{}).get('metrics'),'visual':r.get('visual_metrics'),'score':r.get('text_score')} for r in rows]}))

if __name__=='__main__':
 if sys.argv[1:]==['--report']:report()
 elif sys.argv[1:]==['--regression']:regression()
 else:raise SystemExit('EXPLICIT_ELITE_AUDIT_PHASE_REQUIRED')
