"""One Step 2.16 local-only calibration, conditional training and paired study.

Reuse the authenticated NF4/trie/assistant-mask kernels without changing any
historical module on disk. Only this new namespace receives writes.
"""
from collections import Counter
from copy import deepcopy
from contextlib import nullcontext
import gc
from importlib.metadata import version
import json
import os
from pathlib import Path
import random
import threading
import time

from tacticscopilot.ai import supervision_recovery as s, ministral_recovery as m
from tacticscopilot.ai.experimental_predictions import fingerprint, select
import run_ministral_recovery as prior_study
import run_ministral_experiment as old
from infer_ministral_experimental_pair import restore_adapter
from prepare_supervision_recovery import ROOT, AREA, POLICY, read, write, save, pin, code


def check():
    plan = read(AREA/'execution_plan.json'); pin(plan, 'plan_id')
    dataset = read(AREA/'execution_dataset.json'); pin(dataset, 'dataset_id')
    assert plan['implementation'] == code() and plan['policy'] == POLICY
    assert dataset['dataset_id'] == plan['dataset_id']
    assert {k: version(k) for k in plan['packages']} == plan['packages']
    return plan, dataset


def reserve(plan, phase, arm, qid, stage, messages, profile):
    directory = AREA/'budget'; existing = [read(p) for p in directory.glob('attempt-*.json')]
    assert len(existing) < POLICY['inference_limit'], 'INFERENCE_BUDGET_EXHAUSTED'
    assert not any((r['phase'], r['arm'], r['id'], r['stage']) == (phase, arm, qid, stage) for r in existing), 'NO_RETRIES'
    row = {'number': len(existing)+1, 'phase': phase, 'arm': arm, 'id': qid, 'stage': stage,
           'profile': profile, 'request_sha256': fingerprint(messages), 'plan_id': plan['plan_id'],
           'reserved_before_execution': True}
    write(directory/f'attempt-{row["number"]:04d}.json', row)
    return row


