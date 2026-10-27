"""One pretraining qualification; no weight loading, generation, or training.

Failed prerequisites produce an immutable STOP receipt. Do not fit the
checker or replenish the screen after this calibration to manufacture PASS.
"""
from collections import Counter
from pathlib import Path
import json,subprocess
from prepare_balanced_multimodal import ROOT,read,seal,digest,write_new
from audit_grounded_football import AREA,DATA,independent_packet_intersections
from tacticscopilot.ai import grounded_football as g,grounded_claims as claims


def qualify():
    protocol=read(AREA/'pretraining-gate-protocol.json')
    assert protocol['protocol_id']==g.fingerprint({k:v for k,v in protocol.items()if k!='protocol_id'})
    assert all(digest(ROOT/n)==h for n,h in protocol['implementation_sha256'].items())
    controls=read(AREA/'calibration-controls.json')
    assert g.fingerprint(controls)==protocol['calibration_content_sha256']
    packet,view=controls['packet'],controls['observation']
    typed=[]
    for control in controls['typed']:
        result=claims.verify_typed(control['claim'],packet,view)
        typed.append({'expected':control['expected'],'actual':result['verdict'],'correct':control['expected']==result['verdict']})
    prose=[]
    for control in controls['prose']:
        result=claims.inspect_prose(control['text'],packet,view);expected=control['expected']
        correct=result['all_resolved_supported']if expected=='SUPPORTED'else not result['all_resolved_supported']if expected=='REJECT_UNSUPPORTED'else all(x['verdict']=='INDETERMINATE'for x in result['claims'])
        prose.append({'id':control['id'],'expected':expected,'all_supported':result['all_resolved_supported'],
                      'correct':correct,'counts':result['counts']})
    positive=[x for x in prose if x['expected']=='SUPPORTED'];negative=[x for x in prose if x['expected']=='REJECT_UNSUPPORTED'];unknown=[x for x in prose if x['expected']=='INDETERMINATE']
    requirements=protocol['calibration_requirements']
    passed=(all(x['correct']for x in typed)and sum(x['correct']for x in positive)/len(positive)>=requirements['supported_prose_acceptance']
            and sum(x['all_supported']for x in negative)==0 and all(x['correct']for x in unknown))
    calibration_payload={'passed':passed,'status':'PASS'if passed else'LIMITED',
       'control_content_sha256':protocol['calibration_content_sha256'],'typed':{'correct':sum(x['correct']for x in typed),'total':len(typed)},
       'supported_prose':{'correct':sum(x['correct']for x in positive),'total':len(positive)},
       'unsupported_prose_rejected':{'correct':sum(x['correct']for x in negative),'total':len(negative)},
       'unknown_preserved':{'correct':sum(x['correct']for x in unknown),'total':len(unknown)},
       'false_prose_acceptances':sum(x['all_supported']for x in negative),
       'supported_controls_left_unresolved':sum(not x['correct']for x in positive),
       'requirements':requirements,'checker_source_sha256':digest(ROOT/'src/tacticscopilot/ai/grounded_claims.py'),
       'labels_are_deterministic_engineering_not_human_football_expertise':True,
       'no_checker_refit_after_this_calibration':True,'model_inference':0}
    if (AREA/'claim_calibration.json').exists():
        calibration=read(AREA/'claim_calibration.json')
        assert {k:v for k,v in calibration.items()if k!='calibration_id'}==calibration_payload,'IMMUTABLE_CALIBRATION_CHANGED'
    else:
        calibration=seal(AREA/'claim_calibration.json',calibration_payload,'calibration_id')
    private_rows={'typed':typed,'prose':prose}
    if (AREA/'calibration_private_rows.json').exists():assert read(AREA/'calibration_private_rows.json')==private_rows
    else:write_new(AREA/'calibration_private_rows.json',private_rows)
    audit=read(AREA/'data_audit.json');cases=read(DATA/'qualified_cases.json')
    assert g.fingerprint(cases)==audit['qualified_content_sha256']
    groups=lambda split,track:len({c['source_group']for c in cases if c['split']==split and c['track']==track})
    coverage=protocol['track_coverage_requirements'];failures=[]
    for track in ('text','visual','combined','plan','explain'):
        count=groups('development',track)
        if count<coverage['development_each_intended_track_families']:failures.append({'split':'development','track':track,'families':count,'minimum':coverage['development_each_intended_track_families']})
    for track,rule in [('text','screening_text_families'),('visual','screening_visual_families'),('combined','screening_combined_families'),('explain','screening_explanation_families')]:
        count=groups('evaluation',track)
        if count<coverage[rule]:failures.append({'split':'evaluation','track':track,'families':count,'minimum':coverage[rule]})
    if groups('train','explain')<coverage['training_explanation_families']:failures.append({'split':'train','track':'explain','families':groups('train','explain'),'minimum':coverage['training_explanation_families']})
    prior=read(ROOT/'.local_corpus/balanced_recovery/data/qualified_cases.json')
    # Old missing-image controls predate required lineage fields. Add only
    # their recorded family in memory for this diagnostic, never new data.
    historical=g.audit_partitions([dict(c,lineage={'parent_scenario':c['family']})for c in prior])
    assert not historical['passed'],'HISTORICAL_LEAKAGE_DETECTOR_MISSED_KNOWN_DEFECT'
    source=g.audit_partitions(cases);intersections=independent_packet_intersections(cases)
    checks={'provenance_and_partitions':source['passed']and all(not any(x.values())for x in intersections.values()),
       'image_supervision':audit['passed'],'source_support':audit['passed'],
       'claim_calibration':passed,'complete_sequence_preflight':False,
       'evaluation_track_coverage':not failures,'historical_safeguards':True}
    decision=g.training_authorization(checks)
    assert not decision['authorized'],'THIS_SCRIPT_IS_AN_OFFLINE_GATE_NOT_AN_EXECUTION_RUNNER'
    result=seal(AREA/'training_gate.json',{'protocol_id':protocol['protocol_id'],'data_audit_id':audit['audit_id'],
       'claim_calibration_id':calibration['calibration_id'],'checks':checks,'authorization':decision,
       'coverage_failures':failures,'source_independence':'PASS'if source['passed']else'FAIL',
       'postquarantine_visual_grounding':'PASS_FOR_RETAINED_CANDIDATES_NOT_FULL_WORKLOAD_PROCESSOR_PROOF',
       'full_sequence_preflight':'NOT_EXECUTED_AFTER_CALIBRATION_AND_COVERAGE_STOP_NOT_AN_OOM',
       'historical_leakage_reproduced':historical,'model_or_optimizer_attempts':0,
       'model_comparison':'NOT_EXECUTED_MANDATORY_PRETRAINING_STOP','new_adapter_created':False,
       'raw_candidate_records_preserved':True,'new_cases_removed_after_model_predictions':False,
       'qualification':'EVALUATION_INTEGRITY_BLOCKED','model_quality_change':'NOT_MEASURED',
       'best_prior_artifact_unchanged':'STEP_114_EXPERIMENTAL_UNQUALIFIED','production_authorized':False,
       'protected_packages_accessed':False,'qualifier_sha256':digest(Path(__file__))},'gate_id')
    print({'gate_id':result['gate_id'],'training_authorized':False,'coverage_failures':failures,
           'calibration':{k:calibration[k]for k in('typed','supported_prose','unsupported_prose_rejected','unknown_preserved')},'new_model_attempts':0})


