"""One fixed real local football case; only official GETs and safe metadata.

PYTHONPATH=src .venv/Scripts/python.exe tests/smoke_authenticated_football.py --live
No article acquisition, model endpoint, raw-record/image/coordinate output.
"""
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch
from urllib.parse import urlsplit

import requests
import requests_cache

from tacticscopilot import mcp_tools
from tacticscopilot.ai import evidence_contracts as c
from tacticscopilot.integration import football_evidence_adapter as a

BASELINE = "a5acc360cdb6f759eb47acc8877339d67b51555d"
MID = 3869117
CID = "3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674"


def run():
    historical=json.loads(Path("corpus/local_joint_integration_audit.json").read_text())
    audit_before=sha256(Path("corpus/local_joint_integration_audit.json").read_bytes()).hexdigest()
    expected=historical["panels"]
    old={p:subprocess.check_output(["git","show",BASELINE+":"+p]) for p in (
        "src/tacticscopilot/ai/evidence_contracts.py","src/tacticscopilot/ai/claim_validation.py",
        "src/tacticscopilot/selection.py","src/tacticscopilot/metrics.py","src/tacticscopilot/storyboard.py",
        "src/tacticscopilot/evidence_view.py","src/tacticscopilot/mcp_server.py")}
    assert all(Path(p).read_bytes().replace(b"\r\n",b"\n")==b for p,b in old.items())
    requests_seen=[]; send=requests.adapters.HTTPAdapter.send
    def official(adapter,request,**kwargs):
        url=urlsplit(request.url)
        assert request.method=="GET" and url.scheme=="https" and url.hostname=="raw.githubusercontent.com"
        assert url.path.startswith("/statsbomb/open-data/") and not url.query and not url.fragment
        assert request.body is None and "Authorization" not in request.headers
        requests_seen.append(url.path)
        return send(adapter,request,**kwargs)
    with ExitStack() as guards:
        guards.enter_context(patch("requests.adapters.HTTPAdapter.send",official))
        for name in ("urllib.request.urlopen","tacticscopilot.ai.document_ingestion.download",
                     "tacticscopilot.ai.local_llm_context.LocalOllama.__init__",
                     "tacticscopilot.ai.local_llm_context.LocalOllama.generate"):
            guards.enter_context(patch(name,side_effect=AssertionError("Article/model operation forbidden")))
        service=mcp_tools.FootballTools(); provider=a.TrustedFootballArtifacts(service)
        try:
            bundle=a.build_authenticated_football_registry(provider,MID,candidate_id=CID,include_visual=True)
        except a.FootballEvidenceError as exc:
            print(json.dumps({"status":"BLOCKED_REAL_SOURCE_OR_CONTRACT","code":str(exc)}))
            return False
        records=bundle.records(); meta=bundle.authentication_metadata(); summary=bundle.safe_summary()
        data=[r for r in records if r["category"]=="DATA"]
        metrics=[r for r in records if r["category"]=="METRIC"]
        visual=next((r for r in records if r["category"]=="VISUAL"),None)
        assert len(data)==3 and len(metrics)==9 and visual is not None,meta["visual"]
        assert [d["payload"]["source"]["index"] for d in data]==[636,640,641]
        for d,panel in zip(data,expected):
            source=d["payload"]["source"]
            assert source=={k:v for k,v in panel["source"].items() if k!="frame_reference"}|{"dataset_revision":a.contracts.DATASET_REVISION}
            for metric in (r for r in metrics if r["payload"]["source"]==source):
                original=panel["metrics"][metric["payload"]["metric_key"]]
                assert metric["payload"]["value"]==original["value"] and metric["payload"]["unit"]==original["unit"]
                old_digest=next(p["metric_envelope_digest"] for p in historical["storyboard"]["ordered_panels"] if p["source"]["event_uuid"]==source["event_uuid"])
                assert metric["payload"]["metric_sha256"]==old_digest
        assert all(r["origin"]=="AUTHENTICATED_LOCAL_ADAPTER" for r in records)
        assert all(item["validation"]["status"]=="VERIFIED_DETERMINISTIC_FACT" for item in summary["numeric_claims"])
        assert meta["prior_strict_status"]=="REJECT" and meta["prior_sequence_reasons"]==["REJECT_COMPARABILITY","REJECT_GEOMETRY"]
        assert visual["payload"]["image_sha256"]==historical["storyboard"]["png_sha256"]
        metric=next(r for r in metrics if r["payload"]["metric_key"]=="nearest_observed_defender_distance")
        p=metric["payload"]
        claim={"schema_version":a.CLAIM_VERSION,"claim_id":"real-distance","kind":"NEAREST_OBSERVED_DEFENDER_DISTANCE",
            "scope":"CAMERA_OBSERVED_DEFENDING_OUTFIELD_ROWS","target":p["source"],
            "references":[p["data_ref"],c.evidence_reference(metric)],"value":p["value"],"unit":p["unit"]}
        controls={}
        for label,field,value,expected_status in (
            ("false-number","value",math.nextafter(p["value"],math.inf),"CONTRADICTORY_EVIDENCE"),
            ("wrong-unit","unit","metres","UNSUPPORTED_EVIDENCE_SCOPE"),
            ("whole-team","scope","WHOLE_TEAM","UNSUPPORTED_EVIDENCE_SCOPE"),
            ("unseen-player-absence","scope","UNOBSERVED_PLAYER_ABSENCE","UNSUPPORTED_EVIDENCE_SCOPE"),
            ("tracking","scope","CONTINUOUS_TRACKING","UNSUPPORTED_EVIDENCE_SCOPE"),
            ("pressure","scope","PRESSURE_OR_ABSENCE","UNSUPPORTED_EVIDENCE_SCOPE"),
            ("causation","scope","EVENT_CAUSATION","UNSUPPORTED_EVIDENCE_SCOPE")):
            proposed=deepcopy(claim); proposed[field]=value
            verdict=a.validate_authenticated_football_claim(proposed,bundle)
            assert verdict["status"]==expected_status
            controls[label]=verdict["status"]
        for field,value in (("dataset_revision","0"*40),("actor_team_id",99999),
                           ("event_uuid","00000000-0000-4000-8000-000000000099")):
            proposed=deepcopy(claim); proposed["target"][field]=value
            verdict=a.validate_authenticated_football_claim(proposed,bundle)
            assert verdict["status"]=="INVALID_PROVENANCE"; controls[field]=verdict["status"]
        for field in ("defending_outfield_rows","visible_region_sha256"):
            altered=deepcopy(records)
            altered[0]["payload"][field]=[0] if field.endswith("rows") else "0"*64
            pins={r["evidence_id"]:r["evidence_id"].split(":")[1] for r in records}
            try: c.EvidenceRegistry(altered,pins)
            except c.ContractError: controls[field]="REJECTED_ORIGINAL_TRUSTED_PINS"
            else: raise AssertionError("Tampered evidence accepted")
        panel_claim={"schema_version":a.CLAIM_VERSION,"claim_id":"real-panel-reference","kind":"PANEL_OBSERVATION",
            "scope":"ONE_PANEL_OBSERVATION","target":{"source":data[0]["payload"]["source"],"panel":"T0"},
            "references":[c.evidence_reference(data[0]),c.evidence_reference(visual)],
            "statement":"Panel interpretation requires separate human review."}
        assert a.validate_authenticated_football_claim(panel_claim,bundle)["status"]=="TRACEABLE_SEMANTIC_REVIEW_REQUIRED"
        discovery=service.invoke("find_transition_events",{"match_id":MID,"limit":20})
        missing=next(p["event_uuid"] for candidate in discovery["result"]["candidates"]
            for label,p in candidate["panels"].items() if not candidate["selected_frame_availability"][label])
        missing_bundle=a.build_authenticated_football_registry(provider,MID,event_uuids=(missing,))
        missing_data=missing_bundle.records()[0]
        assert missing_data["payload"]["observation_status"]=="FRAME_MISSING" and len(missing_bundle.records())==1
        unavailable={"schema_version":a.CLAIM_VERSION,"claim_id":"real-missing-frame","kind":"OBSERVED_PLAYER_COUNT",
            "scope":"CAMERA_OBSERVED_ROWS","target":missing_data["payload"]["source"],
            "references":[c.evidence_reference(missing_data)],"value":0,"unit":"observed_rows"}
        assert a.validate_authenticated_football_claim(unavailable,missing_bundle)["status"]=="INSUFFICIENT_EVIDENCE"
        assert len(requests_seen)>0
        encoded=json.dumps(summary)
        for forbidden in ('"location"','"freeze_frame"','"visible_area"','"camera_polygon"','"png"','"base64"'):
            assert forbidden not in encoded
        assert sha256(Path("corpus/local_joint_integration_audit.json").read_bytes()).hexdigest()==audit_before
        report={"status":"PASS_WITH_EXPLICIT_TYPED_TRUST_LIMITATIONS","baseline":BASELINE,
            "candidate_id":CID,"indices":[636,640,641],"DATA":len(data),"METRIC":len(metrics),"VISUAL":1,
            "numeric_verifications":len(summary["numeric_claims"]),"original_values_and_metric_digests_match":True,
            "original_image_sha256":visual["payload"]["image_sha256"],"strict_status":"REJECT",
            "authentication":meta,"negative_controls":controls,"missing_frame_control":"INSUFFICIENT_EVIDENCE",
            "panel_reference":"TRACEABLE_SEMANTIC_REVIEW_REQUIRED","official_GETs":len(requests_seen),
            "article_downloads":0,"model_calls":0,"images_or_raw_data_saved":0,
            "corpus_cache_present":Path('.local_corpus').exists(),
            "historical_15_match_inventory":"PRESERVED_NOT_REDOWLOADED"}
        print(json.dumps(report,sort_keys=True))
        return True


if __name__=="__main__":
    assert sys.argv[1:]==["--live"],"Explicit --live required; no other options"
    import warnings
    from statsbombpy.api_client import NoAuthWarning
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=NoAuthWarning)
        raise SystemExit(0 if run() else 1)
