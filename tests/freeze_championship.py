"""Finalize a metadata-only configuration; never change ranking or run inference."""
from pathlib import Path
import json,subprocess,sys
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.local_llm_context import file_hash,PINS
from tacticscopilot.ai.championship_runtime import Budget,TAGS,AREA
from tacticscopilot.ai.championship_adapter import SelectedController
from tacticscopilot.ai.tactical_geometry import TacticalError
from tacticscopilot.ai.recovery_runtime import RecoveryRuntime,MODELS,OPTIONAL
import run_model_championship as run
import audit_model_championship as audit

ROOT=run.ROOT


def freeze():
    store=run.LocalCorpusStore(ROOT);a=run.read(ROOT/'corpus/local_model_championship_audit.json');run.checked(a,'audit_id')
    assert a==run.read(store.path(AREA+'audit.json'))
    s=a['selection'];run.checked(s,'selection_id');assert s==run.read(ROOT/'corpus/local_model_selection.json')
    regression=run.read(store.path(AREA+'regression.json'));run.checked(regression,'verification_id')
    assert regression['implementation']==audit.source_inputs() and regression['log_sha256']==file_hash(store.path(AREA+'full_regression.log'))
    before=run.read(store.path(AREA+'before.json'))
    assert all(file_hash(ROOT/p)==h for p,h in before['tracked'].items())
    assert all(file_hash(store.path(p))==h for p,h in before['private'].items())
    historical_models=[]
    for tag in (*MODELS,OPTIONAL):
        model=RecoveryRuntime(ROOT,tag)  # hashes only; never starts any process
        historical_models.append({'tag':tag,'weights_sha256':model.identity['weights_sha256']})
    budget=Budget(store.path(AREA+'budget'),a['plan']['plan_id']);entries=budget.entries()
    assert len(entries)==a['attempts']<=400 and sum(e['phase']=='probe' for e in entries)<=3
    assert len({(e['candidate'],e['phase'],e['trial'],e['stage']) for e in entries})==len(entries)
    for key in TAGS:
        for phase,cap in Budget.CAPS.items():assert sum(e['candidate']==key and e['phase']==phase for e in entries)<=cap
    diagnostics={};thinking={};visual=run.read(run.VISUAL);fixture=run.read(run.TEXT)
    for candidate in a['candidates']:
        key=candidate['candidate'];failures=[];field={};present={};used=[]
        for row in candidate.get('text',{}).get('rows',[]):
            used+=row['record_ids']
            if row['end_to_end_correct']:continue
            q=next(x for x in fixture['text'] if x['id']==row['id'])
            actual_p=None
            if len(row['record_ids'])>1:
                record=run.read(store.path(AREA+'records/'+row['record_ids'][1]+'.json'))
                actual_p=record['parsed']['perspective'] if record['parsed'] else None
            failures.append({'id':row['id'],'expected_intent':q['intent'],'actual_intent':row['actual'],
                'false_refusal':row['false_refusal'],'expected_perspective':q['perspective'],'actual_perspective':actual_p,
                'upstream_perspective_failure':row['upstream_perspective_failure'],'host_status':row['status']})
        for row in candidate.get('vision',{}).get('rows',[]):
            v=next(x for x in visual['trials'] if x['id']==row['id'])
            record=run.read(store.path(AREA+'records/'+row['record_ids'][0]+'.json'));pred=record['parsed'];used+=row['record_ids']
            for label,fields in v['expected']['panels'].items():
                for name,value in fields.items():
                    is_correct=bool(pred and pred['panels'][label][name]==value)
                    field.setdefault(name,{'correct':0,'total':0});field[name]['total']+=1;field[name]['correct']+=is_correct
                    if fields['present']=='YES':
                        present.setdefault(name,{'correct':0,'total':0});present[name]['total']+=1;present[name]['correct']+=is_correct
        first=next((run.read(store.path(AREA+'records/'+rid+'.json')) for rid in used),None)
        thinking[key]=bool(first and 'thinking' in first['runtime']['capabilities'])
        for rid in used:
            record=run.read(store.path(AREA+'records/'+rid+'.json'))
            assert record['runtime']['runtime_sha256']==PINS['runtime_executable_sha256']
        diagnostics[key]={'text_failures':failures,'visual_all_panel_fields':field,'visual_present_panel_fields':present,
            'diagnostic_policy':'Not used to change frozen selection criteria or denominators.'}
    real=run.read(store.path(AREA+'real_protocol.json'));authcases=[]
    original=run.read(ROOT/'corpus/local_joint_integration_audit.json')
    fixed=run.read(store.path(AREA+'source_cases/'+real[0]['case_id']+'.json'))
    original_values={(p['source']['event_uuid'],k):(v['value'],v['unit']) for p in original['panels'] for k,v in p['metrics'].items()}
    assert len(fixed['numeric_claims'])==9 and all(original_values[(c['source']['event_uuid'],c['metric_key'])]==(c['value'],c['unit']) for c in fixed['numeric_claims'])
    for q in real:
        item={k:q[k] for k in ('id','case_id','match_id','candidate_id','event_uuids','source_sha256','screening')}
        item['panel_annotations']=[{'panel':e['panel'],'event_uuid':e['source']['event_uuid'],'action':e['action'],
            'pressure':e['pressure'],'outcome':e['outcome'],'availability':e['availability']} for e in q['events']]
        authcases.append(item)
    gpu_bytes=store.path(AREA+'gpu_initial.csv').read_bytes()
    gpu_text=gpu_bytes.decode('utf-16' if gpu_bytes.startswith(b'\xff\xfe') else 'utf-8-sig').strip()
    config={'version':'championship-frozen-outcome-configuration-v1','audit_id':a['audit_id'],'selection_id':s['selection_id'],
        'plan_id':a['plan']['plan_id'],'baseline':s['baseline'],'selected_text':s['qualified_text'],'selected_visual':s['qualified_visual'],
        'provisional_text':s['best_observed_text'],'provisional_visual':s['best_observed_visual'],
        'restricted_adoption_allowed':s['restricted_adoption_allowed'],'semantic_status':s['semantic_status'],'visual_status':s['visual_status'],
        'runtime_version':'0.40.8','runtime_sha256':PINS['runtime_executable_sha256'],'thinking_disabled':thinking,
        'text_options':s['text_options'],'vision_options':s['vision_options'],'prompts':s['prompts'],'implementation':s['implementation'],
        'context_tokens':4096,'maximum_loaded_models':1,'owned_loopback':'127.0.0.1:11439',
        'source_authentication':'UNCHANGED_R3_TRUSTED_CASE_AND_ORIGINAL_CLAIM_KERNEL',
        'datasets':{'text':s['text_dataset_sha256'],'visual':s['visual_dataset_sha256']},
        'model_measurements':{c['candidate']:{'model':c['model'],'text':c.get('text',{}).get('metrics'),'real':c.get('real',{}).get('metrics'),
             'visual':c.get('visual_metrics'),'score':c.get('text_score'),'phase_resources_latency':c['phase_statistics']} for c in a['candidates']},
        'hardware':{'windows':run.read(store.path(AREA+'windows.json')),'cpu':run.read(store.path(AREA+'cpu.json')),
                    'gpu_initial_csv':gpu_text,
                    'disk_before':run.read(store.path(AREA+'disk.json'))},
        'authenticated_cases':authcases,'diagnostics':diagnostics,'paired_comparisons':a['paired_comparisons'],
        'regression':{k:v for k,v in regression.items() if k!='implementation'},
        'historical_models_verified_unchanged':historical_models,'historical_private_files_preserved':len(before['private']),
        'original_numeric_values_units_uuids_preserved':9,
        'original_storyboard_sha256':'b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7',
        'new_inference_attempts':a['attempts'],'maximum_attempts':400,'inference_retries':0,
        'evaluated_capabilities':['Restricted scalar intent','Eligible analytical perspective choice','Source-bound deterministic answer assembly',
            'Small controlled visual attribute screening, image-only and image-plus-limitations separately'],
        'unsupported_capabilities':['Continuous anonymous player tracking','Complete-team shape','Causal proof','Unseen-player identity',
            'Physical pressure inferred from proximity','Real-image exact counts/distribution','Unreviewed prose entailment','Unrestricted ReAct'],
        'blind_test_recommendation':'Strongest observed text model A as explicitly experimental frozen comparison; retain prior approved baseline unchanged. No blind packet accessed.',
        'practical_configuration':'A restricted text decisions plus corrected R3 authenticated deterministic host; visual off by default. D is a separate experimental draft-only visual option.',
        'ensemble_performance':'NOT_EVALUATED','benchmark':'NOT_ASSESSED','human_review':'PENDING','external_ai_transmission':'NOT_AUTHORIZED'}
    config['configuration_id']=config_hash(config)
    if not config['restricted_adoption_allowed']:
        try:SelectedController(config,trusted_manifest_id=config['configuration_id'])
        except TacticalError:pass
        else:raise AssertionError('FAILED_CHAMPIONSHIP_WAS_AUTOMATICALLY_ENABLED')
    run.save(store,'frozen_configuration.json',{k:v for k,v in config.items() if k!='configuration_id'},'configuration_id')
    (ROOT/'corpus/local_model_championship_configuration.json').write_text(json.dumps(config,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({'configuration_id':config['configuration_id'],'adoption_allowed':config['restricted_adoption_allowed'],
        'regression_passed':regression['passed'],'historical_models_verified':len(historical_models),'new_inference':0}))


if __name__=='__main__':freeze()
