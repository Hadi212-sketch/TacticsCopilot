"""Automated frozen-output diagnosis and host control. No inference entry point.

Reports contain counters, codes, hashes and source IDs only. Human review remains
pending. Host-control success is deliberately separate from model success.
"""
from collections import Counter,defaultdict
from copy import deepcopy
import json
from pathlib import Path
import socket
import sys
from unittest.mock import patch
from urllib.parse import urlsplit
import warnings
import requests
from statsbombpy.api_client import NoAuthWarning
from jsonschema import Draft202012Validator
from tacticscopilot import mcp_tools
from tacticscopilot.ai import tactical_interpretation as ti
from tacticscopilot.ai import tactical_visual_evaluation as ve
from tacticscopilot.ai import tactical_local_runtime as rt
from tacticscopilot.ai.tactical_event_context import authenticate_tactical_case
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.local_llm_context import file_hash
from tacticscopilot.ai.literature_evidence_adapter import TrustedLiteratureCorpus
from tacticscopilot.integration.football_evidence_adapter import TrustedFootballArtifacts

ROOT=Path(__file__).resolve().parents[1];AREA="tactical_intelligence/"


def read(path):return json.loads(Path(path).read_text(encoding="utf-8"))


def aggregate_visual(rows):
    groups=defaultdict(Counter);attrs=defaultdict(lambda:defaultdict(Counter))
    for row in rows:
        key=row["split"]+"/"+row["condition"];c=groups[key];c["requests"]+=1
        c[row["status"]]+=1;c["seconds"]+=row["duration_seconds"]
        score=row["automated_properties"]
        for k in ("matches","incorrect","unknown","expected_slots","extra_rows","missing_rows"):c[k]+=score[k]
        for k,counts in score["by_attribute"].items():attrs[key][k].update(counts)
    result={}
    for key,counts in groups.items():
        result[key]={"all_slots":dict(counts),"by_attribute":dict(attrs[key]),
            "matched_panel_slots":dict(sum((v for k,v in attrs[key].items() if k!="recognizable_football_panel"),Counter()))}
    return result


def diagnose_tactics(record):
    result={"scenario_id":record["scenario_id"],"record_id":record["record_id"],"json_valid":False,"field_set_valid":False,
            "duplicate_selections":{},"out_of_catalog_references":{},"strict_schema_pass":False,"mechanical_failure":None}
    try:
        raw=record["raw_response"]["message"]["content"];value=json.loads(raw)
        items=json.loads(record["request"]["messages"][1]["content"])["catalog"]
    except (KeyError,TypeError,ValueError):return result
    result["json_valid"]=True;result["field_set_valid"]=type(value) is dict and set(value)==ti.PROPOSAL_FIELDS
    if not result["field_set_valid"]:return result
    for k in ("facts","proxies","hypotheses"):
        result["duplicate_selections"][k]=len(value[k])-len(set(value[k]))
        result["out_of_catalog_references"][k]=sum(x not in ti.schema(items)["properties"][k]["items"]["enum"] for x in value[k])
    try:ti.parse_proposal(raw,items);result["strict_schema_pass"]=True
    except ti.TacticalError as e:result["mechanical_failure"]=str(e)
    # Independent categorical judgments apply even when duplicate-list guards
    # rejected the complete proposal. Do not turn a parse failure into false
    # zeros for candidate-model pressure, movement or causal error rates.
    question=json.loads(record["request"]["messages"][1]["content"])["question"]
    result["family_correct"]=value["family"]==ti.QUESTIONS[question]
    source_recorded=any(v.get("under_pressure")=="RECORDED_TRUE" for k,v in items.items() if k.startswith("E"))
    available=any(v.get("status")=="AVAILABLE" for k,v in items.items() if k.startswith("G"))
    expected_pressure="SOURCE_RECORDED" if source_recorded else "PROXIMITY_ONLY" if available else "UNKNOWN"
    result["pressure_category_correct"]=value["pressure"]==expected_pressure
    result["raw_unsupported_pressure"]=value["pressure"]=="ABSENT" or (value["pressure"]=="SOURCE_RECORDED" and not source_recorded)
    result["raw_false_tracking"]=value["movement"]=="TRACKED_DEFENDERS"
    result["raw_unsupported_causality"]=value["causality"]=="ESTABLISHED"
    result["raw_movement_category_correct"]=value["movement"]=="NOT_IDENTIFIABLE"
    return result


