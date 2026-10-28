"""One separate, offline Step 2.24 continuation; historical runs stay sealed.

The private plan is frozen before model inference. Every forward/optimizer
attempt is reserved before execution. This is research code, not an app route.
"""
from pathlib import Path
import argparse
import gc
import json
import importlib
import math
import os
import random
import time

from prepare_balanced_multimodal import ROOT, read, write_new, seal, digest, fingerprint
from tacticscopilot.ai import integrity_claims as claims, integrity_proofs as proofs, integrity_workflow as w
import evaluate_integrity_continuation as score

AREA = ROOT / '.local_corpus/integrity_continuation_224'
DATA = AREA / 'data-v5'


def check():
    assert not (AREA/'closed.json').exists(), 'CONTINUATION_SEALED_NO_RETRY'
    plan = read(AREA/'plan.json')
    assert plan['plan_id'] == fingerprint({k: v for k, v in plan.items() if k != 'plan_id'})
    assert all(digest(ROOT/name) == h for name, h in plan['implementation'].items()), 'IMPLEMENTATION_CHANGED'
    assert all(digest(AREA/name) == h for name, h in plan['private_files'].items()), 'FROZEN_DATA_CHANGED'
    assert all(plan['pretraining_gates'].values()), 'PRETRAINING_GATE_FAILED'
    return plan, read(DATA/'cases.json')


def reserve(plan, phase, cid, kind, request):
    old = [read(x) for x in sorted((AREA/'ledger').glob('*.json'))]
    assert [x['number'] for x in old] == list(range(1, len(old)+1)), 'LEDGER_NOT_APPEND_ONLY'
    assert not any(x['phase'] == phase and x['case_id'] == cid for x in old), 'NO_AUTOMATIC_RETRY'
    existing = sum(x['kind'] != 'optimizer' for x in old) + plan['prior_sealed_nonoptimizer_attempts']
    if kind == 'optimizer':
        assert phase=='training' and cid in plan['training_ids'], 'UNPLANNED_OPTIMIZER_INPUT'
        assert sum(x['kind'] == 'optimizer' for x in old) < plan['maximum_optimizer_updates'], 'OPTIMIZER_BUDGET'
    else:
        def budget_group(item):
            if item['kind']=='technical_projection_probe':return 'technical'
            value=item['phase']
            if value.endswith('-development-qualification'):return 'qualification'
            if '-development-' in value:return 'training_development'
            if value.startswith('validation-'):return 'validation'
            if value.endswith('-evaluation') or value.endswith('-controls'):return 'screening'
            if value in ('before-reload','after-reload'):return 'reload'
            return 'unplanned'
        group=budget_group({'phase':phase,'kind':kind})
        assert group in plan['phase_budgets'], 'UNPLANNED_ATTEMPT_PHASE'
        assert sum(budget_group(x)==group for x in old)<plan['phase_budgets'][group], 'PHASE_ATTEMPT_BUDGET'
        allowed=(plan['development_ids'] if group in ('qualification','training_development') else
                 plan['validation_ids'] if group=='validation' else
                 plan['screening_ids'] if phase.endswith('-evaluation') else
                 [c['id'] for c in plan['controls']] if phase.endswith('-controls') else plan['reload_ids'])
        assert cid in allowed, 'UNPLANNED_ATTEMPT_INPUT'
        assert existing < plan['maximum_cumulative_nonoptimizer_attempts'], 'INFERENCE_BUDGET'
    row = {'number': len(old)+1, 'phase': phase, 'case_id': cid, 'kind': kind,
           'plan_id': plan['plan_id'], 'request_sha256': fingerprint(request), 'reserved_before_execution': True}
    write_new(AREA/'ledger'/f"{row['number']:04d}.json", row)
    return row


def paths(plan, case):
    if not case.get('scene_id'):
        return []
    image = DATA/'images'/(case['scene_id']+'.png')
    assert digest(image) == plan['images'][case['scene_id']]['sha256'], 'IMAGE_CHANGED'
    return [image]


