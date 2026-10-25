"""Explicit user-authorized AI-reviewed experiment, never human label approval.

The original review gates and labels remain unchanged. Only project-owned toy
records may enter this pathway. No real-source trust or production authority is
created by an AI recommendation, a schema pass or this experimental exporter.
"""
from collections import Counter
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import types

from .document_extraction import config_hash
from . import specialization_data as data, training_message_contract as fmt
from .tactical_geometry import require

VERSION = 'ai-reviewed-ministral-experiment-v1'
AUTHORITY = 'AI_REVIEWED_EXPERIMENTAL_NOT_HUMAN_VERIFIED'
BASELINE = '5641efc2d7b06ac87f548e178b3400a1d7a75a13'
REVIEW_COMMIT = '3d7aeb6d57dd8694ccaa7e2802504663c999fdcc'
AREA = 'ministral_experimental'


def load_recommendations(root):
    """Read only the authorized review data and non-evaluation implementation.

    Never open evaluation manifests, builders or either sealed question packet.
    The exact public source excerpt is saved privately with provenance. Its
    review/reconstruction functions execute unchanged, without branch merging.
    """
    root = Path(root); private = root/'.local_corpus'/AREA
    def blob(path): return subprocess.check_output(['git', 'show', REVIEW_COMMIT+':'+path], cwd=root)
    paths = ['corpus/hamzzah_ministral_recommendations.json', 'corpus/hamzzah_ministral_audit.json']
    recommendations, audit = [json.loads(blob(p)) for p in paths]
    require(recommendations['baseline'] == audit['baseline'] == BASELINE
            and recommendations['authority'] == 'AI_ASSISTED_NOT_HUMAN_APPROVED', 'REVIEW_BASELINE_OR_AUTHORITY_CHANGED')
    require(config_hash({k: v for k, v in audit.items() if k != 'report_sha256'}) == audit['report_sha256'],
            'UPSTREAM_AUDIT_HASH_CHANGED')
    source_path = 'src/tacticscopilot/ai/independent_ministral_review.py'
    proc = subprocess.Popen(['git', 'show', REVIEW_COMMIT+':'+source_path], cwd=root, stdout=subprocess.PIPE)
    lines = [proc.stdout.readline() for _ in range(190)]
    proc.stdout.close(); proc.wait()
    source = b''.join(lines)
    require(b'def audit_training(' in source and b'def validate_toy_bindings(' in source
            and b'def validate_evaluation(' not in source, 'REVIEW_EXCERPT_BOUNDARY_CHANGED')
    module = types.ModuleType('tacticscopilot.ai._authenticated_experimental_review')
    module.__package__ = 'tacticscopilot.ai'
    exec(compile(source.decode('utf-8'), '<authenticated-non-evaluation-review-excerpt>', 'exec'), module.__dict__)
    package = json.loads((root/'corpus/ministral_label_review_package.json').read_text(encoding='utf-8'))
    require(package['package_id'] == config_hash({k: v for k, v in package.items() if k != 'package_id'}),
            'HADI_REVIEW_PACKAGE_CHANGED')
    originals = [r['snapshot'] for r in package['records']]
    assignments = json.loads((root/'tests/fixtures/ministral_specialization_splits.json').read_text())['assignment']
    replay, corrected = module.audit_training(originals, recommendations['recommendations'], assignments, package['records'])
    require(replay['records'] == audit['records'] and replay['recommendation_counts'] ==
            {'ACCEPT': 63, 'CORRECT': 24, 'REJECT': 1}, 'UPSTREAM_REVIEW_REPLAY_MISMATCH')
    for record in audit['records']:
        require(record['record_sha256'] == config_hash({k: v for k, v in record.items() if k != 'record_sha256'}),
                'RECOMMENDATION_RECORD_HASH_CHANGED')
    provenance = {'review_commit': REVIEW_COMMIT, 'baseline': BASELINE,
        'authorized_data_blobs': {p: subprocess.check_output(['git', 'rev-parse', REVIEW_COMMIT+':'+p], cwd=root, text=True).strip() for p in paths},
        'non_evaluation_excerpt_sha256': __import__('hashlib').sha256(source).hexdigest(),
        'excerpt_line_range': [1, 190], 'recommendations_id': config_hash(recommendations),
        'upstream_audit_id': audit['report_sha256'], 'human_approvals': 0,
        'private_64_question_packet_accessed': False, 'original_24_question_packet_accessed': False}
    (private/'upstream_review_excerpt.py').write_bytes(source)
    return originals, corrected, audit, module, provenance


