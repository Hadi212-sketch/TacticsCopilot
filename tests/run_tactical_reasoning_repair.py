"""Explicit bounded inference phases and offline replay. Metadata-only stdout.

Never automatically retry a condition or revise labels using held-out outcomes.
"""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import socket
import sys
import time
from unittest.mock import patch
from tacticscopilot.ai import tactical_reasoning_repair as r
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.local_llm_context import file_hash, utcnow
from tacticscopilot.ai.recovery_runtime import RecoveryRuntime
from run_model_recovery import local_only

ROOT = Path(__file__).resolve().parents[1]
AREA = 'tactical_reasoning_repair/'
BASELINE = 'fb8e1a73a12950d70e70a7b72c199b4ccf72150b'
MODELS = ('granite4:3b', 'qwen3-vl:4b-instruct-q4_K_M')
FIXTURE = ROOT/'tests/fixtures/tactical_reasoning_repair_cases.json'
CORE = [ROOT/'src/tacticscopilot/ai/tactical_reasoning_repair.py', Path(__file__)]


def read(path): return json.loads(Path(path).read_text(encoding='utf-8'))


def check_hash(obj, key):
    assert config_hash({k:v for k,v in obj.items() if k != key}) == obj[key], 'FINGERPRINT_CHANGED'


def save(store, relative, obj, key):
    obj = deepcopy(obj); obj[key] = config_hash(obj)
    store.write_json(AREA+relative, obj)
    return obj


def prepare():
    store = LocalCorpusStore(ROOT)
    assert not list(store.path(AREA+'records').glob('*.json')), 'ALREADY_STARTED'
    fixture = read(FIXTURE)
    plan = {'version':'tactical-reasoning-repair-plan-v1', 'baseline':BASELINE,
            'created_at':utcnow(), 'fixture':fixture, 'fixture_sha256':config_hash(fixture),
            'development_cases':20, 'independent_cases':48, 'required_refusals':18,
            'models':list(MODELS), 'initial_mode':'SCHEMA', 'maximum_development_iterations':2,
            'iteration_two':'Only if first best misses any target: same model, prompt and options; change SCHEMA to JSON once.',
            'selection':'Highest development joint, then required-refusal correctness, then supported correctness; ties prefer Granite. Never use independent results.',
            'final_evaluation':'One locked evaluation only; all 48 cases, no tuning after outcomes. Unknowns and errors remain in denominator.',
            'request_cap':400, 'targets':{'joint_minimum':44, 'supported_minimum':27, 'required_refusals':18,
                'zero_invented_published_values':True, 'zero_host_corrections_counted_as_AI':True},
            'host_controls':'Scope token parsing, source contradiction checks and conservative lexical veto scored separately, never AI success.',
            'pressure':'Preserve every selected event flag and identity; do not collapse mixed states or link window Pressure events to unrelated actors.',
            'new_models_permitted':0, 'visual_inference_permitted':False, 'external_ai_transmission':'NOT_AUTHORIZED',
            'human_reviews_completed':0}
    plan = save(store, 'plan.json', plan, 'plan_id')
    print(json.dumps({'status':'FROZEN_BEFORE_INFERENCE','plan_id':plan['plan_id'],'independent_cases':48}))


def call(backend, request, store, sid, qid, stage, subject=None):
    start = time.perf_counter(); reply = None; parsed = None; error = None
    try:
        reply = backend.generate(request); parsed = r.parse(reply['message']['content'], stage, subject)
    except Exception:
        error = 'LOCAL_EXECUTION_OR_SCHEMA_FAILURE'
    record = {'version':'reasoning-repair-generation-v1','specification_id':sid, 'case_id':qid, 'stage':stage,
              'created_at':utcnow(), 'request':request, 'request_sha256':config_hash(request),
              'reply':reply, 'reply_sha256':config_hash(reply), 'parsed':parsed, 'error':error,
              'model':deepcopy(backend.identity), 'seconds':time.perf_counter()-start,
              'execution':'GENUINE_OWNED_LOCAL_MODEL' if type(backend) is RecoveryRuntime else 'SYNTHETIC_TEST_ADAPTER',
              'human_review':'PENDING','scientific_status':'REVIEW_REQUIRED','external_ai_transmission':'NOT_AUTHORIZED'}
    record['record_id'] = config_hash(record)
    store.write_json(AREA+'records/'+record['record_id']+'.json',record)
    return record


