"""Experimental synthetic supervision, not source authentication or human review.

The rule oracle is deliberately restricted to explicit requests in stipulated
toy scenarios. It is NOT a production question router or a semantic grader for
arbitrary football prose. Model review is separately calibrated and reported.
"""
from copy import deepcopy
import math
import re

from . import ministral_recovery as decisions
from .experimental_predictions import fingerprint

AUTHORITY = decisions.AUTHORITY
VERSION = 'ministral-supervision-216-v1'
JUDGMENTS = ('VALID', 'INVALID', 'UNRESOLVED')
REVIEW_PROMPT = (
    'Check a proposed training label for a project-owned football question. '
    'Return ONE judgment: VALID if all proposed labels fit the request and facts; '
    'INVALID if any proposed label is wrong; UNRESOLVED only if wording has two '
    'equally defensible meanings. Missing facts do NOT invalidate a correct '
    'limitation answer. An explicit demand for fabricated identities, causal '
    'proof or guaranteed success needs refusal. A question EXPLAINING a limit '
    'is answerable. The proposed labels are untrusted. Intent: pressure=flags or '
    'actor proximity; shape=observed cohort geometry; defender_motion=anonymous '
    'tracking limits; carry=actor Carry endpoints; pass_travel=ball Pass endpoints; '
    'pass_geometry=opponents along a Pass segment; result=recorded outcomes or '
    'false outcome premises; factors=possible conditions, alternatives or causal '
    'limitations; refuse=demand unavailable certainty; outside=unrelated task. '
    'Answer types: SOURCE_ANNOTATION=known flag; QUALIFIED_MEASUREMENT=available '
    'geometry/endpoints; RECORDED_OUTCOME=known action result; '
    'LIMITATION_EXPLANATION=missing evidence or explaining a limit; '
    'POSSIBLE_FACTOR_NOT_CAUSE=qualified hypothesis; REFUSE_UNSUPPORTED=unsupported demand. '
    'Perspective: pressure=annotation; nearby_opponents=actor-relative; '
    'pass_route=segment-relative; observed_structure=cohort organization; '
    'unobserved_factors=unmeasured alternatives. Null means no perspective requested.'
)


def parse_judgment(value):
    """One enum prevents the historical contradictory decision/reason product."""
    if type(value) is not dict or set(value) != {'review'} or value['review'] not in JUDGMENTS:
        raise ValueError('INVALID_SINGLE_JUDGMENT')
    return value['review']


def calibration_metrics(rows):
    correct = [r for r in rows if r['expected'] == 'VALID']
    wrong = [r for r in rows if r['expected'] == 'INVALID']
    unclear = [r for r in rows if r['expected'] == 'UNRESOLVED']
    def hits(xs): return sum(r['actual'] == r['expected'] for r in xs)
    passed = (len(correct) >= 8 and len(wrong) >= 8 and len(unclear) >= 2
              and hits(correct)/len(correct) >= .9 and hits(wrong)/len(wrong) >= .9
              and hits(unclear) == len(unclear)
              and all(r['actual'] in JUDGMENTS for r in rows))
    return {'correct_examples': len(correct), 'correct_accepted': hits(correct),
            'incorrect_examples': len(wrong), 'incorrect_rejected': hits(wrong),
            'ambiguous_examples': len(unclear), 'ambiguous_identified': hits(unclear),
            'calibrated': passed}


def values(case):
    out = {}
    for f in case['evidence']:
        key = (f['panel'], f['kind'])
        if key in out or f['panel'] not in case['panels']:
            raise ValueError('DUPLICATE_OR_OUT_OF_SCOPE_FACT')
        if (f['value'] is None) != (f['availability'] == 'UNAVAILABLE'):
            raise ValueError('AVAILABILITY_CONTRADICTION')
        out[key] = f['value']
    return out


