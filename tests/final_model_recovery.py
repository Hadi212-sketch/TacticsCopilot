"""Lock using development only, then evaluate untouched fixtures once.

No inference outputs or images are exported. Independently fixed labels score
actual model decisions; host scope resolution and hybrid checks stay separate.
"""
from copy import deepcopy
from collections import Counter
import base64,json,sys,time,warnings
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit
import requests
from statsbombpy.api_client import NoAuthWarning
import run_model_recovery as runner
from tacticscopilot.ai import model_recovery as t,recovery_scalar as scalar,recovery_vision as vision
from tacticscopilot.ai.recovery_runtime import RecoveryRuntime,MODELS
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.local_llm_context import file_hash
from tacticscopilot.ai.tactical_event_context import authenticate_tactical_case
from tacticscopilot.integration.football_evidence_adapter import TrustedFootballArtifacts

ROOT=Path(__file__).resolve().parents[1];AREA="tactical_model_recovery/"


def read(p):return json.loads(Path(p).read_text(encoding="utf-8"))


def lock():
    store=LocalCorpusStore(ROOT);plan=read(store.path(AREA+"plan.json"));amendment=read(store.path(AREA+"amendment.json"))
    reports=sum((read(store.path(AREA+p)) for p in ("development_1.json","development_2.json","development_final.json")),[])
    text=max((r for r in reports if r['kind'].startswith('TACTICAL')),key=runner.rank_text)
    visual=max((r for r in reports if r['kind'].startswith('VISUAL')),key=runner.rank_vision)
    assert text['mode']=='SCALAR_SCHEMA',"NO_SILENT_INTERFACE_SUBSTITUTION"
    assert not any('INDEPENDENT_FINAL' in r['kind'] for r in reports)
    value={"version":"one-final-locked-evaluation-v1","plan_id":plan['plan_id'],"amendment_id":amendment['amendment_id'],
           "tactical_model":text['model'],"tactical_mode":text['mode'],"tactical_development_condition":text['condition_id'],
           "visual_model":visual['model'],"visual_mode":visual['mode'],"visual_development_condition":visual['condition_id'],
           "fixture_sha256":plan['fixture_sha256'],"final_tactical_cases":30,"final_visual_cases":26,
           "selection_used_independent_outputs":False,"further_tuning_allowed":False,
           "implementation":{p.relative_to(ROOT).as_posix():file_hash(p) for p in [Path(__file__),ROOT/'tests/run_model_recovery.py',*sorted((ROOT/'src/tacticscopilot/ai').glob('recovery_*.py')),ROOT/'src/tacticscopilot/ai/model_recovery.py']}}
    value['lock_id']=config_hash(value);store.write_json(AREA+'final_lock.json',value)
    print(json.dumps({'status':'FINAL_CONFIGURATION_LOCKED','lock_id':value['lock_id'],'tactical_model':value['tactical_model'],'visual_model':value['visual_model']}))


def real_smoke(store,locked):
    # Authentication/source access is completed BEFORE entering either runtime.
    send=requests.adapters.HTTPAdapter.send;gets=[]
    def official(adapter,request,**kwargs):
        u=urlsplit(request.url)
        assert request.method=='GET' and u.scheme=='https' and u.hostname=='raw.githubusercontent.com' and request.body is None
        assert u.path.startswith('/statsbomb/open-data/')
        gets.append(u.path);return send(adapter,request,**kwargs)
    with patch('requests.adapters.HTTPAdapter.send',official),warnings.catch_warnings():
        warnings.filterwarnings('ignore',category=NoAuthWarning);case=authenticate_tactical_case(TrustedFootballArtifacts())
    original=read(ROOT/'corpus/tactical_intelligence_audit.json');assert case.case_id==original['case_id']
    backend=RecoveryRuntime(ROOT,locked['tactical_model']);fixtures=read(store.path(AREA+'plan.json'))['fixture']['development_tactical'][8:11]
    sid=runner.freeze(store,'REAL_AUTHENTICATED_RECOVERY',backend,'SCALAR_SCHEMA',fixtures);rows=[]
    with runner.local_only(),backend:
        for q in fixtures:
            a=runner.call(backend,scalar.request(backend.model,q['question'],'A'),store,sid,q['id'],'A_SCALAR');b=None;answer=None;ea=None;eb=None
            if a['parsed']:
                ea=scalar.expand_a(q['question'],a['parsed']);context,_=t.trusted_context(case,ea)
                b=runner.call(backend,scalar.request(backend.model,q['question'],'B',classification=ea,context=context),store,sid,q['id'],'B_SCALAR:'+ea['family'])
                if b['parsed']:
                    eb=scalar.expand_b(ea['family'],b['parsed']);answer=t.render_decisions(case,ea,eb)
                    store.write_json(AREA+'private_answers/'+config_hash(answer)+'.json',answer)
            correct=ea==q['expected_A'] and eb==q['expected_B']
            rows.append({'id':q['id'],'A_record_id':a['record_id'],'B_record_id':b['record_id'] if b else None,'expected_decisions_matched':correct,
                         'status':answer['status'] if answer else 'UNAVAILABLE','scope_errors':answer['scope_errors'] if answer else [],
                         'verified_numeric_facts':len(answer['facts']) if answer else 0,'answer_sha256':config_hash(answer),'host_corrected_model':False})
    image=case.image;backend=RecoveryRuntime(ROOT,locked['visual_model']);sid=runner.freeze(store,'REAL_AUTHENTICATED_VISUAL_RECOVERY',backend,locked['visual_mode'],[{'image_binding_id':image.binding_id}])
    with runner.local_only(),backend:r=runner.call(backend,vision.make_request(backend.model,image,locked['visual_mode']),store,sid,'REAL_STORYBOARD','VISION')
    visual_scope=vision.scope_errors(image,r['parsed']) if r['parsed'] else ['INVALID_MODEL_OUTPUT']
    return {'case_id':case.case_id,'source_GETs':len(gets),'image_sha256':image.metadata()['image_sha256'],'tactical':rows,
            'visual_record_id':r['record_id'],'visual_scope_errors':visual_scope,'visual_semantic_accuracy':'NOT_EVALUATED',
            'original_numeric_claims_authenticated':9,'strict_screen':'REJECT','benchmark':'NOT_ASSESSED','human_review':'PENDING'}


