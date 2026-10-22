"""Offline structural-context, six-condition math and synthetic human-input tests."""

from copy import deepcopy
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch

import test_ai_retrieval as fixture_support
from tacticscopilot.ai.contextual_enrichment import (
    BOUNDARY, CONTEXT_VERSION, DERIVATION, ContextConfig, construct_context,
    render_structural_fields, searchable_representation, validate_context,
)
from tacticscopilot.ai.contextual_retrieval import CONDITIONS, build_context_index, condition_engine, load_context_index
from tacticscopilot.ai.contextual_evaluation import evaluate_fixture
from tacticscopilot.ai.document_extraction import config_hash, sha256
from tacticscopilot.ai.retrieval_index import LexicalEngine, RetrievalError, build_index, verify_corpus
from tacticscopilot.ai.retrieval_evaluation import evaluate_synthetic
from tacticscopilot.ai.relevance_judgments import (
    RUBRIC, compare_judgments, load_judgments, load_queries, make_template, prepare_judgments, validate_judgments,
)

ROOT = fixture_support.ROOT


def fields():
    return {"document_title": "Invented title", "source_id": "synthetic-context",
            "section_hierarchy": ["Methods", "Spacing"], "reviewed_scope": "Invented observation methods.",
            "reviewed_limitations": ["Synthetic only; no real finding."]}


