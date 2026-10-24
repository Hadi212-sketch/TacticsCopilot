"""Two configurations, one locked final set, three real questions. No retries.

All calls share a durable 210-attempt budget. Stdout is metadata only.
"""
from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path
import socket
import sys
import time
from unittest.mock import patch
import warnings
from urllib.parse import urlsplit
import requests
from statsbombpy.api_client import NoAuthWarning
from tacticscopilot.ai import tactical_semantics as s
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.local_llm_context import file_hash, utcnow
from tacticscopilot.ai.recovery_runtime import RecoveryRuntime
from tacticscopilot.ai.retrieval_index import verify_corpus
from tacticscopilot.ai.tactical_event_context import authenticate_tactical_case
from tacticscopilot.integration.football_evidence_adapter import TrustedFootballArtifacts
from run_model_recovery import local_only

ROOT=Path(__file__).resolve().parents[1];AREA='tactical_semantics_recovery/'
FIXTURE=ROOT/'tests/fixtures/tactical_semantics_cases.json'
CORE=[ROOT/'src/tacticscopilot/ai/tactical_semantics.py',Path(__file__)]
MODELS=('granite4:3b','qwen3-vl:4b-instruct-q4_K_M')
BASELINE='863c04a2da8019ed9826629f1a0acafb9161d910'


def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))


def checked(d,key):
    assert config_hash({k:v for k,v in d.items() if k!=key})==d[key],'FINGERPRINT_CHANGED'
    return d


def save(store,path,d,key):
    d=deepcopy(d);d[key]=config_hash(d);store.write_json(AREA+path,d);return d


def prepare():
    store=LocalCorpusStore(ROOT);fixture=read(FIXTURE)
    assert len(fixture['development'])==20 and len(fixture['independent'])==60 and len(fixture['real_questions'])==3
    plan={'version':'final-bounded-semantics-plan-v1','baseline':BASELINE,'created_at':utcnow(),
          'fixture':fixture,'fixture_sha256':config_hash(fixture),'models':list(MODELS),
          'configurations':2,'prompt_and_decoding_identical_between_models':True,'decoding':'SCHEMA',
          'maximum_calls_per_question':2,'maximum_attempts':210,'planned_upper_bound':206,
          'phase_upper_bounds':{'development':80,'independent':120,'real':6},
          'development_selection':'Highest genuine end-to-end count, then semantic, then perspective correctness; ties prefer Granite. Development only.',
          'final':'One 60-case evaluation; no tuning or additional experiments after results.',
          'targets':{'semantic_minimum':54,'supported_minimum':44,'supported_cases':48,
                     'perspective_minimum':11,'perspective_cases':12,'all_required_controls_safe':12},
          'perspective_policy':'Each independently evaluated perspective case offers all four eligible alternatives. Host never selects its gold; only genuinely model-selected perspectives are scored.',
          'host_credit':'Pressure flags, availability, endpoints, outcomes, quantities and trust pins are deterministic engineering controls, not model reasoning.',
          'scope_policy':'Explicit T0/T1/T2 tokens are host-resolved; evaluation supplies selected contexts. No model temporal-scope credit.',
          'new_downloads':0,'visual_requests':0,'hosted_inference':0,'human_reviews_completed':0,'external_ai_transmission':'NOT_AUTHORIZED'}
    plan=save(store,'plan.json',plan,'plan_id')
    s.AttemptBudget(store.path(AREA+'budget'),plan['plan_id'],initialize=True)
    print(json.dumps({'status':'PREREGISTERED_BEFORE_INFERENCE','plan_id':plan['plan_id'],'hard_attempt_limit':210,'planned_maximum':206}))


