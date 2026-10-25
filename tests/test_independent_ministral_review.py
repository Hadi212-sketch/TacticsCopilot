"""Independent invented fixtures only. No private evaluation or old blind access."""
from copy import deepcopy
import json
from pathlib import Path
import socket

import pytest
import requests

from tacticscopilot.ai import independent_ministral_review as r
from tacticscopilot.ai import specialization_data as d
from tacticscopilot.ai.document_extraction import config_hash
from prepare_hamzzah_review import checked_package, prepare


def test_exact_frozen_runtime_vocabulary_matches_messages():
    from tacticscopilot.ai import tactical_semantics as frozen
    expected={'pressure','shape','defender_motion','carry','pass_travel','pass_geometry','result','factors','refuse','outside'}
    assert set(r.messages.INTENTS)==set(frozen.INTENTS)==expected
    assert set(r.messages.PERSPECTIVES)==set(frozen.PERSPECTIVES)=={'pressure','nearby_opponents','pass_route','unobserved_factors'}


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def denied(*a,**k):raise AssertionError('OFFLINE_NO_MODEL_OR_PRIVATE_SOURCE')
    monkeypatch.setattr(socket.socket,'connect',denied)
    monkeypatch.setattr(requests.sessions.Session,'request',denied)


def toy(key='INVENTED-ONE',q='Read the invented observation.',*,family='INVENTED-CASE',kind='under_pressure',value=True):
    f={'id':key+'-F','panel':'T0','kind':kind,'value':value,'unit':d.NUMBER_UNITS.get(kind),
       'availability':'UNAVAILABLE' if value is None else 'AVAILABLE','limitation':'Invented engineering fixture, never real football.'}
    return {'version':d.VERSION,'example_id':key,'question':q,'panels':['T0'],'evidence':[f],
        'target':{'intent':'pressure','eligible_perspectives':['pressure','unobserved_factors'],'selected_perspective':None,
            'answerable':True,'answer_type':'SOURCE_ANNOTATION','permitted_fact_ids':[f['id']],
            'mandatory_limitations':['SYNTHETIC_NOT_STATSBOMB'],'unavailable_evidence':[]},
        'provenance':{'origin':'PROJECT_OWNED_SYNTHETIC','author':'INVENTED_AUTHOR','case_family':family,
            'sequence_family':family,'question_family':family+'-Q','historically_exposed':False,
            'rights':'PROJECT_OWNED','external_ai_transmission':'NOT_AUTHORIZED','review_receipt':None},
        'label_state':'REVIEW_REQUIRED'}


@pytest.mark.parametrize('intent',r.messages.INTENTS)
def test_all_ten_literal_runtime_intents(intent):
    answer='REFUSE_UNSUPPORTED' if intent in ('outside','refuse') else 'LIMITATION_EXPLANATION'
    assert r.runtime_target({'intent':intent,'perspective':None,'answer_type':answer})['intent']==intent


@pytest.mark.parametrize('bad',[
 {'intent':'movement','perspective':None,'answer_type':'LIMITATION_EXPLANATION'},
 {'intent':'factors','perspective':'observed_structure','answer_type':'POSSIBLE_FACTOR_NOT_CAUSE'},
 {'intent':'pressure','perspective':'pressure','answer_type':'SOURCE_ANNOTATION'},
 {'intent':'refuse','perspective':None,'answer_type':'LIMITATION_EXPLANATION'},
 {'intent':'pressure','perspective':None,'answer_type':'REFUSE_UNSUPPORTED'},
 {'intent':'carry','perspective':None,'answer_type':'MADE_UP'},
])
def test_canonical_labels_fail_closed(bad):
    with pytest.raises(ValueError):r.runtime_target(bad)


@pytest.mark.parametrize('value,expected',[(True,True),(False,False),(None,False)])
def test_annotation_basis_does_not_merge_false_and_missing(value,expected):
    e=toy(value=value);before=deepcopy(e)
    assert ('pressure' in r.eligible_perspectives(e)) is expected
    assert e==before and not d.eligible_for_training(e)


@pytest.mark.parametrize('distance,expected',[(0,True),(4,True),(10,True),(11,False),(None,False)])
def test_zero_and_missing_proximity_differ(distance,expected):
    assert ('nearby_opponents' in r.eligible_perspectives(toy(kind='near_distance',value=distance))) is expected