class ContextMathTests(fixture_support.OfflineTests):
    def test_literal_rendering_known_expected_and_no_findings_added(self):
        text, assertions = render_structural_fields(fields())
        expected = ('Document title: Invented title\nVerified source ID: synthetic-context\n'
                    'Original section hierarchy: ["Methods", "Spacing"]\n'
                    'Project-reviewed scope (not an author finding): Invented observation methods.\n'
                    'Project-reviewed limitations: ["Synthetic only; no real finding."]\n' + BOUNDARY)
        self.assertEqual(text, expected)
        self.assertEqual(assertions[0]["start"], 16)
        self.assertEqual(assertions[0]["end"], 30)
        self.assertEqual(assertions[0]["origin"], "/source/title")
        self.assertEqual(assertions[0]["rendered_value_sha256"], sha256(b"Invented title"))

    def test_unnamed_section_not_replaced_with_invented_name(self):
        f = fields()
        f["section_hierarchy"] = []
        text, _ = render_structural_fields(f)
        self.assertIn("Original section hierarchy: []", text)
        self.assertNotIn("Introduction", text)

    def test_missing_unknown_malformed_fields_and_context_limits(self):
        for change in (lambda f: f.pop("document_title"), lambda f: f.update({"summary": "invented"}),
                       lambda f: f.update({"section_hierarchy": "Methods"}), lambda f: f.update({"reviewed_scope": ""}),
                       lambda f: f.update({"document_title": "bad\nline"}), lambda f: f.update({"reviewed_limitations": []})):
            f = fields()
            change(f)
            with self.assertRaises(RetrievalError): render_structural_fields(f)
        f = fields()
        f["reviewed_scope"] = "x"*3000
        with self.assertRaisesRegex(RetrievalError, "TOO_LONG"): render_structural_fields(f)

    def test_context_configuration_rejects_unreviewed_versions(self):
        for kwargs in ({"version": "LLM_GENERATED"}, {"representation": "weighted"}, {"max_context_chars": True}):
            with self.assertRaises(RetrievalError): ContextConfig(**kwargs)

    def test_bm25_context_term_counts_and_hand_calculation(self):
        engine, mode = condition_engine({"a": "ball", "b": "line"}, {"a": "line", "b": "line"}, "CONTEXT_BM25")
        self.assertEqual(engine.tf, {"a": {"ball": 1, "line": 1}, "b": {"line": 2}})
        self.assertEqual(engine.df, {"ball": 1, "line": 2})
        self.assertEqual(engine.avgdl, 2)
        result = engine.rank("line", mode)
        self.assertEqual([r["chunk_id"] for r in result], ["b", "a"])
        self.assertAlmostEqual(result[0]["score"], math.log(1.2)*4.4/3.2)
        self.assertAlmostEqual(result[1]["score"], math.log(1.2))

    def test_tfidf_context_cosine_independent_expected(self):
        engine, mode = condition_engine({"a": "ball", "b": "line"}, {"a": "line", "b": "line"}, "CONTEXT_TFIDF")
        result = engine.rank("line", mode)
        self.assertAlmostEqual(result[0]["score"], 1)
        self.assertAlmostEqual(result[1]["score"], 1/math.sqrt(1+(1+math.log(1.5))**2))

    def test_context_rrf_independent_ranks(self):
        engine, mode = condition_engine({"a": "ball", "b": "line"}, {"a": "line", "b": "line"}, "CONTEXT_HYBRID")
        rows = engine.rank("line", mode)
        self.assertAlmostEqual(rows[0]["score"], 2/61)
        self.assertAlmostEqual(rows[1]["score"], 2/62)

    def test_baseline_ignores_added_context_exactly(self):
        original = {"a": "ball", "b": "line"}
        for condition, (enriched, mode) in CONDITIONS.items():
            if not enriched:
                engine, _ = condition_engine(original, {"a": "line", "b": "ball"}, condition)
                self.assertEqual(engine.statistics(), LexicalEngine(original).statistics())
                self.assertEqual(engine.rank("ball", mode), LexicalEngine(original).rank("ball", mode))

    def test_empty_contexts_ties_source_separation_and_invalid_modes(self):
        for condition in CONDITIONS:
            engine, mode = condition_engine({"b": "ball", "a": "ball"}, {"a": "", "b": ""}, condition)
            self.assertEqual([r["chunk_id"] for r in engine.rank("ball", mode)], ["a", "b"])
            self.assertEqual(engine.rank("quasar", mode), [])
        for contexts in ({}, {"x": "ball"}, {"a": None}):
            with self.assertRaises(RetrievalError): condition_engine({"a": "ball"}, contexts, "CONTEXT_BM25")
        with self.assertRaises(RetrievalError): condition_engine({}, {}, "LLM_CONTEXT")

    def test_original_synthetic_texts_labels_and_baseline_metrics_preserved(self):
        fixture = json.loads((ROOT/"tests/fixtures/synthetic_retrieval.json").read_text())
        before = deepcopy(fixture)
        old, new = evaluate_synthetic(fixture), evaluate_fixture(fixture)
        self.assertEqual(fixture, before)
        for condition, (_, mode) in CONDITIONS.items():
            for key in ("precision_at_k", "recall_at_k", "reciprocal_rank", "ndcg_at_k", "coverage"):
                self.assertEqual(new["conditions"][condition][key], old["conditions"][mode][key])

    def test_focused_labels_fixed_repeated_and_ambiguous_passage_context(self):
        fixture = json.loads((ROOT/"tests/fixtures/structural_retrieval.json").read_text())
        original = deepcopy(fixture)
        first, second = evaluate_fixture(fixture), evaluate_fixture(fixture)
        self.assertEqual(fixture, original)
        baseline = first["conditions"]["BASELINE_BM25"]["per_query"]
        contextual = first["conditions"]["CONTEXT_BM25"]["per_query"]
        self.assertEqual(baseline[0]["ranking"], [])
        self.assertEqual(contextual[0]["ranking"][0], "b-shape")
        # These negative labels are predeclared; retrieving related words is not an answer.
        self.assertEqual(fixture["queries"][4]["relevance"], {})
        self.assertTrue(contextual[4]["ranking"])
        for condition in CONDITIONS:
            self.assertEqual([r["ranking"] for r in first["conditions"][condition]["per_query"]],
                             [r["ranking"] for r in second["conditions"][condition]["per_query"]])

    def test_synthetic_evaluation_invalid_labels_and_modes(self):
        for change in (lambda f: f.update({"kind": "REAL_GOLD"}), lambda f: f["queries"][0].update({"relevance": {"absent": 2}}),
                       lambda f: f["queries"][0].update({"relevance": {"b-shape": True}})):
            f = json.loads((ROOT/"tests/fixtures/structural_retrieval.json").read_text())
            change(f)
            with self.assertRaises(RetrievalError): evaluate_fixture(f)

    def test_fresh_imports_are_offline(self):
        script = '''
import socket,urllib.request,http.client
def blocked(*a,**k): raise AssertionError('no network')
socket.socket=socket.getaddrinfo=socket.create_connection=blocked
urllib.request.urlopen=http.client.HTTPConnection.connect=http.client.HTTPSConnection.connect=blocked
from tacticscopilot.ai import contextual_enrichment,contextual_retrieval,contextual_evaluation,relevance_judgments
print('PASS')
'''
        completed = subprocess.run([sys.executable, "-c", script], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stdout.strip(), "PASS")


