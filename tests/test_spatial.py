"""Synthetic spatial eligibility tests. No downloaded match fixtures or network."""

from copy import deepcopy

import pytest

from tacticscopilot.spatial import screen_spatial_candidate


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError("Spatial unit tests must remain offline")
    monkeypatch.setattr("requests.sessions.Session.request", blocked)


def rectangle(left=0, bottom=0, right=120, top=80):
    return [left, bottom, right, bottom, right, top, left, top, left, bottom]


def player(x, y, actor=False, teammate=False, keeper=False):
    return {"location": [x, y], "actor": actor, "teammate": teammate, "keeper": keeper}


@pytest.fixture
def records():
    events = [{"match_id": 10, "id": f"synthetic-spatial-{i}", "index": i,
               "period": 1, "timestamp": f"00:00:0{2*i-1}.000", "type": {"id": 43},
               "team": {"id": 8}, "location": [55 + 5 * i, 40], "position": {"id": 12}}
              for i in range(1, 4)]
    frames = [{"match_id": 10, "event_uuid": e["id"], "visible_area": rectangle(),
               "freeze_frame": [player(*e["location"], actor=True, teammate=True),
                    player(58, 30), player(58, 50), player(78, 30), player(78, 50)]}
              for e in events]
    candidate = {"candidate_id": "10:1:synthetic-spatial-1", "semantic_status": "SEMANTIC_CANDIDATE",
                 "A": 7, "B": 8, "anchor_confirmed": True, "reasons": [],
                 "gain": events[0], "T0": events[0], "T1": events[1], "T2": events[2]}
    return candidate, events, frames


def screen(records):
    return screen_spatial_candidate(10, *records)


def test_valid_three_frame_screen(records):
    r = screen(records)
    assert r["status"] == "PASS_SCREEN" and r["reasons"] == []
    assert r["common"]["coverage_fraction"] == 1
    assert r["common"]["shared_defender_counts"] == [4, 4, 4]
    assert r["common"]["defender_count_ratio"] == 1
    assert all(p["defender_count"] == 4 for p in r["panels"].values())


@pytest.mark.parametrize("area", [None, [], [0, 0, 120, 0, 120, 80, 0, 80],
    [0, 0, 120, 80, 0, 80, 120, 0, 0, 0], [0, 0, 60, 0, 120, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0], [float("nan"), 0, 120, 0, 120, 80, 0, 0]])
def test_invalid_polygon_is_not_repaired(records, area):
    records[2][0]["visible_area"] = area
    before = deepcopy(records)
    r = screen(records)
    assert "REJECT_VISIBILITY" in r["reasons"] and r["status"] == "REJECT"
    assert r["panels"]["T0"]["gates"]["local_coverage"] == "NOT_EVALUATED"
    assert r["common"]["gates"]["coverage"] == "NOT_EVALUATED"
    assert records[2][0]["visible_area"] is area
    # NaN is not compared through ordinary equality.
    assert records[2][1:] == before[2][1:]


def test_camera_polygon_can_extend_off_pitch(records):
    records[2][0]["visible_area"] = rectangle(-20, -20, 140, 100)
    r = screen(records)
    assert r["status"] == "PASS_SCREEN"
    assert r["panels"]["T0"]["polygon_area"] == 19200
    assert r["panels"]["T0"]["pitch_clipped_area"] == 9600
    assert records[2][0]["visible_area"][0] == -20


@pytest.mark.parametrize("count", [0, 2])
def test_actor_count_is_review(records, count):
    ps = records[2][0]["freeze_frame"]
    ps[0]["actor"] = count > 0
    if count == 2:
        ps[1]["actor"] = True
    r = screen(records)
    assert r["status"] == "REVIEW" and "REVIEW_ACTOR" in r["reasons"]


@pytest.mark.parametrize("flag,value", [("actor", None), ("teammate", 1), ("keeper", "false")])
def test_malformed_boolean_flags_are_structure_failure(records, flag, value):
    records[2][0]["freeze_frame"][0][flag] = value
    r = screen(records)
    assert "REJECT_STRUCTURE" in r["reasons"] and r["status"] == "REJECT"
    assert r["panels"]["T0"]["gates"]["actor"] == "NOT_EVALUATED"


