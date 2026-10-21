"""Cache-only real retrieval smoke. No passage text, vocabulary or vectors exported."""

from collections import Counter
from contextlib import ExitStack
import json
import math
from pathlib import Path
import re
import time
import unicodedata
from unittest.mock import patch

from tacticscopilot.ai.document_extraction import config_hash, sha256
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.retrieval_index import MODES, SOURCE_IDS, build_index, load_index, verify_corpus
from tacticscopilot.ai.retrieval_evaluation import evaluate_synthetic

QUERIES = {
    "transition": "defensive transition counterattack possession loss",
    "organization": "defensive organization compactness spacing",
    "space": "space control player positioning",
    "pressure": "pressure nearest defender distance",
    "collective": "collective states surface area convex hull",
    "visibility-negative-control": "which unseen defender caused this goal",
    "tracking-negative-control": "continuous tracking trajectory of this anonymous World Cup defender",
    "unrelated-negative-control": "quasar spectroscopy redshift",
}


def independent_scores(chunks, query):
    """Separate direct arithmetic/tokenization; no production rank/statistics calls."""
    tokenize = lambda s: re.findall(r"[^\W_]+", unicodedata.normalize("NFC", s).casefold())
    frequencies = {c["chunk_id"]: Counter(tokenize(c["text"])) for c in chunks}
    n = len(chunks)
    lengths = {key: sum(tf.values()) for key, tf in frequencies.items()}
    mean_length = sum(lengths.values())/n
    vocabulary = set().union(*(set(tf) for tf in frequencies.values()))
    df = {t: sum(t in tf for tf in frequencies.values()) for t in vocabulary}
    qterms = set(tokenize(query)) & vocabulary
    idf = {t: 1+math.log((n+1)/(df[t]+1)) for t in vocabulary}
    qnorm = math.sqrt(sum(idf[t]**2 for t in qterms))
    result = {}
    for key, tf in frequencies.items():
        bm = sum(math.log((n+1)/(df[t]+.5)) * tf[t] * 2.2 /
                 (tf[t]+1.2*(.25+.75*lengths[key]/mean_length)) for t in qterms if t in tf)
        dnorm = math.sqrt(sum((count*idf[t])**2 for t, count in tf.items()))
        cosine = sum(tf[t]*idf[t]**2 for t in qterms) / (qnorm*dnorm) if qnorm and dnorm else 0
        result[key] = {"BM25": bm, "TFIDF_LEXICAL_VECTOR": cosine}
    return result


def run(root: Path) -> dict:
    # No opt-in download flag exists in this milestone.
    with ExitStack() as guards:
        for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo", "urllib.request.urlopen",
                       "http.client.HTTPConnection.connect", "http.client.HTTPSConnection.connect",
                       "tacticscopilot.ai.document_ingestion.download"):
            guards.enter_context(patch(target, side_effect=AssertionError("network forbidden in Step 2.3 smoke")))
        store = LocalCorpusStore(root)
        before = {str(p.relative_to(store.root)): sha256(p.read_bytes())
                  for p in store.path("sources").rglob("*") if p.is_file()}
        started = time.perf_counter()
        chunks, binding = verify_corpus(root)
        assert len(chunks) == 87 and {c["source_id"] for c in chunks} == set(SOURCE_IDS)
        assert sum(s["counts"]["quarantined_research_paragraphs"] for s in binding["sources"]) == 80
        assert not set(binding["metadata_only_source_ids"]) & {p.name for p in store.path("sources").iterdir()}
        index = build_index(root)
        build_ms = (time.perf_counter()-started)*1000
        reloaded = load_index(root, index.index_id)
        assert build_index(root).index_id == index.index_id
        by_id = {c["chunk_id"]: c for c in chunks}
        conditions = {}
        independent_comparisons = 0
        for mode in MODES:
            rows = []
            for qid, query in QUERIES.items():
                started = time.perf_counter()
                response = index.search_literature(query, mode, 5)
                milliseconds = (time.perf_counter()-started)*1000
                repeated = reloaded.search_literature(query, mode, 5)
                assert response == repeated
                assert response["status"] in {"MATCH", "NO_MATCH"}
                independent = independent_scores(chunks, query)
                for hit in response["results"]:
                    original = by_id[hit["chunk_id"]]
                    assert hit["status"] == "REVIEW_REQUIRED" and hit["external_ai_transmission"] == "NOT_AUTHORIZED"
                    assert hit["rights"] == original["source"]["rights"] and hit["locators"] == original["locators"]
                    assert hit["text_sha256"] == original["text_sha256"]
                    assert hit["document_exclusions_sha256"] == original["document_exclusions_sha256"]
                    assert "text" not in hit and "section_path" not in hit
                    for component in MODES[:2]:
                        assert math.isclose(hit["components"][component]["score"],
                                            independent[hit["chunk_id"]][component], rel_tol=1e-12, abs_tol=1e-12)
                        independent_comparisons += 1
                if mode != "HYBRID":
                    expected = sorted((key for key in independent if independent[key][mode] > 0),
                                      key=lambda key: (-independent[key][mode], key))[:5]
                    assert [h["chunk_id"] for h in response["results"]] == expected
                else:
                    component_ranks = {}
                    for name in MODES[:2]:
                        ordered = sorted((key for key in independent if independent[key][name] > 0),
                                         key=lambda key: (-independent[key][name], key))
                        component_ranks[name] = {key: rank for rank, key in enumerate(ordered, 1)}
                    for hit in response["results"]:
                        expected = sum(1/(60+component_ranks[name][hit["chunk_id"]]) for name in MODES[:2])
                        assert math.isclose(hit["score"], expected, rel_tol=1e-12)
                rows.append({"query_id": qid, "query": query, "status": response["status"],
                    "total_matches": response["total_matches"], "returned": len(response["results"]),
                    "source_ids": sorted({h["source_id"] for h in response["results"]}),
                    "ranked_chunk_ids_sha256": config_hash({"ids": [h["chunk_id"] for h in response["results"]]}),
                    "metadata_response_sha256": config_hash(response), "milliseconds_including_revalidation": milliseconds,
                    "interpretation": "LITERATURE_CONTEXT_ONLY_NOT_AN_EVENT_ANSWER"})
            conditions[mode] = {"queries": rows, "determinism": "PASS",
                "mean_milliseconds_including_revalidation": sum(r["milliseconds_including_revalidation"] for r in rows)/len(rows),
                "coverage": sum(r["status"] == "MATCH" for r in rows)/len(rows),
                "source_diversity": len(set().union(*(set(r["source_ids"]) for r in rows))),
                "no_match_count": sum(r["status"] == "NO_MATCH" for r in rows)}
        after = {str(p.relative_to(store.root)): sha256(p.read_bytes())
                 for p in store.path("sources").rglob("*") if p.is_file()}
        assert before == after
        synthetic = evaluate_synthetic(json.loads((root/"tests/fixtures/synthetic_retrieval.json").read_text()))
        report = {"status": "PASS", "review_date": "2026-10-21", "index_id": index.index_id,
            "source_count": 4, "chunk_count": len(chunks), "source_binding": binding,
            "build_and_initial_validation_milliseconds": build_ms, "independent_component_score_comparisons": independent_comparisons,
            "source_files_unchanged": True, "real_corpus_retrieval_accuracy": "NOT_EVALUATED",
            "external_ai_calls": 0, "network": "BLOCKED", "real_conditions": conditions, "synthetic": synthetic}
        store.write_json(f"audits/retrieval-{config_hash(report)}.json", report)
        return report


if __name__ == "__main__":
    print(json.dumps(run(Path.cwd()), indent=2, sort_keys=True))
