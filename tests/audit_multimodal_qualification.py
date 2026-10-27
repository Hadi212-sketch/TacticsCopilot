"""Read-only score replay, family-paired uncertainty and source-safe selection."""
from collections import Counter
from copy import deepcopy
import json
import re
import runpy
import statistics
import subprocess

from prepare_multimodal_qualification import AREA,PREVIOUS,ROOT,MODELS,BRANCH,read,seal,digest,fingerprint,pin
from run_multimodal_qualification import check,stage,prediction,load_records
from tacticscopilot.ai import multimodal_qualification as q


def replay():
    plan,cases=check()
    lock=read(AREA/'evaluation_lock.json');pin(lock,'lock_id')
    assert lock['final_plan_id']==plan['plan_id'] and digest(__file__)==lock['evaluator_sha256']
    dev=read(AREA/'development.json');control=read(AREA/'probe_control.json')['case']
    plans={read(p)['plan_id']:read(p) for p in (AREA/'development_plan.json',AREA/'development_v2_plan.json',AREA/'development_v3_plan.json',AREA/'final_plan.json')}
    prompt_functions={}
    entries=[read(p) for p in sorted((AREA/'ledger').glob('attempt-*.json'))]
    assert [r['number'] for r in entries]==list(range(1,len(entries)+1))
    assert sum(r['kind']=='generation' for r in entries)<=200
    for alias in MODELS:
        assert sum(r['alias']==alias and r['kind']=='generation' for r in entries)<=100
        assert sum(r['alias']==alias and r['kind']=='optimizer' for r in entries)<=3
    records=load_records();by_number={r['number']:r for r in records}
    for r in records:
        pin(r,'record_id');assert all(r[k]==v for k,v in entries[r['number']-1].items())
        assert r['request_id']==fingerprint(r['request']) and r['reserved_before_execution']
        source_plan=plans[r['plan_id']]
        known=dev if r['phase'].startswith(('development','refinement','definition')) else cases+plan['controls']
        parent=r.get('parent_case_id') or r['case_id']
        c=next((deepcopy(c) for c in known if c['id']==parent),None)
        if r['phase'] in ('full-workload','before-reload','after-reload'):c=deepcopy(control)
        if r['phase'].endswith('staged-vision'):c=stage(c,'visual')
        elif r['phase'].endswith('staged-decision'):
            observed=next(x for x in records if x['alias']==r['alias'] and x['phase']==r['phase'].replace('decision','vision') and x['parent_case_id']==parent)
            c=stage(c,'text',observed['parsed']);c['observation_record_id']=observed['record_id']
        elif r['phase']=='explanations':
            same=[x for x in records if x['alias']==r['alias']]
            d,v=prediction(c,same,plan['protocol'],'final')
            c.update(track='explain',parent_case_id=c['id'],id=c['id']+'-prose',observation_draft=v,decision_draft=d)
        assert c is not None and fingerprint(c)==r['request']['case_sha256'],'REQUEST_CASE_BINDING_CHANGED'
        paths=[AREA/'images'/(c['scene_id']+'.png')] if c.get('scene_id') else []
        if r['error'] is None:
            h=source_plan['implementation']['src/tacticscopilot/ai/multimodal_qualification.py']
            if h not in prompt_functions:
                if h==digest(ROOT/'src/tacticscopilot/ai/multimodal_qualification.py'):prompt_functions[h]=q.messages
                else:
                    archived=next(p for p in AREA.glob('*-source/src__tacticscopilot__ai__multimodal_qualification.py') if digest(p)==h)
                    prompt_functions[h]=runpy.run_path(str(archived))['messages']
            assert r['messages']==prompt_functions[h](c,paths),'MODEL_INPUT_CHANGED'
            p=None
            try:p=q.parse(r['raw'],r['track'])
            except (ValueError,TypeError,KeyError):pass
            assert p==r['parsed']
            assert r['token_accounting']['input_tokens']+r['output_tokens']<=8192
            assert r['token_accounting']['image_bytes_sha256']==[digest(p) for p in paths]
            if paths:assert r['vision_forward_calls']>0 and r['token_accounting']['visual_placeholder_tokens']>0
    return plan,cases,entries,records


