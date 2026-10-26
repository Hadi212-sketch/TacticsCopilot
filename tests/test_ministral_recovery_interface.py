"""No model/network/private datasets. Frozen metadata and fake transport only."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import socket
import pytest

from tacticscopilot.ai import ministral_recovery_interface as interface,experimental_predictions as score
from infer_ministral_recovery import load_request
import run_ministral_recovery as run

ROOT=Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*a,**k):raise AssertionError('NO_NETWORK_OR_MODEL_IN_UNIT_TESTS')
    monkeypatch.setattr(socket.socket,'connect',deny);monkeypatch.setattr(run.Runtime,'load',deny)


def request():
    return {'id':'OWN','question':'Discuss possible actor-centered proximity.','panels':['T0'],
        'evidence':[],'candidates':['nearby_opponents','unobserved_factors']}


def test_model_choices_are_genuine_and_never_grant_source_authority():
    q=request();seen=[]
    def fake(c,stage):
        seen.append(stage)
        return {stage:{'intent':'factors','answer_type':'POSSIBLE_FACTOR_NOT_CAUSE','perspective':'nearby_opponents'}[stage]}
    r=interface.decide(q,fake)
    assert seen==['intent','answer_type','perspective']and not r['semantic_or_numeric_facts_verified']
    assert not r['production_authorized']and not r['gold_accessed']


def test_wrong_model_route_is_returned_without_gold_repair():
    seen=[]
    def fake(c,s):seen.append(s);return {s:'pressure'if s=='intent'else'SOURCE_ANNOTATION'}
    r=interface.decide(request(),fake)
    assert r['predictions']['intent']=={'intent':'pressure'}and seen==['intent','answer_type']


def test_invented_output_fields_cannot_escape_transport():
    r=interface.decide(request(),lambda c,s:{s:'pressure','verified_fact':99})
    assert r['predictions']=={'intent':None,'answer_type':None}


@pytest.mark.parametrize('field',['gold','expected','target','review_receipt'])
def test_gold_fields_never_enter_the_inference_interface(field):
    q=request();q[field]={}
    with pytest.raises(ValueError):interface.validate_request(q)


def test_duplicate_json_and_nonfinite_input_are_rejected(tmp_path):
    path=tmp_path/'owned.json';path.write_text('{"id":"a","id":"b"}')
    with pytest.raises(ValueError):load_request(path)
    path.write_text('{"value":NaN}')
    with pytest.raises(ValueError):load_request(path)


def test_unknown_scope_and_source_arrays_are_rejected():
    q=request();q['panels']=['T1','T0']
    with pytest.raises(ValueError):interface.validate_request(q)
    q=request();q['evidence']=[{'id':'F','kind':'rows','panel':'T0','value':[[1,2]],'unit':None,
                             'availability':'AVAILABLE','limitation':'Owned test.'}]
    with pytest.raises(ValueError):interface.validate_request(q)


@pytest.mark.parametrize('name,key',[
    ('ministral_intelligence_recovery_audit.json','audit_id'),
    ('ministral_intelligence_recovery_release.json','release_id')])
def test_source_safe_reports_have_valid_self_fingerprints(name,key):
    value=json.loads((ROOT/'corpus'/name).read_text())
    assert value[key]==score.fingerprint({k:v for k,v in value.items()if k!=key})


def test_blocked_training_is_not_reported_as_a_new_trained_adapter():
    audit=json.loads((ROOT/'corpus/ministral_intelligence_recovery_audit.json').read_text())
    release=json.loads((ROOT/'corpus/ministral_intelligence_recovery_release.json').read_text())
    assert audit['new_text_optimizer_updates']==0 and audit['reviews']['approved_training_examples']==1
    assert audit['new_text_training']=='BLOCKED'and release['new_adapter']is None
    assert release['human_reviews']=='PENDING'and not release['production_authorized']
    assert audit['inference_attempts']==615<=audit['inference_limit']==850
    assert audit['visual']['final_metrics']['exact_cases']==0


def test_release_code_bindings_match_without_loading_model():
    release=json.loads((ROOT/'corpus/ministral_intelligence_recovery_release.json').read_text())
    assert hashlib.sha256((ROOT/'tests/infer_ministral_recovery.py').read_bytes()).hexdigest()==release['interface_sha256']
    assert hashlib.sha256((ROOT/'src/tacticscopilot/ai/ministral_recovery_interface.py').read_bytes()).hexdigest()==release['transport_sha256']
    for name,digest in release['executed_core'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest
