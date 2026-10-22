"""Six-condition synthetic comparisons; no automatic real-corpus relevance labels."""

from __future__ import annotations

import math
import time

from .contextual_enrichment import ContextConfig, render_structural_fields
from .contextual_retrieval import CONDITIONS, condition_engine
from .retrieval_evaluation import ranking_metrics
from .retrieval_index import RetrievalError


def evaluate_fixture(fixture: dict, k: int = 3) -> dict:
    """Keep legacy texts/labels intact; absent structural metadata means no context.

    Focused fixtures use explicitly invented structural fields, not generated
    labels or references. All conditions receive the same query/relevance set.
    """
    try:
        kind = fixture["kind"]
        if kind == "SYNTHETIC_NOT_ACADEMIC_EVIDENCE":
            originals = fixture["documents"]
            contexts = {key: "" for key in originals}
            context_policy = "NONE_AVAILABLE_LEGACY_NEGATIVE_CONTROL"
        elif kind == "SYNTHETIC_STRUCTURAL_CONTEXT_ONLY":
            originals = {key: row["text"] for key, row in fixture["documents"].items()}
            contexts = {key: render_structural_fields(row["fields"], ContextConfig())[0]
                        for key, row in fixture["documents"].items()}
            if any(row["fields"]["source_id"] != key for key, row in fixture["documents"].items()):
                raise RetrievalError("SYNTHETIC_CONTEXT_SOURCE_MISMATCH")
            context_policy = "PREDECLARED_INVENTED_STRUCTURAL_METADATA"
        else:
            raise RetrievalError("NOT_AN_ALLOWED_SYNTHETIC_FIXTURE")
        queries = fixture["queries"]
        if (not originals or not isinstance(queries, list) or not queries
                or len({q["query_id"] for q in queries}) != len(queries)
                or any(not set(q["relevance"]).issubset(originals) for q in queries)):
            raise RetrievalError("INVALID_CONTEXT_EVALUATION_LABELS")
        conditions = {}
        for condition in CONDITIONS:
            engine, mode = condition_engine(originals, contexts, condition)
            rows = []
            for query in queries:
                started = time.perf_counter()
                ranked = engine.rank(query["query"], mode)
                elapsed = (time.perf_counter() - started) * 1000
                ids = [r["chunk_id"] for r in ranked]
                rows.append({"query_id": query["query_id"], "ranking": ids,
                    **ranking_metrics(ids, query["relevance"], k), "milliseconds": elapsed,
                    "has_relevance": any(v > 0 for v in query["relevance"].values()), "no_match": not ids})
            conditions[condition] = {"queries": len(rows), "k": k,
                **{metric: math.fsum(r[metric] for r in rows)/len(rows) for metric in
                   ("precision_at_k", "recall_at_k", "reciprocal_rank", "ndcg_at_k")},
                "coverage": sum(not r["no_match"] for r in rows)/len(rows),
                "no_match_count": sum(r["no_match"] for r in rows),
                "zero_relevance_false_matches": sum(not r["has_relevance"] and not r["no_match"] for r in rows),
                "mean_milliseconds": math.fsum(r["milliseconds"] for r in rows)/len(rows), "per_query": rows}
        return {"kind": kind, "context_policy": context_policy, "judgments": "PREDECLARED_SYNTHETIC_ONLY",
                "real_corpus_retrieval_accuracy": "NOT_EVALUATED", "conditions": conditions}
    except RetrievalError:
        raise
    except (KeyError, TypeError, ValueError, AttributeError):
        raise RetrievalError("MALFORMED_CONTEXT_EVALUATION_FIXTURE") from None
