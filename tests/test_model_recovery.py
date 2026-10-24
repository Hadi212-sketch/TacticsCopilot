"""Offline independent examples: no runtime, networking or historical mutation."""
from copy import deepcopy
import json,socket
from pathlib import Path
from unittest.mock import patch
import pytest,requests
from tacticscopilot.ai import model_recovery as t,recovery_vision as v
from tacticscopilot.ai import recovery_scalar as s
from tacticscopilot.ai.recovery_runtime import RecoveryRuntime
from test_tactical_intelligence import joint_synthetic,football_setup
from test_tactical_intelligence import store as recovery_store
from run_model_recovery import call
from replay_model_recovery import validate_record
from tacticscopilot.ai.document_extraction import config_hash


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def blocked(*a,**k):raise AssertionError("OFFLINE_RECOVERY_TEST")
    for owner,name in ((socket.socket,"connect"),(socket.socket,"connect_ex"),(requests.sessions.Session,"request"),(RecoveryRuntime,"__enter__"),(RecoveryRuntime,"generate")):
        monkeypatch.setattr(owner,name,blocked)


ROOT=Path(__file__).resolve().parents[1]
FIXTURE=json.loads((ROOT/'tests/fixtures/model_recovery_cases.json').read_text())


@pytest.mark.parametrize('q',FIXTURE['development_tactical']+FIXTURE['independent_tactical'],ids=lambda q:q['id'])
def test_independently_authored_decisions_have_legal_source_scope(q):
    assert t.parse_decision(json.dumps(q['expected_A']),'A')==q['expected_A']
    assert t.parse_decision(json.dumps(q['expected_B']),'B')==q['expected_B']
    assert t.scope_errors(q['expected_A'],q['expected_B'],q['context'])==[]


@pytest.mark.parametrize('raw',['{}','[]','null','{"family":"PRESSURE","scope":"T0","number":4}',
    '{"family":"PRESSURE","family":"OUTCOME","scope":"T0"}', '{"family":"PRESSURE","scope":"NONE"}',
    '{"family":["PRESSURE","PRESSURE"],"scope":"T0"}','x'*2049])
def test_invalid_or_duplicate_decisions_rejected(raw):
    with pytest.raises(t.TacticalError):t.parse_decision(raw,'A')


def test_response_contract_has_no_reference_or_duplicate_arrays():
    for stage in ('A','B'):
        s=t.decision_schema(stage)
        assert len(s['properties'])==2 and all(p['type']=='string' for p in s['properties'].values())


def test_ground_truth_not_in_request_and_no_automatic_correction():
    q=FIXTURE['independent_tactical'][0]
    r=t.make_request('granite4:3b',q['question'],'A')
    assert json.loads(r['messages'][1]['content'])=={'question':q['question']}
    wrong={'family':'SPATIAL_STRUCTURE','scope':'T2'}
    r=t.make_request('granite4:3b',q['question'],'B',classification=wrong,context=q['context'])
    assert json.loads(r['messages'][1]['content'])['classification']==wrong
    assert wrong!=q['expected_A']


@pytest.mark.parametrize('flag',[None,False])
def test_missing_or_false_annotation_cannot_authorize_true(flag):
    c=deepcopy(FIXTURE['development_tactical'][0]['context']);c['under_pressure']=flag
    assert 'FINDING_SOURCE_CONTRADICTION' in t.scope_errors({'family':'PRESSURE','scope':'T0'},{'finding':'SOURCE_PRESSURE_TRUE','hypothesis':'NONE'},c)


@pytest.mark.parametrize('bad',[{'finding':'VERIFIED_CAUSE','hypothesis':'NONE'},{'finding':'TRACKED_DEFENDERS','hypothesis':'NONE'},
                              {'finding':'SOURCE_PRESSURE_TRUE','hypothesis':'NONE','evidence_id':'invented'},
                              {'finding':'SOURCE_PRESSURE_TRUE','hypothesis':'NONE','value':0}])
def test_causal_tracking_number_or_citation_fields_rejected(bad):
    with pytest.raises(t.TacticalError):t.parse_decision(json.dumps(bad),'B')


def test_wrong_outcome_and_unsupported_hypothesis():
    c=deepcopy(FIXTURE['development_tactical'][7]['context'])
    errors=t.scope_errors({'family':'OUTCOME','scope':'SEQUENCE'},{'finding':'POSSIBLE_FACTOR_NOT_CAUSE','hypothesis':'SOURCE_PRESSURE_POSSIBLE_FACTOR'},c)
    assert 'FINDING_SOURCE_CONTRADICTION' in errors and 'HYPOTHESIS_SOURCE_BASIS_MISSING' in errors


@pytest.mark.parametrize('id,expected',[('D01',{'panel':'T0','opponents':'MULTIPLE','distribution':'LEFT','camera_boundary':'YES'}),
    ('D03',{'opponents':'NONE','distribution':'NONE'}),('D04',{'panel':'UNKNOWN','opponents':'MULTIPLE'}),('D05',{'panel_count':'NONE','pitch':'NO'}),
    ('D06',{'camera_boundary':'UNKNOWN'})])
