"""Metadata-only, network-blocked structural-context smoke and blank review pool."""

from collections import Counter
from contextlib import ExitStack
from dataclasses import asdict
import json
import math
from pathlib import Path
import time
from unittest.mock import patch

from smoke_retrieval import QUERIES, independent_scores, run as baseline_smoke
from tacticscopilot.ai.contextual_enrichment import CONTEXT_VERSION, DERIVATION, ContextConfig
from tacticscopilot.ai.contextual_retrieval import CONDITIONS, build_context_index, load_context_index
from tacticscopilot.ai.contextual_evaluation import evaluate_fixture
from tacticscopilot.ai.document_extraction import config_hash, sha256
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.relevance_judgments import (
    compare_judgments, load_judgments, load_queries, make_template, prepare_judgments,
)
from tacticscopilot.ai.retrieval_index import build_index


def no_content_export(value):
    if isinstance(value, dict):
        assert not {"text", "context", "context_text", "section_path", "assertions", "postings", "vectors"} & value.keys()
        for child in value.values():
            no_content_export(child)
    elif isinstance(value, list):
        for child in value:
            no_content_export(child)


def run(root: Path) -> dict:
    with ExitStack() as guards:
        for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo", "urllib.request.urlopen",
                       "http.client.HTTPConnection.connect", "http.client.HTTPSConnection.connect",
                       "tacticscopilot.ai.document_ingestion.download"):
            guards.enter_context(patch(target, side_effect=AssertionError("network forbidden in Step 2.4")))
        store = LocalCorpusStore(root)
        old_files = {str(p.relative_to(store.root)): sha256(p.read_bytes()) for p in store.root.rglob("*") if p.is_file()}
        # Execute the unchanged existing smoke, rather than only citing its report.
        old_smoke = baseline_smoke(root)
        old_audit = json.loads((root/"corpus/retrieval_baseline_audit.json").read_text())
        assert old_smoke["status"] == "PASS" and old_smoke["index_id"] == old_audit["index_id"]
        baseline = build_index(root)
        original_index_path = store.path(f"indices/{baseline.index_id}/index.json")
        original_index_sha = sha256(original_index_path.read_bytes())
        started = time.perf_counter()
        index = build_context_index(root)
        build_ms = (time.perf_counter() - started)*1000
        chunks, contexts, representations, payload = index._verified()
        assert len(chunks) == len(contexts) == len(representations) == 87
        assert build_context_index(root).index_id == index.index_id
        reloaded = load_context_index(root, index.index_id, baseline.index_id)
        source_counts = dict(sorted(Counter(c["source_id"] for c in chunks).items()))
        assert list(source_counts.values()) == [19, 25, 20, 23]
        omitted = sum(s["counts"]["quarantined_research_paragraphs"] for s in old_smoke["source_binding"]["sources"])
        assert omitted == 80
        by_id = {c["chunk_id"]: c for c in chunks}
        assertion_spans = 0
        for context in contexts:
            c = by_id[context["original_chunk_id"]]
            fields = {"/source/title": c["source"]["title"], "/source_id": c["source_id"],
                      "/section_path": c["section_path"], "/source/relevance": c["source"]["relevance"],
                      "/source/limitations": c["source"]["limitations"]}
            for a in context["assertions"]:
                value = context["text"][a["start"]:a["end"]]
                assert sha256(value.encode("utf-8")) == a["rendered_value_sha256"]
                if a["kind"] == "LITERAL_METADATA":
                    original = fields[a["origin"]]
                    expected = json.dumps(original, ensure_ascii=False) if isinstance(original, list) else original
                    assert value == expected and config_hash({"value": original}) == a["input_value_sha256"]
                assertion_spans += 1
            assert context["status"] == "REVIEW_REQUIRED" and context["rights"] == c["source"]["rights"]
            assert context["derivation"] == DERIVATION and context["external_ai_transmission"] == "NOT_AUTHORIZED"
        conditions, first_rankings = {}, {}
        score_comparisons, preserved_baseline_responses = 0, 0
        for condition, (enriched, mode) in CONDITIONS.items():
            docs = [{"chunk_id": r["original_chunk_id"], "text": r["text"]} for r in representations] if enriched else chunks
            rows = []
            for qid, query in QUERIES.items():
                started = time.perf_counter()
                result = index.search_literature(query, condition, 5)
                elapsed = (time.perf_counter()-started)*1000
                assert result == reloaded.search_literature(query, condition, 5)
                assert result["status"] in {"MATCH", "NO_MATCH"}
                no_content_export(result)
                ids = [hit["chunk_id"] for hit in result["results"]]
                if not enriched:
                    historical = next(r for r in old_audit["real_conditions"][mode]["queries"] if r["query_id"] == qid)
                    plain = {k: v for k, v in result.items() if k not in {"condition", "context_version"}}
                    assert config_hash(plain) == historical["metadata_response_sha256"]
                    first_rankings[(mode, qid)] = ids
                    preserved_baseline_responses += 1
                independent = independent_scores(docs, query)
                component_ranks = {}
                for name in ("BM25", "TFIDF_LEXICAL_VECTOR"):
                    ordered = sorted((key for key in independent if independent[key][name] > 0),
                                     key=lambda key: (-independent[key][name], key))
                    component_ranks[name] = {key: rank for rank, key in enumerate(ordered, 1)}
                for hit in result["results"]:
                    c = by_id[hit["chunk_id"]]
                    for name in ("BM25", "TFIDF_LEXICAL_VECTOR"):
                        assert math.isclose(hit["components"][name]["score"], independent[hit["chunk_id"]][name], rel_tol=1e-12, abs_tol=1e-12)
                        assert hit["components"][name]["rank"] == component_ranks[name][hit["chunk_id"]]
                        score_comparisons += 1
                    if mode == "HYBRID":
                        expected = sum(1/(60+component_ranks[name][hit["chunk_id"]]) for name in component_ranks)
                        assert math.isclose(hit["score"], expected, rel_tol=1e-12)
                    assert hit["locators"] == c["locators"] and hit["text_sha256"] == c["text_sha256"]
                    assert hit["document_exclusions_sha256"] == c["document_exclusions_sha256"]
                    assert hit["rights"] == c["source"]["rights"] and hit["status"] == "REVIEW_REQUIRED"
                    assert set(c["warnings"]).issubset(hit["warnings"])
                    assert hit["external_ai_transmission"] == "NOT_AUTHORIZED"
                if mode != "HYBRID":
                    assert ids == list(component_ranks[mode])[:5]
                rows.append({"query_id": qid, "status": result["status"], "total_matches": result["total_matches"],
                    "returned": len(ids), "source_ids": sorted({r["source_id"] for r in result["results"]}),
                    "ranked_chunk_ids_sha256": config_hash({"ids": ids}), "metadata_response_sha256": config_hash(result),
                    "changed_top5_vs_baseline": ids != first_rankings[(mode, qid)] if enriched else False,
                    "milliseconds_including_revalidation": elapsed})
            conditions[condition] = {"queries": rows, "determinism": "PASS", "coverage": sum(r["status"] == "MATCH" for r in rows)/len(rows),
                "no_match_count": sum(r["status"] == "NO_MATCH" for r in rows),
                "source_diversity": len(set().union(*(set(r["source_ids"]) for r in rows))),
                "changed_top5_queries": sum(r["changed_top5_vs_baseline"] for r in rows),
                "mean_milliseconds_including_revalidation": sum(r["milliseconds_including_revalidation"] for r in rows)/len(rows)}
        templates = [prepare_judgments(root, code) for code in ("R01", "R02")]
        left, right = [load_judgments(root, info["path_under_local_corpus"]) for info in templates]
        assert templates[0]["pair_count"] == templates[1]["pair_count"] == 696
        no_content_export(left)
        no_content_export(right)
        # Source-free projection excludes all actual section titles from annotation metadata.
        assert all(r["grade"] is None and r["decision"] == "UNJUDGED" for r in left["records"]+right["records"])
        chunks_again, binding = baseline._verified()[0], old_smoke["source_binding"]
        queries = load_queries(root/"corpus/relevance_queries.json")
        comparison = compare_judgments(left, right, make_template(chunks_again, binding, queries, "R01"))
        assert comparison["status"] == "NO_PAIRED_JUDGMENTS"
        assert original_index_sha == sha256(original_index_path.read_bytes())
        assert all(store.path(path).exists() and sha256(store.path(path).read_bytes()) == digest for path, digest in old_files.items())
        snapshots = list(store.path("audits").glob("step24-before-*.json"))
        for snapshot in snapshots:
            prior = json.loads(snapshot.read_text())
            assert all(store.path(path).exists() and sha256(store.path(path).read_bytes()) == digest for path, digest in prior.items())
        synthetic = {name: evaluate_fixture(json.loads((root/f"tests/fixtures/{name}.json").read_text()))
                     for name in ("synthetic_retrieval", "structural_retrieval")}
        report = {"status": "PASS", "review_date": "2026-10-22", "context_version": CONTEXT_VERSION,
            "derivation": DERIVATION, "context_config": asdict(ContextConfig()), "context_index_id": index.index_id,
            "original_baseline_index_id": baseline.index_id, "original_index_sha256": original_index_sha,
            "context_index_implementation_sha256": payload["implementation_sha256"],
            "source_count": 4, "source_chunk_counts": source_counts, "chunk_count": 87, "omitted_mathematical_paragraphs": omitted,
            "context_assertion_spans_checked": assertion_spans, "original_source_binding": binding,
            "context_record_list_sha256": payload["complete_context_records_sha256"],
            "representation_record_list_sha256": payload["complete_representation_records_sha256"],
            "context_characters": {"min": min(len(c["text"]) for c in contexts), "max": max(len(c["text"]) for c in contexts)},
            "build_including_validation_milliseconds": build_ms, "existing_step23_smoke": old_smoke["status"],
            "historical_baseline_responses_preserved": preserved_baseline_responses,
            "independent_component_score_comparisons": score_comparisons, "real_conditions": conditions,
            "synthetic": synthetic, "human_preparation": templates, "human_comparison": comparison,
            "old_local_artifacts_preserved": True, "real_corpus_retrieval_accuracy": "NOT_EVALUATED",
            "source_and_context_text_exported": False, "network": "BLOCKED", "external_ai_calls": 0}
        no_content_export(report)
        store.write_json(f"audits/contextual-{config_hash(report)}.json", report)
        return report


if __name__ == "__main__":
    print(json.dumps(run(Path.cwd()), indent=2, sort_keys=True))
