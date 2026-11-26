"""Exact event projections, local HTTP behavior, and the pinned 52-fixture sweep."""

from http.client import HTTPConnection
import json
from pathlib import Path
from threading import Thread

import pytest

from tacticscopilot import mcp_tools
from tacticscopilot.browse_catalogue import MATCHES_WITH_COMPLETE_SEQUENCES
from tacticscopilot.demo_tools import DemoFootballTools
from tacticscopilot.match_analytics import MatchAnalytics, build_match_stats
from tacticscopilot.web import Prototype, make_server


def named(name):
    return {"name": name}


def synthetic_log(match):
    home, away = match["home_team"], match["away_team"]
    creator = {"id": 1, "name": "Test Creator"}
    forward = {"id": 2, "name": "Test Forward"}
    keeper = {"id": 3, "name": "Test Keeper"}
    defender = {"id": 4, "name": "Dayotchanculle Upamecano"}
    events = []

    def record(kind, player, team=home, *, period=1, point=(103, 18), **extra):
        index = len(events) + 1
        row = dict(id=f"test-{index}", index=index, type=named(kind), player=player, team=team,
                   possession=1, possession_team=team, period=period, minute=10, second=index,
                   timestamp=f"00:10:{index:02d}.000", location=list(point), **extra)
        events.append(row)
        return row

    for index in range(3):
        record("Pass", creator, point=(30 + index * 10, 20),
               pass_=dict(recipient=forward, shot_assist=index == 0, goal_assist=index == 0,
                          cross=index == 0, technique=named("Through Ball"), height=named("Ground Pass")),
               under_pressure=index == 0)
    record("Pass", forward, point=(70, 60), pass_=dict(outcome=None, recipient=creator))
    record("Pass", creator, pass_=dict(outcome=named("Incomplete"), cross=True))
    record("Pass", creator, pass_=dict(outcome=named("Pass Offside"), type=named("Free Kick")))
    record("Offside", forward)
    record("Foul Committed", forward, foul_committed={"type": named("Offside")})

    for outcome, point, xg, shot_type in (
        ("Goal", (102, 18), .64, "Open Play"), ("Post", (90, 40), .12, "Open Play"),
        ("Saved to Post", (110, 62), .22, "Free Kick"), ("Off T", (102, 63), .04, "Open Play"),
        ("Wayward", (82, 50), .02, "Open Play"), ("Blocked", (100, 30), .10, "Open Play"),
    ):
        shot = record("Shot", forward, point=point,
                      shot=dict(outcome=named(outcome), type=named(shot_type),
                                body_part=named("Right Foot"), technique=named("Normal"), statsbomb_xg=xg))
        if outcome == "Saved to Post":
            record("Goal Keeper", keeper, away, goalkeeper={"type": named("Shot Saved to Post")},
                   related_events=[shot["id"]])
        if outcome == "Goal":
            record("Goal Keeper", keeper, away, goalkeeper={"type": named("Goal Conceded")},
                   related_events=[shot["id"]])
    record("Goal Keeper", keeper, away, goalkeeper={"type": named("Shot Saved Off Target")})
    record("Shot", defender, away, point=(115, 40),
           shot=dict(outcome=named("Goal"), type=named("Penalty"), statsbomb_xg=.78))
    record("Foul Committed", creator, foul_committed=dict(penalty=True, card=named("Yellow Card")))
    record("Pass", defender, away, point=(42, 20), pass_=dict(recipient=keeper, type=named("Corner")))
    record("Dribble", creator, dribble={"outcome": named("Complete")})
    record("Dribble", creator, dribble={"outcome": named("Incomplete")})
    record("Duel", defender, away, duel={"type": named("Tackle"), "outcome": named("Success In Play")})
    record("Duel", defender, away, duel={"type": named("Tackle"), "outcome": named("Lost In Play")})
    record("Interception", defender, away, counterpress=True)
    record("Clearance", defender, away)
    record("Block", defender, away)
    record("Ball Recovery", defender, away)
    record("Substitution", creator, substitution={"replacement": {"id": 5, "name": "Test Substitute"}})
    record("Bad Behaviour", {"id": 6, "name": "Test Unused"}, bad_behaviour={"card": named("Second Yellow")})
    record("Shot", forward, period=5, shot=dict(outcome=named("Goal"), type=named("Penalty"), statsbomb_xg=.78))
    record("Shot", defender, away, period=5, shot=dict(outcome=named("Saved"), type=named("Penalty"), statsbomb_xg=.78))
    record("Goal Keeper", creator, period=5, goalkeeper={"type": named("Penalty Saved")})

    for row in events:
        if "pass_" in row:
            row["pass"] = row.pop("pass_")
    lineups = []
    for team, members in ((home, (creator, forward, {"id": 6, "name": "Test Unused"})), (away, (keeper, defender))):
        lineup = []
        for player in members:
            pid = player["id"]
            lineup.append(dict(player_id=pid, player_name=player["name"], jersey_number=pid,
                               positions=[] if pid == 6 else [dict(position="Goalkeeper" if pid == 3 else "Center Forward",
                                                                  start_reason="Starting XI")]))
        lineups.append(dict(team_id=team["id"], lineup=lineup))
    return events, lineups


