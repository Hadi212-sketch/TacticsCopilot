"""Offline validation of the metadata-only literature manifest (schema version 1).

This checks structure and internal consistency, never the truth of a citation or
licence. Inspect the referenced primary evidence separately. No document retrieval,
extraction, indexing, model calls or permission grants occur here.
"""

from __future__ import annotations

import argparse
from datetime import date
import ipaddress
import json
from pathlib import Path
import re
from typing import Any
from urllib.parse import urlsplit


SOURCE_ID = re.compile(r"[a-z][a-z0-9]{1,31}(?:-[a-z0-9]+)+\Z")
DOI = re.compile(r"10\.[0-9]{4,9}/[-._;()/:a-zA-Z0-9]+\Z")
TAG = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*\Z")
PLACEHOLDERS = {"todo", "tbd", "placeholder", "unknown", "n/a", "lorem ipsum"}
LICENSES = {
    "CC_BY_4_0": "https://creativecommons.org/licenses/by/4.0/",
    "CC_BY_NC_ND_4_0": "https://creativecommons.org/licenses/by-nc-nd/4.0/",
}
ACCESS = {"FULL_TEXT_VERIFIED", "ABSTRACT_ONLY", "UNAVAILABLE", "UNKNOWN"}
USAGE = {"CONDITIONAL", "NOT_AUTHORIZED", "UNKNOWN"}
KINDS = {"BIBLIOGRAPHY", "ACCESS", "RIGHTS", "METHODOLOGY"}
SOURCE_FIELDS = {
    "source_id", "title", "subtitle", "authors", "publication_year",
    "publication_year_basis", "first_online_year", "publisher", "venue", "doi",
    "canonical_url", "full_text_url", "document_type", "relevance", "tags",
    "access", "rights", "extraction", "evidence", "last_verified",
    "bibliographic_notes", "limitations",
}


class ManifestValidationError(ValueError):
    """A deterministic collection of contract violations or a loading failure."""

    def __init__(self, errors: tuple[str, ...]):
        self.errors = errors
        super().__init__("\n".join(errors))


def _text(value: Any) -> bool:
    return (
        isinstance(value, str)
        and bool(value.strip())
        and value == value.strip()
        and value.casefold() not in PLACEHOLDERS
        and not any(ord(c) < 32 for c in value)
    )


def _url(value: Any) -> bool:
    if not _text(value) or any(c.isspace() or c in "<>\\" for c in value):
        return False
    try:
        parsed = urlsplit(value)
        host = (parsed.hostname or "").lower()
        port = parsed.port
    except ValueError:
        return False
    if (
        parsed.scheme not in {"http", "https"}
        or not host or "." not in host or host.endswith(".")
        or parsed.username is not None or parsed.password is not None
        or port not in {None, 80, 443}
        or not re.fullmatch(r"[a-z0-9.-]+", host)
        or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", x)
               for x in host.split("."))
        or host in {"example.com", "example.org", "example.net"}
        or any(host.endswith("." + x) for x in
               ("example.com", "example.org", "example.net", "invalid", "test", "example", "localhost"))
        or any(x in value.casefold() for x in ("placeholder", "your-domain", "insert-url"))
    ):
        return False
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return True
    return False


