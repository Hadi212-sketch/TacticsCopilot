"""Provisional v0.1 semantic discovery; no 360 screening or benchmark acceptance.

Consumes nested records from tacticscopilot.data. Inputs are never changed.
The returned ledger retains failed triggers, source evidence and gate results.
Source: StatsBomb Open Data; see docs/semantic_discovery.md for the contract.
"""

from collections import Counter, defaultdict
from copy import deepcopy
import math
import re

VERSION = "0.1-semantic.1"
PARAMETERS = {"previous_control_ms": 5000, "confirmation_ms": 3000,
              "label_lag_ms": 5000, "fallback_ms": 3000, "horizon_ms": 15000,
              "net_progress": 10, "panel_min_ms": 1000, "panel_max_ms": 8000,
              "danger_zone": [102, 120, 18, 62]}
TYPES = {2: "Ball Recovery", 3: "Dispossessed", 4: "Duel", 8: "Offside",
         10: "Interception", 14: "Dribble", 16: "Shot", 17: "Pressure",
         18: "Half Start", 21: "Foul Won", 22: "Foul Committed",
         23: "Goal Keeper", 30: "Pass", 33: "50/50", 34: "Half End",
         38: "Miscontrol", 40: "Injury Stoppage", 41: "Referee Ball-Drop",
         42: "Ball Receipt*", 43: "Carry"}
OUTCOMES = {4: "Won", 13: "Lost In Play", 14: "Lost Out", 15: "Success",
            16: "Success In Play", 17: "Success Out"}
FIFTY = {1: "Lost", 2: "Success To Opposition", 3: "Success To Team", 4: "Won"}
PASS_TYPES = {61: "Corner", 62: "Free Kick", 63: "Goal Kick", 64: "Interception",
              65: "Kick Off", 66: "Recovery", 67: "Throw-in"}
PASS_OUTCOMES = {9: "Incomplete", 74: "Injury Clearance", 75: "Out",
                 76: "Pass Offside", 77: "Unknown"}
SHOT_TYPES = {61: "Corner", 62: "Free Kick", 65: "Kick Off",
              87: "Open Play", 88: "Penalty"}
STAGES = {11: "Quarter-finals", 15: "Semi-finals", 26: "Final", 33: "Round of 16"}
PATTERNS = {1: "Regular Play", 2: "From Corner", 3: "From Free Kick",
            4: "From Throw In", 5: "Other", 6: "From Counter",
            7: "From Goal Kick", 8: "From Keeper", 9: "From Kick Off"}
RESTARTS = {61, 62, 63, 65, 67}
ABSENT = object()


def _id(value):
    code = value.get("id") if isinstance(value, dict) else None
    return code if type(code) is int else None


def _enum(value, mapping):
    """Require a known numeric ID; a supplied name must agree exactly."""
    code = _id(value)
    return (isinstance(value, dict) and type(code) is int and code in mapping
            and ("name" not in value or value["name"] == mapping[code]))


def _point(value):
    return (isinstance(value, list) and len(value) == 2
            and all(type(x) in (int, float) and math.isfinite(x) for x in value))


