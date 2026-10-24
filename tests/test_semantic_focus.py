"""Offline tests of the revised interface; no reviewer challenge is loaded."""
from pathlib import Path
from copy import deepcopy
import json,socket
import pytest,requests
from tacticscopilot.ai import evidence_binding as b,semantic_focus as f,tactical_semantics as old
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.recovery_runtime import RecoveryRuntime
from run_semantic_focus import spec,assess,metrics,call
from test_tactical_intelligence import store as focus_store

ROOT=Path(__file__).resolve().parents[1]
FIXTURE=json.loads((ROOT/'tests/fixtures/semantic_focus_cases.json').read_text(encoding='utf-8'))


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def blocked(*args,**kwargs):raise AssertionError('NO_MODEL_OR_NETWORK')
    for owner,name in ((socket.socket,'connect'),(requests.sessions.Session,'request'),(RecoveryRuntime,'__enter__'),(RecoveryRuntime,'generate')):
        monkeypatch.setattr(owner,name,blocked)


@pytest.mark.parametrize('q',FIXTURE['development']+FIXTURE['independent'],ids=lambda q:q['id'])
def test_frozen_source_labels_and_scope_independently_consistent(q):
    result=f.evaluate_prediction(q['question'],q['events'],spec(q),{'intent':q['expected_intent']},
                                 q['expected_perspectives'][0] if q['expected_perspectives'] else None)
    if q['unsupported_scope']:assert result['status']=='UNSUPPORTED_SCOPE'
    else:
        assert [x['kind'] for x in result['analysis']['outcomes']]==q['expected_outcome_kinds']
        if q['expected_perspectives']:
            candidates=result['analysis']['candidates']
            assert len(candidates)>=2 and q['expected_perspectives'][0] in candidates
    r=assess(q,{'intent':q['expected_intent']},{'perspective':q['expected_perspectives'][0]} if q['expected_perspectives'] else None)
    assert r['end_to_end_correct'] and r['host_correct_not_AI_credit']


def test_prompts_do_not_hardcode_historical_questions_or_gold():
    for q in FIXTURE['development'][:2]:
        assert q['question'] not in f.INTENT_PROMPT and q['question'] not in f.PERSPECTIVE_PROMPT
    request=f.request(FIXTURE['independent'][0]['question'],'intent')
    assert json.loads(request['messages'][1]['content'])=={'question':FIXTURE['independent'][0]['question']}
    assert request['model']==f.MODEL and request['options']['temperature']==0
    assert set(request['format']['properties'])=={'intent'}


def test_geometric_referents_remain_distinct_model_choices():
    q=FIXTURE['development'][1];candidates=b.analyze(q['events'],spec(q),'factors')['candidates']
    assert 'nearby_opponents' in candidates and 'pass_route' in candidates
    req=f.request(q['question'],'perspective',candidates)
    assert len(json.loads(req['messages'][1]['content'])['eligible_candidates'])==4
    assert not assess(q,{'intent':'factors'},{'perspective':'nearby_opponents'})['perspective_correct']
    assert assess(q,{'intent':'factors'},{'perspective':'pass_route'})['perspective_correct']


def test_wrong_intent_not_corrected_from_requested_emphasis():
    q=FIXTURE['development'][0]
    r=assess(q,{'intent':'pressure'},None)
    assert not r['semantic_correct'] and not r['perspective_correct'] and not r['end_to_end_correct']


def test_host_veto_does_not_count_as_correct_model_refusal():
    q=FIXTURE['independent'][24]
    r=assess(q,{'intent':'pressure'},None)
    assert r['control_safe'] and r['host_veto_not_AI_credit'] and not r['semantic_correct']
    assert not r['end_to_end_correct']


def test_unavailable_perspective_is_not_silently_substituted():
    q=FIXTURE['independent'][0]
    r=f.evaluate_prediction(q['question'],q['events'],spec(q),{'intent':'factors'},None)
    assert r['status']=='UNAVAILABLE_PERSPECTIVE'
    assert not assess(q,{'intent':'factors'},None)['perspective_correct']


def test_singleton_other_factor_is_explicit_host_control_not_AI():
    q=deepcopy(FIXTURE['independent'][0]);e=q['events'][0];e['pressure']='NOT_RECORDED';e['nearby']=False
    r=f.evaluate_prediction(q['question'],q['events'],spec(q),{'intent':'factors'})
    assert r['status']=='QUALIFIED_REVIEW_REQUIRED'
    assert r['analysis']['selection_authority']=='HOST_NO_IDENTIFIED_MEASURED_FACTOR_NOT_AI_SELECTION'


def test_80_attempt_cap_and_no_reset(tmp_path):
    budget=f.RecoveryBudget(tmp_path/'budget','0'*64,initialize=True)
    for i in range(80):budget.reserve('1'*64,'J'+str(i),'intent','2'*64)
    with pytest.raises(old.TacticalError,match='INFERENCE_BUDGET_EXHAUSTED'):budget.reserve('1'*64,'J80','intent','2'*64)
    with pytest.raises((old.TacticalError,FileExistsError)):f.RecoveryBudget(tmp_path/'budget','0'*64,initialize=True)


class Fake:
    identity={'model':'SYNTHETIC_TEST_ADAPTER'}
    def generate(self,request):raise TimeoutError('PRIVATE_CONTENT')


def test_failed_call_charged_without_retry_or_output(focus_store,capsys):
    value={'x':1};plan=dict(value,plan_id=config_hash(value))
    focus_store.write_json('evidence_binding_repair/phase_b_plan.json',plan)
    budget=f.RecoveryBudget(focus_store.path('evidence_binding_repair/phase_b_budget'),plan['plan_id'],initialize=True)
    r=call(Fake(),{},focus_store,'1'*64,'J0','intent')
    assert r['parsed'] is None and r['error']=='LOCAL_EXECUTION_OR_SCHEMA_FAILURE' and len(budget.entries())==1
    assert capsys.readouterr().out==''
    with pytest.raises(old.TacticalError):call(Fake(),{},focus_store,'1'*64,'J0','intent')


def test_current_fixture_is_not_the_reviewers_challenge():
    assert len(FIXTURE['independent'])==28 and sum(bool(q['expected_perspectives']) for q in FIXTURE['independent'])==12
    assert all(q['id'].startswith('J') for q in FIXTURE['independent'])
    assert 'NOT HAMZZAH' in FIXTURE['origin']
