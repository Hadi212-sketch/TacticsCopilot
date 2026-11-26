"""StatsBomb lineup projection and inspector coverage."""

from collections import defaultdict
from itertools import combinations
import json
from threading import Thread

from tacticscopilot import mcp_tools
from tacticscopilot.browse_catalogue import MATCHES_WITH_COMPLETE_SEQUENCES
from tacticscopilot.demo_tools import DemoFootballTools
from tacticscopilot.match_analytics import build_match_stats
from tacticscopilot.match_lineups import build_match_lineups
from tacticscopilot.web import Prototype, make_server
from tacticscopilot.wc2022_clubs import ROSTER_PATH, _squads
from test_local_web import request
from test_match_analytics import fixture_match, named, pinned_catalogue, synthetic_log


def lineup_log(match):
    events, lineups = synthetic_log(match)
    # Keep the existing action log and add distinct positional roles for both XIs.
    roles = [(1, "Goalkeeper"), (2, "Right Back"), (3, "Right Center Back"), (5, "Left Center Back"),
             (6, "Left Back"), (10, "Center Defensive Midfield"), (13, "Right Center Midfield"),
             (15, "Left Center Midfield"), (17, "Right Wing"), (23, "Center Forward"), (21, "Left Wing")]
    lineups[0]["lineup"].append(dict(player_id=5, player_name="Test Substitute", jersey_number=5,
                                    positions=[dict(position_id=10, position=roles[5][1],
                                                    start_reason="Substitution - On (Tactical)")]))
    home_assignments = {10: 1, 23: 2}
    away_assignments = {1: 3, 5: 4}
    starts = []
    for side, team_rows, assignments in zip(("home_team", "away_team"), lineups, (home_assignments, away_assignments)):
        team = match[side]
        records = {row["player_id"]: row for row in team_rows["lineup"]}
        xi = []
        for index, (role, name) in enumerate(roles, 1):
            pid = assignments.get(role, team["id"] * 100 + index)
            row = records.get(pid)
            if row is None:
                row = dict(player_id=pid, player_name=f"{team['name']} {name}", jersey_number=index + 6)
                team_rows["lineup"].append(row)
            row["positions"] = [dict(position_id=role, position=name, start_reason="Starting XI")]
            xi.append(dict(player=dict(id=pid, name=row["player_name"]), position=dict(id=role, name=name),
                           jersey_number=row["jersey_number"]))
        starts.append(dict(id=f"start-{team['id']}", index=len(starts)+1, type=named("Starting XI"), team=team,
                           minute=0, second=0, timestamp="00:00:00.000", period=1,
                           tactics=dict(formation=433, lineup=xi)))
    for event in events:
        event["index"] += 2
        if event["type"]["name"] == "Substitution":
            event.update(period=2, minute=75, second=0, timestamp="00:30:00.000")
        if event["type"]["name"] == "Pass":
            event["pass"]["end_location"] = [100, 45]
    events.extend(dict(id=f"end-{period}", index=100+period, type=named("Half End"), team=match["home_team"],
                       period=period, minute=minute, second=0, timestamp=stamp)
                  for period, minute, stamp in ((1, 48, "00:48:00.000"), (2, 94, "00:49:00.000")))
    metadata = dict(match_id=match["match_id"],
                    home_team=dict(managers=[named(f"{match['home_team']['name']} Coach")]),
                    away_team=dict(managers=[named(f"{match['away_team']['name']} Coach")]))
    return starts + events, lineups, metadata


def players_for(result):
    return {p["player_id"]: p for team in result["teams"] for p in team["starters"] + team["substitutes"]}


def test_lineups_roles_actions_and_substitutions(fixture_match):
    events, lineups, metadata = lineup_log(fixture_match)
    result = build_match_lineups(fixture_match, reversed(events), lineups, metadata)
    home, away = result["teams"]
    assert home["managers"] == ["Argentina Coach"]
    assert away["managers"] == ["France Coach"]
    assert home["formation"] == away["formation"] == "4-3-3"
    assert len(home["starters"]) == len(away["starters"]) == 11
    players = players_for(result)
    for pid, role, headline in (
        (1, "MID", "Completed passes · accuracy"), (2, "FWD", "Goals · xG"),
        (3, "GK", "Saves"), (4, "DEF", "Tackles won · success"),
    ):
        assert players[pid]["role_group"] == role
        tiles = players[pid]["role_highlights"]
        assert len(tiles) == 6 and tiles[0]["label"] == headline
    assert players[1]["minutes_played"] == 75 and players[1]["observed_seconds_played"] == 78*60
    assert players[1]["subbed_out_minute"] == 75 and players[1]["replaced_by"]["id"] == 5
    assert players[5]["used"] and players[5]["minutes_played"] == 15 and players[5]["observed_seconds_played"] == 19*60
    assert players[5]["subbed_in_minute"] == 75 and players[5]["replaced_player"]["id"] == 1
    assert players[5]["role_group"] == "MID"
    assert players[6]["used"] is False and players[6]["impact_score"] is None
    assert "summary" not in players[6] and "pitch_map" not in players[6]
    assert "is_captain" not in players[1]
    assert players[1]["passing"]["passes_under_pressure_completed"] == 1
    assert players[1]["pitch_map"]["key_passes"][0]["end_x"] == 100
    assert players[2]["shooting"]["shootout_goals"] == 1
    assert players[2]["shooting"]["techniques"] == {"Normal": 6}
    assert len(players[4]["pitch_map"]["defensive_actions"]) == 6
    assert players[4]["defending"]["tackle_success_pct"] == 50.0


