"""Deterministic local match statistics from pinned StatsBomb events and lineups."""

from collections import Counter, defaultdict
from concurrent.futures import Future
from math import isfinite
from threading import Lock

from . import data, mcp_tools
from .match_browser import source_clock
from .wc2022_clubs import player_club

ON_TARGET = {"Goal", "Saved", "Saved to Post"}
WON_TACKLES = {"Won", "Success", "Success In Play", "Success Out"}
SAVES = {"Shot Saved", "Shot Saved to Post", "Shot Saved Off Target", "Save",
         "Penalty Saved", "Penalty Saved to Post"}
PENALTY_SAVES = {"Penalty Saved", "Penalty Saved to Post"}
SET_PIECES = {"Corner": "corners", "Free Kick": "free_kicks", "Throw-in": "throw_ins"}
DEFENDING = {"Interception": "interceptions", "Clearance": "clearances", "Block": "blocks",
             "Ball Recovery": "ball_recoveries", "Dribbled Past": "dribbled_past"}
KEEPER_ACTIONS = {"Punch": "punches", "Collected": "claims", "Claim": "claims",
                  "Keeper Sweeper": "sweeper_actions", "Smother": "smothers"}
EVENT_CATEGORIES = ("Goals", "Woodwork", "Penalties", "Yellow cards", "Red cards", "Saves", "Substitutions")
COUNTS = (
    "shots", "shots_on_target", "off_target", "woodwork", "blocked_shots", "saved_off_target", "goals", "own_goals_for",
    "penalty_goals", "inside_box", "outside_box", "passes_attempted", "passes_completed",
    "passes_incomplete", "offside_passes", "key_passes", "assists", "crosses_attempted",
    "crosses_completed", "through_balls", "passes_under_pressure", "corners", "free_kicks",
    "throw_ins", "dribbles_attempted", "dribbles_completed", "tackles_attempted", "tackles_won",
    "interceptions", "saves", "clearances", "blocks", "ball_recoveries", "counterpress_actions",
    "dribbled_past", "fouls_committed", "offsides", "penalties", "penalties_conceded",
    "yellow_cards", "red_cards", "errors", "own_goals",
)
KEEPER_COUNTS = ("shots_faced", "on_target_faced", "on_target_saves", "saves", "goals_conceded",
                 "punches", "claims", "sweeper_actions", "smothers", "penalty_saves")
SCORE_NOTE = (
    "StatsBomb Event Impact Score is calculated from periods 1–4. Starting at 6.0, it adds "
    "1.0 per goal, 0.65 per assist, 0.25 per xG, 0.12 per key pass, 0.10 per shot on target, "
    "0.12 per completed dribble, 0.12 per tackle won or interception, 0.06 per clearance or "
    "block, and 0.18 per save. Passes add 0.006 per completion and subtract 0.012 per failed "
    "attempt. Yellow cards cost 0.25, red cards 0.75, errors 0.30 and own goals 0.80. "
    "Scores are limited to 5.0–10.0 and shown to one decimal. Ties use the unrounded score, "
    "then the StatsBomb player ID."
)


def _name(record, key):
    return (record.get(key) or {}).get("name")


def _pct(count, total):
    return round(100 * count / total, 1) if total else None


def _location(event):
    point = event.get("location")
    if point and len(point) >= 2 and all(
        type(value) in (float, int) and isfinite(value) and 0 <= value <= bound
        for value, bound in zip(point[:2], (120, 80))
    ):
        return point[:2]
    return None


def _group():
    return dict(counts=Counter(), keeper=Counter(), shot_types=Counter(), body_parts=Counter(),
                techniques=Counter(), pass_heights=Counter(), pass_outcomes=Counter(), set_piece_passes=Counter(),
                xg=[], non_penalty_xg=[], shot_map=[])


def _identity(team, player_id, name, *, nickname=None, jersey=None, position=None):
    return dict(player_id=player_id, player=name, short_name=nickname or name, team=team["name"],
                team_id=team["id"], jersey_number=jersey, position=position,
                club=player_club(team["name"], jersey, player_id))


def _network(team_id, starters, players, points, edges):
    ranked = sorted(
        (pid for pid, player in players.items() if player["team_id"] == team_id and points.get(pid)),
        key=lambda pid: (pid not in starters, -len(points[pid]), pid),
    )[:11]
    nodes = [
        dict(player_id=pid, player=players[pid]["player"], short_name=players[pid]["short_name"],
             jersey_number=players[pid]["jersey_number"], completed_passes=len(points[pid]),
             avg_x=sum(x for x, _ in points[pid]) / len(points[pid]),
             avg_y=sum(y for _, y in points[pid]) / len(points[pid]))
        for pid in ranked
    ]
    available = set(ranked)
    links = [
        dict(source=source, target=target, count=count)
        for (source, target), count in sorted(edges.items(), key=lambda row: (-row[1], row[0]))
        if count >= 3 and source in available and target in available
    ][:18]
    return dict(nodes=nodes, links=links)


