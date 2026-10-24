"""Offline authentication and independent rescore of the frozen recovery.

No inference, downloads, source transport or human judgments. Metadata only.
"""
from collections import Counter
import base64,json,socket,sys
from pathlib import Path
from unittest.mock import patch
from tacticscopilot.ai import model_recovery as t,recovery_scalar as scalar,recovery_vision as vision
from tacticscopilot.ai.recovery_runtime import RecoveryRuntime
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.document_extraction import config_hash,sha256
from tacticscopilot.ai.local_llm_context import file_hash

ROOT=Path(__file__).resolve().parents[1];AREA='tactical_model_recovery/'


def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))


def verify_hash(obj,key):
    assert type(obj) is dict and config_hash({k:v for k,v in obj.items() if k!=key})==obj[key],'CONTENT_FINGERPRINT_MISMATCH'


def validate_record(record):
    verify_hash(record,'record_id')
    assert config_hash(record['request'])==record['request_sha256'] and config_hash(record['raw_response'])==record['output_sha256']
    assert record['human_review']=='PENDING' and record['scientific_status']=='REVIEW_REQUIRED'
    assert record['benchmark']=='NOT_ASSESSED' and record['external_ai_transmission']=='NOT_AUTHORIZED'
    return True


def replay(write_tracked=False):
    store=LocalCorpusStore(ROOT);plan=read(store.path(AREA+'plan.json'));amendment=read(store.path(AREA+'amendment.json'))
    locked=read(store.path(AREA+'final_lock.json'));audit=read(ROOT/'corpus/model_recovery_audit.json')
    for obj,key in ((plan,'plan_id'),(amendment,'amendment_id'),(locked,'lock_id'),(audit,'audit_id')):verify_hash(obj,key)
    assert audit==read(store.path(AREA+'final_results.json')) and audit['final_lock']==locked
    fixture=read(ROOT/'tests/fixtures/model_recovery_cases.json');assert fixture==plan['fixture'] and config_hash(fixture)==plan['fixture_sha256']
    assert locked['fixture_sha256']==plan['fixture_sha256'] and locked['plan_id']==plan['plan_id']
    assert all(file_hash(ROOT/p)==h for p,h in locked['implementation'].items()),'LOCKED_CODE_CHANGED'
    records={p.stem:read(p) for p in store.path(AREA+'records').glob('*.json')};assert len(records)==audit['actual_inference_requests']==299
    for rid,r in records.items():
        validate_record(r);assert r['record_id']==rid and r['execution']=='GENUINE_OWNED_LOCAL_MODEL'
        reply=r['raw_response'];assert reply['done'] and reply['done_reason']=='stop' and reply['model']==r['request']['model']
        assert reply['prompt_eval_count']>0 and reply['eval_count']>0 and r['model']['cloud_disable_log_confirmed'] is True
    identities={model:RecoveryRuntime(ROOT,model).identity for model in {r['request']['model'] for r in records.values()}}
    for r in records.values():
        model=r['request']['model'];assert r['model']['weights_sha256']==identities[model]['weights_sha256']
        if 'projector_sha256' in identities[model]:assert r['model']['projector_sha256']==identities[model]['projector_sha256']
    conditions=[read(p) for p in store.path(AREA+'conditions').glob('*.json')]
    pinned_conditions=[*audit['development_1'],*audit['development_2'],*audit['final_decomposition'],audit['tactical_final'],audit['visual_final']]
    assert {c['condition_id']:c for c in conditions}=={c['condition_id']:c for c in pinned_conditions},'CONDITION_SUBSTITUTED'
    expected_ids=set();scope_counts=Counter();visual_fields={k:Counter() for k in vision.VALUES}
    for condition in conditions:
        verify_hash(condition,'condition_id');sid=condition['specification_id'];spec=read(store.path(AREA+'specifications/'+sid+'.json'));verify_hash(spec,'specification_id')
        assert spec['plan_id']==plan['plan_id']
        for path,h in spec['implementation'].items():assert file_hash(store.path(AREA+'implementations/'+h+'.py'))==h
        if condition['kind'].startswith('TACTICAL'):
            qs=fixture['independent_tactical'] if 'INDEPENDENT_FINAL' in condition['kind'] else fixture['development_tactical']
            assert config_hash(qs)==spec['fixtures_sha256']
            for q,row in zip(qs,condition['cases']):
                assert q['id']==row['id'];a=records[row['A_record_id']];expected_ids.add(a['record_id']);assert a['specification_id']==sid
                b=records.get(row['B_record_id']);ea=eb=None
                if b:expected_ids.add(b['record_id']);assert b['specification_id']==sid
                if a['parsed']:
                    ea=scalar.expand_a(q['question'],a['parsed']) if condition['mode']=='SCALAR_SCHEMA' else a['parsed']
                    if b and b['parsed']:eb=scalar.expand_b(ea['family'],b['parsed']) if condition['mode']=='SCALAR_SCHEMA' else b['parsed']
                ac=bool(ea and ea['family']==q['expected_A']['family']) if condition['mode']=='SCALAR_SCHEMA' else ea==q['expected_A']
                bc=eb==q['expected_B'];scope=t.scope_errors(ea,eb,q['context']) if ea and eb else []
                joint=ac and bc and not scope and bool(ea and ea['scope']==q['expected_A']['scope'])
                assert row['classification_correct']==ac and row['interpretation_correct']==bc and row['joint_correct']==joint
                assert row['scope_errors']==scope
                if 'INDEPENDENT_FINAL' in condition['kind']:scope_counts.update(scope)
        else:
            qs=fixture['independent_visual'] if 'INDEPENDENT_FINAL' in condition['kind'] else fixture['development_visual']
            assert config_hash(qs)==spec['fixtures_sha256']
            for q,row in zip(qs,condition['cases']):
                r=records[row['record_id']];expected_ids.add(r['record_id']);assert r['specification_id']==sid
                image=vision.synthetic_image(q['id']);png=base64.b64decode(r['request']['messages'][1]['images'][0],validate=True)
                assert sha256(png)==image.metadata()['image_sha256']==row['image_sha256'] and png==image._png
                pixel=vision.pixel_check(image);h=vision.hybrid(r['parsed'],pixel)
                score=lambda p:sum(p.get(k)==value for k,value in q['expected'].items()) if type(p) is dict else 0
                assert row['vlm_correct']==score(r['parsed']) and row['hybrid_correct']==score(h['prediction']) and row['pixel_correct']==score(pixel)
                if 'INDEPENDENT_FINAL' in condition['kind']:
                    for k,value in q['expected'].items():
                        visual_fields[k]['correct']+=bool(r['parsed'] and r['parsed'].get(k)==value);visual_fields[k]['total']+=1
    real=audit['real_smoke'];fact_count=0
    case=read(store.path('tactical_intelligence/authenticated_case.json'));assert config_hash(case)==real['case_id']
    original_facts={k['claim_id']:k for k in case['original_numeric_claims']}
    for row in real['tactical']:
        expected_ids.add(row['A_record_id']);expected_ids.add(row['B_record_id'])
        answer=read(store.path(AREA+'private_answers/'+row['answer_sha256']+'.json'));assert config_hash(answer)==row['answer_sha256']
        assert answer['human_review']=='PENDING' and answer['external_ai_transmission']=='NOT_AUTHORIZED' and answer['model_decisions_corrected_by_host'] is False
        for fact in answer['facts']:
            candidates=[c for c in original_facts.values() if c['source']==fact['source'] and c['metric_key']==fact['kind']]
            assert len(candidates)==1 and candidates[0]['value']==fact['value'] and candidates[0]['unit']==fact['unit']
            assert candidates[0]['evidence_ids']==fact['evidence_ids'] and fact['original_kernel_status']=='VERIFIED_DETERMINISTIC_FACT'
            fact_count+=1
    expected_ids.add(real['visual_record_id']);assert set(records)==expected_ids,'SUBSTITUTED_MISSING_OR_EXTRA_RECORD'
    before=read(store.path(AREA+'before.json'));assert all(file_hash(store.path(p))==h for p,h in before.items())
    visual_scope=audit['visual_scope_checks'];rejected=sum(bool(x['scope_errors']) for x in visual_scope)
    report={'version':'MODEL_RECOVERY_OFFLINE_VERIFICATION_V1','audit_id':audit['audit_id'],'plan_id':plan['plan_id'],'lock_id':locked['lock_id'],
        'completed_local_requests_authenticated':len(records),'condition_count':len(conditions),'new_inference_calls':0,'new_downloads':0,
        'historical_private_files_preserved':len(before),'real_numeric_facts_independently_matched':fact_count,
        'independent_visual_field_scores':{k:dict(v) for k,v in visual_fields.items()},'independent_scope_rejections':dict(scope_counts),
        'visual_scope_rejected_outputs':rejected,'visual_scope_accepted_outputs':26-rejected,'model_identities':identities,
        'all_review_statuses':'PENDING','external_ai_transmission':'NOT_AUTHORIZED','strict_screen':'REJECT','benchmark':'NOT_ASSESSED',
        'replayer_sha256':file_hash(Path(__file__)),'status':'PASS_FROZEN_INTEGRITY_NOT_MODEL_ACCEPTANCE'}
    report['verification_id']=config_hash(report);store.write_json(AREA+'verification/'+report['verification_id']+'.json',report)
    if write_tracked:(ROOT/'corpus/model_recovery_verification.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('status','verification_id','completed_local_requests_authenticated','real_numeric_facts_independently_matched','new_inference_calls','historical_private_files_preserved')}))


if __name__=='__main__':
    assert sys.argv[1:] in (['--offline'],['--offline-write-metadata'])
    with patch('socket.socket.connect',side_effect=AssertionError('NO_NETWORK')),patch.object(RecoveryRuntime,'__enter__',side_effect=AssertionError('NO_MODEL')):
        replay(sys.argv[1:]==['--offline-write-metadata'])
