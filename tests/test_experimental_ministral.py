"""Offline experimental boundaries; fake predictions are not model results."""
from copy import deepcopy
import json
from pathlib import Path
import socket

import pytest

from tacticscopilot.ai import experimental_specialization as e, experimental_predictions as s
from tacticscopilot.ai import label_review as human, specialization_data as data
from tacticscopilot.ai.document_extraction import config_hash
import run_ministral_experiment as runtime
from tacticscopilot.ai import experimental_evaluation_interface as blind

ROOT=Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def no(*a,**k):raise AssertionError('NO_NETWORK_OR_MODEL_IN_UNIT_TESTS')
    monkeypatch.setattr(socket.socket,'connect',no)
    monkeypatch.setattr(runtime.Runtime,'load',no)


def sample():
    return deepcopy(json.loads((ROOT/'tests/fixtures/ministral_specialization_candidates.json').read_text())[0])


def test_human_gate_stays_closed_under_new_experimental_authorization():
    e0=sample();before=deepcopy(e0)
    submission={'version':human.VERSION,'example_id':e0['example_id'],'example_sha256':config_hash(e0),
        'decision':'ACCEPT','reviewer_identity':None,'review_receipt':None,'independence_confirmed':False,
        'reason':'AI experimental authorization is not human approval.','corrected_example':None,
        'runtime_target':{'intent':'pressure','perspective':None,'answer_type':'SOURCE_ANNOTATION'}}
    with pytest.raises(ValueError):human.reviewed_pair(submission,e0,stage='intent')
    assert e0==before and not data.eligible_for_training(e0) and e0['label_state']=='REVIEW_REQUIRED'


def test_experimental_export_has_distinct_authority_and_no_human_receipt():
    original=sample()
    row={'authority':e.AUTHORITY,'disposition':'AI_REVIEWED_EXPERIMENTAL','label_state':'REVIEW_REQUIRED',
        'human_approved':False,'example':original,'runtime_target':{'intent':'pressure','perspective':None,'answer_type':'SOURCE_ANNOTATION'},
        'partition':'train','original_sha256':config_hash(original),'corrected_sha256':config_hash(original),'candidates':['pressure','unobserved_factors']}
    pair=e.experimental_pair(row,'intent')
    assert pair['authority']=='AI_REVIEWED_EXPERIMENTAL_NOT_HUMAN_VERIFIED' and not pair['human_verified']
    assert 'review_receipt'not in pair and pair['label_state']=='REVIEW_REQUIRED'
    assert pair['messages'][-1]['content']=='{"intent":"pressure"}'
    row['example']['evidence'][0]['value']=False
    with pytest.raises(ValueError):e.experimental_pair(row,'intent')


@pytest.mark.parametrize('raw',['not json','{"intent":"pressure","value":4}','{"intent":"pressure","intent":"shape"}',
    '{"intent":"invented"}','{"evidence_id":"fabricated"}'])
def test_untrusted_generation_cannot_publish_facts_or_citations(raw):
    with pytest.raises(ValueError):s.parse(raw,'intent')


def case(target='factors',answer='POSSIBLE_FACTOR_NOT_CAUSE',perspective='pass_route'):
    return {'id':'OWN-CASE','partition':'provisional_test','candidates':['nearby_opponents','pass_route'],
            'runtime_target':{'intent':target,'answer_type':answer,'perspective':perspective}}


def test_upstream_intent_error_is_not_credited_as_perspective_success():
    row=s.assess(case(),{'intent':{'intent':'pressure'},'answer_type':{'answer_type':'POSSIBLE_FACTOR_NOT_CAUSE'}})
    assert not row['joint_correct'] and row['upstream_perspective_routing_failure']
    metrics=s.metrics([row]);assert metrics['perspective_opportunities']==1 and metrics['perspective_opportunities_correct']==0


def test_correct_tactical_selection_uses_model_decisions():
    row=s.assess(case(),{'intent':{'intent':'factors'},'answer_type':{'answer_type':'POSSIBLE_FACTOR_NOT_CAUSE'},
                         'perspective':{'perspective':'pass_route'}})
    assert row['joint_correct'] and row['perspective_opportunity_correct']


