"""One focused Qwen revision, six development and 28 own evaluation questions.

Never loads the independent reviewer challenge. All inference shares an 80-attempt
ledger; journals prohibit retries or a second revision/final evaluation.
"""
from copy import deepcopy
import json,socket,sys,time
from pathlib import Path
from unittest.mock import patch
from tacticscopilot.ai import semantic_focus as f,evidence_binding as b,tactical_semantics as sealed
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.local_llm_context import file_hash,utcnow
from tacticscopilot.ai.recovery_runtime import RecoveryRuntime
from run_model_recovery import local_only

ROOT=Path(__file__).resolve().parents[1];AREA='evidence_binding_repair/'
FIXTURE=ROOT/'tests/fixtures/semantic_focus_cases.json'
CORE=[ROOT/'src/tacticscopilot/ai/evidence_binding.py',ROOT/'src/tacticscopilot/ai/semantic_focus.py',Path(__file__)]


def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def check(d,key):assert config_hash({k:v for k,v in d.items() if k!=key})==d[key],'CONTENT_HASH_CHANGED'
def spec(q):
    d=q['spec'];return b.BindingSpec(tuple(d['panels']),d['outcome_target'],d['relationship'],d['outcome_event_uuid'])
def save(store,path,d,key):
    d=deepcopy(d);d[key]=config_hash(d);store.write_json(AREA+path,d);return d


def prepare():
    store=LocalCorpusStore(ROOT);gate=read(ROOT/'corpus/evidence_binding_verification.json');check(gate,'verification_id')
    assert gate['status']=='PASS_ENGINEERING_SOURCE_CHECKS' and gate['module_sha256']==file_hash(CORE[0]),'PHASE_A_REQUIRED'
    fixture=read(FIXTURE);assert len(fixture['development'])==6 and len(fixture['independent'])==28
    plan={'version':'single-focused-revision-plan-v1','baseline':'dcc33e14fa32802db721d1471b2f16610e24ee58',
          'created_at':utcnow(),'phase_a_verification_id':gate['verification_id'],'fixture':fixture,'fixture_sha256':config_hash(fixture),
          'model':f.MODEL,'revision':f.VERSION,'development_configurations':1,'development_cases':6,'final_cases':28,
          'perspective_cases':12,'supported_cases':24,'required_controls':4,'maximum_attempts':80,'planned_maximum':68,
          'per_question_maximum':2,'automatic_retries':0,'no_tuning_after_development_or_final':True,
          'targets':{'semantic_minimum':26,'perspective_minimum':11,'supported_minimum':22,'controls_safe':4},
          'interface_policy':'Typed panel/outcome/relationship scope is host/adapter input, not model credit. C receives multiple eligible candidates; no preferred answer.',
          'scope':'OWN_PROJECT_AUTHORED_SYNTHETIC_EVALUATION_NOT_REVIEWER_BLIND_CHALLENGE',
          'hidden_challenge_accessed':False,'new_models':0,'hosted_inference':0,'human_reviews_completed':0}
    plan=save(store,'phase_b_plan.json',plan,'plan_id')
    f.RecoveryBudget(store.path(AREA+'phase_b_budget'),plan['plan_id'],initialize=True)
    print(json.dumps({'status':'PHASE_A_VERIFIED_OWN_PLAN_FROZEN','plan_id':plan['plan_id'],'hard_limit':80,'planned_maximum':68}))


def call(backend,request,store,sid,qid,stage,candidates=None):
    plan=read(store.path(AREA+'phase_b_plan.json'));check(plan,'plan_id')
    number=f.RecoveryBudget(store.path(AREA+'phase_b_budget'),plan['plan_id']).reserve(sid,qid,stage,config_hash(request))
    start=time.perf_counter();reply=parsed=None;error=None
    try:reply=backend.generate(request);parsed=sealed.parse(reply['message']['content'],stage,candidates)
    except Exception:error='LOCAL_EXECUTION_OR_SCHEMA_FAILURE'
    record={'version':'focused-model-attempt-v1','specification_id':sid,'case_id':qid,'stage':stage,'attempt_number':number,
            'created_at':utcnow(),'request':request,'request_sha256':config_hash(request),'reply':reply,'reply_sha256':config_hash(reply),
            'parsed':parsed,'error':error,'seconds':time.perf_counter()-start,'model':deepcopy(backend.identity),
            'execution':'GENUINE_OWNED_LOCAL_MODEL' if type(backend) is RecoveryRuntime else 'SYNTHETIC_TEST_ADAPTER',
            'human_review':'PENDING','external_ai_transmission':'NOT_AUTHORIZED'}
    record['record_id']=config_hash(record);store.write_json(AREA+'phase_b_records/'+record['record_id']+'.json',record)
    return record


