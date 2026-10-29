"""Explicit frozen joint-panel continuation; importing performs no inference."""
from pathlib import Path
import argparse
import importlib.util
import time

from prepare_balanced_multimodal import ROOT, read, seal, digest, fingerprint, write_new
from run_step114_diagnostics import authenticate_files
from run_step114_assessment_recovery import ActiveComputation
from run_panel_reasoning_repair import summarize as previous_summary
from tacticscopilot.ai import panel_consistency_repair as policy


def summarize(rows):
    result = previous_summary(rows)
    counts = [v for r in rows for k, v in r['properties'].items() if k.endswith(':defenders')]
    result['defender_count'] = dict(correct=sum(counts), total=len(counts))
    return result


def quality(summary):
    def rate(key):
        row = summary[key]
        return row['correct'] / row['total'] if row['total'] else 0
    retained = rate('decisions') >= .8 and rate('prose_fully_resolved') >= .75
    ratios = [rate(k) / threshold for k, threshold in (
        ('spread', .75), ('exact_panels', .5), ('defender_count', .8),
        ('nearest', .75), ('camera', .75))]
    return (-summary['unsafe_promotions'], retained, min(ratios),
            sum(ratios) / len(ratios), rate('visual_properties'))


def check(area):
    if not area.is_absolute():
        raise ValueError('ABSOLUTE_OWNED_ROOT_REQUIRED')
    plan = read(area / 'plan.json')
    assert plan['plan_id'] == fingerprint({k: v for k, v in plan.items() if k != 'plan_id'})
    assert all(digest(ROOT / n) == h for n, h in plan['implementation'].items())
    assert all(digest(area / n) == h for n, h in plan['private_files'].items())
    assert all(digest(area / 'data/images' / v['file']) == v['sha256'] for v in plan['images'].values())
    warm = read(ROOT / plan['warm_manifest'])
    assert warm['handoff_id'] == plan['warm_handoff_id']
    authenticate_files(Path(plan['warm_path']), warm['adapter_files'])
    foundation = read(ROOT / 'corpus/balanced_multimodal_foundation_manifest.json')['models']['qwen']
    assets = foundation['weight_shards'] | foundation['tokenizer_template_config_and_license_declaration']
    authenticate_files(Path(plan['foundation_path']), assets)
    return plan, read(area / 'data/requests.json'), foundation, assets


def runtime_class(area, plan, cases, foundation, assets):
    spec = importlib.util.spec_from_file_location('owned_joint_panel_parent', ROOT / 'tests/run_panel_reasoning_repair.py')
    parent = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parent)
    parent.quality, parent.summarize = quality, summarize
    Base, native = parent.runtime_class(area, plan, cases, foundation, assets)
    native.b = policy

    class Runtime(Base):
        def loss(self, case, reference):
            import torch
            _, prefix, _ = self.prepare(case)
            teacher = policy.target(reference, case['track'])
            _, batch, info = self.prepare(case, teacher)
            npre = prefix['input_ids'].shape[1]
            n = batch['input_ids'].shape[1] - npre
            assert n > 0 and torch.equal(prefix['input_ids'], batch['input_ids'][:, :npre])
            tokens = batch['input_ids'][0, npre:].tolist()
            prefixes = [self.processor.tokenizer.decode(tokens[:i], skip_special_tokens=False,
                         clean_up_tokenization_spaces=False) for i in range(n + 1)]
            weights = policy.assistant_value_weights(prefixes, teacher, case['track'])
            assert len(weights) == n and min(weights) == 1.0
            batch = {k: v.to('cuda', dtype=torch.bfloat16) if v.is_floating_point() else v.to('cuda')
                     for k, v in batch.items()}
            output = self.model(**batch, use_cache=False, logits_to_keep=n + 1)
            logits = output.logits[:, :-1, :].float()
            truth = batch['input_ids'][:, npre:].to(logits.device)
            assert logits.shape[:2] == truth.shape
            losses = torch.nn.functional.cross_entropy(logits.reshape(-1, logits.shape[-1]),
                                                       truth.reshape(-1), reduction='none')
            weight_tensor = torch.tensor(weights, dtype=torch.float32, device=losses.device)
            loss = (losses * weight_tensor).sum() / weight_tensor.sum()
            info['assistant_weighting'] = dict(version=policy.VERSION, weights=policy.VALUE_WEIGHTS,
                weighted_tokens=sum(w > 1 for w in weights), total_weight=sum(weights),
                native_assistant_tokens=n, all_assistant_tokens_retained=True,
                inference_or_assessment_labels_used=False)
            return loss, info, n

    return Runtime, native


