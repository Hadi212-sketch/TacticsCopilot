import hashlib
import pytest
from tacticscopilot.ai.balanced_recovery_interface import request


def args():
    return dict(track='text',question='Read the available event.',selected_panels=['T1'],
                permitted_packet={'scope':['T1'],'events':[{'panel':'T1','action':'Carry'}]},image_references=[])


def test_gold_free_request_matches_model_builder():
    from tacticscopilot.ai.balanced_recovery import messages
    a=args();out=request(**a)
    assert out['messages']==messages({'track':'text','question':a['question'],'packet':a['permitted_packet']},[])
    assert out['gold_received']is False and out['production_authorized']is False


def test_request_rejects_privileged_targets():
    a=args();a['permitted_packet']['gold']={'task':'movement'}
    with pytest.raises(ValueError,match='PRIVILEGED_LABEL'):request(**a)


def test_request_never_expands_selected_scope():
    a=args();a['permitted_packet']['scope']=['T0','T1','T2']
    with pytest.raises(ValueError,match='SCOPE_BINDING'):request(**a)


def test_request_rejects_other_event():
    a=args();a['permitted_packet']['events'][0]['panel']='T2'
    with pytest.raises(ValueError,match='EVENT_BINDING'):request(**a)


def test_request_hashes_exact_image_bytes(tmp_path):
    a=args();p=tmp_path/'opaque.png';p.write_bytes(b'project-owned byte control')
    a['image_references']=[{'path':p,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}]
    assert request(**a)['image_sha256']==[a['image_references'][0]['sha256']]
    p.write_bytes(b'changed')
    with pytest.raises(ValueError,match='IMAGE_BINDING'):request(**a)


def test_unsorted_scope_is_rejected():
    a=args();a['selected_panels']=['T2','T0']
    with pytest.raises(ValueError,match='SCOPE'):request(**a)
