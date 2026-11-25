"""Broadcast calibration, local HTTP media delivery and private-file hygiene."""

from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
import json
from pathlib import Path
import shutil
import subprocess
import threading
from urllib.parse import urlencode

import pytest

from tacticscopilot.browse_catalogue import MATCHES_WITH_COMPLETE_SEQUENCES
from tacticscopilot.media_sync import MediaError, MediaSync
from tacticscopilot.web import make_server


ROOT = Path(__file__).resolve().parents[1]
MATCH_ID = '3869685'
EMBED = 'https://example.test/embed/final'


def write_manifest(root, entry, match_id=MATCH_ID):
    root.mkdir(parents=True, exist_ok=True)
    (root / 'media_manifest.json').write_text(json.dumps({match_id: entry}), encoding='utf8')


def generate_video(video, seconds, *, audio):
    ffmpeg = shutil.which('ffmpeg')
    video.parent.mkdir(parents=True, exist_ok=True)
    args = [ffmpeg, '-hide_banner', '-loglevel', 'error', '-y', '-f', 'lavfi',
            '-i', 'testsrc2=size=320x180:rate=15']
    if audio:
        args += ['-f', 'lavfi', '-i', f'sine=frequency=440:duration={seconds}', '-c:a', 'aac']
    subprocess.run([*args, '-t', str(seconds), '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                    str(video)], timeout=40, check=True)


@pytest.fixture
def media_http(tmp_path):
    server = make_server(0, media_root=tmp_path)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    def get(resource, headers=None, **params):
        query = urlencode({'match_id': MATCH_ID, **params})
        conn = HTTPConnection('127.0.0.1', server.server_port, timeout=25)
        try:
            conn.request('GET', f'/api/media/{resource}?{query}', headers=headers or {})
            resp = conn.getresponse()
            return resp.status, dict(resp.getheaders()), resp.read()
        finally:
            conn.close()

    try:
        yield get
    finally:
        server.shutdown()
        server.server_close()
        server.application.close()
        thread.join(timeout=5)


def test_media_is_ignored_and_never_tracked():
    paths = ['.local_media/videos/final.mp4', '.local_media/.cache/frame.jpg',
             '.local_media/media_manifest.json']
    result = subprocess.run(['git', 'check-ignore', '-v', *paths], cwd=ROOT,
                            capture_output=True, text=True, check=True)
    assert all(path in result.stdout for path in paths)
    assert not subprocess.check_output(['git', 'ls-files', '--', '.local_media/'], cwd=ROOT)


@pytest.mark.parametrize('period,timestamp,expected', [
    (1, '00:00:22.000', 32),
    (1, '00:47:10.000', 2840),
    (2, '00:07:14.200', 4434.7),
    (2, '00:48:00.000', 6880.5),
    (3, '00:02:00.000', 7320),
    (4, '00:03:16.125', 8296.125),
])
def test_period_relative_calibration(tmp_path, period, timestamp, expected):
    write_manifest(tmp_path, {'period_offsets_sec': {
        '1': '00:00:10', '2': 4000.5, '3': '02:00:00', '4': 8100}})
    calibration = MediaSync(tmp_path)._calibration(MATCH_ID)
    assert calibration.video_time(period, timestamp) == pytest.approx(expected)


def test_calibration_override_and_missing_period(tmp_path, monkeypatch):
    write_manifest(tmp_path, {'label': 'Final', 'period_offsets_sec': {'1': 1, '2': 10},
                              'moment_embeds': {'a': EMBED}})
    overrides = tmp_path / 'calibrations'
    overrides.mkdir()
    (overrides / f'{MATCH_ID}.json').write_text(json.dumps({
        'period_offsets_sec': {'2': '00:02:03.250', '3': None, '5': 150},
        'moment_embeds': {'b': EMBED + '/b'}}), encoding='utf8')
    monkeypatch.setenv('TACTICSCOPILOT_MEDIA_ROOT', str(tmp_path))
    sync = MediaSync()
    assert sync._calibration(MATCH_ID).video_time(2, '00:00:01.000') == 124.25
    assert sync.status(MATCH_ID)['calibrated_periods'] == ['1', '2', '5']
    assert sync.status(MATCH_ID)['moment_embeds'] == {'a': EMBED, 'b': EMBED + '/b'}
    with pytest.raises(MediaError, match='period 3') as exc:
        sync._calibration(MATCH_ID).video_time(3, '00:00:05.000')
    assert exc.value.code == 'PERIOD_NOT_CALIBRATED'


@pytest.mark.parametrize('end_seconds,expected', [(0, 5), (6, 10), (16, 20), (26, 30), (56, 60), (80, 60)])
def test_scenario_clip_spans_and_cap(tmp_path, end_seconds, expected):
    write_manifest(tmp_path, {'period_offsets_sec': {'1': 0}})
    calibration = MediaSync(tmp_path)._calibration(MATCH_ID)
    minutes, seconds = divmod(end_seconds, 60)
    timestamp = f'00:{minutes:02d}:{seconds:02d}.000'
    duration, start = MediaSync._clip_window(calibration, 0, 12, None, 1, timestamp)
    assert (duration, start) == (expected, 0)


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='ffmpeg is required for synthetic local media')
def test_http_frame_clip_cache_and_ranges(tmp_path, media_http):
    generate_video(tmp_path / 'videos/final.mp4', 15, audio=True)
    write_manifest(tmp_path, {'video_path': 'videos/final.mp4', 'period_offsets_sec': {'1': 0, '2': 8}})
    code, _, body = media_http('status')
    status = json.loads(body)
    assert code == 200 and status['mode'] == 'local_video'
    assert status['calibrated_periods'] == ['1', '2']
    event = dict(period=1, timestamp='00:00:06.000')
    code, headers, jpeg = media_http('frame', **event)
    assert (code, headers['Content-Type'], jpeg[:3]) == (200, 'image/jpeg', b'\xff\xd8\xff')
    frame, = (tmp_path / '.cache/frames').glob('*.jpg')
    before = frame.stat().st_mtime_ns
    assert media_http('frame', **event)[2] == jpeg
    assert frame.stat().st_mtime_ns == before
    missing = media_http('frame', period=3, timestamp=event['timestamp'])
    assert missing[0] == 422 and json.loads(missing[2])['error'] == 'PERIOD_NOT_CALIBRATED'

    def get_clip():
        return media_http('clip', **event, end_period=2, end_timestamp='00:00:01.000')

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: get_clip(), range(8)))
    assert all(result[0] == 200 for result in results), [
        result[2] for result in results if result[0] != 200]
    code, headers, clip = results[0]
    assert code == 200 and headers['Content-Type'] == 'video/mp4' and clip[4:8] == b'ftyp'
    assert headers['Accept-Ranges'] == 'bytes' and int(headers['Content-Length']) == len(clip)
    assert all(result[2] == clip for result in results)
    cached, = (tmp_path / '.cache/clips').glob('*.mp4')
    assert cached.name.endswith('-2000-11000.mp4')
    for range_value, data, bounds in [
        ('bytes=0-1023', clip[:1024], f'0-1023/{len(clip)}'),
        ('bytes=-1024', clip[-1024:], f'{len(clip)-1024}-{len(clip)-1}/{len(clip)}'),
        ('bytes=1024-', clip[1024:], f'1024-{len(clip)-1}/{len(clip)}'),
    ]:
        code, headers, part = media_http('clip', {'Range': range_value}, **event,
                                         end_period=2, end_timestamp='00:00:01.000')
        assert (code, part, headers['Content-Range'], int(headers['Content-Length'])) == (
            206, data, 'bytes ' + bounds, len(data))
    code, headers, _ = media_http('clip', {'Range': 'bytes=999999999-'}, **event,
                                  end_period=2, end_timestamp='00:00:01.000')
    assert code == 416 and headers['Content-Range'] == f'bytes */{len(clip)}'


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='ffmpeg is required for synthetic local media')
def test_silent_clip_and_duration_clamping(tmp_path, media_http):
    generate_video(tmp_path / 'silent.mp4', 15, audio=False)
    write_manifest(tmp_path, {'video_path': 'silent.mp4', 'period_offsets_sec': {'1': 0}})
    for requested, clamped in [(999, 60000), (0.01, 3000)]:
        code, _, body = media_http('clip', period=1, timestamp='00:00:06.000',
                                   duration=requested, pre_roll=0)
        assert code == 200 and body[4:8] == b'ftyp'
        assert list((tmp_path / '.cache/clips').glob(f'*-6000-{clamped}.mp4'))
    invalid = media_http('clip', period=1, timestamp='00:00:06.000', duration='NaN')
    assert invalid[0] == 422


