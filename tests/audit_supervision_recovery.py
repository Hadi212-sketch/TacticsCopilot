"""Source-safe offline record replay, preservation and release freeze."""
from collections import Counter
from copy import deepcopy
import json
import statistics
import subprocess

from tacticscopilot.ai import supervision_recovery as s, ministral_recovery as m
from tacticscopilot.ai.experimental_predictions import fingerprint
from tacticscopilot.ai.retrieval_index import verify_corpus
from prepare_supervision_recovery import ROOT, AREA, read, save, pin, code, prior


def replay():
    plan = read(AREA/'execution_plan.json'); pin(plan, 'plan_id'); assert plan['implementation'] == code()
    data = read(AREA/'execution_dataset.json'); pin(data, 'dataset_id'); assert data['dataset_id'] == plan['dataset_id']
    summary = read(AREA/'summary.json'); pin(summary, 'summary_id')
    records = {}
    for path in (AREA/'records').glob('*.json'):
        v = read(path); pin(v, 'record_id'); assert path.stem == v['record_id']; records[v['record_id']] = v
    ledger = [read(p) for p in sorted((AREA/'budget').glob('attempt-*.json'))]
    assert len(ledger) == len(records) == summary['inference_attempts'] <= plan['policy']['inference_limit']
    assert [x['number'] for x in ledger] == list(range(1, len(ledger)+1))
    by_number = {r['number']: r for r in records.values()}
    for row in ledger:
        r = by_number[row['number']]
        assert all(r[k] == v for k, v in row.items())
        assert fingerprint(r['messages']) == row['request_sha256']
        assert r['grammar_enforced'] and row['reserved_before_execution']
    calibration = read(AREA/'calibration.json'); pin(calibration, 'calibration_id')
    by_cal = {r['id']: r for r in data['calibration']}
    for row in calibration['rows']:
        r = records[row['record_id']]
        parsed = json.loads(m.normalize_format(r['raw']))
        assert s.parse_judgment(parsed) == row['actual'] and row['expected'] == by_cal[row['id']]['expected']
    expected_cal = s.calibration_metrics(calibration['rows'])
    assert all(calibration[k] == v for k, v in expected_cal.items())
    eligibility = read(AREA/'eligibility.json'); pin(eligibility, 'eligibility_id')
    accepted, check = s.qualified_training(data['cases'], eligibility['semantic_review_results'], calibration['calibrated'])
    assert check['rows'] == eligibility['rows'] and check['sufficient'] == eligibility['sufficient']
    assert [c['id'] for c in accepted] == eligibility['approved_train_ids']
    finals = {}; result_metadata = {}; tests = data['new_provisional_tests']
    for arm in summary['metrics']:
        result = read(AREA/('final-'+arm+'.json')); pin(result, 'result_id')
        assert len(result['rows']) == len(tests) == 40
        for case, row in zip(tests, result['rows'], strict=True):
            predictions = {}
            for identity in row['record_ids']:
                r = records[identity]
                assert r['id'] == case['id'] and r['arm'] == arm and r['phase'] == 'locked_final'
                assert r['messages'] == m.messages(case, r['stage'], 'improved')
                try: parsed = m.parse(r['raw'], r['stage'], case['candidates'] if r['stage'] == 'perspective' else None)
                except (ValueError, TypeError): parsed = None
                assert parsed == r['parsed']; predictions[r['stage']] = parsed
            expected = m.assess(case, predictions)
            assert all(row[k] == v for k, v in expected.items())
        assert m.metrics(result['rows']) == result['metrics'] == summary['metrics'][arm]
        rs = [records[rid] for rid in result['record_ids']]
        result_metadata[arm] = {'requests': len(rs), 'strict_valid': sum(r['strict_valid'] for r in rs),
             'median_seconds': statistics.median(r['seconds'] for r in rs),
             'total_seconds': sum(r['seconds'] for r in rs),
             'errors': dict(Counter(r['error'] for r in rs if r['error']))}
        finals[arm] = result
    training = None
    if 'candidate_c' in finals:
        training = read(AREA/'candidate_c/training_result.json'); pin(training, 'training_id')
        training_plan = read(AREA/'candidate_c/training_plan.json'); pin(training_plan, 'training_plan_id')
        training_attempts = sorted((AREA/'candidate_c').glob('attempt-*.json'))
        completed = sorted((AREA/'candidate_c').glob('completed-*.json'))
        assert len(completed) == len(training_attempts) == training['updates'] == len(training_plan['order'])
        assert len({r['id'] for r in training_plan['pairs']}) == eligibility['train_examples']
        assert all(r['id'] in eligibility['approved_train_ids'] for r in training_plan['pairs'])
        assert all(read(p)['reserved_before_forward_backward_optimizer'] for p in training_attempts)
        assert all(prior.digest(AREA/'candidate_c/adapter'/f) == h for f, h in training['files'].items())
        assert training['adapter_delta_squared'] > 0 and training['seconds'] < 1800
        assert max(r['tokens'] for r in training['rows']) <= 512
    return plan, data, summary, calibration, eligibility, training, records, finals, result_metadata


