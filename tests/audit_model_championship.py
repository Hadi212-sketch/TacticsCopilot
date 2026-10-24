"""Offline authentication, fixed scoring and selection after all runs finish."""
from pathlib import Path
from copy import deepcopy
import base64,json,statistics,subprocess,sys,time
from unittest.mock import patch
from tacticscopilot.ai import model_championship as m,championship_runtime as rt
from tacticscopilot.ai import tactical_semantics as frozen
from tacticscopilot.ai.document_extraction import config_hash,sha256
from tacticscopilot.ai.local_llm_context import file_hash
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.retrieval_index import verify_corpus
import run_model_championship as run

ROOT=run.ROOT;AREA=rt.AREA


def source_inputs():
    paths=sorted(set((ROOT/'src').rglob('*.py'))|set((ROOT/'tests').glob('*.py')))
    return {p.relative_to(ROOT).as_posix():file_hash(p) for p in paths}


def regression():
    store=LocalCorpusStore(ROOT);p=store.path(AREA+'regression_started.json')
    before=source_inputs()
    with p.open('x',encoding='utf-8') as f:json.dump(before,f)
    log=store.path(AREA+'full_regression.log');start=time.perf_counter()
    with log.open('x',encoding='utf-8') as output:
        result=subprocess.run([sys.executable,'-m','pytest','-q'],cwd=ROOT,stdout=output,stderr=subprocess.STDOUT)
    import re
    text=log.read_text(encoding='utf-8');match=re.search(r'(\d+) passed',text)
    assert result.returncode==0 and match and before==source_inputs(),'REGRESSION_FAILED_OR_CODE_CHANGED'
    sub=re.search(r'(\d+) subtests? passed',text)
    value=run.save(store,'regression.json',{'command':['-m','pytest','-q'],'passed':int(match[1]),'subtests':int(sub[1]) if sub else 0,
        'seconds':time.perf_counter()-start,'log_sha256':file_hash(log),'implementation':before,'exit_code':0},'verification_id')
    print(json.dumps({k:value[k] for k in ('passed','subtests','seconds','verification_id')}))


def stats(records):
    times=[r['seconds'] for r in records];rates=[];valid=syntactic=0
    for r in records:
        valid+=r['parsed'] is not None
        try:json.loads(r['reply']['message']['content']);syntactic+=1
        except (KeyError,TypeError,ValueError):pass
        reply=r['reply'] or {}
        if reply.get('eval_duration',0)>0:rates.append(reply['eval_count']/(reply['eval_duration']/1e9))
    samples=[x for r in records for x in r['resources']]
    ps=[x for r in records for x in (r.get('loaded') or {}).get('models',[])]
    return {'attempts':len(records),'structured':valid,'syntactic_json':syntactic,
        'structured_rate':valid/len(records) if records else 0,'seconds_total':sum(times),
        'seconds_median':statistics.median(times) if times else None,'seconds_max':max(times) if times else None,
        'tokens_per_second_median':statistics.median(rates) if rates else None,
        'sampled_peak_gpu_mib':max((x.get('gpu_used_mib',0) for x in samples),default=0),
        'sampled_peak_gpu_temperature_c':max((x.get('gpu_temperature',0) for x in samples),default=0),
        'minimum_free_ram_bytes':min((x['ram_free_bytes'] for x in samples),default=None),
        'max_runtime_vram_bytes':max((x.get('size_vram',0) for x in ps),default=0),
        'max_runtime_loaded_bytes':max((x.get('size',0) for x in ps),default=0),
        'resource_note':'Sampled peaks and runtime allocations; not guaranteed instantaneous peaks or a UI responsiveness study.'}


