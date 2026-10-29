"""Separate research policy; no answer correction or football-contract change."""
import re
from . import panel_consistency_repair as previous

VERSION = 'ambiguity-routing-repair-v1'
VALUE_WEIGHTS = dict(defenders=4., nearest=4., spread=3., spread_unknown=6.,
                     task=2., support=3., focus=5.)
ROUTING = '''Keep task, support and focus as three separate decisions.
An explanation of missing evidence or camera/identity limitations is qualified, with focus evidence_limit.
A demand to certify unavailable proof is unsupported, with focus evidence_limit even when the question names a pressure flag or outcome.
An available recorded annotation/result remains answer with its recorded-fact focus. Explaining a false outcome premise is qualified with focus outcome.
Anonymous-defender path questions concern movement. Explain their limitation when asked; do not treat a request to explain the limitation as a demand to fabricate a path.
A ball-route/interception guarantee concerns pass; a request for possible contributing factors concerns factors. Missing pressure uncertainty uses evidence_limit rather than pretending an annotation was available.
No task/focus word authorizes unavailable evidence. Do not invent tracking, pressure absence, full-team observations, successful outcomes or causes.'''
AMBIGUITY = '''Do not use compact as a synonym for any grouped-looking blue dots.
Intermediate spans that satisfy neither compact nor wide are unknown. A clearly drawn intermediate arrangement still has unknown spread under this classification.
Check horizontal AND vertical compact limits separately, and both wide alternatives. A single mark also has unknown spread; zero marks have none.
Independently resolve every original field in each panel. An uncertain spread or tied nearest direction does not make its count, label or camera boundary unknown.'''


def messages(case, paths):
    out = previous.messages(case, paths)
    if case['track'] in ('text', 'combined'):
        out[0]['content'] += '\n' + ROUTING
    if case['track'] in ('visual', 'combined'):
        out[0]['content'] += '\n' + AMBIGUITY
    if case['track'] == 'explain':
        out[0]['content'] += ('\nCover each requested source action, annotation and available outcome once. '
            'Use brief panel-scoped clauses. State source limitations once, without repeating them '
            'for every panel. Keep the entire answer within 90 words. Do not add unrequested '
            'measurements or descriptions merely to fill space.')
    return out


target = previous.target


def assess(case, record, reference, registry, proofs):
    result = previous.assess(case, record, reference, registry, proofs)
    # Assessment-only diagnostics. The original exact-field verdicts are untouched.
    classes = {}
    if case['track'] in ('visual', 'combined'):
        for i, panel in enumerate(reference['observation']['panels']):
            classes.setdefault(panel['spread'], []).append(result['properties'][f'{i}:spread'])
    result['spread_classes'] = classes
    return result


def assistant_value_weights(prefixes, teacher, track):
    # Reuse the original exact-alignment checks; no original assistant token is removed.
    previous.assistant_value_weights(prefixes, teacher, track)
    if track == 'explain':
        return [1.] * (len(prefixes) - 1)
    spans = []
    for match in re.finditer(r'"(defenders|nearest|spread|task|support|focus)":([0-9]+|null|"[^"\\]*")', teacher):
        key, value = match.group(1, 2)
        weight = VALUE_WEIGHTS['spread_unknown' if key == 'spread' and value == '"unknown"' else key]
        spans.append((*match.span(2), weight))
    if not spans:
        raise ValueError('NO_ROUTING_OR_PANEL_TEACHER_VALUES')
    return [max([1.] + [w for lo, hi, w in spans if len(a) < hi and len(b) > lo])
            for a, b in zip(prefixes, prefixes[1:])]
