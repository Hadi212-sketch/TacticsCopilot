"""Synthetic, offline contract tests; no research-reference truth is inferred.

Run from the root with PYTHONPATH=src and unittest discovery. Namespace packages
avoid adding initialization files that might conflict with later integration.
"""

from contextlib import ExitStack, redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch
import urllib.request

from tacticscopilot.ai.corpus_manifest import (
    ManifestValidationError,
    load_manifest,
    main,
    validate_manifest,
)


def synthetic_manifest():
    """Invented test metadata at real URL syntax; never a corpus source."""
    return {
        "schema_version": 1,
        "verification_date": "2026-10-21",
        "sources": [{
            "source_id": "synthetic2021-contract-test",
            "title": "Synthetic test document (not a research reference)",
            "subtitle": None,
            "authors": ["Synthetic Author"],
            "publication_year": 2021,
            "publication_year_basis": "ONLINE",
            "first_online_year": 2021,
            "publisher": "Synthetic Publisher",
            "venue": "Synthetic Test Venue",
            "doi": "10.1007/s10618-021-00763-7",
            "canonical_url": "https://link.springer.com/article/10.1007/s10618-021-00763-7",
            "full_text_url": "https://link.springer.com/article/10.1007/s10618-021-00763-7",
            "document_type": "JOURNAL_RESEARCH",
            "relevance": "Synthetic validation scenario only.",
            "tags": ["defensive-transitions", "synthetic-test"],
            "access": {
                "status": "FULL_TEXT_VERIFIED", "evidence_ids": ["access"],
                "notes": "Synthetic access assertion, not verified research.",
            },
            "rights": {
                "status": "CC_BY_4_0",
                "license_url": "https://creativecommons.org/licenses/by/4.0/",
                "evidence_ids": ["rights"], "local_text_processing": "CONDITIONAL",
                "redistribution": "CONDITIONAL", "external_ai_transmission": "NOT_AUTHORIZED",
                "notes": "Synthetic licence assertion for structural tests only.",
            },
            "extraction": {
                "status": "FEASIBLE", "basis": "Synthetic readable-text scenario.",
                "warnings": ["No actual extraction or source inspection in this test."],
            },
            "evidence": [
                {"evidence_id": "access", "kind": "ACCESS", "url": "https://www.jssm.org/",
                 "locator": "Synthetic access locator", "observation": "Synthetic access observation."},
                {"evidence_id": "bibliography", "kind": "BIBLIOGRAPHY", "url": "https://www.jssm.org/",
                 "locator": "Synthetic citation locator", "observation": "Synthetic citation observation."},
                {"evidence_id": "rights", "kind": "RIGHTS", "url": "https://www.jssm.org/",
                 "locator": "Synthetic rights locator", "observation": "Synthetic rights observation."},
            ],
            "last_verified": "2026-10-21",
            "bibliographic_notes": "Invented metadata for offline tests only.",
            "limitations": ["Syntactic validity is not factual verification."],
        }],
    }


