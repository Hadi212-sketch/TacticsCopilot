"""Typed claim agreement and traceability, never natural-language entailment.

No search, inference, extraction, geometry, network or index fallback. Numeric
claims have no prose field, so arbitrary wording cannot inherit fact verification.
"""
from .evidence_contracts import (
    ContractError, EvidenceRegistry, METRICS, canonical, closed, integer, number,
    fingerprint, pattern, reference, require, source, text,
)

VERSION = "tacticscopilot-claim-v1"
METRIC_CLAIMS = {"OBSERVED_DEFENDING_OUTFIELD_COUNT": "observed_defending_outfield_count",
                 "NEAREST_OBSERVED_DEFENDER_DISTANCE": "nearest_observed_defender_distance",
                 "OBSERVED_DEFENDING_COHORT_HULL_AREA": "observed_defending_cohort_hull_area"}
SCOPES = {**{key: "CAMERA_OBSERVED_DEFENDING_OUTFIELD_ROWS" for key in METRIC_CLAIMS},
          "OBSERVED_PLAYER_COUNT": "CAMERA_OBSERVED_ROWS", "PANEL_OBSERVATION": "ONE_PANEL_OBSERVATION",
          "LITERATURE_CONTEXT": "LITERATURE_CONTEXT_ONLY"}
UNSUPPORTED_SCOPES = {"WHOLE_TEAM", "NEAREST_ACTUAL_DEFENDER", "PRESSURE_OR_ABSENCE", "CONTINUOUS_TRACKING",
                      "PERSISTENT_PLAYER_IDENTITY", "UNOBSERVED_PLAYER_ABSENCE", "PASSING_LANE_CERTAINTY",
                      "EVENT_CAUSATION", "CROSS_PANEL_TRAJECTORY"}
NUMERIC = set(METRIC_CLAIMS) | {"OBSERVED_PLAYER_COUNT"}
STATUSES = {"VERIFIED_DETERMINISTIC_FACT", "TRACEABLE_SEMANTIC_REVIEW_REQUIRED", "INSUFFICIENT_EVIDENCE",
            "CONTRADICTORY_EVIDENCE", "INVALID_PROVENANCE", "UNSUPPORTED_EVIDENCE_SCOPE"}


def _claim(claim):
    require(len(canonical(claim)) <= 8192, "CLAIM_LIMIT")
    require(type(claim) is dict and claim.get("kind") in set(SCOPES)|{"UNSUPPORTED_ASSERTION"})
    fields = "schema_version claim_id kind scope target references " + ("value unit" if claim["kind"] in NUMERIC else "statement")
    closed(claim, fields)
    require(claim["schema_version"] == VERSION)
    pattern(claim["claim_id"], r"[A-Za-z][A-Za-z0-9_-]{0,63}")
    require(claim["scope"] in set(SCOPES.values())|UNSUPPORTED_SCOPES)
    require(type(claim["references"]) is list and len(claim["references"]) <= 8)
    for ref in claim["references"]: reference(ref)
    ids = [r["evidence_id"] for r in claim["references"]]
    require(len(set(ids)) == len(ids), "DUPLICATE_CITATION")
    if claim["kind"] in NUMERIC:
        source(claim["target"]); number(claim["value"]); text(claim["unit"], 64)
        if "COUNT" in claim["kind"]: integer(claim["value"], 0, 128)
    else:
        text(claim["statement"], 1000)
        if claim["kind"] == "PANEL_OBSERVATION":
            closed(claim["target"], "source panel"); source(claim["target"]["source"])
            require(claim["target"]["panel"] in {"T0", "T1", "T2"})
        elif claim["kind"] == "LITERATURE_CONTEXT":
            closed(claim["target"], "source_id chunk_id")
            text(claim["target"]["source_id"], 128); text(claim["target"]["chunk_id"], 256)
        else: require(claim["target"] is None)


