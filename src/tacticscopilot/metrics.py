"""Deterministic single-panel arithmetic on Step 1.9 EvidenceView only.

StatsBomb Open Data attribution/limits apply. Availability is mathematical input
sufficiency, never benchmark eligibility or permission for tactical inference.
"""

import math
import re
from uuid import UUID

from shapely.errors import ShapelyError
from shapely.geometry import MultiPoint, Point, Polygon, box

from tacticscopilot.evidence_view import (
    AREA_TOLERANCE, PITCH_BOUNDS, VERSION as EVIDENCE_VERSION, LIMITATIONS,
    EvidenceView, ExcludedRow, PlayerObservation, SourceIssue,
)

VERSION = "0.1-panel-metrics.1"
DEFINITIONS = {
    "observed_defending_outfield_count": (
        "|D|, where D is the on-pitch, camera-covered rows with teammate=false and keeper=false.",
        "observed_rows",
        "Row observations only, not the full defensive team or independently identified players.",
    ),
    "nearest_observed_defender_distance": (
        "min over d in D of sqrt((actor.x-d.x)^2+(actor.y-d.y)^2).",
        "StatsBomb_coordinate_units",
        "An unseen defender may be closer; distance establishes neither pressure nor its absence.",
    ),
    "observed_defending_cohort_hull_area": (
        "area(convex_hull(distinct locations of D)); >=3 distinct positions and area>1e-6 required.",
        "StatsBomb_coordinate_units_squared",
        "Not whole-team shape/compactness; the convex hull may bridge unobserved camera regions.",
    ),
}
# Only these placement warnings have no position dependency in retained inputs.
# They remain unresolved in output, including all six research bounds cases.
PLACEMENT_WARNINGS = frozenset({"OUTSIDE_CAMERA", "OUTSIDE_PITCH"})


def _integer(value, minimum=1):
    return type(value) is int and value >= minimum


def _finite(value):
    try:
        return type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        return False


def _uuid(value):
    try:
        return isinstance(value, str) and UUID(value) is not None
    except ValueError:
        return False


def _point(value):
    return isinstance(value, tuple) and len(value) == 2 and all(_finite(n) for n in value)


def _rows(value):
    return (isinstance(value, tuple) and all(_integer(i, 0) for i in value)
            and tuple(sorted(set(value))) == value)


