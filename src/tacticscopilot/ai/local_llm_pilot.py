"""Frozen pilot comparison and blank human review; never changes production indexes.

Text-bearing internals are local only. Search and audit projections contain no
passages, prompts, quotations, generated contexts, or lexical statistics.
"""
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
import re
import time

from .contextual_enrichment import construct_context, render_structural_fields
from .contextual_retrieval import _citation
from .document_extraction import config_hash, sha256
from .document_ingestion import LocalCorpusStore
from .local_llm_context import PINS, VERSION, safe_summary, validate_record
from .retrieval_index import LexicalEngine, RetrievalConfig, RetrievalError, TOKENIZER, verify_corpus
from .retrieval_evaluation import ranking_metrics

CONDITIONS = {family+"_"+name: (family, mode)
              for family in ("BASELINE", "STRUCTURAL", "LOCAL_LLM")
              for name, mode in (("BM25", "BM25"), ("TFIDF", "TFIDF_LEXICAL_VECTOR"), ("HYBRID", "HYBRID"))}
RUBRIC = {"faithfulness": "Every assertion follows the retained source, not merely related terminology.",
          "attribution": "Current authors' findings are distinguished from cited claims.",
          "invented_findings": "No invented results, statistics, equations, citations or locators.",
          "omission_risk": "Missing mathematics, tables and figures do not create misleading implications.",
          "event_claims": "No claims about unseen players, tracking or World Cup event causes."}
REVIEW_POLICY_VERSION = "local-pilot-review-policy-v2"


def engines(originals, structural, generated, config=None):
    """Pure lexical adapter. Rejected/unavailable contexts must be empty strings.

    All families have identical evidence IDs, including rejected generations.
    No automatic use of this representation confers scientific approval.
    """
    if (not originals or set(originals) != set(structural) or set(originals) != set(generated)
            or any(not isinstance(v, str) for d in (originals, structural, generated) for v in d.values())):
        raise RetrievalError("PILOT_DOCUMENT_SET_MISMATCH")
    texts = {"BASELINE": originals,
        "STRUCTURAL": {k: structural[k]+"\n\n"+v if structural[k] else v for k, v in originals.items()},
        "LOCAL_LLM": {k: generated[k]+"\n\n"+v if generated[k] else v for k, v in originals.items()}}
    return {family: LexicalEngine(value, config) for family, value in texts.items()}


def compare(originals, structural, generated, queries, k=3, config=None):
    """Metadata-only comparison. Real queries omit relevance => NOT_EVALUATED."""
    config = config or RetrievalConfig()
    if (not isinstance(queries, list) or not queries or type(k) is not int or k < 1
            or any(not isinstance(q, dict) or not isinstance(q.get("query"), str) or not q["query"].strip()
                   or not isinstance(q.get("query_id"), str) for q in queries)
            or len({q["query_id"] for q in queries}) != len(queries)):
        raise RetrievalError("INVALID_PILOT_COMPARISON_QUERIES")
    started = time.perf_counter()
    rankers = engines(originals, structural, generated, config)
    build_seconds = time.perf_counter()-started
    reports = {}
    for condition, (family, mode) in CONDITIONS.items():
        rows = []
        for q in queries:
            start = time.perf_counter()
            complete = rankers[family].rank(q["query"], mode)
            ranked = complete[:k]
            duration = time.perf_counter()-start
            if ranked != rankers[family].rank(q["query"], mode)[:k]:
                raise RetrievalError("NON_REPEATABLE_PILOT_RANKING")
            ids = [r["chunk_id"] for r in ranked]
            row = {"query_id": q["query_id"], "ranking": ranked, "query_seconds": duration,
                   "status": "MATCH" if ids else "NO_MATCH"}
            if "relevance" in q:
                row["metrics"] = ranking_metrics([r["chunk_id"] for r in complete], q["relevance"], k)
            rows.append(row)
        numeric = [r["metrics"] for r in rows if "metrics" in r]
        reports[condition] = {"queries": rows, "coverage": sum(r["status"] == "MATCH" for r in rows)/len(rows),
            "mean_query_seconds": sum(r["query_seconds"] for r in rows)/len(rows),
            "accuracy": {key: sum(m[key] for m in numeric)/len(numeric) for key in numeric[0]} if numeric else "NOT_EVALUATED"}
    return {"conditions": reports, "build_seconds": build_seconds, "chunk_count": len(originals),
            "ranking_configuration": asdict(config), "tokenizer": TOKENIZER,
            "ranking_repeatability": "PASS", "human_labels_created": 0}


