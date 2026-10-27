import json
import pytest
from tacticscopilot.ai import grounded_football as g,grounded_workflow as w


def args():
    return dict(question='Explain this selected event.',selected_panels=['T0'],
        packet={'scope':['T0'],'events':[{'panel':'T0','action':'Carry','event_uuid':'HOST-ONLY-UUID'}]},images=[])


def test_plan_request_never_contains_a_gold_answer_or_host_uuid():
    result=w.plan_request(**args());text=json.dumps(result['messages'])
    assert 'HOST-ONLY-UUID'not in text and not result['production_authorized']


def test_source_scope_cannot_expand():
    a=args();a['packet']['scope']=['T0','T1']
    with pytest.raises(ValueError,match='SOURCE_SCOPE'):w.plan_request(**a)


def test_privileged_labels_rejected():
    a=args();a['packet']['gold']={'focus':'actor_space'}
    with pytest.raises(ValueError,match='PRIVILEGED'):w.plan_request(**a)


def test_model_plan_kept_unmodified_and_not_replaced_by_host():
    plan={'decision':{'task':'pressure','support':'answer','focus':'pressure_record'},'claims':[],'limitations':[]}
    result=w.explanation_request(**args(),raw_model_plan=plan)
    assert json.dumps(plan)in result['messages'][1]['content'][-1]['text']
    assert not result['host_selected_gold_or_replaced_plan']


@pytest.mark.parametrize('missing',g.TRAINING_PREREQUISITES)
def test_every_training_prerequisite_required(missing):
    gates=dict.fromkeys(g.TRAINING_PREREQUISITES,True);gates.pop(missing)
    assert not g.training_authorization(gates)['authorized']


def test_calibration_and_coverage_failure_cannot_be_overridden_by_model_accuracy():
    gates=dict.fromkeys(g.TRAINING_PREREQUISITES,True)
    gates.update(claim_calibration=False,evaluation_track_coverage=False,model_accuracy=1)
    assert not g.training_authorization(gates)['authorized']


def test_true_is_not_loosely_treated_as_an_approval_string():
    gates=dict.fromkeys(g.TRAINING_PREREQUISITES,'PASS')
    assert not g.training_authorization(gates)['authorized']
