"""Invented offline inputs; no installed runtime, article or network required."""
from contextlib import ExitStack
from copy import deepcopy
import io
import json
import math
from pathlib import Path
import unittest
from unittest.mock import patch

from tacticscopilot.ai.document_extraction import config_hash, sha256
from tacticscopilot.ai.local_llm_context import (
    ENDPOINT, PINS, GenerationConfig, LocalOllama, NoRedirect, check_output, make_request, produce_record,
    safe_summary, synthetic_chunk, validate_endpoint, validate_record,
)
from tacticscopilot.ai.local_llm_pilot import PilotIndex, compare, engines, review_template, validate_review
from tacticscopilot.ai.retrieval_index import LexicalEngine, RetrievalError

SCOPE = "SYNTHETIC_OWNED_FIXTURE"


def example():
    return synthetic_chunk("nearby", {"text": "Nearby defenders support a response after possession loss. The exercise concerns regaining possession.",
        "fields": {"document_title": "Invented football exercise", "section_hierarchy": ["Discussion"]}})


class FakeLocal:
    identity = {"backend": "FAKE_OFFLINE_TEST_ONLY", "genuine_local_execution": False}

    def generate(self, request, config):
        data = json.loads(request["messages"][1]["content"])
        value = {"input_id": data["input_id"], "context": "This passage discusses nearby support after possession loss in an exercise.",
                 "support_quotes": ["Nearby defenders support a response"]}
        return {"message": {"content": json.dumps(value)}, "eval_count": 24, "prompt_eval_count": 100}


def record():
    return produce_record(example(), FakeLocal(), scope=SCOPE)


def resign(value):
    value["record_id"] = config_hash({k: v for k, v in value.items() if k != "record_id"})


class LocalLLMTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        for name in ("socket.socket", "socket.create_connection", "urllib.request.urlopen", "subprocess.Popen",
                     "http.client.HTTPConnection.connect", "http.client.HTTPSConnection.connect"):
            self.stack.enter_context(patch(name, side_effect=AssertionError("offline test network/process forbidden")))
        self.addCleanup(self.stack.close)

    def test_fixed_literal_loopback_only(self):
        validate_endpoint(ENDPOINT)
        for url in ("https://api.openai.com", "http://localhost:11435", "http://127.0.0.1:11434",
                    "http://127.0.0.1.evil.test:11435", "http://user@127.0.0.1:11435", "http://[::1]:11435"):
            with self.assertRaises(RetrievalError): validate_endpoint(url)

    def test_redirect_rejected(self):
        with self.assertRaises(RetrievalError): NoRedirect().redirect_request(None, None, 302, "", {}, "https://bad.test")

    def test_invalid_generation_settings(self):
        for kw in ({"temperature": .3}, {"seed": True}, {"num_gpu": 1}, {"num_thread": 8}, {"num_ctx": 10000},
                   {"num_predict": 99999}, {"timeout_seconds": 10000}, {"template_version": "invented"}):
            with self.assertRaises(RetrievalError): GenerationConfig(**kw)

    def test_bounded_local_request_schema(self):
        req, input_id = make_request(example(), GenerationConfig(), SCOPE)
        self.assertEqual(req["format"]["properties"]["input_id"]["const"], input_id)
        self.assertEqual(req["model"], "granite4:3b")
        self.assertEqual(req["options"]["num_gpu"], 0)
        self.assertFalse(req["stream"])
        self.assertNotIn("api_key", req)

    def test_corrupt_source_text_blocked_before_adapter(self):
        c = example(); c["text"] += "tampered"
        with self.assertRaises(RetrievalError): produce_record(c, FakeLocal(), scope=SCOPE)

    def test_wrong_source_identity(self):
        c = example(); c["source_id"] = "synthetic-wrong"
        with self.assertRaises(RetrievalError): make_request(c, GenerationConfig(), SCOPE)

    def test_restricted_rights_rejected(self):
        c = example(); c["source"]["rights"]["status"] = "UNKNOWN"
        with self.assertRaises(RetrievalError): make_request(c, GenerationConfig(), SCOPE)

    def test_synthetic_cannot_be_treated_as_real(self):
        with self.assertRaises(RetrievalError): make_request(example(), GenerationConfig())

    def test_quarantined_status_rejected(self):
        c = example(); c["status"] = "QUARANTINED"
        with self.assertRaises(RetrievalError): make_request(c, GenerationConfig(), SCOPE)

    def test_missing_content_rejected(self):
        c = example(); c["text"] = ""
        with self.assertRaises(RetrievalError): make_request(c, GenerationConfig(), SCOPE)

    def test_oversized_prompt(self):
        c = synthetic_chunk("large", {"text": "word "*5000,
            "fields": {"document_title": "Invented", "section_hierarchy": []}})
        with self.assertRaises(RetrievalError): make_request(c, GenerationConfig(), SCOPE)

    def test_valid_fake_record_and_review_status(self):
        r = record(); validate_record(r, example())
        self.assertEqual(r["outcome"], "GENERATED_REVIEW_REQUIRED")
        self.assertEqual(r["human_review"], "PENDING")
        self.assertEqual(r["scientific_status"], "REVIEW_REQUIRED")
        self.assertFalse(r["model"]["genuine_local_execution"])

    def test_unavailable_has_no_fabricated_output(self):
        f = FakeLocal(); f.generate = lambda *args: (_ for _ in ()).throw(RetrievalError("timeout"))
        r = produce_record(example(), f, scope=SCOPE); validate_record(r, example())
        self.assertEqual(r["outcome"], "UNAVAILABLE"); self.assertIsNone(r["output"])

    def test_malformed_reply_unavailable(self):
        f = FakeLocal(); f.generate = lambda *args: {"message": None}
        r = produce_record(example(), f, scope=SCOPE); validate_record(r, example())
        self.assertEqual(r["outcome"], "UNAVAILABLE")

    def test_rejection_output_schema(self):
        for raw in ("not json", "[]", '{"input_id":"x","input_id":"x"}', "x"*5000):
            _, errors = check_output(raw, example(), "x"); self.assertTrue(errors)

    def test_rejects_bad_length_controls_unicode(self):
        for text in ("short", "x"*501, "A passage\n"*8, "This passage discusses nearby support with an unsupported emoji \U0001f600."):
            raw = json.dumps({"input_id": "x", "context": text, "support_quotes": ["Nearby defenders support a response"]})
            self.assertIn("CONTEXT_LENGTH_OR_CHARACTERS", check_output(raw, example(), "x")[1])

    def test_hallucinated_locators_and_claims(self):
        for text in ("This passage proves the defender caused the goal in this football event.",
                     "This passage appears on page twelve of the original research document.",
                     "This passage studies football organization according to Smith.",
                     "This passage establishes whole-team tracking without pressure.",
                     "This passage is verified as scientifically accurate for every football match."):
            raw = json.dumps({"input_id": "x", "context": text, "support_quotes": ["Nearby defenders support a response"]})
            self.assertTrue(check_output(raw, example(), "x")[1])

    def test_nonexact_quote_and_mismatched_input(self):
        v = {"input_id": "x", "context": "This passage discusses nearby support after possession loss.",
             "support_quotes": ["A fabricated support quotation"]}
        self.assertIn("SUPPORT_QUOTE_NOT_EXACT_SOURCE_SPAN", check_output(json.dumps(v), example(), "x")[1])
        self.assertIn("OUTPUT_SCHEMA_OR_INPUT_ID", check_output(json.dumps(v), example(), "wrong")[1])

    def test_tampering_cannot_be_hidden_by_resigning(self):
        for key, value in (("input_id", "bad"), ("prompt_template_sha256", "0"*64), ("request_id", "0"*64),
                           ("scientific_status", "VERIFIED"), ("external_ai_transmission", "AUTHORIZED"),
                           ("input_span_sha256", "0"*64), ("human_review", "ACCEPTED"), ("warnings", [])):
            r = record(); r[key] = value; resign(r)
            with self.assertRaises(RetrievalError): validate_record(r, example())

    def test_same_frozen_record_identity_and_output_hash(self):
        r = record(); copy = json.loads(json.dumps(r)); validate_record(copy, example())
        self.assertEqual(r["record_id"], copy["record_id"])
        self.assertEqual(r["output_sha256"], config_hash({"response": r["raw_response"]}))

    def test_source_version_change_rejected(self):
        c = example(); r = record(); c["document_exclusions_sha256"] = "f"*64
        with self.assertRaises(RetrievalError): validate_record(r, c)

    def test_no_content_logs_or_standard_summary(self):
        stream = io.StringIO()
        with patch("sys.stdout", stream), patch("sys.stderr", stream): r = record()
        self.assertEqual(stream.getvalue(), "")
        result = json.dumps(safe_summary(r))
        self.assertNotIn(example()["text"], result)
        self.assertNotIn(r["output"]["context"], result)
        for key in ("request", "raw_response", "support_quotes", "context", "output"):
            self.assertNotIn(key, safe_summary(r))

    def test_rights_and_warning_preservation(self):
        r = record()
        self.assertEqual(r["evidence"]["source"]["rights"], example()["source"]["rights"])
        self.assertIn("LLM_OUTPUT_NOT_SEMANTICALLY_VERIFIED", r["warnings"])
        self.assertIn("INVENTED_SYNTHETIC_EXAMPLE_NOT_ACADEMIC_EVIDENCE", r["warnings"])

    def test_hand_calculated_bm25_tfidf_rrf_adapter(self):
        e = engines({"a": "ball", "b": "line"}, {"a": "", "b": ""}, {"a": "line", "b": "line"})
        rows = e["LOCAL_LLM"].rank("line", "BM25")
        self.assertEqual([r["chunk_id"] for r in rows], ["b", "a"])
        self.assertAlmostEqual(rows[0]["score"], math.log(1.2)*4.4/3.2)
        rows = e["LOCAL_LLM"].rank("line", "TFIDF_LEXICAL_VECTOR")
        self.assertAlmostEqual(rows[0]["score"], 1)
        self.assertAlmostEqual(rows[1]["score"], 1/math.sqrt(1+(1+math.log(1.5))**2))
        self.assertAlmostEqual(e["LOCAL_LLM"].rank("line", "HYBRID")[0]["score"], 2/61)

    def test_baseline_and_structural_independent_of_llm(self):
        o = {"a": "ball", "b": "line"}; s = {"a": "line", "b": "ball"}
        first = engines(o, s, {"a": "", "b": ""}); second = engines(o, s, {"a": "novel", "b": "novel"})
        for family in ("BASELINE", "STRUCTURAL"):
            self.assertEqual(first[family].statistics(), second[family].statistics())
        self.assertEqual(first["BASELINE"].statistics(), LexicalEngine(o).statistics())

    def test_rejected_context_empty_preserves_evidence_count(self):
        e = engines({"a": "ball", "b": "line"}, {"a": "", "b": ""}, {"a": "", "b": ""})
        self.assertEqual(e["LOCAL_LLM"].statistics(), e["BASELINE"].statistics())

    def test_source_separation_and_missing_context(self):
        with self.assertRaises(RetrievalError): engines({"a": "ball"}, {"b": "line"}, {"a": ""})

    def test_independent_synthetic_metrics_and_no_match(self):
        report = compare({"a": "ball", "b": "line"}, {"a": "", "b": ""}, {"a": "", "b": ""},
                         [{"query_id": "q", "query": "ball", "relevance": {"a": 2}},
                          {"query_id": "negative", "query": "quasar", "relevance": {}}], k=2)
        for condition in report["conditions"].values():
            self.assertEqual(condition["accuracy"]["precision_at_k"], .25)
            self.assertEqual(condition["accuracy"]["recall_at_k"], .5)
            self.assertEqual(condition["accuracy"]["reciprocal_rank"], .5)
            self.assertEqual(condition["accuracy"]["ndcg_at_k"], .5)
            self.assertEqual(condition["coverage"], .5)

    def test_real_queries_without_labels_not_evaluated(self):
        r = compare({"a": "ball"}, {"a": ""}, {"a": ""}, [{"query_id": "q", "query": "ball"}])
        self.assertEqual(r["conditions"]["LOCAL_LLM_HYBRID"]["accuracy"], "NOT_EVALUATED")

    def test_invalid_empty_duplicate_comparison_queries(self):
        for queries in ([], [{"query_id": "q", "query": ""}],
                        [{"query_id": "q", "query": "ball"}]*2):
            with self.assertRaises(RetrievalError): compare({"a": "ball"}, {"a": ""}, {"a": ""}, queries)

    def test_runtime_refuses_wrong_or_incomplete_model_execution(self):
        backend = object.__new__(LocalOllama)
        backend.proc = type("Process", (), {"poll": lambda self: None})()
        for response in ({"model": "cloud-model", "done": True},
                         {"model": "granite4:3b", "done": True, "done_reason": "length"},
                         {"model": "granite4:3b", "done": True, "done_reason": "stop", "eval_count": 0}):
            backend.request = lambda *args, **kwargs: response
            with self.assertRaises(RetrievalError): backend.generate({}, GenerationConfig())

    def test_human_review_starts_blank_and_small(self):
        r = record(); c = example()
        selection = {"selection_id": "test", "selected": [{"chunk_id": c["chunk_id"], "source_id": c["source_id"], "locators": c["locators"]}]}
        t = review_template(selection, [r], "HR01"); validate_review(t, selection, [r])
        self.assertEqual(t["records"][0]["decision"], "PENDING")
        self.assertEqual(set(t["records"][0]["criteria"].values()), {"UNJUDGED"})
        for mutation in (lambda x: x["records"][0].update(decision="ACCEPT"),
                         lambda x: x["records"][0]["criteria"].update(faithfulness="FAKE"),
                         lambda x: x["records"].append(deepcopy(x["records"][0])),
                         lambda x: x["records"][0].update(chunk_id="wrong")):
            bad = deepcopy(t); mutation(bad)
            with self.assertRaises(RetrievalError): validate_review(bad, selection, [r])


