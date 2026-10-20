"""Small synthetic fixtures only. No downloaded football records or network."""

from copy import deepcopy

import pytest

from tacticscopilot.selection import (
    PARAMETERS, discover_semantic_candidates, gain_evidence, summarize_discovery,
)


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError("Synthetic tests must remain offline")
    monkeypatch.setattr("requests.sessions.Session.request", blocked)


def match():
    return {"match_id": 10, "competition": {"competition_id": 43},
            "season": {"season_id": 106}, "competition_stage": {"id": 26, "name": "Final"},
            "home_team": {"home_team_id": 7, "home_team_name": "A"},
            "away_team": {"away_team_id": 8, "away_team_name": "B"}}


def event(index, ms, typ, team=8, x=80, y=40, possession=2, period=1, **extra):
    e = {"match_id": 10, "id": f"synthetic-{index}", "index": index, "period": period,
         "timestamp": f"00:{ms // 60000:02}:{ms // 1000 % 60:02}.{ms % 1000:03}",
         "type": {"id": typ}, "team": {"id": team}, "possession": possession,
         "possession_team": {"id": team}, "play_pattern": {"id": 1}, "location": [x, y]}
    if typ == 43:
        e["carry"] = {"end_location": [x + 1, y]}
    if typ == 30:
        e["pass"] = {"end_location": [x + 1, y]}
    if typ == 16:
        e["shot"] = {"type": {"id": 87}}
    e.update(extra)
    return e


def sequence():
    return [event(1, 0, 30, team=7, possession=1),
            event(2, 1000, 2), event(3, 3000, 43, x=95), event(4, 6000, 43, x=105)]


def discover(events, metadata=None):
    return discover_semantic_candidates(metadata or match(), events)


def anchor(result, trigger="synthetic-2"):
    return next(r for r in result["ledger"] if r.get("trigger", {}).get("id") == trigger)


def test_confirmed_regain_and_semantic_triplet():
    row = anchor(discover(sequence()))
    assert row["anchor_confirmed"]
    assert row["semantic_status"] == "SEMANTIC_CANDIDATE"
    assert [row[k]["id"] for k in ("T0", "T1", "T2")] == ["synthetic-2", "synthetic-3", "synthetic-4"]
    assert row["candidate_id"] == "10:1:synthetic-2"
    assert row["A"] == 7 and row["B"] == 8 and row["P_B"] == 2
    assert row["gates"]["spatial"] == "NOT_EVALUATED"


@pytest.mark.parametrize("code,name", [(3, "Success To Team"), (4, "Won")])
def test_corrected_fifty_success_needs_confirmation(code, name):
    es = sequence()
    es[1].update(type={"id": 33}, **{"50_50": {"outcome": {"id": code, "name": name}}})
    assert anchor(discover(es))["anchor_confirmed"]
    es[2]["timestamp"] = "00:00:05.000"
    assert not anchor(discover(es))["anchor_confirmed"]


@pytest.mark.parametrize("value", [None, {}, {"id": 108, "name": "Won"},
    {"id": 147, "name": "Success To Team"}, {"id": 99, "name": "Won"},
    {"id": 4, "name": "Lost"}, {"id": 3, "name": "Success To Opposition"},
    {"id": 4}, {"id": True, "name": "Lost"}, {"name": "Won"}])
def test_fifty_missing_unknown_and_contradictory_outcomes(value):
    es = sequence()
    es[1].update(type={"id": 33}, **{"50_50": {"outcome": value}})
    row = anchor(discover(es))
    assert not row["anchor_confirmed"] and "REVIEW_ANCHOR" in row["reasons"]
    assert row["gates"]["terminal"] == "NOT_EVALUATED"


def test_fifty_absent_outcome():
    assert gain_evidence({"type": {"id": 33}, "50_50": {}})[0] == "REVIEW"


@pytest.mark.parametrize("code,name", [(1, "Lost"), (2, "Success To Opposition")])
def test_fifty_non_winning(code, name):
    es = sequence()
    es[1].update(type={"id": 33}, **{"50_50": {"outcome": {"id": code, "name": name}}})
    assert "REJECT_NO_GAIN" in anchor(discover(es))["reasons"]


@pytest.mark.parametrize("typ,obj,code,name", [(10, "interception", 4, "Won"),
    (10, "interception", 16, "Success In Play"), (4, "duel", 4, "Won"),
    (4, "duel", 16, "Success In Play")])
def test_separate_interception_and_tackle_mapping(typ, obj, code, name):
    es = sequence()
    es[1].update(type={"id": typ})
    es[1][obj] = {"outcome": {"id": code, "name": name}}
    if typ == 4:
        es[1][obj]["type"] = {"id": 11, "name": "Tackle"}
    assert anchor(discover(es))["anchor_confirmed"]


