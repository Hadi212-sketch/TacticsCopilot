"""Separate single-frame geometry. Proximity is not pressure or lane certainty.

No source authentication occurs here. The trusted tactical adapter recomputes
these quantities only after the existing official-source gate has passed.
"""
from dataclasses import asdict, dataclass
import math

from shapely.geometry import Point, Polygon, box
from tacticscopilot import metrics
from tacticscopilot.evidence_view import EvidenceView
from .document_extraction import config_hash

VERSION = "observed-tactical-geometry-v1"
UNIT = "StatsBomb_coordinate_units"


class TacticalError(ValueError):
    """Fixed content-free error codes."""


def require(condition, code):
    if not condition:
        raise TacticalError(code)


@dataclass(frozen=True)
class GeometryConfig:
    radii: tuple = (3, 5, 10)
    cluster_distance: float = 8.0
    corridor_half_width: float = 2.0
    coverage_radius: float = 10.0
    circle_segments_per_quadrant: int = 64

    def __post_init__(self):
        values = (*self.radii, self.cluster_distance, self.corridor_half_width, self.coverage_radius)
        require(type(self.radii) is tuple and 1 <= len(self.radii) <= 5
                and all(type(v) in (int, float) and math.isfinite(v) and 0 < v <= 30 for v in values)
                and tuple(sorted(set(self.radii))) == self.radii
                and self.circle_segments_per_quadrant == 64, "INVALID_GEOMETRY_CONFIG")


def point(value):
    return (type(value) in (tuple, list) and len(value) == 2
            and all(type(v) in (int, float) and math.isfinite(v) for v in value)
            and 0 <= value[0] <= 120 and 0 <= value[1] <= 80)


def segment_indicators(start, end, defenders, half_width):
    """Interior finite-segment corridor; endpoints excluded, no lane prediction."""
    require(point(start) and point(end), "INVALID_PASS_ENDPOINT")
    require(type(half_width) in (int, float) and math.isfinite(half_width) and 0 < half_width <= 30,
            "INVALID_CORRIDOR_WIDTH")
    require(len(defenders) <= 128 and all(point(p) for p in defenders), "INVALID_DEFENDERS")
    dx, dy = end[0]-start[0], end[1]-start[1]
    length2 = dx*dx+dy*dy
    if length2 == 0:
        return {"status":"UNAVAILABLE", "reason":"ZERO_LENGTH_PASS_SEGMENT"}
    distances = []
    for p in defenders:
        t = ((p[0]-start[0])*dx+(p[1]-start[1])*dy)/length2
        if 0 < t < 1:
            distances.append(math.hypot(p[0]-start[0]-t*dx, p[1]-start[1]-t*dy))
    return {"status":"AVAILABLE", "segment_length":math.sqrt(length2),
            "raw_axis_angle_degrees":math.degrees(math.atan2(dy, dx)),
            "interior_corridor_observed_defenders":sum(d <= half_width for d in distances),
            "nearest_interior_perpendicular_distance":min(distances) if distances else None,
            "corridor_half_width":half_width,
            "limitation":"RECORDED_PASS_GEOMETRY_NOT_OPEN_LANE_OR_SUCCESS_PREDICTION"}


def derive_geometry(view, event, config=None):
    config = config or GeometryConfig()
    require(type(config) is GeometryConfig and type(view) is EvidenceView, "INVALID_GEOMETRY_INPUT")
    require(type(event) is dict and event.get("id") == view.event_uuid and event.get("match_id") == view.match_id,
            "EVENT_VIEW_MISMATCH")
    original = metrics.compute_panel_metrics(view)
    result = {"version":VERSION, "event_uuid":view.event_uuid, "view_sha256":config_hash(asdict(view)),
              "configuration":asdict(config), "configuration_sha256":config_hash(asdict(config)),
              "unit":UNIT, "scope":"ONE_CAMERA_OBSERVED_DEFENDING_OUTFIELD_COHORT",
              "source_issue_codes":original["source_issue_codes"], "status":"UNAVAILABLE",
              "original_metrics":original["metrics"], "indicators":None,
              "limitations":list(original["limitations"])}
    if original["metrics"]["observed_defending_outfield_count"]["status"] != "AVAILABLE":
        return result
    actor = view.actor_observation
    if actor is None:
        return result
    players = view.observed_defending_outfield
    points = [p.location for p in players]
    distances = [math.dist(actor.location,p) for p in points]
    pairs = [(math.dist(a.location,b.location), [a.source_row_index,b.source_row_index])
             for i,a in enumerate(players) for b in players[i+1:]]
    components = [{i} for i in range(len(points))]
    for i in range(len(points)):
        for j in range(i+1,len(points)):
            if math.dist(points[i],points[j]) <= config.cluster_distance:
                a = next(c for c in components if i in c); b = next(c for c in components if j in c)
                if a is not b:
                    a.update(b); components.remove(b)
    quadrant = {k:0 for k in ("X_PLUS_Y_PLUS","X_PLUS_Y_MINUS","X_MINUS_Y_PLUS","X_MINUS_Y_MINUS")}
    for p in points:
        quadrant[("X_PLUS" if p[0]>=actor.location[0] else "X_MINUS")+
                 ("_Y_PLUS" if p[1]>=actor.location[1] else "_Y_MINUS")] += 1
    circle = Point(actor.location).buffer(config.coverage_radius, quad_segs=64).intersection(box(0,0,120,80))
    coverage = circle.intersection(Polygon(view.camera_polygon)).area/circle.area
    passing = {"status":"UNAVAILABLE", "reason":"NO_AUTHENTIC_RECORDED_PASS_TARGET"}
    if event.get("type",{}).get("name") == "Pass" and point(event.get("location")):
        end = event.get("pass",{}).get("end_location")
        if point(end):
            passing = segment_indicators(event["location"],end,points,config.corridor_half_width)
    result.update(status="AVAILABLE", indicators={
        "observed_defenders_within_radii":[{"radius":r,"inclusive_count":sum(d<=r for d in distances)} for r in config.radii],
        "raw_x_depth":max((p[0] for p in points),default=0)-min((p[0] for p in points),default=0) if points else None,
        "raw_y_width":max((p[1] for p in points),default=0)-min((p[1] for p in points),default=0) if points else None,
        "quadrant_counts_relative_to_actor":quadrant,
        "observed_cluster_sizes":sorted((len(c) for c in components),reverse=True),
        "largest_pair_separation":max(pairs,key=lambda p:(p[0],p[1])) if pairs else None,
        "camera_pitch_fraction":view.pitch_intersection_area/9600,
        "local_window_camera_coverage_fraction":coverage,
        "local_window_approximation":"64_SEGMENTS_PER_QUADRANT_PITCH_CLIPPED_DISK",
        "recorded_pass_segment":passing})
    return result
