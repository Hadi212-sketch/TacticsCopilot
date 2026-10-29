"""Host request/projection checks; no model, image access or network."""
from copy import deepcopy
import json
from tacticscopilot.integration.prototype_model import workflow_messages,model_identity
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


def test_football_draft_keeps_correct_renderer_legend_without_estimation():
    case=dict(question='Explain T0.',track='explain',packet={'workflow_operation':'draft'})
    messages=workflow_messages(case,['C:/not-read-synthetic.png'])
    assert 'Blue marks are actor-team observations' in messages[0]['content']
    assert 'orange marks are opponent observations' in messages[0]['content']
    assert 'not asked' not in messages[0]['content']  # No contradictory prose-only role switch.
    assert 'No estimated numbers from images' in messages[0]['content']
    assert messages[1]['content'][1]=={'type':'image','image':'C:/not-read-synthetic.png'}


def test_model_identity_binds_actual_artifact_fields_and_prompt():
    # Synthetic metadata; not an authenticated real model assertion.
    m=dict(foundation_revision='synthetic',adapter_parameter_sha256='a'*64,packages={'test':'1'})
    original=deepcopy(m);a=model_identity(m)
    m['adapter_parameter_sha256']='b'*64
    assert model_identity(m)['model_sha256']!=a['model_sha256']
    assert len(a['prompt_sha256'])==64 and original['adapter_parameter_sha256']=='a'*64


def test_paired_explanation_system_and_text_equal_except_image_payload():
    case=dict(question='Describe T0 evidence.',track='explain',packet={'workflow_operation':'draft','numeric_claims':[]})
    b=workflow_messages(case,[]);c=workflow_messages(case,['C:/synthetic-not-read.png'])
    assert b[0]==c[0]
    assert b[1]['content']==c[1]['content'][:1]
    assert c[1]['content'][1]['type']=='image'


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
