r"""Online Step 1.6: reproduce all 15 matches and screen only the fixed 29 cases.

Run with PYTHONPATH=src: .venv\Scripts\python.exe -u tests/smoke_spatial.py
Output is derived diagnostics and UUID references, never source-bearing ledgers.
"""

from collections import Counter
from importlib.metadata import version
import json
from pathlib import Path
import platform
import subprocess
import warnings

import shapely
from statsbombpy.api_client import NoAuthWarning

from tacticscopilot.data import list_supported_matches, get_events, get_frames
from tacticscopilot.selection import discover_semantic_candidates, summarize_discovery
from tacticscopilot.spatial import screen_spatial_candidate, VERSION, PARAMETERS
from smoke_data import REVISION, raw
from smoke_knockout_semantics import STAGES, REFERENCES, fingerprint, pilot_footprint

BASELINE = "c7300edfb455bbf7b3853618e2523634ea084785"
BASELINE_FILES = ("src/tacticscopilot/selection.py", "src/tacticscopilot/data/__init__.py",
                  "tests/smoke_knockout_semantics.py", "docs/knockout_semantic_yield.md",
                  "docs/transition_selection_protocol.md")


def baseline_inventory():
    """Read verified reference counts, never use them to generate measurements."""
    result = {}
    for line in Path("docs/knockout_semantic_yield.md").read_text(encoding="utf8").splitlines():
        cells = [c.strip() for c in line.strip("|").split("|")]
        if line.startswith("| 386") and len(cells) == 9 and cells[1] in {"R16", "QF", "SF", "Final"}:
            mid, teams = cells[0].split(" ", 1)
            result[int(mid)] = (teams, tuple(map(int, cells[2:8])))
    assert len(result) == 15
    return result