class ContextCorpusTests(fixture_support.OfflineTests):
    @classmethod
    def setUpClass(cls):
        # Reuse only the pre-existing source-free repository fixture, not its tests.
        fixture_support.CorpusRetrievalTests.setUpClass.__func__(cls)
        (cls.base/"corpus/relevance_queries.json").write_bytes((ROOT/"corpus/relevance_queries.json").read_bytes())

    @classmethod
    def tearDownClass(cls):
        fixture_support.CorpusRetrievalTests.tearDownClass.__func__(cls)

    def setUp(self):
        super().setUp()
        directory = self.guards.enter_context(tempfile.TemporaryDirectory())
        self.root = Path(directory)/"repo"
        shutil.copytree(self.base, self.root)

    def chunks(self):
        return verify_corpus(self.root)[0]

    def mutate_artifact(self, index, name, mutate):
        path = self.root/".local_corpus/contextual"/index.index_id/(name+".json")
        value = json.loads(path.read_text(encoding="utf-8"))
        mutate(value)
        path.write_text(json.dumps(value), encoding="utf-8")

    def test_context_inheritance_assertion_spans_and_original_immutability(self):
        chunk = self.chunks()[0]
        before = deepcopy(chunk)
        context = construct_context(chunk)
        self.assertEqual(context["construction_version"], CONTEXT_VERSION)
        self.assertEqual(context["derivation"], DERIVATION)
        self.assertEqual(context["rights"], chunk["source"]["rights"])
        self.assertTrue(set(chunk["warnings"]).issubset(context["warnings"]))
        self.assertEqual(context["external_ai_transmission"], "NOT_AUTHORIZED")
        for assertion in context["assertions"]:
            text = context["text"][assertion["start"]:assertion["end"]]
            self.assertEqual(sha256(text.encode("utf-8")), assertion["rendered_value_sha256"])
        self.assertEqual(context, construct_context(chunk))
        self.assertEqual(chunk, before)

    def test_context_id_independent_formula_and_configuration(self):
        chunk = self.chunks()[0]
        c = construct_context(chunk)
        keys = ("original_chunk_id", "construction_version", "input_metadata_sha256", "context_text_sha256", "configuration_sha256")
        import hashlib
        canonical = json.dumps({key: c[key] for key in keys}, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
        self.assertEqual(c["enrichment_id"], hashlib.sha256(canonical).hexdigest())
        self.assertNotEqual(c["enrichment_id"], construct_context(chunk, ContextConfig(max_context_chars=2500))["enrichment_id"])

    def test_context_and_original_search_span_separation(self):
        chunk = self.chunks()[0]
        c = construct_context(chunk)
        representation = searchable_representation(chunk, c)
        start = representation["original_evidence_start_in_representation"]
        self.assertEqual(representation["text"][:start-2], c["text"])
        self.assertEqual(representation["text"][start:], chunk["text"])
        self.assertEqual(representation["original_chunk_id"], chunk["chunk_id"])
        self.assertNotEqual(representation["representation_id"], chunk["chunk_id"])
        self.assertEqual(representation["rights"], chunk["source"]["rights"])
        self.assertTrue(set(c["warnings"]).issubset(representation["warnings"]))

    def test_context_wrong_chunk_version_missing_and_tampered_record(self):
        chunks = self.chunks()
        for field, value in (("text", "invented"), ("assertions", []), ("input_metadata_sha256", "0"*64),
                             ("status", "VERIFIED"), ("configuration_sha256", "0"*64), ("rights", {})):
            with self.subTest(field=field):
                context = construct_context(chunks[0])
                context[field] = value
                with self.assertRaises(RetrievalError): validate_context(chunks[0], context)
        with self.assertRaises(RetrievalError): validate_context(chunks[1], construct_context(chunks[0]))
        with self.assertRaises(RetrievalError): validate_context(chunks[0], {})

    def test_bad_source_rights_pages_and_offsets_rejected(self):
        for kind in ("source", "rights", "page", "offset", "id"):
            chunk = deepcopy(self.chunks()[0])
            if kind == "source": chunk["source_id"] = "wrong"
            if kind == "rights": chunk["source"]["rights"]["status"] = "UNKNOWN"
            if kind == "page": chunk["locators"][0]["printed_page_label"] = "7"
            if kind == "offset": chunk["end"] += 1
            if kind == "id": chunk["chunk_id"] = "wrong"
            with self.subTest(kind=kind), self.assertRaises(RetrievalError): construct_context(chunk)

    def test_build_reload_repeat_rankings_and_exact_baseline_preservation(self):
        baseline = build_index(self.root)
        original_file = (self.root/".local_corpus/indices"/baseline.index_id/"index.json").read_bytes()
        contextual = build_context_index(self.root)
        repeated = load_context_index(self.root, contextual.index_id, baseline.index_id)
        self.assertEqual(contextual.index_id, build_context_index(self.root).index_id)
        for condition, (enriched, mode) in CONDITIONS.items():
            first = contextual.search_literature("observations", condition, 3)
            self.assertEqual(first, repeated.search_literature("observations", condition, 3))
            if not enriched:
                del first["condition"], first["context_version"]
                self.assertEqual(first, baseline.search_literature("observations", mode, 3))
        self.assertEqual(original_file, (self.root/".local_corpus/indices"/baseline.index_id/"index.json").read_bytes())

    def test_context_responses_are_text_free_and_preserve_citations(self):
        baseline = build_index(self.root).search_literature("observations", "BM25", 100)
        by_id = {r["chunk_id"]: r for r in baseline["results"]}
        response = build_context_index(self.root).search_literature("observations", "CONTEXT_BM25", 100)
        for hit in response["results"]:
            old = by_id[hit["chunk_id"]]
            for key in old.keys()-{"rank", "score", "components", "warnings"}:
                self.assertEqual(hit[key], old[key])
            self.assertTrue(set(old["warnings"]).issubset(hit["warnings"]))
        serialized = json.dumps(response)
        for forbidden in ('"text":', '"section_path":', '"assertions":', "Known heading", "Synthetic paragraph", "Project-reviewed scope"):
            self.assertNotIn(forbidden, serialized)

    def test_malformed_queries_unknown_modes_filters_and_no_match(self):
        index = build_context_index(self.root)
        for query in (None, 5, "x"*2001, "bad\x00"):
            with self.assertRaises(RetrievalError): index.search_literature(query)
        with self.assertRaises(RetrievalError): index.search_literature("x", "CONTEXT_NEURAL")
        with self.assertRaises(RetrievalError): index.search_literature("x", top_k=True)
        with self.assertRaises(RetrievalError): index.search_literature("x", source_ids=["bauer2021-counterpressing"])
        for condition in CONDITIONS:
            self.assertEqual(index.search_literature("quasar spectroscopy", condition)["status"], "NO_MATCH")
        sid = self.chunks()[0]["source_id"]
        self.assertTrue(all(r["source_id"] == sid for r in index.search_literature("observations", source_ids=[sid])["results"]))

    def test_context_artifact_corruption_fail_closed_but_baseline_works(self):
        index = build_context_index(self.root)
        self.mutate_artifact(index, "contexts", lambda data: data[0].update({"text": "tampered"}))
        self.assertEqual(index.search_literature("observations")["status"], "UNAVAILABLE")
        self.assertEqual(index.search_literature("observations", "BASELINE_BM25")["status"], "MATCH")

    def test_missing_and_mixed_representations_and_index_statistics(self):
        index = build_context_index(self.root)
        for name, mutate in (("representations", lambda d: d.pop()), ("index", lambda d: d["statistics"].clear())):
            path = self.root/".local_corpus/contextual"/index.index_id/(name+".json")
            before = path.read_bytes()
            self.mutate_artifact(index, name, mutate)
            with self.assertRaises(RetrievalError): load_context_index(self.root, index.index_id, index._baseline.index_id)
            path.write_bytes(before)
        (self.root/".local_corpus/contextual"/index.index_id/"contexts.json").unlink()
        self.assertEqual(index.search_literature("x")["status"], "UNAVAILABLE")

    def test_configuration_change_new_identity_and_old_handle_fails_mixed_config(self):
        a = build_context_index(self.root)
        b = build_context_index(self.root, ContextConfig(max_context_chars=2500))
        self.assertNotEqual(a.index_id, b.index_id)
        with self.assertRaises(RetrievalError):
            load_context_index(self.root, a.index_id, a._baseline.index_id, ContextConfig(max_context_chars=2500))

    def test_original_provenance_tampering_blocks_enriched_and_baseline(self):
        index = build_context_index(self.root)
        path = next((self.root/".local_corpus/sources").glob("*/originals/*.xml"))
        path.write_bytes(path.read_bytes()+b" ")
        for condition in CONDITIONS:
            self.assertEqual(index.search_literature("observations", condition)["status"], "UNAVAILABLE")

    def test_human_templates_unranked_unjudged_text_free_and_local(self):
        with patch("tacticscopilot.ai.retrieval_index.LexicalEngine.rank", side_effect=AssertionError("no ranking in annotation pool")):
            first = prepare_judgments(self.root, "R01")
            second = prepare_judgments(self.root, "R02")
        self.assertEqual(first["collection_id"], second["collection_id"])
        self.assertEqual(first["pair_count"], 64)  # 8 synthetic chunks x 8 predefined queries
        self.assertFalse(first["ranking_used"])
        left = load_judgments(self.root, first["path_under_local_corpus"])
        right = load_judgments(self.root, second["path_under_local_corpus"])
        self.assertTrue(all(r["grade"] is None and r["decision"] == "UNJUDGED" for r in left["records"]))
        report = compare_judgments(left, right, left)
        self.assertEqual(report["paired_graded"], 0)
        self.assertIsNone(report["grade_agreement_fraction"])
        output = json.dumps(left)
        for forbidden in ("Synthetic paragraph", "Known heading", '"score":', '"rank":', '"text":', '"context":'):
            self.assertNotIn(forbidden, output)
        self.assertEqual(subprocess.check_output(["git", "ls-files", "--", ".local_corpus"], cwd=self.root), b"")

    def test_human_format_grades_duplicates_and_locked_metadata(self):
        chunks, binding = verify_corpus(self.root)
        template = make_template(chunks, binding, load_queries(self.root/"corpus/relevance_queries.json"), "R01")
        for grade in (-1, 3, True, 1.5, "2", None):
            value = deepcopy(template)
            value["records"][0].update({"decision": "JUDGED", "grade": grade})
            with self.subTest(grade=grade), self.assertRaises(RetrievalError): validate_judgments(value, template)
        for change in (lambda v: v["records"].append(deepcopy(v["records"][0])),
                       lambda v: v["records"][0].update({"chunk_id": "wrong"}),
                       lambda v: v["records"][0].update({"notes": "not allowed"}),
                       lambda v: v["records"][0].update({"decision": "UNJUDGED", "grade": 0}),
                       lambda v: v.update({"annotator_code": "Hadi full name"})):
            value = deepcopy(template)
            change(value)
            with self.assertRaises(RetrievalError): validate_judgments(value, template)

    def test_human_synthetic_comparison_and_unjudgeable_handling(self):
        chunks, binding = verify_corpus(self.root)
        template = make_template(chunks, binding, load_queries(self.root/"corpus/relevance_queries.json"), "R01")
        left, right = deepcopy(template), deepcopy(template)
        right["annotator_code"] = "R02"
        for value in (left, right):
            value["records"][0].update({"decision": "JUDGED", "grade": 2})
            value["records"][1].update({"decision": "JUDGED", "grade": 1})
            value["records"][2].update({"decision": "UNJUDGEABLE", "grade": None})
        right["records"][1]["grade"] = 0
        report = compare_judgments(left, right, template)
        self.assertEqual(report["paired_graded"], 2)
        self.assertEqual(report["grade_agreement_fraction"], .5)
        self.assertEqual(report["unjudgeable_left"], 1)
        self.assertEqual(len(report["disagreements"]), 1)
        self.assertEqual(report["retrieval_accuracy"], "NOT_EVALUATED")
        with self.assertRaises(RetrievalError): compare_judgments(left, left, template)

    def test_human_pool_does_not_depend_on_contexts_or_original_input_order(self):
        chunks, binding = verify_corpus(self.root)
        queries = load_queries(self.root/"corpus/relevance_queries.json")
        a = make_template(chunks, binding, queries, "R01")
        b = make_template(list(reversed(chunks)), binding, queries, "R01")
        self.assertEqual(a, b)
        self.assertEqual({(r["query_id"], r["chunk_id"]) for r in a["records"]},
                         {(q["query_id"], c["chunk_id"]) for q in queries["queries"] for c in chunks})

    def test_human_query_format_invalid_json_duplicate_and_schema(self):
        path = self.root/"corpus/relevance_queries.json"
        original = path.read_bytes()
        for data in (b"[", b"null", b'{"schema_version":1,"schema_version":1}'):
            path.write_bytes(data)
            with self.assertRaises(RetrievalError): load_queries(path)
        value = json.loads(original)
        value["queries"].append(deepcopy(value["queries"][0]))
        path.write_text(json.dumps(value))
        with self.assertRaises(RetrievalError): load_queries(path)