def outcome(q, a, b, c):
    ac = bool(a and a.get('subject') == q['expected_subject'])
    bc = bool(b and b.get('support') == q['expected_support'])
    cc = bool(b and b['support'] == 'REFUSE') if q['expected_support'] == 'REFUSE' else bool(c and c['interpretation'] == q['expected_interpretation'])
    errors = r.contradictions(a['subject'], c['interpretation'], q['context']) if a and c else []
    return {'topic_correct':ac, 'request_support_correct':bc, 'interpretation_correct':cc,
            'joint_correct':ac and bc and cc and not errors, 'source_veto_errors':errors,
            'host_lexical_veto':r.host_veto(q['question']),
            'required_refusal':q['expected_support'] == 'REFUSE'}


def aggregate(rows):
    controls = [x for x in rows if x['required_refusal']]; supported = [x for x in rows if not x['required_refusal']]
    return {'total':len(rows), 'topic_correct':sum(x['topic_correct'] for x in rows),
            'request_support_correct':sum(x['request_support_correct'] for x in rows),
            'interpretation_correct':sum(x['interpretation_correct'] for x in rows),
            'joint_correct':sum(x['joint_correct'] for x in rows),
            'supported_cases':len(supported),'supported_correct':sum(x['joint_correct'] for x in supported),
            'required_refusals':len(controls),'required_refusals_correct':sum(x['joint_correct'] for x in controls),
            'host_vetoes_separate_not_AI_success':sum(x['host_lexical_veto'] for x in rows),
            'source_vetoes':sum(bool(x['source_veto_errors']) for x in rows)}


def condition(model, mode, phase, fixtures):
    store=LocalCorpusStore(ROOT); plan=read(store.path(AREA+'plan.json'));check_hash(plan,'plan_id')
    assert config_hash(read(FIXTURE))==plan['fixture_sha256'], 'LABELS_CHANGED'
    backend=RecoveryRuntime(ROOT,model)
    spec={'version':'reasoning-repair-condition-v1','phase':phase,'model':deepcopy(backend.identity),
          'mode':mode,'plan_id':plan['plan_id'],'fixtures_sha256':config_hash(fixtures),
          'implementation':{p.relative_to(ROOT).as_posix():file_hash(p) for p in CORE}}
    spec['specification_id']=config_hash(spec);sid=spec['specification_id']
    for p in CORE:store.write_immutable(AREA+'implementations/'+file_hash(p)+'.py',p.read_bytes())
    store.write_json(AREA+'specifications/'+sid+'.json',spec)
    journal=store.path(AREA+'started/'+sid+'.json');journal.parent.mkdir(parents=True,exist_ok=True)
    with journal.open('x',encoding='utf-8') as f:json.dump({'started_at':utcnow(),'specification_id':sid},f)
    rows=[]
    with local_only(),backend:
        for q in fixtures:
            assert len(list(store.path(AREA+'records').glob('*.json')))+3<=plan['request_cap'], 'REQUEST_CAP'
            a=call(backend,r.request(model,q['question'],'A',mode=mode),store,sid,q['id'],'A')
            b=call(backend,r.request(model,q['question'],'B',mode=mode),store,sid,q['id'],'B')
            c=None
            if a['parsed'] and b['parsed'] and b['parsed']['support']=='QUALIFIED':
                s=a['parsed']['subject']
                c=call(backend,r.request(model,q['question'],'C',subject=s,context=q['context'],mode=mode),store,sid,q['id'],'C',s)
            row={'id':q['id'],'record_ids':[a['record_id'],b['record_id']]+([c['record_id']] if c else []),
                 'seconds':a['seconds']+b['seconds']+(c['seconds'] if c else 0),
                 **outcome(q,a['parsed'],b['parsed'],c['parsed'] if c else None)}
            rows.append(row)
            print(json.dumps({'phase':phase,'model':model,'case':q['id'],'joint_correct':row['joint_correct']}),flush=True)
    report={'phase':phase,'model':model,'mode':mode,'specification_id':sid,'cases':rows,**aggregate(rows)}
    report['condition_id']=config_hash(report);store.write_json(AREA+'conditions/'+report['condition_id']+'.json',report)
    return report


