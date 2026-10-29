"""Independently specified token spans and prompt boundaries; no model calls."""
from copy import deepcopy
import pytest

from tacticscopilot.ai import panel_consistency_repair as policy


def prefixes(parts):
    out = ['']
    for part in parts:
        out.append(out[-1] + part)
    return out


def test_known_value_tokens_receive_weights_without_masking_other_tokens():
    parts = ['{"defenders":', '10', ',"spread":"unknown"', ',"nearest":"right"', '}', '<|im_end|>']
    teacher = ''.join(parts[:-1])
    assert policy.assistant_value_weights(prefixes(parts), teacher, 'visual') == [1., 6., 6., 4., 1., 1.]


def test_indivisible_token_uses_maximum_for_overlapping_values():
    text = '{"defenders":3,"nearest":"below","spread":"compact"}'
    assert policy.assistant_value_weights(['', text, text + '<|im_end|>'], text, 'combined') == [6., 1.]


def test_false_zero_and_unknown_are_teacher_values_not_silently_removed():
    parts = ['{"defenders":', '0', ',"spread":', '"none"', ',"nearest":', '"unknown"', '}']
    assert policy.assistant_value_weights(prefixes(parts), ''.join(parts), 'visual') == [1., 6., 1., 6., 1., 4., 1.]


@pytest.mark.parametrize('track', ['text', 'explain'])
def test_nonvisual_rehearsal_keeps_original_uniform_loss(track):
    text = '{"spread":"wide"}'
    assert policy.assistant_value_weights(['', text, text + '\n'], text, track) == [1., 1.]


@pytest.mark.parametrize('values,teacher', [
    (['not-empty', 'abc'], 'abc'),
    (['', 'wrong'], 'correct'),
    (['', 'ab', 'ac'], 'ac'),
    ([''], 'teacher'),
    (['', None], 'teacher'),
    (['', 'teacher'], ''),
])
def test_alignment_mismatch_fails_before_training(values, teacher):
    with pytest.raises(ValueError, match='NONEXACT_ASSISTANT_TOKEN_ALIGNMENT'):
        policy.assistant_value_weights(values, teacher, 'visual')


def test_missing_values_and_unknown_track_fail_safely():
    with pytest.raises(ValueError, match='NO_JOINT_TEACHER_VALUES'):
        policy.assistant_value_weights(['', '{}'], '{}', 'visual')
    with pytest.raises(ValueError, match='UNKNOWN_WEIGHT_TRACK'):
        policy.assistant_value_weights(['', '{}'], '{}', 'training')


def test_prompt_reinforces_joint_rules_without_targets_or_input_mutation():
    case = dict(track='visual', question='Describe the pictured panel.', packet=None)
    before = deepcopy(case)
    out = policy.messages(case, ['project-owned.png'])
    assert case == before
    assert 'legend symbol below the pitch is not a player' in out[0]['content']
    assert 'Otherwise spread is unknown' in out[0]['content']
    assert 'expected' not in out[0]['content'].lower()


def test_genuine_profile_cannot_be_treated_as_the_schematic_joint_task():
    with pytest.raises(ValueError, match='SCHEMATIC_JOINT_TASK_REQUIRED'):
        policy.messages(dict(track='visual', question='Inspect.', packet=None,
                             image_profile='football_storyboard'), ['not-opened.png'])
