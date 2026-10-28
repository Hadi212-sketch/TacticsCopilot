from evaluate_integrity_continuation import observation_score, position_pairs
from report_integrity_continuation import family_bootstrap


def pair(kind='position_only'):
    return [dict(id='a', source_group='family', track='visual', variant=0,
                 pair_kind=kind, pair_field='nearest'),
            dict(id='b', source_group='family', track='visual', variant=1,
                 pair_kind=kind, pair_field='nearest')]


def row(cid, correct, prediction):
    return dict(id=cid, position_correct=correct, position_prediction=prediction)


def test_changing_an_answer_without_correct_positions_gets_no_pair_credit():
    result = position_pairs(pair(), [row('a', False, 'left'), row('b', False, 'right')])[0]
    assert not result['both_correct']
    assert not result['correct_change_or_no_change']


def test_both_images_and_expected_change_must_be_correct():
    result = position_pairs(pair(), [row('a', True, 'left'), row('b', True, 'right')])[0]
    assert result['both_correct'] and result['correct_change_or_no_change']


def test_no_change_requires_both_correct_even_if_predictions_match():
    result = position_pairs(pair('unchanged'), [row('a', True, 'left'), row('b', False, 'left')])[0]
    assert not result['correct_change_or_no_change']


def test_missing_response_or_incomplete_pair_never_scores_as_correct():
    result = position_pairs(pair(), [row('a', True, 'left')])[0]
    assert not result['both_correct']
    assert position_pairs(pair()[:1], [row('a', True, 'left')]) == []


def test_absent_panel_does_not_earn_credit_for_null_expected_properties():
    expected = {'scene': 'pitch', 'panels': [{'label': 'T0', 'left_count': None, 'right_count': None}]}
    result = observation_score(expected, {'scene': 'pitch', 'panels': []})
    assert result['correct'] == 1
    assert result['total'] == 5
    assert not result['complete']


def test_correct_explicit_null_properties_receive_credit():
    expected = {'scene': 'pitch', 'panels': [{'label': 'T0', 'left_count': None, 'right_count': None}]}
    assert observation_score(expected, expected)['complete']


def test_paired_uncertainty_weights_source_families_not_question_count():
    cases = [dict(id='a', source_group='one'), dict(id='b', source_group='one'),
             dict(id='c', source_group='two')]
    baseline = [dict(id='a', joint=False), dict(id='b', joint=False), dict(id='c', joint=True)]
    candidate = [dict(id='a', joint=True), dict(id='b', joint=True), dict(id='c', joint=False)]
    result = family_bootstrap(cases, baseline, candidate, 'joint', repetitions=200, seed=1)
    assert result['families']==2 and result['estimate']==0
    assert result['human_adjudicated'] is False
