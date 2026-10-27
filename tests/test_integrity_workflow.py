from copy import deepcopy
import json
import pytest
from tacticscopilot.ai import integrity_workflow as w,integrity_claims as c,integrity_data as d,integrity_proofs as p


def test_model_request_is_gold_free_and_host_references_are_not_copied():
    packet={'scope':['T0'],'events':[{'panel':'T0','event_uuid':'PRIVATE_EVENT','source_record_id':'PRIVATE_SOURCE','action':'Carry'}],
      'geometry':[{'panel':'T0','kind':'actor_space','value':0,'unit':p.UNIT,'proof_id':'PRIVATE_PROOF'}],'availability':{},'limits':[]}
    original=deepcopy(packet)
    case={'track':'text','question':'Read the selected record.','packet':packet,'gold':{'secret':'NEVER_INCLUDE_PRIVATE_TARGET'}}
    encoded=json.dumps(w.messages(case,[]))
    assert all(s not in encoded for s in('PRIVATE_EVENT','PRIVATE_SOURCE','PRIVATE_PROOF','NEVER_INCLUDE_PRIVATE_TARGET'))
    assert packet==original and w.model_packet(packet)['geometry'][0]['value']==0


def test_prior_model_plan_is_untrusted_and_not_silently_replaced_by_gold():
    case={'track':'explain','question':'Explain the selected event.','packet':None,'prior_plan_raw':'WRONG_MODEL_PLAN','gold':{'plan':'PRIVATE_GOLD'}}
    encoded=json.dumps(w.messages(case,[]))
    assert 'WRONG_MODEL_PLAN'in encoded and 'untrusted_previous_model_plan'in encoded and 'PRIVATE_GOLD'not in encoded


def test_plan_duplicates_and_invented_identifiers_remain_invalid():
    claim=dict(panel='T0',kind='action',value='Pass')
    value=dict(decision=dict(task='pass',support='answer',focus='ball_endpoints'),claims=[claim,claim],limitations=[])
    with pytest.raises(ValueError,match='DUPLICATE'):w.parse(json.dumps(value),'plan')
    value['claims']=[dict(claim,event_uuid='model-invented')]
    with pytest.raises(ValueError,match='CLAIM_SCHEMA'):w.parse(json.dumps(value),'plan')


def test_wrong_but_well_formed_semantic_selection_is_preserved_for_scoring():
    raw='{"task":"structure","support":"answer","focus":"observed_shape"}'
    assert w.parse(raw,'text')==json.loads(raw)


def test_teacher_json_uses_decoder_key_order_without_changing_reference_values():
    panel={k:values[0]for k,values in reversed(list(w.PANEL.items()))}
    observation=dict(scene='pitch',panels=[panel]);before=deepcopy(observation)
    decoded=json.loads(w.target(dict(track='visual',gold=dict(observation=observation))))
    assert list(decoded['panels'][0])==list(w.PANEL)
    assert decoded==observation==before


def test_actual_source_possession_cannot_be_changed_by_an_authentic_reference():
    panel=dict(label='T2',actor=[20,20],ball=[28,28],defenders=[],attackers=[],camera='ABSENT',segment=None)
    source=d.source_from_panel('event','observation',panel,'Carry','FALSE','Complete')
    reg=p.project_owned_registry({'observation':source});packet=d.permitted_packet({'observation':source},['observation'])
    packet['events'][0]['possession']=1
    assert c.verify_typed(dict(panel='T2',kind='action',value='Carry'),packet,None,reg)['verdict']=='UNSUPPORTED_ASSERTION'


def test_numeric_proof_from_different_observation_is_not_bound_by_shared_event_id():
    panel=dict(label='T0',actor=[20,20],ball=[28,28],defenders=[[40,20]],attackers=[],camera='ABSENT',segment=None)
    a=d.source_from_panel('event','observation-a',panel,'Carry','FALSE','Complete')
    panel['defenders']=[[60,20]];b=d.source_from_panel('event','observation-b',panel,'Carry','FALSE','Complete')
    reg=p.project_owned_registry({'observation-a':a,'observation-b':b});proof=p.make_proof(reg,'observation-a','nearest_actor',['T0'])
    packet=d.permitted_packet({'observation-b':b},['observation-b'])
    packet['geometry']=[dict(panel='T0',kind='actor_space',availability='AVAILABLE',value=20,unit=p.UNIT,proof_id=proof['proof_id'])]
    assert c.verify_typed(dict(panel='T0',kind='measurement',value='actor_space'),packet,None,reg,{proof['proof_id']:proof})['verdict']=='UNSUPPORTED_ASSERTION'
