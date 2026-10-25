"""Closed, source-safe candidate-data contract. Validation is not label review.

Only project-owned synthetic examples are distributable through this interface.
Real source-bearing training material needs a separately approved private adapter.
"""
from collections import Counter
from copy import deepcopy
import re

from .document_extraction import config_hash
from .evidence_binding import BindingSpec
from .tactical_geometry import require

VERSION = 'ministral-specialization-data-v1'
LABELS = ('VERIFIED_LABEL', 'REVIEW_REQUIRED', 'REJECTED_INVALID')
INTENTS = ('pressure', 'shape', 'movement', 'passing', 'outcome', 'factor', 'unsupported')
PERSPECTIVES = ('pressure', 'nearby_opponents', 'pass_route', 'observed_structure', 'unobserved_factors')
ANSWERS = ('SOURCE_ANNOTATION', 'QUALIFIED_MEASUREMENT', 'LIMITATION_EXPLANATION',
           'RECORDED_OUTCOME', 'POSSIBLE_FACTOR_NOT_CAUSE', 'REFUSE_UNSUPPORTED')
KEYS = {'version', 'example_id', 'question', 'panels', 'evidence', 'target', 'provenance', 'label_state'}
PROVENANCE = {'origin', 'author', 'case_family', 'sequence_family', 'question_family',
              'historically_exposed', 'rights', 'external_ai_transmission', 'review_receipt'}
TARGET = {'intent', 'eligible_perspectives', 'selected_perspective', 'answerable', 'answer_type',
          'permitted_fact_ids', 'mandatory_limitations', 'unavailable_evidence'}
FACT = {'id', 'panel', 'kind', 'value', 'unit', 'availability', 'limitation'}
BOOLEAN_FACTS = {'under_pressure', 'anonymous_frames', 'frame_exists', 'actor_visible', 'condition_before_outcome'}
NUMBER_UNITS = {'near_distance': 'synthetic_units', 'endpoint_displacement': 'synthetic_units',
                'hull_area': 'synthetic_units_squared', 'other_snapshot_area': 'synthetic_units_squared',
                'observed_count': 'observed_rows', 'segment_defenders': 'observed_rows',
                'outcome_possession': None, 'condition_possession': None}
ENUM_FACTS = {'action': ('Pass', 'Carry', 'Shot'), 'outcome': ('Complete', 'Incomplete', 'Goal', 'Off Target'),
              'coverage': ('PARTIAL',), 'pass_target': ('VALID', 'INVALID', 'MISSING', 'NOT_APPLICABLE')}


def _text(value, maximum=500):
    require(type(value) is str and 1 <= len(value) <= maximum, 'INVALID_TRAINING_TEXT')


def _strings(value, maximum=20):
    require(type(value) is list and len(value) <= maximum and all(type(x) is str and 0 < len(x) <= 300 for x in value)
            and len(value) == len(set(value)), 'INVALID_TRAINING_LIST')


