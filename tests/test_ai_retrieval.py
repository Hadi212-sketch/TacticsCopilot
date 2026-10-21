"""Independent synthetic ranking examples and fail-closed local provenance tests."""

from contextlib import ExitStack
from copy import deepcopy
import json
import math
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_ai_local_corpus import xml_fixture
from tacticscopilot.ai.corpus_manifest import load_manifest
from tacticscopilot.ai.document_ingestion import REVIEWED
from tacticscopilot.ai.local_corpus import process_source
from tacticscopilot.ai.retrieval_index import (
    LexicalEngine, LiteratureIndex, MODES, RetrievalConfig, RetrievalError,
    SOURCE_IDS, build_index, load_index, search_literature, tokenize, verify_corpus,
)
from tacticscopilot.ai.retrieval_evaluation import evaluate_synthetic, ranking_metrics

ROOT = Path(__file__).resolve().parents[1]
NETWORK = ("socket.socket", "socket.create_connection", "socket.getaddrinfo", "urllib.request.urlopen",
           "http.client.HTTPConnection.connect", "http.client.HTTPSConnection.connect",
           "tacticscopilot.ai.document_ingestion.download")


class OfflineTests(unittest.TestCase):
    def setUp(self):
        self.guards = ExitStack()
        self.addCleanup(self.guards.close)
        for target in NETWORK:
            self.guards.enter_context(patch(target, side_effect=AssertionError("network forbidden")))


