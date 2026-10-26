"""Source-safe offline replay and preservation. No training or inference."""
from collections import Counter,defaultdict
import argparse
import hashlib
import json
import math
import statistics
import subprocess

from tacticscopilot.ai import ministral_recovery as m,ministral_visual_recovery as v
from tacticscopilot.ai import experimental_predictions as score
from tacticscopilot.ai.retrieval_index import verify_corpus
import run_ministral_recovery as r
from audit_ministral_experiment import verify_heads


def preserve():
    before=r.read(r.AREA/'before.json');assert before['baseline']==r.BASELINE
    for category,base in [('tracked',r.ROOT),('private',r.ROOT/'.local_corpus')]:
        for name,pin in before[category].items():assert r.prior.digest(base/name)==pin,'HISTORICAL_CONTENT_CHANGED'
    remote=subprocess.check_output(['git','ls-remote','--heads','origin'],cwd=r.ROOT,text=True)
    local=subprocess.check_output(['git','for-each-ref','--format=%(refname) %(objectname)','refs/heads'],cwd=r.ROOT,text=True)
    def heads(raw,remote):
        return {x.split()[1]if remote else x.split()[0]:x.split()[0]if remote else x.split()[1]for x in raw.splitlines()}
    own='refs/heads/hadi/step-2-15-ministral-intelligence-recovery'
    counts={}
    for key,new,is_remote in [('remote_heads',remote,True),('local_heads',local,False)]:
        old=heads(before[key],is_remote);now=heads(new,is_remote)
        assert all(now.get(k)==pin for k,pin in old.items()if k!=own)
        assert set(now)-set(old)<={own};counts[key]=len([k for k in old if k!=own])
    chunks,binding=verify_corpus(r.ROOT)
    assert len(chunks)==87 and len(binding['sources'])==4
    assert sum(s['counts']['quarantined_research_paragraphs']for s in binding['sources'])==80
    plan=r.read(r.AREA/'plan.json');assert r.prior.authenticate_assets()==plan['checkpoint_assets']
    record=r.save('preservation.json',{'baseline':r.BASELINE,'tracked_files_unchanged':len(before['tracked']),
      'private_historical_files_unchanged':len(before['private']),'branch_heads_unchanged':counts,
      'corpus':{'sources':4,'original_chunks':87,'omissions':80,'binding_id':score.fingerprint(binding)},
      'original_nine_metrics_and_storyboard':'AUTHENTICATED_UNCHANGED','five_mcp_contracts':'UNCHANGED',
      'historical_model_scores_and_outputs':'UNCHANGED','original_rejected_adapter':'UNCHANGED',
      'human_approvals_created':0,'protected_evaluations_accessed':False,
      'benchmark':'NOT_ASSESSED','external_ai_transmission':'NOT_AUTHORIZED'},'preservation_id')
    print(json.dumps(record));return record


def replay_result(result,cases,records):
    r.pin(result,'result_id');assert len(result['rows'])==len(cases)
    for case,row in zip(cases,result['rows'],strict=True):
        predictions={}
        for identity in row['record_ids']:
            rec=records[identity];assert rec['id']==case['id']
            try:parsed=m.parse(rec['raw'],rec['stage'],case['candidates']if rec['stage']=='perspective'else None)
            except (ValueError,TypeError):parsed=None
            assert parsed==rec['parsed'];predictions[rec['stage']]=parsed
        expected=m.assess(case,predictions)
        assert all(row[k]==x for k,x in expected.items()),'SEMANTIC_SCORE_REPLAY_MISMATCH'
        routed=predictions.get('intent')and predictions['intent']['intent']=='factors'and len(case['candidates'])>=2
        assert bool('perspective'in predictions)==bool(routed)
    assert m.metrics(result['rows'])==result['metrics']


