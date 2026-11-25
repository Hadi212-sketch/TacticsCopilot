"""Host request/projection checks; synthetic image fixtures only, no model/network."""
from copy import deepcopy
import json
import pytest
from PIL import Image
from tacticscopilot.integration.prototype_model import (
    MODE_C_MAX_NEW_TOKENS, STORYBOARD_EDGE, WORKER_TOKEN_LIMIT, generation_cap, workflow_messages, model_identity,
)
from tacticscopilot.ai.readiness_experiment import fingerprint
from tacticscopilot.integration.prototype_model import action_choices,choice_callback
from tacticscopilot.integration.local_research_adapter import validate_input


def test_real_action_catalog_and_observations_are_not_silently_stripped():
    packet=dict(workflow_operation='plan',catalog=[dict(action='find_match',arguments={'match_id':10,'limit':1})],
                observations=[{'action':'find_match','observation':{'status':'SYNTHETIC'}}])
    case=dict(question='Test the selected evidence.',track='explain',packet=packet)
    old=deepcopy(case);messages=workflow_messages(case,[])
    projected=json.loads(messages[1]['content'][0]['text'])['permitted_evidence']
    assert projected==packet and projected['catalog'][0]['arguments']['match_id']==10
    assert case==old and 'Return JSON only' in messages[0]['content']
    validate_input('test-1',case['question'],'explain',packet)


def test_football_draft_attaches_bounded_local_path_and_correct_legend(tmp_path):
    case=dict(question='Explain T0.',track='explain',packet={'workflow_operation':'draft'})
    path=tmp_path/'synthetic-storyboard.png'
    Image.new('RGB',(2160,1200),(20,30,40)).save(path)
    messages=workflow_messages(case,[path])
    assert 'Blue marks are actor-team observations' in messages[0]['content']
    assert 'orange marks are opponent observations' in messages[0]['content']
    assert 'not asked' not in messages[0]['content']  # No contradictory prose-only role switch.
    assert 'No estimated numbers from images' in messages[0]['content']
    assert 'use exact available metric values and units from numeric_claims' in messages[0]['content']
    assert 'separate snapshot measurements, never as one player moving' in messages[0]['content']
    assert messages[1]['content'][0]=={'type':'image','path':str(path.resolve())}
    assert len(fingerprint(messages))==64


def test_worker_bounded_copy_is_local_resized_and_source_immutable(tmp_path):
    from hashlib import sha256
    from PIL import Image
    from tacticscopilot.integration.prototype_model import _bounded_storyboard_file
    source=tmp_path/'source.png';Image.new('RGB',(2160,1200),(12,34,56)).save(source)
    before=sha256(source.read_bytes()).hexdigest();private=tmp_path/'private'
    bounded=_bounded_storyboard_file(source,private,'request-1')
    with Image.open(bounded) as image:
        assert image.format=='PNG' and image.mode=='RGB' and image.size==(STORYBOARD_EDGE,533)
    assert bounded.parent==private/'bounded-inputs'
    assert sha256(source.read_bytes()).hexdigest()==before


def test_worker_bounded_copy_rejects_missing_and_oversized_inputs(tmp_path):
    from PIL import Image
    from tacticscopilot.integration.prototype_model import _bounded_storyboard_file
    with pytest.raises(FileNotFoundError):_bounded_storyboard_file(tmp_path/'missing.png',tmp_path,'x')
    source=tmp_path/'large.png';Image.new('RGB',(2400,1900)).save(source)
    with pytest.raises(ValueError,match='BOUNDED_LOCAL_STORYBOARD_PNG_REQUIRED'):
        _bounded_storyboard_file(source,tmp_path/'private','x')


def test_model_identity_binds_actual_artifact_fields_and_prompt():
    # Synthetic metadata; not an authenticated real model assertion.
    m=dict(foundation_revision='synthetic',adapter_parameter_sha256='a'*64,packages={'test':'1'})
    original=deepcopy(m);a=model_identity(m)
    m['adapter_parameter_sha256']='b'*64
    assert model_identity(m)['model_sha256']!=a['model_sha256']
    assert len(a['prompt_sha256'])==64 and original['adapter_parameter_sha256']=='a'*64


def test_paired_explanation_system_and_text_equal_except_image_payload(tmp_path):
    case=dict(question='Describe T0 evidence.',track='explain',packet={'workflow_operation':'draft','numeric_claims':[]})
    path=tmp_path/'synthetic-storyboard.png';Image.new('RGB',(2160,1200)).save(path)
    b=workflow_messages(case,[]);c=workflow_messages(case,[path])
    assert b[0]==c[0]
    assert b[1]['content'][0]==c[1]['content'][1]
    assert c[1]['content'][0]['type']=='image'
    assert c[1]['content'][0]['path']==str(path.resolve())


@pytest.mark.parametrize('operation', ['plan','route'])
def test_non_draft_workflow_rejects_image_inputs(operation):
    case=dict(question='Use evidence.',track='explain',packet={'workflow_operation':operation})
    with pytest.raises(ValueError,match='IMAGES_NOT_ALLOWED'):
        workflow_messages(case,['unused-synthetic.png'])


class CharacterTokenizer:
    eos_token_id=0
    def encode(self,text,add_special_tokens=False):return [ord(c) for c in text]


def test_native_choice_trie_keeps_all_host_options_and_eos():
    allowed=choice_callback(CharacterTokenizer(),['ax','by'],2,3)
    assert allowed(0,[777,888])==[97,98]
    assert allowed(0,[777,888,97])==[120]
    assert allowed(0,[777,888,98])==[121]
    assert allowed(0,[777,888,97,120])==[0]


def test_complete_action_budget_and_unknown_prefix_fail():
    import pytest
    with pytest.raises(ValueError,match='TOKEN_BUDGET'):choice_callback(CharacterTokenizer(),['long'],0,3)
    with pytest.raises(ValueError,match='TOKEN_PREFIX'):choice_callback(CharacterTokenizer(),['ax'],0,3)(0,[99])


def test_choices_are_catalog_bound_not_gold_selected():
    packet={'catalog':[{'action':'find_match','arguments':{'match_id':10}}, {'action':'abstain','arguments':{}}]}
    choices=[json.loads(s) for s in action_choices(packet)]
    assert [x['action'] for x in choices]==['find_match','abstain']
    assert all(x['summary'].startswith('Request ') for x in choices)


def test_mode_c_prompt_carries_bounded_evidence_and_requires_the_declared_image(tmp_path):
    path = tmp_path / 'synthetic.png'
    Image.new('RGB', (60, 40)).save(path)
    synthesis = dict(visual=True, choices=['proximity'], panels=[], research={'passages': []})
    packet = dict(workflow_operation='draft', synthesis=synthesis, supplemental_geometry=['omitted'])
    case = dict(question='Describe the visible space.', packet=packet)
    messages = workflow_messages(case, [path])
    image, text = messages[1]['content']
    assert image == {'type': 'image', 'path': str(path.resolve())}
    assert json.loads(text['text'])['permitted_evidence'] == synthesis
    assert 'only {"reading"' in messages[0]['content']
    assert generation_cap('draft', packet) == MODE_C_MAX_NEW_TOKENS < generation_cap('draft', {})
    assert WORKER_TOKEN_LIMIT < 6144
    with pytest.raises(ValueError, match='MODE_C_VISUAL_SCOPE_MISMATCH'):
        workflow_messages(case, [])
