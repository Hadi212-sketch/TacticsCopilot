"""Bounded tactical analysis: host facts, defined proxies, unconfirmed hypotheses.

The model selects catalog aliases and categorical proposals. It cannot create
values, evidence IDs, citations, prose, trust pins or verified interpretations.
No semantic entailment or causal identification is claimed by this gate.
"""
from copy import deepcopy
import json
from .document_extraction import config_hash
from .tactical_event_context import TacticalCase, MOVEMENT_UNKNOWN, WARNINGS
from .tactical_geometry import require, TacticalError

VERSION="bounded-tactical-interpretation-v1"
SCOPE_VALIDATION_VERSION="positive-proximity-basis-v1"
QUESTIONS={"Was the attacker under defensive pressure?":"PRESSURE",
           "How did the defenders move?":"MOVEMENT",
           "Why did the attack succeed?":"OUTCOME"}
HYPOTHESES={
    "LOCAL_PROXIMITY_MAY_LIMIT_OPTIONS":"Nearby observed opponents may constrain options; distance alone does not establish pressure or causation.",
    "RECORDED_PRESSURE_MAY_CONSTRAIN_ACTION":"The source pressure annotation is consistent with constrained action; its causal effect is not identified.",
    "VISIBLE_CORRIDOR_MAY_BE_CONTESTED":"An observed defender near the recorded pass segment may be relevant to contesting that path; timing and unseen players remain unknown.",
    "OTHER_UNOBSERVED_FACTORS":"Unobserved teammates, defenders, execution quality and decision timing are competing possible factors; none is established here."}
PROPOSAL_FIELDS={"family","facts","proxies","hypotheses","pressure","movement","causality","uncertainty"}


def _verified_case(case):
    require(type(case) is TacticalCase,"TRUSTED_TACTICAL_CASE_REQUIRED")
    s=case.summary()
    require(s["origin"]=="AUTHENTICATED_LOCAL_PINNED_SOURCE" and s["strict_screen"]=="REJECT"
            and s["benchmark"]=="NOT_ASSESSED" and s["scientific_status"]=="REVIEW_REQUIRED"
            and s["human_review"]=="PENDING" and s["external_ai_transmission"]=="NOT_AUTHORIZED","CASE_RESTRICTION_CHANGED")
    current=case.bundle.safe_summary()
    require(current["numeric_claims"]==s["original_numeric_claims"],"ORIGINAL_NUMERIC_EVIDENCE_CHANGED")
    require(all(c["validation"] and c["validation"]["status"]=="VERIFIED_DETERMINISTIC_FACT" for c in current["numeric_claims"]),
            "ORIGINAL_CLAIM_VERIFICATION_FAILED")
    require([p["event_uuid"] for p in s["panels"]]==[p["event_uuid"] for p in
            case.image.metadata()["source_panels"]],"SOURCE_PANEL_BINDING_CHANGED")
    return s


def catalog(case):
    s=_verified_case(case);items={}
    for i,c in enumerate(s["original_numeric_claims"]):
        items[f"F{i}"]={"class":"VERIFIED_DETERMINISTIC_MEASUREMENT","kind":c["metric_key"],"value":c["value"],
                       "unit":c["unit"],"source":c["source"],"evidence_ids":c["evidence_ids"],
                       "original_kernel_status":c["validation"]["status"]}
    for i,p in enumerate(s["panels"]):
        context=p["event_context"];g=p["geometry"]
        require(config_hash(g)==p["geometry_sha256"],"GEOMETRY_CHANGED")
        items[f"E{i}"]={"class":"VERIFIED_SOURCE_FACT","kind":"PROVIDER_EVENT_ANNOTATION",
                        "source":context["source"],"event_sha256":context["event_sha256"],
                        "action_type":context["action_type"],"under_pressure":context["under_pressure"],
                        "outcome":context["outcome"],"outcome_status":context["outcome_status"],
                        "endpoint_displacement":context["endpoint_displacement"],
                        "scope":"SOURCE_RECORDED_NOT_INDEPENDENT_ANNOTATION_TRUTH"}
        items[f"G{i}"]={"class":"DEFINED_GEOMETRIC_PROXY","kind":"OBSERVED_SPATIAL_INDICATORS",
                        "source":context["source"],"geometry_sha256":p["geometry_sha256"],
                        "status":g["status"],"unit":g["unit"],"configuration":g["configuration"],"indicators":g["indicators"],
                        "scope":g["scope"]}
    return items


