r"""Pinned 15-match MCP audit; derived logs only, no images/coordinates saved.

PYTHONPATH=src .venv\Scripts\python.exe -u tests/smoke_mcp.py
Real SDK Client sessions, unchanged algorithms, one resident match at a time.
"""

from collections import Counter
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
import math
from pathlib import Path
import platform
import subprocess
from unittest.mock import patch

import anyio
from matplotlib.image import imread
from mcp import Client

from tacticscopilot import mcp_tools as tools
from tacticscopilot.mcp_server import create_server, SCHEMAS
from smoke_data import REFERENCES as PILOT_MATCH_COUNTS
from smoke_knockout_semantics import pilot_footprint, fingerprint, REFERENCES
from smoke_metrics import camera_covers, independent_hull_area
from smoke_spatial import baseline_inventory
from smoke_spatial_sensitivity import panel_local_policy, baseline_reference, policy_self_checks
from smoke_storyboard import verify_figure, EXAMPLES
from test_mcp_tools import safe_result

BASELINE = "4b5cf9b92270695fb21deeb22cc5b9a4103c21fb"


def unchanged_baseline():
    for p in subprocess.check_output(["git", "ls-tree", "-r", "--name-only", BASELINE], text=True).splitlines():
        original = subprocess.check_output(["git", "show", BASELINE + ":" + p])
        expected = original + b"mcp==2.3.0\n" if p == "requirements.txt" else original
        assert Path(p).read_bytes().replace(b"\r\n", b"\n") == expected, ("Baseline changed", p)
    assert policy_self_checks() == 16


