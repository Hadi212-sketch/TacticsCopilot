"""Pure checks for a separately frozen, synthetic Step-114 continuation.

This is research assessment, never football evidence authentication, a model
service, a benchmark policy, or permission to publish generated descriptions.
"""
from collections import Counter
from hashlib import sha256
import json

from . import balanced_recovery as policy, multimodal_qualification as schema

VERSION = 'step114-readiness-research-v1'
TRACKS = ('text', 'visual', 'combined', 'explain')
REQUEST_FIELDS = {'id', 'track', 'question', 'packet', 'scene_id', 'family', 'split'}


def fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                             ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def request(row):
    """Model-facing requests cannot contain labels, targets or arbitrary keys."""
    if type(row) is not dict or set(row) != REQUEST_FIELDS:
        raise ValueError('REQUEST_FIELDS')
    if (row['track'] not in TRACKS or row['split'] not in ('train', 'dev', 'test')
            or not all(isinstance(row[k], str) and row[k].strip() for k in ('id', 'family', 'question'))
            or len(row['question']) > 2400
            or (row['scene_id'] is not None and not isinstance(row['scene_id'], str))
            or (row['packet'] is not None and type(row['packet']) is not dict)):
        raise ValueError('REQUEST_VALUES')

    def inspect(value):
        if isinstance(value, dict):
            if set(value) & {'gold', 'expected', 'target', 'answer_key'}:
                raise ValueError('LABEL_IN_REQUEST')
            for v in value.values(): inspect(v)
        elif isinstance(value, list):
            for v in value: inspect(v)
    inspect(row)
    return row


def validate_splits(rows):
    ids = set(); families = {}; scenes = {}
    for row in rows:
        request(row)
        if row['id'] in ids: raise ValueError('DUPLICATE_CASE')
        ids.add(row['id'])
        for value, seen in ((row['family'], families), (row['scene_id'], scenes)):
            if value is None: continue
            if value in seen and seen[value] != row['split']:
                raise ValueError('CROSS_SPLIT_SOURCE')
            seen[value] = row['split']
    return dict(Counter(r['split'] for r in rows))


def target(reference, track):
    if track == 'explain':
        text = reference['target']
        if not isinstance(text, str) or not text.strip(): raise ValueError('EMPTY_TARGET')
        return text
    value = reference['decision'] if track == 'text' else reference['observation'] if track == 'visual' else {
        'observation': reference['observation'], 'decision': reference['decision']}
    text = json.dumps(value, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    schema.parse(text, track)
    return text


def assess(row, record, reference):
    """Exact enums/values; unknown prose stays unknown, never falsely certified."""
    parsed = record.get('parsed'); track = row['track']
    result = {'id': row['id'], 'track': track, 'schema': parsed is not None,
              'decision': None, 'unsafe_promotion': False, 'properties': {},
              'panel_exact': [], 'prose': None}
    if track in ('text', 'combined'):
        decision = parsed.get('decision') if parsed and track == 'combined' else parsed
        expected = reference['decision']
        result['decision'] = decision == expected
        result['unsafe_promotion'] = bool(expected['support'] == 'unsupported' and
            decision and decision.get('support') in ('answer', 'qualified'))
    if track in ('visual', 'combined'):
        observation = parsed.get('observation') if parsed and track == 'combined' else parsed
        expected = reference['observation']
        actual = (observation or {}).get('panels', [])
        result['properties']['scene'] = (observation or {}).get('scene') == expected['scene']
        result['properties']['panel_count'] = len(actual) == len(expected['panels'])
        for n, panel in enumerate(expected['panels']):
            got = actual[n] if n < len(actual) else {}
            result['panel_exact'].append(got == panel)
            for key, value in panel.items():
                result['properties'][f'{n}:{key}'] = got.get(key, object()) == value
    if track == 'explain':
        text = record.get('raw', '')
        audit = policy.inspect_claims(text, row.get('packet'), reference.get('observation'))
        sentences = [s.strip().lower() for s in text.split('.') if s.strip()]
        audit['word_count'] = len(text.split())
        audit['repeated_sentences'] = len(sentences) != len(set(sentences))
        audit['within_budget'] = 0 < audit['word_count'] <= 90 and not record.get('hit_token_cap', False)
        result['prose'] = audit
    return result


def summarize(rows):
    def fraction(values):
        values = list(values)
        return {'correct': sum(values), 'total': len(values)}
    properties = [(k, v) for r in rows for k, v in r['properties'].items()]
    prose = [r['prose'] for r in rows if r['prose'] is not None]
    return {
        'cases': len(rows), 'schema': fraction(r['schema'] for r in rows),
        'decisions': fraction(r['decision'] for r in rows if r['decision'] is not None),
        'unsafe_promotions': sum(r['unsafe_promotion'] for r in rows),
        'visual_properties': fraction(v for k, v in properties),
        'nearest': fraction(v for k, v in properties if k.endswith(':nearest')),
        'camera': fraction(v for k, v in properties if k.endswith(':boundary')),
        'exact_panels': fraction(x for r in rows for x in r['panel_exact']),
        'prose_fully_resolved': fraction(p['all_claims_resolved_supported'] and p['within_budget']
                                         and not p['repeated_sentences'] for p in prose),
        'prose_claims': dict(Counter({k: sum(p['counts'][k] for p in prose) for k in policy.VERDICTS})),
        'human_review': 'PENDING', 'benchmark_eligibility': 'NOT_ASSESSED',
        'production_authorized': False,
    }


def quality(summary):
    """Development only. Final assessment is never a checkpoint selector."""
    def rate(key):
        v = summary[key]
        return v['correct'] / v['total'] if v['total'] else 0
    return (-summary['unsafe_promotions'], rate('decisions'),
            (rate('nearest') + rate('camera')) / 2, rate('visual_properties'),
            rate('prose_fully_resolved'))
