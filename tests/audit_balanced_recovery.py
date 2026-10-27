"""Offline preservation, exact replay, and content-allowlisted public export."""
from collections import Counter
from copy import deepcopy
import subprocess,re
from prepare_balanced_recovery import ROOT,AREA,OLD,B,BASELINE,BRANCH,read,seal,digest,fingerprint
from evaluate_balanced_recovery import replay,score_arm,decision,observation


def preserve():
    before=read(AREA/'before.json');assert all(digest(ROOT/n)==h for n,h in before['tracked'].items())
    count=skipped=0
    for n,h in before['private'].items():
        if any(x in n.lower()for x in('sealed','blind','hamzzah','independent_eval','evaluation_package')):skipped+=1;continue
        assert digest(ROOT/'.local_corpus'/n)==h,'HISTORICAL_PRIVATE_CHANGED';count+=1
    for key,args in [('local_heads',['git','for-each-ref','--format=%(refname) %(objectname)','refs/heads']),
                     ('remote_heads',['git','ls-remote','--heads','origin'])]:
        now=subprocess.check_output(args,cwd=ROOT,text=True).splitlines()
        assert all(x in now for x in before[key].splitlines()if BRANCH not in x)
    from tacticscopilot.ai.retrieval_index import verify_corpus
    chunks,binding=verify_corpus(ROOT)
    assert len(chunks)==87 and len(binding['sources'])==4
    assert sum(s['counts']['quarantined_research_paragraphs']for s in binding['sources'])==80
    out=seal(AREA/'preservation.json',{'baseline':BASELINE,'historical_tracked_files':len(before['tracked']),
      'private_files_rehashed':count,'protected_name_entries_not_opened':skipped,'historical_branch_heads_unchanged':True,
      'original_metrics_storyboard_and_five_mcp_contracts':'UNCHANGED','historical_models_adapters_results':'UNCHANGED',
      'literature_editions':4,'chunks':87,'omissions':80,'human_review':'PENDING','benchmark':'NOT_ASSESSED',
      'original_pilot_strict_screen':'REJECT','external_restricted_source_transfer':'NOT_AUTHORIZED','protected_packages_accessed':False},'preservation_id')
    print({'preservation_id':out['preservation_id'],'private_files_rehashed':count})


def verify():
    p,cases,ledger,rs=replay();comparison=read(AREA/'comparison.json');train=read(AREA/'training.json')
    assert comparison['comparison_id']==fingerprint({k:v for k,v in comparison.items()if k!='comparison_id'})
    for arm in('base','warm','new'):
        scored,_,_=score_arm(arm,cases,rs,p)
        assert scored==comparison['arms'][arm]
    steps=[read(x)for x in sorted((AREA/'training_steps').glob('*.json'))]
    assert len(steps)==train['optimizer_updates']
    assert train['frozen_base_unchanged']and train['frozen_vision_unchanged']
    assert train['initial_parameter_sha256']=='6774321edb48325788a66224946719a29aabb27cb60e34a264b2876fec66874c'
    for x in steps:
        assert x['assistant_only_mask_verified']and not x['padding_tokens']and x['language_delta_squared']>0
        if x['token_accounting']['actual_pixel_tensor_present']:assert x['projector_delta_squared']>0 and x['vision_forward_calls']>0
        assert ledger[x['number']-1]['kind']=='optimizer'
    for checkpoint in train['checkpoints']:
        for n,h in checkpoint['files'].items():assert digest(AREA/checkpoint['path']/n)==h
    for n,h in read(OLD/'training.json')['selected_files'].items():assert digest(OLD/'adapters/step-087'/n)==h
    return {'comparison_id':comparison['comparison_id'],'recorded_generations':len(rs),'optimizer_updates':len(steps),
            'scores_replayed_exactly':True,'saved_adapters_verified':True,'source_masks_and_gradients_verified':True,
            'new_model_executions':0,'protected_packages_accessed':False}


