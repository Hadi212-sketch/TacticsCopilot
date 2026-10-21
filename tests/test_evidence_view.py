"""Synthetic evidence-view contract tests; no downloaded fixtures or network."""

from copy import deepcopy
from dataclasses import FrozenInstanceError
import json
import socket

import pytest

from tacticscopilot.evidence_view import build_evidence_view, EvidenceViewError


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError("Evidence-view unit tests must remain offline")
    monkeypatch.setattr("requests.sessions.Session.request", blocked)
    monkeypatch.setattr(socket.socket, "connect", blocked)


def player(x, y, actor=False, teammate=False, keeper=False):
    return dict(location=[x, y], actor=actor, teammate=teammate, keeper=keeper)


@pytest.fixture
def records():
    e = dict(match_id=10, id="00000000-0000-4000-8000-000000000001", index=7,
             period=2, timestamp="00:04:12.345", type={"id": 43}, team={"id": 8},
             position={"id": 12}, location=[60, 40], possession_team={"id": 99})
    f = dict(match_id=10, event_uuid=e["id"], visible_area=[40,20,80,20,80,60,40,60,40,20],
             freeze_frame=[player(60,40,actor=True,teammate=True), player(50,30),
                           player(50,50), player(70,30), player(70,50),
                           player(75,40,keeper=True), player(60,55,teammate=True),
                           player(60,60,teammate=True,keeper=True)])
    return e, f


def build(records):
    return build_evidence_view(10, *records)


def test_observed_structure_and_source_metadata(records):
    v = build(records)
    assert len(v.observed_players) == 8 and v.excluded_rows == () and not v.issues
    assert [p.source_row_index for p in v.observed_defending_outfield] == [1,2,3,4]
    assert v.actor_observation == v.observed_players[0] and v.actor_correspondence
    assert (v.match_id, v.event_uuid, v.index, v.period, v.timestamp, v.actor_team_id) == (
        10, records[0]["id"], 7, 2, "00:04:12.345", 8)
    assert v.camera_area == v.pitch_intersection_area == 1600
    assert v.event_on_pitch and v.event_camera_covered
    # Opponents are relative to event actor, not possession team 99.
    assert v.observed_players[5].keeper and not v.observed_players[5].teammate
    assert v.observed_players[7].keeper and v.observed_players[7].teammate
    assert v.to_observed_payload()["benchmark_eligibility"] == "NOT_ASSESSED"


@pytest.mark.parametrize("point", [(40,20),(80,20),(80,60),(40,60),(40,40),(60,60)])
def test_camera_boundary_is_included(records, point):
    records[1]["freeze_frame"].append(player(*point))
    assert build(records).observed_players[-1].location == point


@pytest.mark.parametrize("point", [(0,0),(120,80),(0,40),(120,40)])
def test_pitch_boundary_is_included(records, point):
    records[1]["visible_area"] = [-10,-10,130,-10,130,90,-10,90,-10,-10]
    records[1]["freeze_frame"].append(player(*point))
    v = build(records)
    assert v.observed_players[-1].location == point
    assert v.pitch_intersection_area == 9600 and v.camera_polygon[0] == (-10,-10)


def test_exclusion_reasons_and_no_coordinate_leaks(records):
    f = records[1]
    # Unique sentinels cannot occur in retained players/polygon/metadata.
    points = [(91.123456,41.876543),(121.234567,81.765432)]
    f["freeze_frame"] += [player(*points[0],teammate=True), player(*points[1],keeper=True)]
    # Arbitrary source extras must never enter the allowlisted payload.
    f["secret_extra"] = {"location": points[0]}
    records[0]["extra"] = points[1]
    v = build(records)
    assert [r.source_row_index for r in v.excluded_rows] == [8,9]
    assert v.excluded_rows[0].reasons == ("OUTSIDE_CAMERA",)
    assert v.excluded_rows[1].reasons == ("OUTSIDE_CAMERA","OUTSIDE_PITCH")
    assert v.exclusion_counts == {"OUTSIDE_CAMERA":2,"OUTSIDE_PITCH":1}
    assert v.excluded_rows[0].teammate and v.excluded_rows[1].keeper
    assert all(not hasattr(r,"location") for r in v.excluded_rows)
    payload = v.to_observed_payload()
    serial = json.dumps(payload, allow_nan=False)
    for point in points:
        for coordinate in point:
            assert str(coordinate) not in serial and str(coordinate) not in repr(v)
    assert [p["source_row_index"] for p in payload["observed_players"]] == list(range(8))
    assert payload["excluded_source_rows"] == [
        {"source_row_index":8,"reasons":["OUTSIDE_CAMERA"]},
        {"source_row_index":9,"reasons":["OUTSIDE_CAMERA","OUTSIDE_PITCH"]}]
    # Full-source keeper ambiguity is retained even for an excluded keeper.
    assert {i.code for i in v.issues} == {"OUTSIDE_CAMERA","OUTSIDE_PITCH","MULTIPLE_KEEPERS"}