class Runtime(prior_study.Runtime):
    def __init__(self, plan):
        # The legacy constructor also stores this top-level budget key. The
        # actual reservation gate below uses the frozen Step 2.16 policy.
        super().__init__({**plan, 'maximum_inference_attempts': POLICY['inference_limit']})
        self.plan = plan

    def use(self, arm, train=False):
        if arm in ('base', 'rejected'): return super().use(arm, train)
        restore_adapter(self.model, AREA/'candidate_c/adapter')
        self.arm = arm; self.model.set_adapter('default')
        for name, p in self.model.named_parameters(): p.requires_grad_(train and 'lora_' in name and 'language_model' in name)

    def train_once(self, pairs, validation):
        import torch
        from peft import get_peft_model_state_dict
        directory = AREA/'candidate_c'; directory.mkdir(exist_ok=False)
        self.use('base', train=True); self.arm = 'candidate_c'
        self.selected_profile = 'improved_grammar'
        named = [(n, p) for n, p in self.model.named_parameters() if p.requires_grad]
        assert sum(p.numel() for n, p in named) == 3620864
        initial = {k: t.detach().cpu().clone() for k, t in get_peft_model_state_dict(self.model).items()}
        baseline_loss = self.loss(validation)
        optimizer = torch.optim.AdamW([p for _, p in named], lr=POLICY['learning_rate'])
        order = list(range(len(pairs))); random.Random(216).shuffle(order)
        assert len(order) <= POLICY['maximum_updates']
        save('candidate_c/training_plan.json', {'pairs': [{'id': c['id'], 'stage': h, 'example_id': c['example_id']} for c, h in pairs],
             'order': order, 'policy': POLICY, 'plan_id': self.plan['plan_id'],
             'init': 'OFFICIAL_BASE_RANDOM_SEED_213_ZERO_B_NOT_OLD_ADAPTER', 'human_approvals': 0}, 'training_plan_id')
        self.training_start = time.monotonic(); rows = []; validations = []; best = baseline_loss; bad = 0
        try:
            for i, j in enumerate(order, 1):
                c, stage = pairs[j]
                write(directory/f'attempt-{i:03d}.json', {'update': i, 'id': c['id'], 'stage': stage,
                      'reserved_before_forward_backward_optimizer': True, 'plan_id': self.plan['plan_id']})
                assert time.monotonic()-self.training_start < 1800
                self.model.train(); x, y, pre = self.batch_new(c, stage)
                assert (y[:, :pre] == -100).all() and torch.equal(y[:, pre:], x[:, pre:])
                started = time.monotonic(); torch.cuda.reset_peak_memory_stats()
                loss = self.model(input_ids=x, labels=y, use_cache=False).loss
                assert torch.isfinite(loss), 'NONFINITE_LOSS'
                loss.backward()
                assert all(p.grad is None or torch.isfinite(p.grad).all() for _, p in named), 'NONFINITE_GRADIENT'
                norm = torch.nn.utils.clip_grad_norm_([p for _, p in named], 1.0); assert torch.isfinite(norm)
                optimizer.step(); optimizer.zero_grad(set_to_none=True)
                row = {'update': i, 'id': c['id'], 'stage': stage, 'tokens': x.shape[1],
                       'assistant_tokens': x.shape[1]-pre, 'loss': loss.item(), 'gradient_norm': norm.item(),
                       'seconds': time.monotonic()-started, 'peak_cuda_allocated': torch.cuda.max_memory_allocated(),
                       'peak_cuda_reserved': torch.cuda.max_memory_reserved(), 'resources': old.prior.samples()}
                write(directory/f'completed-{i:03d}.json', row); rows.append(row); del x, y, loss
                if i % 40 == 0 or i == len(order):
                    value = self.loss(validation)
                    bad = bad+1 if value > baseline_loss*1.1 and value > best+.05 else 0
                    best = min(best, value); validations.append({'update': i, 'loss': value, 'consecutive_bad': bad})
                    assert bad < 2, 'VALIDATION_LOSS_DEGRADATION'
                if i % 10 == 0 or i == len(order): print(json.dumps({'phase': 'training', 'updates': i, 'total': len(order)}), flush=True)
            delta = sum((t.detach().cpu()-initial[k]).float().square().sum().item() for k, t in get_peft_model_state_dict(self.model).items())
            assert delta > 0
            adapter = directory/'adapter'; self.model.save_pretrained(adapter, safe_serialization=True, save_embedding_layers=False)
            from safetensors.torch import load_file
            tensors = load_file(adapter/'adapter_model.safetensors')
            assert all('lora_' in n and 'language_model' in n and torch.isfinite(t).all() for n, t in tensors.items())
            result = save('candidate_c/training_result.json', {'status': 'COMPLETE', 'updates': len(rows),
                'seconds': time.monotonic()-self.training_start, 'base_validation_loss': baseline_loss,
                'validation': validations, 'adapter_delta_squared': delta,
                'files': {p.name: old.prior.digest(p) for p in adapter.iterdir() if p.is_file()},
                'maximum_sequence_tokens': max(r['tokens'] for r in rows), 'rows': rows,
                'authority': s.AUTHORITY, 'human_verified': False, 'vision_projector_frozen': True}, 'training_id')
        except Exception as error:
            save('candidate_c/training_failure.json', {'error': type(error).__name__, 'code': str(error)[:120],
                 'completed_updates': len(rows), 'no_retry': True, 'adapter_saved': False}, 'failure_id')
            raise
        finally:
            self.training_start = None; del optimizer; gc.collect(); torch.cuda.empty_cache()
        return result


def review_messages(c):
    body = {'input': m.compact(c), 'proposed_target': c['target'], 'eligible_perspectives': c['candidates']}
    return [{'role': 'system', 'content': s.REVIEW_PROMPT},
            {'role': 'user', 'content': json.dumps(body, sort_keys=True, separators=(',', ':'))}]


