"""Read-only camera-membership evidence, not benchmark or tactical eligibility.

Source: StatsBomb Open Data. Coordinates and actor-relative flags are preserved.
The module performs no I/O and never keeps excluded player coordinates.
"""

from dataclasses import dataclass
import math
import re
from uuid import UUID

from shapely.errors import ShapelyError
from shapely.geometry import Point, Polygon, box

VERSION = "0.1-evidence-view.1"
PITCH_BOUNDS = (0, 0, 120, 80)
AREA_TOLERANCE = 0.000001
ACTOR_TOLERANCE = 1
LIMITATIONS = (
    "Camera membership follows source geometry; calibration and flags are not independently verified.",
    "Excluded or unobserved players are not absent from the football pitch.",
    "Rows are anonymous within one event; row indices are not persistent player identities.",
    "Counts describe retained observations, not the whole team or all local defenders.",
    "No pressure absence, unobstructed lane, tracking, causal or cross-panel claim is established.",
    "Source anomalies remain unresolved; this view grants no benchmark eligibility.",
    "Coordinates are original StatsBomb units, not automatically metres.",
)


class EvidenceViewError(ValueError):
    """Fail closed on missing/invalid required input; no partial view is returned."""

    def __init__(self, code: str, field: str):
        self.code = code
        self.field = field
        super().__init__(f"{code}: {field}")  # Never echo source values/coordinates.


@dataclass(frozen=True)
class PlayerObservation:
    source_row_index: int
    location: tuple[int | float, int | float]
    actor: bool
    teammate: bool
    keeper: bool


@dataclass(frozen=True)
class ExcludedRow:
    """Internal audit reference and flags only, deliberately without a location."""

    source_row_index: int
    actor: bool
    teammate: bool
    keeper: bool
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class SourceIssue:
    code: str
    source_rows: tuple[int, ...] = ()


@dataclass(frozen=True)
class EvidenceView:
    """Immutable single-frame values; no aliases to input dictionaries/lists.

    Observed = on the inclusive reference pitch AND covered by the unmodified
    camera polygon, including its boundary. Defenders use source opponent and
    non-keeper flags relative to the event actor team, never possession_team.
    Issues describe unresolved evidence, not eligibility decisions.
    """

    match_id: int
    event_uuid: str
    index: int
    period: int
    timestamp: str
    event_type_id: int
    actor_team_id: int
    camera_polygon: tuple[tuple[int | float, int | float], ...]
    camera_area: float
    pitch_intersection_area: float
    event_on_pitch: bool
    event_camera_covered: bool
    event_off_camera: bool | None  # None = absent; explicit null is malformed.
    actor_position_id: int | None
    observed_players: tuple[PlayerObservation, ...]
    excluded_rows: tuple[ExcludedRow, ...]
    actor_source_rows: tuple[int, ...]
    actor_correspondence: bool
    issues: tuple[SourceIssue, ...]

    @property
    def observed_defending_outfield(self) -> tuple[PlayerObservation, ...]:
        return tuple(p for p in self.observed_players if not p.teammate and not p.keeper)

    @property
    def actor_observation(self) -> PlayerObservation | None:
        if len(self.actor_source_rows) != 1:
            return None
        return next((p for p in self.observed_players if p.actor), None)

    @property
    def exclusion_counts(self) -> dict[str, int]:
        """Reason counts overlap when a row is outside both camera and pitch."""
        return {reason: sum(reason in p.reasons for p in self.excluded_rows)
                for reason in ("OUTSIDE_CAMERA", "OUTSIDE_PITCH")}

    def to_observed_payload(self) -> dict:
        """Fresh JSON-ready allowlist for later consumers; no service is called.

        Contains coordinates only for observed rows and camera/pitch boundaries.
        Raw events, arbitrary source extras and excluded positions are omitted.
        Even a structurally valid view with issues remains uncertain. This is a
        data-minimisation contract, not approval to transfer licensed source data.
        """
        players = [dict(source_row_index=p.source_row_index, location=list(p.location),
                        actor=p.actor, teammate=p.teammate, keeper=p.keeper)
                   for p in self.observed_players]
        actor = self.actor_observation
        return {
            "view_version": VERSION,
            "source": {"match_id": self.match_id, "event_uuid": self.event_uuid,
                       "index": self.index, "period": self.period, "timestamp": self.timestamp,
                       "event_type_id": self.event_type_id, "actor_team_id": self.actor_team_id},
            "observed_players": players,
            "observed_defending_outfield_rows": [p.source_row_index for p in self.observed_defending_outfield],
            "actor_observed_row": actor.source_row_index if actor else None,
            "visibility": {"camera_polygon": [list(p) for p in self.camera_polygon],
                           "pitch_bounds": list(PITCH_BOUNDS), "camera_area": self.camera_area,
                           "pitch_intersection_area": self.pitch_intersection_area,
                           "event_on_pitch": self.event_on_pitch,
                           "event_camera_covered": self.event_camera_covered,
                           "event_off_camera": self.event_off_camera,
                           "actor_position_id": self.actor_position_id,
                           "actor_correspondence": self.actor_correspondence,
                           "observed_count": len(players), "excluded_count": len(self.excluded_rows),
                           "exclusion_counts": self.exclusion_counts},
            "excluded_source_rows": [dict(source_row_index=p.source_row_index,
                                          reasons=list(p.reasons)) for p in self.excluded_rows],
            "source_issues": [dict(code=i.code, source_rows=list(i.source_rows)) for i in self.issues],
            "benchmark_eligibility": "NOT_ASSESSED",
            "limitations": list(LIMITATIONS),
        }


