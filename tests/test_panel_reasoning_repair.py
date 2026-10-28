from copy import deepcopy
import pytest
from test_integrity_claims import context
from tacticscopilot.ai import panel_reasoning_repair as p


@pytest.mark.parametrize('text',[
    'The recipient is not recorded.',
    'The pass recipient was not identified.',
    'Anonymous snapshots do not establish continuous player tracks.',
    'T0 orange outline is open.',
    'No image is attached.',
])
def test_complete_negative_and_visual_aliases_bind_to_actual_reference(text):
    packet,obs,registry,proofs=context();before=deepcopy((packet,obs))
    result=p.inspect_prose(text,packet,obs,registry,proofs,has_image=False)
    assert result['all_claims_resolved_supported']
    assert (packet,obs)==before and result['human_semantic_quality']=='PENDING'
    assert not result['publication_authorized']


@pytest.mark.parametrize('text',[
    'The recipient is not recorded and the same defender moved.',
    'No image is attached but the spacing caused the goal.',
    'The source flag proves there was no pressure.',
    'T0 orange outline is closed.',
    'The recipient is not recorded. The same player received the pass.',
])
def test_negation_never_excuses_neighbouring_unsupported_or_wrong_assertions(text):
    packet,obs,registry,proofs=context()
    assert not p.inspect_prose(text,packet,obs,registry,proofs)['all_claims_resolved_supported']


def test_no_registry_or_missing_flag_cannot_authenticate_a_limit():
    packet,obs,registry,proofs=context()
    assert not p.inspect_prose('The recipient is not recorded.',packet,obs,None,proofs)['all_claims_resolved_supported']
    packet['availability'].pop('recipient_recorded')
    assert not p.inspect_prose('The recipient is not recorded.',packet,obs,registry,proofs)['all_claims_resolved_supported']


def test_actual_attachment_and_real_rendering_profile_are_not_synthetic_guesses():
    packet,obs,registry,proofs=context()
    assert not p.inspect_prose('No image is attached.',packet,obs,registry,proofs,has_image=True)['all_claims_resolved_supported']
    assert not p.inspect_prose('T0 orange outline is open.',packet,obs,registry,proofs,profile='football_storyboard')['all_claims_resolved_supported']


def test_attribute_targets_are_training_only_and_do_not_supply_answers_in_prompts():
    case=dict(track='attribute',attribute='nearest',question='Find the closest mark direction.',packet=None)
    messages=p.messages(case,['invented.png'])
    assert 'permitted value' in messages[0]['content']
    assert p.target({'attribute':{'label':'T0','nearest':'below'}},'attribute')=='{"label":"T0","nearest":"below"}'
    with pytest.raises(ValueError):p.target({'attribute':{'label':'T0','nearest':'guaranteed goal'}},'attribute')


@pytest.mark.parametrize('text',[
    'T0 shows four blue defender marks.',
    'The defender closest to the actor in T0 is on its left.',
    'T0 the observed group is wide.',
    'T0 the ball is visible.',
])
def test_football_style_never_inherits_the_schematic_pixel_oracle(text):
    packet,obs,registry,proofs=context()
    result=p.inspect_prose(text,packet,obs,registry,proofs,profile='football_storyboard')
    assert not result['all_claims_resolved_supported']
    assert all(r['verdict']=='INDETERMINATE'for r in result['claims'])
    assert all('SEPARATE_PROFILE_REFERENCE' in r['reason']for r in result['claims'])


def test_football_profile_preserves_recorded_facts_without_claiming_pixel_entailment():
    packet,obs,registry,proofs=context()
    result=p.inspect_prose('T0 records a Carry. The recipient is not recorded.',
        packet,obs,registry,proofs,profile='football_storyboard')
    assert result['all_claims_resolved_supported']
    assert not result['full_natural_language_entailment']
    with pytest.raises(ValueError,match='UNKNOWN_IMAGE_PROFILE'):
        p.inspect_prose('T0 records a Carry.',packet,obs,registry,proofs,profile='guessed')