def preserve():
    before = read(AREA/'before.json'); pin(before, 'snapshot_id')
    for f, h in before['tracked'].items(): assert prior.digest(ROOT/f) == h, 'HISTORICAL_TRACKED_FILE_CHANGED'
    for f, h in before['private'].items(): assert prior.digest(ROOT/'.local_corpus'/f) == h, 'HISTORICAL_PRIVATE_FILE_CHANGED'
    own = 'refs/heads/hadi/step-2-16-ministral-supervision-recovery'
    remote = subprocess.check_output(['git', 'ls-remote', '--heads', 'origin'], cwd=ROOT, text=True).splitlines()
    local = subprocess.check_output(['git', 'for-each-ref', '--format=%(refname) %(objectname)', 'refs/heads'], cwd=ROOT, text=True).splitlines()
    assert all(x in remote for x in before['remote_heads'].splitlines() if own not in x)
    assert all(x in local for x in before['local_heads'].splitlines() if own not in x)
    chunks, binding = verify_corpus(ROOT)
    assert len(chunks) == 87 and len(binding['sources']) == 4
    assert sum(x['counts']['quarantined_research_paragraphs'] for x in binding['sources']) == 80
    plan = read(AREA/'execution_plan.json'); assert prior.authenticate_assets() == plan['checkpoint_assets']
    assert all(prior.digest(ROOT/'.local_corpus/ministral_experimental/adapter'/f) == h for f, h in plan['old_adapter_pins'].items())
    return {'tracked_files_unchanged': len(before['tracked']), 'historical_private_files_unchanged': len(before['private']),
        'remote_historical_heads_unchanged': len([x for x in before['remote_heads'].splitlines() if own not in x]),
        'local_historical_heads_unchanged': len([x for x in before['local_heads'].splitlines() if own not in x]),
        'literature_editions': 4, 'literature_chunks': 87, 'omissions': 80,
        'original_nine_measurements': 'UNCHANGED', 'original_storyboard': 'UNCHANGED', 'mcp_tools': 5,
        'fixed_pilot_strict_screen': 'REJECT', 'benchmark': 'NOT_ASSESSED',
        'external_restricted_ai_transmission': 'NOT_AUTHORIZED', 'human_reviews': 'PENDING',
        'both_protected_evaluations_accessed': False}


