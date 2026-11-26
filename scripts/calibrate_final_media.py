"""Configure and optionally prewarm private broadcast media for a StatsBomb match."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import sys
from tempfile import NamedTemporaryFile
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from tacticscopilot.media_sync import (  # noqa: E402
    DEFAULT_ROOT, MATCH_ID, PERIODS, MediaError, MediaSync, _embed_url, _seconds, featured_media_match_id,
)


# Period-relative timestamps and source clocks from the pinned StatsBomb event logs.
FINAL_ID = featured_media_match_id()
SEMI_FINAL_ID = '3869552'
MATCH_LABELS = {
    FINAL_ID: 'Argentina vs France · FIFA World Cup Qatar 2022 Final',
    SEMI_FINAL_ID: 'France vs Morocco · FIFA World Cup Qatar 2022 Semi-Final',
}
FINAL_CALIBRATION_EVENTS = (
    (1, '00:22:24.114', '22-24-messi-penalty'),
    (2, '00:34:24.975', '79-24-mbappe-penalty'),
    (3, '00:14:28.023', '104-28-lautaro-martinez-shot'),
    (4, '00:12:05.189', '117-05-mbappe-penalty'),
)
FINAL_DEMO_EVENTS = FINAL_CALIBRATION_EVENTS + (
    (2, '00:35:59.025', '80-59-mbappe-goal'),
    (4, '00:02:58.079', '107-58-messi-goal'),
    (4, '00:17:44.589', '122-44-emiliano-martinez-save'),
)
SEMI_FINAL_CALIBRATION_EVENTS = (
    (1, '00:04:40.089', '04-40-theo-hernandez-goal'),
    (2, '00:33:49.922', '78-49-randal-kolo-muani-goal'),
)
SEMI_FINAL_DEMO_EVENTS = SEMI_FINAL_CALIBRATION_EVENTS + (
    (1, '00:09:38.266', '09-38-azzedine-ounahi-shot-saved'),
    (1, '00:16:32.848', '16-32-olivier-giroud-shot-post'),
    (1, '00:26:14.283', '26-14-sofiane-boufal-yellow-card'),
    (1, '00:43:53.387', '43-53-jawad-el-yamiq-shot-saved-to-post'),
)


def parse_hhmmss(value):
    if not re.fullmatch(r'[0-9]{2,}:[0-5][0-9]:[0-5][0-9](?:\.[0-9]{1,3})?', value):
        raise ValueError('Use HH:MM:SS, optionally with milliseconds.')
    return _seconds(value)


def normalize_embed_url(url):
    if not _embed_url(url):
        raise ValueError('Provide a valid HTTPS embed URL.')
    parts = urlsplit(url)
    if parts.hostname not in ('youtube.com', 'www.youtube.com', 'm.youtube.com', 'youtu.be'):
        return url
    if parts.hostname == 'youtu.be':
        video_id = parts.path.removeprefix('/')
    elif parts.path == '/watch':
        video_id = parse_qs(parts.query).get('v', [''])[0]
    elif parts.path.startswith('/embed/'):
        video_id = parts.path.removeprefix('/embed/')
    else:
        video_id = ''
    if not re.fullmatch(r'[A-Za-z0-9_-]{11}', video_id):
        raise ValueError('Provide a YouTube watch, short, or embed URL with a valid video ID.')
    return f'https://www.youtube.com/embed/{video_id}'


def build_manifest(offsets, *, match_id=FINAL_ID, video_path=None, embed_url=None):
    if not MATCH_ID.fullmatch(match_id):
        raise ValueError('Provide a numeric StatsBomb match ID.')
    if (video_path is None) == (embed_url is None):
        raise ValueError('Choose one broadcast source.')
    required = {'1', '2', '3', '4'} if match_id == FINAL_ID else {'1', '2'}
    if not required <= offsets.keys() <= set(PERIODS):
        raise ValueError(f'Provide kickoff offsets for {", ".join("--p" + p for p in sorted(required))}.')
    source = {'video_path': video_path} if video_path is not None else {'embed_url': normalize_embed_url(embed_url)}
    return {match_id: {
        'label': MATCH_LABELS.get(match_id, f'StatsBomb match {match_id}'),
        **source,
        'period_offsets_sec': {period: _seconds(value) for period, value in offsets.items()},
    }}


def write_manifest(root, manifest):
    destination = MediaSync(root)._inside('media_manifest.json')
    try:
        existing = json.loads(destination.read_text(encoding='utf-8-sig'))
    except FileNotFoundError:
        existing = {}
    if not isinstance(existing, dict):
        raise ValueError('The existing media manifest must be a JSON object.')
    existing.update(manifest)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=root, delete=False) as pending:
        temporary = Path(pending.name)
    try:
        temporary.write_text(json.dumps(existing, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination


def stage_video(root, source):
    source = source.resolve(strict=True)
    stat = source.stat()
    if source.suffix.lower() != '.mp4' or not source.is_file() or not stat.st_size:
        raise ValueError('Provide a nonempty local MP4 file.')
    if source.is_relative_to(root):
        return source.relative_to(root).as_posix()
    videos = MediaSync(root)._inside('videos')
    videos.mkdir(parents=True, exist_ok=True)
    identity = sha256(f'{source}\n{stat.st_size}\n{stat.st_mtime_ns}'.encode()).hexdigest()[:24]
    destination = videos / f'broadcast-{identity}.mp4'
    if destination.is_file() and not destination.is_symlink() and destination.stat().st_size == stat.st_size:
        return destination.relative_to(root).as_posix()
    with NamedTemporaryFile(dir=videos, prefix='broadcast-', suffix='.mp4', delete=False) as pending:
        temporary = Path(pending.name)
    try:
        shutil.copyfile(source, temporary)
        copied = source.stat()
        if (copied.st_size, copied.st_mtime_ns) != (stat.st_size, stat.st_mtime_ns):
            raise ValueError('The recording changed during the copy. Run calibration again.')
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination.relative_to(root).as_posix()


def verify_and_prewarm(root, match_id, *, rewarm_only=False):
    sync = MediaSync(root)
    status = sync.status(match_id)
    if not status['capabilities']['clip']:
        raise ValueError('Verification and rewarming require a calibrated local MP4 and ffmpeg.')
    if match_id == FINAL_ID:
        checks, demos = FINAL_CALIBRATION_EVENTS, FINAL_DEMO_EVENTS
    elif match_id == SEMI_FINAL_ID:
        checks, demos = SEMI_FINAL_CALIBRATION_EVENTS, SEMI_FINAL_DEMO_EVENTS
    else:
        checks = tuple((period, '00:00:00.000', 'kickoff') for period in status['calibrated_periods'])
        demos = checks
    if not rewarm_only:
        check = sync._inside(f'calibration_check/{match_id}')
        check.mkdir(parents=True, exist_ok=True)
        for period, timestamp, label in checks:
            frame = sync.extract_frame(match_id, period, timestamp, action_lead=False)
            destination = sync._inside(check.relative_to(sync.root) / f'p{period}-{label}.jpg')
            shutil.copyfile(frame, destination)
            print(destination)
    for period, timestamp, _ in demos:
        sync.extract_clip(match_id, period, timestamp)
    print(f'Prewarmed {len(demos)} clips in {sync.root / ".cache" / "clips"}')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--match-id', default=FINAL_ID, help='StatsBomb match ID (default: %(default)s)')
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--video', type=Path, help='Path to your authorized MP4 recording')
    source.add_argument('--embed-url', help='HTTPS iframe URL or YouTube video link')
    for period in range(1, 6):
        parser.add_argument(f'--p{period}', metavar='HH:MM:SS',
                            help=f'Kickoff offset for period {period}' if period < 5 else 'Start of the shootout')
    verify = parser.add_mutually_exclusive_group()
    verify.add_argument('--verify', action='store_true', help='Extract exact calibration frames and prewarm clips')
    verify.add_argument('--rewarm-only', action='store_true', help='Prewarm clips from an existing calibration')
    args = parser.parse_args(argv)
    try:
        if not MATCH_ID.fullmatch(args.match_id):
            raise ValueError('Provide a numeric StatsBomb match ID.')
        offsets = {str(period): parse_hhmmss(raw) for period in range(1, 6)
                   if (raw := getattr(args, f'p{period}')) is not None}
        root = Path(os.environ.get('TACTICSCOPILOT_MEDIA_ROOT', DEFAULT_ROOT)).resolve()
        if args.rewarm_only or (args.verify and args.video is None and args.embed_url is None):
            if offsets or args.video is not None or args.embed_url is not None:
                raise ValueError('When using the existing calibration, omit the source and kickoff offsets.')
            verify_and_prewarm(root, args.match_id, rewarm_only=args.rewarm_only)
            return
        if args.verify and args.video is None:
            raise ValueError('--verify requires a local MP4.')
        manifest = build_manifest(offsets, match_id=args.match_id,
                                  video_path=str(args.video) if args.video is not None else None,
                                  embed_url=args.embed_url)
        if args.video is not None:
            if not shutil.which('ffmpeg'):
                raise ValueError('Install ffmpeg and add it to PATH before configuring a recording.')
            manifest[args.match_id]['video_path'] = stage_video(root, args.video)
        print(f'Configured {write_manifest(root, manifest)}')
        if args.verify:
            verify_and_prewarm(root, args.match_id)
    except (MediaError, OSError, ValueError) as exc:
        parser.exit(2, f'Calibration failed: {exc}\n')


if __name__ == '__main__':
    main()
