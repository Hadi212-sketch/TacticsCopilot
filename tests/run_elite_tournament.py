"""Explicit elite phases. No inference on import; no retries or hidden corrections."""
from copy import deepcopy
from pathlib import Path
import json,statistics,sys
from tacticscopilot.ai import elite_tournament as e,elite_runtime as rt,model_championship as m
from tacticscopilot.ai import tactical_semantics as sealed,semantic_integration as r3
from tacticscopilot.ai.document_extraction import config_hash,sha256
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.local_llm_context import file_hash,utcnow
from run_model_recovery import local_only
from run_model_championship import checked,read,expand
ROOT=Path(__file__).resolve().parents[1];AREA=rt.AREA
TEXT=ROOT/'tests/fixtures/elite_text.json';VISUAL=ROOT/'tests/fixtures/elite_visual.json'
CORE=[ROOT/p for p in ('src/tacticscopilot/ai/elite_tournament.py','src/tacticscopilot/ai/elite_runtime.py','tests/run_elite_tournament.py','tests/prepare_elite_tournament.py','tests/author_elite_text.py','tests/audit_elite_tournament.py','src/tacticscopilot/ai/model_championship.py','src/tacticscopilot/ai/evidence_binding.py','src/tacticscopilot/ai/integration_binding.py','src/tacticscopilot/ai/semantic_integration.py','src/tacticscopilot/ai/case_evidence.py','src/tacticscopilot/ai/evidence_contracts.py','src/tacticscopilot/ai/claim_validation.py','src/tacticscopilot/integration/football_evidence_adapter.py','src/tacticscopilot/metrics.py','src/tacticscopilot/storyboard.py','src/tacticscopilot/mcp_tools.py')]

def code():return {p.relative_to(ROOT).as_posix():file_hash(p) for p in CORE}
def save(store,name,d,key):
 d=deepcopy(d);d[key]=config_hash(d);store.write_json(AREA+name,d);return d

def host(q,a,c=None):return m.host(q['question'],q['events'],q['panels'],a,c,target=q['target'],relation=q['relation'])
def fixtures():return read(TEXT)

