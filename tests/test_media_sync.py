"""Broadcast calibration, local HTTP media delivery and private-file hygiene."""

from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
import json
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import shutil
import subprocess
import threading
from urllib.parse import parse_qs, urlencode, urlsplit

import pytest

from tacticscopilot.browse_catalogue import MATCHES_WITH_COMPLETE_SEQUENCES
from tacticscopilot.media_sync import CACHE_VERSION, MediaError, MediaSync
from tacticscopilot.web import make_server


ROOT = Path(__file__).resolve().parents[1]
MATCH_ID = '3869685'
SEMI_FINAL = '3869552'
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


@pytest.mark.parametrize('end_seconds,expected', [(0, 4), (6, 10), (16, 20), (26, 30), (56, 60), (80, 84)])
def test_scenario_clip_spans_through_post_roll(tmp_path, end_seconds, expected):
    write_manifest(tmp_path, {'period_offsets_sec': {'1': 0}})
    calibration = MediaSync(tmp_path)._calibration(MATCH_ID)
    minutes, seconds = divmod(end_seconds, 60)
    timestamp = f'00:{minutes:02d}:{seconds:02d}.000'
    duration, start = MediaSync._clip_window(calibration, 0, 12, None, 1, timestamp)
    assert (duration, start) == (expected, 0)


def test_clip_uses_versioned_cache_and_frame_accurate_seek(tmp_path, monkeypatch):
    (tmp_path / 'source.mp4').write_bytes(b'fixture')
    write_manifest(tmp_path, {'video_path': 'source.mp4', 'period_offsets_sec': {'1': 0}})
    monkeypatch.setattr('tacticscopilot.media_sync.shutil.which', lambda _: 'ffmpeg')
    calls = []

    def run(args, **kwargs):
        calls.append(args)
        Path(args[-1]).write_bytes(b'\0\0\0\x0cftypmp42')

    monkeypatch.setattr('tacticscopilot.media_sync.subprocess.run', run)
    sync = MediaSync(tmp_path)
    clip = sync.extract_clip(MATCH_ID, 1, '00:00:15.125')
    assert clip.name.startswith(f'{CACHE_VERSION}-{MATCH_ID}-')
    assert CACHE_VERSION == 'v2_preroll' and clip.name.endswith('-9125-12000.mp4')
    args, = calls
    input_index = args.index('-i')
    assert args[args.index('-ss') + 1] == '6.125'
    assert args[input_index + 2:input_index + 6] == ['-ss', '3.000', '-t', '12.000']
    for option, value in [('-c:v', 'libx264'), ('-preset', 'veryfast'), ('-crf', '23'),
                          ('-c:a', 'aac'), ('-movflags', '+faststart')]:
        assert args[args.index(option) + 1] == value
    assert 'copy' not in args
    assert sync.extract_clip(MATCH_ID, 1, '00:00:15.125') == clip
    assert len(calls) == 1
    assert sync.extract_clip(MATCH_ID, 1, '00:00:02.125').name.endswith('-0-12000.mp4')
    assert sync.extract_clip(MATCH_ID, 1, '00:00:15.125', end_period=1,
                             end_timestamp='00:00:20.125').name.endswith('-10125-14000.mp4')


