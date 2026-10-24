"""Authenticate executed artifacts and separately check corrected-host compatibility.

No code fingerprint is substituted. The model revision is unchanged; the released
v2.1 guard differs from the archived v2 host used for inference. No inference here.
"""
from functools import lru_cache
from pathlib import Path
import json,socket
from unittest.mock import patch
from tacticscopilot.ai import evidence_binding as b,semantic_focus as f,tactical_semantics as sealed
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.local_llm_context import file_hash
from tacticscopilot.ai.recovery_runtime import RecoveryRuntime
import run_semantic_focus as executed

ROOT=Path(__file__).resolve().parents[1];AREA='evidence_binding_repair/'


def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def checked(d,key):assert config_hash({k:v for k,v in d.items() if k!=key})==d[key],'INVALID_CONTENT_HASH'


def run():
    store=LocalCorpusStore(ROOT);audit=read(ROOT/'corpus/semantic_focus_audit.json');checked(audit,'audit_id')
    assert audit==read(store.path(AREA+'phase_b_audit.json'))
    plan=read(store.path(AREA+'phase_b_plan.json'));checked(plan,'plan_id');locked=audit['lock'];checked(locked,'lock_id')
    assert plan['plan_id']==audit['plan_id']==locked['plan_id']
    assert config_hash(read(ROOT/'tests/fixtures/semantic_focus_cases.json'))==plan['fixture_sha256']
    release=read(ROOT/'corpus/evidence_binding_verification.json');checked(release,'verification_id')
    binding_path='src/tacticscopilot/ai/evidence_binding.py';current=file_hash(ROOT/binding_path)
    assert release['module_sha256']==current and release['status']=='PASS_ENGINEERING_SOURCE_CHECKS'
    for path,h in locked['implementation'].items():
        assert file_hash(store.path(AREA+'phase_b_implementations/'+h+'.py'))==h
        if path!=binding_path:assert file_hash(ROOT/path)==h,'MODEL_OR_RUNNER_CHANGED'
    records={p.stem:read(p) for p in store.path(AREA+'phase_b_records').glob('*.json')}
    entries=f.RecoveryBudget(store.path(AREA+'phase_b_budget'),plan['plan_id']).entries()
    assert len(records)==len(entries)==audit['attempts']<=68<=80
    model=RecoveryRuntime(ROOT,f.MODEL).identity;used=set();numbers=set()
    for condition in (audit['development'],audit['independent']):
        checked(condition,'condition_id');sid=condition['specification_id']
        definition=read(store.path(AREA+'phase_b_specs/'+sid+'.json'));checked(definition,'specification_id')
        assert definition['plan_id']==plan['plan_id']
        qs=plan['fixture']['development' if condition['phase']=='development' else 'independent']
        assert config_hash(qs)==definition['questions_sha256'] and len(qs)==len(condition['rows'])
        for h in definition['implementation'].values():assert file_hash(store.path(AREA+'phase_b_implementations/'+h+'.py'))==h
        for q,row in zip(qs,condition['rows']):
            rr=[records[rid] for rid in row['record_ids']];assert len(rr)<=2 and q['id']==row['id']
            ar=rr[0];cr=rr[1] if len(rr)==2 else None
            for x in rr:
                checked(x,'record_id');used.add(x['record_id']);numbers.add(x['attempt_number'])
                assert x['specification_id']==sid and x['case_id']==q['id'] and x['execution']=='GENUINE_OWNED_LOCAL_MODEL'
                assert x['human_review']=='PENDING' and x['external_ai_transmission']=='NOT_AUTHORIZED'
                assert x['model']['weights_sha256']==model['weights_sha256'] and x['model']['cloud_disable_log_confirmed'] is True
                entry=entries[x['attempt_number']-1]
                assert all(entry[k]==x[k] for k in ('specification_id','case_id','stage','request_sha256'))
                assert config_hash(x['request'])==x['request_sha256'] and config_hash(x['reply'])==x['reply_sha256']
                assert x['reply']['eval_count']>0 and x['reply']['prompt_eval_count']>0 and x['reply']['done'] is True
                choices=b.analyze(q['events'],executed.spec(q),'factors')['candidates'] if x['stage']=='perspective' else None
                assert x['request']==f.request(q['question'],x['stage'],choices),'PROMPT_OR_CONFIG_CHANGED'
                assert x['parsed']==sealed.parse(x['reply']['message']['content'],x['stage'],choices)
            assert all(row[k]==v for k,v in executed.assess(q,ar['parsed'],cr['parsed'] if cr else None).items()),'RELEASE_HOST_CHANGED_FROZEN_SCORES'
        assert condition['metrics']==executed.metrics(condition['rows'])
    assert used==set(records) and numbers==set(range(1,len(entries)+1))
    before=read(store.path(AREA+'before.json'));assert all(file_hash(store.path(p))==h for p,h in before.items())
    report={'version':'executed-versus-release-binding-verification-v1','audit_id':audit['audit_id'],
            'executed_binding_sha256':locked['implementation'][binding_path],'release_binding_sha256':current,
            'released_host_version':b.VERSION,'executed_model_and_runner_unchanged':True,'frozen_predictions_and_scores_unchanged':True,
            'release_source_verification_id':release['verification_id'],'model_attempts_authenticated':len(entries),
            'known_private_files_preserved':len(before),'new_inference_calls':0,'hidden_challenge_accessed':False,
            'human_reviews_completed':0,'external_ai_transmission':'NOT_AUTHORIZED','replayer_sha256':file_hash(Path(__file__)),
            'status':'PASS_EXECUTED_AUTHENTICITY_AND_RELEASE_HOST_COMPATIBILITY'}
    report['verification_id']=config_hash(report)
    store.write_json(AREA+'release_verification/'+report['verification_id']+'.json',report)
    (ROOT/'corpus/evidence_binding_release.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({k:report[k] for k in ('status','verification_id','model_attempts_authenticated','known_private_files_preserved','new_inference_calls')}))


if __name__=='__main__':
    with patch('socket.socket.connect',side_effect=AssertionError('NO_NETWORK')),patch.object(RecoveryRuntime,'__enter__',side_effect=AssertionError('NO_MODEL')):run()
