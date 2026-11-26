"""Local HTTP safety and job lifecycle, with an opt-in pinned match smoke test."""
from collections import Counter
from hashlib import sha256
from http.client import HTTPConnection
from itertools import dropwhile, takewhile
import json
import os
import threading
import time

import pytest
from tacticscopilot.web import ASSETS, Prototype, make_server
from tacticscopilot.integration.workflow import LocalResult
from tacticscopilot.ai.evidence_contracts import canonical

CID='10:1:00000000-0000-4000-8000-000000000002'
CHRONOLOGICAL_STAGES = [
    (10, 'Group Stage'), (33, 'Round of 16'), (11, 'Quarter-finals'),
    (15, 'Semi-finals'), (26, 'Final'),
]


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


def workspace_markup():
    with (ASSETS/'index.html').open(encoding='utf8') as page:
        workspace=dropwhile(lambda line:'<section id="analysis-workspace"' not in line,page)
        return ''.join(takewhile(lambda line:'<footer>' not in line,workspace))


def _stage_fixture(matches):
    # Keep the first match in its current final so its sequences still load.
    stages = [CHRONOLOGICAL_STAGES[i] for i in (3, 2, 1, 0)]
    for row, (stage_id, name) in zip(matches[1:], stages):
        row['competition_stage'] = dict(id=stage_id, name=name)


def test_world_cup_match_api_has_chronological_stages(http_server, monkeypatch):
    from tacticscopilot.integration.workflow import FootballWorkflow
    from test_mcp_tools import fixture_source, install_source

    server, app = http_server
    records = fixture_source()
    _stage_fixture(records[0])
    install_source(monkeypatch, records)
    app.workflow = FootballWorkflow()
    status, _, body = request(server, 'GET', '/api/matches')
    assert status == 200
    catalogue = json.loads(body)
    assert [(row['id'], row['name']) for row in catalogue['stages']] == CHRONOLOGICAL_STAGES
    assert list(dict.fromkeys(row['stage']['id'] for row in catalogue['matches'])) == [
        stage_id for stage_id, _ in CHRONOLOGICAL_STAGES
    ]


def test_web_assets_are_local_and_model_not_implicitly_enabled(http_server):
    server,app=http_server
    status,headers,body=request(server,'GET','/')
    assert status==200 and b'Match evidence' in body
    for copy in (
        b'Tactical match analysis with StatsBomb 360 data',
        b'How the analysis uses match data and research',
        b'Select a World Cup 2022 match to inspect events and spatial snapshots',
    ):
        assert copy in body
    for slogan in (b'Read the game.', b'A source in.', b'Choose a match. Explore what the data captured.'):
        assert slogan not in body
    pipeline=body.split(b'<section id="pipeline"',1)[1].split(b'</section>',1)[0]
    stages=(
        b'StatsBomb Open Data', b'Python &amp; Shapely Geometry', b'MCP Tool Validation',
        b'BM25 Literature RAG', b'Local VLM (Qwen3-VL-4B + v6 LoRA)',
    )
    positions=[pipeline.index(stage) for stage in stages]
    assert positions==sorted(positions)
    assert pipeline.count(b'class="pipeline-node"')==pipeline.count(b'<svg class="pipeline-icon"')==5
    for old_icon in (b'icon-ai', b'sparkle', '✦'.encode()):
        assert old_icon not in pipeline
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


def test_optional_sequence_and_scope_markup():
    markup = workspace_markup()
    for value in (
        'Choose a sequence (optional)', '90-minute match', '120 minutes with extra time',
        'stoppage time', 'Full match (no sequence)', 'Analyze full match',
        'id="full-match-starters"', 'id="sequence-starters"', 'id="full-match-focus"',
        'The view on the pitch', 'id="starters-toggle"', 'Switch to full match',
    ):
        assert value in markup