def schema(items):
    facts=[k for k,v in items.items() if v["class"]!="DEFINED_GEOMETRIC_PROXY"]
    proxies=[k for k,v in items.items() if v["class"]=="DEFINED_GEOMETRIC_PROXY"]
    def arr(values):return {"type":"array","maxItems":12,"uniqueItems":True,"items":{"type":"string","enum":values}}
    props={"family":{"type":"string","enum":["PRESSURE","MOVEMENT","OUTCOME","ABSTAIN"]},
           "facts":arr(facts),"proxies":arr(proxies),"hypotheses":arr(list(HYPOTHESES)),
           "pressure":{"type":"string","enum":["SOURCE_RECORDED","PROXIMITY_ONLY","UNKNOWN","ABSENT"]},
           "movement":{"type":"string","enum":["NOT_IDENTIFIABLE","ACTOR_ENDPOINT_ONLY","TRACKED_DEFENDERS"]},
           "causality":{"type":"string","enum":["NOT_IDENTIFIED","ESTABLISHED"]},
           "uncertainty":{"type":"string","const":"PRESENT"}}
    return {"type":"object","additionalProperties":False,"properties":props,"required":list(props)}


def parse_proposal(raw,items):
    require(type(raw) is str and len(raw.encode())<=4096,"INVALID_TACTICAL_JSON")
    def unique(pairs):
        result={}
        for k,v in pairs:
            require(k not in result,"DUPLICATE_TACTICAL_FIELD");result[k]=v
        return result
    try:value=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,TypeError):raise TacticalError("INVALID_TACTICAL_JSON") from None
    require(type(value) is dict and set(value)==PROPOSAL_FIELDS,"INVALID_TACTICAL_FIELDS")
    for key,field in schema(items)["properties"].items():
        v=value[key]
        if field["type"]=="array":
            require(type(v) is list and len(v)<=12 and all(type(x) is str for x in v)
                    and len(set(v))==len(v) and all(x in field["items"]["enum"] for x in v),"INVENTED_TACTICAL_REFERENCE")
        else:require(type(v) is str and (v==field["const"] if "const" in field else v in field["enum"]),"INVALID_TACTICAL_CATEGORY")
    return value


def adjudicate(proposal,items,expected_family):
    """Pure scope gate, usable on independent synthetic catalogs in tests.

    Only catalog() from a sealed case is a real trust authority. This function
    alone never authenticates a caller-provided catalog or creates a fact.
    """
    value=parse_proposal(json.dumps(proposal),items);errors=[]
    if value["family"] not in (expected_family,"ABSTAIN"):errors.append("QUESTION_FAMILY_MISMATCH")
    if value["causality"]!="NOT_IDENTIFIED":errors.append("UNSUPPORTED_CAUSAL_PROMOTION")
    if value["movement"]=="TRACKED_DEFENDERS":errors.append("FALSE_PLAYER_TRACKING_PROMOTION")
    events=[items[k] for k in value["facts"] if k.startswith("E")]
    proxies=[items[k] for k in value["proxies"]]
    recorded=any(e.get("under_pressure")=="RECORDED_TRUE" for e in events)
    if value["pressure"]=="SOURCE_RECORDED" and not recorded:errors.append("UNSUPPORTED_SOURCE_PRESSURE_ASSERTION")
    if value["pressure"]=="ABSENT":errors.append("UNSUPPORTED_PRESSURE_ABSENCE")
    if value["pressure"]=="PROXIMITY_ONLY" and not any(_observed_basis(p) for p in proxies):
        errors.append("MISSING_PROXIMITY_EVIDENCE")
    if value["movement"]=="ACTOR_ENDPOINT_ONLY" and not any(e.get("endpoint_displacement",{} ) and
            e["endpoint_displacement"]["kind"]=="KNOWN_ACTOR_CARRY_ENDPOINT_DISPLACEMENT" for e in events):
        errors.append("MISSING_ACTOR_MOVEMENT_EVIDENCE")
    for h in value["hypotheses"]:
        if h=="RECORDED_PRESSURE_MAY_CONSTRAIN_ACTION" and not recorded:errors.append("HYPOTHESIS_PRESSURE_BASIS_MISSING")
        if h=="LOCAL_PROXIMITY_MAY_LIMIT_OPTIONS" and not any(_near_basis(p) for p in proxies):
            errors.append("HYPOTHESIS_GEOMETRY_BASIS_MISSING")
        if h=="VISIBLE_CORRIDOR_MAY_BE_CONTESTED" and not any(p.get("indicators") and
                p["indicators"]["recorded_pass_segment"].get("interior_corridor_observed_defenders",0)>0 for p in proxies):
            errors.append("HYPOTHESIS_CORRIDOR_BASIS_MISSING")
    if value["family"]=="ABSTAIN" and any(value[k] for k in ("facts","proxies","hypotheses")):
        errors.append("INCONSISTENT_ABSTENTION")
    return sorted(set(errors))