def test_outside_pitch_inside_polygon_is_not_observed(records):
    records[1]["visible_area"] = [-10,-10,130,-10,130,90,-10,90,-10,-10]
    records[1]["freeze_frame"].append(player(125,40))
    v = build(records)
    assert v.excluded_rows[0].reasons == ("OUTSIDE_PITCH",)
    assert v.exclusion_counts == {"OUTSIDE_CAMERA":0,"OUTSIDE_PITCH":1}


def test_determinism_no_aliases_and_frozen_values(records):
    before = deepcopy(records)
    v = build(records)
    assert build(records) == v and records == before
    assert json.dumps(v.to_observed_payload()) == json.dumps(build(records).to_observed_payload())
    payload = v.to_observed_payload()
    payload["observed_players"][0]["location"][0] = -999
    payload["visibility"]["camera_polygon"][0][0] = -999
    payload["limitations"].clear()
    assert v == build(before) and records == before
    records[1]["freeze_frame"][0]["location"][0] = 999
    records[1]["visible_area"][0] = 999
    assert v == build(before)
    with pytest.raises(FrozenInstanceError):
        v.observed_players[0].actor = False


@pytest.mark.parametrize("field", ["match_id","id","index","period","timestamp","type","team","location"])
def test_missing_required_event_field(records, field):
    del records[0][field]
    with pytest.raises(EvidenceViewError): build(records)


@pytest.mark.parametrize("field,value", [("index",True),("period",0),("timestamp","00:99:00.000"),
    ("id","not-a-uuid"),("id",None),("team",{"id":False}),("type",{}),
    ("location",[1]),("location",[1,2,3]),("location",[True,1]),
    ("location",[float("nan"),1]),("location",[float("inf"),1]),("location",[10**500,1]),
    ("off_camera",None),("off_camera",1),("position",None),("position",{"id":"1"})])
def test_malformed_event_fields_fail_without_partial_view(records, field, value):
    records[0][field] = value
    with pytest.raises(EvidenceViewError) as exc: build(records)
    assert exc.value.code == "INVALID_STRUCTURE"


@pytest.mark.parametrize("flag", ["actor","teammate","keeper"])
@pytest.mark.parametrize("value", [None,0,1,"false",[],{}])
def test_unknown_flags_on_excluded_row_cannot_be_dropped(records, flag, value):
    records[1]["freeze_frame"].append(player(999,999))
    records[1]["freeze_frame"][-1][flag] = value
    with pytest.raises(EvidenceViewError) as exc: build(records)
    assert exc.value.field == "frame.freeze_frame[8]."+flag


@pytest.mark.parametrize("field", ["location","actor","teammate","keeper"])
def test_missing_player_fields(records, field):
    del records[1]["freeze_frame"][0][field]
    with pytest.raises(EvidenceViewError): build(records)


@pytest.mark.parametrize("players", [None,{},[None],[{"location":[0,float("inf")]}]])
def test_invalid_player_structure(records, players):
    records[1]["freeze_frame"] = players
    with pytest.raises(EvidenceViewError): build(records)


@pytest.mark.parametrize("area", [None,[],[0,0,120,0,120,80,0,80],
    [0,0,120,80,0,80,120,0,0,0],[0,0,1,0,2,0,0,0],
    [0,0,0,0,0,0,0,0],[0,0,1,0,0,0],
    [0,0,1e-4,0,1e-4,1e-4,0,1e-4,0,0],
    [200,0,220,0,220,20,200,20,200,0],
    [0,0,120,0,float("nan"),80,0,80,0,0]])
def test_invalid_polygon_not_repaired(records, area):
    records[1]["visible_area"] = area
    with pytest.raises(EvidenceViewError): build(records)
    assert records[1]["visible_area"] is area


@pytest.mark.parametrize("target,field,value", [(0,"match_id",11),(1,"match_id",11),
    (1,"match_id",None),(1,"event_uuid","00000000-0000-4000-8000-000000000002")])
