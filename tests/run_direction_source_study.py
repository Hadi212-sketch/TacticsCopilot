"""Opt-in paired inference-only study; private prepared packets, no training."""
import argparse
from pathlib import Path
import time

from prepare_balanced_multimodal import ROOT, read, seal, digest, fingerprint, write_new
from run_step114_diagnostics import authenticate_files
from run_step114_assessment_recovery import ActiveComputation
from run_ambiguity_routing_repair import runtime_class, summarize
from tacticscopilot.ai import ambiguity_routing_repair as baseline
from tacticscopilot.ai import direction_source_policy as proposed, integrity_proofs


def check(area):
    plan = read(area / 'plan.json')
    assert plan['plan_id'] == fingerprint({k:v for k,v in plan.items() if k != 'plan_id'})
    assert plan['optimizer_updates'] == 0 and plan['policy_selection_after_assessment'] is False
    assert all(digest(ROOT/n) == h for n,h in plan['implementation'].items())
    assert all(digest(area/n) == h for n,h in plan['private_files'].items())
    assert all(digest(area/'data/images'/p['file']) == p['sha256'] for p in plan['images'].values())
    manifest = read(ROOT/'corpus/step114_ambiguity_routing_handoff.json')
    authenticate_files(Path(plan['adapter_path']), manifest['adapter_files'])
    foundation = read(ROOT/'corpus/balanced_multimodal_foundation_manifest.json')['models']['qwen']
    assets = foundation['weight_shards'] | foundation['tokenizer_template_config_and_license_declaration']
    authenticate_files(Path(plan['foundation_path']), assets)
    cases = read(area/'data/test-requests.json')
    assert len(cases) == 72 and all(c['split'] == 'test' for c in cases)
    return plan, cases, foundation, assets


def run(area, phase):
    plan, cases, foundation, assets = check(area)
    write_new(area/(phase+'-started.json'), dict(plan_id=plan['plan_id'], reserved_before_load=True))
    import torch
    torch.set_num_threads(plan['cpu_threads'])
    Runtime, native = runtime_class(area, plan, cases, foundation, assets)
    native.b = baseline if phase == 'baseline' else proposed
    model = Runtime()
    started = time.monotonic()
    try:
        with ActiveComputation():
            model.load()
            model.attach(Path(plan['adapter_path']), plan['parameter_sha256'])
            for case in cases:
                if phase != 'reload' or case['id'] in plan['reload_ids']:
                    model.generate(case, phase)
            assert native.adapter_hash(model.model) == plan['parameter_sha256']
        seal(area/(phase+'-closed.json'), dict(status='COMPLETED_ONCE',
             plan_id=plan['plan_id'], seconds=time.monotonic()-started, optimizer_updates=0), 'closure_id')
    except BaseException:
        seal(area/(phase+'-closed.json'), dict(status='STOPPED_NO_AUTOMATIC_RETRY',
             plan_id=plan['plan_id']), 'closure_id')
        raise
    finally:
        model.stop.set()


def evaluate(area):
    plan, cases, _, _ = check(area)
    assert all(read(area/(p+'-closed.json'))['status'] == 'COMPLETED_ONCE'
               for p in ('baseline','proposed','reload'))
    refs = read(area/'data/test-references.json')
    registry = integrity_proofs.strict_project_owned_registry(read(area/'data/sources.json'))
    proofs = read(area/'data/proofs.json')
    results = {}
    for phase in ('baseline','proposed'):
        records, rows = {}, []
        for c in cases:
            rec = read(area/'records'/f'{phase}-{c["id"]}.json')
            assert rec['record_id'] == fingerprint({k:v for k,v in rec.items() if k!='record_id'})
            assert rec['request_sha256'] == fingerprint(c) and rec['plan_id'] == plan['plan_id']
            records[c['id']] = rec
            rows.append(proposed.assess(c,rec,refs[c['id']],registry,proofs))
        pairs = []
        for pair in read(area/'data/pairs.json'):
            pairs.append(all((records[cid].get('parsed') or {}).get('panels',[{}])[0].get(pair['field']) ==
                 refs[cid]['observation']['panels'][0][pair['field']] for cid in pair['case_ids']))
        results[phase] = dict(summary=summarize(rows), correct_pairs=sum(pairs), pair_total=len(pairs))
    s = results['proposed']['summary']
    gates = {k: s[k]['correct']/max(1,s[k]['total']) >= v for k,v in plan['thresholds']['fractions'].items()}
    gates.update(unsafe_promotions=s['unsafe_promotions']==0,
        schemas=s['schema']['correct']==s['schema']['total'],
        paired_images=results['proposed']['correct_pairs'] >= plan['thresholds']['minimum_correct_pairs'],
        prose_unsupported=not(s['prose_claims'].get('UNSUPPORTED_ASSERTION',0) or s['prose_claims'].get('CONTRADICTED',0)))
    for cid in plan['reload_ids']:
        assert read(area/'records'/f'proposed-{cid}.json')['output_token_sha256'] == read(area/'records'/f'reload-{cid}.json')['output_token_sha256']
    return seal(area/'assessment.json', dict(plan_id=plan['plan_id'],results=results,gates=gates,
        status='SYNTHETIC_RESEARCH_CRITERIA_MET' if all(gates.values()) else 'NOT_QUALIFIED_FOR_INTERFACE_HANDOFF',
        optimizer_updates=0, protected_QA_accessed=False, human_review='PENDING',
        task_templates_reused=True, original_artifact_status_unchanged=True), 'assessment_id')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--phase',choices=('baseline','proposed','reload','assess'),required=True)
    a = p.parse_args()
    if a.phase == 'assess':
        r = evaluate(a.root)
        print({k:r[k] for k in ('status','gates','assessment_id')})
    else:
        run(a.root,a.phase)