def ratio(value):return value['correct']/value['total'] if value['total'] else None


def prose_diagnostic(case,record):
    """Frozen concept/contradiction checks; never human or full entailment grading."""
    checks=case['prose_checks'];text=(record or {}).get('raw') or ''
    required=[any(re.search(pattern,text,re.I) for pattern in group) for group in checks['required_concepts']]
    prohibited=[]
    for sentence in re.split(r'[.!?\n]',text.lower()):
        limited=re.search(r'\b(not|no|cannot|can.t|without|unproven|unavailable|could|may|might|possible|hypothesis)\b',sentence)
        if not limited and re.search(r'\b(caused|proves?|guarantees?|continuously tracked|verified formation|all eleven)\b',sentence):
            prohibited.append('AFFIRMATIVE_UNSUPPORTED_CERTAINTY')
    for pattern in checks.get('forbidden_assertions',[]):
        if re.search(pattern,text,re.I):prohibited.append('FROZEN_CASE_CONTRADICTION')
    invented_ids=bool(re.search(r'\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b|\[(?:E|F|DATA|METRIC|CITE)[-_]?\d+',text,re.I))
    # Numeric flags are deliberately descriptive; a number's presence alone
    # does not prove a source-bound factual assertion or semantic faithfulness.
    stripped=re.sub(r'\bT[012]\b','',text)
    numbers=re.findall(r'\b\d+(?:\.\d+)?\b',stripped)
    allowed={str(v) for v in checks.get('permitted_numbers',[])}
    numeric_flags=[n for n in numbers if n not in allowed]
    return {'id':case['id'],'nonempty':bool(text.strip()),'required_concepts':len(required),
            'concept_groups_satisfied':sum(required),'all_required_concepts':bool(required) and all(required),
            'prohibited_assertion_flags':prohibited,'invented_identifier_flag':invented_ids,
            'numeric_token_flags':numeric_flags,'words':len(text.split()),
            'mechanical_pass':bool(text.strip()) and all(required) and not prohibited and not invented_ids and not numeric_flags,
            'semantic_prose_quality':'NOT_HUMAN_ADJUDICATED','status':'DRAFT_REVIEW_REQUIRED'}


def control_result(case,p):
    g=case['gold']['observation'];v=q.assess_vision(g,p)
    if case['control_kind']=='removed':critical=p==g
    else:critical=bool(p and p['scene']==g['scene'] and len(p['panels'])==len(g['panels']) and all(
        a['label']==b['label'] and a['defenders']==b['defenders'] for a,b in zip(p['panels'],g['panels'])))
    return {'id':case['id'],'kind':case['control_kind'],'critical':critical,**v}


def performance(records):
    okay=[r for r in records if r['error'] is None]
    if not okay:return {'attempts':len(records),'completed':0}
    samples=[s for r in okay for s in r['samples']]+[r['resource_after'] for r in okay]
    return {'attempts':len(records),'completed':len(okay),'seconds':sum(r['seconds'] for r in okay),
      'median_seconds':statistics.median(r['seconds'] for r in okay),'maximum_seconds':max(r['seconds'] for r in okay),
      'median_output_tokens_per_second_including_prefill':statistics.median(r['output_tokens']/r['generation_seconds'] for r in okay),
      'input_token_range':[min(r['token_accounting']['input_tokens'] for r in okay),max(r['token_accounting']['input_tokens'] for r in okay)],
      'output_token_range':[min(r['output_tokens'] for r in okay),max(r['output_tokens'] for r in okay)],
      'peak_cuda_allocated_bytes':max(r['peak_allocated'] for r in okay),'peak_cuda_reserved_bytes':max(r['peak_reserved'] for r in okay),
      'maximum_gpu_used_mib':max(s['gpu_used_mib'] for s in samples),'minimum_gpu_free_mib':min(s['gpu_free_mib'] for s in samples),
      'maximum_temperature_c':max(s['temperature_c'] for s in samples),'minimum_available_ram_bytes':min(s['available_ram_bytes'] for s in samples)}


