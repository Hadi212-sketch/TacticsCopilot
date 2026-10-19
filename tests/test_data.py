"""Offline contract tests; every record below is synthetic, not downloaded data."""

from copy import deepcopy

import pytest
from requests.exceptions import ConnectionError

from tacticscopilot import data


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError("Offline tests must not access the network")
    monkeypatch.setattr("requests.sessions.Session.request", blocked)


@pytest.fixture
def records():
    # Deliberately not sorted by index or UUID: the join must preserve input order.
    events = [
        {"match_id": 10, "id": "synthetic-b", "index": 3, "period": 2,
         "timestamp": "00:00:01.234", "team": {"id": 7},
         "possession_team": {"id": 8}, "location": [7.5, 9.25]},
        {"match_id": 10, "id": "synthetic-a", "index": 1, "period": 1,
         "timestamp": "00:00:00.000", "duration": None},
    ]
    frames = [{"match_id": 10, "event_uuid": "synthetic-b",
               "visible_area": [1.25, 2, 90, 2, 90, 79, 1.25, 2],
               "freeze_frame": [
                   {"location": [117.125, -0.25], "actor": True,
                    "teammate": True, "keeper": False},
                   {"location": [19.5, 43.25], "actor": False,
                    "teammate": False, "keeper": True}],
               "future_source_field": {"preserve": True}}]
    return events, frames


@pytest.fixture
def api(monkeypatch, records):
    events, frames = records
    calls = []

    def matches(**kwargs):
        calls.append(("matches", kwargs))
        return {10: {"match_id": 10, "competition": {"competition_id": 43},
                     "season": {"season_id": 106}, "home_team": {"name": "Synthetic"}}}

    def event_source(**kwargs):
        calls.append(("events", kwargs))
        return deepcopy({e["id"]: e for e in events})

    def frame_source(**kwargs):
        calls.append(("frames", kwargs))
        return deepcopy(frames)

    monkeypatch.setattr(data.sb, "matches", matches)
    monkeypatch.setattr(data.sb, "events", event_source)
    monkeypatch.setattr(data.sb, "frames", frame_source)
    return calls


def test_join_order_missing_frame_and_source_preservation(records):
    events, frames = records
    before = deepcopy(records)
    joined = data.join_event_frames(10, events, frames)
    assert [row["event"] for row in joined] == events
    assert joined[0] == {"match_id": 10, "event": events[0], "frame": frames[0]}
    assert joined[1]["frame"] is None
    assert records == before
    # Outputs are independent; mutating them must not damage caller's records.
    joined[0]["frame"]["freeze_frame"][0]["location"][0] = 0
    joined[0]["event"]["team"]["id"] = 0
    assert records == before


def test_match_scoping_with_reused_uuid(records):
    events, frames = records
    other_events, other_frames = deepcopy(records)
    for record in other_events + other_frames:
        record["match_id"] = 11
    other_frames[0]["freeze_frame"][0]["location"] = [1, 2]
    assert data.join_event_frames(10, events, frames)[0]["frame"] == frames[0]
    assert data.join_event_frames(11, other_events, other_frames)[0]["frame"] == other_frames[0]
    with pytest.raises(data.DataValidationError, match="mismatched match_id"):
        data.join_event_frames(10, events, other_frames)
    with pytest.raises(data.DataValidationError, match="mismatched match_id"):
        data.join_event_frames(10, other_events, frames)


def test_uuid_join_is_independent_of_frame_order(records):
    events, frames = records
    second = deepcopy(frames[0])
    second["event_uuid"] = events[1]["id"]
    second["freeze_frame"][0]["location"] = [10, 20]
    joined = data.join_event_frames(10, events, [second, frames[0]])
    assert joined[0]["frame"] == frames[0]
    assert joined[1]["frame"] == second


def test_no_rotation_conversion_identity_or_suspect_frame_filtering(records):
    events, frames = records
    players = data.join_event_frames(10, events, frames)[0]["frame"]["freeze_frame"]
    assert players == frames[0]["freeze_frame"]
    assert players[0]["location"] == [117.125, -0.25]
    assert set(players[0]) == {"location", "actor", "teammate", "keeper"}
    assert events[0]["team"] != events[0]["possession_team"]


@pytest.mark.parametrize("which", ["event", "frame"])
def test_duplicate_detection(records, which):
    events, frames = records
    (events if which == "event" else frames).append(deepcopy((events if which == "event" else frames)[0]))
    with pytest.raises(data.DataValidationError, match="Duplicate"):
        data.join_event_frames(10, events, frames)


def test_orphans_raise_instead_of_disappearing(records):
    events, frames = records
    frames[0]["event_uuid"] = "synthetic-orphan"
    with pytest.raises(data.DataValidationError, match="Orphan"):
        data.join_event_frames(10, events, frames)


@pytest.mark.parametrize("area", [None, [], "absent"])
def test_unavailable_visible_area_preserved(records, area):
    events, frames = records
    if area == "absent":
        frames[0].pop("visible_area")
    else:
        frames[0]["visible_area"] = area
    assert data.join_event_frames(10, events, frames)[0]["frame"] == frames[0]