class RankingTests(OfflineTests):
    def test_tokenizer_unicode_policy(self):
        self.assertEqual(tokenize("CAFÉ Cafe\u0301 12.50 α_β loss-of-ball"),
                         ["café", "café", "12", "50", "α", "β", "loss", "of", "ball"])

    def test_bm25_hand_worked_equal_lengths(self):
        engine = LexicalEngine({"a": "ball ball goal", "b": "ball line line", "c": "space space space"})
        self.assertEqual(engine.df, {"ball": 2, "goal": 1, "line": 1, "space": 1})
        self.assertEqual(engine.postings["ball"], {"a": 2, "b": 1})
        self.assertEqual(engine.avgdl, 3)
        rows = engine.rank("ball", "BM25")
        self.assertEqual([r["chunk_id"] for r in rows], ["a", "b"])
        self.assertAlmostEqual(rows[0]["score"], math.log(1.6) * 4.4 / 3.2)
        self.assertAlmostEqual(rows[1]["score"], math.log(1.6))

    def test_bm25_length_normalization_independent(self):
        engine = LexicalEngine({"short": "ball", "long": "ball line line"})
        rows = engine.rank("ball", "BM25")
        self.assertEqual(rows[0]["chunk_id"], "short")
        self.assertAlmostEqual(rows[0]["score"], math.log(1.2) * 2.2 / 1.75)

    def test_bm25_binary_query_frequency(self):
        engine = LexicalEngine({"a": "ball ball", "b": "line"})
        self.assertEqual(engine.rank("ball ball", "BM25"), engine.rank("ball", "BM25"))

    def test_tfidf_hand_worked_weights_cosine(self):
        engine = LexicalEngine({"a": "ball ball goal", "b": "ball line"})
        rare = math.log(1.5) + 1
        self.assertAlmostEqual(engine.idf["ball"], 1)
        self.assertAlmostEqual(engine.idf["goal"], rare)
        rows = engine.rank("ball", "TFIDF_LEXICAL_VECTOR")
        self.assertEqual(rows[0]["chunk_id"], "a")
        self.assertAlmostEqual(rows[0]["score"], 2 / math.sqrt(4 + rare**2))
        self.assertAlmostEqual(rows[1]["score"], 1 / math.sqrt(1 + rare**2))

    def test_vector_unit_norm_and_identical_direction(self):
        engine = LexicalEngine({"a": "ball goal", "b": "ball goal ball goal", "z": ""})
        for key in ("a", "b"):
            self.assertAlmostEqual(sum(v*v for v in engine.vectors[key].values()), 1)
        self.assertEqual(engine.vectors["z"], {})
        self.assertAlmostEqual(engine.rank("ball goal", "TFIDF_LEXICAL_VECTOR")[0]["score"], 1)

    def test_empty_corpus_queries_and_oov(self):
        for docs in ({}, {"a": ""}, {"a": "ball"}):
            for mode in MODES:
                for query in ("", " !!! ", "quasar"):
                    self.assertEqual(LexicalEngine(docs).rank(query, mode), [])

    def test_rrf_hand_worked_and_component_ranks(self):
        engine = LexicalEngine({"b": "ball", "a": "ball", "z": "line"})
        rows = engine.rank("ball", "HYBRID")
        self.assertEqual([r["chunk_id"] for r in rows], ["a", "b"])
        self.assertAlmostEqual(rows[0]["score"], 2/61)
        self.assertAlmostEqual(rows[1]["score"], 2/62)
        self.assertEqual(rows[0]["components"]["BM25"]["rank"], 1)

    def test_rrf_disagreeing_components_and_fusion_tie(self):
        engine = LexicalEngine({"a": "ball "*30 + "line "*60, "b": "ball rare"})
        self.assertEqual(engine.rank("ball", "BM25")[0]["chunk_id"], "a")
        self.assertEqual(engine.rank("ball", "TFIDF_LEXICAL_VECTOR")[0]["chunk_id"], "b")
        rows = engine.rank("ball", "HYBRID")
        self.assertEqual([r["chunk_id"] for r in rows], ["a", "b"])
        self.assertAlmostEqual(rows[0]["score"], 1/61+1/62)
        self.assertEqual(rows[0]["score"], rows[1]["score"])

    def test_tie_order_and_input_order_independence(self):
        for mode in MODES:
            self.assertEqual(LexicalEngine({"b": "ball", "a": "ball"}).rank("ball", mode),
                             LexicalEngine({"a": "ball", "b": "ball"}).rank("ball", mode))

    def test_filter_uses_global_statistics_and_reranks_candidates(self):
        engine = LexicalEngine({"a": "ball", "b": "ball line"})
        rows = engine.rank("ball", "BM25", candidates={"b"})
        self.assertEqual(rows[0]["chunk_id"], "b")
        self.assertEqual(rows[0]["rank"], 1)
        self.assertEqual(rows[0]["components"]["BM25"]["rank"], 1)
        self.assertEqual(rows[0]["score"], next(r["score"] for r in engine.rank("ball", "BM25") if r["chunk_id"] == "b"))

    def test_invalid_query_mode_configuration(self):
        engine = LexicalEngine({"a": "ball"})
        for query in (None, 5, "x"*2001, "ball\x00"):
            with self.assertRaises(RetrievalError): engine.rank(query, "BM25")
        with self.assertRaises(RetrievalError): engine.rank("ball", "HYBRID_RERANKED")
        for args in ({"k1": 0}, {"b": 1.01}, {"rrf_k": float("nan")}, {"k1": True}):
            with self.assertRaises(RetrievalError): RetrievalConfig(**args)

    def test_metrics_multiple_relevant_and_graded_ideal(self):
        row = ranking_metrics(["bad", "a", "b"], {"a": 2, "b": 1, "c": 1}, 3)
        self.assertEqual(row["precision_at_k"], 2/3)
        self.assertEqual(row["recall_at_k"], 2/3)
        self.assertEqual(row["reciprocal_rank"], .5)
        self.assertAlmostEqual(row["ndcg_at_k"], (3/math.log2(3)+.5)/(3+1/math.log2(3)+.5))

    def test_short_ranking_precision_denominator_and_full_rr(self):
        self.assertEqual(ranking_metrics(["a"], {"a": 1}, 3)["precision_at_k"], 1/3)
        self.assertEqual(ranking_metrics(["bad", "a"], {"a": 1}, 1)["reciprocal_rank"], .5)
        self.assertEqual(ranking_metrics(["bad", "a"], {"a": 1}, 1)["recall_at_k"], 0)

    def test_zero_relevance_and_empty_rankings(self):
        self.assertTrue(all(v == 0 for v in ranking_metrics(["a"], {}, 3).values()))
        self.assertTrue(all(v == 0 for v in ranking_metrics([], {"a": 1}, 3).values()))

    def test_invalid_metric_inputs(self):
        for ranking, labels, k in ((["a", "a"], {}, 1), ([], {}, True), ([], {"a": -1}, 2), ([], {"a": 1.5}, 2)):
            with self.assertRaises(RetrievalError): ranking_metrics(ranking, labels, k)

    def test_synthetic_labels_fixed_across_modes_and_repeated_rankings(self):
        fixture = json.loads((ROOT/"tests/fixtures/synthetic_retrieval.json").read_text())
        before = deepcopy(fixture)
        a, b = evaluate_synthetic(fixture), evaluate_synthetic(fixture)
        self.assertEqual(fixture, before)
        for mode in MODES:
            self.assertEqual(a["conditions"][mode]["queries"], 8)
            self.assertEqual([r["ranking"] for r in a["conditions"][mode]["per_query"]],
                             [r["ranking"] for r in b["conditions"][mode]["per_query"]])
            self.assertEqual(a["conditions"][mode]["no_match_count"], 1)
            self.assertEqual(a["conditions"][mode]["zero_relevance_false_matches"], 1)

    def test_offline_guards_active(self):
        with self.assertRaisesRegex(AssertionError, "network forbidden"): socket.socket()

    def test_fresh_imports_have_no_network_behavior(self):
        script = """
import socket, urllib.request, http.client
def blocked(*args, **kwargs): raise AssertionError('network forbidden')
socket.socket = socket.getaddrinfo = socket.create_connection = blocked
urllib.request.urlopen = http.client.HTTPConnection.connect = http.client.HTTPSConnection.connect = blocked
from tacticscopilot.ai import retrieval_index, retrieval_evaluation
print('PASS')
"""
        result = subprocess.run([sys.executable, "-c", script], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "PASS")