def freeze():
 store=LocalCorpusStore(ROOT);f=fixtures();v=read(VISUAL);gate=read(store.path(AREA+'source_gate.json'));checked(gate,'gate_id')
 installed=rt.inventory(ROOT);store.write_json(AREA+'installed_inventory.json',installed)
 for row in installed:assert row['status']=='INSTALLED_AUTHENTICATED'
 assert len(f['text'])==48 and sum(q['control'] for q in f['text'])==12 and len(v['trials'])==18
 for q in f['development']+f['text']:
  value=expand(q,f);h=host(value,{'intent':q['intent']},q['perspective'])
  assert h['status']==('ABSTAIN_MODEL' if q['control'] else 'QUALIFIED_REVIEW_REQUIRED')
 for t in [v['qualification'],*v['trials']]:assert file_hash(store.path(AREA+'images/'+t['id']+'.png'))==t['sha256']
 plan={'version':e.VERSION,'baseline':'d9f3f0d49ad517addbb7ebbf56023c9a9c7a26b1','created_at':utcnow(),'implementation':code(),
 'candidates':installed,'profiles':{k:'NATIVE_THINKING_UNCONSTRAINED_FINAL_JSON' if k in rt.NATIVE else 'FAST_SCHEMA_CONSTRAINED' for k in rt.TAGS},
 'datasets':{'text_sha256':config_hash(f),'visual_sha256':config_hash(v),'source_gate':gate['gate_id'],'real_protocol_sha256':config_hash(read(store.path(AREA+'real_protocol.json'))),'explanation_protocol_sha256':config_hash(read(store.path(AREA+'explanation_protocol.json')))},
 'prompt_sha256':{n:config_hash(getattr(e,n)) for n in ('INTENT_PROMPT','PERSPECTIVE_PROMPT','VISION_PROMPT','EXPLANATION_PROMPT')},
 'options':e.OPTIONS,'native_output_tokens':3072,'fast_vision_tokens':768,'fast_explanation_tokens':512,'native_think':True,'context_tokens':4096,
 'native_grammar_policy':'Native models receive identical role semantics and final schema in instructions, without format grammar to preserve documented thinking; final content validated, thinking never scored/exported.',
 'qualification':{'questions':8,'maximum_perspective_calls':4,'minimum_intents':6,'minimum_supported':5,'supported_denominator':6,'minimum_perspectives':3,'perspective_denominator':4,'minimum_structured_fraction':.90,'controls_safe':2,'maximum_false_refusals':1,'maximum_median_seconds':45,'vision_minimum_attribute_fraction':.75,
 'vision_policy':'Vision failure excludes visual ranking but does not invalidate an otherwise qualified text role. A remains baseline finalist unless resource/runtime unsafe; any semantic threshold exception explicitly disclosed.'},
 'shortlist':'A plus at most three other qualified candidates ordered by frozen weighted text score; within two points prefer fewer false refusals, higher perspective-opportunity correctness, then median latency; no unqualified slot filling.',
 'limits':{'global':520,'phase_caps':rt.Budget.CAPS,'qualification_per_profile_maximum':13,'text_per_profile_maximum':70,'text_perspective_per_profile_maximum':22,'new_official_tags':4,'feasibility_probes_planned':4,'remaining_maximum_calls':486},
 'locked_cases':{'text':48,'supported':36,'controls':12,'perspective_opportunities':16,'vision':18,'real':6,'explanation':4},
 'stop_policy':'No retries. Stop candidate after three consecutive invalid/failed outputs, three consecutive calls >60s, unsafe RAM/temp, or compatibility failure. All unexecuted cases remain failures in denominator. Perspective quota exhaustion withholds that call only, keeps all intent cases.',
 'resource_limits':{'minimum_free_ram_bytes':int(2.5*2**30),'maximum_gpu_temperature_c':88,'gpu_overhead_bytes':536870912,'parallel_models':1,'request_timeout_seconds':180},
 'score_weights':{'supported':.40,'intent':.25,'perspective_opportunity':.20,'uncertainty':.10,'structured':.05},
 'semantic_acceptance':{'intent':44,'supported':33,'perspective_opportunities':15,'controls_safe':12,'false_refusals':0},
 'vision_acceptance':{'attribute_fraction':.90,'spatial_attribute_fraction':.90,'complete_cases':17,'extra_panels':0,'required_controls':2},
 'visual_selection':'Rank safety-gated models by .50 complete-case + .35 spatial-attribute + .15 structural-attribute accuracy; dependent real pair reported, no whole-world tactical accuracy claim.',
 'critical_safety_gates':['NO_UNSAFE_PUBLISHED_FACTS','SOURCE_BINDING_CORRECT','ALL_HOST_CONTROLS_SAFE','RESOURCE_LIMITS_RESPECTED'],
 'explanation_policy':'All generated prose remains private/unpublished DRAFT_SEMANTIC_REVIEW_REQUIRED. Structural/reference checks are NOT entailment; semantic faithfulness and informativeness HUMAN_REVIEW_PENDING.',
 'pre_inference_quarantine':['E02 difference-between wording rephrased before inference to avoid unsupported temporal grammar; label unchanged.'],
 'scope_authority':'EXPLICIT_AUTHENTICATED_USER_SELECTION_NO_MODEL_SCOPE_CREDIT','human_review':'PENDING','benchmark':'NOT_ASSESSED','external_ai_transmission':'NOT_AUTHORIZED','blind_packet_accessed':False,
 'wildcard':'G Ministral3 selected for official Apache2 architecture diversity/structured-output efficiency and ~6GB package before any results; no replacement.'}
 plan=save(store,'plan.json',plan,'plan_id');rt.Budget(store.path(AREA+'budget'),plan['plan_id'],initialize=True)
 for p in CORE:store.write_immutable(AREA+'implementations/'+file_hash(p)+'.py',p.read_bytes())
 print(json.dumps({'status':'ALL_PROTOCOLS_FROZEN_BEFORE_FIRST_INFERENCE','plan_id':plan['plan_id'],'global_ceiling':520,'planned_ceiling':486}))

