"""Freeze a research handoff, never a production promotion or training approval."""
from tacticscopilot.ai import ministral_recovery as m
import run_ministral_recovery as r


def freeze():
    audit=r.read(r.ROOT/'corpus/ministral_intelligence_recovery_audit.json');r.pin(audit,'audit_id')
    plan=r.read(r.AREA/'plan.json');r.pin(plan,'plan_id')
    visual_plan=r.read(r.AREA/'visual_plan.json');r.pin(visual_plan,'visual_plan_id')
    old=r.read(r.ROOT/'.local_corpus/ministral_experimental/adapter_manifest.json');r.pin(old,'adapter_id')
    files=[{'relative_path':'.local_corpus/ministral_experimental/adapter/'+name,'sha256':pin}for name,pin in old['files'].items()]
    assert all(r.prior.digest(r.ROOT/x['relative_path'])==x['sha256']for x in files)
    release={'version':'step215-restricted-ministral-handoff-v1','baseline':r.BASELINE,'audit_id':audit['audit_id'],
       'plan_id':plan['plan_id'],'dataset_id':plan['dataset_id'],'authority':m.AUTHORITY,
       'model_family':'MINISTRAL_3_8B','reference_ollama_tag':'ministral-3:8b-instruct-2512-q4_K_M',
       'text_checkpoint':'mistralai/Ministral-3-8B-Instruct-2512-BF16','checkpoint_revision':plan['checkpoint_revision'],
       'checkpoint_assets':plan['checkpoint_assets'],'packages':plan['packages'],
       'quantization':'NF4_DOUBLE_QUANT_BF16_COMPUTE','frozen_cpu_components':['VISION','PROJECTOR','OUTPUT_HEAD'],
       'preferred_text_arm':audit['final']['preferred'],'comparison_arms':['base','rejected'],
       'raw_accuracy_leader':'rejected','raw_accuracy_leader_status':'NOT_ADOPTED_FALSE_REFUSAL_REGRESSION',
       'old_adapter_id':old['adapter_id'],'adapter_file_pins':files,'new_adapter':None,
       'profile':audit['selected_profile'],'prompt_id':m.PROMPT_ID,'decision_catalog':m.ALLOWED,
       'format_normalization':'WHITESPACE_OR_SINGLE_COMPLETE_MARKDOWN_JSON_FENCE_ONLY',
       'grammar':'OFFICIAL_TOKENIZER_CLOSED_LABEL_TRIE;ALL_ELIGIBLE_LABELS_POSSIBLE;SYNTAX_NOT_AI_ACCURACY',
       'decoding':{'do_sample':False,'max_new_tokens':96,'max_input_plus_output_tokens':768},
       'interface_sha256':r.prior.digest(r.ROOT/'tests/infer_ministral_recovery.py'),
       'transport_sha256':r.prior.digest(r.ROOT/'src/tacticscopilot/ai/ministral_recovery_interface.py'),
       'executed_core':plan['implementation'],'visual_model':visual_plan['model'],
       'visual_prompt_profile':audit['visual']['selected'],'visual_accepted':False,
       'visual_runtime':audit['runtime_drift'],'text_adapter_visual_quality':'NOT_EVALUATED',
       'combined_text_vision_accuracy':'NOT_MEASURED','semantic_acceptance':'BLOCKED',
       'source_authentication':'ORIGINAL_TRUSTED_HOST_REQUIRED_NO_AUTHORITY_FROM_INPUT_JSON_OR_MODEL',
       'screening':'CASE_SPECIFIC_ORIGINAL_HOST;FIXED_WORLD_CUP_CASE_REJECT',
       'benchmark':'NOT_ASSESSED','human_reviews':'PENDING','production_authorized':False,
       'web_integration_ready':False,'independent_evaluation_interface_ready':True,
       'protected_64_and_24_accessed':False,'new_training_optimizer_updates':0,
       'future_inference_namespace':'.local_corpus/ministral_recovery_inference/RELEASE_ID',
       'future_inference_limit':192,'external_restricted_ai_transmission':'NOT_AUTHORIZED'}
    release['release_id']=r.score.fingerprint(release)
    r.write(r.AREA/'release.json',release)
    r.write(r.ROOT/'corpus/ministral_intelligence_recovery_release.json',release)
    print(r.json.dumps({'release_id':release['release_id'],'preferred':release['preferred_text_arm'],
        'production_authorized':False,'new_inference_requests':0}))


if __name__=='__main__':freeze()
