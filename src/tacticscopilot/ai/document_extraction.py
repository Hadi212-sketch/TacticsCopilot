"""Local, conservative JATS extraction; never prints article content or uses OCR.

Only publisher-deposited research-article XML is supported. HTML/PDF are rejected
instead of pretending that a web page or PDF text stream has reliable locators.
"""

from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import re
import unicodedata
import xml.etree.ElementTree as ET

EXTRACTOR_VERSION = "jats-body-v1"
NORMALIZATION = {"version": "nfc-whitespace-v1", "unicode": "NFC",
                 "whitespace": "collapse within element; two LF between blocks",
                 "ocr": False, "dehyphenation": False, "stemming": False}
CC_BY = "https://creativecommons.org/licenses/by/4.0/"
OMIT = {"fig", "table-wrap", "disp-formula", "inline-formula", "fn", "fn-group",
        "ref-list", "supplementary-material", "media", "boxed-text", "caption",
        "attrib", "permissions", "license", "sup", "sub", "tex-math", "math"}
OMIT.update({"inline-graphic", "graphic", "alternatives"})
INLINE = {"p", "italic", "bold", "underline", "monospace", "sc", "named-content", "ext-link", "xref", "styled-content"}
OMIT_SECTIONS = {"references", "acknowledgments", "acknowledgements", "funding",
                 "conflict of interest", "author contributions", "data availability statement"}
EXTRACTOR_CONFIG = {"version": EXTRACTOR_VERSION, "normalization": NORMALIZATION,
                    "omitted_elements": sorted(OMIT), "omitted_sections": sorted(OMIT_SECTIONS),
                    "permitted_inline_elements": sorted(INLINE), "exclusion_record_version": 2,
                    "unsupported_heading_policy": "QUARANTINE_ENTIRE_SECTION"}
BASE_WARNINGS = ["INDEPENDENT_SCIENTIFIC_REVIEW_PENDING", "NO_VERIFIED_PAGE_LOCATORS",
                 "REFERENCES_AND_NON_PROSE_NOT_INGESTED", "CITATION_ENTAILMENT_NOT_EVALUATED"]


class ExtractionError(ValueError):
    """Content-free failure code, safe to include in a verification summary."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def config_hash(value: dict) -> str:
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                             separators=(",", ":"), allow_nan=False).encode("utf-8"))


def normalize(text: str) -> str:
    """Preserve wording, punctuation and numeric characters; no guessed repairs."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip()


def _plain(element: ET.Element | None) -> str:
    return "" if element is None else "".join(element.itertext())


def _name(text: str) -> str:
    return re.sub(r"[\W_]", "", unicodedata.normalize("NFC", text).casefold())


def _parse(data: bytes) -> ET.Element:
    if len(data) > 10 * 1024 * 1024:
        raise ExtractionError("XML_SIZE_LIMIT")
    try:
        text = data.decode("utf-8-sig", errors="strict")
        declared_encoding = re.search(r"encoding\s*=\s*[\"']([^\"']+)", text[:200], re.I)
        if "<!ENTITY" in text.upper() or (declared_encoding and declared_encoding[1].lower() not in {"utf-8", "utf8"}):
            raise ExtractionError("XML_ENTITY_OR_ENCODING_REJECTED")
        root = ET.fromstring(text)
    except (UnicodeError, ET.ParseError) as exc:
        raise ExtractionError("MALFORMED_UTF8_XML") from exc
    if root.tag != "article" or root.get("article-type") != "research-article":
        raise ExtractionError("NOT_PUBLISHED_JATS_RESEARCH_ARTICLE")
    if "manuscript" in " ".join(root.attrib.values()).casefold():
        raise ExtractionError("UNREVIEWED_MANUSCRIPT_VERSION")
    return root