@pytest.mark.parametrize('kind,expected', [
    ({'category': 'goal'}, 8500), ({'event_type': 'Shot'}, 8500), ({'category': 'penalty'}, 8500),
    ({'category': 'free_kick'}, 8500), ({'category': 'corner'}, 8500), ({'category': 'foul'}, 7500),
    ({'event_type': 'Yellow Card'}, 7500), ({'event_type': 'Red Card'}, 7500),
    ({'category': 'offside'}, 7500), ({}, 9000),
])
def test_frame_action_lead_and_nudge(tmp_path, monkeypatch, kind, expected):
    video = tmp_path / 'source.mp4'
    video.write_bytes(b'fixture')
    write_manifest(tmp_path, {'video_path': video.name, 'period_offsets_sec': {'1': 0}})
    monkeypatch.setattr('tacticscopilot.media_sync.shutil.which', lambda _: 'ffmpeg')
    sync = MediaSync(tmp_path)
    monkeypatch.setattr(sync, '_extract', lambda ffmpeg, video, match_id, start_ms: start_ms)
    event = (MATCH_ID, 1, '00:00:10.000')
    assert sync.extract_frame(*event, **kind) == expected
    assert sync.extract_frame(*event, **kind, nudge_sec=-1) == 9000
    assert sync.extract_frame(*event, **kind, nudge_sec=1) == 11000
    assert sync.extract_frame(*event, **kind, action_lead=False) == 10000
    assert sync.extract_frame(*event, **kind, action_lead=True, nudge_sec=-1) == expected - 1000
    assert sync.extract_frame(*event, **kind, action_lead=True, nudge_sec=1) == expected + 1000
    assert sync.extract_frame(MATCH_ID, 1, '00:00:00.080', **kind) == 0


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='ffmpeg is required for synthetic local media')
def test_http_frame_clip_cache_and_ranges(tmp_path, media_http):
    generate_video(tmp_path / 'videos/final.mp4', 15, audio=True)
    write_manifest(tmp_path, {'video_path': 'videos/final.mp4', 'period_offsets_sec': {'1': 0, '2': 8}})
    code, _, body = media_http('status')
    status = json.loads(body)
    assert code == 200 and status['mode'] == 'local_video'
    assert status['available'] is True and status['featured_media_match_id'] == MATCH_ID
    assert status['capabilities'] == dict(clip=True, frame=True, embed=False, side_by_side=True)
    assert status['calibrated_periods'] == ['1', '2']
    event = dict(period=1, timestamp='00:00:06.000')
    code, headers, jpeg = media_http('frame', **event)
    assert (code, headers['Content-Type'], jpeg[:3]) == (200, 'image/jpeg', b'\xff\xd8\xff')
    frame, = (tmp_path / '.cache/frames').glob('*.jpg')
    before = frame.stat().st_mtime_ns
    assert media_http('frame', **event)[2] == jpeg
    assert frame.stat().st_mtime_ns == before
    assert media_http('frame', **event, nudge_sec=-1)[2] == jpeg
    assert list((tmp_path / '.cache/frames').glob('*-5000.jpg'))
    for params, start_ms in [({'category': 'goal'}, 4500), ({'event_type': 'Foul Won'}, 3500),
                             ({'category': 'goal', 'action_lead': 1, 'nudge_sec': 1}, 5500),
                             ({'category': 'goal', 'action_lead': 0}, 6000)]:
        assert media_http('frame', **event, **params)[0] == 200
        assert list((tmp_path / '.cache/frames').glob(f'*-{start_ms}.jpg'))
    assert media_http('frame', **event, nudge_sec=-999)[2] == media_http('frame', **event, nudge_sec=-15)[2]
    assert list((tmp_path / '.cache/frames').glob('*-0.jpg'))
    assert media_http('frame', **event, nudge_sec='NaN')[0] == 422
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
    assert cached.name.endswith('-1000-12000.mp4')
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
    assert media_http('clip', period=1, timestamp='00:00:06.000', nudge_sec=3, pre_roll=0)[0] == 200
    assert list((tmp_path / '.cache/clips').glob('*-9000-12000.mp4'))
    assert media_http('clip', period=1, timestamp='00:00:06.000', nudge_sec='inf')[0] == 422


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
    assert status['available'] is accepted
    assert status['capabilities'] == dict(clip=False, frame=False, embed=accepted, side_by_side=accepted)
    assert status['embed_url'] == (url if accepted else None)
    assert status['moment_embeds'] == ({'event': url} if accepted else {})


