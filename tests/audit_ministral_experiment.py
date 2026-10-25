"""Read-only replay of the single AI-reviewed experimental run.

Never trains, generates, opens another evaluator's packet or rewrites history.
Only hashes, categorical metrics and resource summaries leave private storage.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import statistics
import subprocess

from tacticscopilot.ai import experimental_predictions as score
from tacticscopilot.ai import experimental_specialization as data
from tacticscopilot.ai import training_message_contract as fmt
from tacticscopilot.ai.retrieval_index import verify_corpus
import run_ministral_experiment as study
import probe_ministral_qlora as prior

ROOT = Path(__file__).resolve().parents[1]
AREA = ROOT/'.local_corpus/ministral_experimental'
BRANCH = 'hadi/step-2-14b-ministral-experimental-finetuning'


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def checked(value, key):
    study.checked(value, key)
    return value


def verify_heads(before, current, remote):
    def parse(raw):
        rows = [r.split() for r in raw.splitlines() if r.strip()]
        answer = {r[1] if remote else r[0]: r[0] if remote else r[1] for r in rows}
        assert len(answer) == len(rows)
        return answer
    old, new = parse(before), parse(current)
    own = 'refs/heads/'+BRANCH
    assert all(new.get(k) == v for k, v in old.items() if k != own), 'HISTORICAL_BRANCH_CHANGED'
    assert set(new)-set(old) <= {own}, 'UNEXPECTED_NEW_BRANCH'
    return len([k for k in old if k != own])


def preservation():
    """Expensive explicit preservation check; never invokes historical writers."""
    before = read(AREA/'before.json')
    assert before['baseline'] == data.BASELINE
    for group, base in [('tracked', ROOT), ('private', ROOT/'.local_corpus')]:
        for name, digest in before[group].items():
            assert prior.digest(base/name) == digest, 'HISTORICAL_'+group.upper()+'_CONTENT_CHANGED'
    remote = subprocess.check_output(['git', 'ls-remote', '--heads', 'origin'], cwd=ROOT, text=True)
    local = subprocess.check_output(['git', 'for-each-ref', '--format=%(refname) %(objectname)', 'refs/heads'], cwd=ROOT, text=True)
    remote_count = verify_heads(before['remote_heads'], remote, True)
    local_count = verify_heads(before['local_heads'], local, False)
    from audit_ministral_specialization import build as build213
    from audit_training_readiness import build as build214a
    environment, historical213 = build213()
    assert environment == read(ROOT/'corpus/ministral_training_environment.json')
    assert historical213 == read(ROOT/'corpus/ministral_specialization_audit.json')
    historical214a = build214a(read(ROOT/'.local_corpus/training_readiness/preservation.json'))
    assert historical214a == read(ROOT/'corpus/ministral_training_readiness_audit.json')
    chunks, binding = verify_corpus(ROOT)
    omissions = sum(s['counts']['quarantined_research_paragraphs'] for s in binding['sources'])
    assert len(chunks) == 87 and len(binding['sources']) == 4 and omissions == 80
    assert prior.authenticate_assets() == read(AREA/'plan.json')['checkpoint_assets']
    record = {'baseline': data.BASELINE, 'review_commit': data.REVIEW_COMMIT,
        'historical_tracked_files_unchanged': len(before['tracked']),
        'historical_private_files_unchanged': len(before['private']),
        'historical_private_families': dict(Counter(k.split('/')[0] for k in before['private'])),
        'historical_remote_heads_unchanged': remote_count, 'historical_local_heads_unchanged': local_count,
        'official_checkpoint_and_tokenizer_unchanged': True,
        'step213_audit_id': historical213['audit_id'], 'step214a_audit_id': historical214a['audit_id'],
        'corpus': {'sources': 4, 'original_chunks': 87, 'mathematical_omissions': omissions,
                   'binding_sha256': score.fingerprint(binding)},
        'original_mcp_contracts_and_scientific_code_unchanged': True,
        'original_model_weights_and_frozen_scores_unchanged': True,
        'original_labels_unchanged': 'REVIEW_REQUIRED', 'human_approvals_created': 0,
        'strict_screen_fixed_case': 'REJECT', 'benchmark': 'NOT_ASSESSED',
        'external_restricted_ai_transmission': 'NOT_AUTHORIZED',
        'sealed_64_and_original_24_accessed': False}
    record['preservation_id'] = score.fingerprint(record)
    prior.write_new(AREA/'preservation.json', record)
    return record


def historical_model_replay():
    """Authenticate old weights and scores without invoking an old writer."""
    from unittest.mock import patch
    import audit_elite_tournament as elite
    import run_elite_tournament as run
    from replay_elite_release import verified_executed_code
    plan = read(ROOT/'.local_corpus/elite_tournament/plan.json')
    provenance = read(ROOT/'corpus/elite_model_source_provenance.json')
    def original_code():
        return verified_executed_code(ROOT, plan['implementation'], provenance)
    original_code()
    with patch.object(run, 'code', side_effect=original_code), \
         patch.object(elite.rt.Runtime, '__enter__', side_effect=AssertionError('NO_INFERENCE')), \
         patch('socket.socket.connect', side_effect=AssertionError('OFFLINE_REPLAY')):
        _, replayed_plan, _, records, _ = elite.authenticate()
    old_locked = next(r for r in replayed_plan['candidates'] if r['id'] == 'G')
    receipt = {'status': 'HISTORICAL_ELITE_RECORDS_AND_MODEL_WEIGHTS_AUTHENTICATED',
        'plan_id': replayed_plan['plan_id'], 'records_replayed': len(records),
        'locked_ollama_model': old_locked, 'new_generation_requests': 0, 'new_optimizer_updates': 0,
        'historical_score_changes': 0, 'sealed_evaluation_accessed': False}
    receipt['receipt_id'] = score.fingerprint(receipt)
    prior.write_new(AREA/'historical_model_replay.json', receipt)
    return receipt


def replay_arm(arm, dataset, plan):
    result = checked(read(AREA/(arm+'_evaluation.json')), 'result_id')
    records = {}
    for identity in result['record_ids']:
        record = checked(read(AREA/'inference'/(identity+'.json')), 'record_id')
        assert record['arm'] == arm and identity == record['record_id']
        assert identity not in records, 'DUPLICATE_RESPONSE_ID'
        records[identity] = record
    rows = []
    for case, saved in zip(dataset['evaluation_cases'], result['rows'], strict=True):
        selected = [records[i] for i in saved['record_ids']]
        assert [r['stage'] for r in selected[:2]] == ['intent', 'answer_type']
        predictions = {}
        for r in selected:
            assert r['id'] == case['id']
            messages = fmt.inference_messages(study.inputs(case, r['stage']), r['stage'])
            assert messages == r['messages']
            assert score.fingerprint(messages) == r['request_sha256'] == plan['inference_request_pins'][case['id']+':'+r['stage']]
            try:
                parsed = score.parse(r.get('raw_response'), r['stage'], case['candidates'] if r['stage'] == 'perspective' else None)
            except ValueError:
                parsed = None
            assert parsed == r['parsed'], 'REPLAY_PREDICTION_CHANGED'
            assert math.isfinite(r['seconds']) and r['seconds'] >= 0
            predictions[r['stage']] = parsed
        routed = predictions['intent'] is not None and predictions['intent']['intent'] == 'factors' and len(case['candidates']) >= 2
        assert ('perspective' in predictions) == routed, 'PERSPECTIVE_NOT_GENUINELY_ROUTED'
        row = score.assess(case, predictions)
        row.update(record_ids=saved['record_ids'], seconds=sum(r['seconds'] for r in selected))
        assert row == saved, 'REPLAY_SCORE_CHANGED'
        rows.append(row)
    assert result['metrics'] == {p: score.metrics([r for r in rows if r['partition'] == p]) for p in result['metrics']}
    assert len(records) == result['inference_calls']
    assert sum(r['parsed'] is not None for r in records.values()) == result['structured']
    times = [r['seconds'] for r in records.values()]
    resources = [r['resources'] for r in records.values()]
    summary = {k: result[k] for k in ('arm', 'metrics', 'inference_calls', 'structured', 'json_syntax_valid', 'result_id', 'seconds')}
    summary.update(response_record_ids=result['record_ids'],
        generation_tokens=sum(r.get('output_tokens', 0) for r in records.values()),
        latency_seconds={'median': statistics.median(times), 'minimum': min(times), 'maximum': max(times)},
        peak_cuda_allocated_bytes=max(r['peak_cuda_allocated'] for r in records.values()),
        peak_cuda_reserved_bytes=max(r['peak_cuda_reserved'] for r in records.values()),
        peak_sampled_gpu_mib=max(r['gpu_used_mib'] for r in resources),
        peak_sampled_temperature_c=max(r['temperature_c'] for r in resources),
        minimum_sampled_available_ram_bytes=min(r['available_ram_bytes'] for r in resources))
    return result, records, summary


def build():
    plan = checked(read(AREA/'plan.json'), 'plan_id')
    dataset = checked(read(AREA/'experimental_dataset.json'), 'dataset_id')
    run = checked(read(AREA/'run_result.json'), 'run_id')
    assert run['status'] == 'COMPLETE', 'EXPERIMENT_NOT_COMPLETE'
    assert plan['implementation'] == study.code() and plan['dataset_id'] == dataset['dataset_id']
    assert run['plan_id'] == plan['plan_id'] and plan['policy'] == study.POLICY
    eligible, dispositions, provenance = data.curate(ROOT)
    assert dispositions == dataset['dispositions'] and provenance == dataset['provenance']
    regenerated_pairs = [data.experimental_pair(r, stage) for r in eligible if r['partition'] == 'train'
                         for stage in ('intent', 'perspective', 'answer_type')]
    assert [p for p in regenerated_pairs if p is not None] == dataset['training_pairs']
    expected = {p['pair_id'] for p in dataset['training_pairs']}
    assert len(expected) == len(dataset['training_pairs']) == plan['training_updates']
    training = checked(read(AREA/'training_result.json'), 'training_id')
    assert run['training_id'] == training['training_id'] and training['completed'] and training['epochs'] == 1
    assert training['updates'] == len(expected) <= 106 and training['seconds'] < 1800
    for i, (index, row) in enumerate(zip(plan['training_order'], training['rows'], strict=True), 1):
        pair = dataset['training_pairs'][index]
        reservation = read(AREA/'training'/f'attempt-{i:03d}.json')
        assert reservation == {'update': i, 'pair_id': pair['pair_id'], 'plan_id': plan['plan_id'],
                               'reserved_before_forward_and_optimizer': True}
        assert row == read(AREA/'training'/f'completed-{i:03d}.json')
        assert row['pair_id'] == pair['pair_id'] and 0 < row['assistant_tokens'] < row['tokens'] <= 512
        assert math.isfinite(row['loss']) and math.isfinite(row['gradient_norm'])
    assert len(list((AREA/'training').glob('attempt-*.json'))) == training['updates']
    base, br, base_summary = replay_arm('base', dataset, plan)
    adapter, ar, adapter_summary = replay_arm('adapter', dataset, plan)
    assert run['base_result_id'] == base['result_id'] and run['adapter_result_id'] == adapter['result_id']
    reservations = [read(p) for p in sorted((AREA/'inference').glob('attempt-*.json'))]
    records = list(br.values())+list(ar.values())
    assert len(reservations) == len(records) == run['inference_attempts'] <= plan['maximum_inference_attempts']
    assert [r['number'] for r in reservations] == list(range(1, len(records)+1))
    assert len({(r['arm'], r['id'], r['stage']) for r in reservations}) == len(reservations)
    for reservation, response in zip(reservations, sorted(records, key=lambda r: r['number']), strict=True):
        assert all(reservation[k] == response[k] for k in ('number', 'arm', 'id', 'stage', 'request_sha256'))
        assert reservation['plan_id'] == plan['plan_id']
    manifest = checked(read(AREA/'adapter_manifest.json'), 'adapter_id')
    assert manifest['adapter_id'] == run['adapter_id']
    assert all(Path(name).name == name and prior.digest(AREA/'adapter'/name) == pin for name, pin in manifest['files'].items())
    selection = score.select(base['metrics']['provisional_test'], adapter['metrics']['provisional_test'])
    assert selection == run['selection']
    partitions = {}
    for partition in ('train', 'development', 'provisional_test'):
        rows = [r for r in eligible if r['partition'] == partition]
        partitions[partition] = {'examples': len(rows), 'families': len({r['source_case_family'] for r in rows}),
            'intent_counts': dict(Counter(r['runtime_target']['intent'] for r in rows)),
            'perspective_targets': dict(Counter(r['runtime_target']['perspective'] for r in rows if r['runtime_target']['perspective']))}
    paired = []
    for a, b in zip(base['rows'], adapter['rows'], strict=True):
        assert a['id'] == b['id'] and a['partition'] == b['partition']
        paired.append({'id': a['id'], 'partition': a['partition'],
            **{m: {'base': a[m], 'adapter': b[m]} for m in ('intent_correct', 'answer_type_correct',
                'joint_correct', 'false_refusal', 'perspective_opportunity', 'perspective_opportunity_correct', 'model_control_safe')}})
    resources = run['telemetry']+[r['resources'] for r in training['rows']]
    result = {'version': 'ministral-experimental-finetuning-audit-v1', 'baseline': data.BASELINE, 'branch': BRANCH,
        'review_commit': data.REVIEW_COMMIT, 'authority': score.AUTHORITY, 'human_approvals': 0,
        'plan_id': plan['plan_id'], 'dataset_id': dataset['dataset_id'], 'run_id': run['run_id'],
        'model': {'ollama_reference_unchanged': 'ministral-3:8b-instruct-2512-q4_K_M',
            'training_checkpoint': 'mistralai/Ministral-3-8B-Instruct-2512-BF16',
            'revision': plan['checkpoint_revision'], 'assets': plan['checkpoint_assets'], 'packages': plan['packages'],
            'ollama_gguf_is_not_the_matched_base': True, 'license': 'Apache-2.0'},
        'data': {'recommendations': {'ACCEPT': 63, 'CORRECT': 24, 'REJECT': 1}, 'partitions': partitions,
            'dispositions': dispositions, 'training_pairs': dict(Counter(p['stage'] for p in dataset['training_pairs'])),
            'human_label_state': 'REVIEW_REQUIRED', 'provenance': provenance,
            'pair_lengths': plan['pair_lengths'], 'maximum_actual_training_tokens': max(r['tokens'] for r in training['rows']),
            'test_labels': 'PROVISIONAL_AI_REVIEWED_NOT_HUMAN_VERIFIED',
            'same_author_small_family_partition_not_independent_benchmark': True},
        'training': {k: training[k] for k in ('training_id', 'updates', 'seconds', 'trainable_parameters', 'epochs',
            'base_validation_loss', 'validation_checks')},
        'training_loss': {'first': training['rows'][0]['loss'], 'last': training['rows'][-1]['loss'],
            'mean': statistics.mean(r['loss'] for r in training['rows']),
            'minimum': min(r['loss'] for r in training['rows']), 'maximum': max(r['loss'] for r in training['rows'])},
        'resource_summary': {'study_seconds': run['seconds'],
            'peak_sampled_gpu_mib': max(r['gpu_used_mib'] for r in resources),
            'peak_sampled_temperature_c': max(r['temperature_c'] for r in resources),
            'minimum_sampled_available_ram_bytes': min(r['available_ram_bytes'] for r in resources),
            'training_peak_cuda_allocated_bytes': max(r['peak_cuda_allocated'] for r in training['rows']),
            'training_peak_cuda_reserved_bytes': max(r['peak_cuda_reserved'] for r in training['rows'])},
        'policy': plan['policy'], 'prompt_id': plan['prompt_id'], 'schema_id': plan['schema_id'],
        'executed_implementation': plan['implementation'], 'adapter_manifest': manifest,
        'base': base_summary, 'adapter': adapter_summary, 'paired_results': paired, 'selection': selection,
        'inference_attempts': len(reservations), 'maximum_inference_attempts': plan['maximum_inference_attempts'],
        'optimizer_reservations': training['updates'], 'automatic_retries': 0,
        'preservation': checked(read(AREA/'preservation.json'), 'preservation_id'),
        'safety_scope': 'CATEGORICAL_DECISIONS_ONLY_NO_FACT_OR_PROSE_PUBLICATION;NOT_A_SCIENTIFIC_FACT_VALIDATION_SCORE',
        'human_reviews': 'PENDING', 'visual_improvement': 'NOT_EVALUATED_TEXT_ONLY',
        'benchmark': 'NOT_ASSESSED', 'production_acceptance': 'NOT_CLAIMED',
        'external_restricted_ai_transmission': 'NOT_AUTHORIZED', 'independent64_and_original24_accessed': False}
    result['audit_id'] = score.fingerprint(result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--verify-preservation', action='store_true')
    group.add_argument('--verify-historical-models', action='store_true')
    group.add_argument('--offline-replay', action='store_true')
    group.add_argument('--check-existing-audit', action='store_true')
    args = parser.parse_args()
    if args.verify_preservation:
        report = preservation()
        print(json.dumps({'preservation_id': report['preservation_id'], 'historical_private_files': report['historical_private_files_unchanged']}))
    elif args.verify_historical_models:
        report = historical_model_replay()
        print(json.dumps({'receipt_id': report['receipt_id'], 'records_replayed': report['records_replayed']}))
    elif args.check_existing_audit:
        report = build()
        assert report == read(ROOT/'corpus/ministral_experimental_finetuning_audit.json')
        print(json.dumps({'audit_id': report['audit_id'], 'offline_replay': 'EXACT_MATCH', 'new_inference_requests': 0}))
    else:
        report = build()
        path = ROOT/'corpus/ministral_experimental_finetuning_audit.json'
        with path.open('x', encoding='utf-8', newline='\n') as stream:
            json.dump(report, stream, indent=2, ensure_ascii=False); stream.write('\n')
        print(json.dumps({'audit_id': report['audit_id'], 'selection': report['selection'], 'attempts': report['inference_attempts']}))