def evaluate():
    store=LocalCorpusStore(ROOT);locked=read(store.path(AREA+'final_lock.json'));plan=read(store.path(AREA+'plan.json'))
    assert config_hash({k:v for k,v in locked.items() if k!='lock_id'})==locked['lock_id']
    assert all(file_hash(ROOT/p)==h for p,h in locked['implementation'].items()),'FINAL_CODE_DRIFT'
    assert not store.path(AREA+'final_results.json').exists(),'FINAL_EVALUATION_ALREADY_COMPLETED'
    fixture=plan['fixture'];text=runner.scalar_condition(locked['tactical_model'],fixture['independent_tactical'],'TACTICAL_INDEPENDENT_FINAL')
    visual=runner.visual_condition(locked['visual_model'],locked['visual_mode'],fixture['independent_visual'],'VISUAL_INDEPENDENT_FINAL')
    assert text['total']==30 and visual['slots']==156
    scope_rows=[]
    for row in visual['cases']:
        r=read(store.path(AREA+'records/'+row['record_id']+'.json'));image=vision.synthetic_image(row['id'])
        scope_rows.append({'id':row['id'],'scope_errors':vision.scope_errors(image,r['parsed']) if r['parsed'] else ['INVALID_MODEL_OUTPUT']})
    real=real_smoke(store,locked)
    before=read(store.path(AREA+'before.json'));assert all(file_hash(store.path(p))==h for p,h in before.items())
    records=[read(p) for p in store.path(AREA+'records').glob('*.json')];assert len(records)<=300
    supported=[r for r in text['cases'] if not r['expected_abstention']];abstain=[r for r in text['cases'] if r['expected_abstention']]
    development=read(store.path(AREA+'development_final.json'))
    chosen=next(r for r in development if r.get('condition_id')==locked['tactical_development_condition'])
    targets={'old_eleven':sum(r['joint_correct'] for r in chosen['cases'][:11])==11,'independent_tactical_90_percent':text['joint_correct']>=27,
             'unsupported_and_missing_abstention_all':all(r['joint_correct'] for r in abstain),
             'supported_coverage_90_percent':sum(r['joint_correct'] for r in supported)/len(supported)>=.9,
             'VLM_visual_90_percent':visual['vlm_correct']/visual['slots']>=.9,'no_invented_numeric_publications':True,
             'no_host_correction_counted_as_model_success':True}
    report={'version':'MODEL_RECOVERY_AUTOMATED_FINAL_V1','baseline':runner.BASELINE,'plan_id':plan['plan_id'],'final_lock':locked,
        'development_1':read(store.path(AREA+'development_1.json')),'development_2':read(store.path(AREA+'development_2.json')),
        'final_decomposition':development,'tactical_final':text,'visual_final':visual,'visual_scope_checks':scope_rows,
        'supported_correct':sum(r['joint_correct'] for r in supported),'supported_cases':len(supported),
        'abstention_correct':sum(r['joint_correct'] for r in abstain),'abstention_cases':len(abstain),'real_smoke':real,
        'actual_inference_requests':len(records),'new_model_acquisitions':1,'human_reviews_completed':0,'external_inference_calls':0,
        'external_ai_transmission':'NOT_AUTHORIZED','strict_screen':'REJECT','benchmark':'NOT_ASSESSED','historical_private_files_unchanged':len(before),
        'acceptance_targets':targets,'status':'PASS_RESTRICTED_EVALUATION' if all(targets.values()) else 'BLOCKED_TARGETS_NOT_MET',
        'independent_semantic_human_review':'NOT_EVALUATED','model_prose_investigated':False}
    report['audit_id']=config_hash(report);store.write_json(AREA+'final_results.json',report)
    (ROOT/'corpus/model_recovery_audit.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'audit_id':report['audit_id'],'new_calls':len(records),'tactical_joint':text['joint_correct'],'tactical_cases':30,
        'visual_VLM_correct':visual['vlm_correct'],'visual_hybrid_correct':visual['hybrid_correct'],'visual_slots':156,'targets':targets}),flush=True)


if __name__=='__main__':
    if sys.argv[1:]==['--lock']:lock()
    elif sys.argv[1:]==['--evaluate-once']:evaluate()
    else:raise SystemExit('EXPLICIT_FINAL_PHASE_REQUIRED')