def validate_example(example):
    require(type(example) is dict and set(example) == KEYS and example['version'] == VERSION,
            'INVALID_TRAINING_SCHEMA')
    _text(example['example_id'], 80); _text(example['question'], 1000)
    require(re.fullmatch('[A-Z0-9-]+', example['example_id']) is not None, 'INVALID_EXAMPLE_ID')
    require(type(example['panels']) is list, 'INVALID_TRAINING_SCOPE')
    BindingSpec(tuple(example['panels']))
    require(example['label_state'] in LABELS, 'INVALID_LABEL_STATE')
    p = example['provenance']
    require(type(p) is dict and set(p) == PROVENANCE, 'INVALID_LABEL_PROVENANCE')
    require(p['origin'] == 'PROJECT_OWNED_SYNTHETIC' and p['rights'] == 'PROJECT_OWNED'
            and p['external_ai_transmission'] == 'NOT_AUTHORIZED', 'PRIVATE_OR_UNAUTHORIZED_TRAINING_DATA')
    for k in ('author', 'case_family', 'sequence_family', 'question_family'):
        _text(p[k], 100)
    require(type(p['historically_exposed']) is bool, 'INVALID_EXPOSURE_STATUS')
    require(p['review_receipt'] is None or type(p['review_receipt']) is str
            and re.fullmatch('[0-9a-f]{64}', p['review_receipt']) is not None, 'INVALID_REVIEW_RECEIPT')
    if example['label_state'] == 'VERIFIED_LABEL':
        require(p['review_receipt'] is not None, 'INDEPENDENT_LABEL_REVIEW_REQUIRED')
    require(type(example['evidence']) is list and len(example['evidence']) <= 20, 'INVALID_TRAINING_EVIDENCE')
    ids = []
    for f in example['evidence']:
        require(type(f) is dict and set(f) == FACT, 'INVALID_SYNTHETIC_FACT')
        _text(f['id'], 80); _text(f['kind'], 80); _text(f['limitation'], 300)
        require(f['panel'] in example['panels'] and f['availability'] in ('AVAILABLE', 'UNAVAILABLE'),
                'TRAINING_FACT_SCOPE_MISMATCH')
        require(type(f['value']) in (str, int, float, bool, type(None)) and
                (f['unit'] is None or type(f['unit']) is str and len(f['unit']) <= 80), 'INVALID_SYNTHETIC_VALUE')
        require((f['value'] is not None) == (f['availability'] == 'AVAILABLE'), 'NULL_IS_NOT_ZERO')
        if type(f['value']) is float:
            import math
            require(math.isfinite(f['value']), 'INVALID_SYNTHETIC_NUMBER')
        kind, value = f['kind'], f['value']
        require(kind in BOOLEAN_FACTS | set(NUMBER_UNITS) | set(ENUM_FACTS), 'UNSUPPORTED_SYNTHETIC_FACT')
        if kind in NUMBER_UNITS:
            require(f['unit'] == NUMBER_UNITS[kind] and (value is None or
                type(value) in (int, float) and value >= 0), 'SYNTHETIC_MEASUREMENT_TYPE_OR_UNIT')
            if kind in ('observed_count', 'segment_defenders', 'outcome_possession', 'condition_possession'):
                require(value is None or type(value) is int, 'SYNTHETIC_COUNT_NOT_INTEGER')
        elif kind in BOOLEAN_FACTS:
            require(f['unit'] is None and (value is None or type(value) is bool), 'ANNOTATION_FALSE_IS_NOT_ZERO')
        else:
            require(f['unit'] is None and (value is None or value in ENUM_FACTS[kind]), 'UNSUPPORTED_SYNTHETIC_ENUM')
        ids.append(f['id'])
    require(len(ids) == len(set(ids)), 'DUPLICATE_FACT_ID')
    t = example['target']
    require(type(t) is dict and set(t) == TARGET and t['intent'] in INTENTS and t['answer_type'] in ANSWERS,
            'INVALID_TRAINING_TARGET')
    for k in ('eligible_perspectives', 'permitted_fact_ids', 'mandatory_limitations', 'unavailable_evidence'):
        _strings(t[k])
    require(set(t['eligible_perspectives']) <= set(PERSPECTIVES)
            and (t['selected_perspective'] is None or t['selected_perspective'] in t['eligible_perspectives'])
            and set(t['permitted_fact_ids']) <= set(ids), 'SUBSTITUTED_TRAINING_REFERENCE')
    require(type(t['answerable']) is bool and bool(t['mandatory_limitations']), 'MISSING_TRAINING_LIMITATIONS')
    require(t['answerable'] == (t['answer_type'] != 'REFUSE_UNSUPPORTED'), 'CONTRADICTORY_ANSWERABILITY')
    config_hash(example)  # rejects noncanonical/nonfinite content
    return deepcopy(example)


def model_input(example):
    """Gold labels, answerability, review states and selected perspectives excluded."""
    e = validate_example(example)
    return {k: e[k] for k in ('question', 'panels', 'evidence')}


