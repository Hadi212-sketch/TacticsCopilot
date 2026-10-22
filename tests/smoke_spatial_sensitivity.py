r"""Step 1.7 counterfactual only; never changes strict screening or source data.

Run from repository with PYTHONPATH=src:
.venv\Scripts\python.exe -u tests/smoke_spatial_sensitivity.py
Use --offline-only for the separate synthetic policy checks (no downloads).
Do not use Python -O: verification uses assertions, like the existing runners.
"""

from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import subprocess
import sys

from tacticscopilot.spatial import NOT_EVALUATED
from smoke_knockout_semantics import fingerprint
from smoke_spatial import main as strict_main

BASELINE = "01fe52bffe392130ed3ca2624b25de4fc1489640"
POLICY = "PANEL_LOCAL_SENSITIVITY_v0.1"
# Drop diagnostic instances, never entire reason categories: REJECT_GEOMETRY
# also describes independent per-panel failures, which must remain blocking.
OMITTED_CHECKS = {
    "common_coverage": "REJECT_COMPARABILITY",
    "shared_defender_count": "REJECT_COMPARABILITY",
    "defender_count_ratio": "REJECT_COMPARABILITY",
    "shared_defender_degeneracy": "REJECT_GEOMETRY",
}
PANEL_GATES = {"structure", "actor", "coordinates", "visibility", "keepers",
               "event_coordinates", "player_coordinates", "actor_position",
               "defenders", "geometry", "local_coverage"}
REASON_LEGEND = {"C": "REJECT_COMPARABILITY", "G": "REJECT_GEOMETRY",
                 "L": "REJECT_LOCAL_COVERAGE", "Q": "REVIEW_COORDINATES",
                 "M": "REVIEW_MANUAL_PLACEMENT", "I": "GAP_INTERMEDIATE"}


def panel_local_policy(strict):
    """Independently classify unchanged strict diagnostics for a different task.

    Only four exact check/reason pairs with no panel attribution are omitted.
    Unknown diagnostics stay active. No geometric recomputation, retries,
    threshold changes, source repair or promotion of unresolved reviews occurs.
    """
    assert set(strict["reasons"]) == {i["reason"] for i in strict["issues"]}
    retained, omitted = [], []
    for issue in strict["issues"]:
        target = (omitted if issue["check"] in OMITTED_CHECKS
                  and issue["reason"] == OMITTED_CHECKS[issue["check"]]
                  and issue["panel"] is None else retained)
        target.append(deepcopy(issue))
    reasons = sorted({i["reason"] for i in retained})
    status = ("PL_REJECT" if any(c.startswith("REJECT_") for c in reasons) else
              "PL_REVIEW" if any(c.startswith("REVIEW_") for c in reasons) else "PL_PASS")
    if status == "PL_PASS":
        # Fail closed if an unavailable/failed panel gate lacks a blocking issue.
        assert set(strict["panels"]) == {"T0", "T1", "T2"}
        for panel in strict["panels"].values():
            assert panel["frame_available"] is True
            assert set(panel["gates"]) == PANEL_GATES
            assert all(value is True or (name == "actor_position" and value == NOT_EVALUATED)
                       for name, value in panel["gates"].items()), "Unevaluated/failed local gate"
    return {"policy": POLICY, "candidate_id": strict["candidate_id"], "status": status,
            "reasons": reasons, "retained_issues": retained, "omitted_issues": omitted,
            "cross_panel_cohort_comparison": False}


