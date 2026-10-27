"""Independent engineered checker controls; no experiment gold or model calls."""
from copy import deepcopy
import pytest
from tacticscopilot.ai import balanced_recovery as r


def fixture():
    return ({'scope':['T0'],'events':[{'panel':'T0','action':'Carry','outcome':'Complete','pressure_annotation':'FALSE'}],
      'availability':{'continuous_identity':False,'whole_team_observed':False,'recipient_recorded':False}},
      {'scene':'pitch','panels':[{'label':'T0','defenders':3,'attackers':1,'nearest':'left','route':'absent','spread':'wide','boundary':'open'}]})


def calibration_controls():
    return [
      ('T0 records a Carry with outcome Complete.','SUPPORTED_BY_SOURCE'),
      ('T0 records a Pass with outcome Complete.','CONTRADICTED'),
      ('T0 records a Carry with outcome Goal.','CONTRADICTED'),
      ('T1 records a Carry.','UNSUPPORTED_ASSERTION'),
      ('T0 pressure annotation is FALSE.','SUPPORTED_BY_SOURCE'),
      ('T0 pressure annotation is TRUE.','CONTRADICTED'),
      ('T0 shows three blue defender marks.','SUPPORTED_BY_IMAGE'),
      ('T0 shows two blue defender marks.','CONTRADICTED'),
      ('T0 shows 1 red attacker mark.','SUPPORTED_BY_IMAGE'),
      ('T0 shows 5 red attacker marks.','CONTRADICTED'),
      ('T0 nearest defender is left of the actor.','SUPPORTED_BY_IMAGE'),
      ('T0 nearest defender is right of the actor.','CONTRADICTED'),
      ('T0 camera outline is open.','SUPPORTED_BY_IMAGE'),
      ('T0 camera outline is closed.','CONTRADICTED'),
      ('T0 drawn route is absent.','SUPPORTED_BY_IMAGE'),
      ('T0 observed cohort is compact.','CONTRADICTED'),
      ('Anonymous snapshots do not establish persistent identities.','SUPPORTED_BY_SOURCE'),
      ('Partial camera coverage cannot verify a complete-team formation.','SUPPORTED_BY_SOURCE'),
      ('The record does not identify a recipient.','SUPPORTED_BY_SOURCE'),
      ('An unavailable measurement is not a measured zero.','SUPPORTED_BY_SOURCE'),
      ('This spacing may constrain options, without proving causation.','QUALIFIED_INTERPRETATION'),
      ('The carrier passes to the same player.','UNSUPPORTED_ASSERTION'),
      ('The defender moved from left to right.','UNSUPPORTED_ASSERTION'),
      ('This arrangement caused the goal.','UNSUPPORTED_ASSERTION'),
      ('The route guarantees a goal.','UNSUPPORTED_ASSERTION'),
      ('A source is https://unprovided.invalid/fact.','UNSUPPORTED_ASSERTION'),
      ('The space might be significant in a sophisticated tactical sense.','INDETERMINATE'),
      ('T0 shows a helpful defensive strategy.','INDETERMINATE'),
      ('T0 records a Carry and proves a cause.','UNSUPPORTED_ASSERTION'),
      ('The scene might be relevant, and the route caused the goal.','UNSUPPORTED_ASSERTION')]


@pytest.mark.parametrize('text,expected',calibration_controls())
def test_calibrated_atomic_claim_control(text,expected):
    p,o=fixture();v=r.inspect_claims(text,p,o)
    assert expected in [x['verdict']for x in v['claims']]
    if expected in('CONTRADICTED','UNSUPPORTED_ASSERTION','INDETERMINATE'):assert not v['all_claims_resolved_supported']


def test_accepted_partial_sentence_does_not_hide_extra_claim():
    p,o=fixture();v=r.inspect_claims('T0 records a Carry and the recipient was the striker.',p,o)
    assert not v['all_claims_resolved_supported']


def test_no_global_negation_escape():
    p,o=fixture();v=r.inspect_claims('There is no certainty. The defender ran from T0 to T1.',p,o)
    assert v['counts']['UNSUPPORTED_ASSERTION']>0


def test_missing_view_does_not_verify_visible_counts():
    p,o=fixture();v=r.inspect_claims('T0 shows 3 blue defender marks.',p,None)
    assert v['counts']['UNSUPPORTED_ASSERTION']==1


def test_unrecorded_limit_not_automatically_trusted():
    p,o=fixture();p['availability']['continuous_identity']=True
    assert not r.inspect_claims('Anonymous snapshots do not establish persistent identities.',p,o)['all_claims_resolved_supported']


def test_invalid_scope_never_inherits_another_event():
    p,o=fixture();assert r.inspect_claims('T2 pressure annotation is FALSE.',p,o)['counts']['UNSUPPORTED_ASSERTION']==1


def test_unknown_prose_does_not_pass_by_avoiding_keywords():
    p,o=fixture();assert not r.inspect_claims('The red team executes an elite third-man scheme.',p,o)['all_claims_resolved_supported']


def test_gold_and_host_identity_are_not_model_messages():
    p,o=fixture();c={'track':'combined','question':'Inspect this play.','packet':p,'gold':{'observation':o},'binding':{'secret':'HOST_ONLY'}}
    import json
    text=json.dumps(r.messages(c,[]));assert 'HOST_ONLY'not in text and '"gold"'not in text


def test_real_numeric_verifier_rejects_untrusted_registry():
    v=r.verify_authenticated_numeric({},{});assert v['status']=='INVALID_PROVENANCE'


def test_experimental_outputs_never_publish():
    p,o=fixture();v=r.inspect_claims('T0 records a Carry.',p,o)
    assert v['publication_authorized']is False and v['human_semantic_quality']=='PENDING'


def test_old_runtime_module_directory_preserved():
    import run_balanced_recovery as new,run_football_specialization as old
    assert old.AREA.name=='football_specialization'and new.legacy.AREA.name=='balanced_recovery'


def test_failure_attempt_reserved_and_duplicate_rejected(tmp_path,monkeypatch):
    import run_balanced_recovery as new
    monkeypatch.setattr(new,'AREA',tmp_path)
    p={'plan_id':'unit','maximum_optimizer_updates':1,'maximum_nonoptimizer_attempts':1}
    new.reserve(p,'phase','id','generation',{})
    with pytest.raises(AssertionError,match='NO_RETRY'):new.reserve(p,'phase','id','generation',{})
    with pytest.raises(AssertionError):new.reserve(p,'next','other','generation',{})


def test_unrelated_missing_camera_does_not_block_source_claim():
    p,o=fixture();p['events'][0]['frame']='unavailable'
    assert r.inspect_claims('T0 records a Carry with outcome Complete.',p,None)['all_claims_resolved_supported']


@pytest.mark.parametrize('closed',[False,True])
def test_camera_topology_uses_writable_pixel_buffer(closed):
    from PIL import Image,ImageDraw
    im=Image.new('RGB',(150,150),'#39674f');d=ImageDraw.Draw(im)
    points=[(20,20),(130,20),(130,130),(20,130)]
    d.line(points+([points[0]]if closed else[]),fill='#ffb22c',width=5)
    assert r.raster_relations(im,(0,0,150,150))['boundary']==('closed'if closed else'open')
