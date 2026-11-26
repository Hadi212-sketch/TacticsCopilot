"""Build starting formations and player performance from pinned StatsBomb records."""

from collections import Counter, defaultdict
from threading import Lock

from requests import HTTPError

from . import mcp_tools
from .match_analytics import (
    KEEPER_ACTIONS, ON_TARGET, PENALTY_SAVES, SAVES, WON_TACKLES, _PinnedMatchCache, _location,
    _name, _pct, build_match_stats,
)
from .match_browser import source_clock
from .wc2022_clubs import player_club

# Tactical display slots in attacking orientation. These are role locations,
# while the inspector map preserves the original StatsBomb event coordinates.
ROWS = (
    (.89, "GK", {1: .50}),
    (.76, "DEF", {2: .90, 3: .70, 4: .50, 5: .30, 6: .10}),
    (.63, "DEF", {7: .90, 8: .10}),
    (.54, "MID", {9: .70, 10: .50, 11: .30}),
    (.41, "MID", {12: .90, 13: .70, 14: .50, 15: .30, 16: .10}),
    (.28, "MID", {18: .70, 19: .50, 20: .30}),
    (.14, "FWD", {17: .90, 21: .10, 22: .70, 23: .50, 24: .30}),
    (.21, "FWD", {25: .50}),
)
SLOTS = {pid: (x, y, role) for y, role, row in ROWS for pid, x in row.items()}
PERIOD_MINUTES = {1: (0, 45), 2: (45, 45), 3: (90, 15), 4: (105, 15)}
DEFENSIVE_POINTS = {
    "Interception": "Interception", "Clearance": "Clearance",
    "Block": "Block", "Ball Recovery": "Recovery",
}
ON_BALL = {
    "Ball Receipt*", "Ball Recovery", "Carry", "Clearance", "Dribble",
    "Miscontrol", "Pass", "Shot",
}
SUMMARY = (
    "impact_score", "goals", "assists", "shots", "shots_on_target", "shot_accuracy_pct",
    "passes_attempted", "passes_completed", "pass_accuracy_pct", "dribbles_attempted",
    "dribbles_completed", "dribble_success_pct", "tackles_attempted", "tackles_won",
    "interceptions", "clearances", "blocks", "ball_recoveries", "fouls_committed",
    "offsides", "yellow_cards", "red_cards",
)
SHOOTING = ("penalty_goals", "xg", "non_penalty_xg", "shots", "shots_on_target", "off_target",
            "woodwork", "blocked_shots", "saved_off_target", "shot_accuracy_pct")
PASSING = ("assists", "key_passes", "passes_attempted", "passes_completed", "passes_incomplete",
           "offside_passes", "pass_accuracy_pct", "crosses_attempted", "crosses_completed",
           "through_balls", "passes_under_pressure")
DEFENDING = (
    "tackles_attempted", "tackles_won", "interceptions", "clearances", "blocks", "ball_recoveries",
    "counterpress_actions", "dribbled_past", "fouls_committed", "penalties_conceded",
    "yellow_cards", "red_cards",
)
HIGHLIGHTS = {
    "GK": (
        ("Saves", "saves"), ("Save rate", "save_pct"), ("Shots faced", "shots_faced"),
        ("Goals conceded", "goals_conceded"), ("Completed passes · accuracy", "passes_completed", "pass_accuracy_pct"),
        ("Sweeper actions · claims", "sweeper_actions", "claims"),
    ),
    "DEF": (
        ("Tackles won · success", "tackles_won", "tackle_success_pct"), ("Interceptions", "interceptions"),
        ("Clearances", "clearances"), ("Blocks", "blocks"), ("Pass accuracy", "pass_accuracy_pct"),
        ("Fouls committed · yellow · red", "fouls_committed", "yellow_cards", "red_cards"),
    ),
    "MID": (
        ("Completed passes · accuracy", "passes_completed", "pass_accuracy_pct"),
        ("Key passes · assists", "key_passes", "assists"),
        ("Pressure passes completed · attempted", "passes_under_pressure_completed", "passes_under_pressure"),
        ("Completed dribbles", "dribbles_completed"),
        ("Tackles won · interceptions", "tackles_won", "interceptions"), ("Shots · xG", "shots", "xg"),
    ),
    "FWD": (
        ("Goals · xG", "goals", "xg"), ("Shots · on target · accuracy", "shots", "shots_on_target", "shot_accuracy_pct"),
        ("Assists · key passes", "assists", "key_passes"),
        ("Completed dribbles · success", "dribbles_completed", "dribble_success_pct"),
        ("Pass accuracy", "pass_accuracy_pct"), ("Offsides · fouls won", "offsides", "fouls_won"),
    ),
}


