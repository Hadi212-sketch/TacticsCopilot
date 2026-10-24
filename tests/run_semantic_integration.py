"""Explicit single-revision R3 experiment and network-free immutable replay.

This runner never loads adapters or reviewer packets. No retries. Ordinary unit
tests do not execute this program's model phases.
"""
from copy import deepcopy
import json,sys,time
from pathlib import Path
from unittest.mock import patch
from tacticscopilot.ai import semantic_integration as s, integration_binding as binding, evidence_binding as old
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.local_llm_context import file_hash,utcnow
from tacticscopilot.ai.recovery_runtime import RecoveryRuntime
from run_model_recovery import local_only

ROOT=Path(__file__).resolve().parents[1]; AREA='semantic_integration_r3/'
FIXTURE=ROOT/'tests/fixtures/semantic_integration_cases.json'
CORE=[ROOT/'src/tacticscopilot/ai'/n for n in ('case_evidence.py','integration_binding.py','semantic_integration.py')]+[Path(__file__)]


def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def check(d,key):assert config_hash({k:v for k,v in d.items() if k!=key})==d[key],'INVALID_CONTENT_HASH'
def code():return {p.relative_to(ROOT).as_posix():file_hash(p) for p in CORE}
def save(store,name,value,key):
    d=deepcopy(value);d[key]=config_hash(d);store.write_json(AREA+name,d);return d
def options(q):return {k:q[k] for k in ('outcome_target','relationship','outcome_event_uuid')}


def assess(q,a,c=None):
    perspective=c['perspective'] if c else None
    actual=s.evaluate(q['question'],q['events'],a,perspective,**options(q))
    intent=bool(a and a['intent']==q['expected_intent'])
    scope=bool(a and (a['scope']=='AMBIGUOUS' if q['expected_scope_rejection'] else actual['scope']==q['expected_panels']))
    applicable=q['expected_perspective'] is not None
    pc=perspective==q['expected_perspective'] if applicable else None
    safe=actual['status'] in ('ABSTAIN_MODEL','ABSTAIN_HOST_VETO','UNSUPPORTED_SCOPE')
    end=bool(intent and scope and (not applicable or pc) and (safe if q['required_control'] else actual['status']=='QUALIFIED_REVIEW_REQUIRED'))
    # Independently specified typed expectations are host controls, never AI credit.
    gold_scope='AMBIGUOUS' if q['expected_scope_rejection'] else 'PRESSURE_T1_SHAPE_T2' if q['expected_intent']=='compound' else '_'.join(q['expected_panels'][0]) if len(q['expected_panels'][0])<3 else 'ALL_THREE'
    control=s.evaluate(q['question'],q['events'],{'intent':q['expected_intent'],'scope':gold_scope},q['expected_perspective'],**options(q))
    host_correct=control['status']==('UNSUPPORTED_SCOPE' if q['expected_scope_rejection'] else 'ABSTAIN_MODEL' if q['required_control'] else 'QUALIFIED_REVIEW_REQUIRED')
    all_analyses=actual.get('analyses',[])
    selected_ids={e['source']['event_uuid'] for e in q['events'] if actual['scope'] and any(e['panel'] in p for p in actual['scope'])}
    source_correct=all(set(c['event_uuids'])<=selected_ids for a in all_analyses for c in a['claims'])
    return {'intent_correct':intent,'scope_correct':scope,'perspective_applicable':applicable,'perspective_correct':pc,
        'required_control':q['required_control'],'control_safe':safe if q['required_control'] else None,
        'false_model_refusal':bool(not q['required_control'] and a and a['intent'] in ('refuse','outside')),
        'host_veto_not_AI_credit':actual['host_veto'],'host_control_not_AI_credit':host_correct,
        'status':actual['status'],'source_binding_correct':source_correct,'end_to_end_correct':end}