@pytest.mark.parametrize('url,accepted', [
    (EMBED, True), ('http://example.test', False), ('javascript:alert(1)', False),
    ('data:text/html,test', False), ('file:///tmp/file', False), ('https://', False),
    ('https://user@example.test', False), ('https://example.test\\path', False),
    ('https://example.test:abc', False), ('https://example.test/%20', True),
])
def test_https_embed_and_fallback(tmp_path, url, accepted):
    write_manifest(tmp_path, {'embed_url': url, 'moment_embeds': {'event': url}})
    status = MediaSync(tmp_path).status(MATCH_ID)
    assert status['mode'] == ('iframe' if accepted else 'unavailable')
    assert status['embed_url'] == (url if accepted else None)
    assert status['moment_embeds'] == ({'event': url} if accepted else {})


def test_unavailable_media_traversal_and_missing_ffmpeg(tmp_path, media_http, monkeypatch):
    media_root = tmp_path
    assert json.loads(media_http('status')[2])['mode'] == 'unavailable'
    (tmp_path / 'outside.mp4').touch()
    (tmp_path / 'videos').mkdir()
    write_manifest(media_root, {'video_path': 'videos/../outside.mp4', 'period_offsets_sec': {'1': 0}})
    assert not json.loads(media_http('status')[2])['has_local_video']
    assert media_http('frame', period=1, timestamp='00:00:02.000')[0] == 404
    assert media_http('status', match_id='../private')[0] == 422
    write_manifest(media_root, {'video_path': 'outside.mp4', 'period_offsets_sec': {'1': 0}})
    monkeypatch.setattr('tacticscopilot.media_sync.shutil.which', lambda _: None)
    status = json.loads(media_http('status')[2])
    assert (status['mode'], status['has_local_video'], status['ffmpeg_available']) == ('unavailable', True, False)
    assert media_http('frame', period=1, timestamp='00:00:02.000')[0] == 503


def test_example_manifest_matches_the_pinned_catalogue(tmp_path):
    raw = (ROOT / 'docs/media_manifest.example.json').read_text(encoding='utf8')
    manifest = json.loads(raw)
    audit = (ROOT / 'docs/data_feasibility.md').read_text(encoding='utf8')
    fixtures = {'3869685': ('Argentina - France', {'1', '2', '3', '4'}),
                '3869117': ('Netherlands - United States', {'1', '2'}),
                '3857259': ('Cameroon - Serbia', {'1', '2'})}
    assert manifest.keys() == fixtures.keys()
    assert len(MATCHES_WITH_COMPLETE_SEQUENCES) == 52
    (tmp_path / 'media_manifest.json').write_text(raw, encoding='utf8')
    sync = MediaSync(tmp_path)
    for match_id, (fixture, periods) in fixtures.items():
        assert int(match_id) in MATCHES_WITH_COMPLETE_SEQUENCES
        assert any(line.startswith(f'| {match_id} |') and fixture in line for line in audit.splitlines())
        assert manifest[match_id]['period_offsets_sec'] == dict.fromkeys(periods)
        assert sync.status(match_id)['mode'] == 'unavailable'
