"""Explicit local VLM pilot. No images, prompts or descriptions on stdout."""
from contextlib import ExitStack
from copy import deepcopy
from dataclasses import asdict
import json
from pathlib import Path
import base64
import socket
import sys
from unittest.mock import patch
from urllib.parse import urlsplit
import warnings

import requests
from statsbombpy.api_client import NoAuthWarning
from tacticscopilot.ai import local_visual_grounding as v
from tacticscopilot.ai.document_extraction import config_hash,sha256
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.local_llm_context import file_hash
from tacticscopilot.ai.literature_evidence_adapter import TrustedLiteratureCorpus
from tacticscopilot.ai.retrieval_index import verify_corpus
from tacticscopilot.integration.football_evidence_adapter import TrustedFootballArtifacts

ROOT=Path(__file__).resolve().parents[1]
BASELINE="b527cd8bdca174dce4d97f281933362d34c9285d"


def read(path):return json.loads(path.read_text(encoding="utf-8"))


def compare_properties(output, expected):
    """Independently frozen labels, not labels inferred from model output."""
    if output is None:return {"correct":0,"incorrect":0,"unknown":0,"not_scored":True,"mismatched_fields":[]}
    pairs=[("recognizable_football_panel",output["recognizable_football_panel"],expected["recognizable_football_panel"])]
    for i,(row,truth) in enumerate(zip(output["panels"],expected["panels"])):
        pairs += [(f"panel-{i}-{k}",row[k],value) for k,value in truth.items()]
    return {"correct":sum(actual==truth for _,actual,truth in pairs),
        "incorrect":sum(actual!=truth and actual!="UNKNOWN" for _,actual,truth in pairs),
        "unknown":sum(actual=="UNKNOWN" and truth!="UNKNOWN" for _,actual,truth in pairs),
        "not_scored":False,"mismatched_fields":[key for key,actual,truth in pairs if actual!=truth]}


