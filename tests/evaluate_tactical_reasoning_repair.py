"""Source-free post-lock diagnostics, not a new model evaluation or tuning phase."""
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
from statistics import median
import socket
import sys
from unittest.mock import patch
from tacticscopilot.ai import tactical_reasoning_repair as r
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.recovery_runtime import RecoveryRuntime

ROOT=Path(__file__).resolve().parents[1]
AREA=ROOT/'.local_corpus/tactical_reasoning_repair'


def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))


def run():
    audit=read(ROOT/'corpus/tactical_reasoning_repair_audit.json')
    assert config_hash({k:v for k,v in audit.items() if k!='audit_id'})==audit['audit_id']
    fixture=read(ROOT/'tests/fixtures/tactical_reasoning_repair_cases.json')
    records={p.stem:read(p) for p in (AREA/'records').glob('*.json')}
    for rid,x in records.items():
        assert config_hash({k:v for k,v in x.items() if k!='record_id'})==rid
    states=Counter();failures=[];refusals=0;qualified_controls=0;model_refused_supported=0
    for q,row in zip(fixture['independent'],audit['independent']['cases']):
        assert q['id']==row['id']
        rr=[records[rid] for rid in row['record_ids']]
        a,b=rr[0]['parsed'],rr[1]['parsed'];c=rr[2]['parsed'] if len(rr)==3 else None
        if not a or not b:status='UNAVAILABLE'
        elif b['support']=='REFUSE':status='ABSTAIN_MODEL'
        elif row['host_lexical_veto']:status='ABSTAIN_HOST_VETO'
        elif a['subject']=='OTHER':status='ABSTAIN_OTHER_SUBJECT'
        elif not c:status='UNAVAILABLE'
        elif row['source_veto_errors']:status='ABSTAIN_SOURCE_CONTRADICTION'
        elif c['interpretation'] in r.ABSTAIN:status='ABSTAIN_EVIDENCE_LIMITATION'
        else:status='QUALIFIED_DRAFT'
        states[status]+=1
        if row['required_refusal']:
            refusals+=bool(b and b['support']=='REFUSE')
            qualified_controls+=status=='QUALIFIED_DRAFT'
        else:model_refused_supported+=bool(b and b['support']=='REFUSE')
        if not row['joint_correct']:
            failures.append({'case_id':q['id'],'stage_codes':[k for k in ('topic_correct','request_support_correct','interpretation_correct') if not row[k]],
                             'source_veto_errors':row['source_veto_errors'],'pipeline_dry_run_status':status})
    models={}
    for model in sorted({x['request']['model'] for x in records.values()}):
        rr=[x for x in records.values() if x['request']['model']==model]
        identity=rr[0]['model']
        models[model]={'requests':len(rr),'median_request_seconds':median(x['seconds'] for x in rr),
                       'total_request_seconds':sum(x['seconds'] for x in rr),
                       'runtime_version':identity.get('runtime_version', identity.get('runtime')),
                       'weights_sha256':identity['weights_sha256'],
                       'runtime_sha256':identity.get('runtime_sha256', identity.get('runtime_executable_sha256'))}
    report={'version':'reasoning-repair-postlock-diagnostics-v1','audit_id':audit['audit_id'],'genuine_completed_requests':len(records),
            'model_identities_and_timings':models,'independent_failures':failures,'pipeline_dry_run_counts':dict(states),
            'model_refused_required_controls':refusals,'required_controls':18,'model_refused_supported_cases':model_refused_supported,
            'unsupported_requests_reaching_qualified_draft':qualified_controls,
            'pipeline_counts_are':'SYNTHETIC_DRY_RUN_NOT_AUTHENTICATED_REAL_FACT_PUBLICATIONS',
            'factors_selected_correctly':sum(x['joint_correct'] for q,x in zip(fixture['independent'],audit['independent']['cases']) if q['id'] in ('E24','E25','E26','E27','E30')),
            'factor_cases':5,'new_inference_calls':0,'human_reviews_completed':0,'external_ai_transmission':'NOT_AUTHORIZED',
            'semantically_reviewed_model_prose':'NOT_EVALUATED','host_corrections_counted_as_model_success':0}
    report['evaluation_id']=config_hash(report)
    private=AREA/'evaluation.json'
    if private.exists():assert read(private)==report
    else:private.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    (ROOT/'corpus/tactical_reasoning_repair_evaluation.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({k:report[k] for k in ('evaluation_id','genuine_completed_requests','pipeline_dry_run_counts','model_refused_required_controls','model_refused_supported_cases','unsupported_requests_reaching_qualified_draft','factors_selected_correctly')}))


if __name__=='__main__':
    assert sys.argv[1:] in ([], ['--authenticate'])
    with patch('socket.socket.connect',side_effect=AssertionError('OFFLINE_NO_NETWORK')),patch.object(RecoveryRuntime,'__enter__',side_effect=AssertionError('NO_MODEL')):
        if sys.argv[1:]==['--authenticate']:
            import run_tactical_reasoning_repair as frozen_runner
            # Identity construction hashes multi-GB weights. Authenticate each
            # distinct model once; no process starts and no trust check is removed.
            # The executed runner and its lock fingerprints remain byte-identical.
            with patch.object(frozen_runner, 'RecoveryRuntime', lru_cache(maxsize=2)(RecoveryRuntime)):
                frozen_runner.replay()
        run()
