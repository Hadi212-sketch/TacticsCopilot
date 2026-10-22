"""Authenticated local literature metadata; no answering, inference or transport.

The repository root is a trusted host configuration, not a model argument.
Only verify_corpus's regenerated original chunks can supply registry pins.
"""
from copy import deepcopy
from pathlib import Path

from .claim_validation import validate_claim
from .document_extraction import config_hash
from .evidence_contracts import (
    ContractError, EvidenceRegistry, evidence_reference, fingerprint,
    make_evidence, require,
)
from .retrieval_index import MODES, SOURCE_IDS, RetrievalError, _read_json, load_index, verify_corpus

VERSION = "authenticated-literature-adapter-v1"


class AdapterError(ValueError):
    """Fixed content-free failures; no fallback to other sources or contexts."""


def _project_original(chunk, source_binding):
    """Private projection, called only on the gate's output, not proposed citations."""
    s, receipt = chunk["source"], chunk["retrieval"]
    require(chunk["record_kind"] == "LITERATURE_CHUNK" and chunk["status"] == "REVIEW_REQUIRED"
            and chunk["external_ai_transmission"] == "NOT_AUTHORIZED")
    payload = {key: deepcopy(chunk[key]) for key in (
        "chunk_id", "normalized_document_sha256", "text_sha256", "start", "end", "locators",
        "extractor_config_sha256", "chunker_config_sha256", "document_exclusions_sha256")}
    payload.update({key: receipt[key] for key in (
        "original_sha256", "manifest_sha256", "source_snapshot_sha256")})
    payload.update({"bibliography": {"source_id": s["source_id"], "title": s["title"],
        "authors": deepcopy(s["authors"]), "year": s["publication_year"], "doi": s["doi"],
        "canonical_url": s["canonical_url"], "edition": chunk["identity"]["edition"]},
        "omitted_mathematical_paragraphs": source_binding["counts"]["quarantined_research_paragraphs"],
        "rights": {key: s["rights"][key] for key in (
            "status", "local_text_processing", "external_ai_transmission")},
        "scientific_status": chunk["status"], "content_kind": "ORIGINAL_CHUNK",
        "derivation_status": "ORIGINAL_REVIEW_REQUIRED", "derived_record_sha256": None})
    return make_evidence("LITERATURE", payload, origin="VERIFIED_LOCAL_CORPUS", warnings=chunk["warnings"])