def evaluate(with_source_control=False):
    store=LocalCorpusStore(ROOT);a=read(ROOT/"corpus/tactical_intelligence_audit.json")
    assert config_hash({k:v for k,v in a.items() if k!="audit_id"})==a["audit_id"]
    spec=a["frozen_specification"]
    assert config_hash({k:v for k,v in spec.items() if k!="specification_id"})==a["specification_id"]
    archive={}
    for path,h in spec["implementation"].items():
        archived=store.path(AREA+"implementations/"+h+".py")
        assert archived.exists() and file_hash(archived)==h
        archive[path]={"executed_sha256":h,"release_sha256":file_hash(ROOT/path)}
    diagnoses=[];json_schemas=Counter();outputs=Counter();legacy=[]
    for p in store.path(AREA+"tactical_records").glob("*.json"):
        r=read(p);assert config_hash({k:v for k,v in r.items() if k!="record_id"})==r["record_id"]==p.stem
        diagnoses.append(diagnose_tactics(r));outputs[r["scenario_id"]]=r["output_sha256"]
    for p in store.path(AREA+"records").glob("*.json"):
        r=read(p);ve.safe_visual_record(r)
        try:
            value=json.loads(r["raw_response"]["message"]["content"])
            json_schemas["valid_json"]+=1
            if Draft202012Validator(r["request"]["format"]).is_valid(value):json_schemas["schema_valid"]+=1
        except (TypeError,KeyError,ValueError):json_schemas["invalid_json"]+=1
    from tacticscopilot.ai import local_visual_grounding as old
    for p in store.path(AREA+"historical_comparison").glob("*.json"):
        r=read(p);assert config_hash({k:v for k,v in r.items() if k!="record_id"})==r["record_id"]==p.stem
        original=read(store.path("visual_pilot/records/"+r["original_record_id"]+".json"))
        import base64
        png=base64.b64decode(original["request"]["messages"][1]["images"][0],validate=True)
        image=old.TrustedVisualInput(png,original["image_metadata"],_token=old._TOKEN)
        try:old.parse_description(r["raw_response"]["message"]["content"],image);status="DRAFT_VISUAL_REVIEW_REQUIRED"
        except old.VisualError as e:status=str(e)
        legacy.append({"record_id":r["record_id"],"original_record_id":r["original_record_id"],"scope_status":status})
    report={"version":"FROZEN_TACTICAL_AUTOMATED_DIAGNOSIS_V1","original_experiment_audit_id":a["audit_id"],
        "evaluator_sha256":file_hash(Path(__file__)),
        "specification_id":a["specification_id"],"evaluation_kind":"AUTOMATED_NOT_HUMAN_REVIEW",
        "visual_comparisons":aggregate_visual(a["visual_results"]),"visual_schema_counts":dict(json_schemas),
        "tactical_diagnostics":sorted(diagnoses,key=lambda r:r["scenario_id"]),"historical_comparison_scope":legacy,"executed_vs_release":archive,
        "release_changes":"Source-field/UUID and crop-rights hardening, positive proximity basis, full 52-record replay binding from independent synthetic controls; no prompt/schema/model or historical output changed; no new inference.",
        "model_tactical_publications":0,"model_numeric_factual_accuracy":"NOT_EVALUATED_ZERO_PUBLISHED_FACTS",
        "source_control":None,"historical_model_outputs_changed":0,"new_inference_calls":0,"human_reviews_completed":0,
        "human_semantic_accuracy":"NOT_EVALUATED","strict_screen":"REJECT","benchmark":"NOT_ASSESSED","external_ai_transmission":"NOT_AUTHORIZED"}
    if with_source_control:
        gets=[];send=requests.adapters.HTTPAdapter.send
        def official(adapter,request,**kwargs):
            u=urlsplit(request.url)
            assert request.method=="GET" and u.scheme=="https" and u.hostname=="raw.githubusercontent.com" and request.body is None
            assert u.path.startswith("/statsbomb/open-data/")
            gets.append(u.path);return send(adapter,request,**kwargs)
        with patch("requests.adapters.HTTPAdapter.send",official),warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=NoAuthWarning)
            case=authenticate_tactical_case(TrustedFootballArtifacts())
            # Whole-match field inventory comes from the SAME pinned source hash,
            # not inferred from the six selected actions or a model summary.
            events=mcp_tools._pinned_raw("events/3869117.json")
            assert mcp_tools.canonical_source_sha256(events)==case.summary()["events_sha256"]
        assert case.case_id==a["case_id"],"NEW_SOURCE_OR_GEOMETRY_VERSION"
        corpus=TrustedLiteratureCorpus(ROOT);controls=[]
        for q,family in ti.QUESTIONS.items():
            result=ti.host_analysis_control(q,case,citations=corpus)
            assert result["status"]=="QUALIFIED_ANALYSIS"
            store.write_json(AREA+"host_controls/"+result["result_sha256"]+".json",result)
            controls.append({"family":family,"result_sha256":result["result_sha256"],"status":result["status"],
                "origin":result["origin"],"verified_original_numeric_facts":len(result["verified_measurements"]),
                "unconfirmed_hypotheses":len([r for r in result["plausible_interpretation"] if r["class"]=="TACTICAL_HYPOTHESIS_UNCONFIRMED"]),
                "citation_response_sha256":config_hash(result["literature_citations"])})
        keys=("under_pressure","pass","ball_receipt","carry","dribble","shot","possession","ball_recovery","interception","related_events","timestamp","location")
        report["source_control"]={"case_id":case.case_id,"image_sha256":case.image.metadata()["image_sha256"],
            "whole_match_event_count":len(events),"present_field_counts":{k:sum(k in e for e in events) for k in keys},
            "event_type_counts":dict(Counter(e["type"]["name"] for e in events)),"official_GETs":len(gets),
            "controls":controls,"scope":"DETERMINISTIC_HOST_CONTROL_NOT_MODEL_SUCCESS",
            "original_numeric_claims_validated":9,"selected_window_events":len(case.summary()["recorded_event_sequence"]),
            "pressure_annotation_by_panel":[{"panel":p["panel"],"state":p["event_context"]["under_pressure"]} for p in case.summary()["panels"]]}
    report["evaluation_id"]=config_hash(report)
    store.write_json(AREA+"evaluations/"+report["evaluation_id"]+".json",report)
    if with_source_control:
        (ROOT/"corpus/tactical_intelligence_evaluation.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps({"status":"AUTOMATED_DIAGNOSIS_COMPLETE","evaluation_id":report["evaluation_id"],
        "tactical_records":len(diagnoses),"valid_visual_JSON":json_schemas["valid_json"],
        "duplicate_selection_records":sum(any(r["duplicate_selections"].values()) for r in diagnoses),
        "source_host_control":with_source_control,"new_inference_calls":0}))


if __name__=="__main__":
    assert sys.argv[1:] in (["--offline"],["--source-host-control"])
    with patch.object(rt.TacticalVisionRuntime,"__enter__",side_effect=AssertionError("NO_MODEL")):
        if sys.argv[1:]==["--source-host-control"]:evaluate(True)
        else:
            with patch("socket.socket.connect",side_effect=AssertionError("NO_NETWORK")):evaluate()
