from copy import deepcopy
import pytest
from tacticscopilot.ai import integrity_visuals as v


def panel():
    return dict(label='T0',actor=[45,45],ball=[54,54],defenders=[[62,45],[15,75],[84,82]],attackers=[[15,15]],camera='CLOSED',segment=None)


@pytest.mark.parametrize('camera,expected',[('CLOSED','closed'),('PARTIAL','open'),('ABSENT','none'),('OCCLUDED','unknown')])
def test_camera_source_is_not_automatically_visible_outline(camera,expected):
    p=panel();p['camera']=camera
    if camera=='OCCLUDED':p['occluder']=[0,30,7,55]
    im,boxes=v.render_panels([p]);r=v.raster_reference(im,boxes[0],'T0')
    assert r['boundary']==expected and v.coordinate_reference(p)['boundary']==expected


def test_near_tie_or_diagonal_is_unknown_without_removing_the_case():
    p=panel();p['defenders']=[[62,45],[28,45]]
    im,boxes=v.render_panels([p]);assert v.coordinate_reference(p)['nearest']=='unknown'
    assert v.raster_reference(im,boxes[0],'T0')['nearest']=='unknown'


@pytest.mark.parametrize('mode',range(5))
def test_actual_position_pairs_survive_independent_raster_checks(mode):
    pair,receipt=v.sample_pair(24113+mode,mode)
    a,b=pair[0][0],pair[1][0]
    assert len(a['defenders'])==len(b['defenders'])
    assert all(a[k]==b[k]for k in('actor','ball','attackers','camera','segment'))
    for p in(a,b):
        image,boxes=v.render_panels([p]);assert v.raster_reference(image,boxes[0],'T0')==v.coordinate_reference(p)
    key=('nearest','route','spread','distance_band','nearest')[mode]
    assert (v.coordinate_reference(a)[key]==v.coordinate_reference(b)[key])==(mode==4)


def test_source_actor_location_is_not_an_image_observation_when_marker_missing():
    p=panel();p.update(show_actor=False,show_ball=False)
    im,boxes=v.render_panels([p]);r=v.raster_reference(im,boxes[0],'T0')
    assert r['actor']==r['ball']=='no' and r['nearest']=='unknown'


@pytest.mark.parametrize('layout',['row','column','grid'])
def test_multi_panel_geometry_and_native_patch_divisibility(layout):
    ps=[dict(panel(),label='T'+str(i))for i in range(3)]
    im,boxes=v.render_panels(ps,layout)
    assert im.width%28==im.height%28==0
    assert len(boxes)==3
    for p,box in zip(ps,boxes):assert v.raster_reference(im,box,p['label'])==v.coordinate_reference(p)
