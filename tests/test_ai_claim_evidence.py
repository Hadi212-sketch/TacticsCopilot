"""Invented project-owned references only; no real matches, papers or images."""
from contextlib import ExitStack, redirect_stdout, redirect_stderr
from copy import deepcopy
import hashlib
import io
import json
import unittest
from unittest.mock import patch

from tacticscopilot.ai.evidence_contracts import (
    VERSION, VIEW_VERSION, METRIC_VERSION, RENDERER_VERSION, METRICS, ContractError,
    EvidenceRegistry, canonical, fingerprint, make_evidence, evidence_reference, validate_evidence_record,
)
from tacticscopilot.ai.claim_validation import VERSION as CLAIM_VERSION, validate_claim


def data_fixture(panel=1, defenders=3, status="AVAILABLE", warnings=()):
    available = status == "AVAILABLE"
    source = {"dataset_revision": "1"*40, "match_id": 123, "event_uuid": f"00000000-0000-4000-8000-{panel:012d}",
              "index": panel, "period": 1, "timestamp": f"00:00:0{panel}.000", "actor_team_id": 456}
    return make_evidence("DATA", {"source": source, "events_sha256": "a"*64, "frames_sha256": "b"*64,
        "view_version": VIEW_VERSION, "observation_status": status,
        "frame_reference": {"collection": "three-sixty", "match_id": 123, "event_uuid": source["event_uuid"]} if available else None,
        "view_sha256": "c"*64 if available else None, "visible_region_sha256": "d"*64 if available else None,
        "observed_source_rows": list(range(defenders+1)) if available else [],
        "defending_outfield_rows": list(range(1, defenders+1)) if available else [],
        "actor_source_row": 0 if available else None, "actor_correspondence": available}, warnings=warnings)


def metric_fixture(data, key="observed_defending_outfield_count", value=3, status="AVAILABLE", reason="GEOMETRY_OPERATION_FAILED"):
    return make_evidence("METRIC", {"source": deepcopy(data["payload"]["source"]), "metric_version": METRIC_VERSION,
        "evidence_view_version": VIEW_VERSION, "metric_key": key, "unit": METRICS[key], "status": status,
        "value": value if status == "AVAILABLE" else None, "unavailable_reasons": [] if status == "AVAILABLE" else [reason],
        "data_ref": evidence_reference(data), "required_source_rows": {"defenders": data["payload"]["defending_outfield_rows"],
        "actor": data["payload"]["actor_source_row"]}, "metric_sha256": "e"*64}, warnings=data["warnings"])


def visual_fixture(data):
    s = data[0]["payload"]["source"]
    return make_evidence("VISUAL", {"renderer_version": RENDERER_VERSION, "image_sha256": "f"*64,
        "renderer_provenance_sha256": "e"*64, "candidate_id": f"{s['match_id']}:{s['period']}:{s['event_uuid']}",
        "panels": [{"label": label, "source": d["payload"]["source"], "data_ref": evidence_reference(d),
                    "metric_sha256": "e"*64, "camera_polygon_sha256": d["payload"]["visible_region_sha256"]}
                   for label, d in zip(("T0", "T1", "T2"), data)]})


def literature_fixture(kind="ORIGINAL_CHUNK", outcome="ORIGINAL_REVIEW_REQUIRED"):
    return make_evidence("LITERATURE", {"bibliography": {"source_id": "invented-football-source",
        "title": "Invented football observations fixture", "authors": ["Invented Author"], "year": 2020,
        "doi": "10.5555/synthetic-fixture", "canonical_url": "https://research.invalid/synthetic-fixture", "edition": "SYNTHETIC_V1"},
        "chunk_id": "invented-football-source:"+"a"*64+":0-100:"+"b"*64, "original_sha256": "c"*64,
        "normalized_document_sha256": "a"*64, "text_sha256": "d"*64, "start": 0, "end": 100,
        "locators": [{"format": "JATS_XML", "element_path": "article/body/sec[1]/p[1]", "element_id": None,
                      "physical_page_index": None, "printed_page_label": None}],
        "manifest_sha256": "e"*64, "source_snapshot_sha256": "f"*64, "extractor_config_sha256": "a"*64,
        "chunker_config_sha256": "b"*64, "document_exclusions_sha256": "c"*64, "omitted_mathematical_paragraphs": 1,
        "rights": {"status": "CC_BY_4_0", "local_text_processing": "CONDITIONAL", "external_ai_transmission": "NOT_AUTHORIZED"},
        "scientific_status": "REVIEW_REQUIRED", "content_kind": kind, "derivation_status": outcome,
        "derived_record_sha256": None if kind == "ORIGINAL_CHUNK" else "e"*64},
        warnings=["NO_VERIFIED_PAGE_LOCATORS"])