def test_frontend_runs_full_match_and_sequence_in_chromium(monkeypatch, tmp_path):
    from pathlib import Path
    import shutil
    import subprocess

    from tacticscopilot import mcp_tools
    from tacticscopilot.demo_tools import DemoFootballTools
    from tacticscopilot.integration.workflow import FootballWorkflow
    from tacticscopilot.match_analytics import build_match_stats
    from tacticscopilot.match_lineups import build_match_lineups
    from test_full_match_qa import ENGLAND_SENEGAL, Model, long_literature
    from test_match_analytics import synthetic_log
    from test_match_lineups import lineup_log
    from test_mcp_tools import fixture_source, install_source
    from test_player_portraits import cache_photo
    from test_selection import event

    browser = next((candidate for candidate in (
        os.getenv('TACTICSCOPILOT_CHROMIUM'), shutil.which('chromium'), shutil.which('google-chrome'),
        r'C:\Program Files\Google\Chrome\Application\chrome.exe',
        r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
    ) if candidate and Path(candidate).is_file()), None)
    node = shutil.which('node')
    if not browser or not node:
        pytest.skip('Chromium and Node.js with WebSocket support are required for the browser test')

    matches, events, frames = fixture_source()
    _stage_fixture(matches)
    matches[0]['home_team']['home_team_name'] = 'Argentina'
    matches[0]['away_team']['away_team_name'] = 'France'
    matches[1]['home_team'] = dict(matches[1]['home_team'], home_team_name='Japan')
    matches[1]['away_team'] = dict(matches[1]['away_team'], away_team_name='Denmark')
    for row, name, second in zip(events, ('Pass', 'Ball Recovery', 'Carry', 'Carry'), (19, 20, 22, 25)):
        row.update(period=2, minute=46, second=second, timestamp=f'00:01:{second:02d}.000')
        row['type']['name'] = name
        row['team']['name'] = 'Argentina' if row['team']['id'] == 7 else 'France'
    card = event(5, 600000, 24, period=2)
    card.update(id='00000000-0000-4000-8000-000000000005', minute=55, second=0,
                type={'id': 24, 'name': 'Bad Behaviour'}, team={'id': 8, 'name': 'France'},
                player={'id': 4, 'name': 'Dayotchanculle Upamecano'},
                bad_behaviour={'card': {'id': 7, 'name': 'Yellow Card'}})
    events.append(card)
    install_source(monkeypatch, (matches, events, frames))
    workflow = FootballWorkflow(private_root=tmp_path)
    def synthetic_literature(question):
        research = long_literature()
        for i, (citation, passage) in enumerate(zip(research['citations'], research['passages'])):
            citation.update(doi=f'10.0000/test-{i}', canonical_url=f'https://example.org/{i}',
                            references=[], semantic_status='REVIEW_REQUIRED', limitations=[],
                            source_warnings=[], rights={'status': 'SYNTHETIC_ONLY'})
            passage['scientific_status'] = 'REVIEW_REQUIRED'
        return research

    monkeypatch.setattr(workflow, '_literature', synthetic_literature)
    class BrowserModel(Model):
        def request(self, operation, question, packet, image_path=None):
            if 'time out' in question:
                raise ValueError('LOCAL_MODEL_TIMEOUT')
            return super().request(operation, question, packet, image_path)

    app = Prototype(workflow, BrowserModel)
    pinned = ASSETS.parents[2] / '.pytest_cache' / 'match-stats' / mcp_tools.REVISION
    files = [pinned / 'matches/43/106.json',
             *(pinned / kind / f'{ENGLAND_SENEGAL}.json' for kind in ('events', 'lineups'))]
    real_lineup = all(path.is_file() for path in files)
    if real_lineup:
        metadata, england_events, england_lineups = [json.loads(path.read_bytes()) for path in files]
        england = next(row for row in metadata if row['match_id'] == ENGLAND_SENEGAL)
        catalogue = app.matches

        def matches_with_england():
            menu = catalogue()
            return dict(menu, matches=[*menu['matches'], DemoFootballTools._match_summary(england)])

        monkeypatch.setattr(app, 'matches', matches_with_england)

    def get_stats(match):
        if real_lineup and match['match_id'] == ENGLAND_SENEGAL:
            return build_match_stats(match, england_events, england_lineups)
        return build_match_stats(match, *synthetic_log(match))

    def get_lineups(match):
        if real_lineup and match['match_id'] == ENGLAND_SENEGAL:
            return build_match_lineups(match, england_events, england_lineups, england)
        return build_match_lineups(match, *lineup_log(match))

    monkeypatch.setattr(app.match_analytics, 'get', get_stats)
    monkeypatch.setattr(app.match_lineups, 'get', get_lineups)
    media_root = tmp_path / 'media'
    portrait_root = tmp_path / 'portraits'
    cache_photo(portrait_root)
    server = make_server(0, app, media_root=media_root, portrait_root=portrait_root)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        result = subprocess.run(
            [node, '--test', '--test-name-pattern=Chromium workspace', str(Path(__file__).with_name('frontend_language.test.cjs'))],
            env={**os.environ, 'TACTICSCOPILOT_TEST_URL': f'http://127.0.0.1:{server.server_port}',
                 'TACTICSCOPILOT_CHROMIUM': browser, 'TACTICSCOPILOT_BROWSER_PROFILE': str(tmp_path/'chromium'),
                 'TACTICSCOPILOT_BROWSER_ENGLAND_LINEUP': '1' if real_lineup else '0'},
            capture_output=True, text=True, encoding='utf-8', timeout=100)
        assert result.returncode == 0, result.stdout + result.stderr
        assert 'pass 1' in result.stdout and 'skipped 0' in result.stdout, result.stdout
    finally:
        server.shutdown()
        server.server_close()
        app.close()
        thread.join(timeout=5)