import shutil
import tempfile
import test_ai_retrieval as support
from tacticscopilot.ai.retrieval_index import verify_corpus


class PilotIntegrityTests(support.OfflineTests):
    """Real gate over invented XML. Model identity is deliberately mocked here."""
    @classmethod
    def setUpClass(cls):
        support.CorpusRetrievalTests.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        support.CorpusRetrievalTests.tearDownClass.__func__(cls)

    def setUp(self):
        super().setUp()
        folder = self.guards.enter_context(tempfile.TemporaryDirectory())
        self.root = Path(folder)/"repo"
        shutil.copytree(self.base, self.root)
        self.chunks, binding = verify_corpus(self.root)
        chosen = self.chunks[:2]
        body = {"selected": [{"chunk_id": c["chunk_id"], "source_id": c["source_id"], "text_sha256": c["text_sha256"],
                              "locators": c["locators"]} for c in chosen], "corpus_binding_sha256": config_hash(binding)}
        self.selection = {**body, "selection_id": config_hash(body)}
        fake = FakeLocal()
        fake.identity = {**PINS, "backend": "OWNED_LOCAL_OLLAMA", "genuine_local_execution": True,
                         "cloud_disable_log_confirmed": True, "TEST_ONLY_MOCKED_ATTESTATION": True}
        def generate(request, config):
            data = json.loads(request["messages"][1]["content"])
            return {"message": {"content": json.dumps({"input_id": data["input_id"],
                "context": "This passage concerns defensive observations in a synthetic exercise.",
                "support_quotes": [data["evidence"]["chunk_text"][:40]]})}}
        fake.generate = generate
        self.records = [produce_record(c, fake) for c in chosen]

    def test_real_gate_invented_xml_adapter_export_and_reload(self):
        index = PilotIndex(self.root, self.selection, self.records)
        a = index.search("observations", "LOCAL_LLM_HYBRID")
        b = PilotIndex(self.root, self.selection, self.records).search("observations", "LOCAL_LLM_HYBRID")
        self.assertEqual(a, b)
        self.assertEqual(a["status"], "MATCH")
        serialized = json.dumps(a)
        self.assertNotIn(self.records[0]["output"]["context"], serialized)
        self.assertNotIn(self.chunks[0]["text"], serialized)
        for hit in a["results"]:
            self.assertEqual(hit["status"], "REVIEW_REQUIRED")
            self.assertEqual(hit["external_ai_transmission"], "NOT_AUTHORIZED")
            self.assertEqual(hit["human_review"], "PENDING")

    def test_wrong_record_chunk_pair_rejected(self):
        with self.assertRaises(RetrievalError): PilotIndex(self.root, self.selection, list(reversed(self.records)))

    def test_fake_identity_rejected_by_real_index(self):
        records = deepcopy(self.records)
        records[0]["model"]["genuine_local_execution"] = False
        with self.assertRaises(RetrievalError): PilotIndex(self.root, self.selection, records)

    def test_altered_context_rejected(self):
        records = deepcopy(self.records); records[0]["output"]["context"] = "altered"
        with self.assertRaises(RetrievalError): PilotIndex(self.root, self.selection, records)

    def test_altered_index_detected_on_search(self):
        index = PilotIndex(self.root, self.selection, self.records)
        path = self.root/".local_corpus/llm_pilot/indices"/(index.index_id+".json")
        value = json.loads(path.read_text(encoding="utf-8")); value["record_ids"] = []
        path.write_text(json.dumps(value), encoding="utf-8")
        with self.assertRaises(RetrievalError): index.search("observations", "LOCAL_LLM_BM25")

    def test_corrupt_original_blocks_search(self):
        index = PilotIndex(self.root, self.selection, self.records)
        path = next((self.root/".local_corpus/sources").glob("*/originals/*.xml"))
        path.write_bytes(path.read_bytes()+b" ")
        with self.assertRaises(RetrievalError): index.search("observations", "LOCAL_LLM_BM25")

    def test_unknown_modes_and_invalid_queries(self):
        index = PilotIndex(self.root, self.selection, self.records)
        with self.assertRaises(RetrievalError): index.search("observations", "SEMANTIC")
        for query, k in ((None, 3), ("", 3), ("x", True), ("x", 0), ("x", 51)):
            with self.assertRaises(RetrievalError): index.search(query, "LOCAL_LLM_BM25", k)

    def test_unsupported_query_no_match(self):
        index = PilotIndex(self.root, self.selection, self.records)
        self.assertEqual(index.search("quasar", "LOCAL_LLM_HYBRID")["status"], "NO_MATCH")


if __name__ == "__main__":
    unittest.main()
