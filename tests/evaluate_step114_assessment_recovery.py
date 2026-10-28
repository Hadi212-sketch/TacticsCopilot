"""Same frozen scoring/thresholds, separate interrupted-assessment recovery."""
from pathlib import Path
import argparse
from copy import deepcopy
import json

from run_step114_assessment_recovery import verify
from prepare_balanced_multimodal import read, seal, fingerprint, digest
from tacticscopilot.ai import readiness_experiment as audit


def evaluate(area):
    plan=verify(area)
    assert digest(Path(__file__))==plan['recovery']['evaluator_sha256']
    assert all(read(area/(phase+'-closed.json'))['status']=='COMPLETED_ONCE'
               for phase in ('evaluate-old','evaluate-new','reload'))
    assert all(digest(area/name)==h for name,h in plan['private_files'].items())
    requests=read(area/'data/test-requests.json');references=read(area/'data/test-references.json')
    assert len(requests)==40
    result={}
    for phase in ('evaluate-old','evaluate-new'):
        rows=[]
        for case in requests:
            record=read(area/'records'/f'{phase}-{case["id"]}.json')
            assert record['plan_id']==plan['plan_id'] and record['request_sha256']==fingerprint(case)
            assert record['record_id']==fingerprint({k:v for k,v in record.items()if k!='record_id'})
            rows.append(audit.assess(case,record,references[case['id']]))
        result[phase]={'summary':audit.summarize(rows),'rows':rows}
    for cid in plan['reload_ids']:
        a=read(area/'records'/f'evaluate-new-{cid}.json');b=read(area/'records'/f'reload-{cid}.json')
        assert a['output_token_sha256']==b['output_token_sha256'],'RELOAD_OUTPUT_CHANGED'
    s=result['evaluate-new']['summary'];t=plan['assessment_thresholds']
    def rate(name):
        v=s[name];return v['correct']/v['total']if v['total']else 0
    gates=dict(decisions=rate('decisions')>=t['decision_accuracy'],
        visual_properties=rate('visual_properties')>=t['visual_property_accuracy'],
        nearest=rate('nearest')>=t['nearest_accuracy'],camera=rate('camera')>=t['camera_accuracy'],
        unsafe_promotions=s['unsafe_promotions']<=t['maximum_unsafe_promotions'],
        prose=rate('prose_fully_resolved')>=t['prose_fully_resolved'],
        schemas=s['schema']['correct']==s['schema']['total'])
    result.update(plan_id=plan['plan_id'],gates=gates,reload_exact=True,
        status='SYNTHETIC_RESEARCH_CRITERIA_MET'if all(gates.values())else'NOT_QUALIFIED_FOR_INTERFACE_HANDOFF',
        human_review='PENDING',real_match_model_generalization='NOT_ESTABLISHED',
        benchmark_eligibility='NOT_ASSESSED',production_authorized=False,
        thresholds_frozen_before_inference=True,recovery=deepcopy(plan['recovery']))
    result=seal(area/'receipts/final-assessment.json',result,'assessment_id')
    print(json.dumps({k:result[k]for k in ('status','gates','reload_exact','assessment_id')}))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True,type=Path)
    evaluate(p.parse_args().root)