def ref(record):
    return evidence_reference(record, record["payload"]["locators"][0] if record["category"] == "LITERATURE" else None)


def registry(records):
    # Explicit test-only trust authority. Not an authentication recipe for real adapters.
    return EvidenceRegistry(records, {r["evidence_id"]: r["evidence_id"].split(":")[1] for r in records})


def claim_fixture(data, metric=None, kind="OBSERVED_DEFENDING_OUTFIELD_COUNT", value=3):
    return {"schema_version": CLAIM_VERSION, "claim_id": "synthetic-claim", "kind": kind,
        "scope": "CAMERA_OBSERVED_ROWS" if kind == "OBSERVED_PLAYER_COUNT" else "CAMERA_OBSERVED_DEFENDING_OUTFIELD_ROWS",
        "target": deepcopy(data["payload"]["source"]), "references": [ref(data)]+([ref(metric)] if metric else []),
        "value": value, "unit": metric["payload"]["unit"] if metric else "observed_rows"}


def literature_claim(record):
    return {"schema_version": CLAIM_VERSION, "claim_id": "synthetic-literature", "kind": "LITERATURE_CONTEXT",
        "scope": "LITERATURE_CONTEXT_ONLY", "target": {"source_id": record["payload"]["bibliography"]["source_id"],
        "chunk_id": record["payload"]["chunk_id"]}, "references": [ref(record)],
        "statement": "Invented contextual claim awaiting independent interpretation."}


class ClaimEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.guards = ExitStack(); self.addCleanup(self.guards.close)
        for name in ("socket.socket", "socket.create_connection", "socket.getaddrinfo", "urllib.request.urlopen",
                     "http.client.HTTPConnection.connect", "http.client.HTTPSConnection.connect", "subprocess.Popen"):
            self.guards.enter_context(patch(name, side_effect=AssertionError("network/process forbidden")))

    def test_canonical_unicode_known_bytes_and_hash(self):
        expected = b'{"a":"\xc3\xa9","b":1}'
        self.assertEqual(canonical({"b": 1, "a": "é"}), expected)
        self.assertEqual(fingerprint({"b": 1, "a": "é"}), hashlib.sha256(expected).hexdigest())

    def test_trusted_observed_defender_count_three(self):
        d = data_fixture(); m = metric_fixture(d)
        r = validate_claim(claim_fixture(d, m), registry([d, m]))
        self.assertEqual(r["status"], "VERIFIED_DETERMINISTIC_FACT")
        self.assertEqual(r["supported_deterministic_value"], {"metric_key": "observed_defending_outfield_count", "value": 3, "unit": "observed_rows"})
        self.assertFalse(r["proposed_wording_verified"])

    def test_observed_player_count_four_includes_actor(self):
        d = data_fixture()
        r = validate_claim(claim_fixture(d, kind="OBSERVED_PLAYER_COUNT", value=4), registry([d]))
        self.assertEqual(r["status"], "VERIFIED_DETERMINISTIC_FACT")

    def test_supplied_distance_five_and_hull_twelve(self):
        d = data_fixture()
        for key, kind, value in (("nearest_observed_defender_distance", "NEAREST_OBSERVED_DEFENDER_DISTANCE", 5),
                                 ("observed_defending_cohort_hull_area", "OBSERVED_DEFENDING_COHORT_HULL_AREA", 12)):
            m = metric_fixture(d, key, value)
            self.assertEqual(validate_claim(claim_fixture(d, m, kind, value), registry([d, m]))["status"], "VERIFIED_DETERMINISTIC_FACT")

    def test_wrong_value_contradicts_trusted_measurement(self):
        d = data_fixture(); m = metric_fixture(d)
        self.assertEqual(validate_claim(claim_fixture(d, m, value=4), registry([d, m]))["status"], "CONTRADICTORY_EVIDENCE")

    def test_wrong_units_not_converted(self):
        d = data_fixture(); m = metric_fixture(d, "nearest_observed_defender_distance", 5)
        c = claim_fixture(d, m, "NEAREST_OBSERVED_DEFENDER_DISTANCE", 5); c["unit"] = "metres"
        r = validate_claim(c, registry([d, m]))
        self.assertEqual(r["status"], "UNSUPPORTED_EVIDENCE_SCOPE")
        self.assertEqual(r["reasons"], ["UNIT_MISMATCH_NO_IMPLICIT_CONVERSION"])

    def test_missing_citations_and_missing_required_data(self):
        d = data_fixture(); m = metric_fixture(d); r = registry([d, m])
        for refs in ([], [ref(m)]):
            c = claim_fixture(d, m); c["references"] = refs
            self.assertEqual(validate_claim(c, r)["status"], "INSUFFICIENT_EVIDENCE")

    def test_unknown_citation_never_searches_alternative(self):
        d = data_fixture(); m = metric_fixture(d)
        self.assertEqual(validate_claim(claim_fixture(d, m), registry([]))["status"], "INSUFFICIENT_EVIDENCE")

    def test_unavailable_metric_is_not_zero(self):
        d = data_fixture(); m = metric_fixture(d, status="UNAVAILABLE")
        r = validate_claim(claim_fixture(d, m, value=0), registry([d, m]))
        self.assertEqual(r["status"], "INSUFFICIENT_EVIDENCE")
        self.assertIsNone(r["supported_deterministic_value"])
        self.assertIn("GEOMETRY_OPERATION_FAILED", r["warnings"])

    def test_genuine_empty_defending_cohort_is_zero_only(self):
        d = data_fixture(defenders=0); m = metric_fixture(d, value=0)
        self.assertEqual(validate_claim(claim_fixture(d, m, value=0), registry([d, m]))["status"], "VERIFIED_DETERMINISTIC_FACT")

    def test_missing_frame_is_not_zero_observed_players(self):
        d = data_fixture(status="FRAME_MISSING")
        self.assertEqual(validate_claim(claim_fixture(d, kind="OBSERVED_PLAYER_COUNT", value=0), registry([d]))["status"], "INSUFFICIENT_EVIDENCE")

    def test_known_zero_distance_remains_valid_not_pressure(self):
        d = data_fixture(); m = metric_fixture(d, "nearest_observed_defender_distance", 0)
        c = claim_fixture(d, m, "NEAREST_OBSERVED_DEFENDER_DISTANCE", 0)
        self.assertEqual(validate_claim(c, registry([d, m]))["status"], "VERIFIED_DETERMINISTIC_FACT")
        c["scope"] = "PRESSURE_OR_ABSENCE"
        self.assertEqual(validate_claim(c, registry([d, m]))["status"], "UNSUPPORTED_EVIDENCE_SCOPE")

    def test_coverage_overstatement_whole_team_and_actual_nearest(self):
        d = data_fixture(); m = metric_fixture(d)
        for scope in ("WHOLE_TEAM", "NEAREST_ACTUAL_DEFENDER", "UNOBSERVED_PLAYER_ABSENCE"):
            c = claim_fixture(d, m); c["scope"] = scope
            self.assertEqual(validate_claim(c, registry([d, m]))["status"], "UNSUPPORTED_EVIDENCE_SCOPE")

    def test_unsupported_tracking_identity_pressure_causation_and_lane(self):
        for scope in ("CONTINUOUS_TRACKING", "CROSS_PANEL_TRAJECTORY", "PERSISTENT_PLAYER_IDENTITY",
                      "PRESSURE_OR_ABSENCE", "EVENT_CAUSATION", "PASSING_LANE_CERTAINTY"):
            c = {"schema_version": CLAIM_VERSION, "claim_id": "negative", "kind": "UNSUPPORTED_ASSERTION", "scope": scope,
                 "target": None, "references": [], "statement": "Invented unsupported football assertion."}
            self.assertEqual(validate_claim(c, registry([]))["status"], "UNSUPPORTED_EVIDENCE_SCOPE")

    def test_whole_team_hull_not_complete_compactness(self):
        d = data_fixture(); m = metric_fixture(d, "observed_defending_cohort_hull_area", 12)
        c = claim_fixture(d, m, "OBSERVED_DEFENDING_COHORT_HULL_AREA", 12); c["scope"] = "WHOLE_TEAM"
        self.assertEqual(validate_claim(c, registry([d, m]))["status"], "UNSUPPORTED_EVIDENCE_SCOPE")

    def test_numeric_claim_cannot_smuggle_prose(self):
        d = data_fixture(); m = metric_fixture(d); c = claim_fixture(d, m)
        c["statement"] = "Invented causal prose must not inherit numeric verification."
        r = validate_claim(c, registry([d, m]))
        self.assertEqual(r["status"], "INVALID_PROVENANCE")
        self.assertNotIn(c["statement"], json.dumps(r))

    def test_literature_traceability_does_not_prove_wording(self):
        p = literature_fixture(); r = validate_claim(literature_claim(p), registry([p]))
        self.assertEqual(r["status"], "TRACEABLE_SEMANTIC_REVIEW_REQUIRED")
        self.assertEqual(r["semantic_entailment"], "NOT_EVALUATED")
        self.assertIn("MATHEMATICAL_PARAGRAPHS_OMITTED", r["limitations"])

    def test_irrelevant_retrieved_passage_never_semantically_verified(self):
        p = literature_fixture(); c = literature_claim(p)
        c["statement"] = "This football passage establishes the chemical composition of a distant star."
        r = validate_claim(c, registry([p]))
        self.assertEqual(r["status"], "TRACEABLE_SEMANTIC_REVIEW_REQUIRED")
        self.assertFalse(r["proposed_wording_verified"])
        self.assertNotIn(c["statement"], json.dumps(r))

    def test_unreviewed_rejected_and_structural_contexts_not_research_evidence(self):
        for kind, state in (("LOCAL_LLM_CONTEXT_PILOT_V1", "GENERATED_REVIEW_REQUIRED"),
                            ("LOCAL_LLM_CONTEXT_PILOT_V1", "REJECTED"), ("STRUCTURAL_CONTEXT_V1", "GENERATED_REVIEW_REQUIRED")):
            p = literature_fixture(kind, state)
            self.assertEqual(validate_claim(literature_claim(p), registry([p]))["status"], "UNSUPPORTED_EVIDENCE_SCOPE")

    def test_wrong_source_and_chunk_target(self):
        p = literature_fixture()
        for key in ("source_id", "chunk_id"):
            c = literature_claim(p); c["target"][key] = "substituted"
            self.assertEqual(validate_claim(c, registry([p]))["status"], "INVALID_PROVENANCE")

    def test_fake_page_and_substituted_element_locator(self):
        p = literature_fixture()
        for key, value in (("physical_page_index", 4), ("element_path", "article/body/sec[9]/p[9]")):
            c = literature_claim(p); c["references"][0]["locator"][key] = value
            self.assertEqual(validate_claim(c, registry([p]))["status"], "INVALID_PROVENANCE")

    def test_source_hash_chunk_id_and_excerpt_bounds_tampering(self):
        p = literature_fixture()
        for key in ("original_sha256", "text_sha256", "chunk_id", "end", "document_exclusions_sha256"):
            bad = deepcopy(p); bad["payload"][key] = 200 if key == "end" else "f"*64
            with self.assertRaises(ContractError): registry([bad])

    def test_reference_fingerprint_category_and_version_substitution(self):
        d = data_fixture(); c = claim_fixture(d, kind="OBSERVED_PLAYER_COUNT", value=4)
        for key, value in (("fingerprint", "f"*64), ("category", "METRIC"), ("source_version", "wrong-revision")):
            bad = deepcopy(c); bad["references"][0][key] = value
            self.assertEqual(validate_claim(bad, registry([d]))["status"], "INVALID_PROVENANCE")

    def test_wrong_event_uuid_or_temporal_context(self):
        d = data_fixture(); m = metric_fixture(d)
        for key, value in (("event_uuid", data_fixture(2)["payload"]["source"]["event_uuid"]), ("period", 2), ("timestamp", "00:01:01.000")):
            c = claim_fixture(d, m); c["target"][key] = value
            self.assertEqual(validate_claim(c, registry([d, m]))["status"], "INVALID_PROVENANCE")

    def test_metric_wrong_source_link_even_new_self_hash_not_trusted(self):
        d = data_fixture(); m = metric_fixture(d)
        p = deepcopy(m["payload"]); p["source"] = data_fixture(2)["payload"]["source"]
        wrong = make_evidence("METRIC", p)
        with self.assertRaises(ContractError): registry([d, wrong])

    def test_self_hash_is_not_external_trust(self):
        d = data_fixture()
        with self.assertRaises(ContractError): EvidenceRegistry([d], {})

    def test_immutable_registry_not_changed_by_callers_or_results(self):
        d = data_fixture(); m = metric_fixture(d); reg = registry([d, m]); c = claim_fixture(d, m)
        d["payload"]["observed_source_rows"] = []; m["payload"]["value"] = 999
        r = validate_claim(c, reg); self.assertEqual(r["status"], "VERIFIED_DETERMINISTIC_FACT")
        r["supported_deterministic_value"]["value"] = 999
        self.assertEqual(validate_claim(c, reg)["supported_deterministic_value"]["value"], 3)

    def test_disagreeing_trusted_metric_values_and_availability(self):
        d = data_fixture(); a = metric_fixture(d, "nearest_observed_defender_distance", 5)
        for b in (metric_fixture(d, "nearest_observed_defender_distance", 6),
                  metric_fixture(d, "nearest_observed_defender_distance", status="UNAVAILABLE")):
            c = claim_fixture(d, a, "NEAREST_OBSERVED_DEFENDER_DISTANCE", 5); c["references"].append(ref(b))
            self.assertEqual(validate_claim(c, registry([d, a, b]))["status"], "CONTRADICTORY_EVIDENCE")

    def test_distinct_snapshot_bindings_cannot_be_silently_selected(self):
        a = data_fixture(); b = data_fixture(defenders=4)
        c = claim_fixture(a, kind="OBSERVED_PLAYER_COUNT", value=4); c["references"].append(ref(b))
        self.assertEqual(validate_claim(c, registry([a, b]))["status"], "CONTRADICTORY_EVIDENCE")

    def test_visual_one_panel_traceability_and_no_pixel_entailment(self):
        ds = [data_fixture(i) for i in (1, 2, 3)]; v = visual_fixture(ds)
        c = {"schema_version": CLAIM_VERSION, "claim_id": "panel", "kind": "PANEL_OBSERVATION", "scope": "ONE_PANEL_OBSERVATION",
             "target": {"source": ds[0]["payload"]["source"], "panel": "T0"}, "references": [ref(ds[0]), ref(v)],
             "statement": "Invented observational wording requiring independent image review."}
        reg = registry(ds+[v]); self.assertEqual(validate_claim(c, reg)["status"], "TRACEABLE_SEMANTIC_REVIEW_REQUIRED")
        c["target"]["panel"] = "T1"
        self.assertEqual(validate_claim(c, reg)["status"], "INVALID_PROVENANCE")

    def test_visual_order_and_missing_source_binding_rejected(self):
        ds = [data_fixture(i) for i in (1, 2, 3)]; v = visual_fixture(ds)
        with self.assertRaises(ContractError): registry([ds[0], v])
        p = deepcopy(v["payload"]); p["panels"][1]["label"] = "T0"
        with self.assertRaises(ContractError): make_evidence("VISUAL", p)

    def test_warning_propagation_and_no_source_adjudication(self):
        d = data_fixture(warnings=["OUTSIDE_PITCH"]); m = metric_fixture(d)
        r = validate_claim(claim_fixture(d, m), registry([d, m]))
        self.assertEqual(r["status"], "VERIFIED_DETERMINISTIC_FACT")
        self.assertIn("OUTSIDE_PITCH", r["warnings"])
        self.assertEqual(r["source_scientific_status"], "REVIEW_REQUIRED")

    def test_source_warnings_cannot_be_dropped_or_blocking_context_ignored(self):
        d = data_fixture(warnings=["POSSIBLE_ORIENTATION"]); m = metric_fixture(d)
        with self.assertRaises(ContractError): registry([d, m])
        d = data_fixture(warnings=["OUTSIDE_CAMERA"]); m = metric_fixture(d)
        p = make_evidence("METRIC", m["payload"])
        with self.assertRaises(ContractError): registry([d, p])

    def test_rights_and_review_status_not_upgraded(self):
        p = literature_fixture()
        for key, value in (("scientific_status", "VERIFIED"), ("rights", {"status": "UNKNOWN"})):
            bad = deepcopy(p["payload"]); bad[key] = value
            with self.assertRaises(ContractError): make_evidence("LITERATURE", bad)

    def test_category_impersonation_unknown_fields_and_raw_content_rejected(self):
        d = data_fixture()
        with self.assertRaises(ContractError): make_evidence("METRIC", d["payload"])
        for key, value in (("raw_text", "invented text"), ("image_bytes", b"invented"), ("coordinates", [[1, 2]])):
            p = deepcopy(d["payload"]); p[key] = value
            with self.assertRaises(ContractError): make_evidence("DATA", p)

    def test_boundaries_nonfinite_bool_invalid_uuid_and_unsupported_versions(self):
        d = data_fixture()
        for value in (float("nan"), float("inf"), True, -1, 10**200):
            c = claim_fixture(d, kind="OBSERVED_PLAYER_COUNT", value=value)
            self.assertEqual(validate_claim(c, registry([d]))["status"], "INVALID_PROVENANCE")
        for key, value in (("view_version", "invented"), ("observed_source_rows", list(range(200)))):
            p = deepcopy(d["payload"]); p[key] = value
            with self.assertRaises(ContractError): make_evidence("DATA", p)

    def test_duplicate_citations_and_registry_records(self):
        d = data_fixture(); c = claim_fixture(d, kind="OBSERVED_PLAYER_COUNT", value=4)
        c["references"] *= 2
        self.assertEqual(validate_claim(c, registry([d]))["status"], "INVALID_PROVENANCE")
        with self.assertRaises(ContractError): registry([d, d])

    def test_raw_dict_registry_cannot_bypass_validation(self):
        d = data_fixture()
        self.assertEqual(validate_claim(claim_fixture(d, kind="OBSERVED_PLAYER_COUNT", value=4), {d["evidence_id"]: d})["status"], "INVALID_PROVENANCE")

    def test_no_implicit_rounding_or_tolerance(self):
        d = data_fixture(); m = metric_fixture(d, "nearest_observed_defender_distance", 5.00001)
        self.assertEqual(validate_claim(claim_fixture(d, m, "NEAREST_OBSERVED_DEFENDER_DISTANCE", 5), registry([d, m]))["status"], "CONTRADICTORY_EVIDENCE")

    def test_unavailable_source_rows_must_still_match(self):
        d = data_fixture(); m = metric_fixture(d, status="UNAVAILABLE")
        p = deepcopy(m["payload"]); p["required_source_rows"]["defenders"] = [127]
        with self.assertRaises(ContractError): registry([d, make_evidence("METRIC", p)])

    def test_wrong_metric_measure_not_substituted_for_count(self):
        d = data_fixture(); m = metric_fixture(d, "nearest_observed_defender_distance", 5)
        c = claim_fixture(d, m); c["unit"] = "observed_rows"
        self.assertEqual(validate_claim(c, registry([d, m]))["status"], "INVALID_PROVENANCE")

    def test_retrieval_score_is_not_evidence_field(self):
        p = literature_fixture()["payload"]; p["bm25_score"] = 99
        with self.assertRaises(ContractError): make_evidence("LITERATURE", p)

    def test_claims_need_explicit_visual_not_just_mention_of_picture(self):
        d = data_fixture()
        c = {"schema_version": CLAIM_VERSION, "claim_id": "panel", "kind": "PANEL_OBSERVATION", "scope": "ONE_PANEL_OBSERVATION",
             "target": {"source": d["payload"]["source"], "panel": "T0"}, "references": [ref(d)], "statement": "An invented image description."}
        self.assertEqual(validate_claim(c, registry([d]))["status"], "INSUFFICIENT_EVIDENCE")

    def test_conflicting_literature_bindings_remain_unverified(self):
        a = literature_fixture(); p = deepcopy(a["payload"]); p["original_sha256"] = "e"*64
        b = make_evidence("LITERATURE", p, warnings=a["warnings"])
        c = literature_claim(a); c["references"].append(ref(b))
        self.assertEqual(validate_claim(c, registry([a, b]))["status"], "CONTRADICTORY_EVIDENCE")

    def test_unknown_or_metadata_only_sources_cannot_claim_real_corpus_origin(self):
        p = literature_fixture()["payload"]
        with self.assertRaises(ContractError): make_evidence("LITERATURE", p, origin="VERIFIED_LOCAL_CORPUS")

    def test_rights_and_transfer_changes_rejected(self):
        for key, value in (("local_text_processing", "UNCONDITIONAL"), ("external_ai_transmission", "AUTHORIZED")):
            p = literature_fixture()["payload"]; p["rights"][key] = value
            with self.assertRaises(ContractError): make_evidence("LITERATURE", p)

    def test_closed_root_schema_and_versions(self):
        d = data_fixture()
        for key, value in (("schema_version", "v999"), ("raw_event", {})):
            bad = deepcopy(d); bad[key] = value
            with self.assertRaises(ContractError): validate_evidence_record(bad)
        c = claim_fixture(d, kind="OBSERVED_PLAYER_COUNT", value=4); c["schema_version"] = "v999"
        self.assertEqual(validate_claim(c, registry([d]))["status"], "INVALID_PROVENANCE")

    def test_oversized_and_recursive_inputs_fail_closed(self):
        d = data_fixture(); c = claim_fixture(d, kind="OBSERVED_PLAYER_COUNT", value=4)
        c["claim_id"] = "x"*3000
        self.assertEqual(validate_claim(c, registry([d]))["status"], "INVALID_PROVENANCE")
        bad = {}; bad["cycle"] = bad
        self.assertEqual(validate_claim(bad, registry([]))["status"], "INVALID_PROVENANCE")

    def test_incompatible_evidence_categories_cannot_launder_scientific_claims(self):
        d = data_fixture(); p = literature_fixture()
        c = claim_fixture(d, kind="OBSERVED_PLAYER_COUNT", value=4); c["references"].append(ref(p))
        self.assertEqual(validate_claim(c, registry([d, p]))["status"], "UNSUPPORTED_EVIDENCE_SCOPE")

    def test_missing_unavailable_reason_is_invalid_record(self):
        d = data_fixture(); m = metric_fixture(d, status="UNAVAILABLE")
        p = deepcopy(m["payload"]); p["unavailable_reasons"] = []
        with self.assertRaises(ContractError): make_evidence("METRIC", p)

    def test_stable_serialization_and_no_prose_or_image_exports_or_logs(self):
        p = literature_fixture(); c = literature_claim(p); reg = registry([p]); stream = io.StringIO()
        with redirect_stdout(stream), redirect_stderr(stream):
            first, second = validate_claim(c, reg), validate_claim(c, reg)
        self.assertEqual(stream.getvalue(), ""); self.assertEqual(canonical(first), canonical(second))
        raw = json.dumps(first)
        self.assertNotIn(c["statement"], raw)
        for key in ("statement", "payload", "text", "context", "image_bytes", "coordinates"):
            self.assertNotIn(key, first)

    def test_network_and_process_blocked(self):
        import socket, subprocess
        with self.assertRaises(AssertionError): socket.socket()
        with self.assertRaises(AssertionError): subprocess.Popen(["ollama", "run"])


if __name__ == "__main__":
    unittest.main()
