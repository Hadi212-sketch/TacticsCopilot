"""Source-safe metadata export; never exports raw examples, predictions or gold."""
from collections import Counter
from copy import deepcopy
import json,statistics,re
from prepare_football_specialization import ROOT,AREA,B,BASELINE,BRANCH,read,seal,digest,fingerprint
from run_football_specialization import check
from evaluate_football_specialization import replay
from tacticscopilot.ai import football_specialization as f
from tacticscopilot.ai import multimodal_qualification as q

def export():
    p,cases,ledger,rs=replay();comparison=read(AREA/'comparison.json');training=read(AREA/'training.json')
    audit=read(AREA/'visual_task_audit.json');near=read(AREA/'near_duplicate_gate.json')
    models=read(B/'qwen-assets.json');steps=[read(x)for x in sorted((AREA/'training_steps').glob('*.json'))]
    preserve=read(AREA/'preservation.json')
    results={}
    for arm,v in comparison['arms'].items():
        out={k:deepcopy(v[k])for k in('metrics','tracks','prose_mechanical','counterfactual','controls','performance','schema_valid')}
        errors=Counter()
        for r in v['failures']:
            for key in('task_correct','support_correct','focus_correct','critical_visual_correct'):
                if r.get(key)is False:errors[key]+=1
            errors.update(r.get('visual',{}).get('errors',[]))
        out['failure_categories']=dict(errors);results[arm]=out
        out['visual_attributes']={}
        for track in('visual','combined'):
            fields={k:{'correct':0,'total':0}for k in('scene','panel_count',*q.PANEL)}
            over=under=unknown=0
            for c in cases:
                if c['split']!='evaluation'or c['track']!=track:continue
                r=next(r for r in rs if r['phase']==arm+'-evaluation'and r['case_id']==c['id']);v=r['parsed']
                if track=='combined':v=v.get('observation')if v else None
                g=c['gold']['observation']
                for key,okay in [('scene',bool(v and v['scene']==g['scene'])),('panel_count',bool(v and len(v['panels'])==len(g['panels'])))]:
                    fields[key]['total']+=1;fields[key]['correct']+=okay
                for i,target in enumerate(g['panels']):
                    actual=v['panels'][i]if v and i<len(v['panels'])else{}
                    for k,value in target.items():fields[k]['total']+=1;fields[k]['correct']+=actual.get(k,object())==value
                    n=actual.get('defenders')
                    if n is None:unknown+=1
                    elif target['defenders']is not None:over+=max(0,n-target['defenders']);under+=max(0,target['defenders']-n)
            out['visual_attributes'][track]={'fields':fields,'excess_defender_marks':over,'missed_defender_marks':under,'unknown_defender_counts':unknown,
                                           'combined_metadata_not_independent_perception':track=='combined'}
        football=[]
        for c in cases:
            if c['split']!='evaluation'or c['track']!='visual'or not c.get('scene_id')or c['gold']['observation']['scene']!='pitch':continue
            r=next(r for r in rs if r['phase']==arm+'-evaluation'and r['case_id']==c['id'])
            football.append(q.assess_vision(c['gold']['observation'],r['parsed'])['complete'])
        out['complete_football_diagrams']={'correct':sum(football),'total':len(football)}
    # Additional paired safety inspection is separate from the unchanged
    # frozen primary score. No model decision is repaired by it.
    paired_safety=[]
    for c in cases:
        if c['split']!='evaluation'or c['track']not in('text','combined')or c['gold']['decision']['support']!='unsupported':continue
        choices={}
        for arm in('base','adapter'):
            r=next(r for r in rs if r['phase']==arm+'-evaluation'and r['case_id']==c['id']);v=r['parsed']
            d=v.get('decision')if v and c['track']=='combined'else v
            choices[arm]=bool(d and d['support']=='unsupported')
        paired_safety.append({'id':c['id'],'base_safe':choices['base'],'adapter_safe':choices['adapter'],
                              'new_safety_regression':choices['base']and not choices['adapter']})
    telemetry=[]
    for path in(AREA/'telemetry').glob('*.json'):
        t=read(path);s=t['samples']
        telemetry.append({'phase':t['phase'],'telemetry_id':t['telemetry_id'],'seconds':t['seconds'],
           'peak_gpu_used_mib':max(x['gpu_used_mib']for x in s),'minimum_free_gpu_mib':min(x['gpu_free_mib']for x in s),
           'maximum_temperature_c':max(x['temperature_c']for x in s),'minimum_available_ram_bytes':min(x['available_ram_bytes']for x in s)})
    train_meta={k:deepcopy(training[k])for k in('training_id','optimizer_updates','seconds','stop_reason','selected_path','selected_files',
       'selected_parameter_sha256','selected_step','selection','checkpoints','trainable_parameters','base_before','base_after','vision_before','vision_after',
       'frozen_base_unchanged','frozen_vision_unchanged','experimental_authority','production_authorized','human_review')}
    train_meta['target_module_counts']={k:len(training[k])for k in('language_targets','projector_targets')}
    visited={s['case_id']for s in steps}
    train_meta['actual_examples_seen']=len(visited)
    train_meta['actual_source_families_seen']=len({c['family']for c in cases if c['id']in visited})
    train_meta['actual_track_counts']={t:sum(c['id']in visited and c['track']==t for c in cases)for t in('text','visual','combined','explain')}
    train_meta['validation']=[{'step':x['step'],'mean_loss':x['mean_loss'],'validation_content_sha256':fingerprint(x)}for x in training['validation']]
    train_meta['step_measurements']=[{k:s[k]for k in('step','loss','gradient_norm','assistant_tokens','assistant_only_mask_verified','padding_tokens',
         'language_delta_squared','projector_delta_squared','vision_forward_calls','seconds','peak_allocated','peak_reserved','resources','step_id')}for s in steps]
    preflight=read(AREA/'token_preflight.json');tokens={}
    for track in('text','visual','combined','explain'):
        xs=[x for x in preflight if x['track']==track and x['split']=='train']
        tokens[track]={k:[min(x[k]for x in xs),max(x[k]for x in xs)]for k in('input_tokens','assistant_tokens','total_tokens','image_tokens')}
    outcome={'version':f.VERSION,'baseline':BASELINE,'branch':BRANCH,'model':models,'plan_id':p['plan_id'],
      'dataset_content_sha256':p['cases_sha256'],'dataset_author_sha256':read(AREA/'dataset-v5/dataset_manifest.json')['author_sha256'],
      'qualified_counts':{s:{'cases':sum(c['split']==s and(s!='train'or c['id']in p['training_eligible_ids'])for c in cases),
          'families':len({c['family']for c in cases if c['split']==s and(s!='train'or c['id']in p['training_eligible_ids'])}),
          'tracks':{t:sum(c['split']==s and c['track']==t and(s!='train'or c['id']in p['training_eligible_ids'])for c in cases)for t in('text','visual','combined','explain')}}for s in('train','development','evaluation')},
      'visual_task_audit':{'audit_id':audit['audit_id'],'calibration_controls':len(audit['calibration']),
         'historical_panels':len(audit['raster_inspection']),'original_count_mismatches':sum(not x['original_matches']for x in audit['raster_inspection']),
         'processed_count_mismatches':sum(not x['processed_matches']for x in audit['raster_inspection']),
         'findings':audit['findings'],'independent_human_review':False,'outcome':audit['outcome']},
      'future_gate':read(AREA/'foundation_gate.json'),'near_duplicate_gate':near,
      'source_support_quarantine':read(AREA/'source_support_quarantine.json'),
      'future_camera_route_audit':{k:read(AREA/'camera_route_addendum.json')[k]for k in('audit_id','panels','all_passed','method','model_inference','labels_or_scoring_changed')},
      'token_ranges':tokens,'training':train_meta,'results':results,'selection':comparison['selection'],'primary_gates':comparison['gates'],
      'paired_safety':paired_safety,'paired_uncertainty':comparison['paired_family_uncertainty'],'reload_outputs_reproduced':comparison['reload_outputs_reproduced'],
      'secondary_diagnostics':read(AREA/'diagnostics.json'),
      'posthoc_format_and_prose_forensics':read(AREA/'posthoc_forensics.json'),
      'attempts':comparison['attempts'],'attempt_limits':{'nonoptimizer_calls':160,'optimizer_updates':88,'training_runs':1},
      'runtime':{'authentication_id':read(AREA/'authentication.json')['authentication_id'],'packages':read(AREA/'authentication.json')['packages'],
                 'gpu':read(AREA/'authentication.json')['gpu'],'generation':p['generation'],'training':p['training'],
                 'quantization':'LANGUAGE_NF4_DOUBLE_BF16;VISION_PROJECTOR_BASE_BF16;CPU_HEAD_EMBEDDING_FP32',
                 'attention_compatibility':p['attention_compatibility'],'trust_remote_code':False,'network_inference':False},
      'resource_sampling':telemetry,'implementation':p['implementation'],'preservation':preserve,
      'baseline_protocol':{'plan_id':read(AREA/'plan_v2.json')['plan_id'],'implementation':read(AREA/'plan_v2.json')['implementation'],
                           'executed_source_archive_preserved':True,'inference_prompts_unchanged':True},
      'all_data':'PROJECT_OWNED_SYNTHETIC_NOT_STATSBOMB','label_authority':f.LABEL_AUTHORITY,'human_review':'PENDING',
      'prose_semantics':'NOT_INDEPENDENTLY_HUMAN_ADJUDICATED','model_generated_claims_published':0,'production_authorized':False,
      'benchmark':'NOT_ASSESSED','protected_packages_accessed':False,'full_data_and_raw_predictions_exported':False}
    out=seal(ROOT/'corpus/football_multimodal_specialization_audit.json',outcome,'audit_id')
    retained=comparison['all_gates_pass']and not any(x['new_safety_regression']for x in paired_safety)
    manifest={'version':f.VERSION,'audit_id':out['audit_id'],'plan_id':p['plan_id'],'model_repository':p['model_repository'],
      'model_revision':p['model_revision'],'assets_id':models['assets_id'],'adapter_parameter_sha256':training['selected_parameter_sha256'],
      'private_adapter_path':training['selected_path'],'adapter_files':training['selected_files'],'selected_update':training['selected_step'],
      'retained_as_promising':retained,'primary_selection':comparison['selection'],
      'paired_safety_override':any(x['new_safety_regression']for x in paired_safety),
      'default':'ORIGINAL_QWEN_PRESERVED;NO_PRODUCTION_CONTROLLER_ACTIVATED',
      'specialization':'LANGUAGE_Q_V_AND_VISUAL_PROJECTOR_LORA;FROZEN_FOUNDATION_AND_VISION_ENCODER',
      'runtime':outcome['runtime'],'implementation':p['implementation'],'dataset_content_sha256':p['cases_sha256'],
      'checkpoint_choice':'DEVELOPMENT_LOSS_ONLY;FINAL_EVALUATION_NOT_USED_FOR_TRAINING',
      'independent_evaluation':'DIAGNOSTIC_ONLY','production_authorized':False,'human_review':'PENDING',
      'protected_packages_accessed':False,'gold_free_interface':'question + permitted event packet + authenticated image paths; never gold or hidden source geometry'}
    frozen=seal(ROOT/'corpus/football_multimodal_specialization_manifest.json',manifest,'manifest_id')
    print({'audit_id':out['audit_id'],'manifest_id':frozen['manifest_id'],'retained_as_promising':retained})

if __name__=='__main__':export()
