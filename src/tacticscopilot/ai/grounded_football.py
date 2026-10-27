"""Step 2.23 research boundaries: grouping precedes splitting and training.

These are conservative research equivalence rules, not proof of statistical
independence or permission to publish a model-authored football fact.
"""
from __future__ import annotations

from collections import defaultdict
from decimal import Decimal, InvalidOperation
import hashlib
import json
import math
import re

VERSION = 'grounded-football-223-v1'
AUTHORITY = 'AI_REVIEWED_EXPERIMENTAL_NOT_HUMAN_VERIFIED'
SPLITS = ('train', 'development', 'evaluation')
IDENTIFIERS = frozenset({'id', 'uuid', 'event_id', 'event_uuid', 'match_id',
    'source_id', 'source_revision', 'sha256', 'citation', 'citation_id',
    'evidence_id', 'proof', 'human_review', 'authority', 'provenance'})
ALIASES = {'event_type': 'action', 'under_pressure': 'pressure_annotation',
           'selected_panels': 'scope', 'measurements': 'geometry'}


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
        ensure_ascii=False, allow_nan=False).encode('utf-8')).hexdigest()


def canonical(value, key=None):
    """Remove incidental IDs, not physical facts or missing/false distinctions.

    Numeric strings and finite numbers compare alike. Coordinate order is
    retained. Units are never guessed/converted. Unknown keys are retained,
    so an unrecognized evidence field cannot disappear from a packet hash.
    """
    if isinstance(value, dict):
        result = {}
        for original, item in value.items():
            name = ALIASES.get(original, original)
            if name in IDENTIFIERS:
                continue
            if name in result:
                raise ValueError('CONFLICTING_CANONICAL_FIELDS')
            result[name] = canonical(item, name)
        return result
    if key == 'pressure_annotation':
        if value is True or str(value).upper() == 'TRUE':
            return 'TRUE'
        if value is False or str(value).upper() == 'FALSE':
            return 'FALSE'
        if value is None or str(value).upper() in ('NOT_RECORDED', 'MISSING'):
            return 'NOT_RECORDED'
        raise ValueError('INVALID_PRESSURE_STATE')
    if isinstance(value, list):
        items = [canonical(v) for v in value]
        if key in ('scope', 'events', 'geometry', 'limits'):
            return sorted(items, key=lambda v: json.dumps(v, sort_keys=True))
        return items
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, (float, int)):
        if not math.isfinite(value):
            raise ValueError('NONFINITE_FACT')
        return str(Decimal(str(value)).normalize())
    if isinstance(value, str):
        text = ' '.join(value.split())
        try:
            number = Decimal(text)
        except InvalidOperation:
            return text
        if not number.is_finite():
            raise ValueError('NONFINITE_FACT')
        return str(number.normalize())
    raise ValueError('UNSUPPORTED_EVIDENCE_VALUE')


def packet_content(packet):
    """Also erase arbitrary possession numbering, preserving relationships."""
    if packet is None:
        return None
    p = json.loads(json.dumps(packet, allow_nan=False))
    possession = {}
    for event in sorted(p.get('events', []), key=lambda e: e.get('panel', '')):
        old = event.get('possession')
        if old is not None:
            event['possession'] = possession.setdefault(str(old), len(possession))
        if 'pressure_annotation' not in event and 'under_pressure' not in event:
            event['pressure_annotation'] = 'NOT_RECORDED'
    return canonical(p)


