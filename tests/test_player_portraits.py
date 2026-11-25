"""Offline HTTP, Wikimedia parsing and Chromium portrait regressions."""

from contextlib import contextmanager
from http.client import HTTPConnection
from io import BytesIO
import json
import os
from pathlib import Path
from queue import Queue
import shutil
import subprocess
from threading import Thread
from types import SimpleNamespace

from PIL import Image
import pytest

from tacticscopilot import player_portraits as portraits
from tacticscopilot import web


def test_normalization_and_nickname_priority():
    assert portraits.normalize_name('  Kylian Mbappé-Lottin  ') == 'kylian mbappe lottin'
    assert portraits.normalize_name('MARCÓS JAVIER ACUÑA') == 'marcos javier acuna'
    assert portraits.name_candidates('Dayotchanculle Upamecano', 'Dayot Upamecano') == (
        'Dayot Upamecano', 'Dayotchanculle Upamecano')
    assert portraits.name_candidates('Kylian Mbappé Lottin') == ('Kylian Mbappé', 'Kylian Mbappé Lottin')
    assert portraits.name_candidates('Philip Foden', 'Lineup nickname')[0] == 'Lineup nickname'


def test_biography_requires_player_identity_and_country():
    player = dict(name='Philip Foden', nickname='Phil Foden', team='England')
    page = dict(ns=0, title='Phil Foden', terms={'description': ['English footballer (born 2000)']})
    assert portraits.biography_matches(page, player)
    assert not portraits.biography_matches({**page, 'title': 'Phil Foden (village)', 'terms': {}}, player)
    assert not portraits.biography_matches({**page, 'terms': {'description': ['Canadian soccer player']}}, player)
    assert not portraits.biography_matches({**page, 'terms': {'description': ['English electronic musician']}}, player)


def test_squad_fallback_resolves_shirt_number_and_linked_language():
    name = 'Martin Hongla Yma II'
    squad = ('== Group G ==\n=== Cameroon ===\n'
             '{{nat fs g player|no=18|pos=MF|name=[[Martin Hongla]]|club=...}}\n'
             '=== Serbia ===\n{{nat fs g player|no=18|pos=DF|name=[[Other Player]]|club=...}}\n')

    class MockWiki:
        def get(self, url, **kwargs):
            assert kwargs['params']['page'] == '2022 FIFA World Cup squads'
            return SimpleNamespace(ok=True, json=lambda: {'parse': {'wikitext': squad}})

        def query(self, host, **params):
            if host == 'en.wikipedia.org':
                assert params['titles'] == 'Martin Hongla'
                return {'pages': [{'title': 'Martin Hongla', 'terms': {'description': ['Cameroonian footballer']},
                                   'langlinks': [{'lang': 'fr', 'title': 'Martin Hongla'}]}]}
            assert host == 'fr.wikipedia.org'
            return {'pages': [{'title': 'Martin Hongla', 'pageimage': 'Hongla portrait.jpg'}]}

    assert portraits.tournament_leads(MockWiki(), {
        name: {'name': name, 'team': 'Cameroon', 'jersey_number': 18},
    }) == {name: ('File:Hongla portrait.jpg', 'Martin Hongla')}


def image_info(license='CC BY-SA 4.0', non_free=''):
    return {'mime': 'image/jpeg', 'descriptionurl': 'https://commons.wikimedia.org/wiki/File:Player.jpg',
            'thumburl': 'https://upload.wikimedia.org/wikipedia/commons/thumb/Player.jpg/250px-Player.jpg',
            'extmetadata': {key: {'value': value} for key, value in (
                ('LicenseShortName', license), ('NonFree', non_free), ('Artist', '<a>Photo author</a>'))}}


@pytest.mark.parametrize('title,license,non_free', [
    ('File:Player.jpg', 'Fair use', ''),
    ('File:Player.jpg', 'CC BY-SA 4.0', 'True'),
    ('File:Player.svg', 'CC BY-SA 4.0', ''),
    ('File:Flag of France.jpg', 'CC BY-SA 4.0', ''),
    ('File:Football player silhouette.png', 'CC BY-SA 4.0', ''),
])
def test_commons_parser_rejects_non_free_or_non_portraits(title, license, non_free):
    class MockWiki:
        def query(self, host, **params):
            assert host == portraits.COMMONS
            assert 'NonFree' in params['iiextmetadatafilter']
            return {'pages': [{'title': title, 'imageinfo': [image_info(license, non_free)]}]}

    assert portraits.commons_info(MockWiki(), [title]) == {}


def test_commons_tiff_must_have_a_supported_raster_thumbnail():
    info = {**image_info(), 'mime': 'image/tiff'}
    assert portraits.licensed_photo('File:Player.tif', info) is None
    assert portraits.licensed_photo('File:Player.tif', {**info, 'thumbmime': 'image/png'})