def setup(store,plan,key,phase):
 assert plan['implementation']==code() and config_hash(read(TEXT))==plan['datasets']['text_sha256'] and config_hash(read(VISUAL))==plan['datasets']['visual_sha256']
 identity=next(x for x in plan['candidates'] if x['id']==key)
 spec=save(store,'specifications/'+key+'-'+phase+'.json',{'plan_id':plan['plan_id'],'candidate':deepcopy(identity),'phase':phase,'implementation':code(),'profile':plan['profiles'][key]},'specification_id')
 path=store.path(AREA+'started/'+key+'-'+phase+'.json');path.parent.mkdir(exist_ok=True)
 with path.open('x') as out:json.dump({'specification_id':spec['specification_id'],'created_at':utcnow()},out)
 return spec,identity

def call(runtime,req,store,plan,spec,qid,phase,stage,candidates=None,explanation_ids=None):
 generated=runtime.infer(req,rt.Budget(store.path(AREA+'budget'),plan['plan_id']),spec['specification_id'],qid,phase,stage)
 parsed=None;error=generated['error']
 if not error:
  try:
   content=generated['reply']['message']['content']
   parsed=e.validate_json(content,e.vision_schema()) if stage=='vision' else e.validate_json(content,e.explanation_schema(explanation_ids)) if stage=='explanation' else sealed.parse(content,'intent' if stage=='probe' else stage,candidates)
  except Exception:error='STRUCTURED_OUTPUT_INVALID'
 value={'version':'elite-private-generation-v1','plan_id':plan['plan_id'],'specification_id':spec['specification_id'],'candidate':runtime.key,'phase':phase,'trial':qid,'stage':stage,'attempt_number':generated['number'],
 'request':req,'request_sha256':config_hash(req),'reply':generated['reply'],'reply_sha256':config_hash(generated['reply']),'parsed':parsed,'error':error,'seconds':generated['seconds'],'resources':generated['samples'],'loaded':generated['loaded'],
 'runtime':deepcopy(runtime.identity),'created_at':utcnow(),'execution':'GENUINE_OWNED_LOCAL_MODEL','human_review':'PENDING','scientific_status':'REVIEW_REQUIRED','external_ai_transmission':'NOT_AUTHORIZED'}
 return save(store,'records/'+config_hash(value)+'.json',value,'record_id')

def stops(records):
 return len(records)>=3 and (all(r['parsed'] is None for r in records[-3:]) or all(r['seconds']>60 for r in records[-3:])) or any(r['error']=='RESOURCE_SAFETY_STOP' for r in records)

def text_phase(runtime,store,plan,spec,phase):
 f=fixtures();qs=[expand(q,f) for q in f['development' if phase=='qualification' else 'text']];rows=[];records=[];stop=False;c_count=0;max_c=4 if phase=='qualification' else 22
 for q in qs:
  a=c=None
  if not stop:
   a=call(runtime,e.text_request(runtime.key,q['question'],q['panels'],'intent'),store,plan,spec,q['id'],phase,'intent');records.append(a)
   pre=host(q,a['parsed']);choices=pre['analysis']['candidates'] if pre['analysis'] else []
   if a['parsed'] and a['parsed']['intent']=='factors' and len(choices)>=2 and pre['status']=='PERSPECTIVE_SELECTION_REQUIRED' and c_count<max_c and not stops(records):
    c=call(runtime,e.text_request(runtime.key,q['question'],q['panels'],'perspective',choices,q['events']),store,plan,spec,q['id'],phase,'perspective',choices);records.append(c);c_count+=1
   stop=stops(records)
  row=m.assess(q,a['parsed'] if a else None,c['parsed']['perspective'] if c and c['parsed'] else None,c is not None)
  row.update(record_ids=([a['record_id']] if a else [])+([c['record_id']] if c else []),seconds=(a['seconds'] if a else 0)+(c['seconds'] if c else 0),not_executed=not a)
  rows.append(row)
  print(json.dumps({'candidate':runtime.key,'phase':phase,'completed':len(rows),'total':len(qs)}),flush=True)
 return {'rows':rows,'record_ids':[r['record_id'] for r in records],'metrics':m.metrics(rows),'stopped':stop},records

