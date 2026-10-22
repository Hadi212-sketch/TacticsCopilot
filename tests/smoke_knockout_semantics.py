r"""Online Step 1.5 measurement using the unchanged Step 1.4 selector.

Run with PYTHONPATH=src: .venv\Scripts\python.exe -u tests/smoke_knockout_semantics.py
Prints derived counts, source fingerprints and references; never raw ledgers.
Any retrieval, source, baseline or reconciliation failure exits unsuccessfully.
"""

from collections import Counter
from importlib.metadata import version
import hashlib
import json
from pathlib import Path
import platform
import warnings

from statsbombpy.api_client import NoAuthWarning

from tacticscopilot import data, selection
from tacticscopilot.data import list_supported_matches, get_events, get_frames
from tacticscopilot.selection import discover_semantic_candidates, summarize_discovery
from smoke_data import REVISION, raw

BASELINE = "cd5543067fb314b608b7a473d4472a2819b18bc8"
STAGES = {33: "Round of 16", 11: "Quarter-finals", 15: "Semi-finals", 26: "Final"}
# Source references identified before running this inventory, never chosen by yield.
# The suspect receipt/adjacent recovery implicated two possession contexts; both
# are conservatively excluded for this diagnostic audit, without asserting a gain.
PILOTS = {
    3869685: [
        ("final transition", "edc5ee78-9e1e-48e0-9777-36ea070ae49e", 779, 27),
        ("proposal goal illustration", "ef86f4d9-7acd-4ed0-a5ec-9129079e8fbe", 779, 52),
    ],
    3869519: [
        ("semifinal transition", "5a73190c-6e4f-47fd-a9f2-28e278609ea7", 779, 119),
        ("suspect receipt context", "e0fa9a26-b5d0-44f3-8437-a1957df501e0", 779, 26),
        ("adjacent recovery context", "8338d265-a43a-487e-9067-74f4d0819542", 785, 27),
    ],
}
# Independent Step 1.4 report references, used only as regression assertions.
REFERENCES = {
    3869685: {
        "events": 4407, "frames": 3683,
        "summary": {"ledger_records": 886, "potential_gain_anchors": 396,
            "potential_gain_anchors_in_scope": 396, "confirmed_anchors": 127,
            "review_needed_anchors": 563, "progression_candidates": 77,
            "terminal_candidates": 23, "chronological_triplets": 18,
            "statuses": {"REJECT": 300, "REVIEW": 568, "SUPPRESSED": 10, "SEMANTIC_CANDIDATE": 8},
            "reasons": {"DUPLICATE_POSSESSION": 71, "OVERLAPPING_SEQUENCE": 13,
                "REJECT_NO_GAIN": 103, "REJECT_NO_PROGRESS": 46, "REJECT_NO_TERMINAL": 99,
                "REJECT_NO_TRIPLET": 5, "REJECT_RESTART": 78, "REJECT_SCOPE": 15,
                "REVIEW_ANCHOR": 611, "REVIEW_CONTINUITY": 135, "REVIEW_SOURCE": 36}},
    },
    3869519: {
        "events": 3806, "frames": 3127,
        "summary": {"ledger_records": 608, "potential_gain_anchors": 255,
            "potential_gain_anchors_in_scope": 255, "confirmed_anchors": 111,
            "review_needed_anchors": 401, "progression_candidates": 68,
            "terminal_candidates": 8, "chronological_triplets": 5,
            "statuses": {"REJECT": 198, "REVIEW": 405, "SUPPRESSED": 2, "SEMANTIC_CANDIDATE": 3},
            "reasons": {"DUPLICATE_POSSESSION": 65, "OVERLAPPING_SEQUENCE": 4,
                "REJECT_NO_GAIN": 57, "REJECT_NO_PROGRESS": 42, "REJECT_NO_TERMINAL": 99,
                "REJECT_NO_TRIPLET": 3, "REJECT_RESTART": 39,
                "REVIEW_ANCHOR": 410, "REVIEW_CONTINUITY": 76, "REVIEW_SOURCE": 28}},
    },
}


def fingerprint(value):
    """SHA-256 of canonical JSON semantics, matching Step 1.4's convention."""
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False).encode()).hexdigest()


