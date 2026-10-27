import pytest
from tacticscopilot.ai import integrity_data as d


def test_source_frame_and_possession_are_not_inferred_from_selection_index():
    panel=dict(label='T2',actor=[20,20],ball=[28,28],defenders=[[40,40]],attackers=[],segment=None,camera='ABSENT')
    s=d.source_from_panel('event','observation',panel,'Shot','FALSE','Saved')
    s['frame']='unavailable';s['possession']=27
    packet=d.permitted_packet({'observation':s},['observation'])
    assert packet['events'][0]['frame']=='unavailable' and packet['events'][0]['possession']==27
    assert packet['events'][0]['location']==[20,20]


def test_recorded_recipient_is_preserved_as_input_not_only_an_availability_flag():
    panel=dict(label='T0',actor=[20,20],ball=[28,28],defenders=[],attackers=[],segment=None,camera='ABSENT')
    s=d.source_from_panel('event','observation',panel,'Pass','NOT_RECORDED','Complete')
    s['recorded_recipient']='project-owned-recorded-recipient'
    assert d.permitted_packet({'observation':s},['observation'],recipient=True)['events'][0]['recorded_recipient']==s['recorded_recipient']


def test_safety_allocation_cannot_hide_missing_categories_behind_track_counts():
    components={str(i):[str(i)]for i in range(24)};categories={str(i):i%8 for i in range(24)}
    split=d.allocate_safety_components(components,categories)
    assert [len(split[s])for s in('train','development','evaluation')]==[12,4,8]
    assert {categories[k]for k in split['evaluation']}==set(range(8))
    assert len({k for ids in split.values()for k in ids})==24
    with pytest.raises(ValueError,match='EIGHT_SAFETY'):d.allocate_safety_components(components,{str(i):i%6 for i in range(24)})


def test_whole_component_allocation_preserves_all_critical_features():
    groups={str(i):['example-'+str(i)]for i in range(25)}
    metadata={str(i):{'mode':i%5,'action':'Pass'if i%5==1 else('Pass','Carry','Shot','Ball Receipt')[i%4]}for i in range(25)}
    allocated,receipt=d.allocate_main_components(groups,metadata)
    assert [len(allocated[s])for s in('train','development','evaluation')]==[12,5,8]
    assert len({k for ids in allocated.values()for k in ids})==25
    for ids in allocated.values():
        assert {metadata[k]['mode']for k in ids}==set(range(5))
        assert {metadata[k]['action']for k in ids}=={'Pass','Carry','Shot','Ball Receipt'}
    assert not receipt['model_results_consulted']


def test_inadequate_features_cannot_be_relabelled_or_split_to_fill_quotas():
    groups={str(i):[str(i)]for i in range(25)}
    metadata={str(i):{'mode':i%5,'action':'Pass'}for i in range(25)}
    with pytest.raises(ValueError,match='INSUFFICIENT'):d.allocate_main_components(groups,metadata)
    with pytest.raises(ValueError,match='COUNT'):d.allocate_main_components({},metadata)