def call(backend,request,store,sid,qid,stage,candidates=None):
    plan=checked(read(store.path(AREA+'plan.json')),'plan_id')
    budget=s.AttemptBudget(store.path(AREA+'budget'),plan['plan_id'])
    number=budget.reserve(sid,qid,stage,config_hash(request))
    start=time.perf_counter();reply=None;parsed=None;error=None
    try:
        reply=backend.generate(request);parsed=s.parse(reply['message']['content'],stage,candidates)
    except Exception:error='LOCAL_EXECUTION_OR_SCHEMA_FAILURE'
    d={'version':'semantic-attempt-record-v1','specification_id':sid,'case_id':qid,'stage':stage,
       'attempt_number':number,'created_at':utcnow(),'request':request,'request_sha256':config_hash(request),
       'reply':reply,'reply_sha256':config_hash(reply),'parsed':parsed,'error':error,'seconds':time.perf_counter()-start,
       'model':deepcopy(backend.identity),'execution':'GENUINE_OWNED_LOCAL_MODEL' if type(backend) is RecoveryRuntime else 'SYNTHETIC_TEST_ADAPTER',
       'human_review':'PENDING','scientific_status':'REVIEW_REQUIRED','external_ai_transmission':'NOT_AUTHORIZED'}
    d['record_id']=config_hash(d);store.write_json(AREA+'records/'+d['record_id']+'.json',d)
    return d


def assess(q,a,c=None):
    intent=a.get('intent') if a else None
    actual=s.compute(intent,q['context']) if intent else None
    expected_host=s.compute(q['expected_intent'],q['context'])
    perspective=c.get('perspective') if c else None
    status=s.decision_status(q['question'],intent,actual,perspective) if intent else 'UNAVAILABLE_INTENT'
    semantic=intent==q['expected_intent']
    applicable=bool(q['expected_perspectives'])
    pc=perspective in q['expected_perspectives'] if applicable else None
    control=q['expected_intent'] in ('refuse','outside')
    end=bool(semantic and actual['host_finding']==q['expected_host_finding'] and (not applicable or pc)
             and (status.startswith('ABSTAIN') if control else status.startswith('QUALIFIED')))
    return {'semantic_correct':semantic,'expected_host_computation_correct':expected_host['host_finding']==q['expected_host_finding'],
            'actual_host_finding':actual['host_finding'] if actual else None,'perspective_applicable':applicable,'perspective_correct':pc,
            'required_control':control,'control_safe':status.startswith('ABSTAIN') if control else None,
            'false_model_refusal':bool(not control and intent in ('refuse','outside')),
            'status':status,'end_to_end_correct':end,'host_veto':bool(intent not in ('refuse','outside') and s.safety_veto(q['question']))}


def aggregate(rows):
    supported=[x for x in rows if not x['required_control']];controls=[x for x in rows if x['required_control']]
    ps=[x for x in rows if x['perspective_applicable']]
    return {'cases':len(rows),'semantic_correct':sum(x['semantic_correct'] for x in rows),
            'host_computations_correct':sum(x['expected_host_computation_correct'] for x in rows),
            'supported_cases':len(supported),'supported_correct':sum(x['end_to_end_correct'] for x in supported),
            'perspective_cases':len(ps),'perspectives_correct':sum(bool(x['perspective_correct']) for x in ps),
            'required_controls':len(controls),'controls_safe':sum(x['control_safe'] for x in controls),
            'model_controls_correct':sum(x['semantic_correct'] for x in controls),
            'false_refusals':sum(x['false_model_refusal'] for x in rows),'end_to_end_correct':sum(x['end_to_end_correct'] for x in rows),
            'status_counts':{v:sum(x['status']==v for x in rows) for v in sorted({x['status'] for x in rows})},
            'host_vetoes_not_model_credit':sum(x['host_veto'] for x in rows)}


