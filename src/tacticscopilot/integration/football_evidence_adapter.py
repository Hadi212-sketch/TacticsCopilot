"""Trusted local football artifacts -> unchanged Step 2.7 typed evidence.

No model-supplied source records/pins, transport, source export or tactical prose.
Authority is the configured official pin comparison BEFORE derived hashing.
"""
from copy import deepcopy
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import struct

import requests
import requests_cache

from tacticscopilot import mcp_tools, metrics, storyboard
from tacticscopilot.evidence_view import build_evidence_view, EvidenceViewError, VERSION as VIEW_VERSION, LIMITATIONS
from tacticscopilot.ai import evidence_contracts as contracts
from tacticscopilot.ai.claim_validation import validate_claim, METRIC_CLAIMS, SCOPES, VERSION as CLAIM_VERSION

VERSION = "authenticated-football-adapter-v1"
_ORIGIN = "AUTHENTICATED_LOCAL_ADAPTER"
_BUILD_TOKEN = object()
METHOD = "OFFICIAL_PINNED_JSON_EQUALITY_THEN_TRUSTED_LOCAL_DERIVATION"


class FootballEvidenceError(ValueError):
    """Content-free fixed codes; never source objects, private paths or exceptions."""


def _check(value, code):
    if not value: raise FootballEvidenceError(code)


def _source(event, revision):
    source = {k: event[k] for k in ("match_id", "index", "period", "timestamp")}
    source.update(dataset_revision=revision, event_uuid=event["id"], actor_team_id=event["team"]["id"])
    contracts.source(source)
    return source


def _record_hash(record):
    return mcp_tools.canonical_source_sha256({k: v for k, v in record.items() if k != "match_id"})


@dataclass(frozen=True, init=False)
class AuthenticatedFootballRegistry:
    """Immutable local snapshot. Public copies cannot replace its trusted pins.

    This is host/implementation trust, not a provider signature, camera
    calibration certificate or protection from an attacker controlling Python.
    """
    registry: contracts.EvidenceRegistry
    _records: bytes
    _metadata: bytes

    def __init__(self, records, metadata, *, _token=None):
        _check(_token is _BUILD_TOKEN, "TRUSTED_BUILDER_REQUIRED")
        pins = {r["evidence_id"]: contracts.fingerprint({k:v for k,v in r.items() if k != "evidence_id"})
                for r in records}
        object.__setattr__(self, "registry", contracts.EvidenceRegistry(records, pins))
        object.__setattr__(self, "_records", contracts.canonical(records))
        object.__setattr__(self, "_metadata", contracts.canonical(metadata))

    def records(self):
        """Copied closed evidence metadata only; no raw source/view/image objects."""
        return json.loads(self._records)

    def authentication_metadata(self):
        return json.loads(self._metadata)

    def safe_summary(self):
        records = self.records(); metadata = self.authentication_metadata()
        by_id = {r["evidence_id"]:r for r in records}
        claims = []
        for record in records:
            if record["category"] != "METRIC": continue
            p = record["payload"]; source = p["source"]
            kind = next(k for k,v in METRIC_CLAIMS.items() if v == p["metric_key"])
            claim_id = f"event-{source['index']}-{p['metric_key']}"
            claim = {"schema_version":CLAIM_VERSION, "claim_id":claim_id, "kind":kind,
                "scope":SCOPES[kind], "target":source,
                "references":[p["data_ref"], contracts.evidence_reference(record)],
                "value":p["value"], "unit":p["unit"]}
            # An unavailable value is not silently converted into a claim of 0.
            verdict = validate_authenticated_football_claim(claim, self) if p["status"] == "AVAILABLE" else None
            claims.append({"claim_id":claim_id if verdict else None,
                "source":source, "metric_key":p["metric_key"], "value":p["value"], "unit":p["unit"],
                "availability":p["status"], "unavailable_reasons":p["unavailable_reasons"],
                "metric_version":p["metric_version"], "evidence_view_version":p["evidence_view_version"],
                "evidence_ids":[p["data_ref"]["evidence_id"],record["evidence_id"]], "validation":verdict})
        return {"status":"AUTHENTICATED_LOCAL_TYPED_EVIDENCE", "provider_version":VERSION,
            "authentication":metadata, "numeric_claims":claims,
            "data_references":[contracts.evidence_reference(r) for r in records if r["category"] == "DATA"],
            "visual_reference":next((contracts.evidence_reference(r) for r in records if r["category"] == "VISUAL"),None),
            "warnings":sorted({w for r in by_id.values() for w in r["warnings"]}),
            "limitations":list(LIMITATIONS), "benchmark_status":"NOT_ASSESSED",
            "external_ai_transmission":"NOT_AUTHORIZED", "semantic_entailment":"NOT_EVALUATED"}


