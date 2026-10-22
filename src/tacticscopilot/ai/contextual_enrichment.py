"""Local literal metadata context, not an LLM summary or source quotation.

Real callers must first pass retrieval_index.verify_corpus. Pure construction
checks internal consistency; it cannot authenticate an arbitrary caller's XML.
No article text is used to generate contextual assertions.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass
import json
import re

from .document_extraction import config_hash, sha256
from .retrieval_index import RetrievalError

CONTEXT_VERSION = "STRUCTURAL_CONTEXT_V1"
DERIVATION = "DERIVED_CONTEXT_NOT_SOURCE_QUOTE"
BOUNDARY = ("Literature context only; not event proof. Omitted mathematics, tables, figures and references "
            "are not reconstructed. Independent scientific review remains required.")
FIELD_ORIGINS = {
    "document_title": "/source/title", "source_id": "/source_id",
    "section_hierarchy": "/section_path", "reviewed_scope": "/source/relevance",
    "reviewed_limitations": "/source/limitations",
}


@dataclass(frozen=True)
class ContextConfig:
    version: str = CONTEXT_VERSION
    representation: str = "context-prepend-two-lf-v1"
    max_context_chars: int = 2400

    def __post_init__(self):
        if (self.version != CONTEXT_VERSION or self.representation != "context-prepend-two-lf-v1"
                or type(self.max_context_chars) is not int or not 500 <= self.max_context_chars <= 4096):
            raise RetrievalError("INVALID_CONTEXT_CONFIGURATION")


def render_structural_fields(fields: dict, config: ContextConfig | None = None) -> tuple[str, list[dict]]:
    """Render literal supplied metadata. Synthetic use does not confer verification.

    No truncation, paraphrase, inference, page creation or body-text summarizing.
    Assertions bind context spans to input field fingerprints or fixed policy.
    """
    config = config or ContextConfig()
    if not isinstance(fields, dict) or set(fields) != set(FIELD_ORIGINS):
        raise RetrievalError("INVALID_CONTEXT_METADATA_FIELDS")
    for name in ("document_title", "source_id", "reviewed_scope"):
        if not isinstance(fields[name], str) or not fields[name].strip() or any(ord(c) < 32 for c in fields[name]):
            raise RetrievalError("INVALID_CONTEXT_METADATA_TEXT")
    for name in ("section_hierarchy", "reviewed_limitations"):
        if (not isinstance(fields[name], list) or (name == "reviewed_limitations" and not fields[name])
                or any(not isinstance(s, str) or not s.strip() or any(ord(c) < 32 for c in s) for s in fields[name])):
            raise RetrievalError("INVALID_CONTEXT_METADATA_LIST")
    labels = {"document_title": "Document title", "source_id": "Verified source ID",
              "section_hierarchy": "Original section hierarchy",
              "reviewed_scope": "Project-reviewed scope (not an author finding)",
              "reviewed_limitations": "Project-reviewed limitations"}
    lines, assertions, cursor = [], [], 0
    for name in FIELD_ORIGINS:
        value = fields[name]
        rendered = json.dumps(value, ensure_ascii=False) if isinstance(value, list) else value
        line = labels[name] + ": " + rendered
        start = cursor + len(labels[name]) + 2
        assertions.append({"origin": FIELD_ORIGINS[name], "kind": "LITERAL_METADATA",
            "input_value_sha256": config_hash({"value": value}), "start": start, "end": start + len(rendered),
            "rendered_value_sha256": sha256(rendered.encode("utf-8"))})
        lines.append(line)
        cursor += len(line) + 1
    assertions.append({"origin": "STRUCTURAL_CONTEXT_V1_POLICY", "kind": "FIXED_EVIDENCE_BOUNDARY",
        "input_value_sha256": config_hash({"value": BOUNDARY}), "start": cursor, "end": cursor + len(BOUNDARY),
        "rendered_value_sha256": sha256(BOUNDARY.encode("utf-8"))})
    text = "\n".join(lines + [BOUNDARY])
    if len(text) > config.max_context_chars:
        raise RetrievalError("CONTEXT_TOO_LONG_REQUIRES_REVIEW")
    return text, assertions


def _guard_chunk(chunk: dict) -> None:
    try:
        source, receipt = chunk["source"], chunk["retrieval"]
        expected_id = (f"{chunk['source_id']}:{chunk['normalized_document_sha256']}:"
                       f"{chunk['start']}-{chunk['end']}:{chunk['chunker_config_sha256']}")
        if (chunk["record_kind"] != "LITERATURE_CHUNK" or chunk["source_id"] != source["source_id"]
                or chunk["source_id"] != receipt["source_id"] or chunk["chunk_id"] != expected_id
                or type(chunk["start"]) is not int or type(chunk["end"]) is not int
                or not 0 <= chunk["start"] < chunk["end"]
                or chunk["end"] - chunk["start"] != len(chunk["text"])
                or sha256(chunk["text"].encode("utf-8")) != chunk["text_sha256"]
                or config_hash(source) != receipt["source_snapshot_sha256"]
                or config_hash(chunk["chunker_config"]) != chunk["chunker_config_sha256"]
                or chunk["status"] != "REVIEW_REQUIRED" or chunk["external_ai_transmission"] != "NOT_AUTHORIZED"
                or source["rights"]["status"] != "CC_BY_4_0"
                or source["rights"]["local_text_processing"] != "CONDITIONAL"
                or source["rights"]["external_ai_transmission"] != "NOT_AUTHORIZED"
                or not chunk["locators"]):
            raise RetrievalError("INVALID_CONTEXT_CHUNK_PROVENANCE")
        for name in ("normalized_document_sha256", "document_exclusions_sha256", "extractor_config_sha256"):
            if not re.fullmatch("[0-9a-f]{64}", chunk[name]):
                raise RetrievalError("INVALID_CONTEXT_CHUNK_FINGERPRINT")
        for loc in chunk["locators"]:
            if (loc["format"] != "JATS_XML" or not loc["element_path"].startswith("article/body/")
                    or loc["physical_page_index"] is not None or loc["printed_page_label"] is not None):
                raise RetrievalError("INVALID_CONTEXT_LOCATOR")
    except RetrievalError:
        raise
    except (KeyError, TypeError, ValueError, AttributeError):
        raise RetrievalError("MALFORMED_CONTEXT_CHUNK") from None


def construct_context(chunk: dict, config: ContextConfig | None = None) -> dict:
    config = config or ContextConfig()
    _guard_chunk(chunk)
    fields = {"document_title": chunk["source"]["title"], "source_id": chunk["source_id"],
              "section_hierarchy": chunk["section_path"], "reviewed_scope": chunk["source"]["relevance"],
              "reviewed_limitations": chunk["source"]["limitations"]}
    text, assertions = render_structural_fields(fields, config)
    identity = {"original_chunk_id": chunk["chunk_id"], "construction_version": CONTEXT_VERSION,
                "input_metadata_sha256": config_hash({"fields": fields, "source_sha256": config_hash(chunk["source"]),
                    "locators": chunk["locators"], "section_key": chunk["section_key"], "warnings": chunk["warnings"]}),
                "context_text_sha256": sha256(text.encode("utf-8")), "configuration_sha256": config_hash(asdict(config))}
    return {"schema_version": 1, "derivation": DERIVATION, **identity, "enrichment_id": config_hash(identity),
            "source_id": chunk["source_id"], "original_chunk_record_sha256": config_hash(chunk),
            "configuration": asdict(config), "text": text, "assertions": assertions,
            "rights": deepcopy(chunk["source"]["rights"]), "status": chunk["status"],
            "warnings": sorted(set(chunk["warnings"] + [DERIVATION, "MATHEMATICAL_PARAGRAPHS_OMITTED"])),
            "document_exclusions_sha256": chunk["document_exclusions_sha256"],
            "external_ai_transmission": "NOT_AUTHORIZED"}


def validate_context(chunk: dict, context: dict, config: ContextConfig | None = None) -> None:
    try:
        if config_hash(context) != config_hash(construct_context(chunk, config)):
            raise RetrievalError("CONTEXT_PROVENANCE_OR_CONFIGURATION_MISMATCH")
    except (TypeError, ValueError) as exc:
        if isinstance(exc, RetrievalError):
            raise
        raise RetrievalError("MALFORMED_CONTEXT_RECORD") from None


def searchable_representation(chunk: dict, context: dict, config: ContextConfig | None = None) -> dict:
    config = config or ContextConfig()
    validate_context(chunk, context, config)
    text = context["text"] + "\n\n" + chunk["text"]
    identity = {"original_chunk_id": chunk["chunk_id"], "enrichment_id": context["enrichment_id"],
                "representation_version": config.representation, "configuration_sha256": config_hash(asdict(config)),
                "representation_text_sha256": sha256(text.encode("utf-8"))}
    return {**identity, "representation_id": config_hash(identity), "text": text,
            "original_evidence_start_in_representation": len(context["text"]) + 2,
            "original_text_sha256": chunk["text_sha256"], "derivation": DERIVATION,
            "source_id": chunk["source_id"], "normalized_document_sha256": chunk["normalized_document_sha256"],
            "document_exclusions_sha256": chunk["document_exclusions_sha256"],
            "rights": deepcopy(context["rights"]), "warnings": list(context["warnings"]),
            "external_ai_transmission": "NOT_AUTHORIZED", "status": "REVIEW_REQUIRED"}