def test_empty_observations_and_no_actor_are_not_invented(records):
    events, frames = records
    for player in frames[0]["freeze_frame"]:
        player["actor"] = False
    assert data.join_event_frames(10, events, frames)[0]["frame"] == frames[0]
    frames[0]["freeze_frame"] = []
    assert data.join_event_frames(10, events, frames)[0]["frame"] == frames[0]
    assert all(r["frame"] is None for r in data.join_event_frames(10, events, []))
    assert data.join_event_frames(10, [], []) == []


@pytest.mark.parametrize("field,value", [
    ("id", None), ("index", True), ("period", 0), ("timestamp", "bad"),
    ("timestamp", "00:60:00.000"), ("match_id", None),
])
def test_malformed_events_raise(records, field, value):
    events, frames = records
    events[0][field] = value
    with pytest.raises(data.DataValidationError):
        data.join_event_frames(10, events, frames)


@pytest.mark.parametrize("field,value", [
    ("event_uuid", None), ("freeze_frame", None), ("freeze_frame", [None]),
    ("visible_area", [0, 1, 2]), ("visible_area", [0, 0, 1, 0, 1, 1, 2, 2]),
    ("visible_area", [0, 0, 1, float("nan"), 1, 1, 0, 0]),
])
def test_malformed_frames_raise(records, field, value):
    events, frames = records
    frames[0][field] = value
    with pytest.raises(data.DataValidationError):
        data.join_event_frames(10, events, frames)


@pytest.mark.parametrize("field,value", [
    ("actor", 1), ("teammate", None), ("keeper", "false"),
    ("location", [1]), ("location", [True, 2]), ("location", [float("inf"), 2]),
])
def test_malformed_players_raise(records, field, value):
    events, frames = records
    frames[0]["freeze_frame"][0][field] = value
    with pytest.raises(data.DataValidationError):
        data.join_event_frames(10, events, frames)


@pytest.mark.parametrize("events,frames", [(None, []), ([], None), ({}, []), ([], {})])
def test_invalid_containers(events, frames):
    with pytest.raises(data.DataValidationError):
        data.join_event_frames(10, events, frames)


def test_adapter_api_contract_and_nested_outputs(api, records):
    assert data.list_supported_matches()[0]["match_id"] == 10
    assert data.get_events(10) == records[0]
    assert data.get_frames(10) == records[1]
    assert data.get_joined_events(10) == data.join_event_frames(10, *records)
    assert all(kwargs["fmt"] == "dict" and kwargs["creds"] == {} for _, kwargs in api)
    assert all(kwargs["flatten_attrs"] is False for name, kwargs in api if name == "events")


@pytest.mark.parametrize("match_id", [True, 0, -1, "10", None, 999])
def test_invalid_or_unsupported_match_does_not_fetch_records(api, match_id):
    for function in (data.get_events, data.get_frames, data.get_joined_events):
        with pytest.raises(data.DataValidationError):
            function(match_id)
    assert all(name == "matches" for name, _ in api)


def test_request_failure_is_not_missing_frames(api, monkeypatch):
    def failed(**kwargs):
        raise ConnectionError("synthetic offline source failure")
    monkeypatch.setattr(data.sb, "frames", failed)
    with pytest.raises(data.DataAccessError) as error:
        data.get_frames(10)
    assert isinstance(error.value.__cause__, ConnectionError)


@pytest.mark.parametrize("source", [None, [], {}, {"wrong": {"id": "wrong"}}])
def test_malformed_event_source(api, monkeypatch, source):
    monkeypatch.setattr(data.sb, "events", lambda **kwargs: source)
    with pytest.raises(data.DataValidationError):
        data.get_events(10)


def test_empty_frame_source_is_explicit(api, monkeypatch):
    monkeypatch.setattr(data.sb, "frames", lambda **kwargs: [])
    assert data.get_frames(10) == []


@pytest.mark.parametrize("source", [None, {}, [{"match_id": 10, "id": "player-row"}]])
def test_invalid_or_flattened_frame_source(api, monkeypatch, source):
    monkeypatch.setattr(data.sb, "frames", lambda **kwargs: source)
    with pytest.raises(data.DataValidationError):
        data.get_frames(10)


def test_upstream_missing_required_field_is_reported(api, monkeypatch):
    def missing(**kwargs):
        raise KeyError("visible_area")
    monkeypatch.setattr(data.sb, "frames", missing)
    with pytest.raises(data.DataValidationError) as error:
        data.get_frames(10)
    assert isinstance(error.value.__cause__, KeyError)


def test_wrong_competition_metadata(monkeypatch):
    monkeypatch.setattr(data.sb, "matches", lambda **kwargs: {
        10: {"match_id": 10, "competition": {"competition_id": 9}, "season": {"season_id": 106}}
    })
    with pytest.raises(data.DataValidationError, match="outside competition"):
        data.list_supported_matches()
