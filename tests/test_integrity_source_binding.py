from copy import deepcopy

from tacticscopilot.ai import integrity_claims, integrity_data, integrity_proofs
from test_integrity_proofs import source


def packet_and_registry():
    item = source()
    item.update(source_record_id='unit-event', frame='available', possession=1,
                location=[10, 10], recorded_recipient='source-participant')
    registry = integrity_proofs.project_owned_registry({'unit-event': item})
    packet = integrity_data.permitted_packet({'unit-event': item}, ['unit-event'], recipient=True)
    return packet, registry


def test_recorded_recipient_must_match_the_source_event():
    packet, registry = packet_and_registry()
    assert integrity_claims._source_binding(packet, registry)
    packet['events'][0]['recorded_recipient'] = 'invented-participant'
    assert not integrity_claims._source_binding(packet, registry)


def test_invented_team_or_tracking_availability_is_not_bound_evidence():
    packet, registry = packet_and_registry()
    for field in ('whole_team_observed', 'continuous_identity', 'causal_evidence'):
        edited = deepcopy(packet)
        edited['availability'][field] = True
        assert not integrity_claims._source_binding(edited, registry)
    packet['events'][0]['recorded_team'] = [{'role': 'defence', 'position': [20, 10]}]
    assert not integrity_claims._source_binding(packet, registry)


def test_recipient_availability_requires_a_real_scoped_record():
    item = source()
    item.update(source_record_id='unit-event', frame='available', possession=1, location=[10, 10])
    registry = integrity_proofs.project_owned_registry({'unit-event': item})
    packet = integrity_data.permitted_packet({'unit-event': item}, ['unit-event'], recipient=True)
    assert not integrity_claims._source_binding(packet, registry)


def test_selected_scope_cannot_gain_an_unrepresented_or_duplicate_panel():
    packet, registry = packet_and_registry()
    for scope in (['T0', 'T1'], ['T0', 'T0'], ['T1']):
        edited = deepcopy(packet)
        edited['scope'] = scope
        assert not integrity_claims._source_binding(edited, registry)


def test_limitations_cannot_be_attributed_to_an_unselected_panel():
    packet, registry = packet_and_registry()
    for kind, value in (('formation', 'unavailable'), ('missing_not_zero', 'yes'),
                        ('flag_not_physics', 'yes'), ('complete_not_goal', 'yes'),
                        ('recipient', 'unavailable'), ('identity', 'unavailable'),
                        ('trajectory', 'unavailable'), ('cause', 'unavailable'),
                        ('hypothesis', 'unobserved_alternatives_remain')):
        claim = {'panel': 'T1', 'kind': kind, 'value': value}
        result = integrity_claims.verify_typed(claim, packet, None, registry)
        assert result['verdict'] not in integrity_claims.SUPPORTED


def test_unscoped_general_limitation_is_distinct_from_a_wrong_panel():
    packet, registry = packet_and_registry()
    claim = {'panel': None, 'kind': 'trajectory', 'value': 'unavailable'}
    assert integrity_claims.verify_typed(claim, packet, None, registry)['verdict']=='SUPPORTED_BY_SOURCE'