def policy_self_checks():
    """Small synthetic diagnostics, not football annotations or raw fixtures."""
    panel = {"frame_available": True, "gates": dict.fromkeys(PANEL_GATES, True)}
    base = {"candidate_id": "synthetic-policy-case", "reasons": [], "issues": [],
            "panels": {k: deepcopy(panel) for k in ("T0", "T1", "T2")}}
    cases = [([(check, reason, None)], "PL_PASS") for check, reason in OMITTED_CHECKS.items()]
    cases += [([("shared_defender_degeneracy", "REJECT_GEOMETRY", None),
                ("defender_degeneracy", "REJECT_GEOMETRY", "T0")], "PL_REJECT"),
              ([("common_region_operation", "REJECT_GEOMETRY", None)], "PL_REJECT"),
              ([("local_coverage", "REJECT_LOCAL_COVERAGE", "T0"),
                ("outside_camera_polygon", "REVIEW_MANUAL_PLACEMENT", "T1")], "PL_REJECT"),
              ([("intermediate_frame", "GAP_INTERMEDIATE", None)], "PL_PASS"),
              ([("selected_frame", "REJECT_FRAME_MISSING", "T1")], "PL_REJECT"),
              ([("common_coverage", "REVIEW_SOURCE", "T0")], "PL_REVIEW")]
    cases += [([(check, reason, "T0")], "PL_REVIEW") for check, reason in (
        ("actor_correspondence", "REVIEW_ACTOR"), ("player_pitch_bounds", "REVIEW_COORDINATES"),
        ("outside_camera_polygon", "REVIEW_MANUAL_PLACEMENT"),
        ("exact_reused_observation", "REVIEW_REUSED_FRAME"))]
    for issues, expected in cases:
        source = deepcopy(base)
        source["issues"] = [{"check": c, "reason": r, "panel": p} for c, r, p in issues]
        source["reasons"] = sorted({r for _, r, _ in issues})
        if expected == "PL_REJECT":
            source["panels"]["T1"]["gates"]["geometry"] = NOT_EVALUATED
        before = deepcopy(source)
        result = panel_local_policy(source)
        assert result["status"] == expected and source == before
        assert panel_local_policy(source) == result
        result["retained_issues"].clear()
        assert source == before  # no aliasing back into strict diagnostics
    optional = deepcopy(base)
    optional["panels"]["T0"]["gates"]["actor_position"] = NOT_EVALUATED
    assert panel_local_policy(optional)["status"] == "PL_PASS"
    unavailable = deepcopy(base)
    unavailable["panels"]["T0"]["gates"]["visibility"] = NOT_EVALUATED
    try:
        panel_local_policy(unavailable)
    except AssertionError:
        pass
    else:
        raise AssertionError("Unavailable required gate was promoted")
    return len(cases) + 2


def baseline_reference():
    """Read case/match references from the preserved Step 1.6 measured report."""
    cases, matches = {}, {}
    for line in Path("docs/spatial_screening.md").read_text(encoding="utf8").splitlines():
        if not line.startswith("| 386"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) == 7 and ":" in cells[0]:
            cases[cells[0]] = cells
        elif len(cells) == 10:
            matches[int(cells[0].split()[0])] = cells
    assert len(cases) == 29 and len(matches) == 15
    return cases, matches


def reproduce_strict():
    """Execute the existing online runner, including its raw equality checks."""
    for path in subprocess.check_output(["git", "ls-tree", "-r", "--name-only", BASELINE], text=True).splitlines():
        assert Path(path).read_bytes().replace(b"\r\n", b"\n") == subprocess.check_output(
            ["git", "show", BASELINE + ":" + path]), ("Verified baseline changed", path)
    capture = io.StringIO()
    with redirect_stdout(capture):
        strict_main()  # original 15-match discovery/pilots/source/mutation checks
    lines = capture.getvalue().splitlines()
    assert lines[-1].startswith("PASS: all 15 baselines")
    records = [json.loads(line) for line in lines if line.startswith("{")]
    screens = [r["screen"] for r in records if "screen" in r]
    matches = [r for r in records if "stage" in r]
    totals = records[-1]["totals"]
    expected_cases, expected_matches = baseline_reference()
    assert {s["candidate_id"] for s in screens} == set(expected_cases)
    assert len(screens) == 29 and len(matches) == 15
    assert totals["statuses"] == {"PASS_SCREEN": 4, "REJECT": 24, "REVIEW": 1}
    for s in screens:
        ref = expected_cases[s["candidate_id"]]
        assert s["status"] == {"P": "PASS_SCREEN", "R": "REJECT", "V": "REVIEW"}[ref[2]]
        assert [int(i) for i in ref[1].split("/")] == [p["index"] for p in s["panels"].values()]
        assert f"{s['common']['coverage_fraction']:.6f}" == ref[3]
        assert ref[4] == "/".join(str(p["defender_count"]) for p in s["panels"].values())
        assert ref[5] == "/".join(map(str, s["common"]["shared_defender_counts"]))
        assert set(s["reasons"]) == ({REASON_LEGEND[c] for c in ref[6].split(",")} if ref[6] != "-" else set())
    for match in matches:
        ref = expected_matches[match["match_id"]]
        assert ref[0] == f"{match['match_id']} {match['teams']}"
        counts = match["spatial_statuses"]
        assert list(map(int, ref[2:])) == [match[k] for k in (
            "events", "frames", "semantic_candidates", "complete_frames", "screened_nonpilot")] + [
                counts.get(k, 0) for k in ("PASS_SCREEN", "REJECT", "REVIEW")]
    return records[0], screens, matches, totals


