"""Run explicit local ingestion; stdout contains only non-content audit metadata."""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

from .corpus_manifest import ManifestValidationError, load_manifest
from .document_ingestion import DownloadLimits, IngestionError, LocalCorpusStore, REVIEWED, acquire
from .document_extraction import ExtractionError, config_hash, extract_document
from .document_chunking import ChunkConfig, ChunkingError, chunk_document


def process_source(source_id: str, manifest_path: str | Path, repository_root: str | Path, *,
                   allow_network: bool = False, chunk_config: ChunkConfig | None = None,
                   download_limits: DownloadLimits | None = None) -> dict:
    """Store source-bearing artifacts locally; return a closed metadata summary."""
    manifest = load_manifest(manifest_path)
    data, receipt, cache_hit = acquire(source_id, manifest_path, repository_root, allow_network=allow_network, limits=download_limits)
    source = next(s for s in manifest["sources"] if s["source_id"] == source_id)
    document = extract_document(data, source, receipt)
    chunks = chunk_document(document, chunk_config)
    repeated = extract_document(data, source, receipt)
    repeated_chunks = chunk_document(repeated, chunk_config)
    if document != repeated or chunks != repeated_chunks:
        raise ExtractionError("NONDETERMINISTIC_LOCAL_RESULT")
    digest = config_hash({"original": receipt["original_sha256"], "extractor": document["extractor_version"],
                          "extractor_config": document["extractor_config_sha256"],
                          "chunker_config": chunks[0]["chunker_config_sha256"]})
    store = LocalCorpusStore(repository_root)
    base = f"sources/{source_id}/derived/{digest}"
    store.write_json(base + "/document.json", document)
    store.write_immutable(base + "/normalized.txt", document["text"].encode("utf-8"))
    store.write_json(base + "/chunks.json", chunks)
    # Never return article headings, snippets, paragraphs, licence prose or chunks.
    return {"source_id": source_id, "status": "PROCESSED_REVIEW_REQUIRED", "cache_hit": cache_hit,
            "source_url": receipt["resolved_url"], "retrieved_at_utc": receipt["retrieved_at_utc"],
            "edition": receipt["identity"]["edition"], "rights_basis": receipt["identity"]["licence_url"],
            "retrieved_media_type": receipt["content_type"], "original_sha256": receipt["original_sha256"],
            "normalized_document_sha256": document["normalized_document_sha256"],
            "chunk_ids_sha256": config_hash({"ids": [c["chunk_id"] for c in chunks]}),
            "counts": {**document["counts"], "chunks": len(chunks)},
            "excluded_reason_counts": dict(sorted(Counter(e["reason"] for e in document["excluded"]).items())),
            "citation_bearing_paragraphs": sum(b["claim_scope"] == "CITATION_BEARING_AUTHOR_TEXT" for b in document["blocks"]),
            "warnings": sorted(set(document["warnings"]) | {w for c in chunks for w in c["warnings"]}),
            "physical_page_locators": "UNAVAILABLE_JATS", "source_identity_verified": True,
            "structural_span_hash_checks": "PASS", "same_input_determinism": "PASS",
            "independent_scientific_quality": "PROVISIONAL_NOT_VALIDATED", "derived_directory_id": digest,
            "external_ai_transmission": "NOT_AUTHORIZED"}


def run_corpus(manifest_path: str | Path, repository_root: str | Path, *, allow_network: bool = False,
               source_ids: list[str] | None = None, chunk_config: ChunkConfig | None = None,
               download_limits: DownloadLimits | None = None) -> dict:
    manifest = load_manifest(manifest_path)
    requested = source_ids if source_ids is not None else sorted(REVIEWED)
    if len(set(requested)) != len(requested):
        raise IngestionError("DUPLICATE_SOURCE_REQUEST")
    results = []
    for source_id in sorted(requested):
        try:
            results.append(process_source(source_id, manifest_path, repository_root, allow_network=allow_network,
                                           chunk_config=chunk_config, download_limits=download_limits))
        except (IngestionError, ExtractionError, ChunkingError) as exc:
            # All application exceptions are fixed reason codes, never snippets.
            results.append({"source_id": source_id, "status": "SKIPPED", "reason": str(exc)})
    return {"schema_version": 1, "requested": len(requested), "processed": sum(r["status"] != "SKIPPED" for r in results),
            "metadata_only_source_ids": [s["source_id"] for s in manifest["sources"] if s["source_id"] not in REVIEWED],
            "results": results, "external_ai_calls": 0}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, default=Path.cwd())
    parser.add_argument("--manifest", type=Path, default=Path("corpus/literature_manifest.json"))
    parser.add_argument("--source", action="append", dest="source_ids", help="Reviewed source ID; repeatable")
    parser.add_argument("--download", action="store_true", help="Explicitly permit reviewed-source HTTPS GETs on cache misses")
    parser.add_argument("--max-bytes", type=int, default=10 * 1024 * 1024)
    parser.add_argument("--timeout", type=float, default=25)
    parser.add_argument("--total-timeout", type=float, default=60)
    parser.add_argument("--chunk-chars", type=int, default=1800)
    parser.add_argument("--overlap-chars", type=int, default=200)
    args = parser.parse_args()
    try:
        report = run_corpus(args.manifest, args.repository, allow_network=args.download, source_ids=args.source_ids,
                            chunk_config=ChunkConfig(args.chunk_chars, args.overlap_chars),
                            download_limits=DownloadLimits(args.max_bytes, args.timeout, args.total_timeout))
    except (IngestionError, ManifestValidationError, ChunkingError) as exc:
        print(json.dumps({"status": "FAILED", "reason": str(exc)}))
        return 1
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["processed"] == report["requested"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
