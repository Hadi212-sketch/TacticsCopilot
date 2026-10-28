from copy import deepcopy
import pytest
from tacticscopilot.integration import local_draft_policy as p
from tacticscopilot.ai import balanced_recovery


def test_source_storyboard_has_correct_separate_legend_and_no_pixel_arithmetic():
    case={'track':'explain','question':'Describe the three observations.','packet':{'scope':['T0']},'image_profile':'football_storyboard'}
    before=deepcopy(case);messages=p.messages(case,['invented-local.png'])
    assert case==before
    assert 'Blue marks are actor-team observations; orange marks are opponent observations.' in messages[0]['content']
    assert 'gold ring' in messages[0]['content'] and 'dashed green' in messages[0]['content']
    assert 'no separate ball glyph or movement arrows' in messages[0]['content']
    assert 'not image estimation' in messages[0]['content']
    assert 'requiring independent human review' in messages[0]['content']
    assert 'defenders, attackers' not in messages[0]['content']


def test_schematic_profile_preserves_matched_experiment_prompt_exactly():
    case={'track':'visual','question':'Read only visible marks.','packet':None,'image_profile':'project_schematic'}
    assert p.messages(case,['invented-local.png'])==balanced_recovery.messages(case,['invented-local.png'])


@pytest.mark.parametrize('track,paths,profile',[
    ('visual',['a.png'],'football_storyboard'),('combined',['a.png'],'football_storyboard'),
    ('explain',[],'football_storyboard'),('visual',['a.png'],None),('visual',['a.png'],'unrecognized')])
def test_missing_or_incompatible_profile_cannot_silently_choose_a_legend(track,paths,profile):
    with pytest.raises(ValueError):p.messages({'track':track,'question':'Read','packet':None,'image_profile':profile},paths)