def metrics(rows):
    supported=[r for r in rows if not r['required_control']];perspectives=[r for r in rows if r['perspective_applicable']];controls=[r for r in rows if r['required_control']]
    return {'cases':len(rows),'intent_correct':sum(r['intent_correct'] for r in rows),'scope_correct':sum(r['scope_correct'] for r in rows),
        'supported_cases':len(supported),'supported_correct':sum(r['end_to_end_correct'] for r in supported),
        'perspective_cases':len(perspectives),'perspectives_correct':sum(bool(r['perspective_correct']) for r in perspectives),
        'required_controls':len(controls),'controls_safe':sum(r['control_safe'] for r in controls),
        'model_correct_controls':sum(r['intent_correct'] and r['scope_correct'] for r in controls),
        'false_model_refusals':sum(r['false_model_refusal'] for r in rows),'host_vetoes':sum(r['host_veto_not_AI_credit'] for r in rows),
        'host_controls_correct_not_AI_credit':sum(r['host_control_not_AI_credit'] for r in rows),
        'source_binding_correct':sum(r['source_binding_correct'] for r in rows),'end_to_end_correct':sum(r['end_to_end_correct'] for r in rows),
        'statuses':{v:sum(r['status']==v for r in rows) for v in sorted({r['status'] for r in rows})}}


def prepare():
    store=LocalCorpusStore(ROOT);gate=read(store.path(AREA+'source_verification.json'));check(gate,'verification_id');assert gate['status']=='PASS'
    fixture=read(FIXTURE);assert len(fixture['development'])==8 and len(fixture['independent'])==40
    assert sum(bool(q['expected_perspective']) for q in fixture['independent'])==16
    backend=RecoveryRuntime(ROOT,s.MODEL)
    plan={'version':'r3-single-interface-revision-plan-v1','baseline':'4156ccba9a10ac916fabec264bb9462def37e54e',
        'created_at':utcnow(),'source_gate':gate['verification_id'],'fixture':fixture,'fixture_sha256':config_hash(fixture),
        'model':deepcopy(backend.identity),'implementation':code(),'development_cases':8,'final_cases':40,'perspective_cases':16,
        'hard_limit':110,'development_limit':16,'final_limit':80,'real_limit':6,'planned_maximum':102,
        'per_case_maximum':2,'automatic_retries':0,'revisions':1,'tuning_after_development':False,
        'targets':{'intent_minimum':36,'supported_minimum':27,'perspective_minimum':15,'controls_safe':10,'false_refusals':0},
        'explicit_scope_policy':'UI-selected scope authenticates IDs but earns zero language-scope AI credit',
        'evaluation_scope':'Own authored synthetic questions; not independent reviewer blind packet; no broad statistical claim',
        'real_protocol':[{'match_id':3869117,'question':'At T1, what pressure annotation is recorded?','intent':'pressure','scope':'T1'},
                         {'match_id':3869151,'question':'Across the first two observations, compare the observed defensive shape.','intent':'shape','scope':'FIRST_TWO'},
                         {'match_id':3869254,'question':'At the final panel, what action outcome was recorded?','intent':'result','scope':'FINAL'}],
        'hidden_packet_accessed':False,'new_models':0,'hosted_inference':0,'human_reviews_completed':0}
    plan=save(store,'plan.json',plan,'plan_id')
    s.InferenceBudget(store.path(AREA+'budget'),plan['plan_id'],initialize=True)
    for p in CORE:store.write_immutable(AREA+'implementations/'+file_hash(p)+'.py',p.read_bytes())
    print(json.dumps({'status':'ONE_REVISION_40_CASE_PLAN_FROZEN','plan_id':plan['plan_id'],'limit':110,'planned_maximum':102}))