@pytest.fixture
def fixture_match():
    return dict(match_id=10, stage=dict(id=26, name="Final"),
                home_team=dict(id=7, name="Argentina"), away_team=dict(id=8, name="France"))


def test_exact_team_and_player_stats(fixture_match):
    events, lineups = synthetic_log(fixture_match)
    result = build_match_stats(fixture_match, events, lineups)
    home, away = result["teams"]
    assert [home["possession_events"], away["possession_events"]] == [19, 11]
    assert [home["possession_pct"], away["possession_pct"]] == [63.3, 36.7]
    assert [home[key] for key in ("shots", "shots_on_target", "woodwork", "off_target", "blocked_shots")] == [6, 2, 1, 2, 1]
    assert [home[key] for key in ("shot_accuracy_pct", "inside_box", "outside_box", "xg", "non_penalty_xg")] == [
        33.3, 2, 4, 1.14, 1.14]
    assert [away[key] for key in ("goals", "penalties", "penalty_goals", "xg", "non_penalty_xg")] == [1, 1, 1, .78, 0]
    assert [home[key] for key in ("passes_attempted", "passes_completed", "passes_incomplete", "offside_passes",
                                  "key_passes", "assists", "passes_under_pressure", "offsides")] == [6, 4, 1, 1, 1, 1, 1, 3]
    assert [home[key] for key in ("pass_accuracy_pct", "crosses_attempted", "crosses_completed",
                                  "through_balls", "dribbles_attempted", "dribbles_completed", "dribble_success_pct")] == [
        66.7, 2, 1, 3, 2, 1, 50.0]
    assert [home[key] for key in ("fouls_committed", "penalties_conceded", "yellow_cards", "red_cards")] == [1, 1, 2, 1]
    assert [away[key] for key in ("tackles_attempted", "tackles_won", "tackle_win_pct", "interceptions",
                                  "clearances", "blocks", "ball_recoveries", "counterpress_actions", "saves")] == [
        2, 1, 50.0, 1, 1, 1, 1, 1, 2]
    assert [away["goalkeeper"][key] for key in ("shots_faced", "on_target_faced", "saves", "save_pct")] == [6, 2, 2, 50.0]
    assert [home["shootout"], away["shootout"]] == [
        {"attempts": 1, "goals": 1, "saves": 1}, {"attempts": 1, "goals": 0, "saves": 0}]
    assert result["event_counts"] == {"Goals": 2, "Woodwork": 2, "Penalties": 1, "Yellow cards": 2,
                                      "Red cards": 1, "Saves": 2, "Substitutions": 1}
    assert home["set_piece_passes"] == {"Free Kick": 1}
    assert home["shot_map"][0] == dict(player="Test Forward", clock="10:09", period=1, x=102, y=18, xg=.64,
                                       outcome="Goal", body_part="Right Foot", is_goal=True, is_on_target=True)
    assert home["pass_network"]["nodes"][0] == dict(player_id=1, player="Test Creator", short_name="Test Creator",
                                                    jersey_number=1, completed_passes=3, avg_x=40, avg_y=20)
    assert home["pass_network"]["links"] == [dict(source=1, target=2, count=3)]
    assert result["impact_leader"]["player_id"] == 4
    assert result["impact_leader"]["impact_score"] == 7.7
    assert result["opposing_impact_leader"]["player_id"] == 2
    assert result["opposing_impact_leader"]["impact_score"] == 7.5
    assert set(player["player_id"] for player in result["players"]) == {1, 2, 3, 4, 5}
    assert len(result["category_leaders"]) == 6
    assert build_match_stats(fixture_match, list(reversed(events)), lineups) == result