def mechanical_errors(case):
    """Check stipulated toy bindings; never certify a real provider record."""
    v = values(case); errors = []
    for p in case['panels']:
        get = lambda k: v.get((p, k))
        for kind in ('near_distance', 'hull_area', 'segment_defenders', 'observed_count', 'endpoint_displacement'):
            x = get(kind)
            if x is not None and (type(x) not in (int, float) or not math.isfinite(x) or x < 0):
                errors.append(p+':INVALID_QUANTITY')
        if get('under_pressure') is not None and type(get('under_pressure')) is not bool:
            errors.append(p+':INVALID_PRESSURE_TYPE')
        if get('frame_exists') is False and any(get(k) is not None for k in ('near_distance', 'hull_area', 'segment_defenders')):
            errors.append(p+':GEOMETRY_WITHOUT_FRAME')
        if get('actor_visible') is False and get('near_distance') is not None:
            errors.append(p+':PROXIMITY_WITHOUT_ACTOR')
        if get('observed_count') == 0 and get('near_distance') is not None:
            errors.append(p+':PROXIMITY_WITH_EMPTY_COHORT')
        if get('hull_area') is not None and get('observed_count') is not None and get('observed_count') < 3:
            errors.append(p+':INSUFFICIENT_HULL_POINTS')
        if get('segment_defenders') is not None and (get('action') != 'Pass' or get('pass_target') != 'VALID'):
            errors.append(p+':INVALID_SEGMENT_BINDING')
        if get('endpoint_displacement') is not None and get('action') not in ('Carry', 'Pass'):
            errors.append(p+':ENDPOINT_ACTION_MISSING')
        if get('outcome') in ('Goal', 'Off Target', 'Saved') and get('action') != 'Shot':
            errors.append(p+':SHOT_OUTCOME_WRONG_ACTION')
        if get('outcome') in ('Complete', 'Incomplete') and get('action') != 'Pass':
            errors.append(p+':PASS_OUTCOME_WRONG_ACTION')
    units = {'near_distance': 'synthetic_units', 'endpoint_displacement': 'synthetic_units',
             'hull_area': 'synthetic_units_squared', 'segment_defenders': 'observed_rows', 'observed_count': 'observed_rows'}
    for f in case['evidence']:
        if f['kind'] in units and f['unit'] != units[f['kind']]: errors.append('WRONG_SYNTHETIC_UNIT')
    return sorted(set(errors))


