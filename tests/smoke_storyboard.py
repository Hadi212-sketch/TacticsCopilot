r"""Step 1.11 pinned audit: all 29 metrics, four local in-memory PNGs, no uploads.

PYTHONPATH=src .venv\Scripts\python.exe -u tests/smoke_storyboard.py
Do not use -O. No raw data, rendered match PNGs or full provenance are written.
"""

from collections import Counter
from contextlib import redirect_stdout
from dataclasses import asdict
from functools import cache
from io import BytesIO, StringIO
import json
import math
from pathlib import Path
import subprocess
from unittest.mock import patch

from matplotlib.image import imread

from tacticscopilot.evidence_view import build_evidence_view
from tacticscopilot.metrics import compute_panel_metrics
from tacticscopilot import storyboard as sb
from smoke_data import raw, REVISION
from smoke_knockout_semantics import fingerprint
from smoke_metrics import camera_covers, independent_hull_area
from smoke_spatial import main as strict_main
from smoke_spatial_sensitivity import panel_local_policy, baseline_reference, policy_self_checks

BASELINE = "73b007b8b222bd48a6304439d6520d7182d5ce75"
EXAMPLES = {(3869254,178):"strict_PASS",(3869117,636):"hypothetical_PL_PASS",
            (3869219,1909):"Japan_anomaly",(3869117,1864):"unresolved_pitch_anomaly"}


def baseline():
    """Explicitly allow only the authorized direct-dependency addition.

    Older outer runners require byte-identical requirements and cannot be used
    unchanged after adding a dependency. Reuse the unchanged strict runner and
    verify the full numerical/source contracts here; never patch prior code.
    """
    for p in subprocess.check_output(["git","ls-tree","-r","--name-only",BASELINE],text=True).splitlines():
        original = subprocess.check_output(["git","show",BASELINE+":"+p])
        actual = Path(p).read_bytes().replace(b"\r\n",b"\n")
        expected = original + b"matplotlib==3.11.2\n" if p == "requirements.txt" else original
        assert actual == expected,("Unexpected baseline change",p)
    assert policy_self_checks() == 16
    capture = StringIO()
    with redirect_stdout(capture): strict_main()
    lines = capture.getvalue().splitlines()
    assert lines[-1].startswith("PASS: all 15 baselines")
    records = [json.loads(s) for s in lines if s.startswith("{")]
    screens = [r["screen"] for r in records if "screen" in r]
    matches = [r for r in records if "stage" in r]
    assert fingerprint(screens) == "89593d77918506cd45174cff0737d5adbb858e3b40292b4591713b1996adde68"
    assert Counter(s["status"] for s in screens) == {"PASS_SCREEN":4,"REJECT":24,"REVIEW":1}
    assert Counter(panel_local_policy(s)["status"] for s in screens) == {"PL_PASS":17,"PL_REJECT":1,"PL_REVIEW":11}
    refs,_ = baseline_reference()
    assert len(matches) == 15 and len(screens) == 29 and {s["candidate_id"] for s in screens} == set(refs)
    print(json.dumps({"baseline_reproduced":True,"matches":15,"cases":29,
        "totals":records[-1]["totals"],"dependency_exception":"matplotlib==3.11.2 only"},sort_keys=True),flush=True)
    return screens,matches


def verify_figure(figure,views,metrics):
    """Inspect artists actually passed to Agg, not a separate plotting ledger."""
    assert len(figure.axes) == 3
    figure.canvas.draw()
    for ax,v,m in zip(figure.axes,views,metrics):
        assert ax.get_xlim() == (0,120) and ax.get_ylim() == (80,0) and ax.get_aspect() == 1
        expected = {"player:"+str(p.source_row_index):[list(p.location)] for p in v.observed_players}
        expected["actor_ring:"+str(v.actor_observation.source_row_index)] = [list(v.actor_observation.location)]
        actual = {c.get_gid():c.get_offsets().tolist() for c in ax.collections}
        assert actual == expected
        assert not {"player:"+str(p.source_row_index) for p in v.excluded_rows} & set(actual)
        assert next(p.get_xy().tolist() for p in ax.patches if p.get_gid()=="camera_polygon") == [list(p) for p in v.camera_polygon]
        assert len(ax.lines) == 1  # Halfway pitch marking only; no player paths.
    texts = "\n".join(t.get_text() for t in figure.texts)
    assert texts.count("Data: StatsBomb Open Data") == 3
    for v,m in zip(views,metrics):
        assert v.event_uuid in texts and v.timestamp in texts
        for c in m["source_issue_codes"]: assert c in texts
    assert "Benchmark eligibility NOT_ASSESSED" in texts
    # Check metric/source caption boxes do not collide with the global footer.
    renderer = figure.canvas.get_renderer()
    captions = [t for t in figure.texts if t.get_position()[1] == .345]
    footer = next(t for t in figure.texts if t.get_position()[1] == .145)
    assert all(t.get_window_extent(renderer).y0 > footer.get_window_extent(renderer).y1 for t in captions)


