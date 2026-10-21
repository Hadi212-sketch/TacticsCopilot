"""Explicit real-source local smoke; emits metadata only, never article/chunk text.

Run separately from offline unittest discovery. --download authorizes only the
five reviewed source GETs on cache misses. The second run has networking blocked.
No third-party processor or external model is used for either quality check.
"""

from __future__ import annotations

import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import re
import unicodedata
from unittest.mock import patch
import xml.etree.ElementTree as ET

from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.local_corpus import run_corpus


def independently_check(root: Path, row: dict) -> dict:
    """Compare all retained spans with original XML via independent XPath reads.

    These mechanical checks do not evaluate scientific entailment, completeness,
    or the usefulness of the selected prose. Nothing source-bearing is returned.
    """
    store = LocalCorpusStore(root)
    base = f"sources/{row['source_id']}"
    raw = store.path(base + "/originals/" + row["original_sha256"] + ".xml").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == row["original_sha256"]
    xml = ET.fromstring(raw)
    derived = base + "/derived/" + row["derived_directory_id"]
    document = json.loads(store.path(derived + "/document.json").read_text(encoding="utf-8"))
    chunks = json.loads(store.path(derived + "/chunks.json").read_text(encoding="utf-8"))
    text = store.path(derived + "/normalized.txt").read_text(encoding="utf-8")
    assert document["text"] == text
    assert hashlib.sha256(text.encode("utf-8")).hexdigest() == row["normalized_document_sha256"]
    actual_dois = [e.text for e in xml.findall("front/article-meta/article-id") if e.get("pub-id-type") == "doi"]
    assert actual_dois == [document["source"]["doi"]]
    checked_numbers, checked_terms = 0, 0
    spans = []
    for block in document["blocks"]:
        loc = block["locator"]
        assert loc["physical_page_index"] is None and loc["printed_page_label"] is None
        path = loc["element_path"]
        assert path.startswith("article/body/")
        original_element = xml.find(path.removeprefix("article/"))
        assert original_element is not None
        original_text = "".join(original_element.itertext())
        expected = " ".join(unicodedata.normalize("NFC", original_text).split())
        fragment = text[block["start"]:block["end"]]
        assert fragment == expected
        assert hashlib.sha256(original_text.encode("utf-8")).hexdigest() == block["raw_element_text_sha256"]
        assert hashlib.sha256(fragment.encode("utf-8")).hexdigest() == block["text_sha256"]
        numbers = re.findall(r"\d+(?:[.,]\d+)*", original_text)
        assert numbers == re.findall(r"\d+(?:[.,]\d+)*", fragment)
        checked_numbers += len(numbers)
        for term in ("football", "soccer", "defensive", "tracking", "compactness", "pressure"):
            if term in original_text.casefold():
                assert term in fragment.casefold()
                checked_terms += 1
        # The selected section hierarchy must also exist in the original tree.
        section_titles = []
        parts = path.split("/")
        for i, part in enumerate(parts):
            if part.startswith("sec["):
                sec = xml.find("/".join(parts[1:i+1]))
                title = sec.find("title")
                if title is not None:
                    section_titles.append(" ".join(unicodedata.normalize("NFC", "".join(title.itertext())).split()))
        assert section_titles == block["section_path"]
        assert not any(e.tag in {"fig", "table-wrap", "inline-formula", "disp-formula", "sup", "sub", "fn", "ref-list"}
                       for e in original_element.iter())
        spans.append((block["start"], block["end"]))
    assert spans == sorted(spans) and len(spans) == len(set(spans))
    covered = bytearray(len(text))
    ids = set()
    for chunk in chunks:
        a, b = chunk["start"], chunk["end"]
        assert chunk["text"] == text[a:b]
        assert hashlib.sha256(chunk["text"].encode("utf-8")).hexdigest() == chunk["text_sha256"]
        settings = json.dumps(chunk["chunker_config"], sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        expected_id = f"{row['source_id']}:{row['normalized_document_sha256']}:{a}-{b}:{hashlib.sha256(settings).hexdigest()}"
        assert chunk["chunk_id"] == expected_id and expected_id not in ids
        ids.add(expected_id)
        assert chunk["source"] == document["source"]
        assert chunk["retrieval"] == document["retrieval"]
        assert chunk["source"]["rights"]["external_ai_transmission"] == "NOT_AUTHORIZED"
        touched = [block for block in document["blocks"] if block["start"] < b and block["end"] > a]
        assert all(block["section_key"] == chunk["section_key"] for block in touched)
        assert chunk["locators"] == [block["locator"] for block in touched]
        covered[a:b] = b"\1" * (b-a)
    for block in document["blocks"]:
        if block["kind"] == "PARAGRAPH":
            assert all(covered[i] or text[i].isspace() for i in range(block["start"], block["end"]))
    return {"original_xml_spans_checked": len(spans), "numeric_tokens_compared": checked_numbers,
            "terminology_occurrences_checked": checked_terms, "all_chunk_spans_ids_and_locators": "PASS",
            "research_prose_character_coverage_by_chunks": "PASS", "invented_page_locators": 0,
            "navigation_or_reference_nodes_selected": 0,
            "independent_mechanical_quality": "PASS", "scientific_entailment": "NOT_EVALUATED"}


def smoke(repository: Path, *, allow_network: bool = False) -> dict:
    manifest = repository / "corpus/literature_manifest.json"
    first = run_corpus(manifest, repository, allow_network=allow_network)
    good = [r for r in first["results"] if r["status"] != "SKIPPED"]
    if not good:
        return {"status": "BLOCKED_NO_PROCESSED_SOURCES", "first_run": first}
    with ExitStack() as guards:
        for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo", "urllib.request.urlopen",
                       "http.client.HTTPConnection.connect", "http.client.HTTPSConnection.connect"):
            guards.enter_context(patch(target, side_effect=AssertionError("network forbidden during cache verification")))
        second = run_corpus(manifest, repository, source_ids=[r["source_id"] for r in good])
        assert second["processed"] == len(good)
        second_by_id = {r["source_id"]: r for r in second["results"]}
        for row in good:
            cached = second_by_id[row["source_id"]]
            assert cached["cache_hit"]
            assert {k:v for k,v in row.items() if k != "cache_hit"} == {k:v for k,v in cached.items() if k != "cache_hit"}
            row["independent_checks"] = independently_check(repository, row)
    store = LocalCorpusStore(repository)
    source_dirs = {p.name for p in store.path("sources").iterdir() if p.is_dir()}
    assert not source_dirs.intersection(first["metadata_only_source_ids"])
    report = {"status": "PASS_WITH_EXPLICIT_SKIPS" if len(good) < first["requested"] else "PASS",
              "review_date": "2026-10-21", "processed": len(good), "requested": first["requested"],
              "second_cached_run": "PASS_NETWORK_BLOCKED", "results": first["results"],
              "metadata_only_unprocessed": first["metadata_only_source_ids"],
              "external_ai_calls": 0, "scientific_quality": "PROVISIONAL_INDEPENDENT_REVIEW_REQUIRED"}
    # Hash-derived metadata audit names preserve earlier reports and never replace
    # originals or source-bearing derivatives. No passage text is in this report.
    audit_bytes = (json.dumps(report,sort_keys=True,ensure_ascii=False,indent=2)+"\n").encode("utf-8")
    store.write_immutable("audits/" + hashlib.sha256(audit_bytes).hexdigest() + ".json", audit_bytes)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    report = smoke(Path.cwd(), allow_network=args.download)
    print(json.dumps(report, sort_keys=True, indent=2))
    raise SystemExit(1 if report["status"].startswith("BLOCKED") else 0)
