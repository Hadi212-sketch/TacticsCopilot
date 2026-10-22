"""Closed metadata-only evidence contracts. No I/O or source authentication.

Registry pins must come from a trusted local caller, never from an answer model.
Hashes detect substitution against those pins; they do not authenticate reality.
"""
from copy import deepcopy
from hashlib import sha256
import json
import math
import re
from types import MappingProxyType
from urllib.parse import urlsplit
from uuid import UUID

VERSION = "tacticscopilot-evidence-v1"
VIEW_VERSION = "0.1-evidence-view.1"
METRIC_VERSION = "0.1-panel-metrics.1"
RENDERER_VERSION = "0.1-storyboard.1"
DATASET_REVISION = "4b73468fc5b0f1950f9f66fada70ad3a4f9327cb"
CORPUS_SOURCES = {"casal2016-defensive-performance", "fassmeyer2021-situation-labeling",
                  "martens2021-space-control", "welch2021-collective-states"}
METRICS = {"observed_defending_outfield_count": "observed_rows",
           "nearest_observed_defender_distance": "StatsBomb_coordinate_units",
           "observed_defending_cohort_hull_area": "StatsBomb_coordinate_units_squared"}
CATEGORIES = {"DATA", "METRIC", "VISUAL", "LITERATURE"}
FOOTBALL_LIMITS = {"OBSERVED_ONLY", "NO_CONTINUOUS_TRACKING", "ANONYMOUS_SNAPSHOT_ROWS",
                   "UNOBSERVED_NOT_ABSENT", "NO_PRESSURE_OR_CAUSAL_INFERENCE", "SOURCE_REVIEW_REQUIRED"}
LITERATURE_LIMITS = {"LITERATURE_NOT_EVENT_PROOF", "MATHEMATICAL_PARAGRAPHS_OMITTED",
                     "SEMANTIC_ENTAILMENT_NOT_VERIFIED", "INDEPENDENT_SCIENTIFIC_REVIEW_PENDING"}


class ContractError(ValueError):
    """Fixed codes only: never echo untrusted inputs or source-bearing values."""


def require(condition, code="INVALID_EVIDENCE_CONTRACT"):
    if not condition:
        raise ContractError(code)


def closed(value, names):
    require(type(value) is dict and set(value) == set(names.split()))


def text(value, limit=256):
    require(type(value) is str and 0 < len(value) <= limit and value == value.strip()
            and not any(ord(c) < 32 for c in value))


def pattern(value, expression):
    require(type(value) is str and re.fullmatch(expression, value) is not None)


def digest(value):
    pattern(value, r"[0-9a-f]{64}")


def integer(value, minimum=0, maximum=99999999):
    require(type(value) is int and minimum <= value <= maximum)


def number(value):
    require(type(value) in (int, float) and 0 <= value <= 1e9 and math.isfinite(value))


def bounded(value, depth=0):
    require(depth <= 12, "INPUT_LIMIT")
    if type(value) is dict:
        require(len(value) <= 32 and all(type(k) is str and len(k) <= 96 for k in value), "INPUT_LIMIT")
        for item in value.values(): bounded(item, depth+1)
    elif type(value) is list:
        require(len(value) <= 256, "INPUT_LIMIT")
        for item in value: bounded(item, depth+1)
    elif type(value) is str:
        require(len(value) <= 2048, "INPUT_LIMIT")
    elif type(value) in (int, float):
        require(abs(value) <= 1e12 and math.isfinite(value), "INPUT_LIMIT")
    else:
        require(value is None or type(value) is bool, "INVALID_JSON_TYPE")


def canonical(value):
    bounded(value)
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def fingerprint(value):
    return sha256(canonical(value)).hexdigest()


def codes(value):
    require(type(value) is list and len(value) <= 64 and value == sorted(set(value)))
    for code in value: pattern(code, r"[A-Z][A-Z0-9_]{0,95}")


def rows(value):
    require(type(value) is list and len(value) <= 128 and value == sorted(set(value)))
    for item in value: integer(item, 0, 127)


def source(value):
    closed(value, "dataset_revision match_id event_uuid index period timestamp actor_team_id")
    pattern(value["dataset_revision"], r"[0-9a-f]{40}")
    for key in ("match_id", "index", "actor_team_id"): integer(value[key], 1)
    integer(value["period"], 1, 5)
    text(value["event_uuid"], 36)
    try:
        require(str(UUID(value["event_uuid"])) == value["event_uuid"])
    except ValueError:
        raise ContractError("INVALID_EVENT_UUID") from None
    pattern(value["timestamp"], r"\d{2}:[0-5]\d:[0-5]\d\.\d{3}")


