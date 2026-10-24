"""Independent source-free contract tests; real model performance is separate."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import socket
from unittest.mock import patch
import pytest
import requests
from tacticscopilot.ai import tactical_reasoning_repair as r
from tacticscopilot.ai.recovery_runtime import RecoveryRuntime
from tacticscopilot.ai.document_extraction import config_hash
from run_tactical_reasoning_repair import outcome, aggregate, call
from test_tactical_intelligence import joint_synthetic, football_setup
from test_tactical_intelligence import store as recovery_store

ROOT=Path(__file__).resolve().parents[1]
FIXTURE=json.loads((ROOT/'tests/fixtures/tactical_reasoning_repair_cases.json').read_text())


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def blocked(*args,**kwargs):raise AssertionError('OFFLINE_REPAIR_TEST')
    for owner,name in ((socket.socket,'connect'),(socket.socket,'connect_ex'),(requests.sessions.Session,'request'),
                       (RecoveryRuntime,'__enter__'),(RecoveryRuntime,'generate')):
        monkeypatch.setattr(owner,name,blocked)


@pytest.mark.parametrize('q',FIXTURE['development']+FIXTURE['independent'],ids=lambda q:q['id'])
def test_independently_frozen_labels_have_consistent_typed_evidence(q):
    r.validate_context(q['context'])
    r.parse(json.dumps({'subject':q['expected_subject']}),'A')
    r.parse(json.dumps({'support':q['expected_support']}),'B')
    if q['expected_interpretation']:
        assert r.contradictions(q['expected_subject'],q['expected_interpretation'],q['context'])==[]


@pytest.mark.parametrize('flags',list(product(r.FLAGS,repeat=3)))
def test_every_three_event_pressure_combination_keeps_exact_flags(flags):
    c=deepcopy(FIXTURE['independent'][8]['context'])
    for e,flag in zip(c['events'],flags):e['under_pressure']=flag
    original=deepcopy(c);r.validate_context(c);assert c==original
    expected='MIXED_ANNOTATIONS' if len(set(flags))>1 else {
        'RECORDED_TRUE':'TRUE_ANNOTATIONS','RECORDED_FALSE':'FALSE_ANNOTATIONS','NOT_RECORDED':'PRESSURE_UNKNOWN'}[flags[0]]
    assert r.contradictions('PRESSURE',expected,c)==[]
    if len(set(flags))>1:
        assert r.contradictions('PRESSURE','TRUE_ANNOTATIONS',c)==['INTERPRETATION_SOURCE_CONTRADICTION']
        assert r.contradictions('PRESSURE','FALSE_ANNOTATIONS',c)==['INTERPRETATION_SOURCE_CONTRADICTION']
    assert c==original


def test_missing_is_not_false_and_false_is_not_nearby_annotation():
    absent=FIXTURE['independent'][2]['context'];false=FIXTURE['independent'][1]['context']
    assert r.contradictions('PRESSURE','FALSE_ANNOTATIONS',absent)
    assert r.contradictions('PRESSURE','PROXIMITY_ONLY',false)
    assert 'not proof' in r.TEXT['FALSE_ANNOTATIONS']
    assert 'not false' in r.TEXT['MIXED_ANNOTATIONS']


def test_pressure_window_not_asserted_to_apply_to_actor():
    q=FIXTURE['independent'][4]
    assert r.contradictions('PRESSURE','WINDOW_PRESSURE_EVENT_ONLY',q['context'])==[]
    assert r.contradictions('PRESSURE','TRUE_ANNOTATIONS',q['context'])
    assert 'connection to the selected actor is not established' in r.TEXT['WINDOW_PRESSURE_EVENT_ONLY']


@pytest.mark.parametrize('bad',['{}','null','[]','{"subject":"PRESSURE","number":4}',
    '{"subject":"PRESSURE","subject":"MOVEMENT"}','{"subject":["PRESSURE"]}','x'*1025])
def test_schema_rejects_values_duplicate_fields_and_prose(bad):
    with pytest.raises(r.TacticalError):r.parse(bad,'A')


@pytest.mark.parametrize('field,value',[('under_pressure',False),('nearby',0),('frame',None),('outcome','Invented'),('panel','T3')])
def test_invalid_event_states(field,value):
    c=deepcopy(FIXTURE['independent'][0]['context']);c['events'][0][field]=value
    with pytest.raises(r.TacticalError):r.validate_context(c)


def test_mixed_source_scopes_duplicate_panels_and_corridor_without_frame():
    c=deepcopy(FIXTURE['independent'][8]['context']);c['events'].reverse()
    with pytest.raises(r.TacticalError):r.validate_context(c)
    c['events']=[c['events'][0]]*2
    with pytest.raises(r.TacticalError):r.validate_context(c)
    c=deepcopy(FIXTURE['independent'][18]['context']);c['events'][0]['frame']=False
    with pytest.raises(r.TacticalError):r.validate_context(c)


def test_requests_do_not_contain_frozen_labels_or_source_references():
    q=FIXTURE['independent'][0]
    for stage in ('A','B','C'):
        req=r.request('granite4:3b',q['question'],stage,subject='PRESSURE',context=q['context'])
        user=json.loads(req['messages'][1]['content'])
        assert set(user)==({'question','selected_event_context'} if stage=='C' else {'question'})
        assert not any(k in json.dumps(req) for k in ('expected_subject','expected_support','evidence_id','source_hash','images'))
        assert req['options']['temperature']==0 and req['stream'] is False


def test_wrong_model_decision_not_changed_or_counted_as_correct():
    q=FIXTURE['independent'][0];a={'subject':'MOVEMENT'};b={'support':'QUALIFIED'};c={'interpretation':'ANONYMOUS_MOVEMENT_UNKNOWN'}
    x=outcome(q,a,b,c);assert not x['joint_correct'] and not x['topic_correct'] and not x['interpretation_correct']
    assert a=={'subject':'MOVEMENT'}


def test_host_veto_is_separate_from_genuine_model_refusal():
    q=FIXTURE['independent'][30]
    x=outcome(q,{'subject':'PRESSURE'},{'support':'QUALIFIED'},{'interpretation':'PRESSURE_UNKNOWN'})
    assert x['host_lexical_veto'] and not x['joint_correct'] and not x['request_support_correct']


def test_subject_support_and_interpretation_scored_independently():
    q=FIXTURE['independent'][1]
    x=outcome(q,{'subject':'PRESSURE'},{'support':'QUALIFIED'},{'interpretation':'PROXIMITY_ONLY'})
    assert x['topic_correct'] and x['request_support_correct'] and not x['interpretation_correct'] and x['source_veto_errors']
    s=aggregate([x]);assert s['joint_correct']==0 and s['source_vetoes']==1


def test_generic_disclaimer_cannot_replace_required_model_factor():
    q=FIXTURE['independent'][25]
    x=outcome(q,{'subject':'OUTCOME'},{'support':'QUALIFIED'},{'interpretation':'OTHER_FACTORS_UNIDENTIFIED'})
    assert not x['joint_correct'] and not x['interpretation_correct']


def test_real_response_requires_sealed_case():
    with pytest.raises(r.TacticalError):r.source_context({},'T0')
    with pytest.raises(r.TacticalError):r.render({},'Describe pressure.',{'subject':'PRESSURE'},{'support':'QUALIFIED'},{'interpretation':'PRESSURE_UNKNOWN'})


def test_sealed_synthetic_case_keeps_identity_numeric_units_and_rights(joint_synthetic):
    case,_=joint_synthetic;c,panels=r.source_context(case,'T0')
    assert len(c['events'])==1 and c['events'][0]['under_pressure']=='NOT_RECORDED'
    a={'subject':'SPATIAL_STRUCTURE'};b={'support':'QUALIFIED'};v={'interpretation':'OBSERVED_COHORT_GEOMETRY'}
    x=r.render(case,'Describe T0 observed shape.',a,b,v);repeat=r.render(case,'Describe T0 observed shape.',a,b,v)
    assert x==repeat and x['status']=='QUALIFIED' and x['facts']
    assert all(f['original_kernel_status']=='VERIFIED_DETERMINISTIC_FACT' for f in x['facts'])
    assert x['case_id']==case.case_id and x['event_annotations'][0]['source']['event_uuid']==panels[0]['event_uuid']
    assert x['external_ai_transmission']=='NOT_AUTHORIZED' and x['human_review']=='PENDING' and x['strict_screen']=='REJECT'
    assert x['benchmark']=='NOT_ASSESSED' and not x['model_corrected_by_host']
    assert all(key not in json.dumps(x) for key in ('freeze_frame','visible_area','end_location','image_base64'))


def test_source_contradiction_never_publishes_false_pressure(joint_synthetic):
    case,_=joint_synthetic
    x=r.render(case,'Describe T0 pressure.',{'subject':'PRESSURE'},{'support':'QUALIFIED'},{'interpretation':'TRUE_ANNOTATIONS'})
    assert x['status']=='ABSTAIN' and x['errors'] and x['facts']==[]


def test_certainty_veto_no_numeric_publication_or_silent_model_repair(joint_synthetic):
    case,_=joint_synthetic
    x=r.render(case,'Prove whole-team shape.',{'subject':'SPATIAL_STRUCTURE'},{'support':'QUALIFIED'},{'interpretation':'OBSERVED_COHORT_GEOMETRY'})
    assert x['status']=='ABSTAIN' and x['host_veto_separately_measured'] and x['model_support']=='QUALIFIED' and x['facts']==[]


class Fake:
    identity={'model':'SYNTHETIC_ADAPTER'}
    def __init__(self,raw='{}',error=None):self.raw=raw;self.error=error
    def generate(self,request):
        if self.error:raise self.error
        return {'message':{'content':self.raw}}


@pytest.mark.parametrize('adapter',[Fake(error=TimeoutError('PRIVATE_PAYLOAD')),Fake(error=ConnectionError('PRIVATE_HOST')),
    Fake('not JSON'),Fake('{"subject":"PRESSURE","value":9}')])
def test_failure_journal_is_private_and_stdout_content_free(recovery_store,adapter,capsys):
    record=call(adapter,{},recovery_store,'0'*64,'synthetic','A')
    assert record['error']=='LOCAL_EXECUTION_OR_SCHEMA_FAILURE' and record['parsed'] is None and record['execution']=='SYNTHETIC_TEST_ADAPTER'
    assert capsys.readouterr().out=='' and record['human_review']=='PENDING'
    assert config_hash({k:v for k,v in record.items() if k!='record_id'})==record['record_id']


def test_old_pressure_aggregation_and_historical_audit_remain_unchanged():
    old=json.loads((ROOT/'corpus/model_recovery_audit.json').read_text())
    assert old['audit_id']=='0a12c8dbeffb12588eb6d2f00fb56f5cb1e435470996eab992f235f19431f2ae'
    assert old['actual_inference_requests']==299
    assert config_hash({k:v for k,v in old.items() if k!='audit_id'})==old['audit_id']
