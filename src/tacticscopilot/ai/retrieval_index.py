"""Offline, provenance-bound lexical retrieval. Standard responses contain no prose.

Only the four Step 2.2 audited cached editions are accepted. Revalidation uses
the original XML, current reviewed extractor and exact chunker before every
search/access. No acquisition, network, model, or permission upgrade is provided.
"""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
import re
import unicodedata

from .corpus_manifest import load_manifest
from .document_ingestion import ACQUISITION_VERSION, REVIEW_DATE, LocalCorpusStore, REVIEWED, acquire, reviewed_source
from .document_extraction import config_hash, extract_document, sha256
from .document_chunking import ChunkConfig, chunk_document

VERSION = "local-lexical-retrieval-v1"
MODES = ("BM25", "TFIDF_LEXICAL_VECTOR", "HYBRID")
SOURCE_IDS = tuple(sorted(set(REVIEWED) - {"bauer2021-counterpressing"}))
TOKENIZER = {"version": "unicode-word-v1", "unicode": "NFC then casefold",
             "unicode_database_version": unicodedata.unidata_version,
             "pattern": r"[^\W_]+", "stopwords": [], "stemming": False,
             "query_term_frequency": "binary", "oov_query_terms": "discard"}
WARNINGS = ["LITERATURE_CONTEXT_NOT_EVENT_PROOF", "INDEPENDENT_SCIENTIFIC_REVIEW_PENDING",
            "MATHEMATICAL_PARAGRAPHS_OMITTED", "REAL_RETRIEVAL_ACCURACY_NOT_EVALUATED"]


class RetrievalError(ValueError):
    """Content-free input or integrity failure code."""


@dataclass(frozen=True)
class RetrievalConfig:
    k1: float = 1.2
    b: float = 0.75
    rrf_k: float = 60.0

    def __post_init__(self):
        for value in (self.k1, self.b, self.rrf_k):
            if type(value) not in (int, float) or not math.isfinite(value):
                raise RetrievalError("INVALID_RETRIEVAL_CONFIGURATION")
        if not (0 < self.k1 <= 10 and 0 <= self.b <= 1 and 0 < self.rrf_k <= 1000):
            raise RetrievalError("INVALID_RETRIEVAL_CONFIGURATION")


def tokenize(text: str) -> list[str]:
    return re.findall(TOKENIZER["pattern"], unicodedata.normalize("NFC", text).casefold())


def _read_json(path: Path):
    def unique(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise RetrievalError("DUPLICATE_JSON_KEY")
            out[key] = value
        return out

    def finite(_):
        raise RetrievalError("NONFINITE_JSON")

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique, parse_constant=finite)


def _digest(value):
    if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value):
        raise RetrievalError("INVALID_FINGERPRINT")
    return value