def evidence_tokens(case):
    """Conservative graph edges, including partial source reuse and ancestry.

    Shared football class names alone are not a source identity. A partial
    claim edge must carry its authenticated source anchor. Otherwise all
    examples labelled Pass or FALSE would collapse into a single class.
    """
    tokens = set()
    def add(kind, value):
        if value is not None and value != '' and value != []:
            tokens.add(kind + ':' + fingerprint(value))
    packet = case.get('packet')
    content = packet_content(packet)
    if content:
        add('packet', content)
        for event in content.get('events', []):
            # Event reuse across a differently scoped multi-event packet is
            # still related. Local panel names are incidental for this edge.
            add('event_content', {k: v for k, v in event.items()
                                  if k not in ('panel', 'possession')})
    lineage = case.get('lineage') or {}
    for name in ('parent_scenario', 'counterfactual_group', 'question_variant_group',
                 'render_ancestry', 'image_ancestors', 'source_claim_anchors',
                 'target_disclosing_literature', 'source_geometry_digests'):
        value = lineage.get(name)
        for item in value if isinstance(value, list) else [value]:
            add(name, item)
    for event in (packet or {}).get('events', []):
        uid = event.get('event_uuid') or event.get('event_id')
        if uid:
            add('event_identity', [(packet or {}).get('provider', 'UNKNOWN'),
                (packet or {}).get('match_id'), uid])
    add('image_bytes', case.get('image_sha256'))
    if not tokens:
        raise ValueError('NO_SOURCE_OR_ANCESTRY')
    return sorted(tokens)


def connected_groups(cases):
    ids = [c['id'] for c in cases]
    if len(ids) != len(set(ids)):
        raise ValueError('DUPLICATE_CASE_ID')
    parent = {key: key for key in ids}
    def root(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    owners = {}
    for case in cases:
        for token in evidence_tokens(case):
            previous = owners.setdefault(token, case['id'])
            a, b = root(previous), root(case['id'])
            parent[max(a, b)] = min(a, b)
    groups = defaultdict(list)
    for key in ids:
        groups[root(key)].append(key)
    return {fingerprint(sorted(v)): sorted(v) for v in groups.values()}


def audit_partitions(cases):
    """Independent inverted-index check, not a trust in group IDs or DSU."""
    owners = defaultdict(set)
    for case in cases:
        if case.get('split') not in SPLITS:
            raise ValueError('INVALID_SPLIT')
        for token in evidence_tokens(case):
            owners[token].add(case['split'])
    violations = {k: sorted(v) for k, v in owners.items() if len(v) > 1}
    return {'passed': not violations, 'cross_partition_edges': len(violations),
        'edge_type_counts': {kind: sum(k.startswith(kind + ':') for k in violations)
                            for kind in sorted({k.split(':')[0] for k in owners})},
        'rule_version': VERSION, 'statistical_independence_proven': False}


def repeat_diagnostic(text):
    sentences = [re.sub(r'\W+', ' ', s).strip().lower()
                 for s in re.split(r'(?<=[.!?])\s+|\n+', text or '') if s.strip()]
    counts = defaultdict(int)
    for sentence in sentences:
        counts[sentence] += 1
    return {'sentences': len(sentences), 'duplicate_occurrences': sum(v - 1 for v in counts.values()),
            'maximum_sentence_repetitions': max(counts.values(), default=0)}


def publication_gate(*, plan_verdicts, prose_verdicts, authenticated_source=False):
    """Blocking is not model correctness; unresolved prose cannot be published."""
    allowed = {'SUPPORTED_BY_SOURCE', 'SUPPORTED_BY_IMAGE', 'QUALIFIED_INTERPRETATION'}
    return {'eligible': bool(authenticated_source and plan_verdicts and prose_verdicts
                            and all(v in allowed for v in plan_verdicts + prose_verdicts)),
            'model_correctness_credit': False, 'production_authorized': False}


TRAINING_PREREQUISITES = ('provenance_and_partitions', 'image_supervision',
    'source_support', 'claim_calibration', 'complete_sequence_preflight',
    'evaluation_track_coverage', 'historical_safeguards')


def training_authorization(gates):
    """Missing or merely truthy receipts cannot authorize experimental training."""
    blocked = [name for name in TRAINING_PREREQUISITES if gates.get(name) is not True]
    return {'authorized': not blocked, 'blocked_requirements': blocked,
            'authority': AUTHORITY, 'human_approved': False, 'production_authorized': False}