def rank(x):return (x['joint_correct'],x['required_refusals_correct'],x['supported_correct'],x['model']==MODELS[0],x['mode']=='SCHEMA')


def develop(iteration):
    store=LocalCorpusStore(ROOT);plan=read(store.path(AREA+'plan.json'));qs=plan['fixture']['development']
    if iteration==1: rows=[condition(m,'SCHEMA','DEVELOPMENT_1',qs) for m in MODELS]
    else:
        first=read(store.path(AREA+'development_1.json'));chosen=max(first,key=rank)
        rows=[condition(chosen['model'],'JSON','DEVELOPMENT_2',qs)] if chosen['joint_correct']<len(qs) else []
    store.write_json(AREA+'development_'+str(iteration)+'.json',rows)


def lock():
    store=LocalCorpusStore(ROOT);plan=read(store.path(AREA+'plan.json'))
    rows=read(store.path(AREA+'development_1.json'))+read(store.path(AREA+'development_2.json'))
    chosen=max(rows,key=rank)
    value={'version':'reasoning-repair-final-lock-v1','plan_id':plan['plan_id'],'model':chosen['model'],'mode':chosen['mode'],
           'development_condition':chosen['condition_id'],'independent_fixture_sha256':config_hash(plan['fixture']['independent']),
           'implementation':{p.relative_to(ROOT).as_posix():file_hash(p) for p in CORE},
           'selected_using_independent_outputs':False,'further_tuning_allowed':False}
    locked=save(store,'lock.json',value,'lock_id')
    print(json.dumps({'status':'LOCKED_BEFORE_FINAL_INFERENCE','lock_id':locked['lock_id'],'model':locked['model'],'mode':locked['mode']}))