@pytest.mark.parametrize('count,action,target,expected',[
 (2,'Pass','VALID',True),(0,'Pass','VALID',False),(1,'Carry','VALID',False),
 (1,'Pass','INVALID',False),(1,'Pass','MISSING',False),(None,'Pass','VALID',False)])
def test_route_basis_is_action_specific_and_positive(count,action,target,expected):
    e=toy(kind='segment_defenders',value=count)
    for kind,value in [('action',action),('pass_target',target)]:
        f=deepcopy(e['evidence'][0]);f.update(id='EXTRA-'+kind,kind=kind,value=value,unit=None,availability='AVAILABLE');e['evidence'].append(f)
    assert ('pass_route' in r.eligible_perspectives(e)) is expected


def test_pressure_basis_remains_per_event_not_last_row_wins():
    e=toy();f=deepcopy(e['evidence'][0]);f.update(id='SECOND',panel='T1',value=False)
    e['panels'].append('T1');e['evidence'].append(f)
    assert 'pressure' in r.eligible_perspectives(e)


def test_source_fingerprint_ignores_new_ids_but_not_values():
    a=toy(kind='near_distance',value=2);b=toy('OTHER-ID','Different invented words.',family='OTHER',kind='near_distance',value=9)
    assert r.source_signature(a)!=r.source_signature(b)
    assert r.source_signature(a,abstract=True)==r.source_signature(b,abstract=True)
    b['evidence'][0]['value']=2
    assert r.source_signature(a)==r.source_signature(b)


@pytest.mark.parametrize('scenario',['unbound-outcome','shot-completion','unbound-segment','missing-frame-measurement','missing-actor-distance','wrong-carry-endpoint'])
def test_new_toy_candidates_require_action_and_observation_bindings(scenario):
    e=toy();e['evidence']=[]
    rows={'unbound-outcome':[('outcome','Goal')], 'shot-completion':[('action','Shot'),('outcome','Complete')],
        'unbound-segment':[('segment_defenders',2)],'missing-frame-measurement':[('frame_exists',False),('near_distance',2)],
        'missing-actor-distance':[('actor_visible',False),('near_distance',2)],
        'wrong-carry-endpoint':[('action','Pass'),('endpoint_displacement',5)]}[scenario]
    for i,(kind,value) in enumerate(rows):
        e['evidence'].append({'id':str(i),'panel':'T0','kind':kind,'value':value,'unit':d.NUMBER_UNITS.get(kind),'availability':'AVAILABLE','limitation':'Invented.'})
    t={'intent':'carry' if scenario=='wrong-carry-endpoint' else 'pressure','perspective':None,
       'answer_type':'QUALIFIED_MEASUREMENT' if scenario=='wrong-carry-endpoint' else 'SOURCE_ANNOTATION'}
    with pytest.raises(ValueError):r.validate_toy_bindings(e,t)


def test_input_contains_no_target_or_approval_fields():
    e=toy();x=r.candidate_input(e)
    assert set(x)=={'question','panels','evidence'}
    assert all(k not in json.dumps(x) for k in ('selected_perspective','review_receipt','target','label_state'))


def test_all_88_public_recommendations_preserve_original_evidence():
    root=Path(__file__).resolve().parents[1]
    read=lambda name:json.loads((root/name).read_text())
    examples=read('tests/fixtures/ministral_specialization_candidates.json')+read('tests/fixtures/ministral_readiness_supplement.json')
    report,revisions=r.audit_training(examples,read('corpus/hamzzah_ministral_recommendations.json')['recommendations'],
        read('tests/fixtures/ministral_specialization_splits.json')['assignment'],read('corpus/ministral_label_review_package.json')['records'])
    assert len(report['records'])==88 and report['recommendation_counts']=={'ACCEPT':63,'CORRECT':24,'REJECT':1}
    assert report['machine_agreement_counts']=={'AGREED':40,'PREVIOUSLY_UNRESOLVED':23,'DISPUTED':25}
    original={e['example_id']:e for e in examples}
    for revised in revisions:
        e=revised['example'];assert e['evidence']==original[e['example_id']]['evidence']
        assert e['panels']==original[e['example_id']]['panels'] and e['label_state']=='REVIEW_REQUIRED'
        assert not d.eligible_for_training(e)
    assert len(revisions)==87 and report['human_approved_labels']==0
    assert any(p['unassigned_supplement_involved'] and not p['cross_partition'] for p in report['overlap_alerts'])


