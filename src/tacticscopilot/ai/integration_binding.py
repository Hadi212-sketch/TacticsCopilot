"""Possession-aware, case-specific successor to the sealed pilot binding.

Old versions and replays are intentionally unchanged. Pure analyze() is not an
authentication gate; render() only accepts the sealed pinned-provider case.
"""
from copy import deepcopy
from . import evidence_binding as old
from .case_evidence import AuthenticatedCase, attach_claims
from .document_extraction import config_hash
from .tactical_geometry import require

VERSION = 'possession-aware-integration-binding-v1'


def relationship(condition, outcome):
    a, b = condition['source'], outcome['source']
    require(all(a[k]==b[k] for k in ('dataset_revision','match_id','period','actor_team_id')),
            'INCOMPATIBLE_RELATIONSHIP_SOURCE')
    if a['event_uuid']==b['event_uuid']:
        require(condition==outcome, 'SAME_EVENT_CONTRADICTION')
        return 'SAME_EVENT'
    if condition['possession'] is None or outcome['possession'] is None:
        return 'POSSESSION_UNAUTHENTICATED_COMPARISON_ONLY'
    if condition['possession']!=outcome['possession']:
        return 'DIFFERENT_POSSESSION_COMPARISON_ONLY'
    if a['index']>b['index']:
        return 'LATER_SAME_POSSESSION_COMPARISON_ONLY'
    return 'SAME_RECORDED_POSSESSION_ORDERED_CONTEXT_ONLY'


def analyze(events, spec, intent, perspective=None):
    old.validate_events(events,spec)
    if intent!='factors':
        result=old.analyze(events,spec,intent,perspective)
        result['version']=VERSION
        return result
    if spec.outcome_target=='recorded_outcome':
        # A generic recorded outcome is not evidence of success. No invented
        # anchor when no explicitly selected success target is available.
        spec=old.BindingSpec(spec.panels,'attacking_success',spec.relationship,spec.outcome_event_uuid)
    # Reuse original definitions, outcome matching and assertion construction.
    original, bindings, anchors=old.factor_bindings(events,spec)
    by_id={e['source']['event_uuid']:e for e in events}
    permitted=[]; comparisons=[]
    for b in bindings:
        item=deepcopy(b)
        relation=relationship(by_id[b['condition_event_uuid']],by_id[b['outcome_event_uuid']])
        item['relationship']=relation
        item['contribution_established']=False
        (permitted if relation in ('SAME_EVENT','SAME_RECORDED_POSSESSION_ORDERED_CONTEXT_ONLY') else comparisons).append(item)
    candidates=[p for p in original if p=='unobserved_factors' or any(b['perspective']==p for b in permitted)]
    result=old.analyze(events,spec,intent,perspective if perspective in candidates else None)
    result.update(version=VERSION,candidates=candidates,factor_bindings=permitted,
                  comparison_only_bindings=comparisons,
                  relationship_policy='SAME_EVENT_OR_PRIOR_SAME_RECORDED_POSSESSION_NOT_CAUSAL')
    if perspective in candidates and perspective!='unobserved_factors':
        # Reuse exact old source claims; remove both the condition and its anchor
        # when an association is not eligible. No cross-possession evidence leak.
        allowed={(x['condition_event_uuid'],x['outcome_event_uuid']):x for x in permitted if x['perspective']==perspective}
        filtered=[]
        for i,c in enumerate(result['claims']):
            if c['kind']=='ANCHOR_ACTION_OUTCOME':
                following=result['claims'][i+1] if i+1<len(result['claims']) else {}
                b=following.get('binding',{})
                if (b.get('condition_event_uuid'),b.get('outcome_event_uuid')) not in allowed:continue
            if c['kind']=='POSSIBLE_CONDITION':
                b=c['binding']; pair=(b['condition_event_uuid'],b['outcome_event_uuid'])
                if pair not in allowed:continue
                c['binding']=allowed[pair]
                c['claim_id']=config_hash({k:v for k,v in c.items() if k!='claim_id'})
            filtered.append(c)
        result['claims']=filtered
    return result


def render(case, spec, intent, perspective=None, *, host_veto=False):
    require(type(case) is AuthenticatedCase,'TRUSTED_CASE_REQUIRED')
    s=case.summary()
    events=[p for p in s['panels'] if p['panel'] in spec.panels]
    analysis=analyze(events,spec,intent,perspective)
    denied=intent in ('refuse','outside') or host_veto
    missing_choice=intent=='factors' and bool(analysis['candidates']) and perspective not in analysis['candidates']
    if denied or missing_choice:analysis['claims']=[]
    result={'version':VERSION,'case_id':case.case_id,
            'status':'ABSTAIN_MODEL' if intent in ('refuse','outside') else 'ABSTAIN_HOST_VETO' if host_veto else
                     'PERSPECTIVE_SELECTION_REQUIRED' if missing_choice else 'QUALIFIED_REVIEW_REQUIRED',
            'analysis':analysis,'claim_evidence':[] if denied or missing_choice else attach_claims(case,analysis),
            'screening':s['screening'],'strict_screen':s['screening']['strict_status'],
            'benchmark':'NOT_ASSESSED','scientific_status':'REVIEW_REQUIRED','human_review':'PENDING',
            'external_ai_transmission':'NOT_AUTHORIZED','model_decision_corrected_by_host':False,
            'warnings':s['warnings']+['LITERATURE_OMISSIONS_80','SCOPE_AND_CITATION_TRACEABILITY_NOT_SEMANTIC_ENTAILMENT']}
    result['response_sha256']=config_hash(result)
    return result