def validate_claim(claim, evidence_registry):
    """Return a closed, content-free decision over an explicitly trusted registry.

    A deterministic fact is exact typed numeric agreement with supplied evidence,
    not independent authentication or recomputation of the upstream measurement.
    Traceability never proves the submitted prose, including irrelevant prose.
    """
    claim_id, evidence_ids, records = None, [], []
    def result(status, reason, supported=None):
        warnings = {code for r in records for code in r["warnings"]}
        limits = {code for r in records for code in r["limitations"]}
        limits.update({"CALLER_SUPPLIED_TRUST_BOUNDARY", "NO_BENCHMARK_ELIGIBILITY"})
        if any(r["origin"] == "SYNTHETIC_TEST" for r in records): warnings.add("SYNTHETIC_TEST_EVIDENCE")
        numeric_fact = status == "VERIFIED_DETERMINISTIC_FACT"
        return {"schema_version": VERSION, "claim_id": claim_id, "status": status, "evidence_ids": list(evidence_ids),
            "supported_deterministic_value": supported, "warnings": sorted(warnings), "limitations": sorted(limits),
            "reasons": [reason], "abstention_reasons": [] if numeric_fact else [reason],
            "semantic_entailment": "NOT_APPLICABLE_TO_PROSE_FREE_NUMERIC_CLAIM" if numeric_fact else "NOT_EVALUATED",
            "proposed_wording_verified": False, "verification_scope": "AGREEMENT_WITH_SUPPLIED_TYPED_EVIDENCE_ONLY",
            "external_ai_transmission": "NOT_AUTHORIZED", "source_scientific_status": "REVIEW_REQUIRED"}
    try:
        _claim(claim)
        claim_id = claim["claim_id"]
        require(type(evidence_registry) is EvidenceRegistry, "VALIDATED_REGISTRY_REQUIRED")
        evidence_ids = [r["evidence_id"] for r in claim["references"]]
        missing = False
        for ref in claim["references"]:
            item = evidence_registry.resolve(ref)
            if item is None: missing = True
            else: records.append(item)
        kind, scope = claim["kind"], claim["scope"]
        if kind == "UNSUPPORTED_ASSERTION" or scope != SCOPES[kind]:
            return result("UNSUPPORTED_EVIDENCE_SCOPE", "UNSUPPORTED_TYPED_ASSERTION_OR_SCOPE")
        if missing or not records:
            return result("INSUFFICIENT_EVIDENCE", "EXPLICIT_EVIDENCE_MISSING")
        groups = {category: [r for r in records if r["category"] == category] for category in ("DATA", "METRIC", "VISUAL", "LITERATURE")}
        allowed = ({"DATA", "METRIC"} if kind in METRIC_CLAIMS else {"DATA"} if kind == "OBSERVED_PLAYER_COUNT"
                   else {"DATA", "VISUAL"} if kind == "PANEL_OBSERVATION" else {"LITERATURE"})
        if any(r["category"] not in allowed for r in records):
            return result("UNSUPPORTED_EVIDENCE_SCOPE", "INCOMPATIBLE_EVIDENCE_CATEGORY")
        if any(not groups[category] for category in allowed):
            return result("INSUFFICIENT_EVIDENCE", "REQUIRED_EXPLICIT_CATEGORY_MISSING")
        if kind == "LITERATURE_CONTEXT":
            target = claim["target"]
            for record in records:
                p = record["payload"]
                if target != {"source_id": p["bibliography"]["source_id"], "chunk_id": p["chunk_id"]}:
                    return result("INVALID_PROVENANCE", "LITERATURE_IDENTITY_SUBSTITUTED")
                if p["content_kind"] != "ORIGINAL_CHUNK":
                    return result("UNSUPPORTED_EVIDENCE_SCOPE", "DERIVED_CONTEXT_IS_NOT_ORIGINAL_RESEARCH_EVIDENCE")
            if len({fingerprint(r["payload"]) for r in records}) > 1:
                return result("CONTRADICTORY_EVIDENCE", "DISAGREEING_LITERATURE_BINDINGS")
            return result("TRACEABLE_SEMANTIC_REVIEW_REQUIRED", "CITATION_TRACEABLE_ENTAILMENT_NOT_VERIFIED")
        target = claim["target"]["source"] if kind == "PANEL_OBSERVATION" else claim["target"]
        if any(r["payload"]["source"] != target for r in groups["DATA"]+groups["METRIC"]):
            return result("INVALID_PROVENANCE", "FOOTBALL_SOURCE_IDENTITY_SUBSTITUTED")
        if len({fingerprint(r["payload"]) for r in groups["DATA"]}) > 1:
            return result("CONTRADICTORY_EVIDENCE", "DISAGREEING_SNAPSHOT_BINDINGS")
        if any(r["payload"]["observation_status"] != "AVAILABLE" for r in groups["DATA"]):
            return result("INSUFFICIENT_EVIDENCE", "OBSERVATION_UNAVAILABLE_NOT_ZERO")
        data_ids = {r["evidence_id"] for r in groups["DATA"]}
        if kind == "PANEL_OBSERVATION":
            if len(groups["VISUAL"]) != 1:
                return result("CONTRADICTORY_EVIDENCE", "MULTIPLE_IMAGE_BINDINGS")
            panels = groups["VISUAL"][0]["payload"]["panels"]
            panel = next(p for p in panels if p["label"] == claim["target"]["panel"])
            if panel["source"] != target or panel["data_ref"]["evidence_id"] not in data_ids:
                return result("INVALID_PROVENANCE", "STORYBOARD_PANEL_OR_UUID_SUBSTITUTED")
            return result("TRACEABLE_SEMANTIC_REVIEW_REQUIRED", "PANEL_REFERENCE_TRACEABLE_PIXELS_AND_WORDING_NOT_VERIFIED")
        if kind == "OBSERVED_PLAYER_COUNT":
            values = [len(r["payload"]["observed_source_rows"]) for r in groups["DATA"]]
            unit, key = "observed_rows", "observed_player_count"
        else:
            key = METRIC_CLAIMS[kind]; unit = METRICS[key]
            metrics = groups["METRIC"]
            if any(r["payload"]["metric_key"] != key or r["payload"]["data_ref"]["evidence_id"] not in data_ids for r in metrics):
                return result("INVALID_PROVENANCE", "WRONG_METRIC_OR_EXPLICIT_DATA_BINDING")
            statuses = {r["payload"]["status"] for r in metrics}
            if len(statuses) > 1: return result("CONTRADICTORY_EVIDENCE", "DISAGREEING_AVAILABILITY")
            if statuses == {"UNAVAILABLE"}:
                for r in metrics: r["warnings"] = sorted(set(r["warnings"]+r["payload"]["unavailable_reasons"]))
                return result("INSUFFICIENT_EVIDENCE", "METRIC_UNAVAILABLE_NOT_ZERO")
            values = [r["payload"]["value"] for r in metrics]
        if claim["unit"] != unit:
            return result("UNSUPPORTED_EVIDENCE_SCOPE", "UNIT_MISMATCH_NO_IMPLICIT_CONVERSION")
        if len(set(values)) != 1 or claim["value"] != values[0]:
            return result("CONTRADICTORY_EVIDENCE", "EXACT_NUMERIC_DISAGREEMENT")
        return result("VERIFIED_DETERMINISTIC_FACT", "EXACT_TYPED_NUMERIC_AGREEMENT",
                      {"metric_key": key, "value": values[0], "unit": unit})
    except (ContractError, KeyError, TypeError, ValueError, OverflowError, RecursionError):
        return result("INVALID_PROVENANCE", "MALFORMED_CLAIM_OR_UNTRUSTED_REFERENCE")