class TrustedLiteratureCorpus:
    """Host-owned handle, bound to one verified corpus and existing baseline index.

    No constructor parameter accepts evidence records, hashes, pins or URLs.
    Every operation reauthenticates; changed editions/configurations fail closed.
    Returned evidence is copied and cannot change subsequent trusted projections.
    No new index/cache is built, and no source text accessor is exposed here.
    """
    def __init__(self, repository_root):
        try:
            self.__root = Path(repository_root).resolve(strict=True)
            chunks, binding = verify_corpus(self.__root)
            require({c["source_id"] for c in chunks} == set(SOURCE_IDS))
            self.__binding = config_hash(binding)
            self.__index_id = _read_json(self.__root / "corpus/retrieval_baseline_audit.json")["index_id"]
            load_index(self.__root, self.__index_id)
        except (ContractError, RetrievalError, OSError, KeyError, TypeError, ValueError):
            raise AdapterError("AUTHENTICATED_CORPUS_OR_BASELINE_UNAVAILABLE") from None

    def _authenticated(self):
        try:
            chunks, binding = verify_corpus(self.__root)
            require(config_hash(binding) == self.__binding, "CORPUS_BINDING_CHANGED")
            sources = {s["source_id"]: s for s in binding["sources"]}
            require(set(sources) == set(SOURCE_IDS))
            # Authority is reconstructed from authenticated local input. Neither
            # a caller's evidence object nor a search hit supplies these pins.
            records = {c["chunk_id"]: _project_original(c, sources[c["source_id"]]) for c in chunks}
            pins = {r["evidence_id"]: fingerprint({k: v for k, v in r.items() if k != "evidence_id"})
                    for r in records.values()}
            require(len(records) == len(chunks) == len(pins))
            return records, pins, {c["chunk_id"]: c for c in chunks}
        except (ContractError, RetrievalError, OSError, KeyError, TypeError, ValueError):
            raise AdapterError("CORPUS_AUTHENTICATION_FAILED") from None

    def evidence(self, chunk_id):
        """Copied original metadata only; unknown/derived chunk IDs fail closed."""
        records, _, _ = self._authenticated()
        if type(chunk_id) is not str or chunk_id not in records:
            raise AdapterError("ORIGINAL_CHUNK_NOT_FOUND")
        return deepcopy(records[chunk_id])

    def registry_for(self, references):
        """Only explicitly cited IDs are inserted; missing IDs stay missing."""
        records, pins, _ = self._authenticated()
        requested = {r.get("evidence_id") for r in references
                     if type(r) is dict and type(r.get("evidence_id")) is str} if type(references) is list else set()
        selected = [r for r in records.values() if r["evidence_id"] in requested]
        return EvidenceRegistry(selected, {r["evidence_id"]: pins[r["evidence_id"]] for r in selected})

    def search(self, query, mode="BM25", top_k=5, *, source_ids=None):
        if type(mode) is not str or mode not in MODES:
            raise RetrievalError("UNSUPPORTED_RETRIEVAL_MODE")
        # Check the original corpus both before ranking and after reading its
        # results. Authentication failure never produces partial citations.
        self._authenticated()
        try:
            index = load_index(self.__root, self.__index_id)
            ranked = index.search_literature(query, mode, top_k, source_ids=source_ids)
        except RetrievalError:
            raise AdapterError("BASELINE_INDEX_OR_SEARCH_UNAVAILABLE") from None
        if ranked["status"] == "UNAVAILABLE":
            raise AdapterError("BASELINE_INDEX_OR_SEARCH_UNAVAILABLE")
        records, pins, chunks = self._authenticated()
        results = []
        for hit in ranked["results"]:
            record = records.get(hit["chunk_id"])
            if record is None:
                raise AdapterError("RANKED_CHUNK_NOT_AUTHENTICATED")
            p = record["payload"]; b = p["bibliography"]; c = chunks[p["chunk_id"]]
            # Search citations are checked, never used as provenance authority.
            comparisons = {key: p[key] for key in (
                "chunk_id", "original_sha256", "normalized_document_sha256", "text_sha256", "start", "end",
                "locators", "manifest_sha256", "source_snapshot_sha256", "extractor_config_sha256",
                "chunker_config_sha256", "document_exclusions_sha256")}
            comparisons.update({"source_id": b["source_id"], "title": b["title"], "authors": b["authors"],
                "publication_year": b["year"], "doi": b["doi"], "canonical_url": b["canonical_url"],
                "edition": b["edition"], "rights": c["source"]["rights"], "status": "REVIEW_REQUIRED",
                "external_ai_transmission": "NOT_AUTHORIZED"})
            if any(hit.get(key) != expected for key, expected in comparisons.items()):
                raise AdapterError("RANKED_CITATION_SUBSTITUTED")
            refs = [evidence_reference(record, loc) for loc in p["locators"]]
            registry = EvidenceRegistry([record], {record["evidence_id"]: pins[record["evidence_id"]]})
            for ref in refs:
                require(registry.resolve(ref) is not None)
            results.append({"rank": hit["rank"], "score": hit["score"], "components": deepcopy(hit["components"]),
                "source_id": b["source_id"], "chunk_id": p["chunk_id"], "title": b["title"],
                "doi": b["doi"], "canonical_url": b["canonical_url"], "evidence": record, "references": refs,
                "source_rights": deepcopy(c["source"]["rights"]),
                "source_limitations": deepcopy(c["source"]["limitations"]),
                "source_extraction_warnings": deepcopy(c["source"]["extraction"]["warnings"]),
                "semantic_status": "TRACEABLE_SEMANTIC_REVIEW_REQUIRED"})
        return {"adapter_version": VERSION, "status": ranked["status"], "reason": ranked["reason"],
            "mode": mode, "index_id": self.__index_id, "corpus_binding_sha256": self.__binding,
            "total_matches": ranked["total_matches"], "results": results, "warnings": ranked["warnings"],
            "semantic_entailment": "NOT_EVALUATED", "external_ai_transmission": "NOT_AUTHORIZED"}


def search_tactical_literature_local(query, mode="BM25", top_k=5, *, trusted_corpus=None,
                                    repository_root=None, source_ids=None):
    """Local host API; standard response contains citations, never source prose."""
    if trusted_corpus is not None and repository_root is not None:
        raise AdapterError("AMBIGUOUS_TRUST_ROOT")
    corpus = trusted_corpus if trusted_corpus is not None else TrustedLiteratureCorpus(
        Path.cwd() if repository_root is None else repository_root)
    if type(corpus) is not TrustedLiteratureCorpus:
        raise AdapterError("TRUSTED_HOST_CORPUS_REQUIRED")
    return corpus.search(query, mode, top_k, source_ids=source_ids)


def validate_local_literature_claim(claim, trusted_corpus):
    """Authenticate explicit original citations, then preserve the kernel verdict.

    Corpus failures raise a fixed-code error. Malformed literature claims and
    missing/tampered citations receive the unchanged kernel's abstention status.
    A non-literature claim is outside this narrowly scoped adapter.
    """
    if type(trusted_corpus) is not TrustedLiteratureCorpus:
        raise AdapterError("TRUSTED_HOST_CORPUS_REQUIRED")
    if type(claim) is not dict or claim.get("kind") != "LITERATURE_CONTEXT":
        raise AdapterError("LITERATURE_CLAIM_REQUIRED")
    registry = trusted_corpus.registry_for(claim.get("references"))
    return validate_claim(claim, registry)