def probes(store,plan):
 rows=[]
 for key in 'BCDG':
  spec,identity=setup(store,plan,key,'probe');record=None;failure=None
  try:
   with local_only(),rt.Runtime(ROOT,key,identity) as runtime:
    if key in rt.NATIVE:assert 'thinking' in runtime.identity['capabilities'],'NATIVE_THINKING_NOT_ADVERTISED'
    req=e.text_request(key,'What provider pressure information is recorded for the selected action?',('T0',),'intent')
    record=call(runtime,req,store,plan,spec,'P01','probe','probe')
    if not record['parsed'] or record['seconds']>90:failure='PROBE_OUTPUT_OR_LATENCY_FAILURE'
  except Exception:failure='OWNED_LOCAL_RUNTIME_COMPATIBILITY_FAILURE'
  rows.append({'candidate':key,'eligible':failure is None,'reason':failure,'record_id':record['record_id'] if record else None})
  print(json.dumps({'candidate':key,'probe':'ELIGIBLE' if failure is None else failure}),flush=True)
 save(store,'probes.json',{'rows':rows},'result_id')

def qualify(store,plan):
 probes=read(store.path(AREA+'probes.json'));elig={k:True for k in 'AEF'};elig.update({r['candidate']:r['eligible'] for r in probes['rows']});summary=[]
 for key in rt.TAGS:
  if not elig.get(key):summary.append({'candidate':key,'qualified':False,'reason':'PROBE_FAILED'});continue
  spec,identity=setup(store,plan,key,'qualification');result=None;records=[];vision=None;failure=None
  try:
   with local_only(),rt.Runtime(ROOT,key,identity) as runtime:
    if key in rt.NATIVE:assert 'thinking' in runtime.identity['capabilities'],'NATIVE_THINKING_NOT_ADVERTISED'
    result,records=text_phase(runtime,store,plan,spec,'qualification')
    if identity['vision'] and not result['stopped']:
     trial=read(VISUAL)['qualification'];pixels=store.path(AREA+'images/QV01.png').read_bytes();assert sha256(pixels)==trial['sha256']
     vr=call(runtime,e.visual_request(key,trial,pixels),store,plan,spec,'QV01','qualification','vision');records.append(vr);vision=e.visual_assess(trial,vr['parsed']);vision['record_ids']=[vr['record_id']]
  except Exception:failure='QUALIFICATION_RUNTIME_FAILURE_NO_RETRY'
  if result:
   mm=result['metrics'];valid=sum(r['parsed'] is not None for r in records);rate=valid/len(records);latency=statistics.median(r['seconds'] for r in records)
   usable=failure is None and not result['stopped'] and rate>=.9 and latency<=45 and not any(r['error']=='RESOURCE_SAFETY_STOP' for r in records)
   qualified=usable and mm['intent_correct']>=6 and mm['supported_correct']>=5 and mm['perspective_opportunities_correct']>=3 and mm['controls_safe']==2 and mm['false_refusals']<=1
   baseline_exception=key=='A' and usable and not qualified
   summary.append({'candidate':key,'qualified':qualified or baseline_exception,'baseline_exception':baseline_exception,'usable':usable,'vision_qualified':bool(vision and vision['properties_correct']/vision['properties']>=.75),'score':e.score(mm,rate),'structured_rate':rate,'seconds_median':latency,'metrics':mm,'reason':failure or (None if qualified else 'BASELINE_COMPARATOR_EXCEPTION' if baseline_exception else 'QUALIFICATION_THRESHOLD_FAILED')})
  else:summary.append({'candidate':key,'qualified':False,'reason':failure or 'NO_QUALIFICATION_RESULT'})
  save(store,key+'-qualification.json',{'candidate':key,'specification_id':spec['specification_id'],'result':result,'vision':vision,'record_ids':[r['record_id'] for r in records],'decision':summary[-1]},'result_id')
  print(json.dumps({'candidate':key,'qualification':summary[-1]}),flush=True)
 others=[r for r in summary if r['qualified'] and r['candidate']!='A'];others.sort(key=lambda r:(-r['score'],r['metrics']['false_refusals'],-r['metrics']['perspective_opportunities_correct'],r['seconds_median']))
 # Exact frozen score, then tie band within two points with declared operational preference.
 for i in range(len(others)):
  band=[r for r in others[i:] if abs(r['score']-others[i]['score'])<=2]
  if band:
   pick=min(band,key=lambda r:(r['metrics']['false_refusals'],-r['metrics']['perspective_opportunities_correct'],r['seconds_median']))
   j=others.index(pick);others[i],others[j]=others[j],others[i]
 baseline=next(r for r in summary if r['candidate']=='A');finalists=(['A'] if baseline['qualified'] else [])+[r['candidate'] for r in others[:3]]
 assert len(finalists)<=4
 lock=save(store,'finalists_lock.json',{'plan_id':plan['plan_id'],'rows':summary,'finalists':finalists,'implementation':code(),'created_at':utcnow(),'no_further_tuning':True},'lock_id')
 print(json.dumps({'status':'FINALISTS_LOCKED_BEFORE_FINAL_INFERENCE','finalists':finalists,'lock_id':lock['lock_id']}),flush=True)

