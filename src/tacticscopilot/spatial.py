"""Provisional Section 5 eligibility only; no tactical measurements or repairs.

Source: StatsBomb Open Data. Inputs remain untouched; results contain derived
diagnostics and scoped source references, never invented player identities.
"""

from collections import Counter
from copy import deepcopy
import math
import re

from shapely.errors import ShapelyError
from shapely.geometry import MultiPoint, Point, Polygon, box
from shapely.validation import explain_validity

VERSION = "0.1-spatial.1"
PARAMETERS = {"actor_tolerance": 1, "window_radius": 12, "local_fraction": 0.80,
              "minimum_defenders": 4, "common_fraction": 0.50,
              "count_ratio": 2 / 3, "minimum_shared_defenders": 3,
              "degenerate_area": 0.000001}
PITCH = box(0, 0, 120, 80)
NOT_EVALUATED = "NOT_EVALUATED"


def _id(value):
    code = value.get("id") if isinstance(value, dict) else None
    return code if type(code) is int else None


def _point(value):
    return (isinstance(value, list) and len(value) == 2
            and all(type(x) in (int, float) and math.isfinite(x) for x in value))


def _on_pitch(point):
    return 0 <= point[0] <= 120 and 0 <= point[1] <= 80


def _signature(players, area):
    # Only canonicalize a derived equality signature, not the source geometry.
    vertices = tuple(zip(area[::2], area[1::2]))[:-1]
    cycles = [v[i:] + v[:i] for v in (vertices, vertices[::-1]) for i in range(len(v))]
    dots = Counter((tuple(p["location"]), p["actor"], p["teammate"], p["keeper"]) for p in players)
    return tuple(sorted(dots.items())), min(cycles)