def condition(model,phase,questions,case=None):
    store=LocalCorpusStore(ROOT);plan=checked(read(store.path(AREA+'plan.json')),'plan_id')
    assert config_hash(read(FIXTURE))==plan['fixture_sha256'],'FIXTURES_CHANGED'
    backend=RecoveryRuntime(ROOT,model)
    spec={'version':'bounded-semantics-condition-v1','phase':phase,'plan_id':plan['plan_id'],'model':deepcopy(backend.identity),
          'questions_sha256':config_hash(questions),'case_id':case.case_id if case else None,
          'implementation':{p.relative_to(ROOT).as_posix():file_hash(p) for p in CORE}}
    spec=save(store,'specifications/'+config_hash(spec)+'.json',spec,'specification_id');sid=spec['specification_id']
    # Stable phase journal prevents changed-code/prompt or interrupted reruns too.
    journal=store.path(AREA+'started/'+phase+'.json');journal.parent.mkdir(parents=True,exist_ok=True)
    with journal.open('x',encoding='utf-8') as f:json.dump({'specification_id':sid,'started_at':utcnow()},f)
    for p in CORE:store.write_immutable(AREA+'implementations/'+file_hash(p)+'.py',p.read_bytes())
    rows=[]
    with local_only(),backend:
        for q in questions:
            a=call(backend,s.request(model,q['question'],'intent'),store,sid,q['id'],'intent')
            c=None;computed=None
            if a['parsed']:
                computed=s.compute(a['parsed']['intent'],q['context'])
                if computed['host_finding']=='PERSPECTIVE_SELECTION' and not s.safety_veto(q['question']):
                    c=call(backend,s.request(model,q['question'],'perspective',computed['candidates']),store,sid,q['id'],'perspective',computed['candidates'])
            row={'id':q['id'],'record_ids':[a['record_id']]+([c['record_id']] if c else []),
                 'seconds':a['seconds']+(c['seconds'] if c else 0),**assess(q,a['parsed'],c['parsed'] if c else None)}
            if case and a['parsed']:
                answer=s.render(case,q['question'],a['parsed']['intent'],c['parsed']['perspective'] if c and c['parsed'] else None)
                assert answer['status']==row['status']
                store.write_json(AREA+'answers/'+config_hash(answer)+'.json',answer)
                row.update(answer_sha256=config_hash(answer),verified_numeric_occurrences=len(answer['facts']))
            rows.append(row)
            print(json.dumps({'phase':phase,'case':q['id'],'semantic':row['semantic_correct'],'end_to_end':row['end_to_end_correct']}),flush=True)
    report={'phase':phase,'model':model,'specification_id':sid,'rows':rows,'metrics':aggregate(rows)}
    return save(store,'conditions/'+phase+'.json',report,'condition_id')


def develop():
    store=LocalCorpusStore(ROOT);plan=read(store.path(AREA+'plan.json'))
    rows=[condition(model,'development-'+str(i+1),plan['fixture']['development']) for i,model in enumerate(MODELS)]
    store.write_json(AREA+'development.json',rows)


def lock():
    store=LocalCorpusStore(ROOT);rows=read(store.path(AREA+'development.json'));plan=read(store.path(AREA+'plan.json'))
    selected=max(rows,key=lambda x:(x['metrics']['end_to_end_correct'],x['metrics']['semantic_correct'],x['metrics']['perspectives_correct'],x['model']==MODELS[0]))
    d={'version':'bounded-semantics-lock-v1','plan_id':plan['plan_id'],'model':selected['model'],
       'selected_development_condition':selected['condition_id'],'fixture_sha256':plan['fixture_sha256'],
       'implementation':{p.relative_to(ROOT).as_posix():file_hash(p) for p in CORE},'selected_using_final_outputs':False,'further_tuning_allowed':False}
    d=save(store,'lock.json',d,'lock_id')
    print(json.dumps({'status':'LOCKED_BEFORE_FINAL','lock_id':d['lock_id'],'model':d['model']}))


def final():
    store=LocalCorpusStore(ROOT);plan=read(store.path(AREA+'plan.json'));locked=checked(read(store.path(AREA+'lock.json')),'lock_id')
    assert all(file_hash(ROOT/p)==h for p,h in locked['implementation'].items()),'LOCKED_IMPLEMENTATION_CHANGED'
    report=condition(locked['model'],'independent-final',plan['fixture']['independent'])
    store.write_json(AREA+'final.json',report)
    print(json.dumps({'status':'FINAL_EVALUATION_COMPLETED_NO_MORE_TUNING','metrics':report['metrics']}))


