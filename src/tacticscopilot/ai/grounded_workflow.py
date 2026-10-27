"""Gold-free claim-plan/prose research interface; no model server or deployment.

All source authentication and real numeric verification remain host-owned.
Rejecting a model claim provides host protection and no model-success credit.
"""
from copy import deepcopy
from pathlib import Path
import hashlib
import json
from . import grounded_football as g,grounded_claims as claims,multimodal_qualification as q

PLAN_RULES = '''Select relevant facts and a coherent football decision from the actual question, permitted record and image pixels.
Return exactly {"decision":{"task":...,"support":...,"focus":...},"claims":[{"panel":"T0","kind":...,"value":...}],"limitations":[...]}.
Use at most six factual/interpretive claims. Never copy source UUIDs or generate citations.
Claim kinds: action, outcome, pressure_annotation; defenders, attackers, actor, ball, nearest, route, spread, boundary;
measurement with value {"quantity":...,"value":...,"unit":...}; recipient, identity, trajectory, cause with value unavailable or verified;
hypothesis with value route_may_constrain, route_may_offer_space, observed_cohort_may_affect_options or unobserved_alternatives_remain.
Select only relevant claims; do not mechanically repeat every supplied field.
Limitations: no_tracking, partial_team, no_recipient, no_causal_proof, unavailable_is_not_zero, endpoints_are_not_tracks.
Claims from pixels must actually be seen. A missing measurement is not zero. Requested unselected events are unavailable.
Certifying unavailable evidence is unsupported; explaining an evidence limit is qualified. Complete is not Goal.
Do not infer a continuous trajectory from endpoints or persistent identities from anonymous panels.
No hypothesis is an established cause. All output is an untrusted, unpublished experimental draft.'''


def _inputs(question, selected_panels, packet, images):
    if not isinstance(question, str) or not question.strip() or len(question) > 4000:
        raise ValueError('QUESTION')
    if not isinstance(selected_panels, list) or not selected_panels or any(x not in ('T0','T1','T2') for x in selected_panels):
        raise ValueError('SCOPE')
    if selected_panels != sorted(set(selected_panels), key=('T0','T1','T2').index):
        raise ValueError('EXACT_SCOPE')
    def reject_labels(value):
        if isinstance(value, dict):
            if set(value) & {'gold','target','expected','answer_key','hidden_geometry'}:
                raise ValueError('PRIVILEGED_LABEL')
            for item in value.values(): reject_labels(item)
        elif isinstance(value, list):
            for item in value: reject_labels(item)
    reject_labels(packet)
    if packet and (packet.get('scope') != selected_panels or any(e.get('panel') not in selected_panels for e in packet.get('events', []))):
        raise ValueError('SOURCE_SCOPE_BINDING')
    model_packet = deepcopy(packet)
    if model_packet:
        for key in ('match_id','source_revision','sha256'): model_packet.pop(key, None)
        for event in model_packet.get('events', []):
            for key in ('event_uuid','event_id','evidence_id','citation_id'): event.pop(key, None)
        for metric in model_packet.get('geometry', []):
            for key in ('proof','evidence_id','citation_id','sha256'): metric.pop(key, None)
    content = [{'type':'text','text':json.dumps({'question':question,'selected_panels':selected_panels,'permitted_evidence':model_packet},ensure_ascii=False)}]
    hashes = []
    for ref in images:
        path = Path(ref['path']).resolve()
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        if sha != ref['sha256']: raise ValueError('IMAGE_BYTES_CHANGED')
        content.append({'type':'image','image':str(path)});hashes.append(sha)
    return content, hashes


def plan_request(*, question, selected_panels, packet, images):
    content, hashes = _inputs(question, selected_panels, packet, images)
    return {'messages':[{'role':'system','content':q.DECISION_RULES+'\n'+q.VISION_RULES+'\n'+PLAN_RULES},
                        {'role':'user','content':content}],
            'image_sha256':hashes,'host_packet_sha256':g.fingerprint(packet),
            'source_authentication':'CALLER_REQUIRED_NOT_ESTABLISHED_BY_HASH',
            'status':'EXPERIMENTAL_UNVALIDATED_MODEL_WORKFLOW','production_authorized':False}


def explanation_request(*, question, selected_panels, packet, images, raw_model_plan):
    content, hashes = _inputs(question, selected_panels, packet, images)
    if not isinstance(raw_model_plan, dict): raise ValueError('RAW_PLAN')
    content.append({'type':'text','text':'Earlier untrusted model plan (not source evidence): '+json.dumps(raw_model_plan,ensure_ascii=False)})
    system = '''Write concise natural football analysis answering the question. Distinguish recorded events, visible observations,
possible tactical interpretations and unavailable information. The earlier model plan may be wrong: it does not authenticate a fact.
Do not invent citations, measurements, recipients, identity continuity, trajectories, possession relations or verified causes.
Preserve useful available facts rather than refusing the whole question. Describe only attached image pixels.
Use explicit panel scope for facts and avoid repetition. The output stays an unpublished review-required draft.'''
    return {'messages':[{'role':'system','content':system},{'role':'user','content':content}],
            'image_sha256':hashes,'model_plan_content_sha256':g.fingerprint(raw_model_plan),
            'host_selected_gold_or_replaced_plan':False,'production_authorized':False}


def assess_draft(plan, prose, packet, audited_observation, *, required_kinds=(), expected_focus=None, authenticated_source=False):
    """Evaluation-only target requirements never enter a model request."""
    planned = claims.verify_plan(plan, packet, audited_observation)
    written = claims.inspect_prose(prose, packet, audited_observation)
    supported_kinds = {r['kind'] for r in written['claims'] if r['verdict'] in claims.SUPPORTED}
    omitted = sorted(set(required_kinds) - supported_kinds)
    publication = g.publication_gate(plan_verdicts=[r['verdict'] for r in planned['claims']],
        prose_verdicts=[r['verdict'] for r in written['claims']], authenticated_source=authenticated_source)
    return {'raw_model_plan':planned,'raw_prose_audit':written,'material_required_kinds_not_verified':omitted,
            'requested_focus_correct':None if expected_focus is None else plan['decision']['focus']==expected_focus,
            'complete_explanation_correctness':False if not written['all_resolved_supported'] or omitted else 'HUMAN_REVIEW_PENDING',
            'publication_gate':publication,'human_football_quality':'PENDING','model_success_from_host_protection':False,
            'measured_model_latency':'NOT_EXECUTED','production_authorized':False}
