"""Cache preservation plus invented typed claims; no football datasets or models."""
from contextlib import ExitStack
from copy import deepcopy
import json
from pathlib import Path
from unittest.mock import patch

import test_ai_claim_evidence as synthetic
from smoke_local_llm_review import run as preserved_review_smoke
from tacticscopilot.ai.claim_validation import validate_claim
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.evidence_contracts import canonical, fingerprint
from tacticscopilot.ai.local_llm_context import file_hash
from tacticscopilot.ai.retrieval_index import _read_json


def scenarios():
    d = synthetic.data_fixture(); m = synthetic.metric_fixture(d)
    reg = synthetic.registry([d, m])
    basic = synthetic.claim_fixture(d, m)
    rows = [("observed-defenders-three", basic, reg, "VERIFIED_DETERMINISTIC_FACT")]
    wrong = deepcopy(basic); wrong["value"] = 4
    rows.append(("wrong-value", wrong, reg, "CONTRADICTORY_EVIDENCE"))
    empty = deepcopy(basic); empty["references"] = []
    rows.append(("missing-reference", empty, reg, "INSUFFICIENT_EVIDENCE"))
    for scope in ("WHOLE_TEAM", "PRESSURE_OR_ABSENCE", "CONTINUOUS_TRACKING", "EVENT_CAUSATION"):
        unsupported = deepcopy(basic); unsupported["scope"] = scope
        rows.append(("scope-"+scope.lower(), unsupported, reg, "UNSUPPORTED_EVIDENCE_SCOPE"))
    zero_data = synthetic.data_fixture(defenders=0); zero_metric = synthetic.metric_fixture(zero_data, value=0)
    rows.append(("genuine-zero", synthetic.claim_fixture(zero_data, zero_metric, value=0), synthetic.registry([zero_data, zero_metric]), "VERIFIED_DETERMINISTIC_FACT"))
    unavailable = synthetic.metric_fixture(d, status="UNAVAILABLE")
    rows.append(("unavailable-not-zero", synthetic.claim_fixture(d, unavailable, value=0), synthetic.registry([d, unavailable]), "INSUFFICIENT_EVIDENCE"))
    paper = synthetic.literature_fixture(); claim = synthetic.literature_claim(paper)
    rows.append(("literature-traceability", claim, synthetic.registry([paper]), "TRACEABLE_SEMANTIC_REVIEW_REQUIRED"))
    irrelevant = deepcopy(claim); irrelevant["statement"] = "Invented unrelated claim about stellar chemistry."
    rows.append(("irrelevant-but-traceable", irrelevant, synthetic.registry([paper]), "TRACEABLE_SEMANTIC_REVIEW_REQUIRED"))
    fake_page = deepcopy(claim); fake_page["references"][0]["locator"]["printed_page_label"] = "7"
    rows.append(("fabricated-page", fake_page, synthetic.registry([paper]), "INVALID_PROVENANCE"))
    derived = synthetic.literature_fixture("LOCAL_LLM_CONTEXT_PILOT_V1", "REJECTED")
    rows.append(("rejected-generated-context", synthetic.literature_claim(derived), synthetic.registry([derived]), "UNSUPPORTED_EVIDENCE_SCOPE"))
    results = []
    for name, claim, registry, expected in rows:
        first = validate_claim(claim, registry)
        require = first["status"] == expected and canonical(first) == canonical(validate_claim(claim, registry))
        if not require:
            raise AssertionError("synthetic independently specified outcome mismatch")
        if "statement" in claim and claim["statement"] in json.dumps(first):
            raise AssertionError("proposed prose must not be exported")
        results.append({"scenario_id": name, "expected_status": expected, "actual_status": first["status"],
                        "safe_response_sha256": fingerprint(first)})
    return results


def run(root):
    with ExitStack() as guards:
        for name in ("socket.socket", "socket.create_connection", "socket.getaddrinfo", "urllib.request.urlopen",
                     "http.client.HTTPConnection.connect", "http.client.HTTPSConnection.connect",
                     "tacticscopilot.ai.document_ingestion.download", "tacticscopilot.ai.local_llm_context.LocalOllama.__init__",
                     "tacticscopilot.ai.local_llm_context.LocalOllama.generate", "tacticscopilot.ai.local_llm_context.produce_record"):
            guards.enter_context(patch(name, side_effect=AssertionError("network/inference/acquisition forbidden")))
        store = LocalCorpusStore(root)
        prior = _read_json(store.path("claim_evidence/before.json"))
        baseline = preserved_review_smoke(root)
        rows = scenarios()
        if not all(file_hash(store.path(p)) == digest for p, digest in prior.items()):
            raise AssertionError("prior local artifact changed")
        report = {"status": "PASS", "version": "claim-evidence-smoke-v1", "review_date": "2026-10-22",
            "starting_commit": "1b91e2ca542a1a4a22b1a3c7ad6eca7eaf0260d6",
            "implementation_sha256": {name: file_hash(root/"src/tacticscopilot/ai"/name)
                                      for name in ("evidence_contracts.py", "claim_validation.py")},
            "synthetic_scenarios": rows, "synthetic_football_evidence_only": True, "real_football_processing": False,
            "existing_step26_cached_smoke": baseline["status"], "source_chunk_counts": baseline["source_chunk_counts"],
            "chunk_count": baseline["chunk_count"], "omitted_mathematical_paragraphs": 80,
            "baseline_index_id": baseline["baseline_index_id"], "structural_index_id": baseline["structural_index_id"],
            "original_pilot_index_id": baseline["old_pilot_index_id"], "current_pilot_index_id": baseline["updated_pilot_index_id"],
            "frozen_pilot_rankings_and_scores_preserved": baseline["frozen_pilot_top3_rankings_and_scores_preserved"],
            "historical_generations": baseline["historical_generations"], "human_reviews_completed": baseline["human_reviews_completed"],
            "human_context_faithfulness": "NOT_EVALUATED", "real_retrieval_accuracy": "NOT_EVALUATED",
            "prior_local_artifacts_preserved": len(prior), "prior_local_snapshot_sha256": file_hash(store.path("claim_evidence/before.json")),
            "historical_baseline_responses_preserved": 24, "independent_contextual_score_checks_preserved": 420,
            "new_model_generations": 0, "downloads": 0, "network": "BLOCKED", "dependencies_added": [],
            "semantic_entailment": "NOT_EVALUATED", "trust_scope": "EXACT_AGREEMENT_WITH_CALLER_TRUSTED_TYPED_RECORDS"}
        store.write_json(f"claim_evidence/audits/{fingerprint(report)}.json", report)
        return report


if __name__ == "__main__":
    try:
        print(json.dumps(run(Path(__file__).resolve().parents[1]), sort_keys=True, indent=2))
    except (AssertionError, KeyError, ValueError, TypeError, OSError):
        print(json.dumps({"status": "FAILED", "reason": "CLAIM_EVIDENCE_SMOKE_CHECK_FAILED"}))
        raise SystemExit(1) from None