class TrustedFootballArtifacts:
    """Configured by local host code only, never a tool/model-provided object."""
    def __init__(self, football=None):
        _check(football is None or type(football) is mcp_tools.FootballTools, "TRUSTED_FOOTBALL_PROVIDER_REQUIRED")
        requests_cache.install_cache(backend="memory", expire_after=600)
        self._football = football if football is not None else mcp_tools.FootballTools()

    def build(self, match_id, *, event_uuids=None, candidate_id=None, include_visual=False):
        try:
            _check(type(include_visual) is bool and (not include_visual or candidate_id is not None), "INVALID_INPUT")
            _check(mcp_tools.REVISION == contracts.DATASET_REVISION and VIEW_VERSION == contracts.VIEW_VERSION
                   and metrics.VERSION == contracts.METRIC_VERSION and storyboard.VERSION == contracts.RENDERER_VERSION,
                   "EVIDENCE_VERSION_MISMATCH")
            artifacts = self._football.authenticated_local_artifacts(match_id,
                event_uuids=event_uuids, candidate_id=candidate_id)
            _check(type(artifacts) is mcp_tools.LocalFootballArtifacts
                   and artifacts.dataset_revision == contracts.DATASET_REVISION, "SOURCE_REVISION_MISMATCH")
            return self._project(artifacts, include_visual)
        except FootballEvidenceError:
            raise
        except mcp_tools.ToolFailure as exc:
            code = str(exc)
            raise FootballEvidenceError(code if code in {"INVALID_INPUT", "UNKNOWN_MATCH", "EVENT_NOT_FOUND",
                "CANDIDATE_NOT_FOUND", "SOURCE_INTEGRITY"} else "SOURCE_AUTHENTICATION_FAILED") from None
        except (requests.RequestException, mcp_tools.data.DataAccessError):
            raise FootballEvidenceError("SOURCE_UNAVAILABLE") from None
        except EvidenceViewError as exc:
            raise FootballEvidenceError("EVIDENCE_VIEW_"+exc.code) from None
        except mcp_tools.data.DataValidationError:
            raise FootballEvidenceError("SOURCE_INTEGRITY") from None
        except Exception:
            raise FootballEvidenceError("FOOTBALL_EVIDENCE_CONTRACT_INCOMPATIBLE") from None

    def _project(self, artifacts, include_visual):
        records, data_records, views, envelopes, panels = [], [], [], [], []
        _check(len(artifacts.events) == len(artifacts.frames), "SNAPSHOT_IDENTITY_MISMATCH")
        sources = [_source(e, artifacts.dataset_revision) for e in artifacts.events]
        _check(1 <= len(sources) <= 3 and len({s["event_uuid"] for s in sources}) == len(sources), "SNAPSHOT_IDENTITY_MISMATCH")
        if len(sources) > 1:
            _check(all(len({s[k] for s in sources}) == 1 for k in ("match_id","period","actor_team_id"))
                and all(a["index"] < b["index"] and a["timestamp"] < b["timestamp"] for a,b in zip(sources,sources[1:])),
                "INCOMPATIBLE_SNAPSHOTS")
        for event, frame, source in zip(artifacts.events, artifacts.frames, sources):
            view = None if frame is None else build_evidence_view(source["match_id"],event,frame)
            warnings = sorted({i.code for i in view.issues}) if view else ["FRAME_MISSING"]
            actor = view.actor_observation if view else None
            data_payload = {"source":source, "events_sha256":artifacts.events_sha256,
                "frames_sha256":artifacts.frames_sha256, "view_version":VIEW_VERSION,
                "observation_status":"AVAILABLE" if view else "FRAME_MISSING",
                "frame_reference":{"collection":"three-sixty","match_id":source["match_id"],"event_uuid":source["event_uuid"]} if view else None,
                "view_sha256":storyboard._digest(asdict(view)) if view else None,
                "visible_region_sha256":storyboard._digest(view.camera_polygon) if view else None,
                "observed_source_rows":[p.source_row_index for p in view.observed_players] if view else [],
                "defending_outfield_rows":[p.source_row_index for p in view.observed_defending_outfield] if view else [],
                "actor_source_row":actor.source_row_index if actor else None,
                "actor_correspondence":view.actor_correspondence if view else False}
            data = contracts.make_evidence("DATA",data_payload,origin=_ORIGIN,warnings=warnings)
            records.append(data); data_records.append(data); views.append(view)
            panel = {"source":source, "event_record_sha256":_record_hash(event),
                "frame_record_sha256":_record_hash(frame) if frame else None, "data_evidence_id":data["evidence_id"],
                "source_warnings":warnings, "metric_contracts":{},
                "original_actor_source_rows":list(view.actor_source_rows) if view else [],
                "source_issues":[{"code":i.code,"source_rows":list(i.source_rows)} for i in view.issues] if view else [],
                "excluded_source_rows":[{"source_row_index":p.source_row_index,"reasons":list(p.reasons)} for p in view.excluded_rows] if view else []}
            panels.append(panel)
            if view is None:
                envelopes.append(None); continue
            envelope = metrics.compute_panel_metrics(view); envelopes.append(envelope)
            panel["metric_envelope_limitations"] = deepcopy(envelope["limitations"])
            panel["metric_uncertainty"] = deepcopy(envelope["uncertainty"])
            expected_source = {k:v for k,v in source.items() if k != "dataset_revision"}
            expected_source["frame_reference"] = data_payload["frame_reference"]
            _check(envelope["source"] == expected_source and envelope["metric_version"] == contracts.METRIC_VERSION
                and envelope["evidence_view_version"] == contracts.VIEW_VERSION
                and envelope["source_issue_codes"] == warnings and set(envelope["metrics"]) == set(contracts.METRICS),
                "METRIC_BINDING_MISMATCH")
            for key, metric in envelope["metrics"].items():
                definition, unit, limitation = metrics.DEFINITIONS[key]
                _check(metric["definition"] == definition and metric["unit"] == unit == contracts.METRICS[key], "METRIC_DEFINITION_MISMATCH")
                record = contracts.make_evidence("METRIC",{
                    "source":source, "metric_version":envelope["metric_version"], "evidence_view_version":envelope["evidence_view_version"],
                    "metric_key":key, "unit":unit, "status":metric["status"], "value":metric["value"],
                    "unavailable_reasons":sorted({r["code"] for r in metric["unavailable_reasons"]}),
                    "data_ref":contracts.evidence_reference(data), "required_source_rows":metric["required_source_rows"],
                    "metric_sha256":storyboard._digest(envelope)},origin=_ORIGIN,warnings=warnings)
                records.append(record)
                # Closed Step 2.7 METRIC has no definition/explanation fields.
                # Keep them faithfully in a separate authenticated safe sidecar.
                panel["metric_contracts"][key] = {"definition":definition, "unit":unit,
                    "limitations":deepcopy(metric["limitations"]), "unavailable_reasons":deepcopy(metric["unavailable_reasons"]),
                    "checks":deepcopy(metric["checks"]),
                    "metric_evidence_id":record["evidence_id"], "original_envelope_sha256":record["payload"]["metric_sha256"]}
        visual = {"status":"NOT_REQUESTED", "reason":None}
        if include_visual:
            if any(v is None for v in views):
                visual = {"status":"UNAVAILABLE", "reason":"SELECTED_FRAME_MISSING"}
            else:
                try:
                    record, renderer_warnings = _visual_record(artifacts, views, envelopes, data_records)
                    records.append(record)
                    visual = {"status":"AUTHENTICATED_LOCAL_ARTIFACT", "reason":None,
                        "image_sha256":record["payload"]["image_sha256"],
                        "renderer_provenance_sha256":record["payload"]["renderer_provenance_sha256"],
                        "renderer_warnings":renderer_warnings}
                except storyboard.StoryboardInputError:
                    visual = {"status":"UNAVAILABLE", "reason":"RENDERER_INPUT_UNAVAILABLE"}
                except (FootballEvidenceError, contracts.ContractError, KeyError, TypeError, ValueError, struct.error, AttributeError):
                    visual = {"status":"UNAVAILABLE", "reason":"RENDERER_PROVENANCE_BINDING_FAILED"}
        metadata = {"provider_version":VERSION, "source_edition":"StatsBomb Open Data @"+artifacts.dataset_revision,
            "candidate_id":artifacts.context.candidate_id if artifacts.context else None,
            "dataset_revision":artifacts.dataset_revision, "source_verification_method":METHOD,
            "source_hash_kind":"CANONICAL_PINNED_JSON_RECORDS_NOT_HTTP_BYTES", "raw_http_bytes_retained":False,
            "source_array_hash_encoding":"UTF8_SORTED_KEYS_COMPACT_UNICODE_PRESERVED_FINITE_JSON",
            "derived_artifact_hash_encoding":"UNCHANGED_STORYBOARD_PRODUCER_JSON_SERIALIZER",
            "authentication_scope":"TRUSTED_LOCAL_IMPLEMENTATION_AND_PINNED_SOURCE_NOT_CAMERA_CALIBRATION",
            "panels":panels, "visual":visual,
            "prior_strict_status":artifacts.context.strict_status if artifacts.context else "NOT_ASSESSED",
            "prior_sequence_reasons":list(artifacts.context.reason_codes) if artifacts.context else [],
            "external_ai_transmission":"NOT_AUTHORIZED", "benchmark_status":"NOT_ASSESSED"}
        return AuthenticatedFootballRegistry(records,metadata,_token=_BUILD_TOKEN)


