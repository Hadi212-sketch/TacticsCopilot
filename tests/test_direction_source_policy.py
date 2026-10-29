from copy import deepcopy
import pytest
from tacticscopilot.ai import direction_source_policy as p
from tacticscopilot.ai.integrity_visuals import coordinate_reference


def test_independently_known_screen_vectors_and_no_actor():
    base=dict(label='T0',actor=[50,50],defenders=[[50,30]],attackers=[],camera='CLOSED',ball=[60,50],segment=None)
    for point,expected in [([50,30],'above'),([50,70],'below'),([30,50],'left'),([70,50],'right')]:
        view=deepcopy(base);view['defenders']=[point]
        assert coordinate_reference(view)['nearest']==expected
    base['show_actor']=False
    assert coordinate_reference(base)['nearest']=='unknown'


def test_policy_changes_prompt_not_records_or_answers():
    case=dict(track='text',question='Explain the absent source field.',packet=None,scene_id=None)
    original=deepcopy(case)
    result=p.messages(case,[])
    assert case==original
    assert p.SOURCE in result[0]['content'] and p.NEAREST not in result[0]['content']
    assert 'expected' not in result[-1]['content'] and 'answer_key' not in result[-1]['content']


def test_direction_prompt_is_schematic_only():
    case=dict(track='visual',question='Describe the panel.',packet=None,scene_id='synthetic',image_profile='project_schematic')
    result=p.messages(case,['C:/synthetic.png'])
    assert p.NEAREST in result[0]['content']
    with pytest.raises(ValueError):p.messages(dict(case,image_profile='football_storyboard'),['C:/synthetic.png'])
