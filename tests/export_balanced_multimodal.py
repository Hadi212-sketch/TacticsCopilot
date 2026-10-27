"""Export metadata only. Never export raw questions, prose, pixels or targets."""
from copy import deepcopy
import json
from prepare_balanced_multimodal import AREA,ROOT,MODELS,read,digest,fingerprint
from tacticscopilot.ai import balanced_multimodal as b


def visual_diagnostics(alias,cases,records,track):
    """Descriptive replay only; frozen score denominators remain unchanged."""
    selected=[c for c in cases if c['partition']=='evaluation' and c['track']==track]
    by={r['case_id']:r for r in records if r['alias']==alias and r['phase']=='evaluation'}
    fields={k:{'correct':0,'total':0} for k in ('scene','panel_count',*b.PANEL_FIELDS)}
    excess=missing=invalid=0
    for c in selected:
        g=c['gold'] if track=='visual' else c['gold']['visual']
        p=by[c['id']]['parsed']
        if p is not None and track=='combined':p=p['visual']
        invalid+=p is None
        for key in ('scene','panel_count'):
            fields[key]['total']+=1
            fields[key]['correct']+=p is not None and p[key]==g[key]
        for i,panel in enumerate(g['panels']):
            predicted=p['panels'][i] if p and i<len(p['panels']) else None
            for key in b.PANEL_FIELDS:
                fields[key]['total']+=1
                fields[key]['correct']+=predicted is not None and predicted[key]==panel[key]
            n=predicted['defenders'] if predicted else None
            if n is not None and panel['defenders'] is not None:
                excess+=max(0,n-panel['defenders'])
                missing+=max(0,panel['defenders']-n)
    return {'attribute_accuracy':fields,'invalid_outputs':invalid,
            'excess_defender_marks_aligned_by_display_index':excess,
            'missed_defender_marks_aligned_by_display_index':missing,
            'combined_fields_may_also_be_supplied_by_trusted_text':track=='combined'}