def verify_corpus(repository_root: str | Path) -> tuple[list[dict], dict]:
    """Read only audit-selected four editions; independently regenerate all spans.

    Returns local content to trusted Python only. Errors never include article
    strings. Extra historical derivative directories are preserved but not read.
    """
    try:
        root = Path(repository_root).resolve(strict=True)
        store = LocalCorpusStore(root)
        manifest_path = root / "corpus/literature_manifest.json"
        audit_path = root / "corpus/local_ingestion_audit.json"
        manifest = load_manifest(manifest_path)
        audit = _read_json(audit_path)
        metadata_only = sorted(s["source_id"] for s in manifest["sources"] if s["source_id"] not in REVIEWED)
        if (audit["processed"] != 4 or audit["requested"] != 5 or audit["external_ai_calls"] != 0
                or sorted(audit["metadata_only_unprocessed"]) != metadata_only
                or audit["status"] != "PASS_WITH_EXPLICIT_SKIPS"
                or audit["scientific_quality"] != "PROVISIONAL_INDEPENDENT_REVIEW_REQUIRED"):
            raise RetrievalError("AUDIT_SCOPE_MISMATCH")
        rows = {r["source_id"]: r for r in audit["results"]}
        if (len(rows) != len(audit["results"]) or set(rows) != set(REVIEWED)
                or rows["bauer2021-counterpressing"] != {"source_id": "bauer2021-counterpressing",
                                                       "status": "SKIPPED", "reason": "HTTP_406"}):
            raise RetrievalError("AUDIT_SOURCE_SET_OR_BAUER_OUTCOME_CHANGED")
        chunks, bindings = [], []
        for sid in SOURCE_IDS:
            row = rows[sid]
            source, policy = reviewed_source(manifest, sid)
            raw, receipt, cached = acquire(sid, manifest_path, root, allow_network=False)
            if not cached:
                raise RetrievalError("CACHE_REQUIRED")
            if (receipt.get("schema_version") != 1 or receipt.get("acquisition_version") != ACQUISITION_VERSION
                    or receipt.get("review_date") != REVIEW_DATE or receipt.get("requested_url") != policy["url"]):
                raise RetrievalError("RECEIPT_VERSION_OR_REVIEW_MISMATCH")
            digest = _digest(row["derived_directory_id"])
            base = f"sources/{sid}/derived/{digest}"
            document = _read_json(store.path(base + "/document.json"))
            expected_document = extract_document(raw, source, receipt)
            if config_hash(document) != config_hash(expected_document) or store.path(base + "/normalized.txt").read_bytes() != document["text"].encode("utf-8"):
                raise RetrievalError("DOCUMENT_OR_EXCLUSION_LEDGER_MISMATCH")
            records = _read_json(store.path(base + "/chunks.json"))
            expected = chunk_document(document, ChunkConfig())
            expected_digest = config_hash({"original": receipt["original_sha256"],
                "extractor": document["extractor_version"], "extractor_config": document["extractor_config_sha256"],
                "chunker_config": expected[0]["chunker_config_sha256"]})
            if config_hash({"chunks": records}) != config_hash({"chunks": expected}) or digest != expected_digest:
                raise RetrievalError("CHUNK_OR_CONFIGURATION_MISMATCH")
            counts = {**document["counts"], "chunks": len(records)}
            expected_fields = {"status": "PROCESSED_REVIEW_REQUIRED", "counts": counts,
                "original_sha256": receipt["original_sha256"],
                "normalized_document_sha256": document["normalized_document_sha256"],
                "chunk_ids_sha256": config_hash({"ids": [c["chunk_id"] for c in records]}),
                "source_url": receipt["resolved_url"], "edition": receipt["identity"]["edition"],
                "retrieved_at_utc": receipt["retrieved_at_utc"],
                "rights_basis": receipt["identity"]["licence_url"], "retrieved_media_type": receipt["content_type"],
                "external_ai_transmission": "NOT_AUTHORIZED", "source_identity_verified": True,
                "independent_scientific_quality": "PROVISIONAL_NOT_VALIDATED"}
            if config_hash({k: row.get(k) for k in expected_fields}) != config_hash(expected_fields):
                raise RetrievalError("AUDITED_VERSION_OR_COUNTS_MISMATCH")
            bindings.append({"source_id": sid, **expected_fields,
                "derived_directory_id": digest, "receipt_sha256": config_hash(receipt),
                "document_exclusions_sha256": config_hash({"excluded": document["excluded"]}),
                "extractor_config_sha256": document["extractor_config_sha256"],
                "chunker_config_sha256": records[0]["chunker_config_sha256"],
                "complete_chunk_records_sha256": config_hash({"chunks": records})})
            chunks.extend(records)
        if len({c["chunk_id"] for c in chunks}) != len(chunks):
            raise RetrievalError("DUPLICATE_CORPUS_CHUNK")
        implementation = {name: sha256(Path(__file__).with_name(name).read_bytes()) for name in
            ("retrieval_index.py", "corpus_manifest.py", "document_ingestion.py", "document_extraction.py", "document_chunking.py")}
        binding = {"manifest_sha256": sha256(manifest_path.read_bytes()),
                   "audit_sha256": sha256(audit_path.read_bytes()), "sources": bindings,
                   "metadata_only_source_ids": metadata_only, "bauer": rows["bauer2021-counterpressing"],
                   "implementation_sha256": implementation}
        return sorted(chunks, key=lambda c: c["chunk_id"]), binding
    except RetrievalError:
        raise
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError):
        raise RetrievalError("CORPUS_UNAVAILABLE_OR_INTEGRITY_FAILURE") from None


