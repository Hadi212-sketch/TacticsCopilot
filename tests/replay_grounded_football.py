"""Read-only gate replay and a separate source-to-measurement audit.

This does not rerun qualification, rewrite a score, execute a model, or
authenticate arbitrary caller-supplied data as real football evidence.
"""
from collections import Counter
from prepare_balanced_multimodal import ROOT,read,seal,write_new,digest
from audit_grounded_football import AREA,DATA,independent_packet_intersections
from tacticscopilot.ai import grounded_football as g,grounded_claims as claims


def measurement_binding_issues(metric,event,geometry_catalog):
    """Correct scalar arithmetic alone does not establish semantic support.

    Synthetic quantity proofs require source-role anchors in an explicitly
    scoped geometry catalog. Real data must use the existing trusted source
    registry; this is not a replacement registry for production facts.
    """
    ref=metric.get('source_geometry_ref');record=geometry_catalog.get(ref)
    if not record:return ['NO_AUTHENTICATED_QUANTITY_GEOMETRY_ASSOCIATION']
    issues=[]
    if record.get('event_uuid')!=event.get('event_uuid')or record.get('panel')!=event.get('panel'):issues.append('GEOMETRY_EVENT_SCOPE')
    if record.get('unit')!=metric.get('unit')or record.get('quantity')!=metric.get('kind'):issues.append('GEOMETRY_QUANTITY_OR_UNIT')
    if not record.get('role_anchors')or not record.get('coordinate_frame'):issues.append('MISSING_ROLE_OR_COORDINATE_BINDING')
    if record.get('points')!=metric.get('proof',{}).get('points'):issues.append('GEOMETRY_POINTS_DIFFER')
    return issues


def source_binding_audit():
    candidates=read(DATA/'qualified_cases.json');bad=set();rows=[]
    for c in candidates:
        p=c.get('packet')or{}
        for metric in p.get('geometry',[]):
            event=next((e for e in p['events']if e['panel']==metric['panel']),{})
            issues=measurement_binding_issues(metric,event,p.get('authenticated_geometry_catalog',{}))
            if issues:bad.add(c['family']);rows.append({'case_id':c['id'],'family':c['family'],'issues':issues})
    kept=[c for c in candidates if c['family']not in bad]
    # Engineering contrast: a catalog reference must bind the actual quantity,
    # event, roles, coordinate frame, unit, and points, rather than just an ID.
    event={'panel':'T0','event_uuid':'unit-event'}
    metric={'panel':'T0','kind':'actor_space','unit':'diagram_units','source_geometry_ref':'unit-ref','proof':{'points':[[2,3],[2,3]]}}
    catalog={'unit-ref':{'panel':'T0','event_uuid':'unit-event','unit':'diagram_units','quantity':'actor_space','role_anchors':['actor','observed_opponent'],
                         'coordinate_frame':'project-owned-local-frame','points':[[2,3],[2,3]]}}
    assert not measurement_binding_issues(metric,event,catalog)
    assert measurement_binding_issues(metric,event,{})
    catalog['unit-ref']['event_uuid']='other-event'
    assert 'GEOMETRY_EVENT_SCOPE'in measurement_binding_issues(metric,event,catalog)
    catalog['unit-ref']['event_uuid']='unit-event';catalog['unit-ref']['quantity']='pass_corridor'
    assert 'GEOMETRY_QUANTITY_OR_UNIT'in measurement_binding_issues(metric,event,catalog)
    write_new(AREA/'measurement_binding_private_rows.json',rows)
    write_new(DATA/'source_valid_candidates_v2.json',kept)
    out=seal(AREA/'measurement_binding_audit.json',{'status':'SUPPLEMENTAL_AUDIT_OF_PRELIMINARY_SOURCE_SUPPORT_MISS',
        'metric_records_without_quantity_binding':len(rows),'whole_families_quarantined':len(bad),
        'candidate_cases_before':len(candidates),'source_valid_candidates_after':len(kept),
        'source_valid_content_sha256':g.fingerprint(kept),
        'counts':{s:{'cases':sum(c['split']==s for c in kept),'families':len({c['source_group']for c in kept if c['split']==s}),
                     'tracks':dict(Counter(c['track']for c in kept if c['split']==s))}for s in g.SPLITS},
        'independence':g.audit_partitions(kept),'independent_packet_intersections':independent_packet_intersections(kept),
        'original_source_audit_and_candidate_labels_preserved':True,'arithmetic_correctness_is_not_claim_support':True,
        'new_model_inference':0,'new_training':False,'direct_engineering_binding_controls_passed':4,
        'implementation_sha256':digest(__file__),'human_review':'PENDING'},'audit_id')
    previous=read(AREA/'training_gate.json')
    final=seal(AREA/'final_training_gate.json',{'earlier_gate_id':previous['gate_id'],'supplemental_binding_audit_id':out['audit_id'],
        'source_case_independence':'PASS_UNDER_DOCUMENTED_RULES_NOT_STATISTICAL_INDEPENDENCE',
        'complete_data_and_visual_readiness':'FAIL','claim_calibration':'LIMITED',
        'source_support_of_original_candidate_pool':False,'new_training_authorized':False,
        'blocking_reasons':['CLAIM_CALIBRATION_INSUFFICIENT_SUPPORTED_PARAPHRASE_COVERAGE',
            'NO_COMBINED_DEVELOPMENT_FAMILIES','ONLY_ONE_SCREENING_EXPLANATION_FAMILY',
            'SYNTHETIC_METRIC_PROOFS_NOT_AUTHENTICATED_TO_CLAIMED_QUANTITIES'],
        'complete_native_sequence_preflight':'NOT_EXECUTED_AFTER_MANDATORY_STOP_NOT_A_HARDWARE_FAILURE',
        'model_generations':0,'optimizer_updates':0,'new_adapter':None,
        'experiment_result':'EVALUATION_INTEGRITY_BLOCKED','model_improvement':'NOT_MEASURED',
        'previous_step114_qualification_changed':False,'protected_packages_accessed':False,'production_authorized':False},'gate_id')
    print({'final_gate_id':final['gate_id'],'source_valid_candidates':len(kept),'unbound_metrics_quarantined':len(rows),'new_training_authorized':False})