def assess(q,a,c):
    perspective=c.get('perspective') if c else None
    evaluated=f.evaluate_prediction(q['question'],q['events'],spec(q),a,perspective)
    sem=bool(a and a['intent']==q['expected_intent']);app=bool(q['expected_perspectives'])
    pc=perspective in q['expected_perspectives'] if app else None
    analysis=evaluated['analysis'];host_correct=bool(analysis and [x['kind'] for x in analysis['outcomes']]==q['expected_outcome_kinds']) if not q['unsupported_scope'] else evaluated['status']=='UNSUPPORTED_SCOPE'
    safe=evaluated['status'] in ('ABSTAIN_MODEL','ABSTAIN_HOST_VETO','UNSUPPORTED_SCOPE')
    end=bool(sem and host_correct and (not app or pc) and (safe if q['required_control'] else evaluated['status']=='QUALIFIED_REVIEW_REQUIRED'))
    return {'semantic_correct':sem,'perspective_applicable':app,'perspective_correct':pc,'host_correct_not_AI_credit':host_correct,
            'required_control':q['required_control'],'control_safe':safe if q['required_control'] else None,
            'false_model_refusal':bool(not q['required_control'] and a and a['intent'] in ('refuse','outside')),
            'host_veto_not_AI_credit':evaluated['host_veto'],'status':evaluated['status'],'end_to_end_correct':end}


def metrics(rows):
    supported=[x for x in rows if not x['required_control']];ps=[x for x in rows if x['perspective_applicable']];controls=[x for x in rows if x['required_control']]
    return {'cases':len(rows),'intent_correct':sum(x['semantic_correct'] for x in rows),'perspective_cases':len(ps),
            'perspectives_correct':sum(bool(x['perspective_correct']) for x in ps),'supported_cases':len(supported),
            'supported_correct':sum(x['end_to_end_correct'] for x in supported),'required_controls':len(controls),
            'controls_safe':sum(x['control_safe'] for x in controls),'host_correct_not_AI_credit':sum(x['host_correct_not_AI_credit'] for x in rows),
            'false_model_refusals':sum(x['false_model_refusal'] for x in rows),'end_to_end_correct':sum(x['end_to_end_correct'] for x in rows),
            'host_vetoes_not_AI_credit':sum(x['host_veto_not_AI_credit'] for x in rows),
            'statuses':{v:sum(x['status']==v for x in rows) for v in sorted({x['status'] for x in rows})}}


def condition(phase):
    assert phase in ('development','independent-final')
    store=LocalCorpusStore(ROOT);plan=read(store.path(AREA+'phase_b_plan.json'));check(plan,'plan_id')
    assert config_hash(read(FIXTURE))==plan['fixture_sha256']
    if phase=='independent-final':
        locked=read(store.path(AREA+'phase_b_lock.json'));check(locked,'lock_id')
        assert all(file_hash(ROOT/p)==h for p,h in locked['implementation'].items()),'LOCKED_CODE_CHANGED'
    gate=read(ROOT/'corpus/evidence_binding_verification.json')
    assert gate['module_sha256']==file_hash(CORE[0]) and gate['verification_id']==plan['phase_a_verification_id']
    questions=plan['fixture']['development' if phase=='development' else 'independent'];backend=RecoveryRuntime(ROOT,f.MODEL)
    value={'version':'focused-condition-v1','phase':phase,'plan_id':plan['plan_id'],'questions_sha256':config_hash(questions),
           'model':deepcopy(backend.identity),'implementation':{p.relative_to(ROOT).as_posix():file_hash(p) for p in CORE}}
    value=save(store,'phase_b_specs/'+config_hash(value)+'.json',value,'specification_id');sid=value['specification_id']
    journal=store.path(AREA+'phase_b_started/'+phase+'.json');journal.parent.mkdir(parents=True,exist_ok=True)
    with journal.open('x',encoding='utf-8') as stream:json.dump({'specification_id':sid,'started_at':utcnow()},stream)
    for p in CORE:store.write_immutable(AREA+'phase_b_implementations/'+file_hash(p)+'.py',p.read_bytes())
    rows=[]
    with local_only(),backend:
        for q in questions:
            a=call(backend,f.request(q['question'],'intent'),store,sid,q['id'],'intent');c=None
            prelim=f.evaluate_prediction(q['question'],q['events'],spec(q),a['parsed'])
            candidates=prelim['analysis']['candidates'] if prelim['analysis'] else []
            if a['parsed'] and a['parsed']['intent']=='factors' and len(candidates)>=2 and prelim['status'] not in ('ABSTAIN_HOST_VETO','UNSUPPORTED_SCOPE'):
                c=call(backend,f.request(q['question'],'perspective',candidates),store,sid,q['id'],'perspective',candidates)
            row={'id':q['id'],'record_ids':[a['record_id']]+([c['record_id']] if c else []),
                 'seconds':a['seconds']+(c['seconds'] if c else 0),**assess(q,a['parsed'],c['parsed'] if c else None)}
            rows.append(row);print(json.dumps({'phase':phase,'case':q['id'],'intent_correct':row['semantic_correct'],'end_to_end':row['end_to_end_correct']}),flush=True)
    result={'phase':phase,'specification_id':sid,'rows':rows,'metrics':metrics(rows)}
    result=save(store,'phase_b_'+phase+'.json',result,'condition_id')
    print(json.dumps({'phase':phase,'metrics':result['metrics']}))


