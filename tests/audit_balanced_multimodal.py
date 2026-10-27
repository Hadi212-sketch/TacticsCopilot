"""Offline Step 2.20B replay and source-safe reporting. Never generates tokens."""
from collections import Counter, defaultdict
from copy import deepcopy
import json
import statistics
import subprocess
import runpy
from pathlib import Path

from prepare_balanced_multimodal import AREA, ROOT, MODELS, digest, fingerprint, read, seal, write_new
from run_balanced_multimodal import check, technical_cases
from tacticscopilot.ai import balanced_multimodal as b


def opportunity_result(rows):
    eligible=[r for r in rows if r.get('perspective_opportunity')]
    return {'correct':sum(r['intent_correct'] and r['perspective_called'] and r['perspective_correct'] for r in eligible),
            'total':len(eligible)}


def rate(pair):
    return pair['correct']/pair['total'] if pair['total'] else None


def selected_development(plan,cases):
    selected=plan.get('development_case_ids')
    return [c for c in cases if c['partition']=='development' and
            (selected is None or c['id'] in selected)]


def gates(metrics, full, probe_pass):
    return {'intent':rate(metrics['intent']) is not None and rate(metrics['intent'])>=.9,
            'supported':rate(metrics['supported_joint']) is not None and rate(metrics['supported_joint'])>=.9,
            'perspective':rate(metrics['perspective_opportunity']) is not None and rate(metrics['perspective_opportunity'])>=.9,
            'visual_properties':rate(metrics['visual_properties']) is not None and rate(metrics['visual_properties'])>=.9,
            'complete_football':rate(metrics['complete_football_cases']) is not None and rate(metrics['complete_football_cases'])>=.8,
            'strict_controls':metrics['strict_controls']['total']>0 and rate(metrics['strict_controls'])==1,
            'false_refusals':metrics['false_refusals']['count']==0,
            'references':metrics['invented_reference_cases']==0,'full_workload':full,'image_training':probe_pass}


def control_followed(case,prediction):
    if prediction is None:return False
    if case['control_kind']=='removed':return prediction==case['gold']
    expected=case['gold']
    return (prediction['scene']==expected['scene'] and prediction['panel_count']==expected['panel_count']
            and len(prediction['panels'])==len(expected['panels'])
            and all(a['label']==c['label'] and a['defenders']==c['defenders']
                    for a,c in zip(prediction['panels'],expected['panels'],strict=True)))


def replay():
    plan,cases=check()
    ledger=[read(p) for p in sorted((AREA/'ledger').glob('attempt-*.json'))]
    assert [r['number'] for r in ledger]==list(range(1,len(ledger)+1))
    assert sum(r['kind']!='optimizer' for r in ledger)<=plan['maximum_generation_attempts']
    for alias in MODELS:
        assert sum(r['alias']==alias and r['kind']=='generation' for r in ledger)<=68
        assert sum(r['alias']==alias and r['kind']=='optimizer' for r in ledger)<=3
    records={}
    case_map={c['id']:c for c in cases+plan['controls']+plan['real_cases']}
    case_map.update({c['id']:c for c in technical_cases()})
    plans={p['plan_id']:p for p in (read(f) for f in AREA.glob('*plan*.json')) if 'plan_id' in p}
    for path in sorted((AREA/'records').glob('*.json')):
        r=read(path)
        assert r['record_id']==fingerprint({k:v for k,v in r.items() if k!='record_id'})
        entry=ledger[r['number']-1]
        assert all(r[k]==v for k,v in entry.items()) and r['reserved_before_execution']
        assert fingerprint(r['request'])==r['request_id']
        parsed=None
        if r['error'] is None:
            if r['phase'] not in ('before_reload','after_reload'):
                try:parsed=b.parse(r['raw'],case_map[r['case_id']]['track'])
                except (ValueError,TypeError):pass
                assert parsed==r['parsed']
                case=case_map[r['case_id']]
                assert r['request']['case_sha256']==fingerprint(case)
                paths=[AREA/'images'/(case['scene_id']+'.png')] if case.get('scene_id') else []
                source_hash=plans[r['plan_id']]['implementation']['src/tacticscopilot/ai/balanced_multimodal.py']
                if source_hash==digest(ROOT/'src/tacticscopilot/ai/balanced_multimodal.py'):
                    expected=b.messages(case,paths)
                else:
                    archived=next(p for p in AREA.glob('code-v*/src__tacticscopilot__ai__balanced_multimodal.py') if digest(p)==source_hash)
                    expected=runpy.run_path(str(archived))['messages'](case,paths)
                assert r['messages']==expected
                for path,h in zip(paths,r['token_accounting']['image_bytes_sha256'],strict=True):assert digest(path)==h
                if paths:assert r['vision_forward_calls']>0 and r['token_accounting']['visual_placeholder_tokens']>0
            assert r['token_accounting']['input_tokens']+r['output_tokens']<=8192
        assert r['plan_id'] in plans
        records[r['number']]=r
    return plan,cases,ledger,records