def locator(value):
    closed(value, "format element_path element_id physical_page_index printed_page_label")
    require(value["format"] == "JATS_XML" and value["physical_page_index"] is None and value["printed_page_label"] is None)
    # jats-body-v1 walks only sec/list/list-item containers. Headings are
    # emitted only as the first title of a section; membership needs the gate.
    pattern(value["element_path"], r"article/body/(?:(?:sec|list|list-item)\[[1-9][0-9]*\]/)*(?:(?:sec|p)\[[1-9][0-9]*\]|sec\[[1-9][0-9]*\]/title\[1\])")
    if value["element_id"] is not None: text(value["element_id"], 128)


def reference(value):
    closed(value, "category evidence_id fingerprint source_version locator")
    require(value["category"] in CATEGORIES)
    digest(value["fingerprint"])
    require(value["evidence_id"] == value["category"]+":"+value["fingerprint"])
    text(value["source_version"], 128)
    if value["category"] == "LITERATURE": locator(value["locator"])
    else: require(value["locator"] is None)


def source_version(record):
    payload = record["payload"]
    return {"DATA": lambda: payload["source"]["dataset_revision"],
            "METRIC": lambda: payload["metric_version"], "VISUAL": lambda: payload["renderer_version"],
            "LITERATURE": lambda: payload["bibliography"]["edition"]}[record["category"]]()


def evidence_reference(record, selected_locator=None):
    validate_evidence_record(record)
    result = {"category": record["category"], "evidence_id": record["evidence_id"],
              "fingerprint": record["evidence_id"].split(":")[1], "source_version": source_version(record),
              "locator": deepcopy(selected_locator)}
    reference(result)
    return result


def _data(p):
    closed(p, "source events_sha256 frames_sha256 view_version observation_status frame_reference view_sha256 visible_region_sha256 observed_source_rows defending_outfield_rows actor_source_row actor_correspondence")
    source(p["source"])
    for key in ("events_sha256", "frames_sha256"): digest(p[key])
    require(p["view_version"] == VIEW_VERSION and type(p["actor_correspondence"]) is bool)
    require(p["observation_status"] in {"AVAILABLE", "FRAME_MISSING", "UNAVAILABLE"})
    rows(p["observed_source_rows"]); rows(p["defending_outfield_rows"])
    require(set(p["defending_outfield_rows"]) <= set(p["observed_source_rows"]))
    if p["observation_status"] == "AVAILABLE":
        closed(p["frame_reference"], "collection match_id event_uuid")
        require(p["frame_reference"] == {"collection": "three-sixty", "match_id": p["source"]["match_id"], "event_uuid": p["source"]["event_uuid"]})
        digest(p["view_sha256"]); digest(p["visible_region_sha256"])
        if p["actor_source_row"] is not None:
            integer(p["actor_source_row"], 0, 127)
            require(p["actor_source_row"] in p["observed_source_rows"] and p["actor_source_row"] not in p["defending_outfield_rows"])
        if p["actor_correspondence"]: require(p["actor_source_row"] is not None)
    else:
        require(all(p[k] is None for k in ("frame_reference", "view_sha256", "visible_region_sha256", "actor_source_row"))
                and not p["observed_source_rows"] and not p["defending_outfield_rows"] and not p["actor_correspondence"])


def _metric(p):
    closed(p, "source metric_version evidence_view_version metric_key unit status value unavailable_reasons data_ref required_source_rows metric_sha256")
    source(p["source"]); reference(p["data_ref"])
    require(p["data_ref"]["category"] == "DATA" and p["metric_version"] == METRIC_VERSION
            and p["evidence_view_version"] == VIEW_VERSION and p["metric_key"] in METRICS
            and p["unit"] == METRICS[p["metric_key"]] and p["status"] in {"AVAILABLE", "UNAVAILABLE"})
    codes(p["unavailable_reasons"]); digest(p["metric_sha256"])
    closed(p["required_source_rows"], "defenders actor"); rows(p["required_source_rows"]["defenders"])
    if p["required_source_rows"]["actor"] is not None: integer(p["required_source_rows"]["actor"], 0, 127)
    if p["status"] == "AVAILABLE":
        number(p["value"]); require(not p["unavailable_reasons"])
        if p["metric_key"] == "observed_defending_outfield_count": integer(p["value"], 0, 128)
        if p["metric_key"] == "observed_defending_cohort_hull_area": require(p["value"] > 1e-6)
    else: require(p["value"] is None and bool(p["unavailable_reasons"]))


