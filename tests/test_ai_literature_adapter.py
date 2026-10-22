"""Invented local JATS bodies only; no research passages or network/inference."""
from contextlib import redirect_stdout
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import shutil
import tempfile
from unittest.mock import patch

import test_ai_retrieval as support
from test_ai_local_corpus import xml_fixture, SYNTHETIC_SENTENCE
from tacticscopilot.ai.claim_validation import validate_claim
from tacticscopilot.ai.corpus_manifest import load_manifest
from tacticscopilot.ai.document_extraction import extract_document, config_hash, sha256
from tacticscopilot.ai.evidence_contracts import (
    ContractError, EvidenceRegistry, evidence_reference, locator,
)
from tacticscopilot.ai.literature_evidence_adapter import (
    AdapterError, TrustedLiteratureCorpus, search_tactical_literature_local,
    validate_local_literature_claim,
)
from tacticscopilot.ai.retrieval_index import (
    MODES, SOURCE_IDS, LiteratureIndex, RetrievalError, build_index, verify_corpus,
)


def loc(path):
    return {"format": "JATS_XML", "element_path": path, "element_id": None,
            "physical_page_index": None, "printed_page_label": None}


def claim_for(record):
    p = record["payload"]
    return {"schema_version": "tacticscopilot-claim-v1", "claim_id": "synthetic-context",
            "kind": "LITERATURE_CONTEXT", "scope": "LITERATURE_CONTEXT_ONLY",
            "target": {"source_id": p["bibliography"]["source_id"], "chunk_id": p["chunk_id"]},
            "references": [evidence_reference(record, p["locators"][0])],
            "statement": "Invented unrelated assertion about stellar chemistry."}


class LocatorTests(support.OfflineTests):
    def test_confirmed_real_metadata_only_regression(self):
        locator(loc("article/body/sec[2]/list[1]/list-item[2]/p[1]"))

    def test_supported_container_and_terminal_grammar(self):
        for path in ("p[1]", "sec[2]", "sec[1]/title[1]", "sec[2]/sec[1]/p[12]",
                     "list[1]/list-item[1]/list[2]/list-item[3]/p[1]",
                     "sec[1]/list[1]/list-item[2]/sec[1]/title[1]",
                     "list-item[1]/list-item[2]/p[1]"):
            locator(loc("article/body/" + path))

    def test_unexpected_tags_and_noncontainers_rejected(self):
        for path in ("table[1]/p[1]", "abstract[1]/p[1]", "p[1]/p[1]", "sec[1]/fig[1]/p[1]",
                     "list[1]", "list-item[1]", "sec[1]/title[1]/p[1]"):
            with self.subTest(path=path), self.assertRaises(ContractError): locator(loc("article/body/"+path))

    def test_noncanonical_indices_and_traversal_rejected(self):
        for path in ("p[0]", "p[01]", "p[-1]", "p[1.0]", "p[*]", "p[١]", "../p[1]",
                     "sec[1]//p[1]", "sec[1]/../p[1]", "p[1]/", "p[1]@id", "p[1]\n"):
            with self.subTest(path=path), self.assertRaises(ContractError): locator(loc("article/body/"+path))

    def test_only_section_first_title_is_supported(self):
        for path in ("title[1]", "sec[1]/title[2]", "list[1]/title[1]"):
            with self.assertRaises(ContractError): locator(loc("article/body/"+path))

    def test_page_fields_remain_null_and_element_id_preserved(self):
        value = loc("article/body/p[1]"); value["element_id"] = "genuine-id"
        original = deepcopy(value); locator(value); self.assertEqual(value, original)
        for key, val in (("printed_page_label", "12"), ("physical_page_index", 0)):
            bad = deepcopy(value); bad[key] = val
            with self.assertRaises(ContractError): locator(bad)

    def test_extractor_independently_emits_nested_regression_path(self):
        source = next(s for s in load_manifest(support.ROOT/"corpus/literature_manifest.json")["sources"]
                      if s["source_id"] == SOURCE_IDS[0])
        para = "<p>" + SYNTHETIC_SENTENCE*3 + "</p>"
        raw = xml_fixture(source, "<sec><title>One</title>"+para+"</sec><sec><title>Two</title><list>"
                          "<list-item>"+para+"</list-item><list-item>"+para+"<list>"
                          "<list-item>"+para+"</list-item></list></list-item></list></sec>")
        document = extract_document(raw, source, {"source_id": source["source_id"], "original_sha256": sha256(raw),
            "source_snapshot_sha256": config_hash(source), "format": "JATS_XML",
            "local_processing_review": "APPROVED_CC_BY_PROSE_ONLY", "external_ai_transmission": "NOT_AUTHORIZED"})
        paths = [b["locator"]["element_path"] for b in document["blocks"]]
        self.assertIn("article/body/sec[2]/list[1]/list-item[2]/p[1]", paths)
        self.assertIn("article/body/sec[2]/list[1]/list-item[2]/list[1]/list-item[1]/p[1]", paths)
        for block in document["blocks"]: locator(block["locator"])