def test_missing_actor_flag_is_not_false(records):
    del records[2][0]["freeze_frame"][0]["actor"]
    assert "REJECT_STRUCTURE" in screen(records)["reasons"]


def test_actor_must_be_event_teammate(records):
    records[2][0]["freeze_frame"][0]["teammate"] = False
    assert "REVIEW_ACTOR" in screen(records)["reasons"]


def test_event_actor_team_must_be_gaining_team(records):
    records[1][0]["team"] = {"id": 7}
    r = screen(records)
    assert r["status"] == "REVIEW" and "REVIEW_ACTOR" in r["reasons"]
    assert r["panels"]["T0"]["team_id"] == 7


@pytest.mark.parametrize("value,review", [(False, False), (True, True), (None, True)])
def test_explicit_off_camera_values_are_not_conflated(records, value, review):
    records[1][0]["off_camera"] = value
    r = screen(records)
    assert ("REVIEW_SOURCE" in r["reasons"]) is review
    assert (r["status"] == "REVIEW") is review


@pytest.mark.parametrize("distance,ok", [(1, True), (1.000001, False)])
def test_actor_tolerance_inclusive(records, distance, ok):
    records[2][0]["freeze_frame"][0]["location"][0] += distance
    r = screen(records)
    assert r["panels"]["T0"]["gates"]["actor"] is ok
    assert ("REVIEW_ACTOR" in r["reasons"]) is not ok


def test_orientation_discrepancy_is_diagnostic_only(records):
    records[1][0]["location"] = [30, 20]
    records[2][0]["freeze_frame"][0]["location"] = [90, 60]
    before = deepcopy(records)
    r = screen(records)
    assert {"REVIEW_ACTOR", "REVIEW_ORIENTATION"} <= set(r["reasons"])
    assert r["panels"]["T0"]["rotated_actor_distance"] == 0
    assert records == before and r["coordinate_transform"] == "none"


def test_outside_camera_players_are_flagged_and_not_counted(records):
    records[2][0]["visible_area"] = rectangle(0, 0, 70, 80)
    r = screen(records)
    assert {"REVIEW_MANUAL_PLACEMENT", "REJECT_DEFENDER_COVERAGE"} <= set(r["reasons"])
    assert r["panels"]["T0"]["defender_count"] == 2
    assert r["panels"]["T0"]["outside_camera_rows"] == [3, 4]


def test_polygon_boundary_points_are_observed(records):
    records[2][0]["visible_area"] = rectangle(0, 0, 78, 80)
    r = screen(records)
    assert r["panels"]["T0"]["defender_count"] == 4
    assert r["panels"]["T0"]["outside_camera_rows"] == []


def test_keepers_and_teammates_are_not_outfield_defenders(records):
    records[2][0]["freeze_frame"][1]["keeper"] = True
    records[2][0]["freeze_frame"][2]["teammate"] = True
    r = screen(records)
    assert r["panels"]["T0"]["defender_count"] == 2
    assert "REJECT_DEFENDER_COVERAGE" in r["reasons"]


@pytest.mark.parametrize("cutoff,ok", [(12, True), (11.99999, False)])
def test_local_coverage_eighty_percent_boundary(records, cutoff, ok):
    records[1][0]["location"] = [3, 40]
    records[2][0]["freeze_frame"][0]["location"] = [3, 40]
    records[2][0]["visible_area"] = rectangle(0, 0, cutoff, 80)
    r = screen(records)
    assert r["panels"]["T0"]["local_window_area"] == 360
    assert r["panels"]["T0"]["gates"]["local_coverage"] is ok


def test_uncovered_event_fails_even_if_local_fraction_is_high(records):
    # A narrow notch excludes the event but removes little local window area.
    records[2][0]["visible_area"] = [0,0,120,0,120,80,61,80,61,39,59,39,59,80,0,80,0,0]
    r = screen(records)
    assert r["panels"]["T0"]["local_coverage_fraction"] > .8
    assert r["panels"]["T0"]["event_covered"] is False
    assert "REJECT_LOCAL_COVERAGE" in r["reasons"]


