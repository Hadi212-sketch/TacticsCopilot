import gzip
import hashlib
import json
from copy import deepcopy

import pytest

from tacticscopilot import skillcorner_pose_demo as demo


def _joint(x, y, z, error=8.0):
    return {'xyz': [x, y, z], 'p90_mae_cm': error}


def _rows():
    return [
        {'frame': 10, 'timestamp': '00:00:01.00', 'period': 2, 'player_data': [
            {'player_id': 20, 'is_detected': True, 'x': 2.5, 'y': -1.25,
             'joints': {'nose': _joint(2.4, -1.2, 1.7), 'neck': _joint(2.5, -1.2, 1.3)}},
            {'player_id': 10, 'is_detected': False, 'x': 99.0, 'y': 99.0,
             'joints': {'nose': _joint(99, 99, 2)}},
            {'player_id': 30, 'is_detected': True, 'x': -3, 'y': 4, 'joints': None},
        ]},
        {'frame': 11, 'timestamp': '00:00:01.04', 'period': 2, 'player_data': [
            {'player_id': 20, 'is_detected': True, 'x': 2.7, 'y': -1.0,
             'joints': {'nose': _joint(2.6, -1.0, 1.65)}},
            {'player_id': 30, 'is_detected': True, 'x': -2.5, 'y': 4.1, 'joints': None},
        ]},
    ]


def _write_gzip(path, rows):
    with gzip.open(path, 'wt', encoding='utf8') as out:
        for row in rows:
            out.write(json.dumps(row, separators=(',', ':')) + '\n')
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def test_authenticated_sample_projection_is_deterministic_and_source_safe(tmp_path, monkeypatch):
    path = tmp_path / 'sample.jsonl.gz'
    rows = _rows()
    before = deepcopy(rows)
    pin = _write_gzip(path, rows)
    monkeypatch.setattr(demo, 'SAMPLE_SHA256', pin)
    monkeypatch.setattr(demo, 'EXPECTED_FRAME_COUNT', 2)
    monkeypatch.setattr(demo, 'EXPECTED_JOINT_OBSERVATIONS', 3)

    first = demo.load_skillcorner_pose_demo(path)
    second = demo.load_skillcorner_pose_demo(path)
    assert first == second
    assert rows == before
    assert [frame['frame'] for frame in first['frames']] == [10, 11]
    assert first['frames'][0]['players'][0] == {
        'track': 'Track 01', 'x': 2.5, 'y': -1.25,
        'pose': [[2.4, -1.2, 1.7, 8.0], [2.5, -1.2, 1.3, 8.0]] + [None] * 27,
    }
    assert first['frames'][0]['players'][1]['track'] == 'Track 02'
    assert {player['track'] for frame in first['frames'] for player in frame['players']} == {'Track 01', 'Track 02'}
    assert all('player_id' not in player for frame in first['frames'] for player in frame['players'])
    assert first['frames'][0]['players'][1]['pose'] is None
    assert first['joint_observations'] == 3
    assert first['pose_rate_fps'] == 25 and first['tracking_rate_fps'] == 10
    assert 'not absolute height' in first['z_axis']
    assert first['source_match_id'] == 1925299


def test_sample_fingerprint_mismatch_fails_closed(tmp_path, monkeypatch):
    path = tmp_path / 'sample.jsonl.gz'
    _write_gzip(path, _rows())
    monkeypatch.setattr(demo, 'SAMPLE_SHA256', '0' * 64)
    with pytest.raises(ValueError, match='SKILLCORNER_SAMPLE_FINGERPRINT_MISMATCH'):
        demo.load_skillcorner_pose_demo(path)


@pytest.mark.parametrize('change,reason', [
    ('bad_flag', 'INVALID_SKILLCORNER_PLAYER_ROW'),
    ('bad_coordinate', 'INVALID_SKILLCORNER_PLAYER_POSITION'),
    ('bad_joint', 'INVALID_SKILLCORNER_JOINT_VALUES'),
    ('duplicate_frame', 'SKILLCORNER_FRAME_ORDER_MISMATCH'),
])
def test_malformed_source_records_are_not_silently_dropped(tmp_path, monkeypatch, change, reason):
    rows = _rows()
    monkeypatch.setattr(demo, 'EXPECTED_FRAME_COUNT', 2)
    monkeypatch.setattr(demo, 'EXPECTED_JOINT_OBSERVATIONS', 3)
    if change == 'bad_flag':
        rows[0]['player_data'][0]['is_detected'] = 1
    elif change == 'bad_coordinate':
        rows[0]['player_data'][0]['x'] = None
    elif change == 'bad_joint':
        rows[0]['player_data'][0]['joints']['nose']['p90_mae_cm'] = float('nan')
    else:
        rows[1]['frame'] = rows[0]['frame']
    path = tmp_path / 'sample.jsonl.gz'
    monkeypatch.setattr(demo, 'SAMPLE_SHA256', _write_gzip(path, rows))
    with pytest.raises(ValueError, match=reason):
        demo.load_skillcorner_pose_demo(path)


def test_missing_frame_or_joint_totals_do_not_become_empty_success(tmp_path, monkeypatch):
    rows = _rows()
    path = tmp_path / 'sample.jsonl.gz'
    monkeypatch.setattr(demo, 'EXPECTED_FRAME_COUNT', 3)
    monkeypatch.setattr(demo, 'EXPECTED_JOINT_OBSERVATIONS', 3)
    monkeypatch.setattr(demo, 'SAMPLE_SHA256', _write_gzip(path, rows))
    with pytest.raises(ValueError, match='SKILLCORNER_FRAME_COUNT_MISMATCH'):
        demo.load_skillcorner_pose_demo(path)

    monkeypatch.setattr(demo, 'EXPECTED_FRAME_COUNT', 2)
    monkeypatch.setattr(demo, 'EXPECTED_JOINT_OBSERVATIONS', 99)
    with pytest.raises(ValueError, match='SKILLCORNER_JOINT_COUNT_MISMATCH'):
        demo.load_skillcorner_pose_demo(path)