@pytest.mark.parametrize('mode', ['local', 'embed'])
def test_final_broadcast_gates_and_theater_in_chromium(mode, monkeypatch, tmp_path):
    from functools import lru_cache
    from pathlib import Path
    import shutil
    import subprocess

    from tacticscopilot import demo_data, demo_tools, mcp_tools
    from tacticscopilot.integration.workflow import FootballWorkflow

    browser = next((candidate for candidate in (
        os.getenv('TACTICSCOPILOT_CHROMIUM'), shutil.which('chromium'), shutil.which('google-chrome'),
        r'C:\Program Files\Google\Chrome\Application\chrome.exe',
        r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
    ) if candidate and Path(candidate).is_file()), None)
    node = shutil.which('node')
    ffmpeg = shutil.which('ffmpeg')
    if not browser or not node or (mode == 'local' and not ffmpeg):
        pytest.skip('Chromium, Node.js, and ffmpeg for local media are required')

    pinned = ASSETS.parents[2] / '.pytest_cache' / 'match-stats' / mcp_tools.REVISION
    original_read = mcp_tools._pinned_raw

    @lru_cache(maxsize=16)
    def source(path):
        cached = pinned / path
        return json.loads(cached.read_bytes()) if cached.is_file() else original_read(path)

    service = demo_tools.create_demo_football_tools()
    monkeypatch.setattr(service, '_pinned_match_rows', lambda: source('matches/43/106.json'))
    for module in (mcp_tools, demo_tools):
        monkeypatch.setattr(module, '_pinned_raw', source)
    monkeypatch.setattr(demo_data, 'get_events', lambda mid, **_: [
        dict(row, match_id=mid) for row in source(f'events/{mid}.json')])
    monkeypatch.setattr(demo_data, 'get_frames', lambda mid, **_: [
        dict(row, match_id=mid) for row in source(f'three-sixty/{mid}.json')])
    workflow = FootballWorkflow(service=service, private_root=tmp_path)
    app = Prototype(workflow)
    media_root = tmp_path / 'media'
    media_root.mkdir()
    embed = 'https://example.test/embed/final'
    source_entry = {'embed_url': embed}
    if mode == 'local':
        video = media_root / 'fixture.mp4'
        subprocess.run([ffmpeg, '-hide_banner', '-loglevel', 'error', '-f', 'lavfi',
                        '-i', 'testsrc2=size=96x54:rate=2', '-t', '2400', '-c:v', 'libx264',
                        '-pix_fmt', 'yuv420p', '-preset', 'ultrafast', str(video)], timeout=40, check=True)
        source_entry = {'video_path': video.name}
    manifest = {'3869685': {**source_entry, 'period_offsets_sec': dict.fromkeys('12345', 30)},
                **{mid: {'embed_url': embed, 'period_offsets_sec': {'2': 30}} for mid in ('3869118', '3869117')}}
    (media_root / 'media_manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
    server = make_server(0, app, media_root=media_root, portrait_root=tmp_path / 'portraits')
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        result = subprocess.run(
            [node, '--test', '--test-name-pattern=Chromium Final broadcast',
             str(Path(__file__).with_name('frontend_language.test.cjs'))],
            env={**os.environ, 'TACTICSCOPILOT_TEST_URL': f'http://127.0.0.1:{server.server_port}',
                 'TACTICSCOPILOT_CHROMIUM': browser, 'TACTICSCOPILOT_BROWSER_PROFILE': str(tmp_path / 'chromium'),
                 'TACTICSCOPILOT_BROADCAST_MODE': mode},
            capture_output=True, text=True, encoding='utf-8', timeout=145)
        assert result.returncode == 0, result.stdout + result.stderr
        assert 'pass 1' in result.stdout and 'skipped 0' in result.stdout, result.stdout
    finally:
        server.shutdown()
        server.server_close()
        app.close()
        thread.join(timeout=5)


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


def test_job_research_excerpts_are_short_and_joined_by_chunk_id(http_server,monkeypatch):
    server,app=http_server
    citations=[dict(title='Same paper',chunk_id=chunk) for chunk in ('a','b')]
    result=LocalResult(canonical(dict(literature=dict(status='MATCH',citations=citations))),
        browser_passages=(
            dict(chunk_id='b',text='Second passage has different evidence.',truncated=False),
            dict(chunk_id='a',text='First passage\n describes the sample. '*12,truncated=True),
            dict(chunk_id='unmatched',text='This excerpt has no citation.',truncated=False),
        ))
    async def run(*args):return result
    monkeypatch.setattr(app.workflow,'run',run)
    headers={'Content-Type':'application/json','X-TacticsCopilot-Token':app.token}
    req=dict(match_id=10,candidate_id=CID,question='Test research context',condition='A')
    status,_,body=request(server,'POST','/api/analyze',json.dumps(req),headers)
    assert status==202
    job=json.loads(body)['job_id']
    for _ in range(30):
        state=json.loads(request(server,'GET','/api/jobs/'+job)[2])
        if state['status']=='DONE':break
        time.sleep(.01)
    assert state['status']=='DONE'
    literature=state['result']['literature']
    first,second=literature['citations']
    assert (first['chunk_id'],second['chunk_id'])==('a','b')
    assert first['excerpt'].startswith('First passage describes the sample.')
    assert first['excerpt'].endswith('…') and len(first['excerpt'])<=241
    assert second['excerpt']=='Second passage has different evidence.'
    assert 'passages' not in literature and 'unmatched' not in str(literature)
    assert result.safe()['literature']['citations']==citations


def test_arbitrary_paths_and_unknown_jobs_not_read(http_server):
    server,_=http_server
    assert request(server,'GET','/../../.env')[0]==404
    assert request(server,'GET','/api/jobs/not-found')[0]==404
    assert request(server,'GET','/api/images/not-found')[0]==404


@pytest.mark.skipif(os.getenv('TACTICSCOPILOT_REAL_MOMENTS_SMOKE') != '1',
                    reason='Opt-in smoke test warms the cache from pinned StatsBomb Open Data')
def test_world_cup_final_moments_use_one_cached_event_per_row(http_server, monkeypatch):
    from tacticscopilot.demo_tools import create_demo_football_tools

    server, app = http_server
    service = app.workflow.service = create_demo_football_tools()
    match_id = 3869685
    entry = service._load(match_id)
    assert service._cache[match_id] is entry

    def block_network(*args, **kwargs):
        raise AssertionError('The browser should use the warmed match cache')

    headers = {'Content-Type': 'application/json', 'X-TacticsCopilot-Token': app.token}
    with monkeypatch.context() as offline:
        offline.setattr('requests.sessions.Session.request', block_network)
        rows, offset = [], 0
        while offset is not None:
            body = json.dumps({'match_id': match_id, 'offset': offset})
            status, _, raw = request(server, 'POST', '/api/moments', body, headers)
            assert status == 200
            page = json.loads(raw)
            rows.extend(page['moments'])
            offset = page['next_offset']

    assert len(rows) == len({m['event_uuid'] for m in rows}) == page['total']
    assert page['counts'] == Counter(cat for m in rows for cat in m['categories'])
    assert {cat: page['counts'][cat] for cat in ('offside', 'foul', 'free_kick', 'corner')} == {
        'offside': 8, 'foul': 48, 'free_kick': 51, 'corner': 11}
    assert any(entry['by_event'][m['event_uuid']]['type']['name'] == 'Offside'
               for m in rows if 'offside' in m['categories'])
    assert any('Inswinging' in m['detail'] for m in rows if 'corner' in m['categories'])
    assert any('from a pass by' in m['detail'] for m in rows if 'offside' in m['categories'])
    for moment in rows:
        source = entry['by_event'][moment['event_uuid']]
        assert moment['period'] == source['period'] and moment['timestamp'] == source['timestamp']
        assert (moment['clock']['minute'], moment['clock']['second']) == (source['minute'], source['second'])
        assert moment['frame_available'] == (moment['event_uuid'] in entry['by_frame'])

    # Exercise the same event-preview endpoint the detail card opens.
    sample = next(m for m in rows if m['frame_available'] and 'corner' in m['categories'])
    body = json.dumps({'match_id': match_id, 'event_uuid': sample['event_uuid']})
    status, _, raw = request(server, 'POST', '/api/moment-preview', body, headers)
    assert status == 202
    job = json.loads(raw)['job_id']
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        record = json.loads(request(server, 'GET', '/api/jobs/' + job)[2])
        if record['status'] != 'RUNNING':
            break
        time.sleep(.1)
    assert record['status'] == 'DONE' and record['result']['image_available']
    assert record['result']['provenance']['source']['event_uuid'] == sample['event_uuid']


def test_ui_never_injects_untrusted_source_or_model_html():
    from tacticscopilot.web import ASSETS
    source=(ASSETS/'app.js').read_text(encoding='utf8')
    assert 'innerHTML' not in source and 'eval(' not in source
    assert '.textContent=' in source and 'match.home_team.name' in source
    assert "element('h3',title,'case-title')" in source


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
