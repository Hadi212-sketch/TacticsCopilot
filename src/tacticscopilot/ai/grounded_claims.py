"""Typed claim planning and conservative prose inspection for research.

The supplied packet/observation must come from an authenticated caller or a
privately audited project-owned fixture. A model cannot authenticate itself.
This module does not establish general natural-language entailment.
"""
from __future__ import annotations
from collections import Counter
import math
import re
from . import grounded_football as g

SUPPORTED = {'SUPPORTED_BY_SOURCE', 'SUPPORTED_BY_IMAGE', 'QUALIFIED_INTERPRETATION'}
VERDICTS = tuple(sorted(SUPPORTED | {'CONTRADICTED', 'UNSUPPORTED_ASSERTION', 'INDETERMINATE'}))
LIMITS = ('no_tracking', 'partial_team', 'no_recipient', 'no_causal_proof',
          'unavailable_is_not_zero', 'endpoints_are_not_tracks')


def verify_typed(claim, packet, observation):
    """Value and event support, not mere retrieval/citation authenticity."""
    result = {'claim': claim, 'verdict': 'INDETERMINATE', 'reason': 'INVALID_OR_UNSUPPORTED_CONTRACT'}
    if not isinstance(claim, dict) or set(claim) != {'panel', 'kind', 'value'}:
        return result
    panel, kind, value = (claim[k] for k in ('panel', 'kind', 'value'))
    packet = packet or {}
    events = {e['panel']: e for e in packet.get('events', []) if e.get('panel') in packet.get('scope', [])}
    views = {p['label']: p for p in (observation or {}).get('panels', [])}
    event, view = events.get(panel), views.get(panel)
    status, reason = 'INDETERMINATE', 'UNRECOGNIZED_CLAIM_KIND'
    if kind in ('action', 'outcome', 'pressure_annotation'):
        if event is None or event.get(kind) is None:
            status, reason = 'UNSUPPORTED_ASSERTION', 'SOURCE_VALUE_OR_SELECTED_EVENT_UNAVAILABLE'
        else:
            status = 'SUPPORTED_BY_SOURCE' if value == event[kind] else 'CONTRADICTED'
            reason = 'EXACT_EVENT_FIELD_COMPARISON'
    elif kind in ('defenders', 'attackers', 'actor', 'ball', 'nearest', 'route', 'spread', 'boundary'):
        if view is None:
            status, reason = 'UNSUPPORTED_ASSERTION', 'NO_AUDITED_IMAGE_OBSERVATION'
        else:
            status = 'SUPPORTED_BY_IMAGE' if type(value) is type(view.get(kind)) and value == view.get(kind) else 'CONTRADICTED'
            reason = 'EXACT_SCOPED_IMAGE_ATTRIBUTE_COMPARISON'
    elif kind == 'measurement':
        if not isinstance(value, dict) or set(value) != {'quantity', 'value', 'unit'}:
            status, reason = 'INDETERMINATE', 'INVALID_MEASUREMENT_CONTRACT'
        else:
            candidates = [x for x in packet.get('geometry', [])
                          if x.get('panel') == panel and x.get('kind') == value['quantity']
                          and x.get('availability') == 'AVAILABLE' and x.get('value') is not None
                          and panel in packet.get('scope', [])]
            if not candidates:
                status, reason = 'UNSUPPORTED_ASSERTION', 'MEASUREMENT_UNAVAILABLE_NOT_ZERO'
            elif type(value['value']) not in (int, float) or not math.isfinite(value['value']):
                status, reason = 'CONTRADICTED', 'NONFINITE_OR_INVALID_NUMBER'
            else:
                okay = any(x['value'] == value['value'] and x['unit'] == value['unit'] for x in candidates)
                status, reason = ('SUPPORTED_BY_SOURCE' if okay else 'CONTRADICTED'), 'EXACT_QUANTITY_EVENT_VALUE_AND_UNIT'
    elif kind == 'relationship':
        other = events.get(value.get('other_panel')) if isinstance(value, dict) else None
        relation = value.get('relation') if isinstance(value, dict) else None
        if not event or not other:
            status, reason = 'UNSUPPORTED_ASSERTION', 'RELATION_EVENT_UNAVAILABLE'
        elif relation == 'comparison_only':
            status, reason = 'SUPPORTED_BY_SOURCE', 'SEPARATE_AUTHENTICATED_RECORDS_COMPARISON_ONLY'
        elif relation == 'same_possession_context':
            known = event.get('possession') is not None and other.get('possession') is not None
            status = ('SUPPORTED_BY_SOURCE' if event['possession'] == other['possession'] else 'CONTRADICTED') if known else 'UNSUPPORTED_ASSERTION'
            reason = 'RECORDED_POSSESSION_RELATION_NOT_CAUSATION'
        else:
            status, reason = 'UNSUPPORTED_ASSERTION', 'NO_ESTABLISHED_CONTRIBUTION_OR_CAUSALITY'
    elif kind == 'citation':
        status, reason = 'UNSUPPORTED_ASSERTION', 'SOURCE_REFERENCES_REQUIRE_HOST_AUTHENTICATION_NOT_MODEL_FORMAT'
    elif kind in ('recipient', 'identity', 'trajectory', 'cause'):
        key = {'recipient': 'recipient_recorded', 'identity': 'continuous_identity',
               'trajectory': 'continuous_identity', 'cause': 'causal_evidence'}[kind]
        if value == 'unavailable' and packet.get('availability', {}).get(key) is False:
            status, reason = 'SUPPORTED_BY_SOURCE', 'EXPLICIT_EVIDENCE_LIMIT'
        else:
            status, reason = 'UNSUPPORTED_ASSERTION', 'IDENTITY_TRACKING_OR_CAUSAL_PROOF_NOT_AUTHENTICATED'
    elif kind == 'hypothesis':
        available = bool(view and isinstance(view.get('defenders'), int) and view['defenders'] > 0)
        if value == 'route_may_constrain':
            available = available and view.get('route') == 'near'
        elif value == 'route_may_offer_space':
            available = available and view.get('route') == 'clear'
        elif value == 'observed_cohort_may_affect_options':
            available = available and view.get('actor') == 'yes'
        elif value == 'unobserved_alternatives_remain':
            available = bool(packet.get('availability', {}).get('causal_evidence') is False)
        else:
            available = False
        status, reason = ('QUALIFIED_INTERPRETATION' if available else 'INDETERMINATE'), 'NOT_VERIFIED_CAUSE_OR_EXPERT_TACTICAL_ADJUDICATION'
    result.update(verdict=status, reason=reason)
    return result