def _date(value: Any) -> date | None:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def validate_manifest(manifest: Any) -> tuple[str, ...]:
    """Return sorted errors, or (), without mutating input or accessing a network.

    Unknown access/rights are valid explicit states, never implicit permission.
    Source IDs, tags and evidence IDs must already be sorted; nothing is silently
    reordered, repaired, inferred or discarded. The verification date, rather than
    the wall clock, bounds publication years so results remain reproducible.
    """
    errors: list[str] = []

    def fail(path: str, message: str) -> None:
        errors.append(f"{path}: {message}")

    def obj(value: Any, path: str, fields: set[str]) -> dict:
        if not isinstance(value, dict):
            fail(path, "expected object")
            return {}
        for key in sorted(fields - value.keys()):
            fail(f"{path}.{key}", "required field missing")
        for key in sorted(value.keys() - fields, key=str):
            fail(f"{path}.{key}", "unexpected field (metadata only)")
        return value

    def text_field(value: Any, path: str) -> None:
        if not _text(value):
            fail(path, "expected non-empty, non-placeholder trimmed text")

    def enum(value: Any, path: str, choices: set[str]) -> None:
        if not isinstance(value, str) or value not in choices:
            fail(path, "expected one of " + ", ".join(sorted(choices)))

    def strings(value: Any, path: str, *, ordered: bool = False) -> list[str]:
        if not isinstance(value, list) or not value:
            fail(path, "expected non-empty string list")
            return []
        for i, item in enumerate(value):
            text_field(item, f"{path}[{i}]")
        if not all(isinstance(x, str) for x in value):
            return []
        if len(set(value)) != len(value):
            fail(path, "duplicate values")
        if ordered and value != sorted(value):
            fail(path, "must be lexicographically sorted")
        return value

    root = obj(manifest, "$", {"schema_version", "verification_date", "sources"})
    if type(root.get("schema_version")) is not int or root.get("schema_version") != 1:
        fail("$.schema_version", "expected integer 1")
    verified = _date(root.get("verification_date"))
    if verified is None:
        fail("$.verification_date", "expected valid YYYY-MM-DD")
    sources = root.get("sources")
    if not isinstance(sources, list) or not sources:
        fail("$.sources", "expected non-empty source list")
        return tuple(sorted(errors))

    ids: list[str] = []
    dois: list[str] = []
    for i, raw in enumerate(sources):
        p = f"$.sources[{i}]"
        s = obj(raw, p, SOURCE_FIELDS)
        source_id = s.get("source_id")
        if not isinstance(source_id, str) or not SOURCE_ID.fullmatch(source_id):
            fail(p + ".source_id", "invalid lowercase author/year-topic source ID")
        else:
            ids.append(source_id)
        for key in ("title", "publisher", "venue", "relevance", "bibliographic_notes"):
            text_field(s.get(key), p + "." + key)
        if s.get("subtitle") is not None:
            text_field(s["subtitle"], p + ".subtitle")
        strings(s.get("authors"), p + ".authors")
        strings(s.get("limitations"), p + ".limitations")
        tags = strings(s.get("tags"), p + ".tags", ordered=True)
        if any(not TAG.fullmatch(t) for t in tags):
            fail(p + ".tags", "expected lowercase hyphenated tags")
        enum(s.get("document_type"), p + ".document_type",
             {"JOURNAL_RESEARCH", "OFFICIAL_TECHNICAL_ARTICLE"})
        enum(s.get("publication_year_basis"), p + ".publication_year_basis", {"ONLINE", "ISSUE"})
        for key in ("publication_year", "first_online_year"):
            y = s.get(key)
            if type(y) is not int or not 1850 <= y <= 2100 or (verified and y > verified.year):
                fail(p + "." + key, "expected plausible integer year no later than verification")
        y, online = s.get("publication_year"), s.get("first_online_year")
        if type(y) is int and type(online) is int:
            if online > y or (s.get("publication_year_basis") == "ONLINE" and online != y):
                fail(p + ".publication_year", "inconsistent online/issue years")
        if not _url(s.get("canonical_url")):
            fail(p + ".canonical_url", "invalid public HTTP(S) URL or placeholder")
        doi = s.get("doi")
        if doi is not None:
            if (not isinstance(doi, str) or not DOI.fullmatch(doi)
                    or doi.startswith("10.0000/")
                    or any(t in doi.casefold() for t in ("placeholder", "example", "todo"))):
                fail(p + ".doi", "expected bare DOI, or null when not applicable")
            else:
                dois.append(doi.casefold())
        elif s.get("document_type") == "JOURNAL_RESEARCH":
            # Not every journal article has a DOI. The note must explain absence.
            if "doi" not in str(s.get("bibliographic_notes", "")).casefold():
                fail(p + ".doi", "null journal DOI requires an explicit bibliographic note")
        last = _date(s.get("last_verified"))
        if last is None or (verified and last > verified):
            fail(p + ".last_verified", "invalid verification date or later than manifest date")

        evidence = s.get("evidence")
        evidence_by_id: dict[str, dict] = {}
        if not isinstance(evidence, list) or not evidence:
            fail(p + ".evidence", "expected non-empty evidence list")
        else:
            evidence_ids = []
            for j, item in enumerate(evidence):
                ep = f"{p}.evidence[{j}]"
                e = obj(item, ep, {"evidence_id", "kind", "url", "locator", "observation"})
                eid = e.get("evidence_id")
                if not isinstance(eid, str) or not TAG.fullmatch(eid):
                    fail(ep + ".evidence_id", "invalid evidence ID")
                else:
                    evidence_ids.append(eid)
                    evidence_by_id[eid] = e
                enum(e.get("kind"), ep + ".kind", KINDS)
                if not _url(e.get("url")):
                    fail(ep + ".url", "invalid evidence URL or placeholder")
                for key in ("locator", "observation"):
                    text_field(e.get(key), ep + "." + key)
            if len(evidence_ids) != len(set(evidence_ids)):
                fail(p + ".evidence", "duplicate evidence IDs")
            if evidence_ids != sorted(evidence_ids):
                fail(p + ".evidence", "must be sorted by evidence_id")
        if not any(e.get("kind") == "BIBLIOGRAPHY" for e in evidence_by_id.values()):
            fail(p + ".evidence", "bibliographic evidence required")

        def refs(value: Any, path: str, kind: str) -> None:
            references = strings(value, path, ordered=True)
            for ref in references:
                if ref not in evidence_by_id or evidence_by_id[ref].get("kind") != kind:
                    fail(path, f"{ref}: must reference {kind} evidence in this source")

        access = obj(s.get("access"), p + ".access", {"status", "evidence_ids", "notes"})
        enum(access.get("status"), p + ".access.status", ACCESS)
        refs(access.get("evidence_ids"), p + ".access.evidence_ids", "ACCESS")
        text_field(access.get("notes"), p + ".access.notes")
        full_url = s.get("full_text_url")
        full = access.get("status") == "FULL_TEXT_VERIFIED"
        if full and not _url(full_url):
            fail(p + ".full_text_url", "verified full text requires a public full-text URL")
        if not full and full_url is not None:
            fail(p + ".full_text_url", "must be null without verified full-text access")

        rights = obj(s.get("rights"), p + ".rights", {
            "status", "license_url", "evidence_ids", "local_text_processing",
            "redistribution", "external_ai_transmission", "notes",
        })
        enum(rights.get("status"), p + ".rights.status", set(LICENSES) | {"RESTRICTED", "UNKNOWN"})
        refs(rights.get("evidence_ids"), p + ".rights.evidence_ids", "RIGHTS")
        text_field(rights.get("notes"), p + ".rights.notes")
        for key in ("local_text_processing", "redistribution"):
            enum(rights.get(key), p + ".rights." + key, USAGE)
        # Version 1 records research, not approval of a future external recipient.
        enum(rights.get("external_ai_transmission"), p + ".rights.external_ai_transmission",
             {"NOT_AUTHORIZED"})
        status = rights.get("status")
        if isinstance(status, str) and status in LICENSES:
            if rights.get("license_url") != LICENSES[status]:
                fail(p + ".rights.license_url", "licence identifier and canonical licence URL disagree")
        elif rights.get("license_url") is not None:
            fail(p + ".rights.license_url", "must be null for unknown/restricted rights")
        if status in ("UNKNOWN", "RESTRICTED"):
            if any(rights.get(k) == "CONDITIONAL" for k in ("local_text_processing", "redistribution")):
                fail(p + ".rights", "unknown/restricted rights cannot assert permitted processing or redistribution")
        if status == "CC_BY_NC_ND_4_0" and rights.get("local_text_processing") == "CONDITIONAL":
            fail(p + ".rights.local_text_processing", "NC/ND processing needs separate future review")
        if rights.get("local_text_processing") == "CONDITIONAL" and not full:
            fail(p + ".rights.local_text_processing", "conditional processing requires verified full text")

        extraction = obj(s.get("extraction"), p + ".extraction", {"status", "basis", "warnings"})
        enum(extraction.get("status"), p + ".extraction.status", {"FEASIBLE", "UNVERIFIED", "NOT_FEASIBLE"})
        text_field(extraction.get("basis"), p + ".extraction.basis")
        strings(extraction.get("warnings"), p + ".extraction.warnings")
        if extraction.get("status") == "FEASIBLE" and not full:
            fail(p + ".extraction.status", "feasibility requires verified full text")
    if len(ids) != len(set(ids)):
        fail("$.sources", "duplicate source IDs")
    if ids != sorted(ids):
        fail("$.sources", "must be lexicographically sorted by source_id")
    if len(dois) != len(set(dois)):
        fail("$.sources", "duplicate DOI (do not count versions as separate sources)")
    return tuple(sorted(errors))


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ManifestValidationError((f"$: duplicate JSON object key: {key}",))
        result[key] = value
    return result


def _invalid_constant(value: str) -> None:
    raise ManifestValidationError((f"$: non-finite JSON constant: {value}",))


def load_manifest(path: str | Path) -> dict[str, Any]:
    """Load strict UTF-8 JSON and fail explicitly on I/O, parse or schema errors."""
    try:
        text = Path(path).read_text(encoding="utf-8")
        manifest = json.loads(text, object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
    except json.JSONDecodeError as exc:
        raise ManifestValidationError((f"$: malformed JSON at line {exc.lineno}, column {exc.colno}",)) from exc
    except UnicodeError as exc:
        raise ManifestValidationError(("$: manifest must be valid UTF-8",)) from exc
    except OSError as exc:
        raise ManifestValidationError(("$: manifest could not be read",)) from exc
    errors = validate_manifest(manifest)
    if errors:
        raise ManifestValidationError(errors)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        manifest = load_manifest(args.manifest)
    except ManifestValidationError as exc:
        print(str(exc))
        return 1
    print(f"PASS: {len(manifest['sources'])} sources; offline schema/consistency checks only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