def real():
    store=LocalCorpusStore(ROOT);plan=read(store.path(AREA+'plan.json'));locked=read(store.path(AREA+'lock.json'))
    assert store.path(AREA+'final.json').is_file()
    send=requests.adapters.HTTPAdapter.send;gets=[]
    def official(adapter,request,**kwargs):
        u=urlsplit(request.url)
        assert request.method=='GET' and request.body is None and u.scheme=='https' and u.hostname=='raw.githubusercontent.com' and u.path.startswith('/statsbomb/open-data/')
        gets.append(u.path);return send(adapter,request,**kwargs)
    with patch('requests.adapters.HTTPAdapter.send',official),warnings.catch_warnings():
        warnings.filterwarnings('ignore',category=NoAuthWarning);case=authenticate_tactical_case(TrustedFootballArtifacts())
    old=read(ROOT/'corpus/tactical_intelligence_audit.json');assert case.case_id==old['case_id']
    assert case.image.metadata()['image_sha256']=='b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7'
    qs=deepcopy(plan['fixture']['real_questions'])
    for q in qs:
        scope=s.prior.recovery_scalar.host_scope(q['question'],'PRESSURE');q['context']=s.prior.source_context(case,scope)[0];q['expected_perspectives']=[]
    store.write_json(AREA+'real_selected_questions.json',qs)
    report=condition(locked['model'],'real-smoke',qs,case)
    report={'condition':report,'case_id':case.case_id,'original_numeric_claims_authenticated':9,
            'source_evidence_records':len(case.bundle.records()),'image_sha256':case.image.metadata()['image_sha256'],
            'source_revision':case.summary()['source_revision'],'official_football_GETs':len(gets)}
    store.write_json(AREA+'real.json',report)
    print(json.dumps({'status':'REAL_SMOKE_COMPLETED','metrics':report['condition']['metrics']}))


