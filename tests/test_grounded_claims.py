"""Claim-level binding controls, separate from experimental football labels."""
from copy import deepcopy
import pytest
from tacticscopilot.ai import grounded_claims as c


def fixture():
    p = {'scope': ['T0', 'T1'], 'events': [
        {'panel': 'T0', 'action': 'Carry', 'outcome': 'Complete', 'pressure_annotation': 'FALSE', 'possession': 5},
        {'panel': 'T1', 'action': 'Pass', 'outcome': 'Incomplete', 'pressure_annotation': 'TRUE', 'possession': 9}],
        'geometry': [{'panel': 'T0', 'kind': 'actor_space', 'availability': 'AVAILABLE', 'value': 0, 'unit': 'diagram_units'}],
        'availability': {'continuous_identity': False, 'whole_team_observed': False, 'recipient_recorded': False, 'causal_evidence': False}}
    v = {'scene': 'pitch', 'panels': [{'label': 'T0', 'defenders': 4, 'attackers': 1,
        'actor': 'yes', 'ball': 'yes', 'nearest': 'left', 'route': 'clear', 'spread': 'wide', 'boundary': 'open'}]}
    return p, v


@pytest.mark.parametrize('kind,value,expected', [
    ('action', 'Carry', 'SUPPORTED_BY_SOURCE'), ('action', 'Pass', 'CONTRADICTED'),
    ('outcome', 'Goal', 'CONTRADICTED'), ('pressure_annotation', 'FALSE', 'SUPPORTED_BY_SOURCE'),
    ('pressure_annotation', 'NOT_RECORDED', 'CONTRADICTED'),
    ('defenders', 4, 'SUPPORTED_BY_IMAGE'), ('defenders', 5, 'CONTRADICTED'),
    ('defenders', True, 'CONTRADICTED'), ('nearest', 'left', 'SUPPORTED_BY_IMAGE'),
    ('route', 'near', 'CONTRADICTED'), ('actor', 'no', 'CONTRADICTED'),
    ('recipient', 'known', 'UNSUPPORTED_ASSERTION'), ('recipient', 'unavailable', 'SUPPORTED_BY_SOURCE'),
    ('identity', 'same_player', 'UNSUPPORTED_ASSERTION'), ('trajectory', 'continuous', 'UNSUPPORTED_ASSERTION'),
    ('cause', 'verified', 'UNSUPPORTED_ASSERTION'), ('cause', 'unavailable', 'SUPPORTED_BY_SOURCE'),
    ('citation', '[E900]', 'UNSUPPORTED_ASSERTION'),
    ('hypothesis', 'route_may_offer_space', 'QUALIFIED_INTERPRETATION'),
    ('hypothesis', 'route_may_constrain', 'INDETERMINATE')])
def test_typed_claim(kind, value, expected):
    p, v = fixture()
    assert c.verify_typed({'panel': 'T0', 'kind': kind, 'value': value}, p, v)['verdict'] == expected


def test_zero_is_not_unavailable_and_units_cannot_change():
    p, v = fixture(); claim = {'panel': 'T0', 'kind': 'measurement', 'value': {'quantity': 'actor_space', 'value': 0, 'unit': 'diagram_units'}}
    assert c.verify_typed(claim, p, v)['verdict'] == 'SUPPORTED_BY_SOURCE'
    claim['value']['unit'] = 'metres'
    assert c.verify_typed(claim, p, v)['verdict'] == 'CONTRADICTED'
    p['geometry'][0]['availability'] = 'UNAVAILABLE'
    assert c.verify_typed(claim, p, v)['verdict'] == 'UNSUPPORTED_ASSERTION'


def test_scope_and_missing_observations_never_inherit_evidence():
    p, v = fixture()
    assert c.verify_typed({'panel': 'T2', 'kind': 'outcome', 'value': 'Complete'}, p, v)['verdict'] == 'UNSUPPORTED_ASSERTION'
    assert c.verify_typed({'panel': 'T1', 'kind': 'defenders', 'value': 4}, p, v)['verdict'] == 'UNSUPPORTED_ASSERTION'


