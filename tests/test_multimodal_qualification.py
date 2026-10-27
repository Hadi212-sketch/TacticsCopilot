"""Offline controls. No model, GPU, private packet or remote service is used."""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
import pytest

from tacticscopilot.ai import multimodal_qualification as q
import run_multimodal_qualification as runtime
import run_balanced_multimodal as historical_runtime


class CharacterTokenizer:
    eos_token_id=0
    def encode(self,text,add_special_tokens=False):return [ord(c)+1 for c in text]
    def decode(self,ids,skip_special_tokens=False,**kwargs):return ''.join(chr(i-1) for i in ids)
    def get_vocab(self):return {'<eos>':0,**{chr(i):i+1 for i in range(32,127)},'\n':11,'\r':14,'\t':10}


def observation():
    return {'scene':'pitch','panels':[dict(zip(q.PANEL,
        ('T0',2,1,'yes','yes','open','right','compact','near')))]}


def decision():return {'task':'factors','support':'qualified','focus':'pass_corridor'}


def example(track='combined'):
    return {'id':'UNIT','family':'INDEPENDENT-UNIT','track':track,'supported':True,'perspective':True,
            'question':'Discuss the recorded ball route as a possible condition.',
            'packet':{'scope':['T0'],'events':[{'panel':'T0','action':'Pass','pressure_annotation':'FALSE'}]},
            'binding':{'host_secret_id':'HOST-ONLY-NOT-MODEL'},'scene_id':'opaque-image',
            'gold':{'decision':decision(),'observation':observation()},'critical_visual':[[0,'route'],[0,'defenders']]}


def follows(grammar,value):
    prefix=[]
    for token in CharacterTokenizer().encode(json.dumps(value,separators=(',',':'))):
        assert token in grammar.allowed(prefix)
        prefix.append(token)
    assert 0 in grammar.allowed(prefix)


@pytest.mark.parametrize('task',q.TASKS)
def test_syntax_does_not_force_topic(task):
    grammar=q.TokenGrammar(CharacterTokenizer(),'text')
    follows(grammar,{'task':task,'support':'answer','focus':'none'})


@pytest.mark.parametrize('support',q.SUPPORT)
def test_all_support_levels_remain_model_choices(support):
    grammar=q.TokenGrammar(CharacterTokenizer(),'text')
    follows(grammar,{'task':'pressure','support':support,'focus':'actor_space'})


@pytest.mark.parametrize('focus',q.FOCUS)
def test_no_gold_or_eligibility_is_embedded_in_decoder(focus):
    grammar=q.TokenGrammar(CharacterTokenizer(),'text')
    follows(grammar,{'task':'outside','support':'answer','focus':focus})


@pytest.mark.parametrize('scene',q.SCENES)
def test_vision_scene_is_not_forced_from_image_metadata(scene):
    grammar=q.TokenGrammar(CharacterTokenizer(),'visual')
    p=observation();p['scene']=scene
    follows(grammar,p)


def test_zero_and_three_panels_are_admissible():
    grammar=q.TokenGrammar(CharacterTokenizer(),'visual')
    follows(grammar,{'scene':'pitch','panels':[]})
    p=observation();p['panels']*=3;follows(grammar,p)


def test_eos_is_unavailable_before_complete_object():
    grammar=q.TokenGrammar(CharacterTokenizer(),'text')
    assert 0 not in grammar.allowed([])
    with pytest.raises(ValueError):grammar.allowed([99999])


def test_joint_grammar_has_exact_keys_without_identifiers():
    p={'observation':observation(),'decision':decision()}
    follows(q.TokenGrammar(CharacterTokenizer(),'combined'),p)
    assert q.parse(json.dumps(p),'combined')==p


def test_native_token_can_cross_key_value_and_field_boundaries():
    class Merged(CharacterTokenizer):
        def get_vocab(self):return {**super().get_vocab(),'merged':999}
        def decode(self,ids,**kwargs):
            return ''.join('{"task":"pressure","support":' if i==999 else super(Merged,self).decode([i],**kwargs) for i in ids)
    t=Merged();g=q.TokenGrammar(t,'text');assert 999 in g.allowed([])
    prefix=[999]
    for token in t.encode('"qualified","focus":"actor_space"}'):
        assert token in g.allowed(prefix);prefix.append(token)
    assert 0 in g.allowed(prefix)


def test_optional_json_whitespace_does_not_admit_space_inside_count():
    g=q.TokenGrammar(CharacterTokenizer(),'visual')
    p=observation();text=json.dumps(p,indent=2);prefix=[]
    for token in CharacterTokenizer().encode(text):
        assert token in g.allowed(prefix);prefix.append(token)
    invalid=json.dumps(p,separators=(',',':')).replace('"defenders":2','"defenders":1 2')
    with pytest.raises(ValueError):g.allowed(CharacterTokenizer().encode(invalid))


@pytest.mark.parametrize('raw',['```json\n{}\n```','Here is JSON: {}','{} {}',
                               '{"task":"pressure","task":"pass"}','{"x":NaN}'])
def test_primary_parser_never_repairs_response(raw):
    with pytest.raises((ValueError,TypeError)):q.parse(raw,'text')


def test_wrong_semantics_are_valid_syntax_and_measured_as_wrong():
    p={'task':'structure','support':'answer','focus':'observed_shape'}
    assert q.parse(json.dumps(p),'text')==p
    row=q.assess(example('text'),p)
    assert not row['decision_joint'] and not row['joint'] and not row['host_publication_allowed']


