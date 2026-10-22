"""Explicit local-only pilot. Stdout is a closed metadata projection, never text.

Usage: python tests/smoke_local_llm.py synthetic|real|verify
Real generation requires a successful genuine synthetic run first. Verification
uses frozen records, not inference. Neither phase downloads any document/model.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

from tacticscopilot.ai.contextual_enrichment import render_structural_fields
from tacticscopilot.ai.document_extraction import config_hash, sha256
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.local_llm_context import (
    LocalOllama, file_hash, generate_selected, produce_record, safe_summary, select_pilot,
    synthetic_chunk, validate_record, utcnow,
)
from tacticscopilot.ai.local_llm_pilot import PilotIndex, compare, review_template, validate_review
from tacticscopilot.ai.retrieval_index import RetrievalError, _read_json, verify_corpus
from smoke_retrieval import QUERIES, independent_scores

ROOT = Path(__file__).resolve().parents[1]


def write_audit(store, name, payload):
    report = {**payload, "audit_id": config_hash(payload)}
    store.write_json(f"llm_pilot/audits/{report['audit_id']}.json", report)
    # A source-free pointer is mutable; all actual records/reports are immutable.
    store.path(f"llm_pilot/{name}.json").write_text(json.dumps({"audit_id": report["audit_id"]}), encoding="utf-8")
    return report


def load_audit(store, name):
    pointer = _read_json(store.path(f"llm_pilot/{name}.json"))
    report = _read_json(store.path(f"llm_pilot/audits/{pointer['audit_id']}.json"))
    if config_hash({k: v for k, v in report.items() if k != "audit_id"}) != pointer["audit_id"]:
        raise RetrievalError("PILOT_AUDIT_CORRUPTED")
    return report


def runtime_status(backend):
    ps = backend.request("/api/ps")
    # Closed projection: no model template or generated response fields.
    return [{k: item.get(k) for k in ("name", "digest", "size", "size_vram", "context_length")}
            for item in ps.get("models", [])]


def synthetic(root):
    store = LocalCorpusStore(root)
    fixture = _read_json(root/"tests/fixtures/structural_retrieval.json")
    originals, structural, generated, summaries = {}, {}, {}, []
    with LocalOllama(root) as backend:
        for key, item in sorted(fixture["documents"].items()):
            chunk = synthetic_chunk(key, item)
            record = produce_record(chunk, backend, scope="SYNTHETIC_OWNED_FIXTURE")
            validate_record(record, chunk)
            store.write_json(f"llm_pilot/records/{record['record_id']}.json", record)
            originals[key] = item["text"]
            structural[key] = render_structural_fields(item["fields"])[0]
            generated[key] = record["output"]["context"] if record["outcome"] == "GENERATED_REVIEW_REQUIRED" else ""
            summary = safe_summary(record); summaries.append(summary)
            print(json.dumps({"synthetic_progress": len(summaries), "outcome": summary["outcome"],
                              "duration_seconds": summary["duration_seconds"], "guards": summary["validation_errors"]}), flush=True)
        status = runtime_status(backend)
        model = dict(backend.identity)
    outcome_counts = dict(Counter(s["outcome"] for s in summaries))
    if not outcome_counts.get("GENERATED_REVIEW_REQUIRED") or any(not s["genuine_local_execution"] for s in summaries):
        raise RetrievalError("GENUINE_SYNTHETIC_PILOT_NOT_SUCCESSFUL")
    report = write_audit(store, "synthetic", {"kind": "GENUINE_LOCAL_SYNTHETIC_PILOT", "created_at_utc": utcnow(),
        "fixture_sha256": file_hash(root/"tests/fixtures/structural_retrieval.json"), "model": model,
        "runtime_loaded_models": status, "records": summaries, "outcome_counts": outcome_counts,
        "comparison": compare(originals, structural, generated, fixture["queries"]),
        "real_retrieval_accuracy": "NOT_EVALUATED", "human_reviews": 0})
    return {"audit_id": report["audit_id"], "outcome_counts": outcome_counts}


def real(root):
    store = LocalCorpusStore(root)
    preflight = load_audit(store, "synthetic")
    if preflight["kind"] != "GENUINE_LOCAL_SYNTHETIC_PILOT" or not preflight["outcome_counts"].get("GENERATED_REVIEW_REQUIRED"):
        raise RetrievalError("GENUINE_SYNTHETIC_PREFLIGHT_REQUIRED")
    chunks, binding = verify_corpus(root)
    selection = select_pilot(chunks, binding)
    # Freeze before starting the local model and before seeing any real output.
    store.write_json(f"llm_pilot/selections/{selection['selection_id']}.json", selection)
    frozen_at = utcnow()
    with LocalOllama(root) as backend:
        records = generate_selected(root, selection, backend)
        model = dict(backend.identity)
        status = runtime_status(backend)
    index = PilotIndex(root, selection, records)
    queries = [{"query_id": key, "query": q} for key, q in QUERIES.items()]
    comparison = compare(index._originals, index._structural, index._generated, queries)
    # Separate fresh object + immutable cache reload; rechecks the real gate.
    reloaded = PilotIndex(root, selection, records)
    if reloaded.index_id != index.index_id:
        raise RetrievalError("PILOT_CACHE_NOT_REPEATABLE")
    export_checks = 0
    from smoke_contextual import no_content_export
    for condition in comparison["conditions"]:
        response = reloaded.search(QUERIES["transition"], condition)
        no_content_export(response)
        if response != index.search(QUERIES["transition"], condition):
            raise RetrievalError("PILOT_SEARCH_NOT_REPEATABLE")
        export_checks += 1
    # Independent existing scoring implementation, including changed statistics.
    checked = 0
    for texts in (index._originals, {k: index._structural[k]+"\n\n"+v for k, v in index._originals.items()},
                  {k: index._generated[k]+"\n\n"+v if index._generated[k] else v for k, v in index._originals.items()}):
        sample = [{"chunk_id": k, "text": v} for k, v in texts.items()]
        independent = independent_scores(sample, QUERIES["transition"])
        from tacticscopilot.ai.retrieval_index import LexicalEngine
        for mode in ("BM25", "TFIDF_LEXICAL_VECTOR"):
            for row in LexicalEngine(texts).rank(QUERIES["transition"], mode):
                expected = independent[row["chunk_id"]][mode]
                if abs(row["score"]-expected) > 1e-12:
                    raise RetrievalError("PILOT_INDEPENDENT_SCORE_MISMATCH")
                checked += 1
    template = review_template(selection, records, "HR01")
    validate_review(template, selection, records)
    store.write_json(f"llm_pilot/reviews/{selection['selection_id']}/HR01.template.json", template)
    summaries = [safe_summary(r) for r in records]
    report = write_audit(store, "real", {"kind": "GENUINE_LOCAL_REAL_PILOT", "created_at_utc": utcnow(),
        "selection_frozen_at_utc": frozen_at, "selection": selection, "synthetic_preflight_audit_id": preflight["audit_id"],
        "model": model, "runtime_loaded_models": status, "records": summaries,
        "outcome_counts": dict(Counter(s["outcome"] for s in summaries)), "source_distribution": dict(Counter(s["source_id"] for s in summaries)),
        "index_id": index.index_id, "comparison": comparison, "independent_score_checks": checked,
        "model_facing_export_checks": export_checks, "real_retrieval_accuracy": "NOT_EVALUATED", "human_reviews": 0,
        "scientific_status": "REVIEW_REQUIRED", "external_ai_transmission": "NOT_AUTHORIZED"})
    return {"audit_id": report["audit_id"], "outcome_counts": report["outcome_counts"], "index_id": index.index_id}


def verify(root):
    store = LocalCorpusStore(root)
    report = load_audit(store, "real")
    records = [_read_json(store.path(f"llm_pilot/records/{r['record_id']}.json")) for r in report["records"]]
    index = PilotIndex(root, report["selection"], records)
    if index.index_id != report["index_id"]:
        raise RetrievalError("FROZEN_PILOT_IMPLEMENTATION_CHANGED")
    return {"status": "PASS", "index_id": index.index_id, "original_chunks": len(verify_corpus(root)[0]),
            "genuine_generations": sum(r["model"]["genuine_local_execution"] for r in records), "human_reviews": 0}


def report(root):
    """Rebuild a content-free audit from immutable local evidence, no inference."""
    verify(root)
    store = LocalCorpusStore(root)
    real_report, syn = load_audit(store, "real"), load_audit(store, "synthetic")
    chunks, binding = verify_corpus(root)
    by_id = {c["chunk_id"]: c for c in chunks}
    records = [_read_json(store.path(f"llm_pilot/records/{r['record_id']}.json")) for r in real_report["records"]]
    for row in records:
        validate_record(row, by_id[row["evidence"]["chunk_id"]])
        if row["created_at_utc"] < real_report["selection_frozen_at_utc"]:
            raise RetrievalError("SELECTION_NOT_FROZEN_BEFORE_GENERATION")
    snapshot = next(store.path("audits").glob("step25-before-*.json"))
    before = _read_json(snapshot)
    if any(not store.path(p).is_file() or file_hash(store.path(p)) != digest for p, digest in before.items()):
        raise RetrievalError("PREEXISTING_LOCAL_ARTIFACT_CHANGED")
    old = _read_json(next(store.path("llm_pilot/verification").glob("step24-*.json")))
    if old["status"] != "PASS" or old["historical_baseline_responses_preserved"] != 24:
        raise RetrievalError("APPROVED_BASELINE_NOT_PRESERVED")
    results = {}
    for name, data in real_report["comparison"]["conditions"].items():
        mode = name.split("_", 1)[1] if not name.startswith("LOCAL_LLM_") else name.removeprefix("LOCAL_LLM_")
        baseline = real_report["comparison"]["conditions"]["BASELINE_"+mode]["queries"]
        rows = data["queries"]
        results[name] = {"accuracy": "NOT_EVALUATED", "coverage": data["coverage"],
            "mean_lexical_query_seconds": data["mean_query_seconds"],
            "source_diversity_top3": len({h["chunk_id"].split(":")[0] for q in rows for h in q["ranking"]}),
            "top3_changed_queries_vs_baseline": sum([h["chunk_id"] for h in q["ranking"]] != [h["chunk_id"] for h in b["ranking"]]
                                                     for q, b in zip(rows, baseline)),
            "negative_controls": {q["query_id"]: q["status"] for q in rows if "negative-control" in q["query_id"]},
            "rankings_sha256": config_hash({"rankings": [q["ranking"] for q in rows]})}
    syn_metrics = {name: {"accuracy": d["accuracy"], "coverage": d["coverage"],
        "mean_lexical_query_seconds": d["mean_query_seconds"],
        "zero_relevance_false_matches": sum(not q["relevance"] and row["status"] == "MATCH" for q, row in
            zip(_read_json(root/"tests/fixtures/structural_retrieval.json")["queries"], d["queries"]))}
        for name, d in syn["comparison"]["conditions"].items()}
    summaries = []
    for r in records:
        item = safe_summary(r)
        item["context_text_sha256"] = sha256(r["output"]["context"].encode()) if r["output"] else None
        summaries.append(item)
    return {"audit_version": "local-llm-pilot-metadata-v1", "baseline_commit": "d14e20cc1a76fa9a3caeac9b8a8a299d01b5653c",
        "verification_date": "2026-10-22", "model": real_report["model"],
        "runtime_licence": "MIT", "upstream_hf_revision_mapping": "UNKNOWN_NOT_INFERRED_FROM_QUANTIZED_PACKAGE",
        "hardware": {"os": "Windows 11 Home", "ram_kib": 33250824, "free_ram_before_pilot_kib": 18337892,
                     "cpu": "Intel Core i7-13620H", "cores": 10, "logical_processors": 16,
                     "gpu": "NVIDIA GeForce RTX 4060 Laptop GPU", "gpu_vram_mib": 8188, "gpu_used_for_pilot": False,
                     "driver": "621.01", "free_storage_before_pilot_bytes": 680368214016,
                     "worker_working_set_snapshot_bytes": 2615234560, "peak_memory_measured": False},
        "runtime_loaded_models": real_report["runtime_loaded_models"],
        "network_observation": _read_json(store.path("llm_pilot/hardware_observation.json")),
        "article_downloads": 0, "model_downloads": 0, "dependency_additions": [], "external_inference_calls": 0,
        "source_binding_sha256": config_hash(binding), "sources": binding["sources"],
        "chunk_count": len(chunks), "omitted_mathematical_paragraphs": 80,
        "prior_local_artifacts_preserved": len(before), "prior_local_snapshot_sha256": file_hash(snapshot),
        "baseline_index_id": old["original_baseline_index_id"], "structural_index_id": old["context_index_id"],
        "baseline_responses_preserved": 24, "existing_step23_smoke": old["existing_step23_smoke"],
        "existing_step24_smoke": old["status"], "existing_step24_score_comparisons": old["independent_component_score_comparisons"],
        "selection": real_report["selection"], "selection_frozen_at_utc": real_report["selection_frozen_at_utc"],
        "source_distribution": real_report["source_distribution"], "genuine_real_generations": len(records),
        "outcome_counts": real_report["outcome_counts"], "unavailable_count": real_report["outcome_counts"].get("UNAVAILABLE", 0),
        "guard_failures": dict(Counter(e for r in records for e in r["validation_errors"])),
        "records": summaries, "total_real_generation_seconds": sum(r["duration_seconds"] for r in records),
        "genuine_synthetic_generations": len(syn["records"]), "synthetic_outcome_counts": syn["outcome_counts"],
        "total_synthetic_generation_seconds": sum(r["duration_seconds"] for r in syn["records"]),
        "synthetic_fixture_sha256": syn["fixture_sha256"], "synthetic_metrics": syn_metrics,
        "pilot_index_id": real_report["index_id"], "pilot_lexical_build_seconds": real_report["comparison"]["build_seconds"],
        "real_comparison": results, "measured_latencies": _read_json(store.path("llm_pilot/verification/latencies.json")),
        "independent_score_checks": real_report["independent_score_checks"],
        "closed_export_checks": real_report["model_facing_export_checks"], "frozen_ranking_repeatability": "PASS",
        "real_retrieval_accuracy": "NOT_EVALUATED", "human_reviews_completed": 0,
        "human_review_template_records": 8, "human_review_status": "PENDING", "scientific_status": "REVIEW_REQUIRED",
        "external_ai_transmission": "NOT_AUTHORIZED", "wider_generation_recommended": False,
        "limitations": ["Mechanical guards are not semantic entailment checks.",
                        "Six rejected real outputs remain excluded from context enrichment; all eight original chunks remain in every condition.",
                        "No observed LLM top-three ranking improvement; no human real relevance labels.",
                        "Socket snapshot is observational, not an OS packet capture or sandbox attestation.",
                        "Seed does not establish cross-machine generation determinism."]}


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in {"synthetic", "real", "verify", "report"}:
        raise SystemExit("Specify synthetic, real, verify or report. Explicit local processing only.")
    try:
        result = {"synthetic": synthetic, "real": real, "verify": verify, "report": report}[sys.argv[1]](ROOT)
        print(json.dumps(result, sort_keys=True))
    except (RetrievalError, OSError, ValueError, KeyError, TypeError):
        # Never display an exception that might contain source-bearing values.
        print(json.dumps({"status": "FAILED", "reason": "LOCAL_PILOT_CHECK_FAILED_SEE_SAFE_DEBUG_METADATA"}))
        raise SystemExit(1) from None