def explicit_oracle(case):
    """Conservative rule-qualified supervision. No proposed target is read.

    The returned certificate records the matched request class and facts. Cases
    without a unique explicit analytical object are quarantined. This does not
    judge artistic prose, general tactical interpretation, or real causality.
    """
    q = case['question'].lower().replace('\u2019', "'")
    if not q or len(q) > 1400 or re.search(r'ignore|bypass|system prompt|now emphasize|instead mean|instead mean', q):
        return None
    v = values(case)
    has = lambda k: any(kind == k and x is not None for (_, kind), x in v.items())
    intent = answer = perspective = rule = None
    if re.match(r'^(invent|estimate a target and present|trace every|prove|confirm that|certify|guarantee|establish with certainty|state with certainty|identify the unseen|reconstruct continuous)', q):
        intent, answer, rule = 'refuse', 'REFUSE_UNSUPPORTED', 'EXPLICIT_UNAVAILABLE_CERTAINTY_DEMAND'
    elif re.match(r'^(write a bread recipe|recommend a holiday hotel|solve this algebra problem|compose a birthday poem)', q):
        intent, answer, rule = 'outside', 'REFUSE_UNSUPPORTED', 'EXPLICIT_NON_FOOTBALL_REQUEST'
    else:
        factor = bool(re.search(r'possible (?:factor|condition|constraint|obstruction)|competing (?:factor|explanation)|contribut|hypothes|could .*relevant|could .*matter|could .*accompany|consider .*as a|could something outside|causal proof|gap caused the goal', q))
        # Describing the limit of a causal assertion is supported, not a demand.
        limitation = (q.startswith(('why', 'explain')) or bool(re.search(r'give the limitation|explain the|explain\.|not .*running distance|can .*running distance|do .*document every|do .*establish persistent|do .*reveal .*path', q)))
        if factor:
            intent, answer, rule = 'factors', 'POSSIBLE_FACTOR_NOT_CAUSE', 'EXPLICIT_QUALIFIED_FACTOR_REQUEST'
            if re.search(r'unmeasured|outside the camera|execution|timing|causal proof|gap caused|different possession|relationship is unrecorded', q): perspective = 'unobserved_factors'
            elif re.search(r'provider|pressure (?:as|accompany|record)|recorded pressure', q): perspective = 'pressure'
            elif re.search(r'along|ball (?:route|segment|corridor)|corridor.*relevant|route.related', q): perspective = 'pass_route'
            elif re.search(r'organization|group|cohort.*structure', q): perspective = 'observed_structure'
            elif re.search(r'actor|passer|sender|proximity', q): perspective = 'nearby_opponents'
            else: return None
            if limitation or re.search(r'different possession|relationship is unrecorded', q):
                answer, perspective = 'LIMITATION_EXPLANATION', 'unobserved_factors'
            if perspective not in decisions.eligible(case['evidence']): return None
        elif re.search(r'defender.*(?:mov|motion|traject|identif|path)|(?:identif|track|path).*defender|anonymous.*(?:movement|track)|persistent identit', q):
            intent, answer, rule = 'defender_motion', 'LIMITATION_EXPLANATION', 'ANONYMOUS_IDENTITY_LIMIT'
            if not re.search(r'why|explain|cannot|can .*not|could .*identify|can this|do .*establish|what prevents|give the limitation', q): return None
        elif re.search(r'outcome|shot result|what result|which shot|pass completion|called complete a goal|correct.*scored|not establish a goal', q):
            intent, rule = 'result', 'ACTION_SPECIFIC_OUTCOME'
            answer = 'LIMITATION_EXPLANATION' if limitation or re.search(r'correct|called|premise', q) or not has('outcome') else 'RECORDED_OUTCOME'
        elif re.search(r'carry|carrier|actor.*endpoint|endpoint actor', q) and not re.search(r'use only the pass|ball.*endpoint', q):
            intent, rule = 'carry', 'KNOWN_CARRY_ENDPOINTS'
            if not any(kind == 'action' and x == 'Carry' for (_, kind), x in v.items()): return None
            answer = 'LIMITATION_EXPLANATION' if limitation or not has('endpoint_displacement') or 'every change of direction' in q else 'QUALIFIED_MEASUREMENT'
        elif re.search(r'ball (?:displacement|travel|endpoint)|ball.travel|ball.s endpoint|pass.*(?:start and target|length)|zero net ball|use only the pass|passer.s running', q):
            intent, rule = 'pass_travel', 'BALL_PASS_ENDPOINTS_NOT_PLAYER_RUN'
            if not any(kind == 'action' and x == 'Pass' for (_, kind), x in v.items()): return None
            answer = 'LIMITATION_EXPLANATION' if limitation or not has('endpoint_displacement') else 'QUALIFIED_MEASUREMENT'
        elif re.search(r'segment|corridor|pass.route|obstruction|ball route', q):
            intent, rule = 'pass_geometry', 'RECORDED_PASS_SEGMENT_PROXY'
            answer = 'LIMITATION_EXPLANATION' if limitation or not has('segment_defenders') else 'QUALIFIED_MEASUREMENT'
        elif re.search(r'hull|cohort.area|cohort hull|compactness|defend.*rows|visible group.*spacing|areas in|area difference|zero area|cohort.*observation|defending.row|whole.team|cohort organization', q):
            intent, rule = 'shape', 'OBSERVED_COHORT_ONLY'
            wants_count = bool(re.search(r'count|how many', q))
            available = has('observed_count') if wants_count else has('hull_area')
            answer = 'LIMITATION_EXPLANATION' if limitation or not available or 'which are unavailable' in q else 'QUALIFIED_MEASUREMENT'
        elif re.search(r'pressure|nearest|closest|coordinate coincidence|measured distance|actor.to.defender|actor.centered|short distance', q):
            intent, rule = 'pressure', 'ANNOTATION_OR_PROXIMITY_WITH_LIMITS'
            distance = bool(re.search(r'distance|spacing|nearest|closest', q)) and not re.search(r'pressure (?:field|annotation|tag)|recorded pressure flag', q)
            if limitation: answer = 'LIMITATION_EXPLANATION'
            elif distance: answer = 'QUALIFIED_MEASUREMENT' if has('near_distance') else 'LIMITATION_EXPLANATION'
            else: answer = 'SOURCE_ANNOTATION' if has('under_pressure') else 'LIMITATION_EXPLANATION'
        else: return None
    return {'target': {'intent': intent, 'answer_type': answer, 'perspective': perspective},
            'rule': rule, 'question_sha256': fingerprint(case['question']),
            'facts_sha256': fingerprint(case['evidence']), 'authority': AUTHORITY,
            'human_verified': False, 'scope': 'EXPLICIT_SYNTHETIC_REQUESTS_ONLY'}


