"""Offline synthetic metric tests with independently known arithmetic examples."""

from copy import deepcopy
from dataclasses import asdict, replace
import json
import socket

import pytest

from tacticscopilot.evidence_view import build_evidence_view, SourceIssue, PlayerObservation
from tacticscopilot.metrics import compute_panel_metrics

COUNT = "observed_defending_outfield_count"
DISTANCE = "nearest_observed_defender_distance"
HULL = "observed_defending_cohort_hull_area"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError("Metric tests must remain offline")
    monkeypatch.setattr("requests.sessions.Session.request", blocked)
    monkeypatch.setattr(socket.socket, "connect", blocked)


def player(x, y, actor=False, teammate=False, keeper=False):
    return dict(location=[x,y],actor=actor,teammate=teammate,keeper=keeper)


def view(defenders=((13,14),(17,14),(13,17)), extras=(), actor=True):
    e = dict(match_id=10,id="00000000-0000-4000-8000-000000000010",index=5,
             period=2,timestamp="00:04:03.123",team={"id":8},type={"id":43},
             position={"id":12},location=[10,10])
    f = dict(match_id=10,event_uuid=e["id"],visible_area=[0,0,80,0,80,80,0,80,0,0],
             freeze_frame=([player(10,10,actor=True,teammate=True)] if actor else []) +
                          [player(*p) for p in defenders] + list(extras))
    return build_evidence_view(10,e,f)


def test_three_four_five_triangle_and_half_base_height_area():
    v = view()
    r = compute_panel_metrics(v)
    # Actor (10,10), closest defender (13,14): sqrt(3^2+4^2)=5.
    assert r["metrics"][COUNT]["value"] == 3
    assert r["metrics"][DISTANCE]["value"] == 5
    # Right triangle has base 4, height 3: area = 6.
    assert r["metrics"][HULL]["value"] == 6
    assert all(m["status"] == "AVAILABLE" for m in r["metrics"].values())
    assert r["source"]["frame_reference"] == {
        "collection":"three-sixty","match_id":10,"event_uuid":v.event_uuid}
    assert r["source"]["index"] == 5 and r["source"]["timestamp"] == "00:04:03.123"
    assert r["benchmark_eligibility"] == "NOT_ASSESSED" and r["interpretation"] is None
    assert r["metrics"][DISTANCE]["unit"] == "StatsBomb_coordinate_units"
    assert r["metrics"][HULL]["unit"] == "StatsBomb_coordinate_units_squared"


def test_rectangle_interior_point_and_fractional_coordinates():
    # Rectangle 0.5 by 0.75, with one interior dot; actor-relative offsets .3/.4.
    r = compute_panel_metrics(view(((10.3,10.4),(10.8,10.4),(10.8,11.15),
                                   (10.3,11.15),(10.5,10.8))))
    assert r["metrics"][COUNT]["value"] == 5
    assert r["metrics"][DISTANCE]["value"] == pytest.approx(0.5,abs=1e-14)
    assert r["metrics"][HULL]["value"] == pytest.approx(0.375,abs=1e-14)


def test_teammates_and_both_goalkeepers_are_not_defenders():
    v = view(extras=(player(10,10,teammate=True), player(10,10,keeper=True),
                     player(10,10,teammate=True,keeper=True)))
    r = compute_panel_metrics(v)
    assert [r["metrics"][m]["value"] for m in (COUNT,DISTANCE,HULL)] == [3,5,6]
    assert r["metrics"][HULL]["required_source_rows"]["defenders"] == [1,2,3]


def test_duplicate_positions_are_row_observations_not_invented_identities():
    r = compute_panel_metrics(view(((13,14),(17,14),(13,17),(13,14))))
    assert [r["metrics"][m]["value"] for m in (COUNT,DISTANCE,HULL)] == [4,5,6]
    assert r["metrics"][HULL]["checks"]["distinct_defender_positions"] == 3
    assert r["uncertainty"]["duplicate_defender_positions"]