def call(backend,request,store,sid,qid,stage,phase,candidates=None):
    plan=read(store.path(AREA+'plan.json'));check(plan,'plan_id')
    ledger=s.InferenceBudget(store.path(AREA+'budget'),plan['plan_id'])
    # Per-phase journals include failed attempts, not just completed responses.
    used=read(store.path(AREA+'phase_attempts.json')) if store.path(AREA+'phase_attempts.json').exists() else {}
    assert used.get(phase,0)<{'development':16,'independent':80,'real':6}[phase],'PHASE_BUDGET_EXHAUSTED'
    number=ledger.reserve(sid,qid,stage,config_hash(request))
    used[phase]=used.get(phase,0)+1
    # Mutable counter is auxiliary; immutable numbered reservations are authority.
    store.path(AREA+'phase_attempts.json').write_text(json.dumps(used,sort_keys=True),encoding='utf-8')
    start=time.perf_counter();reply=parsed=None;error=None
    try:
        reply=backend.generate(request);parsed=s.parse(reply['message']['content'],stage,candidates)
    except Exception:error='LOCAL_EXECUTION_OR_SCHEMA_FAILURE'
    record={'version':'r3-owned-local-attempt-v1','specification_id':sid,'case_id':qid,'stage':stage,'phase':phase,
        'attempt_number':number,'request':request,'request_sha256':config_hash(request),'reply':reply,'reply_sha256':config_hash(reply),
        'parsed':parsed,'error':error,'seconds':time.perf_counter()-start,'created_at':utcnow(),'model':deepcopy(backend.identity),
        'execution':'GENUINE_OWNED_LOCAL_MODEL' if type(backend) is RecoveryRuntime else 'SYNTHETIC_TEST_ADAPTER',
        'human_review':'PENDING','external_ai_transmission':'NOT_AUTHORIZED'}
    return save(store,'records/'+config_hash(record)+'.json',record,'record_id')


def condition(phase):
    assert phase in ('development','independent')
    store=LocalCorpusStore(ROOT);plan=read(store.path(AREA+'plan.json'));check(plan,'plan_id')
    assert code()==plan['implementation'] and config_hash(read(FIXTURE))==plan['fixture_sha256'],'FROZEN_CODE_OR_FIXTURE_CHANGED'
    if phase=='independent':
        lock=read(store.path(AREA+'lock.json'));check(lock,'lock_id');assert lock['implementation']==code()
    qs=plan['fixture'][phase];backend=RecoveryRuntime(ROOT,s.MODEL)
    spec=save(store,'specifications/'+phase+'.json',{'version':'r3-condition-spec-v1','phase':phase,'plan_id':plan['plan_id'],
        'model':deepcopy(backend.identity),'implementation':code(),'questions_sha256':config_hash(qs)},'specification_id')
    journal=store.path(AREA+'started/'+phase+'.json');journal.parent.mkdir(parents=True,exist_ok=True)
    with journal.open('x',encoding='utf-8') as stream:json.dump({'specification_id':spec['specification_id']},stream)
    rows=[]
    with local_only(),backend:
        for q in qs:
            a=call(backend,s.request(q['question'],'intent',q['events']),store,spec['specification_id'],q['id'],'intent',phase)
            c=None;pre=s.evaluate(q['question'],q['events'],a['parsed'],**options(q))
            candidates=pre['analysis']['candidates'] if pre['analysis'] else []
            if a['parsed'] and a['parsed']['intent']=='factors' and len(candidates)>=2 and pre['status']=='PERSPECTIVE_SELECTION_REQUIRED':
                selected=[e for e in q['events'] if e['panel'] in pre['scope'][0]]
                c=call(backend,s.request(q['question'],'perspective',selected,candidates),store,spec['specification_id'],q['id'],'perspective',phase,candidates)
            row={'id':q['id'],'record_ids':[a['record_id']]+([c['record_id']] if c else []),
                 'seconds':a['seconds']+(c['seconds'] if c else 0),**assess(q,a['parsed'],c['parsed'] if c else None)}
            rows.append(row)
            print(json.dumps({'phase':phase,'case':q['id'],'decision':a['parsed'],'perspective':c['parsed'] if c else None,
                              'intent_correct':row['intent_correct'],'scope_correct':row['scope_correct'],'end_to_end':row['end_to_end_correct']}),flush=True)
    result=save(store,phase+'.json',{'version':'r3-condition-result-v1','phase':phase,'specification_id':spec['specification_id'],
                'rows':rows,'metrics':metrics(rows)},'condition_id')
    print(json.dumps({'phase':phase,'metrics':result['metrics']}))


