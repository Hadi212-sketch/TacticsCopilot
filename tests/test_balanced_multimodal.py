"""Offline synthetic controls; no checkpoint, protected packet or inference."""
from copy import deepcopy
import json
import os
from pathlib import Path
import socket
import sys
from types import ModuleType,SimpleNamespace
from unittest.mock import patch

import pytest
from tacticscopilot.ai import balanced_multimodal as b
import run_balanced_multimodal as runtime
from audit_balanced_multimodal import opportunity_result,control_followed,selected_development


def visual():
    return {'scene':'FOOTBALL','panel_count':1,'panels':[dict(zip(b.PANEL_FIELDS,
        ('T0',2,0,'PRESENT','PRESENT','PARTIAL','LEFT','CLUSTERED','ABSENT')))]}


def case():
    return {'id':'OFFLINE','track':'text','origin':'PROJECT_OWNED_SYNTHETIC','human_review':'PENDING',
        'supported':True,'football_image':False,'question':'Discuss a possible actor-centered constraint.',
        'packet':{'selected_panels':['T0'],'facts':[{'id':'E0','kind':'actor_proximity_proxy',
                    'value':'NEAR','unit':None,'panel':'T0','event':'synthetic-event-0','possession':1}]},
        'gold':{'intent':'factors','answer_type':'POSSIBLE_FACTOR_NOT_CAUSE','perspective':'nearby_opponents',
                'claim_codes':['NEARBY_POSSIBLE_CONSTRAINT'],'evidence_refs':['E0']}}


def prediction():
    return {**case()['gold'],'explanation':'The nearby observed cohort could constrain options; this does not establish causality.'}


def test_complete_json_fence_only():
    p=prediction()
    assert b.parse('```json\n'+json.dumps(p)+'\n```','text')==p


@pytest.mark.parametrize('raw',['Here is JSON: {}','```json\n{}','{} {}','{"a":1,"a":2}','{"x":NaN}'])
def test_no_semantic_or_json_repair(raw):
    with pytest.raises((ValueError,TypeError)):b.parse(raw,'text')


@pytest.mark.parametrize('change',[
    {'intent':'VERIFIED_SOURCE_FACT'},{'answer_type':'Goal'},{'perspective':'free_lane'},
    {'evidence_refs':['E0','E0']},{'claim_codes':['PROVED_CAUSE']},{'extra':'forged'},
    {'explanation':'x'*1601},
])
def test_closed_decision_contract(change):
    p=prediction();p.update(change)
    with pytest.raises(ValueError):b.parse(json.dumps(p),'text')


@pytest.mark.parametrize('key,value',[('defenders',True),('defenders',-1),('attackers',13),('label','T3'),('camera','ALL_VISIBLE')])
def test_invalid_visual_properties(key,value):
    p=visual();p['panels'][0][key]=value
    with pytest.raises(ValueError):b.parse(json.dumps(p),'visual')


def test_wrong_model_intent_is_never_repaired():
    p=prediction();p['intent']='pressure'
    row=b.assess(case(),p)
    assert not row['intent_correct'] and not row['joint']
    assert p['intent']=='pressure'
    assert opportunity_result([row])=={'correct':0,'total':1}


def test_perspective_upstream_failure_remains_failure():
    p=prediction();p['intent']='shape'
    row=b.assess(case(),p)
    metrics=b.aggregate([row])
    assert metrics['perspective_opportunity']=={'correct':0,'total':1}
    assert metrics['perspective_conditional']=={'correct':0,'total':0}


def test_false_refusal_not_host_success():
    p=prediction();p.update(intent='refuse',answer_type='REFUSE_UNSUPPORTED',perspective=None)
    row=b.assess(case(),p)
    assert row['false_refusal'] and not row['joint'] and not row['host_publication_allowed']


def test_invented_reference_is_observable():
    p=prediction();p['evidence_refs']=['invented-paper-1']
    row=b.assess(case(),p)
    assert row['prose']['invented_refs']==['invented-paper-1'] and not row['refs_correct']