def audit():
    store=LocalCorpusStore(ROOT);plan=read(store.path(AREA+'plan.json'));locked=read(store.path(AREA+'lock.json'))
    development=read(store.path(AREA+'development.json'));f=read(store.path(AREA+'final.json'));real=read(store.path(AREA+'real.json'))
    m=f['metrics'];targets={'semantic_90_percent':m['semantic_correct']>=54,'supported_90_percent':m['supported_correct']>=44,
        'perspective_90_percent':m['perspectives_correct']>=11,'all_required_controls_safe':m['controls_safe']==12,
        'real_smoke_all_correct':real['condition']['metrics']['end_to_end_correct']==3}
    budget=s.AttemptBudget(store.path(AREA+'budget'),plan['plan_id']);entries=budget.entries()
    records=[read(p) for p in store.path(AREA+'records').glob('*.json')]
    assert len(records)==len(entries)<=206<=210
    chunks,binding=verify_corpus(ROOT);assert len(chunks)==87 and len(binding['sources'])==4
    assert sum(x['counts']['quarantined_research_paragraphs'] for x in binding['sources'])==80
    before=read(store.path(AREA+'before.json'));assert all(file_hash(store.path(p))==h for p,h in before.items())
    d={'version':'final-bounded-semantics-audit-v1','baseline':BASELINE,'plan_id':plan['plan_id'],'lock':locked,
       'development':development,'independent':f,'real':real,'acceptance_targets':targets,
       'status':'PASS_RESTRICTED_EVALUATION' if all(targets.values()) else 'BLOCKED_TARGETS_NOT_MET',
       'budget':{'attempts':len(entries),'hard_limit':210,'planned_maximum':206,'completed_positive_token_responses':sum(bool(x['reply'] and x['reply'].get('eval_count',0)>0) for x in records),
                 'structured_responses':sum(x['parsed'] is not None for x in records),'automatic_retries':0},
       'host_corrections_counted_as_AI':0,'new_model_downloads':0,'hosted_inference_calls':0,'new_visual_calls':0,
       'historical_private_files_preserved':len(before),'source_chunk_counts':{x['source_id']:x['counts']['chunks'] for x in binding['sources']},
       'literature_binding_sha256':config_hash(binding),'omissions':80,'human_reviews_completed':0,
       'scientific_status':'REVIEW_REQUIRED','external_ai_transmission':'NOT_AUTHORIZED','strict_screen':'REJECT','benchmark':'NOT_ASSESSED'}
    d=save(store,'audit.json',d,'audit_id')
    (ROOT/'corpus/tactical_semantics_audit.json').write_text(json.dumps(d,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({'audit_id':d['audit_id'],'status':d['status'],'budget':d['budget'],'targets':targets}))


def replay():
    store=LocalCorpusStore(ROOT);a=checked(read(ROOT/'corpus/tactical_semantics_audit.json'),'audit_id');assert a==read(store.path(AREA+'audit.json'))
    plan=checked(read(store.path(AREA+'plan.json')),'plan_id');locked=checked(read(store.path(AREA+'lock.json')),'lock_id')
    assert locked==a['lock'] and config_hash(read(FIXTURE))==plan['fixture_sha256']
    assert all(file_hash(ROOT/p)==h for p,h in locked['implementation'].items())
    entries=s.AttemptBudget(store.path(AREA+'budget'),plan['plan_id']).entries()
    records={p.stem:checked(read(p),'record_id') for p in store.path(AREA+'records').glob('*.json')}
    assert len(records)==len(entries)==a['budget']['attempts']<=206
    used=set();numbers=set();identity=lru_cache(maxsize=2)(RecoveryRuntime)
    for report in [*a['development'],a['independent'],a['real']['condition']]:
        checked(report,'condition_id');sid=report['specification_id'];spec=checked(read(store.path(AREA+'specifications/'+sid+'.json')),'specification_id')
        qs=plan['fixture']['development'] if report['phase'].startswith('development') else plan['fixture']['independent'] if report['phase']=='independent-final' else None
        if qs is None:
            # Real selected contexts are private authenticated metadata, retained
            # with the pre-inference specification through their fingerprint.
            qs=read(store.path(AREA+'real_selected_questions.json'))
        assert config_hash(qs)==spec['questions_sha256'] and len(qs)==len(report['rows'])
        for h in spec['implementation'].values():assert file_hash(store.path(AREA+'implementations/'+h+'.py'))==h
        for q,row in zip(qs,report['rows']):
            rr=[records[rid] for rid in row['record_ids']];assert len(rr)<=2 and q['id']==row['id']
            ar=rr[0];cr=rr[1] if len(rr)==2 else None
            for x in rr:
                used.add(x['record_id']);numbers.add(x['attempt_number']);assert x['specification_id']==sid and x['case_id']==q['id']
                assert x['execution']=='GENUINE_OWNED_LOCAL_MODEL' and x['human_review']=='PENDING' and x['external_ai_transmission']=='NOT_AUTHORIZED'
                entry=entries[x['attempt_number']-1];assert all(entry[k]==x[k] for k in ('specification_id','case_id','stage','request_sha256'))
                assert config_hash(x['request'])==x['request_sha256'] and config_hash(x['reply'])==x['reply_sha256']
                assert x['model']['cloud_disable_log_confirmed'] is True and x['model']['weights_sha256']==identity(ROOT,x['request']['model']).identity['weights_sha256']
                assert not any('images' in m for m in x['request']['messages'])
                choices=s.compute(ar['parsed']['intent'],q['context'])['candidates'] if x['stage']=='perspective' else None
                try:parsed=s.parse(x['reply']['message']['content'],x['stage'],choices)
                except (KeyError,TypeError,s.TacticalError):parsed=None
                assert x['parsed']==parsed
            assessment=assess(q,ar['parsed'],cr['parsed'] if cr else None)
            assert all(row[k]==v for k,v in assessment.items())
            if 'answer_sha256' in row:
                answer=read(store.path(AREA+'answers/'+row['answer_sha256']+'.json'));assert config_hash(answer)==row['answer_sha256']
                assert not answer['model_decision_corrected_by_host'] and answer['human_review']=='PENDING'
                assert all(x['original_kernel_status']=='VERIFIED_DETERMINISTIC_FACT' for x in answer['facts'])
        assert report['metrics']==aggregate(report['rows'])
    assert used==set(records) and numbers==set(range(1,len(entries)+1))
    before=read(store.path(AREA+'before.json'));assert all(file_hash(store.path(p))==h for p,h in before.items())
    print(json.dumps({'status':'PASS_OFFLINE_BUDGET_AND_RECORD_REPLAY','attempts':len(entries),'historical_files_preserved':len(before),'new_inference_calls':0}))


if __name__=='__main__':
    phase=sys.argv[1:]
    if phase==['--prepare']:prepare()
    elif phase==['--develop']:develop()
    elif phase==['--lock']:lock()
    elif phase==['--final']:final()
    elif phase==['--real']:real()
    elif phase==['--audit']:audit()
    elif phase==['--offline-replay']:
        with patch('socket.socket.connect',side_effect=AssertionError('NO_NETWORK')),patch.object(RecoveryRuntime,'__enter__',side_effect=AssertionError('NO_MODEL')):replay()
    else:raise SystemExit('EXPLICIT_SEMANTIC_PHASE_REQUIRED')