def _validate(view):
    """Detect malformed/manually inconsistent dataclasses; never repair the view.

    This does not authenticate provenance or reconstruct omitted raw event/player
    data. Callers must obtain views from build_evidence_view, not fabricate them.
    """
    if type(view) is not EvidenceView:
        return ["expected_EvidenceView"]
    if (not all(_integer(getattr(view, k)) for k in
                ("match_id", "index", "period", "event_type_id", "actor_team_id"))
            or not _uuid(view.event_uuid) or not isinstance(view.timestamp, str)
            or re.fullmatch(r"\d{2}:[0-5]\d:[0-5]\d\.\d{3}", view.timestamp) is None
            or any(type(getattr(view,k)) is not bool for k in
                   ("event_on_pitch", "event_camera_covered", "actor_correspondence"))
            or (view.event_off_camera is not None and type(view.event_off_camera) is not bool)
            or (view.actor_position_id is not None and not _integer(view.actor_position_id))):
        return ["source_metadata"]
    if (not isinstance(view.observed_players, tuple) or not isinstance(view.excluded_rows, tuple)
            or not _rows(view.actor_source_rows) or not isinstance(view.issues, tuple)):
        return ["row_or_issue_collections"]
    for p in view.observed_players + view.excluded_rows:
        if (type(p) not in (PlayerObservation, ExcludedRow) or not _integer(p.source_row_index, 0)
                or any(type(getattr(p,k)) is not bool for k in ("actor", "teammate", "keeper"))):
            return ["row_structure_or_flags"]
    if (any(type(p) is not PlayerObservation or not _point(p.location) for p in view.observed_players)
            or any(type(p) is not ExcludedRow or not isinstance(p.reasons, tuple)
                   or p.reasons not in (("OUTSIDE_CAMERA",), ("OUTSIDE_PITCH",),
                                        ("OUTSIDE_CAMERA", "OUTSIDE_PITCH")) for p in view.excluded_rows)):
        return ["observation_or_exclusion_structure"]
    observed_rows = tuple(p.source_row_index for p in view.observed_players)
    excluded_rows = tuple(p.source_row_index for p in view.excluded_rows)
    all_rows = observed_rows + excluded_rows
    if (not _rows(observed_rows) or not _rows(excluded_rows)
            or sorted(all_rows) != list(range(len(all_rows)))):
        return ["source_row_partition"]
    if any(type(i) is not SourceIssue or not isinstance(i.code, str) or not i.code.strip()
           or not _rows(i.source_rows) or not set(i.source_rows) <= set(all_rows) for i in view.issues):
        return ["source_issue_structure"]
    for code in PLACEMENT_WARNINGS:
        expected = tuple(p.source_row_index for p in view.excluded_rows if code in p.reasons)
        actual = [i.source_rows for i in view.issues if i.code == code]
        if actual != ([expected] if expected else []):
            return ["placement_issue_consistency"]
    actors = tuple(sorted(p.source_row_index for p in view.observed_players + view.excluded_rows if p.actor))
    if actors != view.actor_source_rows:
        return ["actor_row_consistency"]
    codes = {i.code for i in view.issues}
    if ((len(actors) != 1 and "ACTOR_COUNT" not in codes)
            or (not view.actor_correspondence and not codes.intersection({"ACTOR_COUNT", "ACTOR_CORRESPONDENCE"}))
            or (len(actors) == 1 and actors[0] not in observed_rows and "ACTOR_NOT_OBSERVED" not in codes)
            or (not view.event_on_pitch and "EVENT_OUTSIDE_PITCH" not in codes)
            or (not view.event_camera_covered and "EVENT_OUTSIDE_CAMERA" not in codes)
            or (view.event_off_camera is True and "EVENT_OFF_CAMERA" not in codes)):
        return ["missing_required_source_issue"]
    raw_rows = view.observed_players + view.excluded_rows
    if len(actors) == 1:
        actor = next(p for p in raw_rows if p.actor)
        if ((view.actor_correspondence and not actor.teammate)
                or (view.actor_position_id is not None and actor.keeper != (view.actor_position_id == 1)
                    and "ACTOR_KEEPER_CONTRADICTION" not in codes)):
            return ["actor_flag_consistency"]
    if (any(sum(p.keeper and p.teammate is side for p in raw_rows) > 1 for side in (True, False))
            and "MULTIPLE_KEEPERS" not in codes):
        return ["keeper_issue_consistency"]
    vertices = view.camera_polygon
    if (not isinstance(vertices, tuple) or len(vertices) < 4 or not all(_point(p) for p in vertices)
            or vertices[0] != vertices[-1] or len(set(vertices)) < 3
            or not _finite(view.camera_area) or not _finite(view.pitch_intersection_area)):
        return ["camera_structure"]
    try:
        poly = Polygon(vertices)
        if (not poly.is_valid or poly.area <= AREA_TOLERANCE
                or poly.intersection(box(*PITCH_BOUNDS)).area <= AREA_TOLERANCE
                or not math.isclose(poly.area, view.camera_area, rel_tol=1e-12, abs_tol=1e-12)
                or not math.isclose(poly.intersection(box(*PITCH_BOUNDS)).area,
                                    view.pitch_intersection_area, rel_tol=1e-12, abs_tol=1e-12)):
            return ["camera_geometry_consistency"]
        if any(not (0 <= p.location[0] <= 120 and 0 <= p.location[1] <= 80)
               or not poly.covers(Point(p.location)) for p in view.observed_players):
            return ["unobserved_point_in_observed_set"]
    except ShapelyError:
        return ["geometry_operation"]
    return []


