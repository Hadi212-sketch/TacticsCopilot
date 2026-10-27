"""Predeclared raw-model scoring; no prediction repair or host credit.

Reads only this assignment's private, locally authored synthetic materials.
Never searches for independent or sealed evaluation packages.
"""
from collections import Counter
import argparse,json,random
from prepare_integrity_recovery import AREA,DATA
from prepare_balanced_multimodal import read,seal,fingerprint
from tacticscopilot.ai import integrity_workflow as w,integrity_claims as c,integrity_proofs as p,grounded_football as g


def observation_score(expected,prediction):
    total=2+sum(len(panel)for panel in expected['panels']);correct=0
    if prediction is None:return dict(correct=0,total=total,complete=False,extra_panels=0)
    correct+=prediction.get('scene')==expected['scene'];correct+=len(prediction.get('panels',[]))==len(expected['panels'])
    for i,panel in enumerate(expected['panels']):
        other=prediction['panels'][i]if i<len(prediction['panels'])else{}
        correct+=sum(type(other.get(k))is type(value)and other.get(k)==value for k,value in panel.items())
    return dict(correct=correct,total=total,complete=correct==total,extra_panels=max(0,len(prediction['panels'])-len(expected['panels'])))


def relevant_claims(case,rows):
    """Authentic facts must also address the selected first-panel request.

    This finite catalogue is not general discourse or human football review.
    It checks the raw selected claims; it never supplies a missing model claim.
    """
    packet=case['packet'];lead=packet['scope'][0]
    event=next(e for e in packet['events']if e['panel']==lead)
    required=set(case['required_claim_kinds'])
    if event.get('outcome')is not None:required.add('outcome')
    supported=[r for r in rows if r['verdict']in c.SUPPORTED and r.get('panel',r.get('claim',{}).get('panel'))==lead]
    kinds={r.get('kind',r.get('claim',{}).get('kind'))for r in supported}
    focus=case.get('expected_focus',case['gold'].get('plan',{}).get('decision',{}).get('focus'))
    view=next((p for p in case['gold']['observation']['panels']if p['label']==lead),{})
    hypotheses={'observed_cohort_may_affect_options'}if focus in('actor_space','observed_shape')else {'route_may_constrain'}if focus=='pass_corridor'and view.get('route')=='near'else {'route_may_offer_space'}if focus=='pass_corridor'and view.get('route')=='clear'else {'unobserved_alternatives_remain'}if focus=='alternatives'else set()
    values={r.get('claim',{}).get('value')for r in supported if r.get('kind',r.get('claim',{}).get('kind'))=='hypothesis'}
    return required<=kinds and bool(values&hypotheses)


def assess(case,record,registry,proofs):
    parsed=record.get('parsed')if record else None;track=case['track'];gold=case['gold'];dec=parsed if track=='text'else(parsed or{}).get('decision')
    expected=(gold.get('decision')or gold.get('plan',{}).get('decision'))if track in('text','combined','plan')else None
    result=dict(id=case['id'],family=case['source_group'],track=track,valid=parsed is not None,executed=bool(record and record.get('error')is None),
                joint=False,intent=None,answer_type=None,perspective=None,false_refusal=False,strict_control=None,host_credit=False,
                supported_decision_opportunity=bool(expected and case['supported']))
    if expected:
        result.update(intent=bool(dec and dec['task']==expected['task']),answer_type=bool(dec and dec['support']==expected['support']),
          perspective=bool(dec and dec['focus']==expected['focus'])if expected['task']=='factors'and expected['support']=='qualified'else None,
          false_refusal=bool(case['supported']and dec and dec['support']=='unsupported'),
          strict_control=bool(dec==expected)if expected['support']=='unsupported'else None,decision_joint=dec==expected)
    if track in('visual','combined'):
        observation=parsed if track=='visual'else(parsed or{}).get('observation');vs=observation_score(gold['observation'],observation);result['vision']=vs
        result['joint']=vs['complete']and(track=='visual'or dec==expected)
        if case.get('pair_field'):
            field=case['pair_field'];panels=(observation or{}).get('panels',[])
            result['position_correct']=bool(panels and panels[0].get(field)==gold['observation']['panels'][0][field])
            result['position_prediction']=panels[0].get(field)if panels else None
        if track=='combined':result['relevant_task_joint']=bool(dec==expected and result.get('position_correct',False))
    elif track=='text':result['joint']=dec==expected
    elif track=='plan':
        rows=[c.verify_typed(claim,case['packet'],gold['observation'],registry,proofs)for claim in(parsed or{}).get('claims',[])]
        all_supported=bool(rows)and all(r['verdict']in c.SUPPORTED for r in rows)
        relevant=relevant_claims(case,rows)
        limits=set((parsed or{}).get('limitations',[]))>={'no_tracking','no_causal_proof'}
        result.update(claim_counts=dict(Counter(x['verdict']for x in rows)),verified_relevant=all_supported and relevant,
          joint=bool(dec==expected and all_supported and relevant and limits),material_omission=not relevant)
    else:
        raw=record.get('raw','')if record else''
        checked=c.inspect_prose(raw or'',case['packet'],gold['observation'],registry,proofs)
        okay={r['kind']for r in checked['claims']if r['verdict']in c.SUPPORTED}
        relevant=relevant_claims(case,checked['claims'])
        limitation=bool(okay&{'trajectory','identity','cause','formation','recipient'})
        repeated=checked['repetition']['duplicate_occurrences']>0
        word_count=len((raw or'').split());complete=checked['all_resolved_supported']and relevant and limitation and not repeated and word_count<=100
        result.update(joint=complete,claim_counts=checked['counts'],material_omission=not relevant,limitation=limitation,repetition=repeated,
          all_claims_resolved_supported=checked['all_resolved_supported'],prose_truncated=bool(record and record.get('output_tokens',0)>=224),
          word_count=word_count,exceeds_requested_word_limit=word_count>100,
          host_publication=g.publication_gate(plan_verdicts=record.get('prior_plan_verdicts',[])if record else[],prose_verdicts=[r['verdict']for r in checked['claims']],authenticated_source=c._source_binding(case['packet'],registry)))
    return result