def screen_spatial_candidate(match_id, candidate, events, frames):
    """Screen one unchanged semantic candidate against full, match-scoped data.

    `candidate` is a Step 1.4 ledger row. No alternate panels or gains are tried.
    Missing selected frames reject; unresolved reviews block PASS_SCREEN. Every
    evaluated failure has a diagnostic issue with its source UUID/check name.
    The optional event-position keeper comparison remains unevaluated if absent.
    """
    if not isinstance(candidate, dict) or not isinstance(events, list) or not isinstance(frames, list):
        raise ValueError("Expected candidate object and event/frame lists")
    result = {"match_id": match_id, "candidate_id": candidate.get("candidate_id"),
              "spatial_version": VERSION, "parameters": deepcopy(PARAMETERS),
              "status": None, "reasons": [], "issues": [], "panels": {},
              "common": {"gates": {k: NOT_EVALUATED for k in
                         ("coverage", "defender_ratio", "shared_counts", "shared_geometry")}},
              "reused_frame_pairs": [], "intermediate_observations": [], "coordinate_transform": "none"}
    reasons = set()

    def issue(code, check, panel=None, uuid=None, **details):
        reasons.add(code)
        result["issues"].append({"reason": code, "check": check, "panel": panel,
                                 "event_uuid": uuid, "details": details})

    def index(records, field, label):
        grouped = {}
        for offset, record in enumerate(records):
            if (not isinstance(record, dict) or type(record.get("match_id")) is not int
                    or record["match_id"] != match_id or not isinstance(record.get(field), str)
                    or not record[field].strip()):
                issue("REJECT_STRUCTURE", "source_integrity", source=label, row=offset)
                continue
            grouped.setdefault(record[field], []).append(record)
        for uid, group in grouped.items():
            if len(group) > 1:
                issue("REJECT_STRUCTURE", "duplicate_uuid", uuid=uid, source=label, count=len(group))
        return {uid: group[0] for uid, group in grouped.items() if len(group) == 1}, set(grouped)

    if type(match_id) is not int or match_id <= 0:
        issue("REJECT_STRUCTURE", "match_id")
    by_id, event_ids = index(events, "id", "events")
    by_frame, frame_ids = index(frames, "event_uuid", "frames")
    for uid in sorted(frame_ids - event_ids):
        issue("REJECT_STRUCTURE", "orphan_frame", uuid=uid)
    if candidate.get("semantic_status") != "SEMANTIC_CANDIDATE":
        issue("REVIEW_SOURCE", "semantic_precondition", supplied_status=candidate.get("semantic_status"))
    semantic_reasons = candidate.get("reasons", [])
    if not isinstance(semantic_reasons, list) or any(not isinstance(c, str) for c in semantic_reasons):
        issue("REJECT_STRUCTURE", "semantic_reason_structure")
        semantic_reasons = []
    for code in semantic_reasons:
        if code.startswith(("REJECT_", "REVIEW_")):
            issue(code, "semantic_reason")
    b = candidate.get("B")
    a = candidate.get("A")
    if type(b) is not int or type(a) is not int or a == b:
        issue("REJECT_STRUCTURE", "team_context")

    # Recheck all required source-evidence flags without changing semantic choices.
    for key in ("gain", "previous_control", "confirmation", "loss_action"):
        e = candidate.get(key)
        if e is None:
            continue
        if (not isinstance(e, dict) or not isinstance(e.get("id"), str)
                or e["id"] not in by_id or by_id[e["id"]] != e):
            issue("REJECT_STRUCTURE", "evidence_source_mismatch", evidence=key)
            continue
        value = e.get("off_camera", False)
        if type(value) is not bool or value is True:
            issue("REVIEW_SOURCE", "required_evidence_off_camera", uuid=e["id"], evidence=key, value=value)

    polygons, defenders, signatures = {}, {}, {}
    selected = []
    for label in ("T0", "T1", "T2"):
        supplied = candidate.get(label)
        uid = supplied.get("id") if isinstance(supplied, dict) else None
        uid = uid if isinstance(uid, str) else None
        diag = {"event_uuid": uid, "frame_available": uid in frame_ids,
                "gates": {k: NOT_EVALUATED for k in
                          ("structure", "actor", "coordinates", "visibility", "keepers",
                           "event_coordinates", "player_coordinates", "actor_position",
                           "defenders", "geometry", "local_coverage")}}
        result["panels"][label] = diag
        e = by_id.get(uid)
        if e is None or supplied != e:
            issue("REJECT_STRUCTURE", "panel_source_mismatch", label, uid)
            continue
        selected.append(e)
        diag.update(index=e.get("index"), period=e.get("period"), timestamp=e.get("timestamp"),
                    team_id=_id(e.get("team")))
        core = (type(e.get("index")) is int and e["index"] > 0
                and type(e.get("period")) is int and e["period"] in {1, 2, 3, 4}
                and isinstance(e.get("timestamp"), str)
                and re.fullmatch(r"\d{2}:[0-5]\d:[0-5]\d\.\d{3}", e["timestamp"]) is not None
                and _id(e.get("type")) is not None and _id(e.get("team")) is not None
                and _point(e.get("location")))
        diag["gates"]["structure"] = core
        if not core:
            issue("REJECT_STRUCTURE", "panel_core_fields", label, uid)
        value = e.get("off_camera", False)
        if type(value) is not bool or value is True:
            issue("REVIEW_SOURCE", "panel_off_camera", label, uid, value=value)
        if _id(e.get("team")) is not None and _id(e["team"]) not in (a, b):
            issue("REVIEW_SOURCE", "unknown_actor_team", label, uid)
        if _point(e.get("location")):
            diag["gates"]["event_coordinates"] = _on_pitch(e["location"])
            if not diag["gates"]["event_coordinates"]:
                issue("REVIEW_COORDINATES", "event_pitch_bounds", label, uid)
        frame = by_frame.get(uid)
        if frame is None:
            if uid not in frame_ids:
                issue("REJECT_FRAME_MISSING", "selected_frame", label, uid)
            continue  # A duplicate frame is ambiguous, not an absent frame.

        area = frame.get("visible_area")
        flat = (isinstance(area, list) and len(area) >= 8 and len(area) % 2 == 0
                and all(type(x) in (int, float) and math.isfinite(x) for x in area))
        closed = flat and area[:2] == area[-2:]
        enough = closed and len(set(zip(area[::2], area[1::2]))) >= 3
        if not enough:
            diag["gates"]["visibility"] = False
            issue("REJECT_VISIBILITY", "polygon_structure", label, uid,
                  finite_flat=bool(flat), explicitly_closed=bool(closed), three_vertices=bool(enough))
            if isinstance(area, list) and any(type(x) not in (int, float) or not math.isfinite(x) for x in area):
                issue("REJECT_STRUCTURE", "polygon_nonfinite_or_malformed", label, uid)
        else:
            try:
                poly = Polygon(list(zip(area[::2], area[1::2])))
                diag["polygon_validity"] = explain_validity(poly)
                diag["polygon_area"] = poly.area if math.isfinite(poly.area) else None
                if not poly.is_valid or not math.isfinite(poly.area) or poly.area <= PARAMETERS["degenerate_area"]:
                    diag["gates"]["visibility"] = False
                    issue("REJECT_VISIBILITY", "polygon_validity_or_area", label, uid,
                          validity=diag["polygon_validity"], area=diag["polygon_area"])
                else:
                    visible = poly.intersection(PITCH)
                    diag["pitch_clipped_area"] = visible.area
                    diag["gates"]["visibility"] = visible.area > PARAMETERS["degenerate_area"]
                    if not diag["gates"]["visibility"]:
                        issue("REJECT_VISIBILITY", "pitch_clipped_area", label, uid, area=visible.area)
                    else:
                        polygons[label] = (poly, visible)
                        if _point(e.get("location")) and _on_pitch(e["location"]):
                            x, y = e["location"]
                            radius = PARAMETERS["window_radius"]
                            local = box(x - radius, y - radius, x + radius, y + radius).intersection(PITCH)
                            fraction = visible.intersection(local).area / local.area
                            covered = poly.covers(Point(e["location"]))
                            diag.update(local_window_area=local.area, local_coverage_fraction=fraction,
                                        event_covered=covered)
                            ok = covered and fraction >= PARAMETERS["local_fraction"]
                            diag["gates"]["local_coverage"] = ok
                            if not ok:
                                issue("REJECT_LOCAL_COVERAGE", "local_coverage", label, uid,
                                      event_covered=covered, fraction=fraction, minimum=PARAMETERS["local_fraction"])
            except ShapelyError as exc:
                issue("REJECT_GEOMETRY", "polygon_operation", label, uid, error=str(exc))
                polygons.pop(label, None)

        players = frame.get("freeze_frame")
        valid_players = (isinstance(players, list) and all(isinstance(p, dict)
            and _point(p.get("location")) and all(type(p.get(k)) is bool for k in
                ("actor", "teammate", "keeper")) for p in players))
        diag["players_structure_valid"] = valid_players
        if not valid_players:
            diag["gates"]["structure"] = False
            issue("REJECT_STRUCTURE", "player_positions_or_boolean_flags", label, uid)
            continue
        actors = [i for i, p in enumerate(players) if p["actor"]]
        diag["actor_rows"] = actors
        actor_ok = len(actors) == 1 and _id(e.get("team")) == b
        if len(actors) == 1:
            actor = players[actors[0]]
            actor_ok = actor_ok and actor["teammate"]
            if _point(e.get("location")):
                distance = math.dist(actor["location"], e["location"])
                rotated_distance = math.dist([120 - actor["location"][0], 80 - actor["location"][1]], e["location"])
                diag.update(actor_distance=distance, rotated_actor_distance=rotated_distance)
                actor_ok = actor_ok and distance <= PARAMETERS["actor_tolerance"]
                if distance > PARAMETERS["actor_tolerance"] and rotated_distance <= PARAMETERS["actor_tolerance"]:
                    issue("REVIEW_ORIENTATION", "rotated_actor_diagnostic", label, uid,
                          raw_distance=distance, rotated_distance=rotated_distance)
            else:
                actor_ok = NOT_EVALUATED if actor_ok else False
            position = e.get("position")
            if position is not None and _id(position) is not None:
                keeper_matches = actor["keeper"] == (_id(position) == 1)
                diag["gates"]["actor_position"] = keeper_matches
                if not keeper_matches:
                    issue("REVIEW_KEEPER", "actor_position_flag", label, uid,
                          position_id=_id(position), keeper=actor["keeper"])
            elif "position" in e:
                issue("REVIEW_SOURCE", "malformed_event_position", label, uid)
        diag["gates"]["actor"] = actor_ok
        if actor_ok is False:
            issue("REVIEW_ACTOR", "actor_correspondence", label, uid, count=len(actors),
                  event_team_id=_id(e.get("team")), expected_team=b,
                  distance=diag.get("actor_distance"), tolerance=PARAMETERS["actor_tolerance"])
        off_pitch = [i for i, p in enumerate(players) if not _on_pitch(p["location"])]
        diag["gates"]["player_coordinates"] = not off_pitch
        if diag["gates"]["event_coordinates"] != NOT_EVALUATED:
            diag["gates"]["coordinates"] = diag["gates"]["event_coordinates"] and not off_pitch
        if off_pitch:
            diag["gates"]["coordinates"] = False
            issue("REVIEW_COORDINATES", "player_pitch_bounds", label, uid, player_rows=off_pitch)
        keeper_counts = {str(side): sum(p["keeper"] and p["teammate"] is side for p in players)
                         for side in (True, False)}
        keeper_ok = max(keeper_counts.values()) <= 1 and diag["gates"]["actor_position"] is not False
        diag.update(keeper_counts=keeper_counts)
        diag["gates"]["keepers"] = keeper_ok
        if max(keeper_counts.values()) > 1:
            issue("REVIEW_KEEPER", "multiple_keepers", label, uid, counts=keeper_counts)

        if enough:
            signatures[label] = _signature(players, area)
        if label in polygons:
            poly, _ = polygons[label]
            outside = [i for i, p in enumerate(players) if not poly.covers(Point(p["location"]))]
            diag["outside_camera_rows"] = outside
            if outside:
                issue("REVIEW_MANUAL_PLACEMENT", "outside_camera_polygon", label, uid, player_rows=outside)
            d = [p["location"] for p in players if not p["teammate"] and not p["keeper"]
                 and poly.covers(Point(p["location"]))]
            defenders[label] = d
            diag["defender_count"] = len(d)
            diag["distinct_defender_positions"] = len(set(map(tuple, d)))
            diag["gates"]["defenders"] = len(d) >= PARAMETERS["minimum_defenders"]
            if not diag["gates"]["defenders"]:
                issue("REJECT_DEFENDER_COVERAGE", "visible_defender_count", label, uid,
                      count=len(d), minimum=PARAMETERS["minimum_defenders"])
            hull_area = MultiPoint(d).convex_hull.area
            diag["defender_hull_area"] = hull_area
            diag["gates"]["geometry"] = (len(set(map(tuple, d))) >= 3 and math.isfinite(hull_area)
                                          and hull_area > PARAMETERS["degenerate_area"])
            if not diag["gates"]["geometry"]:
                issue("REJECT_GEOMETRY", "defender_degeneracy", label, uid,
                      distinct=diag["distinct_defender_positions"], area=hull_area)

    if len(selected) == 3:
        if candidate.get("candidate_id") != f"{match_id}:{selected[0].get('period')}:{selected[0]['id']}":
            issue("REJECT_STRUCTURE", "candidate_identity")
        order_inputs = all(type(e.get("period")) is int and type(e.get("index")) is int
                           and isinstance(e.get("timestamp"), str) for e in selected)
        if (not order_inputs or len({e["id"] for e in selected}) != 3
                or len({e["period"] for e in selected}) != 1
                or not all(type(e.get("index")) is int for e in selected)
                or not selected[0]["index"] < selected[1]["index"] < selected[2]["index"]
                or not all(isinstance(e.get("timestamp"), str) for e in selected)
                or not selected[0]["timestamp"] < selected[1]["timestamp"] < selected[2]["timestamp"]):
            issue("REJECT_STRUCTURE", "panel_order_or_identity")
        for e in (events if order_inputs else []):
            if (isinstance(e, dict) and e.get("period") == selected[0]["period"]
                    and isinstance(e.get("id"), str)
                    and type(e.get("index")) is int and type(selected[0].get("index")) is int
                    and type(selected[2].get("index")) is int
                    and selected[0]["index"] < e["index"] < selected[2]["index"]
                    and _id(e.get("team")) == b and _point(e.get("location"))):
                available = e.get("id") in frame_ids
                result["intermediate_observations"].append({"event_uuid": e.get("id"),
                    "index": e["index"], "timestamp": e.get("timestamp"), "frame_available": available})
                if not available:
                    issue("GAP_INTERMEDIATE", "intermediate_frame", uuid=e.get("id"), index=e["index"])
    labels = ("T0", "T1", "T2")
    for i, left in enumerate(labels):
        for right in labels[i + 1:]:
            if left in signatures and right in signatures and signatures[left] == signatures[right]:
                result["reused_frame_pairs"].append([left, right])
                issue("REVIEW_REUSED_FRAME", "exact_reused_observation", panels=[left, right],
                      uuids=[result["panels"][k]["event_uuid"] for k in (left, right)])
    if len(polygons) == 3:
        try:
            common = polygons["T0"][1].intersection(polygons["T1"][1]).intersection(polygons["T2"][1])
            fraction = common.area / min(p[1].area for p in polygons.values())
            diag = result["common"]
            diag.update(area=common.area, coverage_fraction=fraction)
            diag["gates"]["coverage"] = fraction >= PARAMETERS["common_fraction"]
            if not diag["gates"]["coverage"]:
                issue("REJECT_COMPARABILITY", "common_coverage", fraction=fraction, minimum=PARAMETERS["common_fraction"])
            if len(defenders) == 3:
                counts = [len(defenders[k]) for k in labels]
                if max(counts) > 0:
                    ratio = min(counts) / max(counts)
                    diag["defender_count_ratio"] = ratio
                    diag["gates"]["defender_ratio"] = 3 * min(counts) >= 2 * max(counts)
                    if not diag["gates"]["defender_ratio"]:
                        issue("REJECT_COMPARABILITY", "defender_count_ratio", counts=counts,
                              ratio=ratio, minimum=PARAMETERS["count_ratio"])
                shared = [[p for p in defenders[k] if common.covers(Point(p))] for k in labels]
                shared_counts = [len(d) for d in shared]
                shared_areas = [MultiPoint(d).convex_hull.area for d in shared]
                diag.update(shared_defender_counts=shared_counts, shared_hull_areas=shared_areas)
                diag["gates"]["shared_counts"] = min(shared_counts) >= PARAMETERS["minimum_shared_defenders"]
                diag["gates"]["shared_geometry"] = (all(math.isfinite(area) for area in shared_areas)
                                                    and min(shared_areas) > PARAMETERS["degenerate_area"])
                if not diag["gates"]["shared_counts"]:
                    issue("REJECT_COMPARABILITY", "shared_defender_count", counts=shared_counts,
                          minimum=PARAMETERS["minimum_shared_defenders"])
                if not diag["gates"]["shared_geometry"]:
                    issue("REJECT_GEOMETRY", "shared_defender_degeneracy", areas=shared_areas)
        except ShapelyError as exc:
            issue("REJECT_GEOMETRY", "common_region_operation", error=str(exc))
    result["reasons"] = sorted(reasons)
    result["status"] = ("REJECT" if any(r.startswith("REJECT_") for r in reasons) else
                        "REVIEW" if any(r.startswith("REVIEW_") for r in reasons) else "PASS_SCREEN")
    return result
