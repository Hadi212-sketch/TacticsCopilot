"""Offline club affiliations at the start of the 2022 FIFA World Cup."""

from functools import lru_cache
import json
from pathlib import Path

ROSTER_PATH = Path(__file__).with_name("data") / "wc2022_player_clubs.json"
COUNTRIES = {"IR Iran": "Iran", "USA": "United States", "South Korea": "Korea Republic"}


def country_key(country):
    return COUNTRIES.get(country, country)


@lru_cache(maxsize=1)
def _squads():
    with ROSTER_PATH.open(encoding="utf-8") as roster:
        return json.load(roster)["squads"]


def player_club(country, number, player_id):
    if number is None:
        return None
    entry = _squads().get(country_key(country), {}).get(str(number))
    if entry and entry.get("statsbomb_id") == player_id:
        return entry["club"] or None
    return None


def roster_names(countries):
    """Supply tournament name variants for matching active and benched players."""
    squads = _squads()
    return [dict(player_id=entry["statsbomb_id"], player_name=name)
            for country in countries for entry in squads.get(country_key(country), {}).values()
            if "statsbomb_id" in entry for name in (entry["player"], *entry.get("statsbomb_aliases", ()))]