def test_no_defenders_count_zero_is_only_a_retained_row_count():
    r = compute_panel_metrics(view(()))
    assert r["metrics"][COUNT]["status"] == "AVAILABLE" and r["metrics"][COUNT]["value"] == 0
    for metric in (DISTANCE,HULL):
        assert r["metrics"][metric]["status"] == "UNAVAILABLE"
        assert r["metrics"][metric]["value"] is None
        assert r["metrics"][metric]["unavailable_reasons"]
    assert any("not absent" in s for s in r["limitations"])


@pytest.mark.parametrize("points", [((13,14),),((13,14),(17,14)),
    ((13,14),(13,14),(13,14)),((13,14),(14,15),(15,16)),
    ((13,14),(13.001,14),(13,14.001))])
def test_insufficient_or_degenerate_hull_unavailable_not_zero(points):
    r = compute_panel_metrics(view(points))
    assert r["metrics"][HULL]["status"] == "UNAVAILABLE"
    assert r["metrics"][HULL]["value"] is None
    assert r["metrics"][HULL]["unavailable_reasons"]
    assert r["metrics"][COUNT]["value"] == len(points)


def test_zero_distance_is_legitimate_observed_coincidence_not_pressure():
    r = compute_panel_metrics(view(((10,10),(12,10),(10,12))))
    assert r["metrics"][DISTANCE]["status"] == "AVAILABLE"
    assert r["metrics"][DISTANCE]["value"] == 0
    assert r["interpretation"] is None


def test_excluded_positions_never_enter_numeric_or_serialized_evidence():
    v = view(extras=(player(91.123456,40.654321),player(121.765432,81.234567)))
    r = compute_panel_metrics(v)
    assert [r["metrics"][m]["value"] for m in (COUNT,DISTANCE,HULL)] == [3,5,6]
    assert r["source_issue_codes"] == ["OUTSIDE_CAMERA","OUTSIDE_PITCH"]
    assert r["source_issues"] == [dict(code=i.code,source_rows=list(i.source_rows)) for i in v.issues]
    assert r["uncertainty"]["source_review_required"]
    serial = json.dumps(r,allow_nan=False)
    for coordinate in (91.123456,40.654321,121.765432,81.234567):
        assert str(coordinate) not in serial
    assert '"location"' not in serial


@pytest.mark.parametrize("kind", ["missing","outside","mismatch","opponent","keeper","two_actors","orientation","off_camera"])
def test_unreliable_actor_source_context_makes_metrics_unavailable(kind):
    v = view(actor=kind != "missing")
    if kind == "outside":
        # Genuine excluded actor constructed through the evidence builder.
        e = dict(match_id=10,id=v.event_uuid,index=5,period=2,timestamp=v.timestamp,
                 type={"id":43},team={"id":8},location=[90,40])
        f = dict(match_id=10,event_uuid=v.event_uuid,visible_area=[0,0,80,0,80,80,0,80,0,0],
                 freeze_frame=[player(90,40,actor=True,teammate=True),player(13,14)])
        v = build_evidence_view(10,e,f)
    elif kind != "missing":
        # Represent diagnostic results without changing any previous code.
        code = {"mismatch":"ACTOR_CORRESPONDENCE","opponent":"ACTOR_CORRESPONDENCE",
                "keeper":"ACTOR_KEEPER_CONTRADICTION","two_actors":"ACTOR_COUNT",
                "orientation":"POSSIBLE_ORIENTATION","off_camera":"EVENT_OFF_CAMERA"}[kind]
        v = replace(v,issues=(SourceIssue(code,(0,)),))
        if kind in {"mismatch","opponent"}: v = replace(v,actor_correspondence=False)
    r = compute_panel_metrics(v)
    assert all(m["status"] == "UNAVAILABLE" and m["value"] is None for m in r["metrics"].values())
    assert r["source_issue_codes"] and r["benchmark_eligibility"] == "NOT_ASSESSED"