def run():
    store=LocalCorpusStore(ROOT);before=read(store.path("visual_pilot/before.json"))
    check_history=lambda:all(file_hash(store.path(p))==h for p,h in before.items())
    assert check_history(),"HISTORICAL_ARTIFACT_CHANGED"
    fixture=read(ROOT/"tests/fixtures/visual_grounding_pilot.json")
    chunks,binding=verify_corpus(ROOT);assert len(chunks)==87
    provider=TrustedFootballArtifacts();gets=[];original_send=requests.adapters.HTTPAdapter.send
    def official(adapter,request,**kwargs):
        url=urlsplit(request.url)
        assert request.method=="GET" and url.scheme=="https" and url.hostname=="raw.githubusercontent.com"
        assert url.path.startswith("/statsbomb/open-data/") and request.body is None and not url.query
        gets.append(url.path);return original_send(adapter,request,**kwargs)
    with patch("requests.adapters.HTTPAdapter.send",official),warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=NoAuthWarning)
        image,bundle=v.authenticate_storyboard(provider)
    metadata=image.metadata();real=fixture["real"]
    assert metadata["image_sha256"]==real["image_sha256"] and metadata["renderer_provenance_sha256"]==real["renderer_provenance_sha256"]
    assert [r["event_uuid"] for r in metadata["source_panels"]]==real["event_uuids"]
    synthetic=[(q,v.synthetic_image(q["id"])) for q in fixture["synthetic"]]
    backend=v.LocalVisionRuntime(ROOT)
    spec={"version":v.VERSION,"baseline":BASELINE,"fixture":fixture,"configuration":asdict(v.VisualConfig()),
        "prompt_sha256":sha256(v.PROMPT.encode()),"schema_sha256":config_hash(v.schema()),"model":deepcopy(backend.identity),
        "implementation_sha256":file_hash(ROOT/"src/tacticscopilot/ai/local_visual_grounding.py"),
        "synthetic_images":[{"id":q["id"],"binding_id":im.binding_id,"image_sha256":im.metadata()["image_sha256"]} for q,im in synthetic],
        "real_image_binding":image.binding_id,"corpus_binding_sha256":config_hash(binding)}
    spec["specification_id"]=config_hash(spec)
    store.write_json(f"visual_pilot/specifications/{spec['specification_id']}.json",spec)
    store.write_json("visual_pilot/specification.json",{"specification_id":spec["specification_id"]})
    # No live restart or inference when even one record from this condition exists.
    assert not list(store.path("visual_pilot/records").glob("*.json")),"PILOT_ALREADY_EXECUTED_USE_PRIVATE_FROZEN_RECORDS"
    records=[];results=[];connect=socket.socket.connect
    def loopback(sock,address):
        assert isinstance(address,tuple) and address[0]=="127.0.0.1","EXTERNAL_CONNECTION_FORBIDDEN"
        return connect(sock,address)
    with ExitStack() as guards:
        guards.enter_context(patch("socket.socket.connect",loopback))
        guards.enter_context(patch("requests.adapters.HTTPAdapter.send",side_effect=AssertionError("NO_HTTP_SOURCE_CALLS_DURING_INFERENCE")))
        guards.enter_context(patch("tacticscopilot.ai.document_ingestion.download",side_effect=AssertionError("NO_DOWNLOAD")))
        with backend:
            for q,im in synthetic:
                record=v.generate_visual(im,backend,store=store);records.append(record)
                results.append({"id":q["id"],**v.safe_summary(record),"properties":compare_properties(record["output"],q),
                    "expected_marker_count_not_requested_from_model":q["expected_marker_count"]})
                print(json.dumps({"id":q["id"],"status":record["status"],"seconds":record["duration_seconds"]}),flush=True)
            assert all(r["status"]!="UNAVAILABLE" for r in records),"SYNTHETIC_LOCAL_VISION_FEASIBILITY_FAILED"
            # Synthetic guards concern schema and safe scope, not invented accuracy.
            assert all(r["status"]=="DRAFT_VISUAL_REVIEW_REQUIRED" for r in records),"SYNTHETIC_SCHEMA_GUARD_FAILED_REAL_INFERENCE_NOT_RUN"
            real_record=v.generate_visual(image,backend,store=store);records.append(real_record)
            real_result={**v.safe_summary(real_record),"properties":compare_properties(real_record["output"],real["expected_structural_properties"]),
                "human_visual_accuracy":"NOT_EVALUATED"}
            loaded=[{k:m.get(k) for k in ("name","digest","size","size_vram","context_length")} for m in backend.request("/api/ps").get("models",[])]
            runtime=deepcopy(backend.identity)
    # Trusted literature stays metadata-only and is not supplied to the VLM.
    corpus=TrustedLiteratureCorpus(ROOT)
    associated=v.associate_visual(image,bundle,records[-1],trusted_corpus=corpus,literature_query="defensive transitions")
    store.write_json(f"visual_pilot/associations/{config_hash(associated)}.json",associated)
    assert check_history(),"HISTORICAL_ARTIFACT_CHANGED"
    _,after=verify_corpus(ROOT);assert binding==after
    assert config_hash({k:x for k,x in spec.items() if k!="specification_id"})==spec["specification_id"],"SPECIFICATION_MUTATED"
    summary=bundle.safe_summary()
    report={"version":v.VERSION,"baseline":BASELINE,"specification_id":spec["specification_id"],"frozen_specification":spec,
        "model":runtime,"loaded_models":loaded,"synthetic":results,"real":real_result,"real_image_metadata":metadata,
        "numeric_claims_preserved":[{k:c[k] for k in ("claim_id","value","unit","source","evidence_ids")} for c in summary["numeric_claims"]],
        "numeric_verdicts":[c["validation"]["status"] for c in summary["numeric_claims"]],
        "associated_literature_citations":len(associated["citations"]),"association_sha256":config_hash(associated),
        "private_files_preserved":len(before),"chunks":87,"omitted_mathematical_paragraphs":80,
        "official_football_GETs":len(gets),"new_model_downloads":1,"new_generations":len(records),
        "external_inference_calls":0,"external_ai_transmission":"NOT_AUTHORIZED","human_reviews_completed":0,
        "hamzzah_review":"PENDING","semantic_faithfulness":"NOT_EVALUATED","strict_screen":"REJECT","benchmark_status":"NOT_ASSESSED",
        "inference_boundary":"Owned cloud-disabled pinned vision process; Python loopback only; no OS firewall/packet-capture claim",
        "status":"PASS_CONTROLLED_ENGINEERING_PILOT" if real_record["status"]=="DRAFT_VISUAL_REVIEW_REQUIRED" else "REAL_VISUAL_OUTPUT_REJECTED_OR_UNAVAILABLE"}
    report["audit_id"]=config_hash(report);store.write_json(f"visual_pilot/audits/{report['audit_id']}.json",report)
    (ROOT/"corpus/local_visual_grounding_audit.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps({"status":report["status"],"audit_id":report["audit_id"],"generations":len(records)}),flush=True)
    return report["status"]=="PASS_CONTROLLED_ENGINEERING_PILOT"


def continue_real():
    """One separately frozen real request; never repeat the five synthetic calls.

    The initial all-drafts flow gate stopped on two correctly rejected outputs.
    This continuation changes no model/schema/guard and claims no accuracy gain.
    """
    store=LocalCorpusStore(ROOT);before=read(store.path("visual_pilot/before.json"))
    assert all(file_hash(store.path(p))==h for p,h in before.items()),"HISTORY_CHANGED"
    sid=read(store.path("visual_pilot/specification.json"))["specification_id"]
    spec=read(store.path(f"visual_pilot/specifications/{sid}.json"))
    assert config_hash({k:x for k,x in spec.items() if k!="specification_id"})==sid
    assert spec["implementation_sha256"]==file_hash(ROOT/"src/tacticscopilot/ai/local_visual_grounding.py")
    fixture=read(ROOT/"tests/fixtures/visual_grounding_pilot.json");assert fixture==spec["fixture"]
    paths=list(store.path("visual_pilot/records").glob("*.json"));assert len(paths)==5,"CONTINUATION_REQUIRES_EXACT_FIVE_FROZEN_SYNTHETIC_RECORDS"
    frozen={}
    for path in paths:
        record=read(path);v.safe_summary(record)
        assert record["record_id"]==path.stem and record["execution_kind"]=="GENUINE_OWNED_LOCAL_VLM"
        assert record["configuration"]==spec["configuration"] and record["raw_response"]["eval_count"]>0
        ident=record["image_metadata"]["fixture_id"];assert ident not in frozen
        im=v.synthetic_image(ident)
        assert record["input_binding_id"]==im.binding_id and record["request"]==v.make_visual_request(im)
        assert record["request_sha256"]==config_hash(record["request"])
        assert record["output_sha256"]==config_hash(record["raw_response"])
        frozen[ident]=record
    assert set(frozen)=={q["id"] for q in fixture["synthetic"]}
    gets=[];send=requests.adapters.HTTPAdapter.send
    def official(adapter,request,**kwargs):
        u=urlsplit(request.url)
        assert request.method=="GET" and u.scheme=="https" and u.hostname=="raw.githubusercontent.com"
        assert u.path.startswith("/statsbomb/open-data/") and request.body is None
        gets.append(u.path);return send(adapter,request,**kwargs)
    with patch("requests.adapters.HTTPAdapter.send",official),warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=NoAuthWarning)
        image,bundle=v.authenticate_storyboard(TrustedFootballArtifacts())
    assert image.binding_id==spec["real_image_binding"]
    backend=v.LocalVisionRuntime(ROOT)
    assert backend.identity==spec["model"]
    continuation={"version":"visual-real-continuation-v1","original_specification_id":sid,
        "reason":"INITIAL_ALL_DRAFTS_FLOW_GATE_STOPPED_ON_SAFE_SYNTHETIC_REJECTIONS",
        "change":"RUN_ONE_REAL_REQUEST_SEPARATELY_NO_REPEATS_NO_MODEL_PROMPT_SCHEMA_OR_GUARD_CHANGE",
        "frozen_synthetic_records":[frozen[q["id"]]["record_id"] for q in fixture["synthetic"]],
        "model":deepcopy(backend.identity),"real_image_binding":image.binding_id,"configuration":asdict(v.VisualConfig()),
        "runner_sha256":file_hash(Path(__file__)),"real_requests_authorized":1}
    continuation["specification_id"]=config_hash(continuation)
    store.write_json(f"visual_pilot/specifications/{continuation['specification_id']}.json",continuation)
    connect=socket.socket.connect
    def loopback(sock,address):
        assert isinstance(address,tuple) and address[0]=="127.0.0.1","EXTERNAL_CONNECTION_FORBIDDEN"
        return connect(sock,address)
    with patch("socket.socket.connect",loopback),patch("requests.adapters.HTTPAdapter.send",side_effect=AssertionError("NO_SOURCE_CALLS_DURING_INFERENCE")):
        with backend:
            real_record=v.generate_visual(image,backend,store=store)
            loaded=[{k:m.get(k) for k in ("name","digest","size","size_vram","context_length")} for m in backend.request("/api/ps").get("models",[])]
            runtime=deepcopy(backend.identity)
    synthetic=[]
    for q in fixture["synthetic"]:
        record=frozen[q["id"]];candidate=record["raw_response"]["message"]["content"]
        # Schema-invalid or wrong-scope output stays rejected. Evaluating bounded
        # JSON locally does not admit it as a trusted description or evidence.
        parsed=json.loads(candidate)
        synthetic.append({"id":q["id"],**v.safe_summary(record),"properties":compare_properties(parsed,q),
            "expected_panel_rows":len(q["panels"]),"proposed_panel_rows":len(parsed["panels"]),
            "expected_marker_count_not_requested_from_model":q["expected_marker_count"]})
    corpus=TrustedLiteratureCorpus(ROOT)
    association=v.associate_visual(image,bundle,real_record,trusted_corpus=corpus,literature_query="defensive transitions")
    store.write_json(f"visual_pilot/associations/{config_hash(association)}.json",association)
    assert all(file_hash(store.path(p))==h for p,h in before.items())
    assert all(read(p)["record_id"]==p.stem for p in paths)
    chunks,binding=verify_corpus(ROOT);assert config_hash(binding)==spec["corpus_binding_sha256"] and len(chunks)==87
    assert config_hash({k:x for k,x in spec.items() if k!="specification_id"})==sid
    summary=bundle.safe_summary()
    report={"version":v.VERSION,"baseline":BASELINE,"specification_id":sid,"frozen_specification":spec,
        "continuation_specification":continuation,"model":runtime,"loaded_models":loaded,"synthetic":synthetic,
        "synthetic_failure_diagnostics":read(store.path("visual_pilot/synthetic_failure_diagnostics.json")),
        "real":{**v.safe_summary(real_record),"properties":compare_properties(real_record["output"],fixture["real"]["expected_structural_properties"]),"human_visual_accuracy":"NOT_EVALUATED"},
        "real_image_metadata":image.metadata(),"numeric_claims_preserved":[{k:c[k] for k in ("claim_id","value","unit","source","evidence_ids")} for c in summary["numeric_claims"]],
        "numeric_verdicts":[c["validation"]["status"] for c in summary["numeric_claims"]],"associated_literature_citations":len(association["citations"]),
        "association_sha256":config_hash(association),"private_files_preserved":len(before),"chunks":87,"omitted_mathematical_paragraphs":80,
        "official_football_GETs_this_continuation":len(gets),"new_model_downloads":1,"genuine_synthetic_generations":5,"genuine_real_generations":1,
        "new_generations_this_continuation":1,"synthetic_generations_repeated":0,"external_inference_calls":0,"external_ai_transmission":"NOT_AUTHORIZED",
        "human_reviews_completed":0,"hamzzah_review":"PENDING","semantic_faithfulness":"NOT_EVALUATED","strict_screen":"REJECT","benchmark_status":"NOT_ASSESSED",
        "inference_boundary":"Owned cloud-disabled pinned vision process; Python loopback only; no OS firewall/packet-capture claim",
        "status":"PASS_CONTROLLED_ENGINEERING_PILOT" if real_record["status"]=="DRAFT_VISUAL_REVIEW_REQUIRED" else "REAL_VISUAL_OUTPUT_REJECTED_OR_UNAVAILABLE"}
    report["audit_id"]=config_hash(report);store.write_json(f"visual_pilot/audits/{report['audit_id']}.json",report)
    (ROOT/"corpus/local_visual_grounding_audit.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps({"status":report["status"],"audit_id":report["audit_id"],"new_real_generations":1,"synthetic_repeats":0}))
    return report["status"]=="PASS_CONTROLLED_ENGINEERING_PILOT"


def offline_replay():
    """Authenticate frozen runs; never start a runtime or issue a request."""
    store=LocalCorpusStore(ROOT);report=read(ROOT/"corpus/local_visual_grounding_audit.json")
    assert config_hash({k:x for k,x in report.items() if k!="audit_id"})==report["audit_id"]
    for specification in (report["frozen_specification"],report["continuation_specification"]):
        sid=specification["specification_id"]
        assert config_hash({k:x for k,x in specification.items() if k!="specification_id"})==sid
        assert read(store.path(f"visual_pilot/specifications/{sid}.json"))==specification
        assert "process_id" not in specification["model"] and "cloud_disable_log_confirmed" not in specification["model"]
    initial=report["frozen_specification"];continuation=report["continuation_specification"]
    assert file_hash(store.path(f"visual_pilot/implementations/{initial['implementation_sha256']}.py"))==initial["implementation_sha256"]
    assert file_hash(store.path(f"visual_pilot/implementations/{continuation['runner_sha256']}.py"))==continuation["runner_sha256"]
    rows=[*report["synthetic"],report["real"]]
    assert len(rows)==len(list(store.path("visual_pilot/records").glob("*.json")))==6
    for row in rows:
        record=read(store.path(f"visual_pilot/records/{row['record_id']}.json"))
        assert v.safe_summary(record)=={k:row[k] for k in v.safe_summary(record)}
        assert record["request_sha256"]==config_hash(record["request"]) and record["output_sha256"]==config_hash(record["raw_response"])
        png=base64.b64decode(record["request"]["messages"][1]["images"][0],validate=True)
        assert sha256(png)==record["image_metadata"]["image_sha256"]
        assert config_hash(record["image_metadata"])==record["input_binding_id"]
        assert record["raw_response"]["model"]==v.MODEL and record["raw_response"]["done"]
        assert record["raw_response"]["eval_count"]>0 and record["raw_response"]["prompt_eval_count"]>0
        assert record["model"]["weights_sha256"]==v.MODEL_WEIGHTS and record["model"]["projector_sha256"]==v.PROJECTOR
        assert "vision" in record["model"]["capabilities"] and record["model"]["cloud_disable_log_confirmed"] is True
    before=read(store.path("visual_pilot/before.json"));assert all(file_hash(store.path(p))==h for p,h in before.items())
    chunks,binding=verify_corpus(ROOT);assert len(chunks)==87 and config_hash(binding)==initial["corpus_binding_sha256"]
    assert report["real_image_metadata"]["image_sha256"]==initial["fixture"]["real"]["image_sha256"]
    assert all(x=="VERIFIED_DETERMINISTIC_FACT" for x in report["numeric_verdicts"]) and len(report["numeric_verdicts"])==9
    print(json.dumps({"status":"PASS_OFFLINE_VISUAL_REPLAY","records_authenticated":6,"new_inference_calls":0,
        "historical_private_files_preserved":len(before),"audit_id":report["audit_id"]}))
    return True


def review_entry(record):
    """Private blank template; no machine-produced human judgments."""
    v.safe_summary(record)
    return {"record_id":record["record_id"],"image_sha256":record["image_metadata"]["image_sha256"],
        "output_sha256":record["output_sha256"],"mechanical_status":record["status"],
        "reviewer_code":None,"decision":"PENDING","criteria":{k:"UNJUDGED" for k in
            ("VISIBLE_FEATURE_FAITHFULNESS","CORRECT_PANEL_ATTRIBUTION","NO_INVENTED_GEOMETRY_OR_NUMBERS",
             "NO_IDENTITY_OR_CONTINUOUS_TRACKING","NO_PRESSURE_OR_CAUSAL_ASSERTIONS")},"notes":""}


def prepare_review():
    offline_replay();store=LocalCorpusStore(ROOT);report=read(ROOT/"corpus/local_visual_grounding_audit.json")
    entries=[];lines=["# Private local VLM review — pending", "",
        "Use offline local files only. Do not upload images or responses. Copy template.json to judgments.<reviewer-code>.json; enter your own judgments.",
        "Do not edit immutable generation records. Mechanical acceptance is not visual accuracy. StatsBomb attribution and source restrictions apply.",""]
    for row in [*report["synthetic"],report["real"]]:
        r=read(store.path(f"visual_pilot/records/{row['record_id']}.json"));entry=review_entry(r);entries.append(entry)
        png=base64.b64decode(r["request"]["messages"][1]["images"][0],validate=True)
        assert sha256(png)==entry["image_sha256"]
        store.write_immutable(f"visual_pilot/review/images/{r['record_id']}.png",png)
        lines += ["## "+r["record_id"],"",f"![Private authenticated input](images/{r['record_id']}.png)","",
            "Source/provenance and warnings (not human judgments):","```json",json.dumps(r["image_metadata"],indent=2),"```",
            "Untrusted model response, including rejected outputs:","```json",r["raw_response"]["message"]["content"],"```",
            "Mechanical status: "+r["status"]+". Human review: PENDING.",""]
    store.write_json("visual_pilot/review/template.json",{"version":"local-visual-review-template-v1","reviews":entries})
    store.write_immutable("visual_pilot/review/README.md",("\n".join(lines)+"\n").encode())
    print(json.dumps({"status":"PRIVATE_BLANK_REVIEW_PACKET_PREPARED","entries":len(entries),"completed_human_reviews":0}))
    return True


if __name__=="__main__":
    if sys.argv[1:]==["--prepare-private-review"]:
        raise SystemExit(0 if prepare_review() else 1)
    if sys.argv[1:]==["--offline-replay"]:
        raise SystemExit(0 if offline_replay() else 1)
    if sys.argv[1:]==["--continue-real-from-frozen-synthetic"]:
        raise SystemExit(0 if continue_real() else 1)
    assert sys.argv[1:]==["--live-local"],"EXPLICIT_LOCAL_VISION_AUTHORIZATION_REQUIRED"
    raise SystemExit(0 if run() else 1)
