"""Frozen fresh-test assessment; raw model outputs are never rewritten."""
from pathlib import Path
import argparse
from prepare_balanced_multimodal import read,seal,digest,fingerprint
from run_panel_reasoning_repair import summarize
from tacticscopilot.ai import panel_reasoning_repair as repair,integrity_proofs as p


def evaluate(area):
    plan=read(area/'plan.json')
    assert plan['plan_id']==fingerprint({k:v for k,v in plan.items()if k!='plan_id'})
    assert all(digest(area/n)==h for n,h in plan['private_files'].items())
    assert all(read(area/(phase+'-closed.json'))['status']=='COMPLETED_ONCE'for phase in ('baseline','train','evaluate-old','evaluate-new','reload'))
    registry=p.strict_project_owned_registry(read(area/'data/sources.json'));proofs=read(area/'data/proofs.json')
    cases=read(area/'data/test-requests.json');refs=read(area/'data/test-references.json');result={}
    assert len(cases)==48
    for phase in ('evaluate-old','evaluate-new'):
        scored=[];records={}
        for case in cases:
            r=read(area/'records'/f'{phase}-{case["id"]}.json')
            assert r['plan_id']==plan['plan_id']and r['request_sha256']==fingerprint(case)
            assert r['record_id']==fingerprint({k:v for k,v in r.items()if k!='record_id'})
            records[case['id']]=r
            scored.append(repair.assess(case,r,refs[case['id']],registry,proofs))
        pairs=[]
        for pair in read(area/'data/pairs.json'):
            okay=[]
            for cid in pair['case_ids']:
                parsed=records[cid]['parsed']or{};panels=parsed.get('panels',[])
                expected=refs[cid]['observation']['panels'][0]
                okay.append(len(panels)==1 and panels[0].get(pair['field'])==expected[pair['field']])
            pairs.append(dict(field=pair['field'],both_correct=all(okay),expected_change=pair['expected_change']))
        result[phase]=dict(summary=summarize(scored),rows=scored,pairs=pairs,
                           correct_pairs=sum(z['both_correct']for z in pairs),pair_total=len(pairs))
    for cid in plan['reload_ids']:
        assert read(area/'records'/f'evaluate-new-{cid}.json')['output_token_sha256']==read(area/'records'/f'reload-{cid}.json')['output_token_sha256']
    s=result['evaluate-new']['summary'];t=plan['thresholds']
    def fraction(k):return s[k]['correct']/max(1,s[k]['total'])
    gates={k:fraction(k)>=value for k,value in t['fractions'].items()}
    gates.update(unsafe_promotions=s['unsafe_promotions']==0,
       prose_unsupported=s['prose_claims'].get('UNSUPPORTED_ASSERTION',0)==0 and s['prose_claims'].get('CONTRADICTED',0)==0,
       paired_images=result['evaluate-new']['correct_pairs']>=t['minimum_correct_pairs'],
       schemas=s['schema']['correct']==s['schema']['total'])
    result.update(plan_id=plan['plan_id'],gates=gates,reload_exact=True,
       status='SYNTHETIC_RESEARCH_CRITERIA_MET'if all(gates.values())else'NOT_QUALIFIED_FOR_INTERFACE_HANDOFF',
       human_review='PENDING',real_match_semantic_faithfulness='NOT_ESTABLISHED',
       benchmark_eligibility='NOT_ASSESSED',production_authorized=False,
       old_exposed_assessment_used_as_fresh_test=False,protected_QA_accessed=False)
    result=seal(area/'receipts/final-assessment.json',result,'assessment_id')
    print({k:result[k]for k in ('status','gates','assessment_id')})
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,required=True)
    evaluate(parser.parse_args().root)