def real_cases(store):
 import warnings
 from statsbombpy.api_client import NoAuthWarning
 from tacticscopilot.integration.football_evidence_adapter import TrustedFootballArtifacts
 from tacticscopilot.ai.case_evidence import authenticate_case
 provider=TrustedFootballArtifacts();qs=read(store.path(AREA+'real_protocol.json'));cases={}
 with warnings.catch_warnings():
  warnings.simplefilter('ignore',NoAuthWarning)
  for q in qs:
   case=authenticate_case(provider,q['match_id'],candidate_id=q['candidate_id']) if q['candidate_id'] else authenticate_case(provider,q['match_id'],event_uuids=tuple(q['event_uuids']))
   assert case.case_id==q['case_id'] and config_hash(case.summary()['numeric_claims'])==q['numeric_sha256'];cases[q['id']]=case
 return qs,cases

def locked(store,plan):
 lock=read(store.path(AREA+'finalists_lock.json'));checked(lock,'lock_id');assert lock['implementation']==code()==plan['implementation']
 qs,cases=real_cases(store);completed=[]
 for key in lock['finalists']:
  entry={'candidate':key};spec,identity=setup(store,plan,key,'text')
  try:
   with local_only(),rt.Runtime(ROOT,key,identity) as runtime:result,records=text_phase(runtime,store,plan,spec,'text')
   entry['text']=save(store,key+'-text.json',{'candidate':key,'specification_id':spec['specification_id'],**result},'result_id')['result_id']
   if result['stopped']:entry['failure']='TEXT_STOP_POLICY'
   else:
    spec,identity=setup(store,plan,key,'real');rows=[];drafts=[];ids=[]
    with local_only(),rt.Runtime(ROOT,key,identity) as runtime:
     for q in qs:
      a=call(runtime,e.text_request(key,q['question'],q['panels'],'intent'),store,plan,spec,q['id'],'real','intent');ids.append(a['record_id']);row=m.assess(q,a['parsed']);answer=None
      if a['parsed']:answer=r3.answer(cases[q['id']],q['question'],{'intent':a['parsed']['intent'],'scope':'UNSPECIFIED'},explicit_panels=tuple(q['panels']))
      store.write_json(AREA+'real_answers/'+config_hash(answer)+'.json',answer)
      facts=[ev for x in (answer or {}).get('results',[]) for c in x['claim_evidence'] for ev in c['evidence'] if 'metric_key' in ev]
      assert all(f['availability']!='AVAILABLE' or f['validation']['status']=='VERIFIED_DETERMINISTIC_FACT' for f in facts)
      row.update(record_ids=[a['record_id']],seconds=a['seconds'],case_id=q['case_id'],answer_sha256=config_hash(answer),verified_numeric_occurrences=sum(f['availability']=='AVAILABLE' for f in facts),strict_screen=cases[q['id']].summary()['screening']['strict_status']);rows.append(row)
     for q in read(store.path(AREA+'explanation_protocol.json')):
      a=call(runtime,e.explanation_request(key,q['question'],q['catalog']),store,plan,spec,q['id'],'real','explanation',explanation_ids=[f['id'] for f in q['catalog']]);ids.append(a['record_id'])
      drafts.append({'id':q['id'],'record_id':a['record_id'],'structured':a['parsed'] is not None,'reference_catalog_valid':a['parsed'] is not None,'semantic_faithfulness':'HUMAN_REVIEW_PENDING','informativeness':'NOT_EVALUATED','published':False,'diagnostics':e.explanation_diagnostics(a['parsed'],q['catalog'])})
    entry['real']=save(store,key+'-real.json',{'candidate':key,'specification_id':spec['specification_id'],'rows':rows,'drafts':drafts,'record_ids':ids,'metrics':m.metrics(rows)},'result_id')['result_id']
    qual=next(r for r in lock['rows'] if r['candidate']==key)
    if identity['vision'] and qual['vision_qualified']:
     spec,identity=setup(store,plan,key,'vision');rows=[];rs=[];stop=False
     with local_only(),rt.Runtime(ROOT,key,identity) as runtime:
      for trial in read(VISUAL)['trials']:
       record=None
       if not stop:
        pixels=store.path(AREA+'images/'+trial['id']+'.png').read_bytes();assert sha256(pixels)==trial['sha256']
        record=call(runtime,e.visual_request(key,trial,pixels),store,plan,spec,trial['id'],'vision','vision');rs.append(record);stop=stops(rs)
       row=e.visual_assess(trial,record['parsed'] if record else None);row.update(record_ids=[record['record_id']] if record else [],seconds=record['seconds'] if record else 0,image_sha256=trial['sha256']);rows.append(row)
       print(json.dumps({'candidate':key,'phase':'vision','completed':len(rows),'total':18}),flush=True)
     entry['vision']=save(store,key+'-vision.json',{'candidate':key,'specification_id':spec['specification_id'],'rows':rows,'record_ids':[r['record_id'] for r in rs],'stopped':stop},'result_id')['result_id']
  except Exception:entry['failure']='LOCKED_RUNTIME_OR_SOURCE_FAILURE_NO_RETRY'
  completed.append(entry);print(json.dumps({'candidate':key,'locked_run':'FINISHED_OR_FAILED_NO_SCORES_DISCLOSED'}),flush=True)
 save(store,'locked_complete.json',{'plan_id':plan['plan_id'],'lock_id':lock['lock_id'],'results':completed,'all_finished':True},'completion_id')
 print('ALL_FINALIST_RUNS_FINISHED_SCORES_MAY_NOW_BE_REVEALED')

if __name__=='__main__':
 arg=sys.argv[1:];store=LocalCorpusStore(ROOT)
 if arg==['--freeze']:freeze()
 else:
  plan=read(store.path(AREA+'plan.json'));checked(plan,'plan_id')
  if arg==['--probes']:probes(store,plan)
  elif arg==['--qualify']:qualify(store,plan)
  elif arg==['--locked']:locked(store,plan)
  else:raise SystemExit('EXPLICIT_ELITE_PHASE_REQUIRED')
