r"""Explicit online semantic smoke; no raw files or candidate ledger exported.

Run: $env:PYTHONPATH='src'; .venv\Scripts\python.exe tests/smoke_selection.py
Asserts adapter values against pinned raw data before deriving any results.
"""

from collections import Counter, defaultdict
from copy import deepcopy
import hashlib
from importlib.metadata import version
import json
import platform
import warnings

from statsbombpy.api_client import NoAuthWarning

from tacticscopilot.data import get_events, get_frames, join_event_frames, list_supported_matches
from tacticscopilot.selection import (
    FIFTY, OUTCOMES, PASS_OUTCOMES, PASS_TYPES, PATTERNS, SHOT_TYPES, TYPES,
    discover_semantic_candidates, summarize_discovery,
)
from smoke_data import EXAMPLES, REFERENCES, REVISION, raw


def verify_enums(events):
    """Check actual nested mappings and keep absent/null/false states distinct."""
    counts = defaultdict(Counter)
    for e in events:
        pairs = [("type", e["type"], TYPES), ("play_pattern", e["play_pattern"], PATTERNS)]
        for obj, field, mapping in (
            ("pass", "type", PASS_TYPES), ("pass", "outcome", PASS_OUTCOMES),
            ("duel", "type", {10: "Aerial Lost", 11: "Tackle"}),
            ("duel", "outcome", OUTCOMES), ("interception", "outcome", OUTCOMES),
            ("50_50", "outcome", FIFTY), ("shot", "type", SHOT_TYPES),
            ("dribble", "outcome", {8: "Complete", 9: "Incomplete"}),
            ("ball_receipt", "outcome", {9: "Incomplete"}),
        ):
            if obj in e and field in e[obj]:
                pairs.append((obj + "." + field, e[obj][field], mapping))
        for label, value, mapping in pairs:
            if label == "type" and value["id"] not in mapping:
                continue  # Unused event types are not semantic selector enums.
            assert type(value["id"]) is int and mapping[value["id"]] == value["name"], (label, value)
            counts[label][str(value["id"]) + "=" + value["name"]] += 1
        for obj, key, typ in (("ball_recovery", "recovery_failure", 2),
                              ("ball_recovery", "offensive", 2),
                              ("foul_committed", "advantage", 22), ("foul_won", "advantage", 21)):
            if e["type"]["id"] == typ:
                v = e.get(obj, {}).get(key, "ABSENT")
                assert v == "ABSENT" or type(v) is bool, (obj, key, v)
                counts[obj + "." + key][str(v)] += 1
    return {k: dict(sorted(v.items())) for k, v in sorted(counts.items())}