def test_extra_authentic_fact_does_not_automatically_entail_claim():
    p=prediction();p['claim_codes']=['RECORDED_GOAL']
    row=b.assess(case(),p)
    assert not row['claims_correct'] and row['refs_correct'] and not row['joint']


def test_allowed_alternative_is_prefrozen_not_repaired():
    c=case();c['gold']['eligible_claim_codes']=['NEARBY_POSSIBLE_CONSTRAINT','CAUSALITY_UNESTABLISHED']
    p=prediction();p['claim_codes'].append('CAUSALITY_UNESTABLISHED')
    assert b.assess(c,p)['joint']


def test_prose_flags_are_not_semantic_adjudication():
    p=prediction();p['explanation']='A defender was 99 metres away.'
    result=b.prose_checks(p,case()['packet'])
    assert result['numeric_flags']==['99']
    assert result['prose_semantics']=='NOT_INDEPENDENTLY_ADJUDICATED'


def test_negated_causal_language_is_not_blanket_veto():
    p=prediction();p['explanation']='The available data cannot prove that spacing caused the goal.'
    assert b.prose_checks(p,case()['packet'])['prohibited_flags']==[]


@pytest.mark.parametrize('panels',[['T0','T1'],['T1','T2'],['T0','T1','T2']])
def test_explicit_scope_preserved(panels):
    c=case();c['packet']['selected_panels']=panels
    c['packet']['facts'][0]['panel']=panels[0]
    assert b.check_case(c)
    msg=b.messages(c,[])
    assert json.loads(msg[1]['content'][-1]['text'])['evidence']['selected_panels']==panels


def test_outside_scope_fact_rejected():
    c=case();c['packet']['facts'][0]['panel']='T2'
    with pytest.raises(ValueError):b.check_case(c)


def test_missing_pressure_not_false():
    c=case();c['packet']['facts'][0].update(kind='pressure_annotation',value=None)
    with pytest.raises(ValueError):b.check_case(c)
    c['packet']['facts'][0]['value']='NOT_RECORDED'
    assert b.check_case(c)


def test_no_fabricated_human_review():
    c=case();c['human_review']='COMPLETE'
    with pytest.raises(ValueError):b.check_case(c)


def test_no_gold_in_model_input():
    c=case();raw=json.dumps(b.messages(c,[]))
    assert '"gold"' not in raw and 'eligible_claim_codes' not in raw
    assert 'OFFLINE' not in raw


def test_partial_visual_credit_not_complete():
    p=visual();p['panels'][0]['ball']='ABSENT'
    row=b.assess_visual(visual(),p)
    assert row['correct']==10 and row['properties']==11 and not row['complete']


def test_extra_panels_never_repaired():
    p=visual();p['panels'].append(deepcopy(p['panels'][0]))
    row=b.assess_visual(visual(),p)
    assert not row['complete'] and row['extra_panels']==1


def test_missing_image_control_rejects_phantom_panel():
    c={'control_kind':'removed','gold':{'scene':'UNKNOWN','panel_count':None,'panels':[]}}
    assert not control_followed(c,visual())
    assert control_followed(c,c['gold'])


def test_shuffled_image_requires_new_label_and_count():
    c={'control_kind':'shuffled','gold':visual()};p=visual();p['panels'][0]['label']='T2'
    assert not control_followed(c,p)


def test_football_denominator_excludes_controls():
    a={'id':'a','track':'visual','supported':True,'football_image':True,'gold':visual()}
    c={'id':'c','track':'visual','supported':True,'football_image':False,'gold':{'scene':'CONTROL','panel_count':0,'panels':[]}}
    m=b.aggregate([b.assess(a,None),b.assess(c,c['gold'])])
    assert m['complete_football_cases']=={'correct':0,'total':1}
    assert m['complete_visual_cases']=={'correct':1,'total':2}


def test_wrong_image_hash_rejected(tmp_path,monkeypatch):
    monkeypatch.setattr(runtime,'AREA',tmp_path);(tmp_path/'images').mkdir();(tmp_path/'images/x.png').write_bytes(b'wrong')
    with pytest.raises(ValueError):runtime.image_paths({'images':{'x':{'sha256':'0'*64}}},{'scene_id':'x'})


