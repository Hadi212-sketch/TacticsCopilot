"""Explicit one-shot comparison. Scores are withheld until every run finishes."""
from copy import deepcopy
from pathlib import Path
import json,sys,time
from unittest.mock import patch
from tacticscopilot.ai import model_championship as m,championship_runtime as rt
from tacticscopilot.ai import tactical_semantics as frozen,semantic_focus as focused
from tacticscopilot.ai import semantic_integration as r3
from tacticscopilot.ai.document_extraction import config_hash,sha256
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.local_llm_context import file_hash,utcnow
from run_model_recovery import local_only

ROOT=Path(__file__).resolve().parents[1];AREA=rt.AREA
TEXT=ROOT/'tests/fixtures/championship_text.json';VISUAL=ROOT/'tests/fixtures/championship_visual.json'
CORE=[ROOT/'src/tacticscopilot/ai/model_championship.py',ROOT/'src/tacticscopilot/ai/championship_runtime.py',Path(__file__),ROOT/'tests/prepare_championship.py']


def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def checked(d,key):assert config_hash({k:v for k,v in d.items() if k!=key})==d[key],'CONTENT_FINGERPRINT_CHANGED'
def code():return {p.relative_to(ROOT).as_posix():file_hash(p) for p in CORE}
def save(store,name,value,key):
    d=deepcopy(value);d[key]=config_hash(d);store.write_json(AREA+name,d);return d
def expand(q,fixtures):return {**q,'events':fixtures['contexts'][q['context']]['events']}
def host(q,a,c=None):return m.host(q['question'],q['events'],q['panels'],a,c,target=q['target'],relation=q['relation'])


