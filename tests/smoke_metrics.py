r"""Step 1.10 online audit. No raw source or coordinate dumps are emitted.

From repository with PYTHONPATH=src, without Python -O:
.venv\Scripts\python.exe -u tests/smoke_metrics.py
"""

from collections import Counter
from contextlib import redirect_stdout
from dataclasses import asdict
from functools import cache
import io
import json
import math
from pathlib import Path
import subprocess

from tacticscopilot.evidence_view import build_evidence_view
from tacticscopilot.metrics import compute_panel_metrics, VERSION
from smoke_data import raw, REVISION
from smoke_evidence_view import main as evidence_main
from smoke_knockout_semantics import fingerprint
from smoke_spatial_sensitivity import baseline_reference

BASELINE = "b1fdb2a3e4543bfa035153f318a05a2a8e701425"
# Fixed illustrative references, chosen for evidence categories, not metric yield.
EXAMPLES = {(3869254,178):"strict_PASS", (3869117,636):"hypothetical_PL_PASS",
            (3869219,1912):"Japan_local_window_exclusion", (3869117,1864):"unresolved_pitch_anomaly"}


def camera_covers(point, area):
    """Independent raw-polygon ray casting, including exact segment boundaries."""
    x,y = point
    vertices = list(zip(area[::2],area[1::2]))
    inside = False
    for (ax,ay),(bx,by) in zip(vertices,vertices[1:]):
        cross = (bx-ax)*(y-ay)-(by-ay)*(x-ax)
        if cross == 0 and min(ax,bx) <= x <= max(ax,bx) and min(ay,by) <= y <= max(ay,by):
            return True
        if (ay > y) != (by > y) and x < ax+(y-ay)*(bx-ax)/(by-ay):
            inside = not inside
    return inside