class PilotIndex:
    """Local experimental index requiring corpus verification before every search."""
    def __init__(self, root, selection, records):
        self.root = Path(root).resolve()
        self.selection, self.records = deepcopy(selection), deepcopy(records)
        self.store = LocalCorpusStore(root)
        chunks, binding = verify_corpus(root)
        self._prepare(chunks, binding)
        self.store.write_json(f"llm_pilot/indices/{self.index_id}.json", self.payload)

    def _prepare(self, chunks, binding):
        selected = self.selection["selected"]
        payload = {k: v for k, v in self.selection.items() if k != "selection_id"}
        if (config_hash(payload) != self.selection["selection_id"]
                or self.selection["corpus_binding_sha256"] != config_hash(binding)
                or len({c["chunk_id"] for c in selected}) != len(selected)
                or len(self.records) != len(selected)):
            raise RetrievalError("INVALID_PILOT_SELECTION")
        by_id = {c["chunk_id"]: c for c in chunks}
        originals, structural, generated, citations, ledger = {}, {}, {}, {}, []
        for chosen, record in zip(selected, self.records):
            c = by_id.get(chosen["chunk_id"])
            if c is None or chosen["text_sha256"] != c["text_sha256"] or chosen["source_id"] != c["source_id"]:
                raise RetrievalError("MIXED_PILOT_CHUNK_VERSION")
            validate_record(record, c)
            model = record["model"]
            if (record["scope"] != "REAL_CACHED_JATS" or not model.get("genuine_local_execution")
                    or model.get("backend") != "OWNED_LOCAL_OLLAMA" or not model.get("cloud_disable_log_confirmed")
                    or any(model.get(k) != v for k, v in PINS.items())):
                raise RetrievalError("PILOT_REQUIRES_PINNED_GENUINE_LOCAL_MODEL")
            key = c["chunk_id"]
            originals[key] = c["text"]
            structural[key] = construct_context(c)["text"]
            generated[key] = record["output"]["context"] if record["outcome"] == "GENERATED_REVIEW_REQUIRED" else ""
            citations[key] = _citation(c)
            citations[key].update({"generation_record_id": record["record_id"], "generation_outcome": record["outcome"],
                                  "human_review": "PENDING", "derived_context_version": VERSION})
            citations[key]["warnings"] = sorted(set(citations[key]["warnings"]+record["warnings"]))
            ledger.append(safe_summary(record))
        rankers = engines(originals, structural, generated)
        identity = {"version": "frozen-llm-pilot-index-v1", "selection_id": self.selection["selection_id"],
            "binding_sha256": config_hash(binding), "record_ids": [r["record_id"] for r in self.records],
            "representations_sha256": config_hash({"original": originals, "structural": structural, "generated": generated}),
            "implementation_sha256": {n: sha256(Path(__file__).with_name(n).read_bytes())
                for n in ("local_llm_context.py", "local_llm_pilot.py", "retrieval_index.py", "contextual_enrichment.py")},
            "tokenizer": TOKENIZER, "configuration": asdict(RetrievalConfig()), "conditions": CONDITIONS,
            "statistics": {f: e.statistics() for f, e in rankers.items()},
            "scientific_status": "REVIEW_REQUIRED", "external_ai_transmission": "NOT_AUTHORIZED"}
        self.index_id, self.payload = config_hash(identity), identity
        self._originals, self._structural, self._generated, self._citations = originals, structural, generated, citations

    def search(self, query, condition, top_k=3):
        if condition not in CONDITIONS:
            raise RetrievalError("UNKNOWN_PILOT_CONDITION")
        if not isinstance(query, str) or not query.strip() or len(query) > 1000 or type(top_k) is not int or not 1 <= top_k <= 50:
            raise RetrievalError("INVALID_PILOT_QUERY_OR_LIMIT")
        expected = self.index_id
        chunks, binding = verify_corpus(self.root)
        self._prepare(chunks, binding)
        from .retrieval_index import _read_json
        stored = _read_json(self.store.path(f"llm_pilot/indices/{expected}.json"))
        if self.index_id != expected or config_hash(stored) != expected:
            raise RetrievalError("PILOT_INDEX_STALE_OR_CORRUPTED")
        family, mode = CONDITIONS[condition]
        ranked = engines(self._originals, self._structural, self._generated)[family].rank(query, mode)[:top_k]
        return {"status": "MATCH" if ranked else "NO_MATCH", "index_id": self.index_id, "condition": condition,
                "results": [{**deepcopy(self._citations[r["chunk_id"]]), **r} for r in ranked]}