def _impact(counts, xg):
    weights = dict(goals=1.0, assists=.65, key_passes=.12, shots_on_target=.10,
                   passes_completed=.018, passes_attempted=-.012, dribbles_completed=.12,
                   tackles_won=.12, interceptions=.12, clearances=.06, blocks=.06,
                   saves=.18, yellow_cards=-.25, red_cards=-.75, errors=-.30, own_goals=-.80)
    return round(6 + .25 * xg + sum(counts[key] * weight for key, weight in weights.items()), 12)


def _leaders(players):
    ordered = sorted(players, key=lambda p: (-p["_impact"], p["player_id"]))
    impact = []
    if ordered:
        impact.append(ordered[0])
        other = next((p for p in ordered if p["team_id"] != ordered[0]["team_id"]), None)
        if other:
            impact.append(other)
    categories = [
        ("Scoring", ("goals", "shots_on_target", "xg"), "goals", "Goals", "shots_on_target", "on target"),
        ("Chance Creation", ("key_passes", "assists"), "key_passes", "Key passes", "assists", "assists"),
        ("Passing", ("passes_completed", "pass_accuracy_pct"), "passes_completed", "Completed passes",
         "pass_accuracy_pct", "pass accuracy"),
        ("Dribbling", ("dribbles_completed", "dribble_success_pct"), "dribbles_completed",
         "Completed dribbles", "dribble_success_pct", "dribble success"),
        ("Defending", ("defensive_actions", "tackles_won", "interceptions"), "defensive_actions",
         "Defensive actions", "tackles_won", "tackles won"),
        ("Goalkeeping", ("saves", "save_pct"), "saves", "Saves", "save_pct", "save rate"),
    ]
    cards = []
    for category, keys, value, label, detail, detail_label in categories:
        pool = [p for p in players if category != "Goalkeeping" or p["goalkeeper"]]
        if not pool:
            continue
        leader = min(pool, key=lambda p: (*(-(p[key] or 0) for key in keys), p["player_id"]))
        if category == "Scoring" and not leader["goals"]:
            value, label, detail, detail_label = "shots_on_target", "Shots on target", "xg", "xG"
        stat = leader[detail]
        display = "—" if stat is None else f"{stat:.1f}%" if detail.endswith("_pct") else str(stat)
        cards.append(dict(category=category, player=leader["player"], player_id=leader["player_id"],
                          team=leader["team"], team_id=leader["team_id"], club=leader["club"],
                          value_label=f"{leader[value]} {label.lower()}",
                          detail_label=f"{display} {detail_label}"))
    return impact, cards


