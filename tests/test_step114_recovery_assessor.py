"""Forty tiny invented records; checks receipts/display, not model quality."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import pytest
import evaluate_step114_assessment_recovery as assessor
from prepare_balanced_multimodal import fingerprint
from test_readiness_assessment import fixture as base_fixture
from test_step114_assessment_recovery import recovery_fixture


def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False),encoding='utf8')


def fixture(area):
    base_fixture(area)
    cases=json.loads((area/'data/test-requests.json').read_text(encoding='utf8'))
    refs=json.loads((area/'data/test-references.json').read_text(encoding='utf8'))
    template=deepcopy(cases[0]);reference=deepcopy(refs['text'])
    for i in range(37):
        c=deepcopy(template);c.update(id=f'unit-{i}',family=f'unit-{i}')
        cases.append(c);refs[c['id']]=deepcopy(reference)
    write(area/'data/test-requests.json',cases);write(area/'data/test-references.json',refs)
    base=json.loads((area/'plan.json').read_text(encoding='utf8'));base.pop('plan_id')
    recovery_fixture(area)
    recovery=json.loads((area/'plan.json').read_text(encoding='utf8'))['recovery']
    recovery['evaluator_sha256']=sha256(Path(assessor.__file__).read_bytes()).hexdigest()
    base['recovery']=recovery
    base['private_files']={'data/'+p.name:sha256(p.read_bytes()).hexdigest()for p in (area/'data').iterdir()}
    base['plan_id']=fingerprint(base);write(area/'plan.json',base)
    for phase in ('evaluate-old','evaluate-new'):
        template_record=json.loads((area/'records'/f'{phase}-text.json').read_text(encoding='utf8'))
        for case in cases:
            path=area/'records'/f'{phase}-{case["id"]}.json'
            record=json.loads(path.read_text(encoding='utf8'))if path.exists()else deepcopy(template_record)
            record.pop('record_id');record.update(plan_id=base['plan_id'],request_sha256=fingerprint(case))
            if case['track']=='text':record['raw']='Synthetic Unicode control — not a source quotation.'
            record['record_id']=fingerprint(record);write(path,record)


def test_sealed_result_is_returned_and_displayed_with_its_actual_id(tmp_path,capsys):
    fixture(tmp_path);result=assessor.evaluate(tmp_path)
    stored=json.loads((tmp_path/'receipts/final-assessment.json').read_text(encoding='utf8'))
    assert result==stored
    assert result['assessment_id']==fingerprint({k:v for k,v in stored.items()if k!='assessment_id'})
    assert result['assessment_id']in capsys.readouterr().out
    assert result['evaluate-new']['summary']['cases']==40 and all(result['gates'].values())
    assert result['human_review']=='PENDING' and not result['production_authorized']


def test_assessor_never_overwrites_an_existing_sealed_result(tmp_path):
    fixture(tmp_path);assessor.evaluate(tmp_path)
    path=tmp_path/'receipts/final-assessment.json';before=path.read_bytes()
    with pytest.raises(FileExistsError):assessor.evaluate(tmp_path)
    assert path.read_bytes()==before


def test_changed_fixture_is_rejected_before_a_result_is_written(tmp_path):
    fixture(tmp_path);write(tmp_path/'data/test-references.json',{})
    with pytest.raises(AssertionError):assessor.evaluate(tmp_path)
    assert not(tmp_path/'receipts/final-assessment.json').exists()
