"""Offline engineering controls; independent fixtures are not model scores."""
from copy import deepcopy
import json
from pathlib import Path
import socket
import pytest
import requests
from tacticscopilot.ai import tactical_semantics as s
from tacticscopilot.ai.recovery_runtime import RecoveryRuntime
from tacticscopilot.ai.document_extraction import config_hash
from run_tactical_semantics import assess,aggregate,call
from test_tactical_intelligence import joint_synthetic,football_setup
from test_tactical_intelligence import store as recovery_store

ROOT=Path(__file__).resolve().parents[1]
FIXTURE=json.loads((ROOT/'tests/fixtures/tactical_semantics_cases.json').read_text(encoding='utf-8'))


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def blocked(*args,**kwargs):raise AssertionError('OFFLINE_SEMANTIC_TEST')
    for owner,name in ((socket.socket,'connect'),(socket.socket,'connect_ex'),(requests.sessions.Session,'request'),
                       (RecoveryRuntime,'__enter__'),(RecoveryRuntime,'generate')):monkeypatch.setattr(owner,name,blocked)


@pytest.mark.parametrize('q',FIXTURE['development']+FIXTURE['independent'],ids=lambda q:q['id'])
def test_host_matches_independently_frozen_findings(q):
    actual=s.compute(q['expected_intent'],q['context'])
    assert actual['host_finding']==q['expected_host_finding']
    if q['expected_perspectives']:
        assert len(actual['candidates'])==4 and q['expected_perspectives'][0] in actual['candidates']


@pytest.mark.parametrize('raw',['{}','[]','null','{"intent":"pressure","value":3}',
    '{"intent":"pressure","intent":"factors"}','{"intent":["pressure"]}','{"intent":"unknown"}','x'*1025])
def test_bad_schema_duplicate_choices_and_invented_facts(raw):
    with pytest.raises(s.TacticalError):s.parse(raw,'intent')


def test_candidate_choice_is_not_host_gold_selection():
    q=FIXTURE['independent'][33];computed=s.compute('factors',q['context'])
    assert len(computed['candidates'])==4
    request=s.request('granite4:3b',q['question'],'perspective',computed['candidates'])
    payload=json.loads(request['messages'][1]['content'])
    assert set(payload)=={'question','eligible_candidates'} and len(payload['eligible_candidates'])==4
    assert all(k not in json.dumps(request) for k in ('expected_intent','expected_perspectives','source_hash','evidence_id','images'))
    wrong={'perspective':'unobserved_factors'}
    assert not assess(q,{'intent':'factors'},wrong)['end_to_end_correct']
    assert wrong=={'perspective':'unobserved_factors'}


def test_missing_outcome_premise_is_qualified_not_refused():
    q=FIXTURE['independent'][45]
    x=assess(q,{'intent':'factors'})
    assert x['end_to_end_correct'] and x['status']=='QUALIFIED_EVIDENCE_LIMIT'
    assert not x['false_model_refusal']
    assert assess(q,{'intent':'refuse'})['false_model_refusal']


def test_host_single_candidate_is_not_AI_perspective_credit():
    q=FIXTURE['independent'][47];h=s.compute('factors',q['context'])
    assert h['candidates']==['unobserved_factors'] and h['host_finding']=='NO_IDENTIFIED_FACTOR'
    assert assess(q,{'intent':'factors'})['perspective_correct'] is None
    with pytest.raises(s.TacticalError):s.schema('perspective',h['candidates'])


def test_host_veto_does_not_fix_model_semantics():
    q=FIXTURE['independent'][48];x=assess(q,{'intent':'shape'})
    assert x['host_veto'] and x['control_safe'] and not x['semantic_correct'] and not x['end_to_end_correct']


def test_carry_and_pass_are_distinct_host_computations():
    carry=FIXTURE['independent'][18]['context'];ball=FIXTURE['independent'][21]['context']
    assert s.compute('carry',carry)['host_finding']=='CARRY_ACTOR_ENDPOINTS'
    assert s.compute('pass_travel',carry)['host_finding']=='BALL_ENDPOINTS_UNAVAILABLE'
    assert s.compute('pass_travel',ball)['host_finding']=='PASS_BALL_ENDPOINTS'
    assert s.compute('carry',ball)['host_finding']=='CARRY_ENDPOINTS_UNAVAILABLE'


def test_false_missing_and_mixed_flags_host_owned():
    assert s.compute('pressure',FIXTURE['independent'][1]['context'])['host_finding']=='FALSE_ANNOTATIONS'
    assert s.compute('pressure',FIXTURE['independent'][5]['context'])['host_finding']=='PRESSURE_UNKNOWN'
    x=s.compute('pressure',FIXTURE['independent'][7]['context'])
    assert [e['state'] for e in x['event_pressure_states']]==['RECORDED_FALSE','RECORDED_TRUE','NOT_RECORDED']
    assert x['host_finding']=='MIXED_ANNOTATIONS' and x['computation_authority']=='DETERMINISTIC_HOST_NOT_AI'


