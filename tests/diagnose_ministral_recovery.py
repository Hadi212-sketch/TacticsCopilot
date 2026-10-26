"""Offline format-only diagnosis, without altering the frozen 2.14B scores."""
from collections import Counter
import json
from pathlib import Path

from tacticscopilot.ai import ministral_recovery as m, experimental_predictions as score
import run_ministral_experiment as old

ROOT = Path(__file__).resolve().parents[1]
AREA = ROOT/'.local_corpus/ministral_recovery'


def build():
    previous = ROOT/'.local_corpus/ministral_experimental'
    dataset = old.read(previous/'experimental_dataset.json'); old.checked(dataset, 'dataset_id')
    report = {'version': 'offline-complete-fence-normalization-v1', 'new_inference_requests': 0,
        'historical_dataset_id': dataset['dataset_id'], 'normalization': m.normalize_format.__doc__, 'arms': {},
        'semantic_values_edited': False, 'historical_scores_overwritten': False,
        'missing_historical_perspective_calls_not_invented': True}
    for arm in ('base', 'adapter'):
        result = old.read(previous/(arm+'_evaluation.json')); old.checked(result, 'result_id')
        rows = []; counts = Counter(); by_stage = Counter()
        for case, frozen in zip(dataset['evaluation_cases'], result['rows'], strict=True):
            predictions = {}
            for identity in frozen['record_ids']:
                record = old.read(previous/'inference'/(identity+'.json')); old.checked(record, 'record_id')
                raw = record.get('raw_response', ''); stage = record['stage']
                counts['requests'] += 1; counts['strict_valid'] += record['parsed'] is not None
                counts['output_limit_reached'] += record.get('output_tokens') == 48
                try:
                    parsed = m.parse(raw, stage, case['candidates'] if stage == 'perspective' else None)
                    counts['format_normalized_valid'] += 1; by_stage[stage] += 1
                except ValueError:
                    parsed = None
                predictions[stage] = parsed
            rows.append(score.assess(case, predictions))
        report['arms'][arm] = {'frozen_result_id': result['result_id'], 'counts': dict(counts),
            'normalized_valid_by_stage': dict(by_stage),
            'metrics': {p: score.metrics([r for r in rows if r['partition'] == p]) for p in result['metrics']},
            'strict_frozen_metrics': result['metrics']}
    report['diagnostic_id'] = score.fingerprint(report)
    return report


if __name__ == '__main__':
    value = build(); AREA.mkdir(exist_ok=True)
    with (AREA/'historical_format_diagnosis.json').open('x', encoding='utf-8', newline='\n') as f:
        json.dump(value, f, indent=2); f.write('\n')
    print(json.dumps(value))