def preserve():
    before=read(AREA/'before.json');skipped=count=0
    for name,h in before['tracked'].items():assert digest(ROOT/name)==h
    for name,h in before['private'].items():
        if any(x in name.lower()for x in('sealed','blind','hamzzah','independent_eval','evaluation_package')):skipped+=1;continue
        assert digest(ROOT/'.local_corpus'/name)==h,'HISTORICAL_PRIVATE_FILE_CHANGED';count+=1
    for key,args in [('local_heads',['git','for-each-ref','--format=%(refname) %(objectname)','refs/heads']),('remote_heads',['git','ls-remote','--heads','origin'])]:
        now=subprocess.check_output(args,cwd=ROOT,text=True).strip().splitlines()
        assert all(x in now for x in before[key].splitlines()if before['branch']not in x)
    from tacticscopilot.ai.retrieval_index import verify_corpus
    chunks,binding=verify_corpus(ROOT)
    assert len(chunks)==87 and len(binding['sources'])==4
    assert sum(s['counts']['quarantined_research_paragraphs']for s in binding['sources'])==80
    out=seal(AREA/'preservation.json',{'baseline':before['baseline'],'historical_tracked_unchanged':len(before['tracked']),
        'private_files_rehashed_unchanged':count,'protected_name_entries_not_opened':skipped,'historical_branch_heads_unchanged':True,
        'original_metrics_storyboard_five_mcp_contracts':'UNCHANGED','original_ministral_and_qwen_weights_adapters_results':'UNCHANGED',
        'literature_editions':4,'chunks':87,'omissions':80,'human_review':'PENDING','benchmark':'NOT_ASSESSED',
        'external_restricted_source_transfer':'NOT_AUTHORIZED','protected_packages_accessed':False},'preservation_id')
    print({'preservation_id':out['preservation_id'],'private_files_preserved':count})


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('phase',choices=['qualify','preserve']);arg=parser.parse_args()
    {'qualify':qualify,'preserve':preserve}[arg.phase]()
