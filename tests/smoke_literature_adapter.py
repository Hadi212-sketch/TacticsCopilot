"""Cached original-literature authentication; emits only source-free metadata."""
from contextlib import ExitStack
from copy import deepcopy
import json
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from smoke_claim_evidence import run as previous_smoke
from test_ai_literature_adapter import claim_for
from tacticscopilot.ai.document_extraction import config_hash, sha256
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.evidence_contracts import EvidenceRegistry, evidence_reference, locator
from tacticscopilot.ai.literature_evidence_adapter import (
    TrustedLiteratureCorpus, validate_local_literature_claim,
)
from tacticscopilot.ai.retrieval_index import MODES, _read_json, load_index, verify_corpus

QUERIES = (
    ("transitions", "defensive transitions"),
    ("labeling", "situation labeling"),
    ("space", "space control"),
    ("collective", "collective states"),
    ("unsupported-tracking", "unseen defender identity continuous tracking"),
    ("unrelated-oov", "xylophonequasar spectroscopyquasar"),
)
COUNTS = {"casal2016-defensive-performance": 19, "fassmeyer2021-situation-labeling": 25,
          "martens2021-space-control": 20, "welch2021-collective-states": 23}


def check(condition):
    if not condition: raise AssertionError("AUTHENTICATED_LITERATURE_SMOKE_MISMATCH")


