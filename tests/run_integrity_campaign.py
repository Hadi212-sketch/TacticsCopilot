"""Execute the frozen continuation once; seal on every failure or completion."""
from pathlib import Path
import os
import subprocess
import sys
import time

from prepare_balanced_multimodal import ROOT, read, write_new, fingerprint

AREA=ROOT/'.local_corpus/integrity_continuation_224'
RESEARCH=ROOT/'.venv/ministral-specialization/Scripts/python.exe'
OFFLINE=ROOT/'.venv/integration/Scripts/python.exe'


def run():
    plan=read(AREA/'plan.json')
    assert plan['plan_id']==fingerprint({k:v for k,v in plan.items() if k!='plan_id'})
    assert not (AREA/'closed.json').exists(), 'CONTINUATION_SEALED_NO_RETRY'
    assert not (AREA/'campaign-start.json').exists(), 'ONLY_ONE_CAMPAIGN_NO_RESTART'
    write_new(AREA/'campaign-start.json',{'plan_id':plan['plan_id'],'one_run_only':True,
        'held_out_results_opened_before_completion':False})
    env=os.environ.copy();env['PYTHONPATH']=str(ROOT/'src')+os.pathsep+str(ROOT/'tests')
    env.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_DATASETS_OFFLINE='1',
               HF_HUB_DISABLE_TELEMETRY='1',WANDB_DISABLED='true')
    entry=ROOT/'tests/run_integrity_continuation.py'
    phases=[('qualify-base',[str(RESEARCH),'-u',str(entry),'qualify','--arm','base'],4620),
      ('qualify-step087',[str(RESEARCH),'-u',str(entry),'qualify','--arm','step087'],4620),
      ('qualify-step114',[str(RESEARCH),'-u',str(entry),'qualify','--arm','step114'],4620),
      ('select-warm',[str(OFFLINE),'-u',str(entry),'select'],120),
      ('one-training-run',[str(RESEARCH),'-u',str(entry),'train'],7500),
      ('screen-base',[str(RESEARCH),'-u',str(entry),'evaluate','--arm','base'],12000),
      ('screen-step087',[str(RESEARCH),'-u',str(entry),'evaluate','--arm','step087'],12000),
      ('screen-step114',[str(RESEARCH),'-u',str(entry),'evaluate','--arm','step114'],12000),
      ('screen-new',[str(RESEARCH),'-u',str(entry),'evaluate','--arm','new'],12400),
      ('offline-score-replay',[str(OFFLINE),'-u',str(ROOT/'tests/report_integrity_continuation.py')],600)]
    started=time.monotonic()
    name='setup'
    try:
        for directory in ('training_steps','validation','adapters','checkpoint_receipts'):
            (AREA/directory).mkdir(exist_ok=False)
        # Logs remain exclusive even when a preparation created their directory.
        (AREA/'phase_receipts').mkdir(exist_ok=True)
        for name,command,timeout in phases:
            print('START '+name,flush=True)
            with (AREA/'phase_receipts'/(name+'.log')).open('x',encoding='utf8') as log:
                child=subprocess.Popen(command,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,
                                       creationflags=0x08000000 if os.name=='nt' else 0)
                try:code=child.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    child.terminate()
                    try:child.wait(timeout=15)
                    except subprocess.TimeoutExpired:child.kill();child.wait()
                    code=124
            if code!=0:
                write_new(AREA/'closed.json',{'plan_id':plan['plan_id'],'status':'STOPPED_NO_RETRY',
                    'failed_phase':name,'exit_code':code,'seconds':time.monotonic()-started,
                    'previous_sealed_run_preserved':True})
                print('STOP '+name+'; no retry',flush=True)
                return 1
            print('COMPLETE '+name,flush=True)
    except Exception as exc:
        # Missing interpreters/log paths and setup failures consume this attempt;
        # do not leave them without a failure receipt or retry them automatically.
        write_new(AREA/'closed.json',{'plan_id':plan['plan_id'],'status':'STOPPED_NO_RETRY',
            'failed_phase':name,'error_type':type(exc).__name__,
            'seconds':time.monotonic()-started,'previous_sealed_run_preserved':True})
        print('STOP '+name+'; no retry',flush=True)
        return 1
    write_new(AREA/'closed.json',{'plan_id':plan['plan_id'],'status':'COMPLETED_ONCE',
        'seconds':time.monotonic()-started,'previous_sealed_run_preserved':True})
    return 0


if __name__=='__main__':raise SystemExit(run())
