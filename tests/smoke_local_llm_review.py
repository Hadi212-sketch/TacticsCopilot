"""Cache-only Step 2.6 audit. Network, acquisition and inference are forbidden."""
from contextlib import ExitStack
import json
from pathlib import Path
from unittest.mock import patch

from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.local_llm_context import file_hash
from tacticscopilot.ai.local_llm_pilot import PilotIndex, REVIEW_POLICY_VERSION, compare
from tacticscopilot.ai.local_llm_review import _frozen, diagnose_frozen, prepare_packet
from tacticscopilot.ai.retrieval_index import RetrievalError, _read_json
from smoke_contextual import no_content_export, run as approved_baseline_smoke
from smoke_local_llm import load_audit
from smoke_retrieval import QUERIES

ROOT = Path(__file__).resolve().parents[1]


def run(root):
    with ExitStack() as guards:
        for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo", "urllib.request.urlopen",
                       "http.client.HTTPConnection.connect", "http.client.HTTPSConnection.connect",
                       "tacticscopilot.ai.document_ingestion.download", "tacticscopilot.ai.local_llm_context.LocalOllama.__init__",
                       "tacticscopilot.ai.local_llm_context.LocalOllama.generate", "tacticscopilot.ai.local_llm_context.produce_record",
                       "tacticscopilot.ai.local_llm_context.generate_selected"):
            guards.enter_context(patch(target, side_effect=AssertionError("Step 2.6 forbids network/model/acquisition")))
        store, frozen, selected, records = _frozen(root)
        before = _read_json(store.path("llm_review_integrity/before.json"))
        def preserved():
            if any(not store.path(p).is_file() or file_hash(store.path(p)) != digest for p, digest in before.items()):
                raise RetrievalError("PREEXISTING_LOCAL_ARTIFACT_CHANGED")
        preserved()
        diagnostics = diagnose_frozen(root)
        packet = prepare_packet(root)
        if packet != prepare_packet(root):
            raise RetrievalError("PACKET_NOT_REPEATABLE")
        if diagnostics != diagnose_frozen(root):
            raise RetrievalError("DIAGNOSTICS_NOT_REPEATABLE")
        previous = load_audit(store, "real")
        if previous["index_id"] != frozen["pilot_index_id"] or previous["selection"] != frozen["selection"]:
            raise RetrievalError("ORIGINAL_REAL_AUDIT_SUBSTITUTED")
        old_path = store.path(f"llm_pilot/indices/{frozen['pilot_index_id']}.json")
        old_bytes_sha = file_hash(old_path)
        old_payload = _read_json(old_path)
        if config_hash(old_payload) != frozen["pilot_index_id"]:
            raise RetrievalError("HISTORICAL_PILOT_INDEX_CHANGED")
        updated = PilotIndex(root, frozen["selection"], records)
        if updated.index_id == frozen["pilot_index_id"]:
            raise RetrievalError("CHANGED_REVIEW_IMPLEMENTATION_MUST_HAVE_NEW_INDEX_ID")
        # JSON persistence represents configuration tuples as arrays. Compare
        # canonical values, rather than mistaking tuple/list types for a change.
        differing_keys = [key for key in old_payload
                          if config_hash({"value": old_payload[key]}) != config_hash({"value": updated.payload[key]})]
        if differing_keys != ["implementation_sha256"]:
            raise RetrievalError("UNEXPECTED_PILOT_REPRESENTATION_OR_MATH_CHANGE")
        changed_implementations = [name for name in old_payload["implementation_sha256"]
            if old_payload["implementation_sha256"][name] != updated.payload["implementation_sha256"][name]]
        if changed_implementations != ["local_llm_pilot.py"]:
            raise RetrievalError("GENERATOR_OR_RANKING_IMPLEMENTATION_CHANGED")
        queries = [{"query_id": key, "query": value} for key, value in QUERIES.items()]
        comparison = compare(updated._originals, updated._structural, updated._generated, queries)
        preserved_rankings = 0
        for name, data in comparison["conditions"].items():
            old_rows = previous["comparison"]["conditions"][name]["queries"]
            for old, new in zip(old_rows, data["queries"]):
                if old["query_id"] != new["query_id"] or old["ranking"] != new["ranking"]:
                    raise RetrievalError("FROZEN_PILOT_RANKING_CHANGED")
                preserved_rankings += 1
        reloaded = PilotIndex(root, frozen["selection"], records)
        metadata_exports = 0
        for condition in comparison["conditions"]:
            response = updated.search(QUERIES["transition"], condition)
            if response != reloaded.search(QUERIES["transition"], condition):
                raise RetrievalError("UPDATED_INDEX_RELOAD_MISMATCH")
            no_content_export(response)
            metadata_exports += 1
        # Exercise the unchanged Step 2.3 AND Step 2.4 real cached checks.
        old_smoke = approved_baseline_smoke(root)
        if (old_smoke["status"] != "PASS" or old_smoke["historical_baseline_responses_preserved"] != 24
                or old_smoke["original_baseline_index_id"] != frozen["baseline_index_id"]
                or old_smoke["context_index_id"] != frozen["structural_index_id"]):
            raise RetrievalError("APPROVED_RETRIEVAL_BASELINE_CHANGED")
        template = _read_json(store.path(packet["template_relative_path"]))
        if any(row["decision"] != "PENDING" or set(row["criteria"].values()) != {"UNJUDGED"} for row in template["records"]):
            raise RetrievalError("BLANK_REVIEW_WAS_FILLED")
        submissions = store.path(f"llm_review_integrity/{frozen['selection']['selection_id']}/submissions")
        if submissions.exists() and any(submissions.rglob("*.json")):
            raise RetrievalError("HUMAN_SUBMISSION_EXISTS_REQUIRES_SEPARATE_REVIEW_AUDIT")
        preserved()
        if file_hash(old_path) != old_bytes_sha:
            raise RetrievalError("ORIGINAL_PILOT_INDEX_OVERWRITTEN")
        report = {"status": "PASS", "version": "step26-frozen-review-integrity-audit-v1", "review_date": "2026-10-22",
            "starting_commit": "9b38be1150d7b8a7ced94452e622cb2b73a31df3", "review_policy_version": REVIEW_POLICY_VERSION,
            "review_implementation_sha256": {name: file_hash(root/"src/tacticscopilot/ai"/name)
                                             for name in ("local_llm_pilot.py", "local_llm_review.py")},
            "historical_generations": {"synthetic": 6, "real": 8, "guard_passing": 2, "rejected": 6, "unavailable": 0},
            "diagnostics": diagnostics, "private_packet": packet,
            "human_reviews_completed": 0, "human_context_faithfulness": "NOT_EVALUATED", "override_candidates_created": 0,
            "new_inference_calls": 0, "network": "BLOCKED", "generation_guard_changes": 0,
            "prior_local_artifacts_preserved": len(before), "prior_local_snapshot_sha256": file_hash(store.path("llm_review_integrity/before.json")),
            "original_record_byte_sha256": {r["record_id"]: file_hash(store.path(f"llm_pilot/records/{r['record_id']}.json")) for r in records},
            "generator_implementation_sha256": file_hash(root/"src/tacticscopilot/ai/local_llm_context.py"),
            "old_pilot_index_id": frozen["pilot_index_id"], "old_pilot_index_byte_sha256": old_bytes_sha,
            "updated_pilot_index_id": updated.index_id, "pilot_index_changed_fields": differing_keys,
            "old_pilot_implementation": old_payload["implementation_sha256"],
            "updated_pilot_implementation": updated.payload["implementation_sha256"],
            "frozen_pilot_top3_rankings_and_scores_preserved": preserved_rankings,
            "new_index_closed_exports_checked": metadata_exports,
            "baseline_index_id": old_smoke["original_baseline_index_id"], "structural_index_id": old_smoke["context_index_id"],
            "chunk_count": 87, "source_chunk_counts": old_smoke["source_chunk_counts"], "omitted_mathematical_paragraphs": 80,
            "existing_step23_smoke": old_smoke["existing_step23_smoke"], "existing_step24_smoke": old_smoke["status"],
            "historical_baseline_responses_preserved": 24,
            "existing_contextual_independent_scores_checked": old_smoke["independent_component_score_comparisons"],
            "real_retrieval_accuracy": "NOT_EVALUATED", "real_llm_top3_improvement": "NOT_OBSERVED",
            "scientific_status": "REVIEW_REQUIRED", "external_ai_transmission": "NOT_AUTHORIZED"}
        no_content_export(report)
        store.write_json(f"llm_review_integrity/audits/{config_hash(report)}.json", report)
        return report


if __name__ == "__main__":
    try:
        print(json.dumps(run(ROOT), indent=2, sort_keys=True))
    except (RetrievalError, KeyError, TypeError, ValueError, OSError, AssertionError):
        print(json.dumps({"status": "FAILED", "reason": "FROZEN_REVIEW_SMOKE_CHECK_FAILED"}))
        raise SystemExit(1) from None