def verify_plan(plan, packet, observation):
    """A rejected model plan is never replaced with a target/gold plan."""
    from .multimodal_qualification import decision
    if not isinstance(plan, dict) or set(plan) != {'decision', 'claims', 'limitations'}:
        raise ValueError('PLAN_FIELDS')
    decision(plan['decision'])
    if not isinstance(plan['claims'], list) or len(plan['claims']) > 12:
        raise ValueError('CLAIM_LIMIT')
    if not isinstance(plan['limitations'], list) or any(x not in LIMITS for x in plan['limitations']):
        raise ValueError('LIMITATION_FIELDS')
    seen = set(); rows = []
    for c in plan['claims']:
        key = g.fingerprint(c)
        if key in seen:
            raise ValueError('DUPLICATE_MODEL_CLAIM')
        seen.add(key); rows.append(verify_typed(c, packet, observation))
    limits = packet.get('availability', {}) if packet else {}
    for item in plan['limitations']:
        key = {'no_tracking': 'continuous_identity', 'partial_team': 'whole_team_observed',
               'no_recipient': 'recipient_recorded', 'no_causal_proof': 'causal_evidence'}.get(item)
        okay = limits.get(key) is False if key else bool(packet)
        rows.append({'kind': 'limitation', 'limitation': item,
                     'verdict': 'SUPPORTED_BY_SOURCE' if okay else 'INDETERMINATE'})
    return {'claims': rows, 'all_facts_supported': bool(rows) and all(r['verdict'] in SUPPORTED for r in rows),
            'raw_decision': plan['decision'], 'raw_plan_unchanged': True,
            'tactical_relevance_independently_established': False,
            'model_success_from_host_veto': False, 'publication_authorized': False}


