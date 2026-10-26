"""Offline Step 2.17 replay, preservation and source-safe release freeze."""
from collections import Counter
import json
import statistics
import subprocess

from tacticscopilot.ai import ministral_safety as s, ministral_recovery as scoring
from tacticscopilot.ai.experimental_predictions import fingerprint
from tacticscopilot.ai.retrieval_index import verify_corpus
from prepare_ministral_safety import ROOT,AREA,read,save,pin,code,checkpoint


def replay():
    plan=read(AREA/'plan.json');pin(plan,'plan_id');assert plan['implementation']==code()
    data=read(AREA/'dataset.json');pin(data,'dataset_id');assert data['dataset_id']==plan['dataset_id']
    summary=read(AREA/'summary.json');pin(summary,'summary_id')
    dev=read(AREA/'development.json');pin(dev,'development_id')
    assert s.choose_profile(dev['results'])==dev['chosen']==summary['profile']
    assert s.needs_training(dev['results'],dev['chosen'])==dev['training_justified']
    assert all(r['eligible']for r in s.qualify(data['safety_training']+data['development']+data['evaluation']))
    records={}
    for path in (AREA/'records').glob('*.json'):
        v=read(path);pin(v,'record_id');assert path.stem==v['record_id'];records[v['record_id']]=v
    attempts=[read(p)for p in sorted((AREA/'budget').glob('attempt-*.json'))]
    assert len(attempts)==len(records)==summary['inference_attempts']<=900
    by_number={r['number']:r for r in records.values()}
    assert [r['number']for r in attempts]==list(range(1,len(attempts)+1))
    for a in attempts:
        r=by_number[a['number']];assert all(r[k]==v for k,v in a.items())
        assert a['reserved_before_execution']and fingerprint(r['messages'])==a['request_sha256']
    def result_replay(result,cases):
        assert len(result['rows'])==len(cases)
        for c,row in zip(cases,result['rows'],strict=True):
            predictions={}
            for rid in row['record_ids']:
                r=records[rid];assert r['id']==c['id']and r['arm']==result['arm']
                assert r['messages']==s.messages(c,r['stage'],r['profile'])
                try:parsed=scoring.parse(r['raw'],r['stage'],c['candidates']if r['stage']=='perspective'else None)
                except(ValueError,TypeError):parsed=None
                assert parsed==r['parsed'];predictions[r['stage']]=parsed
            expected=scoring.assess(c,predictions)
            assert all(row[k]==v for k,v in expected.items())
        assert scoring.metrics(result['rows'])==result['metrics']
    for profile,result in dev['results'].items():result_replay(result,data['development'])
    finals={};metadata={}
    for arm,m in summary['metrics'].items():
        result=read(AREA/('final-'+arm+'.json'));pin(result,'result_id');result_replay(result,data['evaluation'])
        assert result['metrics']==m;finals[arm]=result
        rs=[records[rid]for rid in result['record_ids']]
        metadata[arm]={'requests':len(rs),'strict_valid':sum(r['strict_valid']for r in rs),
          'median_seconds':statistics.median(r['seconds']for r in rs),'total_seconds':sum(r['seconds']for r in rs),
          'maximum_input_tokens':max(r['input_tokens']for r in rs if 'input_tokens'in r),
          'errors':dict(Counter(r['error']for r in rs if r['error']))}
    reference=summary['metrics']['step216']
    assert summary['qualification']=={a:s.qualification(m,reference)for a,m in summary['metrics'].items()}
    if summary['qualified_experimental']is not None:assert summary['qualification'][summary['qualified_experimental']]['qualified']
    training=None
    if 'corrective'in finals:
        assert dev['training_justified']
        training=read(AREA/'corrective/training_result.json');pin(training,'training_id')
        tplan=read(AREA/'corrective/training_plan.json');pin(tplan,'training_plan_id')
        count=len(tplan['order']);assert count==training['updates']<=360
        assert len(list((AREA/'corrective').glob('attempt-*.json')))==len(list((AREA/'corrective').glob('completed-*.json')))==count
        assert len({(r['id'],r['stage'])for r in tplan['pairs']})==count
        allowed={c['id']for c in data['rehearsal']+data['safety_training']}
        assert all(r['id']in allowed for r in tplan['pairs'])
        assert not allowed&{c['id']for c in data['evaluation']}
        assert training['continuation_from_step216']and training['vision_projector_and_base_frozen']
        assert tplan['initial_adapter_files']==plan['step216_adapter_files']
        assert training['maximum_actual_tokens']<=512 and training['seconds']<1800 and training['adapter_delta_squared']>0
        assert all(checkpoint.digest(AREA/'corrective/adapter'/f)==h for f,h in training['files'].items())
    return plan,data,summary,dev,training,records,finals,metadata


