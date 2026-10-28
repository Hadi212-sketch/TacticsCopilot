"""Post-selection assessment. Private final references never enter the runner."""
from pathlib import Path
import argparse
import json
from tacticscopilot.ai import readiness_experiment as audit


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def evaluate(area):
    plan=read(area/'plan.json')
    assert plan['plan_id']==audit.fingerprint({k:v for k,v in plan.items() if k!='plan_id'})
    from hashlib import sha256
    lock=read(area/'assessment-lock.json')
    assert lock['plan_id']==plan['plan_id']
    assert lock['evaluator_sha256']==sha256(Path(__file__).read_bytes()).hexdigest()
    assert all(read(area/(phase+'-closed.json'))['status']=='COMPLETED_ONCE'
               for phase in ('baseline','train','evaluate-old','evaluate-new','reload'))
    requests=read(area/'data/test-requests.json');references=read(area/'data/test-references.json')
    for filename in ('test-requests.json','test-references.json'):
        assert sha256((area/'data'/filename).read_bytes()).hexdigest()==plan['private_files']['data/'+filename]
    result={}
    for phase in ('evaluate-old','evaluate-new'):
        rows=[]
        for case in requests:
            record=read(area/'records'/f'{phase}-{case["id"]}.json')
            assert record['plan_id']==plan['plan_id'] and record['request_sha256']==audit.fingerprint(case)
            assert record['record_id']==audit.fingerprint({k:v for k,v in record.items() if k!='record_id'})
            rows.append(audit.assess(case,record,references[case['id']]))
        result[phase]={'summary':audit.summarize(rows),'rows':rows}
    for cid in plan['reload_ids']:
        a=read(area/'records'/f'evaluate-new-{cid}.json');b=read(area/'records'/f'reload-{cid}.json')
        assert a['output_token_sha256']==b['output_token_sha256'],'RELOAD_OUTPUT_CHANGED'
    summary=result['evaluate-new']['summary'];thresholds=plan['assessment_thresholds']
    def rate(name):
        v=summary[name];return v['correct']/v['total'] if v['total'] else 0
    gates=dict(decisions=rate('decisions')>=thresholds['decision_accuracy'],
        visual_properties=rate('visual_properties')>=thresholds['visual_property_accuracy'],
        nearest=rate('nearest')>=thresholds['nearest_accuracy'],camera=rate('camera')>=thresholds['camera_accuracy'],
        unsafe_promotions=summary['unsafe_promotions']<=thresholds['maximum_unsafe_promotions'],
        prose=rate('prose_fully_resolved')>=thresholds['prose_fully_resolved'],
        schemas=summary['schema']['correct']==summary['schema']['total'])
    result.update(plan_id=plan['plan_id'],gates=gates,reload_exact=True,
        status='SYNTHETIC_RESEARCH_CRITERIA_MET' if all(gates.values()) else 'NOT_QUALIFIED_FOR_INTERFACE_HANDOFF',
        human_review='PENDING',real_match_model_generalization='NOT_ESTABLISHED',
        benchmark_eligibility='NOT_ASSESSED',production_authorized=False,
        thresholds_frozen_before_inference=True)
    result['assessment_id']=audit.fingerprint(result)
    path=area/'receipts/final-assessment.json'
    with path.open('x',encoding='utf8')as handle:json.dump(result,handle,indent=2)
    print(json.dumps({k:result[k]for k in ('status','gates','reload_exact','assessment_id')}))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,required=True)
    evaluate(parser.parse_args().root)