def start():
    plan, dataset = check()
    write(AREA/'owned_execution_start.json', {'plan_id': plan['plan_id'], 'single_execution_no_retry': True})
    # Bind inherited I/O hooks only inside this new process. No historical file
    # or production human-review gate is patched or changed.
    prior_study.AREA = AREA; prior_study.reserve = reserve
    runtime = Runtime(plan); runtime.load(); runtime.selected_profile = 'improved_grammar'
    try:
        rows = []; runtime.use('base')
        for item in dataset['calibration']:
            c = {**item['case'], 'id': item['id']}
            record = runtime.call(c, 'review', 'improved_grammar', 'review_calibration',
                                  custom_messages=review_messages(c), choices=s.JUDGMENTS)
            actual = s.parse_judgment(record['parsed']) if record['parsed'] else None
            rows.append({'id': item['id'], 'expected': item['expected'], 'actual': actual, 'record_id': record['record_id']})
        calibration = save('calibration.json', {'rows': rows, **s.calibration_metrics(rows),
            'reviewer': 'OFFICIAL_MINISTRAL_BASE_NF4', 'prompt_id': fingerprint(s.REVIEW_PROMPT),
            'single_enum_no_reason_cross_product': True, 'no_human_approval': True}, 'calibration_id')
        reviews = {}
        # Calibrated semantic review is only needed for cases not covered by the
        # independently fixed explicit-rule oracle. Failed reviewers are never
        # used to auto-approve the dataset.
        if calibration['calibrated']:
            for c in dataset['cases']:
                if c['partition'] in ('train', 'development') and s.explicit_oracle(c) is None and not s.mechanical_errors(c):
                    record = runtime.call(c, 'review', 'improved_grammar', 'semantic_review',
                                          custom_messages=review_messages(c), choices=s.JUDGMENTS)
                    reviews[c['id']] = s.parse_judgment(record['parsed']) if record['parsed'] else 'UNRESOLVED'
        accepted, eligibility = s.qualified_training(dataset['cases'], reviews, calibration['calibrated'])
        save('eligibility.json', {**eligibility, 'calibration_id': calibration['calibration_id'],
             'semantic_review_results': reviews, 'approved_train_ids': [c['id'] for c in accepted],
             'case_class_counts': dict(Counter(c['target']['intent'] for c in accepted)),
             'pre_frozen_rule_fallback_used': not calibration['calibrated'],
             'original_human_review_path_unchanged': True}, 'eligibility_id')
        dev = [c for c in dataset['cases'] if c['partition'] == 'development']
        by = {}
        for c in dev:
            if s.disposition(c)['eligible']: by.setdefault(c['family'], c)
        validation = [(c, head) for c in by.values() for head in ('intent', 'answer_type')]
        assert validation
        arms = ['base', 'rejected']
        if eligibility['sufficient']:
            pairs = [(c, h) for c in accepted for h in ('intent', 'answer_type', 'perspective')
                     if h != 'perspective' or c['target']['perspective'] is not None and len(c['candidates']) >= 2]
            try:
                runtime.train_once(pairs, validation); arms.append('candidate_c')
            except (RuntimeError, AssertionError, MemoryError):
                # A failed single run is preserved and is never retried. It
                # cannot be represented as a completed comparison arm.
                pass
        save('finalists.json', {'arms': arms, 'dataset_id': dataset['dataset_id'],
             'test_predictions_not_seen': True, 'single_locked_final': True}, 'finalists_id')
        tests = dataset['new_provisional_tests']; results = {}
        for arm in arms:
            runtime.use(arm)
            result = runtime.evaluate(tests, 'improved_grammar', 'locked_final')
            results[arm] = save('final-'+arm+'.json', result, 'result_id')
        metrics = {a: v['metrics'] for a, v in results.items()}
        status = select(metrics['base'], metrics['candidate_c']) if 'candidate_c' in results else 'NOT_TRAINED'
        if status == 'PROMISING_EXPERIMENTAL_ADAPTER' and metrics['candidate_c']['false_refusals'] > metrics['rejected']['false_refusals']:
            status = 'EXPERIMENTAL_ADAPTER_REJECTED'
        chosen = 'candidate_c' if status == 'PROMISING_EXPERIMENTAL_ADAPTER' and metrics['candidate_c']['model_controls_safe'] == metrics['candidate_c']['controls'] else 'base'
        paired = {}
        for arm in arms[1:]:
            paired[arm] = {'improved': [b['id'] for a, b in zip(results['base']['rows'], results[arm]['rows']) if not a['joint_correct'] and b['joint_correct']],
                           'regressed': [b['id'] for a, b in zip(results['base']['rows'], results[arm]['rows']) if a['joint_correct'] and not b['joint_correct']]}
        save('summary.json', {'plan_id': plan['plan_id'], 'metrics': metrics, 'paired': paired,
             'new_adapter_status': status, 'preferred': chosen, 'all_defined_final_runs_finished': True,
             'inference_attempts': len(list((AREA/'budget').glob('attempt-*.json'))),
             'authority': s.AUTHORITY, 'human_approvals': 0, 'no_hidden_host_correction': True,
             'production_accepted': False, 'protected_64_and_24_accessed': False}, 'summary_id')
        save('telemetry.json', {'readings': runtime.telemetry, 'training_runs': int((AREA/'candidate_c').exists()),
             'new_adapter_complete': 'candidate_c' in arms, 'no_visual_training': True}, 'telemetry_id')
        print(json.dumps({'phase': 'COMPLETE', 'arms': arms, 'preferred': chosen, 'status': status, 'metrics': metrics}), flush=True)
    finally: runtime.stop.set()


if __name__ == '__main__': start()