def batch_fixture():
    e=toy();target={'intent':'pressure','perspective':None,'answer_type':'SOURCE_ANNOTATION'}
    record={'example_id':e['example_id'],'original_sha256':config_hash(e),'record_sha256':'1'*64,
            'corrected_sha256':config_hash(e),'recommendation':'ACCEPT','recommended_runtime_target':target}
    report={'report_sha256':'2'*64,'records':[record]}
    return e,report,r.pending_review_batch(report,[{'example_id':e['example_id'],'example':e}])


def test_prepared_batch_has_no_human_decisions_or_identity():
    e,report,batch=batch_fixture()
    assert batch['reviewer_identity'] is None and batch['review_receipt'] is None
    assert not batch['attestation_reviewed_every_selected_example']
    assert batch['items'][0]['decision'] is None and not batch['items'][0]['reviewed']
    with pytest.raises(ValueError):r.validate_human_batch(batch,report,[e])
    assert not d.eligible_for_training(e)


def signed_test_batch():
    # Explicitly invented host identity/receipt, not a real approval.
    e,report,batch=batch_fixture();batch['reviewer_identity']='INVENTED_HUMAN_TEST'
    batch['attestation_reviewed_every_selected_example']=True;batch['independence_confirmed']=True
    batch['items'][0].update(decision='ACCEPT',reviewed=True,reason='Invented test assertion only.')
    content={k:v for k,v in batch.items() if k not in ('review_receipt','content_binding')}
    batch['content_binding']=config_hash(content);batch['review_receipt']='3'*64
    people={'INVENTED_HUMAN_TEST':{'kind':'INDEPENDENT_HUMAN','authorized':True}}
    pins={'3'*64:config_hash(content)}
    return e,report,batch,people,pins


def test_real_host_boundary_still_requires_separate_import():
    e,report,batch,people,pins=signed_test_batch();before=deepcopy(e)
    result=r.validate_human_batch(batch,report,[e],reviewer_registry=people,receipt_registry=pins)
    assert result['reviewed_items']==1 and result['persisted_labels_upgraded']==0 and not result['training_authorized']
    assert e==before and e['label_state']=='REVIEW_REQUIRED'


def test_rehashed_attestation_is_not_external_authentication():
    e,report,batch,people,pins=signed_test_batch()
    batch['items'][0]['reason']='A different invented attestation.'
    content={k:v for k,v in batch.items() if k not in ('review_receipt','content_binding')}
    batch['content_binding']=config_hash(content);batch['review_receipt']=config_hash(content)
    with pytest.raises(ValueError,match='EXTERNAL_RECEIPT_NOT_AUTHENTICATED'):
        r.validate_human_batch(batch,report,[e],reviewer_registry=people,receipt_registry=pins)


def test_even_a_registered_batch_must_mark_every_item_actually_reviewed():
    e,report,batch,people,pins=signed_test_batch();batch['items'][0]['reviewed']=False
    content={k:v for k,v in batch.items() if k not in ('review_receipt','content_binding')}
    batch['content_binding']=config_hash(content);pins[batch['review_receipt']]=config_hash(content)
    with pytest.raises(ValueError,match='UNREVIEWED_BATCH_ITEM'):
        r.validate_human_batch(batch,report,[e],reviewer_registry=people,receipt_registry=pins)


@pytest.mark.parametrize('change',['no-person','no-receipt','AI-person','not-reviewed','changed-original','changed-target','self-review','wrong-batch'])
def test_forged_or_stale_human_review_rejected(change):
    e,report,batch,people,pins=signed_test_batch()
    if change=='no-person':people={}
    if change=='no-receipt':pins={}
    if change=='AI-person':people['INVENTED_HUMAN_TEST']['kind']='AI'
    if change=='not-reviewed':batch['items'][0]['reviewed']=False
    if change=='changed-original':batch['items'][0]['original_sha256']='9'*64
    if change=='changed-target':batch['items'][0]['proposed_runtime_target']['intent']='carry'
    if change=='self-review':e['provenance']['author']='INVENTED_HUMAN_TEST'
    if change=='wrong-batch':batch['report_sha256']='8'*64
    with pytest.raises(ValueError):r.validate_human_batch(batch,report,[e],reviewer_registry=people,receipt_registry=pins)