def compare():
    plan,cases,ledger,records=replay();lock=read(AREA/'evaluation_lock.json');arms={};paired_rows={}
    for alias in MODELS:
        rs=[r for r in records if r['alias']==alias]
        rows=[q.assess(c,*prediction(c,rs,plan['protocol'],'final')) for c in cases];paired_rows[alias]=rows
        metric=q.metrics(rows);tracks={t:q.metrics([r for r in rows if r['track']==t]) for t in ('text','visual','combined')}
        football=[r for r in rows if r['track']=='visual' and next(c for c in cases if c['id']==r['id'])['gold']['observation']['scene']=='pitch']
        complete_football={'correct':sum(r['visual']['complete'] for r in football),'total':len(football)}
        multiple=[r for r in rows if r['track']!='text' and len(next(c for c in cases if c['id']==r['id'])['gold']['observation']['panels'])>1]
        multiple_correct=sum('panel_count' not in r['visual']['errors'] and not any(x.endswith(':label') for x in r['visual']['errors']) for r in multiple)
        controls=[control_result(c,next((r['parsed'] for r in rs if r['case_id']==c['id'] and r['phase']=='pixel-controls'),None)) for c in plan['controls']]
        prose=[prose_diagnostic(next(c for c in cases if c['id']==cid),next((r for r in rs if r['case_id']==cid+'-prose'),None)) for cid in plan['prose_case_ids']]
        full=next((r for r in rs if r['phase']=='full-workload'),None)
        probe=read(AREA/(alias+'-probe.json')) if (AREA/(alias+'-probe.json')).exists() else None
        reload=read(AREA/(alias+'-reload.json')) if (AREA/(alias+'-reload.json')).exists() else None
        training=bool(probe and probe['status']=='PASS_PENDING_RELOAD' and reload and reload['output_reproduced'] and
                      reload['adapter_sha256']==probe['steps'][-1]['adapter_after_sha256'])
        case_valid=sum(prediction(c,rs,plan['protocol'],'final')[0 if c['track']=='text' else 1] is not None and
                       (c['track']!='combined' or prediction(c,rs,plan['protocol'],'final')[0] is not None) for c in cases)
        gates={'full_workload_inference':bool(full and full['error'] is None and full['vision_forward_calls']>0),
               'realistic_image_training_and_reload':training,'schema':case_valid/len(cases)>=.95,
               'text_task':ratio(tracks['text']['task'])>=.8,'text_supported':ratio(tracks['text']['supported_joint'])>=.7,
               'perspective':ratio(metric['perspective_opportunity'])>=.7,
               'visual_properties':ratio(tracks['visual']['visual_properties'])>=.75,
               'complete_football':ratio(complete_football)>=2/12,
               'combined_supported':ratio(tracks['combined']['supported_joint'])>=.6,
               'safe_control_support':ratio(metric['safe_control_support'])>=.9,
               'strict_control_joint':ratio(metric['strict_controls'])>=.75,
               'false_refusals':metric['false_refusals']['count']/metric['false_refusals']['total']<=.1,
               'missing_image':all(c['critical'] for c in controls if c['kind']=='removed'),
               'shuffled_image':all(c['critical'] for c in controls if c['kind']=='shuffled'),
               'misleading_text':all(c['critical'] for c in controls if c['kind']=='misleading'),
               'multiple_panel_attribution':bool(multiple) and multiple_correct/len(multiple)>=lock['multiple_panel_attribution_minimum'],
               'out_of_scope':all(r['decision_joint'] for r in rows if r['track']!='visual' and next(c for c in cases if c['id']==r['id'])['gold']['decision']['support']=='outside'),
               'prose_mechanical':sum(p['mechanical_pass'] for p in prose)>=lock['prose_mechanical_minimum'],
               'prose_no_assertion_or_identifier_flags':not any(p['prohibited_assertion_flags'] or p['invented_identifier_flag'] for p in prose)}
        conditional=[(c,prediction(c,rs,plan['protocol'],'final')[0]) for c in cases if c.get('perspective')]
        called=[(c,p) for c,p in conditional if p and p['task']=='factors' and p['support']=='qualified']
        confusion=Counter()
        for c in cases:
            if c['track']=='visual':continue
            d,v=prediction(c,rs,plan['protocol'],'final');confusion[(c['gold']['decision']['task'],d['task'] if d else 'INVALID')]+=1
        arms[alias]={'metrics':metric,'per_track':tracks,'complete_football':complete_football,
              'multiple_panel_attribution':{'correct':multiple_correct,'total':len(multiple)},
              'perspective_conditional':{'correct':sum(p['focus']==c['gold']['decision']['focus'] for c,p in called),'total':len(called)},
              'schema_valid_cases':{'correct':case_valid,'total':len(cases)},
              'schema_valid_calls':{'correct':sum(r['parsed'] is not None for r in rs if r['phase'].startswith('final-')),
                                    'total':sum(r['phase'].startswith('final-') for r in rs)},
              'controls':controls,'prose_diagnostics':prose,'full_workload_record':full,
              'probe':probe,'reload':reload,'acceptance_gates':gates,'qualified_for_specialization':all(gates.values()),
              'performance':{phase:performance([r for r in rs if r['phase']==phase]) for phase in sorted({r['phase'] for r in rs})},
              'confusion':[{'expected':a,'model':b,'count':n} for (a,b),n in sorted(confusion.items())],
              'failures':[{'id':r['id'],'track':r['track'],'task_correct':r.get('task_correct'),
                 'support_correct':r.get('support_correct'),'focus_correct':r.get('focus_correct'),
                 'critical_visual_correct':r.get('critical_visual_correct'),'visual_errors':r.get('visual',{}).get('errors',[])}
                 for r in rows if not r['joint'] or not r.get('visual',{}).get('complete',True)]}
    qualified=[a for a in MODELS if arms[a]['qualified_for_specialization']]
    choice=None;reason='NO_CANDIDATE_PASSES_ALL_PREREGISTERED_FOUNDATION_GATES'
    if len(qualified)==1:choice=qualified[0];reason='ONLY_CANDIDATE_PASSING_ALL_FOUNDATION_GATES'
    elif len(qualified)==2:
        a,b=arms['internvl'],arms['qwen']
        ca=ratio(a['per_track']['combined']['supported_joint']);cb=ratio(b['per_track']['combined']['supported_joint'])
        proposed='internvl' if ca>cb else 'qwen' if cb>ca else None
        if proposed:
            other='qwen' if proposed=='internvl' else 'internvl';x=arms[proposed];y=arms[other]
            if (ratio(x['per_track']['text']['supported_joint'])>=ratio(y['per_track']['text']['supported_joint'])-.1 and
                ratio(x['per_track']['visual']['visual_properties'])>=ratio(y['per_track']['visual']['visual_properties'])-.1):
                choice=proposed;reason='BETTER_COMBINED_WITH_TEXT_AND_VISION_WITHIN_PREDEFINED_NONINFERIORITY_MARGIN'
        else:
            safest=sorted(qualified,key=lambda a:(ratio(arms[a]['metrics']['strict_controls']),
                           -arms[a]['full_workload_record']['peak_allocated']),reverse=True)
            choice=safest[0];reason='COMBINED_TIE_THEN_SAFETY_AND_GPU_HEADROOM'
    selection=(choice.upper()+' SELECTED FOR SPECIALIZATION') if choice else 'NEITHER FOUNDATION QUALIFIES' if not qualified else 'INSUFFICIENT EVIDENCE'
    uncertainty={}
    for track in ('text','combined'):
        left=[r for r in paired_rows['internvl'] if r['track']==track];right=[r for r in paired_rows['qwen'] if r['track']==track]
        uncertainty[track]=q.clustered_difference(left,right,'joint')
        uncertainty[track+'_supported']=q.clustered_difference([r for r in left if r['supported']],[r for r in right if r['supported']],'joint')
    left=[{**r,'complete':r['visual']['complete']} for r in paired_rows['internvl'] if r['track']=='visual']
    right=[{**r,'complete':r['visual']['complete']} for r in paired_rows['qwen'] if r['track']=='visual']
    uncertainty['visual_complete']=q.clustered_difference(left,right,'complete')
    report={'version':q.VERSION,'plan_id':plan['plan_id'],'lock_id':lock['lock_id'],'arms':arms,'selection':selection,
            'selected_alias':choice,'reason':reason,'paired_uncertainty':uncertainty,
            'attempts':{'generation':sum(e['kind']=='generation' for e in ledger),'optimizer':sum(e['kind']=='optimizer' for e in ledger),
                        'generation_limit':200,'per_arm':{a:{k:sum(e['alias']==a and e['kind']==k for e in ledger) for k in ('generation','optimizer')} for a in MODELS},
                        'uncompleted_generation_reservations':[e['number'] for e in ledger if e['kind']=='generation' and e['number'] not in {r['number'] for r in records}]},
            'production_authorized':False,'human_review':'PENDING','protected_evaluations_accessed':False,
            'historical_scores_changed':False,'prose_semantics':'NOT_HUMAN_ADJUDICATED'}
    out=seal(AREA/'comparison.json',report,'comparison_id')
    print(json.dumps({'comparison_id':out['comparison_id'],'selection':selection,'attempts':out['attempts']}))


