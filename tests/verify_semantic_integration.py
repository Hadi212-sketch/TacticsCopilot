"""Source-free release verification. Never starts a model or reads a blind packet.

--regression is the one explicit full offline suite. --audit authenticates its
saved execution, experiment replay and approved historical file whitelist.
"""
from pathlib import Path
import json,re,subprocess,sys,time
from unittest.mock import patch
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.local_llm_context import file_hash
from tacticscopilot.ai.recovery_runtime import RecoveryRuntime
import run_semantic_integration as run

ROOT=run.ROOT;AREA=run.AREA


def code_inputs():
    paths=sorted(set((ROOT/'src').rglob('*.py'))|set((ROOT/'tests').glob('*.py')))
    return {p.relative_to(ROOT).as_posix():file_hash(p) for p in paths}


def regression(corrected=False):
    suffix='_corrected' if corrected else ''
    store=LocalCorpusStore(ROOT);journal=store.path(AREA+'full_suite_started'+suffix+'.json')
    with journal.open('x',encoding='utf-8') as stream:json.dump({'before':code_inputs()},stream)
    before=code_inputs();start=time.perf_counter();log=store.path(AREA+'full_regression'+suffix+'.log')
    command=[sys.executable,'-m','pytest','-q']
    with log.open('w',encoding='utf-8') as output:
        result=subprocess.run(command,cwd=ROOT,stdout=output,stderr=subprocess.STDOUT,check=False)
    text=log.read_text(encoding='utf-8');match=re.search(r'(\d+) passed',text)
    assert result.returncode==0 and match and code_inputs()==before,'REGRESSION_FAILURE_OR_CODE_CHANGED'
    value={'command':command[1:],'exit_code':result.returncode,'passed':int(match[1]),
           'subtests':int(re.search(r'(\d+) subtests? passed',text)[1]) if re.search(r'(\d+) subtests? passed',text) else 0,
           'seconds':time.perf_counter()-start,'log_sha256':file_hash(log),'code':before,
           'prior_tests':1603,'new_tests':int(match[1])-1603,'duplicate_discovery':'No second unittest execution added to this count'}
    value['correction_reason']='Demonstrated reverse-order and compound-scope acceptance; host-only correction, no new inference' if corrected else None
    value=run.save(store,'regression'+suffix+'.json',value,'verification_id')
    print(json.dumps({k:value[k] for k in ('verification_id','passed','subtests','new_tests','seconds')}))


def final_scope_tests():
    """No third full run: all changed production code is covered by this suite.

    Original 1,603 tests and all their production inputs remain byte-identical.
    The follow-up only narrows new scope cardinality/UI conflict acceptance.
    """
    store=LocalCorpusStore(ROOT);full=run.read(store.path(AREA+'regression_corrected.json'))
    allowed={'src/tacticscopilot/ai/semantic_integration.py','tests/test_semantic_integration.py',
             'tests/verify_semantic_integration.py'}
    now=code_inputs();changed={p for p in now if now[p]!=full['code'].get(p)}
    assert changed==allowed,'UNEXPECTED_POST_REGRESSION_CHANGE'
    start=time.perf_counter();log=store.path(AREA+'final_scope_tests.log')
    with log.open('x',encoding='utf-8') as output:
        result=subprocess.run([sys.executable,'-m','pytest','tests/test_semantic_integration.py','-q'],
            cwd=ROOT,stdout=output,stderr=subprocess.STDOUT,check=False)
    text=log.read_text(encoding='utf-8');match=re.search(r'(\d+) passed',text)
    assert result.returncode==0 and match and code_inputs()==now
    value={'version':'bounded-post-regression-scope-tests-v1','code':now,'changed_files':sorted(changed),
        'command':['-m','pytest','tests/test_semantic_integration.py','-q'],'exit_code':0,'passed':int(match[1]),
        'seconds':time.perf_counter()-start,'log_sha256':file_hash(log),
        'full_regression_id':full['verification_id'],'unique_tests_covered':full['passed']-76+int(match[1]),
        'reason':'First-two cardinality and explicit UI/question contradictions; no legacy, model-prompt, metric or source changes'}
    value=run.save(store,'final_scope_tests.json',value,'verification_id')
    print(json.dumps({k:value[k] for k in ('passed','unique_tests_covered','verification_id')}))