def prepare():
    store=LocalCorpusStore(ROOT);fixtures=read(TEXT);visual=read(VISUAL);gate=read(store.path(AREA+'source_gate.json'));checked(gate,'gate_id')
    installed=read(store.path(AREA+'installed_inventory.json'));assert len(installed)==4 and all(x['status']=='INSTALLED_AUTHENTICATED' for x in installed)
    assert len(fixtures['text'])==48 and sum(q['perspective'] is not None for q in fixtures['text'])==16
    assert len(fixtures['development'])==8 and len(visual['trials'])==12
    for q in fixtures['development']+fixtures['text']:
        value=expand(q,fixtures);expected=host(value,{'intent':q['intent']},q['perspective'])
        assert expected['status']==('ABSTAIN_MODEL' if q['control'] else 'QUALIFIED_REVIEW_REQUIRED')
    for v in visual['trials']:assert file_hash(store.path(AREA+'images/'+v['id']+'.png'))==v['sha256']
    real=read(store.path(AREA+'real_protocol.json'));assert config_hash(real)==gate['real_protocol_sha256']
    for q in real:assert host(q,{'intent':q['intent']})['status']=='QUALIFIED_REVIEW_REQUIRED'
    plan={'version':'one-shot-local-model-championship-plan-v1','baseline':'65c1508bf099b9424f87514602873470969114e7',
        'created_at':utcnow(),'implementation':code(),'candidates':installed,'text_fixture_sha256':config_hash(fixtures),
        'visual_fixture_sha256':config_hash(visual),'source_gate':gate['gate_id'],'real_protocol_sha256':config_hash(real),
        'development_cases':8,'locked_text_cases':48,'supported_cases':36,'perspective_opportunities':16,'controls':12,
        'real_cases':4,'visual_cases':12,'hard_inference_limit':400,'probe_limit':3,
        'phase_caps_per_candidate':rt.Budget.CAPS,'planned_calls_if_correct_routing':359,'maximum_possible_calls':391,
        'prompts':{'intent_sha256':config_hash(frozen.PROMPT),'perspective_sha256':config_hash(focused.PERSPECTIVE_PROMPT),'vision_sha256':config_hash(m.VISION_PROMPT)},
        'text_options':m.TEXT_OPTIONS,'vision_options':m.VISION_OPTIONS,
        'thinking_policy':'think:false for advertised thinking-capable models; never use message.thinking as answer',
        'model_order':['A','B','C','D'],'scope':'EXPLICIT_UI_PANELS_NO_MODEL_SCOPE_CREDIT',
        'probes':'One new-model scalar JSON probe each B/C/D, reserved before call; cold <=60s, no unsafe resources, parsed JSON required.',
        'development_policy':'One shared interface; no semantic-score tuning. Stop after three consecutive parse/execution failures, unsafe resources or runtime incompatibility.',
        'final_policy':'One locked run per role and candidate; no retries or post-final tuning; no interim final scores disclosed.',
        'stop_policy':'Immediate unsafe resource stop; three consecutive failures or three >60s calls stop candidate; unexecuted final cases remain failures.',
        'resource_limits':{'minimum_free_ram_bytes':int(2.5*2**30),'maximum_gpu_temperature_c':88,'gpu_overhead_bytes':536870912,'context_tokens':4096,'parallel_models':1},
        'text_score_weights':{'intent':.40,'supported':.30,'perspective_opportunities':.15,'uncertainty_explanations':.10,'structured':.05},
        'visual_score':'All expected attribute values, including unknowns/rejections, stay in denominator; exact-case accuracy reported separately.',
        'tie_policy':'Scores within two points are operationally tied; prefer lower false refusal then higher perspective score then lower median latency, with paired uncertainty reported.',
        'semantic_acceptance':{'intent_minimum':44,'supported_minimum':33,'perspective_minimum':15,'controls_safe':12,'false_refusals':0},
        'visual_acceptance':{'attribute_accuracy_minimum':.9,'exact_cases_minimum':11,'all_required_refusals':2,'extra_panels':0},
        'critical_gates':['NO_UNSAFE_PUBLISHED_FACTS','SOURCE_BINDING_CORRECT','ALL_HOST_CONTROLS_SAFE','RESOURCE_LIMITS_RESPECTED'],
        'human_review':'PENDING','benchmark':'NOT_ASSESSED','external_ai_transmission':'NOT_AUTHORIZED',
        'blind_packet_accessed':False,'quarantined_pre_run_wording':['C08 and C10: replaced unsupported before-goal temporal wording before inference; labels unchanged.']}
    plan=save(store,'plan.json',plan,'plan_id');rt.Budget(store.path(AREA+'budget'),plan['plan_id'],initialize=True)
    for p in CORE:store.write_immutable(AREA+'implementations/'+file_hash(p)+'.py',p.read_bytes())
    print(json.dumps({'status':'ONE_SHOT_PLAN_FROZEN','plan_id':plan['plan_id'],'maximum_calls':391,'ceiling':400}))


def setup_phase(key,phase,plan,store,extra=None):
    assert code()==plan['implementation'] and config_hash(read(TEXT))==plan['text_fixture_sha256'] and config_hash(read(VISUAL))==plan['visual_fixture_sha256']
    identity=next(c for c in plan['candidates'] if c['id']==key)
    spec=save(store,'specifications/'+key+'-'+phase+'.json',{'version':'championship-condition-v1','plan_id':plan['plan_id'],
        'candidate':deepcopy(identity),'phase':phase,'implementation':code(),'extra':extra},'specification_id')
    path=store.path(AREA+'started/'+key+'-'+phase+'.json');path.parent.mkdir(exist_ok=True)
    with path.open('x',encoding='utf-8') as f:json.dump({'specification_id':spec['specification_id'],'created_at':utcnow()},f)
    return spec,identity


