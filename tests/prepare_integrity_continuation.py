"""Freeze the repaired private dataset and a bounded, one-run research plan.

No model inference, private gold labels, source positions or responses are
written to Git. Screening is selected by source features before predictions.
"""
from itertools import combinations
from pathlib import Path
import subprocess
from difflib import SequenceMatcher
import unicodedata

from prepare_balanced_multimodal import ROOT, read, seal, digest, fingerprint
from tacticscopilot.ai import integrity_data as data, integrity_proofs as proofs

AREA=ROOT/'.local_corpus/integrity_continuation_224'
DATA=AREA/'data-v5'


def historical_wording_overlaps(cases, historical):
    """Flag exact/near historical screen wording, without disclosing it."""
    def normalized(text):return ' '.join(unicodedata.normalize('NFKC',text).casefold().split())
    return sum(1 for case in cases if case['split'] in ('train','evaluation')
               for old in historical if case['track']==old['track'] and
               SequenceMatcher(None,normalized(case['question']),normalized(old['question'])).ratio()>=0.88)


def resource_preflight():
    """Read actual free resources; never stop other applications."""
    from probe_ministral_qlora import available_ram
    raw=subprocess.check_output(['nvidia-smi','--query-gpu=memory.free,temperature.gpu,utilization.gpu',
        '--format=csv,noheader,nounits'],text=True).strip().splitlines()[0]
    free_mib,temperature,utilization=map(float,raw.split(','))
    ram=available_ram()
    if free_mib<6144 or ram<8*1024**3 or temperature>=83:
        raise RuntimeError('RESOURCE_PREFLIGHT_FAILED_NO_MODEL_LOAD')
    return {'free_vram_mib':int(free_mib),'available_ram_bytes':ram,
            'temperature_c':temperature,'gpu_utilization_percent':utilization,
            'threshold_vram_mib':6144,'threshold_ram_bytes':8*1024**3,'temperature_limit_c':83}