def compute_panel_metrics(view: EvidenceView) -> dict:
    """Return three JSON-ready metric records sharing one scoped frame reference.

    Invalid/inconsistent evidence makes all values UNAVAILABLE (null), without
    dropping rows. Actor/orientation/keeper/source contradictions block all three
    because their actor-relative cohort context is unreliable. Placement warnings
    alone permit observed-only arithmetic, but remain unresolved and require
    source review. No benchmark or tactical eligibility is inferred from a number.
    """
    invalid = _validate(view)
    is_view = type(view) is EvidenceView
    issues = ([dict(code=i.code, source_rows=list(i.source_rows)) for i in view.issues
               if type(i) is SourceIssue and isinstance(i.code, str) and _rows(i.source_rows)]
              if is_view and isinstance(view.issues, tuple) else [])
    codes = sorted({i["code"] for i in issues})
    source = {}
    for k in ("match_id", "event_uuid", "index", "period", "timestamp", "actor_team_id"):
        value = getattr(view,k,None) if is_view else None
        ok = (_uuid(value) if k == "event_uuid" else
              isinstance(value,str) and re.fullmatch(r"\d{2}:[0-5]\d:[0-5]\d\.\d{3}",value)
              if k == "timestamp" else _integer(value))
        source[k] = value if ok else None
    source["frame_reference"] = {"collection":"three-sixty", "match_id":source["match_id"],
                                 "event_uuid":source["event_uuid"]}
    defenders = view.observed_defending_outfield if not invalid else ()
    actor = view.actor_observation if not invalid else None
    distinct = len({p.location for p in defenders}) if not invalid else None
    checks = {"evidence_structure_valid":not invalid,
              "observed_defending_outfield_count":len(defenders) if not invalid else None,
              "distinct_defender_positions":distinct,
              "actor_observed":actor is not None if not invalid else None,
              "actor_correspondence":view.actor_correspondence if not invalid else None,
              "excluded_row_count":len(view.excluded_rows) if not invalid else None}
    blocked = sorted(set(codes) - PLACEMENT_WARNINGS)
    base_reasons = ([{"code":"INVALID_EVIDENCE_VIEW", "explanation":", ".join(invalid)}] if invalid else
                    [{"code":"UNRESOLVED_SOURCE_CONTEXT", "explanation":", ".join(blocked)}] if blocked else [])
    # Redundant fail-closed guard for manually inconsistent actor metadata.
    if not invalid and not base_reasons and (actor is None or not view.actor_correspondence):
        base_reasons = [{"code":"UNRELIABLE_ACTOR", "explanation":"Observed corresponding actor required."}]
    metrics = {}
    for name,(definition,unit,limitation) in DEFINITIONS.items():
        metrics[name] = {"definition":definition,"unit":unit,"status":"UNAVAILABLE", "value":None,
                         "unavailable_reasons":[dict(r) for r in base_reasons],
                         "required_source_rows":{"defenders":[p.source_row_index for p in defenders],
                                                  "actor":actor.source_row_index if actor else None},
                         "checks":dict(checks),"limitations":[limitation]}
    metrics["observed_defending_outfield_count"]["checks"]["minimum_defender_rows"] = 0
    metrics["nearest_observed_defender_distance"]["checks"]["minimum_defender_rows"] = 1
    metrics["observed_defending_cohort_hull_area"]["checks"].update(
        minimum_distinct_positions=3, area_must_exceed=AREA_TOLERANCE, nondegenerate_hull=None)
    if not base_reasons:
        count = metrics["observed_defending_outfield_count"]
        count.update(status="AVAILABLE",value=len(defenders))
        distance = metrics["nearest_observed_defender_distance"]
        if defenders:
            distance.update(status="AVAILABLE", value=min(math.dist(actor.location,p.location) for p in defenders))
        else:
            distance["unavailable_reasons"].append({"code":"NO_OBSERVED_DEFENDERS",
                "explanation":"No retained opponent outfield row; this does not establish absence on the pitch."})
        hull = metrics["observed_defending_cohort_hull_area"]
        if distinct < 3:
            hull["unavailable_reasons"].append({"code":"INSUFFICIENT_DISTINCT_POSITIONS",
                                               "explanation":"At least three distinct defender positions required."})
        else:
            try:
                area = MultiPoint([p.location for p in defenders]).convex_hull.area
                hull["checks"]["nondegenerate_hull"] = math.isfinite(area) and area > AREA_TOLERANCE
                if hull["checks"]["nondegenerate_hull"]:
                    hull.update(status="AVAILABLE",value=area)
                else:
                    hull["unavailable_reasons"].append({"code":"DEGENERATE_HULL",
                                                       "explanation":"Collinear or area <=1e-6; no area value reported."})
            except ShapelyError:
                hull["unavailable_reasons"].append({"code":"GEOMETRY_OPERATION_FAILED",
                                                   "explanation":"Hull calculation could not be evaluated."})
    return {"metric_version":VERSION,"evidence_view_version":EVIDENCE_VERSION,"source":source,
            "metrics":metrics,"source_issue_codes":codes,"source_issues":issues,
            "uncertainty":{"source_review_required":bool(codes) or bool(invalid),
                           "source_independently_verified":False,
                           "duplicate_defender_positions":distinct is not None and distinct < len(defenders),
                           "availability_scope":"arithmetic_on_observed_rows_only"},
            "limitations":list(LIMITATIONS),"interpretation":None,
            "benchmark_eligibility":"NOT_ASSESSED"}
