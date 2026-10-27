"""Read-only replay of the sealed local experiment. No model loading or writes."""
import json
from prepare_balanced_multimodal import AREA,read,fingerprint,digest
from audit_balanced_multimodal import replay,opportunity_result
from tacticscopilot.ai import balanced_multimodal as b


def run():
    plan,cases,ledger,records=replay()
    report=read(AREA/'comparison.json')
    assert report['comparison_id']==fingerprint({k:v for k,v in report.items() if k!='comparison_id'})
    assert report['plan_id']==plan['plan_id']
    final=[c for c in cases if c['partition']=='evaluation']
    for alias,result in report['results'].items():
        if result['status']!='EXECUTED':continue
        by={r['case_id']:r for r in records.values() if r['alias']==alias and r['phase']=='evaluation'}
        assert len(by)==len(final)
        rows=[b.assess(c,by[c['id']]['parsed']) for c in final]
        assert b.aggregate(rows)==result['metrics']
        assert opportunity_result(rows)==result['metrics']['perspective_opportunity']
        for track in ('text','visual','combined'):
            assert b.aggregate([r for r in rows if r['track']==track])==result['per_track'][track]
        probe=result['probe'];reload=result['reload']
        if probe is None:continue
        assert probe['probe_id']==fingerprint({k:v for k,v in probe.items() if k!='probe_id'})
        for step in probe['steps']:
            reservation=ledger[step['number']-1]
            assert reservation['kind']=='optimizer' and reservation['reserved_before_execution']
            if step['status']=='PASS':
                assert step['assistant_only_mask_verified'] and step['complete_input_preserved']
                assert step['delta_squared']>0 and step['nonzero_gradient_parameters']
                if step['stage']!='TEXT_ONLY':assert step['vision_forward_calls']>0
            for filename,h in step.get('saved_adapter_files',{}).items():
                assert digest(AREA/step['saved_adapter_path']/filename)==h
        if reload:
            assert reload['reload_id']==fingerprint({k:v for k,v in reload.items() if k!='reload_id'})
            saved=next(s for s in reversed(probe['steps']) if 'saved_adapter_path' in s)
            assert reload['adapter_sha256']==saved['adapter_after_sha256'],'RELOADED_ADAPTER_TENSORS_DIFFER'
    return {'plan_id':plan['plan_id'],'comparison_id':report['comparison_id'],
            'ledger_entries':len(ledger),'generation_records':len(records),'new_inference':0,
            'new_optimizer_updates':0,'all_replayed':True}


if __name__=='__main__':print(json.dumps(run()))
