"""Separate local structural-context index. Original Step 2.3 code is unchanged."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict
from pathlib import Path

from .contextual_enrichment import ContextConfig, CONTEXT_VERSION, DERIVATION, construct_context, searchable_representation
from .document_extraction import config_hash, sha256
from .document_ingestion import LocalCorpusStore
from .retrieval_index import (
    LexicalEngine, LiteratureIndex, RetrievalConfig, RetrievalError, SOURCE_IDS, TOKENIZER, WARNINGS,
    _digest, _read_json, build_index,
)

CONDITIONS = {"BASELINE_BM25": (False, "BM25"), "BASELINE_TFIDF": (False, "TFIDF_LEXICAL_VECTOR"),
              "BASELINE_HYBRID": (False, "HYBRID"), "CONTEXT_BM25": (True, "BM25"),
              "CONTEXT_TFIDF": (True, "TFIDF_LEXICAL_VECTOR"), "CONTEXT_HYBRID": (True, "HYBRID")}
VERSION = "structural-retrieval-v1"


def condition_engine(originals: dict[str, str], contexts: dict[str, str], condition: str,
                     ranking_config: RetrievalConfig | None = None) -> tuple[LexicalEngine, str]:
    """Pure condition construction; grants no rights or authenticity to input text."""
    if not isinstance(condition, str) or condition not in CONDITIONS:
        raise RetrievalError("UNSUPPORTED_CONTEXT_RETRIEVAL_CONDITION")
    if (not isinstance(originals, dict) or not isinstance(contexts, dict) or set(originals) != set(contexts)
            or any(not isinstance(v, str) for v in originals.values())
            or any(not isinstance(v, str) for v in contexts.values())):
        raise RetrievalError("MISSING_OR_MIXED_CONTEXT_SET")
    enriched, mode = CONDITIONS[condition]
    documents = {key: contexts[key] + "\n\n" + text if enriched and contexts[key] else text
                 for key, text in originals.items()}
    return LexicalEngine(documents, ranking_config), mode


def _artifacts(chunks, baseline_payload, context_config, ranking_config):
    contexts = [construct_context(c, context_config) for c in chunks]
    representations = [searchable_representation(c, context, context_config) for c, context in zip(chunks, contexts)]
    engine = LexicalEngine({r["original_chunk_id"]: r["text"] for r in representations}, ranking_config)
    implementation = {name: sha256(Path(__file__).with_name(name).read_bytes())
                      for name in ("contextual_enrichment.py", "contextual_retrieval.py")}
    payload = {"schema_version": 1, "implementation_version": VERSION, "context_version": CONTEXT_VERSION,
        "derivation": DERIVATION, "original_baseline_index_id": baseline_payload["index_id"],
        "corpus_binding_sha256": config_hash(baseline_payload["binding"]),
        "context_config": asdict(context_config), "ranking_config": asdict(ranking_config), "tokenizer": TOKENIZER,
        "implementation_sha256": implementation, "chunk_count": len(chunks),
        "original_chunk_ids_sha256": config_hash({"ids": [c["chunk_id"] for c in chunks]}),
        "complete_context_records_sha256": config_hash({"contexts": contexts}),
        "complete_representation_records_sha256": config_hash({"representations": representations}),
        "statistics": engine.statistics(), "external_ai_transmission": "NOT_AUTHORIZED", "status": "REVIEW_REQUIRED"}
    return contexts, representations, {**payload, "index_id": config_hash(payload)}


def _citation(c):
    """Closed metadata export, intentionally avoids original/context text and headings.

    Duplicating the Step 2.3 projection here avoids editing its fingerprinted
    implementation. Tests compare these fields against actual baseline outputs.
    """
    result = {key: deepcopy(c[key]) for key in ("source_id", "chunk_id", "locators", "section_key", "start", "end",
        "offset_unit", "normalized_document_sha256", "text_sha256", "extractor_config_sha256",
        "chunker_config_sha256", "document_exclusions_sha256", "status", "claim_scopes", "external_ai_transmission")}
    result.update({key: deepcopy(c["source"][key]) for key in
                   ("title", "subtitle", "authors", "publication_year", "doi", "canonical_url", "rights")})
    result.update({key: c["retrieval"][key] for key in ("original_sha256", "manifest_sha256", "source_snapshot_sha256")})
    result.update({"source_url": c["retrieval"]["resolved_url"], "edition": c["identity"]["edition"],
        "source_limitations": list(c["source"]["limitations"]),
        "source_extraction_warnings": list(c["source"]["extraction"]["warnings"]),
        "warnings": sorted(set(c["warnings"] + WARNINGS + [DERIVATION]))})
    return result


class ContextualIndex:
    def __init__(self, root, index_id, baseline_id, context_config, ranking_config):
        self._root = Path(root).resolve()
        self.index_id = _digest(index_id)
        self._baseline = LiteratureIndex(root, ranking_config, baseline_id)
        self._context_config = context_config
        self._ranking_config = ranking_config

    def _verified(self):
        chunks, baseline = self._baseline._verified()
        contexts, representations, payload = _artifacts(chunks, baseline, self._context_config, self._ranking_config)
        store = LocalCorpusStore(self._root)
        try:
            if payload["index_id"] != self.index_id:
                raise RetrievalError("CONTEXT_INDEX_STALE")
            for name, expected in (("contexts", contexts), ("representations", representations), ("index", payload)):
                stored = _read_json(store.path(f"contextual/{self.index_id}/{name}.json"))
                if config_hash({"value": stored}) != config_hash({"value": expected}):
                    raise RetrievalError("CONTEXT_ARTIFACT_CORRUPT_OR_MIXED")
        except (OSError, TypeError, ValueError):
            raise RetrievalError("CONTEXT_INDEX_UNAVAILABLE_OR_INVALID") from None
        return chunks, contexts, representations, payload

    def search_literature(self, query: str, condition: str = "CONTEXT_HYBRID", top_k: int = 5, *, source_ids=None) -> dict:
        if not isinstance(condition, str) or condition not in CONDITIONS:
            raise RetrievalError("UNSUPPORTED_CONTEXT_RETRIEVAL_CONDITION")
        if not isinstance(query, str) or len(query) > 2000 or any(ord(c) < 32 and not c.isspace() for c in query):
            raise RetrievalError("INVALID_QUERY")
        if type(top_k) is not int or not 1 <= top_k <= 100:
            raise RetrievalError("INVALID_TOP_K")
        if source_ids is not None and (not isinstance(source_ids, (list, tuple)) or not source_ids
                or any(not isinstance(s, str) or s not in SOURCE_IDS for s in source_ids)
                or len(set(source_ids)) != len(source_ids)):
            raise RetrievalError("INVALID_SOURCE_FILTER")
        enriched, mode = CONDITIONS[condition]
        if not enriched:
            # Baseline remains usable even if a separate derived artifact is broken.
            return {**self._baseline.search_literature(query, mode, top_k, source_ids=source_ids),
                    "condition": condition, "context_version": None}
        try:
            chunks, contexts, representations, _ = self._verified()
        except RetrievalError:
            return {"status": "UNAVAILABLE", "reason": "CONTEXT_OR_CORPUS_INTEGRITY_FAILURE", "results": [],
                    "external_ai_transmission": "NOT_AUTHORIZED"}
        engine = LexicalEngine({r["original_chunk_id"]: r["text"] for r in representations}, self._ranking_config)
        candidates = {c["chunk_id"] for c in chunks if source_ids is None or c["source_id"] in source_ids}
        ranked = engine.rank(query, mode, candidates=candidates)
        originals = {c["chunk_id"]: c for c in chunks}
        derived = {c["original_chunk_id"]: c for c in contexts}
        reprs = {r["original_chunk_id"]: r for r in representations}
        results = []
        for hit in ranked[:top_k]:
            key = hit["chunk_id"]
            context = derived[key]
            results.append({**_citation(originals[key]), **hit,
                "enrichment_id": context["enrichment_id"], "context_text_sha256": context["context_text_sha256"],
                "input_metadata_sha256": context["input_metadata_sha256"], "derivation": DERIVATION,
                "representation_id": reprs[key]["representation_id"],
                "representation_text_sha256": reprs[key]["representation_text_sha256"]})
        return {"status": "MATCH" if results else "NO_MATCH", "reason": None if results else "NO_POSITIVE_LEXICAL_SCORE",
                "condition": condition, "mode": mode, "context_version": CONTEXT_VERSION, "index_id": self.index_id,
                "original_baseline_index_id": self._baseline.index_id, "total_matches": len(ranked), "results": results,
                "evidence_type": "LITERATURE", "warnings": sorted(set(WARNINGS + [DERIVATION])),
                "external_ai_transmission": "NOT_AUTHORIZED"}


def build_context_index(root, context_config: ContextConfig | None = None,
                        ranking_config: RetrievalConfig | None = None) -> ContextualIndex:
    context_config, ranking_config = context_config or ContextConfig(), ranking_config or RetrievalConfig()
    baseline = build_index(root, ranking_config)
    chunks, baseline_payload = baseline._verified()
    contexts, representations, payload = _artifacts(chunks, baseline_payload, context_config, ranking_config)
    store = LocalCorpusStore(root)
    for name, value in (("contexts", contexts), ("representations", representations), ("index", payload)):
        store.write_json(f"contextual/{payload['index_id']}/{name}.json", value)
    return ContextualIndex(root, payload["index_id"], baseline.index_id, context_config, ranking_config)


def load_context_index(root, index_id: str, baseline_id: str, context_config: ContextConfig | None = None,
                       ranking_config: RetrievalConfig | None = None) -> ContextualIndex:
    index = ContextualIndex(root, index_id, baseline_id, context_config or ContextConfig(), ranking_config or RetrievalConfig())
    index._verified()
    return index