class LexicalEngine:
    """Pure ranking mathematics; input may also be wholly synthetic test prose.

    This class confers no provenance/rights approval. Use LiteratureIndex for
    real corpus searches. Statistics/vocabulary must remain local for real text.
    """

    def __init__(self, documents: dict[str, str], config: RetrievalConfig | None = None):
        self.config = config or RetrievalConfig()
        if (not isinstance(documents, dict) or any(not isinstance(k, str) or not k or not isinstance(v, str)
                                                 for k, v in documents.items())):
            raise RetrievalError("INVALID_LEXICAL_DOCUMENTS")
        self.tf = {key: dict(sorted(Counter(tokenize(documents[key])).items())) for key in sorted(documents)}
        self.lengths = {key: sum(terms.values()) for key, terms in self.tf.items()}
        self.n = len(self.tf)
        self.avgdl = sum(self.lengths.values()) / self.n if self.n else 0.0
        self.df = dict(sorted(Counter(term for terms in self.tf.values() for term in terms).items()))
        self.postings = {term: {key: terms[term] for key, terms in self.tf.items() if term in terms}
                         for term in self.df}
        self.idf = {term: math.log((self.n + 1) / (df + 1)) + 1 for term, df in self.df.items()}
        self.vectors = {}
        for key, terms in self.tf.items():
            weights = {term: count * self.idf[term] for term, count in terms.items()}
            norm = math.sqrt(math.fsum(v * v for v in weights.values()))
            self.vectors[key] = {term: value / norm for term, value in weights.items()} if norm else {}

    def statistics(self) -> dict:
        return {"postings": self.postings, "term_frequencies": self.tf, "document_lengths": self.lengths, "document_frequencies": self.df,
                "document_count": self.n, "average_document_length": self.avgdl, "tfidf_idf": self.idf,
                "normalized_tfidf_vectors": self.vectors}

    def rank(self, query: str, mode: str, *, candidates: set[str] | None = None) -> list[dict]:
        if not isinstance(query, str) or len(query) > 2000 or any(ord(c) < 32 and not c.isspace() for c in query):
            raise RetrievalError("INVALID_QUERY")
        if mode not in MODES:
            raise RetrievalError("UNSUPPORTED_RETRIEVAL_MODE")
        if candidates is not None and not candidates.issubset(self.tf):
            raise RetrievalError("UNKNOWN_CANDIDATE")
        terms = sorted(set(tokenize(query)) & self.df.keys())
        selected = sorted(self.tf if candidates is None else candidates)
        bm, cosine = {}, {}
        norm = math.sqrt(math.fsum(self.idf[t] ** 2 for t in terms))
        qvector = {t: self.idf[t] / norm for t in terms} if norm else {}
        for key in selected:
            denominator_length = 1 - self.config.b + self.config.b * self.lengths[key] / self.avgdl if self.avgdl else 1
            bm[key] = math.fsum(math.log(1 + (self.n - self.df[t] + 0.5) / (self.df[t] + 0.5))
                * self.tf[key][t] * (self.config.k1 + 1) / (self.tf[key][t] + self.config.k1 * denominator_length)
                for t in terms if t in self.tf[key])
            cosine[key] = math.fsum(qvector[t] * self.vectors[key].get(t, 0) for t in terms)
        ordered = {}
        for name, scores in (("BM25", bm), ("TFIDF_LEXICAL_VECTOR", cosine)):
            ordered[name] = sorted((key for key in selected if scores[key] > 0), key=lambda key: (-scores[key], key))
        ranks = {name: {key: i for i, key in enumerate(keys, 1)} for name, keys in ordered.items()}
        hybrid = {key: math.fsum(1 / (self.config.rrf_k + ranks[name][key]) for name in MODES[:2]
                                      if key in ranks[name]) for key in selected}
        scores = {"BM25": bm, "TFIDF_LEXICAL_VECTOR": cosine, "HYBRID": hybrid}[mode]
        result = sorted((key for key in selected if scores[key] > 0), key=lambda key: (-scores[key], key))
        return [{"chunk_id": key, "rank": i, "score": scores[key], "components": {
            name: {"rank": ranks[name].get(key), "score": component[key]} for name, component in
            (("BM25", bm), ("TFIDF_LEXICAL_VECTOR", cosine))}} for i, key in enumerate(result, 1)]


def _payload(chunks, binding, config):
    engine = LexicalEngine({c["chunk_id"]: c["text"] for c in chunks}, config)
    payload = {"schema_version": 1, "implementation_version": VERSION, "tokenizer": TOKENIZER,
               "configuration": asdict(config), "binding": binding, "statistics": engine.statistics()}
    return {**payload, "index_id": config_hash(payload)}


