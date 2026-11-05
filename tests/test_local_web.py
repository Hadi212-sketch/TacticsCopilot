"""Local HTTP safety and job lifecycle; no match retrieval/model inference."""
from hashlib import sha256
from http.client import HTTPConnection
import json
import threading
import time

import pytest
from tacticscopilot.web import Prototype, make_server
from tacticscopilot.integration.workflow import LocalResult
from tacticscopilot.ai.evidence_contracts import canonical

CID='10:1:00000000-0000-4000-8000-000000000002'


class FixtureWorkflow:
    model=None
    async def run(self,mid,cid,question,condition):
        return LocalResult(canonical(dict(status='SYNTHETIC_TEST_ONLY',question=question,condition=condition)),b'SYNTHETIC-NOT-AN-IMAGE')


@pytest.fixture
def http_server():
    app=Prototype(FixtureWorkflow());server=make_server(0,app)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    yield server,app
    server.shutdown();server.server_close();app.close();thread.join(timeout=5)


def request(server,method,path,body=None,headers=None):
    conn=HTTPConnection('127.0.0.1',server.server_port,timeout=5)
    try:
        conn.request(method,path,body,headers or {})
        response=conn.getresponse();return response.status,dict(response.getheaders()),response.read()
    finally:conn.close()


def test_web_assets_are_local_and_model_not_implicitly_enabled(http_server):
    server,app=http_server
    status,headers,body=request(server,'GET','/')
    assert status==200 and b'Match evidence' in body and b'ANALYSIS FLOW' in body
    assert 'frame-ancestors \'none\'' in headers['Content-Security-Policy']
    assert 'no-store'==headers['Cache-Control']
    assert b'<script src="http' not in body and b'cdn' not in body.lower()
    css_status,css_headers,css_body=request(server,'GET','/experience.css')
    assert css_status==200 and css_headers['Content-Type']=='text/css; charset=utf-8'
    assert b'.sequence-chart' in css_body and b'prefers-reduced-motion' in css_body
    s=json.loads(request(server,'GET','/api/status')[2])
    assert not s['model_enabled'] and s['benchmark']=='PENDING_INDEPENDENT_LABELS'


@pytest.mark.parametrize('headers',[{'Host':'evil.example'}, {'Origin':'https://evil.example'}, {'Sec-Fetch-Site':'cross-site'}])
def test_cross_origin_requests_rejected(http_server,headers):
    assert request(http_server[0],'GET','/api/status',headers=headers)[0]==403


def test_missing_csrf_and_invalid_body(http_server):
    server,app=http_server
    for _ in range(5):
        assert request(server,'POST','/api/analyze','{}',{'Content-Type':'application/json'})[0]==403
    headers={'Content-Type':'application/json','X-TacticsCopilot-Token':app.token}
    assert request(server,'POST','/api/analyze','{}',headers)[0]==400
    assert request(server,'POST','/api/analyze','{"match_id":1,"match_id":2}',headers)[0]==400


def test_job_polling_and_image_not_in_json(http_server):
    server,app=http_server
    headers={'Content-Type':'application/json','X-TacticsCopilot-Token':app.token}
    req=dict(match_id=10,candidate_id=CID,question='Test <script>never HTML</script>',condition='A')
    status,_,body=request(server,'POST','/api/analyze',json.dumps(req),headers)
    assert status==202
    job=json.loads(body)['job_id']
    for _ in range(30):
        s=json.loads(request(server,'GET','/api/jobs/'+job)[2])
        if s['status']=='DONE':break
        time.sleep(.01)
    assert s['status']=='DONE' and 'image' not in s
    assert s['result']['question']==req['question']
    assert request(server,'GET','/api/images/'+job)[2]==b'SYNTHETIC-NOT-AN-IMAGE'


def test_model_cannot_be_enabled_by_request(http_server):
    server,app=http_server
    req=dict(match_id=10,candidate_id=CID,question='Test',condition='C')
    with pytest.raises(ValueError,match='RESEARCH_MODEL_NOT_ENABLED'):app.start(req)


def test_arbitrary_paths_and_unknown_jobs_not_read(http_server):
    server,_=http_server
    assert request(server,'GET','/../../.env')[0]==404
    assert request(server,'GET','/api/jobs/not-found')[0]==404
    assert request(server,'GET','/api/images/not-found')[0]==404


def test_ui_never_injects_untrusted_source_or_model_html():
    from tacticscopilot.web import ASSETS
    source=(ASSETS/'app.js').read_text(encoding='utf8')
    assert 'innerHTML' not in source and 'eval(' not in source
    assert '.textContent=' in source and 'm.home_team.name' in source
