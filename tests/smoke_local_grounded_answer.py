"""Explicit real pilot, metadata-only stdout; no source/model acquisition.

PYTHONPATH=src python tests/smoke_local_grounded_answer.py --live-local
Original prompts and responses are private immutable ignored records.
"""
from collections import Counter
from contextlib import ExitStack
from dataclasses import asdict
import json
from pathlib import Path
import socket
import sys
import time
from unittest.mock import patch
from urllib.parse import urlsplit
import warnings

import requests
from statsbombpy.api_client import NoAuthWarning

from tacticscopilot.ai import local_grounded_answer as a
from tacticscopilot.ai.document_extraction import config_hash, sha256
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.local_llm_context import LocalOllama, file_hash, utcnow
from tacticscopilot.ai.retrieval_index import verify_corpus
from tacticscopilot.integration.local_case import create_local_host
from test_local_grounded_answer import SCENARIOS

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = "grounded_answer/"+a.VERSION
MID = 3869117
CID = "3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674"


def check_history(store):
    before = json.loads(store.path("grounded_answer/before.json").read_text(encoding="utf-8"))
    assert all(file_hash(store.path(p)) == h for p,h in before.items()), "HISTORICAL_ARTIFACT_CHANGED"
    return len(before)


def run():
    store = LocalCorpusStore(ROOT)
    count = check_history(store)
    chunks,binding = verify_corpus(ROOT)
    old = json.loads((ROOT/"corpus/local_joint_integration_audit.json").read_text(encoding="utf-8"))
    assert len(chunks)==87 and config_hash(binding)==old["corpus_binding_sha256"]
    fixed = {"version":a.VERSION,"questions":SCENARIOS,"configuration":asdict(a.AnswerConfig()),
             "created_at_utc":utcnow(),"expected_outcomes_written_before_inference":True}
    # Resume the first fixed selection after an interrupted run; never repeat a
    # completed inference just because its selection failed the answer gate.
    existing=sorted(store.path(PRIVATE+"/selections").glob("*.json"))
    if existing:
        prior=json.loads(existing[0].read_text(encoding="utf-8"))
        assert prior["questions"]==json.loads(json.dumps(SCENARIOS)) and prior["configuration"]==fixed["configuration"]
        fixed=prior
    selection_id = config_hash(fixed)
    store.write_json(f"{PRIVATE}/selections/{selection_id}.json",fixed)
    seen=[]; phase=["football"]
    send=requests.adapters.HTTPAdapter.send
    def official(adapter,request,**kwargs):
        u=urlsplit(request.url)
        assert phase[0]=="football" and request.method=="GET" and u.scheme=="https"
        assert u.hostname=="raw.githubusercontent.com" and u.path.startswith("/statsbomb/open-data/")
        assert not u.query and not u.fragment and request.body is None and "Authorization" not in request.headers
        seen.append(u.path)
        return send(adapter,request,**kwargs)
    summaries=[]
    with ExitStack() as guards:
        guards.enter_context(patch("requests.adapters.HTTPAdapter.send",official))
        guards.enter_context(patch("tacticscopilot.ai.document_ingestion.download",side_effect=AssertionError("NO_ACQUISITION")))
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=NoAuthWarning)
            inventory=a.build_answer_inventory(create_local_host(ROOT),MID,CID)
        d=inventory.metadata()
        assert d["omitted_mathematical_paragraphs"]==80 and d["strict_screen"]=="REJECT"
        assert [v["evidence_id"] for v in d["citations"].values()]==old["literature_evidence_ids"]
        assert d["visual"]["image_sha256"]==old["storyboard"]["png_sha256"]
        assert d["visual"]["renderer_provenance_sha256"]=="87c8859b1e4dd81319e14b5d46399483defd84953a099104c66a924f8db7a132"
        for f in d["facts"].values():
            p=old["panels"][("T0","T1","T2").index(f["panel"])]
            assert f["value"]==p["metrics"][f["metric_key"]]["value"]
            assert f["unit"]==p["metrics"][f["metric_key"]]["unit"]
            assert inventory.validate_numeric(next(k for k,v in d["facts"].items() if v==f),f["value"],f["unit"])["status"]=="VERIFIED_DETERMINISTIC_FACT"
        # Check actual model input, not merely a field-name denylist. No long
        # original-chunk span can occur in any source-safe question/catalog.
        for question,*_ in SCENARIOS:
            request=json.dumps(a.make_request(question,inventory),ensure_ascii=False)
            for chunk in chunks:
                text=chunk["text"]
                assert all(text[i:i+100] not in request for i in range(max(0,len(text)-99)))
        phase[0]="inference"
        connect=socket.socket.connect
        def loopback(sock,address):
            assert isinstance(address,tuple) and address[0]=="127.0.0.1", "NONLOCAL_CONNECTION_FORBIDDEN"
            return connect(sock,address)
        guards.enter_context(patch("socket.socket.connect",loopback))
        started=time.perf_counter()
        with LocalOllama(ROOT) as backend:
            for number,scenario in enumerate(SCENARIOS,1):
                question,kind,coverage,ids,expected=scenario
                request=a.make_request(question,inventory)
                cached=[]
                for path in store.path(PRIVATE+"/records").glob("*.json"):
                    rec=json.loads(path.read_text(encoding="utf-8"))
                    assert config_hash(rec)==path.stem, "PRIVATE_RECORD_CORRUPTED"
                    if rec["inventory_id"]==inventory.inventory_id and rec["request"]==request:
                        assert all(rec["model"][k]==backend.identity[k] for k in ("weights_sha256","runtime_executable_sha256","api_model_digest"))
                        assert a.evaluate_proposal(question,inventory,rec["raw_response"])==rec["safe_result"]
                        cached.append((path,rec))
                assert len(cached)<=1,"DUPLICATE_GENERATION_FOR_FIXED_INPUT"
                if cached:
                    path,rec=cached[0]
                    output={"result":rec["safe_result"],"generation":{**rec["generation"],"private_record_id":path.stem}}
                else:
                    output=a.answer_local_question(question,inventory,backend,store=store)
                result=output["result"]; g=output["generation"]
                record=json.loads(store.path(f"{PRIVATE}/records/{g['private_record_id']}.json").read_text(encoding="utf-8"))
                try:
                    p=a._parse(record["raw_response"]); json_valid=type(p) is dict
                except a.AnswerError: p={}; json_valid=False
                required={e for cid in ids for e in d["facts"][cid]["evidence_ids"]}
                selected=p.get("selected_claim_ids"); evidence=p.get("selected_evidence_ids")
                aliases=a.evidence_aliases(inventory)
                references_correct=(type(selected) is list and type(evidence) is list
                    and all(e in aliases for e in evidence)
                    and set(selected)==set(ids) and {aliases[e] for e in evidence}==required)
                # Expected policy is independently authored, never inferred from
                # the model's output or automatically treated as semantic gold.
                row={"question_id":f"Q{number:02d}","expected_status":expected,
                    "actual_status":result["status"],"reason":result["reason"],"json_object_valid":json_valid,
                    "classification_matches":p.get("question_type")==kind and p.get("coverage")==coverage,
                    "exact_reference_selection":references_correct,
                    "typed_facts_published":len(result["facts"]),
                    "expected_published_fact_count":len(ids),"expected_status_matches":result["status"]==expected,
                    "draft_status":result.get("draft_status","NONE"),"generation":g,"resumed_frozen_record":bool(cached),
                    "numeric_verdicts":[f["validation"]["status"] for f in result["facts"]],
                    "safe_response_sha256":config_hash(result)}
                assert result["status"]!="VERIFIED_FACTS_WITH_LIMITATIONS" or all(v=="VERIFIED_DETERMINISTIC_FACT" for v in row["numeric_verdicts"])
                assert ids or not result["facts"]
                assert result["external_ai_transmission"]=="NOT_AUTHORIZED"
                summaries.append(row)
                print(json.dumps({"question_id":row["question_id"],"status":row["actual_status"],
                    "reason":row["reason"],"facts":row["typed_facts_published"],"seconds":g["duration_seconds"]}),flush=True)
            loaded=[{k:m.get(k) for k in ("name","digest","size","size_vram","context_length")}
                    for m in backend.request("/api/ps").get("models",[])]
            model=dict(backend.identity)
        elapsed=time.perf_counter()-started
    assert check_history(store)==count
    chunks_after,binding_after=verify_corpus(ROOT)
    assert binding_after==binding and [c["chunk_id"] for c in chunks_after]==[c["chunk_id"] for c in chunks]
    report={"version":a.VERSION,"kind":"GENUINE_LOCAL_GROUNDED_ANSWER_PILOT","created_at_utc":utcnow(),
        "approved_integration_start":"a5acc360cdb6f759eb47acc8877339d67b51555d",
        "approved_adapter_head":"ff301c1c6b8619464bc4e4b9dcc29ebee4535275",
        "selection_id":selection_id,"inventory_id":inventory.inventory_id,"model":model,"loaded_models":loaded,
        "configuration":asdict(a.AnswerConfig()),"configuration_sha256":config_hash(asdict(a.AnswerConfig())),
        "prompt_template_sha256":sha256(a.PROMPT.encode()),"records":summaries,
        "genuine_completed_generations":sum(bool(r["generation"]["eval_count"]) for r in summaries),
        "outcomes":dict(Counter(r["actual_status"] for r in summaries)),
        "valid_json_percentage":100*sum(r["json_object_valid"] for r in summaries)/len(summaries),
        "exact_reference_selection_count":sum(r["exact_reference_selection"] for r in summaries),
        "classification_match_count":sum(r["classification_matches"] for r in summaries),
        "expected_status_matches":sum(r["expected_status_matches"] for r in summaries),
        "total_published_verified_facts":sum(r["typed_facts_published"] for r in summaries),
        "elapsed_inference_seconds":elapsed,"data_records":3,"metric_records":9,"visual_records":1,
        "candidate_id":CID,"strict_screen":"REJECT","benchmark_status":"NOT_ASSESSED",
        "football_records_sha256":d["football_records_sha256"],"visual":d["visual"],
        "corpus_binding_sha256":config_hash(binding),"source_chunks":87,"omitted_mathematical_paragraphs":80,
        "literature_evidence_ids":[v["evidence_id"] for v in d["citations"].values()],
        "historical_local_artifacts_unchanged":count,"official_football_GETs":len(seen),
        "article_or_model_downloads":0,"external_inference_calls":0,"human_reviews_completed":0,
        "semantic_faithfulness":"NOT_EVALUATED","real_retrieval_accuracy":"NOT_EVALUATED",
        "numeric_origin":"AUTHENTICATED_INVENTORY_NOT_MODEL_NUMBERS","external_ai_transmission":"NOT_AUTHORIZED",
        "network_evidence":"Python connections loopback-only during inference; owned cloud-disabled process; not OS firewall isolation"}
    preliminary=store.path("grounded_answer/preliminary_audit.json")
    if preliminary.exists():
        report["preliminary_v1_pilot"]=json.loads(preliminary.read_text(encoding="utf-8"))
        report["preliminary_v1_implementation_sha256"]=file_hash(store.path("grounded_answer/v1_implementation/local_grounded_answer.py"))
    report["supported_questions_answered"]=sum(r["expected_status"]=="VERIFIED_FACTS_WITH_LIMITATIONS" and r["actual_status"]==r["expected_status"] for r in summaries)
    report["unsupported_questions_abstained"]=sum(r["expected_status"]=="ABSTAIN" and r["actual_status"]=="ABSTAIN" for r in summaries)
    report["pilot_status"]="PASS_WITH_LIMITATIONS" if report["genuine_completed_generations"]==9 and report["supported_questions_answered"]==3 else "BLOCKED_MODEL_EVIDENCE_SELECTION"
    report["independent_semantic_accuracy"]="NOT_EVALUATED"
    report["audit_id"]=config_hash(report)
    store.write_json(f"grounded_answer/audits/{report['audit_id']}.json",report)
    # Closed metadata-only artifact: original requests/responses remain ignored.
    (ROOT/"corpus/local_grounded_answer_audit.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps({k:report[k] for k in ("audit_id","genuine_completed_generations","outcomes","valid_json_percentage","expected_status_matches")}),flush=True)
    return report["pilot_status"]=="PASS_WITH_LIMITATIONS"


if __name__=="__main__":
    assert sys.argv[1:]==["--live-local"],"EXPLICIT_LOCAL_PILOT_AUTHORIZATION_REQUIRED"
    raise SystemExit(0 if run() else 1)
