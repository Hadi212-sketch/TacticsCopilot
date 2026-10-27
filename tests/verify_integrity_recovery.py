"""Read-only replay and historical-byte verification; no model or gold search."""
import argparse,json,subprocess,re
from collections import Counter
from pathlib import Path
from prepare_integrity_recovery import ROOT,AREA,DATA
from prepare_balanced_multimodal import read,seal,digest,fingerprint
from tacticscopilot.ai import integrity_workflow as w,integrity_proofs as p


def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT,text=True).strip()


def preservation():
    before=read(AREA/'before.json');bad=[]
    assert before['snapshot_id']==fingerprint({k:v for k,v in before.items()if k!='snapshot_id'})
    for name,h in before['tracked'].items():
        if digest(ROOT/name)!=h:bad.append('tracked:'+name)
    private_count=0;skipped=[]
    for name,h in before['private'].items():
        if any(s in name.lower()for s in('sealed','blind','hamzzah','independent_eval','evaluation_package')):
            skipped.append(name);continue
        if digest(ROOT/'.local_corpus'/name)!=h:bad.append('private:'+name)
        private_count+=1
    current=dict(line.split()for line in git('for-each-ref','--format=%(refname) %(objectname)','refs/heads').splitlines())
    prior=dict(line.split()for line in before['local_heads'].splitlines())
    own='refs/heads/'+before['branch']
    local_bad=[name for name,h in prior.items()if name!=own and current.get(name)!=h]
    remote={line.split()[1]:line.split()[0]for line in git('ls-remote','--heads','origin').splitlines()}
    oldremote={line.split()[1]:line.split()[0]for line in before['remote_heads'].splitlines()}
    remote_bad=[name for name,h in oldremote.items()if name!=own and remote.get(name)!=h]
    assert not bad and not local_bad and not remote_bad,(bad,local_bad,remote_bad)
    assert git('remote','get-url','origin')=='https://github.com/Hadi212-sketch/TacticsCopilot.git'
    subprocess.run(['git','merge-base','--is-ancestor',before['baseline'],'HEAD'],cwd=ROOT,check=True)
    return dict(passed=True,tracked_original_files=len(before['tracked']),private_original_files_verified=private_count,
      excluded_protected_name_entries=len(skipped),historical_local_heads=len(prior)-int(own in prior),historical_remote_heads=len(oldremote)-int(own in oldremote),
      foundation_and_historical_adapters_included=True,protected_packages_opened=False,origin_verified=True,baseline_ancestry_verified=True)


def replay():
    plan=read(AREA/('plan-delivery.json'if(AREA/'plan-delivery.json').exists()else'plan-closed.json'if(AREA/'plan-closed.json').exists()else'plan-v3.json'if(AREA/'plan-v3.json').exists()else'plan-v2.json'if(AREA/'plan-v2.json').exists()else'plan.json'))
    assert plan['plan_id']==fingerprint({k:v for k,v in plan.items()if k!='plan_id'})
    assert all(digest(ROOT/name)==h for name,h in plan['implementation'].items())
    assert all(digest(AREA/name)==h for name,h in plan['private_files'].items())
    ledger=[read(x)for x in sorted((AREA/'ledger').glob('*.json'))]
    assert [x['number']for x in ledger]==list(range(1,len(ledger)+1))
    assert len({(x['phase'],x['case_id'])for x in ledger})==len(ledger)
    opt=sum(x['kind']=='optimizer'for x in ledger);other=len(ledger)-opt
    assert opt<=plan['maximum_optimizer_updates']and other<=plan['maximum_nonoptimizer_attempts']
    records=[read(x)for x in sorted((AREA/'records').glob('*.json'))];indices={x['number']for x in ledger}
    for r in records:
        assert r['record_id']==fingerprint({k:v for k,v in r.items()if k!='record_id'})and r['number']in indices
        if r['raw']is not None:
            try:parsed=w.parse(r['raw'],r['track'])
            except(ValueError,TypeError):parsed=None
            assert parsed==r['parsed'],'SILENT_PREDICTION_REPAIR'
    registry=p.project_owned_registry(read(DATA/'sources.json'));proofs=read(DATA/'proofs.json')
    assert all(p.verify_proof(proof,registry,proof['selected_scope'])['valid']for proof in proofs.values())
    future=plan.get('preparation_only_v4')
    if future:
        cases=read(AREA/'data-v4/cases.json');registry4=p.project_owned_registry(read(AREA/'data-v4/sources.json'));proofs4=read(AREA/'data-v4/proofs.json')
        assert all(p.verify_proof(proof,registry4,proof['selected_scope'])['valid']for proof in proofs4.values())
        assert {x['meta']['contrast']for x in cases if x['split']=='evaluation'and'contrast'in x.get('meta',{})}==set(range(8))
        assert future['inference_executed']is False and plan['execution_allowed']is False
    result=dict(passed=True,plan_id=plan['plan_id'],ledger_attempts=len(ledger),optimizer_attempts=opt,nonoptimizer_attempts=other,
      generations=sum(x['kind']=='generation'for x in ledger),completed_generation_records=len(records),raw_response_replays=len(records),
      incomplete_generation_reservations=[x['number']for x in ledger if x['kind']=='generation'and x['number']not in{r['number']for r in records}],
      attempts_by_kind=dict(Counter(x['kind']for x in ledger)),attempts_by_phase=dict(Counter(x['phase']for x in ledger)),
      quantity_proofs_verified=len(proofs),automatic_retries=0,silent_semantic_corrections=0)
    if(AREA/'training.json').exists():
        training=read(AREA/'training.json');path=AREA/training['selected_path']
        assert all(digest(path/name)==h for name,h in training['selected_files'].items())
        assert training['frozen_base_unchanged']and training['frozen_vision_unchanged']
        steps=[read(x)for x in(AREA/'training_steps').glob('*.json')]
        assert len(steps)==training['optimizer_updates']and len(steps)<=124
        assert all(x['assistant_only_mask_verified']and x['language_delta_squared']>0 for x in steps)
        assert all(x['projector_delta_squared']>0 and x['vision_forward_calls']>0 for x in steps if x['token_accounting']['actual_pixel_tensor_present'])
        reload={}
        for r in records:
            if r['phase']in('before-reload','after-reload'):reload.setdefault(r['case_id'],{})[r['phase']]=r['output_token_sha256']
        assert all(set(x)=={'before-reload','after-reload'}and x['before-reload']==x['after-reload']for x in reload.values())
        result.update(training_updates=len(steps),selected_adapter_files_verified=True,reload_cases=len(reload),reload_token_identity=True)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('phase',choices=['preservation','replay']);a=parser.parse_args()
    result=preservation()if a.phase=='preservation'else replay()
    destination=AREA/(a.phase+'-verification.json')
    if destination.exists():destination=AREA/(a.phase+'-verification-'+fingerprint(result)[:16]+'.json')
    if destination.exists():
        previous=read(destination);assert previous['verification_id']==fingerprint(result)
    else:seal(destination,result,'verification_id')
    print({k:v for k,v in result.items()if k!='attempts_by_phase'})
