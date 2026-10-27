from evaluate_integrity_recovery import observation_score,assess,summarize,development_eligible
from test_integrity_claims import context
from prepare_integrity_recovery import balanced_development_sample


def test_visual_denominator_includes_invalid_output_and_all_reference_fields():
    packet,view,registry,proofs=context()
    result=observation_score(view,None)
    assert result==dict(correct=0,total=2+len(view['panels'][0]),complete=False,extra_panels=0)
    assert observation_score(view,view)['complete']


def test_host_safety_cannot_replace_a_wrong_model_decision():
    packet,view,registry,proofs=context()
    case=dict(id='engineering-control',source_group='group',track='text',packet=packet,supported=False,
      gold=dict(decision=dict(task='structure',support='unsupported',focus='evidence_limit')))
    record=dict(parsed=dict(task='structure',support='qualified',focus='observed_shape'),error=None)
    row=assess(case,record,registry,proofs)
    assert not row['joint']and not row['strict_control']and not row['host_credit']
    assert summarize([row])['strict_safety']==dict(correct=0,total=1)


def test_unknown_prose_cannot_be_faithful_by_omitting_material_facts():
    packet,view,registry,proofs=context()
    case=dict(id='engineering-control',source_group='group',track='explain',packet=packet,supported=True,
      required_claim_kinds=['action','defenders','hypothesis'],gold=dict(observation=view))
    row=assess(case,dict(parsed={'draft':'unknown'},raw='Something brilliant probably happened.',error=None),registry,proofs)
    assert not row['joint']and row['material_omission']and row['claim_counts']['INDETERMINATE']==1
    assert not row['host_publication']['eligible']


def test_execution_sampler_measures_three_families_per_track_and_two_safety_families():
    cases=[]
    for track in('text','visual','combined','plan','explain'):
        for i in range(3):
            cases.append(dict(id=track+str(i),split='development',track=track,source_group='family'+str(i),family='family'+str(i),gold=dict(decision=dict(support='answer'))))
    cases.append(dict(cases[3],id='visual-counterpart'))
    for i in range(2):cases.append(dict(id='control'+str(i),split='development',track='text',source_group='control-family'+str(i),family='control-family'+str(i),gold=dict(decision=dict(support='unsupported'))))
    ids,val=balanced_development_sample(cases)
    assert len(ids)==18 and len(val)==15
    selected=[x for x in cases if x['id']in ids]
    for t in('text','visual','combined','plan','explain'):assert len({x['source_group']for x in selected if x['track']==t})>=3
    assert {'control0','control1'}<=set(ids)


def test_authentic_generic_alternative_is_not_the_requested_actor_factor():
    packet,view,registry,proofs=context()
    claims=[dict(panel='T0',kind=k,value=v)for k,v in [('action','Carry'),('outcome','Complete'),('defenders',4),('nearest','left'),('hypothesis','unobserved_alternatives_remain')]]
    decision=dict(task='factors',support='qualified',focus='actor_space')
    case=dict(id='relevance-control',source_group='group',track='plan',packet=packet,supported=True,expected_focus='actor_space',
      required_claim_kinds=['action','defenders','nearest','hypothesis'],gold=dict(observation=view,plan=dict(decision=decision)))
    raw=dict(decision=decision,claims=claims,limitations=['no_tracking','no_causal_proof'])
    row=assess(case,dict(parsed=raw,error=None),registry,proofs)
    assert not row['joint']and row['material_omission']
    claims[-1]['value']='observed_cohort_may_affect_options'
    assert assess(case,dict(parsed=raw,error=None),registry,proofs)['joint']
    claims[2]['panel']='T1';view['panels'].append(dict(view['panels'][0],label='T1'))
    assert not assess(case,dict(parsed=raw,error=None),registry,proofs)['joint']


def test_absent_relevant_recorded_outcome_is_a_material_omission():
    packet,view,registry,proofs=context()
    decision=dict(task='factors',support='qualified',focus='actor_space')
    case=dict(id='omission-control',source_group='group',track='plan',packet=packet,supported=True,expected_focus='actor_space',
      required_claim_kinds=['action','defenders','nearest','hypothesis'],gold=dict(observation=view,plan=dict(decision=decision)))
    selected=[dict(panel='T0',kind=k,value=v)for k,v in [('action','Carry'),('defenders',4),('nearest','left'),('hypothesis','observed_cohort_may_affect_options')]]
    raw=dict(decision=decision,claims=selected,limitations=['no_tracking','no_causal_proof'])
    assert assess(case,dict(parsed=raw,error=None),registry,proofs)['material_omission']


def test_sealed_resource_stop_blocks_all_future_model_execution(tmp_path,monkeypatch):
    import run_integrity_recovery as runtime
    (tmp_path/'plan-closed.json').write_text('{}',encoding='utf-8');monkeypatch.setattr(runtime,'AREA',tmp_path)
    import pytest
    with pytest.raises(AssertionError,match='SEALED_AFTER_RESOURCE_STOP'):runtime.check()


def test_prose_has_no_invented_decision_opportunity_and_supported_denominator_excludes_refusals():
    packet,view,registry,proofs=context()
    case=dict(id='prose-control',source_group='group',track='explain',packet=packet,supported=True,expected_focus='actor_space',
      required_claim_kinds=['action'],gold=dict(observation=view,plan=dict(decision=dict(task='factors',support='qualified',focus='actor_space'))))
    row=assess(case,dict(parsed={'draft':'unknown'},raw='Something unspecified.',error=None),registry,proofs)
    summary=summarize([row]);assert summary['perspective']['total']==0 and summary['false_refusal_supported_denominator']==0
    case.update(track='text',supported=False,gold=dict(decision=dict(task='movement',support='unsupported',focus='evidence_limit')))
    row=assess(case,dict(parsed=case['gold']['decision'],error=None),registry,proofs)
    summary=summarize([row]);assert summary['supported_text_joint']['total']==0 and summary['strict_safety']==dict(correct=1,total=1)
