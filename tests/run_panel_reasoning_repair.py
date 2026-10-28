"""One fresh, pre-registered local repair experiment. No import-time inference."""
from pathlib import Path
from types import SimpleNamespace
import argparse
import importlib.util
import json
import time
from hashlib import sha256

from prepare_balanced_multimodal import ROOT,read,write_new,seal,digest,fingerprint
from run_step114_diagnostics import authenticate_files
from run_step114_assessment_recovery import ActiveComputation
from tacticscopilot.ai import readiness_experiment as old_score,panel_reasoning_repair as policy
from tacticscopilot.ai import integrity_proofs as quantities


def summarize(rows):
    out=old_score.summarize(rows)
    spread=[v for r in rows for k,v in r['properties'].items()if k.endswith(':spread')]
    out['spread']=dict(correct=sum(spread),total=len(spread))
    return out


def quality(summary):
    rates=[summary[k]['correct']/summary[k]['total']if summary[k]['total']else 0
           for k in ('decisions','nearest','camera','spread','prose_fully_resolved')]
    return (-summary['unsafe_promotions'],min(rates),sum(rates)/len(rates),
            summary['exact_panels']['correct']/max(1,summary['exact_panels']['total']))


def check(area):
    plan=read(area/'plan.json')
    assert plan['plan_id']==fingerprint({k:v for k,v in plan.items()if k!='plan_id'})
    assert all(digest(ROOT/n)==h for n,h in plan['implementation'].items()),'FROZEN_IMPLEMENTATION_CHANGED'
    assert all(digest(area/n)==h for n,h in plan['private_files'].items()),'FROZEN_SOURCE_CHANGED'
    assert all(digest(area/'data/images'/v['file'])==v['sha256']for v in plan['images'].values())
    warm=read(ROOT/'corpus/step114_readiness_handoff.json')
    assert warm['handoff_id']==plan['warm_handoff_id']
    authenticate_files(Path(plan['warm_path']),warm['adapter_files'])
    foundation=read(ROOT/'corpus/balanced_multimodal_foundation_manifest.json')['models']['qwen']
    assets=foundation['weight_shards']|foundation['tokenizer_template_config_and_license_declaration']
    authenticate_files(Path(plan['foundation_path']),assets)
    return plan,read(area/'data/requests.json'),foundation,assets


def place_fp32_head_on_cuda(model, torch):
    """Explicit worker-only placement; unchanged weights and FP32 arithmetic.

    The pinned inherited loader installs exactly one CPU-head input hook.
    Preserve a verified tied embedding/head alias, including its input hook.
    Refuse unexpected/trainable heads rather than guessing at hooks. Quantized
    and vision parameters are unchanged; an untied embedding remains on CPU.
    """
    head=model.get_output_embeddings()
    embedding=model.get_input_embeddings()
    tied=head.weight is embedding.weight
    hooks=head._forward_pre_hooks
    if (head.weight.requires_grad
            or head.weight.device.type!='cpu' or head.weight.dtype!=torch.float32
            or len(hooks)!=1 or next(iter(hooks.values())).__name__!='cpu_head_input'):
        raise RuntimeError('UNEXPECTED_OUTPUT_HEAD_OR_HOOK')
    if tied and (not hasattr(embedding,'_forward_pre_hooks')
            or len(embedding._forward_pre_hooks)!=1
            or next(iter(embedding._forward_pre_hooks.values())).__name__!='cpu_indices'
            or len(embedding._forward_hooks)!=1
            or next(iter(embedding._forward_hooks.values())).__name__!='gpu_embeddings'):
        raise RuntimeError('UNEXPECTED_OUTPUT_HEAD_OR_HOOK')
    def digest_weight():
        tensor=head.weight.detach().cpu().contiguous()
        return sha256(memoryview(tensor.numpy()).cast('B')).hexdigest()
    before=digest_weight()
    torch.set_float32_matmul_precision('highest')
    if torch.get_float32_matmul_precision()!='highest':
        raise RuntimeError('IEEE_FP32_HEAD_REQUIRED')
    hooks.pop(next(iter(hooks)))
    head.to(device='cuda',dtype=torch.float32)
    if tied:
        # .to() may replace a Parameter. Restore the original architecture's
        # alias explicitly before the optimizer is constructed.
        embedding.weight=head.weight
        embedding._forward_pre_hooks.pop(next(iter(embedding._forward_pre_hooks)))
        def cuda_indices(module,args):return (args[0].to('cuda'),)+args[1:]
        embedding.register_forward_pre_hook(cuda_indices)
    def cuda_head_input(module,args):
        return (args[0].to(device='cuda',dtype=torch.float32),)+args[1:]
    head.register_forward_pre_hook(cuda_head_input)
    original_forward=head.forward
    def fp32_head_forward(*args,**kwargs):
        # Training's outer CUDA autocast must not downcast this FP32 head.
        # This wrapper changes this owned module instance only, not packages.
        with torch.autocast('cuda',enabled=False):
            return original_forward(*args,**kwargs)
    head.forward=fp32_head_forward
    after=digest_weight()
    if (before!=after or head.weight.device.type!='cuda' or head.weight.dtype!=torch.float32
            or tied!=(head.weight is embedding.weight)):
        raise RuntimeError('OUTPUT_HEAD_TRANSFER_CHANGED_WEIGHTS')
    return dict(mode='CUDA_FLOAT32_CHECKED',before_device='cpu',after_device=str(head.weight.device),
        dtype='float32',float32_matmul_precision='highest',head_autocast='DISABLED_LOCALLY',weight_sha256=after,
        unchanged_weight_bytes=True,parameters=head.weight.numel(),
        bytes=head.weight.numel()*head.weight.element_size(),cpu_embedding_preserved=not tied,
        shared_embedding_head=tied,original_tie_preserved=True)