def independent_hull_area(points):
    """Andrew monotone chain + shoelace; deliberately does not call Shapely."""
    points = sorted(set(map(tuple,points)))
    if len(points) < 3:
        return None
    def cross(a,b,c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    halves = []
    for ordered in (points,points[::-1]):
        half = []
        for p in ordered:
            while len(half) >= 2 and cross(half[-2],half[-1],p) <= 0:
                half.pop()
            half.append(p)
        halves.append(half[:-1])
    hull = halves[0]+halves[1]
    return abs(math.fsum(a[0]*b[1]-b[0]*a[1] for a,b in zip(hull,hull[1:]+hull[:1])))/2


def main():
    for p in subprocess.check_output(["git","ls-tree","-r","--name-only",BASELINE],text=True).splitlines():
        assert Path(p).read_bytes().replace(b"\r\n",b"\n") == subprocess.check_output(["git","show",BASELINE+":"+p]),p
    assert independent_hull_area([(13,14),(17,14),(13,17)]) == 6
    assert camera_covers([0,1],[0,0,2,0,2,2,0,2,0,0])
    assert not camera_covers([3,1],[0,0,2,0,2,2,0,2,0,0])
    # Execute the full unchanged Step 1.9 runner, including 15-match baseline,
    # exact 29/87 membership, raw equality, review/pilot and immutability checks.
    capture = io.StringIO()
    with redirect_stdout(capture):
        evidence_main()
    lines = capture.getvalue().splitlines()
    assert lines[-1] == "PASS: all 29/87 cohorts match audited baseline; exclusions retained; no benchmark promotion"
    records = [json.loads(line) for line in lines if line.startswith("{")]
    before_summary = records[-1]
    assert (before_summary["cases"],before_summary["panels"],before_summary["observed_player_rows"],
            before_summary["excluded_player_rows"]) == (29,87,1197,20)
    print(json.dumps({"step19_reproduced":True,"baseline":BASELINE,"metric_version":VERSION,
        "dataset_revision":REVISION,"step19_summary":before_summary,
        "preserved_screening":records[0]},sort_keys=True),flush=True)
    cases, matches = baseline_reference()
    source_hashes = {}

    @cache
    def source(kind,mid):
        rs = raw(f"{kind}/{mid}.json")
        key = "id" if kind == "events" else "event_uuid"
        assert len(rs) == len({r[key] for r in rs})
        source_hashes[kind,mid] = fingerprint(rs)
        return rs

    results, examples = [], []
    statuses = Counter(); issues = Counter()
    retained = excluded = 0
    for cid,cells in cases.items():
        mid,period,gain_uuid = cid.split(":",2); mid = int(mid)
        events,frames = source("events",mid),source("three-sixty",mid)
        by_index = {e["index"]:e for e in events}; by_frame = {f["event_uuid"]:f for f in frames}
        indices = list(map(int,cells[1].split("/")))
        expected_counts = list(map(int,cells[4].split("/")))
        assert by_index[indices[0]]["id"] == gain_uuid
        for panel,index,expected_count in zip(("T0","T1","T2"),indices,expected_counts):
            e = by_index[index]; f = by_frame[e["id"]]
            assert e["period"] == int(period)
            raw_before = fingerprint((e,f))
            v = build_evidence_view(mid,dict(e,match_id=mid),dict(f,match_id=mid))
            saved = fingerprint(asdict(v)); m = compute_panel_metrics(v)
            assert compute_panel_metrics(v) == m and fingerprint(asdict(v)) == saved
            assert fingerprint((e,f)) == raw_before and m["benchmark_eligibility"] == "NOT_ASSESSED"
            assert m["source_issues"] == [dict(code=i.code,source_rows=list(i.source_rows)) for i in v.issues]
            # Fully independent extraction from pinned raw frame, not EvidenceView.
            observed = [(i,p) for i,p in enumerate(f["freeze_frame"])
                        if 0 <= p["location"][0] <= 120 and 0 <= p["location"][1] <= 80
                        and camera_covers(p["location"],f["visible_area"])]
            assert [i for i,_ in observed] == [p.source_row_index for p in v.observed_players]
            d = [(i,p) for i,p in observed if not p["teammate"] and not p["keeper"]]
            a = [p for _,p in observed if p["actor"]]; assert len(a) == 1
            independent = {"observed_defending_outfield_count":len(d),
                "nearest_observed_defender_distance":math.sqrt(min(
                    (p["location"][0]-a[0]["location"][0])**2+
                    (p["location"][1]-a[0]["location"][1])**2 for _,p in d)),
                "observed_defending_cohort_hull_area":independent_hull_area([p["location"] for _,p in d])}
            assert len(d) == expected_count == len(v.observed_defending_outfield)
            for name,ref in independent.items():
                metric = m["metrics"][name]
                assert metric["status"] == "AVAILABLE"
                assert math.isclose(metric["value"],ref,rel_tol=1e-12,abs_tol=1e-9),(cid,panel,name)
                assert metric["required_source_rows"]["defenders"] == [i for i,_ in d]
                statuses[name+":"+metric["status"]] += 1
            retained += len(v.observed_players); excluded += len(v.excluded_rows)
            issues.update(i.code for i in v.issues)
            results.append([cid,panel,m])
            if (mid,index) in EXAMPLES:
                row = {"category":EXAMPLES[mid,index],"candidate_id":cid,"panel":panel,
                    "source":m["source"],"values":{k:x["value"] for k,x in m["metrics"].items()},
                    "independent_values":independent,"source_issue_codes":m["source_issue_codes"],
                    "benchmark_eligibility":"NOT_ASSESSED"}
                examples.append(row); print(json.dumps(row,sort_keys=True,allow_nan=False),flush=True)
            if mid == 3869219 and panel == "T1":
                assert 15 not in m["metrics"]["nearest_observed_defender_distance"]["required_source_rows"]["defenders"]
                assert "OUTSIDE_CAMERA" in m["source_issue_codes"]
                assert any("No pressure absence" in s for s in m["limitations"])
    for (kind,mid),digest in source_hashes.items():
        assert fingerprint(source(kind,mid)) == digest
    assert len(matches) == 15 and len(cases) == 29 and len(results) == 87
    assert retained == 1197 and excluded == 20 and len(examples) == 4
    assert issues == Counter(before_summary["panel_issue_occurrences"])
    print(json.dumps({"matches_accounted_for":15,"cases":29,"panels":len(results),
        "independently_recomputed_panels":len(results),"availability":dict(sorted(statuses.items())),
        "observed_player_rows":retained,"excluded_player_rows":excluded,"issues":dict(issues),
        "result_sha256":fingerprint(results),"benchmark_eligibility":"NOT_ASSESSED"},sort_keys=True),flush=True)
    print("PASS: Step 1.9 unchanged; 29/87 metrics independently verified; no benchmark promotion",flush=True)


if __name__ == "__main__":
    import warnings
    from statsbombpy.api_client import NoAuthWarning
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=NoAuthWarning)
        main()