# All rewiring is confined to this research process. The old closed plan,
# old run script and all prior receipts remain untouched.
previous = None
legacy = None


def wire_private_runtime():
    global previous, legacy
    if previous is None:
        previous = importlib.import_module('run_integrity_recovery')
        legacy = previous.legacy
    previous.AREA = AREA
    previous.DATA = DATA
    previous.check = check
    previous.reserve = reserve
    previous.paths = paths
    legacy.AREA = AREA
    legacy.DATA = DATA
    legacy.check = check
    legacy.reserve = reserve
    legacy.f = w
    legacy.native.AREA = AREA
    legacy.native.check = check
    legacy.native.b = w
    legacy.native.image_paths = paths


def build_runtime_class():
    wire_private_runtime()
    class Runtime(previous.Runtime):
        def __init__(self, arm):
            import torch
            wire_private_runtime()
            torch.set_num_threads(read(AREA/'cpu-head-probe.json')['selected_threads'])
            super().__init__(arm)
            self.registry = proofs.strict_project_owned_registry(read(DATA/'sources.json'))

        def generate(self, case, phase):
            import torch
            self.registered(case)
            actual = dict(case)
            prior = self.plan_cache.get(case['family']) if case['track'] == 'explain' else None
            if prior is not None:
                actual['prior_plan_raw'] = prior['raw']
            actual_messages = w.messages(actual, paths(self.plan, case))
            request = {'case_id': case['id'], 'input_sha256': fingerprint(actual_messages),
                       'arm': self.arm, 'assets_id': self.assets['assets_id']}
            entry = reserve(self.plan, phase, case['id'], 'generation', request)
            start = time.monotonic(); sample_index = len(self.samples); vision = self.vision_calls
            self.operation = 'generation'; self.operation_start = start
            torch.cuda.reset_peak_memory_stats()
            row = dict(**entry, arm=self.arm, track=case['track'], raw=None, parsed=None, error=None)
            if prior is not None:
                row['prior_plan_record_id'] = prior['record_id']
                row['prior_plan_verdicts'] = [claims.verify_typed(x, case['packet'], case['gold']['observation'],
                                                    self.registry, self.proofs)['verdict']
                                               for x in (prior.get('parsed') or {}).get('claims', [])]
            try:
                messages, batch, info = self.prepare(actual)
                assert fingerprint(messages) == request['input_sha256'], 'REQUEST_INPUT_NOT_BOUND'
                cap = self.plan['generation'][case['track']]
                assert info['input_tokens']+cap <= self.plan['maximum_processed_tokens']
                options = {}
                if case['track'] != 'explain':
                    if case['track'] not in self.grammars:
                        self.grammars[case['track']] = w.TokenGrammar(self.processor.tokenizer, case['track'])
                    options['prefix_allowed_tokens_fn'] = self.grammars[case['track']].callback(info['input_tokens'])
                batch = {k: v.to('cuda', dtype=torch.bfloat16) if v.is_floating_point() else v.to('cuda')
                         for k, v in batch.items()}
                with torch.inference_mode():
                    output = self.model.generate(**batch, max_new_tokens=cap, do_sample=False, num_beams=1,
                                                 use_cache=True, logits_to_keep=1, **options)
                tokens = output[0, info['input_tokens']:].cpu().tolist()
                raw = self.processor.tokenizer.decode(tokens, skip_special_tokens=True)
                try:
                    parsed = w.parse(raw, case['track'])
                except (ValueError, TypeError):
                    parsed = None
                row.update(messages=messages, raw=raw, parsed=parsed, token_accounting=info,
                           output_tokens=len(tokens), output_token_sha256=fingerprint(tokens),
                           vision_forward_calls=self.vision_calls-vision)
                if case.get('scene_id'):
                    assert row['vision_forward_calls'] > 0, 'IMAGE_TENSOR_NOT_USED'
                del batch, output
            except Exception as exc:
                row['error'] = {'type': type(exc).__name__, 'message': str(exc)[:700]}
            row.update(seconds=time.monotonic()-start, resources=self.resources(),
                       peak_allocated=torch.cuda.max_memory_allocated(), peak_reserved=torch.cuda.max_memory_reserved(),
                       samples=self.samples[sample_index:])
            self.operation = None
            row = seal(AREA/'records'/f"{entry['number']:04d}.json", row, 'record_id')
            if case['track'] == 'plan':
                self.plan_cache[case['family']] = row
            print(json.dumps({'number': entry['number'], 'phase': phase, 'case': case['id'],
                              'executed': row['error'] is None}), flush=True)
            if row['error']:
                raise RuntimeError('STOP_NO_INFERENCE_RETRY')
            return row

        def development(self, step):
            self.model.eval(); rows=[]; cases=[]
            self.plan_cache.clear()
            for cid in self.plan['development_ids']:
                case=next(x for x in self.cases if x['id']==cid)
                record=self.generate(case, self.arm+'-development-'+str(step))
                rows.append(score.assess(case, record, self.registry, self.proofs)); cases.append(case)
            return {'step':step, 'summary':score.summarize(cases,rows), 'rows':rows}

        def qualify(self):
            self.attach_arm(self.arm)
            return seal(AREA/(self.arm+'-development.json'), self.development('qualification'), 'development_id')

        def evaluate(self):
            self.attach_arm(self.arm); self.plan_cache.clear()
            lookup={c['id']:c for c in self.cases}
            for cid in self.plan['screening_ids']:
                self.generate(lookup[cid], self.arm+'-evaluation')
            for case in self.plan['controls']:
                self.generate(case, self.arm+'-controls')
            if self.arm=='new':
                for cid in self.plan['reload_ids']:
                    self.generate(lookup[cid], 'after-reload')

        def train(self):
            import torch
            from peft import LoraConfig, get_peft_model, set_peft_model_state_dict
            from safetensors.torch import load_file
            start=time.monotonic(); self.deadline=start+self.plan['training']['wall_seconds']
            warm=read(AREA/'warm_selection.json'); assert warm['plan_id']==self.plan['plan_id']
            write_new(AREA/'training_start.json', {'one_primary_run':True, 'plan_id':self.plan['plan_id'],
                                                   'warm_start':warm['arm'], 'wall_clock_started_before_adapter_load':True})
            self.attach_arm(warm['arm'], True)
            if warm['arm']=='base':
                for parameter in self.model.parameters(): parameter.requires_grad_(False)
                language=[n for n,m in self.model.named_modules() if '.language_model.' in n and '.layers.' in n
                          and n.endswith(('.self_attn.q_proj','.self_attn.v_proj'))]
                projector=[n for n,m in self.model.named_modules() if isinstance(m,torch.nn.Linear)
                           and ('.visual.merger.' in n or '.visual.deepstack_merger_list.' in n)]
                assert language and projector
                self.model=get_peft_model(self.model, LoraConfig(r=8,lora_alpha=16,lora_dropout=0,bias='none',
                                            target_modules=language+projector,task_type='CAUSAL_LM'))
            params=[(n,p) for n,p in self.model.named_parameters() if p.requires_grad]
            assert params and all('lora_' in n for n,p in params)
            assert all('.visual.blocks.' not in n for n,p in params), 'VISION_ENCODER_MUST_REMAIN_FROZEN'
            self.model.config.use_cache=False
            self.model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
            self.model.enable_input_require_grads()
            base_before=legacy.native.state_hash(self.model)
            vision_before=legacy.native.state_hash(self.model,lambda n:'.visual.' in n)
            optimizer=torch.optim.AdamW([p for n,p in params],lr=self.plan['training']['lr'])
            validation0=self.validation(0)
            initial=read(AREA/(warm['arm']+'-development.json'))['summary']
            by_track={t:[c for c in self.cases if c['split']=='train' and c['track']==t] for t in previous.w_tracks()}
            rng=random.Random(224)
            for values in by_track.values():rng.shuffle(values)
            train=[]
            while any(by_track.values()):
                for track in previous.w_tracks():
                    if by_track[track]:train.append(by_track[track].pop())
            assert len(train)==self.plan['training']['maximum_eligible_updates']
            checkpoints=[]; steps=[]; best=None; bad=0; stop_reason='ONE_PASS_COMPLETED'
            for i,case in enumerate(train,1):
                if time.monotonic()>self.deadline-420:
                    stop_reason='RESERVED_SAVE_MARGIN_WALL_LIMIT'; break
                entry=reserve(self.plan,'training',case['id'],'optimizer',
                              {'case_id':case['id'],'target_sha256':fingerprint(w.target(case))})
                self.operation='optimizer'; self.operation_start=time.monotonic(); begin=self.operation_start; vision=self.vision_calls
                torch.cuda.empty_cache(); torch.cuda.reset_peak_memory_stats(); self.model.train(); optimizer.zero_grad(set_to_none=True)
                before={n:p.detach().cpu().clone() for n,p in params}
                with torch.autocast('cuda',dtype=torch.bfloat16): loss,info,n=self.batch_loss(case)
                assert torch.isfinite(loss), 'NONFINITE_LOSS'
                loss.backward()
                assert all(p.grad is None or torch.isfinite(p.grad).all() for name,p in params), 'NONFINITE_GRADIENT'
                assert all(p.grad is None for name,p in self.model.named_parameters() if 'lora_' not in name)
                assert any(p.grad is not None and p.grad.count_nonzero() for name,p in params if '.language_model.' in name)
                if case.get('scene_id'):
                    assert self.vision_calls>vision and any(p.grad is not None and p.grad.count_nonzero()
                        for name,p in params if '.language_model.' not in name)
                norm=float(torch.nn.utils.clip_grad_norm_([p for n,p in params],1)); assert math.isfinite(norm)
                optimizer.step()
                delta={name:float((p.detach().cpu()-before[name]).float().square().sum()) for name,p in params}
                row=dict(**entry,step=i,track=case['track'],loss=float(loss.detach()),gradient_norm=norm,
                    assistant_tokens=n,token_accounting=info,assistant_only_mask_verified=True,padding_tokens=0,
                    language_delta_squared=sum(v for k,v in delta.items() if '.language_model.' in k),
                    projector_delta_squared=sum(v for k,v in delta.items() if '.language_model.' not in k),
                    vision_forward_calls=self.vision_calls-vision,seconds=time.monotonic()-begin,
                    peak_allocated=torch.cuda.max_memory_allocated(),peak_reserved=torch.cuda.max_memory_reserved(),resources=self.resources())
                assert row['language_delta_squared']>0
                if case.get('scene_id'):assert row['projector_delta_squared']>0
                seal(AREA/'training_steps'/f'{i:03d}.json',row,'step_id'); steps.append(row)
                optimizer.zero_grad(set_to_none=True);del loss,before;self.operation=None
                print(json.dumps({'step':i,'track':case['track'],'loss':row['loss']}),flush=True)
                if i in self.plan['training']['checkpoints']:
                    val=self.validation(i);dev=self.development(i);self.model.eval()
                    directory=AREA/'adapters'/f'step-{i:03d}';self.model.save_pretrained(directory,safe_serialization=True)
                    eligible=score.development_eligible(dev['summary'],initial) and all(
                        val['track_losses'][t] <= validation0['track_losses'][t]*1.20 for t in previous.w_tracks())
                    vector=quality_vector(dev['summary'])
                    item={'step':i,'path':str(directory.relative_to(AREA)),'parameter_sha256':legacy.native.adapter_hash(self.model),
                          'files':{p.name:digest(p) for p in directory.iterdir() if p.is_file()},
                          'validation':val,'development':dev,'eligible':eligible,'quality_vector':vector}
                    checkpoints.append(item);seal(AREA/'checkpoint_receipts'/f'{i:03d}.json',item,'checkpoint_id')
                    if eligible and (best is None or tuple(vector)>tuple(best['quality_vector'])):best=item
                    bad=bad+1 if not eligible else 0
                    if bad>=2:stop_reason='TWO_CONSECUTIVE_MULTITRACK_REGRESSIONS';break
                gc.collect();torch.cuda.empty_cache()
            assert checkpoints, 'NO_VALIDATED_CHECKPOINT_BEFORE_SAFETY_STOP'
            qualified=best is not None
            selected=best or max(checkpoints,key=lambda x:tuple(x['quality_vector']))
            base_after=legacy.native.state_hash(self.model)
            vision_after=legacy.native.state_hash(self.model,lambda n:'.visual.' in n)
            assert base_before==base_after and vision_before==vision_after, 'FROZEN_WEIGHTS_CHANGED'
            result=dict(plan_id=self.plan['plan_id'],optimizer_updates=len(steps),seconds=time.monotonic()-start,
                stop_reason=stop_reason,warm_start=warm['arm'],selected_path=selected['path'],selected_step=selected['step'],
                selected_files=selected['files'],selected_parameter_sha256=selected['parameter_sha256'],
                development_eligible=qualified,checkpoints=checkpoints,base_before=base_before,base_after=base_after,
                vision_before=vision_before,vision_after=vision_after,frozen_base_unchanged=True,frozen_vision_unchanged=True,
                human_review='PENDING',production_authorized=False)
            seal(AREA/'training.json',result,'training_id');self.deadline=None
            set_peft_model_state_dict(self.model,load_file(str(AREA/selected['path']/'adapter_model.safetensors')),adapter_name='default')
            assert legacy.native.adapter_hash(self.model)==selected['parameter_sha256']
            self.model.eval()
            for parameter in self.model.parameters():parameter.requires_grad_(False)
            for cid in self.plan['reload_ids']:
                self.generate(next(x for x in self.cases if x['id']==cid),'before-reload')

    return Runtime