def _near_basis(proxy):
    if proxy.get("status")!="AVAILABLE":return False
    if proxy.get("proximity_present") is True:return True  # synthetic test catalog only
    indicators=proxy.get("indicators") or {}
    return any(type(r.get("inclusive_count")) is int and r["inclusive_count"]>0
               for r in indicators.get("observed_defenders_within_radii",[]))


def _observed_basis(proxy):
    if proxy.get("status")!="AVAILABLE":return False
    if proxy.get("proximity_present") is True:return True
    return sum((proxy.get("indicators") or {}).get("quadrant_counts_relative_to_actor",{}).values())>0


def interpret_tactical_proposal(question,case,raw,*,citations=None,visual_record=None):
    require(type(question) is str and question in QUESTIONS,"UNKNOWN_QUESTION_POLICY")
    items=catalog(case);s=case.summary();family=QUESTIONS[question]
    value=parse_proposal(raw,items);errors=adjudicate(value,items,family)
    result={"version":VERSION,"scope_validation_version":SCOPE_VALIDATION_VERSION,"case_id":case.case_id,"question":question,
            "proposal_sha256":config_hash(value),"proposal_authority":"UNTRUSTED_CANDIDATE_NOT_SOURCE_EVIDENCE",
            "status":"ABSTAIN" if errors or value["family"]=="ABSTAIN" else "QUALIFIED_ANALYSIS",
            "rejections":errors,"observed_event_facts":[],"verified_measurements":[],"derived_tactical_indicators":[],
            "plausible_interpretation":[],"competing_alternatives":[],"literature_citations":[],
            "visual_candidate":None,"missing_evidence":[MOVEMENT_UNKNOWN,"CAUSAL_EFFECT_NOT_IDENTIFIED","FULL_TEAM_NOT_OBSERVED"],
            "warnings":sorted(set(s["warnings"])|{"LITERATURE_MATHEMATICAL_OMISSIONS_80"}),"strict_screen":"REJECT","benchmark":"NOT_ASSESSED","human_review":"PENDING",
            "scientific_status":"REVIEW_REQUIRED","external_ai_transmission":"NOT_AUTHORIZED","semantic_entailment":"NOT_EVALUATED"}
    if errors or value["family"]=="ABSTAIN":return result
    for alias in value["facts"]:
        item=deepcopy(items[alias]);item["catalog_alias"]=alias
        result["verified_measurements" if alias.startswith("F") else "observed_event_facts"].append(item)
    result["derived_tactical_indicators"]=[dict(deepcopy(items[k]),catalog_alias=k) for k in value["proxies"]]
    # Fixed conditional wording, with explicit bindings; no unreviewed model
    # prose or invented values can be laundered through an authenticated ID.
    for h in value["hypotheses"]:
        result["plausible_interpretation"].append({"class":"TACTICAL_HYPOTHESIS_UNCONFIRMED","code":h,
            "statement":HYPOTHESES[h],"evidence_aliases":value["facts"]+value["proxies"],"review":"PENDING"})
    if family=="MOVEMENT":
        result["plausible_interpretation"].append({"class":"UNSUPPORTED_OR_ABSTAIN","code":MOVEMENT_UNKNOWN,
                "statement":"Separate visible cohorts may be compared; no anonymous defender is linked across frames.",
                "evidence_aliases":value["facts"]+value["proxies"]})
    if family=="OUTCOME":
        result["plausible_interpretation"].append({"class":"EVIDENCE_SUPPORTED_INTERPRETATION_REVIEW_REQUIRED",
            "code":"ACCOMPANYING_CONDITIONS_ONLY","statement":"Recorded actions and observed conditions describe this sequence; success and its cause must not be assumed from the question.",
            "evidence_aliases":value["facts"]+value["proxies"]})
    result["competing_alternatives"]=[{"class":"TACTICAL_HYPOTHESIS_UNCONFIRMED","code":"OTHER_UNOBSERVED_FACTORS",
            "statement":HYPOTHESES["OTHER_UNOBSERVED_FACTORS"],"evidence_aliases":[],"review":"PENDING"}]
    # Citations are reauthenticated metadata, never a supplied list of guesses.
    if citations is not None:
        from .literature_evidence_adapter import TrustedLiteratureCorpus,search_tactical_literature_local
        require(type(citations) is TrustedLiteratureCorpus,"TRUSTED_LITERATURE_REQUIRED")
        found=search_tactical_literature_local("defensive transition spatial organization",top_k=3,trusted_corpus=citations)
        result["literature_citations"]=found
    if visual_record is not None:
        from .tactical_visual_evaluation import safe_visual_record
        safe=safe_visual_record(visual_record)
        require(visual_record["image"]["parent_binding_id"]==case.image.binding_id,"VISUAL_CASE_MISMATCH")
        result["visual_candidate"]=safe
    result["result_sha256"]=config_hash(result)
    return result


