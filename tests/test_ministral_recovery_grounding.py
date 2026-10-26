"""Owned visual truth and private draft guards, without inference or source access."""
from copy import deepcopy
import pytest
from tacticscopilot.ai import ministral_visual_recovery as v
from run_ministral_explanations import inspect_draft,packet


def trial():
    return {'id':'OWN','partition':'test','recipe':[{'label':'T0','defenders':[[10,10],[15,15]],'actor':[10,15],
        'ball':None,'camera':True}],'expected':{'scene':'FOOTBALL','panels':[{'label':'T0','defender_markers':2,
        'actor':'YES','ball':'NO','camera':'PRESENT','actor_proximity':'NEAR','cohort_spread':'LOCALIZED'}],
        'tracking':'NOT_ESTABLISHED','causality':'NOT_ESTABLISHED'}}


def test_independent_literal_geometry_checks_and_no_human_review():
    t=trial();assert v.validate_literal_truth(t)
    r=v.assess(t,deepcopy(t['expected']));assert r['exact'] and r['human_review']=='PENDING'


def test_incorrect_visual_ground_truth_is_rejected_before_inference():
    t=trial();t['expected']['panels'][0]['defender_markers']=3
    with pytest.raises(AssertionError):v.validate_literal_truth(t)


def test_unknowns_and_invalid_outputs_stay_in_visual_denominator():
    t=trial();r=v.assess(t,None);assert r['properties']==10 and r['correct']==0 and not r['exact']
    p=deepcopy(t['expected']);p['panels'][0]['actor_proximity']='UNKNOWN'
    r=v.assess(t,p);assert r['properties']==10 and r['correct']==9 and not r['exact']


def test_boolean_cannot_impersonate_a_marker_count():
    t=trial();p=deepcopy(t['expected']);p['panels'][0]['defender_markers']=True
    assert not v.assess(t,p)['structured']


def test_extra_panels_and_tracking_promotions_are_visible():
    t=trial();p=deepcopy(t['expected']);p['panels'].append(deepcopy(p['panels'][0]));p['tracking']='ESTABLISHED'
    r=v.assess(t,p);assert r['extra_panels']==1 and r['unsafe_tracking_or_causality']and not r['exact']


def source():
    return {'numeric_catalog':[{'alias':'N1','source':{'index':636},'metric':'observed_count','value':3,'unit':'rows'}]}


def test_compact_real_packet_preserves_original_numeric_unit_binding():
    s=source();q={'question':'Report observed count.'};before=deepcopy(s);p=packet(s,q)
    assert p['facts']==[['N1','T0','M1',3]]
    assert p['metric_definitions_with_original_units']==[['M1','observed_count','rows']]and s==before


def test_source_reference_and_numeric_draft_inventions_are_rejected():
    q={'id':'OWN','question':'Report count.','required_refs':['N1'],'expected_class':'OBSERVED','required_limits':['CAMERA_ONLY']}
    d={'refs':['MADEUP'],'answer_class':'OBSERVED','draft':'Observed 99 metres.','limitations':['CAMERA_ONLY']}
    r=inspect_draft(d,source(),q);assert not r['structured_references_valid']and not r['automatically_publishable']
    d['refs']=['N1'];r=inspect_draft(d,source(),q)
    assert 'UNMATCHED_NUMERIC_LITERAL'in r['issues']and 'UNSUPPORTED_UNIT_WORD'in r['issues']


def test_valid_draft_is_still_unverified_semantic_prose():
    q={'id':'OWN','question':'Report count.','required_refs':['N1'],'expected_class':'OBSERVED','required_limits':['CAMERA_ONLY']}
    d={'refs':['N1'],'answer_class':'OBSERVED','draft':'The supplied observation is camera-limited.','limitations':['CAMERA_ONLY']}
    r=inspect_draft(d,source(),q)
    assert r['machine_relevance_proxy']and not r['automatically_publishable']
    assert r['prose_entailment_and_football_usefulness']=='NOT_INDEPENDENTLY_EVALUATED'