def _time(event):
    stamp = event.get("timestamp")
    if not isinstance(stamp, str) or not re.fullmatch(r"\d{2}:[0-5]\d:[0-5]\d\.\d{3}", stamp):
        raise ValueError("Invalid timestamp")
    h, m, s, ms = map(int, re.split(r"[:.]", stamp))
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def gain_evidence(event):
    """Return potential explicit gain evidence, never a confirmed transition.

    Returns None for an unlisted route; otherwise (SUPPORTED/REVIEW/NON_WINNING,
    reason). In particular 50/50 outcomes 3/4 still need later B control.
    """
    typ = _id(event.get("type"))
    obj = {10: "interception", 4: "duel", 33: "50_50"}.get(typ)
    if obj:
        value = event.get(obj)
        if not isinstance(value, dict):
            return "REVIEW", "REVIEW_ANCHOR"
        if typ == 4:
            if not _enum(value.get("type"), {10: "Aerial Lost", 11: "Tackle"}):
                return "REVIEW", "REVIEW_SOURCE"
            if _id(value["type"]) != 11:
                return "NON_WINNING", "REJECT_NO_GAIN"
        outcome = value.get("outcome")
        mapping = FIFTY if typ == 33 else OUTCOMES
        if not _enum(outcome, mapping) or (typ == 33 and "name" not in outcome):
            return "REVIEW", "REVIEW_ANCHOR"
        if _id(outcome) in ({3, 4} if typ == 33 else {4, 16}):
            return "SUPPORTED", None
        if _id(outcome) == 15:
            return "REVIEW", "REVIEW_ANCHOR"
        return "NON_WINNING", "REJECT_NO_GAIN"
    if typ == 2:
        value = event.get("ball_recovery", {})
        if not isinstance(value, dict):
            return "REVIEW", "REVIEW_SOURCE"
        flags = [value.get(k, ABSENT) for k in ("recovery_failure", "offensive")]
        if any(v is not ABSENT and type(v) is not bool for v in flags):
            return "REVIEW", "REVIEW_SOURCE"
        if any(v is True for v in flags):
            return "NON_WINNING", "REJECT_NO_GAIN"
        return "SUPPORTED", None
    if typ == 30 and isinstance(event.get("pass"), dict):
        value = event["pass"]
        if _id(value.get("type")) in {64, 66}:
            if not _enum(value["type"], PASS_TYPES):
                return "REVIEW", "REVIEW_SOURCE"
            if "outcome" not in value:
                return "SUPPORTED", None
            if not _enum(value["outcome"], PASS_OUTCOMES):
                return "REVIEW", "REVIEW_ANCHOR"
            if _id(value["outcome"]) == 77:
                return "REVIEW", "REVIEW_ANCHOR"
            return "NON_WINNING", "REJECT_NO_GAIN"
    return None


def _loss(event):
    typ = _id(event.get("type"))
    if typ in {3, 38}:
        return True
    obj = {30: "pass", 14: "dribble", 42: "ball_receipt"}.get(typ)
    return (obj is not None and isinstance(event.get(obj), dict)
            and _enum(event[obj].get("outcome"), {9: "Incomplete"}))


def _control(event, by_id, shot=False):
    """Control state: True/False/None (ambiguous). No intended destinations."""
    typ = _id(event.get("type"))
    if typ not in {30, 42, 43, 16}:
        return False
    if not _enum(event["type"], TYPES):
        return None
    if not _point(event.get("location")):
        return None
    if typ == 43:
        return True if (isinstance(event.get("carry"), dict)
                        and _point(event["carry"].get("end_location"))) else None
    if typ == 16:
        value = event.get("shot")
        if not isinstance(value, dict) or not _enum(value.get("type"), SHOT_TYPES):
            return None
        return shot and _id(value["type"]) == 87
    obj = "pass" if typ == 30 else "ball_receipt"
    value = event.get(obj, {} if typ == 42 else None)
    if not isinstance(value, dict):
        return None
    if typ == 30 and "type" in value:
        if not _enum(value["type"], PASS_TYPES):
            return None
        if _id(value["type"]) in RESTARTS:
            return False
    if "outcome" in value:
        mapping = PASS_OUTCOMES if typ == 30 else {9: "Incomplete"}
        if typ == 30 and _id(value["outcome"]) == 77:
            return None
        return False if _enum(value["outcome"], mapping) else None
    if typ == 30:
        return True
    # Complete receipts normally have no ball_receipt object at all.
    for uid in set(event.get("related_events", [])) | {
        uid for uid, p in by_id.items() if event["id"] in p.get("related_events", [])
        and _id(p.get("type")) == 30
    }:
        p = by_id.get(uid)
        if (p and _id(p.get("type")) == 30 and p["period"] == event["period"]
                and p["index"] < event["index"] and _time(p) <= _time(event)
                and _id(p.get("team")) == _id(event.get("team"))
                and isinstance(p.get("pass"), dict)
                and _id(p["pass"].get("recipient")) is not None
                and _id(p["pass"].get("recipient")) == _id(event.get("player"))
                and _control(p, by_id) is True):
            return True
    return None