def export():
    verified=verify();p,cases,ledger,rs=replay();comparison=read(AREA/'comparison.json');train=read(AREA/'training.json')
    steps=[read(x)for x in sorted((AREA/'training_steps').glob('*.json'))]
    public={k:deepcopy(comparison[k])for k in('comparison_id','plan_id','gates','balanced_qualification','selection','uncertainty','reload_reproduced','warm_load_reproduced','attempts')}
    public['arms']=deepcopy(comparison['arms'])
    inspections=read(AREA/'private_claim_inspection.json')
    for arm in('base','warm','new'):
        examples=inspections[arm]
        types={}
        for example in examples:
            for claim in example['claims']:
                kind=claim['kind'];span=claim['span'].lower()
                if kind=='identity_temporal_causal':
                    kind='citation'if re.search(r'https?://|doi:|\[[ef]\d+\]',span)else'causal'if re.search(r'caus|guarantee|prove|ensure',span)else'temporal_tracking'if re.search(r'moved|ran|runs|trajectory',span)else'identity_relationship'
                item=types.setdefault(kind,Counter());item[claim['verdict']]+=1
        public['arms'][arm]['descriptive_claim_types']={k:dict(v)for k,v in types.items()}
    for output in public['arms'].values():
        failures=output.pop('failures')
        counts=Counter()
        for row in failures:
            for key in('task_correct','support_correct','focus_correct','critical_visual_correct'):
                if row.get(key)is False:counts[key]+=1
            counts.update(row.get('visual',{}).get('errors',[]))
        output['failure_category_counts']=dict(counts)
    # Additional descriptive breakdowns do not change frozen primary metrics
    # or selection gates. Focus is measured independently of topic routing.
    for arm in('base','warm','new'):
        lookup={x['case_id']:x for x in rs if x['phase']==arm+'-evaluation'}
        breakdown={};confusions={};attributes={}
        for track in('text','combined'):
            examples=[c for c in cases if c['split']=='evaluation'and c['track']==track]
            opportunities=[c for c in examples if c.get('perspective')and c.get('supported')]
            focus_correct=routed=routed_focus_correct=0
            for c in opportunities:
                d=decision(c,lookup[c['id']]['parsed']);g=c['gold']['decision']
                focus_correct+=bool(d and d['focus']==g['focus'])
                route=bool(d and d['task']==g['task']);routed+=route
                routed_focus_correct+=bool(route and d['focus']==g['focus'])
            breakdown[track]={'intended_opportunities':len(opportunities),'focus_correct_ignoring_routing':focus_correct,
              'correct_topic_routed':routed,'conditional_focus_correct':routed_focus_correct,'conditional_focus_denominator':routed,
              'primary_joint_opportunity_metric_unchanged':True}
            matrix={}
            for c in examples:
                d=decision(c,lookup[c['id']]['parsed']);g=c['gold']['decision']
                matrix.setdefault(g['task'],Counter())[d['task']if d else'INVALID']+=1
            confusions[track]={k:dict(v)for k,v in matrix.items()}
        for track in('visual','combined'):
            counts={}
            for c in cases:
                if c['split']!='evaluation'or c['track']!=track:continue
                v=observation(c,lookup[c['id']]['parsed']);g=c['gold']['observation']
                fields=[('scene',bool(v and v['scene']==g['scene'])),('panel_count',bool(v and len(v['panels'])==len(g['panels'])))]
                for i,panel in enumerate(g['panels']):
                    actual=v['panels'][i]if v and i<len(v['panels'])else{}
                    fields.extend((k,actual.get(k,object())==value)for k,value in panel.items())
                for key,correct in fields:
                    item=counts.setdefault(key,{'correct':0,'total':0});item['total']+=1;item['correct']+=correct
            attributes[track]=counts
        public['arms'][arm]['descriptive_perspective_breakdown']=breakdown
        public['arms'][arm]['intent_confusions']=confusions
        public['arms'][arm]['attribute_breakdown']=attributes
    from tacticscopilot.ai import multimodal_qualification as q
    pair_results={}
    for arm in('base','warm','new'):
        lookup={x['case_id']:x for x in rs if x['phase']==arm+'-evaluation'};groups={}
        for c in cases:
            if c['split']=='evaluation'and c.get('pair_kind')=='position_only':groups.setdefault(c['family'],[]).append(c)
        paired=[]
        for family,views in sorted(groups.items()):
            correct=True
            for c in views:
                v=observation(c,lookup[c['id']]['parsed']);field=c['pair_field']
                correct=correct and bool(v and v['panels']and v['panels'][0][field]==c['gold']['observation']['panels'][0][field])
            paired.append({'id':family,'family':family,'joint':correct})
        pair_results[arm]=paired
    public['descriptive_position_pair_uncertainty']={}
    for left in('base','warm'):
        interval=q.clustered_difference(pair_results[left],pair_results['new'],'joint',seed=222)
        interval['new_minus_reference']=interval.pop('qwen_minus_internvl')
        public['descriptive_position_pair_uncertainty'][left+'-to-new']=interval
    public['descriptive_paired_diagram_uncertainty']={}
    for left in('base','warm'):
        paired={}
        for arm in(left,'new'):
            lookup={x['case_id']:x for x in rs if x['phase']==arm+'-evaluation'}
            paired[arm]=[{'id':c['id'],'family':c['family'],
              'joint':q.assess_vision(c['gold']['observation'],observation(c,lookup[c['id']]['parsed']))['complete']}
              for c in cases if c['split']=='evaluation'and c['track']=='visual'and c.get('scene_id')]
        interval=q.clustered_difference(paired[left],paired['new'],'joint',seed=222)
        interval['new_minus_reference']=interval.pop('qwen_minus_internvl')
        public['descriptive_paired_diagram_uncertainty'][left+'-to-new']=interval
    public['metric_scope_notes']={
      'intent':'36 text/combined decisions; image-only and prose have no intent score',
      'supported_joint':'24 supported classification requests; combined requires decision and the designated spatial field, not every scene property',
      'visual_primary_bootstrap':'Frozen visual joint measures designated first-panel field, not complete diagram; complete-diagram intervals are descriptive additions',
      'perspective_opportunity':'Full task/support/focus conjunction, with upstream failures included; raw focus and routing-conditional focus also reported',
      'controls':'Critical controls test scene/panels/defender counts; full object completeness is separate',
      'prose':'Automatic resolution is controlled-language coverage, not a human usefulness or complete entailment score',
      'false_refusals':'24 supported classification requests; prose is not included in this denominator'}
    public['posthoc_explanation_diagnostic']=read(AREA/'posthoc_explanation_diagnostic.json')
    public['posthoc_evidence_packet_overlap']=read(AREA/'posthoc_evidence_packet_overlap.json')
    public['posthoc_metadata_revision']=2
    public['step_status']='PARTIAL_QUALIFICATION_AND_SOURCE_INDEPENDENCE_BLOCKED'
    # Score rows contain only IDs, aggregate counts and correctness booleans;
    # neither raw prose spans nor model decisions nor gold labels are exported.
    public['baseline']=BASELINE;public['branch']=BRANCH
    public['model']=read(B/'qwen-assets.json');public['authentication']=read(AREA/'authentication.json')
    public['data_audit']=read(AREA/'data_audit.json');public['control_audit']=read(AREA/'control_audit.json')
    public['supplementary_source_audit']=read(AREA/'supplementary_source_audit.json');public['calibration']=read(AREA/'calibration.json')
    public['historical_prose_diagnostic']=read(AREA/'historical_prose_diagnostic.json')
    margin=read(AREA/'nearest_margin_posthoc_audit.json');direction=read(AREA/'nearest_direction_posthoc_audit.json')
    public['posthoc_nearest_direction_audit']={'source_audit_id':margin['audit_id'],'direction_audit_id':direction['audit_id'],
      'panels_checked':margin['panels'],'near_distance_ties':len(margin['near_ties']),
      'ambiguous_direction_targets':direction['ambiguous_direction_panels'],
      'final_predictions_consulted':False,'primary_scores_or_labels_changed':False,
      'scope':'Near-tie defenders all share the same required direction label; no unique player identity is inferred.'}
    public['latency_limitation']='Offline regression and preservation checks overlapped portions of baseline and new-arm execution; timings are observed resource measurements, not an isolated paired speed benchmark.'
    public['training']={k:deepcopy(train[k])for k in('training_id','optimizer_updates','seconds','stop_reason','initial_parameter_sha256','selected_path','selected_step',
      'selected_files','selected_parameter_sha256','selection','development_loss_eligible','checkpoints','trainable_parameters','base_before','base_after',
      'vision_before','vision_after','frozen_base_unchanged','frozen_vision_unchanged','experimental_authority')}
    for key in('budget_finalized_offline','frozen_verification_scope','new_training_or_model_inference'):
        if key in train:public['training'][key]=train[key]
    if(AREA/'budget_model_reference.json').exists():public['training']['fresh_base_reference']=read(AREA/'budget_model_reference.json')
    public['training']['validation']=[{k:x[k]for k in('step','mean_loss','track_losses','validation_id')}for x in train['validation']]
    public['training']['development']=train['development']
    public['training']['steps']=[{k:x[k]for k in('step','track','loss','gradient_norm','assistant_tokens','language_delta_squared','projector_delta_squared',
      'assistant_only_mask_verified','padding_tokens','vision_forward_calls','seconds','peak_allocated','peak_reserved','resources','step_id')}for x in steps]
    seen={x['case_id']for x in steps}
    public['training']['examples_seen']=len(seen);public['training']['families_seen']=len({c['family']for c in cases if c['id']in seen})
    selected_seen={x['case_id']for x in steps if x['step']<=train['selected_step']}
    public['training']['selected_checkpoint_examples_seen']=len(selected_seen)
    public['training']['selected_checkpoint_families_seen']=len({c['family']for c in cases if c['id']in selected_seen})
    telemetry=[]
    for path in(AREA/'telemetry').glob('*.json'):
        x=read(path);s=x['samples'];telemetry.append({'phase':x['phase'],'telemetry_id':x['telemetry_id'],'seconds':x['seconds'],
          'peak_gpu_used_mib':max(v['gpu_used_mib']for v in s),'minimum_free_gpu_mib':min(v['gpu_free_mib']for v in s),
          'maximum_temperature_c':max(v['temperature_c']for v in s),'minimum_available_ram_bytes':min(v['available_ram_bytes']for v in s)})
    public['resources']=telemetry
    public['external_deadline_guard']=read(AREA/'deadline_guard_result.json')
    rows=read(AREA/'token_preflight.json');public['token_ranges']={}
    for t in('text','visual','combined','explain'):
        xs=[x for x in rows if x['split']=='train'and x['track']==t]
        public['token_ranges'][t]={k:[min(x[k]for x in xs),max(x[k]for x in xs)]for k in('input_tokens','assistant_tokens','total_tokens','image_tokens')}
    public['runtime']={k:deepcopy(p[k])for k in('generation','maximum_nonoptimizer_attempts','maximum_optimizer_updates','maximum_processed_tokens','seed','do_sample',
      'training','attention_compatibility','attention_equivalence_id','placement','implementation','inherited_runtime_sha256','native_runtime_sha256','schema_sha256',
      'selection_rules','data_audit_source_sha256','author_sha256','source_family_bootstrap','minimum_initial_free_vram_bytes','minimum_free_ram_bytes',
      'minimum_free_vram_mib','stop_temperature_c','maximum_request_seconds','maximum_load_seconds')}
    public.update(preservation=read(AREA/'preservation.json'),offline_verification=verified,human_review='PENDING',production_authorized=False,
      source_origin='PROJECT_OWNED_SYNTHETIC_NOT_STATSBOMB',label_authority='AI_REVIEWED_EXPERIMENTAL_NOT_HUMAN_VERIFIED',benchmark='NOT_ASSESSED',
      protected_packages_accessed=False,raw_predictions_gold_images_and_weights_exported=False,claim_checker_is_full_nli=False,
      historical_scores_changed=False,model_claims_published=0,cases_content_sha256=p['cases_sha256'])
    audit=seal(ROOT/'corpus/balanced_multimodal_recovery_audit.json',public,'audit_id')
    manifest={'version':'balanced-multimodal-recovery-222-v1','audit_id':audit['audit_id'],'plan_id':p['plan_id'],
      'model_repository':p['model_repository'],'model_revision':p['model_revision'],'assets_id':public['model']['assets_id'],
      'warm_start_parameter_sha256':p['warm_parameter_sha256'],'selected_adapter_parameter_sha256':train['selected_parameter_sha256'],
      'selected_adapter_files':train['selected_files'],'private_adapter_path':train['selected_path'],'selected_update':train['selected_step'],
      'qualification':comparison['selection'],'adoption_authorized':False,'original_and_step087_preserved':True,
      'source_case_independence':'PARTIAL_TEXT_PACKET_OVERLAP','step_status':'PARTIAL',
      'runtime':public['runtime'],'dataset_content_sha256':p['cases_sha256'],'checkpoint_selection':'DEVELOPMENT_ONLY_NO_FINAL_LABEL_TUNING',
      'gold_free_interface':'tacticscopilot.ai.balanced_recovery_interface.request; caller authenticates source evidence',
      'human_review':'PENDING','protected_packages_accessed':False,'production_authorized':False,
      'independent_evaluation':'DIAGNOSTIC_ONLY'if not comparison['balanced_qualification']else'EXPERIMENTAL_ONLY_NOT_PRODUCTION'}
    m=seal(ROOT/'corpus/balanced_multimodal_recovery_manifest.json',manifest,'manifest_id')
    print({'audit_id':audit['audit_id'],'manifest_id':m['manifest_id'],'qualification':comparison['selection']})

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['preserve','verify','export']);a=p.parse_args()
    if a.phase=='verify':print(verify())
    else:{'preserve':preserve,'export':export}[a.phase]()