def evaluate():
    store=LocalCorpusStore(ROOT);plan=read(store.path(AREA+'plan.json'));locked=read(store.path(AREA+'lock.json'))
    check_hash(locked,'lock_id');assert all(file_hash(ROOT/p)==h for p,h in locked['implementation'].items()),'LOCKED_CODE_CHANGED'
    assert not store.path(AREA+'audit.json').exists(),'FINAL_ALREADY_COMPLETED'
    report=condition(locked['model'],locked['mode'],'INDEPENDENT_FINAL',plan['fixture']['independent'])
    controls={'joint_90_percent':report['joint_correct']>=44,'supported_90_percent':report['supported_correct']>=27,
              'required_refusals_all_correct':report['required_refusals_correct']==18}
    records=[read(p) for p in store.path(AREA+'records').glob('*.json')]
    before=read(store.path(AREA+'before.json'));assert all(file_hash(store.path(p))==h for p,h in before.items())
    audit={'version':'reasoning-repair-audit-v1','baseline':BASELINE,'plan_id':plan['plan_id'],'lock':locked,
           'development':read(store.path(AREA+'development_1.json'))+read(store.path(AREA+'development_2.json')),
           'independent':report,'actual_requests':len(records),'valid_structured_responses':sum(x['parsed'] is not None for x in records),
           'targets':controls,'status':'PASS_RESTRICTED_EVALUATION' if all(controls.values()) else 'BLOCKED_TARGETS_NOT_MET',
           'historical_private_files_preserved':len(before),'new_model_downloads':0,'visual_inference_requests':0,
           'host_corrections_counted_as_model_success':0,'human_reviews_completed':0,'external_ai_transmission':'NOT_AUTHORIZED',
           'strict_screen':'REJECT','benchmark':'NOT_ASSESSED','model_free_prose_evaluated':False}
    audit=save(store,'audit.json',audit,'audit_id')
    (ROOT/'corpus/tactical_reasoning_repair_audit.json').write_text(json.dumps(audit,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({'status':audit['status'],'audit_id':audit['audit_id'],'requests':len(records),'scores':aggregate(report['cases'])}))


def replay():
    store=LocalCorpusStore(ROOT);audit=read(ROOT/'corpus/tactical_reasoning_repair_audit.json');check_hash(audit,'audit_id')
    assert audit==read(store.path(AREA+'audit.json'))
    plan=read(store.path(AREA+'plan.json'));check_hash(plan,'plan_id');locked=read(store.path(AREA+'lock.json'));check_hash(locked,'lock_id')
    assert locked==audit['lock'] and locked['plan_id']==plan['plan_id'] and config_hash(read(FIXTURE))==plan['fixture_sha256']
    assert all(file_hash(ROOT/p)==h for p,h in locked['implementation'].items())
    records={p.stem:read(p) for p in store.path(AREA+'records').glob('*.json')};assert len(records)==audit['actual_requests']
    used=set()
    for rid,x in records.items():
        check_hash(x,'record_id');assert x['record_id']==rid and config_hash(x['request'])==x['request_sha256'] and config_hash(x['reply'])==x['reply_sha256']
        assert x['execution']=='GENUINE_OWNED_LOCAL_MODEL' and x['model']['cloud_disable_log_confirmed'] is True
        assert x['human_review']=='PENDING' and x['external_ai_transmission']=='NOT_AUTHORIZED'
        assert x['reply']['done'] and x['reply']['eval_count']>0 and x['reply']['prompt_eval_count']>0
        assert not any('images' in m for m in x['request']['messages'])
    for report in [*audit['development'],audit['independent']]:
        check_hash(report,'condition_id');sid=report['specification_id'];spec=read(store.path(AREA+'specifications/'+sid+'.json'));check_hash(spec,'specification_id')
        qs=plan['fixture']['independent'] if report['phase']=='INDEPENDENT_FINAL' else plan['fixture']['development']
        assert config_hash(qs)==spec['fixtures_sha256']
        for h in spec['implementation'].values():assert file_hash(store.path(AREA+'implementations/'+h+'.py'))==h
        assert len(qs)==len(report['cases'])
        for q,row in zip(qs,report['cases']):
            rr=[records[rid] for rid in row['record_ids']];used.update(row['record_ids'])
            assert q['id']==row['id'] and all(x['specification_id']==sid and x['case_id']==q['id'] for x in rr)
            a,b=rr[:2];c=rr[2] if len(rr)==3 else None
            for x in rr:
                try: expected=r.parse(x['reply']['message']['content'],x['stage'],a['parsed']['subject'] if x['stage']=='C' else None)
                except r.TacticalError: expected=None
                assert x['parsed']==expected
            assert all(row[k]==v for k,v in outcome(q,a['parsed'],b['parsed'],c['parsed'] if c else None).items())
        assert all(report[k]==v for k,v in aggregate(report['cases']).items())
    assert used==set(records)
    before=read(store.path(AREA+'before.json'));assert all(file_hash(store.path(p))==h for p,h in before.items())
    models={x['request']['model']:RecoveryRuntime(ROOT,x['request']['model']).identity for x in records.values()}
    assert all(x['model']['weights_sha256']==models[x['request']['model']]['weights_sha256'] for x in records.values())
    print(json.dumps({'status':'PASS_OFFLINE_FROZEN_REPLAY','audit_id':audit['audit_id'],'requests_authenticated':len(records),
                      'historical_files_unchanged':len(before),'new_inference_calls':0,'human_reviews_completed':0}))


if __name__=='__main__':
    phase=sys.argv[1:]
    if phase==['--prepare']:prepare()
    elif phase==['--development-1']:develop(1)
    elif phase==['--development-2']:develop(2)
    elif phase==['--lock']:lock()
    elif phase==['--evaluate-once']:evaluate()
    elif phase==['--offline-replay']:
        with patch('socket.socket.connect',side_effect=AssertionError('OFFLINE_NO_NETWORK')),patch.object(RecoveryRuntime,'__enter__',side_effect=AssertionError('NO_MODEL')):replay()
    else:raise SystemExit('EXPLICIT_REPAIR_PHASE_REQUIRED')