def _select(record, keys):
    return {key: record[key] for key in keys}


def _period_ms(event):
    clock, milliseconds = event["timestamp"].split(".")
    hours, minutes, seconds = map(int, clock.split(":"))
    return (hours * 3600 + minutes * 60 + seconds) * 1000 + int(milliseconds)


def _regulation_ms(event):
    period = event["period"]
    start, duration = PERIOD_MINUTES[period]
    return start * 60_000 + min(duration * 60_000, _period_ms(event))


def _dismissal(event):
    payload = event.get("bad_behaviour") or event.get("foul_committed") or {}
    return _name(payload, "card") in {"Red Card", "Second Yellow"}


def _broadcast_highlight(event, shots):
    kind = _name(event, "type")
    if kind == "Shot":
        shot = event["shot"]
        outcome, play = _name(shot, "outcome"), _name(shot, "type")
        xg = shot.get("statsbomb_xg") or 0
        if event["period"] == 5 and play == "Penalty":
            return 90, "shootout", "Shootout penalty · " + outcome
        if outcome == "Goal":
            return 100, "goal", f"Goal ({play})"
        if play == "Penalty":
            return 95, "penalty", "Penalty · " + outcome
        if outcome in ON_TARGET:
            return 70 + xg, "shot_on_target", "Shot on target · " + outcome
        return 30 + xg, "shot", "Shot"
    if kind == "Goal Keeper":
        save = _name(event["goalkeeper"], "type")
        if save in PENALTY_SAVES:
            return 95, "save", "Shootout save" if event["period"] == 5 else "Penalty save"
        if save in SAVES:
            xg = max((shots.get(uid, 0) for uid in event.get("related_events", ())), default=0)
            return 82 + xg, "save", "Save"
    if kind == "Pass":
        if event["pass"].get("goal_assist"):
            return 88, "assist", "Assist"
        if event["pass"].get("shot_assist"):
            return 62 + shots.get(event["pass"].get("assisted_shot_id"), 0), "key_pass", "Key pass"
    card = _name(event.get("bad_behaviour") or event.get("foul_committed") or {}, "card")
    if card:
        return (86 if _dismissal(event) else 55), "card", card
    if kind == "Duel" and _name(event["duel"], "type") == "Tackle":
        if _name(event["duel"], "outcome") in WON_TACKLES:
            return 40 + bool(event.get("under_pressure")), "tackle", "Tackle won"
    if kind == "Interception" and _name(event.get("interception") or {}, "outcome") in WON_TACKLES:
        return 40 + bool(event.get("under_pressure")), "interception", "Interception"
    return None


def _broadcast_reels(events, frame_ids):
    shots = {event["id"]: event["shot"].get("statsbomb_xg") or 0 for event in events if "shot" in event}
    candidates = defaultdict(list)
    for event in events:
        player = event.get("player")
        if not player or event["period"] not in (1, 2, 3, 4, 5):
            continue
        highlight = _broadcast_highlight(event, shots)
        if highlight is not None:
            priority, category, label = highlight
            candidates[player["id"]].append((priority, event, category, label))
    reels = {}
    for pid, moments in candidates.items():
        selected = sorted(moments, key=lambda row: (-row[0], row[1]["index"]))[:6]
        reels[pid] = [dict(event_id=event["id"], label=label, clock=source_clock(event),
                           period=event["period"], timestamp=event["timestamp"], category=category,
                           has_360=event["period"] != 5 and event["id"] in frame_ids)
                      for _, event, category, label in sorted(selected, key=lambda row: row[1]["index"])]
    return reels