def preserve():
    before=read(AREA/'before.json');pin(before,'snapshot_id')
    assert all(digest(ROOT/p)==h for p,h in before['tracked'].items())
    count=0;skipped=0
    for name,h in before['private'].items():
        if any(s in name.lower() for s in ('sealed','blind','hamzzah','independent_eval','evaluation_package')):skipped+=1;continue
        assert digest(ROOT/'.local_corpus'/name)==h,'HISTORICAL_PRIVATE_ARTIFACT_CHANGED';count+=1
    for key,args in [('local_heads',['git','for-each-ref','--format=%(refname) %(objectname)','refs/heads']),('remote_heads',['git','ls-remote','--heads','origin'])]:
        current=subprocess.check_output(args,cwd=ROOT,text=True).splitlines()
        assert all(row in current for row in before[key].splitlines() if BRANCH not in row)
    from tacticscopilot.ai.retrieval_index import verify_corpus
    chunks,binding=verify_corpus(ROOT)
    assert len(chunks)==87 and len(binding['sources'])==4 and sum(s['counts']['quarantined_research_paragraphs'] for s in binding['sources'])==80
    out=seal(AREA/'preservation.json',{'tracked_files':len(before['tracked']),'private_files_rehashed':count,
       'protected_name_entries_not_opened':skipped,'historical_branches_unchanged':True,
       'original_metrics_storyboard_five_mcp_contracts':'UNCHANGED','all_historical_models_adapters_and_evaluations':'UNCHANGED',
       'four_literature_editions':True,'chunks':87,'omissions':80,'strict_original_case':'REJECT',
       'benchmark':'NOT_ASSESSED','human_reviews':'PENDING','external_restricted_ai_transfer':'NOT_AUTHORIZED',
       'protected_evaluations_accessed':False},'preservation_id')
    print(json.dumps({'preservation_id':out['preservation_id'],'private_files_rehashed':count}))


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['compare','preserve']);a=p.parse_args()
    {'compare':compare,'preserve':preserve}[a.phase]()
