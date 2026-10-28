from copy import deepcopy
import json
import socket
from types import SimpleNamespace
from contextlib import nullcontext
import pytest
from tacticscopilot.integration import local_research_adapter as w
from tacticscopilot.ai.readiness_experiment import fingerprint


@pytest.mark.parametrize('key',['gold','expected','answer_key','raw_event','freeze_frame','excluded_players'])
def test_private_gold_and_raw_records_are_not_model_requests(key):
    with pytest.raises(ValueError,match='PRIVILEGED_OR_RAW'):
        w.validate_input('own-control','A question','text',{'nested':[{key:[]}]})


@pytest.mark.parametrize('rid',['../escape','folder/name','','x'*81])
def test_request_ids_cannot_escape_private_receipt_directory(rid):
    with pytest.raises(ValueError):w.validate_input(rid,'A question','text',None)


def test_nonfinite_and_oversized_packets_rejected():
    with pytest.raises(ValueError):w.validate_input('one','A question','text',{'x':float('nan')})
    with pytest.raises(ValueError):w.validate_input('one','A question','text',{'x':'a'*24001})


def test_safe_envelope_omits_source_material_and_preserves_untrusted_status():
    record=dict(raw='Synthetic local draft.',parsed={'task':'pressure'},output_token_sha256='a'*64,
        source={'raw_frame':'PRIVATE'},image=b'PRIVATE',private_path='PRIVATE')
    before=deepcopy(record);out=w.envelope(record,'b'*64)
    assert record==before and 'PRIVATE' not in json.dumps(out)
    assert out['status']=='UNTRUSTED_DRAFT_REVIEW_REQUIRED'
    assert out['human_review']=='PENDING' and out['benchmark_eligibility']=='NOT_ASSESSED'
    assert out['source_authentication']=='NOT_ASSESSED_BY_MODEL' and not out['production_authorized']
    out['structured_draft']['task']='different';assert record==before


def test_unqualified_manifest_stops_before_loading_model_or_network(tmp_path,monkeypatch):
    manifest={'status':'NOT_QUALIFIED_FOR_INTERFACE_HANDOFF'};manifest['handoff_id']=fingerprint(manifest)
    path=tmp_path/'manifest.json';path.write_text(json.dumps(manifest));monkeypatch.setattr(w,'MANIFEST',path)
    def deny(*args,**kwargs):pytest.fail('Network attempted')
    monkeypatch.setattr(socket.socket,'connect',deny)
    with pytest.raises(ValueError,match='ARTIFACT_NOT_QUALIFIED'):
        w.LocalResearchAdapter('not-loaded','not-loaded',tmp_path/'unused')
    assert not(tmp_path/'unused').exists()


def test_known_file_hash_uses_actual_bytes(tmp_path):
    p=tmp_path/'a';p.write_bytes(b'abc')
    assert w.file_digest(p)=='ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'


def test_request_delegates_without_mutating_or_returning_source_packet(tmp_path):
    seen=[]
    def generate(case,phase):
        seen.append((case,phase));return dict(raw='Draft',parsed=None,output_token_sha256='c'*64)
    worker=object.__new__(w.LocalResearchAdapter);worker.area=tmp_path
    worker.manifest=dict(status='NOT_QUALIFIED_FOR_INTERFACE_HANDOFF',adapter_parameter_sha256='b'*64)
    worker.runtime=SimpleNamespace(generate=generate)
    worker._active=nullcontext
    packet={'scope':['T0'],'events':[{'panel':'T0','pressure_annotation':'FALSE'}]};before=deepcopy(packet)
    result=worker.generate('safe-request','Read the source flag','text',packet=packet)
    assert packet==before and seen[0][0]['packet']==before
    assert seen[0][1]=='local-draft'
    assert result['artifact_status']=='DIAGNOSTIC_ONLY_NOT_QUALIFIED'
    assert 'packet' not in result and 'FALSE' not in json.dumps(result)
