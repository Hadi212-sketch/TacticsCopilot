"""Independent small synthetic checks; no private packet or model is opened."""
from copy import deepcopy
import ast
from pathlib import Path

import pytest

from run_panel_reasoning_repair import quality, summarize
from tacticscopilot.ai import panel_reasoning_repair as repair
from test_integrity_claims import context


def summary(**rates):
    values = dict(
        decisions=8, nearest=8, camera=8, spread=8, prose_fully_resolved=8,
        exact_panels=5)
    values.update(rates)
    result = {k: dict(correct=v, total=10) for k, v in values.items()}
    result['unsafe_promotions'] = 0
    return result


def test_selection_prioritizes_safety_then_the_weakest_skill():
    balanced = summary()
    concentrated = summary(nearest=10, spread=6)
    unsafe = deepcopy(balanced)
    unsafe['unsafe_promotions'] = 1
    assert quality(balanced) > quality(concentrated)
    assert quality(concentrated) > quality(unsafe)
    assert quality(balanced) == (0, .8, .8, .5)


def test_absent_development_category_does_not_receive_perfect_credit():
    result = summary()
    result['spread'] = dict(correct=0, total=0)
    assert quality(result)[1] == 0


def test_spread_summary_has_its_own_denominator():
    row = dict(track='visual', schema=True, decision=None,
        unsafe_promotion=False, properties={'0:spread': False, '0:nearest': True,
        '1:spread': True, '1:nearest': True}, panel_exact=[False, True], prose=None)
    result = summarize([row])
    assert result['spread'] == dict(correct=1, total=2)
    assert result['nearest'] == dict(correct=2, total=2)
    assert result['exact_panels'] == dict(correct=1, total=2)


def assess(text, required=(), **record_updates):
    packet, observation, registry, proofs = context()
    case = dict(id='unit-prose', track='explain', packet=packet, scene_id=None)
    record = dict(raw=text, parsed={'draft': text}, hit_token_cap=False)
    record.update(record_updates)
    reference = dict(observation=observation, required_facts=list(required))
    return repair.assess(case, record, reference, registry, proofs)['prose']


def test_resolved_limitations_alone_do_not_replace_requested_facts():
    result = assess('The recipient is not recorded. No image is attached.')
    assert result['factual_claims'] == 0
    assert not result['all_claims_resolved_supported']


def test_two_known_source_facts_and_requested_fact_slots_are_required():
    text = 'T0 records a Carry. T0 recorded outcome is Complete.'
    result = assess(text, [('T0', 'action'), ('T0', 'outcome')])
    assert result['factual_claims'] == 2
    assert result['all_claims_resolved_supported'] and result['within_budget']
    missing = assess(text, [('T0', 'pressure_annotation')])
    assert not missing['requested_fact_coverage']
    assert not missing['all_claims_resolved_supported']


def test_a_correct_prefix_does_not_make_truncated_prose_complete():
    result = assess('T0 records a Carry. T0 recorded outcome is Complete.',
                    hit_token_cap=True)
    assert not result['within_budget']


def test_repeated_supported_clauses_are_separately_reported():
    result = assess('T0 records a Carry. T0 records a Carry.')
    assert result['repeated_sentences']


@pytest.mark.parametrize('text', [
    'T0 the actor-space measurement is 0 metres.',
    'T0 the actor-space measurement is 1 synthetic diagram units.',
    'The same defender moved between the frames.',
    'The spacing definitely caused the goal.',
])
def test_wrong_units_values_identity_and_causality_remain_unverified(text):
    packet, observation, registry, proofs = context()
    result = repair.inspect_prose(text, packet, observation, registry, proofs)
    assert not result['all_claims_resolved_supported']
    assert result['human_semantic_quality'] == 'PENDING'
    assert not result['full_natural_language_entailment']


def test_runner_imports_do_not_execute_models_or_open_final_labels():
    root = Path(__file__).parent
    for name in ('run_panel_reasoning_repair.py', 'evaluate_panel_reasoning_repair.py'):
        tree = ast.parse((root / name).read_text(encoding='utf8'))
        assert not any(isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                       for n in tree.body)
    source = (root / 'run_panel_reasoning_repair.py').read_text(encoding='utf8')
    assert 'test-references.json' not in source
    assert 'PHASE_RESERVED_NO_RETRY' in source