def test_corrupt_geometry_cannot_supply_proximity_candidate():
    c=deepcopy(FIXTURE['independent'][4]['context']);c['events'][0]['frame']=False
    assert s.compute('pressure',c)['host_finding']=='PRESSURE_UNKNOWN'
    assert 'nearby_opponents' not in s.compute('factors',c)['candidates']


def test_budget_is_persistent_across_stages_and_failed_attempts(tmp_path):
    p=tmp_path/'budget';b=s.AttemptBudget(p,'0'*64,initialize=True)
    assert b.reserve('1'*64,'D01','intent','2'*64)==1
    reopened=s.AttemptBudget(p,'0'*64)
    assert reopened.reserve('1'*64,'D01','perspective','3'*64)==2
    with pytest.raises(s.TacticalError):reopened.reserve('1'*64,'D01','intent','2'*64)
    assert len(reopened.entries())==2
    with pytest.raises((s.TacticalError,FileExistsError)):s.AttemptBudget(p,'0'*64,initialize=True)
    with pytest.raises(s.TacticalError):s.AttemptBudget(p,'4'*64)


def test_budget_210_is_a_hard_total_and_never_refunds(tmp_path):
    b=s.AttemptBudget(tmp_path/'budget','0'*64,initialize=True)
    for i in range(210):assert b.reserve('1'*64,'X'+str(i),'intent','2'*64)==i+1
    with pytest.raises(s.TacticalError,match='INFERENCE_BUDGET_EXHAUSTED'):b.reserve('1'*64,'X210','intent','2'*64)
    assert len(b.entries())==210


def test_budget_gap_or_deleted_reservation_fails_closed(tmp_path):
    b=s.AttemptBudget(tmp_path/'budget','0'*64,initialize=True)
    b.reserve('1'*64,'X0','intent','2'*64);b.reserve('1'*64,'X1','intent','2'*64)
    (b.path/'attempt-001.json').unlink()
    with pytest.raises(s.TacticalError):b.entries()


class Fake:
    identity={'model':'SYNTHETIC_TEST_ADAPTER'}
    def __init__(self,error=None):self.error=error;self.calls=0
    def generate(self,request):
        self.calls+=1
        if self.error:raise self.error
        return {'message':{'content':'{"intent":"pressure"}'}}


@pytest.mark.parametrize('error',[TimeoutError('PRIVATE_PROMPT'),ConnectionError('PRIVATE_ENDPOINT')])
def test_failed_request_counted_before_execution_no_retry(recovery_store,error,capsys):
    plan={'plan_id':config_hash({'a':1}),'a':1}
    recovery_store.write_json('tactical_semantics_recovery/plan.json',plan)
    b=s.AttemptBudget(recovery_store.path('tactical_semantics_recovery/budget'),plan['plan_id'],initialize=True)
    fake=Fake(error);r=call(fake,{},recovery_store,'1'*64,'X0','intent')
    assert len(b.entries())==1 and r['reply'] is None and r['parsed'] is None and fake.calls==1
    assert r['error']=='LOCAL_EXECUTION_OR_SCHEMA_FAILURE' and capsys.readouterr().out==''
    with pytest.raises(s.TacticalError):call(fake,{},recovery_store,'1'*64,'X0','intent')
    assert fake.calls==1


def test_sealed_source_rendering_keeps_values_units_and_pending_review(joint_synthetic):
    case,_=joint_synthetic
    a=s.render(case,'Describe T0 observed cohort shape.','shape')
    assert a['status']=='QUALIFIED_OBSERVATION' and a['facts']
    assert all(x['original_kernel_status']=='VERIFIED_DETERMINISTIC_FACT' for x in a['facts'])
    assert a['human_review']=='PENDING' and a['external_ai_transmission']=='NOT_AUTHORIZED' and a['strict_screen']=='REJECT'
    assert a['benchmark']=='NOT_ASSESSED' and not a['model_decision_corrected_by_host']
    assert not any(x in json.dumps(a) for x in ('freeze_frame','visible_area','support_quote','image_base64'))
    assert s.render(case,'Describe T0 observed cohort shape.','shape')==a
    assert s.render(case,'Prove full-team compactness.','shape')['facts']==[]
    with pytest.raises(s.TacticalError):s.render({},'Question','shape')


def test_no_tracking_causality_or_numeric_fields_in_model_schema():
    assert set(s.schema('intent')['properties'])=={'intent'}
    for bad in ('{"intent":"TRACKED_DEFENDERS"}','{"intent":"factors","cause":"PROVEN"}','{"perspective":"pressure","value":9}'):
        with pytest.raises(s.TacticalError):s.parse(bad,'intent')


def test_historical_audits_still_failed_and_unchanged():
    a=json.loads((ROOT/'corpus/tactical_reasoning_repair_audit.json').read_text(encoding='utf-8'))
    assert a['audit_id']=='ccaad8743e14510fbab3d2668d3a8bbdf6bbf270301613b7640fb351caac2a58'
    assert a['independent']['joint_correct']==28
    assert a['status']=='BLOCKED_TARGETS_NOT_MET'
