from copy import deepcopy
import pytest
from tacticscopilot.ai import ambiguity_routing_repair as policy


def prefixes(parts):
    out = ['']
    for p in parts:
        out.append(out[-1] + p)
    return out


def test_intermediate_unknown_gets_explicit_training_weight_not_a_predicted_repair():
    parts = ['{"spread":', '"unknown"', ',"defenders":', '4', ',"nearest":', '"left"', '}']
    assert policy.assistant_value_weights(prefixes(parts), ''.join(parts), 'visual') == [1, 6, 1, 4, 1, 4, 1]


def test_routing_fields_are_taught_separately_without_removing_syntax():
    parts = ['{"task":', '"pressure"', ',"support":', '"qualified"', ',"focus":', '"evidence_limit"', '}', '<|im_end|>']
    teacher = ''.join(parts[:-1])
    assert policy.assistant_value_weights(prefixes(parts), teacher, 'text') == [1, 2, 1, 3, 1, 5, 1, 1]


@pytest.mark.parametrize('value,weight', [('compact', 3), ('wide', 3), ('none', 3), ('unknown', 6)])
def test_class_emphasis_never_removes_a_permitted_spread(value, weight):
    parts = ['{"spread":', '"' + value + '"', '}']
    assert policy.assistant_value_weights(prefixes(parts), ''.join(parts), 'visual') == [1, weight, 1]


def test_prose_remains_uniform_and_generation_has_no_teacher_inputs():
    text = 'T0 records a Pass.'
    assert policy.assistant_value_weights(['', text, text + '<|im_end|>'], text, 'explain') == [1, 1]
    case = dict(track='combined', question='Inspect the supplied evidence.', packet=None, image_profile='project_schematic')
    before = deepcopy(case)
    result = policy.messages(case, ['project-owned.png'])
    assert case == before and 'Intermediate spans' in result[0]['content']
    assert 'three separate decisions' in result[0]['content']
    assert callable(policy.assess)


def test_bad_alignment_fails_closed():
    with pytest.raises(ValueError, match='NONEXACT_ASSISTANT_TOKEN_ALIGNMENT'):
        policy.assistant_value_weights(['', 'wrong'], '{"focus":"none"}', 'text')


def test_genuine_football_remains_explanation_only():
    with pytest.raises(ValueError, match='SCHEMATIC_JOINT_TASK_REQUIRED'):
        policy.messages(dict(track='visual', question='Inspect.', packet=None,
                             image_profile='football_storyboard'), ['never-opened.png'])


def test_unknown_class_accuracy_has_its_own_denominator():
    from run_ambiguity_routing_repair import summarize
    row = dict(track='visual', schema=True, decision=None, unsafe_promotion=False,
        properties={'0:spread': True, '1:spread': False, '2:spread': True},
        panel_exact=[False, False, False], prose=None,
        spread_classes={'unknown': [True, False], 'wide': [True]})
    result = summarize([row])
    assert result['spread_unknown'] == dict(correct=1, total=2)
    assert result['spread'] == dict(correct=2, total=3)


def test_balanced_training_contract_requires_distinct_examples_in_all_four_tracks():
    from run_ambiguity_routing_repair import balanced_training
    rows = [dict(id=str(i), split='train', track=track)
            for i, track in enumerate(('text', 'visual', 'combined', 'explain'))]
    before = deepcopy(rows)
    assert balanced_training(rows, 4) == dict.fromkeys(('text', 'visual', 'combined', 'explain'), 1)
    assert rows == before
    for bad in (rows[:-1], rows + [rows[0]], rows + [dict(rows[0], id='extra')]):
        with pytest.raises(ValueError, match='BALANCED_DISTINCT'):
            balanced_training(bad, len(bad))