def binding_diagnostics(example):
    """Separate missing action bindings from contradictory stipulated toy facts."""
    problems = []; missing = []
    for panel in example['panels']:
        rows = [f for f in example['evidence'] if f['panel'] == panel]
        values = {f['kind']: f['value'] for f in rows}
        for kind in {f['kind'] for f in rows}:
            require(len([f for f in rows if f['kind'] == kind]) == 1, 'DUPLICATE_PANEL_FACT_KIND')
        action = values.get('action')
        if values.get('outcome') is not None and action not in ('Shot', 'Pass'):
            missing.append(panel+':OUTCOME_ACTION_BINDING_MISSING')
        if values.get('outcome') in ('Goal', 'Off Target') and action is not None and action != 'Shot':
            problems.append(panel+':GOAL_OR_SHOT_OUTCOME_WRONG_ACTION')
        if values.get('segment_defenders') is not None and action != 'Pass':
            missing.append(panel+':PASS_SEGMENT_ACTION_BINDING_MISSING')
        if values.get('frame_exists') is False and any(values.get(k) is not None for k in ('near_distance', 'hull_area', 'segment_defenders')):
            problems.append(panel+':GEOMETRY_WITHOUT_FRAME')
        if values.get('actor_visible') is False and values.get('near_distance') is not None:
            problems.append(panel+':DISTANCE_WITHOUT_ACTOR')
        if values.get('pass_target') in ('INVALID', 'MISSING') and values.get('segment_defenders') is not None:
            problems.append(panel+':SEGMENT_WITHOUT_VALID_TARGET')
    facts = {f['kind']: f for f in example['evidence']}
    if 'condition_possession' in facts and 'outcome_possession' in facts:
        a, b = facts['condition_possession'], facts['outcome_possession']
        if a['panel'] < b['panel'] and a['value'] > b['value']:
            problems.append('POSSESSION_IDS_CONTRADICT_DECLARED_PANEL_ORDER')
    return {'contradictions': sorted(problems), 'missing_bindings': sorted(missing)}


