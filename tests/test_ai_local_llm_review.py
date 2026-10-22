"""Source-free review-integrity fixtures. No human grades or inference are real."""
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import test_ai_local_llm as support
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.local_llm_context import produce_record, validate_record
from tacticscopilot.ai.local_llm_pilot import RUBRIC, review_template, validate_review
from tacticscopilot.ai.local_llm_review import diagnose_record, persist_review, prepare_packet, submit_review
from tacticscopilot.ai.retrieval_index import RetrievalError


def fixture(outcome="GENERATED_REVIEW_REQUIRED", context=None, quote=None):
    chunk = support.example()
    chunk["identity"] = {"edition": "INVENTED_OFFLINE_FIXTURE"}
    fake = support.FakeLocal()
    original = fake.generate
    def generate(request, config):
        if outcome == "UNAVAILABLE":
            raise RetrievalError("SYNTHETIC_UNAVAILABLE")
        response = original(request, config)
        value = json.loads(response["message"]["content"])
        if context is not None:
            value["context"] = context
        elif outcome == "REJECTED":
            value["context"] = "This passage discusses nearby support after possession loss in 2020."
        if quote is not None:
            value["support_quotes"] = [quote]
        response["message"]["content"] = json.dumps(value)
        return response
    fake.generate = generate
    record = produce_record(chunk, fake, scope=support.SCOPE)
    selection = {"selection_id": "synthetic-selection", "selected": [{"chunk_id": chunk["chunk_id"],
        "source_id": chunk["source_id"], "locators": chunk["locators"]}]}
    return chunk, record, selection


def scored(outcome="GENERATED_REVIEW_REQUIRED", decision="ACCEPT", grade="PASS"):
    c, r, s = fixture(outcome)
    t = review_template(s, [r], "HR01")
    t["records"][0]["criteria"] = {key: grade for key in RUBRIC}
    t["records"][0]["decision"] = decision
    return c, r, s, t


class ReviewIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.guards = ExitStack()
        self.addCleanup(self.guards.close)
        for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo", "urllib.request.urlopen",
                       "http.client.HTTPConnection.connect", "http.client.HTTPSConnection.connect",
                       "tacticscopilot.ai.document_ingestion.download", "tacticscopilot.ai.local_llm_context.LocalOllama"):
            self.guards.enter_context(patch(target, side_effect=AssertionError("network/model forbidden")))

    def store(self):
        folder = self.guards.enter_context(tempfile.TemporaryDirectory())
        root = Path(folder)
        subprocess.run(["git", "init", "-q"], cwd=root, capture_output=True, check=True)
        (root/".gitignore").write_text("/.local_corpus/\n")
        return LocalCorpusStore(root)

    def test_rejected_cannot_be_accepted_even_all_pass(self):
        _, r, s, t = scored("REJECTED")
        with self.assertRaises(RetrievalError): validate_review(t, s, [r])

    def test_unavailable_cannot_be_accepted_even_all_pass(self):
        _, r, s, t = scored("UNAVAILABLE")
        with self.assertRaises(RetrievalError): validate_review(t, s, [r])

    def test_accept_with_any_fail_rejected(self):
        for criterion in RUBRIC:
            _, r, s, t = scored(); t["records"][0]["criteria"][criterion] = "FAIL"
            with self.assertRaises(RetrievalError): validate_review(t, s, [r])

    def test_accept_with_any_uncertain_rejected(self):
        for criterion in RUBRIC:
            _, r, s, t = scored(); t["records"][0]["criteria"][criterion] = "UNCERTAIN"
            with self.assertRaises(RetrievalError): validate_review(t, s, [r])

    def test_accept_with_any_unjudged_rejected(self):
        for criterion in RUBRIC:
            _, r, s, t = scored(); t["records"][0]["criteria"][criterion] = "UNJUDGED"
            with self.assertRaises(RetrievalError): validate_review(t, s, [r])

    def test_valid_fully_scored_guard_pass_acceptance(self):
        c, r, s, t = scored(); before = deepcopy(r)
        validate_review(t, s, [r]); validate_record(r, c)
        self.assertEqual(r, before)
        self.assertEqual(r["scientific_status"], "REVIEW_REQUIRED")
        self.assertEqual(r["human_review"], "PENDING")

    def test_pending_partial_or_fully_scored_is_not_completed(self):
        store = self.store()
        for grade in ("UNJUDGED", "PASS", "FAIL", "UNCERTAIN"):
            _, r, s, t = scored(decision="PENDING", grade=grade)
            validate_review(t, s, [r])
            result = persist_review(store, s, [r], t, human_confirmation=True)
            self.assertEqual(result["completed_decisions"], 0)

    def test_reject_and_revise_require_all_scored(self):
        for decision in ("REJECT", "REVISE"):
            for outcome in ("GENERATED_REVIEW_REQUIRED", "REJECTED", "UNAVAILABLE"):
                for grade in ("PASS", "FAIL", "UNCERTAIN"):
                    _, r, s, t = scored(outcome, decision, grade); validate_review(t, s, [r])
                _, r, s, t = scored(outcome, decision, "UNJUDGED")
                with self.assertRaises(RetrievalError): validate_review(t, s, [r])

    def test_source_chunk_output_and_record_substitution(self):
        for key in ("source_id", "chunk_id", "output_sha256", "generation_record_id", "generation_outcome"):
            _, r, s, t = scored(); t["records"][0][key] = "SUBSTITUTED"
            with self.assertRaises(RetrievalError): validate_review(t, s, [r])

    def test_source_mismatch_in_original_selection(self):
        _, r, s, t = scored(); s["selected"][0]["source_id"] = "different-source"
        with self.assertRaises(RetrievalError): validate_review(t, s, [r])

    def test_duplicate_review_and_duplicate_original_records(self):
        _, r, s, t = scored(); t["records"].append(deepcopy(t["records"][0]))
        with self.assertRaises(RetrievalError): validate_review(t, s, [r])
        s["selected"] *= 2
        with self.assertRaises(RetrievalError): review_template(s, [r, r], "HR01")

    def test_changed_original_record_hash_detected(self):
        _, r, s, t = scored(); r["output_sha256"] = "f"*64
        with self.assertRaises(RetrievalError): validate_review(t, s, [r])

    def test_inconsistent_guard_pass_record_detected(self):
        _, r, s, t = scored(); r["validation_errors"] = ["SYNTHETIC_FAILURE"]
        support.resign(r)
        with self.assertRaises(RetrievalError): validate_review(t, s, [r])

    def test_unknown_generation_outcome_detected(self):
        _, r, s, t = scored(); r["outcome"] = "VERIFIED"; support.resign(r)
        with self.assertRaises(RetrievalError): validate_review(t, s, [r])

    def test_no_silent_human_submission(self):
        _, r, s, t = scored()
        with self.assertRaises(RetrievalError): persist_review(self.store(), s, [r], t)

    def test_immutable_submission_and_new_revision(self):
        store = self.store(); c, r, s, t = scored(); before = deepcopy(r)
        first = persist_review(store, s, [r], t, human_confirmation=True)
        raw = store.path(first["relative_path"]).read_bytes()
        self.assertEqual(first, persist_review(store, s, [r], t, human_confirmation=True))
        t["records"][0]["decision"] = "REVISE"
        second = persist_review(store, s, [r], t, human_confirmation=True)
        self.assertNotEqual(first["review_id"], second["review_id"])
        self.assertEqual(store.path(first["relative_path"]).read_bytes(), raw)
        self.assertEqual(r, before); validate_record(r, c)

    def test_override_candidate_separate_and_never_accepted(self):
        store = self.store(); _, r, s, t = scored("REJECTED", "REVISE"); before = deepcopy(r)
        result = persist_review(store, s, [r], t, human_confirmation=True, request_override_candidates=True)
        self.assertEqual(result["override_candidates"], 1)
        self.assertEqual(result["automatic_promotions"], 0)
        candidate = next(store.root.rglob("override_candidates/*.json"))
        value = json.loads(candidate.read_text())
        self.assertEqual(value["candidates"][0]["status"], "OVERRIDE_CANDIDATE_NOT_ACCEPTED")
        self.assertEqual(value["candidates"][0]["generation_outcome"], "REJECTED")
        self.assertEqual(r, before)

    def test_no_automatic_override_candidate(self):
        store = self.store(); _, r, s, t = scored("REJECTED", "REVISE")
        result = persist_review(store, s, [r], t, human_confirmation=True)
        self.assertEqual(result["override_candidates"], 0)
        self.assertFalse(list(store.root.rglob("override_candidates/*.json")))

    def test_override_requires_rejected_fully_passing_revise(self):
        for outcome, decision, grade in (("UNAVAILABLE", "REVISE", "PASS"),
                                         ("REJECTED", "REJECT", "PASS"), ("REJECTED", "REVISE", "UNCERTAIN")):
            _, r, s, t = scored(outcome, decision, grade)
            with self.assertRaises(RetrievalError):
                persist_review(self.store(), s, [r], t, human_confirmation=True, request_override_candidates=True)

    def test_numeric_mechanical_trigger_is_not_semantic_grade(self):
        c, r, _ = fixture("REJECTED"); row = diagnose_record(r, c)
        self.assertTrue(row["pattern_flags"]["NUMERIC_CHARACTER"])
        self.assertEqual(row["guard_codes"], ["CITATION_LOCATOR_OR_NUMERIC_ASSERTION"])
        self.assertEqual(row["semantic_contradiction_assessment"], "NOT_EVALUATED")

    def test_combined_flags_disaggregate_length_ascii_controls_and_membership(self):
        text = "This passage discusses nearby support after possession loss. "*12 + "\n\u00e9 "
        c, r, _ = fixture(context=text, quote="An invented quotation not in the original.")
        row = diagnose_record(r, c)
        self.assertEqual(row["context_words"], 97)
        for key in ("CONTEXT_ABOVE_500_CHARS", "CONTEXT_ABOVE_85_WORDS", "CONTEXT_CONTROL_CHARACTERS",
                    "CONTEXT_NON_ASCII_CHARACTERS", "CONTEXT_SURROUNDING_WHITESPACE", "QUOTE_NOT_MEMBER_OF_CHUNK"):
            self.assertTrue(row["flags"][key])
        self.assertEqual(row["guard_codes"], ["CONTEXT_LENGTH_OR_CHARACTERS", "SUPPORT_QUOTE_NOT_EXACT_SOURCE_SPAN"])
        self.assertTrue(row["overlapping_guard_reasons"])

    def test_quote_too_short_does_not_mean_nonmembership(self):
        c, r, _ = fixture(quote="Nearby")
        row = diagnose_record(r, c)
        self.assertTrue(row["flags"]["QUOTE_LENGTH_OUT_OF_RANGE"])
        self.assertFalse(row["flags"]["QUOTE_NOT_MEMBER_OF_CHUNK"])

    def test_character_failure_does_not_imply_excess_length(self):
        c, r, _ = fixture(context="This passage discusses nearby support after possession loss.\n")
        row = diagnose_record(r, c)
        self.assertTrue(row["flags"]["CONTEXT_CONTROL_CHARACTERS"])
        self.assertFalse(row["flags"]["CONTEXT_ABOVE_500_CHARS"])

    def test_valid_structure_and_guard_passing_still_not_verified(self):
        c, r, _ = fixture(); row = diagnose_record(r, c)
        self.assertTrue(row["json_parse_valid"]); self.assertTrue(row["output_structure_valid"])
        self.assertFalse(any(row["flags"].values()))
        self.assertEqual(row["human_context_faithfulness"], "NOT_EVALUATED")

    def test_unavailable_diagnosis_no_fabricated_context(self):
        c, r, _ = fixture("UNAVAILABLE"); row = diagnose_record(r, c)
        self.assertFalse(row["json_parse_valid"])
        self.assertIsNone(row["context_sha256"])
        self.assertEqual(row["guard_codes"], ["LOCAL_INFERENCE_UNAVAILABLE"])

    def test_malformed_json_diagnosis(self):
        c = support.example(); fake = support.FakeLocal()
        fake.generate = lambda *args: {"message": {"content": "not JSON"}}
        r = produce_record(c, fake, scope=support.SCOPE)
        row = diagnose_record(r, c)
        self.assertFalse(row["json_parse_valid"])
        self.assertIn("OUTPUT_SCHEMA_OR_INPUT_ID", row["guard_codes"])

    def test_oversized_json_guard_does_not_become_other_rule_failure(self):
        c, r, _ = fixture(context="This passage concerns an invented exercise. "*110)
        row = diagnose_record(r, c)
        self.assertTrue(row["json_parse_valid"])
        self.assertFalse(row["raw_response_within_guard_size"])
        self.assertEqual(row["guard_codes"], ["OUTPUT_SCHEMA_OR_INPUT_ID"])

    def test_no_source_context_or_quote_in_diagnostics_or_stdout(self):
        c, r, _ = fixture("REJECTED"); stream = io.StringIO()
        with redirect_stdout(stream), redirect_stderr(stream): row = diagnose_record(r, c)
        self.assertEqual(stream.getvalue(), "")
        serialized = json.dumps(row)
        self.assertNotIn(c["text"], serialized)
        self.assertNotIn(r["output"]["context"], serialized)
        self.assertNotIn(r["output"]["support_quotes"][0], serialized)

    def test_private_packet_blank_ignored_and_idempotent(self):
        store = self.store(); c, r, s = fixture()
        audit = {"selection": s}; stream = io.StringIO()
        with patch("tacticscopilot.ai.local_llm_review._frozen", return_value=(store, audit, [c], [r])):
            with redirect_stdout(stream), redirect_stderr(stream): summary = prepare_packet(store.repository_root)
            self.assertEqual(summary, prepare_packet(store.repository_root))
        self.assertEqual(stream.getvalue(), "")
        packet = json.loads(store.path(summary["packet_relative_path"]).read_text())
        self.assertEqual(packet["entries"][0]["original_retained_chunk"], c["text"])
        self.assertEqual(packet["entries"][0]["blank_human_review"]["decision"], "PENDING")
        self.assertNotIn(c["text"], json.dumps(summary))
        self.assertFalse(subprocess.check_output(["git", "ls-files", "--", ".local_corpus"], cwd=store.repository_root))

    def test_draft_path_and_annotator_guards(self):
        store = self.store(); c, r, s = fixture(); audit = {"selection": s}
        with patch("tacticscopilot.ai.local_llm_review._frozen", return_value=(store, audit, [c], [r])):
            for path in ("https://bad.test", "../packet.json", "/absolute.json", "other/drafts/HR01.json"):
                with self.assertRaises(RetrievalError): submit_review(store.repository_root, path, human_confirmation=True)

    def test_network_and_model_guards_active(self):
        import socket
        from tacticscopilot.ai.local_llm_context import LocalOllama
        with self.assertRaises(AssertionError): socket.socket()
        with self.assertRaises(AssertionError): LocalOllama("unused")


if __name__ == "__main__":
    unittest.main()