class CorpusRetrievalTests(OfflineTests):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.base = Path(cls.temporary.name)/"base"
        cls.base.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=cls.base, check=True, capture_output=True)
        (cls.base/".gitignore").write_text("/.local_corpus/\n")
        (cls.base/"corpus").mkdir()
        manifest_path = cls.base/"corpus/literature_manifest.json"
        manifest_path.write_bytes((ROOT/"corpus/literature_manifest.json").read_bytes())
        manifest = load_manifest(manifest_path)
        audit = json.loads((ROOT/"corpus/local_ingestion_audit.json").read_text())
        rows = [{"source_id": "bauer2021-counterpressing", "status": "SKIPPED", "reason": "HTTP_406"}]
        with ExitStack() as guards:
            for target in NETWORK:
                guards.enter_context(patch(target, side_effect=AssertionError("network forbidden")))
            for sid in SOURCE_IDS:
                source = next(s for s in manifest["sources"] if s["source_id"] == sid)
                raw = xml_fixture(source)
                with patch("tacticscopilot.ai.document_ingestion.download", return_value=(raw, {
                    "resolved_url": REVIEWED[sid]["url"], "content_type": "application/xml",
                    "retrieved_at_utc": "2026-10-21T00:00:00+00:00", "byte_count": len(raw)})):
                    rows.append(process_source(sid, manifest_path, cls.base, allow_network=True))
        audit["results"] = rows
        (cls.base/"corpus/local_ingestion_audit.json").write_text(json.dumps(audit), encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def setUp(self):
        super().setUp()
        directory = self.guards.enter_context(tempfile.TemporaryDirectory())
        self.root = Path(directory)/"repo"
        shutil.copytree(self.base, self.root)

    def mutate(self, path, change):
        data = json.loads(path.read_text(encoding="utf-8"))
        change(data)
        path.write_text(json.dumps(data), encoding="utf-8")

    def derived(self, name):
        return next((self.root/".local_corpus/sources"/SOURCE_IDS[0]/"derived").glob("*/"+name))

    def test_all_sources_and_counts_reconcile_without_network(self):
        chunks, binding = verify_corpus(self.root)
        self.assertEqual({c["source_id"] for c in chunks}, set(SOURCE_IDS))
        self.assertEqual(len(chunks), 8)  # four synthetic sources, two known section chunks each
        self.assertEqual(binding["bauer"]["reason"], "HTTP_406")
        self.assertEqual(len(binding["metadata_only_source_ids"]), 5)

    def test_build_load_and_repeat_search_and_safe_serialization(self):
        index = build_index(self.root)
        loaded = load_index(self.root, index.index_id)
        for mode in MODES:
            a = search_literature("observations", mode, 3, index=index)
            self.assertEqual(a, loaded.search_literature("observations", mode, 3))
            self.assertEqual(a["status"], "MATCH")
            out = json.dumps(a)
            self.assertNotIn("Synthetic paragraph", out)
            self.assertNotIn("Synthetic fixture notice", out)
            self.assertNotIn('"text":', out)
            self.assertNotIn("Known heading", out)

    def test_provenance_and_rights_envelope_preserved(self):
        chunks, _ = verify_corpus(self.root)
        result = build_index(self.root).search_literature("observations")["results"][0]
        original = next(c for c in chunks if c["chunk_id"] == result["chunk_id"])
        for key in ("locators", "text_sha256", "rights", "normalized_document_sha256", "document_exclusions_sha256"):
            self.assertEqual(result[key], original["source"]["rights"] if key == "rights" else original[key])
        self.assertEqual(result["status"], "REVIEW_REQUIRED")
        self.assertEqual(result["rights"]["local_text_processing"], "CONDITIONAL")
        self.assertEqual(result["source_limitations"], original["source"]["limitations"])
        self.assertEqual(result["source_extraction_warnings"], original["source"]["extraction"]["warnings"])
        self.assertEqual(result["external_ai_transmission"], "NOT_AUTHORIZED")
        self.assertTrue(set(original["warnings"]).issubset(result["warnings"]))

    def test_local_accessor_returns_exact_span_and_rechecks(self):
        index = build_index(self.root)
        hit = index.search_literature("observations")["results"][0]
        chunks, _ = verify_corpus(self.root)
        self.assertEqual(index.resolve_local_text(hit["chunk_id"]), next(c["text"] for c in chunks if c["chunk_id"] == hit["chunk_id"]))
        with self.assertRaises(RetrievalError): index.resolve_local_text("invented")
        self.derived("normalized.txt").write_text("corrupted")
        with self.assertRaises(RetrievalError): index.resolve_local_text(hit["chunk_id"])

    def test_original_corruption_blocks_existing_search(self):
        index = build_index(self.root)
        path = next((self.root/".local_corpus/sources"/SOURCE_IDS[0]/"originals").glob("*.xml"))
        path.write_bytes(path.read_bytes()+b" ")
        self.assertEqual(index.search_literature("observations")["status"], "UNAVAILABLE")

    def test_document_and_exclusion_ledger_tampering(self):
        for key, value in (("excluded", []), ("status", "VERIFIED"), ("extractor_config_sha256", "0"*64), ("sections", [])):
            with self.subTest(key=key):
                path = self.derived("document.json")
                before = path.read_bytes()
                # Default synthetic document has no omissions; inject an invented omission instead.
                self.mutate(path, lambda d: d.update({key: [{"reason": "invented"}] if key == "excluded" else value}))
                with self.assertRaises(RetrievalError): verify_corpus(self.root)
                path.write_bytes(before)

    def test_chunk_hash_offsets_locators_and_status_tampering(self):
        path = self.derived("chunks.json")
        before = path.read_bytes()
        for key, value in (("text_sha256", "0"*64), ("start", 1), ("locators", []), ("status", "VERIFIED"),
                           ("warnings", []), ("document_exclusions_sha256", "0"*64), ("chunker_config_sha256", "0"*64)):
            with self.subTest(key=key):
                self.mutate(path, lambda d: d[0].update({key: value}))
                with self.assertRaises(RetrievalError): verify_corpus(self.root)
                path.write_bytes(before)

    def test_mixed_source_version_duplicate_and_missing_chunk(self):
        path = self.derived("chunks.json")
        before = path.read_bytes()
        for change in (lambda d: d[0].update({"source_id": SOURCE_IDS[1]}), lambda d: d.append(deepcopy(d[0])), lambda d: d.pop()):
            change_data = json.loads(before)
            change(change_data)
            path.write_text(json.dumps(change_data), encoding="utf-8")
            with self.assertRaises(RetrievalError): verify_corpus(self.root)
        path.write_bytes(before)

    def test_missing_and_malformed_artifacts_fail_closed(self):
        path = self.derived("chunks.json")
        before = path.read_bytes()
        for content in (b"[", b"null", b"[]", b'{"x":1,"x":2}', b"NaN"):
            path.write_bytes(content)
            with self.assertRaises(RetrievalError): verify_corpus(self.root)
        path.unlink()
        with self.assertRaises(RetrievalError): verify_corpus(self.root)
        path.write_bytes(before)

    def test_manifest_rights_and_fingerprint_drift(self):
        path = self.root/"corpus/literature_manifest.json"
        self.mutate(path, lambda m: next(s for s in m["sources"] if s["source_id"] == SOURCE_IDS[0])["rights"].update({"local_text_processing": "UNKNOWN"}))
        with self.assertRaises(RetrievalError): verify_corpus(self.root)

    def test_receipt_version_and_manifest_bytes_fail_closed(self):
        path = self.root/".local_corpus/sources"/SOURCE_IDS[0]/"receipt.json"
        self.mutate(path, lambda d: d.update({"acquisition_version": "unknown"}))
        with self.assertRaises(RetrievalError): verify_corpus(self.root)

    def test_changed_manifest_bytes_invalidate_existing_index(self):
        index = build_index(self.root)
        path = self.root/"corpus/literature_manifest.json"
        path.write_bytes(path.read_bytes()+b"\n")
        self.assertEqual(index.search_literature("observations")["status"], "UNAVAILABLE")

    def test_only_audited_sources_reach_acquisition(self):
        from tacticscopilot.ai.document_ingestion import acquire
        with patch("tacticscopilot.ai.retrieval_index.acquire", wraps=acquire) as cache:
            verify_corpus(self.root)
        self.assertEqual([c.args[0] for c in cache.call_args_list], list(SOURCE_IDS))
        self.assertTrue(all(c.kwargs["allow_network"] is False for c in cache.call_args_list))

    def test_audit_hashes_counts_and_bauer_cannot_be_changed(self):
        path = self.root/"corpus/local_ingestion_audit.json"
        before = path.read_bytes()
        for change in (lambda d: d["results"][1].update({"normalized_document_sha256": "0"*64}),
                       lambda d: d["results"][1]["counts"].update({"chunks": 99}),
                       lambda d: d["results"][0].update({"reason": "ignored"})):
            self.mutate(path, change)
            with self.assertRaises(RetrievalError): verify_corpus(self.root)
            path.write_bytes(before)

    def test_no_match_and_source_scoping_and_limits(self):
        index = build_index(self.root)
        for query in ("", "quasar spectroscopy", "!!!"):
            self.assertEqual(index.search_literature(query)["status"], "NO_MATCH")
        response = index.search_literature("observations", top_k=1, source_ids=[SOURCE_IDS[2]])
        self.assertEqual(len(response["results"]), 1)
        self.assertEqual(response["results"][0]["source_id"], SOURCE_IDS[2])
        for limit in (0, True, 101, 2.5):
            with self.assertRaises(RetrievalError): index.search_literature("x", top_k=limit)
        for source_ids in ([], "x", ["bauer2021-counterpressing"], [SOURCE_IDS[0]]*2):
            with self.assertRaises(RetrievalError): index.search_literature("x", source_ids=source_ids)

    def test_immutable_cache_and_configuration_invalidation(self):
        a = build_index(self.root)
        self.assertEqual(a.index_id, build_index(self.root).index_id)
        b = build_index(self.root, RetrievalConfig(k1=1.5))
        self.assertNotEqual(a.index_id, b.index_id)
        with self.assertRaises(RetrievalError): load_index(self.root, a.index_id, RetrievalConfig(k1=1.5))
        path = self.root/".local_corpus/indices"/a.index_id/"index.json"
        self.mutate(path, lambda d: d["statistics"]["document_lengths"].clear())
        with self.assertRaises(RetrievalError): load_index(self.root, a.index_id)
        self.assertEqual(a.search_literature("observations")["status"], "UNAVAILABLE")

    def test_content_stays_ignored_and_old_derivatives_untouched(self):
        old = self.root/".local_corpus/sources"/SOURCE_IDS[0]/"derived/older/chunks.json"
        old.parent.mkdir()
        old.write_bytes(b"historical not parsed")
        build_index(self.root)
        self.assertEqual(old.read_bytes(), b"historical not parsed")
        self.assertEqual(subprocess.check_output(["git", "ls-files", "--", ".local_corpus"], cwd=self.root), b"")
        files = subprocess.check_output(["git", "ls-files", "--others", "--exclude-standard"], cwd=self.root).decode()
        self.assertNotIn("index.json", files)
        self.assertNotIn("chunks.json", files)
        for sid in set(REVIEWED)-set(SOURCE_IDS):
            self.assertFalse((self.root/".local_corpus/sources"/sid).exists())


if __name__ == "__main__":
    unittest.main()
