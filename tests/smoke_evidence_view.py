r"""Step 1.9 online audit; derived summaries only, never raw payloads/coordinates.

From the repository with PYTHONPATH=src, run without Python -O:
.venv\Scripts\python.exe -u tests/smoke_evidence_view.py
"""

from collections import Counter
from functools import cache
from importlib.metadata import version
import json
from pathlib import Path
import platform
import subprocess

from shapely.geometry import Point, Polygon

from tacticscopilot.evidence_view import build_evidence_view, EvidenceViewError
from smoke_data import raw, REVISION
from smoke_knockout_semantics import fingerprint
from smoke_spatial_sensitivity import reproduce_strict, panel_local_policy, policy_self_checks

BASELINE = "f1b3632a66908d815cd8ad356722b12b60f6b2cb"
REFERENCE_HASH = "467b54c8d2e59e8dda42cff83b763b2496a110cdb8cb4f4d76cf6b56d4b95075"


def anomaly_references():
    """Read immutable Step 1.8 source references, not invented expected outputs."""
    refs = {}
    for line in Path("docs/spatial_anomaly_review.md").read_text(encoding="utf8").splitlines():
        cells = [c.strip() for c in line.strip("|").split("|")]
        if line.startswith("| R") and len(cells) == 5 and ":" in cells[0]:
            cid = cells[0].split(" / ")[1]
            refs[cid] = dict(defenders=list(map(int, cells[1].split("/"))), disposition=cells[3])
    assert len(refs) == 11 and Counter(r["disposition"] for r in refs.values()) == {"P":5,"U":6}
    return refs