def inspect_article(data: bytes, source: dict, *, format_name: str = "JATS_XML") -> dict:
    """Verify the actual document, not just HTTP MIME or manifest assertions."""
    if format_name != "JATS_XML":
        raise ExtractionError("UNSUPPORTED_FORMAT_NO_RELIABLE_EXTRACTOR")
    root = _parse(data)
    meta = root.find("front/article-meta")
    if meta is None or root.find("body") is None:
        raise ExtractionError("MISSING_ARTICLE_METADATA_OR_BODY")
    dois = [normalize(_plain(e)).lower() for e in meta.findall("article-id")
            if e.get("pub-id-type") == "doi"]
    title = normalize(_plain(meta.find("title-group/article-title")))
    authors = []
    for group in meta.findall("contrib-group"):
        for contrib in group.findall("contrib"):
            if contrib.get("contrib-type", group.get("content-type")) != "author":
                continue
            name = contrib.find("name")
            if name is None:
                raise ExtractionError("UNSUPPORTED_AUTHOR_REPRESENTATION")
            authors.append(normalize(_plain(name.find("given-names")) + " " + _plain(name.find("surname"))))
    if dois != [source["doi"].lower()] or _name(title) != _name(source["title"]):
        raise ExtractionError("SOURCE_DOI_OR_TITLE_MISMATCH")
    if [_name(x) for x in authors] != [_name(x) for x in source["authors"]]:
        raise ExtractionError("SOURCE_AUTHOR_ORDER_MISMATCH")
    years = [_plain(e.find("year")) for e in meta.findall("pub-date")]
    if str(source["publication_year"]) not in years:
        raise ExtractionError("SOURCE_PUBLICATION_YEAR_MISMATCH")
    versions = [normalize(_plain(e)) for e in meta.findall("article-version")]
    if versions not in ([], ["1"]):
        raise ExtractionError("UNREVIEWED_ARTICLE_VERSION")
    permissions = meta.find("permissions")
    if permissions is None:
        raise ExtractionError("NO_ARTICLE_SPECIFIC_RIGHTS")
    licences = list(permissions.iter("license"))
    if not licences:
        raise ExtractionError("NO_ARTICLE_SPECIFIC_LICENCE")
    links = []
    for licence in licences:
        for e in licence.iter():
            links.extend(v for k, v in e.attrib.items() if k.endswith("href"))
            if e.tag.endswith("license_ref") and e.text:
                links.append(e.text)
    cc_links = {s.strip().replace("http://", "https://").rstrip("/") + "/"
                for s in links if "creativecommons.org/licenses/" in s}
    if cc_links != {CC_BY}:
        raise ExtractionError("ARTICLE_LICENCE_NOT_EXCLUSIVELY_CC_BY_4_0")
    return {"doi": source["doi"], "title_verified": True, "author_order_verified": True,
            "publication_year_verified": True, "article_type": "research-article",
            "article_version": versions[0] if versions else None,
            "edition": "publisher-deposited published JATS article; archive representation",
            "licence_url": CC_BY, "copyright_notice": normalize(_plain(permissions.find("copyright-statement"))),
            "licence_notice": normalize(" ".join(_plain(e) for e in licences)),
            "third_party_policy": "Exclude figures/tables/formulae/footnotes/attributed or separately licensed material; retain notices locally."}