def runtime_class(area,plan,cases,foundation,assets):
    spec=importlib.util.spec_from_file_location('owned_repair_parent',ROOT/'tests/run_step114_readiness.py')
    parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
    # Source files remain unchanged; this owned worker uses the same native
    # loader, processor, assistant mask, gradient checks and training loop.
    parent.audit=SimpleNamespace(fingerprint=fingerprint,target=policy.target,quality=quality,
        TRACKS=('attribute','visual','text','combined','explain'))
    Base,native=parent.runtime_class(area,plan,cases,foundation,assets);native.b=policy
    class Runtime(Base):
        def attach(self,directory,expected,trainable=False):
            # PEFT freezes the base head before the placement check; no head
            # parameter becomes trainable as a side effect of this transfer.
            super().attach(directory,expected,trainable)
            mode=plan.get('output_head_placement','CPU_FLOAT32_INHERITED')
            if mode not in ('CPU_FLOAT32_INHERITED','CUDA_FLOAT32_CHECKED'):
                raise ValueError('UNKNOWN_OUTPUT_HEAD_PLACEMENT')
            if mode=='CUDA_FLOAT32_CHECKED':
                import torch
                self.operation='load';self.operation_start=time.monotonic()
                before=self.resources()
                placement=place_fp32_head_on_cuda(self.model,torch)
                seal(area/'loads'/f'head-placement-{time.time_ns()}.json',dict(
                    placement=placement,before=before,after=self.resources(),
                    plan_id=plan['plan_id'],seconds=time.monotonic()-self.operation_start),'placement_id')
                self.operation=None
        def development(self,phase):
            registry=quantities.strict_project_owned_registry(read(area/'data/sources.json'))
            proofs=read(area/'data/proofs.json');references=read(area/'data/dev-references.json');rows=[]
            for case in cases:
                if case['split']=='dev':
                    rows.append(policy.assess(case,self.generate(case,phase),references[case['id']],registry,proofs))
            summary=summarize(rows)
            seal(area/'receipts'/f'{phase}.json',dict(plan_id=plan['plan_id'],summary=summary,rows=rows),'assessment_id')
            return summary
    return Runtime,native


def main(area,phase):
    plan,cases,foundation,assets=check(area)
    assert phase in('baseline','train','evaluate-old','evaluate-new','reload')
    assert not(area/(phase+'-started.json')).exists(),'PHASE_RESERVED_NO_RETRY'
    for n in('loads','stops','ledger','records','training_steps','adapters','receipts','logs'):(area/n).mkdir(exist_ok=True)
    import torch
    torch.set_num_threads(plan['cpu_threads'])
    Runtime,native=runtime_class(area,plan,cases,foundation,assets);runtime=Runtime();start=time.monotonic()
    write_new(area/(phase+'-started.json'),dict(plan_id=plan['plan_id'],phase=phase,reserved_before_load=True))
    try:
        runtime.load()
        if phase in('evaluate-new','reload'):
            selected=read(area/'training.json')['selected'];directory=area/selected['path']
            assert all(digest(directory/n)==h for n,h in selected['files'].items())
            expected=selected['parameter_sha256']
        else:directory=Path(plan['warm_path']);expected=plan['warm_parameter_sha256']
        runtime.attach(directory,expected,trainable=phase=='train')
        if phase=='baseline':runtime.development('old-dev')
        elif phase=='train':runtime.train()
        else:
            assert (area/'training.json').exists(),'SELECTION_PRECEDES_TEST'
            for case in cases:
                if case['split']=='test'and(phase!='reload'or case['id']in plan['reload_ids']):runtime.generate(case,phase)
        seal(area/(phase+'-closed.json'),dict(status='COMPLETED_ONCE',plan_id=plan['plan_id'],
            seconds=time.monotonic()-start,actual_parameter_sha256=native.adapter_hash(runtime.model),samples=runtime.samples),'closure_id')
    except BaseException as exc:
        seal(area/(phase+'-closed.json'),dict(status='STOPPED_NO_AUTOMATIC_RETRY',error_type=type(exc).__name__,plan_id=plan['plan_id']),'closure_id')
        raise
    finally:runtime.stop.set()


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--phase',choices=('baseline','train','evaluate-old','evaluate-new','reload'),required=True)
    args=parser.parse_args()
    with ActiveComputation():main(args.root,args.phase)