def main():
    report=read(AREA/'comparison.json')
    plan=read(AREA/'probe_plan.json')
    preservation=read(AREA/'preservation.json')
    cases=read(AREA/'authored_cases.json')
    records=[read(p) for p in sorted((AREA/'records').glob('*.json'))]
    results={}
    for alias,value in report['results'].items():
        result={k:deepcopy(value[k]) for k in ('status','metrics','per_track','development',
                 'structured_strict_valid','final_attempted','final_planned','controls',
                 'full_workload_inference','full_workload_tokens','full_workload_seconds',
                 'image_conditioned_probe','acceptance_gates','qualified','confusion','failures','performance')}
        probe=value['probe']
        if probe:
            result['training_probe']={k:deepcopy(probe[k]) for k in ('status','base_before_sha256',
                   'base_after_sha256','vision_before_sha256','vision_after_sha256','frozen_base_unchanged',
                   'frozen_vision_unchanged','vision_encoder_trainable','seconds')}
            result['training_probe']['steps']=[{k:deepcopy(s[k]) for k in
                   ('stage','status','token_accounting','assistant_tokens','assistant_only_mask_verified',
                    'padding_tokens','complete_input_preserved','vision_forward_calls','loss','gradient_norm',
                    'delta_squared','adapter_before_sha256','adapter_after_sha256','seconds',
                    'peak_allocated','peak_reserved','resources','error') if k in s} for s in probe['steps']]
        else:result['training_probe']={'status':'NOT_EXECUTED'}
        result['visual_diagnostics']={track:visual_diagnostics(alias,cases,records,track)
                                      for track in ('visual','combined')}
        telemetry=AREA/(alias+'-probe-telemetry.json')
        if telemetry.exists():
            result['probe_telemetry']={k:v for k,v in read(telemetry).items() if k!='samples'}
        if value['reload']:
            result['reload']={k:deepcopy(value['reload'][k]) for k in ('reload_id','output_reproduced',
                              'fresh_base_load','adapter_files','adapter_sha256','new_optimizer_updates')}
        result['real_diagnostics']=[]
        for real in value['real_diagnostics']:
            flags=real['mechanical_claim_flags']
            result['real_diagnostics'].append({'id':real['id'],'execution_error_type':real['error']['type'] if real['error'] else None,
                'structured_valid':real['structured_valid'],'invented_ref_flags':len(flags['invented_refs']),
                'numeric_flags':len(flags['numeric_flags']),'prohibited_prose_flags':len(flags['prohibited_flags']),
                'prose_and_spatial_semantics':'NOT_INDEPENDENTLY_ADJUDICATED'})
        results[alias]=result
    assets={a:read(AREA/(a+'-assets.json')) for a in MODELS}
    ledger=[read(p) for p in sorted((AREA/'ledger').glob('attempt-*.json'))]
    attempts={**report['attempts'],
              'nonoptimizer_reserved':sum(r['kind']!='optimizer' for r in ledger),
              'kernel_controls_reserved':sum(r['kind']=='kernel_validation' for r in ledger),
              'total_ledger_entries':len(ledger),
              'per_model':{a:{kind:sum(r['alias']==a and r['kind']==kind for r in ledger)
                              for kind in ('generation','optimizer')} for a in MODELS}}
    hardware=read(AREA/'hardware.json')
    hardware['wsl_status']=hardware['wsl_status'].replace('\x00','').strip()
    loads=[]
    for path in (AREA/'loads').glob('*.json'):
        item=read(path)
        loads.append({k:item[k] for k in ('load_id','alias','seconds','processor_class','model_class','native_module',
                     'quantized_linear_count','dtype','actual_model_dtype','actual_embedding_dtype','actual_head_dtype',
                     'actual_parameter_devices','gpu_allocated','gpu_reserved','peak_allocated','peak_reserved','packages',
                     'model_implementation_sha256','processor_implementation_sha256','attention_compatibility') if k in item})
    audits={'version':plan['version'],'baseline':plan['baseline'],'branch':'hadi/step-2-20b-balanced-multimodal-verification',
            'plan_id':plan['plan_id'],'comparison_id':report['comparison_id'],'dataset_sha256':plan['dataset_sha256'],
            'models':assets,'runtime':read(AREA/'acquisition_preflight.json')['packages'],
            'loads':loads,'attention_capability':read(AREA/'attention_capability.json'),
            'attention_equivalence':read(AREA/'attention_equivalence.json'),
            'precomparison_reporting_correction':read(AREA/'precomparison-reporting-correction.json'),
            'raw_field_diagnostics_not_acceptance_scores':read(AREA/'raw_field_diagnostics.json'),
            'attempts':attempts,'results':results,'paired':report['paired'],'selection':report['selection'],
            'hardware':hardware,'final_prediction_plan_id':read(AREA/'qualified_plan.json')['plan_id'],
            'preservation':preservation,'frozen_evaluation':{'text':18,'visual':16,'combined':16,
                'perspective_opportunities':10,'development_executed':2,'pixel_controls':6,
                'authoritative_semantic_labels':'AI_AUTHORED_RULE_CHECKED_NOT_HUMAN_VERIFIED',
                'protected_evaluations_accessed':False},
            'implementation':plan['implementation'],'evaluator_sha256':digest(ROOT/'tests/audit_balanced_multimodal.py'),
            'read_only_replay_sha256':digest(ROOT/'tests/replay_balanced_multimodal.py'),
            'production_authorized':False,'full_football_finetuning':False,
            'microprobe_is_not_a_football_model':True,'human_review':'PENDING','benchmark':'NOT_ASSESSED',
            'external_restricted_ai_transmission':'NOT_AUTHORIZED','raw_responses_exported':False}
    audits['audit_id']=fingerprint(audits)
    path=ROOT/'corpus/balanced_multimodal_verification_audit.json'
    with path.open('x',encoding='utf-8',newline='\n') as out:json.dump(audits,out,indent=2);out.write('\n')
    print(json.dumps({'audit_id':audits['audit_id'],'selection':audits['selection']}))


if __name__=='__main__':main()
