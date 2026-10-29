"""Independently specified requested-outcome coverage, without model inference."""
from tacticscopilot.ai import panel_consistency_repair as policy
from test_integrity_claims import context


def assessment(text):
    packet, observation, registry, proofs = context()
    case = dict(id='synthetic-requested-outcome', track='explain', packet=packet,
                scene_id=None, image_profile='project_schematic')
    reference = dict(observation=observation, required_facts=[
        ['T0', 'action'], ['T0', 'pressure_annotation'], ['T0', 'outcome']])
    record = dict(raw=text, parsed=text, hit_token_cap=False)
    return policy.assess(case, record, reference, registry, proofs)['prose']


def test_true_neighbouring_facts_do_not_cover_omitted_requested_outcome():
    result = assessment('T0 records a Carry. T0 pressure annotation is FALSE.')
    assert not result['requested_fact_coverage']
    assert not result['all_claims_resolved_supported']
    assert result['counts']['CONTRADICTED'] == 0


def test_available_outcome_explicitly_covers_the_third_requested_fact():
    result = assessment('T0 records a Carry. T0 pressure annotation is FALSE. '
                        'T0 recorded outcome is Complete.')
    assert result['requested_fact_coverage']
    assert result['all_claims_resolved_supported']