def jpeg():
    output = BytesIO()
    Image.new('RGB', (260, 320), 'navy').save(output, 'JPEG')
    return output.getvalue()


def test_sync_records_credit_and_skips_cached_portrait(tmp_path):
    name = 'Dayotchanculle Upamecano'

    class MockWiki:
        calls = 0

        def query(self, host, **params):
            self.calls += 1
            if host == portraits.COMMONS:
                return {'pages': [{'title': 'File:Player.jpg', 'imageinfo': [image_info()]}]}
            assert 'Dayot Upamecano' in params['titles']
            return {'pages': [{'ns': 0, 'title': 'Dayot Upamecano', 'pageimage': 'Player.jpg',
                               'terms': {'description': ['French footballer']}}]}

        def get(self, url):
            self.calls += 1
            return SimpleNamespace(ok=True, content=jpeg())

    wiki = MockWiki()
    players = {name: {'name': name, 'nickname': 'Dayot Upamecano', 'team': 'France', 'embedded': False}}
    assert not portraits.fetch_missing_portraits(players, tmp_path, wiki=wiki)
    data = portraits.read_manifest(tmp_path)
    record = data[name]
    assert data[portraits.normalize_name(name)] == record
    assert record['attribution'] == 'Photo author'
    assert record['wikipedia_title'] == 'Dayot Upamecano'
    assert record['license'] == 'CC BY-SA 4.0'
    assert record['source_url'].startswith('https://commons.wikimedia.org/')
    assert record['fetched_at']
    with Image.open(tmp_path / record['file']) as image:
        assert image.width == 240
    calls = wiki.calls
    assert not portraits.fetch_missing_portraits(players, tmp_path, wiki=wiki)
    assert wiki.calls == calls


def test_wikimedia_user_agent_and_retry_after(monkeypatch):
    wiki = portraits.Wikimedia()
    sleeps = []
    monkeypatch.setattr(portraits.time, 'monotonic', lambda: 100)
    monkeypatch.setattr(portraits.time, 'sleep', sleeps.append)
    responses = iter([SimpleNamespace(status_code=429, headers={'Retry-After': '17'}),
                      SimpleNamespace(status_code=200)])
    monkeypatch.setattr(wiki.session, 'get', lambda *args, **kwargs: next(responses))
    assert 'TacticsCopilot/1.0' in wiki.session.headers['User-Agent']
    assert wiki.get('https://commons.wikimedia.org/').status_code == 200
    assert sleeps == [0, 17]


@contextmanager
def server(root, extra_routes=None, browser_result=None):
    app = SimpleNamespace()
    httpd = web.make_server(0, app, portrait_root=root)
    if extra_routes:
        handler = httpd.RequestHandlerClass

        class TestHandler(handler):
            def do_GET(self):
                if self.path in extra_routes:
                    body, content_type = extra_routes[self.path]
                    return self.reply(200, body.encode(), content_type)
                super().do_GET()

            def do_POST(self):
                if self.path == '/test-result' and browser_result is not None:
                    body = self.rfile.read(int(self.headers['Content-Length']))
                    browser_result.put(json.loads(body))
                    return self.reply(200, {})
                super().do_POST()

        httpd.RequestHandlerClass = TestHandler
    thread = Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield httpd.server_port
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join()


def get(port, path):
    connection = HTTPConnection('127.0.0.1', port, timeout=10)
    try:
        connection.request('GET', path)
        reply = connection.getresponse()
        return reply.status, dict(reply.getheaders()), reply.read()
    finally:
        connection.close()


def cache_photo(root, name='Dayotchanculle Upamecano', data=None):
    root.mkdir(parents=True, exist_ok=True)
    (root / 'dayot.jpg').write_bytes(data if data is not None else jpeg())
    manifest = {name: {'file': 'dayot.jpg'}, portraits.normalize_name(name): {'file': 'dayot.jpg'},
                'unsafe': {'file': '../outside.jpg'}, 'missing': {'file': 'missing.webp'}}
    (root / portraits.MANIFEST).write_text(json.dumps(manifest), encoding='utf-8')


def test_http_manifest_and_image(tmp_path, monkeypatch):
    root = tmp_path / 'portraits'
    monkeypatch.setenv(portraits.ENV_ROOT, str(root))
    with server(None) as port:
        assert get(port, '/api/media/portraits/manifest')[2] == b'{}'
        cache_photo(root)
        status, _, body = get(port, '/api/media/portraits/manifest')
        assert status == 200
        assert json.loads(body) == {'dayotchanculle upamecano': '/api/media/portrait/dayot.jpg'}
        status, headers, body = get(port, '/api/media/portrait/dayot.jpg')
        assert status == 200 and body == jpeg()
        assert headers['Content-Type'] == 'image/jpeg'
        assert headers['Cache-Control'] == 'public, max-age=86400'
        assert get(port, '/api/media/portrait/missing.jpg')[0] == 404