def pilot_footprint(mid, by_id, ledger):
    """Measurement-only whole-possession/overlap closure; never modify rows."""
    seeds = set()
    for _, uid, team, possession in PILOTS.get(mid, []):
        e = by_id[uid]
        assert (e["possession_team"]["id"], e["possession"]) == (team, possession)
        seeds.add((team, possession))
    excluded, clusters = set(seeds), set()
    while True:
        previous = excluded.copy(), clusters.copy()
        clusters.update(r["overlap_cluster"] for r in ledger
                        if (r.get("B"), r.get("P_B")) in excluded and r.get("overlap_cluster"))
        excluded.update((r["B"], r["P_B"]) for r in ledger
                        if r.get("overlap_cluster") in clusters and r.get("P_B") is not None)
        if previous == (excluded, clusters):
            return seeds, excluded, clusters


def measure(match):
    mid = match["match_id"]
    events, frames = get_events(mid), get_frames(mid)
    hashes = {}
    for records, path, key in ((events, f"events/{mid}.json", "id"),
                               (frames, f"three-sixty/{mid}.json", "event_uuid")):
        source = raw(path)
        assert len({r[key] for r in source}) == len(source), (mid, "duplicate raw IDs", key)
        assert records == [dict(r, match_id=mid) for r in source], (mid, "pinned source mismatch", path)
        hashes[path] = fingerprint(source)
    by_id = {e["id"]: e for e in events}
    frame_ids = {f["event_uuid"] for f in frames}
    assert len(by_id) == len(events) and len(frame_ids) == len(frames)
    assert frame_ids <= by_id.keys(), (mid, "orphan frame UUID")
    before = fingerprint([match, events, frames])
    result = discover_semantic_candidates(match, events)
    assert fingerprint([match, events, frames]) == before, (mid, "source mutated")
    assert result["selector_version"] == "0.1-semantic.1"
    assert result["parameters"] == selection.PARAMETERS
    ledger = result["ledger"]
    summary = summarize_discovery(result)
    assert sum(summary["statuses"].values()) == summary["ledger_records"] == len(ledger)
    if mid in REFERENCES:
        ref = REFERENCES[mid]
        assert (len(events), len(frames)) == (ref["events"], ref["frames"])
        assert summary == ref["summary"], (mid, "Step 1.4 baseline mismatch", summary)
    candidates = [r for r in ledger if r["semantic_status"] == "SEMANTIC_CANDIDATE"]
    assert len({r["candidate_id"] for r in candidates}) == len(candidates)
    assert len({(r["B"], r["P_B"]) for r in candidates}) == len(candidates)
    seed_possessions, pilot_possessions, pilot_clusters = pilot_footprint(mid, by_id, ledger)
    inventory = []
    for r in candidates:
        panels = [r[k] for k in ("T0", "T1", "T2")]
        ids = [e["id"] for e in panels]
        assert len(set(ids)) == 3 and all(by_id[e["id"]] == e for e in panels)
        assert len({e["period"] for e in panels}) == 1 and panels[0]["period"] in {1, 2, 3, 4}
        assert panels[0]["index"] < panels[1]["index"] < panels[2]["index"]
        assert panels[0]["timestamp"] < panels[1]["timestamp"] < panels[2]["timestamp"]
        present = [uid in frame_ids for uid in ids]
        pilot = ((r["B"], r["P_B"]) in pilot_possessions
                 or r.get("overlap_cluster") in pilot_clusters)
        inventory.append({"candidate_id": r["candidate_id"], "B": r["B"], "P_B": r["P_B"],
                          "panel_uuids": ids, "frame_present": present, "pilot_excluded": pilot})
    complete = [r for r in inventory if all(r["frame_present"])]
    missing = [r for r in inventory if not all(r["frame_present"])]
    assert len(complete) + len(missing) == len(candidates)
    regressions = [{"previous_index": a["index"], "index": b["index"], "period": b["period"],
                    "previous_timestamp": a["timestamp"], "timestamp": b["timestamp"]}
                   for a, b in zip(events, events[1:])
                   if a["period"] == b["period"] and b["timestamp"] < a["timestamp"]]
    confirmed = [r for r in ledger if r["anchor_confirmed"]]
    return {"match_id": mid, "teams": match["home_team"]["home_team_name"] + " - " + match["away_team"]["away_team_name"],
            "stage": match["competition_stage"]["name"], "events": len(events), "frames": len(frames),
            "events_without_frames": len(events) - len(frames), "summary": summary,
            "unique_confirmed_gain_ids": len({r["candidate_id"] for r in confirmed}),
            "unique_confirmed_possessions": len({(r["B"], r["P_B"]) for r in confirmed}),
            "semantic_candidates": len(candidates), "unique_candidate_possessions": len(candidates),
            "complete_frames": len(complete), "missing_frames": len(missing),
            "pilot_candidate_exclusions": sum(r["pilot_excluded"] for r in inventory),
            "pilot_complete_exclusions": sum(r["pilot_excluded"] for r in complete),
            "nonpilot_candidates": sum(not r["pilot_excluded"] for r in inventory),
            "nonpilot_complete": sum(not r["pilot_excluded"] for r in complete),
            "pilot_seed_possessions": sorted(seed_possessions), "pilot_closure_possessions": sorted(pilot_possessions),
            "pilot_clusters": sorted(pilot_clusters), "candidate_references": inventory,
            "timestamp_regressions": regressions, "source_hashes_canonical_sha256": hashes,
            "baseline_reproduced": mid in REFERENCES}


