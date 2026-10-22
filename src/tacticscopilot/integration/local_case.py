"""Local host composition of existing tools. No server, model or tactical prose."""
from copy import deepcopy
import json
import math
from pathlib import Path
import re
from uuid import UUID

import requests_cache

from tacticscopilot import mcp_tools
from tacticscopilot.evidence_view import LIMITATIONS
from tacticscopilot.metrics import DEFINITIONS
from tacticscopilot.ai.evidence_contracts import evidence_reference
from tacticscopilot.ai.literature_evidence_adapter import (
    TrustedLiteratureCorpus, search_tactical_literature_local, validate_local_literature_claim,
)
from tacticscopilot.ai.retrieval_index import MODES

VERSION = "local-joint-evidence-v1"
REVISION = "4b73468fc5b0f1950f9f66fada70ad3a4f9327cb"
VERSIONS = {"football_tools": "0.1-local-mcp.1", "selector": "0.1-semantic.1",
            "view": "0.1-evidence-view.1", "metrics": "0.1-panel-metrics.1", "renderer": "0.1-storyboard.1"}
LABELS = ("T0", "T1", "T2")
SOURCE_KEYS = ("match_id", "event_uuid", "index", "period", "timestamp")
GAPS = ["AUTHENTICATED_RAW_EVENT_FRAME_DIGESTS_NOT_EXPOSED",
        "FULL_VIEW_AND_CAMERA_PROVENANCE_NOT_EXPOSED", "PNG_BYTES_AND_FULL_RENDERER_PROVENANCE_NOT_EXPOSED",
        "FOOTBALL_EVIDENCE_REGISTRY_NOT_CONSTRUCTED", "LITERATURE_SEMANTIC_SUPPORT_NOT_EVALUATED"]


class CaseFailure(ValueError):
    def __init__(self, code, stage):
        self.code, self.stage = code, stage
        super().__init__(code)


def check(condition, code="INCONSISTENT_TOOL_EVIDENCE", stage="binding"):
    if not condition: raise CaseFailure(code, stage)


def _integer(value, lower=0, upper=99999999):
    return type(value) is int and lower <= value <= upper


def _uuid(value):
    try: return type(value) is str and str(UUID(value)) == value
    except ValueError: return False