class CorpusManifestTests(unittest.TestCase):
    def setUp(self):
        self.blockers = ExitStack()
        self.addCleanup(self.blockers.close)
        for target in (
            "socket.socket", "socket.create_connection", "socket.getaddrinfo",
            "urllib.request.urlopen", "http.client.HTTPConnection.connect",
            "http.client.HTTPSConnection.connect",
        ):
            self.blockers.enter_context(patch(target, side_effect=AssertionError("network disabled in tests")))
        self.manifest = synthetic_manifest()
        self.source = self.manifest["sources"][0]

    def assert_invalid(self, fragment):
        errors = validate_manifest(self.manifest)
        self.assertTrue(errors)
        self.assertIn(fragment, "\n".join(errors))

    def load_text(self, content):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "synthetic.json"
            path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
            return load_manifest(path)

    def test_valid_synthetic_record(self):
        self.assertEqual(validate_manifest(self.manifest), ())
        self.assertEqual(self.load_text(json.dumps(self.manifest)), self.manifest)

    def test_network_guards_are_effective(self):
        for call in (lambda: socket.socket(), lambda: socket.create_connection(("www.jssm.org", 443)),
                     lambda: socket.getaddrinfo("www.jssm.org", 443),
                     lambda: urllib.request.urlopen("https://www.jssm.org/")):
            with self.subTest(call=call), self.assertRaisesRegex(AssertionError, "network disabled"):
                call()

    def test_real_manifest_contract_offline(self):
        path = Path(__file__).resolve().parents[1] / "corpus" / "literature_manifest.json"
        data = load_manifest(path)
        self.assertEqual(len(data["sources"]), 10)
        self.assertTrue(all(s["rights"]["external_ai_transmission"] == "NOT_AUTHORIZED" for s in data["sources"]))

    def test_duplicate_ids_rejected(self):
        other = deepcopy(self.source)
        other["doi"] = "10.3390/sports4040054"
        self.manifest["sources"].append(other)
        self.assert_invalid("duplicate source IDs")

    def test_duplicate_doi_versions_rejected(self):
        other = deepcopy(self.source)
        other["source_id"] = "synthetic2022-another-version"
        self.manifest["sources"].append(other)
        self.assert_invalid("duplicate DOI")

    def test_missing_required_source_fields(self):
        for key in list(self.source):
            with self.subTest(key=key):
                old = self.source.pop(key)
                self.assert_invalid("required field missing")
                self.source[key] = old

    def test_missing_required_nested_fields(self):
        for name in ("access", "rights", "extraction"):
            for key in list(self.source[name]):
                with self.subTest(name=name, key=key):
                    old = self.source[name].pop(key)
                    self.assert_invalid("required field missing")
                    self.source[name][key] = old

    def test_empty_and_non_object_entries(self):
        for value in (None, "entry", 3, [], {}, True):
            with self.subTest(value=value):
                self.manifest["sources"] = [value]
                self.assert_invalid("$.sources[0]")

    def test_invalid_root_and_sources(self):
        for value in (None, [], "manifest", 1, {"sources": []}, {"sources": {}}):
            with self.subTest(value=value):
                self.assertTrue(validate_manifest(value))

    def test_wrong_nested_object_types(self):
        for key in ("rights", "access", "extraction"):
            for value in (None, [], "object"):
                with self.subTest(key=key, value=value):
                    self.manifest = synthetic_manifest()
                    self.manifest["sources"][0][key] = value
                    self.assert_invalid("expected object")

    def test_invalid_ids(self):
        for value in ("Author2021-Paper", "../escape", "a", "has space", "paper_2021", None):
            with self.subTest(value=value):
                self.source["source_id"] = value
                self.assert_invalid(".source_id")

    def test_empty_bibliography_and_placeholders(self):
        for key in ("title", "publisher", "venue", "relevance", "bibliographic_notes"):
            for value in ("", " ", "TODO", "UNKNOWN", None, 4, " padded "):
                with self.subTest(key=key, value=value):
                    self.manifest = synthetic_manifest()
                    self.manifest["sources"][0][key] = value
                    self.assert_invalid("." + key)

    def test_authors_must_be_nonempty_strings(self):
        for value in ([], "Author", [None], [""], ["Author", "Author"]):
            with self.subTest(value=value):
                self.source["authors"] = value
                self.assert_invalid(".authors")

    def test_invalid_urls(self):
        bad = [None, "", "doi.org/paper", "ftp://www.jssm.org/paper", "https://example.com/paper",
               "https://sub.example.org/paper", "https://localhost/paper", "http://127.0.0.1/a",
               "https://[::1]/a", "https://research.invalid/paper", "https://user:password@www.jssm.org/",
               "https://www.jssm.org:bad/", "https://www.jssm.org:8443/", "https://a..org/x",
               "https://www.jssm.org/has space", "https://www.jssm.org/<id>", "https://www.jssm.org/placeholder"]
        for value in bad:
            with self.subTest(value=value):
                self.source["canonical_url"] = value
                self.assert_invalid(".canonical_url")

    def test_invalid_dois(self):
        for value in ("10.123/a", "10.0000/fake", "https://doi.org/10.3390/sports4040054",
                      "10.1234/placeholder", "10.1234/has space", "10.1234/", "n/a", [], True):
            with self.subTest(value=value):
                self.source["doi"] = value
                self.assert_invalid(".doi")

    def test_null_doi_requires_explicit_explanation_for_journal(self):
        self.source["doi"] = None
        self.assert_invalid("null journal DOI")
        self.source["bibliographic_notes"] = "No DOI assigned; synthetic scenario."
        self.assertEqual(validate_manifest(self.manifest), ())

    def test_implausible_years_and_boolean_types(self):
        for value in (True, "2021", 1849, 2101, 2027, None):
            with self.subTest(value=value):
                self.source["publication_year"] = value
                self.assert_invalid(".publication_year")

    def test_issue_year_separate_from_online_year(self):
        self.source.update(publication_year=2024, publication_year_basis="ISSUE", first_online_year=2022)
        self.assertEqual(validate_manifest(self.manifest), ())
        self.source["publication_year_basis"] = "ONLINE"
        self.assert_invalid("inconsistent online/issue years")

    def test_verification_dates(self):
        for value in ("2026-02-30", "21/10/2026", "2026-1-01", None):
            with self.subTest(value=value):
                self.source["last_verified"] = value
                self.assert_invalid(".last_verified")
        self.source["last_verified"] = "2026-10-22"
        self.assert_invalid("later than manifest date")

    def test_unknown_access_is_explicit_and_not_permission(self):
        self.source["access"]["status"] = "UNKNOWN"
        self.source["full_text_url"] = None
        self.source["extraction"]["status"] = "UNVERIFIED"
        self.source["rights"].update(status="UNKNOWN", license_url=None,
                                      local_text_processing="UNKNOWN", redistribution="UNKNOWN")
        self.assertEqual(validate_manifest(self.manifest), ())
        self.source["rights"]["local_text_processing"] = "CONDITIONAL"
        self.assert_invalid("unknown/restricted rights cannot assert")

    def test_unrecognized_access_is_not_silently_unknown(self):
        for value in ("OPEN", "unknown", None, []):
            with self.subTest(value=value):
                self.source["access"]["status"] = value
                self.assert_invalid(".access.status")

    def test_abstract_does_not_count_as_full_text(self):
        self.source["access"]["status"] = "ABSTRACT_ONLY"
        self.assert_invalid("must be null without verified full-text")
        self.assert_invalid("feasibility requires verified full text")
        self.assert_invalid("conditional processing requires verified full text")

    def test_full_text_requires_url_and_access_evidence(self):
        self.source["full_text_url"] = None
        self.source["access"]["evidence_ids"] = []
        self.assert_invalid("verified full text requires")
        self.assert_invalid(".access.evidence_ids")

    def test_positive_licence_requires_rights_evidence(self):
        for value in ([], ["missing"], ["bibliography"], ["access"]):
            with self.subTest(value=value):
                self.source["rights"]["evidence_ids"] = value
                self.assert_invalid(".rights.evidence_ids")

    def test_licence_url_must_match_assertion(self):
        self.source["rights"]["license_url"] = "https://creativecommons.org/licenses/by-nc-nd/4.0/"
        self.assert_invalid("licence identifier and canonical licence URL disagree")

    def test_nc_nd_not_automatic_processing_permission(self):
        self.source["rights"].update(status="CC_BY_NC_ND_4_0",
                                      license_url="https://creativecommons.org/licenses/by-nc-nd/4.0/")
        self.assert_invalid("NC/ND processing needs separate future review")
        self.source["rights"]["local_text_processing"] = "UNKNOWN"
        self.assertEqual(validate_manifest(self.manifest), ())

    def test_restricted_rights_cannot_grant_reuse(self):
        self.source["rights"].update(status="RESTRICTED", license_url=None, local_text_processing="UNKNOWN")
        self.assert_invalid("unknown/restricted rights cannot assert")

    def test_no_external_ai_authorization_in_version_one(self):
        self.source["rights"]["external_ai_transmission"] = "ALLOWED"
        self.assert_invalid(".external_ai_transmission")

    def test_no_full_text_or_unexpected_fields(self):
        self.source["full_text"] = "Must not become a corpus extract."
        self.assert_invalid("unexpected field (metadata only)")

    def test_evidence_malformed_and_duplicate(self):
        for value in (None, [], [None], [{"evidence_id": "one"}]):
            with self.subTest(value=value):
                self.source["evidence"] = value
                self.assert_invalid(".evidence")
        self.source["evidence"] = synthetic_manifest()["sources"][0]["evidence"]
        self.source["evidence"].append(deepcopy(self.source["evidence"][-1]))
        self.assert_invalid("duplicate evidence IDs")

    def test_bibliographic_evidence_required(self):
        self.source["evidence"] = [e for e in self.source["evidence"] if e["kind"] != "BIBLIOGRAPHY"]
        self.assert_invalid("bibliographic evidence required")

    def test_ordering_rejected_without_mutation(self):
        other = deepcopy(self.source)
        other.update(source_id="aaa2021-earlier-source", doi="10.3390/sports4040054")
        self.manifest["sources"].append(other)
        before = deepcopy(self.manifest)
        self.assert_invalid("must be lexicographically sorted by source_id")
        self.assertEqual(self.manifest, before)
        self.manifest["sources"].sort(key=lambda s: s["source_id"])
        self.assertEqual(validate_manifest(self.manifest), ())

    def test_tags_and_evidence_ordering(self):
        self.source["tags"].reverse()
        self.source["evidence"].reverse()
        self.assert_invalid(".tags: must be lexicographically sorted")
        self.assert_invalid("must be sorted by evidence_id")

    def test_deterministic_errors_independent_of_object_key_order(self):
        self.source["title"] = ""
        self.source["rights"]["evidence_ids"] = ["missing"]
        first = validate_manifest(self.manifest)
        self.assertEqual(first, tuple(sorted(first)))
        reversed_keys = json.loads(json.dumps(self.manifest, sort_keys=True))
        for _ in range(3):
            self.assertEqual(first, validate_manifest(reversed_keys))

    def test_malformed_json(self):
        for content in ('{"sources":', '{"a":1,}', ''):
            with self.subTest(content=content), self.assertRaisesRegex(ManifestValidationError, "malformed JSON"):
                self.load_text(content)

    def test_duplicate_json_keys_not_silently_overwritten(self):
        with self.assertRaisesRegex(ManifestValidationError, "duplicate JSON object key"):
            self.load_text('{"schema_version": 1, "schema_version": 2}')

    def test_nonfinite_json_rejected(self):
        for value in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(value=value), self.assertRaisesRegex(ManifestValidationError, "non-finite"):
                self.load_text('{"value":' + value + '}')

    def test_invalid_utf8(self):
        with self.assertRaisesRegex(ManifestValidationError, "valid UTF-8"):
            self.load_text(b'\xff')

    def test_missing_file_reports_explicit_load_error(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ManifestValidationError, "could not be read"):
                load_manifest(Path(directory) / "missing.json")

    def test_load_valid_json_with_schema_errors(self):
        with self.assertRaises(ManifestValidationError) as raised:
            self.load_text('{"schema_version": true, "sources": []}')
        self.assertIn("$.schema_version", str(raised.exception))
        self.assertEqual(raised.exception.errors, tuple(sorted(raised.exception.errors)))

    def test_cli_valid_and_invalid_exit_codes_without_network(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "synthetic.json"
            for content, code in ((json.dumps(self.manifest), 0), ("{", 1)):
                path.write_text(content, encoding="utf-8")
                with patch("sys.argv", ["corpus_manifest", str(path)]), redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(main(), code)
                self.assertIn("PASS:" if code == 0 else "malformed JSON", out.getvalue())


if __name__ == "__main__":
    unittest.main()
