"""Owner-resumed technical assessment after documented machine suspension.

No training, new checkpoint selection, score-driven retry or historical writes.
Uses the unchanged frozen runner in a separate assessment identity/directory.
"""
from pathlib import Path
import argparse
import ctypes
import json
import sys

from run_step114_readiness import main as run_phase
from prepare_balanced_multimodal import digest, fingerprint


class ActiveComputation:
    """Windows thread-local idle-sleep request, always cleared on normal exit.

No power-plan change, display request, away mode or override of explicit sleep.
https://learn.microsoft.com/windows/win32/api/winbase/nf-winbase-setthreadexecutionstate
"""
    def __enter__(self):
        self.function=None
        if sys.platform=='win32':
            function=ctypes.windll.kernel32.SetThreadExecutionState
            function.argtypes=[ctypes.c_uint];function.restype=ctypes.c_uint
            if not function(0x80000001):raise RuntimeError('IDLE_SLEEP_GUARD_UNAVAILABLE')
            self.function=function
        return self

    def __exit__(self,*_):
        if self.function is not None:self.function(0x80000000)


def verify(area):
    def read(path):return json.loads(path.read_text(encoding='utf8'))
    plan=read(area/'plan.json');training=read(area/'training.json')
    assert plan['plan_id']==fingerprint({k:v for k,v in plan.items()if k!='plan_id'})
    assert plan['recovery']['owner_resumed'] and plan['recovery']['additional_optimizer_updates']==0
    assert plan['recovery']['maximum_recovery_assessments']==1
    assert training['plan_id']==plan['recovery']['parent_plan_id']
    assert training['training_id']==plan['recovery']['training_id']
    assert training['training_id']==fingerprint({k:v for k,v in training.items()if k!='training_id'})
    assert training['selected']['parameter_sha256']==plan['recovery']['fixed_selected_parameter_sha256']
    assert digest(area/'parent-stop.json')==plan['recovery']['parent_stop_sha256']
    assert not(area/'train-started.json').exists(),'NO_RECOVERY_TRAINING'
    return plan


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--root',required=True,type=Path)
    parser.add_argument('--phase',required=True,choices=('evaluate-old','evaluate-new','reload'))
    args=parser.parse_args();verify(args.root)
    with ActiveComputation():run_phase(args.root,args.phase)