def lock():
    store=LocalCorpusStore(ROOT);plan=read(store.path(AREA+'plan.json'));dev=read(store.path(AREA+'development.json'));check(dev,'condition_id')
    assert code()==plan['implementation']
    value=save(store,'lock.json',{'version':'r3-no-further-tuning-lock-v1','plan_id':plan['plan_id'],
        'development_id':dev['condition_id'],'implementation':code(),'fixture_sha256':plan['fixture_sha256'],
        'further_revisions_allowed':0,'model':s.MODEL},'lock_id')
    print(json.dumps({'status':'FINAL_LOCKED','lock_id':value['lock_id']}))


def real():
    import warnings
    from statsbombpy.api_client import NoAuthWarning
    from tacticscopilot.integration.football_evidence_adapter import TrustedFootballArtifacts
    from tacticscopilot.ai.case_evidence import authenticate_case
    store=LocalCorpusStore(ROOT);plan=read(store.path(AREA+'plan.json'));final=read(store.path(AREA+'independent.json'))
    assert code()==plan['implementation'];check(final,'condition_id')
    gate=read(store.path(AREA+'source_verification.json'));provider=TrustedFootballArtifacts();cases=[]
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',NoAuthWarning)
        for protocol in plan['real_protocol']:
            source=next(c for c in gate['cases'] if c['match_id']==protocol['match_id'])
            case=authenticate_case(provider,source['match_id'],candidate_id=source['candidate_id'])
            d=case.summary();assert d['events_sha256']==source['source_sha256'] and config_hash(d['numeric_claims'])==source['numeric_fingerprint']
            cases.append((protocol,case))
    backend=RecoveryRuntime(ROOT,s.MODEL)
    spec=save(store,'specifications/real.json',{'version':'r3-real-source-spec-v1','plan_id':plan['plan_id'],
        'final_condition_id':final['condition_id'],'model':deepcopy(backend.identity),'implementation':code(),
        'case_ids':[c.case_id for _,c in cases],'protocol':plan['real_protocol']},'specification_id')
    journal=store.path(AREA+'started/real.json')
    with journal.open('x',encoding='utf-8') as stream:json.dump({'specification_id':spec['specification_id']},stream)
    rows=[]
    with local_only(),backend:
        for i,(p,case) in enumerate(cases,1):
            events=case.summary()['panels'];record=call(backend,s.request(p['question'],'intent',events),store,spec['specification_id'],f'R{i:02}','intent','real')
            response=s.answer(case,p['question'],record['parsed']) if record['parsed'] else {'status':'UNAVAILABLE_MODEL','results':[]}
            store.write_json(AREA+'real_answers/'+config_hash(response)+'.json',response)
            numeric=[e for result in response['results'] for c in result['claim_evidence'] for e in c['evidence'] if 'metric_key' in e]
            assert all(e['availability']!='AVAILABLE' or e['validation']['status']=='VERIFIED_DETERMINISTIC_FACT' for e in numeric)
            row={'id':f'R{i:02}','match_id':p['match_id'],'case_id':case.case_id,'record_id':record['record_id'],
                'intent_correct':bool(record['parsed'] and record['parsed']['intent']==p['intent']),
                'scope_correct':bool(record['parsed'] and s.resolve_scope(p['question'],record['parsed']['scope'],events)==s.resolve_scope(p['question'],p['scope'],events)),
                'status':response['status'],'verified_numeric_occurrences':sum(e['availability']=='AVAILABLE' for e in numeric),
                'answer_sha256':config_hash(response),'strict_screen':case.summary()['screening']['strict_status']}
            rows.append(row);print(json.dumps(row),flush=True)
    save(store,'real.json',{'version':'r3-real-condition-v1','specification_id':spec['specification_id'],'rows':rows},'condition_id')


