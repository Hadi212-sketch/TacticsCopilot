"""Faithful, nested StatsBomb Open Data access for the 2022 World Cup.

Data source: StatsBomb (https://github.com/statsbomb/open-data).
See docs/data_feasibility.md for licensing and observation limitations.
No coordinate conversion, tactical filtering or frame correction is performed.
"""

from copy import deepcopy
import math
import re
from typing import Any

from requests.exceptions import RequestException
from statsbombpy import sb

COMPETITION_ID = 43
SEASON_ID = 106


class DataValidationError(ValueError):
    """Source records violate the documented structural or join contract."""


class DataAccessError(RuntimeError):
    """The official source could not be retrieved or decoded."""


def _match_id(value: int) -> None:
    if type(value) is not int or value <= 0:
        raise DataValidationError("match_id must be a positive integer")


def _fetch(function, **kwargs):
    try:
        # Explicitly select public access, even if SB credentials exist locally.
        return function(fmt="dict", creds={}, **kwargs)
    except RequestException as exc:
        raise DataAccessError("StatsBomb Open Data request failed") from exc
    except (KeyError, TypeError, ValueError) as exc:
        raise DataValidationError("Unexpected statsbombpy source structure") from exc


def list_supported_matches() -> list[dict[str, Any]]:
    """Return nested match metadata for competition 43 / season 106.

    Preserve source order and all fields. Membership establishes competition
    support, not event-level 360 availability or tactical usability.
    """
    source = _fetch(sb.matches, competition_id=COMPETITION_ID, season_id=SEASON_ID)
    if not isinstance(source, dict) or not source:
        raise DataValidationError("Expected a non-empty match dictionary")
    for key, match in source.items():
        if not isinstance(match, dict):
            raise DataValidationError("Expected match metadata objects")
        _match_id(match.get("match_id"))
        if key != match["match_id"]:
            raise DataValidationError("Match dictionary key disagrees with match_id")
        if (
            not isinstance(match.get("competition"), dict)
            or match["competition"].get("competition_id") != COMPETITION_ID
            or not isinstance(match.get("season"), dict)
            or match["season"].get("season_id") != SEASON_ID
        ):
            raise DataValidationError("Match is outside competition 43 / season 106")
    return deepcopy(list(source.values()))


def _require_supported(match_id: int) -> None:
    _match_id(match_id)
    if not any(m["match_id"] == match_id for m in list_supported_matches()):
        raise DataValidationError(f"Unsupported 2022 World Cup match: {match_id}")


def _records(records, label: str) -> None:
    if not isinstance(records, list) or any(not isinstance(r, dict) for r in records):
        raise DataValidationError(f"{label} must be a list of record objects")


def _key(record: dict, name: str, match_id: int) -> str:
    if type(record.get("match_id")) is not int or record["match_id"] != match_id:
        raise DataValidationError(f"{name} record has missing/mismatched match_id")
    value = record.get(name)
    if not isinstance(value, str) or not value.strip():
        raise DataValidationError(f"Missing/invalid {name}")
    return value


def _events(events: list, match_id: int) -> None:
    _records(events, "events")
    seen = set()
    for event in events:
        key = _key(event, "id", match_id)
        if key in seen:
            raise DataValidationError(f"Duplicate event ID in match {match_id}: {key}")
        seen.add(key)
        for name in ("index", "period"):
            if type(event.get(name)) is not int or event[name] <= 0:
                raise DataValidationError(f"Event {key} has invalid {name}")
        stamp = event.get("timestamp")
        if not isinstance(stamp, str) or not re.fullmatch(
            r"\d{2}:[0-5]\d:[0-5]\d\.\d{3}", stamp
        ):
            raise DataValidationError(f"Event {key} has invalid timestamp")


def _coordinates(value, label: str, length: int | None = None) -> None:
    if (
        not isinstance(value, list)
        or (length is not None and len(value) != length)
        or any(type(x) not in (int, float) or not math.isfinite(x) for x in value)
    ):
        raise DataValidationError(f"Invalid {label} coordinates")


def _frames(frames: list, match_id: int) -> None:
    _records(frames, "frames")
    seen = set()
    for frame in frames:
        key = _key(frame, "event_uuid", match_id)
        if key in seen:
            raise DataValidationError(f"Duplicate frame UUID in match {match_id}: {key}")
        seen.add(key)
        # Unavailable visible area remains absent, null or empty, as supplied.
        area = frame.get("visible_area")
        if area is not None:
            _coordinates(area, "visible_area")
            if area and (len(area) < 8 or len(area) % 2 or area[:2] != area[-2:]):
                raise DataValidationError(f"Frame {key} has malformed visible_area")
        players = frame.get("freeze_frame")
        _records(players, "freeze_frame")
        for player in players:
            _coordinates(player.get("location"), "player location", length=2)
            if any(type(player.get(flag)) is not bool for flag in ("actor", "teammate", "keeper")):
                raise DataValidationError(f"Frame {key} has invalid player Boolean flags")
        # Do not enforce actor count, team interpretation, pitch bounds or alignment.


def get_events(match_id: int) -> list[dict[str, Any]]:
    """Retrieve nested events in original source order, including all periods.

    statsbombpy adds match_id. No optional field, timestamp, index or location is
    rewritten. Empty/malformed source data raises instead of looking successful.
    """
    _require_supported(match_id)
    source = _fetch(sb.events, match_id=match_id, flatten_attrs=False)
    if not isinstance(source, dict) or not source:
        raise DataValidationError("Expected a non-empty event dictionary")
    events = list(source.values())
    _events(events, match_id)
    if any(key != event["id"] for key, event in source.items()):
        raise DataValidationError("Event dictionary key disagrees with event ID")
    return deepcopy(events)


def get_frames(match_id: int) -> list[dict[str, Any]]:
    """Retrieve nested event-associated 360 records, never flattened player rows.

    An empty source list is preserved (no frames). Retrieval failures raise and
    are never converted to an empty list. Existing suspect observations remain.
    """
    _require_supported(match_id)
    frames = _fetch(sb.frames, match_id=match_id)
    _frames(frames, match_id)
    return deepcopy(frames)


def join_event_frames(
    match_id: int, events: list[dict[str, Any]], frames: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Left join one match by events.id == frames.event_uuid, preserving order.

    Each result is {match_id, event, frame}; frame is explicitly None when absent.
    Inputs must carry the same match_id, as supplied by the retrieval functions.
    Wrong/missing match context, duplicate IDs, orphan frames and malformed core
    records raise DataValidationError. Empty offline lists are permitted. Inputs
    and outputs do not share nested mutable data. UUIDs are opaque source keys.
    """
    _match_id(match_id)
    _events(events, match_id)
    _frames(frames, match_id)
    by_id = {frame["event_uuid"]: frame for frame in frames}
    orphan_ids = by_id.keys() - {event["id"] for event in events}
    if orphan_ids:
        raise DataValidationError(f"Orphan frame UUIDs in match {match_id}: {sorted(orphan_ids)}")
    return [
        {"match_id": match_id, "event": deepcopy(event), "frame": deepcopy(by_id.get(event["id"]))}
        for event in events
    ]


def get_joined_events(match_id: int) -> list[dict[str, Any]]:
    """Retrieve supported match events and 360, then perform the validated join."""
    return join_event_frames(match_id, get_events(match_id), get_frames(match_id))