def test_lineups_http_status_and_cache(fixture_match, monkeypatch):
    events, lineups, metadata = lineup_log(fixture_match)
    source = {"events/10.json": events, "lineups/10.json": lineups, "matches/43/106.json": [metadata],
              "three-sixty/10.json": []}
    loads = []

    def pinned(path):
        loads.append(path)
        return source[path]

    monkeypatch.setattr(mcp_tools, "_pinned_raw", pinned)
    app = Prototype()
    monkeypatch.setattr(app, "matches", lambda: {"matches": [fixture_match]})
    server = make_server(0, app)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        status, headers, raw = request(server, "GET", "/api/matches/10/lineups")
        assert status == 200 and headers["Content-Type"].startswith("application/json")
        body = json.loads(raw)
        assert body["match_id"] == 10 and body["teams"][0]["managers"] == ["Argentina Coach"]
        assert request(server, "GET", "/api/matches/10/lineups")[2] == raw
        status, _, raw = request(server, "GET", "/api/matches/999/lineups")
        assert status == 404 and json.loads(raw) == {"error": "UNKNOWN_MATCH"}
        assert loads == list(source)
    finally:
        server.shutdown()
        server.server_close()
        app.close()
        thread.join(timeout=5)


def test_pinned_lineups_all_52_fixtures(pinned_catalogue, monkeypatch):
    records, _ = pinned_catalogue
    def unexpected_network(*args, **kwargs):
        raise AssertionError("The roster must load offline.")

    monkeypatch.setattr("requests.sessions.Session.request", unexpected_network)
    _squads.cache_clear()
    roster = json.loads(ROSTER_PATH.read_text(encoding="utf-8"))
    assert roster["source"] == "2022 FIFA World Cup official squad club affiliations (November 2022)"
    assert roster["statsbomb_revision"] == mcp_tools.REVISION
    assert len(roster["squads"]) == 32
    assert sum(len(squad) for squad in roster["squads"].values()) == 831
    checked = set()
    clubs = {}
    for mid in MATCHES_WITH_COMPLETE_SEQUENCES:
        match = DemoFootballTools._match_summary(records[mid])
        events = mcp_tools._pinned_raw(f"events/{mid}.json")
        squads = mcp_tools._pinned_raw(f"lineups/{mid}.json")
        result = build_match_lineups(match, events, squads, records[mid])
        stats = build_match_stats(match, events, squads)
        shared = {p["player_id"]: p["impact_score"] for p in stats["players"]}
        lineup_players = players_for(result)
        leaders = [stats["impact_leader"], stats["opposing_impact_leader"], *stats["category_leaders"]]
        for leader in leaders:
            assert leader["club"] and leader["club"] == lineup_players[leader["player_id"]]["club"]
        points = defaultdict(set)
        pass_ends = defaultdict(set)
        for event in events:
            if event.get("player") and event.get("location") and event["period"] < 5:
                pid = event["player"]["id"]
                points[pid].add(tuple(event["location"][:2]))
                end = event.get("pass", {}).get("end_location")
                if end:
                    pass_ends[pid].add(tuple(end[:2]))
        assert result["impact_leader_id"] == stats["impact_leader"]["player_id"]
        for team in result["teams"]:
            assert len(team["starters"]) == 11 and team["managers"]
            assert all(player["used"] for player in team["starters"])
            positions = [(player["pitch_x"], player["pitch_y"]) for player in team["starters"]]
            assert all(.1 <= x <= .9 and .1 <= y <= .9 for x, y in positions)
            assert all(abs(a-c) >= .18 or abs(b-d) >= .125 for (a, b), (c, d) in combinations(positions, 2))
        for pid, player in lineup_players.items():
            assert pid not in clubs or clubs[pid] == player["club"]
            clubs[pid] = player["club"]
            if not player["used"]:
                assert player["minutes_played"] is None and player["impact_score"] is None
                continue
            assert 0 <= player["minutes_played"] <= stats["regulation_minutes"]
            assert player["observed_seconds_played"] >= player["minutes_played"]*60
            assert player["impact_score"] == shared[pid]
            assert len(player["role_highlights"]) == 6
            pitch = player["pitch_map"]
            assert all(tuple(point) in points[pid] for point in pitch["touches"])
            for layer in ("shots", "key_passes", "defensive_actions"):
                assert all((item["x"], item["y"]) in points[pid] for item in pitch[layer])
            assert all((item["end_x"], item["end_y"]) in pass_ends[pid] for item in pitch["key_passes"])
        checked.add(mid)
    assert len(checked) == roster["audited_matches"] == 52
    covered = sum(bool(club) for club in clubs.values())
    assert covered == len(clubs) == roster["verified_players"] == 826
    print(f"World Cup club coverage: {covered}/{len(clubs)} unique players across {len(checked)} fixtures.")
    assert {pid: clubs[pid] for pid in (3336, 22084, 4354, 3009, 5503, 30714, 6909)} == {
        3336: "Manchester United", 22084: "Arsenal", 4354: "Manchester City",
        3009: "Paris Saint-Germain", 5503: "Paris Saint-Germain", 30714: "Borussia Dortmund",
        6909: "Aston Villa",
    }