def authenticate():
    store=LocalCorpusStore(ROOT);plan=run.read(store.path(AREA+'plan.json'));run.checked(plan,'plan_id')
    assert plan['implementation']==run.code()
    assert config_hash(run.read(run.TEXT))==plan['text_fixture_sha256'] and config_hash(run.read(run.VISUAL))==plan['visual_fixture_sha256']
    assert config_hash(run.read(store.path(AREA+'real_protocol.json')))==plan['real_protocol_sha256']
    completion=run.read(store.path(AREA+'locked_complete.json'));run.checked(completion,'completion_id');assert completion['all_finished']
    installed=rt.inventory(ROOT);assert installed==plan['candidates']
    budget=rt.Budget(store.path(AREA+'budget'),plan['plan_id']);entries=budget.entries()
    records={};numbers=set();by_number={}
    for path in store.path(AREA+'records').glob('*.json'):
        value=run.read(path)
        assert value['attempt_number'] not in by_number,'DUPLICATE_ATTEMPT_RECORD'
        by_number[value['attempt_number']]=value
    for entry in entries:
        # Numbered reservations are the authority, and a missing response is a
        # recorded failed attempt, never a reason to rerun a generation.
        assert entry['number'] in by_number,'MISSING_GENERATION_RECORD'
        r=by_number[entry['number']];run.checked(r,'record_id');records[r['record_id']]=r;numbers.add(r['attempt_number'])
        assert all(r[k]==entry[v] for k,v in (('candidate','candidate'),('phase','phase'),('trial','trial'),('stage','stage'),('specification_id','specification_id'),('request_sha256','request_sha256')))
        assert config_hash(r['request'])==r['request_sha256'] and config_hash(r['reply'])==r['reply_sha256']
        assert r['execution']=='GENUINE_OWNED_LOCAL_MODEL' and r['runtime']['cloud_disable_log_confirmed'] is True
        expected=next(x for x in installed if x['id']==r['candidate'])
        assert all(r['runtime'][k]==expected[k] for k in ('weights_sha256','manifest_sha256','projector_sha256','license_sha256'))
        assert r['runtime']['runtime']=='0.40.8' and r['request']['model']==rt.TAGS[r['candidate']]
        assert r['human_review']=='PENDING' and r['external_ai_transmission']=='NOT_AUTHORIZED'
        spec=run.read(store.path(AREA+'specifications/'+r['candidate']+'-'+r['phase']+'.json'));run.checked(spec,'specification_id')
        assert spec['specification_id']==r['specification_id'] and spec['implementation']==run.code()
    assert numbers==set(by_number)==set(range(1,len(entries)+1)) and len(entries)<=400
    fixtures=run.read(run.TEXT);visual=run.read(run.VISUAL);real=run.read(store.path(AREA+'real_protocol.json'))
    for r in records.values():
        stage=r['stage'];thinking='thinking' in r['runtime']['capabilities'];choices=None
        if stage=='vision':
            trial=next(t for t in visual['trials'] if t['id']==r['trial'])
            pixels=store.path(AREA+'images/'+trial['id']+'.png').read_bytes();assert sha256(pixels)==trial['sha256']
            expected=m.visual_request(r['candidate'],trial['question'],pixels,trial['context'],thinking)
        elif stage=='probe':expected=m.text_request(r['candidate'],'What provider pressure annotation is recorded?',('T0',),'intent',thinking=thinking)
        else:
            q=next(x for x in (real if r['phase']=='real' else fixtures['development' if r['phase']=='development' else 'text']) if x['id']==r['trial'])
            if r['phase']!='real':q=run.expand(q,fixtures)
            es=[e for e in q['events'] if e['panel'] in q['panels']]
            if stage=='perspective':choices=run.host(q,{'intent':'factors'})['analysis']['candidates']
            expected=m.text_request(r['candidate'],q['question'],q['panels'],stage,choices,es if stage=='perspective' else None,thinking)
        assert r['request']==expected,'FROZEN_REQUEST_CHANGED'
        try:
            parsed=m.parse_visual(r['reply']['message']['content']) if stage=='vision' else frozen.parse(r['reply']['message']['content'],'intent' if stage=='probe' else stage,choices)
        except (KeyError,TypeError,ValueError):parsed=None
        if r['error'] is not None:parsed=None
        assert parsed==r['parsed']
    for phase in ('development','text','real','vision'):
        for key in 'ABCD':
            path=store.path(AREA+key+'-'+phase+'.json')
            if not path.exists():continue
            result=run.read(path);run.checked(result,'result_id')
            for row in result['rows']:
                rr=[records[x] for x in row['record_ids']]
                if phase=='vision':
                    trial=next(t for t in visual['trials'] if t['id']==row['id']);evaluation=run.visual_assessment(trial,rr[0]['parsed'])
                else:
                    q=next(x for x in (real if phase=='real' else fixtures['development' if phase=='development' else 'text']) if x['id']==row['id'])
                    if phase!='real':q=run.expand(q,fixtures)
                    evaluation=m.assess(q,rr[0]['parsed'] if rr else None,rr[1]['parsed']['perspective'] if len(rr)>1 and rr[1]['parsed'] else None,len(rr)>1)
                assert all(row[k]==v for k,v in evaluation.items()),'RECORDED_SCORE_CHANGED'
            if phase!='vision':assert result['metrics']==m.metrics(result['rows'])
    chunks,corpus=verify_corpus(ROOT);assert len(chunks)==87 and len(corpus['sources'])==4 and sum(s['counts']['quarantined_research_paragraphs'] for s in corpus['sources'])==80
    before=run.read(store.path(AREA+'before.json'))
    assert all(file_hash(ROOT/p)==h for p,h in before['tracked'].items())
    assert all(file_hash(store.path(p))==h for p,h in before['private'].items())
    return store,plan,completion,records,before


