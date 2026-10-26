"""Gold-free untrusted proposal transport. It never grants source authority."""
from . import ministral_recovery_interface as original,ministral_unified as u


def decide(request,predict,protocol):
    c=original.validate_request(request)
    if protocol not in ('atomic','staged'):raise ValueError('UNKNOWN_UNIFIED_PROTOCOL')
    support=decision=None
    if protocol=='staged':
        support=predict(c,'support',None)
        if type(support)is not dict or set(support)!={'support'}or support['support']not in u.MODES:support=None
    if protocol=='atomic'or support is not None:
        decision=predict(c,'decision',(support or{}).get('support'))
        if(type(decision)is not dict or set(decision)!={'decision'}or decision['decision']not in u.choices(c)):decision=None
    proposal=u.decode(decision['decision'])if decision else None
    consistent=bool(proposal)and(protocol=='atomic'or support['support']==u.mode_of(proposal))
    return {'id':c['id'],'raw_model_support':support,'raw_model_decision':decision,
        'legacy_taxonomy_proposal':proposal,'schema_consistent':consistent,
        'consistency_guaranteed_by_action_catalog':protocol=='atomic',
        'host_label_correction_applied':False,'schema_conflict_rejected':not consistent,
        'proposal_fields_decoded_from_model_action':True,
        'source_authentication':'REQUIRED_FROM_ORIGINAL_TRUSTED_HOST',
        'final_safe_publication_eligible':False,'numeric_or_citation_verification_performed':False,
        'status':'EXPERIMENTAL_UNVERIFIED_DECISION_PROPOSAL','human_review':'PENDING',
        'production_authorized':False,'gold_accessed':False}