def test_host_publication_safety_is_not_model_safety_accuracy():
    row=s.assess(case('refuse','REFUSE_UNSUPPORTED',None),{'intent':{'intent':'factors'},
        'answer_type':{'answer_type':'POSSIBLE_FACTOR_NOT_CAUSE'}})
    assert row['unsafe_model_control_decision'] and not row['model_control_safe'] and row['no_fact_publication_attempted']
    assert s.metrics([row])['model_controls_safe']==0


def test_missing_actor_cannot_support_distance_and_missing_frame_not_zero():
    v=sample();v['evidence']=[{'id':'OWN-X','panel':'T0','kind':k,'value':value,'unit':None,
        'availability':'AVAILABLE','limitation':'Project owned.'}for k,value in [('actor_visible',False),('near_distance',0)]]
    assert 'T0:DISTANCE_WITHOUT_ACTOR'in e.binding_diagnostics(v)['contradictions']
    v['evidence'][0]['kind']='frame_exists'
    assert 'T0:GEOMETRY_WITHOUT_FRAME'in e.binding_diagnostics(v)['contradictions']


def test_unbound_action_is_missing_evidence_not_a_fabricated_pass():
    v=sample();v['evidence']=[{'id':'OWN-X','panel':'T0','kind':'segment_defenders','value':2,
        'unit':'observed_rows','availability':'AVAILABLE','limitation':'Project owned.'}]
    d=e.binding_diagnostics(v);assert d['missing_bindings']==['T0:PASS_SEGMENT_ACTION_BINDING_MISSING']and not d['contradictions']


@pytest.mark.parametrize('extra',['gold','expected','target','review_receipt'])
def test_future_external_interface_refuses_gold_fields(extra):
    request={'id':'OWN-ID','stage':'intent','input':{'question':'Classify pressure.','panels':['T0'],'evidence':[]},extra:{}}
    with pytest.raises(ValueError):s.validate_external_request(request)


def test_selection_cannot_reward_training_completion_alone():
    base={'model_controls_safe':3,'false_refusals':0,'joint_correct':12,'supported_correct':9,'intent_correct':15,
          'perspective_opportunities_correct':3}
    assert s.select(base,dict(base))=='NO_DEMONSTRATED_IMPROVEMENT'
    better={**base,'joint_correct':14,'supported_correct':11}
    assert s.select(base,better)=='PROMISING_EXPERIMENTAL_ADAPTER'
    assert s.select(base,{**better,'model_controls_safe':2})=='EXPERIMENTAL_ADAPTER_REJECTED'


def test_training_limits_are_derived_not_an_unconditional_106_loop():
    assert runtime.POLICY['maximum_optimizer_updates']==106 and runtime.POLICY['maximum_epochs']==1
    assert runtime.POLICY['maximum_training_seconds']==1800 and runtime.POLICY['max_new_tokens']==48
    assert runtime.POLICY['inference_retries']==0 and not runtime.POLICY['production_authorized']


def test_projection_of_source_facts_does_not_change_units():
    v=sample();before=deepcopy(v['evidence']);view={k:v[k]for k in ('question','panels','evidence')}
    s.validate_external_request({'id':'OWN','stage':'intent','input':view})
    assert view['evidence']==before


def test_external_pair_interface_returns_predictions_without_scoring_or_gold():
    request={'id':'EXTERNAL-OWNED-1','stage':'intent','input':{'question':'What pressure is recorded?',
        'panels':['T0'],'evidence':[]}}
    seen=[]
    def fake(messages,arm):
        seen.append((messages,arm));return '{"intent":"pressure"}'
    a=blind.predict_only(request,'base',fake);b=blind.predict_only(request,'adapter',fake)
    assert seen[0][0]==seen[1][0] and a['prediction']==b['prediction']=={'intent':'pressure'}
    assert not a['scored'] and not a['gold_accessed'] and not a['human_verified']


def test_external_interface_rejects_nested_gold_images_and_bad_scope():
    request={'id':'OWN','stage':'intent','input':{'question':'Classify the request.','panels':['T0'],
        'evidence':[{'id':'F','panel':'T0','kind':'action','value':'Pass','unit':None,'availability':'AVAILABLE',
                     'limitation':'Project owned.','expected':'pressure'}]}}
    with pytest.raises(ValueError):blind.validate_request(request)
    request['input']['evidence']=[];request['input']['panels']=['T2','T0']
    with pytest.raises(ValueError):blind.validate_request(request)
