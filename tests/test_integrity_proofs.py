from copy import deepcopy
import pytest
from tacticscopilot.ai import integrity_proofs as p
from tacticscopilot.ai.grounded_football import fingerprint


def source():
    return {'origin':'PROJECT_OWNED_SYNTHETIC_NOT_STATSBOMB','event_uuid':'unit-event','panel':'T0','coordinate_frame':p.FRAME,'unit':p.UNIT,
        'actor_id':'a','cohort_ids':['d'],'action':'Pass','outcome':'Complete','pressure_annotation':'NOT_RECORDED','endpoints':{'start':[10,10],'end':[50,10]},
        'quantity_available':dict.fromkeys(p.OPERATIONS,True),'entities':{
          'a':{'event_uuid':'unit-event','role':'actor','position':[10,10]},
          'd':{'event_uuid':'unit-event','role':'defender','position':[20,10],'source_observed':True}}}


def fixture(operation='nearest_actor'):
    registry=p.project_owned_registry({'unit-event':source()})
    return registry,p.make_proof(registry,'unit-event',operation,['T0'])


@pytest.mark.parametrize('operation',p.OPERATIONS)
def test_independent_reconstruction(operation):
    registry,proof=fixture(operation)
    assert p.verify_proof(proof,registry,['T0'])['valid']


@pytest.mark.parametrize('field,value',[
    ('actor_id','d'),('cohort_ids',[]),('event_uuid','other'),('panel','T1'),('selected_scope',['T1']),
    ('coordinate_frame','another-frame'),('unit','metres'),('value',0),('source_evidence_sha256','fabricated'),
    ('endpoint_subject','actor'),('source_position_refs',[{'entity_id':'unrelated'}])])
def test_correct_arithmetic_does_not_excuse_wrong_identity_or_provenance(field,value):
    registry,proof=fixture();proof[field]=value
    proof['proof_id']=fingerprint({k:v for k,v in proof.items()if k!='proof_id'})
    assert not p.verify_proof(proof,registry,['T0'])['valid']


def test_missing_is_not_zero_and_zero_can_be_authentic():
    s=source();s['entities']['d']['position']=[10,10];registry=p.project_owned_registry({'unit-event':s})
    proof=p.make_proof(registry,'unit-event','nearest_actor',['T0']);assert proof['value']==0 and p.verify_proof(proof,registry,['T0'])['valid']
    s['quantity_available']['nearest_actor']=False;registry=p.project_owned_registry({'unit-event':s})
    proof=p.make_proof(registry,'unit-event','nearest_actor',['T0']);assert proof['value']is None
    proof['value']=0;proof['proof_id']=fingerprint({k:v for k,v in proof.items()if k!='proof_id'})
    assert not p.verify_proof(proof,registry,['T0'])['valid']


def test_untrusted_dictionary_or_real_source_cannot_be_laundered():
    registry,proof=fixture()
    assert not p.verify_proof(proof,{'source':'invented'},['T0'])['valid']
    s=source();s['origin']='STATSBOMB'
    with pytest.raises(ValueError,match='REAL_SOURCE'):p.project_owned_registry({'unit-event':s})
    with pytest.raises(ValueError,match='FACTORY'):p.SyntheticRegistry({'unit-event':source()})


def test_cohort_cannot_silently_omit_the_closest_source_entity():
    s=source();s['entities']['d2']=dict(s['entities']['d'],position=[11,10])
    with pytest.raises(ValueError,match='COHORT_MEMBERSHIP'):p.project_owned_registry({'unit-event':s})


def test_cross_event_points_rejected_at_source_boundary():
    s=source();s['entities']['d']['event_uuid']='other'
    with pytest.raises(ValueError,match='ENTITY_EVENT'):p.project_owned_registry({'unit-event':s})


def test_unavailable_pass_target_does_not_become_valid_geometry():
    s=source();s['action']='Carry';registry=p.project_owned_registry({'unit-event':s})
    proof=p.make_proof(registry,'unit-event','segment_clearance',['T0'])
    assert proof['value']is None and proof['missing_reason']=='VALID_PASS_SEGMENT_UNAVAILABLE'


def test_registry_data_cannot_be_mutated_through_a_returned_view():
    registry,proof=fixture();copy=registry.source('unit-event');copy['entities']['d']['position']=[90,90]
    assert p.verify_proof(proof,registry,['T0'])['valid']


@pytest.mark.parametrize('field,value',[('pressure_annotation',False),('pressure_annotation',None),('outcome','Goal')])
def test_inconsistent_source_action_or_missing_flag_cannot_be_authenticated(field,value):
    s=source();s[field]=value
    with pytest.raises(ValueError,match='ANNOTATION|ACTION_SPECIFIC'):p.project_owned_registry({'unit-event':s})
