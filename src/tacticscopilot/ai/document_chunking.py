"""Deterministic character/paragraph chunking of locally extracted research prose."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass

from .document_extraction import config_hash, sha256, validate_document


class ChunkingError(ValueError):
    """Content-free contract failure."""


@dataclass(frozen=True)
class ChunkConfig:
    max_chars: int = 1800
    overlap_chars: int = 200
    version: str = "section-paragraph-v1"

    def __post_init__(self):
        if (type(self.max_chars) is not int or not 100 <= self.max_chars <= 10000
                or type(self.overlap_chars) is not int or not 0 <= self.overlap_chars < self.max_chars // 2
                or self.version != "section-paragraph-v1"):
            raise ChunkingError("INVALID_CHUNK_CONFIGURATION")


def chunk_document(document: dict, config: ChunkConfig | None = None) -> list[dict]:
    """Pack actual paragraph boundaries within one source section at a time.

    Whole trailing paragraphs overlap only if they fit the overlap budget. For
    an oversized paragraph, split at whitespace (hard code-point boundary for a
    long unbroken token) with at most overlap_chars. Never emit a heading alone.
    """
    if validate_document(document):
        raise ChunkingError("INVALID_NORMALIZED_DOCUMENT")
    config = config or ChunkConfig()
    settings = asdict(config)
    settings_hash = config_hash(settings)
    text = document["text"]
    blocks = document["blocks"]
    groups = []
    for b in blocks:
        if not groups or groups[-1][0]["section_key"] != b["section_key"]:
            groups.append([])
        groups[-1].append(b)
    result = []
    for group in groups:
        paragraphs = [b for b in group if b["kind"] == "PARAGRAPH"]
        if not paragraphs:
            continue
        start, stop = group[0]["start"], group[-1]["end"]
        previous_end = start
        while start < stop:
            limit = min(start + config.max_chars, stop)
            ends = [b["end"] for b in paragraphs if previous_end < b["end"] <= limit]
            if ends:
                end = max(ends)
            else:
                end = limit
                # Prefer whitespace while still advancing beyond the last chunk.
                boundary = max(text.rfind(" ", start + 1, limit), text.rfind("\n", start + 1, limit))
                if boundary > previous_end and any(b["start"] < boundary and b["end"] > start for b in paragraphs):
                    end = boundary
            while end > start and text[end - 1].isspace():
                end -= 1
            touched = [b for b in group if b["start"] < end and b["end"] > start]
            if end <= previous_end or not any(b["kind"] == "PARAGRAPH" for b in touched):
                raise ChunkingError("CHUNK_CANNOT_ADVANCE_WITH_BODY_PROSE")
            warnings = set(document["warnings"])
            if any((start > b["start"] or end < b["end"]) and b["kind"] == "PARAGRAPH" for b in touched):
                warnings.add("PARTIAL_PARAGRAPH_CHARACTER_SPLIT")
            for b in touched:
                warnings.update(b["warnings"])
            slice_text = text[start:end]
            result.append({"record_kind": "LITERATURE_CHUNK", "schema_version": 1,
                "source_id": document["source_id"], "source": deepcopy(document["source"]),
                "retrieval": deepcopy(document["retrieval"]), "identity": deepcopy(document["identity"]),
                "extractor_version": document["extractor_version"], "normalization": deepcopy(document["normalization"]),
                "extractor_config_sha256": document["extractor_config_sha256"],
                "normalized_document_sha256": document["normalized_document_sha256"],
                "document_exclusions_sha256": config_hash({"excluded": document["excluded"]}),
                "chunker_config": settings.copy(), "chunker_config_sha256": settings_hash,
                "chunk_id": f"{document['source_id']}:{document['normalized_document_sha256']}:{start}-{end}:{settings_hash}",
                "start": start, "end": end, "offset_unit": "UNICODE_CODE_POINTS_HALF_OPEN",
                "text": slice_text, "text_sha256": sha256(slice_text.encode("utf-8")),
                "section_key": group[0]["section_key"], "section_path": list(group[0]["section_path"]),
                "locators": [deepcopy(b["locator"]) for b in touched],
                "claim_scopes": sorted({b["claim_scope"] for b in touched}),
                "status": "REVIEW_REQUIRED", "warnings": sorted(warnings),
                "external_ai_transmission": "NOT_AUTHORIZED"})
            previous_end = end
            if end == stop:
                break
            # Overlap whole paragraphs when possible; never duplicate the same
            # end point. If splitting a paragraph, use a bounded character tail.
            starts = [b["start"] for b in paragraphs if start < b["start"] < end
                      and end - b["start"] <= config.overlap_chars]
            if starts:
                next_start = min(starts)
            elif any(b["start"] < end < b["end"] for b in paragraphs) and config.overlap_chars:
                next_start = max(start + 1, end - config.overlap_chars)
                while next_start < end and not text[next_start - 1].isspace():
                    next_start += 1
            else:
                next_start = end
            while next_start < stop and text[next_start].isspace():
                next_start += 1
            start = next_start
    errors = validate_chunks(document, result)
    if errors:
        raise ChunkingError("CHUNK_PROVENANCE_CONTRACT_FAILED:" + ",".join(errors))
    return result


def validate_chunks(document: dict, chunks: list[dict]) -> tuple[str, ...]:
    """Check exact slices/hashes/IDs, coverage, locators and inherited provenance."""
    errors, ids = set(), set()
    text = document["text"]
    covered = []
    last_start = -1
    for c in chunks:
        start, end = c["start"], c["end"]
        if not (type(start) is int and type(end) is int and 0 <= start < end <= len(text)):
            errors.add("offset_bounds")
            continue
        expected_id = f"{document['source_id']}:{document['normalized_document_sha256']}:{start}-{end}:{config_hash(c['chunker_config'])}"
        if c["chunk_id"] != expected_id or c["chunk_id"] in ids:
            errors.add("chunk_identity")
        if c["offset_unit"] != "UNICODE_CODE_POINTS_HALF_OPEN":
            errors.add("offset_unit")
        ids.add(c["chunk_id"])
        if start <= last_start:
            errors.add("chunk_order")
        last_start = start
        if c["text"] != text[start:end] or sha256(c["text"].encode("utf-8")) != c["text_sha256"]:
            errors.add("source_span_or_text_hash")
        if (c["chunker_config_sha256"] != config_hash(c["chunker_config"])
                or len(c["text"]) > c["chunker_config"]["max_chars"]):
            errors.add("chunk_configuration")
        for key in ("source_id", "source", "retrieval", "identity", "extractor_version", "normalization",
                    "extractor_config_sha256", "normalized_document_sha256"):
            if c[key] != document[key]:
                errors.add("inherited_provenance")
        touched = [b for b in document["blocks"] if b["start"] < end and b["end"] > start]
        if (not any(b["kind"] == "PARAGRAPH" for b in touched)
                or any(b["section_key"] != c["section_key"] for b in touched)
                or c["section_path"] != touched[0]["section_path"]
                or c["locators"] != [b["locator"] for b in touched]):
            errors.add("source_locator_or_section")
        if c["external_ai_transmission"] != "NOT_AUTHORIZED" or c["status"] != "REVIEW_REQUIRED":
            errors.add("permission_or_confidence_upgrade")
        if (not set(document["warnings"]).issubset(c["warnings"])
                or any(not set(b["warnings"]).issubset(c["warnings"]) for b in touched)
                or c["document_exclusions_sha256"] != config_hash({"excluded": document["excluded"]})):
            errors.add("uncertainty_envelope")
        covered.append((start, end))
    # Every non-whitespace body character must survive chunking, including long
    # paragraphs; heading-only sections deliberately have no retrieval chunks.
    for b in document["blocks"]:
        if b["kind"] != "PARAGRAPH":
            continue
        pos = b["start"]
        for lo, hi in covered:
            if hi <= pos or lo >= b["end"]:
                continue
            if lo > pos and text[pos:min(lo, b["end"])].strip():
                errors.add("body_coverage_gap")
            pos = max(pos, min(hi, b["end"]))
        if pos < b["end"] and text[pos:b["end"]].strip():
            errors.add("body_coverage_gap")
    if not chunks:
        errors.add("no_body_chunks")
    return tuple(sorted(errors))
