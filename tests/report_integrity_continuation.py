"""Replay one complete frozen paired screen into metadata-only aggregates.

The function refuses partial comparisons and never repairs or publishes prose.
Raw inputs, source positions, private references and predictions stay local.
"""
from collections import Counter, defaultdict
import random
import statistics

from prepare_balanced_multimodal import ROOT, read, fingerprint, seal
from tacticscopilot.ai import integrity_proofs as proofs, integrity_workflow as workflow
from evaluate_integrity_continuation import assess, summarize

AREA=ROOT/'.local_corpus/integrity_continuation_224'
DATA=AREA/'data-v5'
ARMS=('base','step087','step114','new')


def family_bootstrap(cases, baseline, candidate, field, repetitions=2000, seed=224):
    """Each independent source component has equal weight in the interval."""
    a={r['id']:r for r in baseline};b={r['id']:r for r in candidate};families=defaultdict(list)
    for case in cases:
        if field not in a[case['id']] or field not in b[case['id']]:continue
        left,right=a[case['id']][field],b[case['id']][field]
        if left is None or right is None:continue
        families[case['source_group']].append(int(bool(right))-int(bool(left)))
    if not families:return {'families':0,'interval':None,'estimate':None}
    means=[sum(v)/len(v) for v in families.values()];rng=random.Random(seed)
    estimates=sorted(sum(rng.choices(means,k=len(means)))/len(means) for _ in range(repetitions))
    return {'families':len(means),'estimate':sum(means)/len(means),
            'interval':[estimates[int(repetitions*.025)],estimates[int(repetitions*.975)]],
            'repetitions':repetitions,'unit':'source_component','human_adjudicated':False}


def visual_attributes(cases, records):
    results=defaultdict(lambda:Counter(correct=0,total=0));extra=0
    for case in cases:
        if case['track']!='visual':continue
        reference=case['gold']['observation'];prediction=(records[case['id']].get('parsed') or {})
        predicted_panels=prediction.get('panels',[])
        extra+=max(0,len(predicted_panels)-len(reference['panels']))
        for i,panel in enumerate(reference['panels']):
            observed=predicted_panels[i] if i<len(predicted_panels) else {}
            for key,value in panel.items():
                results[key]['total']+=1
                results[key]['correct']+=int(key in observed and type(observed[key]) is type(value) and observed[key]==value)
    return {'fields':{k:dict(v) for k,v in sorted(results.items())},'extra_panels':extra}


def matched_records(plan, cases):
    paths=sorted((AREA/'records').glob('*.json'));records=[read(p) for p in paths]
    by_id={c['id']:c for c in cases};controls={c['id']:c for c in plan['controls']}
    expected=set(plan['screening_ids'])|set(controls)
    result={}
    for arm in ARMS:
        rows=[r for r in records if r.get('phase') in (arm+'-evaluation',arm+'-controls')]
        assert len(rows)==len(expected) and {r['case_id'] for r in rows}==expected, 'INCOMPLETE_MATCHED_ARM_NO_PARTIAL_RANKING'
        for row in rows:
            assert row['record_id']==fingerprint({k:v for k,v in row.items() if k!='record_id'})
            assert not row.get('error')
            try: parsed=workflow.parse(row['raw'],row['track'])
            except (ValueError,TypeError): parsed=None
            assert parsed==row['parsed'], 'PREDICTION_CHANGED_OR_SILENTLY_REPAIRED'
        result[arm]={r['case_id']:r for r in rows}
    for cid in plan['reload_ids']:
        before=[r for r in records if r.get('phase')=='before-reload' and r.get('case_id')==cid]
        after=[r for r in records if r.get('phase')=='after-reload' and r.get('case_id')==cid]
        assert len(before)==len(after)==1 and not before[0].get('error') and not after[0].get('error'), 'RELOAD_NOT_EXECUTED'
        assert before[0]['output_token_sha256']==after[0]['output_token_sha256'], 'RELOAD_OUTPUT_CHANGED'
    return result


def report():
    plan=read(AREA/'plan.json');assert plan['plan_id']==fingerprint({k:v for k,v in plan.items() if k!='plan_id'})
    cases=read(DATA/'cases.json');by_id={c['id']:c for c in cases}
    screening=[by_id[cid] for cid in plan['screening_ids']]
    records=matched_records(plan,cases)
    registry=proofs.strict_project_owned_registry(read(DATA/'sources.json'));proof_catalog=read(DATA/'proofs.json')
    results={};score_rows={}
    for arm in ARMS:
        rows=[assess(c,records[arm][c['id']],registry,proof_catalog) for c in screening]
        control_rows=[assess(c,records[arm][c['id']],registry,proof_catalog) for c in plan['controls']]
        score_rows[arm]=rows
        resources=[records[arm][c['id']] for c in screening+plan['controls']]
        durations=[r['seconds'] for r in resources]
        tokens=sum(r.get('output_tokens',0) for r in resources)
        controls=defaultdict(list)
        for case,row in zip(plan['controls'],control_rows):controls[case['control_kind']].append(row['joint'])
        results[arm]={'model_scores':summarize(screening,rows),
            'visual_attributes':visual_attributes(screening,records[arm]),
            'image_controls':{k:{'correct':sum(v),'total':len(v)} for k,v in controls.items()},
            'latency':{'median_seconds':statistics.median(durations),'maximum_seconds':max(durations),
                'total_seconds':sum(durations),'output_tokens_per_second':tokens/sum(durations) if sum(durations) else None,
                'peak_allocated_bytes':max(r['peak_allocated'] for r in resources),
                'peak_reserved_bytes':max(r['peak_reserved'] for r in resources),
                'highest_observed_temperature_c':max(r['resources']['temperature_c'] for r in resources)},
            'host_safety_is_model_success':False}
    paired={}
    for comparator in ('base','step087','step114'):
        paired[comparator]={track:family_bootstrap([c for c in screening if c['track']==track],
             [r for r in score_rows[comparator] if r['track']==track],
             [r for r in score_rows['new'] if r['track']==track],'joint')
             for track in ('text','visual','combined','plan','explain')}
    out={'plan_id':plan['plan_id'],'dataset_id':plan['dataset_id'],'models':results,'paired_new_minus':paired,
         'question_count':len(screening),'image_control_count':len(plan['controls']),
         'source_components':len({c['source_group'] for c in screening}),
         'label_authority':'AI_REVIEWED_EXPERIMENTAL_NOT_HUMAN_VERIFIED',
         'synthetic_only':True,'protected_evaluations_accessed':False,
         'human_review':'PENDING','production_authorized':False,'historical_scores_modified':False}
    return seal(AREA/'evaluation-summary.json',out,'evaluation_id')


if __name__=='__main__':
    result=report()
    print({'evaluation_id':result['evaluation_id'],'cases':result['question_count'],
           'image_controls':result['image_control_count'],'arms':len(result['models'])})
