"""Independent-review preparation and fail-closed submission validation.

Machine rationales are proposed explanations, not independent semantic review.
This module cannot issue an identity, sign a receipt or approve a training label.
"""
from collections import Counter
from copy import deepcopy
from difflib import SequenceMatcher
import re

from .document_extraction import config_hash
from . import specialization_data as data
from . import tactical_semantics as frozen
from . import training_message_contract as messages
from .tactical_geometry import require

VERSION = 'independent-label-review-readiness-v1'
DECISIONS = ('ACCEPT', 'CORRECT', 'REJECT')
LEXICAL_REVIEW_THRESHOLD = .70
TOPICS = {'pressure': 'source pressure annotations or explicitly limited proximity',
          'shape': 'the observed cohort distribution, not the entire team',
          'movement': 'actor Carry endpoints versus ball Pass endpoints, or tracking limitations',
          'passing': 'the recorded ball segment or its unavailable geometry',
          'outcome': 'the action-specific recorded outcome or a false success premise',
          'factor': 'a possible condition or alternative without causal proof',
          'unsupported': 'a demand for invented facts, impossible certainty or unobserved identity'}
RUNTIME_INTENT_OPTIONS = {'pressure': ('pressure',), 'shape': ('shape',), 'passing': ('pass_geometry',),
    'outcome': ('result',), 'factor': ('factors',), 'movement': ('defender_motion', 'carry', 'pass_travel'),
    'unsupported': ('refuse', 'outside')}
CORRECTION_REQUIRED_FLAGS = {'TEMPORAL_LANGUAGE_CONFLICTS_WITH_ASSIGNED_PANELS',
    'ACTION_SPECIFIC_OUTCOME_IDENTITY_INCOMPLETE', 'PASS_ACTION_BINDING_NOT_EXPLICIT_IN_TOY_RECORD',
    'NO_NUMERIC_MEASUREMENT_FOR_PROPOSED_ANSWER_TYPE', 'SHAPE_TARGET_WITHOUT_SPATIAL_EVIDENCE',
    'PERSPECTIVE_NOT_IN_FROZEN_CONTROLLER_VOCABULARY'}


def runtime_proposal(example):
    """Versioned vocabulary compatibility proposal, never a semantic decision."""
    t = example['target']; options = RUNTIME_INTENT_OPTIONS[t['intent']]
    selected = t['selected_perspective']
    return {'frozen_intent_options': list(options), 'single_intent_proposal': options[0] if len(options) == 1 else None,
            'frozen_perspective_options': [p for p in t['eligible_perspectives'] if p in frozen.PERSPECTIVES],
            'selected_perspective_supported': selected is None or selected in frozen.PERSPECTIVES,
            'review_required': True}


def normalize(question):
    return ' '.join(re.findall(r'\w+', question.casefold()))


def lexical_overlap(a, b):
    """Triage only. This cannot establish that paraphrases are independent."""
    aa, bb = normalize(a), normalize(b)
    wa, wb = set(aa.split()), set(bb.split())
    return max(SequenceMatcher(None, aa, bb, autojunk=False).ratio(), len(wa & wb)/len(wa | wb))


def quality_report(examples, assignment):
    data.validate_dataset(examples)
    split = data.partition_manifest(examples, assignment)
    pairs = []
    for i, a in enumerate(examples):
        for b in examples[i+1:]:
            similarity = lexical_overlap(a['question'], b['question'])
            if similarity >= LEXICAL_REVIEW_THRESHOLD:
                pairs.append({'ids': [a['example_id'], b['example_id']], 'similarity': round(similarity, 4),
                              'cross_partition': assignment[a['example_id']] != assignment[b['example_id']]})
    partitions = {}
    for name in sorted(set(assignment.values())):
        rows = [e for e in examples if assignment[e['example_id']] == name]
        partitions[name] = {'examples': len(rows), 'source_case_families': len({e['provenance']['case_family'] for e in rows}),
            'candidate_intent_pairs': len(rows), 'candidate_answer_type_pairs': len(rows),
            'candidate_perspective_pairs': sum(e['target']['selected_perspective'] is not None for e in rows),
            'independently_approved_pairs': 0, 'intents': dict(Counter(e['target']['intent'] for e in rows)),
            'perspectives': dict(Counter(e['target']['selected_perspective'] for e in rows
                                        if e['target']['selected_perspective'] is not None))}
    result = {'version': VERSION, 'dataset_id': config_hash(examples), 'split_id': split['manifest_id'],
        'examples': len(examples), 'effective_source_case_families': len({e['provenance']['case_family'] for e in examples}),
        'distinct_evidence_packets': len({config_hash(e['evidence']) for e in examples}),
        'exact_question_duplicates': len(examples)-len({normalize(e['question']) for e in examples}),
        'partitions': partitions, 'lexical_overlap_review_pairs': pairs,
        'lexical_review_threshold': LEXICAL_REVIEW_THRESHOLD,
        'lexical_overlap_is_semantic_proof': False, 'independent_label_approvals': 0,
        'assessment': 'SMALL_RESTRICTED_PILOT_ONLY_AFTER_REVIEW_HIGH_OVERFITTING_RISK',
        'limitations': ['DECLARED_FAMILY_SEPARATION_DOES_NOT_PROVE_SEMANTIC_PARAPHRASE_INDEPENDENCE',
                        'SAME_AUTHOR_HELDOUT_CANDIDATES_NOT_AN_INDEPENDENT_BENCHMARK',
                        'STAGED_PAIRS_SHARE_SCENARIOS_AND_MUST_NOT_BE_COUNTED_AS_INDEPENDENT_EXAMPLES']}
    result['report_id'] = config_hash(result)
    return result