def test_common_intersection_can_be_empty(records):
    records[2][0]["visible_area"] = rectangle(0, 0, 50, 80)
    records[2][2]["visible_area"] = rectangle(70, 0, 120, 80)
    r = screen(records)
    assert r["common"]["area"] == 0 and r["common"]["coverage_fraction"] == 0
    assert "REJECT_COMPARABILITY" in r["reasons"]


@pytest.mark.parametrize("overlap,ok", [(40, True), (39.99999, False)])
def test_common_fraction_fifty_percent_boundary(records, overlap, ok):
    records[2][0]["visible_area"] = rectangle(0, 0, 80, 80)
    records[2][2]["visible_area"] = rectangle(80-overlap, 0, 160-overlap, 80)
    r = screen(records)
    assert r["common"]["gates"]["coverage"] is ok


@pytest.mark.parametrize("extra,ok", [(2, True), (3, False)])
def test_defender_count_ratio_two_thirds(records, extra, ok):
    records[2][2]["freeze_frame"].extend(player(60+i, 35) for i in range(extra))
    r = screen(records)
    assert r["common"]["gates"]["defender_ratio"] is ok


def test_shared_region_requires_three_defenders_per_panel(records):
    # Common region covers x<=65; only two T0 defenders remain there.
    records[2][2]["visible_area"] = rectangle(0, 0, 65, 80)
    r = screen(records)
    assert r["common"]["shared_defender_counts"][0] == 2
    assert r["common"]["gates"]["shared_counts"] is False
    assert "REJECT_COMPARABILITY" in r["reasons"]


def test_noncollinear_and_shared_hull_degeneracy(records):
    for p in records[2][0]["freeze_frame"][1:]:
        p["location"][1] = 30
    r = screen(records)
    assert r["panels"]["T0"]["defender_hull_area"] == 0
    assert r["common"]["gates"]["shared_geometry"] is False
    assert "REJECT_GEOMETRY" in r["reasons"]


def test_missing_selected_frame_is_not_replaced(records):
    del records[2][1]
    r = screen(records)
    assert r["status"] == "REJECT" and "REJECT_FRAME_MISSING" in r["reasons"]
    assert r["panels"]["T1"]["frame_available"] is False
    assert r["common"]["gates"]["coverage"] == "NOT_EVALUATED"


@pytest.mark.parametrize("failure", ["duplicate_frame", "orphan", "wrong_match", "duplicate_event", "source_mismatch"])
def test_join_integrity(failure, records):
    if failure == "duplicate_frame":
        records[2].append(deepcopy(records[2][0]))
    elif failure == "orphan":
        f = deepcopy(records[2][0]);f["event_uuid"] = "synthetic-orphan";records[2].append(f)
    elif failure == "wrong_match":
        records[2][0]["match_id"] = 11
    elif failure == "duplicate_event":
        records[1].append(deepcopy(records[1][0]))
    else:
        records[0]["T1"] = dict(records[0]["T1"], location=[0, 0])
    assert "REJECT_STRUCTURE" in screen(records)["reasons"]


def test_multiple_keepers_and_position_disagreement(records):
    ps = records[2][0]["freeze_frame"]
    ps.extend([player(10, 10, teammate=True, keeper=True), player(20, 10, teammate=True, keeper=True)])
    records[1][1]["position"] = {"id": 1}
    r = screen(records)
    assert "REVIEW_KEEPER" in r["reasons"]
    assert r["panels"]["T0"]["keeper_counts"]["True"] == 2
    assert r["panels"]["T1"]["gates"]["actor_position"] is False


def test_absent_optional_position_is_not_inferred(records):
    del records[1][0]["position"]
    r = screen(records)
    assert r["panels"]["T0"]["gates"]["actor_position"] == "NOT_EVALUATED"
    assert "position" not in records[1][0]


