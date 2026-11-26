"""Configure and optionally prewarm private media for the Qatar 2022 final."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import NamedTemporaryFile
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from tacticscopilot.media_sync import (  # noqa: E402
    DEFAULT_ROOT, MediaError, MediaSync, _embed_url, _seconds, featured_media_match_id,
)


# Period-relative timestamps and source clocks from the pinned final event log.
CALIBRATION_EVENTS = (
    (1, '00:22:24.114', '22-24-messi-penalty'),
    (2, '00:34:24.975', '79-24-mbappe-penalty'),
    (3, '00:14:28.023', '104-28-lautaro-martinez-shot'),
    (4, '00:12:05.189', '117-05-mbappe-penalty'),
)
DEMO_EVENTS = CALIBRATION_EVENTS + (
    (2, '00:35:59.025', '80-59-mbappe-goal'),
    (4, '00:02:58.079', '107-58-messi-goal'),
    (4, '00:17:44.589', '122-44-emiliano-martinez-save'),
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


def build_manifest(offsets, *, video_path=None, embed_url=None):
    if (video_path is None) == (embed_url is None):
        raise ValueError('Choose one broadcast source.')
    if not {'1', '2', '3', '4'} <= offsets.keys() <= {'1', '2', '3', '4', '5'}:
        raise ValueError('Provide the four kickoff offsets and optionally the shootout offset.')
    source = {'video_path': video_path} if video_path is not None else {'embed_url': normalize_embed_url(embed_url)}
    return {featured_media_match_id(): {
        'label': 'Argentina vs France · FIFA World Cup Qatar 2022 Final',
        **source,
        'period_offsets_sec': {period: _seconds(value) for period, value in offsets.items()},
    }}


def write_manifest(root, manifest):
    root.mkdir(parents=True, exist_ok=True)
    destination = root / 'media_manifest.json'
    with NamedTemporaryFile(dir=root, delete=False) as pending:
        temporary = Path(pending.name)
    try:
        temporary.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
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
    destination = videos / f'world-cup-final-{identity}.mp4'
    if destination.is_file() and not destination.is_symlink() and destination.stat().st_size == stat.st_size:
        return destination.relative_to(root).as_posix()
    with NamedTemporaryFile(dir=videos, prefix='world-cup-final-', suffix='.mp4', delete=False) as pending:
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


def verify_and_prewarm(root):
    sync = MediaSync(root)
    check = sync._inside('calibration_check')
    check.mkdir(parents=True, exist_ok=True)
    match_id = featured_media_match_id()
    for period, timestamp, label in CALIBRATION_EVENTS:
        frame = sync.extract_frame(match_id, period, timestamp)
        destination = check / f'p{period}-{label}.jpg'
        shutil.copyfile(frame, destination)
        print(destination)
    for period, timestamp, _ in DEMO_EVENTS:
        sync.extract_clip(match_id, period, timestamp, pre_roll=0)
    print(f'Prewarmed {len(DEMO_EVENTS)} clips in {sync.root / ".cache" / "clips"}')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--video', type=Path, help='Path to your authorized MP4 recording')
    source.add_argument('--embed-url', help='HTTPS iframe URL or YouTube video link')
    for period in range(1, 6):
        parser.add_argument(f'--p{period}', metavar='HH:MM:SS', required=period < 5,
                            help=f'Kickoff offset for period {period}' if period < 5 else 'Start of the shootout')
    parser.add_argument('--verify', action='store_true', help='Extract four local calibration frames and prewarm clips')
    args = parser.parse_args(argv)
    try:
        if args.verify and args.video is None:
            raise ValueError('--verify requires a local MP4.')
        offsets = {str(period): parse_hhmmss(raw) for period in range(1, 6)
                   if (raw := getattr(args, f'p{period}')) is not None}
        root = DEFAULT_ROOT.resolve()
        video_path = None
        if args.video is not None:
            if not shutil.which('ffmpeg'):
                raise ValueError('Install ffmpeg and add it to PATH before configuring a recording.')
            video_path = stage_video(root, args.video)
        manifest = build_manifest(offsets, video_path=video_path, embed_url=args.embed_url)
        print(f'Configured {write_manifest(root, manifest)}')
        if args.verify:
            verify_and_prewarm(root)
    except (MediaError, OSError, ValueError) as exc:
        parser.exit(2, f'Calibration failed: {exc}\n')


if __name__ == '__main__':
    main()
