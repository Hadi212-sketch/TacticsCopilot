"""Resolve StatsBomb event times against private, locally calibrated media."""

from dataclasses import dataclass
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import NamedTemporaryFile
from threading import Lock
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


DEFAULT_ROOT = Path(__file__).resolve().parents[2] / '.local_media'
PERIODS = ('1', '2', '3', '4', '5')
MATCH_ID = re.compile(r'[0-9]{1,12}')
CLOCK = re.compile(r'([0-9]{2,}):([0-5][0-9]):([0-5][0-9](?:\.[0-9]+)?)')
CACHE_VERSION = 'v2_preroll'
DEFAULT_PRE_SEC = 6.0
DEFAULT_POST_SEC = 6.0
SCENARIO_PRE_SEC = 5.0
SCENARIO_POST_SEC = 4.0
FRAME_LEAD_SEC = {
    **dict.fromkeys(('goal', 'own goal against', 'own goal for', 'shot', 'penalty', 'shootout',
                     'free kick', 'corner'), 1.5),
    **dict.fromkeys(('foul', 'foul committed', 'foul won', 'card', 'yellow card', 'red card',
                     'second yellow', 'second yellow card', 'bad behaviour', 'offside'), 2.5),
}


def featured_media_match_id():
    return '3869685'


class MediaError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code


def _number(value):
    if isinstance(value, bool):
        raise ValueError()
    number = float(value)
    if not math.isfinite(number):
        raise ValueError()
    return number


def _seconds(value):
    match = CLOCK.fullmatch(value) if isinstance(value, str) else None
    if match:
        hours, minutes, seconds = map(_number, match.groups())
        value = hours * 3600 + minutes * 60 + seconds
    number = _number(value)
    if not 0 <= number <= 1_000_000_000:
        raise ValueError()
    return number


def _nudge(value):
    try:
        return max(-15.0, min(15.0, _number(value)))
    except (TypeError, ValueError, OverflowError):
        raise MediaError(422, 'INVALID_MEDIA_NUDGE', 'Provide a finite sync adjustment in seconds.') from None


def _embed_url(value):
    if not isinstance(value, str) or not value.startswith('https://'):
        return None
    if any(char.isspace() or ord(char) < 32 or ord(char) == 127 for char in value) or '\\' in value:
        return None
    try:
        parsed = urlsplit(value)
        if parsed.username is None and parsed.password is None and parsed.hostname:
            if '%' not in parsed.netloc and (parsed.port is None or 0 < parsed.port <= 65535):
                return value
    except ValueError:
        pass
    return None


def _mapping(value):
    return value if isinstance(value, dict) else {}


@dataclass(frozen=True)
class Calibration:
    label: str
    video: Path | None
    offsets: dict
    embed_url: str | None
    moment_embeds: dict

    def video_time(self, period, timestamp):
        period = str(period)
        if period not in PERIODS or not isinstance(timestamp, str) or not CLOCK.fullmatch(timestamp):
            raise MediaError(422, 'INVALID_EVENT_TIME', 'Provide a period and a period-relative timestamp.')
        try:
            seconds = _seconds(timestamp)
        except (ValueError, OverflowError):
            raise MediaError(422, 'INVALID_EVENT_TIME', 'The event timestamp is out of range.') from None
        if period not in self.offsets:
            raise MediaError(422, 'PERIOD_NOT_CALIBRATED', f'Add a kickoff offset for period {period}.')
        return self.offsets[period] + seconds


