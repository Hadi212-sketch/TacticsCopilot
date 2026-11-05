"""Source-faithful 3D scene data for one StatsBomb shot event.

This is a single event snapshot with a recorded shot endpoint. It is not video,
player tracking, or a reconstructed ball trajectory. Excluded player positions
are never included in the returned scene.
"""

import math

from tacticscopilot.evidence_view import EvidenceViewError, build_evidence_view

VERSION = "match-linked-shot-scene-v1"
PITCH_BOUNDS = (0.0, 120.0, 0.0, 80.0)
_ALLOWED_ROW_WARNINGS = {"OUTSIDE_CAMERA", "OUTSIDE_PITCH"}


class ShotSceneUnavailable(ValueError):
    """A fixed, source-safe reason why no 3D shot scene can be built."""

    def __init__(self, code):
        self.code = code
        super().__init__(code)


def _finite_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _pair_matches(value, mapping):
    return (type(value) is dict and type(value.get("id")) is int
            and mapping.get(value["id"]) == value.get("name"))


def build_shot_moment_scene(match_id, event, frame):
    """Return a bounded observed-only scene from one authenticated source pair.

    The caller must first retrieve the event/frame through the trusted pinned
    StatsBomb adapter. This function validates their match/UUID relationship and
    reuses EvidenceView for camera, player-flag, and coordinate validation.
    """
    from tacticscopilot.match_browser import SHOT_OUTCOMES, SHOT_TYPES

    if frame is None:
        raise ShotSceneUnavailable("NO_360_FRAME")
    try:
        view = build_evidence_view(match_id, event, frame)
    except EvidenceViewError as exc:
        raise ShotSceneUnavailable("SOURCE_FRAME_INVALID") from None
    kind = event.get("type")
    if not _pair_matches(kind, {16: "Shot"}):
        raise ShotSceneUnavailable("NOT_A_SHOT_EVENT")
    shot = event.get("shot")
    if type(shot) is not dict:
        raise ShotSceneUnavailable("SHOT_FIELDS_UNAVAILABLE")
    if not (_pair_matches(shot.get("outcome"), SHOT_OUTCOMES)
            and _pair_matches(shot.get("type"), SHOT_TYPES)):
        raise ShotSceneUnavailable("SHOT_CLASSIFICATION_UNVERIFIED")
    endpoint = shot.get("end_location")
    if (type(endpoint) is not list or len(endpoint) != 3
            or not all(_finite_number(value) for value in endpoint)):
        raise ShotSceneUnavailable("THREE_D_ENDPOINT_UNAVAILABLE")
    x, y, height = endpoint
    if not (0 <= x <= 120 and 0 <= y <= 80 and height >= 0):
        raise ShotSceneUnavailable("THREE_D_ENDPOINT_OUTSIDE_DRAWABLE_PITCH")

    actor = view.actor_observation
    issue_codes = sorted({issue.code for issue in view.issues})
    if (actor is None or not view.actor_correspondence or not view.event_on_pitch
            or not view.event_camera_covered or view.event_off_camera is True):
        raise ShotSceneUnavailable("ACTOR_OR_EVENT_NOT_CAMERA_VERIFIED")
    # Excluded non-actor points stay excluded, with their row-level warnings.
    # Other source contradictions are too material for this view to present as
    # a clean scene; the caller gets a fixed unavailable status instead.
    if set(issue_codes) - _ALLOWED_ROW_WARNINGS:
        raise ShotSceneUnavailable("SOURCE_REVIEW_REQUIRED")

    observed = [
        {"source_row_index": player.source_row_index,
         "x": player.location[0], "y": player.location[1],
         "actor": player.actor, "teammate": player.teammate,
         "goalkeeper": player.keeper}
        for player in view.observed_players
    ]
    source_team = event.get("team") if type(event.get("team")) is dict else {}
    source_player = event.get("player") if type(event.get("player")) is dict else {}
    return {
        "version": VERSION,
        "status": "AVAILABLE",
        "source": {"source_name": "StatsBomb Open Data",
                   "match_id": view.match_id, "event_uuid": view.event_uuid,
                   "event_index": view.index, "period": view.period,
                   "timestamp": view.timestamp,
                   "minute": event.get("minute") if type(event.get("minute")) is int else None,
                   "second": event.get("second") if type(event.get("second")) is int else None,
                   "team": source_team.get("name") if type(source_team.get("name")) is str else None,
                   "actor": source_player.get("name") if type(source_player.get("name")) is str else None},
        "shot": {"outcome": shot["outcome"]["name"],
                 "type": shot["type"]["name"]},
        "coordinates": {"pitch_bounds": list(PITCH_BOUNDS),
                        "event_location": list(event["location"]),
                        "shot_end_location_3d": list(endpoint),
                        "camera_polygon": [list(point) for point in view.camera_polygon],
                        "observed_players": observed},
        "visibility": {"actor_source_row": actor.source_row_index,
                       "actor_correspondence": view.actor_correspondence,
                       "observed_player_count": len(view.observed_players),
                       "observed_defending_outfield_count": len(view.observed_defending_outfield),
                       "excluded_player_count": len(view.excluded_rows),
                       "exclusion_counts": view.exclusion_counts,
                       "source_issue_codes": issue_codes},
        "limitations": [
            "One event-associated 360 snapshot; this is not match video.",
            "The source records the shot event location and 3D endpoint, not the ball-flight path or its timing.",
            "The scene draws only camera-observed player rows; excluded points are omitted and may still be on the field.",
            "Anonymous snapshot rows do not establish persistent player identities or movement.",
            "Player positions are ground-plane observations; no 3D player bodies are supplied by this source.",
            "StatsBomb coordinates are preserved as supplied; no metre conversion or orientation correction is applied.",
            "This visualization does not establish pressure, causation, or benchmark eligibility.",
        ],
        "benchmark_eligibility": "NOT_ASSESSED",
        "external_ai_transmission": "NOT_AUTHORIZED",
    }


def shot_scene_availability(match_id, event, frame):
    """Small source-free availability summary for the local match browser."""
    try:
        build_shot_moment_scene(match_id, event, frame)
        return {"available": True, "reason": None}
    except ShotSceneUnavailable as exc:
        return {"available": False, "reason": exc.code}