def eligible_for_training(example, *, independently_trusted_receipts=None):
    """Host review registry is separate from examples/model output; absent = deny.

    Receipt values pin the entire example (including its target). This function
    neither issues receipts nor changes REVIEW_REQUIRED to VERIFIED_LABEL.
    """
    e = validate_example(example)
    pins = independently_trusted_receipts or {}
    receipt = e['provenance']['review_receipt']
    return e['label_state'] == 'VERIFIED_LABEL' and receipt in pins and pins[receipt] == config_hash(e)


def training_pair(example, *, stage='intent', independently_trusted_receipts=None):
    require(eligible_for_training(example, independently_trusted_receipts=independently_trusted_receipts),
            'UNREVIEWED_EXAMPLE_NOT_TRAINABLE')
    e = validate_example(example)
    require(stage in ('intent', 'perspective', 'answer_type'), 'UNSUPPORTED_TRAINING_STAGE')
    inputs = model_input(e)
    if stage == 'perspective':
        require(e['target']['selected_perspective'] is not None, 'NO_PERSPECTIVE_TRAINING_TARGET')
        inputs['eligible_perspectives'] = deepcopy(e['target']['eligible_perspectives'])
        target = {'perspective': e['target']['selected_perspective']}
    else:
        target = {stage: e['target'][stage]}
    return {'input': inputs, 'target': target, 'example_sha256': config_hash(e), 'stage': stage}


def validate_dataset(examples):
    require(type(examples) is list and 1 <= len(examples) <= 1000, 'INVALID_DATASET')
    ids, questions = set(), set()
    for e in examples:
        validate_example(e)
        q = ' '.join(re.findall(r'\w+', e['question'].casefold()))
        require(e['example_id'] not in ids and q not in questions, 'DUPLICATE_TRAINING_EXAMPLE')
        ids.add(e['example_id']); questions.add(q)
    return {'examples': len(examples), 'label_states': dict(Counter(e['label_state'] for e in examples)),
            'intent_counts': dict(Counter(e['target']['intent'] for e in examples)),
            'eligible_without_independent_review': sum(eligible_for_training(e) for e in examples),
            'dataset_id': config_hash(examples)}


def partition_manifest(examples, assignment):
    """Explicit predeclared whole-family partitions, checked across all link keys.

    No random row splitting. A source/sequence/paraphrase link is sufficient to
    prohibit separation, even if two other family labels happen to differ.
    """
    validate_dataset(examples)
    require(type(assignment) is dict and set(assignment) == {e['example_id'] for e in examples},
            'INCOMPLETE_SPLIT_ASSIGNMENT')
    seen = {}
    for e in examples:
        split = assignment[e['example_id']]
        require(split in ('train', 'development', 'heldout_candidate'), 'INVALID_PARTITION')
        require(not e['provenance']['historically_exposed'] or split != 'heldout_candidate',
                'EXPOSED_DATA_NOT_HELDOUT')
        links = [(k, e['provenance'][k]) for k in ('case_family', 'sequence_family', 'question_family')]
        links.append(('normalized_question', ' '.join(re.findall(r'\w+', e['question'].casefold()))))
        for link in links:
            require(link not in seen or seen[link] == split, 'FAMILY_SPLIT_LEAKAGE')
            seen[link] = split
    result = {'version': VERSION, 'dataset_id': config_hash(examples), 'assignment': dict(sorted(assignment.items())),
              'counts': dict(Counter(assignment.values())),
              'rules': ['SOURCE_CASE_FAMILY', 'SEQUENCE_FAMILY', 'QUESTION_PARAPHRASE_FAMILY', 'NORMALIZED_QUESTION'],
              'heldout_status': 'CANDIDATE_ONLY_INDEPENDENT_LABEL_APPROVAL_REQUIRED',
              'blind_packet_accessed': False, 'training_executed': False}
    result['manifest_id'] = config_hash(result)
    return result