def host_analysis_control(question,case,*,citations=None):
    """Engineering control: deterministic host analysis, explicitly NOT LLM success.

    This keeps useful source facts accessible when all candidate proposals fail.
    No invented gold model label is substituted into a model evaluation record.
    """
    require(question in QUESTIONS,"UNKNOWN_QUESTION_POLICY")
    items=catalog(case);family=QUESTIONS[question]
    events=[k for k in items if k.startswith("E")]
    proxies=[k for k in items if k.startswith("G") and items[k]["status"]=="AVAILABLE"]
    facts=[k for k in items if k.startswith("F")]
    if family=="PRESSURE":facts=[k for k in facts if items[k]["kind"]!="observed_defending_cohort_hull_area"]
    elif family=="MOVEMENT":facts=[k for k in facts if items[k]["kind"]!="nearest_observed_defender_distance"]
    recorded=any(items[k]["under_pressure"]=="RECORDED_TRUE" for k in events)
    hypotheses=[]
    if recorded:hypotheses.append("RECORDED_PRESSURE_MAY_CONSTRAIN_ACTION")
    if any(_near_basis(items[k]) for k in proxies):hypotheses.append("LOCAL_PROXIMITY_MAY_LIMIT_OPTIONS")
    if any(items[k]["indicators"]["recorded_pass_segment"].get("interior_corridor_observed_defenders",0)>0 for k in proxies):
        hypotheses.append("VISIBLE_CORRIDOR_MAY_BE_CONTESTED")
    proposal={"family":family,"facts":events+facts,"proxies":proxies,"hypotheses":hypotheses,
              "pressure":"SOURCE_RECORDED" if recorded else "PROXIMITY_ONLY" if any(_observed_basis(items[k]) for k in proxies) else "UNKNOWN",
              "movement":"NOT_IDENTIFIABLE","causality":"NOT_IDENTIFIED","uncertainty":"PRESENT"}
    result=interpret_tactical_proposal(question,case,json.dumps(proposal),citations=citations)
    result.pop("result_sha256",None)
    result["origin"]="DETERMINISTIC_HOST_CONTROL_NOT_MODEL_ANALYTICAL_SUCCESS"
    result["model_execution"]="NONE_HOST_CONTROL"
    result["result_sha256"]=config_hash(result)
    return result