def test_scoped_identity(records, target, field, value):
    records[target][field] = value
    with pytest.raises(EvidenceViewError): build(records)


def test_missing_and_malformed_frame(records):
    with pytest.raises(EvidenceViewError, match="FRAME_MISSING"):
        build_evidence_view(10, records[0], None)
    with pytest.raises(EvidenceViewError): build_evidence_view(10, records[0], [])
    with pytest.raises(EvidenceViewError): build_evidence_view(True, *records)
    with pytest.raises(EvidenceViewError): build_evidence_view(10, None, records[1])


@pytest.mark.parametrize("change,expected", [("no_actor","ACTOR_COUNT"),("two_actors","ACTOR_COUNT"),
    ("opponent_actor","ACTOR_CORRESPONDENCE"),("moved_actor","ACTOR_CORRESPONDENCE"),
    ("off_camera_actor","ACTOR_NOT_OBSERVED"),("keeper_actor","ACTOR_KEEPER_CONTRADICTION"),
    ("two_keepers","MULTIPLE_KEEPERS"),("off_camera_event","EVENT_OFF_CAMERA")])
def test_contradictions_stay_diagnostics_not_eligibility(records, change, expected):
    e,f = records; ps = f["freeze_frame"]
    if change == "no_actor": ps[0]["actor"] = False
    if change == "two_actors": ps[1]["actor"] = True
    if change == "opponent_actor": ps[0]["teammate"] = False
    if change == "moved_actor": ps[0]["location"] = [62,40]
    if change == "off_camera_actor": ps[0]["location"] = [90,40]
    if change == "keeper_actor": ps[0]["keeper"] = True
    if change == "two_keepers": ps[1]["keeper"] = True
    if change == "off_camera_event": e["off_camera"] = True
    v = build(records)
    assert expected in {i.code for i in v.issues}
    assert v.to_observed_payload()["benchmark_eligibility"] == "NOT_ASSESSED"
    if change in {"no_actor","two_actors","off_camera_actor"}: assert v.actor_observation is None


def test_orientation_flag_without_rotation(records):
    e,f = records
    e["location"] = [45,30]; f["freeze_frame"][0]["location"] = [75,50]
    v = build(records)
    assert "POSSIBLE_ORIENTATION" in {i.code for i in v.issues}
    assert v.actor_observation.location == (75,50)


def test_excluded_actor_coordinates_never_leak_via_event_or_actor(records):
    location = [93.123456,47.654321]
    records[0]["location"] = location.copy()
    records[1]["freeze_frame"][0]["location"] = location.copy()
    v = build(records)
    assert v.actor_correspondence and v.actor_observation is None
    payload = v.to_observed_payload()
    assert payload["actor_observed_row"] is None
    assert "ACTOR_NOT_OBSERVED" in {i["code"] for i in payload["source_issues"]}
    assert all(str(n) not in json.dumps(payload) for n in location)


def test_original_units_and_fractional_positions_preserved(records):
    records[1]["freeze_frame"][1]["location"] = [43.123456789,37.987654321]
    v = build(records)
    assert v.observed_players[1].location == (43.123456789,37.987654321)
    assert v.to_observed_payload()["observed_players"][1]["location"] == [43.123456789,37.987654321]


def test_optional_absence_differs_from_false_and_null(records):
    v = build(records)
    assert v.event_off_camera is None
    records[0]["off_camera"] = False
    assert build(records).event_off_camera is False
    del records[0]["position"]
    assert build(records).actor_position_id is None


def test_no_minimum_defender_or_local_eligibility_gate(records):
    records[1]["freeze_frame"] = records[1]["freeze_frame"][:1]
    v = build(records)
    assert v.observed_defending_outfield == () and not v.issues
    assert v.to_observed_payload()["benchmark_eligibility"] == "NOT_ASSESSED"


def test_event_coordinate_reviews_not_repaired(records):
    records[0]["location"] = [125,40]
    v = build(records)
    assert {"EVENT_OUTSIDE_PITCH","EVENT_OUTSIDE_CAMERA","ACTOR_CORRESPONDENCE"} <= {i.code for i in v.issues}
    assert records[0]["location"] == [125,40]


def test_empty_frame_is_uncertain_not_missing_frame_or_zero_defenders_on_field(records):
    records[1]["freeze_frame"] = []
    v = build(records)
    assert v.actor_observation is None and v.issues[0].code == "ACTOR_COUNT"
    assert v.to_observed_payload()["visibility"]["observed_count"] == 0
    assert any("not absent" in s for s in v.to_observed_payload()["limitations"])