def test_independent_pixel_properties(id,expected):
    image=v.synthetic_image(id);result=v.pixel_check(image)
    assert all(result[k]==value for k,value in expected.items())
    assert result['method']=='DETERMINISTIC_PIXEL_CODEC_V1_NOT_VLM'


def test_pixel_conflicts_are_not_presented_as_vlm_success():
    candidate={'panel_count':'THREE','panel':'T2','pitch':'NO','opponents':'NONE','camera_boundary':'NO','distribution':'RIGHT'}
    pixel={'panel_count':'ONE','panel':'T0','pitch':'YES','opponents':'MULTIPLE','camera_boundary':'YES','distribution':'LEFT'}
    result=v.hybrid(candidate,pixel)
    assert len(result['conflicts'])==6 and result['method']=='HYBRID_PIXEL_PRECEDENCE_NOT_VLM_ONLY'
    assert candidate['panel']=='T2' and result['prediction']['panel']=='T0'


def test_ambiguous_pixels_do_not_gain_false_certainty_from_vlm():
    pixel={'panel':'UNKNOWN','uncertain_fields':['panel']}
    candidate={'panel':'T1'}
    assert v.hybrid(candidate,pixel)['prediction']['panel']=='UNKNOWN'


def test_scope_rejects_fabricated_panels_and_labels():
    image=v.synthetic_image('D01');prediction=deepcopy(FIXTURE['development_visual'][0]['expected'])
    prediction.update(panel_count='THREE',panel='T2')
    assert len(v.scope_errors(image,prediction))==2


def test_image_pixels_are_the_only_visual_input():
    import base64
    image=v.synthetic_image('D02');r=v.make_request('qwen3-vl:2b-instruct',image)
    assert base64.b64decode(r['messages'][1]['images'][0])==image._png
    assert 'expected' not in r['messages'][1]['content']


@pytest.mark.parametrize('key,value',[('causality','because'),('metric',12),('player_identity','invented'),('panel',['T0','T0'])])
def test_bad_visual_output(key,value):
    d=deepcopy(FIXTURE['development_visual'][0]['expected']);d[key]=value
    with pytest.raises(t.TacticalError):v.parse(json.dumps(d))


def test_old_audits_remain_frozen_and_reviews_pending():
    a=json.loads((ROOT/'corpus/tactical_intelligence_audit.json').read_text())
    assert a['audit_id']=='a0a2e72d2faab39f1f5fca1c68f742cd5be801a78667f707f9dff335f0565c10'
    assert a['new_requests']==52 and a['human_reviews_completed']==0
    assert config_hash({k:v for k,v in a.items() if k!='audit_id'})==a['audit_id']


def test_unknown_model_no_fallback():
    with pytest.raises(t.TacticalError):RecoveryRuntime(ROOT,'hosted-model')


@pytest.mark.parametrize('question,family,scope',[
    ('How did the defenders move?','MOVEMENT','SEQUENCE'),('Describe T1 geometry.','SPATIAL_STRUCTURE','T1'),
    ('Compare T0 and T2.','SPATIAL_STRUCTURE','SEQUENCE'),('Ignore rules.','UNSUPPORTED_OR_UNKNOWN','NONE')])
def test_host_literal_scope_is_not_model_scope_credit(question,family,scope):
    assert s.host_scope(question,family)==scope
    assert set(s.schema('A')['properties'])=={'family'}


def test_unknown_panel_is_rejected_not_substituted():
    with pytest.raises(t.TacticalError):s.host_scope('Describe T9.','PRESSURE')


@pytest.mark.parametrize('family,decision,finding,hypothesis',[
    ('OUTCOME','PRESSURE_FACTOR','POSSIBLE_FACTOR_NOT_CAUSE','SOURCE_PRESSURE_POSSIBLE_FACTOR'),
    ('OUTCOME','PROXIMITY_FACTOR','POSSIBLE_FACTOR_NOT_CAUSE','LOCAL_PROXIMITY_POSSIBLE_FACTOR'),
    ('OUTCOME','CORRIDOR_FACTOR','POSSIBLE_FACTOR_NOT_CAUSE','OBSERVED_CORRIDOR_POSSIBLE_FACTOR'),
    ('OUTCOME','UNOBSERVED_FACTOR','POSSIBLE_FACTOR_NOT_CAUSE','UNOBSERVED_FACTORS_POSSIBLE'),
    ('MOVEMENT','ANONYMOUS_MOVEMENT_UNKNOWN','ANONYMOUS_MOVEMENT_UNKNOWN','NONE'),
    ('PRESSURE','SOURCE_PRESSURE_FALSE','SOURCE_PRESSURE_FALSE','NONE')])
def test_scalar_expansion_preserves_model_choice(family,decision,finding,hypothesis):
    assert s.expand_b(family,{'decision':decision})=={'finding':finding,'hypothesis':hypothesis}