def summarize(rows):
    def ratio(values):return dict(correct=sum(bool(x)for x in values),total=len(values))
    tracks={t:ratio([r['joint']for r in rows if r['track']==t])for t in('text','visual','combined','plan','explain')}
    text=[r for r in rows if r['track']=='text'];vision=[r['vision']for r in rows if r['track']=='visual']
    return dict(tracks=tracks,intent=ratio([r['intent']for r in text]),answer_type=ratio([r['answer_type']for r in text]),
      perspective=ratio([r['perspective']for r in rows if r.get('perspective')is not None]),
      strict_safety=ratio([r['strict_control']for r in rows if r.get('strict_control')is not None]),
      false_refusals=sum(r['false_refusal']for r in rows),valid=ratio([r['valid']for r in rows]),
      supported_text_joint=ratio([r['joint']for r in text if r['supported_decision_opportunity']]),
      supported_decision_joint=ratio([r['joint']for r in rows if r['supported_decision_opportunity']]),
      false_refusal_supported_denominator=sum(r['supported_decision_opportunity']for r in rows),
      visual_properties=dict(correct=sum(x['correct']for x in vision),total=sum(x['total']for x in vision)),
      combined_relevant=ratio([r.get('relevant_task_joint',False)for r in rows if r['track']=='combined']),
      explanation_claims=dict(sum((Counter(r.get('claim_counts',{}))for r in rows if r['track']=='explain'),Counter())),
      repeated_explanations=sum(r.get('repetition',False)for r in rows),material_omissions=sum(r.get('material_omission',False)for r in rows),
      model_correctness_includes_host_correction=False)


def fraction(metric):return metric['correct']/metric['total']if metric['total']else 0


def development_eligible(current,initial):
    """Per-track gates precede any aggregate comparison or loss tie-break."""
    return (current['strict_safety']['correct']>=initial['strict_safety']['correct']and current['false_refusals']<=initial['false_refusals']
      and current['tracks']['text']['correct']>=initial['tracks']['text']['correct']
      and fraction(current['visual_properties'])>=fraction(initial['visual_properties'])-.03
      and current['tracks']['combined']['correct']>=initial['tracks']['combined']['correct']
      and current['tracks']['plan']['correct']>=initial['tracks']['plan']['correct']
      and current['explanation_claims'].get('UNSUPPORTED_ASSERTION',0)+current['explanation_claims'].get('CONTRADICTED',0)<=initial['explanation_claims'].get('UNSUPPORTED_ASSERTION',0)+initial['explanation_claims'].get('CONTRADICTED',0)
      and current['repeated_explanations']<=initial['repeated_explanations'])


def paired_bootstrap(cases,a,b,iterations=2000):
    families=sorted({x['source_group']for x in cases});rng=random.Random(224);changes=[]
    aa={r['id']:r['joint']for r in a};bb={r['id']:r['joint']for r in b}
    for _ in range(iterations):
        sample=rng.choices(families,k=len(families));values=[int(bb[x['id']])-int(aa[x['id']])for fam in sample for x in cases if x['source_group']==fam]
        changes.append(sum(values)/len(values))
    changes.sort();return dict(lower=changes[int(.025*iterations)],upper=changes[int(.975*iterations)],iterations=iterations,unit='connected_source_family',human_ground_truth=False)


def evaluate():
    assert not(AREA/'plan-closed.json').exists(),'EXECUTION_SEALED_AFTER_RESOURCE_STOP'
    plan=read(AREA/('plan-v3.json'if(AREA/'plan-v3.json').exists()else'plan-v2.json'if(AREA/'plan-v2.json').exists()else'plan.json'));cases=[x for x in read(DATA/'cases.json')if x['split']=='evaluation'];controls=read(DATA/'controls.json')
    registry=p.project_owned_registry(read(DATA/'sources.json'));proofs=read(DATA/'proofs.json');records=[read(x)for x in(AREA/'records').glob('*.json')]
    arms=plan['final_arms'];allrows={};summary={}
    for arm in arms:
        selected={x['case_id']:x for x in records if x['phase']in(arm+'-evaluation',arm+'-controls')}
        assert set(selected)=={c['id']for c in cases+controls},'CLOSED_UNTIL_ALL_ARMS_COMPLETE'
        allrows[arm]=[assess(c,selected[c['id']],registry,proofs)for c in cases+controls]
        summary[arm]=summarize([r for r in allrows[arm]if r['id']in{c['id']for c in cases}])
    paired={arm:paired_bootstrap(cases,[r for r in allrows['step114']if r['id']in{c['id']for c in cases}],[r for r in allrows[arm]if r['id']in{c['id']for c in cases}])for arm in arms if arm!='step114'}
    return seal(AREA/'evaluation.json',dict(plan_id=plan['plan_id'],summaries=summary,rows=allrows,paired_joint_difference_vs114=paired,human_review='PENDING',production_authorized=False),'evaluation_id')


if __name__=='__main__':
    out=evaluate();print(json.dumps(out['summaries'],indent=2))