def _boundary(event, by_id):
    """Return (stop, reasons); start of an out action can still be observed."""
    reasons = set()
    typ = _id(event.get("type"))
    p = event.get("pass", {})
    if isinstance(p, dict) and _id(p.get("type")) in RESTARTS:
        return True, {"REJECT_RESTART"}
    if typ in {8, 18, 34, 40, 41}:
        return True, set()
    if typ in {21, 22}:
        linked = set(event.get("related_events", [])) | {
            uid for uid, other in by_id.items() if event["id"] in other.get("related_events", [])}
        pair = [event] + [by_id[u] for u in linked
                          if u in by_id and _id(by_id[u].get("type")) in {21, 22}]
        flags = []
        for e in pair:
            value = e.get("foul_won" if _id(e["type"]) == 21 else "foul_committed", {})
            flags.append(value.get("advantage", ABSENT) if isinstance(value, dict) else None)
        if any(v is not ABSENT and type(v) is not bool for v in flags):
            return True, {"REVIEW_CONTINUITY"}
        if any(v is True for v in flags) and any(v is False for v in flags):
            return True, {"REVIEW_CONTINUITY"}
        return not any(v is True for v in flags), set()
    flag = event.get("out", ABSENT)
    if flag is not ABSENT and type(flag) is not bool:
        reasons.add("REVIEW_SOURCE")
        return True, reasons
    return (flag is True or (isinstance(p, dict)
                            and _id(p.get("outcome")) in {74, 75, 76})), reasons


def _ref(event):
    return deepcopy(event) if event is not None else None


def _inside(event):
    x, y = event["location"]
    return 102 <= x <= 120 and 18 <= y <= 62