def main():
    screens,matches = baseline()
    refs = {m["match_id"]:m for m in matches}
    @cache
    def source(kind,mid,key):
        rs = raw(f"{kind}/{mid}.json")
        assert fingerprint(rs) == refs[mid]["source_hashes"][f"{kind}/{mid}.json"]
        assert len(rs) == len({r[key] for r in rs})
        return {r[key]:dict(r,match_id=mid) for r in rs}
    metrics_all,cohorts = [],[]
    observed=excluded=rendered=0
    issue_counts=Counter()
    for screen in screens:
        mid=screen["match_id"]; views=[]; results=[]; counts=[]; flags=[]
        for label,d in screen["panels"].items():
            uid=d["event_uuid"]
            e=source("events",mid,"id")[uid]; f=source("three-sixty",mid,"event_uuid")[uid]
            before=fingerprint((e,f)); v=build_evidence_view(mid,e,f); m=compute_panel_metrics(v)
            assert fingerprint((e,f)) == before
            # Independent raw observations/math retain Step 1.10's reference method.
            ps=[(i,p) for i,p in enumerate(f["freeze_frame"]) if 0<=p["location"][0]<=120
                and 0<=p["location"][1]<=80 and camera_covers(p["location"],f["visible_area"])]
            defenders=[p for _,p in ps if not p["teammate"] and not p["keeper"]]
            a=next(p for _,p in ps if p["actor"])
            reference={"observed_defending_outfield_count":len(defenders),
                "nearest_observed_defender_distance":math.sqrt(min(sum((x-y)**2 for x,y in zip(a["location"],p["location"])) for p in defenders)),
                "observed_defending_cohort_hull_area":independent_hull_area([p["location"] for p in defenders])}
            assert [i for i,_ in ps] == [p.source_row_index for p in v.observed_players]
            assert len(defenders) == d["defender_count"]
            for k,value in reference.items():
                assert m["metrics"][k]["status"] == "AVAILABLE"
                assert math.isclose(m["metrics"][k]["value"],value,rel_tol=1e-12,abs_tol=1e-9)
            for p in v.excluded_rows:
                flags.append((label,uid,p.source_row_index,p.actor,p.teammate,p.keeper,
                              "OUTSIDE_CAMERA" in p.reasons,"OUTSIDE_PITCH" in p.reasons))
            counts.append(len(defenders)); issue_counts.update(i.code for i in v.issues)
            observed+=len(v.observed_players); excluded+=len(v.excluded_rows)
            views.append(v); results.append(m); metrics_all.append([screen["candidate_id"],label,m])
        cohorts.append([screen["candidate_id"],counts,flags])
        key=(mid,views[0].index)
        if key not in EXAMPLES: continue
        before=fingerprint(([asdict(v) for v in views],results,screen))
        local=panel_local_policy(screen)
        context=sb.SequenceContext(screen["candidate_id"],REVISION,screen["status"],local["status"],tuple(screen["reasons"]))
        original=sb._create_figure
        def checked(*args):
            result=original(*args); verify_figure(result[0],views,results); return result
        with patch.object(sb,"_create_figure",checked):
            image=sb.render_storyboard(views,results,context=context)
            repeated=sb.render_storyboard(views,results,context=context)
        assert image == repeated
        assert fingerprint(([asdict(v) for v in views],results,screen)) == before
        decoded=imread(BytesIO(image.png),format="png")
        assert decoded.shape == (1200,2160,4) and decoded.std() > .05
        for panel,v,m in zip(image.provenance["panels"],views,results):
            assert panel["source"] == m["source"] and panel["metric_results"] == m
            assert panel["observed_source_rows"] == [p.source_row_index for p in v.observed_players]
        if mid==3869219:
            assert 15 not in image.provenance["panels"][1]["observed_source_rows"]
            assert "T1:OUTSIDE_CAMERA" in image.warnings
        print(json.dumps({"category":EXAMPLES[key],"candidate_id":screen["candidate_id"],
            "indices":[v.index for v in views],"uuids":[v.event_uuid for v in views],
            "observed_rows":[len(v.observed_players) for v in views],
            "excluded_rows":[len(v.excluded_rows) for v in views],"warnings":list(image.warnings),
            "png_sha256":image.provenance["png_sha256"],"png_bytes":len(image.png),
            "prior_strict":screen["status"],"prior_panel_local":local["status"],
            "benchmark_eligibility":"NOT_ASSESSED"},sort_keys=True),flush=True)
        rendered+=1
    assert fingerprint(metrics_all) == "e67bb8264878f0b157501bc894efa7813b6aef231538a592f25e23200d67a222"
    assert fingerprint(cohorts) == "467b54c8d2e59e8dda42cff83b763b2496a110cdb8cb4f4d76cf6b56d4b95075"
    assert (observed,excluded,rendered,len(metrics_all)) == (1197,20,4,87)
    assert issue_counts == {"OUTSIDE_CAMERA":15,"OUTSIDE_PITCH":7}
    print(json.dumps({"matched_metric_sha256":fingerprint(metrics_all),"matches":15,"cases":29,
        "panels_checked":87,"storyboards":rendered,"rendered_panels":12,
        "observed_rows":observed,"excluded_rows":excluded,"files_or_images_saved":0},sort_keys=True),flush=True)
    print("PASS: unchanged 29/87 numeric baseline; four local in-memory storyboards verified; no promotion/upload",flush=True)


if __name__ == "__main__":
    import warnings
    from statsbombpy.api_client import NoAuthWarning
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=NoAuthWarning)
        main()