def test_match_stats_http_status_and_cache(fixture_match, monkeypatch):
    events, lineups = synthetic_log(fixture_match)
    loads = []
    def pinned(path):
        loads.append(path)
        return events if path.startswith("events/") else lineups
    monkeypatch.setattr(mcp_tools, "_pinned_raw", pinned)
    app = Prototype()
    monkeypatch.setattr(app, "matches", lambda: {"matches": [fixture_match]})
    server = make_server(0, app)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()

    def get(path):
        conn = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
        try:
            conn.request("GET", path)
            response = conn.getresponse()
            return response.status, response.getheader("Content-Type"), json.loads(response.read())
        finally:
            conn.close()

    try:
        status, content_type, body = get("/api/matches/10/stats")
        assert status == 200 and content_type.startswith("application/json")
        assert body["match_id"] == 10 and body["score"] == [1, 1]
        assert get("/api/matches/10/stats")[2] == body
        assert get("/api/matches/999/stats")[::2] == (404, {"error": "UNKNOWN_MATCH"})
        assert get("/api/matches/999999999/stats")[0] == 404
        assert loads == ["events/10.json", "lineups/10.json"]
    finally:
        server.shutdown()
        server.server_close()
        app.close()
        thread.join(timeout=5)


@pytest.fixture(scope="module")
def pinned_catalogue():
    # To run offline, cache the original pinned data/{matches,events,lineups} files here.
    root = Path(__file__).resolve().parents[1] / ".pytest_cache" / "match-stats" / mcp_tools.REVISION
    paths = ["matches/43/106.json", *(f"{folder}/{mid}.json" for mid in MATCHES_WITH_COMPLETE_SEQUENCES
                                    for folder in ("events", "lineups"))]
    if not all((root / path).is_file() for path in paths):
        pytest.skip(f"Requires pinned event and lineup cache at {root}")

    def read(path):
        return json.loads((root / path).read_bytes())

    records = {row["match_id"]: row for row in read(paths[0])}
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(mcp_tools, "_pinned_raw", read)
        yield records, MatchAnalytics()


def test_pinned_world_cup_final(pinned_catalogue):
    records, analytics = pinned_catalogue
    stats = analytics.get(DemoFootballTools._match_summary(records[3869685]))
    argentina, france = stats["teams"]
    assert stats["score"] == [3, 3]
    assert stats["periods"] == [1, 2, 3, 4, 5] and stats["regulation_minutes"] == 120
    assert [argentina["shootout"]["goals"], france["shootout"]["goals"]] == [4, 2]
    assert [[team[key] for key in ("possession_pct", "shots", "shots_on_target", "xg")] for team in stats["teams"]] == [
        [55.5, 20, 10, 2.76], [44.5, 10, 5, 2.27]]
    assert stats["impact_leader"]["player"].startswith("Kylian Mbapp")
    assert stats["impact_leader"]["goals"] == 3 and stats["impact_leader"]["impact_score"] == 10.0
    assert stats["opposing_impact_leader"]["player"].startswith("Lionel")
    assert stats["opposing_impact_leader"]["goals"] == 2
    assert any(shot["period"] == 4 and shot["is_goal"] for shot in argentina["shot_map"])
    assert all(team["pass_network"]["links"] and team["shot_map"] for team in stats["teams"])


def test_pinned_analytics_schema_across_all_52_fixtures(pinned_catalogue):
    records, analytics = pinned_catalogue
    checked = set()
    for match_id in MATCHES_WITH_COMPLETE_SEQUENCES:
        record = records[match_id]
        stats = analytics.get(DemoFootballTools._match_summary(record))
        assert stats["match_id"] == match_id
        assert stats["score"] == [record["home_score"], record["away_score"]]
        assert len(stats["category_leaders"]) == 6
        assert all(5 <= player["impact_score"] <= 10 for player in stats["players"])
        assert sum(team["possession_pct"] for team in stats["teams"]) == 100.0
        for team in stats["teams"]:
            rates = [value for row in (team, team["goalkeeper"]) for key, value in row.items() if key.endswith("_pct")]
            assert all(value is None or 0 <= value <= 100 for value in rates)
            assert len(team["shot_map"]) == team["shots"] == team["inside_box"] + team["outside_box"]
            assert sum(team["pass_outcomes"].values()) == team["passes_attempted"]
            assert sum(team["shot_types"].values()) == team["shots"]
            assert len(team["pass_network"]["nodes"]) <= 11
            assert len(team["pass_network"]["links"]) <= 18
            nodes = {node["player_id"] for node in team["pass_network"]["nodes"]}
            assert all(link["count"] >= 3 and {link["source"], link["target"]} <= nodes
                       for link in team["pass_network"]["links"])
        checked.add(match_id)
    assert len(checked) == 52