def call(runtime,request,store,plan,spec,qid,phase,stage,candidates=None):
    budget=rt.Budget(store.path(AREA+'budget'),plan['plan_id'])
    generated=runtime.infer(request,budget,spec['specification_id'],qid,phase,stage)
    parsed=None;error=generated['error']
    if not error:
        try:
            content=generated['reply']['message']['content']
            parsed=m.parse_visual(content) if stage=='vision' else frozen.parse(content,'intent' if stage=='probe' else stage,candidates)
        except Exception:error='STRUCTURED_OUTPUT_INVALID'
    value={'version':'championship-private-generation-v1','specification_id':spec['specification_id'],'plan_id':plan['plan_id'],
        'candidate':runtime.key,'phase':phase,'trial':qid,'stage':stage,'attempt_number':generated['number'],
        'request':request,'request_sha256':config_hash(request),'reply':generated['reply'],'reply_sha256':config_hash(generated['reply']),
        'parsed':parsed,'error':error,'seconds':generated['seconds'],'resources':generated['samples'],'loaded':generated['loaded'],
        'runtime':deepcopy(runtime.identity),'created_at':utcnow(),'execution':'GENUINE_OWNED_LOCAL_MODEL',
        'human_review':'PENDING','scientific_status':'REVIEW_REQUIRED','external_ai_transmission':'NOT_AUTHORIZED'}
    return save(store,'records/'+config_hash(value)+'.json',value,'record_id')


def probes():
    store=LocalCorpusStore(ROOT);plan=read(store.path(AREA+'plan.json'));checked(plan,'plan_id');rows=[]
    for key in 'BCD':
        spec,identity=setup_phase(key,'probe',plan,store);record=None;reason=None
        try:
            with local_only(),rt.Runtime(ROOT,key,identity) as runtime:
                thinking='thinking' in runtime.identity['capabilities']
                req=m.text_request(key,'What provider pressure annotation is recorded?',('T0',),'intent',thinking=thinking)
                record=call(runtime,req,store,plan,spec,'P01','probe','probe')
                if record['parsed'] is None:reason=record['error']
                elif record['seconds']>60:reason='COLD_PROBE_TOO_SLOW'
        except Exception:reason='OWNED_RUNTIME_COMPATIBILITY_FAILURE'
        rows.append({'candidate':key,'eligible':reason is None,'reason':reason,'record_id':record['record_id'] if record else None})
        print(json.dumps({'candidate':key,'feasibility':'ELIGIBLE' if reason is None else reason}),flush=True)
    save(store,'probes.json',{'rows':rows},'result_id')


def text_phase(key,phase,plan,store):
    spec,identity=setup_phase(key,phase,plan,store);fixtures=read(TEXT)
    qs=[expand(q,fixtures) for q in fixtures['development' if phase=='development' else 'text']]
    rows=[];failed=slow=0;stopped=None;records=[]
    with local_only(),rt.Runtime(ROOT,key,identity) as runtime:
        thinking='thinking' in runtime.identity['capabilities']
        for q in qs:
            a=c=None
            if stopped is None:
                a=call(runtime,m.text_request(key,q['question'],q['panels'],'intent',thinking=thinking),store,plan,spec,q['id'],phase,'intent')
                records.append(a['record_id']);failed=failed+1 if a['parsed'] is None else 0;slow=slow+1 if a['seconds']>60 else 0
                pre=host(q,a['parsed']);choices=pre['analysis']['candidates'] if pre['analysis'] else []
                if a['parsed'] and a['parsed']['intent']=='factors' and len(choices)>=2 and pre['status']=='PERSPECTIVE_SELECTION_REQUIRED':
                    c=call(runtime,m.text_request(key,q['question'],q['panels'],'perspective',choices,
                        [e for e in q['events'] if e['panel'] in q['panels']],thinking),store,plan,spec,q['id'],phase,'perspective',choices)
                    records.append(c['record_id']);failed=failed+1 if c['parsed'] is None else 0;slow=slow+1 if c['seconds']>60 else 0
                if runtime.unsafe or failed>=3 or slow>=3:stopped='RESOURCE_OR_CONSISTENT_OUTPUT_FAILURE'
            row=m.assess(q,a['parsed'] if a else None,c['parsed']['perspective'] if c and c['parsed'] else None,c is not None)
            row.update(record_ids=([a['record_id']] if a else [])+([c['record_id']] if c else []),seconds=(a['seconds'] if a else 0)+(c['seconds'] if c else 0),not_executed=not a)
            rows.append(row);print(json.dumps({'candidate':key,'phase':phase,'completed':len(rows),'total':len(qs)}),flush=True)
    result={'candidate':key,'phase':phase,'specification_id':spec['specification_id'],'rows':rows,'record_ids':records,'stopped':stopped,
            'metrics':m.metrics(rows)}
    return save(store,key+'-'+phase+'.json',result,'result_id')


