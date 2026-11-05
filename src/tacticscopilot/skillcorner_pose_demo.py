"""Bounded, read-only adapter for SkillCorner's published body-pose sample.

This is an optional, separate-source demonstration. It never joins the sample
to StatsBomb events and never sends data to an AI service.
"""
from gzip import open as gzip_open
from hashlib import sha256
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SAMPLE_PATH = ROOT / '.local_corpus/skillcorner_bodypose/sample_1925299_phase406.jsonl.gz'
SAMPLE_SHA256 = 'EB10F537C5C3B3C80018D5670F16CB788B14A3529D0BE0B36A077BD1B41AEB4A'
SAMPLE_MATCH_ID = 1925299
EXPECTED_FRAME_COUNT = 309
EXPECTED_JOINT_OBSERVATIONS = 143_637
MAX_COMPRESSED_BYTES = 3 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 40 * 1024 * 1024

JOINT_NAMES = (
    'nose', 'neck', 'lEye', 'rEye', 'lEar', 'rEar', 'lShoulder', 'rShoulder',
    'lElbow', 'rElbow', 'lWrist', 'rWrist', 'lThumb', 'rThumb', 'lPinky',
    'rPinky', 'midHip', 'lHip', 'rHip', 'lKnee', 'rKnee', 'lAnkle', 'rAnkle',
    'lHeel', 'rHeel', 'lBigToe', 'rBigToe', 'lSmallToe', 'rSmallToe',
)


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _joint_row(joint):
    if joint is None:
        return None
    if type(joint) is not dict or set(joint) != {'xyz', 'p90_mae_cm'}:
        raise ValueError('INVALID_SKILLCORNER_JOINT_RECORD')
    xyz = joint['xyz']
    error = joint['p90_mae_cm']
    if (type(xyz) is not list or len(xyz) != 3 or not all(_number(v) for v in xyz)
            or not _number(error) or error < 0):
        raise ValueError('INVALID_SKILLCORNER_JOINT_VALUES')
    return [*xyz, error]


def load_skillcorner_pose_demo(path=SAMPLE_PATH):
    """Read and authenticate the one small official sample for local display.

    Player IDs are remapped to clip-local anonymous track slots. Only rows the
    source marks as directly detected are included; missing poses stay null.
    """
    path = Path(path).resolve(strict=True)
    if path.stat().st_size > MAX_COMPRESSED_BYTES:
        raise ValueError('SKILLCORNER_SAMPLE_SIZE_LIMIT')
    digest = sha256(path.read_bytes()).hexdigest().upper()
    if digest != SAMPLE_SHA256:
        raise ValueError('SKILLCORNER_SAMPLE_FINGERPRINT_MISMATCH')

    raw_frames = []
    uncompressed = 0
    with gzip_open(path, 'rt', encoding='utf8') as source:
        for line in source:
            uncompressed += len(line.encode('utf8'))
            if uncompressed > MAX_UNCOMPRESSED_BYTES or len(raw_frames) >= EXPECTED_FRAME_COUNT:
                raise ValueError('SKILLCORNER_SAMPLE_BOUNDS_EXCEEDED')
            row = json.loads(line)
            if (type(row) is not dict or type(row.get('frame')) is not int
                    or type(row.get('period')) is not int or type(row.get('timestamp')) is not str
                    or type(row.get('player_data')) is not list):
                raise ValueError('INVALID_SKILLCORNER_FRAME')
            raw_frames.append(row)
    if len(raw_frames) != EXPECTED_FRAME_COUNT:
        raise ValueError('SKILLCORNER_FRAME_COUNT_MISMATCH')

    ids = set()
    joint_observations = 0
    previous = None
    for row in raw_frames:
        if previous is not None and row['frame'] <= previous:
            raise ValueError('SKILLCORNER_FRAME_ORDER_MISMATCH')
        previous = row['frame']
        for player in row['player_data']:
            if (type(player) is not dict or type(player.get('is_detected')) is not bool
                    or type(player.get('player_id')) is not int):
                raise ValueError('INVALID_SKILLCORNER_PLAYER_ROW')
            if player['is_detected'] is not True:
                continue
            if not _number(player.get('x')) or not _number(player.get('y')):
                raise ValueError('INVALID_SKILLCORNER_PLAYER_POSITION')
            ids.add(player['player_id'])
            joints = player.get('joints')
            if joints is not None:
                if type(joints) is not dict or set(joints) - set(JOINT_NAMES):
                    raise ValueError('INVALID_SKILLCORNER_POSE')
                joint_observations += sum(value is not None for value in joints.values())
                for value in joints.values():
                    _joint_row(value)

    if joint_observations != EXPECTED_JOINT_OBSERVATIONS:
        raise ValueError('SKILLCORNER_JOINT_COUNT_MISMATCH')
    slots = {player_id: f'Track {index + 1:02d}' for index, player_id in enumerate(sorted(ids))}
    frames = []
    direct_count = pose_player_count = 0
    for row in raw_frames:
        players = []
        for player in row['player_data']:
            if player['is_detected'] is not True:
                continue
            joints = player.get('joints')
            pose = None
            if joints is not None:
                pose = [_joint_row(joints.get(name)) for name in JOINT_NAMES]
                pose_player_count += 1
            players.append(dict(track=slots[player['player_id']], x=player['x'], y=player['y'], pose=pose))
            direct_count += 1
        frames.append(dict(frame=row['frame'], timestamp=row['timestamp'], period=row['period'], players=players))

    return dict(
        source='SkillCorner Open Data · Body Pose',
        source_match_id=SAMPLE_MATCH_ID,
        fixture='Brisbane Roar v Perth Glory',
        source_sample='12.3-second second-half quick-break sample · phase 406',
        license='MIT · credit SkillCorner',
        sample_sha256=SAMPLE_SHA256.lower(),
        position_units='metres',
        pose_rate_fps=25,
        tracking_rate_fps=10,
        z_axis='relative to player centroid; not absolute height above the pitch',
        player_identity='clip-local anonymous provider tracks; no names exposed',
        pose_error='Each joint includes a source-predicted p90 error in centimetres.',
        frame_count=len(frames),
        direct_player_rows=direct_count,
        player_frames_with_pose=pose_player_count,
        joint_observations=joint_observations,
        joint_names=list(JOINT_NAMES),
        frames=frames,
        limitations=[
            'Separate A-League SkillCorner sample; not joined to the selected StatsBomb match or World Cup event IDs.',
            'Only directly detected player rows are displayed; absent or unresolved poses remain blank.',
            'Player x/y positions are interpolated from the source 10 fps tracking to the 25 fps pose rate.',
            'The z coordinate is relative to each player centroid, not a pitch-calibrated absolute height.',
            'Provider track IDs can be imperfect; colors identify clip-local tracks, not named people.',
            'This is a pose-data demonstration, not a StatsBomb sequence, benchmark case, or match-video replay.',
        ],
    )