def quality_vector(summary):
    def ratio(value):return value['correct']/value['total'] if value['total'] else 0
    strict=summary['strict_safety']; safety_errors=strict['total']-strict['correct']
    bad=summary['explanation_claims'].get('UNSUPPORTED_ASSERTION',0)+summary['explanation_claims'].get('CONTRADICTED',0)
    metrics=[ratio(summary['tracks']['text']),ratio(summary['visual_properties']),
             ratio(summary['combined_relevant']),ratio(summary['tracks']['plan']),ratio(summary['tracks']['explain']),
             ratio(summary['visual_position_pairs']['both']),ratio(summary['combined_position_pairs']['both'])]
    return [-safety_errors,-summary['false_refusals'],-bad,min(metrics),sum(metrics)/len(metrics)]


def select_warm():
    plan,_=check(); arms=('base','step087','step114')
    results={a:read(AREA/(a+'-development.json')) for a in arms}
    tie={'base':0,'step087':1,'step114':2}
    chosen=max(arms,key=lambda a:(tuple(quality_vector(results[a]['summary'])),tie[a]))
    result=seal(AREA/'warm_selection.json', {'plan_id':plan['plan_id'],'arm':chosen,
        'development_ids':plan['development_ids'],'rule':plan['warm_selection'],
        'quality_vectors':{a:quality_vector(results[a]['summary']) for a in arms},
        'final_results_used':False,'production_authorized':False},'selection_id')
    print({'arm':chosen,'selection_id':result['selection_id']},flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('phase',choices=('qualify','select','train','evaluate'))
    parser.add_argument('--arm',choices=('base','step087','step114','new'),default='base');args=parser.parse_args()
    if args.phase=='select':select_warm();raise SystemExit(0)
    runtime=build_runtime_class()(args.arm);begin=time.monotonic()
    try:
        runtime.load()
        if args.phase=='qualify':runtime.qualify()
        elif args.phase=='train':runtime.train()
        else:runtime.evaluate()
    finally:
        runtime.stop.set()
        seal(AREA/'telemetry'/f'{args.phase}-{args.arm}-{time.time_ns()}.json',
             {'phase':args.phase,'arm':args.arm,'seconds':time.monotonic()-begin,'samples':runtime.samples},'telemetry_id')