def _squads(match, metadata, events, lineups, end_minute, period_lengths):
    rosters = {row["team_id"]: row["lineup"] for row in lineups}
    entries, exits, tactics, actor_positions, changes = {}, {}, {}, {}, set()
    for event in events:
        team_id = (event.get("team") or {}).get("id")
        actor = event.get("player") or {}
        if actor and event.get("position"):
            actor_positions.setdefault(actor["id"], event["position"])
        if event["period"] not in PERIOD_MINUTES:
            continue
        kind = _name(event, "type")
        if kind == "Starting XI":
            tactics[team_id] = event["tactics"]
            for member in event["tactics"]["lineup"]:
                entries[member["player"]["id"]] = event
            changes.add(event["id"])
        elif kind == "Tactical Shift":
            changes.add(event["id"])
        elif kind == "Substitution":
            replacement = event["substitution"]["replacement"]
            exits[actor["id"]] = event
            entries[replacement["id"]] = event
            changes.add(event["id"])
        elif actor.get("id") in entries and _dismissal(event):
            exits.setdefault(actor["id"], event)
            changes.add(event["id"])

    def observed_ms(event):
        period = event["period"]
        return sum(length for p, length in period_lengths.items() if p < period) + _period_ms(event)

    teams, players = [], {}
    for side in ("home_team", "away_team"):
        team = match[side]
        tid = team["id"]
        tactic = tactics.get(tid, {})
        starters = {member["player"]["id"]: member for member in tactic.get("lineup", ())}
        rows = {row["player_id"]: row for row in rosters.get(tid, ())}
        roster_ids = dict.fromkeys((*starters, *rows, *(pid for pid, event in entries.items()
                                                       if event["team"]["id"] == tid)))
        starting, bench = [], []
        for pid in roster_ids:
            row, starter = rows.get(pid, {}), starters.get(pid)
            entry, exit_ = entries.get(pid), exits.get(pid)
            source_position = next(iter(row.get("positions") or ()), {})
            position = (starter or {}).get("position") or (
                {"id": source_position.get("position_id"), "name": source_position["position"]}
                if source_position else actor_positions.get(pid, {}))
            pitch_x, pitch_y, role = SLOTS.get(position.get("id"), (None, None, None))
            replaced = entry and entry.get("substitution")
            actor = starter["player"] if starter else (replaced or {}).get("replacement", {})
            full_name = row.get("player_name") or actor["name"]
            number = row.get("jersey_number", (starter or {}).get("jersey_number"))
            cards = Counter(card["card_type"] for card in row.get("cards", ()))
            player = dict(
                player_id=pid, full_name=full_name, short_name=row.get("player_nickname") or full_name,
                jersey_number=number, team_id=tid, position_name=position.get("name"), role_group=role,
                club=player_club(team["name"], number, pid),
                starter=starter is not None, used=entry is not None,
                minutes_played=None, observed_seconds_played=None, impact_score=None,
                goals=0, shootout_goals=0, assists=0, yellow_cards=cards["Yellow Card"] + cards["Second Yellow"],
                red_cards=cards["Red Card"] + cards["Second Yellow"],
            )
            if starter:
                player.update(pitch_x=pitch_x, pitch_y=pitch_y)
            if entry:
                end = _regulation_ms(exit_) if exit_ else end_minute * 60_000
                player["minutes_played"] = max(0, end - _regulation_ms(entry)) // 60_000
                actual_end = observed_ms(exit_) if exit_ else sum(period_lengths.values())
                player["observed_seconds_played"] = max(0, actual_end - observed_ms(entry)) / 1000
            if replaced:
                player.update(subbed_in_minute=entry["minute"], replaced_player=entry["player"])
            if exit_ and exit_.get("substitution"):
                player.update(subbed_out_minute=exit_["minute"], replaced_by=exit_["substitution"]["replacement"])
            players[pid] = player
            (starting if starter else bench).append(player)
        bench.sort(key=lambda p: (not p["used"], p.get("subbed_in_minute", 0), p["jersey_number"] or 0))
        manager_names = [manager["name"] for manager in (metadata.get(side, {}).get("managers") or ())
                         if manager.get("name")]
        teams.append(dict(**team, formation="-".join(str(tactic["formation"])) if tactic else None,
                          managers=manager_names, starters=starting, substitutes=bench))
    return teams, players, changes


