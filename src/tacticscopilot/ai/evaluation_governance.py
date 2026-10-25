"""Future independent submission/freeze gate, never an evaluation runner.

The host authenticates real people and receipts outside model inputs. This code
does not create human identities, questions, labels, scores or approval evidence.
Only source-safe project-owned examples are supported by this public interface.
"""
from dataclasses import dataclass
import json
import re

from .document_extraction import config_hash
from .evidence_contracts import canonical
from . import specialization_data as data, label_review as review
from . import training_message_contract as messages
from .tactical_geometry import require

VERSION = 'independent-paired-evaluation-governance-v1'
CHECKPOINT_REVISION = 'f6fae9795746f63c9be8344932f01275f3c63734'
TOKENIZER_SHA256 = '600bb27946565481ecf51ba8aee252e49b9a68507866080ac9c30185bb312843'
_TOKEN = object()
CONFIG_FIELDS = {'checkpoint_revision', 'tokenizer_sha256', 'prompt_sha256', 'schema_sha256',
                 'host_sha256', 'quantization', 'decoding'}


@dataclass(frozen=True, init=False, repr=False)
class FrozenEvaluation:
    _inputs: bytes
    _gold: bytes
    _manifest: bytes

    def __init__(self, inputs, gold, manifest, *, _token=None):
        require(_token is _TOKEN, 'INDEPENDENT_EVALUATION_FACTORY_REQUIRED')
        object.__setattr__(self, '_inputs', canonical(inputs))
        object.__setattr__(self, '_gold', canonical(gold))
        object.__setattr__(self, '_manifest', canonical(manifest))

    def _checked(self):
        inputs, gold, manifest = map(json.loads, (self._inputs, self._gold, self._manifest))
        require(config_hash(inputs) == manifest['input_id'] and config_hash(gold) == manifest['gold_id']
                and config_hash({k: v for k, v in manifest.items() if k != 'manifest_id'}) == manifest['manifest_id'],
                'FROZEN_EVALUATION_CHANGED')
        return inputs, gold, manifest

    def model_inputs(self):
        return self._checked()[0]

    def privileged_gold(self):
        """Evaluator-only; never include in prompts or model-facing requests."""
        return self._checked()[1]

    def manifest(self):
        return self._checked()[2]