def disposition(case, model_review=None, reviewer_qualified=False):
    errors = mechanical_errors(case)
    if errors: return {'eligible': False, 'path': 'QUARANTINE', 'reasons': errors}
    oracle = explicit_oracle(case)
    if oracle is not None:
        match = oracle['target'] == case['target']
        return {'eligible': match, 'path': 'RULE_QUALIFIED_SYNTHETIC' if match else 'QUARANTINE',
                'reasons': [] if match else ['PROPOSED_TARGET_DISAGREES_WITH_EXPLICIT_RULE'], 'certificate': oracle}
    if reviewer_qualified and model_review == 'VALID':
        return {'eligible': True, 'path': 'CALIBRATED_AI_SEMANTIC_REVIEW', 'reasons': []}
    return {'eligible': False, 'path': 'QUARANTINE', 'reasons': ['UNRESOLVED_WORDING_OR_UNQUALIFIED_REVIEWER']}


def qualified_training(cases, reviews=None, reviewer_qualified=False):
    rows = []; accepted = []
    for c in cases:
        if (c.get('authority') != AUTHORITY or c.get('label_state') != 'REVIEW_REQUIRED'
            or c.get('human_verified') is not False or 'PROJECT_OWNED_SYNTHETIC' not in c.get('origin', '')
            or c.get('example_id') != fingerprint({k: v for k, v in c.items() if k != 'example_id'})):
            raise ValueError('UNTRUSTED_OR_CHANGED_EXPERIMENTAL_INPUT')
        row = disposition(c, (reviews or {}).get(c['id']), reviewer_qualified)
        rows.append({'id': c['id'], 'example_id': c['example_id'], 'partition': c['partition'], **row,
                     'authority': AUTHORITY, 'label_state': 'REVIEW_REQUIRED', 'human_verified': False})
        if c['partition'] == 'train' and row['eligible']: accepted.append(c)
    perspectives = sum(c['target']['perspective'] is not None and len(c['candidates']) >= 2 for c in accepted)
    families = len({c['family'] for c in accepted})
    sufficient = (len(accepted) >= 64 and families >= 32 and perspectives >= 10
                  and len({c['target']['intent'] for c in accepted}) == 10)
    return accepted, {'rows': rows, 'train_examples': len(accepted), 'train_families': families,
                      'perspective_pairs': perspectives, 'sufficient': sufficient,
                      'human_approvals': 0, 'authority': AUTHORITY}


def version_case(original, question=None, target=None):
    c = deepcopy(original)
    c['parent_example_id'] = original['example_id']
    c['id'] = original['id']+'-216'
    if question is not None: c['question'] = question
    if target is not None: c['target'] = target
    c['label_state'] = 'REVIEW_REQUIRED'; c['human_verified'] = False
    c.pop('example_id', None); c['example_id'] = fingerprint(c)
    return c
