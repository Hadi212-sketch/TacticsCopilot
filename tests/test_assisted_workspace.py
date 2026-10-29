"""Synthetic product controls. No actual source images or model inference."""
from copy import deepcopy
from hashlib import sha256
import json
import time
import anyio
import pytest
from test_intelligence_workflow import engine, CID
from test_local_web import http_server, request
from tacticscopilot.web import Prototype


class Router:
    def __init__(self,intent='shape'):self.intent=intent;self.calls=[]
    def request(self,operation,question,packet,image_path=None):
        self.calls.append(deepcopy((operation,question,packet,image_path)))
        return {'draft':json.dumps({'intent':self.intent}) if operation=='route' else 'Synthetic untrusted draft.',
                'status':'UNTRUSTED_DRAFT_REVIEW_REQUIRED'}


@pytest.mark.parametrize('condition',['B','C'])
def test_evidence_first_route_runs_once_and_keeps_actual_sdk_facts(engine,condition):
    workflow,records=engine;before=deepcopy(records);workflow.model=Router()
    progress=[]
    async def execute():return await workflow.run_assisted(10,CID,'Explain observed T0 shape.',condition,on_progress=progress.append)
    result=anyio.run(execute);data=result.safe()
    assert data['status']=='AVAILABLE_WITH_LIMITATIONS'
    assert data['execution']=='MODEL_ROUTED_HOST_ORCHESTRATED'
    assert data['route']['intent']=='shape' and data['model_calls']==2
    assert len(data['numeric_claims'])==9 and records==before
    assert [r[0] for r in workflow.model.calls]==['route','draft']
    assert bool(workflow.model.calls[-1][-1])==(condition=='C')
    assert all(set(p)=={'action','status','step'} for p in progress)
    assert set({(p['action'],p['step']):p['status'] for p in progress}.values())=={'DONE'}
    assert data['benchmark']=='NOT_ASSESSED' and data['model_quality']=='NOT_QUALIFIED_FOR_INTERFACE_HANDOFF'
    assert all(t['selection']=='DETERMINISTIC' for t in data['trace'][:9])


def test_model_abstention_retains_verified_facts_and_is_not_faked_success(engine):
    workflow,_=engine;workflow.model=Router('abstain')
    data=anyio.run(workflow.run_assisted,10,CID,'Explain T0.','B').safe()
    assert data['status']=='EVIDENCE_READY_AI_UNAVAILABLE'
    assert data['draft'] is None and data['numeric_claims'] and data['route']['intent']=='abstain'


def test_unsupported_guarantee_is_vetoed_without_model_success_credit(engine):
    workflow,_=engine;workflow.model=Router('shape')
    data=anyio.run(workflow.run_assisted,10,CID,'Guarantee that no unseen defender affected T0.','B').safe()
    assert data['unsupported_certainty_veto'] is True and data['draft'] is None
    assert len(workflow.model.calls)==1 and data['numeric_claims']


def test_bad_route_does_not_discard_source_facts(engine):
    workflow,_=engine;workflow.model=Router('invented-route')
    data=anyio.run(workflow.run_assisted,10,CID,'Explain T0.','B').safe()
    assert data['status']=='EVIDENCE_READY_AI_UNAVAILABLE' and data['numeric_claims']
    assert not data['draft']


def test_match_menu_is_source_scoped_and_cached_without_changing_ids():
    class Tools:
        calls=0
        def invoke(self,name,args):
            self.calls+=1
            return {'ok':True,'result':{'matches':[
                {'match_id':10,'stage':{'id':33,'name':'Round of 16'}},
                {'match_id':11,'stage':{'id':1,'name':'Regular Season'}},
                {'match_id':12,'stage':{'id':25,'name':'3rd Place Final'}}], 'next_offset':None}}
    class Workflow:model=None;service=Tools()
    app=Prototype(Workflow())
    try:
        assert [m['match_id'] for m in app.matches()['matches']]==[10]
        assert app.matches()['source_ids_unchanged'] and app.workflow.service.calls==1
    finally:app.close()


def test_completed_sessions_do_not_permanently_disable_the_app(http_server):
    server,app=http_server
    for _ in range(23):
        with app.lock:
            job=app._reserve('synthetic')
            app.jobs[job].update(status='DONE')
    assert len(app.jobs)==20
    app.jobs[job]['status']='RUNNING'
    with pytest.raises(ValueError,match='ONE_LOCAL_JOB'):app._reserve('synthetic')


def test_busy_session_reports_actionable_error_without_private_content(http_server):
    server,app=http_server
    with app.lock:app._reserve('synthetic')
    headers={'Content-Type':'application/json','X-TacticsCopilot-Token':app.token}
    req=dict(match_id=10,candidate_id=CID,question='Explain T0.',condition='A')
    code,_,body=request(server,'POST','/api/analyze',json.dumps(req),headers)
    assert code==400 and json.loads(body)=={'error':'ONE_LOCAL_JOB_AT_A_TIME'}


def test_preview_uses_same_bounded_queue_and_exposes_progress_not_image_bytes(http_server):
    server,app=http_server
    image=b'SYNTHETIC-TEST-IMAGE'
    class Service:
        def invoke(self,name,args):return {'ok':True,'result':{'png_sha256':sha256(image).hexdigest()}}
    app.workflow.service=Service();app.workflow._image=lambda *a:image
    headers={'Content-Type':'application/json','X-TacticsCopilot-Token':app.token}
    code,_,body=request(server,'POST','/api/preview',json.dumps({'match_id':10,'candidate_id':CID}),headers)
    assert code==202;job=json.loads(body)['job_id']
    for _ in range(50):
        data=json.loads(request(server,'GET','/api/jobs/'+job)[2])
        if data['status']=='DONE':break
        time.sleep(.01)
    assert data['status']=='DONE' and data['result']['model_calls']==0
    assert data['progress'][-1]['status']=='DONE' and 'image' not in data


def test_research_administration_is_collapsed_and_inputs_have_real_feedback():
    from tacticscopilot.web import ASSETS
    html=(ASSETS/'index.html').read_text(encoding='utf8')
    js=(ASSETS/'app.js').read_text(encoding='utf8')
    assert '<details id="research-details"' in html and 'A candidate pool is not a benchmark.' not in html
    assert 'AI explanation' not in html.split('<select id="condition">')[1].split('</select>')[0]
    assert "request('/api/matches')" in js and "addEventListener('input',filterMatches)" in js
    assert 'generation!==state.generation' in js and 'e.preventDefault()' in js
    assert 'innerHTML' not in js and 'eval(' not in js
