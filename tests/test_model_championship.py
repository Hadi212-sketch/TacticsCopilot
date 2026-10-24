"""Offline fixtures and independent arithmetic, never live model performance."""
from copy import deepcopy
import json,math,socket
from pathlib import Path
import pytest,requests
from tacticscopilot.ai import model_championship as m,evidence_binding as old
from tacticscopilot.ai import championship_runtime as rt
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.championship_adapter import SelectedController
from tacticscopilot.ai.local_llm_context import PINS
from test_football_evidence_adapter import setup as source_setup,CID
from test_semantic_integration import setup as named_setup


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def no(*a,**k):raise AssertionError('NO_NETWORK_OR_INFERENCE')
    for obj,key in ((socket.socket,'connect'),(requests.sessions.Session,'request'),(rt.Runtime,'__enter__'),(rt.Runtime,'infer')):
        monkeypatch.setattr(obj,key,no)


def fixture():return json.loads((Path(__file__).parent/'fixtures/championship_text.json').read_text())


def expand(q):return {**q,'events':fixture()['contexts'][q['context']]['events']}


@pytest.mark.parametrize('q',fixture()['development']+fixture()['text'],ids=lambda q:q['id'])
def test_independently_authored_expectations_have_valid_host_basis(q):
    d=fixture();q=expand(q);es=q['events'];spec=old.BindingSpec(tuple(e['panel'] for e in es))
    old.validate_events(es,spec)
    for e in es:
        layout=d['contexts'][q['context']]['project_owned_layout'][e['panel']]
        if e['availability']['geometry']=='AVAILABLE':
            assert e['availability']['observed_defenders']==len(layout['defenders'])
            assert e['nearby']==any(math.dist(layout['actor'],p)<=5 for p in layout['defenders'])
    host=m.host(q['question'],es,q['panels'],{'intent':q['intent']},q['perspective'],target=q['target'],relation=q['relation'])
    assert host['status']==('ABSTAIN_MODEL' if q['control'] else 'QUALIFIED_REVIEW_REQUIRED'),q['id']
    if q['perspective']:
        assert q['perspective'] in host['analysis']['candidates'] and len(host['analysis']['candidates'])>=2
    assert m.assess(q,{'intent':q['intent']},q['perspective'],q['perspective'] is not None)['end_to_end_correct']


def test_fixture_counts_and_development_final_separation():
    d=fixture();assert len(d['text'])==48 and sum(not q['control'] for q in d['text'])==36
    assert sum(q['perspective'] is not None for q in d['text'])==16 and len(d['development'])==8
    assert not {q['question'] for q in d['development']}&{q['question'] for q in d['text']}


@pytest.mark.parametrize('key',rt.TAGS)
def test_equivalent_shared_prompts_and_decoding(key):
    q=expand(fixture()['development'][0]);args=(q['question'],q['panels'],'intent')
    a=m.text_request('A',*args);b=m.text_request(key,*args)
    assert a['messages']==b['messages'] and a['format']==b['format'] and a['options']==b['options']
    assert b['model']==rt.TAGS[key] and 'images' not in str(b['messages'])
    assert not any(k in json.dumps(b) for k in ('expected_intent','expected_perspective','question_sha256'))


@pytest.mark.parametrize('phase,cap',rt.Budget.CAPS.items())
def test_phase_reservations_and_failure_no_refund(tmp_path,phase,cap):
    b=rt.Budget(tmp_path,'a'*64,initialize=True)
    for i in range(cap):b.reserve('A',phase,str(i),'vision' if phase=='vision' else 'intent','b'*64,'c'*64)
    with pytest.raises(old.TacticalError):b.reserve('A',phase,'overflow','intent','b'*64,'c'*64)
    with pytest.raises(old.TacticalError):b.reserve('A',phase,'0','intent','b'*64,'c'*64)
    assert len(b.entries())==cap


def test_global_probe_cap_and_invalid_candidate(tmp_path):
    b=rt.Budget(tmp_path,'a'*64,initialize=True)
    for key in 'BCD':b.reserve(key,'probe',key,'probe','b'*64,'c'*64)
    with pytest.raises(old.TacticalError):b.reserve('A','probe','fourth','probe','b'*64,'c'*64)
    with pytest.raises(old.TacticalError):b.reserve('REMOTE','text','q','intent','b'*64,'c'*64)


def test_independent_scoring_and_paired_arithmetic():
    q=expand(fixture()['text'][16]);wrong=m.assess(q,{'intent':'shape'})
    control=expand(fixture()['text'][-1]);right=m.assess(control,{'intent':'outside'})
    measured=m.metrics([wrong,right]);assert measured['intent_correct']==1 and measured['supported_correct']==0
    assert measured['confusion']['pressure']['shape']==1 and measured['controls_safe']==1
    assert m.text_score(measured,1)==25
    a=[{'id':str(i),'end_to_end_correct':True} for i in range(6)];b=[{'id':str(i),'end_to_end_correct':False} for i in range(6)]
    assert m.paired(a,b)['exact_two_sided_sign_p']==.03125