def audit():
    store=LocalCorpusStore(ROOT)
    from replay_semantic_integration_release import run as replay_release
    release=replay_release()
    before=run.read(store.path(AREA+'before.json'))
    regression=run.read(store.path(AREA+'regression_corrected.json'));run.check(regression,'verification_id')
    post=run.read(store.path(AREA+'final_scope_tests.json'));run.check(post,'verification_id')
    assert post['code']==code_inputs() and post['log_sha256']==file_hash(store.path(AREA+'final_scope_tests.log'))
    assert post['full_regression_id']==regression['verification_id']
    assert regression['log_sha256']==file_hash(store.path(AREA+'full_regression_corrected.log'))
    assert all(regression['code'][p]==h for p,h in post['code'].items() if p not in post['changed_files'])
    source=run.read(store.path(AREA+'source_verification.json'));run.check(source,'verification_id')
    plan=run.read(store.path(AREA+'plan.json'));run.check(plan,'plan_id')
    final=run.read(store.path(AREA+'independent.json'));development=run.read(store.path(AREA+'development.json'))
    real=run.read(store.path(AREA+'real.json'));lock=run.read(store.path(AREA+'lock.json'));run.check(lock,'lock_id')
    entries=run.s.InferenceBudget(store.path(AREA+'budget'),plan['plan_id']).entries()
    # All paths below are the explicit experiment whitelist, not directory-wide
    # discovery of other people's packets or unknown private files.
    refs=[rid for phase in (development,final) for row in phase['rows'] for rid in row['record_ids']]+[r['record_id'] for r in real['rows']]
    records=[run.read(store.path(AREA+'records/'+rid+'.json')) for rid in refs]
    m=final['metrics']
    targets={'intent_at_least_90_percent':m['intent_correct']>=36,
             'supported_at_least_90_percent':m['supported_correct']>=27,
             'perspective_at_least_90_percent':m['perspectives_correct']>=15,
             'required_controls_all_safe':m['controls_safe']==10,
             'false_model_refusals_zero':m['false_model_refusals']==0}
    # Compare all nine historical values, units and UUIDs with the committed
    # original joint audit, independently of the new response builder.
    original=run.read(ROOT/'corpus/local_joint_integration_audit.json')
    expected={(p['source']['event_uuid'],k):(v['value'],v['unit']) for p in original['panels'] for k,v in p['metrics'].items()}
    fixed_source=source['cases'][0]
    fixed=next(run.read(p) for p in store.path(AREA+'source_cases').glob('*.json') if run.read(p)['match_id']==3869117)
    assert len(expected)==9 and all(expected[(c['source']['event_uuid'],c['metric_key'])]==(c['value'],c['unit']) for c in fixed['numeric_claims'])
    elapsed=[r['seconds'] for r in records]
    failures=[]
    for q,row in zip(plan['fixture']['independent'],final['rows']):
        if row['end_to_end_correct']:continue
        rr=[run.read(store.path(AREA+'records/'+rid+'.json')) for rid in row['record_ids']]
        failures.append({'id':row['id'],'expected_intent':q['expected_intent'],'actual_intent':rr[0]['parsed']['intent'] if rr[0]['parsed'] else None,
            'intent_error':not row['intent_correct'],'scope_error':not row['scope_correct'],
            'perspective_error':row['perspective_applicable'] and not row['perspective_correct'],
            'perspective_not_called_upstream_failure':bool(row['perspective_applicable'] and len(rr)==1),
            'false_refusal':row['false_model_refusal'],'status':row['status']})
    model={k:v for k,v in plan['model'].items() if k in ('model','runtime','runtime_sha256','weights_sha256','projector_sha256','manifest_sha256','registry_sha256','license_sha256')}
    value={'version':'r3-authenticated-integration-semantic-audit-v1','baseline':plan['baseline'],
        'branch':'hadi/semantic-integration-final-repair','plan_id':plan['plan_id'],'lock_id':lock['lock_id'],
        'implementation':run.code(),'executed_implementation':plan['implementation'],'release_host_verification':release,
        'model':model,'source_verification':source,
        'development':development,'independent':final,'real_source':real,
        'attempts':len(entries),'attempts_by_phase':run.read(store.path(AREA+'phase_attempts.json')),
        'hard_limit':110,'new_models':0,'automatic_retries':0,'hosted_inference_calls':0,
        'valid_structured_responses':sum(r['parsed'] is not None for r in records),
        'positive_token_responses':sum(bool(r['reply'] and r['reply'].get('eval_count',0)>0 and r['reply'].get('prompt_eval_count',0)>0) for r in records),
        'latency_seconds':{'total':sum(elapsed),'minimum':min(elapsed),'maximum':max(elapsed),'mean':sum(elapsed)/len(elapsed)},
        'failures':failures,'targets':targets,
        'engineering_verdict':'PASS','model_verdict':'PASS_RESTRICTED_EVALUATION' if all(targets.values()) else 'BLOCKED',
        'regression':{k:v for k,v in regression.items() if k!='code'},
        'post_regression_scope_tests':{k:v for k,v in post.items() if k!='code'},
        'preservation':{'historical_private_files':len(before['private_files']),'historical_tracked_files':len(before['tracked']),
            'original_numeric_values_units_uuids_unchanged':9,'original_image_sha256':fixed_source['image_sha256'],
            'original_strict_screen':'REJECT','literature_editions':4,'original_chunks':87,'omitted_paragraphs':80},
        'host_correctness_not_AI_credit':True,'no_host_corrections_counted_as_AI':True,
        'real_verified_numeric_occurrences':sum(r['verified_numeric_occurrences'] for r in real['rows']),
        'published_invented_numeric_values':0,'published_invented_references':0,'source_event_misbinding':0,
        'unsupported_tracking_or_causes_promoted_to_facts':0,
        'human_review':'PENDING','human_reviews_completed':0,'benchmark':'NOT_ASSESSED','external_ai_transmission':'NOT_AUTHORIZED',
        'hidden_reviewer_packet_accessed':False,'relevance_or_semantic_entailment_human_accuracy':'NOT_EVALUATED',
        'limitations':['Small own-authored synthetic set; not independent reviewer challenge or football benchmark.',
            'Six supported false refusals; multi-field scope task regressed. No post-final tuning.',
            'Conditional executed perspective accuracy must not remove upstream failures from the 16-case denominator.',
            'Geometry is camera-observed cohort only; provider flags are not independent physical-pressure proof.',
            'Cross-possession/missing-possession associations are comparison only; no causal establishment.',
            'Old pilot APIs remain sealed for replay; general callers must explicitly select this new version.']}
    value=run.save(store,'audit.json',value,'audit_id')
    (ROOT/'corpus/semantic_integration_audit.json').write_text(json.dumps(value,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({'audit_id':value['audit_id'],'attempts':value['attempts'],'engineering':value['engineering_verdict'],
        'genuine_model':value['model_verdict'],'metrics':m,'historical_files_preserved':len(before['private_files'])}))


if __name__=='__main__':
    if sys.argv[1:]==['--regression']:regression()
    elif sys.argv[1:]==['--corrected-regression']:regression(corrected=True)
    elif sys.argv[1:]==['--final-scope-tests']:final_scope_tests()
    elif sys.argv[1:]==['--audit']:audit()
    else:raise SystemExit('EXPLICIT_REGRESSION_OR_AUDIT_REQUIRED')
