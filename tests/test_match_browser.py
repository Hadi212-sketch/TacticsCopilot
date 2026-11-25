"""Independently specified synthetic incident/clock projections; offline only."""
from copy import deepcopy
import json

import pytest

from tacticscopilot.match_browser import MatchBrowser, build_overview, source_clock
from tacticscopilot.mcp_tools import FootballTools, ToolFailure, TOOL_NAMES
from tacticscopilot.mcp_server import SCHEMAS
from test_mcp_tools import fixture_source, install_source
from test_local_web import http_server, request
from test_intelligence_workflow import engine, CID
from test_assisted_workspace import Router
import anyio
import time


@pytest.fixture(autouse=True)
def no_source_download(monkeypatch):
    def blocked(*args, **kwargs):raise AssertionError('Offline fixture attempted source download')
    monkeypatch.setattr('requests.sessions.Session.request', blocked)


def event(index, kind, *, period=2, minute=47, second=43, **fields):
    return dict(id=f'00000000-0000-4000-8000-{index:012d}', match_id=10,
        index=index, type=kind, period=period, minute=minute, second=second,
        timestamp='00:02:43.564', team={'id':1,'name':'Synthetic team'}, **fields)


def shot(index, outcome=97, name='Goal', shot_type=87, type_name='Open Play', **fields):
    return event(index, {'id':16,'name':'Shot'}, shot={'outcome':{'id':outcome,'name':name},
        'type':{'id':shot_type,'name':type_name}}, **fields)


def overview(events, frames=(), candidates=()):
    return build_overview(10, events, frames, candidates)


def test_match_clock_uses_source_fields_not_period_timestamp():
    assert source_clock(event(1,{}))['label']=='47:43'
    assert source_clock(event(1,{},period=4,minute=117,second=5))['label']=='117:05'
    assert source_clock(event(1,{},period=1,minute=45,second=36))['label']=='45:36'
    clock=source_clock(event(1,{},period=5,minute=121,second=2))
    assert clock['label'] is None and clock['period_label']=='Penalty shootout'


@pytest.mark.parametrize('key,value',[('minute',None),('minute',True),('minute',-1),('second',60),('second','43')])
def test_missing_or_invalid_clock_is_explicit_not_guessed(key,value):
    e=event(1,{});e[key]=value
    assert source_clock(e)['label'] is None and source_clock(e)['basis']=='PERIOD_LOCAL_TIMESTAMP'


def test_catalogue_keeps_core_moments_and_lists_ordinary_fouls():
    events=[shot(1),shot(2,shot_type=88,type_name='Penalty'),
        shot(3,outcome=100,name='Saved',shot_type=88,type_name='Penalty'),
        shot(4,shot_type=88,type_name='Penalty',period=5),
        event(5,{'id':22,'name':'Foul Committed'},foul_committed={'penalty':True}),
        event(6,{'id':21,'name':'Foul Won'},foul_won={'penalty':True}),
        event(7,{'id':22,'name':'Foul Committed'},foul_committed={'advantage':True}),
        event(8,{'id':20,'name':'Own Goal Against'}),
        event(9,{'id':25,'name':'Own Goal For'}),
        event(10,{'id':22,'name':'Foul Committed'},player={'id':55,'name':'Yellow Player'},
              foul_committed={'card':{'id':7,'name':'Yellow Card'}}),
        event(11,{'id':24,'name':'Bad Behaviour'},player={'id':56,'name':'Red Player'},
              bad_behaviour={'card':{'id':5,'name':'Red Card'}})]
    out=overview(events)
    assert out['counts']=={'goal':3,'penalty':3,'card':2,'shootout':1,'foul':3}
    assert len(out['moments'])==9
    assert [m['player']['name'] for m in out['moments'] if 'card' in m['categories']]==['Yellow Player','Red Player']
    assert next(m for m in out['moments'] if m['index']==8)['title']=='Own goal against this team'
    assert all(m['benchmark_eligibility']=='NOT_ASSESSED' for m in out['moments'])


@pytest.mark.parametrize('change',[{'outcome':{'id':97,'name':'Saved'}},
    {'outcome':{'id':999,'name':'Goal'}},{'outcome':None},{'type':{'id':88,'name':'Open Play'}}])