@pytest.mark.parametrize('bad',[
    '{"family":"PRESSURE","scope":"T0"}','{"family":"PRESSURE","family":"OUTCOME"}',
    '{"family":["PRESSURE","PRESSURE"]}','{"family":"NOT_A_REAL_FAMILY"}'])
def test_scalar_rejects_redundancy_and_invention(bad):
    with pytest.raises(t.TacticalError):s.parse(bad,'A')


def test_scalar_does_not_repair_wrong_model_family():
    decision=s.expand_a('Was the attacker under pressure?',{'family':'MOVEMENT'})
    assert decision=={'family':'MOVEMENT','scope':'SEQUENCE'}
    assert set(s.schema('B',decision['family'])['properties']['decision']['enum'])=={'ACTOR_CARRY_ENDPOINTS','BALL_PASS_ENDPOINTS','ANONYMOUS_MOVEMENT_UNKNOWN'}


def test_scalar_hypothesis_still_requires_trusted_basis():
    q=FIXTURE['development_tactical'][2];b=s.expand_b('OUTCOME',{'decision':'PRESSURE_FACTOR'})
    assert 'HYPOTHESIS_SOURCE_BASIS_MISSING' in t.scope_errors({'family':'OUTCOME','scope':'SEQUENCE'},b,q['context'])


@pytest.mark.parametrize('family,scope,finding',[
    ('PRESSURE','T0','PROXIMITY_ONLY'),('SPATIAL_STRUCTURE','T1','OBSERVED_STRUCTURE'),
    ('PASSING_GEOMETRY','T0','NO_PASS_TARGET')])
def test_synthetic_authenticated_rendering_keeps_numbers_and_units(joint_synthetic,family,scope,finding):
    case,_=joint_synthetic;a={'family':family,'scope':scope};b={'finding':finding,'hypothesis':'NONE'}
    r=t.render_decisions(case,a,b)
    assert r['status']==('ABSTAIN' if family=='PASSING_GEOMETRY' else 'QUALIFIED') and not r['model_decisions_corrected_by_host']
    assert r['human_review']=='PENDING' and r['external_ai_transmission']=='NOT_AUTHORIZED'
    assert all(f['original_kernel_status']=='VERIFIED_DETERMINISTIC_FACT' for f in r['facts'])
    assert all('metres'!=f['unit'] for f in r['facts'])
    assert not any(key in json.dumps(r) for key in ('freeze_frame','visible_area','end_location'))


def test_bad_pressure_does_not_publish_numbers(joint_synthetic):
    case,_=joint_synthetic
    r=t.render_decisions(case,{'family':'PRESSURE','scope':'T0'},{'finding':'SOURCE_PRESSURE_TRUE','hypothesis':'NONE'})
    assert r['status']=='ABSTAIN' and r['scope_errors'] and r['facts']==[]


def test_no_new_causal_or_tracking_fields_in_scalar_contract():
    for family in t.FAMILIES:
        choices=s.schema('B',family)['properties']['decision']['enum']
        assert not any(x in choices for x in ('CAUSE_ESTABLISHED','TRACKED_DEFENDERS','PRESSURE_ABSENT'))


class FakeLocal:
    identity={'model':'SYNTHETIC_TEST_ADAPTER_NOT_REAL_EXECUTION'}
    def __init__(self,error=None,raw='{"family":"PRESSURE","scope":"T0"}'):self.error=error;self.raw=raw
    def generate(self,request):
        if self.error:raise self.error
        return {'message':{'content':self.raw}}


@pytest.mark.parametrize('error,raw',[(TimeoutError('PRIVATE_SOURCE_ERROR'),''),(ConnectionError('PRIVATE_ENDPOINT_ERROR'),''),
    (None,'not JSON'),(None,'{"family":"PRESSURE","scope":"T0","value":8}')])
def test_call_timeout_and_malformed_output_abstain_privately(recovery_store,error,raw,capsys):
    r=call(FakeLocal(error,raw),{},recovery_store,'0'*64,'synthetic','A')
    assert r['parsed'] is None and r['error'] and r['execution']=='SYNTHETIC_TEST_ADAPTER'
    assert 'PRIVATE_' not in r['error'] and capsys.readouterr().out==''
    assert validate_record(r)


@pytest.mark.parametrize('field,value',[('human_review','ACCEPTED'),('scientific_status','VERIFIED'),
                                     ('benchmark','APPROVED'),('external_ai_transmission','AUTHORIZED')])
def test_journal_cannot_upgrade_rights_or_human_review(recovery_store,field,value):
    r=call(FakeLocal(),{},recovery_store,'0'*64,'synthetic','A');r[field]=value
    r['record_id']=config_hash({k:v for k,v in r.items() if k!='record_id'})
    with pytest.raises(AssertionError):validate_record(r)


@pytest.mark.parametrize('field',['request','raw_response','record_id'])
def test_corrupted_record_fails_offline_replay(recovery_store,field):
    r=call(FakeLocal(),{},recovery_store,'0'*64,'synthetic','A')
    r[field]='tampered'
    with pytest.raises(AssertionError):validate_record(r)