def _visual(p):
    closed(p, "renderer_version image_sha256 renderer_provenance_sha256 candidate_id panels")
    require(p["renderer_version"] == RENDERER_VERSION)
    digest(p["image_sha256"]); digest(p["renderer_provenance_sha256"])
    text(p["candidate_id"], 64)
    require(type(p["panels"]) is list and len(p["panels"]) == 3)
    for label, panel in zip(("T0", "T1", "T2"), p["panels"]):
        closed(panel, "label source data_ref metric_sha256 camera_polygon_sha256")
        require(panel["label"] == label); source(panel["source"]); reference(panel["data_ref"])
        require(panel["data_ref"]["category"] == "DATA")
        digest(panel["metric_sha256"]); digest(panel["camera_polygon_sha256"])
    sources = [panel["source"] for panel in p["panels"]]
    require(all(len({s[key] for s in sources}) == 1 for key in ("match_id", "dataset_revision", "period", "actor_team_id")))
    require(len({s["event_uuid"] for s in sources}) == 3)
    require(all(a["index"] < b["index"] and a["timestamp"] < b["timestamp"] for a, b in zip(sources, sources[1:])))
    require(p["candidate_id"] == f"{sources[0]['match_id']}:{sources[0]['period']}:{sources[0]['event_uuid']}")