def test_http_rejects_outside_files(tmp_path):
    root = tmp_path / 'portraits'
    root.mkdir()
    (tmp_path / 'outside.jpg').write_bytes(jpeg())
    with server(root) as port:
        for path in ('../outside.jpg', '%2e%2e/outside.jpg', '..%5coutside.jpg', 'C:%5coutside.jpg'):
            assert get(port, '/api/media/portrait/' + path)[0] in (400, 404)
        try:
            (root / 'link.jpg').symlink_to(tmp_path / 'outside.jpg')
        except OSError:
            pass  # Windows symlink creation can require additional process privileges.
        else:
            assert get(port, '/api/media/portrait/link.jpg')[0] == 404


def chrome_executable():
    paths = [os.environ.get('CHROMIUM_BIN'), shutil.which('chromium'), shutil.which('google-chrome'),
             r'C:\Program Files\Google\Chrome\Application\chrome.exe',
             r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe']
    return next((str(path) for path in paths if path and Path(path).is_file()), None)


@pytest.mark.parametrize('mode', ['present', 'empty', 'broken'])
def test_chromium_sidebar_and_detail_portrait_fallback(tmp_path, mode):
    chrome = chrome_executable()
    if not chrome:
        pytest.skip('Chromium unavailable (set CHROMIUM_BIN)')
    root = tmp_path / 'portraits'
    if mode != 'empty':
        cache_photo(root, 'Dáyotchanculle Upamecano', data=b'bad jpeg' if mode == 'broken' else None)
    # Exercise the production list and detail renderers with a minimal DOM.
    # The multi-megabyte production HTML is never read by the test.
    app = (web.ASSETS / 'app.js').read_text(encoding='utf-8')

    def part(start, end):
        return app[app.index(start):app.index(end)]

    setup = part('const $=', 'const L=') + part('function element(', 'const broadcastDialog=')
    setup += part('function teamMonogram(', 'const competitionStyles=')
    renderers = part('function portraitFor(', 'function incidentBroadcast(')
    renderers += part('function showIncident(', "$('moment-filter').addEventListener")
    harness = r"""
const L={incidentLabel:()=> '1:00'};
const state={matches:[],incidents:[{
 event_uuid:'example',player:{id:8519,name:'Dayotchanculle Upamecano'},
 categories:['foul'],title:'Foul',team:{id:1,name:'France'},period:1
}]};
const teamMark=()=>element('span','FR');
const broadcastButton=()=>element('button');
const incidentBroadcast=()=>()=>{};
const updateIncidentBroadcast=()=>{};
const report=result=>fetch('/test-result',{method:'POST',body:JSON.stringify(result)});
localPortraitsReady.then(async()=>{
 renderIncidents();
 document.querySelector('.incident-button').click();
 const marks=[...document.querySelectorAll('.player-mark')];
 await Promise.all(marks.map(mark=>mark.querySelector('img')?.decode().catch(()=>{})));
 // Give load/error listeners a browser turn after decode settles.
 setTimeout(()=>{
  const result=marks.map(mark=>{
   const image=mark.querySelector('img');
   return image?.naturalWidth && getComputedStyle(image).visibility==='visible'
    && image.alt==='Dayotchanculle Upamecano' && image.loading==='lazy'
    && getComputedStyle(image).objectPosition==='50% 0%'
    ?image.getAttribute('src'):mark.textContent;
  });
  report(result);
 },100);
}).catch(error=>report(String(error)));
"""
    skeleton = """<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="/test.css">
<body><select id="moment-filter"><option value="all">All</option></select>
<select id="matches"></select><div id="fixture-moment"></div><div id="moments-summary"></div>
<div id="moments-list"></div><div id="incident-detail" tabindex="-1"></div>
<script src="/test.js"></script></body>"""
    css = (web.ASSETS / 'experience.css').read_text(encoding='utf-8')
    routes = {'/test': (skeleton, 'text/html'), '/test.js': (setup + renderers + harness, 'text/javascript'),
              '/test.css': (css, 'text/css')}
    browser_result = Queue()
    with server(root, routes, browser_result) as port:
        with subprocess.Popen(
            [chrome, '--headless=new', '--disable-gpu', '--disable-background-networking',
             '--no-first-run', '--no-default-browser-check', '--no-proxy-server',
             f'--user-data-dir={tmp_path / "chrome"}', f'http://127.0.0.1:{port}/test'],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        ) as browser:
            try:
                result = browser_result.get(timeout=25)
            finally:
                browser.terminate()
                browser.wait(timeout=10)
    want = '/api/media/portrait/dayot.jpg' if mode == 'present' else 'DU'
    assert result == [want, want]