@pytest.mark.parametrize("typ", [10, 4])
def test_missing_required_gain_outcome(typ):
    es = sequence()
    es[1].update(type={"id": typ}, interception={}, duel={"type": {"id": 11}})
    assert "REVIEW_ANCHOR" in anchor(discover(es))["reasons"]


@pytest.mark.parametrize("flag", ["offensive", "recovery_failure"])
@pytest.mark.parametrize("value,expected", [(False, "SUPPORTED"), (True, "NON_WINNING"),
                                         (None, "REVIEW"), (0, "REVIEW")])
def test_optional_recovery_flags(flag, value, expected):
    assert gain_evidence({"type": {"id": 2}, "ball_recovery": {flag: value}})[0] == expected
    assert gain_evidence({"type": {"id": 2}})[0] == "SUPPORTED"


def test_ambiguous_possession_change_is_not_a_gain():
    es = sequence()
    es[1]["type"] = {"id": 17}
    row = anchor(discover(es))
    assert row["candidate_id"] is None and not row["anchor_confirmed"]
    assert row["semantic_status"] == "REVIEW"


@pytest.mark.parametrize("ptype", [61, 62, 63, 65, 67])
def test_restart_exclusion_between_prior_control_and_gain(ptype):
    es = sequence()
    restart = event(5, 500, 30, team=7, possession=1, **{"pass": {"type": {"id": ptype}}})
    es.insert(1, restart)
    for i, e in enumerate(es, 1):
        e["index"] = i
    assert "REJECT_RESTART" in anchor(discover(es))["reasons"]


def test_possession_label_lag_uses_actor_team():
    es = sequence()
    es[1].update(possession=1, possession_team={"id": 7})
    row = anchor(discover(es))
    assert row["anchor_confirmed"] and row["B"] == 8 and row["P_B"] == 2
    assert row["gain"]["possession_team"]["id"] == 7


@pytest.mark.parametrize("bad", [{"id": 99}, {"id": 8, "name": "A"}, None])
def test_incorrect_team_attribution(bad):
    es = sequence()
    es[1]["team"] = bad
    row = anchor(discover(es))
    assert "REVIEW_SOURCE" in row["reasons"] and not row["anchor_confirmed"]


def test_wrong_valid_actor_team_is_not_replaced_by_possession_team():
    es = sequence()
    es[1]["team"] = {"id": 7}
    assert not anchor(discover(es))["anchor_confirmed"]


@pytest.mark.parametrize("outcome", [None, {}, {"id": 77, "name": "Unknown"}])
def test_pass_null_or_unknown_outcome_is_not_completed(outcome):
    es = sequence()
    es[0]["pass"]["outcome"] = outcome
    assert not anchor(discover(es))["anchor_confirmed"]


def test_same_timestamp_can_confirm_but_cannot_supply_middle_panel():
    es = sequence()
    es[2]["timestamp"] = es[1]["timestamp"]
    row = anchor(discover(es))
    assert row["anchor_confirmed"]
    assert "REJECT_NO_TRIPLET" in row["reasons"]


def test_period_boundary_blocks_confirmation_and_old_control():
    es = sequence()
    for e in es[2:]:
        e["period"] = 2
    assert not anchor(discover(es))["anchor_confirmed"]
    es = sequence()
    for e in es[1:]:
        e["period"] = 2
    assert not anchor(discover(es))["anchor_confirmed"]


@pytest.mark.parametrize("mutate", ["reverse", "time", "duplicate", "null_id"])
def test_no_silent_chronology_or_structure_repair(mutate):
    es = sequence()
    if mutate == "reverse":
        es.reverse()
    elif mutate == "time":
        es[2]["timestamp"] = "00:00:00.500"
    elif mutate == "duplicate":
        es[2]["id"] = es[0]["id"]
    else:
        es[0]["id"] = None
    result = discover(es)
    assert not any(r["anchor_confirmed"] for r in result["ledger"])
    assert all(r["semantic_status"] in {"REVIEW", "REJECT"} for r in result["ledger"])


def test_later_clock_regression_does_not_invalidate_unrelated_earlier_sequence():
    es = sequence()
    es.extend([event(5, 100000, 30), event(6, 100, 42)])
    assert anchor(discover(es))["semantic_status"] == "SEMANTIC_CANDIDATE"


def test_clock_barrier_cannot_be_crossed_for_terminal():
    es = sequence()
    es[3]["timestamp"] = "00:00:00.500"
    row = anchor(discover(es))
    assert row["anchor_confirmed"] and "REVIEW_SOURCE" in row["reasons"]
    assert row["gates"]["terminal"] == "NOT_EVALUATED"