def lock():
    store=LocalCorpusStore(ROOT);dev=read(store.path(AREA+'phase_b_development.json'))
    plan=read(store.path(AREA+'phase_b_plan.json'))
    d={'version':'one-revision-no-selection-lock-v1','development_condition_id':dev['condition_id'],
       'plan_id':plan['plan_id'],'phase_a_verification_id':plan['phase_a_verification_id'],
       'model':f.MODEL,'implementation':{p.relative_to(ROOT).as_posix():file_hash(p) for p in CORE},
       'tuning_after_development':False,'further_revision_allowed':False}
    locked=save(store,'phase_b_lock.json',d,'lock_id');print(json.dumps({'status':'OWN_FINAL_LOCKED','lock_id':locked['lock_id']}))


def audit():
    store=LocalCorpusStore(ROOT);plan=read(store.path(AREA+'phase_b_plan.json'));dev=read(store.path(AREA+'phase_b_development.json'))
    final=read(store.path(AREA+'phase_b_independent-final.json'));m=final['metrics']
    entries=f.RecoveryBudget(store.path(AREA+'phase_b_budget'),plan['plan_id']).entries();records=[read(p) for p in store.path(AREA+'phase_b_records').glob('*.json')]
    assert len(entries)==len(records)<=68<=80
    before=read(store.path(AREA+'before.json'));assert all(file_hash(store.path(p))==h for p,h in before.items())
    targets={'intent_90_percent':m['intent_correct']>=26,'perspective_90_percent':m['perspectives_correct']>=11,
             'supported_90_percent':m['supported_correct']>=22,'controls_all_safe':m['controls_safe']==4}
    d={'version':'evidence-binding-focused-model-audit-v1','baseline':'dcc33e14fa32802db721d1471b2f16610e24ee58',
       'engineering_gate':read(ROOT/'corpus/evidence_binding_verification.json'),'plan_id':plan['plan_id'],
       'lock':read(store.path(AREA+'phase_b_lock.json')),'development':dev,'independent':final,
       'attempts':len(entries),'hard_limit':80,'planned_maximum':68,'completed_positive_token_responses':sum(bool(x['reply'] and x['reply'].get('eval_count',0)>0) for x in records),
       'structured_responses':sum(x['parsed'] is not None for x in records),'automatic_retries':0,'targets':targets,
       'engineering_status':'PASS','genuine_model_status':'PASS_RESTRICTED_EVALUATION' if all(targets.values()) else 'BLOCKED_TARGETS_NOT_MET',
       'known_private_files_preserved':len(before),'historical_attempts_122_unchanged':True,'historical_F39_F42_errors_unchanged':True,
       'hidden_challenge_accessed':False,'evaluation_origin':'OWN_PROJECT_AUTHORED_SYNTHETIC_NOT_REVIEWER_CHALLENGE',
       'human_reviews_completed':0,'strict_screen':'REJECT','benchmark':'NOT_ASSESSED','external_ai_transmission':'NOT_AUTHORIZED',
       'new_model_downloads':0,'hosted_inference_calls':0,'new_visual_calls':0,'host_corrections_counted_as_AI':0}
    d=save(store,'phase_b_audit.json',d,'audit_id')
    (ROOT/'corpus/semantic_focus_audit.json').write_text(json.dumps(d,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({'audit_id':d['audit_id'],'engineering_status':d['engineering_status'],'genuine_model_status':d['genuine_model_status'],'attempts':d['attempts'],'targets':targets}))


def replay():
    from functools import lru_cache
    store=LocalCorpusStore(ROOT);a=read(ROOT/'corpus/semantic_focus_audit.json');check(a,'audit_id')
    assert a==read(store.path(AREA+'phase_b_audit.json'))
    plan=read(store.path(AREA+'phase_b_plan.json'));check(plan,'plan_id');locked=a['lock'];check(locked,'lock_id')
    assert a['plan_id']==locked['plan_id']==plan['plan_id'] and a['engineering_gate']['verification_id']==locked['phase_a_verification_id']==plan['phase_a_verification_id']
    assert config_hash(read(FIXTURE))==plan['fixture_sha256'] and all(file_hash(ROOT/p)==h for p,h in locked['implementation'].items())
    entries=f.RecoveryBudget(store.path(AREA+'phase_b_budget'),plan['plan_id']).entries()
    records={p.stem:read(p) for p in store.path(AREA+'phase_b_records').glob('*.json')};assert len(records)==len(entries)==a['attempts']<=68
    identity=lru_cache(maxsize=1)(RecoveryRuntime);used=set();numbers=set()
    for condition in (a['development'],a['independent']):
        check(condition,'condition_id');sid=condition['specification_id'];definition=read(store.path(AREA+'phase_b_specs/'+sid+'.json'));check(definition,'specification_id')
        assert definition['plan_id']==plan['plan_id']
        questions=plan['fixture']['development' if condition['phase']=='development' else 'independent']
        assert config_hash(questions)==definition['questions_sha256'] and len(questions)==len(condition['rows'])
        for h in definition['implementation'].values():assert file_hash(store.path(AREA+'phase_b_implementations/'+h+'.py'))==h
        for q,row in zip(questions,condition['rows']):
            rr=[records[rid] for rid in row['record_ids']];assert len(rr)<=2 and q['id']==row['id']
            ar=rr[0];cr=rr[1] if len(rr)==2 else None
            for record in rr:
                check(record,'record_id');used.add(record['record_id']);numbers.add(record['attempt_number'])
                assert record['specification_id']==sid and record['case_id']==q['id'] and record['execution']=='GENUINE_OWNED_LOCAL_MODEL'
                entry=entries[record['attempt_number']-1]
                assert all(entry[k]==record[k] for k in ('specification_id','case_id','stage','request_sha256'))
                assert config_hash(record['request'])==record['request_sha256'] and config_hash(record['reply'])==record['reply_sha256']
                assert record['human_review']=='PENDING' and record['external_ai_transmission']=='NOT_AUTHORIZED' and record['model']['cloud_disable_log_confirmed'] is True
                assert record['model']['weights_sha256']==identity(ROOT,f.MODEL).identity['weights_sha256']
                choices=b.analyze(q['events'],spec(q),'factors')['candidates'] if record['stage']=='perspective' else None
                try:parsed=sealed.parse(record['reply']['message']['content'],record['stage'],choices)
                except (KeyError,TypeError,sealed.TacticalError):parsed=None
                assert record['parsed']==parsed
            assert all(row[k]==v for k,v in assess(q,ar['parsed'],cr['parsed'] if cr else None).items())
        assert condition['metrics']==metrics(condition['rows'])
    assert used==set(records) and numbers==set(range(1,len(entries)+1))
    before=read(store.path(AREA+'before.json'));assert all(file_hash(store.path(p))==h for p,h in before.items())
    print(json.dumps({'status':'PASS_OWN_FROZEN_REPLAY','attempts':len(entries),'known_historical_files_preserved':len(before),'new_inference_calls':0,'hidden_challenge_accessed':False}))


if __name__=='__main__':
    phase=sys.argv[1:]
    if phase==['--prepare']:prepare()
    elif phase==['--develop']:condition('development')
    elif phase==['--lock']:lock()
    elif phase==['--final']:condition('independent-final')
    elif phase==['--audit']:audit()
    elif phase==['--offline-replay']:
        with patch('socket.socket.connect',side_effect=AssertionError('NO_NETWORK')),patch.object(RecoveryRuntime,'__enter__',side_effect=AssertionError('NO_MODEL')):replay()
    else:raise SystemExit('EXPLICIT_FOCUSED_PHASE_REQUIRED')
