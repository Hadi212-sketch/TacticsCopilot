import pytest

from tacticscopilot.ai.integrity_data import audit_question_independence


def case(question, split, track='text'):
    return {'question': question, 'split': split, 'track': track}


def test_exact_question_across_different_source_families_is_not_independent():
    receipt = audit_question_independence([
        case('Is this action complete?', 'train'),
        case('  IS this action complete?  ', 'evaluation'),
    ])
    assert not receipt['passed']
    assert receipt['cross_partition_question_hashes'] == 1
    assert receipt['cross_partition_cases'] == 2
    assert 'Is this action complete?' not in str(receipt)


def test_a_counterfactual_pair_inside_one_partition_is_allowed():
    receipt = audit_question_independence([
        case('Where is the nearest defender?', 'train', 'visual'),
        case('Where is the nearest defender?', 'train', 'visual'),
    ])
    assert receipt['passed']
    assert receipt['semantic_paraphrase_independence_proven'] is False


def test_near_identical_question_wording_across_splits_is_flagged():
    receipt = audit_question_independence([
        case('Report the recorded outcome of the selected pass.', 'train'),
        case('Report the recorded outcome of the selected passes.', 'evaluation'),
    ])
    assert not receipt['passed']
    assert receipt['near_identical_cross_partition_wording_pairs'] == 1


def test_historical_screening_question_cannot_be_training_supervision():
    receipt = audit_question_independence(
        [case('What happens?', 'train')], [case(' WHAT happens? ', 'evaluation')]
    )
    assert not receipt['passed']
    assert receipt['historical_screening_questions_in_training'] == 1


@pytest.mark.parametrize('question', ['', 'PENDING_BEFORE_SOURCE_GROUPING', None])
def test_questions_must_be_available_before_the_independence_gate(question):
    with pytest.raises(ValueError):
        audit_question_independence([case(question, 'train')])