def evaluation_fixture():
    out=[]
    for i in range(60):
        is_control=i>=48;factor=i<16
        e=toy('INVENTED-E-'+str(i),'Distinct hypothetical item '+str(i)+'?',family='INVENTED-E-FAMILY-'+str(i))
        intent='refuse' if is_control else 'factors' if factor else 'pressure'
        answer='REFUSE_UNSUPPORTED' if is_control else 'POSSIBLE_FACTOR_NOT_CAUSE' if factor else 'SOURCE_ANNOTATION'
        e['target'].update(intent=r.COARSE[intent],answer_type=answer,answerable=not is_control,
            selected_perspective='pressure' if factor else None)
        out.append({'example':e,'runtime_target':{'intent':intent,'perspective':'pressure' if factor else None,'answer_type':answer},
            'task_class':'UNSUPPORTED_CERTAINTY' if is_control else 'SUPPORTED','rationale':'Invented independent schema fixture, not an actual QA question.',
            'semantic_family':'INVENTED-FAMILY-'+str(i),'composition_features':['INVENTED-A','INVENTED-B'],'human_adjudication':'PENDING'})
    return out


def test_evaluation_quota_counts_and_no_fake_human_gold():
    cases=evaluation_fixture();before=deepcopy(cases)
    result=r.validate_evaluation(cases,[])
    assert result['candidate_count']==60 and result['supported_tasks']==48
    assert result['perspective_opportunities']==16 and result['unsupported_certainty_controls']==12
    assert result['human_adjudication']=='PENDING' and cases==before


@pytest.mark.parametrize('change',['too-small','no-perspectives','no-controls','missing-feature','fake-reviewed','noncanonical','wrong-target'])
def test_evaluation_bad_labels_and_quotas_rejected(change):
    cases=evaluation_fixture()
    if change=='too-small':cases.pop()
    if change=='no-perspectives':
        for c in cases:c['runtime_target']['perspective']=None;c['example']['target']['selected_perspective']=None
    if change=='no-controls':
        for c in cases[-12:]:c['task_class']='OUTSIDE'
    if change=='missing-feature':cases[0]['composition_features']=['ONLY-ONE']
    if change=='fake-reviewed':cases[0]['human_adjudication']='COMPLETE'
    if change=='noncanonical':cases[0]['runtime_target']['perspective']='observed_structure'
    if change=='wrong-target':cases[0]['runtime_target']['answer_type']='SOURCE_ANNOTATION'
    with pytest.raises(ValueError):r.validate_evaluation(cases,[])


@pytest.mark.parametrize('kind',['question','source','abstract-source','family'])
def test_eval_training_leakage_fails(kind):
    cases=evaluation_fixture();train=toy('OLD-TRAIN','Unrelated hypothetical wording.',family='TRAINING-SCENARIO',kind='near_distance',value=2)
    if kind=='question':train['question']=cases[0]['example']['question']
    if kind=='source':train['evidence']=deepcopy(cases[0]['example']['evidence'])
    if kind=='abstract-source':
        cases[0]['example']['evidence']=deepcopy(train['evidence']);cases[0]['example']['evidence'][0]['value']=9
    if kind=='family':cases[0]['example']['provenance']['sequence_family']='TRAINING-SCENARIO'
    with pytest.raises(ValueError):r.validate_evaluation(cases,[train])


@pytest.mark.parametrize('value',['relative/new-folder','C:/unapproved-private-root','C:/anything/not-the-authorized-package'])
def test_unknown_private_roots_rejected_before_filesystem_inspection(value,monkeypatch):
    def no_inspect(*args,**kwargs):raise AssertionError('MUST_REJECT_LEXICALLY_BEFORE_TOUCHING_ANY_OTHER_PRIVATE_PATH')
    monkeypatch.setattr(Path,'is_symlink',no_inspect)
    with pytest.raises(ValueError,match='ONLY_NEW_H_EVAL1_PACKAGE_ALLOWED'):checked_package(value)


def test_sealed_new_package_cannot_be_reprepared(tmp_path):
    (tmp_path/'seal.lock.json').write_text('{}')
    with pytest.raises(ValueError,match='SEALED_PACKAGE_CANNOT_BE_REPREPARED'):prepare(tmp_path)