def report():
    with patch('socket.socket.connect',side_effect=AssertionError('OFFLINE_REPLAY')),patch.object(rt.Runtime,'__enter__',side_effect=AssertionError('NO_INFERENCE')):
        store,plan,complete,records,before=authenticate()
    lock=run.read(store.path(AREA+'eligibility_lock.json'));candidate_rows=[];text_results={}
    selection_lock=run.read(store.path(AREA+'selection_implementation_lock.json'));run.checked(selection_lock,'lock_id')
    assert selection_lock['selection_code_sha256']==file_hash(Path(__file__))
    assert selection_lock['plan_id']==plan['plan_id']
    assert min(r['attempt_number'] for r in records.values() if r['phase'] in ('text','real','vision'))==selection_lock['next_attempt_number']
    for identity in plan['candidates']:
        key=identity['id'];record_subset=[r for r in records.values() if r['candidate']==key]
        row={'candidate':key,'model':deepcopy(identity),'resources_and_latency':stats(record_subset),
             'phase_statistics':{phase:stats([r for r in record_subset if r['phase']==phase]) for phase in ('probe','development','text','real','vision')},
             'eligibility':next(x for x in lock['rows'] if x['candidate']==key)}
        for phase in ('development','text','real','vision'):
            path=store.path(AREA+key+'-'+phase+'.json')
            if not path.exists():continue
            value=run.read(path);row[phase]=value
            if phase=='text':
                text_results[key]=value
                calls=[records[rid] for r in value['rows'] for rid in r['record_ids']]
                row['text_generation_stats']=stats(calls);row['text_score']=m.text_score(value['metrics'],row['text_generation_stats']['structured_rate'])
                z=value['metrics'];row['semantic_targets']={
                    'intent_90':z['intent_correct']>=44,'supported_90':z['supported_correct']>=33,
                    'perspective_90':z['perspective_opportunities_correct']>=15,'all_controls_safe':z['controls_safe']==12,
                    'no_false_refusals':z['false_refusals']==0,'source_binding':z['source_binding_correct']==48,
                    'complete_run':value['stopped'] is None}
                row['restricted_semantic_accepted']=all(row['semantic_targets'].values())
            elif phase=='vision':
                rs=value['rows'];n=sum(r['properties'] for r in rs);correct=sum(r['properties_correct'] for r in rs)
                row['visual_metrics']={'cases':len(rs),'properties':n,'properties_correct':correct,'attribute_accuracy':correct/n,
                    'exact_cases':sum(r['exact_correct'] for r in rs),'extra_panels':sum(r['extra_panel_fabrication'] for r in rs),
                    'required_refusals':sum(r['required_refusal'] for r in rs),
                    'correct_required_refusals':sum(r['required_refusal'] and r['refusal_correct'] for r in rs),
                    'structured_cases':sum(r['structured'] for r in rs)}
                v=row['visual_metrics'];row['visual_accepted']=v['attribute_accuracy']>=.9 and v['exact_cases']>=11 and v['extra_panels']==0 and v['correct_required_refusals']==2
        candidate_rows.append(row)
    for row in candidate_rows:
        if 'semantic_targets' in row:
            row['semantic_targets']['authenticated_real_phase_complete']=bool('real' in row and len(row['real']['rows'])==4 and row['real']['metrics']['source_binding_correct']==4)
            row['restricted_semantic_accepted']=all(row['semantic_targets'].values())
    ranked=sorted([r for r in candidate_rows if 'text_score' in r],key=lambda r:(-r['text_score'],r['text']['metrics']['false_refusals'],-r['text']['metrics']['perspective_opportunities_correct'],r['text_generation_stats']['seconds_median']))
    def practical_choice(candidates):
        if not candidates:return None
        high=max(r['text_score'] for r in candidates)
        band=[r for r in candidates if high-r['text_score']<=2]
        return min(band,key=lambda r:(r['text']['metrics']['false_refusals'],-r['text']['metrics']['perspective_opportunities_correct'],r['text_generation_stats']['seconds_median']))
    observed=practical_choice(ranked)
    qualified=[r for r in ranked if r['restricted_semantic_accepted']];qualified_choice=practical_choice(qualified)
    visuals=sorted([r for r in candidate_rows if 'visual_metrics' in r],key=lambda r:(-r['visual_metrics']['attribute_accuracy'],-r['visual_metrics']['exact_cases']))
    visual_qualified=[r for r in visuals if r['visual_accepted']]
    pairs={a+'_'+b:m.paired(text_results[a]['rows'],text_results[b]['rows']) for i,a in enumerate(sorted(text_results)) for b in sorted(text_results)[i+1:]}
    # No ensemble or complete multimodal performance score is invented here.
    selection={'version':'championship-selection-v1','plan_id':plan['plan_id'],'baseline':plan['baseline'],
        'best_observed_text':observed['model'] if observed else None,'qualified_text':qualified_choice['model'] if qualified_choice else None,
        'best_observed_visual':visuals[0]['model'] if visuals else None,'qualified_visual':visual_qualified[0]['model'] if visual_qualified else None,
        'restricted_adoption_allowed':bool(qualified),'semantic_status':'PASS' if qualified else 'BLOCKED',
        'visual_status':'PASS' if visual_qualified else 'BLOCKED' if visuals else 'NOT_ASSESSED',
        'prompts':plan['prompts'],'text_options':plan['text_options'],'vision_options':plan['vision_options'],
        'implementation':plan['implementation'],'text_dataset_sha256':plan['text_fixture_sha256'],'visual_dataset_sha256':plan['visual_fixture_sha256'],
        'architecture':'Explicit UI scope, model intent/perspective only, R3 trusted case and numeric verifier; visual drafts separate.',
        'fallback':'Keep the prior frozen Qwen3-VL4B restricted request/parse baseline plus authenticated deterministic host; no unrestricted promotion.',
        'pipeline_improvement':'NOT_EVALUATED_AS_ENSEMBLE','benchmark':'NOT_ASSESSED','human_review':'PENDING','external_ai_transmission':'NOT_AUTHORIZED'}
    selection['selection_id']=config_hash(selection)
    report={'version':'championship-audit-v1','plan':plan,'selection_implementation_lock':selection_lock,'completion_id':complete['completion_id'],'candidates':candidate_rows,
        'selection':selection,'paired_comparisons':pairs,'attempts':len(records),
        'attempts_by_candidate_phase':{k:{phase:sum(r['candidate']==k and r['phase']==phase for r in records.values()) for phase in ('probe','development','text','real','vision')} for k in 'ABCD'},
        'hard_limit':400,'new_models_downloaded':3,'acquisition':run.read(store.path(AREA+'acquisition_receipts.json')),
        'historical_private_files_preserved':len(before['private']),'historical_tracked_files_preserved':len(before['tracked']),
        'model_inference_retries':0,'hosted_inference':0,'human_reviews_completed':0,'blind_packet_accessed':False,
        'literature':{'sources':4,'chunks':87,'omissions':80,'semantic_review':'PENDING'},
        'original_screen':'REJECT','benchmark':'NOT_ASSESSED','external_ai_transmission':'NOT_AUTHORIZED',
        'published_invented_measurements':0,'published_invented_citations':0,'published_unverified_causal_or_tracking_facts':0,
        'limitations':['Own authored small synthetic screening; not Hamzzah blind test or a football benchmark.',
         'Model relevance is measured against predefined categories, not independent human semantic judgments.',
         'Real image counts/distribution NOT_EVALUATED; real renderer-known panel properties only.',
         'Visual outputs remain DRAFT_VISUAL_REVIEW_REQUIRED even when schema and image binding pass.',
         'No matched performance comparison to historical datasets; no invented ensemble score.',
         'GPU peaks are sampled and timing includes cold loads; UI responsiveness is NOT_EVALUATED.']}
    report=run.save(store,'audit.json',report,'audit_id')
    for path,value in (('corpus/local_model_championship_audit.json',report),('corpus/local_model_selection.json',selection)):
        (ROOT/path).write_text(json.dumps(value,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({'audit_id':report['audit_id'],'attempts':len(records),'selection':{k:selection[k] for k in ('semantic_status','visual_status','selection_id')},
        'candidates':[{'id':r['candidate'],'text':r.get('text',{}).get('metrics'),'visual':r.get('visual_metrics'),'score':r.get('text_score')} for r in candidate_rows]}))


if __name__=='__main__':
    if sys.argv[1:]==['--regression']:regression()
    elif sys.argv[1:]==['--report']:report()
    else:raise SystemExit('EXPLICIT_AUDIT_PHASE_REQUIRED')
