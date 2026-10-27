"""Read-only reproducibility check. Never loads a model or performs an update."""
import json
from prepare_multimodal_qualification import AREA,ROOT,read,pin,digest
from audit_multimodal_qualification import replay
from run_multimodal_qualification import prediction
from tacticscopilot.ai import multimodal_qualification as q


def run():
    p,cases,ledger,records=replay();report=read(AREA/'comparison.json');pin(report,'comparison_id')
    assert report['plan_id']==p['plan_id']
    for alias,result in report['arms'].items():
        rs=[r for r in records if r['alias']==alias]
        rows=[q.assess(c,*prediction(c,rs,p['protocol'],'final'))for c in cases]
        assert q.metrics(rows)==result['metrics']
        for track in ('text','visual','combined'):
            assert q.metrics([r for r in rows if r['track']==track])==result['per_track'][track]
        probe=result['probe'];reload=result['reload']
        if probe:
            pin(probe,'probe_id')
            for step in probe['steps']:
                assert ledger[step['number']-1]['kind']=='optimizer'
                if step['status']=='PASS':
                    assert 96<=step['assistant_tokens']<=160
                    assert step['complete_input_preserved'] and step['assistant_only_mask_verified']
                    assert step['language_delta_squared']>0 and step['nonzero_gradient_parameters']
                    if step['stage']!='TEXT_ONLY':assert step['vision_forward_calls']>0
                    if step['stage']=='FULL_IMAGE_PROJECTOR_LORA':assert step['projector_delta_squared']>0
                for name,h in step.get('saved_adapter_files',{}).items():
                    assert digest(AREA/step['saved_adapter_path']/name)==h
        if reload:
            pin(reload,'reload_id')
            assert reload['adapter_sha256']==probe['steps'][-1]['adapter_after_sha256']
            assert reload['output_reproduced'] and reload['fresh_base_load']
    return {'plan_id':p['plan_id'],'comparison_id':report['comparison_id'],'ledger_entries':len(ledger),
            'generation_records':len(records),'model_inference':0,'optimizer_updates':0,'all_scores_reproduced':True}


if __name__=='__main__':print(json.dumps(run()))