def test_unavailable_media_traversal_and_missing_ffmpeg(tmp_path, media_http, monkeypatch):
    media_root = tmp_path
    assert json.loads(media_http('status')[2])['mode'] == 'unavailable'
    (tmp_path / 'outside.mp4').write_bytes(b'fixture')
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


def test_only_manifest_configured_matches_can_expose_broadcast(tmp_path, media_http):
    assert json.loads(media_http('status')[2])['available'] is False
    (tmp_path / 'calibrations').mkdir()
    (tmp_path / 'calibrations' / f'{MATCH_ID}.json').write_text(json.dumps({'embed_url': EMBED}), encoding='utf8')
    assert json.loads(media_http('status')[2])['available'] is False
    manifest = {mid: {'embed_url': EMBED, 'period_offsets_sec': {'1': 10}} for mid in (MATCH_ID, SEMI_FINAL)}
    (tmp_path / 'media_manifest.json').write_text(json.dumps(manifest), encoding='utf8')
    for match_id in ('3869118', '3869117'):
        status = json.loads(media_http('status', match_id=match_id)[2])
        assert status['available'] is False and not any(status['capabilities'].values())
        for resource in ('embed', 'clip', 'frame', 'event'):
            assert media_http(resource, match_id=match_id, period=1, timestamp='00:00:06.000')[0] == 404
    assert json.loads(media_http('status')[2])['available'] is True
    assert json.loads(media_http('status', match_id=SEMI_FINAL)[2])['available'] is True
    sync = MediaSync(tmp_path)
    unconfigured = {str(mid) for mid in MATCHES_WITH_COMPLETE_SEQUENCES} - manifest.keys()
    assert len(unconfigured) == 50
    assert all(not sync.status(mid)['available'] and not any(sync.status(mid)['capabilities'].values())
               for mid in unconfigured)


def test_embed_applies_source_clock_and_bounded_nudge(tmp_path, media_http):
    write_manifest(tmp_path, {'embed_url': EMBED + '?playlist=final&start=999',
                              'period_offsets_sec': {'2': 80.5},
                              'moment_embeds': {'event': EMBED + '-moment?start=20'}})

    def start(**params):
        code, _, body = media_http('embed', period=2, timestamp='00:00:06.650', **params)
        assert code == 200
        return parse_qs(urlsplit(json.loads(body)['url']).query)

    assert start(nudge_sec=3) == {'playlist': ['final'], 'start': ['90'], 'autoplay': ['1'], 'rel': ['0']}
    assert start(nudge_sec=300)['start'] == ['102']
    assert start(nudge_sec=-300, pre_roll=4, event_id='event')['start'] == ['1']
    assert media_http('embed', period=2, timestamp='00:00:06.650', nudge_sec='NaN')[0] == 422


def test_example_manifest_matches_the_pinned_catalogue(tmp_path):
    raw = (ROOT / 'docs/media_manifest.example.json').read_text(encoding='utf8')
    manifest = json.loads(raw)
    audit = (ROOT / 'docs/data_feasibility.md').read_text(encoding='utf8')
    assert set(manifest) == {MATCH_ID}
    assert len(MATCHES_WITH_COMPLETE_SEQUENCES) == 52
    (tmp_path / 'media_manifest.json').write_text(raw, encoding='utf8')
    assert int(MATCH_ID) in MATCHES_WITH_COMPLETE_SEQUENCES
    assert any(line.startswith(f'| {MATCH_ID} |') and 'Argentina - France' in line for line in audit.splitlines())
    assert manifest[MATCH_ID]['period_offsets_sec'] == dict.fromkeys('12345')
    assert MediaSync(tmp_path).status(MATCH_ID)['available'] is False