def _literature(p):
    closed(p, "bibliography chunk_id original_sha256 normalized_document_sha256 text_sha256 start end locators manifest_sha256 source_snapshot_sha256 extractor_config_sha256 chunker_config_sha256 document_exclusions_sha256 omitted_mathematical_paragraphs rights scientific_status content_kind derivation_status derived_record_sha256")
    b = p["bibliography"]
    closed(b, "source_id title authors year doi canonical_url edition")
    pattern(b["source_id"], r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
    text(b["title"], 512); text(b["edition"], 128); integer(b["year"], 1900, 2100)
    require(type(b["authors"]) is list and 1 <= len(b["authors"]) <= 64)
    for author in b["authors"]: text(author, 128)
    if b["doi"] is not None: pattern(b["doi"], r"10\.\d{4,9}/[^\s]{1,128}")
    text(b["canonical_url"], 512); url = urlsplit(b["canonical_url"])
    require(url.scheme == "https" and bool(url.hostname) and not url.username and not url.password and not url.fragment)
    for key in ("original_sha256", "normalized_document_sha256", "text_sha256", "manifest_sha256", "source_snapshot_sha256",
                "extractor_config_sha256", "chunker_config_sha256", "document_exclusions_sha256"): digest(p[key])
    integer(p["start"]); integer(p["end"], 1); require(p["start"] < p["end"])
    integer(p["omitted_mathematical_paragraphs"], 0, 10000)
    require(p["chunk_id"] == f"{b['source_id']}:{p['normalized_document_sha256']}:{p['start']}-{p['end']}:{p['chunker_config_sha256']}")
    require(type(p["locators"]) is list and 1 <= len(p["locators"]) <= 64)
    for loc in p["locators"]: locator(loc)
    require(len({fingerprint(loc) for loc in p["locators"]}) == len(p["locators"]))
    require(p["rights"] == {"status": "CC_BY_4_0", "local_text_processing": "CONDITIONAL", "external_ai_transmission": "NOT_AUTHORIZED"}
            and p["scientific_status"] == "REVIEW_REQUIRED")
    require(p["content_kind"] in {"ORIGINAL_CHUNK", "STRUCTURAL_CONTEXT_V1", "LOCAL_LLM_CONTEXT_PILOT_V1"})
    if p["content_kind"] == "ORIGINAL_CHUNK":
        require(p["derivation_status"] == "ORIGINAL_REVIEW_REQUIRED" and p["derived_record_sha256"] is None)
    else:
        digest(p["derived_record_sha256"])
        require(p["derivation_status"] in {"GENERATED_REVIEW_REQUIRED", "REJECTED", "UNAVAILABLE"})


def validate_evidence_record(record):
    try:
        require(len(canonical(record)) <= 32768, "INPUT_LIMIT")
        closed(record, "schema_version category evidence_id origin payload warnings limitations external_ai_transmission")
        require(record["schema_version"] == VERSION and record["category"] in CATEGORIES)
        allowed = {"SYNTHETIC_TEST", "VERIFIED_LOCAL_CORPUS" if record["category"] == "LITERATURE" else "AUTHENTICATED_LOCAL_ADAPTER"}
        require(record["origin"] in allowed and record["external_ai_transmission"] == "NOT_AUTHORIZED")
        codes(record["warnings"]); codes(record["limitations"])
        required = LITERATURE_LIMITS if record["category"] == "LITERATURE" else FOOTBALL_LIMITS
        require(required <= set(record["limitations"]))
        {"DATA": _data, "METRIC": _metric, "VISUAL": _visual, "LITERATURE": _literature}[record["category"]](record["payload"])
        if record["origin"] == "VERIFIED_LOCAL_CORPUS":
            require(record["payload"]["bibliography"]["source_id"] in CORPUS_SOURCES)
        elif record["origin"] == "AUTHENTICATED_LOCAL_ADAPTER":
            sources = ([panel["source"] for panel in record["payload"]["panels"]] if record["category"] == "VISUAL"
                       else [record["payload"]["source"]])
            require(all(s["dataset_revision"] == DATASET_REVISION for s in sources))
        payload = {k: v for k, v in record.items() if k != "evidence_id"}
        require(record["evidence_id"] == record["category"]+":"+fingerprint(payload), "EVIDENCE_FINGERPRINT_MISMATCH")
    except (KeyError, TypeError, ValueError, OverflowError, RecursionError):
        raise ContractError("INVALID_EVIDENCE_CONTRACT") from None


def make_evidence(category, payload, *, origin="SYNTHETIC_TEST", warnings=()):
    """Construct an untrusted record. This helper never grants registry trust."""
    require(category in CATEGORIES)
    record = {"schema_version": VERSION, "category": category, "origin": origin, "payload": deepcopy(payload),
              "warnings": sorted(set(warnings)), "limitations": sorted(LITERATURE_LIMITS if category == "LITERATURE" else FOOTBALL_LIMITS),
              "external_ai_transmission": "NOT_AUTHORIZED"}
    record["evidence_id"] = category+":"+fingerprint(record)
    validate_evidence_record(record)
    return record


class EvidenceRegistry:
    """Immutable validated snapshot bound to separately supplied trusted pins.

    Trust in an adapter/catalog is supplied by the caller, not inferred from
    a label, a self-hash or successful JSON validation. No records are fetched.
    """
    def __init__(self, records, trusted_fingerprints):
        try:
            require(type(records) is list and len(records) <= 256 and type(trusted_fingerprints) is dict)
            require(sum(len(canonical(r)) for r in records) <= 2*1024*1024, "INPUT_LIMIT")
            values = {}
            for record in records:
                validate_evidence_record(record)
                key = record["evidence_id"]
                require(key not in values and trusted_fingerprints.get(key) == key.split(":")[1], "UNTRUSTED_OR_DUPLICATE_EVIDENCE")
                values[key] = canonical(record)
            require(set(trusted_fingerprints) == set(values))
            require(len({r["origin"] == "SYNTHETIC_TEST" for r in records}) <= 1, "SYNTHETIC_REAL_MIX_FORBIDDEN")
            self.__records = MappingProxyType(values)
            for raw in values.values(): self._links(json.loads(raw))
        except (KeyError, TypeError, ValueError, OverflowError, RecursionError):
            raise ContractError("INVALID_OR_UNTRUSTED_REGISTRY") from None

    def resolve(self, ref):
        reference(ref)
        raw = self.__records.get(ref["evidence_id"])
        if raw is None: return None
        record = json.loads(raw)
        require(record["category"] == ref["category"] and source_version(record) == ref["source_version"], "REFERENCE_VERSION_MISMATCH")
        if record["category"] == "LITERATURE":
            require(ref["locator"] in record["payload"]["locators"], "FABRICATED_OR_SUBSTITUTED_LOCATOR")
        return record

    def _links(self, record):
        category, p = record["category"], record["payload"]
        if category not in {"METRIC", "VISUAL"}: return
        panels = [p] if category == "METRIC" else p["panels"]
        for panel in panels:
            data = self.resolve(panel["data_ref"])
            require(data is not None and data["origin"] == record["origin"] and data["payload"]["source"] == panel["source"], "SOURCE_LINK_MISMATCH")
            require(set(data["warnings"]) <= set(record["warnings"]), "SOURCE_WARNINGS_DROPPED")
            d = data["payload"]
            if category == "METRIC":
                require(p["required_source_rows"] == {"defenders": d["defending_outfield_rows"], "actor": d["actor_source_row"]})
                if p["status"] == "AVAILABLE":
                    require(d["observation_status"] == "AVAILABLE" and d["actor_correspondence"])
                    require(set(data["warnings"]) <= {"OUTSIDE_CAMERA", "OUTSIDE_PITCH"})
                    if p["metric_key"] == "observed_defending_outfield_count": require(p["value"] == len(d["defending_outfield_rows"]))
                    else: require(bool(d["defending_outfield_rows"]))
                    if p["metric_key"] == "observed_defending_cohort_hull_area": require(len(d["defending_outfield_rows"]) >= 3)
            else:
                require(d["observation_status"] == "AVAILABLE" and d["actor_correspondence"]
                        and "POSSIBLE_ORIENTATION" not in data["warnings"]
                        and panel["camera_polygon_sha256"] == d["visible_region_sha256"])