def run():
    plan, data, summary, calibration, eligibility, training, records, finals, metadata = replay()
    preservation = preserve()
    telemetry = read(AREA/'telemetry.json'); pin(telemetry, 'telemetry_id')
    samples = telemetry['readings']+[r['resources'] for r in records.values()]
    if training: samples += [r['resources'] for r in training['rows']]
    public = {'version': s.VERSION, 'baseline': plan['baseline'], 'plan_id': plan['plan_id'],
        'dataset_id': data['dataset_id'], 'authority': s.AUTHORITY,
        'root_cause': ['INCOMPLETE_INITIAL_REVIEW_TAXONOMY', 'COUPLED_UNCALIBRATED_JUDGMENTS',
                      'INDEPENDENT_REASON_ENUM_ALLOWED_CONTRADICTION', 'NO_NEGATIVE_CALIBRATION_CONTROLS',
                      'SOME_AMBIGUOUS_CONTEXTUAL_QUESTIONS_AND_OUTSIDE_REFUSE_LABEL_CONFLICT'],
        'pre_inference_calibration_correction': plan['pre_inference_correction'],
        'constructor_preflight_correction': plan.get('pre_inference_constructor_fix'),
        'calibration': {k: v for k, v in calibration.items() if k != 'rows'},
        'rule_calibration': read(AREA/'rule_calibration.json'),
        'rule_oracle_scope': 'EXPLICIT_STIPULATED_SYNTHETIC_REQUESTS_ONLY_NOT_GENERAL_SEMANTIC_REVIEW',
        'candidate_counts': {'original': 164, 'original_configurations': 72, 'versioned_or_gap_additions': 6,
             'provisional_evaluation': 40, 'evaluation_configurations': 40},
        'eligibility': {k: v for k, v in eligibility.items() if k not in ('rows', 'approved_train_ids')},
        'qualification_paths': dict(Counter(r['path'] for r in eligibility['rows'] if r['partition'] == 'train')),
        'quarantine_reasons': dict(Counter(reason for r in eligibility['rows'] if r['partition'] == 'train' and not r['eligible'] for reason in r['reasons'])),
        'training': None if training is None else {k: v for k, v in training.items() if k != 'rows'},
        'final': summary, 'latency_and_structure': metadata,
        'private_record_ids': sorted(records), 'attempts_by_phase': dict(Counter(r['phase'] for r in records.values())),
        'calibration_and_data_rule_results_are_not_model_accuracy': True,
        'all_final_labels': 'AI_AUTHORED_RULE_CHECKED_PROVISIONAL_NOT_HUMAN_ADJUDICATED',
        'no_gold_in_final_inputs': True, 'host_corrections_counted_as_model_accuracy': False,
        'all_outputs_classification_only_no_natural_language_fact_publication': True,
        'invented_published_measurements': 0, 'invented_published_citations': 0,
        'resources': {'peak_sampled_gpu_mib': max(r['gpu_used_mib'] for r in samples),
             'maximum_sampled_temperature_c': max(r['temperature_c'] for r in samples),
             'minimum_sampled_free_ram_bytes': min(r['available_ram_bytes'] for r in samples),
             'peak_cuda_allocated': max([r['peak_cuda_allocated'] for r in records.values()]+([] if not training else [r['peak_cuda_allocated'] for r in training['rows']])),
             'peak_cuda_reserved': max([r['peak_cuda_reserved'] for r in records.values()]+([] if not training else [r['peak_cuda_reserved'] for r in training['rows']]))},
        'checkpoint_revision': plan['checkpoint_revision'], 'checkpoint_assets': plan['checkpoint_assets'],
        'packages': plan['packages'], 'executed_implementation': plan['implementation'],
        'preservation': preservation, 'new_model_downloads': 0, 'hosted_inference': 0,
        'visual_training': 'NOT_EXECUTED', 'vision_acceptance': 'STILL_BLOCKED',
        'future_multimodal_blockers': ['PREVIOUS_PROCESSOR_IMAGE_SEQUENCE_1031_EXCEEDS_VERIFIED_512', 'PROCESSOR_REGEX_WARNING_REQUIRES_SEPARATE_COMPATIBILITY_VALIDATION'],
        'human_approvals': 0, 'production_acceptance': False, 'private_raw_outputs_published': False}
    audit = save('audit.json', public, 'audit_id')
    release = save('release.json', {'version': s.VERSION, 'audit_id': audit['audit_id'],
        'plan_id': plan['plan_id'], 'dataset_id': data['dataset_id'],
        'preferred': summary['preferred'], 'new_adapter_status': summary['new_adapter_status'],
        'base_model': 'mistralai/Ministral-3-8B-Instruct-2512-BF16', 'revision': plan['checkpoint_revision'],
        'quantization': 'NF4_DOUBLE_QUANT_BF16_COMPUTE', 'rank': 8, 'language_targets': 'Q_V_ONLY',
        'profile': 'improved_grammar', 'prompt_id': m.PROMPT_ID, 'decoding': 'GREEDY_ALL_ELIGIBLE_LABELS_TRIE',
        'new_adapter_files': training['files'] if training else None,
        'old_adapter_id': plan['old_adapter_id'], 'external_inference_interface': 'EXPLICIT_GOLD_FREE_BASE_REJECTED_OR_CANDIDATE_C;SEPARATE_PRIVATE_LEDGER',
        'inference_interface_sha256': prior.digest(ROOT/'tests/infer_supervision_recovery.py'),
        'transport_sha256': prior.digest(ROOT/'src/tacticscopilot/ai/ministral_recovery_interface.py'),
        'production_authorized': False, 'independent_evaluation_ready': True,
        'authority': s.AUTHORITY, 'human_verified': False, 'both_protected_evaluations_accessed': False}, 'release_id')
    (ROOT/'corpus/ministral_supervision_recovery_audit.json').write_text(json.dumps(audit, indent=2)+'\n', encoding='utf-8')
    (ROOT/'corpus/ministral_supervision_recovery_release.json').write_text(json.dumps(release, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'audit_id': audit['audit_id'], 'release_id': release['release_id'],
          'attempts': len(records), 'new_training_updates': 0 if not training else training['updates'],
          'preservation': preservation}))


if __name__ == '__main__': run()
