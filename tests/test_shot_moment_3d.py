"""Synthetic, offline checks for the match-linked StatsBomb shot scene."""

from copy import deepcopy
import json

import pytest

from tacticscopilot.match_browser import build_overview
from tacticscopilot.shot_moment_3d import (
    ShotSceneUnavailable,
    build_shot_moment_scene,
    shot_scene_availability,
)


UID = "00000000-0000-4000-8000-000000000123"


def records():
    event = {
        "id": UID, "match_id": 10, "index": 7, "period": 2,
        "timestamp": "00:20:00.000", "minute": 65, "second": 12,
        "type": {"id": 16, "name": "Shot"},
        "team": {"id": 1, "name": "Synthetic attack"},
        "player": {"id": 11, "name": "Synthetic shooter"},
        "position": {"id": 23, "name": "Center Forward"},
        "location": [105.25, 40.5],
        "shot": {"outcome": {"id": 97, "name": "Goal"},
                 "type": {"id": 87, "name": "Open Play"},
                 "end_location": [120.0, 39.2, 1.4]},
    }
    frame = {
        "match_id": 10, "event_uuid": UID,
        "visible_area": [40, 0, 120, 0, 120, 80, 40, 80, 40, 0],
        "freeze_frame": [
            {"location": [105.25, 40.5], "actor": True, "teammate": True, "keeper": False},
            {"location": [99.5, 34.25], "actor": False, "teammate": True, "keeper": False},
            {"location": [111.75, 43.5], "actor": False, "teammate": False, "keeper": False},
            {"location": [118.0, 40.0], "actor": False, "teammate": False, "keeper": True},
            {"location": [20.0, 40.0], "actor": False, "teammate": False, "keeper": False},
        ],
    }
    return event, frame


def test_scene_uses_authenticated_event_and_observed_rows_without_repair():
    event, frame = records()
    before = deepcopy((event, frame))
    scene = build_shot_moment_scene(10, event, frame)
    assert scene["status"] == "AVAILABLE"
    assert scene["source"]["event_uuid"] == UID
    assert scene["source"]["event_index"] == 7
    assert scene["shot"] == {"outcome": "Goal", "type": "Open Play"}
    assert scene["coordinates"]["event_location"] == [105.25, 40.5]
    assert scene["coordinates"]["shot_end_location_3d"] == [120.0, 39.2, 1.4]
    assert scene["visibility"]["actor_source_row"] == 0
    assert scene["visibility"]["observed_player_count"] == 4
    assert scene["visibility"]["observed_defending_outfield_count"] == 1
    assert scene["visibility"]["excluded_player_count"] == 1
    assert scene["visibility"]["source_issue_codes"] == ["OUTSIDE_CAMERA"]
    assert [p["source_row_index"] for p in scene["coordinates"]["observed_players"]] == [0, 1, 2, 3]
    assert scene["coordinates"]["observed_players"][2]["teammate"] is False
    assert scene["coordinates"]["observed_players"][3]["goalkeeper"] is True
    encoded = json.dumps(scene, sort_keys=True)
    assert "[20.0, 40.0]" not in encoded and "trajectory" not in encoded and "player_id" not in encoded
    assert scene["benchmark_eligibility"] == "NOT_ASSESSED"
    assert (event, frame) == before


def test_scene_is_deterministic_and_keeps_exclusion_warning():
    event, frame = records()
    assert build_shot_moment_scene(10, event, frame) == build_shot_moment_scene(10, event, frame)


@pytest.mark.parametrize("endpoint", [None, [120.0, 40.0], [120.0, 40.0, None],
                                       [120.0, 40.0, float("nan")], [121.0, 40.0, 1.0],
                                       [120.0, 40.0, -0.2]])
def test_missing_malformed_or_undrawable_3d_endpoint_fails_closed(endpoint):
    event, frame = records()
    event["shot"]["end_location"] = endpoint
    with pytest.raises(ShotSceneUnavailable):
        build_shot_moment_scene(10, event, frame)


def test_missing_frame_and_wrong_uuid_or_match_never_substitute():
    event, frame = records()
    with pytest.raises(ShotSceneUnavailable, match="NO_360_FRAME"):
        build_shot_moment_scene(10, event, None)
    frame["event_uuid"] = "00000000-0000-4000-8000-000000000124"
    assert shot_scene_availability(10, event, frame) == {"available": False, "reason": "SOURCE_FRAME_INVALID"}
    event, frame = records()
    frame["match_id"] = 11
    assert shot_scene_availability(10, event, frame)["available"] is False


def test_non_shot_and_mismatched_source_enums_are_not_reinterpreted():
    event, frame = records()
    event["type"] = {"id": 30, "name": "Pass"}
    with pytest.raises(ShotSceneUnavailable, match="NOT_A_SHOT_EVENT"):
        build_shot_moment_scene(10, event, frame)
    event, frame = records()
    event["shot"]["outcome"] = {"id": 97, "name": "Saved"}
    with pytest.raises(ShotSceneUnavailable, match="SHOT_CLASSIFICATION_UNVERIFIED"):
        build_shot_moment_scene(10, event, frame)


def test_invalid_camera_polygon_and_actor_mismatch_are_not_repaired():
    event, frame = records()
    frame["visible_area"] = [0, 0, 120, 80, 0, 80, 120, 0, 0, 0]
    assert shot_scene_availability(10, event, frame)["available"] is False
    event, frame = records()
    frame["freeze_frame"][0]["teammate"] = False
    assert shot_scene_availability(10, event, frame) == {
        "available": False, "reason": "ACTOR_OR_EVENT_NOT_CAMERA_VERIFIED"}


@pytest.mark.parametrize('shot_type', [{'id': 87, 'name': 'Open Play'}, {'id': 62, 'name': 'Free Kick'}])
def test_key_moment_and_selected_sequence_expose_only_scene_availability(shot_type):
    event, frame = records()
    event['shot']['type'] = shot_type
    candidate = {label: {"id": UID} for label in ("T0", "T1", "T2")}
    summary = build_overview(10, [event], [frame], [candidate])
    assert summary["moments"][0]["three_d_available"] is True
    assert summary["candidate_shot_3d"] == {UID: {"available": True, "reason": None}}
    assert "coordinates" not in json.dumps(summary)
    summary = build_overview(10, [event], [], [])
    assert summary["moments"][0]["three_d_available"] is False
    assert summary["moments"][0]["three_d_reason"] == "NO_360_FRAME"


def test_web_advertises_scene_capability_and_removes_unrelated_pose_panel():
    from itertools import islice
    from tacticscopilot.web import ASSETS, Prototype
    from tacticscopilot.mcp_tools import TOOL_NAMES

    app = Prototype()
    try:
        assert app.status()["match_linked_3d_scene"] == "match-linked-shot-scene-v1"
        with (ASSETS / "index.html").open(encoding="utf-8") as page:
            html = ''.join(islice(page, 315, 480))
        assert "shot3d-modal" in html and "pose-lab" not in html
        assert TOOL_NAMES == ("find_match", "find_transition_events", "get_360_frame",
                              "compute_tactical_metrics", "render_tactical_storyboard")
    finally:
        app.close()