def review_template(selection, records, annotator):
    if not isinstance(annotator, str) or not re.fullmatch(r"[A-Z][A-Z0-9]{1,15}", annotator):
        raise RetrievalError("INVALID_PILOT_ANNOTATOR_CODE")
    if len(records) != len(selection["selected"]):
        raise RetrievalError("PILOT_REVIEW_COUNT_MISMATCH")
    pairs = []
    identities = set()
    for item, record in zip(selection["selected"], records):
        if (item["chunk_id"] != record["evidence"]["chunk_id"]
                or item["source_id"] != record["evidence"]["source_id"]
                or item["locators"] != record["evidence"]["locators"]
                or item["chunk_id"] in identities):
            raise RetrievalError("PILOT_REVIEW_ID_MISMATCH")
        if (record["outcome"] not in {"GENERATED_REVIEW_REQUIRED", "REJECTED", "UNAVAILABLE"}
                or config_hash({k: v for k, v in record.items() if k != "record_id"}) != record["record_id"]
                or (record["outcome"] == "GENERATED_REVIEW_REQUIRED" and record["validation_errors"] != [])):
            raise RetrievalError("PILOT_REVIEW_ORIGINAL_RECORD_INCONSISTENT")
        identities.add(item["chunk_id"])
        pairs.append({"chunk_id": item["chunk_id"], "source_id": item["source_id"],
            "generation_record_id": record["record_id"], "output_sha256": record["output_sha256"],
            "locators": item["locators"], "generation_outcome": record["outcome"],
            "criteria": {key: "UNJUDGED" for key in RUBRIC}, "decision": "PENDING"})
    return {"version": "local-pilot-human-review-v1", "selection_id": selection["selection_id"],
            "annotator": annotator, "rubric": RUBRIC, "records": pairs,
            "instruction": "Inspect original chunk and generated output locally. No copied excerpts or free-text notes. Human judgments only; do not use model self-review."}


def validate_review(value, selection, records):
    """Check review consistency, not human identity or scientific truth.

    PENDING permits partially scored criteria and is never completed review.
    REJECT/REVISE require every criterion scored; uncertainty is permitted.
    ACCEPT additionally requires every criterion PASS and original guard success.
    No decision mutates source status, generation outcome or index eligibility.
    """
    try:
        expected = review_template(selection, records, value["annotator"])
        if len(value["records"]) != len(expected["records"]):
            raise ValueError()
        for row, blank in zip(value["records"], expected["records"]):
            for key in blank:
                if key not in {"criteria", "decision"} and row[key] != blank[key]:
                    raise ValueError()
            if set(row) != set(blank) or set(row["criteria"]) != set(RUBRIC):
                raise ValueError()
            grades = list(row["criteria"].values())
            if any(g not in {"UNJUDGED", "PASS", "FAIL", "UNCERTAIN"} for g in grades):
                raise ValueError()
            if row["decision"] not in {"PENDING", "ACCEPT", "REJECT", "REVISE"}:
                raise ValueError()
            if row["decision"] != "PENDING" and "UNJUDGED" in grades:
                raise ValueError()
            if row["decision"] == "ACCEPT" and (row["generation_outcome"] != "GENERATED_REVIEW_REQUIRED"
                                                or any(g != "PASS" for g in grades)):
                raise ValueError()
        if {k: v for k, v in value.items() if k != "records"} != {k: v for k, v in expected.items() if k != "records"}:
            raise ValueError()
    except (KeyError, TypeError, ValueError):
        raise RetrievalError("INVALID_PILOT_HUMAN_REVIEW") from None