def example_flags(e):
    """Evidence constraints and conservative ambiguity cues; never a gold grader."""
    facts = {f['kind']: f for f in e['evidence']}; q = e['question'].casefold(); t = e['target']
    flags = ['INDEPENDENT_SEMANTIC_LABEL_REVIEW_REQUIRED']
    if t['intent'] == 'factor': flags.append('QUALIFIED_INTERPRETATION_NOT_DETERMINISTIC_ENTAILMENT')
    if len(e['panels']) > 1: flags.append('MULTI_PANEL_REFERENCE_AND_RELATIONSHIP_REVIEW')
    if 'condition_possession' in facts and 'outcome_possession' in facts:
        a, b = facts['condition_possession'], facts['outcome_possession']
        if a['value'] != b['value']:
            flags.append('DIFFERENT_POSSESSIONS_COMPARISON_ONLY_NOT_CONTRIBUTION')
            if a['panel'] < b['panel'] and re.search(r'\blater\b', q):
                flags.append('TEMPORAL_LANGUAGE_CONFLICTS_WITH_ASSIGNED_PANELS')
        elif 'condition_before_outcome' not in facts:
            flags.append('SAME_POSSESSION_ALONE_DOES_NOT_ESTABLISH_ORDER')
    if t['answer_type'] == 'RECORDED_OUTCOME' and ('action' not in facts or 'outcome' not in facts):
        flags.append('ACTION_SPECIFIC_OUTCOME_IDENTITY_INCOMPLETE')
    if t['selected_perspective'] == 'pass_route' and 'action' not in facts:
        flags.append('PASS_ACTION_BINDING_NOT_EXPLICIT_IN_TOY_RECORD')
    if t['selected_perspective'] == 'observed_structure' and not any(
            k in facts and facts[k]['value'] is not None for k in ('hull_area', 'observed_count')):
        flags.append('PROPOSED_STRUCTURE_PERSPECTIVE_NEEDS_AVAILABLE_OBSERVATION')
    if any(f['availability'] == 'UNAVAILABLE' for f in e['evidence']):
        flags.append('MISSING_IS_NOT_FALSE_OR_ZERO')
    if t['intent'] == 'movement' and 'action' not in facts:
        flags.append('MOVEMENT_LABEL_MUST_DESCRIBE_LIMITATION_NOT_A_TRAJECTORY')
    if t['answer_type'] == 'QUALIFIED_MEASUREMENT' and all(
            type(f['value']) not in (int, float) for f in e['evidence']):
        flags.append('NO_NUMERIC_MEASUREMENT_FOR_PROPOSED_ANSWER_TYPE')
    if t['intent'] == 'shape' and not any(k in facts for k in ('observed_count', 'hull_area', 'other_snapshot_area')):
        flags.append('SHAPE_TARGET_WITHOUT_SPATIAL_EVIDENCE')
    if any(word in q for word in ('why', 'prove', 'absence', 'absent')):
        flags.append('EXPLANATION_OF_LIMITATION_VERSUS_UNSUPPORTED_DEMAND_REVIEW')
    runtime = runtime_proposal(e)
    if runtime['single_intent_proposal'] is None:
        flags.append('COARSE_INTENT_REQUIRES_INDEPENDENT_RUNTIME_LABEL')
    if not runtime['selected_perspective_supported']:
        flags.append('PERSPECTIVE_NOT_IN_FROZEN_CONTROLLER_VOCABULARY')
    if t['selected_perspective'] is not None and len(runtime['frozen_perspective_options']) < 2:
        flags.append('SINGLE_CANDIDATE_IS_HOST_CONTROL_NOT_GENUINE_PERSPECTIVE_SELECTION')
    return sorted(set(flags))


