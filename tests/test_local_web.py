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
    # Inspect actual resource attributes. The inert manifest includes attribution
    # URLs and encoded artwork that can contain unrelated character sequences.
    from html.parser import HTMLParser

    class PageResources(HTMLParser):
        def __init__(self):
            super().__init__()
            self.urls = []

        def handle_starttag(self, tag, attributes):
            values = dict(attributes)
            if tag in {'script', 'img', 'source'} and 'src' in values:
                self.urls.append(values['src'])
            if tag == 'link' and 'href' in values:
                self.urls.append(values['href'])

    resources = PageResources()
    resources.feed(body.decode('utf-8'))
    assert {'/app.js', '/experience.css'} <= set(resources.urls)
    assert all(url.startswith('/') and not url.startswith('//') for url in resources.urls)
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


@pytest.mark.parametrize('prepared,explicit', [(False,False),(True,False),(True,True)])
def test_ai_startup_selects_local_literature_context_without_loading_model(monkeypatch,tmp_path,prepared,explicit):
    import sys
    from tacticscopilot import web
    monkeypatch.setattr(web,'ROOT',tmp_path)
    monkeypatch.setattr(web,'create_demo_football_tools',lambda:object())
    context=tmp_path/'.local_corpus/prototype-literature'
    if prepared:
        context.mkdir(parents=True)
        (context/'relocation-verified.json').write_text('{}',encoding='utf8')
    custom=tmp_path/'explicit-context'
    args=['tacticscopilot.web','--enable-research-model','--model-python','unused-python',
          '--foundation','unused-foundation','--adapter','unused-adapter']
    if explicit:args+=['--corpus-root',str(custom)]
    monkeypatch.setattr(sys,'argv',args)
    captured={}
    class Server:
        def serve_forever(self):raise KeyboardInterrupt
        def server_close(self):pass
    def capture(port,app):
        captured.update(root=app.workflow.corpus_root,enabled=app.status()['model_enabled'],model=app.workflow.model)
        return Server()
    monkeypatch.setattr(web,'make_server',capture)
    web.main()
    assert captured['root']==(custom if explicit else context if prepared else tmp_path).resolve()
    assert captured['enabled'] is True and captured['model'] is None


def test_prepared_context_marker_cannot_bypass_literature_authentication(monkeypatch,tmp_path):
    from tacticscopilot import web
    from tacticscopilot.integration.workflow import FootballWorkflow
    monkeypatch.setattr(web,'ROOT',tmp_path)
    context=tmp_path/'.local_corpus/prototype-literature'
    context.mkdir(parents=True)
    (context/'relocation-verified.json').write_text('{}',encoding='utf8')
    result=FootballWorkflow(service=object(),corpus_root=web.literature_context_root())._literature('defensive transition')
    assert result['status']=='UNAVAILABLE_AUTHENTICATED_CORPUS'
    assert result['citations']==[] and result['passages']==[]