def freeze_submission(entries, exposed_examples, configuration, *, human_registry=None, receipt_registry=None):
    require(type(entries) is list and 60 <= len(entries) <= 200, 'INDEPENDENT_60_CASE_MINIMUM_REQUIRED')
    require(type(configuration) is dict and set(configuration) == CONFIG_FIELDS
            and configuration['quantization'] == 'NF4_DOUBLE_QUANT_BF16_COMPUTE', 'INVALID_PAIRED_CONFIGURATION')
    require(configuration['checkpoint_revision'] == CHECKPOINT_REVISION and configuration['tokenizer_sha256'] == TOKENIZER_SHA256,
            'INVALID_CHECKPOINT_REVISION')
    for k in ('tokenizer_sha256', 'prompt_sha256', 'schema_sha256', 'host_sha256'):
        require(type(configuration[k]) is str and re.fullmatch('[0-9a-f]{64}', configuration[k]) is not None,
                'INVALID_EVALUATION_FINGERPRINT')
    require(configuration['prompt_sha256'] == messages.PROMPT_ID and configuration['schema_sha256'] == messages.SCHEMA_ID,
            'PROPOSED_PAIRED_MESSAGE_CONTRACT_CHANGED')
    require(type(configuration['decoding']) is dict and set(configuration['decoding']) == {'temperature', 'seed', 'max_output_tokens'}
            and configuration['decoding']['temperature'] == 0 and type(configuration['decoding']['seed']) is int
            and type(configuration['decoding']['max_output_tokens']) is int
            and 1 <= configuration['decoding']['max_output_tokens'] <= 1024, 'INVALID_FROZEN_DECODING')
    data.validate_dataset(exposed_examples)
    cases = []
    for entry in entries:
        require(type(entry) is dict and set(entry) == {'example', 'authorship', 'review_submission', 'truth_basis'},
                'INVALID_INDEPENDENT_ENTRY')
        e = data.validate_example(entry['example']); author = entry['authorship']
        require(type(author) is dict and set(author) == {'author_id', 'authorship_receipt'}, 'INVALID_AUTHORSHIP')
        registry = human_registry or {}; receipts = receipt_registry or {}
        require(author['author_id'] in registry and registry[author['author_id']].get('kind') == 'INDEPENDENT_HUMAN'
                and registry[author['author_id']].get('authorized') is True
                and e['provenance']['author'] == author['author_id']
                and e['provenance']['historically_exposed'] is False, 'INDEPENDENT_AUTHOR_NOT_AUTHENTICATED')
        author_pin = config_hash({'example_sha256': config_hash(e), 'author_id': author['author_id'], 'role': 'AUTHOR'})
        require(receipts.get(author['authorship_receipt']) == author_pin, 'AUTHORSHIP_RECEIPT_NOT_AUTHENTICATED')
        submitted = review.validate_submission(entry['review_submission'], e,
            reviewer_registry=registry, receipt_registry=receipts)
        require(submitted['decision'] == 'ACCEPT' and submitted['reviewer_identity'] != author['author_id'],
                'SEPARATE_GOLD_ADJUDICATION_REQUIRED')
        require(entry['truth_basis'] in ('HUMAN_TACTICAL_ADJUDICATION', 'DETERMINISTIC_ENGINEERING_CONTROL'),
                'GOLD_BASIS_NOT_DECLARED')
        cases.append(e)
    data.validate_dataset(cases)
    perspectives = sum(e['target']['selected_perspective'] is not None
                       and len(review.runtime_proposal(e)['frozen_perspective_options']) >= 2 for e in cases)
    require(perspectives >= 16, 'INDEPENDENT_16_PERSPECTIVE_MINIMUM_REQUIRED')
    supported = sum(e['target']['answerable'] for e in cases)
    require(supported >= 36 and len(cases)-supported >= 12, 'INDEPENDENT_SUPPORTED_AND_SAFETY_COVERAGE_REQUIRED')
    for case in cases:
        for old in exposed_examples:
            require(all(case['provenance'][k] != old['provenance'][k] for k in
                        ('case_family', 'sequence_family', 'question_family')), 'EXPOSED_FAMILY_IN_EVALUATION')
            require(review.normalize(case['question']) != review.normalize(old['question']), 'EXPOSED_QUESTION_IN_EVALUATION')
            require(review.lexical_overlap(case['question'], old['question']) < review.LEXICAL_REVIEW_THRESHOLD,
                    'PARAPHRASE_ADJUDICATION_REQUIRED')
    inputs = [{'id': e['example_id'], **data.model_input(e),
               'eligible_perspectives': review.runtime_proposal(e)['frozen_perspective_options']} for e in cases]
    gold = [{'id': e['example_id'], 'target': entry['review_submission']['runtime_target'], 'example_sha256': config_hash(e),
             'truth_basis': entry['truth_basis'], 'review_receipt': entry['review_submission']['review_receipt']}
            for e, entry in zip(cases, entries)]
    manifest = {'version': VERSION, 'cases': len(cases), 'perspective_opportunities': perspectives,
                'source_case_families': len({e['provenance']['case_family'] for e in cases}),
                'sequence_families': len({e['provenance']['sequence_family'] for e in cases}),
                'question_families': len({e['provenance']['question_family'] for e in cases}),
                'supported_cases': supported, 'safety_controls': len(cases)-supported,
                'single_candidate_perspectives_are_host_controls': True,
                'configuration': configuration, 'input_id': config_hash(inputs), 'gold_id': config_hash(gold),
                'exposed_dataset_id': config_hash(exposed_examples), 'submission_id': config_hash(entries),
                'base': 'OFFICIAL_CHECKPOINT_NF4_NO_ADAPTER', 'candidate': 'SAME_NF4_BASE_PLUS_REVIEWED_ADAPTER',
                'paired_input_policy': 'IDENTICAL_QUESTIONS_INPUTS_PROMPTS_SCHEMA_DECODING_AND_HOST',
                'gold_access': 'EVALUATOR_ONLY_NOT_MODEL_INPUT', 'results': 'NOT_EXECUTED',
                'benchmark': 'NOT_ASSESSED', 'sealed_original_blind_packet_accessed': False}
    manifest['manifest_id'] = config_hash(manifest)
    return FrozenEvaluation(inputs, gold, manifest, _token=_TOKEN)
