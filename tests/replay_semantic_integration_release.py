"""Authenticate executed R3 code; separately measure host-release compatibility.

The release adds host order/compound guards after inference. Load the actual
hash-verified executed semantic module for historical replay, never relabel a
new implementation fingerprint as the old one. No model starts or network I/O.
"""
import json,types
from unittest.mock import patch
from tacticscopilot.ai import semantic_integration as released
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.local_llm_context import file_hash
from tacticscopilot.ai.recovery_runtime import RecoveryRuntime
import run_semantic_integration as executed


def run():
    root=executed.ROOT;area=root/'.local_corpus'/executed.AREA
    plan=executed.read(area/'plan.json');executed.check(plan,'plan_id')
    original=plan['implementation'];path='src/tacticscopilot/ai/semantic_integration.py'
    for name,h in original.items():
        archive=area/'implementations'/f'{h}.py'
        assert file_hash(archive)==h
        if name!=path:assert file_hash(root/name)==h,'UNEXPECTED_EXECUTED_CODE_CHANGE'
    module=types.ModuleType('tacticscopilot.ai._executed_r3_semantic')
    module.__package__='tacticscopilot.ai'
    archive=area/'implementations'/f'{original[path]}.py'
    exec(compile(archive.read_bytes(),str(archive),'exec'),module.__dict__)
    # s and code refer explicitly to the real archived implementation, not a
    # fabricated current-code fingerprint. Actual release hash is reported below.
    with patch('socket.socket.connect',side_effect=AssertionError('NO_NETWORK')),patch.object(RecoveryRuntime,'__enter__',side_effect=AssertionError('NO_MODEL')):
        with patch.object(executed,'s',module),patch.object(executed,'code',lambda:dict(original)):
            executed.replay()
    unchanged=0
    for phase in ('development','independent'):
        result=executed.read(area/(phase+'.json'))
        for q,row in zip(plan['fixture'][phase],result['rows']):
            rr=[executed.read(area/'records'/f'{rid}.json') for rid in row['record_ids']]
            current=executed.assess(q,rr[0]['parsed'],rr[1]['parsed'] if len(rr)==2 else None)
            assert all(row[k]==v for k,v in current.items()),'RELEASE_CHANGED_FROZEN_RESULT'
            unchanged+=1
    real=executed.read(area/'real.json')
    for i,row in enumerate(real['rows']):
        protocol=plan['real_protocol'][i]
        record=executed.read(area/'records'/f"{row['record_id']}.json")
        # Only approved own source-case files, no unknown private-file discovery.
        cases=[executed.read(p) for p in (area/'source_cases').glob('*.json')]
        case=next(c for c in cases if c['match_id']==row['match_id'])
        assert released.resolve_scope(protocol['question'],record['parsed']['scope'],case['panels'])==module.resolve_scope(protocol['question'],record['parsed']['scope'],case['panels'])
    report={'version':'r3-executed-versus-release-host-v1','executed_semantic_sha256':original[path],
        'release_semantic_sha256':file_hash(root/path),'executed_model_requests_and_outputs_unchanged':True,
        'host_scope_version':released.HOST_SCOPE_VERSION,'frozen_question_results_unchanged':unchanged,
        'real_scope_results_unchanged':len(real['rows']),'model_requests':65,'new_inference':0,
        'hidden_packet_accessed':False,'scientific_or_human_verification_promoted':False}
    report['verification_id']=config_hash(report)
    p=area/'release_verifications'/f"{report['verification_id']}.json"
    p.parent.mkdir(exist_ok=True)
    if p.exists():assert executed.read(p)==report
    else:p.write_text(json.dumps(report,sort_keys=True),encoding='utf-8')
    print(json.dumps(report))
    return report


if __name__=='__main__':run()