def main():
    # All preexisting tracked content is immutable; new files alone are permitted.
    for path in subprocess.check_output(["git","ls-tree","-r","--name-only",BASELINE], text=True).splitlines():
        assert Path(path).read_bytes().replace(b"\r\n",b"\n") == subprocess.check_output(
            ["git","show",BASELINE+":"+path]), ("Verified baseline changed",path)
    assert policy_self_checks() == 16
    header, screens, matches, totals = reproduce_strict()
    assert fingerprint(screens) == "89593d77918506cd45174cff0737d5adbb858e3b40292b4591713b1996adde68"
    alternatives = [panel_local_policy(s) for s in screens]
    assert Counter(a["status"] for a in alternatives) == {"PL_PASS":17,"PL_REJECT":1,"PL_REVIEW":11}
    refs = anomaly_references()
    assert set(refs) == {a["candidate_id"] for a in alternatives if a["status"] == "PL_REVIEW"}
    baseline_before = fingerprint((screens,alternatives))
    match_refs = {m["match_id"]:m for m in matches}
    print(json.dumps({"baseline_reproduced":True,"dataset_revision":REVISION,
        "matches":len(matches),"strict":totals["statuses"],
        "panel_local":dict(Counter(a["status"] for a in alternatives)),
        "python":platform.python_version(),"packages":{k:version(k) for k in ("shapely","statsbombpy","pytest")}},sort_keys=True),flush=True)

    @cache
    def source(kind, mid, key):
        records = raw(f"{kind}/{mid}.json")
        assert fingerprint(records) == match_refs[mid]["source_hashes"][f"{kind}/{mid}.json"]
        assert len(records) == len({r[key] for r in records})
        return {r[key]:dict(r,match_id=mid) for r in records}

    audits, review_rows, source_issues = [], [], Counter()
    panels = observed_total = excluded_total = 0
    japan_checked = False
    for s in screens:
        mid = s["match_id"]; flags = []; counts = []
        for label,d in s["panels"].items():
            uid = d["event_uuid"]
            e,f = source("events",mid,"id")[uid], source("three-sixty",mid,"event_uuid")[uid]
            before = fingerprint((e,f))
            v = build_evidence_view(mid,e,f)
            payload = v.to_observed_payload()
            assert build_evidence_view(mid,e,f) == v and payload == v.to_observed_payload()
            assert fingerprint((e,f)) == before
            assert payload["benchmark_eligibility"] == "NOT_ASSESSED"
            assert (v.index,v.period,v.timestamp,v.actor_team_id) == (e["index"],e["period"],e["timestamp"],e["team"]["id"])
            assert v.actor_correspondence and v.actor_observation is not None
            ps = f["freeze_frame"]; a = f["visible_area"]
            poly = Polygon(list(zip(a[::2],a[1::2])))
            def on_pitch(p): return 0 <= p["location"][0] <= 120 and 0 <= p["location"][1] <= 80
            covered = {i for i,p in enumerate(ps) if poly.covers(Point(p["location"]))}
            expected = {i for i in covered if on_pitch(ps[i])}
            assert {p.source_row_index for p in v.observed_players} == expected
            old_D = {i for i in covered if not ps[i]["teammate"] and not ps[i]["keeper"]}
            assert {p.source_row_index for p in v.observed_defending_outfield} == old_D
            assert len(old_D) == d["defender_count"]
            assert [r.source_row_index for r in v.excluded_rows if "OUTSIDE_CAMERA" in r.reasons] == d.get("outside_camera_rows",[])
            assert {i for issue in v.issues if issue.code == "OUTSIDE_PITCH" for i in issue.source_rows} == {
                i for i,p in enumerate(ps) if not on_pitch(p)}
            assert len(payload["observed_players"]) == len(expected)
            for p in payload["observed_players"]:
                source_row = ps[p["source_row_index"]]
                assert p == dict(source_row_index=p["source_row_index"], **{
                    k:source_row[k] for k in ("location","actor","teammate","keeper")})
            assert all(set(row) == {"source_row_index","reasons"} for row in payload["excluded_source_rows"])
            assert all(not hasattr(row,"location") for row in v.excluded_rows)
            assert {p["source_row_index"] for p in payload["observed_players"]}.isdisjoint(
                r["source_row_index"] for r in payload["excluded_source_rows"])
            for row in v.excluded_rows:
                flags.append((label,uid,row.source_row_index,row.actor,row.teammate,row.keeper,
                              "OUTSIDE_CAMERA" in row.reasons,"OUTSIDE_PITCH" in row.reasons))
                if s["candidate_id"] in refs: review_rows.append(flags[-1])
            source_issues.update(i.code for i in v.issues)
            counts.append(len(v.observed_defending_outfield))
            panels += 1; observed_total += len(expected); excluded_total += len(v.excluded_rows)
            if mid == 3869219 and label == "T1":
                row = next(r for r in v.excluded_rows if r.source_row_index == 15)
                assert row.reasons == ("OUTSIDE_CAMERA",) and not row.teammate and not row.keeper
                x,y = e["location"]; px,py = ps[15]["location"]
                assert abs(px-x) <= 12 and abs(py-y) <= 12
                assert 15 not in {p["source_row_index"] for p in payload["observed_players"]}
                assert any("No pressure absence" in text for text in payload["limitations"])
                japan_checked = True
        audits.append([s["candidate_id"],counts,flags])
        if s["candidate_id"] in refs:
            ref = refs[s["candidate_id"]]
            assert counts == ref["defenders"]
            assert any(flag[-1] for flag in flags) == (ref["disposition"] == "U")
            print(json.dumps({"candidate_id":s["candidate_id"],"observed_defenders":counts,
                "step18_research_disposition_unchanged":ref["disposition"],
                "excluded_row_references":flags,"eligibility":"NOT_ASSESSED"},sort_keys=True),flush=True)
    assert panels == 87 and len(audits) == 29 and japan_checked
    assert fingerprint(audits) == REFERENCE_HASH
    assert len(review_rows) == 19 and sum(r[-1] for r in review_rows) == 8
    assert not any(r[3] for r in review_rows)  # No flagged actor in the real review set.
    assert fingerprint((screens,alternatives)) == baseline_before
    # A missing source observation never becomes a zero-observation success.
    try:
        build_evidence_view(mid,e,None)
    except EvidenceViewError as exc:
        assert exc.code == "FRAME_MISSING"
    else:
        raise AssertionError("Missing frame accepted")
    print(json.dumps({"cases":len(audits),"panels":panels,"observed_player_rows":observed_total,
        "excluded_player_rows":excluded_total,"panel_issue_occurrences":dict(sorted(source_issues.items())),
        "step18_reference_sha256":fingerprint(audits),"japan_negative_check":japan_checked,
        "step18_dispositions_preserved":True,"benchmark_eligibility":"NOT_ASSESSED"},sort_keys=True),flush=True)
    print("PASS: all 29/87 cohorts match audited baseline; exclusions retained; no benchmark promotion",flush=True)


if __name__ == "__main__":
    import warnings
    from statsbombpy.api_client import NoAuthWarning
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=NoAuthWarning)
        main()