class MediaSync:
    def __init__(self, root=None):
        self.root = Path(root if root is not None else
                         os.environ.get('TACTICSCOPILOT_MEDIA_ROOT', DEFAULT_ROOT)).resolve()
        self._extraction_locks = [Lock() for _ in range(4)]

    def _inside(self, relative):
        path = Path(relative)
        if path.anchor or '..' in path.parts or ':' in str(path):
            raise ValueError('Expected a relative path inside the media root')
        resolved = (self.root / path).resolve()
        if not resolved.is_relative_to(self.root):
            raise ValueError('Path is outside the media root')
        return resolved

    def _read(self, relative):
        try:
            return _mapping(json.loads(self._inside(relative).read_text(encoding='utf-8-sig')))
        except (OSError, RuntimeError, ValueError):
            return {}

    def _calibration(self, match_id):
        if not isinstance(match_id, str) or not MATCH_ID.fullmatch(match_id):
            raise MediaError(422, 'INVALID_MATCH_ID', 'Provide a numeric StatsBomb match ID.')
        base = _mapping(self._read('media_manifest.json').get(match_id))
        overrides = self._read(f'calibrations/{match_id}.json') if base else {}
        offsets = {}
        for period, value in {**_mapping(base.get('period_offsets_sec')),
                              **_mapping(overrides.get('period_offsets_sec'))}.items():
            if period in PERIODS:
                try:
                    offsets[period] = _seconds(value)
                except (TypeError, ValueError, OverflowError):
                    continue
        embeds = _mapping(base.get('moment_embeds'))
        if embeds:
            embeds = {**embeds, **_mapping(overrides.get('moment_embeds'))}
        video = None
        try:
            raw_path = base.get('video_path')
            if isinstance(raw_path, str) and Path(raw_path).suffix.lower() == '.mp4':
                path = self._inside(raw_path)
                if path.is_file() and path.stat().st_size:
                    video = path
        except (OSError, RuntimeError, ValueError):
            pass
        label = base.get('label')
        return Calibration(label if isinstance(label, str) else '', video, offsets,
                           _embed_url(base.get('embed_url')),
                           {key: url for key, value in embeds.items() if (url := _embed_url(value))})

    def status(self, match_id):
        config = self._calibration(match_id)
        ffmpeg_available = bool(shutil.which('ffmpeg'))
        has_local_video = config.video is not None
        has_embed = bool(config.embed_url or config.moment_embeds)
        local = bool(has_local_video and ffmpeg_available and config.offsets)
        available = local or has_embed
        if local:
            mode, message = 'local_video', 'Local recording is ready for the calibrated periods.'
        elif has_embed:
            mode, message = 'iframe', 'A broadcast embed is available for this match or selected moments.'
        elif has_local_video and not ffmpeg_available:
            mode, message = 'unavailable', 'Install ffmpeg and make it available on PATH.'
        elif has_local_video:
            mode, message = 'unavailable', 'Add a kickoff offset for the local recording.'
        else:
            mode, message = 'unavailable', 'No local broadcast recording or embed is configured.'
        return dict(match_id=match_id, featured_media_match_id=featured_media_match_id(),
                    available=available, capabilities=dict(clip=local, frame=local, embed=has_embed,
                                                           side_by_side=available),
                    mode=mode, ffmpeg_available=ffmpeg_available,
                    calibrated_periods=sorted(config.offsets), has_local_video=has_local_video,
                    has_embed_url=bool(config.embed_url), embed_url=config.embed_url,
                    moment_embeds=config.moment_embeds, message=message)

    def _source(self, match_id):
        config = self._calibration(match_id)
        if config.video is None:
            raise MediaError(404, 'LOCAL_VIDEO_UNAVAILABLE', 'No local recording is attached to this match.')
        ffmpeg = shutil.which('ffmpeg')
        if not ffmpeg:
            raise MediaError(503, 'FFMPEG_UNAVAILABLE', 'Install ffmpeg and make it available on PATH.')
        return config, ffmpeg

    def embed_for_event(self, match_id, period, timestamp, event_id=None, nudge_sec=0, pre_roll=0):
        config = self._calibration(match_id)
        adjustment = _nudge(nudge_sec)
        try:
            padding = max(0.0, min(15.0, _number(pre_roll)))
        except (TypeError, ValueError, OverflowError):
            raise MediaError(422, 'INVALID_CLIP_WINDOW', 'Provide a valid clip time window.') from None
        moment_url = config.moment_embeds.get(event_id)
        url = moment_url or config.embed_url
        if url is None:
            raise MediaError(404, 'EMBED_UNAVAILABLE', 'No embed is attached to this moment.')
        parsed = urlsplit(url)
        params = dict(parse_qsl(parsed.query, keep_blank_values=True))
        if moment_url:
            try:
                start = _seconds(params.get('start', 0))
            except (TypeError, ValueError, OverflowError):
                start = 0
        else:
            start = config.video_time(period, timestamp)
        params.update(start=int(max(0, start + adjustment - padding)), autoplay=1, rel=0)
        return urlunsplit(parsed._replace(query=urlencode(params)))

    def extract_frame(self, match_id, period, timestamp, *, nudge_sec=0, category=None,
                      event_type=None, action_lead=None):
        config, ffmpeg = self._source(match_id)
        adjustment = _nudge(nudge_sec)
        if action_lead is True or (action_lead is None and adjustment == 0):
            kinds = (' '.join(value.lower().replace('_', ' ').replace('-', ' ').split())
                     for value in (category, event_type) if value)
            adjustment -= next((FRAME_LEAD_SEC[kind] for kind in kinds if kind in FRAME_LEAD_SEC), 1.0)
        start_ms = round(1000 * max(0, config.video_time(period, timestamp) + adjustment))
        return self._extract(ffmpeg, config.video, match_id, start_ms)

    def extract_clip(self, match_id, period, timestamp, duration=DEFAULT_PRE_SEC + DEFAULT_POST_SEC, pre_roll=None,
                     end_period=None, end_timestamp=None, *, nudge_sec=0):
        config, ffmpeg = self._source(match_id)
        event = config.video_time(period, timestamp)
        duration, start = self._clip_window(config, event, duration, pre_roll, end_period, end_timestamp,
                                            _nudge(nudge_sec))
        return self._extract(ffmpeg, config.video, match_id, round(start * 1000), round(duration * 1000))

    @staticmethod
    def _clip_window(config, event, duration, pre_roll, end_period, end_timestamp, adjustment=0):
        scenario = end_period is not None or end_timestamp is not None
        try:
            length = max(3.0, min(60.0, _number(duration)))
            default_padding = SCENARIO_PRE_SEC if scenario else DEFAULT_PRE_SEC * length / (
                DEFAULT_PRE_SEC + DEFAULT_POST_SEC)
            padding = _number(pre_roll) if pre_roll is not None else default_padding
            padding = max(0.0, min(padding, (60 if scenario else length) - .001))
            start = max(0.0, event + adjustment - padding)
            if scenario:
                end = config.video_time(end_period, end_timestamp)
                if end < event:
                    raise ValueError()
                length = max(.001, end + adjustment - start + SCENARIO_POST_SEC)
        except (TypeError, ValueError, OverflowError):
            raise MediaError(422, 'INVALID_CLIP_WINDOW', 'Provide a valid clip duration and time window.') from None
        return length, start

    def _extract(self, ffmpeg, video, match_id, start_ms, duration_ms=None):
        clip = duration_ms is not None
        folder, suffix = ('clips', '.mp4') if clip else ('frames', '.jpg')
        try:
            stat = video.stat()
            identity = sha256(os.fsencode(video)).hexdigest()[:24]
            name = f'{CACHE_VERSION}-{match_id}-{identity}-{stat.st_mtime_ns}-{stat.st_size}-{start_ms}'
            if clip:
                name += f'-{duration_ms}'
            relative = Path('.cache') / folder / (name + suffix)
            # Resolve and inspect the target under the same lock as publication.
            with self._extraction_locks[hash(relative) % len(self._extraction_locks)]:
                target = self._inside(relative)
                if target.is_file() and target.stat().st_size:
                    return target
                target.parent.mkdir(parents=True, exist_ok=True)
                coarse_ms = max(0, start_ms - 3000) if clip else start_ms
                args = [ffmpeg, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y',
                        '-abort_on', 'empty_output_stream', '-ss', f'{coarse_ms / 1000:.3f}',
                        '-protocol_whitelist', 'file', '-f', 'mov', '-i', str(video)]
                if clip:
                    args += ['-ss', f'{(start_ms - coarse_ms) / 1000:.3f}', '-t', f'{duration_ms / 1000:.3f}',
                             '-map', '0:v:0', '-map', '0:a:0?',
                             '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23',
                             '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart']
                else:
                    args += ['-frames:v', '1', '-q:v', '2']
                with NamedTemporaryFile(dir=target.parent, suffix=suffix, delete=False) as temp:
                    temporary = Path(temp.name)
                try:
                    subprocess.run([*args, str(temporary)], timeout=120 if clip else 20,
                                   check=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL)
                    with temporary.open('rb') as result:
                        header = result.read(12)
                    if not (header[4:8] == b'ftyp' if clip else header.startswith(b'\xff\xd8\xff')):
                        raise MediaError(422, 'MEDIA_TIME_UNAVAILABLE', 'This time is outside the recording.')
                    temporary.replace(target)
                finally:
                    temporary.unlink(missing_ok=True)
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
            raise MediaError(503, 'EXTRACTION_UNAVAILABLE', 'The local recording could not be processed.') from None
        return target
