"""Explicit live football GETs, cached literature only, metadata-only stdout."""
from contextlib import ExitStack
import json
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
from urllib.parse import urlsplit

import requests
import requests_cache

from tacticscopilot.ai.contextual_retrieval import load_context_index
from tacticscopilot.ai.document_extraction import config_hash, sha256
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.local_llm_review import _frozen, diagnose_frozen
from tacticscopilot.ai.retrieval_index import _read_json, load_index, verify_corpus
from tacticscopilot.integration.local_case import create_local_host
from smoke_literature_adapter import QUERIES
from smoke_spatial import baseline_inventory

MATCH_ID = 3869117
SELECTION_RULE = "FIXED_NON_PILOT_MATCH_3869117_EARLIEST_FRAME_COMPLETE_SEMANTIC_CANDIDATE_BY_PERIOD_T0_INDEX_ID_V1"


def check(value):
    if not value: raise AssertionError("LOCAL_JOINT_SMOKE_MISMATCH")


def run(root, *, allow_live=False):
    if not allow_live: raise ValueError("EXPLICIT_LIVE_SOURCE_AUTHORIZATION_REQUIRED")
    root=Path(root).resolve(); store=LocalCorpusStore(root)
    requests_seen=[]; transport_requests=[]
    original_cached_request=requests_cache.CachedSession.request
    original_send=requests.adapters.HTTPAdapter.send
    def allowed(method,url):
        parsed=urlsplit(url)
        check(method.upper()=="GET" and parsed.scheme=="https" and parsed.hostname=="raw.githubusercontent.com"
              and parsed.path.startswith("/statsbomb/open-data/") and not parsed.query and not parsed.fragment
              and not parsed.username and not parsed.password)
        return parsed.path
    def official_get(session,method,url,**kwargs):
        requests_seen.append(allowed(method,url))
        return original_cached_request(session,method,url,**kwargs)
    def transport_send(adapter,request,**kwargs):
        transport_requests.append(allowed(request.method,request.url))
        check(request.body is None and "Authorization" not in request.headers)
        return original_send(adapter,request,**kwargs)
    with ExitStack() as guards:
        # install_cache replaces Session bindings. Patch the stable cached base
        # and the actual HTTP transport rather than the replaceable alias.
        guards.enter_context(patch("requests_cache.CachedSession.request",official_get))
        guards.enter_context(patch("requests.adapters.HTTPAdapter.send",transport_send))
        for name in ("urllib.request.urlopen", "tacticscopilot.ai.document_ingestion.download",
                     "tacticscopilot.ai.local_llm_context.LocalOllama.__init__",
                     "tacticscopilot.ai.local_llm_context.LocalOllama.generate",
                     "tacticscopilot.ai.local_llm_context.produce_record"):
            guards.enter_context(patch(name,side_effect=AssertionError("Article acquisition/model forbidden")))
        prior=_read_json(store.path("joint_integration/before.json"))
        check(all(sha256(store.path(p).read_bytes())==h for p,h in prior.items()))
        chunks,binding=verify_corpus(root)
        check(len(chunks)==87 and sum(s["counts"]["quarantined_research_paragraphs"] for s in binding["sources"])==80)
        old=_read_json(root/"corpus/authenticated_literature_adapter_audit.json")
        check(config_hash(binding)==old["corpus_binding_sha256"])
        load_index(root,old["baseline_index_id"])
        load_context_index(root,old["structural_index_id"],old["baseline_index_id"])
        _, frozen, _, records=_frozen(root)
        diagnostics=diagnose_frozen(root)
        check(len(records)==8 and sum(r["outcome"]=="GENERATED_REVIEW_REQUIRED" for r in records)==2
              and sum(r["outcome"]=="REJECTED" for r in records)==6)
        for index_id in (old["original_pilot_index_id"],old["updated_pilot_index_id"]):
            check(config_hash(_read_json(store.path(f"llm_pilot/indices/{index_id}.json")))==index_id)
        packet=_read_json(root/"corpus/local_llm_review_integrity_audit.json")["private_packet"]
        template=_read_json(store.path(packet["template_relative_path"]))
        check(all(r["decision"]=="PENDING" and set(r["criteria"].values())=={"UNJUDGED"} for r in template["records"]))
        historical=baseline_inventory()
        totals={"matches":len(historical),"events":sum(r[1][0] for r in historical.values()),
            "frames":sum(r[1][1] for r in historical.values()),"semantic":sum(r[1][3] for r in historical.values()),
            "complete":sum(r[1][4] for r in historical.values())}
        check(totals=={"matches":15,"events":59869,"frames":51413,"semantic":44,"complete":31})
        host=create_local_host(root); service=host._football
        discovery=service.invoke("find_transition_events",{"match_id":MATCH_ID,"limit":20})
        if not discovery["ok"]:
            return {"status":"BLOCKED_REAL_SOURCE","error_code":discovery["error"]["code"],"selection_rule":SELECTION_RULE}
        check(discovery["result"]["next_offset"] is None)
        candidates=sorted((c for c in discovery["result"]["candidates"] if c["all_selected_frames_available"]),
                          key=lambda c:(c["panels"]["T0"]["period"],c["panels"]["T0"]["index"],c["candidate_id"]))
        check(bool(candidates) and MATCH_ID not in (3869519,3869685))
        selected=candidates[0]
        # Freeze selection before querying metrics, rendering or viewing results.
        selection={"rule":SELECTION_RULE,"match_id":MATCH_ID,"candidate_id":selected["candidate_id"],"panels":selected["panels"]}
        store.write_json("joint_integration/selection_v1.json",selection)
        entry=service._cache[MATCH_ID]
        input_hash=config_hash({k:entry[k] for k in ("events","frames","discovery")})
        start=perf_counter(); result=host.run(MATCH_ID,selected["candidate_id"],"defensive transitions",top_k=3)
        seconds=perf_counter()-start
        if result["status"]!="AVAILABLE_WITH_LIMITATIONS":
            return {"status":"BLOCKED_REAL_SLICE","error":result["error"],"selection_rule":SELECTION_RULE}
        repeated=host.run(MATCH_ID,selected["candidate_id"],"defensive transitions",top_k=3)
        check(config_hash(result)==config_hash(repeated))
        check(config_hash({k:entry[k] for k in ("events","frames","discovery")})==input_hash)
        check(all(sha256(store.path(p).read_bytes())==h for p,h in prior.items()))
        # Repeat the Step 2.8 metadata response fingerprints in the joint runtime.
        response_checks=0
        for row in old["search_conditions"]:
            query=dict(QUERIES)[row["query_id"]]
            response=host._literature.search(query,row["mode"],3)
            check(config_hash(response)==row["safe_response_sha256"]); response_checks+=1
        encoded=json.dumps(result)
        for chunk in chunks: check(chunk["text"] not in encoded)
        for key in ('"location"','"freeze_frame"','"visible_area"','"png"','"base64"','"text":','"context":','"prompt":'):
            check(key not in encoded)
        check(len(requests_seen)>0 and len(transport_requests)>0)
        report={"status":"PASS_WITH_EXPLICIT_TRUST_LIMITATIONS","version":result["integration_version"],
            "hadi_baseline":"250a76f67da148049a3a95528393ce4107ad5a25",
            "hamzzah_baseline":"11eae960274c2e208d9fce8b9ba07a7478a7147c",
            "merge_commit":"b05f4de31d6d3d5416bbca357c359a76153b24ab", "selection":selection,
            "dataset_revision":result["football_source"]["revision"],"new_live_match_count":1,
            "live_match_events":len(entry["events"]),"live_match_frames":len(entry["frames"]),
            "live_match_discovery":discovery["result"]["discovery_summary"],
            "historical_inventory_reconciled_not_redownloaded":totals,
            "historical_nonpilot_candidates":29,"historical_strict_pass_reject_review":[4,24,1],
            "historical_source_anomalies":"UNRESOLVED_UNCHANGED", "full_201_call_smoke_rerun":False,
            "panels":[{"label":p["label"],"source":p["source"],"metrics":p["metrics"],
                "warnings":p["source_issue_codes"]} for p in result["football_source"]["panels"]],
            "storyboard":result["storyboard"],"literature_citation_count":len(result["literature"]["citations"]),
            "literature_evidence_ids":[h["evidence"]["evidence_id"] for h in result["literature"]["citations"]],
            "source_chunk_counts":old["source_chunk_counts"], "omitted_mathematical_paragraphs":80,
            "literature_response_hashes_reproduced":response_checks,"frozen_real_generations":8,
            "guard_passing":2,"rejected":6,"human_reviews_completed":0,
            "historical_artifacts_unchanged":len(prior),"corpus_binding_sha256":config_hash(binding),
            "baseline_index_id":old["baseline_index_id"],"structural_index_id":old["structural_index_id"],
            "original_pilot_index_id":old["original_pilot_index_id"],"updated_pilot_index_id":old["updated_pilot_index_id"],
            "football_registry_status":result["football_registry_status"],"football_claim_verdict":None,
            "scientific_warnings":result["scientific_warnings"],"unavailable_information":result["unavailable_information"],
            "real_corpus_relevance_accuracy":"NOT_EVALUATED","semantic_entailment":"NOT_EVALUATED",
            "new_model_generations":0,"article_downloads":0,"images_or_raw_datasets_persisted":0,
            "source_requests_including_cache":len(requests_seen), "source_http_transport_gets":len(transport_requests),
            "request_guard_version":"CACHED_BASE_AND_HTTP_TRANSPORT_V2", "external_ai_transmission":"NOT_AUTHORIZED",
            "benchmark_status":"NOT_ASSESSED","envelope_sha256":config_hash(result),
            "elapsed_seconds_including_literature_reauthentication":seconds}
        store.write_json(f"joint_integration/audits/{config_hash(report)}.json",report)
        return report


if __name__=="__main__":
    import sys
    import warnings
    from statsbombpy.api_client import NoAuthWarning
    warnings.filterwarnings("ignore",category=NoAuthWarning)
    try:
        result=run(Path(__file__).resolve().parents[1],allow_live=sys.argv[1:]==["--live"])
        print(json.dumps(result,sort_keys=True,indent=2))
        raise SystemExit(0 if result["status"]=="PASS_WITH_EXPLICIT_TRUST_LIMITATIONS" else 2)
    except (ValueError,KeyError,TypeError,AssertionError,OSError):
        print(json.dumps({"status":"FAILED","reason":"LOCAL_JOINT_SMOKE_CHECK_FAILED"}))
        raise SystemExit(1) from None