def _event_details(events, teams, players, changes):
    counts = defaultdict(Counter)
    maps = defaultdict(lambda: dict(touches=[], shots=[], key_passes=[], defensive_actions=[]))
    techniques, body_parts = defaultdict(Counter), defaultdict(Counter)
    keeper_links = {}
    keeper_events = SAVES | {"Shot Faced", "Goal Conceded", "Penalty Conceded"}
    for event in events:
        if (_name(event, "type") == "Goal Keeper" and event.get("player")
                and _name(event["goalkeeper"], "type") in keeper_events):
            for related in event.get("related_events", ()):
                keeper_links[event["team"]["id"], related] = event["player"]["id"]
    home, away = (team["id"] for team in teams)
    opponent = {home: away, away: home}
    keeper = {}
    for event in events:
        period = event["period"]
        if period not in {1, 2, 3, 4, 5}:
            continue
        kind = _name(event, "type")
        tid = (event.get("team") or {}).get("id")
        pid = (event.get("player") or {}).get("id")
        if tid not in opponent:
            continue
        if event["id"] in changes:
            if kind in {"Starting XI", "Tactical Shift"}:
                starting_keeper = next((row["player"]["id"] for row in event["tactics"]["lineup"]
                                        if row["position"]["id"] == 1), None)
                if starting_keeper is not None:
                    keeper[tid] = starting_keeper
            elif pid == keeper.get(tid):
                keeper[tid] = (event.get("substitution") or {}).get("replacement", {}).get("id")
        if pid not in players or not players[pid]["used"]:
            continue

        c = counts[pid]
        shot = event.get("shot") or {}
        outcome = _name(shot, "outcome")
        shot_type = _name(shot, "type")
        keeper_type = _name(event.get("goalkeeper") or {}, "type")
        if period == 5:
            if kind == "Shot" and shot_type == "Penalty":
                c["shootout_goals"] += outcome == "Goal"
                if outcome == "Goal":
                    kid = keeper_links.get((opponent[tid], event["id"]), keeper.get(opponent[tid]))
                    counts[kid]["shootout_conceded"] += 1
            elif kind == "Goal Keeper" and keeper_type in PENALTY_SAVES:
                c["shootout_saves"] += 1
            continue

        point = _location(event)
        pitch = maps[pid]
        clock = source_clock(event)["label"] or event["timestamp"]
        if point and (kind in ON_BALL or keeper_type in KEEPER_ACTIONS or keeper_type in SAVES):
            receipt = kind == "Ball Receipt*" and event.get("ball_receipt", {}).get("outcome")
            if not receipt:
                pitch["touches"].append(point)
        action = DEFENSIVE_POINTS.get(kind)
        if kind == "Shot":
            techniques[pid][_name(shot, "technique") or "Unspecified"] += 1
            body_parts[pid][_name(shot, "body_part") or "Unspecified"] += 1
            c["free_kick_shots"] += shot_type == "Free Kick"
            c["free_kick_goals"] += shot_type == "Free Kick" and outcome == "Goal"
            if point:
                pitch["shots"].append(dict(x=point[0], y=point[1], clock=clock, xg=shot.get("statsbomb_xg"),
                                           outcome=outcome, is_goal=outcome == "Goal"))
            kid = keeper_links.get((opponent[tid], event["id"]), keeper.get(opponent[tid]))
            faced = counts[kid]
            faced["shots_faced"] += 1
            faced["on_target_faced"] += outcome in ON_TARGET
            faced["on_target_saves"] += outcome in {"Saved", "Saved to Post"}
            faced["goals_conceded"] += outcome == "Goal"
        elif kind == "Own Goal Against":
            counts[keeper.get(tid)]["goals_conceded"] += 1
        elif kind == "Pass":
            passing = event["pass"]
            play = _name(passing, "type")
            c["passes_under_pressure_completed"] += event.get("under_pressure") is True and passing.get("outcome") is None
            c["corners_taken"] += play == "Corner"
            c["free_kicks_taken"] += play == "Free Kick"
            end = _location({"location": passing.get("end_location")})
            if point and end and (passing.get("shot_assist") or passing.get("goal_assist")):
                pitch["key_passes"].append(dict(x=point[0], y=point[1], end_x=end[0], end_y=end[1],
                    clock=clock, recipient=_name(passing, "recipient"), is_assist=passing.get("goal_assist") is True))
        elif kind == "Duel":
            duel_type = _name(event["duel"], "type")
            if duel_type == "Tackle":
                action = "Tackle"
                c["defensive_duels"] += 1
            elif duel_type == "Aerial Lost":
                c["aerial_duels"] += 1
        elif kind == "Foul Won":
            c["fouls_won"] += 1
        elif kind == "Goal Keeper":
            if keeper_type in KEEPER_ACTIONS:
                c[KEEPER_ACTIONS[keeper_type]] += 1
            c["penalty_saves"] += keeper_type in PENALTY_SAVES
        for payload in ("pass", "shot", "clearance", "miscontrol"):
            if (event.get(payload) or {}).get("aerial_won") is True:
                c["aerial_duels"] += 1
                c["aerial_duels_won"] += 1
        if point and action:
            pitch["defensive_actions"].append(dict(x=point[0], y=point[1], clock=clock, action_type=action))
    return counts, maps, techniques, body_parts