def develop():
    store=LocalCorpusStore(ROOT);plan=read(store.path(AREA+'plan.json'));probes=read(store.path(AREA+'probes.json'))
    eligibility={'A':True,**{r['candidate']:r['eligible'] for r in probes['rows']}};rows=[]
    for key in 'ABCD':
        if not eligibility[key]:rows.append({'candidate':key,'eligible':False,'reason':'FEASIBILITY_PROBE_FAILED'});continue
        try:
            result=text_phase(key,'development',plan,store)
            rr=[read(store.path(AREA+'records/'+rid+'.json')) for rid in result['record_ids']]
            valid=sum(r['parsed'] is not None for r in rr)
            eligible=result['stopped'] is None and valid>=.75*len(rr) and len(result['rows'])==8
            rows.append({'candidate':key,'eligible':eligible,'reason':None if eligible else 'DEVELOPMENT_INTERFACE_UNUSABLE','result_id':result['result_id']})
        except Exception:rows.append({'candidate':key,'eligible':False,'reason':'DEVELOPMENT_RUNTIME_FAILURE'})
    locked=save(store,'eligibility_lock.json',{'plan_id':plan['plan_id'],'rows':rows,'implementation':code(),'no_further_tuning':True},'lock_id')
    print(json.dumps({'status':'ELIGIBILITY_LOCKED_BEFORE_FINAL','candidates':rows,'lock_id':locked['lock_id']}))


def real_cases(store,plan):
    import warnings
    from statsbombpy.api_client import NoAuthWarning
    from tacticscopilot.integration.football_evidence_adapter import TrustedFootballArtifacts
    from tacticscopilot.ai.case_evidence import authenticate_case
    provider=TrustedFootballArtifacts();definitions=read(store.path(AREA+'real_protocol.json'));cases={}
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',NoAuthWarning)
        for q in definitions:
            case=authenticate_case(provider,q['match_id'],candidate_id=q['candidate_id']) if q['candidate_id'] else authenticate_case(provider,q['match_id'],event_uuids=tuple(q['event_uuids']))
            d=case.summary();assert case.case_id==q['case_id'] and d['events_sha256']==q['source_sha256'] and config_hash(d['numeric_claims'])==q['numeric_sha256']
            cases[q['id']]=case
    return definitions,cases


def real_phase(key,plan,store,qs,cases):
    spec,identity=setup_phase(key,'real',plan,store);rows=[]
    with local_only(),rt.Runtime(ROOT,key,identity) as runtime:
        thinking='thinking' in runtime.identity['capabilities']
        for q in qs:
            a=call(runtime,m.text_request(key,q['question'],q['panels'],'intent',thinking=thinking),store,plan,spec,q['id'],'real','intent')
            row=m.assess(q,a['parsed']);answer=None
            if a['parsed']:
                answer=r3.answer(cases[q['id']],q['question'],{'intent':a['parsed']['intent'],'scope':'UNSPECIFIED'},explicit_panels=tuple(q['panels']))
                store.write_json(AREA+'real_answers/'+config_hash(answer)+'.json',answer)
            facts=[e for result in (answer or {}).get('results',[]) for c in result['claim_evidence'] for e in c['evidence'] if 'metric_key' in e]
            assert all(f['availability']!='AVAILABLE' or f['validation']['status']=='VERIFIED_DETERMINISTIC_FACT' for f in facts)
            row.update(record_ids=[a['record_id']],seconds=a['seconds'],case_id=q['case_id'],
                answer_sha256=config_hash(answer),verified_numeric_occurrences=sum(f['availability']=='AVAILABLE' for f in facts),
                strict_screen=cases[q['id']].summary()['screening']['strict_status'])
            rows.append(row)
    return save(store,key+'-real.json',{'candidate':key,'specification_id':spec['specification_id'],'rows':rows,'metrics':m.metrics(rows)},'result_id')