def test_contradictory_shot_mapping_does_not_manufacture_goal_or_penalty(change):
    e=shot(1);e['shot'].update(change);out=overview([e])
    assert out['moments']==[] and out['diagnostics']=={'SHOT_CLASSIFICATION_UNAVAILABLE':1}


@pytest.mark.parametrize('value',[None,'true',1])
def test_null_or_malformed_foul_flags_do_not_silently_qualify(value):
    e=event(1,{'id':22,'name':'Foul Committed'},foul_committed={'penalty':value})
    assert overview([e])['diagnostics']=={'FOUL_CLASSIFICATION_UNAVAILABLE':1}


def test_missing_false_and_true_foul_flags_remain_distinguishable():
    out=overview([event(1,{'id':22,'name':'Foul Committed'}),
        event(2,{'id':22,'name':'Foul Committed'},foul_committed={'penalty':False}),
        event(3,{'id':22,'name':'Foul Committed'},foul_committed={'penalty':True})])
    assert out['counts']=={'foul':3,'penalty':1}
    assert [m['index'] for m in out['moments'] if 'penalty' in m['categories']]==[3]


@pytest.mark.parametrize('card',[{'id':5,'name':'Yellow Card'},{'id':7,'name':'Red Card'},
    {'id':999,'name':'Red Card'},{'id':7,'name':'Red Card'}])
def test_unverified_card_id_name_pairs_are_not_mislabeled(card):
    result=overview([event(1,{'id':22,'name':'Foul Committed'},foul_committed={'card':card})])
    assert result['moments'][0]['categories']==['foul']
    assert result['diagnostics']=={'CARD_CLASSIFICATION_UNAVAILABLE':1}


def test_verified_red_and_yellow_card_pairs_are_classified_by_source_enum():
    out=overview([
        event(1,{'id':22,'name':'Foul Committed'},foul_committed={'card':{'id':7,'name':'Yellow Card'}}),
        event(2,{'id':24,'name':'Bad Behaviour'},bad_behaviour={'card':{'id':5,'name':'Red Card'}})])
    assert [(m['title'],m['categories']) for m in out['moments']]==[
        ('Yellow Card',['foul','card']),('Red Card',['card'])]


def test_projection_is_deterministic_immutable_coordinate_free_and_source_scoped():
    es=[shot(1),shot(2)];es[0]['location']=[12.345,67.89]
    frames=[{'event_uuid':es[0]['id'],'freeze_frame':[{'location':[99,99]}]}]
    cs=[dict(T0=es[0],T1=es[0],T2=es[1])];before=deepcopy((es,frames,cs))
    a=overview(es,frames,cs);assert a==overview(es,frames,cs)
    assert (es,frames,cs)==before
    assert [m['frame_available'] for m in a['moments']]==[True,False]
    assert set(a['candidate_clocks'])=={e['id'] for e in es}
    assert all(s not in json.dumps(a) for s in ('location','freeze_frame','12.345','67.89'))


def test_final_goal_clock_and_player_are_kept_as_source_facts():
    scored=shot(20,period=2,minute=79,second=24,player={'id':7,'name':'Source Scorer'})
    result=overview([scored])['moments'][0]
    assert result['clock']['period_label']=='Second half'
    assert result['clock']['label']=='79:24'
    assert result['player']=={'id':7,'name':'Source Scorer'}


def test_incident_snapshot_endpoint_renders_only_authenticated_source_view(engine):
    from tacticscopilot.web import Prototype
    workflow,_=engine
    case=workflow._authenticate(10,CID)
    uid=case.summary()['panels'][0]['source']['event_uuid']
    app=Prototype(workflow)
    try:
        started=app.moment_preview({'match_id':10,'event_uuid':uid})
        for _ in range(100):
            with app.lock:record=deepcopy(app.jobs[started['job_id']])
            if record['status']!='RUNNING':break
            time.sleep(.1)
        assert record['status']=='DONE' and record['result']['image_available'] is True
        assert record['incident_image'].startswith(b'\x89PNG\r\n\x1a\n')
        assert record['result']['provenance']['source']['event_uuid']==uid
        assert 'coordinates' not in json.dumps(record['result'])
    finally:app.close()


