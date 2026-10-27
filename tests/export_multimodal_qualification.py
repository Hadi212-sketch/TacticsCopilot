"""Explicit metadata allowlist; no raw inputs, gold, responses or images."""
from copy import deepcopy
import json
from prepare_multimodal_qualification import AREA,PREVIOUS,ROOT,MODELS,BASELINE,BRANCH,read,seal,digest
from run_multimodal_qualification import load_records,prediction
from tacticscopilot.ai import multimodal_qualification as q


def visual_fields(cases,records,protocol,track):
    scores={k:{'correct':0,'total':0}for k in ('scene','panel_count',*q.PANEL)};over=under=0
    for c in cases:
        if c['track']!=track:continue
        d,p=prediction(c,records,protocol,'final');g=c['gold']['observation']
        scores['scene']['total']+=1;scores['scene']['correct']+=p is not None and p['scene']==g['scene']
        scores['panel_count']['total']+=1;scores['panel_count']['correct']+=p is not None and len(p['panels'])==len(g['panels'])
        for i,x in enumerate(g['panels']):
            y=p['panels'][i]if p and i<len(p['panels'])else{}
            for key,v in x.items():scores[key]['total']+=1;scores[key]['correct']+=y.get(key,object())==v
            n=y.get('defenders')
            if n is not None and x['defenders'] is not None:
                over+=max(0,n-x['defenders']);under+=max(0,x['defenders']-n)
    return {'attributes':scores,'excess_defender_marks_aligned_by_display_index':over,
            'missed_defender_marks_aligned_by_display_index':under,'text_may_reveal_some_combined_attributes':track=='combined'}