async def main():
    unchanged_baseline()
    service = tools.FootballTools()
    screens, cohorts, metric_records = [], [], []
    totals = Counter(); issues = Counter(); rendered_cases = []
    reference = baseline_inventory(); fixed_cases, _ = baseline_reference()
    print(json.dumps({"baseline": BASELINE, "dataset_revision": tools.REVISION,
        "python": platform.python_version(), "packages": {p: version(p) for p in
        ("mcp", "mcp-types", "pydantic", "anyio", "jsonschema", "statsbombpy", "shapely", "matplotlib")}}, sort_keys=True), flush=True)
    async with Client(create_server(service), read_timeout_seconds=300) as client:
        async def call(name, args):
            response = await client.call_tool(name, args)
            result = safe_result(response)
            assert result["ok"], result
            totals["tool_calls"] += 1
            return result["result"]
        registered = await client.list_tools()
        assert {t.name for t in registered.tools} == set(SCHEMAS)
        matched = []
        offset = 0
        while True:
            page = await call("find_match", {"limit": 20, "offset": offset})
            matched += page["matches"]
            if page["next_offset"] is None: break
            offset = page["next_offset"]
        assert len(matched) == 64 and len({m["match_id"] for m in matched}) == 64
        matches = sorted([m for m in matched if m["stage"]["id"] in tools.selection.STAGES], key=lambda m: m["match_id"])
        assert len(matches) == 15 and {m["match_id"] for m in matches} == set(reference)
        for match in matches:
            mid = match["match_id"]
            found = await call("find_transition_events", {"match_id": mid, "limit": 20})
            assert found["next_offset"] is None
            entry = service._cache[mid]
            events, frames, discovery = entry["events"], entry["frames"], entry["discovery"]
            before = fingerprint((events, frames, discovery))
            if mid in REFERENCES: assert found["discovery_summary"] == REFERENCES[mid]["summary"]
            if mid in PILOT_MATCH_COUNTS: assert (len(events), len(frames)) == PILOT_MATCH_COUNTS[mid]
            candidates = list(entry["candidates"].values())
            assert [c["candidate_id"] for c in found["candidates"]] == list(entry["candidates"])
            complete = [c for c in candidates if all(c[k]["id"] in entry["by_frame"] for k in ("T0", "T1", "T2"))]
            _, pilot_positions, pilot_clusters = pilot_footprint(mid, entry["by_event"], discovery["ledger"])
            selected = [c for c in complete if (c["B"], c["P_B"]) not in pilot_positions
                        and c.get("overlap_cluster") not in pilot_clusters]
            actual = (len(events), len(frames), found["discovery_summary"]["confirmed_anchors"],
                      len(candidates), len(complete), len(candidates)-len(complete))
            teams = match["home_team"]["name"] + " - " + match["away_team"]["name"]
            assert (teams, actual) == reference[mid]
            for candidate in selected:
                strict = tools.spatial.screen_spatial_candidate(mid, candidate, events, frames)
                screens.append(strict); counts, flags = [], []
                views, metrics = [], []
                for label in ("T0", "T1", "T2"):
                    uid = candidate[label]["id"]; frame = entry["by_frame"][uid]
                    summary = await call("get_360_frame", {"match_id": mid, "event_uuid": uid})
                    metric = await call("compute_tactical_metrics", {"match_id": mid, "event_uuid": uid})
                    view = service._view(mid, uid)
                    assert summary["source"]["event_uuid"] == uid == metric["source"]["event_uuid"]
                    assert summary["source"]["match_id"] == mid == view.match_id
                    assert summary["observed_defending_outfield_count"] == strict["panels"][label]["defender_count"]
                    assert summary["excluded_count"] == len(view.excluded_rows)
                    raw_observed = [(i, p) for i, p in enumerate(frame["freeze_frame"])
                        if 0 <= p["location"][0] <= 120 and 0 <= p["location"][1] <= 80
                        and camera_covers(p["location"], frame["visible_area"])]
                    assert [i for i, _ in raw_observed] == [p.source_row_index for p in view.observed_players]
                    defenders = [p for _, p in raw_observed if not p["teammate"] and not p["keeper"]]
                    actor = next(p for _, p in raw_observed if p["actor"])
                    independent = {"observed_defending_outfield_count": len(defenders),
                        "nearest_observed_defender_distance": math.sqrt(min(sum((x-y)**2 for x, y in
                            zip(actor["location"], p["location"])) for p in defenders)),
                        "observed_defending_cohort_hull_area": independent_hull_area([p["location"] for p in defenders])}
                    for k, value in independent.items():
                        assert metric["metrics"][k]["status"] == "AVAILABLE"
                        assert math.isclose(metric["metrics"][k]["value"], value, rel_tol=1e-12, abs_tol=1e-9)
                    counts.append(len(defenders)); issues.update(i.code for i in view.issues)
                    for p in view.excluded_rows:
                        flags.append((label, uid, p.source_row_index, p.actor, p.teammate, p.keeper,
                                      "OUTSIDE_CAMERA" in p.reasons, "OUTSIDE_PITCH" in p.reasons))
                    totals["observed_rows"] += len(view.observed_players)
                    totals["excluded_rows"] += len(view.excluded_rows)
                    metric_records.append([candidate["candidate_id"], label, metric])
                    views.append(view); metrics.append(metric)
                cohorts.append([candidate["candidate_id"], counts, flags])
                key = (mid, views[0].index)
                if key not in EXAMPLES: continue
                local = panel_local_policy(strict)  # Research comparison ONLY, not used by tool.
                original_figure = tools.storyboard._create_figure
                original_render = tools.storyboard.render_storyboard
                def checked_figure(*args):
                    fig = original_figure(*args); verify_figure(fig[0], views, metrics); return fig
                def checked_render(vs, ms, *, context):
                    assert vs == views and ms == metrics
                    assert context.strict_status == strict["status"] and context.panel_local_status == "NOT_SUPPLIED"
                    assert set(context.reason_codes) == set(candidate["reasons"] + strict["reasons"])
                    image = original_render(vs, ms, context=context)
                    assert image.provenance["png_sha256"] == sha256(image.png).hexdigest()
                    assert imread(BytesIO(image.png), format="png").shape == (1200, 2160, 4)
                    return image
                def blocked(*a, **k): raise AssertionError("Storyboard attempted network")
                with patch.object(tools.storyboard, "_create_figure", checked_figure), \
                     patch.object(tools.storyboard, "render_storyboard", checked_render), \
                     patch("requests.sessions.Session.request", blocked):
                    rendered = await call("render_tactical_storyboard", {"match_id": mid, "candidate_id": candidate["candidate_id"]})
                    repeated = await call("render_tactical_storyboard", {"match_id": mid, "candidate_id": candidate["candidate_id"]})
                assert rendered == repeated and rendered["prior_strict_screen"]["status"] == strict["status"]
                assert rendered["hypothetical_panel_local_policy"] == "NOT_APPLIED"
                assert [p["source"]["event_uuid"] for p in rendered["ordered_panels"]] == [v.event_uuid for v in views]
                if mid == 3869219:
                    assert 15 not in rendered["ordered_panels"][1]["observed_source_rows"]
                    assert "T1:OUTSIDE_CAMERA" in rendered["warnings"]
                if key == (3869117, 1864): assert "T0:OUTSIDE_PITCH" in rendered["warnings"]
                rendered_cases.append({"category": EXAMPLES[key], "candidate_id": candidate["candidate_id"],
                    "indices": [v.index for v in views], "uuids": [v.event_uuid for v in views],
                    "png_sha256": rendered["png_sha256"], "prior_strict": strict["status"],
                    "prior_hypothetical_comparison_only": local["status"], "warnings": rendered["warnings"]})
            assert fingerprint((events, frames, discovery)) == before
            totals.update(matches=1, events=len(events), frames=len(frames), semantic=len(candidates),
                          complete=len(complete), nonpilot=len(selected))
            print(json.dumps({"match_id": mid, "teams": teams, "semantic": len(candidates),
                              "complete": len(complete), "nonpilot": len(selected)}, sort_keys=True), flush=True)
        # A genuine event with no frame remains an explicit error, never an empty view.
        entry = service._cache[mid]
        missing = next(e["id"] for e in entry["events"] if e["id"] not in entry["by_frame"])
        failed = safe_result(await client.call_tool("get_360_frame", {"match_id": mid, "event_uuid": missing}))
        assert failed["error"]["code"] == "FRAME_MISSING"
    assert len(screens) == 29 and {s["candidate_id"] for s in screens} == set(fixed_cases)
    assert Counter(s["status"] for s in screens) == {"PASS_SCREEN": 4, "REJECT": 24, "REVIEW": 1}
    assert Counter(panel_local_policy(s)["status"] for s in screens) == {"PL_PASS": 17, "PL_REJECT": 1, "PL_REVIEW": 11}
    assert fingerprint(screens) == "89593d77918506cd45174cff0737d5adbb858e3b40292b4591713b1996adde68"
    assert fingerprint(cohorts) == "467b54c8d2e59e8dda42cff83b763b2496a110cdb8cb4f4d76cf6b56d4b95075"
    assert fingerprint(metric_records) == "e67bb8264878f0b157501bc894efa7813b6aef231538a592f25e23200d67a222"
    assert issues == {"OUTSIDE_CAMERA": 15, "OUTSIDE_PITCH": 7}
    assert tuple(totals[k] for k in ("matches", "events", "frames", "semantic", "complete", "nonpilot", "observed_rows", "excluded_rows")) == (15,59869,51413,44,31,29,1197,20)
    assert len(rendered_cases) == 4 and len(metric_records) == 87
    print(json.dumps({"totals": dict(totals), "rendered_cases": rendered_cases,
        "metric_sha256": fingerprint(metric_records), "files_or_images_saved": 0,
        "models_or_external_image_transfers": 0}, sort_keys=True), flush=True)
    print("PASS: five MCP tools; 15-match/29-case baselines unchanged; 87 panels/261 independent metrics; local rendering only", flush=True)


if __name__ == "__main__":
    import warnings
    from statsbombpy.api_client import NoAuthWarning
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=NoAuthWarning)
        anyio.run(main)
