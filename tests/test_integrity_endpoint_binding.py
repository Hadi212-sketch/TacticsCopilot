"""New synthetic sources must bind endpoints to the action subject and event."""
from copy import deepcopy

import pytest

from tacticscopilot.ai import integrity_proofs as proofs
from test_integrity_proofs import source


def anchored(action):
    result = source()
    result['action'] = action
    result['location'] = [10, 10]
    result['endpoints']['unit'] = proofs.UNIT
    if action == 'Pass':
        result['entities']['ball'] = {
            'event_uuid': 'unit-event', 'role': 'ball', 'position': [10, 10]
        }
    return result


@pytest.mark.parametrize('action', ['Pass', 'Carry'])
def test_anchored_action_endpoints_are_usable(action):
    registry = proofs.strict_project_owned_registry({'unit-event': anchored(action)})
    proof = proofs.make_proof(registry, 'unit-event', 'endpoint_displacement', ['T0'])
    assert proofs.verify_proof(proof, registry, ['T0'])['valid']
    assert proof['endpoint_subject'] == ('ball' if action == 'Pass' else 'actor')


@pytest.mark.parametrize('action', ['Pass', 'Carry'])
def test_recomputed_distance_does_not_authenticate_a_wrong_event_start(action):
    item = anchored(action)
    item['endpoints']['start'] = [15, 10]
    with pytest.raises(ValueError, match='ENDPOINT_EVENT_LOCATION_MISMATCH'):
        proofs.strict_project_owned_registry({'unit-event': item})


def test_a_matching_event_location_does_not_fix_the_wrong_carry_actor():
    item = anchored('Carry')
    item['location'] = item['endpoints']['start'] = [15, 10]
    with pytest.raises(ValueError, match='CARRY_ACTOR_ENDPOINT_MISMATCH'):
        proofs.strict_project_owned_registry({'unit-event': item})


def test_a_matching_event_location_does_not_fix_the_wrong_pass_ball():
    item = anchored('Pass')
    item['location'] = item['endpoints']['start'] = [15, 10]
    with pytest.raises(ValueError, match='PASS_BALL_ENDPOINT_MISMATCH'):
        proofs.strict_project_owned_registry({'unit-event': item})


@pytest.mark.parametrize('field', ['location', 'unit'])
def test_strict_mode_requires_independent_anchor_and_units(field):
    item = anchored('Pass')
    del (item if field == 'location' else item['endpoints'])[field]
    with pytest.raises(ValueError, match='ENDPOINT_EVENT_LOCATION_REQUIRED|ENDPOINT_UNIT'):
        proofs.strict_project_owned_registry({'unit-event': item})


def test_unrelated_unit_is_rejected_even_for_a_legacy_registry():
    item = anchored('Pass')
    item['endpoints']['unit'] = 'metres'
    with pytest.raises(ValueError, match='ENDPOINT_UNIT'):
        proofs.project_owned_registry({'unit-event': item})


def test_duplicate_ball_is_not_a_unique_pass_subject():
    item = anchored('Pass')
    item['entities']['second-ball'] = deepcopy(item['entities']['ball'])
    with pytest.raises(ValueError, match='MULTIPLE_SYNTHETIC_BALLS'):
        proofs.strict_project_owned_registry({'unit-event': item})