def test_unknown_pass_and_invalid_actor_inside_chain_require_review():
    for changes in ({"pass": {"outcome": {"id": 77, "name": "Unknown"}}},
                    {"team": {"id": 99}}):
        es = sequence()
        additional = event(5, 4000, 30)
        additional.update(changes)
        es.insert(3, additional)
        for i, e in enumerate(es, 1):
            e["index"] = i
        assert "REVIEW_SOURCE" in anchor(discover(es))["reasons"]


def test_malformed_related_events_is_explicit_structure_failure():
    es = sequence()
    es[2]["related_events"] = None
    result = discover(es)
    assert any("REJECT_STRUCTURE" in r["reasons"] for r in result["ledger"])
    assert not any(r["anchor_confirmed"] for r in result["ledger"])


def test_forward_progression_uses_starts_not_end_locations():
    es = sequence()
    es[2]["location"] = [81, 40]
    es[2]["carry"]["end_location"] = [120, 40]
    es[3]["location"] = [85, 40]
    row = anchor(discover(es))
    assert {"REJECT_NO_PROGRESS", "REJECT_NO_TERMINAL"} <= set(row["reasons"])


@pytest.mark.parametrize("x,y,terminal", [(102, 18, True), (120, 62, True),
                                        (101.99, 40, False), (105, 62.01, False)])
def test_penalty_area_inclusive_boundaries(x, y, terminal):
    es = sequence()
    es[3]["location"] = [x, y]
    assert anchor(discover(es))["gates"]["terminal"] is terminal


def test_regain_already_inside_is_not_entry_but_exit_reentry_is():
    es = sequence()
    es[1]["location"] = [103, 40]
    es[2]["location"] = [110, 40]
    es[3]["location"] = [115, 40]
    assert "REJECT_NO_TERMINAL" in anchor(discover(es))["reasons"]
    es[2]["location"] = [101, 40]
    assert anchor(discover(es))["terminal_type"] == "PENALTY_AREA_ENTRY"


@pytest.mark.parametrize("shot_type,expected", [(87, True), (88, False), (62, False), (61, False)])
def test_open_play_shot_is_terminal_even_outside_zone(shot_type, expected):
    es = sequence()
    es[3] = event(4, 6000, 16, x=95, y=5, shot={"type": {"id": shot_type}})
    row = anchor(discover(es))
    assert row["gates"]["terminal"] is expected
    if expected:
        assert row["terminal_type"] == "OPEN_PLAY_SHOT" and row["net_progress"] == 15


def test_missing_shot_type_requires_review():
    es = sequence()
    es[3] = event(4, 6000, 16, x=105, shot={})
    assert "REVIEW_SOURCE" in anchor(discover(es))["reasons"]


@pytest.mark.parametrize("middle_ms,middle_x", [(1000, 95), (1500, 95), (3000, 80), (9500, 95)])
def test_missing_or_unsuitable_middle(middle_ms, middle_x):
    es = sequence()
    # Keep confirmation intact and add a separate unsuitable middle observation.
    es[2]["location"] = [80, 40]
    if middle_ms > 3000:
        es.insert(3, event(5, middle_ms, 43, x=middle_x))
        es[-1]["timestamp"] = "00:00:12.000"
    elif middle_ms != 3000:
        es.insert(2, event(5, middle_ms, 43, x=middle_x))
    for i, e in enumerate(es, 1):
        e["index"] = i
    assert "REJECT_NO_TRIPLET" in anchor(discover(es))["reasons"]


def test_midpoint_tie_uses_index_and_never_retries_later_terminal():
    es = sequence()
    es[2]["timestamp"] = "00:00:03.000"
    es.insert(3, event(5, 4000, 43, x=96))
    for i, e in enumerate(es, 1):
        e["index"] = i
    assert anchor(discover(es))["T1"]["id"] == "synthetic-3"
    es = sequence()
    es[2]["location"] = [80, 40]
    es.append(event(5, 8000, 43, x=106))
    row = anchor(discover(es))
    assert row["T2"]["id"] == "synthetic-4" and row["T1"] is None


