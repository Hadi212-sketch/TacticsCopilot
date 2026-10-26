"""Pre-final registered strong legacy reference; no training or prompt tuning."""
import json
from tacticscopilot.ai.experimental_predictions import fingerprint
import run_ministral_unified as run
from prepare_ministral_unified import ROOT,AREA,read,pin,save,write,checkpoint


def register():
 p,d=run.check();dev=read(AREA/'development.json');pin(dev,'development_id')
 assert not any(read(f)['phase']in ('locked_final','legacy_ablation')for f in (AREA/'budget').glob('attempt-*.json'))
 assert dev['initial_weights']!='step216' # Otherwise the original ablation already covers it.
 spec=save('strong_reference_addendum.json',{'plan_id':p['plan_id'],'development_id':dev['development_id'],
  'weights':'step216','protocol':'legacy','cases':p['final_case_pins'],'registered_before_final_predictions':True,
  'reason':'PRESERVE_MATCHED_STRONGEST_PRIOR_CONTROLLER_REFERENCE_NOT_ONLY_UNFAMILIAR_CODE_FORMAT',
  'implementation_sha256':checkpoint.digest(__file__),'maximum_extra_requests':168,'global_inference_limit':850,
  'guaranteed_worst_case_total_requests_selected_atomic':704,
  'selection_reference':'LEGACY_STEP216_MATCHED_FINAL;SAME_ORIGINAL_NUMERICAL_THRESHOLDS;INITIAL_QUALIFICATIONS_PRESERVED',
  'thresholds_changed':False,'questions_or_gold_changed':False,'model_or_prompt_changes':False},'addendum_id')
 print(json.dumps({'addendum_id':spec['addendum_id'],'registered_before_final':True}))


def execute():
 p,d=run.check();spec=read(AREA/'strong_reference_addendum.json');pin(spec,'addendum_id')
 assert spec['implementation_sha256']==checkpoint.digest(__file__)
 assert read(AREA/'summary.json')['all_runs_finished']
 assert len(list((AREA/'budget').glob('attempt-*.json')))+3*len(d['evaluation'])<=850
 write(AREA/'strong_reference_started.json',{'addendum_id':spec['addendum_id'],'no_retry':True})
 run.prior.previous.prior_study.AREA=AREA;run.prior.previous.prior_study.reserve=run.reserve
 rt=run.Runtime(p);rt.load();rt.use('step216')
 try:
  result=rt.evaluate(d['evaluation'],'unchanged','strong_legacy_ablation')
  save('strong_legacy_ablation.json',result,'result_id')
  save('strong_reference_telemetry.json',{'readings':rt.telemetry},'telemetry_id')
  print(json.dumps({'completed':True,'requests':result['requests'],'metrics':result['metrics']}))
 finally:rt.stop.set()


if __name__=='__main__':
 import sys
 assert sys.argv[1:]in (['--register'],['--execute'])
 register()if sys.argv[1]=='--register'else execute()