def main():
    assert version("shapely") == "2.1.2"
    for path in BASELINE_FILES:
        expected = subprocess.check_output(["git", "show", BASELINE + ":" + path])
        assert Path(path).read_bytes().replace(b"\r\n", b"\n") == expected, ("Baseline file changed", path)
    references = baseline_inventory()
    matches = list_supported_matches()
    assert matches == raw("matches/43/106.json")
    eligible = sorted([m for m in matches if m["competition_stage"]["id"] in STAGES], key=lambda m: m["match_id"])
    assert len(eligible) == 15 and {m["match_id"] for m in eligible} == set(references)
    assert Counter(m["competition_stage"]["id"] for m in eligible) == {33: 8, 11: 4, 15: 2, 26: 1}
    print(json.dumps({"dataset_revision": REVISION, "baseline_commit": BASELINE,
        "spatial_version": VERSION, "parameters": PARAMETERS, "python": platform.python_version(),
        "packages": {p: version(p) for p in ("shapely", "statsbombpy", "pytest", "requests", "numpy")},
        "geos": shapely.geos_version_string}, sort_keys=True), flush=True)
    matches_out, screens = [], []
    for match in eligible:
        mid = match["match_id"]
        try:
            assert match["competition"]["competition_id"] == 43 and match["season"]["season_id"] == 106
            assert match["competition_stage"]["name"] == STAGES[match["competition_stage"]["id"]]
            events, frames = get_events(mid), get_frames(mid)
            hashes = {}
            for records, path, key in ((events, f"events/{mid}.json", "id"),
                                       (frames, f"three-sixty/{mid}.json", "event_uuid")):
                source = raw(path)
                assert len({e[key] for e in source}) == len(source)
                assert records == [dict(e, match_id=mid) for e in source], (mid, "Pinned input mismatch", path)
                hashes[path] = fingerprint(source)
            frame_ids = {f["event_uuid"] for f in frames}
            event_ids = {e["id"] for e in events}
            assert len(frame_ids) == len(frames) and len(event_ids) == len(events) and frame_ids <= event_ids
            before = fingerprint([match, events, frames])
            discovery = discover_semantic_candidates(match, events)
            summary = summarize_discovery(discovery)
            if mid in REFERENCES:
                assert summary == REFERENCES[mid]["summary"]
            candidates = [r for r in discovery["ledger"] if r["semantic_status"] == "SEMANTIC_CANDIDATE"]
            assert len({r["candidate_id"] for r in candidates}) == len({(r["B"], r["P_B"]) for r in candidates}) == len(candidates)
            complete = [r for r in candidates if all(r[k]["id"] in frame_ids for k in ("T0", "T1", "T2"))]
            _, pilot_positions, pilot_clusters = pilot_footprint(mid, {e["id"]: e for e in events}, discovery["ledger"])
            selected = [r for r in complete if (r["B"], r["P_B"]) not in pilot_positions
                        and r.get("overlap_cluster") not in pilot_clusters]
            teams = match["home_team"]["home_team_name"] + " - " + match["away_team"]["away_team_name"]
            actual = (len(events), len(frames), summary["confirmed_anchors"], len(candidates), len(complete), len(candidates) - len(complete))
            assert (teams, actual) == references[mid], (mid, "Step 1.5 per-match mismatch", actual)
            counts = Counter()
            for candidate in selected:
                saved = fingerprint(candidate)
                screen = screen_spatial_candidate(mid, candidate, events, frames)
                assert fingerprint(candidate) == saved
                assert screen_spatial_candidate(mid, candidate, events, frames) == screen
                assert set(screen["reasons"]) == {i["reason"] for i in screen["issues"]}
                for panel in screen["panels"].values():
                    assert panel["frame_available"] and panel["event_uuid"] in frame_ids
                # A data contract/source identity failure is not silently handled as attrition.
                assert not any(i["check"] in {"source_integrity", "duplicate_uuid", "orphan_frame",
                    "evidence_source_mismatch", "panel_source_mismatch", "candidate_identity"} for i in screen["issues"])
                counts[screen["status"]] += 1
                screens.append(screen)
                print(json.dumps({"screen": screen}, sort_keys=True, allow_nan=False), flush=True)
            assert fingerprint([match, events, frames]) == before, (mid, "Input mutation")
            assert sum(counts.values()) == len(selected)
            row = {"match_id": mid, "teams": teams, "stage": match["competition_stage"]["name"],
                   "events": len(events), "frames": len(frames), "semantic_candidates": len(candidates),
                   "complete_frames": len(complete), "screened_nonpilot": len(selected),
                   "spatial_statuses": dict(sorted(counts.items())), "source_hashes": hashes,
                   "all_step_1_5_per_match_counts_reproduced": True}
            matches_out.append(row)
            print(json.dumps(row, sort_keys=True), flush=True)
        except Exception as exc:
            print(json.dumps({"FAIL_match_id": mid, "error_type": type(exc).__name__, "message": str(exc)}), flush=True)
            raise
    totals = {k: sum(r[k] for r in matches_out) for k in
              ("events", "frames", "semantic_candidates", "complete_frames", "screened_nonpilot")}
    statuses = Counter(s["status"] for s in screens)
    reasons = Counter(code for s in screens for code in s["reasons"])
    assert len(matches_out) == 15 and (totals["events"], totals["frames"], totals["semantic_candidates"],
                                    totals["complete_frames"], totals["screened_nonpilot"]) == (59869, 51413, 44, 31, 29)
    assert len(screens) == len({s["candidate_id"] for s in screens}) == sum(statuses.values()) == 29
    assert all(not any(c.startswith(("REJECT_", "REVIEW_")) for c in s["reasons"])
               for s in screens if s["status"] == "PASS_SCREEN")
    result = {"matches": 15, **totals, "statuses": dict(sorted(statuses.items())),
              "reasons": dict(sorted(reasons.items())), "currently_machine_eligible": statuses["PASS_SCREEN"],
              "optimistic_nonhard_rejected_upper_bound": statuses["PASS_SCREEN"] + statuses["REVIEW"],
              "retrieval_failures": 0}
    print(json.dumps({"totals": result}, sort_keys=True), flush=True)
    print("PASS: all 15 baselines, exact 44/31/29 pool, all 29 spatial screens, evidence and immutable inputs", flush=True)


if __name__ == "__main__":
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=NoAuthWarning)
        main()