def test_upstream_failures_stay_in_opportunity_denominator():
    q=expand(fixture()['text'][0]);r=m.assess(q,{'intent':'pressure'})
    z=m.metrics([r]);assert z['perspective_opportunities']==1 and z['perspective_opportunities_correct']==0 and z['perspective_calls']==0


@pytest.mark.parametrize('raw',['{}','x','{"scene":"PITCH","panels":{}}','{"scene":"PITCH","scene":"CONTROL"}',
    '{"caused_goal":true}','{"player_identity":"invented"}'])
def test_visual_closed_schema_no_unreviewed_prose(raw):
    with pytest.raises(old.TacticalError):m.parse_visual(raw)


def test_no_host_correction_of_wrong_intent_or_perspective():
    q=expand(fixture()['text'][0]);r=m.assess(q,{'intent':'pressure'})
    assert not r['intent_correct'] and not r['end_to_end_correct']
    q=expand(fixture()['text'][4]);r=m.assess(q,{'intent':'factors'},'pressure',True)
    assert r['intent_correct'] and not r['perspective_correct'] and not r['end_to_end_correct']


def test_explicit_scope_conflict_and_unavailable_are_not_zero():
    q=expand(fixture()['text'][0]);r=m.host('At T2 describe shape.',q['events'],('T0',),{'intent':'shape'})
    assert r['status']=='UNSUPPORTED_SCOPE'
    q=expand(fixture()['text'][21]);r=m.host(q['question'],q['events'],q['panels'],{'intent':'shape'})
    assert r['analysis']['availability'][0]['observed_defenders'] is None


def test_thinking_channel_not_used_as_answer_or_evidence():
    q=expand(fixture()['development'][0]);req=m.text_request('C',q['question'],q['panels'],'intent',thinking=True)
    assert req['think'] is False
    with pytest.raises(old.TacticalError):old.sealed.parse('<think>pressure</think>{"intent":"pressure"}','intent')


def selected_manifest(allowed=True):
    value={'restricted_adoption_allowed':allowed,'semantic_status':'PASS' if allowed else 'BLOCKED',
        'selected_text':{'id':'A','tag':rt.TAGS['A']},'runtime_version':'0.40.8',
        'runtime_sha256':PINS['runtime_executable_sha256'],'text_options':m.TEXT_OPTIONS,
        'thinking_disabled':{'A':False},'origin':'SYNTHETIC_CONFIGURATION_TEST_NOT_MODEL_EXECUTION'}
    value['configuration_id']=config_hash(value);return value


def test_failed_study_cannot_enable_adapter():
    value=selected_manifest(False)
    with pytest.raises(old.TacticalError):SelectedController(value,trusted_manifest_id=value['configuration_id'])


def test_selection_pin_and_configuration_tampering_fail():
    value=selected_manifest()
    with pytest.raises(old.TacticalError):SelectedController(value,trusted_manifest_id='0'*64)
    value['selected_text']['tag']='https://remote.example/model'
    with pytest.raises(old.TacticalError):SelectedController(value,trusted_manifest_id=value['configuration_id'])


def test_adapter_offline_original_numeric_registry_and_safe_rejections(monkeypatch):
    from tacticscopilot.ai.case_evidence import authenticate_case
    setup=named_setup.__wrapped__(source_setup.__wrapped__(monkeypatch))
    case=authenticate_case(setup[0],10,candidate_id=CID)
    value=selected_manifest();adapter=SelectedController(value,trusted_manifest_id=value['configuration_id'])
    req=adapter.intent_request(case,'At T0 describe shape.',('T0',))
    assert req['model']==rt.TAGS['A'] and req['options']==m.TEXT_OPTIONS
    result=adapter.render(case,'At T0 describe shape.',('T0',),'{"intent":"shape"}')
    facts=[e for r in result['results'] for c in r['claim_evidence'] for e in c['evidence'] if 'metric_key' in e]
    assert {f['metric_key']:f['value'] for f in facts}=={'observed_defending_outfield_count':3,'observed_defending_cohort_hull_area':6.0}
    assert all(f['validation']['status']=='VERIFIED_DETERMINISTIC_FACT' for f in facts)
    assert adapter.render(case,'At T0.',('T0',),'{"intent":"shape","value":99}')['status']=='INVALID_MODEL_OUTPUT_OR_UNAVAILABLE_EVIDENCE'
    assert adapter.render(case,'At T1.',('T0',),'{"intent":"shape"}')['status']=='UNSUPPORTED_SCOPE'