def _digest(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _codes(values):
    check(type(values) is list and len(values) <= 128)
    check(all(type(v) is str and re.fullmatch(r"[A-Z][A-Z0-9_]{0,95}", v) for v in values))
    return sorted(set(values))


def _source(value, match_id, kind="panel"):
    check(type(value) is dict and value.get("match_id") == match_id)
    extras = {"panel":set(), "view":{"actor_team_id", "event_type_id"}, "metric":{"actor_team_id", "frame_reference"}}
    check(set(value) == set(SOURCE_KEYS)|extras[kind])
    check(_uuid(value.get("event_uuid")) and _integer(value.get("index"), 1)
          and _integer(value.get("period"), 1, 4))
    check(type(value.get("timestamp")) is str and re.fullmatch(r"[0-9]{2}:[0-5][0-9]:[0-5][0-9]\.[0-9]{3}", value["timestamp"]))
    if "actor_team_id" in value:
        check(_integer(value["actor_team_id"], 1))
    if kind == "metric":
        check(value["frame_reference"] == {"collection":"three-sixty", "match_id":match_id, "event_uuid":value["event_uuid"]})
    if kind == "view": check(_integer(value["event_type_id"], 1))
    return {key: value[key] for key in SOURCE_KEYS}


class LocalCaseHost:
    """Trusted local host dependencies; neither is a model-supplied argument.

    FootballTools authenticates its upstream source against its pinned revision.
    Its summaries cannot confer the strict registry's absent artifact trust.
    """
    def __init__(self, football, literature):
        if type(football) is not mcp_tools.FootballTools or type(literature) is not TrustedLiteratureCorpus:
            raise ValueError("TRUSTED_LOCAL_HOST_DEPENDENCIES_REQUIRED")
        self._football, self._literature = football, literature

    def _call(self, name, **arguments):
        response = self._football.invoke(name, arguments)
        check(type(response) is dict and response.get("tool_version") == VERSIONS["football_tools"],
              "TOOL_VERSION_MISMATCH", name)
        scope = response.get("scope", {})
        check(scope == mcp_tools.SCOPE and scope.get("dataset_revision") == REVISION
              and scope.get("external_AI_transfer_authorized") is False
              and scope.get("benchmark_eligibility") == "NOT_ASSESSED", "SOURCE_SCOPE_MISMATCH", name)
        if response.get("ok") is not True:
            code = response.get("error", {}).get("code")
            allowed = {"INVALID_INPUT", "UNKNOWN_MATCH", "SOURCE_UNAVAILABLE", "SOURCE_INTEGRITY", "EVENT_NOT_FOUND",
                       "FRAME_MISSING", "CANDIDATE_NOT_FOUND", "STORYBOARD_INPUT_UNAVAILABLE", "OUTPUT_LIMIT"}
            raise CaseFailure(code if code in allowed else "INVALID_TOOL_RESPONSE", name)
        check(type(response.get("result")) is dict, stage=name)
        return response["result"]

    def authenticated_football_summary(self, match_id, candidate_id, *, include_visual=True):
        """Explicit host-only Step 2.10 operation; no corpus/model requirement.

        Does not change run() defaults or imply benchmark/semantic acceptance.
        Local imports keep the original summary-only path independent.
        """
        from .football_evidence_adapter import (
            TrustedFootballArtifacts, build_authenticated_football_registry, FootballEvidenceError,
        )
        try:
            authenticated = build_authenticated_football_registry(TrustedFootballArtifacts(self._football),
                match_id,candidate_id=candidate_id,include_visual=include_visual)
            return authenticated.safe_summary()
        except FootballEvidenceError as exc:
            return {"status":"UNAVAILABLE", "error":{"code":str(exc)},
                "numeric_claims":[], "benchmark_status":"NOT_ASSESSED", "external_ai_transmission":"NOT_AUTHORIZED"}

    def run_with_authenticated_football(self, match_id, candidate_id, literature_query, *,
            mode="BM25", top_k=3, scope="LOCAL_EVIDENCE_ONLY"):
        """Original response preserved; authentication is a separate safe field."""
        result = self.run(match_id,candidate_id,literature_query,mode=mode,top_k=top_k,scope=scope)
        if result["status"] == "AVAILABLE_WITH_LIMITATIONS":
            summary = self.authenticated_football_summary(match_id,candidate_id)
            if summary["status"] == "AUTHENTICATED_LOCAL_TYPED_EVIDENCE":
                try:
                    auth = summary["authentication"]
                    check(auth["candidate_id"] == result["football_source"]["candidate_id"]
                          and auth["dataset_revision"] == result["football_source"]["revision"])
                    check(len(result["football_source"]["panels"]) == len(auth["panels"]) == 3)
                    for panel, authenticated in zip(result["football_source"]["panels"],auth["panels"]):
                        source = {k:v for k,v in panel["source"].items() if k != "frame_reference"}
                        check(authenticated["source"] == dict(source,dataset_revision=auth["dataset_revision"]))
                        check(authenticated["source_warnings"] == panel["source_issue_codes"])
                        for claim in (r for r in summary["numeric_claims"] if r["source"] == authenticated["source"]):
                            original = panel["metrics"][claim["metric_key"]]
                            check((original["value"],original["unit"],original["status"]) ==
                                  (claim["value"],claim["unit"],claim["availability"]))
                    check(auth["prior_strict_status"] == result["storyboard"]["prior_strict_screen"]["status"])
                    if auth["visual"]["status"] == "AUTHENTICATED_LOCAL_ARTIFACT":
                        check(auth["visual"]["image_sha256"] == result["storyboard"]["png_sha256"])
                except (CaseFailure, KeyError, TypeError, ValueError):
                    summary = {"status":"UNAVAILABLE","error":{"code":"AUTHENTICATED_SNAPSHOT_MISMATCH"},
                        "numeric_claims":[],"benchmark_status":"NOT_ASSESSED","external_ai_transmission":"NOT_AUTHORIZED"}
            result["authenticated_football_verification"] = summary
            if len(json.dumps(result,allow_nan=False).encode("utf-8")) > 131072:
                return {"integration_version":VERSION,"status":"UNAVAILABLE",
                    "error":{"code":"OUTPUT_LIMIT","stage":"authenticated_summary"},"results":[],
                    "interpretation":None,"benchmark_status":"NOT_ASSESSED","external_ai_transmission":"NOT_AUTHORIZED"}
        return result

    def _candidate(self, match_id, candidate_id):
        offset, seen = 0, set()
        while True:
            page = self._call("find_transition_events", match_id=match_id, limit=20, offset=offset)
            check(page.get("match_id") == match_id and page.get("selector_version") == VERSIONS["selector"])
            check(page.get("offset") == offset and type(page.get("candidates")) is list and len(page["candidates"]) <= 20)
            for candidate in page["candidates"]:
                key = candidate["candidate_id"]; check(key not in seen); seen.add(key)
                if key == candidate_id: return candidate
            next_offset = page.get("next_offset")
            if next_offset is None: raise CaseFailure("CANDIDATE_NOT_FOUND", "find_transition_events")
            check(_integer(next_offset, offset+1, 10000))
            offset = next_offset

    def run(self, match_id, candidate_id, literature_query, *, mode="BM25", top_k=3,
            scope="LOCAL_EVIDENCE_ONLY"):
        """One explicit discovered candidate; no event/document substitution.

        Provider/corpus errors discard partial output. Successful composition is
        always LIMITED, never full scientific or strict football verification.
        """
        stage = "arguments"
        try:
            check(scope == "LOCAL_EVIDENCE_ONLY", "UNSUPPORTED_SCOPE", stage)
            check(_integer(match_id, 1) and type(candidate_id) is str and len(candidate_id) <= 64,
                  "INVALID_INPUT", stage)
            parts = candidate_id.split(":")
            check(len(parts) == 3 and parts[0] == str(match_id) and parts[1] in {"1", "2", "3", "4"}
                  and _uuid(parts[2]), "INVALID_INPUT", stage)
            check(type(literature_query) is str and 0 < len(literature_query.strip()) <= 2000
                  and len(literature_query) <= 2000 and not any(ord(c) < 32 and not c.isspace() for c in literature_query),
                  "INVALID_LITERATURE_QUERY", stage)
            check(type(mode) is str and mode in MODES and _integer(top_k, 1, 5), "INVALID_INPUT", stage)
            stage = "find_match"
            found = self._call(stage, match_id=match_id, limit=1)
            check(len(found["matches"]) == 1 and found["matches"][0]["match_id"] == match_id)
            match = found["matches"][0]
            stage = "find_transition_events"
            candidate = self._candidate(match_id, candidate_id)
            check(candidate.get("semantic_status") == "SEMANTIC_CANDIDATE"
                  and candidate.get("benchmark_eligibility") == "NOT_ASSESSED")
            panels = {label: _source(candidate["panels"][label], match_id) for label in LABELS}
            refs = list(panels.values())
            check(candidate_id == f"{match_id}:{refs[0]['period']}:{refs[0]['event_uuid']}"
                  and len({r["event_uuid"] for r in refs}) == 3 and len({r["period"] for r in refs}) == 1
                  and all(a["index"] < b["index"] and a["timestamp"] < b["timestamp"] for a,b in zip(refs,refs[1:])))
            availability = candidate["selected_frame_availability"]
            check(set(availability) == set(LABELS) and all(type(v) is bool for v in availability.values())
                  and candidate["all_selected_frames_available"] is all(availability.values()))
            if not all(availability.values()): raise CaseFailure("FRAME_MISSING", "selected_panels")
            evidence, full_metrics, warnings, unavailable = [], [], set(_codes(candidate["reasons"])), list(GAPS)
            for label, expected in panels.items():
                stage = "get_360_frame"
                view = self._call(stage, match_id=match_id, event_uuid=expected["event_uuid"])
                check(view.get("view_version") == VERSIONS["view"] and view.get("coordinates_exported") is False)
                check(_source(view["source"], match_id, "view") == expected)
                stage = "compute_tactical_metrics"
                metrics = self._call(stage, match_id=match_id, event_uuid=expected["event_uuid"])
                check(metrics.get("metric_version") == VERSIONS["metrics"]
                      and metrics.get("evidence_view_version") == VERSIONS["view"])
                check(_source(metrics["source"], match_id, "metric") == expected
                      and metrics["source"]["actor_team_id"] == view["source"]["actor_team_id"])
                check(metrics.get("benchmark_eligibility") == "NOT_ASSESSED" and metrics.get("interpretation") is None)
                uncertainty = metrics["uncertainty"]
                check(set(uncertainty) == {"source_review_required", "source_independently_verified",
                      "duplicate_defender_positions", "availability_scope"}
                      and uncertainty["source_independently_verified"] is False
                      and uncertainty["availability_scope"] == "arithmetic_on_observed_rows_only"
                      and all(type(uncertainty[k]) is bool for k in ("source_review_required", "duplicate_defender_positions")))
                check(set(metrics["metrics"]) == set(DEFINITIONS))
                values = {}
                for key, definition in DEFINITIONS.items():
                    metric = metrics["metrics"][key]
                    check(metric["definition"] == definition[0] and metric["unit"] == definition[1])
                    check(metric["status"] in {"AVAILABLE", "UNAVAILABLE"})
                    reasons = _codes([r["code"] for r in metric["unavailable_reasons"]])
                    if metric["status"] == "AVAILABLE":
                        check(type(metric["value"]) in (int,float) and math.isfinite(metric["value"])
                              and 0 <= metric["value"] <= 1e9 and not reasons)
                        if key == "observed_defending_outfield_count": check(_integer(metric["value"], 0, 128))
                    else:
                        check(metric["value"] is None and bool(reasons))
                        unavailable.append(label+":"+key)
                    values[key] = {"definition": definition[0], "unit": definition[1], "status": metric["status"],
                                   "value": metric["value"], "unavailable_reasons": reasons, "limitations": [definition[2]]}
                for key in ("observed_player_count", "observed_defending_outfield_count", "excluded_count"):
                    check(_integer(view[key], 0, 128))
                check(view["observed_defending_outfield_count"] <= view["observed_player_count"])
                count = values["observed_defending_outfield_count"]
                if count["status"] == "AVAILABLE": check(count["value"] == view["observed_defending_outfield_count"])
                codes = _codes(metrics["source_issue_codes"]); warnings.update(codes)
                check(sorted({i["code"] for i in view["source_issues"]}) == codes)
                check(type(view["source_review_required"]) is bool and type(view["actor_correspondence"]) is bool)
                full_metrics.append(metrics)
                evidence.append({"label": label, "source": deepcopy(metrics["source"]), "frame_available": True,
                    "view_version": view["view_version"], "source_issue_codes": codes,
                    "source_review_required": view["source_review_required"],
                    "event_type_id": view["source"]["event_type_id"], "actor_correspondence": view["actor_correspondence"],
                    "observations": {key:view[key] for key in ("observed_player_count", "observed_defending_outfield_count", "excluded_count")},
                    "metric_version": metrics["metric_version"], "metrics": values,
                    "uncertainty": deepcopy(metrics["uncertainty"])})
            stage = "render_tactical_storyboard"
            image = self._call(stage, match_id=match_id, candidate_id=candidate_id)
            check(image.get("renderer_version") == VERSIONS["renderer"] and image.get("candidate_id") == candidate_id
                  and image.get("rendered_locally") is True and image.get("image_exported") is False
                  and image.get("image_dimensions") == [2160,1200] and _digest(image.get("png_sha256")))
            check(len(image["ordered_panels"]) == 3 and image.get("hypothetical_panel_local_policy") == "NOT_APPLIED")
            for label, p, metric in zip(LABELS, image["ordered_panels"], full_metrics):
                check(p["label"] == label and p["source"] == metric["source"]
                      and p["metric_digest"] == mcp_tools._digest(metric)
                      and p["source_issue_codes"] == metric["source_issue_codes"])
            strict = image["prior_strict_screen"]
            check(strict["status"] in {"PASS_SCREEN", "REJECT", "REVIEW"})
            warnings.update(_codes(strict["reasons"]))
            stage = "literature"
            searched = search_tactical_literature_local(literature_query, mode, top_k, trusted_corpus=self._literature)
            check(searched["status"] in {"MATCH", "NO_MATCH"}, "LITERATURE_UNAVAILABLE", stage)
            citations = []
            for rank, hit in enumerate(searched["results"], 1):
                record = self._literature.evidence(hit["chunk_id"]); p = record["payload"]; b = p["bibliography"]
                refs = [evidence_reference(record, loc) for loc in p["locators"]]
                check(record == hit["evidence"] and refs == hit["references"] and rank == hit["rank"]
                      and hit["source_id"] == b["source_id"] and hit["title"] == b["title"]
                      and hit["doi"] == b["doi"] and hit["canonical_url"] == b["canonical_url"], "FABRICATED_CITATION", stage)
                claim = {"schema_version": "tacticscopilot-claim-v1", "claim_id": "citation-"+str(rank),
                    "kind": "LITERATURE_CONTEXT", "scope": "LITERATURE_CONTEXT_ONLY",
                    "target": {"source_id": b["source_id"], "chunk_id": p["chunk_id"]}, "references": [refs[0]],
                    "statement": "Citation reference supplied for independent scientific review."}
                verdict = validate_local_literature_claim(claim, self._literature)
                check(verdict["status"] == "TRACEABLE_SEMANTIC_REVIEW_REQUIRED", "CITATION_VALIDATION_FAILED", stage)
                check(type(hit["score"]) in (int,float) and math.isfinite(hit["score"]) and hit["score"] > 0)
                citations.append({"rank": rank, "score": hit["score"], "evidence": record, "references": refs, "validation": verdict})
            if not citations: unavailable.append("LITERATURE_NO_MATCH")
            response = {"integration_version": VERSION, "status": "AVAILABLE_WITH_LIMITATIONS", "tool_versions": dict(VERSIONS),
                "football_source": {"dataset": "StatsBomb Open Data", "revision": REVISION,
                    "identity_status": "PINNED_SOURCE_COMPARISON_BY_FOOTBALLTOOLS", "match": {
                        "match_id":match_id, "match_date":match["match_date"], **{key:{k:match[key][k] for k in ("id","name")}
                        for key in ("home_team","away_team","stage")}},
                    "candidate_id": candidate_id, "semantic_status": "SEMANTIC_CANDIDATE", "panels": evidence},
                "storyboard": {key:deepcopy(image[key]) for key in ("renderer_version", "png_sha256", "image_dimensions",
                    "rendered_locally", "image_exported", "prior_strict_screen", "hypothetical_panel_local_policy", "warnings")},
                "literature": {"mode": mode, "status": searched["status"], "index_id": searched["index_id"],
                    "corpus_binding_sha256": searched["corpus_binding_sha256"], "citations": citations,
                    "semantic_support": "NOT_EVALUATED"},
                "football_registry_status": "NOT_CONSTRUCTED_MISSING_AUTHENTICATED_ARTIFACTS",
                "football_claim_verdict": None, "scientific_warnings": sorted(warnings), "limitations": list(LIMITATIONS),
                "unavailable_information": sorted(unavailable), "interpretation": None, "benchmark_status": "NOT_ASSESSED",
                "external_ai_transmission": "NOT_AUTHORIZED"}
            # Bind producer-reported digest/order without manufacturing image or
            # raw-source authentication. Full image provenance remains unavailable.
            response["storyboard"]["digest_status"] = "PRODUCER_REPORTED_LOCAL_RENDER_DIGEST"
            response["storyboard"]["ordered_panels"] = [{"label": label, "source": deepcopy(m["source"]),
                "metric_envelope_digest": p["metric_digest"]} for label,m,p in zip(LABELS,full_metrics,image["ordered_panels"])]
            check(len(json.dumps(response,allow_nan=False).encode("utf-8")) <= 131072, "OUTPUT_LIMIT", "serialization")
            return response
        except CaseFailure as exc:
            code, stage = exc.code, exc.stage
        except Exception:
            # Never return source/provider/library exception text, partial tables,
            # private paths or article-bearing values. No fallback is attempted.
            code = "LITERATURE_UNAVAILABLE" if stage == "literature" else "INTEGRATION_INPUT_OR_PROVIDER_FAILURE"
        return {"integration_version": VERSION, "status": "UNAVAILABLE", "error": {"code":code,"stage":stage},
                "results": [], "interpretation": None, "benchmark_status": "NOT_ASSESSED",
                "external_ai_transmission": "NOT_AUTHORIZED"}


def create_local_host(repository_root):
    """Explicit factory: in-memory HTTP cache, no data retrieval or server startup."""
    requests_cache.install_cache(backend="memory", expire_after=600)
    return LocalCaseHost(mcp_tools.FootballTools(), TrustedLiteratureCorpus(Path(repository_root)))