def extract_document(data: bytes, source: dict, receipt: dict) -> dict:
    """Normalize source-ordered, precisely located prose; quarantine unsafe spans.

    References are outside the selected body. Citation-bearing author prose is
    explicitly unclassified, never promoted to the authors' original findings.
    Every result remains REVIEW_REQUIRED for independent scientific review.
    """
    if sha256(data) != receipt.get("original_sha256") or receipt.get("source_id") != source["source_id"]:
        raise ExtractionError("ORIGINAL_HASH_OR_SOURCE_MISMATCH")
    if receipt.get("source_snapshot_sha256") != config_hash(source):
        raise ExtractionError("MANIFEST_SOURCE_SNAPSHOT_CHANGED")
    if source["rights"]["status"] != "CC_BY_4_0" or receipt.get("local_processing_review") != "APPROVED_CC_BY_PROSE_ONLY":
        raise ExtractionError("LOCAL_PROCESSING_NOT_REVIEWED")
    identity = inspect_article(data, source, format_name=receipt["format"])
    root = _parse(data)
    body = root.find("body")
    blocks, excluded, sections = [], [], []
    cursor = 0
    parts = []

    def locator(path, element):
        return {"format": "JATS_XML", "element_path": path, "element_id": element.get("id"),
                "physical_page_index": None, "printed_page_label": None}

    def exclude(path, element, reason):
        excluded.append({"locator": locator(path, element), "reason": reason})

    def add(element, path, section_path, section_key, kind):
        nonlocal cursor
        raw = _plain(element)
        text = normalize(raw)
        if not text:
            exclude(path, element, "EMPTY_TEXT")
            return
        numeric_pattern = r"\d+(?:[.,]\d+)*"
        if re.findall(numeric_pattern, raw) != re.findall(numeric_pattern, text):
            exclude(path, element, "NUMERIC_TOKENS_CHANGED")
            return
        if "\ufffd" in text or any(ord(c) < 32 for c in text):
            exclude(path, element, "DAMAGED_TEXT")
            return
        warnings = []
        citations = any(e.tag == "xref" and e.get("ref-type") == "bibr" for e in element.iter())
        if citations:
            warnings.append("CITED_WORK_CONTEXT_NOT_ORIGINAL_FINDING_VERIFIED")
        if any(e.tag == "xref" and e.get("ref-type") in {"fig", "table", "disp-formula", "fn"}
               for e in element.iter()):
            warnings.append("REFERS_TO_OMITTED_NON_PROSE")
        if parts:
            cursor += 2
        start = cursor
        parts.append(text)
        cursor += len(text)
        blocks.append({"kind": kind, "start": start, "end": cursor, "text_sha256": sha256(text.encode("utf-8")),
                       "raw_element_text_sha256": sha256(raw.encode("utf-8")), "locator": locator(path, element),
                       "section_path": list(section_path), "section_key": section_key, "warnings": warnings,
                       "claim_scope": "CITATION_BEARING_AUTHOR_TEXT" if citations else "AUTHOR_TEXT_UNCLASSIFIED",
                       "numeric_tokens_preserved": True})

    def walk(parent, path, section_path, section_key):
        counts = {}
        for e in parent:
            counts[e.tag] = counts.get(e.tag, 0) + 1
            ep = f"{path}/{e.tag}[{counts[e.tag]}]"
            if e.tag in OMIT:
                exclude(ep, e, "OMITTED_" + e.tag.upper().replace("-", "_"))
            elif e.tag == "sec":
                title_el = e.find("title")
                title = normalize(_plain(title_el))
                if title.casefold() in OMIT_SECTIONS or e.get("sec-type") in {"ref-list", "supplementary-material"}:
                    exclude(ep, e, "NON_RESEARCH_SECTION")
                    continue
                child_path = section_path + ([title] if title else [])
                if title_el is not None and any(x.tag not in (INLINE | {"title"}) for x in title_el.iter()):
                    # An unreliable heading would give its child paragraphs false
                    # citation precision. Keep the entire section out of evidence.
                    exclude(ep, e, "UNREPRESENTABLE_SECTION_HEADING")
                    continue
                sections.append({"section_key": ep, "section_path": child_path, "locator": locator(ep, e)})
                if title_el is not None:
                    add(title_el, ep + "/title[1]", child_path, ep, "HEADING")
                walk(e, ep, child_path, ep)
            elif e.tag == "p":
                hazards = sorted({x.tag for x in e.iter() if x.tag not in INLINE})
                if hazards or e.find(".//p") is not None:
                    exclude(ep, e, "UNREPRESENTABLE_PARAGRAPH")
                    excluded[-1]["omitted_element_names"] = hazards or ["nested-p"]
                else:
                    add(e, ep, section_path, section_key, "PARAGRAPH")
            elif e.tag == "title":
                continue  # Already handled once with its actual parent section.
            elif e.tag in {"list", "list-item"}:
                walk(e, ep, section_path, section_key)
            else:
                exclude(ep, e, "UNSUPPORTED_BODY_ELEMENT")
                excluded[-1]["omitted_element_names"] = [str(e.tag)]

    walk(body, "article/body", [], "article/body")
    text = "\n\n".join(parts)
    paragraph_count = sum(b["kind"] == "PARAGRAPH" for b in blocks)
    if len(text) < 500 or paragraph_count < 3:
        raise ExtractionError("INSUFFICIENT_RELIABLE_BODY_PROSE")
    paragraph_hashes = [b["text_sha256"] for b in blocks if b["kind"] == "PARAGRAPH"]
    duplicates = len(paragraph_hashes) - len(set(paragraph_hashes))
    document = {"schema_version": 1, "source_id": source["source_id"], "source": deepcopy(source),
                "retrieval": deepcopy(receipt), "identity": identity, "extractor_version": EXTRACTOR_VERSION,
                "normalization": deepcopy(NORMALIZATION), "extractor_config_sha256": config_hash(EXTRACTOR_CONFIG),
                "normalized_document_sha256": sha256(text.encode("utf-8")), "text": text,
                "sections": sections, "blocks": blocks, "excluded": excluded,
                "status": "REVIEW_REQUIRED", "warnings": list(BASE_WARNINGS),
                "counts": {"characters": len(text), "paragraphs": paragraph_count,
                           "sections": len(sections), "excluded_elements": len(excluded),
                           "duplicate_prose_paragraphs": duplicates,
                           "body_paragraphs_including_non_prose": len(body.findall(".//p")),
                           "quarantined_research_paragraphs": sum(e["reason"] == "UNREPRESENTABLE_PARAGRAPH" for e in excluded),
                           "reference_entries_excluded": len(root.findall(".//ref"))}}
    if duplicates:
        document["warnings"].append("DUPLICATE_PROSE_REQUIRES_REVIEW")
    errors = validate_document(document)
    if errors:
        raise ExtractionError("EXTRACTED_SPAN_CONTRACT_FAILED")
    return document