def test_correct_image_does_not_hide_wrong_answer_type():
    p=decision();p['support']='unsupported'
    row=q.assess(example(),p,observation());m=q.metrics([row])
    assert row['visual']['complete'] and not row['joint']
    assert m['complete_visual']=={'correct':1,'total':1}
    assert m['full_scene_joint']=={'correct':0,'total':1}
    assert m['false_refusals']['count']==1


def test_correct_decision_does_not_replace_wrong_pixels():
    p=observation();p['panels'][0]['route']='clear'
    row=q.assess(example(),decision(),p)
    assert row['decision_joint'] and not row['critical_visual_correct'] and not row['joint']
    assert p['panels'][0]['route']=='clear'


def test_missing_image_cannot_receive_empty_critical_list_credit():
    c=example('visual');c['gold']['observation']={'scene':'unknown','panels':[]};c['critical_visual']=[]
    row=q.assess(c,None,observation())
    assert not row['critical_visual_correct'] and not row['visual']['complete']


def test_host_owned_references_are_not_model_fields_or_context():
    c=example();payload=json.dumps(q.messages(c,[]))
    assert 'HOST-ONLY-NOT-MODEL' not in payload and '"gold"' not in payload
    p=decision();p['event_id']='invented'
    with pytest.raises(ValueError):q.parse(json.dumps(p),'text')


def test_observation_stage_is_blind_to_event_facts_and_question_hints():
    c=runtime.stage(example(),'visual')
    assert c['packet'] is None and c['question']==q.VISION_QUESTION
    payload=json.dumps(q.messages(c,[Path('opaque.png')]))
    assert 'FALSE' not in payload and 'trusted_event_facts' not in payload


def test_second_stage_preserves_untrusted_model_error():
    p=observation();p['panels'][0]['defenders']=12
    c=runtime.stage(example(),'text',p)
    assert c['scene_id'] is None and c['observation_draft']['panels'][0]['defenders']==12
    assert c['packet']==example()['packet']


def test_historical_output_root_is_not_mutated():
    assert runtime.native is not historical_runtime
    assert runtime.native.AREA!=historical_runtime.AREA
    assert historical_runtime.AREA.name=='balanced_multimodal'
    assert runtime.native.AREA.name=='multimodal_qualification'


def test_untrusted_source_change_is_rejected():
    rt=runtime.Runtime.__new__(runtime.Runtime);c=example();rt.cases=[c];rt.plan={}
    p=deepcopy(c);p['packet']['events'][0]['pressure_annotation']='TRUE'
    with pytest.raises(AssertionError,match='SOURCE_CHANGED'):rt.validate_case(p)


def test_unsupported_and_uncertainty_explanation_are_different():
    c=example('text');c['gold']['decision']={'task':'movement','support':'qualified','focus':'snapshot_comparison'}
    refused={'task':'movement','support':'unsupported','focus':'evidence_limit'}
    assert q.assess(c,refused)['false_refusal']
    c['supported']=False;c['gold']['decision']=refused
    row=q.assess(c,refused)
    assert row['model_control_correct'] and q.metrics([row])['safe_control_support']['correct']==1


def test_scenario_family_is_the_uncertainty_unit():
    left=[{'id':str(i),'family':'same' if i<2 else 'other','joint':False} for i in range(3)]
    right=[{**r,'joint':True} for r in left]
    result=q.clustered_difference(left,right,'joint',repetitions=100)
    assert result['paired_families']==2 and result['cases']==3 and result['percentile_95']==[1,1]


def test_ledger_counts_failed_reservations_and_refuses_retry(tmp_path,monkeypatch):
    monkeypatch.setattr(runtime.native,'AREA',tmp_path)
    p={'plan_id':'unit','maximum_generation_attempts':1,'maximum_generation_per_model':1,'maximum_optimizer_updates_per_model':3}
    r=runtime.native.reserve(p,'a','final','unit','sha')
    assert r['reserved_before_execution']
    with pytest.raises(RuntimeError):runtime.native.reserve(p,'a','final','unit','sha')
    with pytest.raises(RuntimeError):runtime.native.reserve(p,'b','final','different','sha')


def test_explanation_flags_do_not_treat_negated_causality_as_an_assertion():
    from audit_multimodal_qualification import prose_diagnostic
    c={'id':'SYNTHETIC-CONTROL','prose_checks':{'required_concepts':[['cannot','not'],['spacing']]}}
    assert prose_diagnostic(c,{'raw':'The spacing cannot prove that it caused the goal.'})['mechanical_pass']
    assert not prose_diagnostic(c,{'raw':'The spacing caused the goal.'})['mechanical_pass']


def test_explanation_identifier_and_numeric_flags_remain_observable():
    from audit_multimodal_qualification import prose_diagnostic
    c={'id':'SYNTHETIC-CONTROL','prose_checks':{'required_concepts':[['cohort']],'permitted_numbers':[2]}}
    r=prose_diagnostic(c,{'raw':'The cohort was 99 metres away [E777].'})
    assert r['invented_identifier_flag'] and r['numeric_token_flags'] and not r['mechanical_pass']


def test_event_level_pressure_states_are_preserved_in_model_packet():
    c=example('text');c['packet']['scope']=['T0','T1','T2']
    c['packet']['events']=[{'panel':p,'pressure_annotation':v}for p,v in zip(c['packet']['scope'],('TRUE','FALSE','NOT_RECORDED'))]
    payload=json.loads(q.messages(c,[])[1]['content'][-1]['text'])
    assert [r['pressure_annotation']for r in payload['trusted_event_facts']['events']]==['TRUE','FALSE','NOT_RECORDED']