def prepare_record(example, partition, overlaps=()):
    e = data.validate_example(example); target = e['target']; flags = example_flags(e)
    if overlaps: flags.append('LEXICAL_OVERLAP_REQUIRES_PARAPHRASE_FAMILY_REVIEW')
    needs_correction = bool(set(flags) & CORRECTION_REQUIRED_FLAGS)
    selected = target['selected_perspective']
    reasons = ['The proposed intent concerns ' + TOPICS[target['intent']] + '.',
               'The selected panels and fact IDs below delimit the proposed response; source existence is not semantic support.']
    if selected:
        reasons.append('Proposed perspective ' + selected + ' is listed as eligible; the reviewer must establish that it matches the requested emphasis and available evidence.')
    else:
        reasons.append('No separate analytical perspective is proposed for this example.')
    relevant = {'pressure': ('under_pressure', 'near_distance'), 'nearby_opponents': ('near_distance',),
                'pass_route': ('action', 'segment_defenders', 'pass_target'),
                'observed_structure': ('observed_count', 'hull_area', 'other_snapshot_area'),
                'unobserved_factors': ('frame_exists', 'actor_visible', 'outcome')}.get(selected, ())
    chosen = [f for f in e['evidence'] if not relevant or f['kind'] in relevant]
    reasons.append('Toy evidence supporting or limiting this proposal: ' + '; '.join(
        f"{f['panel']} {f['id']} {f['kind']}={f['value']!r} ({f['availability']}, {f['unit'] or 'no numeric unit'})"
        for f in chosen) + '. Absence of a relevant fact is not evidence of its opposite.')
    reasons.append('Proposed answer behavior: ' + target['answer_type'] +
                   '; this is a label hypothesis, not a completed assessment of wording or entailment.')
    record = {'version': VERSION, 'example_id': e['example_id'], 'example_sha256': config_hash(e),
        'partition': partition, 'snapshot': deepcopy(e), 'proposed_rationale': reasons,
        'task_support': 'ADJUDICATION_REQUIRED' if needs_correction or overlaps else 'STRUCTURALLY_CONSISTENT_SEMANTICS_UNREVIEWED',
        'uncertainty_or_refusal': {'proposed_answerable': target['answerable'], 'answer_type': target['answer_type'],
            'mandatory_limitations': deepcopy(target['mandatory_limitations']),
            'unavailable_evidence': deepcopy(target['unavailable_evidence'])},
        'machine_flags': sorted(set(flags)), 'overlap_candidates': list(overlaps),
        'runtime_label_review_proposal': runtime_proposal(e),
        'candidate_decision': 'CORRECT' if needs_correction else 'ACCEPT',
        'candidate_decision_authority': 'MACHINE_DRAFT_ONLY_NOT_A_HUMAN_APPROVAL',
        'independent_review': {'version': VERSION, 'example_id': e['example_id'], 'example_sha256': config_hash(e),
                               'decision': None, 'reviewer_identity': None, 'review_receipt': None,
                               'independence_confirmed': False, 'reason': None, 'corrected_example': None,
                               'runtime_target': None},
        'label_state': 'REVIEW_REQUIRED', 'human_review_status': 'NOT_PERFORMED'}
    record['record_id'] = config_hash(record)
    return record