def main():
    checks = policy_self_checks()
    print(json.dumps({"policy_self_checks_passed": checks, "policy": POLICY}), flush=True)
    if sys.argv[1:] == ["--offline-only"]:
        return
    assert not sys.argv[1:], "Only --offline-only is supported"
    header, screens, matches, strict_totals = reproduce_strict()
    print(json.dumps({"strict_baseline_reproduced": True, "baseline_commit": BASELINE,
        "source_environment": header, "strict_totals": strict_totals,
        "omitted_checks": OMITTED_CHECKS}, sort_keys=True), flush=True)
    before = fingerprint(screens)
    alternatives = [panel_local_policy(s) for s in screens]
    assert [panel_local_policy(s) for s in screens] == alternatives
    assert fingerprint(screens) == before
    transitions = Counter((s["status"], a["status"]) for s, a in zip(screens, alternatives))
    for s, a in zip(screens, alternatives):
        assert all(i in s["issues"] for i in a["omitted_issues"] + a["retained_issues"])
        assert len(a["omitted_issues"]) + len(a["retained_issues"]) == len(s["issues"])
        assert {c for c in s["reasons"] if c.startswith("REVIEW_")} <= set(a["reasons"])
        if s["status"] == "PASS_SCREEN":
            assert a["status"] == "PL_PASS"
        print(json.dumps({"strict": s, "panel_local": a}, sort_keys=True, allow_nan=False), flush=True)
    for match in matches:
        local = Counter(a["status"] for a, s in zip(alternatives, screens) if s["match_id"] == match["match_id"])
        assert sum(local.values()) == match["screened_nonpilot"]
        print(json.dumps({"match": match, "panel_local_statuses": dict(sorted(local.items()))}, sort_keys=True), flush=True)
    counts = Counter(a["status"] for a in alternatives)
    recovered = [(s, a) for s, a in zip(screens, alternatives) if s["status"] == "REJECT" and a["status"] == "PL_PASS"]
    assert sum(counts.values()) == 29
    result = {"policy": POLICY, "cases": 29, "strict": strict_totals["statuses"],
              "panel_local": dict(sorted(counts.items())), "new_passes": len(recovered),
              "new_passes_also_failing_original_count_ratio": sum(any(i["check"] == "defender_count_ratio"
                    for i in a["omitted_issues"]) for _, a in recovered),
              "retained_reasons": dict(sorted(Counter(c for a in alternatives for c in a["reasons"]).items())),
              "transition_counts": {s + " -> " + a: n for (s, a), n in sorted(transitions.items())},
              "nonhard_rejected_upper_bound": counts["PL_PASS"] + counts["PL_REVIEW"],
              "semantic_ceiling": 29, "strict_diagnostic_sha256": before}
    print(json.dumps({"sensitivity_totals": result}, sort_keys=True), flush=True)
    print("PASS: strict baseline reproduced; same 29 cases; separate deterministic panel-local sensitivity; no benchmark freeze", flush=True)


if __name__ == "__main__":
    import warnings
    from statsbombpy.api_client import NoAuthWarning
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=NoAuthWarning)
        main()
