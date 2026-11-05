"""Expanded demo scope adapter around the unchanged semantic selector."""
from copy import deepcopy

from tacticscopilot import demo_data, selection


def discover_demo_candidates(match, events):
    """Apply unchanged v0.1 event/timing rules within the explicit demo scope.

    Only the selector's original competition/stage guard is adapted so group
    stage and regular-season fixtures can be explored. No event threshold,
    source record, candidate disposition, or approved benchmark is modified.
    """
    if (not isinstance(match, dict) or not isinstance(match.get("competition"), dict)
            or not isinstance(match.get("season"), dict)):
        raise ValueError("Malformed demo match metadata")
    pair = (match["competition"].get("competition_id"), match["season"].get("season_id"))
    if pair not in demo_data.DEMO_COMPETITION_SEASONS:
        raise ValueError("Match is outside the verified demo scope")
    stage = match.get("competition_stage")
    if (type(stage) is not dict or type(stage.get("id")) is not int
            or type(stage.get("name")) is not str):
        raise ValueError("Malformed source stage metadata")
    proxy = deepcopy(match)
    proxy["competition"]["competition_id"] = 43
    proxy["season"]["season_id"] = 106
    proxy["competition_stage"] = {"id": 33, "name": "Round of 16"}
    result = selection.discover_semantic_candidates(proxy, events)
    result["discovery_scope"] = "EXPANDED_DEMO_CATALOGUE_NOT_BENCHMARK"
    return result