def test_host_only_catalogue_authenticates_pin_and_preserves_mcp_schema(monkeypatch):
    src=fixture_source();install_source(monkeypatch,src)
    original=deepcopy(SCHEMAS);service=MatchBrowser()
    first=service.local_match_moments(10,limit=1)
    assert first['dataset_revision']=='4b73468fc5b0f1950f9f66fada70ad3a4f9327cb'
    assert set(TOOL_NAMES)==set(SCHEMAS) and SCHEMAS==original
    assert not service.service.invoke('local_match_moments',{'match_id':10})['ok']
    for bad in (0,101,True):
        with pytest.raises(ToolFailure):service.local_match_moments(10,limit=bad)
    with pytest.raises(ToolFailure):service.local_match_moments(999)
    changed=deepcopy(src[1]);changed[0]['minute']=99
    monkeypatch.setattr('tacticscopilot.mcp_tools.data.get_events',lambda mid:changed)
    with pytest.raises(ToolFailure,match='SOURCE_INTEGRITY'):MatchBrowser().local_match_moments(10)


def test_browser_catalogue_is_csrf_protected_bounded_metadata(http_server):
    server,app=http_server
    class Service:
        def local_match_moments(self,mid,offset):return {'match_id':mid,'offset':offset,'moments':[]}
    app.match_browser=Service()
    body=json.dumps({'match_id':10,'offset':0})
    assert request(server,'POST','/api/moments',body,{'Content-Type':'application/json'})[0]==403
    headers={'Content-Type':'application/json','X-TacticsCopilot-Token':app.token}
    status,_,raw=request(server,'POST','/api/moments',body,headers)
    assert status==200 and json.loads(raw)=={'match_id':10,'offset':0,'moments':[]}
    assert request(server,'POST','/api/moments','{"match_id":10,"offset":0,"raw":true}',headers)[0]==400


def test_verified_facts_are_available_before_local_ai_generation(engine):
    workflow,_=engine;workflow.model=Router();observed=[]
    def evidence(data):
        assert workflow.model.calls==[]
        assert len(data['numeric_claims'])==9 and data['draft'] is None
        observed.append(deepcopy(data))
    async def run():return await workflow.run_assisted(10,CID,'What can the visible defenders show?','B',on_evidence=evidence)
    result=anyio.run(run).safe()
    assert len(observed)==1 and result['status']=='AVAILABLE_WITH_LIMITATIONS'
    assert observed[0]['numeric_claims']==result['numeric_claims']


def test_web_keeps_partial_facts_separate_from_progress_and_image_bytes(http_server):
    server,app=http_server
    with app.lock:job=app._reserve('synthetic')
    app.publish_evidence(job,{'numeric_claims':[],'draft':None})
    body=json.loads(request(server,'GET','/api/jobs/'+job)[2])
    assert body['status']=='RUNNING' and body['partial_result']=={'numeric_claims':[],'draft':None}
    assert body['progress']==[] and 'image' not in body


def test_closed_worker_reloads_only_for_a_new_explicit_job(http_server):
    _,app=http_server;loads=[]
    class Model:
        def __init__(self,alive):self.alive=alive
        def is_alive(self):return self.alive
        def close(self):pass
    app.workflow.model=Model(False)
    def factory():loads.append('explicit reload');return Model(True)
    app.factory=factory
    job=app._reserve('synthetic')
    assert loads==[]
    app._run(job,dict(match_id=10,candidate_id=CID,question='Synthetic local test',condition='B'))
    assert loads==['explicit reload'] and app.jobs[job]['status']=='DONE'


def test_web_catalogue_shares_exact_trusted_provider_without_subclassing(engine):
    from tacticscopilot.web import Prototype
    from tacticscopilot.integration.football_evidence_adapter import TrustedFootballArtifacts
    workflow,_=engine;app=Prototype(workflow)
    try:
        assert type(app.workflow.service) is FootballTools
        assert app.match_browser is None
        app.moments(10)
        assert app.match_browser.service is app.workflow.service
        source=TrustedFootballArtifacts(app.workflow.service)
        assert source.build(10,candidate_id=CID).safe_summary()['numeric_claims']
        data=anyio.run(workflow.run,10,CID,'Describe the observed T0 measurements.','A').safe()
        assert data['status']=='AVAILABLE_WITH_LIMITATIONS' and len(data['numeric_claims'])==9
    finally:app.close()