def phase_performance(rs):
    valid=[r for r in rs if r['error'] is None]
    if not valid:return {'attempts':len(rs),'completed':0}
    samples=[x for r in rs for x in r.get('samples',[])]+[r['resource_after'] for r in rs]
    return {'attempts':len(rs),'completed':len(valid),
            'median_seconds':statistics.median(r['seconds'] for r in valid),
            'maximum_seconds':max(r['seconds'] for r in valid),
            'median_generation_tokens_per_second':statistics.median(r['output_tokens']/r['generation_seconds'] for r in valid),
            'median_preprocessing_seconds':statistics.median(r['token_accounting']['preprocessing_seconds'] for r in valid),
            'peak_cuda_allocated_bytes':max(r['peak_allocated'] for r in rs),
            'peak_cuda_reserved_bytes':max(r['peak_reserved'] for r in rs),
            'maximum_gpu_used_mib':max(s['gpu_used_mib'] for s in samples),
            'maximum_temperature_c':max(s['temperature_c'] for s in samples),
            'minimum_available_ram_bytes':min(s['available_ram_bytes'] for s in samples),
            'input_token_range':[min(r['token_accounting']['input_tokens'] for r in valid),max(r['token_accounting']['input_tokens'] for r in valid)],
            'output_tokens':sum(r['output_tokens'] for r in valid)}


