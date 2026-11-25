from copy import deepcopy
from dataclasses import asdict
from hashlib import sha256
from io import BytesIO
import json

import anyio
from PIL import Image
import pytest

from test_storyboard import inputs
from test_intelligence_workflow import engine, CID
from test_assisted_workspace import Router
from test_local_web import http_server, request
from tacticscopilot import presentation,storyboard
from tacticscopilot.integration.workflow import readable_scope


@pytest.fixture
def renderer_offline(monkeypatch):
    import socket
    def blocked(*args,**kwargs):raise AssertionError('Renderer attempted networking')
    monkeypatch.setattr('requests.sessions.Session.request',blocked)
    monkeypatch.setattr(socket.socket,'connect',blocked)


def test_readable_snapshots_preserve_exact_observations_polygon_and_orientation(inputs,monkeypatch,renderer_offline):
    views,metrics,context=inputs;before=deepcopy(([asdict(v) for v in views],metrics));captured=[]
    original=presentation._figure
    def capture(view,title):
        figure=original(view,title);ax=figure.axes[0]
        figure.canvas.draw();renderer=figure.canvas.get_renderer()
        assert ax.xaxis.label.get_window_extent(renderer).y0>figure.legends[0].get_window_extent(renderer).y1
        captured.append(dict(points={c.get_gid():c.get_offsets().tolist() for c in ax.collections},
            camera=next(p.get_xy().tolist() for p in ax.patches if p.get_gid()=='camera_polygon'),
            xlim=ax.get_xlim(),ylim=ax.get_ylim(),lines=len(ax.lines),texts=[t.get_text() for t in figure.texts]))
        return figure
    monkeypatch.setattr(presentation,'_figure',capture)
    output=presentation.render_snapshots(views,metrics,context=context)
    assert len(output.images)==3 and [p['title'] for p in output.panels]==['Start','Middle','End']
    for i,(image,meta,plot) in enumerate(zip(output.images,output.panels,captured)):
        assert Image.open(BytesIO(image)).size==(1500,1200)
        assert meta['sha256']==sha256(image).hexdigest() and meta['source']['event_uuid']==views[i].event_uuid
        assert plot['points']['player:0']==[[50+i,30]] and plot['points']['player:1']==[[40,20]]
        assert plot['points']['actor_ring:0']==[[50+i,30]] and 'player:7' not in plot['points']
        assert plot['camera']==[[20,10],[90,10],[90,70],[20,70],[20,10]]
        assert plot['xlim']==(0,120) and plot['ylim']==(80,0) and plot['lines']==1
        assert meta['excluded_rows']==1 and meta['coordinate_transform']=='none'
        assert 'PARTIAL VIEW' in plot['texts']
    assert ([asdict(v) for v in views],metrics)==before
    for panel in output.panels:
        payload=panel['spatial_view']
        assert [row['source_row_index'] for row in payload['observed_players']]==list(range(7))
        assert payload['visibility']['camera_polygon']==[[20,10],[90,10],[90,70],[20,70],[20,10]]
        assert payload['excluded_source_rows']==[{'source_row_index':7,'reasons':['OUTSIDE_CAMERA']}]
        assert '101.234567' not in json.dumps(payload) and '45.678912' not in json.dumps(payload)
    assert 'location' in json.dumps(output.panels) and 'camera_polygon' in json.dumps(output.panels)


def test_display_determinism_does_not_change_canonical_research_storyboard(inputs,renderer_offline):
    views,metrics,context=inputs
    canonical=storyboard.render_storyboard(views,metrics,context=context)
    a=presentation.render_snapshots(views,metrics,context=context)
    b=presentation.render_snapshots(views,metrics,context=context)
    assert a==b
    assert storyboard.render_storyboard(views,metrics,context=context)==canonical


@pytest.mark.parametrize('kind',['missing','wrong_unit','wrong_event'])
def test_display_fails_closed_on_unverified_or_mixed_input(inputs,kind,renderer_offline):
    views,metrics,context=inputs
    if kind=='missing':views=views[:2]
    elif kind=='wrong_unit':metrics[0]['metrics']['nearest_observed_defender_distance']['unit']='metres'
    else:metrics[1]['source']['event_uuid']=views[0].event_uuid
    with pytest.raises(storyboard.StoryboardInputError):presentation.render_snapshots(views,metrics,context=context)


def test_host_display_panels_are_bound_to_the_same_source_case(engine):
    workflow,_=engine
    display=workflow._display_panels(10,CID)
    case=workflow._authenticate(10,CID).summary()
    assert [p['source']['event_uuid'] for p in display.panels]==[p['source']['event_uuid'] for p in case['panels']]
    assert [p['source']['index'] for p in display.panels]==[2,3,4]
    assert all(p['export']=='LOCAL_BROWSER_ONLY' and not p['metric_or_benchmark_approval'] for p in display.panels)


def test_readable_panel_names_have_exact_scope_without_changing_question(engine):
    workflow,_=engine;workflow.model=Router('pressure')
    question='Was pressure recorded in the Start snapshot?'
    result=anyio.run(workflow.run_assisted,10,CID,question,'B').safe()
    assert result['question']==question and result['source_analysis']['selected_panels']==['T0']
    assert readable_scope('middle snapshot, end view')=='T1, T2'
    assert readable_scope('the start of the match')=='the start of the match'


def test_browser_image_routes_never_include_binary_arrays_in_job_json(http_server):
    server,app=http_server
    with app.lock:
        job=app._reserve('synthetic');app.jobs[job].update(status='DONE',image=b'CANONICAL',
            display_images=(b'START',b'MIDDLE',b'END'),result={'presentation':[{'title':'Start'}]})
    body=json.loads(request(server,'GET','/api/jobs/'+job)[2])
    assert 'image' not in body and 'display_images' not in body
    assert request(server,'GET','/api/images/'+job)[2]==b'CANONICAL'
    for i,value in enumerate((b'START',b'MIDDLE',b'END')):assert request(server,'GET',f'/api/images/{job}/{i}')[2]==value
    for suffix in ('3','-1','0/extra','../secrets'):
        assert request(server,'GET',f'/api/images/{job}/{suffix}')[0]==404


def test_viewer_labels_and_motion_are_explicitly_a_slideshow():
    from itertools import islice
    from tacticscopilot.web import ASSETS
    with (ASSETS/'index.html').open(encoding='utf8') as page:
        html=''.join(islice(page, 130, 333))
    css=(ASSETS/'style.css').read_text(encoding='utf8')+(ASSETS/'experience.css').read_text(encoding='utf8')
    assert 'StatsBomb event records for this match' in html and 'Time between snapshots' in html
    assert 'No player positions are drawn between captures' in html
    assert 'data-moment="0"' in html and 'data-moment="2"' in html
    assert 'prefers-reduced-motion: reduce' in css and 'snapshot-appear' in css