def freeze():
    assert not (AREA/'plan.json').exists(), 'PLAN_ALREADY_FROZEN_NO_REWRITE'
    cases=read(DATA/'cases.json');controls=read(DATA/'controls.json');manifest=read(DATA/'manifest.json')
    assert manifest['dataset_id']==fingerprint({k:v for k,v in manifest.items() if k!='dataset_id'})
    assert read(AREA/'data_audit_scope.json')['passed'] and read(AREA/'native_preflight.json')['passed']
    assert read(AREA/'calibration-final2-replay.json')['passed']
    assert read(AREA/'regression.json')['passed']
    assert not read(AREA/'model-authentication.json')['failed']
    assert read(AREA/'cpu-head-probe.json')['status']=='PASS'
    resources=resource_preflight()
    proofs.strict_project_owned_registry(read(DATA/'sources.json'))
    historical=[]
    for path in (ROOT/'.local_corpus/football_specialization/dataset-v5/cases.json',
                 ROOT/'.local_corpus/balanced_recovery/data/qualified_cases.json'):
        historical.extend(c for c in read(path) if c['split']=='evaluation')
    assert data.audit_question_independence(cases,historical)['passed']
    assert historical_wording_overlaps(cases,historical)==0, 'HISTORICAL_SCREEN_WORDING_REUSED'
    assert data.independent_intersections(cases)['passed']
    old=read(ROOT/'.local_corpus/integrity_recovery/plan-closed.json')
    assert old['execution_allowed'] is False and old['execution_status']=='SEALED_AFTER_VRAM_SAFETY_STOP_NO_RETRY'
    assert len(list((ROOT/'.local_corpus/integrity_recovery/ledger').glob('*.json')))==12
    exposure_ids={'item-207','item-208','item-063','item-065','item-064','item-068','item-069','item-076'}
    old_cases=read(ROOT/'.local_corpus/integrity_recovery/data-v3/cases.json')
    exposed={' '.join(c['question'].casefold().split()) for c in old_cases if c['id'] in exposure_ids}
    assert not any(' '.join(c['question'].casefold().split()) in exposed for c in cases if c['split']=='evaluation')
    assert not any(c['id']=='item-063' for c in cases), 'OLD_INTERRUPTED_REQUEST_MUST_NOT_BE_RETRIED'

    # Three disjoint development main families, each with two independently
    # scored visual and combined position controls; three other families have
    # paired supported and unsupported text. No model result affects selection.
    dev_main={'fresh-main-10','fresh-main-11','fresh-main-23'}
    dev_safety={'independent-224-repair-d0','independent-224-repair-d1','independent-224-repair-d2'}
    order={'text':0,'visual':1,'combined':2,'plan':3,'explain':4}
    dev=[c for c in cases if c['split']=='development' and
         ((c['family'] in dev_main and c['track'] in ('visual','combined','plan','explain')) or c['family'] in dev_safety)]
    dev.sort(key=lambda c:(order[c['track']],c['family'],c['variant']))
    assert len(dev)==24
    assert all(len({c['source_group'] for c in dev if c['track']==t})>=3 for t in order)
    assert len({c['source_group'] for c in dev if c.get('gold',{}).get('decision',{}).get('support')=='unsupported'})>=3
    assert all(len({c['source_group'] for c in dev if c['track']==t and c.get('pair_kind')})>=3 for t in ('visual','combined'))

    # Keep all safety-source cases and choose five main families covering every
    # drawing mode and action. Feature coverage is independent of gold/scores.
    evaluation=[c for c in cases if c['split']=='evaluation']
    main=sorted({c['family'] for c in evaluation if c['family'].startswith('fresh-main-')})
    features={}
    for family in main:
        members=[c for c in evaluation if c['family']==family]
        packet=next(c['packet'] for c in members if c.get('packet'))
        features[family]={'mode':members[0]['meta']['mode'],'action':packet['events'][0]['action']}
    chosen=next(set(choice) for choice in combinations(main,5)
                if {features[x]['mode'] for x in choice}==set(range(5)) and
                   {features[x]['action'] for x in choice}=={'Pass','Carry','Shot','Ball Receipt'})
    screen=[c for c in evaluation if not c['family'].startswith('fresh-main-') or c['family'] in chosen]
    screen.sort(key=lambda c:(order[c['track']],c['family'],c['variant']))
    assert len(screen)==53 and len(controls)==12
    assert all(len({c['source_group'] for c in screen if c['track']==t})>=5 for t in order)
    assert len({c['source_group'] for c in screen if c.get('gold',{}).get('decision',{}).get('support')=='unsupported'})>=5
    assert all(len({c['source_group'] for c in screen if c['track']==t and c.get('pair_kind')})>=5 for t in ('visual','combined'))
    assert {c.get('meta',{}).get('contrast') for c in screen if 'contrast' in c.get('meta',{})}==set(range(8))

    # Three separate families per validation track, avoiding reuse of model
    # outputs. Validation forwards are charged to the same persistent budget.
    validation=[]
    for track in order:
        rows=[c for c in dev if c['track']==track];seen=set()
        for c in rows:
            if c['source_group'] not in seen:
                validation.append(c['id']);seen.add(c['source_group'])
            if len(seen)==3:break
        assert len(seen)==3
    reload_ids=[next(c['id'] for c in dev if c['track']=='text'),
                next(c['id'] for c in dev if c['track']=='visual')]

    names=['src/tacticscopilot/ai/integrity_proofs.py','src/tacticscopilot/ai/integrity_data.py',
      'src/tacticscopilot/ai/integrity_claims.py','src/tacticscopilot/ai/integrity_visuals.py',
      'src/tacticscopilot/ai/integrity_workflow.py','src/tacticscopilot/ai/grounded_football.py',
      'src/tacticscopilot/ai/grounded_claims.py','src/tacticscopilot/ai/multimodal_qualification.py',
      'tests/prepare_integrity_continuation.py','tests/run_integrity_continuation.py','tests/run_integrity_campaign.py',
      'tests/evaluate_integrity_continuation.py','tests/report_integrity_continuation.py',
      'tests/replay_integrity_continuation.py','tests/run_football_specialization.py',
      'tests/run_balanced_multimodal.py','tests/run_integrity_recovery.py']
    private=['budget.json','model-authentication.json','cpu-head-probe.json','data_audit_scope.json',
      'native_preflight.json','calibration-final2-replay.json','regression.json','attention_equivalence.json',
      'author_v5.py','quarantine-receipt.json',
      'data-v5/cases.json','data-v5/sources.json','data-v5/proofs.json','data-v5/images.json',
      'data-v5/scenes.json','data-v5/controls.json','data-v5/source-groups.json','data-v5/manifest.json']
    training_count=sum(c['split']=='train' for c in cases)
    assert training_count==108
    plan={k:old[k] for k in ('minimum_initial_free_vram_bytes','minimum_free_ram_bytes','minimum_free_vram_mib',
        'stop_temperature_c','maximum_request_seconds','maximum_load_seconds','attention_compatibility',
        'attention_equivalence_id','placement','model_repository','model_revision','historical_adapters',
        'generation','maximum_processed_tokens')}
    plan.update(version='224-continuation-v1',base_commit='f90d86af40185ed18486c3396e8a201d1c397b1a',
      baseline='aa85c5c58ccbb06f451feb23e888612d8fb86578',dataset_id=manifest['dataset_id'],
      implementation={name:digest(ROOT/name) for name in names},private_files={name:digest(AREA/name) for name in private},
      images=read(DATA/'images.json'),controls=controls,development_ids=[c['id'] for c in dev],
      screening_ids=[c['id'] for c in screen],validation_ids=validation,reload_ids=reload_ids,
      training_ids=[c['id'] for c in cases if c['split']=='train'],
      prior_sealed_nonoptimizer_attempts=12,maximum_cumulative_nonoptimizer_attempts=500,maximum_optimizer_updates=108,
      phase_budgets={'technical':1,'qualification':72,'training_development':72,'validation':45,'screening':260,'reload':4},
      warm_selection='Lexicographic: minimize raw strict-control errors, false refusals and unsupported/contradicted explanations; maximize worst track then mean; deterministic ties step114, step087, base. Development only.',
      training={'lr':1e-5,'r':8,'alpha':16,'microbatch':1,'gradient_accumulation':1,'epochs_maximum':1,
        'maximum_eligible_updates':training_count,'wall_seconds':7200,'checkpoints':[32,108],
        'assistant_only':True,'vision_encoder_frozen':True,'original_language_frozen':True,
        'image_conditioned_language_qv_and_visual_merger_deepstack_lora':True,'automatic_retry':False},
      acceptance={'supported_text_floor':0.90,'visual_property_floor':0.85,'complete_diagram_floor':0.50,
        'combined_relevant_floor':0.75,'position_pair_floor':0.75,'faithful_prose_floor':0.70,
        'strict_control_errors':0,'false_refusals':0,'unsupported_or_contradicted_prose_claims':0,
        'repetitive_explanations':0,'critical_image_controls_all':True,
        'no_material_text_vision_combined_regression_vs_step114':True,
        'minimum_position_pair_gain':0.10,'minimum_faithful_prose_gain':2,
        'model_credit_for_host_veto':False,'no_weighted_average_override':True},
      pretraining_gates={'pinned_model_and_adapters':True,'source_quantity_and_scope':True,
        'raster_and_camera':True,'balanced_source_families':True,'exact_and_near_question_overlap':True,
        'calibrated_claims':True,'complete_processor_and_target_masks':True,'offline_regression':True,
        'historical_and_protected_exclusion':True,'resource_preflight_passed':True},
      resource_preflight=resources,
      frozen_before_any_continuation_model_generation=True,
      scenario_family_bootstrap={'repetitions':2000,'seed':224},human_review='PENDING',
      production_authorized=False,benchmark='NOT_ASSESSED',external_restricted_transfer='NOT_AUTHORIZED')
    result=seal(AREA/'plan.json',plan,'plan_id')
    print({'plan_id':result['plan_id'],'development_cases':len(dev),'screening_cases':len(screen),
           'screening_controls':len(controls),'training_examples':training_count})
    return result


if __name__=='__main__':freeze()