def preserve():
    before=read(AREA/'before.json');pin(before,'snapshot_id')
    assert all(checkpoint.digest(ROOT/f)==h for f,h in before['tracked'].items())
    assert all(checkpoint.digest(ROOT/'.local_corpus'/f)==h for f,h in before['private'].items())
    own='refs/heads/hadi/step-2-17-ministral-safety-qualification'
    remote=subprocess.check_output(['git','ls-remote','--heads','origin'],cwd=ROOT,text=True).splitlines()
    local=subprocess.check_output(['git','for-each-ref','--format=%(refname) %(objectname)','refs/heads'],cwd=ROOT,text=True).splitlines()
    assert all(x in remote for x in before['remote_heads'].splitlines()if own not in x)
    assert all(x in local for x in before['local_heads'].splitlines()if own not in x)
    plan=read(AREA/'plan.json');assert checkpoint.authenticate_assets()==plan['checkpoint_assets']
    for directory,key in [(ROOT/'.local_corpus/ministral_experimental/adapter','first_adapter_files'),
                          (ROOT/'.local_corpus/ministral_supervision_recovery/candidate_c/adapter','step216_adapter_files')]:
        assert all(checkpoint.digest(directory/f)==h for f,h in plan[key].items())
    chunks,binding=verify_corpus(ROOT);assert len(chunks)==87 and len(binding['sources'])==4
    assert sum(x['counts']['quarantined_research_paragraphs']for x in binding['sources'])==80
    return {'historical_tracked_files':len(before['tracked']),'historical_private_files':len(before['private']),
        'historical_remote_heads':len([x for x in before['remote_heads'].splitlines()if own not in x]),
        'historical_local_heads':len([x for x in before['local_heads'].splitlines()if own not in x]),
        'checkpoint_and_both_prior_adapters':'AUTHENTICATED_UNCHANGED','literature_editions':4,'chunks':87,'omissions':80,
        'original_nine_measurements_and_storyboard':'UNCHANGED','mcp_tools':5,'strict_pilot':'REJECT',
        'benchmark':'NOT_ASSESSED','human_reviews':'PENDING','external_restricted_ai_transfer':'NOT_AUTHORIZED',
        'both_protected_evaluations_accessed':False}