def _positive_int(value, field):
    if type(value) is not int or value <= 0:
        raise EvidenceViewError("INVALID_STRUCTURE", field)
    return value


def _object_id(value, field):
    if not isinstance(value, dict):
        raise EvidenceViewError("INVALID_STRUCTURE", field)
    return _positive_int(value.get("id"), field + ".id")


def _coordinates(value, field, size=None):
    if (not isinstance(value, list) or (size is not None and len(value) != size)
            or any(not _finite(n) for n in value)):
        raise EvidenceViewError("INVALID_STRUCTURE", field)
    return value


def _finite(value):
    try:
        return type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        return False


def _on_pitch(point):
    return 0 <= point[0] <= 120 and 0 <= point[1] <= 80


def build_evidence_view(match_id: int, event: dict, frame: dict | None) -> EvidenceView:
    """Build a scoped view from adapter records with explicit match_id on both.

    No downloads, source repair, alternative frames or benchmark gates occur.
    Missing frame raises FRAME_MISSING; malformed structure/identity or invalid
    visibility raises EvidenceViewError before a view is returned. Structurally
    valid contradictions (actor, coordinates, keeper, off-camera) remain issues.
    Match membership and duplicate/orphan detection across lists belong to the
    existing adapter/caller; two supplied records cannot prove those properties.
    """
    _positive_int(match_id, "match_id")
    if not isinstance(event, dict):
        raise EvidenceViewError("INVALID_STRUCTURE", "event")
    if frame is None:
        raise EvidenceViewError("FRAME_MISSING", "frame")
    if not isinstance(frame, dict):
        raise EvidenceViewError("INVALID_STRUCTURE", "frame")
    for name, record in (("event", event), ("frame", frame)):
        if _positive_int(record.get("match_id"), name + ".match_id") != match_id:
            raise EvidenceViewError("IDENTITY_MISMATCH", name + ".match_id")
    uid = event.get("id")
    try:
        if not isinstance(uid, str):
            raise ValueError
        UUID(uid)
    except ValueError:
        raise EvidenceViewError("INVALID_STRUCTURE", "event.id") from None
    if frame.get("event_uuid") != uid:
        raise EvidenceViewError("IDENTITY_MISMATCH", "frame.event_uuid")
    index = _positive_int(event.get("index"), "event.index")
    period = _positive_int(event.get("period"), "event.period")
    stamp = event.get("timestamp")
    if not isinstance(stamp, str) or re.fullmatch(r"\d{2}:[0-5]\d:[0-5]\d\.\d{3}", stamp) is None:
        raise EvidenceViewError("INVALID_STRUCTURE", "event.timestamp")
    team = _object_id(event.get("team"), "event.team")
    kind = _object_id(event.get("type"), "event.type")
    location = _coordinates(event.get("location"), "event.location", 2)
    off_camera = event.get("off_camera")
    if "off_camera" in event and type(off_camera) is not bool:
        raise EvidenceViewError("INVALID_STRUCTURE", "event.off_camera")
    position = _object_id(event["position"], "event.position") if "position" in event else None
    players = frame.get("freeze_frame")
    if not isinstance(players, list):
        raise EvidenceViewError("INVALID_STRUCTURE", "frame.freeze_frame")
    # Validate every row before exclusion: malformed off-camera dots cannot vanish.
    for row, p in enumerate(players):
        field = f"frame.freeze_frame[{row}]"
        if not isinstance(p, dict):
            raise EvidenceViewError("INVALID_STRUCTURE", field)
        _coordinates(p.get("location"), field + ".location", 2)
        for flag in ("actor", "teammate", "keeper"):
            if type(p.get(flag)) is not bool:
                raise EvidenceViewError("INVALID_STRUCTURE", field + "." + flag)
    area = _coordinates(frame.get("visible_area"), "frame.visible_area")
    if (len(area) < 8 or len(area) % 2 or area[:2] != area[-2:]
            or len(set(zip(area[::2], area[1::2]))) < 3):
        raise EvidenceViewError("INVALID_VISIBILITY", "frame.visible_area")
    vertices = tuple(zip(area[::2], area[1::2]))
    try:
        poly = Polygon(vertices)
        if not poly.is_valid or not math.isfinite(poly.area) or poly.area <= AREA_TOLERANCE:
            raise EvidenceViewError("INVALID_VISIBILITY", "frame.visible_area")
        clipped_area = poly.intersection(box(*PITCH_BOUNDS)).area
        if not math.isfinite(clipped_area) or clipped_area <= AREA_TOLERANCE:
            raise EvidenceViewError("INVALID_VISIBILITY", "frame.visible_area.pitch_intersection")
        observed, excluded = [], []
        for row, p in enumerate(players):
            reasons = tuple(code for code, failed in (
                ("OUTSIDE_CAMERA", not poly.covers(Point(p["location"]))),
                ("OUTSIDE_PITCH", not _on_pitch(p["location"]))) if failed)
            flags = (row, p["actor"], p["teammate"], p["keeper"])
            if reasons:
                excluded.append(ExcludedRow(*flags, reasons))
            else:
                observed.append(PlayerObservation(row, tuple(p["location"]), *flags[1:]))
        event_covered = bool(poly.covers(Point(location)))
    except ShapelyError:
        raise EvidenceViewError("INVALID_VISIBILITY", "frame.geometry_operation") from None
    actors = tuple(i for i, p in enumerate(players) if p["actor"])
    issues = []
    for code in ("OUTSIDE_CAMERA", "OUTSIDE_PITCH"):
        rows = tuple(p.source_row_index for p in excluded if code in p.reasons)
        if rows:
            issues.append(SourceIssue(code, rows))
    if not _on_pitch(location):
        issues.append(SourceIssue("EVENT_OUTSIDE_PITCH"))
    if not event_covered:
        issues.append(SourceIssue("EVENT_OUTSIDE_CAMERA"))
    if off_camera is True:
        issues.append(SourceIssue("EVENT_OFF_CAMERA"))
    actor_ok = len(actors) == 1
    if not actor_ok:
        issues.append(SourceIssue("ACTOR_COUNT", actors))
    else:
        actor = players[actors[0]]
        distance = math.dist(actor["location"], location)
        actor_ok = actor["teammate"] and distance <= ACTOR_TOLERANCE
        if not actor_ok:
            issues.append(SourceIssue("ACTOR_CORRESPONDENCE", actors))
        if actors[0] not in {p.source_row_index for p in observed}:
            issues.append(SourceIssue("ACTOR_NOT_OBSERVED", actors))
        if distance > ACTOR_TOLERANCE and math.dist(
                (120 - actor["location"][0], 80 - actor["location"][1]), location) <= ACTOR_TOLERANCE:
            issues.append(SourceIssue("POSSIBLE_ORIENTATION", actors))
        if position is not None and actor["keeper"] != (position == 1):
            issues.append(SourceIssue("ACTOR_KEEPER_CONTRADICTION", actors))
    for side in (True, False):
        keepers = tuple(i for i, p in enumerate(players) if p["teammate"] is side and p["keeper"])
        if len(keepers) > 1:
            issues.append(SourceIssue("MULTIPLE_KEEPERS", keepers))
    return EvidenceView(match_id, uid, index, period, stamp, kind, team, vertices,
                        poly.area, clipped_area, _on_pitch(location), event_covered,
                        off_camera, position, tuple(observed), tuple(excluded), actors,
                        bool(actor_ok), tuple(issues))