def main(area, phase):
    plan, cases, foundation, assets = check(area)
    assert phase in ('technical', 'baseline', 'train', 'evaluate-old', 'evaluate-new', 'reload')
    assert not (area / (phase + '-started.json')).exists(), 'PHASE_RESERVED_NO_RETRY'
    for name in ('loads', 'stops', 'ledger', 'records', 'training_steps', 'adapters', 'receipts', 'logs'):
        (area / name).mkdir(exist_ok=True)
    import torch
    torch.set_num_threads(plan['cpu_threads'])
    Runtime, native = runtime_class(area, plan, cases, foundation, assets)
    runtime = Runtime()
    start = time.monotonic()
    write_new(area / (phase + '-started.json'), dict(plan_id=plan['plan_id'], reserved_before_load=True))
    try:
        runtime.load()
        if phase in ('evaluate-new', 'reload'):
            selected = read(area / 'training.json')['selected']
            directory, expected = area / selected['path'], selected['parameter_sha256']
            assert all(digest(directory / n) == h for n, h in selected['files'].items())
        else:
            directory, expected = Path(plan['warm_path']), plan['warm_parameter_sha256']
        runtime.attach(directory, expected, trainable=phase in ('technical', 'train'))
        if phase == 'technical':
            runtime.model.config.use_cache = False
            runtime.model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant': False})
            runtime.model.enable_input_require_grads()
            case = next(c for c in cases if c['id'] == read(area / 'preflight.json')['largest_training_case'])
            assert case['split'] == 'train'
            before = native.adapter_hash(runtime.model)
            runtime.operation, runtime.operation_start = 'optimizer', time.monotonic()
            runtime.model.train()
            torch.cuda.reset_peak_memory_stats()
            with torch.autocast('cuda', dtype=torch.bfloat16):
                loss, info, n = runtime.loss(case, read(area / 'data/train-references.json')[case['id']])
            assert torch.isfinite(loss)
            loss.backward()
            assert all(p.grad is None or torch.isfinite(p.grad).all() for p in runtime.model.parameters())
            assert all(p.grad is None for name, p in runtime.model.named_parameters() if 'lora_' not in name)
            assert native.adapter_hash(runtime.model) == before == expected
            seal(area / 'receipts/technical-backward.json', dict(status='PASS_ZERO_OPTIMIZER_UPDATES',
                case_id=case['id'], processed=info, assistant_tokens=n,
                peak_allocated_bytes=torch.cuda.max_memory_allocated(), resources=runtime.resources(),
                adapter_unchanged=True, final_test_labels_read=False), 'technical_id')
            runtime.operation = None
        elif phase == 'baseline':
            runtime.development('old-dev')
        elif phase == 'train':
            runtime.train()
        else:
            assert (area / 'training.json').exists()
            for case in cases:
                if case['split'] == 'test' and (phase != 'reload' or case['id'] in plan['reload_ids']):
                    runtime.generate(case, phase)
        seal(area / (phase + '-closed.json'), dict(status='COMPLETED_ONCE', plan_id=plan['plan_id'],
            seconds=time.monotonic() - start, actual_parameter_sha256=native.adapter_hash(runtime.model),
            samples=runtime.samples), 'closure_id')
    except BaseException as exc:
        seal(area / (phase + '-closed.json'), dict(status='STOPPED_NO_AUTOMATIC_RETRY',
            error_type=type(exc).__name__, plan_id=plan['plan_id']), 'closure_id')
        raise
    finally:
        runtime.stop.set()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--phase', choices=('technical', 'baseline', 'train', 'evaluate-old', 'evaluate-new', 'reload'), required=True)
    args = parser.parse_args()
    with ActiveComputation():
        main(args.root, args.phase)