def main():
    matches = list_supported_matches()
    pinned = raw("matches/43/106.json")
    assert matches == pinned, "Match inventory differs from pinned revision"
    assert len({m["match_id"] for m in matches}) == len(matches) == 64
    eligible = sorted([m for m in matches if m["competition_stage"]["id"] in STAGES],
                      key=lambda m: m["match_id"])
    assert Counter(m["competition_stage"]["id"] for m in eligible) == {33: 8, 11: 4, 15: 2, 26: 1}
    assert len(eligible) == 15 and 3869684 not in {m["match_id"] for m in eligible}
    for m in eligible:
        assert m["competition"]["competition_id"] == 43 and m["season"]["season_id"] == 106
        assert m["competition_stage"]["name"] == STAGES[m["competition_stage"]["id"]]
    print(json.dumps({"dataset_revision": REVISION, "baseline_commit": BASELINE,
        "selector_version": selection.VERSION, "parameters": selection.PARAMETERS,
        "python": platform.python_version(), "packages": {p: version(p) for p in
            ("statsbombpy", "pytest", "requests", "requests-cache", "pandas", "numpy")},
        "code_sha256": {"selector": hashlib.sha256(Path(selection.__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
                        "data_interface": hashlib.sha256(Path(data.__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()},
        "eligible_match_ids": [m["match_id"] for m in eligible]}, sort_keys=True), flush=True)
    measured = []
    for m in eligible:
        try:
            row = measure(m)
        except Exception as exc:
            print(json.dumps({"FAIL_match_id": m["match_id"], "error_type": type(exc).__name__,
                              "message": str(exc)}, sort_keys=True), flush=True)
            raise  # Never invent a successful zero-count match or silently fix baseline code.
        measured.append(row)
        print(json.dumps(row, sort_keys=True), flush=True)
    counts = ("events", "frames", "events_without_frames", "unique_confirmed_gain_ids",
              "unique_confirmed_possessions", "semantic_candidates", "unique_candidate_possessions",
              "complete_frames", "missing_frames", "pilot_candidate_exclusions", "pilot_complete_exclusions",
              "nonpilot_candidates", "nonpilot_complete")
    totals = {k: sum(m[k] for m in measured) for k in counts}
    totals["matches"] = len(measured)
    for key in ("ledger_records", "confirmed_anchors", "chronological_triplets"):
        totals[key] = sum(m["summary"][key] for m in measured)
    for key in ("statuses", "reasons"):
        c = Counter()
        for m in measured:
            c.update(m["summary"][key])
        totals[key] = dict(sorted(c.items()))
    totals["timestamp_regressions"] = sum(len(m["timestamp_regressions"]) for m in measured)
    totals["retrieval_failures"] = 0  # Reached only after every retrieval/source assertion succeeds.
    assert totals["matches"] == 15
    assert totals["complete_frames"] + totals["missing_frames"] == totals["semantic_candidates"]
    assert totals["nonpilot_candidates"] + totals["pilot_candidate_exclusions"] == totals["semantic_candidates"]
    assert totals["nonpilot_complete"] + totals["pilot_complete_exclusions"] == totals["complete_frames"]
    assert totals["semantic_candidates"] == totals["unique_candidate_possessions"]
    assert totals["semantic_candidates"] == totals["statuses"].get("SEMANTIC_CANDIDATE", 0)
    assert sum(totals["statuses"].values()) == totals["ledger_records"]
    assert {m["match_id"] for m in measured if m["baseline_reproduced"]} == set(REFERENCES)
    print(json.dumps({"totals": totals, "at_least_30_nonpilot_complete": totals["nonpilot_complete"] >= 30}, sort_keys=True), flush=True)
    print("PASS: all 15 eligible matches; pinned inputs, unchanged selector, both baselines, UUID availability and reconciled totals", flush=True)


if __name__ == "__main__":
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=NoAuthWarning)
        main()