def build_match_stats(match, events, lineups):
    """Aggregate one event log without estimating unobserved actions or positions."""
    teams = [match["home_team"], match["away_team"]]
    groups = {team["id"]: _group() for team in teams}
    home, away = groups
    opponents = {home: away, away: home}
    players, active, starters, keeper_ids = {}, set(), set(), set()
    player_groups = defaultdict(_group)
    points, edges = defaultdict(list), defaultdict(Counter)
    possession = Counter()
    shootout = {tid: Counter() for tid in groups}
    timeline, shootout_timeline = [], []
    periods = set()
    keeper_links = defaultdict(list)
    for event in events:
        if _name(event, "type") == "Goal Keeper":
            for related in event.get("related_events", ()):
                keeper_links[related].append(event)
    for lineup in lineups:
        tid = lineup["team_id"]
        team = next((team for team in teams if team["id"] == tid), None)
        if team is None:
            continue
        for row in lineup["lineup"]:
            pid = row["player_id"]
            positions = row.get("positions") or []
            position = positions[0]["position"] if positions else None
            players[pid] = _identity(team, pid, row["player_name"], nickname=row.get("player_nickname"),
                                     jersey=row["jersey_number"], position=position)
            if positions:
                active.add(pid)
                if positions[0].get("start_reason") == "Starting XI":
                    starters.add(pid)
                if any(pos["position"] == "Goalkeeper" for pos in positions):
                    keeper_ids.add(pid)

    def register(actor, team, position=None):
        pid = actor["id"]
        active.add(pid)
        if pid not in players:
            players[pid] = _identity(team, pid, actor["name"], position=position)
        elif not players[pid]["position"] and position:
            players[pid]["position"] = position
        return pid

    for event in sorted(events, key=lambda row: row["index"]):
        period = event["period"]
        if period not in (1, 2, 3, 4, 5):
            continue
        tid = (event.get("team") or {}).get("id")
        if tid not in groups:
            continue
        team, group = event["team"], groups[tid]
        actor, kind = event.get("player"), _name(event, "type")
        clock = source_clock(event)["label"] or event["timestamp"]
        shot = event.get("shot") or {}
        outcome, shot_type = _name(shot, "outcome"), _name(shot, "type")
        keeper_type = _name(event.get("goalkeeper") or {}, "type")
        periods.add(period)
        if period == 5:
            if kind == "Shot" and shot_type == "Penalty":
                shootout[tid]["attempts"] += 1
                shootout[tid]["goals"] += outcome == "Goal"
                shootout_timeline.append(dict(team_id=tid, team=team["name"], clock=clock,
                    player=actor["name"] if actor else None, outcome=outcome))
            if kind == "Goal Keeper" and keeper_type in SAVES:
                shootout[tid]["saves"] += 1
            continue
        if kind == "Starting XI":
            for member in event.get("tactics", {}).get("lineup", ()):
                pid = register(member["player"], team, _name(member, "position"))
                starters.add(pid)
                if players[pid]["jersey_number"] is None:
                    players[pid]["jersey_number"] = member.get("jersey_number")
        # A bench card is a team event, and the lineup determines whether its recipient played.
        pid = None
        if actor and (kind != "Bad Behaviour" or actor["id"] not in players or actor["id"] in active):
            pid = register(actor, team, _name(event, "position"))
        player_group = player_groups[pid] if pid is not None else None
        recorded_possession = (event.get("possession_team") or {}).get("id")
        if event.get("possession", 0) > 0 and recorded_possession in groups:
            possession[recorded_possession] += 1
        delta, keeping, chips = Counter(), Counter(), []
        location = _location(event)
        if event.get("counterpress") is True:
            delta["counterpress_actions"] += 1

        if kind == "Shot":
            xg = shot.get("statsbomb_xg")
            delta["shots"] += 1
            delta["shots_on_target"] += outcome in ON_TARGET
            delta["off_target"] += outcome in {"Off T", "Wayward"}
            delta["woodwork"] += outcome == "Post"
            delta["blocked_shots"] += outcome == "Blocked"
            delta["saved_off_target"] += outcome == "Saved Off Target"
            delta["goals"] += outcome == "Goal"
            delta["penalties"] += shot_type == "Penalty"
            delta["penalty_goals"] += shot_type == "Penalty" and outcome == "Goal"
            if outcome == "Goal":
                chips.append("Goals")
            if outcome in {"Post", "Saved to Post"}:
                chips.append("Woodwork")
            if shot_type == "Penalty":
                chips.append("Penalties")
            elif shot_type in SET_PIECES:
                delta[SET_PIECES[shot_type]] += 1
            body = _name(shot, "body_part")
            group["shot_types"][shot_type or "Unspecified"] += 1
            group["body_parts"][body if body in {"Right Foot", "Left Foot", "Head"} else "Other"] += 1
            group["techniques"][_name(shot, "technique") or "Unspecified"] += 1
            if xg is not None:
                for target in (group, player_group):
                    if target is not None:
                        target["xg"].append(xg)
                        if shot_type != "Penalty":
                            target["non_penalty_xg"].append(xg)
            if location:
                x, y = location
                delta["inside_box" if x >= 102 and 18 <= y <= 62 else "outside_box"] += 1
                group["shot_map"].append(dict(player=actor["name"] if actor else None, clock=clock,
                    period=period, x=x, y=y, xg=xg, outcome=outcome, body_part=body,
                    is_goal=outcome == "Goal", is_on_target=outcome in ON_TARGET))
            keeper = next((row for row in keeper_links[event["id"]]
                           if row["team"]["id"] == opponents[tid]), None)
            shot_faced = Counter(shots_faced=1, on_target_faced=int(outcome in ON_TARGET),
                                 on_target_saves=int(outcome in {"Saved", "Saved to Post"}),
                                 goals_conceded=int(outcome == "Goal"))
            groups[opponents[tid]]["keeper"].update(shot_faced)
            if keeper and keeper.get("player"):
                keeper_id = keeper["player"]["id"]
                player_groups[keeper_id]["keeper"].update(shot_faced)
        elif kind == "Own Goal Against":
            delta["own_goals"] += 1
            other = groups[opponents[tid]]
            other["counts"].update(["goals", "own_goals_for"])
            group["keeper"]["goals_conceded"] += 1
            chips.append("Goals")
        elif kind == "Pass":
            passing = event.get("pass") or {}
            pass_outcome, play = _name(passing, "outcome"), _name(passing, "type")
            completed = passing.get("outcome") is None
            delta["passes_attempted"] += 1
            delta["passes_completed"] += completed
            delta["passes_incomplete"] += pass_outcome in {"Incomplete", "Intercepted"}
            delta["offside_passes"] += pass_outcome == "Pass Offside"
            delta["offsides"] += pass_outcome == "Pass Offside"
            delta["key_passes"] += passing.get("shot_assist") is True
            delta["assists"] += passing.get("goal_assist") is True
            delta["crosses_attempted"] += passing.get("cross") is True
            delta["crosses_completed"] += completed and passing.get("cross") is True
            delta["through_balls"] += (_name(passing, "technique") == "Through Ball"
                                       or passing.get("through_ball") is True)
            delta["passes_under_pressure"] += event.get("under_pressure") is True
            group["pass_heights"][_name(passing, "height") or "Unspecified"] += 1
            group["pass_outcomes"]["Complete" if completed else pass_outcome or "Unspecified"] += 1
            if play in SET_PIECES:
                delta[SET_PIECES[play]] += 1
                group["set_piece_passes"][play] += 1
            if completed and pid is not None:
                if location:
                    points[pid].append(location)
                receiver = (passing.get("recipient") or {}).get("id")
                if receiver is not None and receiver != pid:
                    edges[tid][pid, receiver] += 1
        elif kind == "Dribble":
            delta["dribbles_attempted"] += 1
            delta["dribbles_completed"] += _name(event.get("dribble") or {}, "outcome") == "Complete"
        elif kind == "Duel" and _name(event.get("duel") or {}, "type") == "Tackle":
            delta["tackles_attempted"] += 1
            delta["tackles_won"] += _name(event["duel"], "outcome") in WON_TACKLES
        elif kind in DEFENDING:
            delta[DEFENDING[kind]] += 1
        elif kind == "Goal Keeper":
            if pid is not None:
                keeper_ids.add(pid)
            if keeper_type in SAVES:
                delta["saves"] += 1
                keeping["saves"] += 1
                keeping["penalty_saves"] += keeper_type in PENALTY_SAVES
                chips.append("Saves")
            if keeper_type in KEEPER_ACTIONS:
                keeping[KEEPER_ACTIONS[keeper_type]] += 1
        elif kind in {"Foul Committed", "Bad Behaviour"}:
            discipline = event.get("foul_committed" if kind == "Foul Committed" else "bad_behaviour") or {}
            if kind == "Foul Committed":
                offside = _name(discipline, "type") == "Offside"
                delta["offsides"] += offside
                delta["fouls_committed"] += not offside
                delta["penalties_conceded"] += discipline.get("penalty") is True
            card = _name(discipline, "card")
            if card in {"Yellow Card", "Second Yellow"}:
                delta["yellow_cards"] += 1
                chips.append("Yellow cards")
            if card in {"Red Card", "Second Yellow"}:
                delta["red_cards"] += 1
                chips.append("Red cards")
        elif kind == "Offside":
            delta["offsides"] += 1
        elif kind == "Error":
            delta["errors"] += 1
        elif kind == "Substitution":
            replacement = (event.get("substitution") or {}).get("replacement")
            if replacement:
                register(replacement, team, _name(event, "position"))
            chips.append("Substitutions")

        group["counts"].update(delta)
        group["keeper"].update(keeping)
        if player_group is not None:
            player_group["counts"].update(delta)
            player_group["keeper"].update(keeping)
        if chips:
            timeline.append(dict(event_id=event["id"], team_id=tid, team=team["name"],
                                 player=actor["name"] if actor else None, period=period, clock=clock,
                                 categories=chips, detail="Own goal" if kind == "Own Goal Against" else
                                 "Saved to post" if outcome == "Saved to Post" else None))

    def totals(group):
        c = group["counts"]
        return dict(**{key: c[key] for key in COUNTS},
            xg=round(sum(group["xg"]), 2), non_penalty_xg=round(sum(group["non_penalty_xg"]), 2),
            shot_accuracy_pct=_pct(c["shots_on_target"], c["shots"]),
            pass_accuracy_pct=_pct(c["passes_completed"], c["passes_attempted"]),
            dribble_success_pct=_pct(c["dribbles_completed"], c["dribbles_attempted"]),
            tackle_win_pct=_pct(c["tackles_won"], c["tackles_attempted"]))

    total_possession = sum(possession.values())
    home_share = _pct(possession[home], total_possession)
    shares = {home: home_share, away: round(100 - home_share, 1) if home_share is not None else None}
    team_stats = []
    for team in teams:
        tid = team["id"]
        group, keeper = groups[tid], groups[tid]["keeper"]
        team_stats.append(dict(**team, **totals(group), possession_pct=shares[tid],
            possession_events=possession[tid], shot_map=group["shot_map"],
            shot_types=dict(group["shot_types"]), body_parts=dict(group["body_parts"]),
            shot_techniques=dict(group["techniques"]), pass_heights=dict(group["pass_heights"]),
            pass_outcomes=dict(group["pass_outcomes"]), set_piece_passes=dict(group["set_piece_passes"]),
            pass_network=_network(tid, starters, players, points, edges[tid]),
            goalkeeper=dict(**{key: keeper[key] for key in KEEPER_COUNTS},
                            save_pct=_pct(keeper["on_target_saves"], keeper["on_target_faced"])),
            shootout=dict(**{key: shootout[tid][key] for key in ("attempts", "goals", "saves")})
                     if 5 in periods else None))

    all_players = []
    for pid in sorted(active):
        group = player_groups[pid]
        stats, keeper = totals(group), group["keeper"]
        raw_score = _impact(group["counts"], sum(group["xg"]))
        all_players.append(dict(**players[pid], **stats, _impact=raw_score,
            impact_score=round(max(5.0, min(10.0, raw_score)), 1),
            defensive_actions=stats["tackles_won"] + stats["interceptions"] + stats["clearances"],
            goalkeeper=pid in keeper_ids, save_pct=_pct(keeper["on_target_saves"], keeper["on_target_faced"])))
    impact, categories = _leaders(all_players)
    for player in all_players:
        del player["_impact"]
    spotlights = []
    for player in impact:
        highlights = [(player[key], label) for key, label in (
            ("goals", "Goals"), ("assists", "Assists"), ("saves", "Saves"), ("shots", "Shots"),
            ("xg", "xG"), ("key_passes", "Key passes"), ("defensive_actions", "Defensive actions"),
            ("passes_completed", "Completed passes"))]
        ranked = [item for item in highlights if item[0]] + [item for item in highlights if not item[0]]
        spotlights.append(dict(**player, highlights=[
            f"{value:.2f} {label}" if label == "xG" else f"{value} {label}"
            for value, label in ranked[:4]]))

    counts = Counter(category for chip in timeline for category in chip["categories"])
    return dict(match_id=match["match_id"], stage=match["stage"], teams=team_stats,
        score=[team["goals"] for team in team_stats], periods=sorted(periods),
        regulation_minutes=120 if periods.intersection({3, 4}) else 90,
        source=dict(name="StatsBomb Open Data", revision=mcp_tools.REVISION,
                    possession_basis="Share of period 1–4 event records with a StatsBomb possession ID and team.",
                    save_pct_basis="Share of opposing shots on target that were saved. Save counts also include off-target saves.",
                    network_basis="Average start locations of completed passes. Starting players with recorded locations "
                                  "are prioritized. Directed links require at least three completed passes."),
        timeline=timeline, event_counts={key: counts[key] for key in EVENT_CATEGORIES},
        shootout_timeline=shootout_timeline,
        impact_leader=spotlights[0] if spotlights else None,
        opposing_impact_leader=spotlights[1] if len(spotlights) > 1 else None,
        category_leaders=categories, players=all_players, score_note=SCORE_NOTE)


class _PinnedMatchCache:
    """One in-flight calculation per fixture. Failed loads can be retried."""

    def __init__(self):
        self._cache = {}
        self._lock = Lock()

    def get(self, match):
        match_id = match["match_id"]
        with self._lock:
            future = self._cache.get(match_id)
            if future is None:
                future = self._cache[match_id] = Future()
                load = True
            else:
                load = False
        if load:
            try:
                events = mcp_tools._pinned_raw(f"events/{match_id}.json")
                lineups = mcp_tools._pinned_raw(f"lineups/{match_id}.json")
                data._events([dict(event, match_id=match_id) for event in events], match_id)
                data._records(lineups, "lineups")
                future.set_result(self._build(match, events, lineups))
            except Exception as exc:
                future.set_exception(exc)
                with self._lock:
                    del self._cache[match_id]
        return future.result()


class MatchAnalytics(_PinnedMatchCache):
    _build = staticmethod(build_match_stats)