def test_unknown_source_issue_is_preserved_and_blocks_calculation():
    v = replace(view(),issues=(SourceIssue("FUTURE_UNRESOLVED_SOURCE_CODE"),))
    r = compute_panel_metrics(v)
    assert r["source_issue_codes"] == ["FUTURE_UNRESOLVED_SOURCE_CODE"]
    assert all(m["status"] == "UNAVAILABLE" for m in r["metrics"].values())


@pytest.mark.parametrize("replacement", [
    dict(match_id=True),dict(event_uuid="bad"),dict(timestamp="bad"),dict(actor_correspondence="true"),
    dict(observed_players=[]),dict(issues=None),dict(actor_source_rows=[0]),dict(camera_polygon=()),
    dict(camera_area=-1),dict(pitch_intersection_area=0),dict(event_on_pitch=False),
    dict(event_off_camera=True),dict(observed_players=(None,)),
    dict(issues=(SourceIssue("OUTSIDE_CAMERA",(999,)),)),
])
def test_malformed_or_inconsistent_view_fails_closed(replacement):
    r = compute_panel_metrics(replace(view(),**replacement))
    assert all(m["status"] == "UNAVAILABLE" and m["value"] is None for m in r["metrics"].values())
    assert all(m["unavailable_reasons"][0]["code"] == "INVALID_EVIDENCE_VIEW" for m in r["metrics"].values())
    json.dumps(r,allow_nan=False)


@pytest.mark.parametrize("location", [(float("nan"),1),(121,40),(90,40),(True,1)])
def test_forged_observed_points_not_silently_used(location):
    v = view()
    v = replace(v,observed_players=v.observed_players+(PlayerObservation(4,location,False,False,False),))
    assert all(m["status"] == "UNAVAILABLE" for m in compute_panel_metrics(v)["metrics"].values())


def test_source_row_duplicates_and_removed_exclusion_warnings_fail_closed():
    v = view()
    duplicate = replace(v,observed_players=v.observed_players+(v.observed_players[1],))
    assert compute_panel_metrics(duplicate)["metrics"][COUNT]["value"] is None
    v = view(extras=(player(90,40),))
    assert compute_panel_metrics(replace(v,issues=()))["metrics"][COUNT]["value"] is None


@pytest.mark.parametrize("flag,value", [("actor",1),("teammate",None),("keeper","false")])
def test_malformed_observed_flags_cannot_change_the_cohort(flag, value):
    v = view()
    bad = replace(v.observed_players[1],**{flag:value})
    v = replace(v,observed_players=(v.observed_players[0],bad)+v.observed_players[2:])
    assert all(m["value"] is None and m["status"] == "UNAVAILABLE"
               for m in compute_panel_metrics(v)["metrics"].values())


@pytest.mark.parametrize("value", [None,{},[],"bad"])
def test_non_evidence_input_has_no_fabricated_source_or_zero(value):
    r = compute_panel_metrics(value)
    assert r["source"]["match_id"] is None and r["source"]["event_uuid"] is None
    assert all(m["value"] is None for m in r["metrics"].values())


def test_determinism_json_and_immutability():
    v = view(extras=(player(90,40),))
    before = deepcopy(asdict(v))
    result = compute_panel_metrics(v)
    serial = json.dumps(result,allow_nan=False)
    assert serial == json.dumps(compute_panel_metrics(v),allow_nan=False)
    assert json.loads(serial) == result and asdict(v) == before
    result["metrics"][COUNT]["checks"].clear()
    result["source_issues"].clear()
    assert json.dumps(compute_panel_metrics(v),allow_nan=False) == serial and asdict(v) == before


def test_hull_does_not_require_invented_fourth_defender_or_rounding():
    # Positive area just above the existing 1e-6 structural tolerance.
    r = compute_panel_metrics(view(((10,10),(10.002,10),(10,10.002))))
    assert r["metrics"][COUNT]["value"] == 3
    assert r["metrics"][HULL]["value"] == pytest.approx(0.000002,rel=1e-10)
    assert r["metrics"][HULL]["status"] == "AVAILABLE"
