from copy import deepcopy
import pytest
from tacticscopilot.ai import integrity_claims as c,integrity_proofs as p


def context():
    source={'origin':'PROJECT_OWNED_SYNTHETIC_NOT_STATSBOMB','event_uuid':'unit','panel':'T0','coordinate_frame':p.FRAME,'unit':p.UNIT,
      'actor_id':'a','cohort_ids':['d0','d1','d2','d3'],'action':'Carry','outcome':'Complete','pressure_annotation':'FALSE',
      'endpoints':{'start':[20,20],'end':[24,23]},'quantity_available':dict.fromkeys(p.OPERATIONS,True),
      'entities':{'a':{'role':'actor','event_uuid':'unit','position':[20,20]},
        **{'d'+str(i):{'role':'defender','source_observed':True,'event_uuid':'unit','position':point}for i,point in enumerate([[20,20],[80,70],[81,60],[90,60]])}}}
    registry=p.project_owned_registry({'unit':source});proof=p.make_proof(registry,'unit','nearest_actor',['T0'])
    packet={'scope':['T0'],'events':[{'event_uuid':'unit','panel':'T0','action':'Carry','outcome':'Complete','pressure_annotation':'FALSE','endpoints':source['endpoints']}],
        'geometry':[{'panel':'T0','kind':'actor_space','availability':'AVAILABLE','value':0,'unit':p.UNIT,'proof_id':proof['proof_id']}],
        'availability':{'continuous_identity':False,'whole_team_observed':False,'recipient_recorded':False,'causal_evidence':False}}
    observation={'scene':'pitch','panels':[{'label':'T0','defenders':4,'attackers':1,'actor':'yes','ball':'yes','nearest':'left','distance_band':'near','left_count':2,'right_count':2,'route':'clear','spread':'wide','boundary':'open'}]}
    return packet,observation,registry,{proof['proof_id']:proof}


@pytest.mark.parametrize('text',[
    'A Carry is recorded at T0, and its outcome is Complete.',
    'Four blue defender markers can be seen in T0.',
    'The recorded T0 actor-space measurement is zero synthetic diagram units.',
    'T0 does not provide continuous defender tracking.',
    'The source supplies FALSE for the pressure field at T0.',
    'The defender closest to the actor in T0 is on its left.',
    'At T0, the recorded action was Carry. T0 contains four visible blue defenders.',
    'T0 the observed group is wide. This spacing may constrain options.'
])
def test_exposed_language_development_cases_not_fresh_calibration(text):
    args=context();assert c.inspect_prose(text,*args)['all_resolved_supported']


@pytest.mark.parametrize('text',[
    'T0 records a Pass.', 'T0 shows three blue defender marks.',
    'T0 the ball is not visible.', 'T0 recorded outcome is Goal.',
    'The source proves the space caused the goal.',
    'There is no uncertainty: the spacing caused the goal.',
    'The same defender received the pass.',
    'T0 the recorded actor-space measurement is 0 metres.',
    'T0 the recorded actor-space measurement is 2 synthetic diagram units.',
    'A genuine source is https://unprovided.invalid/record.',
    'T0 records a Carry and the recipient was the striker.'
])
def test_invalid_neighbouring_claims_never_inherit_support(text):
    args=context();assert not c.inspect_prose(text,*args)['all_resolved_supported']


def test_untrusted_source_and_numeric_catalog_rejected():
    packet,view,registry,proofs=context()
    assert not c.inspect_prose('T0 records a Carry.',packet,view,None,proofs)['all_resolved_supported']
    assert not c.inspect_prose('T0 the actor-space measurement is zero synthetic diagram units.',packet,view,registry,{})['all_resolved_supported']


def test_arbitrary_unparsed_prose_is_not_silently_true_or_false():
    result=c.inspect_prose('It is an ingenious sophisticated football pattern.',*context())
    assert result['counts']['INDETERMINATE']==1 and not result['all_resolved_supported']


def test_ast_extraction_is_independent_of_the_expected_answer():
    ast=c.extract_claims('At T0, four blue defender markers can be seen.',['T0'])
    assert ast[0]['kind']=='defenders'and ast[0]['value']==4
    packet,view,registry,proofs=context();view['panels'][0]['defenders']=3
    assert c.verify_typed({k:ast[0][k]for k in('panel','kind','value')},packet,view,registry,proofs)['verdict']=='CONTRADICTED'


def test_authentic_source_key_does_not_authenticate_a_replaced_event_uuid():
    packet,view,registry,proofs=context()
    packet['events'][0]['source_record_id']='unit';packet['events'][0]['event_uuid']='another-event'
    assert c.verify_typed(dict(panel='T0',kind='action',value='Carry'),packet,view,registry,proofs)['verdict']=='UNSUPPORTED_ASSERTION'


def test_missing_measurement_is_not_zero_despite_available_other_facts():
    packet,view,registry,proofs=context();packet['geometry']=[]
    result=c.inspect_prose('T0 the actor-space measurement is zero synthetic diagram units.',packet,view,registry,proofs)
    assert result['counts']['UNSUPPORTED_ASSERTION']==1


def test_multi_scope_facts_do_not_inherit_a_previous_sentence_scope():
    packet,view,registry,proofs=context();packet['scope']=['T0','T1']
    result=c.inspect_prose('T0 records a Carry. The recorded outcome is Complete.',packet,view,registry,proofs)
    assert not result['all_resolved_supported']
