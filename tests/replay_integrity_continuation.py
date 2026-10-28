"""Authenticate the sealed predecessor without modifying or reopening it."""
from collections import Counter
import hashlib
import subprocess

from prepare_balanced_multimodal import ROOT, read, digest, fingerprint
from tacticscopilot.ai import integrity_proofs as proofs, integrity_workflow as workflow

OLD=ROOT/'.local_corpus/integrity_recovery'
COMMIT='f90d86af40185ed18486c3396e8a201d1c397b1a'


def replay():
    plan=read(OLD/'plan-delivery.json')
    assert plan['plan_id']==fingerprint({k:v for k,v in plan.items() if k!='plan_id'})
    assert plan['execution_allowed'] is False
    for name,expected in plan['implementation'].items():
        # The currently edited files may differ legitimately. Authenticate the
        # exact old implementation from the immutable predecessor commit.
        blob=subprocess.check_output(['git','show',COMMIT+':'+name],cwd=ROOT)
        assert hashlib.sha256(blob).hexdigest()==expected, ('PREDECESSOR_IMPLEMENTATION',name)
    for name,expected in plan['private_files'].items():
        assert digest(OLD/name)==expected, ('PREDECESSOR_PRIVATE_FILE',name)
    ledger=[read(p) for p in sorted((OLD/'ledger').glob('*.json'))]
    assert [r['number'] for r in ledger]==list(range(1,len(ledger)+1))
    assert len({(r['phase'],r['case_id']) for r in ledger})==len(ledger)
    records=[read(p) for p in sorted((OLD/'records').glob('*.json'))]
    numbers={r['number'] for r in ledger}
    for record in records:
        assert record['record_id']==fingerprint({k:v for k,v in record.items() if k!='record_id'})
        assert record['number'] in numbers
        if record['raw'] is not None:
            try: parsed=workflow.parse(record['raw'],record['track'])
            except (ValueError,TypeError): parsed=None
            assert parsed==record['parsed'], 'HISTORICAL_OUTPUT_REWRITTEN'
    registry=proofs.project_owned_registry(read(OLD/'data-v3/sources.json'))
    oldproofs=read(OLD/'data-v3/proofs.json')
    assert all(proofs.verify_proof(p,registry,p['selected_scope'])['valid'] for p in oldproofs.values())
    return {'passed':True,'predecessor_commit':COMMIT,'plan_id':plan['plan_id'],
            'reservations':len(ledger),'completed_records':len(records),
            'attempts_by_kind':dict(Counter(r['kind'] for r in ledger)),
            'optimizer_updates':sum(r['kind']=='optimizer' for r in ledger),
            'historical_scores_rewritten':False,'sealed_run_reopened':False}


if __name__=='__main__':print(replay())