class LiteratureIndex:
    """Ignored immutable index handle. No content-bearing representation/export."""

    def __init__(self, repository_root, config, index_id):
        self._root = Path(repository_root).resolve()
        self._config = config
        self.index_id = _digest(index_id)

    def _verified(self):
        chunks, binding = verify_corpus(self._root)
        payload = _payload(chunks, binding, self._config)
        path = LocalCorpusStore(self._root).path(f"indices/{self.index_id}/index.json")
        try:
            if payload["index_id"] != self.index_id or config_hash(_read_json(path)) != config_hash(payload):
                raise RetrievalError("INDEX_STALE_OR_CORRUPT")
        except (OSError, ValueError, TypeError):
            raise RetrievalError("INDEX_STALE_OR_CORRUPT") from None
        return chunks, payload

    def search_literature(self, query: str, mode: str = "HYBRID", top_k: int = 5, *, source_ids=None) -> dict:
        if type(top_k) is not int or not 1 <= top_k <= 100:
            raise RetrievalError("INVALID_TOP_K")
        if source_ids is not None and (not isinstance(source_ids, (list, tuple)) or not source_ids
                or any(not isinstance(s, str) or s not in SOURCE_IDS for s in source_ids)
                or len(set(source_ids)) != len(source_ids)):
            raise RetrievalError("INVALID_SOURCE_FILTER")
        try:
            chunks, _ = self._verified()
        except RetrievalError:
            return {"status": "UNAVAILABLE", "reason": "CORPUS_OR_INDEX_INTEGRITY_FAILURE", "results": [],
                    "external_ai_transmission": "NOT_AUTHORIZED"}
        engine = LexicalEngine({c["chunk_id"]: c["text"] for c in chunks}, self._config)
        candidates = {c["chunk_id"] for c in chunks if source_ids is None or c["source_id"] in source_ids}
        ranked = engine.rank(query, mode, candidates=candidates)
        by_id = {c["chunk_id"]: c for c in chunks}
        results = []
        for hit in ranked[:top_k]:
            c = by_id[hit["chunk_id"]]
            results.append({**hit, "source_id": c["source_id"], "title": c["source"]["title"],
                "subtitle": c["source"]["subtitle"],
                "authors": deepcopy(c["source"]["authors"]), "publication_year": c["source"]["publication_year"],
                "doi": c["source"]["doi"], "canonical_url": c["source"]["canonical_url"],
                "source_url": c["retrieval"]["resolved_url"], "edition": c["identity"]["edition"],
                "locators": deepcopy(c["locators"]), "section_key": c["section_key"],
                "start": c["start"], "end": c["end"], "offset_unit": c["offset_unit"],
                "original_sha256": c["retrieval"]["original_sha256"],
                "normalized_document_sha256": c["normalized_document_sha256"], "text_sha256": c["text_sha256"],
                "manifest_sha256": c["retrieval"]["manifest_sha256"],
                "source_snapshot_sha256": c["retrieval"]["source_snapshot_sha256"],
                "extractor_config_sha256": c["extractor_config_sha256"],
                "chunker_config_sha256": c["chunker_config_sha256"],
                "document_exclusions_sha256": c["document_exclusions_sha256"],
                "rights": deepcopy(c["source"]["rights"]), "status": c["status"],
                "source_limitations": list(c["source"]["limitations"]),
                "source_extraction_warnings": list(c["source"]["extraction"]["warnings"]),
                "claim_scopes": list(c["claim_scopes"]), "warnings": sorted(set(c["warnings"] + WARNINGS)),
                "external_ai_transmission": "NOT_AUTHORIZED"})
        return {"status": "MATCH" if results else "NO_MATCH", "reason": None if results else "NO_POSITIVE_LEXICAL_SCORE",
                "mode": mode, "index_id": self.index_id, "total_matches": len(ranked), "results": results,
                "evidence_type": "LITERATURE", "warnings": list(WARNINGS),
                "external_ai_transmission": "NOT_AUTHORIZED"}

    def resolve_local_text(self, chunk_id: str) -> str:
        """Trusted local Python only; never an MCP/export endpoint. Rechecks all input."""
        chunks, _ = self._verified()
        for c in chunks:
            if c["chunk_id"] == chunk_id:
                return c["text"]
        raise RetrievalError("CHUNK_NOT_IN_VERIFIED_INDEX")


def build_index(repository_root: str | Path, config: RetrievalConfig | None = None) -> LiteratureIndex:
    config = config or RetrievalConfig()
    chunks, binding = verify_corpus(repository_root)
    payload = _payload(chunks, binding, config)
    LocalCorpusStore(repository_root).write_json(f"indices/{payload['index_id']}/index.json", payload)
    return LiteratureIndex(repository_root, config, payload["index_id"])


def load_index(repository_root: str | Path, index_id: str, config: RetrievalConfig | None = None) -> LiteratureIndex:
    index = LiteratureIndex(repository_root, config or RetrievalConfig(), index_id)
    index._verified()
    return index


def search_literature(query: str, mode: str = "HYBRID", top_k: int = 5, *, index: LiteratureIndex, source_ids=None) -> dict:
    return index.search_literature(query, mode, top_k, source_ids=source_ids)
