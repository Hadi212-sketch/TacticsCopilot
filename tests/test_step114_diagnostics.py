"""Minimal invented controls; no model, download or protected packet access."""
from copy import deepcopy
import ast
import hashlib
from pathlib import Path

import pytest

from run_step114_diagnostics import validate_requests, authenticate_files


def requests():
    return [{'id':f'S114L-UNIT-{i:02}','group':'text','track':'text',
             'question':'Read the invented source annotation.',
             'packet':{'scope':['T0'],'events':[{'panel':'T0','pressure_annotation':'FALSE'}]},
             'scene_id':None} for i in range(24)]


def test_complete_unique_input_packet_is_immutable_and_gold_free():
    rows=requests();before=deepcopy(rows)
    assert validate_requests(rows)==before and rows==before


@pytest.mark.parametrize('change',['count','duplicate','old-id','gold','expected','target','answer-key','unknown-field','empty-question','training-track'])
def test_unplanned_or_privileged_inputs_fail_closed(change):
    rows=requests()
    if change=='count':rows.pop()
    if change=='duplicate':rows[0]['id']=rows[1]['id']
    if change=='old-id':rows[0]['id']='HISTORICAL-CASE'
    if change in ('gold','expected','target','answer-key'):
        key='answer_key' if change=='answer-key' else change
        rows[0]['packet'][key]={'forbidden':True}
    if change=='unknown-field':rows[0]['private_label']='FORBIDDEN'
    if change=='empty-question':rows[0]['question']=' '
    if change=='training-track':rows[0]['track']='training'
    with pytest.raises(ValueError):validate_requests(rows)


def test_expected_host_hash_and_size_both_bind_source_bytes(tmp_path):
    p=tmp_path/'fixture.bin';p.write_bytes(b'abc')
    pin={'fixture.bin':{'bytes':3,'sha256':'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'}}
    authenticate_files(tmp_path,pin)
    p.write_bytes(b'abd')
    with pytest.raises(ValueError,match='PINNED_ASSET_MISMATCH'):authenticate_files(tmp_path,pin)
    p.write_bytes(b'abcd')
    with pytest.raises(ValueError,match='PINNED_ASSET_MISMATCH'):authenticate_files(tmp_path,pin)


def test_asset_names_cannot_escape_the_explicit_model_directory(tmp_path):
    with pytest.raises(ValueError,match='NONLOCAL_ASSET_NAME'):
        authenticate_files(tmp_path,{'../elsewhere':{'bytes':0,'sha256':'0'*64}})


def test_runner_has_no_training_calls_and_does_not_read_scoring_references():
    source=Path(__file__).with_name('run_step114_diagnostics.py').read_text()
    tree=ast.parse(source)
    calls=[n.func for n in ast.walk(tree) if isinstance(n,ast.Call)]
    assert not any(isinstance(f,ast.Attribute) and f.attr in ('backward','step','train') for f in calls)
    assert not any(isinstance(f,ast.Attribute) and f.attr in ('AdamW','SGD') for f in calls)
    assert 'scoring/gold.json' not in source and 'prepare_diagnostics.py' not in source
    assert 'torch.inference_mode()' in source and 'is_trainable=False' in source