def curate(root):
    originals, corrected, review, upstream, provenance = load_recommendations(root)
    by_id = {e['example_id']: e for e in originals}
    reviewed = {r['example_id']: r for r in review['records']}
    eligible = []; dispositions = []
    for item in corrected:
        e = item['example']; old = by_id[e['example_id']]; rec = reviewed[e['example_id']]
        require(config_hash(old) == item['original_sha256'] == rec['original_sha256'] and
                config_hash(e) == item['corrected_sha256'] == rec['corrected_sha256'], 'CORRECTION_HASH_SUBSTITUTED')
        require(e['evidence'] == old['evidence'] and e['panels'] == old['panels'] and
                config_hash(e['evidence']) == rec['facts_sha256'], 'CORRECTION_CHANGED_SOURCE_FACTS')
        data.validate_example(e); target = upstream.runtime_target(item['runtime_target'])
        diagnostics = binding_diagnostics(e); reasons = []
        if e['provenance']['case_family'] == 'no_frame' or e['example_id'].startswith('SPEC-11-'):
            reasons.append('PREREGISTERED_SPEC11_WHOLE_FAMILY_LEAKAGE_QUARANTINE')
        reasons += diagnostics['contradictions']
        candidates = upstream.eligible_perspectives(e)
        if target['perspective'] is not None and target['perspective'] not in candidates:
            reasons.append('PERSPECTIVE_HAS_NO_SOURCE_BASIS')
        if diagnostics['missing_bindings']:
            # Missing fields are legitimate negative controls, never a license
            # to publish the unbound value as a measured action-specific fact.
            if target['answer_type'] in ('RECORDED_OUTCOME', 'QUALIFIED_MEASUREMENT') and target['intent'] in ('result', 'pass_geometry'):
                reasons.append('POSITIVE_TARGET_REQUIRES_MISSING_ACTION_BINDING')
        if target['intent'] in ('carry', 'pass_travel') and target['answer_type'] == 'QUALIFIED_MEASUREMENT':
            expected = 'Carry' if target['intent'] == 'carry' else 'Pass'
            require(any(any(f['panel']==p and f['kind']=='action' and f['value']==expected for f in e['evidence'])
                    and any(f['panel']==p and f['kind']=='endpoint_displacement' and f['value'] is not None for f in e['evidence'])
                    for p in e['panels']), 'ENDPOINT_ACTION_MISMATCH')
        partition = rec['partition']
        if partition == 'SUPPLEMENT_REVIEW_ONLY': partition = 'provisional_test'
        elif partition == 'heldout_candidate': partition = 'provisional_test'
        require(partition in ('train', 'development', 'provisional_test'), 'EXPERIMENTAL_PARTITION_INVALID')
        row = {'example_id': e['example_id'], 'authority': AUTHORITY, 'original_sha256': item['original_sha256'],
            'corrected_sha256': item['corrected_sha256'], 'source_case_family': e['provenance']['case_family'],
            'sequence_family': e['provenance']['sequence_family'], 'question_family': e['provenance']['question_family'],
            'original_partition': rec['partition'], 'partition': partition, 'reasons': reasons,
            'binding_diagnostics': diagnostics, 'human_approved': False, 'label_state': 'REVIEW_REQUIRED'}
        if reasons:
            row['disposition'] = 'QUARANTINED'
        else:
            row['disposition'] = 'AI_REVIEWED_EXPERIMENTAL'
            eligible.append({'example': e, 'runtime_target': target, 'candidates': candidates, **row})
        dispositions.append(row)
    for rec in review['records']:
        if rec['recommendation'] == 'REJECT':
            dispositions.append({'example_id': rec['example_id'], 'authority': AUTHORITY,
                'disposition': 'REJECTED_UPSTREAM', 'reasons': [rec['reject_reason']],
                'original_sha256': rec['original_sha256'], 'corrected_sha256': None, 'human_approved': False})
    # Preserve original source-case/sequence/paraphrase groups. Supplements are
    # all local test cases, never opportunistically moved into training.
    for key in ('source_case_family', 'sequence_family', 'question_family'):
        seen = {}
        for row in eligible:
            require(row[key] not in seen or seen[row[key]] == row['partition'], 'EXPERIMENTAL_FAMILY_LEAKAGE')
            seen[row[key]] = row['partition']
    # Pre-inference leakage priority: optional, unassigned supplement families
    # lose to original partitions; original training families lose to held-out
    # families. Never move a test question into training or alter its label.
    leakage = []; quarantined_families = set()
    for i, a in enumerate(eligible):
        for b in eligible[i+1:]:
            if a['partition'] == b['partition']: continue
            similarity = upstream.lexical_similarity(a['example']['question'], b['example']['question'])
            structure = upstream.source_signature(a['example'], abstract=True) == upstream.source_signature(b['example'], abstract=True)
            if similarity < .70 and not structure: continue
            supplements = [x for x in (a,b) if x['original_partition'] == 'SUPPLEMENT_REVIEW_ONLY']
            chosen = supplements or [x for x in (a,b) if x['partition'] == 'train'] or [x for x in (a,b) if x['partition'] == 'development']
            require(bool(chosen), 'UNRESOLVED_PROVISIONAL_PARTITION_LEAKAGE')
            quarantined_families.update(x['source_case_family'] for x in chosen)
            leakage.append({'ids':[a['example_id'],b['example_id']], 'similarity':round(similarity,4),
                'abstract_source_match':structure,'quarantined_families':[x['source_case_family']for x in chosen]})
    if quarantined_families:
        for row in dispositions:
            if row.get('source_case_family') in quarantined_families:
                row['disposition'] = 'QUARANTINED'; row['reasons'].append('PREREGISTERED_CROSS_PARTITION_FAMILY_QUARANTINE')
        eligible = [r for r in eligible if r['source_case_family'] not in quarantined_families]
    provenance['experimental_cross_partition_alerts'] = leakage
    provenance['family_priority_policy'] = 'QUARANTINE_OPTIONAL_SUPPLEMENT_FIRST_OTHERWISE_TRAIN_THEN_DEVELOPMENT_NEVER_REASSIGN'
    train = [r for r in eligible if r['partition']=='train']
    require(len(train)>=24 and len({r['source_case_family'] for r in train})>=8,
            'INSUFFICIENT_EXPERIMENTAL_TRAINING_DIVERSITY')
    require(len({r['runtime_target']['intent'] for r in train})>=5, 'INSUFFICIENT_INTENT_SUPERVISION')
    perspective = [r for r in train if r['runtime_target']['perspective'] is not None and len(r['candidates'])>=2]
    require(len(perspective)>=4 and len({r['runtime_target']['perspective'] for r in perspective})>=2,
            'INSUFFICIENT_PERSPECTIVE_SUPERVISION')
    return eligible, dispositions, provenance


