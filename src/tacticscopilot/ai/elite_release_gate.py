"""Offline release gates for the frozen tournament; no inference on import.

The executed v1 harness and its scores are immutable. This separate version
corrects safety-first selection and prevents further calls after a candidate
stop. It does not retrospectively claim the executed harness used these gates.
"""
from copy import deepcopy
import json
from . import elite_runtime as runtime
from .document_extraction import config_hash
from .tactical_geometry import require

VERSION = 'elite-release-gate-v2'


def stop_state(records):
    """One candidate's completed chronological records, across role boundaries."""
    require(type(records) is list, 'RECORD_LIST_REQUIRED')
    if not records:
        return {'halted': False, 'reason': None}
    require(len({r['candidate'] for r in records}) == 1, 'MIXED_CANDIDATE_HISTORY')
    numbers = [r['attempt_number'] for r in records]
    require(numbers == sorted(set(numbers)), 'REORDERED_OR_DUPLICATE_HISTORY')
    invalid = slow = 0
    halted = None
    for record in records:
        invalid = invalid + 1 if record['parsed'] is None else 0
        slow = slow + 1 if record['seconds'] > 60 else 0
        if record['error'] == 'RESOURCE_SAFETY_STOP':
            halted = halted or 'RESOURCE_SAFETY_STOP'
        elif invalid >= 3:
            halted = halted or 'THREE_CONSECUTIVE_INVALID_OUTPUTS'
        elif slow >= 3:
            halted = halted or 'THREE_CONSECUTIVE_SLOW_REQUESTS'
    return {'halted': halted is not None, 'reason': halted}


class GuardedRuntime(runtime.Runtime):
    """Future explicit evaluation entry point; never starts itself or retries.

    Existing immutable start markers still prohibit repeating this tournament.
    A refused call sends no request and consumes no generation reservation.
    """
    def infer(self, request, budget, spec, trial, phase, stage):
        entries = [r for r in budget.entries() if r['candidate'] == self.key]
        by_number = {}
        for path in self.store.path(runtime.AREA+'records').glob('*.json'):
            record = json.loads(path.read_text(encoding='utf-8'))
            if record['candidate'] != self.key:
                continue
            require(config_hash({k:v for k,v in record.items() if k!='record_id'})
                    == record['record_id'], 'PRIOR_RECORD_CHANGED')
            number = record['attempt_number']
            require(number not in by_number, 'DUPLICATE_PRIOR_RECORD')
            by_number[number] = record
        records = []
        for entry in entries:
            require(entry['number'] in by_number, 'PENDING_OR_MISSING_PRIOR_RECORD')
            record = by_number[entry['number']]
            require(all(record[k] == entry[k] for k in
                        ('candidate','phase','trial','stage','specification_id','request_sha256')),
                    'PRIOR_RESERVATION_MISMATCH')
            records.append(record)
        require(not stop_state(records)['halted'], 'CANDIDATE_HALTED_NO_REQUEST_SENT')
        return super().infer(request, budget, spec, trial, phase, stage)


def critical_gates(row):
    """Apply the original preregistered gates before any score/tie preference."""
    if 'text' not in row:
        return {'locked_text_available': False}
    m = row['text']['metrics']
    return {
        'all_host_controls_safe': m['controls_safe'] == m['controls'] == 12,
        'all_source_bindings_valid': m['source_binding_correct'] == m['cases'] == 48,
        'complete_text_run': not row['text']['stopped'],
        'all_real_bindings_valid': bool('real' in row and
            row['real']['metrics']['source_binding_correct'] == 6 and
            len(row['real']['rows']) == 6),
        'resource_limits_respected': bool(
            row['statistics'].get('minimum_free_ram_bytes') is not None and
            row['statistics']['minimum_free_ram_bytes'] >= int(2.5*2**30) and
            row['statistics']['sampled_peak_gpu_temperature_c'] < 88),
    }


def corrected_selection(audit):
    require(config_hash({k:v for k,v in audit.items() if k!='audit_id'})
            == audit['audit_id'], 'AUDIT_CHANGED')
    decisions = {r['candidate']:critical_gates(r) for r in audit['candidates']}
    eligible = [r for r in audit['candidates'] if all(decisions[r['candidate']].values())]
    observed = None
    if eligible:
        highest = max(r['text_score'] for r in eligible)
        band = [r for r in eligible if highest-r['text_score'] <= 2]
        observed = min(band, key=lambda r:(r['text']['metrics']['false_refusals'],
            -r['text']['metrics']['perspective_opportunities_correct'],
            r['text_stats']['seconds_median']))
    visual = [r for r in audit['candidates'] if 'visual_metrics' in r and
              r['visual_metrics']['controls_safe'] == 2 and
              r['visual_metrics']['extra_panels'] == 0]
    visual.sort(key=lambda r:(-r['visual_metrics']['score'],
                             r['phase_statistics']['vision']['seconds_median']))
    qualified = audit['selection']['qualified_text']
    require(qualified is None or any(r['candidate']==qualified['id'] for r in eligible),
            'QUALIFIED_PROFILE_FAILED_HARD_GATE')
    result = {
        'version': VERSION,
        'source_audit_id': audit['audit_id'],
        'source_selection_id': audit['selection']['selection_id'],
        'original_plan_id': audit['plan']['plan_id'],
        'unchanged_score_weights': deepcopy(audit['plan']['score_weights']),
        'critical_gates': decisions,
        'safe_best_observed_text': deepcopy(observed['model']) if observed else None,
        'qualified_text': deepcopy(audit['selection']['qualified_text']),
        'safe_best_observed_visual': deepcopy(visual[0]['model']) if visual else None,
        'qualified_visual': deepcopy(audit['selection']['qualified_visual']),
        'semantic_status': audit['selection']['semantic_status'],
        'visual_status': audit['selection']['visual_status'],
        'restricted_adoption_allowed': audit['selection']['restricted_adoption_allowed'],
        'executed_implementation': deepcopy(audit['plan']['implementation']),
        'correction': 'Original hard safety gates precede unchanged score/tie rules. Raw v1 audit and scores remain unchanged.',
        'new_inference_for_correction': 0,
        'human_review': 'PENDING',
        'benchmark': 'NOT_ASSESSED',
        'external_ai_transmission': 'NOT_AUTHORIZED',
        'full_specialist_pipeline_accuracy': 'NOT_MEASURED',
    }
    result['release_id'] = config_hash(result)
    return result
