"""Explicit extra StatsBomb sources for the interactive demo only.

The approved World Cup data API stays unchanged. This narrow adapter calls its
existing validation helpers but only after the caller supplies an allowlisted
match ID obtained from pinned metadata.
"""
from copy import deepcopy

from tacticscopilot import data

DEMO_COMPETITION_SEASONS = ((43, 106), (11, 90), (9, 281), (7, 108), (7, 235))


def list_competition_matches(competition_id, season_id):
    if (type(competition_id) is not int or type(season_id) is not int
            or (competition_id, season_id) not in DEMO_COMPETITION_SEASONS):
        raise data.DataValidationError("Unsupported demo competition season")
    source = data._fetch(data.sb.matches, competition_id=competition_id, season_id=season_id)
    if not isinstance(source, dict) or not source:
        raise data.DataValidationError("Expected a non-empty match dictionary")
    rows = []
    for key, match in source.items():
        if not isinstance(match, dict):
            raise data.DataValidationError("Expected match metadata objects")
        data._match_id(match.get("match_id"))
        if (key != match["match_id"] or not isinstance(match.get("competition"), dict)
                or match["competition"].get("competition_id") != competition_id
                or not isinstance(match.get("season"), dict)
                or match["season"].get("season_id") != season_id):
            raise data.DataValidationError("Match metadata is outside the requested competition season")
        rows.append(match)
    return deepcopy(rows)


def _require_allowlisted(match_id, supported_match_ids):
    data._match_id(match_id)
    if (type(supported_match_ids) not in (set, frozenset, list, tuple)
            or match_id not in supported_match_ids):
        raise data.DataValidationError("Match is outside the verified demo catalogue")


def get_events(match_id, *, supported_match_ids):
    _require_allowlisted(match_id, supported_match_ids)
    source = data._fetch(data.sb.events, match_id=match_id, flatten_attrs=False)
    if not isinstance(source, dict) or not source:
        raise data.DataValidationError("Expected a non-empty event dictionary")
    events = list(source.values())
    data._events(events, match_id)
    if any(key != event["id"] for key, event in source.items()):
        raise data.DataValidationError("Event dictionary key disagrees with event ID")
    return deepcopy(events)


def get_frames(match_id, *, supported_match_ids):
    _require_allowlisted(match_id, supported_match_ids)
    frames = data._fetch(data.sb.frames, match_id=match_id)
    data._frames(frames, match_id)
    return deepcopy(frames)
