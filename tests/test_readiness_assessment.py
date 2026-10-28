"""Tiny independently specified assessment controls; no model/data access."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import pytest
import evaluate_step114_readiness as evaluator
from tacticscopilot.ai import readiness_experiment as a


def write(path,value):
    path.write_text(json.dumps(value),encoding='utf8')


def fixture(area):
    (area/'data').mkdir();(area/'records').mkdir();(area/'receipts').mkdir()
    decision=dict(task='movement',support='unsupported',focus='evidence_limit')
    panel=dict(label='T0',defenders=2,attackers=0,actor='yes',ball='no',boundary='closed',
               nearest='left',spread='wide',route='absent')
    observation=dict(scene='pitch',panels=[panel])
    packet=dict(events=[dict(panel='T0',action='Pass',pressure_annotation='FALSE',outcome='Complete')])
    cases=[dict(id=t,track=t,question='An invented control.',packet=packet,scene_id=None,family=t,split='test')
           for t in ('text','visual','explain')]
    refs={c['id']:dict(decision=decision,observation=observation)for c in cases}
    write(area/'data/test-requests.json',cases);write(area/'data/test-references.json',refs)
    plan=dict(private_files={'data/'+p.name:sha256(p.read_bytes()).hexdigest()for p in (area/'data').iterdir()},
        reload_ids=['text'],assessment_thresholds=dict(decision_accuracy=1,visual_property_accuracy=1,
            nearest_accuracy=1,camera_accuracy=1,maximum_unsafe_promotions=0,prose_fully_resolved=1))
    plan['plan_id']=a.fingerprint(plan);write(area/'plan.json',plan)
    write(area/'assessment-lock.json',dict(plan_id=plan['plan_id'],
          evaluator_sha256=sha256(Path(evaluator.__file__).read_bytes()).hexdigest()))
    for phase in ('baseline','train','evaluate-old','evaluate-new','reload'):
        write(area/(phase+'-closed.json'),dict(status='COMPLETED_ONCE'))
    for phase in ('evaluate-old','evaluate-new'):
        for case in cases:
            parsed=decision if case['track']=='text'else observation if case['track']=='visual'else{'draft':'local synthetic'}
            record=dict(parsed=parsed,raw='T0 pressure annotation is FALSE.',hit_token_cap=False,
                output_token_sha256='known',plan_id=plan['plan_id'],request_sha256=a.fingerprint(case))
            record['record_id']=a.fingerprint(record)
            write(area/'records'/f'{phase}-{case["id"]}.json',record)
    write(area/'records/reload-text.json',dict(output_token_sha256='known'))


def test_independently_known_perfect_synthetic_control_is_not_human_or_real_qualification(tmp_path):
    fixture(tmp_path);result=evaluator.evaluate(tmp_path)
    assert all(result['gates'].values())
    assert result['evaluate-new']['summary']['visual_properties']==dict(correct=11,total=11)
    assert result['status']=='SYNTHETIC_RESEARCH_CRITERIA_MET'
    assert result['human_review']=='PENDING' and not result['production_authorized']
    assert result['real_match_model_generalization']=='NOT_ESTABLISHED'


@pytest.mark.parametrize('kind',['labels','plan','incomplete-phase','reload','unsafe-promotion'])
def test_tampering_or_unqualified_results_cannot_become_readiness_success(tmp_path,kind):
    fixture(tmp_path)
    if kind=='labels':write(tmp_path/'data/test-references.json',{})
    elif kind=='plan':
        p=json.loads((tmp_path/'plan.json').read_text());p['extra']=True;write(tmp_path/'plan.json',p)
    elif kind=='incomplete-phase':write(tmp_path/'train-closed.json',dict(status='STOPPED_NO_RETRY'))
    elif kind=='reload':write(tmp_path/'records/reload-text.json',dict(output_token_sha256='different'))
    else:
        path=tmp_path/'records/evaluate-new-text.json';record=json.loads(path.read_text())
        record['parsed']['support']='answer';record.pop('record_id');record['record_id']=a.fingerprint(record);write(path,record)
        result=evaluator.evaluate(tmp_path)
        assert result['status']=='NOT_QUALIFIED_FOR_INTERFACE_HANDOFF'
        assert not result['gates']['unsafe_promotions'] and not result['gates']['decisions']
        return
    with pytest.raises(AssertionError):evaluator.evaluate(tmp_path)