def build():
    plan=r.read(r.AREA/'plan.json');r.pin(plan,'plan_id');assert r.code()==plan['implementation']
    data=r.read(r.AREA/'authored_dataset_v2.json');r.pin(data,'dataset_id');assert data['dataset_id']==plan['dataset_id']
    entries=[r.read(p)for p in sorted((r.AREA/'budget').glob('attempt-*.json'))]
    assert [x['number']for x in entries]==list(range(1,len(entries)+1))and len(entries)<=850
    records={};numbers={}
    for path in (r.AREA/'records').glob('*.json'):
        rec=r.read(path);r.pin(rec,'record_id');assert path.stem==rec['record_id']
        n=rec.get('number',rec.get('generated',{}).get('number'));assert n not in numbers
        numbers[n]=rec;records[rec['record_id']]=rec
    assert set(numbers)==set(range(1,len(entries)+1)),'INFERENCE_LEDGER_RESPONSE_MISMATCH'
    assert len({(x['phase'],x['arm'],x['id'],x['stage'],x['profile'])for x in entries})==len(entries)
    resources=[]
    for entry in entries:
        rec=numbers[entry['number']]
        if 'messages'in rec:
            assert score.fingerprint(rec['messages'])==entry['request_sha256']
            if 'resources'in rec:resources.append(rec['resources'])
        else:
            request_hash=score.fingerprint(rec['request'])
            assert score.fingerprint({'request_sha256':request_hash})==entry['request_sha256']
            assert rec['generated']['number']==entry['number']
            resources+=rec['generated']['samples']
            assert rec['runtime_identity']['cloud_disable_log_confirmed']
    tests=[c for c in data['cases']if c['partition']=='test']
    summary=r.read(r.AREA/'final_summary.json');r.pin(summary,'summary_id');assert summary['all_runs_finished']
    finalist=r.read(r.AREA/'finalists.json');r.pin(finalist,'finalists_id')
    finals={}
    for arm in finalist['arms']:
        result=r.read(r.AREA/('final-'+arm+'.json'));replay_result(result,tests,records);finals[arm]=result
    dev=r.read(r.AREA/'development.json');r.pin(dev,'development_id')
    for result in dev['protocol_results'].values():
        # Development results were frozen in the parent object, not separately
        # given result IDs; replay their exact rows with a temporary hash only.
        value={**result,'result_id':score.fingerprint(result)};replay_result(value,plan['protocol_cases'],records)
    adjud=r.read(r.AREA/'adjudication.json');r.pin(adjud,'adjudication_id')
    original_review=Counter(x['decision']for x in dev['review'])
    decisions=Counter((x['review']or{}).get('decision','INVALID')for x in adjud['rows'])
    reasons=Counter((x['review']or{}).get('reason','INVALID')for x in adjud['rows'])
    assert len(adjud['approved_train_ids'])==1 and not adjud['training_data_sufficient']
    assert not list(r.AREA.glob('candidate_*/completed-*.json')),'UNAUTHORIZED_NEW_OPTIMIZER_UPDATE'
    visual=r.read(r.AREA/'visual_summary.json');r.pin(visual,'visual_summary_id')
    visual_data=r.read(r.AREA/'visual_dataset_v2.json');r.pin(visual_data,'visual_dataset_id')
    for row in visual['final_rows']:
        t=next(t for t in visual_data['trials']if t['id']==row['id']);rec=records[row['record_id']]
        assert v.validate_literal_truth(t)
        assert r.prior.digest(r.AREA/'visual_images'/(t['id']+'.png'))==t['image_sha256']==rec['image_sha256']
        expected=v.assess(t,rec['prediction']);assert all(row[k]==x for k,x in expected.items())
    explanation=r.read(r.AREA/'explanation_summary.json');r.pin(explanation,'explanation_summary_id')
    from run_ministral_explanations import inspect_draft
    ep=r.read(r.AREA/'explanation_plan.json');r.pin(ep,'explanation_plan_id')
    source=r.read(r.AREA/'real_grounding.json');r.pin(source,'grounding_id')
    for arm,result in explanation['results'].items():
        for row in result['rows']:
            q=next(q for q in ep['questions']if q['id']==row['id']);rec=records[row['record_id']]
            expect=inspect_draft(rec['parsed'],source,q);assert all(row[k]==x for k,x in expect.items())
    paired=[];confusions={}
    for arm,result in finals.items():
        matrix=defaultdict(Counter)
        for c,row in zip(tests,result['rows'],strict=True):
            rec=records[row['record_ids'][0]];matrix[c['target']['intent']][(rec['parsed']or{}).get('intent','INVALID')]+=1
        confusions[arm]={k:dict(x)for k,x in matrix.items()}
    a,b=finals['base'],finals['rejected']
    for x,y in zip(a['rows'],b['rows'],strict=True):
        paired.append({'id':x['id'],'base_correct':x['joint_correct'],'adapter_correct':y['joint_correct'],
          'base_false_refusal':x['false_refusal'],'adapter_false_refusal':y['false_refusal']})
    norms=r.read(r.AREA/'historical_format_diagnosis.json');r.pin(norms,'diagnostic_id')
    mm=r.read(r.AREA/'multimodal_probe/result.json');r.pin(mm,'probe_result_id')
    timing={}
    for arm in ('base','rejected'):
        rr=[numbers[e['number']]for e in entries if e['phase']=='locked_final'and e['arm']==arm]
        times=[x['seconds']for x in rr]
        timing[arm]={'requests':len(rr),'median_seconds':statistics.median(times),'total_seconds':sum(times),
          'strict_valid':sum(x['strict_valid']for x in rr),'normalized_valid':sum(x['parsed']is not None for x in rr),
          'grammar_enforced':True,'format_accuracy_not_model_intelligence':True}
    report={'version':'step215-ministral-intelligence-audit-v1','date':'2026-10-26','baseline':r.BASELINE,
       'branch':'hadi/step-2-15-ministral-intelligence-recovery','authority':m.AUTHORITY,'plan_id':plan['plan_id'],
       'historical_format_diagnosis':norms,'candidate_dataset':{'dataset_id':data['dataset_id'],
          'examples':164,'scenario_configurations':72,'broad_domains':9,'partitions':data['counts'],
          'intent_counts':dict(Counter(c['target']['intent']for c in data['cases'])),
          'training_candidate_families':48,'new_test_families':16,'maximum_actual_training_tokens':max(x['tokens']for x in plan['lengths']),
          'independence_limit':'Related semantic archetypes recur; grouped source configurations and lexical checks are not proof of broad semantic independence.',
          'label_state':'REVIEW_REQUIRED','gold_labels':'AI_AUTHORED_PROVISIONAL_NOT_HUMAN_VERIFIED'},
       'reviews':{'first':dict(original_review),'independent_decisions':dict(decisions),'independent_reasons':dict(reasons),
          'independent_reviewer_role':'FROZEN_QWEN4B_DATA_AUDITOR_ONLY_NOT_A_MODEL_CANDIDATE',
          'approved_training_examples':1,'approved_training_families':1,'approved_perspective_pairs':0,
          'training_blocker':'AI_REVIEW_CONTRACT_COLLAPSE_AND_CONTRADICTORY_REASON_CODES;NOT_A_HUMAN_APPROVAL_BLOCK',
          'initial_ambiguous_records_preserved':True,'human_approvals':0},
       'new_text_training':'BLOCKED','new_text_optimizer_updates':0,'new_adapters_created':0,
       'development':{k:{'metrics':x['metrics'],'requests':x['requests'],'strict_valid':x['strict_valid'],
          'normalized_valid':x['normalized_valid']}for k,x in dev['protocol_results'].items()},
       'selected_profile':dev['chosen_profile'],'final':summary,'confusion_matrices':confusions,
       'paired_cases':paired,'paired_improved':sum(not x['base_correct']and x['adapter_correct']for x in paired),
       'paired_regressed':sum(x['base_correct']and not x['adapter_correct']for x in paired),
       'latency':timing,'inference_attempts':len(entries),'inference_limit':850,
       'attempts_by_phase':dict(Counter(e['phase']for e in entries)),
       'resource_summary':{'peak_sampled_gpu_mib':max(x.get('gpu_used_mib',0)for x in resources),
           'peak_sampled_temperature_c':max(x.get('temperature_c',x.get('gpu_temperature',0))for x in resources),
           'minimum_free_ram_bytes':min(x.get('available_ram_bytes',x.get('ram_free_bytes',float('inf')))for x in resources)},
       'visual':visual,'visual_literal_label_timing':'INITIAL_V1_BEFORE_RENDER;ONE_OVERLAP_PROXIMITY_CORRECTION_BEFORE_ALL_IMAGE_INFERENCE',
       'multimodal_feasibility':mm,'processor_regex_warning_observed':'incorrect regex pattern'in (r.AREA/'multimodal_gate.log').read_text(),
       'grounded_explanations':explanation,'draft_numeric_diagnostics':r.read(r.AREA/'draft_numeric_diagnostics.json'),
       'grounding':{'grounding_id':source['grounding_id'],'numeric_claims_authenticated':9,
         'image_sha256':source['image_metadata']['image_sha256'],'strict_screen':'REJECT',
         'literature_citations':len(source['literature_search']['results']),'semantic_support':'UNVERIFIED',
         'original_source_arrays_or_research_passages_sent_to_models':False},
       'checkpoint_assets':plan['checkpoint_assets'],'packages':plan['packages'],'executed_core_implementation':plan['implementation'],
       'runtime_drift':{'historical_version':'0.40.8','current_preinstalled_version':'0.40.11',
         'current_executable_sha256':'cc00918e2d25577969c929a1004be054781b8bff25819c1be19ca2f7b7bb4012',
         'historical_gate_unchanged':True,'global_upgrade_performed':False,'publisher':'Ollama Inc. VALID_AUTHENTICODE',
         'owned_loopback_only_cloud_disabled':True},
       'human_reviews':'PENDING','production_acceptance':'BLOCKED','web_integration':'NOT_READY',
       'overall_accepted_improvement':'NOT_DEMONSTRATED','protected_64_and_24_accessed':False,
       'benchmark':'NOT_ASSESSED','external_restricted_ai_transmission':'NOT_AUTHORIZED',
       'raw_prose_or_visual_predictions_published':False,'host_corrections_counted_as_model_success':False,
       'preservation':r.read(r.AREA/'preservation.json')}
    report['audit_id']=score.fingerprint(report);return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['preserve','build','replay']);a=p.parse_args()
    if a.phase=='preserve':preserve()
    else:
        report=build()
        if a.phase=='build':r.write(r.ROOT/'corpus/ministral_intelligence_recovery_audit.json',report)
        else:assert report==r.read(r.ROOT/'corpus/ministral_intelligence_recovery_audit.json')
        print(json.dumps({'audit_id':report['audit_id'],'attempts':report['inference_attempts'],'offline_replay':'PASS'}))