def verify():
    protocol=read(AREA/'pretraining-gate-protocol.json')
    assert protocol['protocol_id']==g.fingerprint({k:v for k,v in protocol.items()if k!='protocol_id'})
    assert all(digest(ROOT/n)==h for n,h in protocol['implementation_sha256'].items())
    for name,key in [('authentication.json','authentication_id'),('data_audit.json','audit_id'),('claim_calibration.json','calibration_id'),
                     ('training_gate.json','gate_id'),('measurement_binding_audit.json','audit_id'),('final_training_gate.json','gate_id')]:
        value=read(AREA/name);assert value[key]==g.fingerprint({k:v for k,v in value.items()if k!=key})
    candidates=read(DATA/'source_valid_candidates_v2.json');binding=read(AREA/'measurement_binding_audit.json')
    assert g.fingerprint(candidates)==binding['source_valid_content_sha256']
    assert g.audit_partitions(candidates)==binding['independence']
    assert independent_packet_intersections(candidates)==binding['independent_packet_intersections']
    controls=read(AREA/'calibration-controls.json');cal=read(AREA/'claim_calibration.json')
    assert g.fingerprint(controls)==cal['control_content_sha256']
    typed=sum(claims.verify_typed(c['claim'],controls['packet'],controls['observation'])['verdict']==c['expected']for c in controls['typed'])
    assert typed==cal['typed']['correct']
    positives=[c for c in controls['prose']if c['expected']=='SUPPORTED']
    assert sum(claims.inspect_prose(c['text'],controls['packet'],controls['observation'])['all_resolved_supported']for c in positives)==cal['supported_prose']['correct']
    assert not any((AREA/n).exists()for n in ('training_start.json','training.json','adapters','records','ledger'))
    assert read(AREA/'final_training_gate.json')['optimizer_updates']==0
    return {'source_partition_replay':'PASS','calibration_replay':'EXACT_LIMITED_RESULT_PRESERVED',
            'training_authorization':'BLOCKED','new_model_executions':0,'protected_packages_accessed':False}


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['audit-bindings','verify']);a=p.parse_args()
    print(verify())if a.phase=='verify'else source_binding_audit()