@pytest.mark.parametrize('relation,expected', [('same_possession_context', 'CONTRADICTED'),
    ('comparison_only', 'SUPPORTED_BY_SOURCE'), ('contributing_factor', 'UNSUPPORTED_ASSERTION')])
def test_cross_possession_relations(relation, expected):
    p, v = fixture()
    assert c.verify_typed({'panel': 'T0', 'kind': 'relationship', 'value': {'other_panel': 'T1', 'relation': relation}}, p, v)['verdict'] == expected


def test_missing_possession_is_not_same_possession():
    p, v = fixture(); p['events'][1]['possession'] = None
    assert c.verify_typed({'panel': 'T0', 'kind': 'relationship', 'value': {'other_panel': 'T1', 'relation': 'same_possession_context'}}, p, v)['verdict'] == 'UNSUPPORTED_ASSERTION'


def test_plan_not_corrected_and_duplicate_claims_rejected():
    p, v = fixture(); claim = {'panel': 'T0', 'kind': 'action', 'value': 'Pass'}
    plan = {'decision': {'task': 'outside', 'support': 'answer', 'focus': 'outcome'}, 'claims': [claim], 'limitations': ['no_tracking']}
    original = deepcopy(plan); out = c.verify_plan(plan, p, v)
    assert not out['all_facts_supported'] and plan == original
    assert out['raw_decision'] == original['decision'] and not out['model_success_from_host_veto']
    plan['claims'].append(claim)
    with pytest.raises(ValueError, match='DUPLICATE'): c.verify_plan(plan, p, v)


def test_missing_limitation_not_implicitly_authentic():
    p, v = fixture(); p['availability']['continuous_identity'] = True
    plan = {'decision': {'task': 'movement', 'support': 'qualified', 'focus': 'evidence_limit'},
            'claims': [{'panel': 'T0', 'kind': 'action', 'value': 'Carry'}], 'limitations': ['no_tracking']}
    assert not c.verify_plan(plan, p, v)['all_facts_supported']


@pytest.mark.parametrize('text,verdict', [
    ('T0 records a Carry with outcome Complete.', 'SUPPORTED_BY_SOURCE'),
    ('At T0, the recorded action was Carry.', 'SUPPORTED_BY_SOURCE'),
    ('T0 contains four visible blue defenders.', 'SUPPORTED_BY_IMAGE'),
    ('T0: the closest defender lies to the left of the actor.', 'SUPPORTED_BY_IMAGE'),
    ('T0 the ball marker is not visible.', 'CONTRADICTED'),
    ('T0 the route appears near.', 'CONTRADICTED'),
    ('T0 the observed group is compact.', 'CONTRADICTED'),
    ('T0 records a Carry and the recipient was the striker.', 'INDETERMINATE'),
    ('T0 the record proves a cause.', 'UNSUPPORTED_ASSERTION'),
    ('The arrangement is perhaps a clever solution.', 'INDETERMINATE')])
def test_prose_verdict_and_unresolved_coverage(text, verdict):
    p, v = fixture(); result = c.inspect_prose(text, p, v)
    assert result['counts'][verdict] > 0
    if verdict in ('CONTRADICTED', 'UNSUPPORTED_ASSERTION', 'INDETERMINATE'):
        assert not result['all_resolved_supported']


def test_repeated_sentences_remain_present():
    p, v = fixture(); result = c.inspect_prose('T0 records a Carry. T0 records a Carry. T0 records a Carry.', p, v)
    assert len(result['claims']) == 3 and result['repetition']['duplicate_occurrences'] == 2


def test_mixed_fact_and_error_not_certified():
    p, v = fixture()
    result = c.inspect_prose('T0 records a Carry. T0 shows two blue defender marks.', p, v)
    assert result['counts']['SUPPORTED_BY_SOURCE'] == 1 and result['counts']['CONTRADICTED'] == 1
    assert not result['all_resolved_supported']