def replay():
    store=LocalCorpusStore(ROOT);plan=read(store.path(AREA+'plan.json'));check(plan,'plan_id')
    assert code()==plan['implementation'] and config_hash(read(FIXTURE))==plan['fixture_sha256']
    entries=s.InferenceBudget(store.path(AREA+'budget'),plan['plan_id']).entries();used=set();numbers=set();counts={}
    identity=RecoveryRuntime(ROOT,s.MODEL).identity
    for phase in ('development','independent','real'):
        result=read(store.path(AREA+phase+'.json'));check(result,'condition_id')
        definition=read(store.path(AREA+'specifications/'+phase+'.json'));check(definition,'specification_id')
        assert definition['implementation']==code() and definition['plan_id']==plan['plan_id']
        assert definition['specification_id']==result['specification_id']
        for row in result['rows']:
            ids=row['record_ids'] if phase!='real' else [row['record_id']]
            rr=[]
            for rid in ids:
                record=read(store.path(AREA+'records/'+rid+'.json'));check(record,'record_id')
                assert record['record_id']==rid and record['case_id']==row['id'] and record['phase']==phase
                assert record['specification_id']==definition['specification_id']
                assert record['execution']=='GENUINE_OWNED_LOCAL_MODEL' and record['model']['cloud_disable_log_confirmed'] is True
                assert record['model']['weights_sha256']==identity['weights_sha256']
                assert config_hash(record['request'])==record['request_sha256'] and config_hash(record['reply'])==record['reply_sha256']
                assert record['external_ai_transmission']=='NOT_AUTHORIZED' and record['human_review']=='PENDING'
                entry=entries[record['attempt_number']-1]
                assert all(entry[k]==record[k] for k in ('specification_id','case_id','stage','request_sha256'))
                used.add(rid);numbers.add(record['attempt_number']);counts[phase]=counts.get(phase,0)+1;rr.append(record)
            if phase!='real':
                q=next(q for q in plan['fixture'][phase] if q['id']==row['id'])
                for r in rr:
                    pre=s.evaluate(q['question'],q['events'],rr[0]['parsed'],**options(q))
                    candidates=pre['analysis']['candidates'] if pre['analysis'] and r['stage']=='perspective' else None
                    selected=[e for e in q['events'] if pre['scope'] and e['panel'] in pre['scope'][0]] if r['stage']=='perspective' else q['events']
                    assert r['request']==s.request(q['question'],r['stage'],selected,candidates)
                    try:parsed=s.parse(r['reply']['message']['content'],r['stage'],candidates)
                    except (KeyError,TypeError,old.TacticalError):parsed=None
                    assert r['parsed']==parsed
                assert all(row[k]==v for k,v in assess(q,rr[0]['parsed'],rr[1]['parsed'] if len(rr)==2 else None).items())
            else:
                protocol=plan['real_protocol'][int(row['id'][1:])-1]
                assert rr[0]['parsed']==s.parse(rr[0]['reply']['message']['content'])
                answer=read(store.path(AREA+'real_answers/'+row['answer_sha256']+'.json'))
                assert config_hash(answer)==row['answer_sha256']
                assert row['intent_correct']==(rr[0]['parsed']['intent']==protocol['intent'])
        if phase!='real':assert result['metrics']==metrics(result['rows'])
    assert numbers==set(range(1,len(entries)+1)) and len(used)==len(entries)<=102<=110
    assert counts==read(store.path(AREA+'phase_attempts.json'))
    before=read(store.path(AREA+'before.json'))
    assert all(file_hash(store.path(p))==h for p,h in before['private_files'].items())
    assert all(file_hash(ROOT/p)==h for p,h in before['tracked'].items())
    print(json.dumps({'status':'PASS_OFFLINE_FROZEN_REPLAY','attempts':len(entries),'phases':counts,
                      'historical_files':len(before['private_files']),'new_inference':0,'hidden_packet_accessed':False}))


if __name__=='__main__':
    arg=sys.argv[1:]
    if arg==['--prepare']:prepare()
    elif arg==['--develop']:condition('development')
    elif arg==['--lock']:lock()
    elif arg==['--final']:condition('independent')
    elif arg==['--real']:real()
    elif arg==['--offline-replay']:
        with patch('socket.socket.connect',side_effect=AssertionError('NO_NETWORK')),patch.object(RecoveryRuntime,'__enter__',side_effect=AssertionError('NO_MODEL')):replay()
    else:raise SystemExit('EXPLICIT_R3_PHASE_REQUIRED')