def test_loss_fallback_and_dedup_keep_original_loss_references():
    es = sequence()
    es[0]["pass"]["outcome"] = {"id": 9}
    es.insert(0, event(5, 0, 43, team=7, possession=1))
    for i, e in enumerate(es, 1):
        e["index"] = i
    result = discover(es)
    rows = [r for r in result["ledger"] if r["anchor_confirmed"]]
    assert len(rows) == 2
    # The fallback anchors at the first B control (3), not recovery action 2.
    assert {r["candidate_id"] for r in rows} == {"10:1:synthetic-2", "10:1:synthetic-3"}
    assert sum("DUPLICATE_POSSESSION" in r["reasons"] for r in rows) == 1
    assert next(r for r in rows if r["route"] == "loss_fallback")["loss_action"]["id"] == "synthetic-1"


def test_corroborated_receipt_and_uncorroborated_intention():
    es = sequence()
    es[2] = event(3, 3000, 30, x=95, player={"id": 1},
                  **{"pass": {"recipient": {"id": 2}}, "related_events": ["synthetic-4"]})
    es[3] = event(4, 6000, 42, x=105, player={"id": 2})
    assert anchor(discover(es))["gates"]["terminal"] is True
    es[3]["player"]["id"] = 3
    row = anchor(discover(es))
    assert row["T2"] is None and "REVIEW_SOURCE" in row["reasons"]


@pytest.mark.parametrize("advantage,expected", [(True, True), (False, False), (None, False), ("absent", False)])
def test_foul_advantage_continuity(advantage, expected):
    es = sequence()
    value = {} if advantage == "absent" else {"advantage": advantage}
    es.insert(3, event(5, 4000, 22, team=7, foul_committed=value, possession_team={"id": 8}))
    for i, e in enumerate(es, 1):
        e["index"] = i
    row = anchor(discover(es))
    if advantage is None:
        assert row["gates"]["terminal"] == "NOT_EVALUATED"
        assert "REVIEW_CONTINUITY" in row["reasons"]
    else:
        assert row["gates"]["terminal"] is expected


def test_conflicting_foul_pair_requires_review():
    es = sequence()
    es.insert(3, event(5, 4000, 22, team=7, foul_committed={"advantage": True}, related_events=["synthetic-6"], possession_team={"id": 8}))
    es.insert(4, event(6, 4000, 21, foul_won={"advantage": False}, related_events=["synthetic-5"]))
    for i, e in enumerate(es, 1):
        e["index"] = i
    assert "REVIEW_CONTINUITY" in anchor(discover(es))["reasons"]


def test_scope_and_shootout_exclusion():
    m = match()
    m["competition_stage"] = {"id": 25, "name": "3rd Place Final"}
    assert discover(sequence(), m)["ledger"][0]["reasons"] == ["REJECT_SCOPE"]
    es = sequence()
    for e in es:
        e["period"] = 5
    assert "REJECT_SCOPE" in anchor(discover(es))["reasons"]


def test_determinism_and_deep_source_preservation():
    es = sequence()
    es[1]["future_field"] = {"preserve": [None, False, -0.25, 123.5]}
    original = deepcopy(es)
    first, second = discover(es), discover(es)
    assert first == second and es == original
    row = anchor(first)
    assert row["gain"] == original[1] and row["T0"]["location"] == [80, 40]
    row["gain"]["future_field"]["preserve"].append("changed")
    assert es == original and second != first
    assert PARAMETERS["net_progress"] == 10
    assert summarize_discovery(second)["chronological_triplets"] == 1


@pytest.mark.parametrize("age,confirmed", [(5000, True), (5001, False)])
def test_previous_control_five_second_limit(age, confirmed):
    es = [event(1, 0, 30, team=7, possession=1), event(2, age, 2),
          event(3, age + 2000, 43, x=95), event(4, age + 6000, 43, x=105)]
    assert anchor(discover(es))["anchor_confirmed"] is confirmed


@pytest.mark.parametrize("delay,confirmed", [(3000, True), (3001, False)])
def test_confirmation_three_second_limit(delay, confirmed):
    es = sequence()
    es[2]["timestamp"] = f"00:00:04.{delay % 1000:03}"
    assert anchor(discover(es))["anchor_confirmed"] is confirmed


@pytest.mark.parametrize("delay,confirmed", [(5000, True), (5001, False)])
def test_label_lag_five_second_limit(delay, confirmed):
    es = sequence()
    for e in es[1:3]:
        e.update(possession=1, possession_team={"id": 7})
    es.insert(3, event(5, 1000 + delay, 17))
    es[-1]["timestamp"] = "00:00:08.000"
    for i, e in enumerate(es, 1):
        e["index"] = i
    assert anchor(discover(es))["anchor_confirmed"] is confirmed