class AdapterTests(support.OfflineTests):
    @classmethod
    def setUpClass(cls):
        support.CorpusRetrievalTests.setUpClass.__func__(cls)
        index = build_index(cls.base)
        (cls.base/"corpus/retrieval_baseline_audit.json").write_text(json.dumps({"index_id": index.index_id}))

    @classmethod
    def tearDownClass(cls): cls.temporary.cleanup()

    def setUp(self):
        super().setUp()
        self.root = Path(self.guards.enter_context(tempfile.TemporaryDirectory()))/"repo"
        shutil.copytree(self.base, self.root)
        for name in ("LocalOllama.__init__", "LocalOllama.generate", "produce_record"):
            self.guards.enter_context(patch("tacticscopilot.ai.local_llm_context."+name,
                                          side_effect=AssertionError("inference forbidden")))
        self.corpus = TrustedLiteratureCorpus(self.root)
        self.chunks, self.binding = verify_corpus(self.root)
        self.record = self.corpus.evidence(self.chunks[0]["chunk_id"])
        self.claim = claim_for(self.record)

    mutate = support.CorpusRetrievalTests.mutate
    derived = support.CorpusRetrievalTests.derived

    def test_exact_original_metadata_projection(self):
        p = self.record["payload"]; c = self.chunks[0]; b = p["bibliography"]
        self.assertEqual(b, {"source_id": c["source_id"], "title": c["source"]["title"],
            "authors": c["source"]["authors"], "year": c["source"]["publication_year"],
            "doi": c["source"]["doi"], "canonical_url": c["source"]["canonical_url"], "edition": c["identity"]["edition"]})
        for key in ("chunk_id", "start", "end", "text_sha256", "normalized_document_sha256", "locators",
                    "document_exclusions_sha256", "extractor_config_sha256", "chunker_config_sha256"):
            self.assertEqual(p[key], c[key])
        for key in ("original_sha256", "manifest_sha256", "source_snapshot_sha256"):
            self.assertEqual(p[key], c["retrieval"][key])
        self.assertEqual(self.record["origin"], "VERIFIED_LOCAL_CORPUS")

    def test_pin_hash_independently_calculated_and_cited_subset_only(self):
        raw = json.dumps({k:v for k,v in self.record.items() if k != "evidence_id"},
                         sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
        self.assertEqual(self.record["evidence_id"], "LITERATURE:"+hashlib.sha256(raw).hexdigest())
        registry = self.corpus.registry_for(self.claim["references"])
        self.assertEqual(registry.resolve(self.claim["references"][0]), self.record)
        other = self.corpus.evidence(self.chunks[-1]["chunk_id"])
        self.assertIsNone(registry.resolve(evidence_reference(other, other["payload"]["locators"][0])))

    def test_caller_cannot_supply_trust_pins(self):
        with self.assertRaises(TypeError): TrustedLiteratureCorpus(self.root, trusted_fingerprints={})
        with self.assertRaises(AdapterError): validate_local_literature_claim(self.claim, {"records": [self.record]})
        with self.assertRaises(AdapterError): search_tactical_literature_local("ball", trusted_corpus=self.corpus, repository_root=self.root)

    def test_returned_evidence_cannot_mutate_trust(self):
        self.record["payload"]["bibliography"]["doi"] = "10.9999/substituted"
        self.assertNotEqual(self.corpus.evidence(self.chunks[0]["chunk_id"]), self.record)
        with self.assertRaises(ContractError): EvidenceRegistry([self.record], {})

    def test_authentic_irrelevant_citation_remains_semantically_unverified(self):
        result = validate_local_literature_claim(self.claim, self.corpus)
        self.assertEqual(result["status"], "TRACEABLE_SEMANTIC_REVIEW_REQUIRED")
        self.assertEqual(result["semantic_entailment"], "NOT_EVALUATED")
        self.assertFalse(result["proposed_wording_verified"])
        self.assertEqual(result, validate_claim(self.claim, self.corpus.registry_for(self.claim["references"])))

    def test_fabricated_page_fails(self):
        self.claim["references"][0]["locator"]["printed_page_label"] = "5"
        self.assertEqual(validate_local_literature_claim(self.claim, self.corpus)["status"], "INVALID_PROVENANCE")

    def test_syntactically_valid_but_absent_locator_fails(self):
        self.claim["references"][0]["locator"] = loc("article/body/sec[99]/p[1]")
        self.assertEqual(validate_local_literature_claim(self.claim, self.corpus)["status"], "INVALID_PROVENANCE")

    def test_substituted_chunk_target_and_source_fail(self):
        for key, value in (("chunk_id", self.chunks[-1]["chunk_id"]), ("source_id", SOURCE_IDS[-1])):
            claim = deepcopy(self.claim); claim["target"][key] = value
            self.assertEqual(validate_local_literature_claim(claim, self.corpus)["status"], "INVALID_PROVENANCE")

    def test_substituted_fingerprint_fails(self):
        self.claim["references"][0]["fingerprint"] = "0"*64
        self.assertEqual(validate_local_literature_claim(self.claim, self.corpus)["status"], "INVALID_PROVENANCE")

    def test_mixed_edition_reference_fails(self):
        self.claim["references"][0]["source_version"] = "unreviewed edition"
        self.assertEqual(validate_local_literature_claim(self.claim, self.corpus)["status"], "INVALID_PROVENANCE")

    def test_missing_unknown_reference_abstains_without_substitution(self):
        self.claim["references"][0].update(evidence_id="LITERATURE:"+"0"*64, fingerprint="0"*64)
        self.assertEqual(validate_local_literature_claim(self.claim, self.corpus)["status"], "INSUFFICIENT_EVIDENCE")
        self.claim["references"] = []
        self.assertEqual(validate_local_literature_claim(self.claim, self.corpus)["status"], "INSUFFICIENT_EVIDENCE")

    def test_nonliterature_interface_rejected_and_malformed_claim_abstains(self):
        with self.assertRaises(AdapterError): validate_local_literature_claim({"kind": "PANEL_OBSERVATION"}, self.corpus)
        self.claim["references"] = None
        self.assertEqual(validate_local_literature_claim(self.claim, self.corpus)["status"], "INVALID_PROVENANCE")

    def test_derived_contexts_and_excluded_sources_not_resolved(self):
        for value in ("STRUCTURAL_CONTEXT_V1", "LOCAL_LLM_CONTEXT_PILOT_V1", "bauer2021-counterpressing",
                      "forcher2023-rest-defense", "statsbomb2021-freeze-frame-viewer"):
            with self.assertRaises(AdapterError): self.corpus.evidence(value)

    def test_warning_rights_and_review_state_preserved(self):
        self.assertEqual(self.record["warnings"], self.chunks[0]["warnings"])
        self.assertEqual(self.record["payload"]["rights"], {"status": "CC_BY_4_0", "local_text_processing": "CONDITIONAL",
                                                          "external_ai_transmission": "NOT_AUTHORIZED"})
        self.assertEqual(self.record["payload"]["scientific_status"], "REVIEW_REQUIRED")
        self.assertEqual(self.record["payload"]["content_kind"], "ORIGINAL_CHUNK")
        self.assertIn("MATHEMATICAL_PARAGRAPHS_OMITTED", self.record["limitations"])

    def test_all_modes_preserve_original_rankings_and_repeat(self):
        original = build_index(self.root)
        for mode in MODES:
            result = search_tactical_literature_local("observations", mode, 3, trusted_corpus=self.corpus)
            baseline = original.search_literature("observations", mode, 3)
            self.assertEqual([(h["chunk_id"],h["score"],h["components"]) for h in result["results"]],
                             [(h["chunk_id"],h["score"],h["components"]) for h in baseline["results"]])
            self.assertEqual(result, self.corpus.search("observations", mode, 3))

    def test_search_references_validate_and_source_filter_is_exact(self):
        result = self.corpus.search("observations", source_ids=[SOURCE_IDS[-1]])
        self.assertTrue(result["results"])
        for hit in result["results"]:
            self.assertEqual(hit["source_id"], SOURCE_IDS[-1])
            self.assertEqual(hit["source_rights"], self.chunks[-1]["source"]["rights"])
            for ref in hit["references"]:
                self.assertEqual(self.corpus.registry_for([ref]).resolve(ref), hit["evidence"])

    def test_no_match_and_unsupported_modes(self):
        for query in ("", "!!!", "xylophonequasar"):
            self.assertEqual(self.corpus.search(query)["status"], "NO_MATCH")
        for mode in ("CONTEXT_BM25", "SEMANTIC", None, []):
            with self.assertRaises(RetrievalError): self.corpus.search("ball", mode)
        for limit in (0, True, 101):
            with self.assertRaises(AdapterError): self.corpus.search("ball", top_k=limit)

    def test_no_source_prose_context_or_proposed_wording_exports_or_stdout(self):
        output = io.StringIO()
        with redirect_stdout(output):
            result = self.corpus.search("observations")
            verdict = validate_local_literature_claim(self.claim, self.corpus)
        serialized = json.dumps([result, verdict])
        for c in self.chunks: self.assertNotIn(c["text"], serialized)
        for forbidden in ('"text":', '"context":', '"prompt":', "Synthetic paragraph", self.claim["statement"]):
            self.assertNotIn(forbidden, serialized)
        self.assertEqual(output.getvalue(), "")

    def test_search_does_not_trust_ranking_citation_fields(self):
        index = build_index(self.root); response = index.search_literature("observations")
        for key, bad in (("doi", "10.9999/substitution"), ("text_sha256", "0"*64),
                         ("source_id", SOURCE_IDS[-1]), ("locators", [loc("article/body/p[99]")])):
            changed = deepcopy(response); changed["results"][0][key] = bad
            with patch.object(LiteratureIndex, "search_literature", return_value=changed):
                with self.assertRaises(AdapterError): self.corpus.search("observations")

    def test_missing_baseline_index_fails_closed(self):
        self.mutate(self.root/"corpus/retrieval_baseline_audit.json", lambda d: d.update(index_id="0"*64))
        with self.assertRaises(AdapterError): TrustedLiteratureCorpus(self.root)

    def test_corrupt_original_blocks_search_and_claim(self):
        raw = next((self.root/".local_corpus/sources"/SOURCE_IDS[0]/"originals").glob("*.xml"))
        raw.write_bytes(raw.read_bytes()+b" ")
        with self.assertRaises(AdapterError): self.corpus.search("observations")
        with self.assertRaises(AdapterError): validate_local_literature_claim(self.claim, self.corpus)

    def test_tampered_chunk_provenance_failures(self):
        path = self.derived("chunks.json"); before = path.read_bytes()
        for field, value in (("text_sha256", "0"*64), ("start", 1), ("end", 9),
                             ("source_id", SOURCE_IDS[-1]), ("document_exclusions_sha256", "0"*64),
                             ("record_kind", "STRUCTURAL_CONTEXT_V1")):
            self.mutate(path, lambda d: d[0].update({field:value}))
            with self.assertRaises(AdapterError): self.corpus.evidence(self.chunks[0]["chunk_id"])
            path.write_bytes(before)

    def test_wrong_bibliography_edition_snapshot_and_rights_fail(self):
        path = self.derived("chunks.json"); before = path.read_bytes()
        for change in (lambda c: c["source"].update(doi="10.9999/wrong"),
                       lambda c: c["identity"].update(edition="another edition"),
                       lambda c: c["retrieval"].update(source_snapshot_sha256="0"*64),
                       lambda c: c["source"]["rights"].update(local_text_processing="UNKNOWN")):
            self.mutate(path, lambda d: change(d[0]))
            with self.assertRaises(AdapterError): self.corpus.evidence(self.chunks[0]["chunk_id"])
            path.write_bytes(before)

    def test_changed_manifest_or_missing_source_never_reacquired(self):
        path = self.root/"corpus/literature_manifest.json"
        path.write_bytes(path.read_bytes()+b"\n")
        with self.assertRaises(AdapterError): self.corpus.search("observations")
        path.write_bytes((self.base/"corpus/literature_manifest.json").read_bytes())
        self.derived("chunks.json").unlink()
        with self.assertRaises(AdapterError): self.corpus.search("observations")

    def test_adapter_never_writes_or_changes_original_artifacts(self):
        def snapshot():
            return {str(p.relative_to(self.root)):sha256(p.read_bytes())
                    for p in (self.root/".local_corpus").rglob("*") if p.is_file()}
        before = snapshot(); self.corpus.search("observations")
        validate_local_literature_claim(self.claim, self.corpus)
        self.assertEqual(snapshot(), before)