def run(root):
    root = Path(root).resolve()
    with ExitStack() as guards:
        for name in ("socket.socket", "socket.create_connection", "socket.getaddrinfo", "urllib.request.urlopen",
                     "http.client.HTTPConnection.connect", "http.client.HTTPSConnection.connect",
                     "tacticscopilot.ai.document_ingestion.download", "tacticscopilot.ai.local_llm_context.LocalOllama.__init__",
                     "tacticscopilot.ai.local_llm_context.LocalOllama.generate", "tacticscopilot.ai.local_llm_context.produce_record"):
            guards.enter_context(patch(name, side_effect=AssertionError("network/inference forbidden")))
        store = LocalCorpusStore(root)
        prior = _read_json(store.path("literature_adapter/before.json"))
        preserved = previous_smoke(root)
        chunks, binding = verify_corpus(root)
        check({s["source_id"]: s["counts"]["chunks"] for s in binding["sources"]} == COUNTS)
        check(len(chunks) == 87)
        check(sum(s["counts"]["quarantined_research_paragraphs"] for s in binding["sources"]) == 80)
        # Required locator gate is completed before constructing any evidence.
        for chunk in chunks:
            for loc in chunk["locators"]: locator(loc)
        corpus = TrustedLiteratureCorpus(root)
        records, pins, originals = corpus._authenticated()
        registry = EvidenceRegistry(list(records.values()), pins)
        locators = 0; nested = 0
        for cid, record in records.items():
            c = originals[cid]; p = record["payload"]
            check(p["text_sha256"] == sha256(c["text"].encode("utf-8")))
            for loc in p["locators"]:
                check(registry.resolve(evidence_reference(record, loc)) == record)
                locators += 1
                nested += "/list[" in loc["element_path"] or "/list-item[" in loc["element_path"]
        original_index = load_index(root, preserved["baseline_index_id"])
        rows = []; negatives = []; diversity = set(); references_checked = 0
        for mode in MODES:
            for query_id, query in QUERIES:
                start = perf_counter(); response = corpus.search(query, mode, 3)
                seconds = perf_counter()-start
                repeated = corpus.search(query, mode, 3)
                check(config_hash(response) == config_hash(repeated))
                baseline = original_index.search_literature(query, mode, 3)
                check([(r["chunk_id"], r["rank"], r["score"], r["components"]) for r in response["results"]]
                      == [(r["chunk_id"], r["rank"], r["score"], r["components"]) for r in baseline["results"]])
                for hit in response["results"]:
                    check(hit["evidence"] == records[hit["chunk_id"]])
                    for ref in hit["references"]:
                        check(registry.resolve(ref) == hit["evidence"]); references_checked += 1
                    diversity.add(hit["source_id"])
                    check(hit["semantic_status"] == "TRACEABLE_SEMANTIC_REVIEW_REQUIRED")
                serialized = json.dumps(response)
                for c in chunks:
                    check(c["text"] not in serialized)
                    # Detect copied paragraphs/snippets, including partial chunks.
                    for pos in range(0, max(0, len(c["text"])-99), 50):
                        check(c["text"][pos:pos+100] not in serialized)
                for key in ('"text":', '"context":', '"support_quote":', '"prompt":'):
                    check(key not in serialized)
                if query_id == "unrelated-oov": check(response["status"] == "NO_MATCH")
                rows.append({"query_id": query_id, "mode": mode, "status": response["status"],
                    "hits": len(response["results"]), "total_matches": response["total_matches"],
                    "sources": sorted({r["source_id"] for r in response["results"]}),
                    "seconds_including_reauthentication": seconds, "safe_response_sha256": config_hash(response)})
        # Each source participates, including the genuine nested-list citation.
        selected = [next(r for r in records.values() if r["payload"]["bibliography"]["source_id"] == sid)
                    for sid in sorted(COUNTS)]
        selected.append(next(r for r in records.values() if any("/list[" in loc["element_path"] for loc in r["payload"]["locators"])))
        for i, record in enumerate(selected):
            claim = claim_for(record)
            if i == 4:
                claim["references"] = [evidence_reference(record, next(loc for loc in record["payload"]["locators"] if "/list[" in loc["element_path"]))]
            outcome = validate_local_literature_claim(claim, corpus)
            check(outcome["status"] == "TRACEABLE_SEMANTIC_REVIEW_REQUIRED")
            for name, altered, expected in (
                ("fabricated-page", "page", "INVALID_PROVENANCE"),
                ("substituted-fingerprint", "hash", "INVALID_PROVENANCE"),
                ("substituted-chunk", "chunk", "INVALID_PROVENANCE"),
                ("missing-citation", "missing", "INSUFFICIENT_EVIDENCE"),
            ):
                bad = deepcopy(claim)
                if altered == "page": bad["references"][0]["locator"]["printed_page_label"] = "7"
                elif altered == "hash": bad["references"][0]["fingerprint"] = "0"*64
                elif altered == "chunk": bad["target"]["chunk_id"] = "substituted"
                else: bad["references"] = []
                actual = validate_local_literature_claim(bad, corpus)
                check(actual["status"] == expected)
                negatives.append({"sample": i, "control": name, "status": actual["status"]})
        check(all(sha256(store.path(path).read_bytes()) == digest for path, digest in prior.items()))
        report = {"status": "PASS", "adapter_version": "authenticated-literature-adapter-v1", "review_date": "2026-10-22",
            "baseline_commit": "f675de78b11f7f79395d6b765014c559a8ab516a", "original_chunks_adapted": len(records),
            "source_chunk_counts": COUNTS, "omitted_mathematical_paragraphs": 80,
            "locator_occurrences_checked": locators, "nested_list_locator_occurrences": nested,
            "corpus_binding_sha256": config_hash(binding), "evidence_records_sha256": config_hash(list(records.values())),
            "trusted_pin_map_sha256": config_hash(pins),
            "source_fingerprints": [{key:s[key] for key in ("source_id", "original_sha256", "normalized_document_sha256",
                "chunk_ids_sha256", "complete_chunk_records_sha256", "document_exclusions_sha256")} for s in binding["sources"]],
            "baseline_index_id": preserved["baseline_index_id"], "structural_index_id": preserved["structural_index_id"],
            "original_pilot_index_id": preserved["original_pilot_index_id"], "updated_pilot_index_id": preserved["current_pilot_index_id"],
            "previous_cached_smoke": preserved["status"], "historical_baseline_responses_preserved": 24,
            "independent_contextual_scores_preserved": 420, "frozen_pilot_rankings_preserved": 72,
            "historical_generations": preserved["historical_generations"], "human_reviews_completed": 0,
            "prior_local_artifacts_preserved": len(prior), "metadata_only_sources_excluded": binding["metadata_only_source_ids"],
            "bauer": binding["bauer"], "derived_contexts_admitted": 0, "trusted_references_checked_in_search": references_checked,
            "search_conditions": rows, "search_source_diversity": len(diversity), "real_claim_checks": len(selected),
            "negative_controls": negatives, "real_retrieval_accuracy": "NOT_EVALUATED", "semantic_entailment": "NOT_EVALUATED",
            "scientific_status": "REVIEW_REQUIRED", "external_ai_transmission": "NOT_AUTHORIZED",
            "network": "BLOCKED", "downloads": 0, "new_generations": 0, "dependencies_added": [],
            "implementation_sha256": {name: sha256((root/"src/tacticscopilot/ai"/name).read_bytes()) for name in
                ("evidence_contracts.py", "literature_evidence_adapter.py", "claim_validation.py")}}
        store.write_json(f"literature_adapter/audits/{config_hash(report)}.json", report)
        return report


if __name__ == "__main__":
    try:
        report = run(Path(__file__).resolve().parents[1])
        print(json.dumps(report, sort_keys=True, indent=2))
    except (AssertionError, KeyError, TypeError, ValueError, OSError):
        print(json.dumps({"status": "FAILED", "reason": "AUTHENTICATED_LITERATURE_SMOKE_FAILED"}))
        raise SystemExit(1) from None