def experimental_pair(row, stage):
    """Distinct experimental export. No human registry, receipt or label upgrade."""
    require(row['authority'] == AUTHORITY and row['disposition'] == 'AI_REVIEWED_EXPERIMENTAL'
            and row['label_state'] == 'REVIEW_REQUIRED' and not row['human_approved'], 'EXPERIMENTAL_AUTHORITY_REQUIRED')
    e = data.validate_example(row['example']); target = row['runtime_target']; inputs = data.model_input(e)
    require(config_hash(e) == row['corrected_sha256'] and stage in fmt.ALLOWED, 'EXPERIMENTAL_RECORD_CHANGED')
    if stage == 'perspective':
        if target['perspective'] is None or len(row['candidates'])<2: return None
        inputs['eligible_perspectives'] = deepcopy(row['candidates'])
    pair = {'authority': AUTHORITY, 'example_id': e['example_id'], 'stage': stage, 'partition': row['partition'],
            'original_sha256': row['original_sha256'], 'corrected_sha256': row['corrected_sha256'],
            'label_state': 'REVIEW_REQUIRED', 'human_verified': False, 'input': inputs,
            'target': {stage: target[stage]}, 'messages': fmt.training_messages(inputs, {stage: target[stage]}, stage),
            'production_authorized': False, 'benchmark': 'NOT_ASSESSED', 'external_ai_transmission': 'NOT_AUTHORIZED'}
    pair['pair_id'] = config_hash(pair)
    return pair


def parse_prediction(raw, stage, candidates=None):
    require(type(raw) is str and len(raw.encode())<=2048 and stage in fmt.ALLOWED, 'INVALID_EXPERIMENTAL_OUTPUT')
    def unique(items):
        result = {}
        for key, value in items:
            require(key not in result, 'DUPLICATE_EXPERIMENTAL_OUTPUT_FIELD'); result[key] = value
        return result
    try: value = json.loads(raw, object_pairs_hook=unique)
    except (ValueError, TypeError): raise ValueError('MALFORMED_EXPERIMENTAL_JSON') from None
    require(type(value) is dict and set(value)=={stage} and type(value[stage]) is str
            and value[stage] in (candidates if stage=='perspective' else fmt.ALLOWED[stage]), 'UNSUPPORTED_EXPERIMENTAL_OUTPUT')
    return value