def validate_document(document: dict) -> tuple[str, ...]:
    """Check integrity, order and identity; not scientific entailment or completeness."""
    errors = []
    text = document["text"]
    if sha256(text.encode("utf-8")) != document["normalized_document_sha256"]:
        errors.append("normalized_hash")
    if document["retrieval"]["source_id"] != document["source_id"] or document["source"]["source_id"] != document["source_id"]:
        errors.append("source_identity")
    if config_hash(document["source"]) != document["retrieval"]["source_snapshot_sha256"]:
        errors.append("source_snapshot")
    if (document["source"]["rights"]["status"] != "CC_BY_4_0"
            or document["source"]["rights"]["external_ai_transmission"] != "NOT_AUTHORIZED"
            or document["retrieval"]["local_processing_review"] != "APPROVED_CC_BY_PROSE_ONLY"
            or document["status"] != "REVIEW_REQUIRED" or not set(BASE_WARNINGS).issubset(document["warnings"])):
        errors.append("permission_or_uncertainty")
    if (document["extractor_version"] != EXTRACTOR_VERSION or document["normalization"] != NORMALIZATION
            or document["extractor_config_sha256"] != config_hash(EXTRACTOR_CONFIG)):
        errors.append("extractor_configuration")
    previous_end = -2
    seen = set()
    for b in document["blocks"]:
        start, end = b["start"], b["end"]
        if not (type(start) is int and type(end) is int and start == previous_end + 2 and 0 <= start < end <= len(text)):
            errors.append("span_order")
        if sha256(text[start:end].encode("utf-8")) != b["text_sha256"]:
            errors.append("block_hash")
        loc = b["locator"]
        if not loc["element_path"].startswith("article/body/") or loc["physical_page_index"] is not None or loc["printed_page_label"] is not None:
            errors.append("locator")
        if loc["element_path"] in seen:
            errors.append("duplicate_locator")
        seen.add(loc["element_path"])
        previous_end = end
    if not document["blocks"] or previous_end != len(text):
        errors.append("incomplete_span_map")
    return tuple(sorted(set(errors)))