def test_pinned_final_starting_xis_coaches_substitutes_and_keepers(pinned_catalogue):
    records, _ = pinned_catalogue
    mid = 3869685
    events = mcp_tools._pinned_raw(f"events/{mid}.json")
    result = build_match_lineups(DemoFootballTools._match_summary(records[mid]), events,
                                 mcp_tools._pinned_raw(f"lineups/{mid}.json"), records[mid])
    argentina, france = result["teams"]
    assert [p["player_id"] for p in argentina["starters"]] == [
        6909, 29201, 20572, 3090, 5507, 38718, 7797, 27886, 5503, 2995, 29560]
    assert [p["player_id"] for p in france["starters"]] == [
        3099, 4445, 5485, 8519, 6704, 10481, 3026, 5477, 5487, 3009, 3604]
    assert [argentina["formation"], france["formation"]] == ["4-3-3", "4-2-3-1"]
    assert argentina["managers"] == ["Lionel Sebastián Scaloni"]
    assert france["managers"] == ["Didier Deschamps"]
    players = players_for(result)
    assert result["impact_leader_id"] == 3009
    assert (players[3009]["goals"], players[3009]["shootout_goals"], players[3009]["impact_score"]) == (3, 1, 10.0)
    assert [players[pid]["subbed_in_minute"] for pid in (22097, 2972, 8217)] == [40, 41, 70]
    assert [players[pid]["replaced_player"]["id"] for pid in (22097, 2972, 8217)] == [5477, 3604, 5487]
    assert players[2995]["subbed_out_minute"] == 63
    assert players[5743]["used"] and players[5743]["minutes_played"] == 0
    assert players[5743]["observed_seconds_played"] == 201.31
    for team, name in ((argentina, "Franco Armani"), (france, "Alphonse Areola")):
        reserve = next(p for p in team["substitutes"] if p["full_name"] == name)
        assert not reserve["used"] and reserve["minutes_played"] is None
    fields = ("saves", "shots_faced", "on_target_faced", "goals_conceded", "save_pct", "shootout_saves", "shootout_conceded")
    assert [players[6909]["goalkeeping"][key] for key in fields] == [2, 10, 5, 3, 40.0, 1, 2]
    by_id = {event["id"]: event for event in events}
    for player in (p for p in players.values() if p["used"]):
        reel = player["broadcast_moments"]
        assert len(reel) <= 6
        indices = [by_id[row["event_id"]]["index"] for row in reel]
        assert indices == sorted(set(indices))
        for row in reel:
            event = by_id[row["event_id"]]
            assert event["player"]["id"] == player["player_id"]
            assert (row["period"], row["timestamp"]) == (event["period"], event["timestamp"])
    mbappe = players[3009]["broadcast_moments"]
    assert [(row["clock"]["label"], row["label"]) for row in mbappe if row["category"] == "goal"] == [
        ("79:24", "Goal (Penalty)"), ("80:59", "Goal (Open Play)"), ("117:05", "Goal (Penalty)")]
    assert any(row["category"] == "shootout" for row in mbappe)
    martinez = players[6909]["broadcast_moments"]
    assert any(row["clock"]["label"] == "122:44" and row["category"] == "save" for row in martinez)
    assert any(row["period"] == 5 and row["label"] == "Shootout save" for row in martinez)
    assert [players[3099]["goalkeeping"][key] for key in fields] == [7, 20, 10, 3, 70.0, 0, 4]
    assert players[6909]["minutes_played"] == players[3099]["minutes_played"] == 120