def main():
    print(json.dumps({"python": platform.python_version(), "packages": {
        p: version(p) for p in ("statsbombpy", "pytest", "requests", "requests-cache", "pandas", "numpy")},
        "dataset_revision": REVISION}, sort_keys=True))
    matches = {m["match_id"]: m for m in list_supported_matches()}
    pinned_matches = {m["match_id"]: m for m in raw("matches/43/106.json")}
    for mid, reference_counts in REFERENCES.items():
        assert matches[mid] == pinned_matches[mid]
        events, frames = get_events(mid), get_frames(mid)
        hashes = {}
        for records, path in ((events, f"events/{mid}.json"), (frames, f"three-sixty/{mid}.json")):
            source = raw(path)
            assert records == [dict(r, match_id=mid) for r in source], path
            # Hash exact canonical JSON semantics (not upstream whitespace bytes).
            hashes[path] = hashlib.sha256(json.dumps(source, sort_keys=True, separators=(",", ":"),
                                                     ensure_ascii=False).encode()).hexdigest()
        assert (len(events), len(frames)) == reference_counts
        joined = join_event_frames(mid, events, frames)
        by_id = {r["event"]["id"]: r for r in joined}
        for uuid, (index, stamp, available) in EXAMPLES[mid].items():
            assert (by_id[uuid]["event"]["index"], by_id[uuid]["event"]["timestamp"],
                    by_id[uuid]["frame"] is not None) == (index, stamp, available)
        before = deepcopy(events)
        result = discover_semantic_candidates(matches[mid], events)
        assert events == before
        assert discover_semantic_candidates(matches[mid], events) == result
        rows = result["ledger"]
        for row in rows:
            if row.get("T1"):
                ts = [row[k] for k in ("T0", "T1", "T2")]
                assert len({e["id"] for e in ts}) == 3
                assert len({e["period"] for e in ts}) == 1
                assert ts[0]["index"] < ts[1]["index"] < ts[2]["index"]
            for key in ("trigger", "gain", "previous_control", "loss_action", "confirmation", "T0", "T1", "T2"):
                if row.get(key):
                    assert row[key] == by_id[row[key]["id"]]["event"]
        triplets = [r for r in rows if r.get("T1")]
        explicit = [r for r in rows if r.get("potential_gain")]
        summary = summarize_discovery(result)
        summary["explicit_gain_statuses"] = dict(Counter(
            "CONFIRMED" if r["anchor_confirmed"] else "REJECT" if any(
                x.startswith("REJECT_") for x in r["reasons"]) else "REVIEW"
            for r in explicit))
        summary["unique_confirmed_candidate_ids"] = len({r["candidate_id"] for r in rows if r["anchor_confirmed"]})
        summary["distinct_confirmed_possessions"] = len({(r["B"], r["P_B"]) for r in rows if r["anchor_confirmed"]})
        summary["triplets_with_three_frames_availability_only"] = sum(
            all(by_id[r[k]["id"]]["frame"] is not None for k in ("T0", "T1", "T2")) for r in triplets)
        summary["triplets_with_missing_intermediate_frames"] = sum(any(
            by_id[e["id"]]["frame"] is None for e in r["observations"]
            if r["T0"]["index"] < e["index"] < r["T2"]["index"]) for r in triplets)
        indices = {593, 594} if mid == 3869685 else {663, 2864, 2865}
        examples = [{"trigger_index": r["trigger"]["index"], "route": r["route"],
                     "gain_index": r["gain"]["index"] if r.get("gain") else None,
                     "panels": [r[k]["index"] if r.get(k) else None for k in ("T0", "T1", "T2")],
                     "reasons": r["reasons"], "status": r["semantic_status"]}
                    for r in rows if r.get("trigger", {}).get("index") in indices]
        regressions = [{"previous_index": a["index"], "index": b["index"],
                        "previous_timestamp": a["timestamp"], "timestamp": b["timestamp"]}
                       for a, b in zip(events, events[1:])
                       if a["period"] == b["period"] and b["timestamp"] < a["timestamp"]]
        print(json.dumps({"match_id": mid, "events": len(events), "frames": len(frames),
                          "missing_frames": sum(r["frame"] is None for r in joined),
                          "source_hashes_canonical_sha256": hashes, "source_enums": verify_enums(events),
                          "timestamp_regressions": regressions,
                          "summary": summary, "step_1_1_trigger_examples": examples}, sort_keys=True))
    # Read-only scope check of the documented missing-middle counterexample.
    playoff_events = get_events(3869684)
    playoff_frames = get_frames(3869684)
    joined = {r["event"]["index"]: r for r in join_event_frames(3869684, playoff_events, playoff_frames)}
    expected = {2634: ("631b2d1e-7a2f-4dea-84c0-89bad4c26ab0", True),
                2637: ("5b67f5b4-bf07-48dd-a663-d812131b0c6f", False),
                2638: ("bb2e585b-1475-4010-8798-c2d3d7d1b5cd", True)}
    for i, (uid, available) in expected.items():
        assert joined[i]["event"]["id"] == uid and (joined[i]["frame"] is not None) == available
    assert discover_semantic_candidates(matches[3869684], playoff_events)["ledger"][0]["reasons"] == ["REJECT_SCOPE"]
    print(json.dumps({"missing_middle_counterexample": "3869684:119", "scope": "REJECT_SCOPE",
                      "indices": {i: {"uuid": uid, "frame_present": flag} for i, (uid, flag) in expected.items()}}, sort_keys=True))
    print("PASS: both matches; pinned source equality, enums, cited UUIDs, deterministic discovery and source preservation")


if __name__ == "__main__":
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=NoAuthWarning)
        main()