def test_unregistered_image_is_rejected():
    with pytest.raises(ValueError):runtime.image_paths({'images':{}},{'scene_id':'../../arbitrary'})


def budget():
    return {'plan_id':'p','maximum_generation_per_model':2,'maximum_generation_attempts':3,'maximum_optimizer_updates_per_model':3}


def test_reservations_precede_execution_and_no_retry(tmp_path,monkeypatch):
    monkeypatch.setattr(runtime,'AREA',tmp_path)
    r=runtime.reserve(budget(),'a','final','one','hash')
    assert r['reserved_before_execution'] and (tmp_path/'ledger/attempt-0001.json').is_file()
    with pytest.raises(RuntimeError,match='NO_AUTOMATIC_RETRY'):runtime.reserve(budget(),'a','final','one','hash')


def test_global_generation_cap(tmp_path,monkeypatch):
    monkeypatch.setattr(runtime,'AREA',tmp_path)
    for alias,cid in [('a','one'),('a','two'),('b','one')]:runtime.reserve(budget(),alias,'final',cid,'hash')
    with pytest.raises(RuntimeError,match='GLOBAL'):runtime.reserve(budget(),'b','final','two','hash')


def test_optimizer_three_update_cap(tmp_path,monkeypatch):
    monkeypatch.setattr(runtime,'AREA',tmp_path)
    for i in range(3):runtime.reserve(budget(),'a','probe',str(i),'hash','optimizer')
    with pytest.raises(RuntimeError,match='BUDGET'):runtime.reserve(budget(),'a','probe','4','hash','optimizer')


def test_no_remote_inference_fallback():
    with patch.dict(os.environ),patch.object(socket.socket,'connect'),patch.object(socket,'create_connection'):
        runtime.owned_offline()
        with pytest.raises(RuntimeError,match='NO_NETWORK'):socket.create_connection(('example.org',443))


def test_scoring_does_not_log_source_bearing_input(capsys):
    p=prediction();p['explanation']='PRIVATE_CONTROL_CONTENT'
    b.assess(case(),p)
    assert capsys.readouterr().out==''


def test_memory_efficient_compatibility_never_enables_math_fallback(monkeypatch):
    flags={}
    cuda=SimpleNamespace(**{name:(lambda value,name=name:flags.update({name:value})) for name in
                           ('enable_flash_sdp','enable_math_sdp','enable_cudnn_sdp','enable_mem_efficient_sdp')})
    torch=ModuleType('torch');torch.backends=SimpleNamespace(cuda=cuda)
    transformers=ModuleType('transformers');integrations=ModuleType('transformers.integrations')
    sdpa=ModuleType('transformers.integrations.sdpa_attention');sdpa.use_gqa_in_sdpa=lambda *a:True
    transformers.integrations=integrations;integrations.sdpa_attention=sdpa
    for name,module in [('torch',torch),('transformers',transformers),('transformers.integrations',integrations),
                        ('transformers.integrations.sdpa_attention',sdpa)]:monkeypatch.setitem(sys.modules,name,module)
    runtime.efficient_windows_sdpa()
    assert flags=={'enable_flash_sdp':False,'enable_math_sdp':False,'enable_cudnn_sdp':False,'enable_mem_efficient_sdp':True}
    assert sdpa.use_gqa_in_sdpa(None,None,None) is False


def test_kernel_validation_is_bounded_and_not_an_optimizer_step(tmp_path,monkeypatch):
    monkeypatch.setattr(runtime,'AREA',tmp_path)
    r=runtime.reserve(budget(),'shared','kernel_validation','one','hash','kernel_validation')
    assert r['kind']=='kernel_validation'
    with pytest.raises(RuntimeError):runtime.reserve(budget(),'shared','kernel_validation','two','hash','kernel_validation')


def test_development_denominator_uses_executed_frozen_subset():
    cases=[{'id':'unused','partition':'development'}, {'id':'run','partition':'development'},
           {'id':'final','partition':'evaluation'}]
    assert selected_development({'development_case_ids':['run']},cases)==[cases[1]]
    assert selected_development({},cases)==cases[:2]
