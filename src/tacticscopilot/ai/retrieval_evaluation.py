"""Offline evaluation of explicitly supplied judgments; never invent real gold labels."""

from __future__ import annotations

import math
import time

from .retrieval_index import LexicalEngine, MODES, RetrievalError


def ranking_metrics(ranking: list[str], relevance: dict[str, int], k: int) -> dict:
    """Binary P/R, full-list RR, graded nDCG@k. Zero-gold queries score zero.

    Precision denominator is k even for a short ranking. Recall denominator is
    all positively judged documents. Unjudged documents are nonrelevant in this
    closed synthetic fixture, not in an unjudged real collection.
    """
    if (type(k) is not int or k < 1 or not isinstance(ranking, list)
            or any(not isinstance(x, str) for x in ranking) or len(set(ranking)) != len(ranking)
            or not isinstance(relevance, dict) or any(not isinstance(x, str) or type(v) is not int or not 0 <= v <= 10
                                                    for x, v in relevance.items())):
        raise RetrievalError("INVALID_EVALUATION_INPUT")
    relevant = {key for key, grade in relevance.items() if grade > 0}
    hits = len(set(ranking[:k]) & relevant)
    rr = next((1 / i for i, key in enumerate(ranking, 1) if key in relevant), 0.0)
    dcg = math.fsum((2 ** relevance.get(key, 0) - 1) / math.log2(i + 1) for i, key in enumerate(ranking[:k], 1))
    ideal = math.fsum((2 ** grade - 1) / math.log2(i + 1)
                     for i, grade in enumerate(sorted(relevance.values(), reverse=True)[:k], 1))
    return {"precision_at_k": hits / k, "recall_at_k": hits / len(relevant) if relevant else 0.0,
            "reciprocal_rank": rr, "ndcg_at_k": dcg / ideal if ideal else 0.0}


def evaluate_synthetic(fixture: dict, k: int = 3) -> dict:
    """Evaluate the identical predeclared source-free query/label set per mode."""
    documents = fixture["documents"]
    queries = fixture["queries"]
    if (fixture["kind"] != "SYNTHETIC_NOT_ACADEMIC_EVIDENCE" or not documents or not queries
            or len({q["query_id"] for q in queries}) != len(queries)
            or any(not set(q["relevance"]).issubset(documents) for q in queries)):
        raise RetrievalError("INVALID_SYNTHETIC_FIXTURE")
    engine = LexicalEngine(documents)
    report = {}
    for mode in MODES:
        rows = []
        for query in queries:
            started = time.perf_counter()
            ranking = engine.rank(query["query"], mode)
            elapsed = (time.perf_counter() - started) * 1000
            ids = [r["chunk_id"] for r in ranking]
            rows.append({"query_id": query["query_id"], "ranking": ids,
                         **ranking_metrics(ids, query["relevance"], k), "milliseconds": elapsed,
                         "has_relevance": any(v > 0 for v in query["relevance"].values()),
                         "no_match": not ids})
        report[mode] = {"queries": len(rows), "k": k,
            **{name: math.fsum(r[name] for r in rows) / len(rows) for name in
               ("precision_at_k", "recall_at_k", "reciprocal_rank", "ndcg_at_k")},
            "coverage": sum(not r["no_match"] for r in rows) / len(rows),
            "no_match_count": sum(r["no_match"] for r in rows),
            "zero_relevance_false_matches": sum(not r["has_relevance"] and not r["no_match"] for r in rows),
            "mean_milliseconds": math.fsum(r["milliseconds"] for r in rows) / len(rows), "per_query": rows}
    return {"kind": fixture["kind"], "judgments": "PREDECLARED_SYNTHETIC_ONLY",
            "real_corpus_retrieval_accuracy": "NOT_EVALUATED", "conditions": report}