def test_calibration_helper_parses_normalizes_and_writes_both_modes(tmp_path, monkeypatch):
    spec = spec_from_file_location('calibrate_final_media', ROOT / 'scripts/calibrate_final_media.py')
    calibrate = module_from_spec(spec)
    spec.loader.exec_module(calibrate)
    assert calibrate.parse_hhmmss('01:02:03.125') == 3723.125
    with pytest.raises(ValueError):
        calibrate.parse_hhmmss('01:60:03')
    embed = 'https://www.youtube.com/embed/abcdefghijk'
    for url in ('https://www.youtube.com/watch?v=abcdefghijk&t=33', 'https://youtu.be/abcdefghijk', embed):
        assert calibrate.normalize_embed_url(url) == embed
    with pytest.raises(ValueError):
        calibrate.normalize_embed_url('http://youtu.be/abcdefghijk')
    with pytest.raises(ValueError):
        calibrate.normalize_embed_url('https://youtube.com/watch?v=short')
    root = tmp_path / '.local_media'
    monkeypatch.setattr(calibrate, 'DEFAULT_ROOT', root)
    flags = ['--p1', '00:00:01', '--p2', '00:50:02', '--p3', '01:45:03', '--p4', '02:01:04']
    calibrate.main(['--embed-url', 'https://youtu.be/abcdefghijk', *flags])
    path = root / 'media_manifest.json'
    manifest = json.loads(path.read_text(encoding='utf8'))
    assert set(manifest) == {MATCH_ID} and manifest[MATCH_ID]['embed_url'] == embed
    assert manifest[MATCH_ID]['period_offsets_sec'] == {'1': 1, '2': 3002, '3': 6303, '4': 7264}
    source = tmp_path / 'fixture.mp4'
    source.write_bytes(b'synthetic media fixture')
    monkeypatch.setattr(calibrate.shutil, 'which', lambda _: 'ffmpeg')
    calibrate.main(['--video', str(source), *flags, '--p5', '02:20:00'])
    manifest = json.loads(path.read_text(encoding='utf8'))
    assert set(manifest) == {MATCH_ID} and 'embed_url' not in manifest[MATCH_ID]
    assert manifest[MATCH_ID]['period_offsets_sec']['5'] == 8400
    assert (root / manifest[MATCH_ID]['video_path']).read_bytes() == source.read_bytes()
    final_entry = manifest[MATCH_ID]
    frames, clips = [], []

    def frame(self, match_id, period, timestamp, *, action_lead):
        assert match_id == SEMI_FINAL and action_lead is False
        frames.append((period, timestamp))
        return source

    monkeypatch.setattr(calibrate.MediaSync, 'extract_frame', frame)
    monkeypatch.setattr(calibrate.MediaSync, 'extract_clip', lambda self, *event: clips.append(event))
    calibrate.main(['--match-id', SEMI_FINAL, '--video', str(source), '--verify',
                    '--p1', '00:00:09', '--p2', '00:55:00.250'])
    merged = json.loads(path.read_text(encoding='utf8'))
    assert merged[MATCH_ID] == final_entry
    assert merged[SEMI_FINAL]['period_offsets_sec'] == {'1': 9, '2': 3300.25}
    assert frames == [(1, '00:04:40.089'), (2, '00:33:49.922')]
    assert len(clips) == 6 and all(match_id == SEMI_FINAL for match_id, *_ in clips)
    assert (SEMI_FINAL, 1, '00:26:14.283') in clips
    assert len(list((root / 'calibration_check' / SEMI_FINAL).glob('*.jpg'))) == 2
    sync = MediaSync(root)
    assert sync.status(MATCH_ID)['available'] and sync.status(SEMI_FINAL)['available']
    original = path.read_bytes()
    clips.clear()
    calibrate.main(['--rewarm-only'])
    assert len(frames) == 2 and len(clips) == 7 and all(match_id == MATCH_ID for match_id, *_ in clips)
    assert path.read_bytes() == original
    calibrate.main(['--match-id', '3869117', '--embed-url', embed,
                    '--p1', '00:00:01', '--p2', '00:55:00'])
    assert sync.status('3869117')['available']
