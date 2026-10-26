"""Offline decoder/data boundaries. Fake predictions are not model results."""
from copy import deepcopy
import json
from pathlib import Path
import socket
import pytest

from tacticscopilot.ai import ministral_recovery as m
import run_ministral_recovery as run
from validate_ministral_recovery_data import validate_case


@pytest.fixture(autouse=True)
def no_network_or_model(monkeypatch):
    def no(*a,**k):raise AssertionError('UNIT_TEST_MUST_NOT_RUN_MODEL_OR_NETWORK')
    monkeypatch.setattr(socket.socket,'connect',no);monkeypatch.setattr(run.Runtime,'load',no)


@pytest.mark.parametrize('raw',['{"intent":"carry"}','  {"intent":"carry"}\n','```json\n{"intent":"carry"}\n```','```\r\n{"intent":"carry"}\r\n```'])
def test_format_only_normalization_preserves_exact_label(raw):
    assert m.parse(raw,'intent')=={'intent':'carry'}


@pytest.mark.parametrize('raw',['Text {"intent":"carry"}','```json\n{"intent":"carry"}',
    '{"intent":{"label":"carry"}}','{"intent":"CARRY"}','{"intent":"carry","value":3}',
    '{"intent":"carry","intent":"pressure"}','```json\n{"intent":"carry"}\n```\nA conclusion'])
def test_normalization_never_repairs_semantics_or_incomplete_json(raw):
    with pytest.raises(ValueError):m.parse(raw,'intent')


def test_grammar_contains_all_candidates_without_gold_input():
    trie=m.ClosedLabelTrie([[11,22,33],[11,44,33]],eos=99)
    assert trie.next([])==[11] and trie.next([11])==[22,44]
    assert trie.next([11,22])==[33]and trie.next([11,22,33])==[99]
    with pytest.raises(ValueError):trie.next([999])


def own():
    facts=[{'id':'OWN-1','panel':'T0','kind':'action','value':'Pass','unit':None,'availability':'AVAILABLE','limitation':'Own synthetic.'},
           {'id':'OWN-2','panel':'T0','kind':'pass_target','value':'VALID','unit':None,'availability':'AVAILABLE','limitation':'Own synthetic.'},
           {'id':'OWN-3','panel':'T0','kind':'segment_defenders','value':0,'unit':'observed_rows','availability':'AVAILABLE','limitation':'Own synthetic.'}]
    return {'id':'OWN-CASE','family':'OWN','sequence_family':'OWN-SEQ','question_family':'OWN-Q','partition':'train',
        'question':'What observed segment-defender count is available?','panels':['T0'],'evidence':facts,
        'target':{'intent':'pass_geometry','answer_type':'QUALIFIED_MEASUREMENT','perspective':None},'candidates':m.eligible(facts)}


def test_compact_preserves_zero_values_units_and_references():
    c=own();before=deepcopy(c);v=m.compact(c)
    assert v['observations']['T0']['segment_defenders']=={'ref':'OWN-3','value':0,'unit':'observed_rows'}
    assert c==before and 'target'not in v and 'label_state'not in v


def test_no_fact_outside_explicit_selected_panels():
    c=own();c['panels']=['T1']
    with pytest.raises(ValueError):m.compact(c)


@pytest.mark.parametrize('value',[None,2])
def test_unknown_or_different_possession_withholds_contributing_conditions(value):
    c=own();c['evidence']+=[{'panel':'T0','kind':'condition_possession','value':value},
                           {'panel':'T1','kind':'outcome_possession','value':3}]
    assert m.eligible(c['evidence'])==['unobserved_factors']


def test_ordinary_eligibility_is_not_a_relevance_label():
    c=own();assert set(m.eligible(c['evidence']))=={'pass_route','unobserved_factors'}
    c['evidence'][1]['value']='MISSING';assert m.eligible(c['evidence'])==['unobserved_factors']


def test_nullable_possession_validation_keeps_original_evidence_unchanged():
    c=own();c['evidence'] += [{'id':'P','panel':'T0','kind':'condition_possession','value':None,'unit':None,'availability':'UNAVAILABLE','limitation':'Own.'},
         {'id':'O','panel':'T0','kind':'outcome_possession','value':3,'unit':None,'availability':'AVAILABLE','limitation':'Own.'}]
    c['candidates']=m.eligible(c['evidence']);before=deepcopy(c)
    assert validate_case(c) and c==before


def test_prompt_does_not_receive_expected_label_or_human_approval():
    c=own();msgs=m.messages(c,'intent');input_value=json.loads(msgs[1]['content'])
    assert 'target'not in input_value and 'expected'not in input_value
    assert len(m.training_messages(c,'intent'))==3
    assert json.loads(m.training_messages(c,'intent')[-1]['content'])=={'intent':'pass_geometry'}


def test_incorrect_model_route_is_not_silently_corrected():
    c=own();r=m.assess(c,{'intent':{'intent':'pressure'},'answer_type':{'answer_type':'QUALIFIED_MEASUREMENT'}})
    assert not r['joint_correct'] and not r['intent_correct']


def test_recovery_limits_and_production_gate():
    assert run.POLICY['inference_limit']==850 and run.POLICY['maximum_training_runs']==2
    assert run.POLICY['maximum_train_tokens']==512 and run.POLICY['training_epochs']==1
    assert run.POLICY['automatic_retries']==0 and not run.POLICY['production_authorized']