def _visual_record(artifacts, views, envelopes, data_records):
    _check(artifacts.context is not None and len(views) == 3, "GENUINE_CANDIDATE_REQUIRED")
    image = storyboard.render_storyboard(views,envelopes,context=artifacts.context)
    p = image.provenance
    _check(type(image.png) is bytes and image.png.startswith(b"\x89PNG\r\n\x1a\n")
        and struct.unpack(">II",image.png[16:24]) == (2160,1200), "IMAGE_ARTIFACT_MISMATCH")
    image_hash = sha256(image.png).hexdigest()
    _check(image_hash == p["png_sha256"] and p["renderer_version"] == contracts.RENDERER_VERSION
        and p["coordinate_view"] == {"xlim":[0,120],"ylim":[80,0],"transform":"none"}
        and p["canvas_pixels"] == [2160,1200]
        and p["sequence_context"] == json.loads(json.dumps(asdict(artifacts.context)))
        and len(p["panels"]) == 3, "RENDERER_PROVENANCE_MISMATCH")
    panels = []
    for label, view, metric, data, original in zip(("T0","T1","T2"),views,envelopes,data_records,p["panels"]):
        _check(original["label"] == label and original["source"] == metric["source"]
            and original["view_sha256"] == storyboard._digest(asdict(view)) == data["payload"]["view_sha256"]
            and original["metric_results"] == metric and original["metric_sha256"] == storyboard._digest(metric)
            and original["camera_polygon_sha256"] == storyboard._digest(view.camera_polygon) == data["payload"]["visible_region_sha256"]
            and original["observed_source_rows"] == data["payload"]["observed_source_rows"]
            and original["excluded_source_rows"] == [{"source_row_index":p.source_row_index,"reasons":list(p.reasons)} for p in view.excluded_rows]
            and original["source_issue_codes"] == metric["source_issue_codes"], "VISUAL_PANEL_BINDING_MISMATCH")
        panels.append({"label":label, "source":data["payload"]["source"],
            "data_ref":contracts.evidence_reference(data), "metric_sha256":original["metric_sha256"],
            "camera_polygon_sha256":original["camera_polygon_sha256"]})
    record = contracts.make_evidence("VISUAL",{"renderer_version":p["renderer_version"], "image_sha256":image_hash,
        "renderer_provenance_sha256":storyboard._digest(p), "candidate_id":artifacts.context.candidate_id,"panels":panels},
        origin=_ORIGIN,warnings=sorted({w for d in data_records for w in d["warnings"]} | set(artifacts.context.reason_codes)))
    return record, list(image.warnings)


def build_authenticated_football_registry(provider, match_id, *, event_uuids=None, candidate_id=None, include_visual=False):
    _check(type(provider) is TrustedFootballArtifacts, "TRUSTED_FOOTBALL_PROVIDER_REQUIRED")
    return provider.build(match_id,event_uuids=event_uuids,candidate_id=candidate_id,include_visual=include_visual)


def validate_authenticated_football_claim(claim, authenticated):
    """Unchanged kernel verdict under an explicit host-trusted typed boundary."""
    trusted = type(authenticated) is AuthenticatedFootballRegistry
    result = validate_claim(claim, authenticated.registry if trusted else None)
    result["authentication_scope"] = "HOST_AUTHENTICATED_PINNED_FOOTBALL_SNAPSHOT" if trusted else "NOT_AUTHENTICATED"
    return result