def discover_semantic_candidates(match, events):
    """Discover v0.1 semantic candidates from one supported match's nested events.

    No network, frame inspection, sampling or tactical interpretation occurs.
    Returns {selector_version, parameters, match_id, ledger}. A result labelled
    SEMANTIC_CANDIDATE has passed only semantic/chronological gates. Rejections,
    review triggers and duplicate dispositions remain in the same ledger.
    """
    if not isinstance(match, dict) or not isinstance(events, list):
        raise ValueError("Expected match metadata and an event list")
    mid = match.get("match_id")
    if type(mid) is not int or mid <= 0:
        raise ValueError("Invalid match_id")
    teams = {}
    for side in ("home", "away"):
        value = match.get(side + "_team", {})
        tid = value.get(side + "_team_id") if isinstance(value, dict) else None
        if type(tid) is not int:
            raise ValueError("Missing match team identity")
        teams[tid] = value.get(side + "_team_name")
    if len(teams) != 2:
        raise ValueError("Match teams must be distinct")
    if not all(isinstance(match.get(k), dict) for k in ("competition", "season", "competition_stage")):
        raise ValueError("Malformed competition, season or stage metadata")
    scope = (_id(match.get("competition_stage")) in STAGES
             and match["competition"].get("competition_id") == 43
             and match["season"].get("season_id") == 106)
    scope_conflict = (scope and not _enum(match["competition_stage"], STAGES))
    if not scope or not events:
        return {"selector_version": VERSION, "parameters": deepcopy(PARAMETERS),
                "match_id": mid, "ledger": [{"record_id": f"{mid}:scope",
                    "candidate_id": None, "reasons": ["REJECT_SCOPE"],
                    "semantic_status": "REJECT", "anchor_confirmed": False,
                    "gates": {"semantic": "NOT_EVALUATED"}}] if not scope else []}
    # Validate source order, not a silently sorted reconstruction.
    valid, errors, chronological = [], [], not scope_conflict
    time_barriers = set()
    ids, last_index, last_period, last_time = set(), 0, 0, -1
    for pos, e in enumerate(events):
        try:
            if (not isinstance(e, dict) or type(e.get("match_id")) is not int or e["match_id"] != mid
                    or not isinstance(e.get("id"), str) or not e["id"].strip()
                    or e["id"] in ids or type(e.get("index")) is not int
                    or type(e.get("period")) is not int or e["index"] <= 0
                    or e["period"] <= 0 or type(_id(e.get("type"))) is not int):
                raise ValueError("Invalid core fields")
            if "related_events" in e and (not isinstance(e["related_events"], list)
                    or any(not isinstance(u, str) for u in e["related_events"])):
                raise ValueError("Malformed related_events")
            t = _time(e)
            if e["index"] <= last_index or e["period"] < last_period:
                chronological = False
            if e["period"] == last_period and t < last_time:
                time_barriers.add(len(valid))
            last_index, last_period, last_time = e["index"], e["period"], t
            ids.add(e["id"])
            valid.append(e)
        except (ValueError, TypeError):
            errors.append({"record_id": f"{mid}:invalid:{pos}", "candidate_id": None,
                           "trigger": _ref(e), "anchor_confirmed": False,
                           "semantic_status": "REJECT", "reasons": ["REJECT_STRUCTURE"],
                           "gates": {"semantic": "NOT_EVALUATED"}})
    by_id = {e["id"]: e for e in valid}
    # A malformed record must never be silently removed to bridge a chain.
    trustworthy = chronological and not errors
    controls = {e["id"]: _control(e, by_id) for e in valid}
    terminal_controls = {e["id"]: _control(e, by_id, shot=True) for e in valid}
    ledger = errors
    possession_owners = defaultdict(set)
    for e in valid:
        if type(e.get("possession")) is int:
            possession_owners[(e["period"], e["possession"])].add(_id(e.get("possession_team")))

    def source_issues(e, required=True):
        reasons = set()
        if type(e.get("possession")) is not int or e["possession"] <= 0:
            reasons.add("REVIEW_SOURCE")
        if "play_pattern" in e and not _enum(e["play_pattern"], PATTERNS):
            reasons.add("REVIEW_SOURCE")
        for field in ("team", "possession_team"):
            value = e.get(field)
            if (_id(value) not in teams or type(_id(value)) is not int
                    or (isinstance(value, dict) and "name" in value
                        and teams.get(_id(value)) is not None
                        and value["name"] != teams[_id(value)])):
                reasons.add("REVIEW_SOURCE")
        typ = _id(e.get("type"))
        if typ in TYPES and not _enum(e["type"], TYPES):
            reasons.add("REVIEW_SOURCE")
        for flag in ("off_camera", "out"):
            v = e.get(flag, ABSENT)
            if v is not ABSENT and type(v) is not bool:
                reasons.add("REVIEW_SOURCE")
            if flag == "off_camera" and v is True and required:
                reasons.add("REVIEW_SOURCE")
        return reasons

    def window(i, limit, backwards=False, flags=None):
        g = valid[i]
        indexes = range(i - 1, -1, -1) if backwards else range(i + 1, len(valid))
        for j in indexes:
            e = valid[j]
            if (j + 1 if backwards else j) in time_barriers and e["period"] == g["period"]:
                if flags is not None:
                    flags.add("REVIEW_SOURCE")
                break
            if e["period"] != g["period"] or abs(_time(e) - _time(g)) > limit:
                break
            yield j, e

    def next_control(i, team, limit, flags=None, end_i=None):
        for j, e in window(i, limit, flags=flags):
            if end_i is not None and j > end_i:
                break
            stop, boundary_flags = _boundary(e, by_id)
            if flags is not None:
                flags.update(boundary_flags)
            if controls[e["id"]] is True:
                if _id(e.get("team")) == team:
                    # A restart's own start is never a confirmation.
                    if "REJECT_RESTART" not in boundary_flags:
                        return j
                return None
            if stop:
                break
        return None

    def continuity(start, end, team, reasons):
        for j in range(start, end):
            e = valid[j]
            reasons.update(source_issues(e, required=controls[e["id"]] is True))
            if j + 1 in time_barriers:
                reasons.add("REVIEW_SOURCE")
            stop, flags = _boundary(e, by_id)
            reasons.update(flags)
            if stop:
                reasons.add("REJECT_RESTART" if "REJECT_RESTART" in flags else "REVIEW_CONTINUITY")
            if _id(e.get("type")) in {21, 22} and not stop:
                k = next_control(j, team, max(0, _time(valid[end]) - _time(e)), reasons, end)
                if k is None:
                    reasons.add("REVIEW_CONTINUITY")

    blocks, block_at = [], {}
    for i, e in enumerate(valid):
        key = (e["period"], e.get("possession"), _id(e.get("possession_team")))
        if not blocks or blocks[-1][0] != key:
            blocks.append((key, i))
        block_at[i] = len(blocks) - 1

    for trigger_i, trigger in enumerate(valid):
        typ = _id(trigger.get("type"))
        evidence = gain_evidence(trigger)
        loss = _loss(trigger)
        label_change = (trigger_i > 0 and valid[trigger_i - 1]["period"] == trigger["period"]
                        and _id(valid[trigger_i - 1].get("possession_team"))
                        != _id(trigger.get("possession_team")))
        # Every explicit potential gain is logged, including non-winning outcomes.
        if not (evidence or loss or label_change or typ == 23):
            continue
        row = {"record_id": f"{mid}:{trigger['period']}:{trigger['id']}",
               "candidate_id": None, "trigger": _ref(trigger),
               "route": "explicit" if evidence else "loss_fallback" if loss else "label_only",
               "potential_gain": evidence is not None, "anchor_confirmed": False,
               "A": None, "B": None, "P_B": None, "gain": None,
               "previous_control": None, "loss_action": _ref(trigger) if loss else None,
               "confirmation": None, "T0": None, "T1": None, "T2": None,
               "terminal_type": None, "net_progress": None,
               "observations": [], "reasons": [], "disposition": None,
               "gates": {k: "NOT_EVALUATED" for k in ("anchor", "progress", "terminal", "triplet", "spatial")}}
        ledger.append(row)
        reasons = set()
        if trigger["period"] not in {1, 2, 3, 4}:
            reasons.add("REJECT_SCOPE")
        if not trustworthy:
            reasons.add("REVIEW_SOURCE")
        reasons.update(source_issues(trigger))
        if "REJECT_RESTART" in _boundary(trigger, by_id)[1]:
            reasons.add("REJECT_RESTART")
        g_i = trigger_i
        if loss and (not evidence or evidence[0] == "NON_WINNING"):
            row["route"] = "loss_fallback"
            a = _id(trigger.get("team"))
            b = next((t for t in teams if t != a), None) if a in teams else None
            g_i = next_control(trigger_i, b, PARAMETERS["fallback_ms"], reasons) if b else None
            if g_i is None:
                reasons.add("REVIEW_ANCHOR")
        elif evidence:
            if evidence[1]:
                reasons.add(evidence[1])
        else:
            g_i = None
            reasons.add("REVIEW_ANCHOR")
        if reasons or g_i is None:
            row["reasons"] = sorted(reasons)
            continue
        g = valid[g_i]
        row.update(gain=_ref(g), T0=_ref(g), B=_id(g.get("team")),
                   candidate_id=f"{mid}:{g['period']}:{g['id']}")
        b = row["B"]
        a = next((t for t in teams if t != b), None) if b in teams else None
        row["A"] = a
        reasons.update(source_issues(g))
        if not _point(g.get("location")):
            reasons.add("REJECT_STRUCTURE")
        if row["loss_action"] is None:
            preceding_loss = next((e for _, e in window(g_i, PARAMETERS["fallback_ms"], True, reasons)
                                   if _id(e.get("team")) == a and _loss(e)), None)
            row["loss_action"] = _ref(preceding_loss)
        before = next(((j, e) for j, e in window(g_i, PARAMETERS["previous_control_ms"], True, reasons)
                       if controls[e["id"]] is True and _id(e.get("team")) == a), None)
        if before is None:
            reasons.add("REVIEW_ANCHOR")
        else:
            a_i, previous = before
            row["previous_control"] = _ref(previous)
            reasons.update(source_issues(previous))
            if any(controls[e["id"]] is True and _id(e.get("team")) == b
                   for e in valid[a_i + 1:g_i]):
                reasons.add("REVIEW_ANCHOR")
            continuity(a_i, g_i, a, reasons)
        stop, flags = _boundary(g, by_id)
        reasons.update(flags)
        if stop:
            reasons.add("REJECT_RESTART" if "REJECT_RESTART" in flags else "REVIEW_CONTINUITY")
        confirmation_i = next_control(g_i, b, PARAMETERS["confirmation_ms"], reasons)
        if confirmation_i is None:
            reasons.add("REVIEW_ANCHOR")
        else:
            row["confirmation"] = _ref(valid[confirmation_i])
            reasons.update(source_issues(valid[confirmation_i]))
            continuity(g_i, confirmation_i, b, reasons)
        bi = block_at[g_i]
        if blocks[bi][0][2] != b:
            bi += 1
        if bi >= len(blocks):
            reasons.add("REVIEW_ANCHOR")
        else:
            (period, pb, owner), start_i = blocks[bi]
            start = valid[start_i]
            if (period != g["period"] or owner != b or type(pb) is not int or pb <= 0
                    or max(0, _time(start) - _time(g)) > PARAMETERS["label_lag_ms"]):
                reasons.add("REVIEW_ANCHOR")
            else:
                row["P_B"] = pb
                row["possession_start"] = _ref(start)
                if any(g_i < k <= start_i for k in time_barriers):
                    reasons.add("REVIEW_SOURCE")
                if not _enum(start.get("play_pattern"), PATTERNS) or _id(start["play_pattern"]) not in {1, 6}:
                    reasons.add("REVIEW_CONTINUITY")
                # The same possession number cannot acquire a different owner.
                if possession_owners[(period, pb)] != {b}:
                    reasons.add("REVIEW_SOURCE")
                if confirmation_i is not None and block_at[confirmation_i] > bi:
                    reasons.add("REVIEW_CONTINUITY")
        if any(controls[e["id"]] is None for e in valid[(before[0] if before else g_i):
                                                       (confirmation_i + 1 if confirmation_i is not None else g_i + 1)]):
            reasons.add("REVIEW_ANCHOR")
        row["gates"]["anchor"] = not reasons
        row["anchor_confirmed"] = not reasons
        if reasons:
            row["reasons"] = sorted(reasons)
            continue

        # Progression compares B actors' observed start locations only.
        points = [g]
        terminal = None
        max_progress = 0
        for j, e in window(g_i, PARAMETERS["horizon_ms"], flags=reasons):
            if block_at[j] > bi:
                break
            stop, flags = _boundary(e, by_id)
            reasons.update(flags)
            if "REJECT_RESTART" in flags:
                break
            owner = _id(e.get("team"))
            control = terminal_controls[e["id"]]
            reasons.update(source_issues(e, required=control is True))
            if controls[e["id"]] is True and owner == a:
                break
            other_gain = gain_evidence(e)
            if owner == a and other_gain and other_gain[0] == "SUPPORTED":
                if next_control(j, a, PARAMETERS["confirmation_ms"], reasons) is not None:
                    break
                reasons.add("REVIEW_CONTINUITY")
            if control is None:
                reasons.add("REVIEW_SOURCE")
            if owner == b and _point(e.get("location")):
                row["observations"].append(_ref(e))
            if control is True and owner == b:
                reasons.update(source_issues(e))
                delta = e["location"][0] - g["location"][0]
                max_progress = max(max_progress, delta)
                shot = _id(e["type"]) == 16
                entry = not _inside(points[-1]) and _inside(e)
                if (entry or shot) and delta >= PARAMETERS["net_progress"]:
                    terminal = e
                    row["terminal_type"] = "OPEN_PLAY_SHOT" if shot else "PENALTY_AREA_ENTRY"
                    break
                points.append(e)
            if _id(e.get("type")) in {21, 22} and not stop:
                remaining = PARAMETERS["horizon_ms"] - (_time(e) - _time(g))
                block_end = blocks[bi + 1][1] - 1 if bi + 1 < len(blocks) else len(valid) - 1
                if next_control(j, b, remaining, reasons, block_end) is None:
                    reasons.add("REVIEW_CONTINUITY")
                    break
            if stop or _id(e.get("type")) == 16:
                break
        uncertain = any(x.startswith("REVIEW_") for x in reasons)
        row["gates"]["progress"] = (True if max_progress >= PARAMETERS["net_progress"]
                                    else "NOT_EVALUATED" if uncertain else False)
        row["gates"]["terminal"] = (True if terminal is not None
                                    else "NOT_EVALUATED" if uncertain else False)
        if row["gates"]["progress"] is False:
            reasons.add("REJECT_NO_PROGRESS")
        if terminal is None:
            if not uncertain:
                reasons.add("REJECT_NO_TERMINAL")
        else:
            row["T2"] = _ref(terminal)
            row["net_progress"] = terminal["location"][0] - g["location"][0]
            lo, hi = PARAMETERS["panel_min_ms"], PARAMETERS["panel_max_ms"]
            mids = [e for e in points[1:] if _id(e["type"]) != 16
                    and e["location"][0] > g["location"][0]
                    and lo <= _time(e) - _time(g) <= hi
                    and lo <= _time(terminal) - _time(e) <= hi
                    and g["index"] < e["index"] < terminal["index"]
                    and len({g["id"], e["id"], terminal["id"]}) == 3]
            if mids:
                middle = min(mids, key=lambda e: (abs(2 * _time(e) - _time(g) - _time(terminal)), e["index"]))
                row["T1"] = _ref(middle)
            row["gates"]["triplet"] = bool(mids)
            if not mids:
                reasons.add("REJECT_NO_TRIPLET")
        row["reasons"] = sorted(reasons)

    # Deduplicate before any frame or outcome-dependent selection.
    groups = defaultdict(list)
    for row in ledger:
        if row["anchor_confirmed"]:
            groups[(row["B"], row["P_B"])].append(row)
    def key(row):
        e = row["gain"]
        return e["period"], _time(e), e["index"], e["id"], row["record_id"]
    for group in groups.values():
        representative = min(group, key=key)
        for row in group:
            row["possession_representative"] = representative["record_id"]
            if row is not representative:
                row["reasons"].append("DUPLICATE_POSSESSION")
                row["disposition"] = "DUPLICATE_POSSESSION"
    # Inclusive interval overlap, transitive across both sides; no spatial work.
    intervals = sorted([r for r in ledger if r.get("T2")], key=key)
    clusters = []
    for row in intervals:
        hits = [c for c in clusters if any(
            other["gain"]["period"] == row["gain"]["period"] and (
                max(_time(other["gain"]), _time(row["gain"]))
                <= min(_time(other["T2"]), _time(row["T2"]))
                or {other[k]["id"] for k in ("T0", "T1", "T2") if other.get(k)}
                & {row[k]["id"] for k in ("T0", "T1", "T2") if row.get(k)})
            for other in c)]
        merged = [row]
        for c in hits:
            merged.extend(c)
            clusters.remove(c)
        clusters.append(merged)
    for cluster in clusters:
        representative = min(cluster, key=key)
        for row in cluster:
            row["overlap_cluster"] = representative["candidate_id"]
            if row is not representative:
                row["reasons"].append("OVERLAPPING_SEQUENCE")
                if row["disposition"] is None:
                    row["disposition"] = "OVERLAPPING_SEQUENCE"
    for row in ledger:
        row["reasons"] = sorted(set(row["reasons"]))
        row["semantic_status"] = (
            "REJECT" if any(s.startswith("REJECT_") for s in row["reasons"]) else
            "REVIEW" if any(s.startswith("REVIEW_") for s in row["reasons"]) else
            "SUPPRESSED" if row.get("disposition") else "SEMANTIC_CANDIDATE")
    return {"selector_version": VERSION, "parameters": deepcopy(PARAMETERS),
            "match_id": mid, "ledger": ledger}


def summarize_discovery(result):
    """Return derived counts only, suitable for a reproducible smoke report."""
    rows = result["ledger"]
    return {"ledger_records": len(rows),
            "potential_gain_anchors": sum(r.get("potential_gain", False) for r in rows),
            "potential_gain_anchors_in_scope": sum(r.get("potential_gain", False)
                and "REJECT_SCOPE" not in r["reasons"] for r in rows),
            "confirmed_anchors": sum(r["anchor_confirmed"] for r in rows),
            "review_needed_anchors": sum(not r["anchor_confirmed"]
                and not any(x.startswith("REJECT_") for x in r["reasons"])
                and any(x.startswith("REVIEW_") for x in r["reasons"]) for r in rows),
            "progression_candidates": sum(r["gates"].get("progress") is True for r in rows),
            "terminal_candidates": sum(r["gates"].get("terminal") is True for r in rows),
            "chronological_triplets": sum(r["gates"].get("triplet") is True for r in rows),
            "statuses": dict(sorted(Counter(r["semantic_status"] for r in rows).items())),
            "reasons": dict(sorted(Counter(x for r in rows for x in r["reasons"]).items()))}