def inspect_prose(text, packet, observation):
    """Extract scoped claims while retaining every unparsed clause as unresolved.

    This parser handles more wording than Step 2.22 but must itself pass a
    separate calibration. Atomicity, pronouns and quantifier scope are hard;
    unsupported vocabulary cannot be silently ignored to obtain a PASS.
    """
    clauses = [x.strip().strip('.') for x in re.split(r'(?<=[.!?])\s+|;\s*|\n+|\s+but\s+|\s+and\s+', text or '') if x.strip()]
    rows = []; numbers = dict(zero=0, one=1, two=2, three=3, four=4, five=5, six=6, seven=7, eight=8, nine=9, ten=10, eleven=11)
    single = packet['scope'][0] if packet and len(packet.get('scope', [])) == 1 else None
    scope = single
    for clause in clauses:
        panel = re.search(r'\bT[012]\b', clause)
        if panel: scope = panel[0]
        s = re.sub(r'^(?:At\s+)?T[012]\s*[:,]?\s*', '', clause, flags=re.I).strip()
        low = s.lower(); extracted = []
        def add(kind, value): extracted.append({'panel': scope, 'kind': kind, 'value': value})
        if re.search(r'\b(?:caused|guarantees|proves|ensures|continuous trajectory|same (?:player|defender)|received by|passed to)\b', low) and not re.search(r'\b(?:not|cannot|no|never)\b', low):
            add('cause' if re.search('caused|proves|guarantee|ensures', low) else 'identity', 'verified')
        elif m := re.fullmatch(r'(?:records? (?:a |an )?|(?:the )?recorded action (?:is|was) )(Pass|Carry|Shot|Ball Receipt)(?: with (?:recorded )?outcome (Complete|Incomplete|Goal|Saved))?', s, re.I):
            names = {'pass': 'Pass', 'carry': 'Carry', 'shot': 'Shot', 'ball receipt': 'Ball Receipt'}
            add('action', names[m[1].lower()])
            if m[2]: add('outcome', m[2].title())
        elif m := re.fullmatch(r'(?:the )?(?:recorded )?(?:outcome|result) (?:is|was) (Complete|Incomplete|Goal|Saved)', s, re.I):
            add('outcome', m[1].title())
        elif m := re.fullmatch(r'(?:the )?(?:provider )?pressure (?:flag|annotation) (?:is|was|reads) (TRUE|FALSE|NOT_RECORDED)', s, re.I):
            add('pressure_annotation', m[1].upper())
        elif m := re.fullmatch(r'(?:shows|contains|there are) (\d+|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven) (?:visible )?(?:blue )?defender(?:s| marks| markers)?', s, re.I):
            add('defenders', int(m[1]) if m[1].isdigit() else numbers[m[1].lower()])
        elif m := re.fullmatch(r'(?:the )?(?:nearest|closest) (?:visible )?defender (?:is|lies) (?:to the )?(left|right|above|below)(?: of the actor)?', s, re.I):
            add('nearest', m[1].lower())
        elif m := re.fullmatch(r'(?:the )?(?:drawn |recorded )?(?:route|segment) (?:is|appears) (near|clear|absent|unknown)', s, re.I):
            add('route', m[1].lower())
        elif m := re.fullmatch(r'(?:the )?(?:visible|observed) (?:cohort|group) (?:is|appears) (compact|wide|none|unknown)', s, re.I):
            add('spread', m[1].lower())
        elif re.fullmatch(r'(?:the )?(?:actor|ball)(?: marker)? is (?:not )?visible', s, re.I):
            add('actor' if low.startswith('actor') or low.startswith('the actor') else 'ball', 'no' if 'not ' in low else 'yes')
        elif re.fullmatch(r'(?:anonymous snapshots do not establish persistent identities|individual tracking is unavailable)', s, re.I):
            add('trajectory', 'unavailable')
        elif re.fullmatch(r'(?:the )?(?:recipient|causal explanation) is (?:unknown|unavailable|unverified)', s, re.I):
            add('recipient' if 'recipient' in low else 'cause', 'unavailable')
        elif re.fullmatch(r'(?:this|the observed) (?:spacing|cohort) (?:may|could|might) (?:constrain|affect|limit) (?:the )?(?:options|space|passing choices)', s, re.I):
            add('hypothesis', 'observed_cohort_may_affect_options')
        if not extracted:
            rows.append({'span': clause, 'verdict': 'INDETERMINATE', 'kind': 'unparsed', 'reason': 'OUTSIDE_CALIBRATED_GRAMMAR'})
        for claim in extracted:
            rows.append(dict(verify_typed(claim, packet, observation), span=clause, kind=claim['kind']))
    counts = Counter(r['verdict'] for r in rows)
    return {'claims': rows, 'counts': {k: counts[k] for k in VERDICTS},
            'all_resolved_supported': bool(rows) and all(r['verdict'] in SUPPORTED for r in rows),
            'repetition': g.repeat_diagnostic(text), 'human_review': 'PENDING',
            'publication_authorized': False, 'full_natural_language_entailment': False}