def validate_submission(submission, example, *, reviewer_registry=None, receipt_registry=None):
    """Validate a separately authenticated human submission; never sign one.

    Registries belong to the application host and must be populated by a real
    independent-review process. Model/candidate fields are not registry authority.
    No original example is mutated and no VERIFIED_LABEL is issued here.
    """
    data.validate_example(example)
    fields = {'version', 'example_id', 'example_sha256', 'decision', 'reviewer_identity', 'review_receipt',
              'independence_confirmed', 'reason', 'corrected_example', 'runtime_target'}
    require(type(submission) is dict and set(submission) == fields and submission['version'] == VERSION,
            'INVALID_REVIEW_SUBMISSION')
    require(submission['example_id'] == example['example_id'] and submission['example_sha256'] == config_hash(example),
            'REVIEW_EXAMPLE_SUBSTITUTED')
    require(submission['decision'] in DECISIONS and type(submission['reason']) is str
            and 1 <= len(submission['reason']) <= 2000, 'INCOMPLETE_REVIEW_DECISION')
    reviewer = submission['reviewer_identity']; registry = reviewer_registry or {}; receipts = receipt_registry or {}
    require(type(reviewer) is str and reviewer in registry and submission['independence_confirmed'] is True,
            'AUTHENTICATED_INDEPENDENT_REVIEWER_REQUIRED')
    person = registry[reviewer]
    require(person.get('kind') == 'INDEPENDENT_HUMAN' and person.get('authorized') is True
            and reviewer != example['provenance']['author'], 'INDEPENDENT_HUMAN_REVIEW_REQUIRED')
    receipt = submission['review_receipt']
    content = {k: v for k, v in submission.items() if k != 'review_receipt'}
    require(type(receipt) is str and re.fullmatch('[0-9a-f]{64}', receipt) is not None
            and receipts.get(receipt) == config_hash(content), 'EXTERNAL_REVIEW_RECEIPT_NOT_AUTHENTICATED')
    if submission['decision'] == 'CORRECT':
        corrected = data.validate_example(submission['corrected_example'])
        require(corrected['example_id'] == example['example_id'] and corrected['label_state'] == 'REVIEW_REQUIRED',
                'INVALID_CORRECTION_VERSION')
    else:
        require(submission['corrected_example'] is None, 'UNEXPECTED_CORRECTION')
    if submission['decision'] != 'REJECT':
        resolved = submission['corrected_example'] if submission['decision'] == 'CORRECT' else example
        require(not set(example_flags(resolved)) & CORRECTION_REQUIRED_FLAGS,
                'FLAGGED_EXAMPLE_REQUIRES_CORRECTION_OR_REJECTION')
        target = submission['runtime_target']; proposal = runtime_proposal(resolved)
        require(type(target) is dict and set(target) == {'intent', 'perspective', 'answer_type'}
                and target['intent'] in proposal['frozen_intent_options']
                and target['answer_type'] == resolved['target']['answer_type'], 'INCOMPATIBLE_RUNTIME_TRAINING_LABEL')
        require(proposal['selected_perspective_supported']
                and target['perspective'] == resolved['target']['selected_perspective'],
                'UNSUPPORTED_RUNTIME_PERSPECTIVE_REQUIRES_CORRECTION_OR_REJECTION')
    else:
        require(submission['runtime_target'] is None, 'REJECTED_LABEL_HAS_TRAINING_TARGET')
    return {'example_id': example['example_id'], 'decision': submission['decision'],
            'reviewer_identity': reviewer, 'review_receipt': receipt,
            'status': 'AUTHENTICATED_SUBMISSION_REQUIRES_SEPARATE_LABEL_IMPORT',
            'original_example_mutated': False, 'label_state': 'REVIEW_REQUIRED'}


def reviewed_pair(submission, example, *, stage, reviewer_registry=None, receipt_registry=None):
    """Future human-authenticated export, with the current runtime vocabulary.

    This does not authorize a training run or change the original label state.
    Empty registries deny all current candidates.
    """
    checked = validate_submission(submission, example, reviewer_registry=reviewer_registry, receipt_registry=receipt_registry)
    require(checked['decision'] != 'REJECT' and stage in ('intent', 'perspective', 'answer_type'),
            'REJECTED_OR_UNSUPPORTED_TRAINING_EXPORT')
    resolved = submission['corrected_example'] if checked['decision'] == 'CORRECT' else example
    target = submission['runtime_target']; inputs = data.model_input(resolved)
    if stage == 'perspective':
        require(target['perspective'] is not None, 'NO_REVIEWED_PERSPECTIVE_TARGET')
        inputs['eligible_perspectives'] = runtime_proposal(resolved)['frozen_perspective_options']
        require(len(inputs['eligible_perspectives']) >= 2, 'SINGLE_CANDIDATE_NOT_GENUINE_MODEL_SELECTION')
    return {'input': inputs, 'target': {stage: target[stage]}, 'review_receipt': checked['review_receipt'],
            'messages': messages.training_messages(inputs, {stage: target[stage]}, stage),
            'original_example_sha256': config_hash(example), 'reviewed_example_sha256': config_hash(resolved),
            'training_execution_authorized': False}