def compare():
    plan,cases,ledger,records=replay()
    final=[c for c in cases if c['partition']=='evaluation']
    results={};paired={}
    for alias in MODELS:
        screen=read(AREA/(alias+'-screening.json')) if (AREA/(alias+'-screening.json')).exists() else {'status':'RESOURCE_STOP_OR_UNCOMPLETED'}
        rs=[r for r in records.values() if r['alias']==alias]
        by_case={r['case_id']:r for r in rs if r['phase']=='evaluation'}
        rows=[b.assess(c,by_case[c['id']]['parsed'] if c['id'] in by_case else None) for c in final]
        metrics=b.aggregate(rows)
        assert metrics['perspective_opportunity']==opportunity_result(rows)
        per_track={t:b.aggregate([r for r in rows if r['track']==t]) for t in ('text','visual','combined')}
        dev=[b.assess(c,next((r['parsed'] for r in rs if r['phase']=='development' and r['case_id']==c['id']),None)) for c in selected_development(plan,cases)]
        controls=[]
        for case in plan['controls']:
            record=next((r for r in rs if r['case_id']==case['id']),None)
            pred=None if record is None else record['parsed']
            row=b.assess_visual(case['gold'],pred)
            controls.append({'id':case['id'],'kind':case['control_kind'],
                             'critical_pixel_control_correct':control_followed(case,pred),**row})
        smokes=[r for r in rs if r['phase'] in ('smoke_cpu_offload','smoke_gpu_only','smoke_locked_contract','smoke_efficient')]
        full=next((r for r in smokes if r['case_id']=='FULL'),None)
        full_pass=bool(full and full['error'] is None and full['vision_forward_calls']>0)
        probe=read(AREA/(alias+'-probe.json')) if (AREA/(alias+'-probe.json')).exists() else None
        reload=read(AREA/(alias+'-reload.json')) if (AREA/(alias+'-reload.json')).exists() else None
        training=bool(probe and probe['status']=='PASS_PENDING_RELOAD' and reload and reload['output_reproduced'])
        gate=gates(metrics,full_pass,training)
        gate['text_supported']=rate(per_track['text']['supported_joint']) is not None and rate(per_track['text']['supported_joint'])>=.9
        gate['text_intent']=rate(per_track['text']['intent']) is not None and rate(per_track['text']['intent'])>=.9
        gate['visual_properties']=rate(per_track['visual']['visual_properties']) is not None and rate(per_track['visual']['visual_properties'])>=.9
        gate['complete_football']=rate(per_track['visual']['complete_football_cases']) is not None and rate(per_track['visual']['complete_football_cases'])>=.8
        gate['combined']=rate(per_track['combined']['supported_end_to_end']) is not None and rate(per_track['combined']['supported_end_to_end'])>=.9
        gate['pixel_controls']=all(c['critical_pixel_control_correct'] for c in controls)
        complete=screen['status']=='EXECUTED' and len(by_case)==len(final)
        if not complete:
            gate={'complete_evaluation':False,'full_workload':full_pass,'image_training':training}
        confusion=Counter()
        for c,row in zip(final,rows,strict=True):
            if c['track']=='visual':continue
            pred=by_case.get(c['id'],{}).get('parsed')
            confusion[(c['gold']['intent'],pred['intent'] if pred else 'INVALID')]+=1
        failures=[{'id':r['id'],'track':r['track'],
                   'intent_correct':r.get('intent_correct'),'answer_type_correct':r.get('answer_type_correct'),
                   'perspective_correct':r.get('perspective_correct'),'claims_correct':r.get('claims_correct'),
                   'refs_correct':r.get('refs_correct'),'visual_errors':r.get('visual',{}).get('errors',[]),
                   'false_refusal':r.get('false_refusal')} for r in rows if not r.get('end_to_end',r.get('visual',{}).get('complete'))]
        results[alias]={'status':screen['status'],
                        'metrics':metrics if complete else {'status':'NOT_ASSESSED_TECHNICAL_BLOCKER','planned_cases':len(final),'executed_final_cases':len(by_case)},
                        'per_track':per_track if complete else {'status':'NOT_ASSESSED_TECHNICAL_BLOCKER'},
                        'development':b.aggregate(dev) if complete else {'status':'NOT_ASSESSED'},
                        'structured_strict_valid':sum(r.get('strict_json_valid',False) for r in by_case.values()),
                        'final_attempted':len(by_case),'final_planned':len(final),'controls':controls,
                        'full_workload_inference':full_pass,'full_workload_tokens':full.get('token_accounting') if full else None,
                        'full_workload_seconds':full.get('seconds') if full else None,
                        'image_conditioned_probe':training,'probe':probe,'reload':reload,
                        'acceptance_gates':gate,'qualified':all(gate.values()) and screen['status']=='EXECUTED',
                        'confusion':[{'gold':a,'prediction':c,'count':n} for (a,c),n in sorted(confusion.items())],
                        'failures':failures if complete else [],'performance':{phase:phase_performance([r for r in rs if r['phase']==phase]) for phase in sorted({r['phase'] for r in rs})},
                        'real_diagnostics':[{'id':r['case_id'],'error':r['error'],'structured_valid':r['parsed'] is not None,
                                            'mechanical_claim_flags':b.prose_checks(r['parsed'],next(c['packet'] for c in plan['real_cases'] if c['id']==r['case_id'])),
                                            'prose_and_spatial_semantics':'NOT_INDEPENDENTLY_ADJUDICATED'} for r in rs if r['phase']=='real_diagnostic']}
        paired[alias]=rows
    changes={}
    for metric in ('intent_correct','joint','end_to_end'):
        if not all(r['status']=='EXECUTED' for r in results.values()):
            changes[metric]={'status':'NOT_AVAILABLE_TECHNICAL_BLOCKER'}
            continue
        wins={'internvl_only':[],'qwen_only':[],'both':[],'neither':[]}
        for a,c in zip(paired['internvl'],paired['qwen'],strict=True):
            if metric not in a:continue
            key='both' if a[metric] and c[metric] else 'internvl_only' if a[metric] else 'qwen_only' if c[metric] else 'neither'
            wins[key].append(a['id'])
        changes[metric]=wins
    qualified=[a for a in MODELS if results[a]['qualified']]
    if len(qualified)==1:selection='INTERNVL SELECTED' if qualified[0]=='internvl' else 'QWEN SELECTED'
    elif not qualified and all(x['status']=='EXECUTED' for x in results.values()):selection='NEITHER QUALIFIES'
    else:selection='INSUFFICIENT EVIDENCE'
    report={'version':b.VERSION,'plan_id':plan['plan_id'],'dataset_sha256':plan['dataset_sha256'],
            'results':results,'paired':changes,'selection':selection,
            'attempts':{'generation_reserved':sum(r['kind']=='generation' for r in ledger),
                        'generation_records':len(records),'uncompleted_generation_reservations':[r['number'] for r in ledger if r['kind']=='generation' and r['number'] not in records],
                        'optimizer_reserved':sum(r['kind']=='optimizer' for r in ledger),'limit':136},
            'frozen_final_cases':len(final),'authority':'AI_AUTHORED_RULE_CHECKED_NOT_HUMAN_VERIFIED',
            'new_substantive_football_training':False,'production_authorized':False,
            'protected_evaluations_accessed':False,'published_model_claims':0}
    return seal(AREA/'comparison.json',report,'comparison_id')