def test_exact_reused_frame_ignores_order_winding_and_start_vertex(records):
    records[2][1]["freeze_frame"] = list(reversed(deepcopy(records[2][0]["freeze_frame"])))
    records[2][1]["visible_area"] = [120,80,120,0,0,0,0,80,120,80]
    r = screen(records)
    assert ["T0", "T1"] in r["reused_frame_pairs"]
    assert "REVIEW_REUSED_FRAME" in r["reasons"]


def test_gap_intermediate_is_nonblocking_and_preserves_reference(records):
    for e in records[1]:
        e["index"] *= 2
    middle = {"match_id":10,"id":"synthetic-gap","index":3,"period":1,
              "timestamp":"00:00:02.000","type":{"id":30},"team":{"id":8},"location":[62,40]}
    records[1].insert(1, middle)
    r = screen(records)
    assert r["status"] == "PASS_SCREEN" and r["reasons"] == ["GAP_INTERMEDIATE"]
    assert any(p["event_uuid"] == "synthetic-gap" and not p["frame_available"] for p in r["intermediate_observations"])


def test_off_camera_and_coordinate_review_are_not_repaired(records):
    records[1][0]["off_camera"] = True
    records[2][0]["freeze_frame"][0]["location"] = [-0.01, 40]
    r = screen(records)
    assert {"REVIEW_SOURCE", "REVIEW_COORDINATES", "REVIEW_MANUAL_PLACEMENT"} <= set(r["reasons"])
    assert records[2][0]["freeze_frame"][0]["location"] == [-0.01, 40]


def test_reject_precedence_keeps_review_and_warning_reasons(records):
    records[2][0]["freeze_frame"][0]["teammate"] = False
    del records[2][2]
    r = screen(records)
    assert r["status"] == "REJECT"
    assert {"REVIEW_ACTOR", "REJECT_FRAME_MISSING"} <= set(r["reasons"])
    assert set(r["reasons"]) == {i["reason"] for i in r["issues"]}


def test_immutability_and_determinism(records):
    before = deepcopy(records)
    a, b = screen(records), screen(records)
    assert a == b and records == before
    a["parameters"]["minimum_defenders"] = 99
    assert screen(records) == b


@pytest.mark.parametrize("field,value", [("period", None), ("timestamp", None), ("index", None),
                                        ("location", None), ("location", [float("inf"), 40])])
def test_malformed_panel_core_cannot_crash_or_pass(records, field, value):
    records[1][0][field] = value
    r = screen(records)
    assert r["status"] == "REJECT" and "REJECT_STRUCTURE" in r["reasons"]
    if field == "location":
        assert r["panels"]["T0"]["gates"]["local_coverage"] == "NOT_EVALUATED"
        assert r["panels"]["T0"]["gates"]["actor"] == "NOT_EVALUATED"


def test_no_defenders_avoids_division_by_zero(records):
    for f in records[2]:
        f["freeze_frame"] = f["freeze_frame"][:1]
    r = screen(records)
    assert r["common"]["gates"]["defender_ratio"] == "NOT_EVALUATED"
    assert {"REJECT_DEFENDER_COVERAGE", "REJECT_GEOMETRY", "REJECT_COMPARABILITY"} <= set(r["reasons"])


@pytest.mark.parametrize("height,nondegenerate", [(.001, False), (.001001, True)])
def test_degeneracy_tolerance_is_strict(records, height, nondegenerate):
    for i, xy in enumerate(([0, 0], [.001, 0], [.001, height], [0, height]), 1):
        records[2][0]["freeze_frame"][i]["location"] = xy
    r = screen(records)
    assert r["panels"]["T0"]["gates"]["geometry"] is nondegenerate


def test_malformed_selected_uuid_does_not_join_another_frame(records):
    records[0]["T0"] = {"id": []}
    assert screen(records)["status"] == "REJECT"


def test_semantic_review_is_not_promoted_by_good_spatial_data(records):
    records[0].update(semantic_status="REVIEW", reasons=["REVIEW_ANCHOR"])
    r = screen(records)
    assert r["status"] == "REVIEW" and "REVIEW_ANCHOR" in r["reasons"]
