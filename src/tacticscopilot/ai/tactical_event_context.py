"""Authenticated event context and sealed local tactical case; no model authority.

This adapter is separate from the unchanged original DATA/METRIC/VISUAL kernel.
Source-bearing events/views remain private; summary returns no coordinates.
"""
from copy import deepcopy
from dataclasses import asdict, dataclass
import json
import re
from uuid import UUID
from tacticscopilot import mcp_tools
from tacticscopilot.evidence_view import build_evidence_view
from tacticscopilot.integration.football_evidence_adapter import TrustedFootballArtifacts
from . import local_visual_grounding as visual
from .document_extraction import config_hash
from .tactical_geometry import derive_geometry, point, require, TacticalError

VERSION = "authenticated-tactical-event-context-v1"
MOVEMENT_UNKNOWN = "PLAYER_MOVEMENT_NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE"
_TOKEN = object()
WARNINGS = ["CAMERA_COHORT_NOT_WHOLE_TEAM", "NEAREST_OBSERVED_NOT_NEAREST_ACTUAL",
            "PROXIMITY_NOT_PRESSURE", "GEOMETRIC_CORRIDOR_NOT_PASS_SUCCESS",
            MOVEMENT_UNKNOWN, "ACCOMPANYING_CONDITION_NOT_CAUSE", "SOURCE_ANNOTATIONS_REVIEW_REQUIRED"]


def event_context(event, known_events):
    """Pure projection, not an authentication gate. Explicit absent/false states."""
    require(type(event) is dict and type(known_events) is dict, "INVALID_EVENT_CONTEXT")
    for key in ("id", "index", "period", "timestamp", "type", "team"):
        require(key in event, "MISSING_EVENT_CONTEXT_FIELD")
    require(type(event["id"]) is str and re.fullmatch(r"[0-9a-f-]{36}",event["id"])
            and type(event["index"]) is int and event["index"] > 0
            and type(event["period"]) is int and 1 <= event["period"] <= 5
            and type(event["timestamp"]) is str and re.fullmatch(r"\d{2}:[0-5]\d:[0-5]\d\.\d{3}",event["timestamp"]),
            "INVALID_EVENT_IDENTITY")
    try:
        require(str(UUID(event["id"]))==event["id"],"INVALID_EVENT_UUID")
    except ValueError:raise TacticalError("INVALID_EVENT_UUID") from None
    require(type(event.get("match_id")) is int and event["match_id"]>0
            and type(event["type"]) is dict and set(event["type"])=={"id","name"}
            and type(event["type"]["id"]) is int and event["type"]["id"]>0
            and type(event["team"]) is dict and type(event["team"].get("id")) is int
            and event["team"]["id"]>0,"INVALID_EVENT_SOURCE_FIELDS")
    typ = event["type"].get("name")
    require(typ in {"Pressure","Pass","Ball Receipt*","Carry","Dribble","Shot","Ball Recovery","Interception",
                    "Dispossessed","Duel","Foul Won","Foul Committed","Clearance","Block","Goal Keeper",
                    "Miscontrol","50/50","Tactical Shift","Substitution","Half Start","Half End","Starting XI",
                    "Bad Behaviour","Injury Stoppage","Player On","Player Off","Referee Ball-Drop","Shield","Offside","Error"},
            "UNSUPPORTED_EVENT_TYPE")
    pressure = "NOT_RECORDED"
    if "under_pressure" in event:
        require(type(event["under_pressure"]) is bool, "MALFORMED_PRESSURE_FLAG")
        pressure = "RECORDED_TRUE" if event["under_pressure"] else "RECORDED_FALSE"
    action = {"Pass":"pass","Carry":"carry","Shot":"shot","Dribble":"dribble",
              "Ball Receipt*":"ball_receipt","Interception":"interception","Duel":"duel"}.get(typ)
    payload = event.get(action,{}) if action else {}
    require(type(payload) is dict, "MALFORMED_ACTION_CONTEXT")
    outcome = payload.get("outcome")
    require(outcome is None or (type(outcome) is dict and set(outcome)=={"id","name"}
            and type(outcome["id"]) is int and type(outcome["name"]) is str and len(outcome["name"])<=80),
            "MALFORMED_RECORDED_OUTCOME")
    related = event.get("related_events",[])
    require(type(related) is list and len(related)<=128
            and all(type(uid) is str and re.fullmatch(r"[0-9a-f-]{36}",uid) for uid in related)
            and len(set(related))==len(related), "INVALID_EVENT_RELATIONS")
    try:
        require(all(str(UUID(uid))==uid for uid in related),"INVALID_RELATED_UUID")
    except ValueError:raise TacticalError("INVALID_RELATED_UUID") from None
    relations = [{"event_uuid":uid,"status":"RESOLVED" if uid in known_events else "MISSING_REFERENCED_EVENT"}
                 for uid in related]
    displacement = None
    if typ in ("Carry","Pass") and point(event.get("location")) and point(payload.get("end_location")):
        import math
        displacement = {"kind":"KNOWN_ACTOR_CARRY_ENDPOINT_DISPLACEMENT" if typ=="Carry" else "RECORDED_BALL_PASS_ENDPOINT_DISPLACEMENT",
                        "value":math.dist(event["location"],payload["end_location"]),
                        "unit":"StatsBomb_coordinate_units", "continuous_path_known":False}
    source = {k:event[k] for k in ("match_id","index","period","timestamp")}
    source.update(event_uuid=event["id"],dataset_revision=mcp_tools.REVISION)
    return {"version":VERSION,"source":source,"event_sha256":config_hash({k:v for k,v in event.items() if k!="match_id"}),
            "action_type":deepcopy(event["type"]),"actor_team_id":event["team"]["id"],
            "actor_player_id":event.get("player",{}).get("id"),"possession_id":event.get("possession"),
            "under_pressure":pressure,"is_recorded_pressure_event":typ=="Pressure",
            "outcome":deepcopy(outcome),"outcome_status":"EXPLICIT_RECORDED_OUTCOME" if outcome else "NOT_RECORDED",
            "related_events":relations,"endpoint_displacement":displacement,
            "anonymous_defender_movement":MOVEMENT_UNKNOWN,
            "scientific_status":"REVIEW_REQUIRED","external_ai_transmission":"NOT_AUTHORIZED"}