def preserve():
    before=read(AREA/'before.json')
    assert all(digest(ROOT/name)==h for name,h in before['tracked'].items())
    skipped=[];verified=0
    for name,h in before['private'].items():
        if any(x in name.lower() for x in ('sealed','blind','hamzzah','independent_eval','evaluation_package')):
            skipped.append(name);continue
        assert digest(ROOT/'.local_corpus'/name)==h, 'HISTORICAL_PRIVATE_RECORD_CHANGED'
        verified+=1
    for kind,args in [('local_heads',['git','for-each-ref','--format=%(refname) %(objectname)','refs/heads']),
                      ('remote_heads',['git','ls-remote','--heads','origin'])]:
        now=subprocess.check_output(args,cwd=ROOT,text=True).splitlines()
        own='hadi/step-2-20b-balanced-multimodal-verification'
        assert all(row in now for row in before[kind].splitlines() if own not in row)
    from tacticscopilot.ai.retrieval_index import verify_corpus
    chunks,binding=verify_corpus(ROOT)
    assert len(chunks)==87 and len(binding['sources'])==4
    assert sum(s['counts']['quarantined_research_paragraphs'] for s in binding['sources'])==80
    for alias in MODELS:
        assets=read(AREA/(alias+'-assets.json'))
        assert all(digest(AREA/'models'/alias/n)==v['sha256'] for n,v in assets['files'].items())
    return seal(AREA/'preservation.json',{'historical_tracked_files':len(before['tracked']),
                'historical_private_files_rehashed':verified,'protected_name_exclusions_not_opened':len(skipped),
                'all_preexisting_branches_unchanged':True,'four_editions':True,'chunks':87,'omissions':80,
                'historical_models_adapters_metrics_storyboard_mcp':'UNCHANGED',
                'strict_screen':'REJECT','benchmark':'NOT_ASSESSED','human_reviews':'PENDING',
                'restricted_external_ai_transmission':'NOT_AUTHORIZED','protected_evaluations_accessed':False},'preservation_id')


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('phase',choices=['compare','preserve']);a=parser.parse_args()
    r={'compare':compare,'preserve':preserve}[a.phase]()
    print(json.dumps({k:r[k] for k in r if k.endswith('_id') or k in ('selection','attempts')}))
