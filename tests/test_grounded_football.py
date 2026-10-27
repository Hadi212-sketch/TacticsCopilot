"""Public engineering controls; no private football evaluation gold."""
from copy import deepcopy
import pytest
from tacticscopilot.ai import grounded_football as g


def case(name='a', split='train'):
    return {'id': name, 'split': split, 'packet': {'scope': ['T0'], 'events': [
        {'panel': 'T0', 'event_uuid': 'controlled-source-event', 'action': 'Carry',
         'pressure_annotation': False, 'location': [21.5, 37], 'possession': 42}]},
        'lineage': {'parent_scenario': 'engineering-parent'}}


def distinct(c):
    c['packet']['events'][0]['event_uuid'] = c['id']
    c['packet']['events'][0]['location'][0] += len(c['id'])
    c['lineage']['parent_scenario'] = c['id']
    return c


def test_changed_ids_do_not_hide_reused_evidence():
    a = case(); b = case('bbbb', 'evaluation')
    b['packet']['events'][0]['event_uuid'] = 'different-id'
    b['lineage']['parent_scenario'] = 'different-label'
    assert not g.audit_partitions([a, b])['passed']
    assert len(g.connected_groups([a, b])) == 1


def test_aliases_whitespace_numeric_format_and_possession_numbering():
    a = case(); b = deepcopy(a)
    event = b['packet']['events'][0]
    event['event_type'] = ' Carry '; event.pop('action')
    event['under_pressure'] = 'FALSE'; event.pop('pressure_annotation')
    event['location'] = ['21.5000', 37.0]; event['possession'] = 999
    assert g.packet_content(a['packet']) == g.packet_content(b['packet'])


@pytest.mark.parametrize('value', [False, None, True])
def test_false_missing_true_never_collapse(value):
    base = case()['packet']; other = deepcopy(base)
    other['events'][0]['pressure_annotation'] = value
    assert (g.packet_content(base) == g.packet_content(other)) is (value is False)


def test_partial_scope_reuse_is_related():
    a = case(); b = distinct(case('different', 'evaluation'))
    b['packet']['events'].append(deepcopy(a['packet']['events'][0]))
    b['packet']['scope'].append('T1')
    assert not g.audit_partitions([a, b])['passed']


@pytest.mark.parametrize('edge', ['parent_scenario', 'counterfactual_group', 'question_variant_group',
    'render_ancestry', 'image_ancestors', 'source_claim_anchors',
    'target_disclosing_literature', 'source_geometry_digests'])
def test_ancestry_and_source_claim_edges(edge):
    a = distinct(case('aaaa')); b = distinct(case('bbbbbbbb', 'evaluation'))
    a['lineage'][edge] = b['lineage'][edge] = ['shared-controlled-origin']
    assert not g.audit_partitions([a, b])['passed']


def test_same_actual_source_event_survives_changed_content_and_revision():
    a = case(); b = distinct(case('bbbb', 'evaluation'))
    b['packet']['events'][0]['event_uuid'] = a['packet']['events'][0]['event_uuid']
    b['packet']['source_revision'] = 'new'
    assert not g.audit_partitions([a, b])['passed']


def test_distinct_contexts_may_share_a_football_class():
    a = distinct(case('aaaa')); b = distinct(case('bbbbbbbb', 'evaluation'))
    assert g.audit_partitions([a, b])['passed']


def test_transitive_groups_precede_split_assignment():
    a = distinct(case('aaaa')); b = distinct(case('bbbbbbbb')); c = distinct(case('cccccccccccc'))
    a['lineage']['counterfactual_group'] = b['lineage']['counterfactual_group'] = 'ab'
    b['lineage']['source_claim_anchors'] = c['lineage']['source_claim_anchors'] = ['bc']
    assert len(g.connected_groups([a, b, c])) == 1


def test_empty_sources_and_duplicate_ids_fail():
    with pytest.raises(ValueError, match='NO_SOURCE'): g.evidence_tokens({'id': 'empty'})
    with pytest.raises(ValueError, match='DUPLICATE'): g.connected_groups([case(), case()])


@pytest.mark.parametrize('value', [float('nan'), float('inf'), 'NaN'])
def test_nonfinite_evidence_rejected(value):
    with pytest.raises(ValueError, match='NONFINITE'): g.canonical({'distance': value})


def test_conflicting_aliases_rejected():
    with pytest.raises(ValueError, match='CONFLICTING'): g.canonical({'action': 'Pass', 'event_type': 'Carry'})


def test_unknown_semantic_fields_not_erased():
    a = {'action': 'Pass', 'custom_observation': 'available'}
    assert g.canonical(a) != g.canonical(dict(a, custom_observation='missing'))


def test_numeric_coordinates_order_and_units_retained():
    assert g.canonical([1, 2]) != g.canonical([2, 1])
    assert g.canonical({'unit': 'metres'}) != g.canonical({'unit': 'diagram_units'})


def test_repetition_diagnostic_is_not_a_truth_judge():
    assert g.repeat_diagnostic('A fact. A fact. A fact.')['duplicate_occurrences'] == 2


@pytest.mark.parametrize('verdict', ['CONTRADICTED', 'UNSUPPORTED_ASSERTION', 'INDETERMINATE'])
def test_unverified_claim_blocks_publication_without_model_credit(verdict):
    result = g.publication_gate(plan_verdicts=['SUPPORTED_BY_SOURCE'], prose_verdicts=[verdict], authenticated_source=True)
    assert not result['eligible'] and not result['model_correctness_credit']


def test_claims_cannot_authenticate_their_own_source():
    assert not g.publication_gate(plan_verdicts=['SUPPORTED_BY_SOURCE'], prose_verdicts=['SUPPORTED_BY_IMAGE'])['eligible']