def build_match_lineups(match, events, lineups, metadata=None, *, frame_ids=()):
    """Return two source-backed squads and inspector detail for every participant."""
    events = sorted(events, key=lambda row: row["index"])
    stats = build_match_stats(match, events, lineups)
    shared = {row["player_id"]: row for row in stats["players"]}
    period_lengths = {}
    for event in events:
        if event["period"] in PERIOD_MINUTES:
            period = event["period"]
            period_lengths[period] = max(period_lengths.get(period, 0), _period_ms(event))
    teams, players, changes = _squads(match, metadata or match, events, lineups,
                                     stats["regulation_minutes"], period_lengths)
    counts, maps, techniques, body_parts = _event_details(events, teams, players, changes)
    reels = _broadcast_reels(events, set(frame_ids))
    for pid, player in players.items():
        if not player["used"]:
            continue
        base, c = shared[pid], counts[pid]
        player.update(_select(base, ("impact_score", "goals", "assists", "yellow_cards", "red_cards")))
        player["shootout_goals"] = c["shootout_goals"]
        summary = dict(**_select(base, SUMMARY), minutes_played=player["minutes_played"],
                       tackle_success_pct=base["tackle_win_pct"], fouls_won=c["fouls_won"])
        shooting = dict(**_select(base, SHOOTING), non_penalty_goals=base["goals"] - base["penalty_goals"],
                        **_select(c, ("shootout_goals", "free_kick_shots", "free_kick_goals")),
                        techniques=dict(techniques[pid]), body_parts=dict(body_parts[pid]))
        other_passes = base["passes_attempted"] - sum(
            base[key] for key in ("passes_completed", "passes_incomplete", "offside_passes"))
        passing = dict(**_select(base, PASSING), passes_other_unsuccessful=other_passes,
                       **_select(c, ("passes_under_pressure_completed", "corners_taken", "free_kicks_taken")))
        defending = dict(**_select(base, DEFENDING), tackle_success_pct=base["tackle_win_pct"],
                         **_select(c, ("aerial_duels", "aerial_duels_won", "defensive_duels")))
        goalkeeping = dict(**_select(c, ("shots_faced", "on_target_faced", "goals_conceded", "punches",
                                        "claims", "sweeper_actions", "smothers", "penalty_saves",
                                        "shootout_saves", "shootout_conceded")),
                           saves=base["saves"], save_pct=_pct(c["on_target_saves"], c["on_target_faced"]))
        values = {**summary, **shooting, **passing, **defending, **goalkeeping}
        highlights = [dict(label=label, stats=_select(values, keys))
                      for label, *keys in HIGHLIGHTS.get(player["role_group"], ())]
        player.update(summary=summary, shooting=shooting, passing=passing, defending=defending,
                      goalkeeping=goalkeeping, role_highlights=highlights, pitch_map=maps[pid],
                      broadcast_moments=reels.get(pid, []))
    leader = stats["impact_leader"]
    return dict(match_id=match["match_id"], teams=teams,
                impact_leader_id=leader["player_id"] if leader else None,
                source=stats["source"], score_note=stats["score_note"],
                minutes_note="Whole playing minutes on the regulation clock, capped per period. Recorded elapsed time includes added time.",
                pitch_note="Starting slots follow StatsBomb position IDs. Action maps show recorded event locations.")


class MatchLineups(_PinnedMatchCache):
    def __init__(self):
        super().__init__()
        self._metadata_lock = Lock()
        self._matches = None

    def _build(self, match, events, lineups):
        with self._metadata_lock:
            if self._matches is None:
                self._matches = {row["match_id"]: row for row in mcp_tools._pinned_raw("matches/43/106.json")}
            metadata = self._matches.get(match["match_id"])
        try:
            frames = mcp_tools._pinned_raw(f'three-sixty/{match["match_id"]}.json')
        except HTTPError as exc:
            if exc.response is None or exc.response.status_code != 404:
                raise
            frames = []
        return build_match_lineups(match, events, lineups, metadata,
                                   frame_ids={frame["event_uuid"] for frame in frames})