@pytest.mark.parametrize("terminal_ms,terminal", [(16000, True), (16001, False)])
def test_fifteen_second_horizon(terminal_ms, terminal):
    es = sequence()
    es[2]["location"] = [80, 40]
    es.insert(3, event(5, 9000, 43, x=95))
    es[-1]["timestamp"] = f"00:00:16.{terminal_ms % 1000:03}"
    for i, e in enumerate(es, 1):
        e["index"] = i
    row = anchor(discover(es))
    assert row["gates"]["terminal"] is terminal
    if terminal:
        assert row["gates"]["triplet"] is True  # Gaps exactly 8 s and 7 s.


@pytest.mark.parametrize("offset,triplet", [(999, False), (1000, True)])
def test_one_second_panel_gap_minimum(offset, triplet):
    es = sequence()
    es[2]["timestamp"] = f"00:00:{(1000 + offset)//1000:02}.{offset % 1000:03}"
    assert anchor(discover(es))["gates"]["triplet"] is triplet


def test_recovery_pass_unknown_outcome_is_review_not_positive_no_gain():
    es = sequence()
    es[1].update(type={"id": 30}, **{"pass": {"type": {"id": 66}, "outcome": {"id": 77}}})
    row = anchor(discover(es))
    assert row["semantic_status"] == "REVIEW" and "REJECT_NO_GAIN" not in row["reasons"]


def test_chain_stops_at_next_same_team_possession_and_opponent_control():
    for change in ({"possession": 3}, {"team": {"id": 7}}):
        es = sequence()
        es[3].update(change)
        assert anchor(discover(es))["T2"] is None


def test_nonfinite_gain_location_rejected_and_suspect_raw_coordinates_not_rotated():
    es = sequence()
    es[1]["location"] = [float("nan"), 40]
    assert "REJECT_STRUCTURE" in anchor(discover(es))["reasons"]
    es = sequence()
    es[0]["location"] = [123.5, -0.25]
    assert anchor(discover(es))["previous_control"]["location"] == [123.5, -0.25]


def test_restart_possession_change_is_rejected_without_invented_anchor():
    es = sequence()
    es[1].update(type={"id": 30}, **{"pass": {"type": {"id": 65}}})
    row = anchor(discover(es))
    assert "REJECT_RESTART" in row["reasons"] and row["candidate_id"] is None


def test_terminal_own_out_flag_does_not_erase_its_observed_start():
    es = sequence()
    es[3]["out"] = True
    assert anchor(discover(es))["T2"]["id"] == "synthetic-4"


def test_unknown_type_name_on_required_pass_cannot_corroborate_receipt():
    es = sequence()
    es[0]["type"]["name"] = "Carry"
    assert not anchor(discover(es))["anchor_confirmed"]


def test_match_scoping_and_stable_candidate_identity():
    es = sequence()
    other = deepcopy(es)
    for e in other:
        e["match_id"] = 11
    m = match()
    m["match_id"] = 11
    assert anchor(discover(other, m))["candidate_id"] == "11:1:synthetic-2"
    other[0]["match_id"] = 10
    assert any("REJECT_STRUCTURE" in r["reasons"] for r in discover(other, m)["ledger"])


def test_explicit_gain_also_retains_available_loss_action():
    es = sequence()
    es.insert(1, event(5, 500, 38, team=7, possession=1))
    for i, e in enumerate(es, 1):
        e["index"] = i
    assert anchor(discover(es))["loss_action"]["id"] == "synthetic-5"


def test_possession_id_with_conflicting_owner_is_source_review():
    es = sequence()
    es[0]["possession"] = 2
    row = anchor(discover(es))
    assert "REVIEW_SOURCE" in row["reasons"] and not row["anchor_confirmed"]


def test_advantage_adds_no_undocumented_three_second_limit():
    es = sequence()
    es.insert(3, event(5, 4000, 22, team=7, foul_committed={"advantage": True}, possession_team={"id": 8}))
    es[-1]["timestamp"] = "00:00:08.000"  # Continued B control 4 s after foul.
    for i, e in enumerate(es, 1):
        e["index"] = i
    assert anchor(discover(es))["semantic_status"] == "SEMANTIC_CANDIDATE"


def test_new_possession_cannot_confirm_the_previous_chain():
    es = sequence()
    for e in es[2:]:
        e["possession"] = 3
    row = anchor(discover(es))
    assert not row["anchor_confirmed"] and "REVIEW_CONTINUITY" in row["reasons"]


def test_null_advantage_before_confirmation_retains_continuity_reason():
    es = sequence()
    es.insert(2, event(5, 2000, 22, team=7, foul_committed={"advantage": None}, possession_team={"id": 8}))
    for i, e in enumerate(es, 1):
        e["index"] = i
    row = anchor(discover(es))
    assert "REVIEW_CONTINUITY" in row["reasons"] and not row["anchor_confirmed"]