def main():
    p=read(AREA/'final_plan.json');r=read(AREA/'comparison.json');cases=read(AREA/'final_cases.json');records=load_records()
    results={}
    for alias,result in r['arms'].items():
        out={k:deepcopy(result[k])for k in ('metrics','per_track','complete_football','multiple_panel_attribution',
              'perspective_conditional','schema_valid_cases','schema_valid_calls','controls','acceptance_gates',
              'qualified_for_specialization','performance','confusion','failures')}
        out['prose_diagnostics']=[{k:v for k,v in d.items()if k not in('prohibited_assertion_flags','numeric_token_flags')}
             |{'assertion_flag_count':len(d['prohibited_assertion_flags']),'numeric_flag_count':len(d['numeric_token_flags'])}
             for d in result['prose_diagnostics']]
        full=result['full_workload_record']
        out['full_workload']={k:deepcopy(full[k])for k in ('record_id','token_accounting','output_tokens','seconds',
                             'peak_allocated','peak_reserved','resource_after','vision_forward_calls','error')}
        probe=result['probe']
        if probe:
            out['probe']={k:deepcopy(probe[k])for k in ('probe_id','status','seconds','frozen_base_unchanged','frozen_vision_unchanged',
                        'base_before_sha256','base_after_sha256','vision_before_sha256','vision_after_sha256',
                        'vision_encoder_trainable','full_football_training')}
            out['probe']['steps']=[{k:deepcopy(s[k])for k in ('stage','status','assistant_tokens','token_accounting',
                        'assistant_only_mask_verified','complete_input_preserved','padding_tokens','vision_forward_calls',
                        'loss','gradient_norm','language_delta_squared','projector_delta_squared','seconds',
                        'peak_allocated','peak_reserved','resources','adapter_before_sha256','adapter_after_sha256','error')if k in s}
                        for s in probe['steps']]
            out['probe']['language_target_modules']=len(probe['language_targets'])
            out['probe']['projector_target_modules']=len(probe['projector_targets'])
        else:out['probe']={'status':'NOT_EXECUTED'}
        out['reload']=result['reload']
        out['visual_fields']={t:visual_fields(cases,[x for x in records if x['alias']==alias],p['protocol'],t)for t in ('visual','combined')}
        telemetry=[]
        for path in (AREA/'telemetry').glob(alias+'-*.json'):
            t=read(path);ss=t['samples']
            telemetry.append({'phase':t['phase'],'telemetry_id':t['telemetry_id'],'seconds':t['seconds'],
             'peak_sampled_gpu_mib':max((x['gpu_used_mib']for x in ss),default=None),
             'minimum_free_gpu_mib':min((x['gpu_free_mib']for x in ss),default=None),
             'maximum_temperature_c':max((x['temperature_c']for x in ss),default=None),
             'minimum_available_ram_bytes':min((x['available_ram_bytes']for x in ss),default=None)})
        out['whole_process_resource_sampling']=telemetry;results[alias]=out
    audit={'version':q.VERSION,'baseline':BASELINE,'branch':BRANCH,'plan_id':p['plan_id'],'dataset_sha256':p['cases_sha256'],
       'comparison_id':r['comparison_id'],'selection':r['selection'],'selected_alias':r['selected_alias'],'reason':r['reason'],
       'models':{a:read(PREVIOUS/(a+'-assets.json'))for a in MODELS},
       'authentication':read(AREA/'authentication.json'),'forensic':read(AREA/'forensic.json'),
       'decoder_refinement':read(AREA/'decoder_refinement.json'),'definition_refinement':read(AREA/'definition_refinement.json'),
       'original_development':read(AREA/'protocol_choice.json'),'decoder_development':read(AREA/'refinement_results.json'),
       'definition_development':read(AREA/'definition_results.json'),'results':results,
       'paired_uncertainty':r['paired_uncertainty'],'attempts':r['attempts'],
       'selection_rules':p['selection'],'evaluation_lock':read(AREA/'evaluation_lock.json'),
       'preservation':read(AREA/'preservation.json'),'implementation':p['implementation'],
       'prose_semantic_quality':'NOT_HUMAN_ADJUDICATED','full_football_finetuning':False,
       'production_authorized':False,'human_review':'PENDING','benchmark':'NOT_ASSESSED',
       'external_restricted_ai_transfer':'NOT_AUTHORIZED','protected_evaluations_accessed':False,
       'raw_inputs_outputs_images_or_gold_exported':False}
    out=seal(ROOT/'corpus/multimodal_foundation_qualification_audit.json',audit,'audit_id')
    manifest={'version':q.VERSION,'purpose':'FOUNDATION_SELECTION_FOR_SPECIALIZATION_ONLY',
       'baseline':BASELINE,'branch':BRANCH,'audit_id':out['audit_id'],'plan_id':p['plan_id'],
       'selection':r['selection'],'selected_alias':r['selected_alias'],'reason':r['reason'],
       'selected_checkpoint':MODELS[r['selected_alias']] if r['selected_alias'] else None,
       'candidates':{a:{'repository':MODELS[a][0],'revision':MODELS[a][1],
                       'assets_id':read(PREVIOUS/(a+'-assets.json'))['assets_id'],
                       'qualified':result['qualified_for_specialization'],
                       'failed_gates':[k for k,v in result['acceptance_gates'].items() if not v]}
                      for a,result in r['arms'].items()},
       'interface':{'text_fields':q.DECISION,'visual_panel_fields':q.PANEL,'scenes':q.SCENES,
                    'combined_fields':['observation','decision'],'protocol':p['protocol'],
                    'host_owns':['image_identity','source_provenance','event_reference','evidence_id','verified_values','units'],
                    'model_owns':['task','support','focus','pixel_observations','unpublished_draft'],
                    'primary_parser':'STRICT_NO_FORMAT_OR_SEMANTIC_REPAIR',
                    'decoder':p['decoder'],'prompts_and_schemas_file':'src/tacticscopilot/ai/multimodal_qualification.py'},
       'runtime':{'packages':read(AREA/'authentication.json')['packages'],
                  'quantization':'LANGUAGE_NF4_DOUBLE_BF16;VISION_PROJECTOR_BF16;CPU_HEAD_EMBEDDING_FP32',
                  'generation':p['generation'],'maximum_processed_tokens':p['maximum_processed_tokens'],
                  'processor_policy':p['processor_policy'],'attention_compatibility':p['attention_compatibility'],
                  'attention_equivalence_id':p['attention_equivalence_id'],'trust_remote_code':False,
                  'local_only':True,'automatic_retries':0,'seed':220},
       'frozen_implementation':p['implementation'],'evaluator_sha256':audit['evaluation_lock']['evaluator_sha256'],
       'dataset_sha256':p['cases_sha256'],'labels':'PROJECT_OWNED_SYNTHETIC_AI_RULE_LABELS_NOT_HUMAN_VALIDATED',
       'selection_rules':p['selection'],'probe_method':p['probe'],
       'fallback':'KEEP_HISTORICAL_MINISTRAL_RESTRICTED_DEFAULT_AND_STEP_2_16_LEGACY_EXPERIMENTAL_TEXT_REFERENCE',
       'no_controller_activated':True,'full_football_finetuning':False,'production_authorized':False,
       'human_review':'PENDING','benchmark':'NOT_ASSESSED','protected_evaluations_accessed':False}
    frozen=seal(ROOT/'corpus/multimodal_foundation_qualification_manifest.json',manifest,'manifest_id')
    print(json.dumps({'audit_id':out['audit_id'],'manifest_id':frozen['manifest_id'],'selection':out['selection']}))


if __name__=='__main__':main()