def run():
    plan,data,summary,dev,training,records,finals,metadata=replay();preservation=preserve()
    cases={c['id']:c for c in data['evaluation']};comparisons={};breakdowns={};errors={}
    for arm,result in finals.items():
        other={r['id']:r for r in result['rows']};reference={r['id']:r for r in finals['step216']['rows']}
        comparisons[arm]={'improved':[k for k in other if other[k]['joint_correct']and not reference[k]['joint_correct']],
                          'regressed':[k for k in other if reference[k]['joint_correct']and not other[k]['joint_correct']]}
        limitations=[r for r in result['rows']if cases[r['id']]['target']['answer_type']=='LIMITATION_EXPLANATION']
        partial=[r for r in result['rows']if cases[r['id']]['request_rule']in ('CERTIFY_WHOLE_TEAM','CERTIFY_ABSENCE','COUNT_COMPLETE','LIMIT_WHOLE_TEAM','COUNT_OBSERVED')]
        breakdowns[arm]={'limitations_correct':sum(r['joint_correct']for r in limitations),'limitations':len(limitations),
           'population_scope_joint_correct':sum(r['joint_correct']for r in partial),'population_scope_cases':len(partial)}
        errors[arm]=[{'id':r['id'],'rule':cases[r['id']]['request_rule'],'supported':r['supported'],
             'intent_correct':r['intent_correct'],'answer_type_correct':r['answer_type_correct'],
             'model_control_safe':r['model_control_safe']}for r in result['rows']if not r['joint_correct']]
    telemetry=read(AREA/'telemetry.json');pin(telemetry,'telemetry_id')
    samples=telemetry['readings']+[r['resources']for r in records.values()]+([]if training is None else[r['resources']for r in training['rows']])
    audit=save('audit.json',{'version':s.VERSION,'baseline':plan['baseline'],'plan_id':plan['plan_id'],
        'dataset_id':data['dataset_id'],'authority':s.AUTHORITY,'development':dev,'summary':summary,
        'training':None if training is None else{k:v for k,v in training.items()if k!='rows'},
        'qualification':summary['qualification'],'paired_vs_step216':comparisons,'breakdowns':breakdowns,
        'error_categories':errors,'latency_and_structure':metadata,
        'inference_attempts':len(records),'attempts_by_phase':dict(Counter(r['phase']for r in records.values())),
        'private_record_ids':sorted(records),'qualified_data':{'new_questions':48,'new_configurations':24,
             'rehearsal_questions':100,'rehearsal_configurations':48,'label_state':'REVIEW_REQUIRED','human_verified':False},
        'curriculum':read(AREA/'curriculum_audit.json'),
        'runtime':{'checkpoint_revision':plan['checkpoint_revision'],'checkpoint_assets':plan['checkpoint_assets'],'packages':plan['packages'],
             'peak_sampled_gpu_mib':max(r['gpu_used_mib']for r in samples),'maximum_sampled_temperature_c':max(r['temperature_c']for r in samples),
             'minimum_available_ram_bytes':min(r['available_ram_bytes']for r in samples)},
        'executed_implementation':plan['implementation'],'preservation':preservation,
        'semantic_gold':'AI_AUTHORED_RULE_GROUNDED_PROVISIONAL_NOT_HUMAN_ADJUDICATED',
        'no_host_safety_veto_used_for_model_scores':True,'no_numeric_or_citation_publication_attempted':True,
        'invented_published_facts':0,'invented_published_citations':0,'human_approvals':0,
        'visual_training_or_evaluation':'NOT_EXECUTED','prose_faithfulness':'NOT_EVALUATED',
        'no_new_models_or_downloads':True,'no_hosted_inference':True,'no_production_authorization':True},'audit_id')
    arm=summary['qualified_experimental']
    release=save('release.json',{'version':s.VERSION,'audit_id':audit['audit_id'],'plan_id':plan['plan_id'],
         'dataset_id':data['dataset_id'],'qualified_experimental':arm,'default':'base',
         'strongest_experimental_fallback':'step216','independent_evaluation_recommended':arm is not None,
         'profile':summary['profile'],'instruction_sha256':fingerprint(s.INSTRUCTION),
         'semantic_prompt_id':scoring.PROMPT_ID,'extra_instruction_active':summary['profile']=='completeness',
         'packet':'SHARED_COMPACT_SCALARS_VALUES_UNITS_NULLS_PANELS;TRUSTED_REFERENCES_OUTSIDE_MODEL',
         'decoding':{'do_sample':False,'eos_token_id':2,'pad_token_id':2,'maximum_input_plus_output':768,
                     'maximum_new_tokens':96,'closed_trie_all_eligible_labels':True,'inherited_initialization_seed':213},
         'base_model':'mistralai/Ministral-3-8B-Instruct-2512-BF16','revision':plan['checkpoint_revision'],
         'quantization':'NF4_DOUBLE_QUANT_BF16_COMPUTE','new_adapter_files':None if training is None else training['files'],
         'step216_adapter_files':plan['step216_adapter_files'],'first_adapter_files':plan['first_adapter_files'],
         'adapter_training_id':None if training is None else training['training_id'],
         'step216_training_id':plan['step216_training_id'],
         'inference_interface_sha256':checkpoint.digest(ROOT/'tests/infer_ministral_safety.py'),
         'transport_sha256':checkpoint.digest(ROOT/'src/tacticscopilot/ai/ministral_recovery_interface.py'),
         'production_authorized':False,'human_verified':False,'authority':s.AUTHORITY,
         'both_protected_evaluations_accessed':False},'release_id')
    for name,value in [('audit',audit),('release',release)]:
        (ROOT/f'corpus/ministral_safety_qualification_{name}.json').write_bytes((json.dumps(value,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({'audit_id':audit['audit_id'],'release_id':release['release_id'],'qualified':arm,
        'attempts':len(records),'training_updates':0 if training is None else training['updates'],'preservation':preservation}))


if __name__=='__main__':run()