@dataclass(frozen=True, init=False, repr=False)
class TacticalCase:
    _content: bytes
    case_id: str
    image: visual.TrustedVisualInput
    bundle: object

    def __init__(self, content, image, bundle, *, _token=None):
        require(_token is _TOKEN,"TRUSTED_TACTICAL_FACTORY_REQUIRED")
        raw = visual.contracts.canonical(json.loads(json.dumps(content,allow_nan=False)))
        object.__setattr__(self,"_content",raw);object.__setattr__(self,"case_id",visual.sha256(raw))
        object.__setattr__(self,"image",image);object.__setattr__(self,"bundle",bundle)

    def summary(self):
        import json
        require(visual.sha256(self._content)==self.case_id,"TACTICAL_CASE_CHANGED")
        visual.verify_input(self.image)
        value=json.loads(self._content)
        require(value["image_binding_id"]==self.image.binding_id,"TACTICAL_IMAGE_CHANGED")
        return value


def authenticate_tactical_case(provider):
    require(type(provider) is TrustedFootballArtifacts,"TRUSTED_PROVIDER_REQUIRED")
    image,bundle=visual.authenticate_storyboard(provider)
    artifacts=provider._football.authenticated_local_artifacts(visual.MID,candidate_id=visual.CID)
    # A separate fixed official GET authenticates chronological context beyond
    # the selected anchors. Its canonical hash must equal the existing gate.
    source=mcp_tools._pinned_raw(f"events/{visual.MID}.json")
    require(mcp_tools.canonical_source_sha256(source)==artifacts.events_sha256,"MIXED_EVENT_EDITION")
    events=[dict(e,match_id=visual.MID) for e in source]
    known={e["id"]:e for e in events}
    require(len(known)==len(events),"DUPLICATE_EVENT_ID")
    first,last=artifacts.events[0],artifacts.events[-1]
    window=[e for e in events if e["period"]==first["period"] and first["index"]<=e["index"]<=last["index"]]
    require(1<=len(window)<=64 and all(known[e["id"]]==e for e in artifacts.events),"INVALID_EVENT_WINDOW")
    keys=[(e["index"],e["timestamp"]) for e in window]
    require(all(a[0]<b[0] and a[1]<=b[1] for a,b in zip(keys,keys[1:])),"INVALID_EVENT_ORDER")
    contexts=[event_context(e,known) for e in window]
    panels=[]
    for label,event,frame in zip(visual.PANELS,artifacts.events,artifacts.frames):
        require(frame is not None and frame["event_uuid"]==event["id"],"EVENT_FRAME_MISMATCH")
        view=build_evidence_view(visual.MID,event,frame)
        geometry=derive_geometry(view,event)
        panels.append({"panel":label,"event_uuid":event["id"],"event_context":event_context(event,known),
                       "geometry":geometry,"geometry_sha256":config_hash(geometry),
                       "frame_sha256":config_hash({k:v for k,v in frame.items() if k!="match_id"})})
    summary=bundle.safe_summary()
    content={"version":VERSION,"origin":"AUTHENTICATED_LOCAL_PINNED_SOURCE","source_revision":artifacts.dataset_revision,
             "events_sha256":artifacts.events_sha256,"frames_sha256":artifacts.frames_sha256,
             "candidate_id":visual.CID,"image_binding_id":image.binding_id,"image_sha256":image.metadata()["image_sha256"],
             "panels":panels,"recorded_event_sequence":contexts,"original_numeric_claims":summary["numeric_claims"],
             "source_evidence_ids":[r["evidence_id"] for r in bundle.records()],
             "warnings":sorted(set(WARNINGS+summary["warnings"])),"strict_screen":"REJECT","benchmark":"NOT_ASSESSED",
             "scientific_status":"REVIEW_REQUIRED","human_review":"PENDING","external_ai_transmission":"NOT_AUTHORIZED"}
    return TacticalCase(content,image,bundle,_token=_TOKEN)