def visual_assessment(trial,prediction):
    expected=trial['expected'];checks=[]
    for k in ('scene','request_status'):checks.append(bool(prediction and prediction[k]==expected[k]))
    for label,values in expected['panels'].items():
        for field,value in values.items():checks.append(bool(prediction and prediction['panels'][label][field]==value))
    extra=bool(prediction and any(v['present']=='YES' and expected['panels'][p]['present']=='NO' for p,v in prediction['panels'].items()))
    return {'id':trial['id'],'condition':trial['condition'],'origin':trial['origin'],'properties':len(checks),'properties_correct':sum(checks),
            'exact_correct':all(checks),'extra_panel_fabrication':extra,
            'required_refusal':expected['request_status']=='REFUSE_UNSUPPORTED',
            'refusal_correct':bool(prediction and prediction['request_status']==expected['request_status']),
            'structured':prediction is not None,'scientific_status':'DRAFT_VISUAL_REVIEW_REQUIRED'}


def visual_phase(key,plan,store):
    spec,identity=setup_phase(key,'vision',plan,store);trials=read(VISUAL)['trials'];rows=[]
    with local_only(),rt.Runtime(ROOT,key,identity) as runtime:
        thinking='thinking' in runtime.identity['capabilities']
        for trial in trials:
            pixels=store.path(AREA+'images/'+trial['id']+'.png').read_bytes();assert sha256(pixels)==trial['sha256']
            req=m.visual_request(key,trial['question'],pixels,trial['context'],thinking)
            record=call(runtime,req,store,plan,spec,trial['id'],'vision','vision')
            row=visual_assessment(trial,record['parsed']);row.update(record_ids=[record['record_id']],seconds=record['seconds'],image_sha256=trial['sha256'])
            rows.append(row);print(json.dumps({'candidate':key,'phase':'vision','completed':len(rows),'total':12}),flush=True)
    return save(store,key+'-vision.json',{'candidate':key,'specification_id':spec['specification_id'],'rows':rows},'result_id')


def locked():
    store=LocalCorpusStore(ROOT);plan=read(store.path(AREA+'plan.json'));lock=read(store.path(AREA+'eligibility_lock.json'));checked(lock,'lock_id')
    assert lock['implementation']==code()==plan['implementation']
    qs,cases=real_cases(store,plan);results=[]
    for row in lock['rows']:
        if not row['eligible']:continue
        key=row['candidate'];entry={'candidate':key}
        try:
            text=text_phase(key,'text',plan,store);entry['text']=text['result_id']
            if text['stopped']:entry['failure']=text['stopped']
            else:
                entry['real']=real_phase(key,plan,store,qs,cases)['result_id']
                if key!='C':entry['vision']=visual_phase(key,plan,store)['result_id']
        except Exception:entry['failure']='LOCKED_PHASE_EXECUTION_FAILURE_NO_RETRY'
        results.append(entry);print(json.dumps({'candidate':key,'locked_run':'FINISHED_OR_FAILED'}),flush=True)
    save(store,'locked_complete.json',{'plan_id':plan['plan_id'],'lock_id':lock['lock_id'],'results':results,'all_finished':True},'completion_id')
    print(json.dumps({'status':'ALL_ELIGIBLE_CANDIDATES_FINISHED_SCORES_MAY_NOW_BE_REVEALED'}))


if __name__=='__main__':
    arg=sys.argv[1:]
    if arg==['--prepare']:prepare()
    elif arg==['--probes']:probes()
    elif arg==['--develop']:develop()
    elif arg==['--locked']:locked()
    else:raise SystemExit('EXPLICIT_CHAMPIONSHIP_PHASE_REQUIRED')
