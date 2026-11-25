"""Synthetic product controls. No actual source images or model inference."""
from copy import deepcopy
from hashlib import sha256
import json
import time
import anyio
import pytest
from test_intelligence_workflow import engine, CID
from test_local_web import http_server, request, workspace_markup
from tacticscopilot.web import Prototype
from tacticscopilot.integration.workflow import verified_visible_defender_count_answer, verified_plain_language_answer
from tacticscopilot.integration.mode_c_synthesis import reading_choices


class Router:
    def __init__(self,intent='shape'):self.intent=intent;self.calls=[]
    def request(self,operation,question,packet,image_path=None):
        self.calls.append(deepcopy((operation,question,packet,image_path)))
        if operation == 'route':
            draft = json.dumps({'intent': self.intent})
        elif 'synthesis' in packet:
            draft = reading_choices(packet['synthesis'])[0]
        else:
            draft = 'Synthetic untrusted draft.'
        return {'draft': draft, 'status': 'UNTRUSTED_DRAFT_REVIEW_REQUIRED'}


def test_literature_projection_keeps_original_excerpts_citations_and_limit_flags(monkeypatch):
    """Synthetic projection control; does not grant authenticity to a source."""
    from tacticscopilot.integration import workflow
    texts=['Short synthetic source paragraph.', 'Original source words. '*80, 'Different original context. '*70]
    chunks=[{'chunk_id':f'chunk-{i}','text':text} for i,text in enumerate(texts)]
    hits=[dict(title=f'Synthetic paper {i}',doi=f'10.0000/test-{i}',canonical_url=f'https://example.org/{i}',
               chunk_id=f'chunk-{i}',references=[{'evidence_id':f'LITERATURE:{i}'}],semantic_status='REVIEW_REQUIRED',
               source_limitations=['Not event proof.'],source_extraction_warnings=[],source_rights={'status':'SYNTHETIC_ONLY'}) for i in range(3)]
    class Corpus:
        def __init__(self,root):pass
        def search(self,*args):return {'status':'MATCH','results':deepcopy(hits),'warnings':[]}
    monkeypatch.setattr(workflow,'TrustedLiteratureCorpus',Corpus)
    monkeypatch.setattr(workflow,'verify_corpus',lambda root:(deepcopy(chunks),{}))
    result=workflow.FootballWorkflow(service=object())._literature('synthetic local context')
    assert result['status']=='MATCH' and len(result['citations'])==len(result['passages'])==3
    for index,(citation,passage) in enumerate(zip(result['citations'],result['passages'])):
        assert citation['chunk_id']==passage['chunk_id']==chunks[index]['chunk_id']
        assert citation['references']==hits[index]['references']
        assert citation['canonical_url']==hits[index]['canonical_url']
        assert passage['text']==texts[index][:600]
        assert passage['truncated']==(len(texts[index])>600)
        assert passage['scientific_status']=='REVIEW_REQUIRED'
    assert 'BOUNDED_PASSAGE_EXCERPTS_NOT_COMPLETE_ARTICLES' in result['warnings']


def test_visible_defender_count_answer_uses_only_exact_available_metrics():
    claims=[]
    for index,value in enumerate((7,6,5)):
        claims.append(dict(metric_key='observed_defending_outfield_count',value=value,
            unit='observed_rows',availability='AVAILABLE',source=dict(match_id=3869117,
            event_uuid=f'00000000-0000-4000-8000-{index+1:012d}',index=636+index,
            period=1,timestamp=f'00:00:0{index}.000',dataset_revision='pinned')))
    answer=verified_visible_defender_count_answer('How many players were trying to defend?',claims)
    assert answer['status']=='AVAILABLE'
    assert '7 at the start, 6 in the middle and 5 at the end' in answer['text']
    assert 'visible' in answer['text'] and 'not the full defending team' in answer['text']
    assert [r['index'] for r in answer['source_references']]==[636,637,638]
    assert verified_visible_defender_count_answer('How many defenders were under pressure?',claims) is None
    assert verified_visible_defender_count_answer('How many unseen defenders were there?',claims) is None


def test_plain_language_answer_handles_common_questions_from_typed_facts_only():
    panels=[];trace=[];metrics=[]
    for i,(pressure,action,outcome) in enumerate((('RECORDED_TRUE','Pass','Complete'),
            ('NOT_RECORDED','Carry',None),('RECORDED_FALSE','Shot','Saved'))):
        uid=f'00000000-0000-4000-8000-{i+20:012d}'
        panels.append(dict(panel=f'T{i}',source=dict(match_id=3869117,event_uuid=uid,index=636+i*2,
            period=1,timestamp=f'00:00:{i+1:02d}.000',dataset_revision='pinned'),
            pressure=pressure,action=action,outcome=outcome))
        trace.append(dict(action='get_360_frame',observation=dict(event_uuid=uid,observed_player_count=5-i,
            observed_teammate_count=2,observed_opponent_count=3-i,
            observed_goalkeepers={'same_event_actor_team':int(i==0),'opponent_to_event_actor':int(i==1)})))
        metrics.append(dict(metric_key='nearest_observed_defender_distance',value=4.5-i,
            unit='StatsBomb_coordinate_units',availability='AVAILABLE',source=panels[-1]['source']))
    answer=verified_plain_language_answer('How many players were around the action player?',panels,metrics,trace)
    assert answer['status']=='AVAILABLE'
    assert '5 visible player markers total' in answer['text']
    assert 'no defined distance radius' in answer['text']
    answer=verified_plain_language_answer('Could I see a goalkeeper?',panels,metrics,trace)
    assert 'yes' in answer['text'] and 'no goalkeeper marker is visible' in answer['text']
    answer=verified_plain_language_answer('Was the goalkeeper visible in the camera?',panels,metrics,trace)
    assert answer['status']=='AVAILABLE' and 'Goalkeeper markers inside each camera view' in answer['text']
    answer=verified_plain_language_answer('How many defenders were there?',panels,
        [dict(metric_key='observed_defending_outfield_count',value=v,unit='observed_rows',
              availability='AVAILABLE',source=panels[i]['source']) for i,v in enumerate((3,2,1))],trace)
    assert answer['status']=='AVAILABLE' and '3 at the start, 2 in the middle and 1 at the end' in answer['text']
    answer=verified_plain_language_answer('How far was the nearest defender?',panels,metrics,trace)
    assert answer['status']=='PARTIAL' and '4.5 pitch-map units' in answer['text'] and 'not metres' in answer['text']
    answer=verified_plain_language_answer('How far was the nearest player?',panels,metrics,trace)
    assert answer['status']=='PARTIAL' and 'nearest player of any kind' in answer['text']
    assert 'nearest camera-observed opposing outfield player' in answer['text']
    answer=verified_plain_language_answer('How far was the nearest camera-visible opposing defender?',panels,metrics,trace)
    assert answer['status']=='AVAILABLE' and '4.5 pitch-map units' in answer['text']
    answer=verified_plain_language_answer('Was the player under pressure?',panels,metrics,trace)
    assert 'marked under pressure at Start' in answer['text']
    assert 'not marked under pressure at End' in answer['text']
    assert 'no pressure marker recorded at Middle' in answer['text']
    answer=verified_plain_language_answer('What happened in this sequence?',panels,metrics,trace)
    assert 'source records a pass at the start' in answer['text'] and 'a carry in the middle' in answer['text']
    answer=verified_plain_language_answer('Was this a critical moment?',panels,metrics,trace)
    assert answer['status']=='NOT_SUPPORTED' and 'no objective' in answer['text']
    assert 'location' not in json.dumps(answer) and 'freeze_frame' not in json.dumps(answer)


def test_host_answers_general_visible_facts_without_any_model_call(engine):
    workflow,records=engine;before=deepcopy(records)
    data=anyio.run(workflow.run,10,CID,'How many players were around the action player?','A').safe()
    answer=data['verified_direct_answer']
    assert answer['status']=='AVAILABLE'
    assert '5 visible player markers total' in answer['text']
    assert 'no defined distance radius' in answer['text']
    assert data['model_calls']==0 and records==before
    encoded=json.dumps(data)
    assert '121.987654' not in encoded and '84.123456' not in encoded
    assert 'freeze_frame' not in encoded and 'location' not in encoded


def test_general_host_answer_survives_local_model_abstention(engine):
    workflow,_=engine;workflow.model=Router('abstain');partials=[]
    async def execute():
        return await workflow.run_assisted(10,CID,'Was a goalkeeper visible?','B',on_evidence=partials.append)
    data=anyio.run(execute).safe()
    assert data['status']=='EVIDENCE_READY_AI_UNAVAILABLE'
    assert data['verified_direct_answer']['status']=='AVAILABLE'
    assert 'no goalkeeper marker is visible' in data['verified_direct_answer']['text']
    assert partials[0]['verified_direct_answer']['status']=='AVAILABLE'
    assert 'no goalkeeper marker is visible' in partials[0]['verified_direct_answer']['text']


def test_verified_visible_count_survives_failed_ai_draft(engine):
    workflow,_=engine
    class DraftFailure(Router):
        def request(self,operation,question,packet,image_path=None):
            if operation=='draft':raise ValueError('LOCAL_MODEL_REQUEST_FAILED')
            return super().request(operation,question,packet,image_path)
    workflow.model=DraftFailure()
    data=anyio.run(workflow.run_assisted,10,CID,'How many players were trying to defend?','B').safe()
    assert data['status']=='EVIDENCE_READY_AI_UNAVAILABLE'
    assert data['error_stage']=='draft_explanation'
    assert data['verified_direct_answer']['status']=='AVAILABLE'
    assert 'visible' in data['verified_direct_answer']['text']


def test_failed_storyboard_draft_retries_once_as_text_only(engine):
    workflow,_=engine
    class ImageDraftFailure(Router):
        def request(self,operation,question,packet,image_path=None):
            if operation=='draft' and image_path is not None:
                self.calls.append(deepcopy((operation, question, packet, image_path)))
                raise ValueError('LOCAL_MODEL_REQUEST_FAILED')
            return super().request(operation, question, packet, image_path)
    workflow.model=ImageDraftFailure()
    data=anyio.run(workflow.run_assisted,10,CID,'How many players were trying to defend?','C').safe()
    drafts=[call for call in workflow.model.calls if call[0]=='draft']
    assert data['status']=='AVAILABLE_WITH_LIMITATIONS'
    assert data['draft']['visual_inspection'] is False
    assert 'The pitch views show' not in data['draft']['draft']
    assert data['model_calls']==3
    assert len(drafts)==2 and drafts[0][3] is not None and drafts[1][3] is None
    assert data['draft_fallback']['mode']=='VERIFIED_TEXT_ONLY_AFTER_IMAGE_FAILURE'
    assert data['draft_fallback']['visual_inspection']=='UNAVAILABLE'
    assert data['verified_direct_answer']['status']=='AVAILABLE'


@pytest.mark.parametrize('condition',['B','C'])
def test_evidence_first_route_runs_once_and_keeps_actual_sdk_facts(engine,condition):
    workflow,records=engine;before=deepcopy(records);workflow.model=Router()
    progress=[]
    async def execute():return await workflow.run_assisted(10,CID,'Explain observed T0 shape.',condition,on_progress=progress.append)
    result=anyio.run(execute);data=result.safe()
    assert data['status']=='AVAILABLE_WITH_LIMITATIONS'
    assert data['execution']=='MODEL_ROUTED_HOST_ORCHESTRATED'
    assert data['route']['intent']=='shape' and data['model_calls']==2
    assert len(data['numeric_claims'])==9 and records==before
    assert [r[0] for r in workflow.model.calls]==['route','draft']
    assert bool(workflow.model.calls[-1][-1])==(condition=='C')
    assert all(set(p)=={'action','status','step'} for p in progress)
    assert set({(p['action'],p['step']):p['status'] for p in progress}.values())=={'DONE'}
    assert data['benchmark']=='NOT_ASSESSED' and data['model_quality']=='NOT_QUALIFIED_FOR_INTERFACE_HANDOFF'
    assert all(t['selection']=='DETERMINISTIC' for t in data['trace'][:9])


def test_broad_sequence_question_uses_recorded_action_overview_not_narrow_model_route(engine):
    workflow,_=engine;workflow.model=Router('carry')
    data=anyio.run(workflow.run_assisted,10,CID,'What happened in this sequence?','B').safe()
    assert data['route']==dict(intent='result',selection='HOST_BROAD_SEQUENCE_RULE',protocol='RECORDED_ACTION_OVERVIEW')
    assert data['status']=='AVAILABLE_WITH_LIMITATIONS' and data['draft']
    assert [call[0] for call in workflow.model.calls]==['draft']


def test_specific_action_question_still_uses_model_router(engine):
    workflow,_=engine;workflow.model=Router('carry')
    data=anyio.run(workflow.run_assisted,10,CID,'Where did the actor Carry end?','B').safe()
    assert data['route']==dict(intent='carry',selection='LOCAL_MODEL',protocol='NATIVE_INTENT_ENUM')
    assert [call[0] for call in workflow.model.calls]==['route','draft']


def test_model_abstention_retains_verified_facts_and_is_not_faked_success(engine):
    workflow,_=engine;workflow.model=Router('abstain')
    data=anyio.run(workflow.run_assisted,10,CID,'Explain T0.','B').safe()
    assert data['status']=='EVIDENCE_READY_AI_UNAVAILABLE'
    assert data['draft'] is None and data['numeric_claims'] and data['route']['intent']=='abstain'


def test_unsupported_guarantee_is_vetoed_without_model_success_credit(engine):
    workflow,_=engine;workflow.model=Router('shape')
    data=anyio.run(workflow.run_assisted,10,CID,'Guarantee that no unseen defender affected T0.','B').safe()
    assert data['unsupported_certainty_veto'] is True and data['draft'] is None
    assert len(workflow.model.calls)==1 and data['numeric_claims']


def test_bad_route_does_not_discard_source_facts(engine):
    workflow,_=engine;workflow.model=Router('invented-route')
    data=anyio.run(workflow.run_assisted,10,CID,'Explain T0.','B').safe()
    assert data['status']=='EVIDENCE_READY_AI_UNAVAILABLE' and data['numeric_claims']
    assert not data['draft']


def test_match_menu_includes_all_tournament_stages_but_excludes_other_competitions():
    class Tools:
        calls=0
        def invoke(self,name,args):
            self.calls+=1
            return {'ok':True,'result':{'matches':[
                {'match_id':10,'stage':{'id':33,'name':'Round of 16'},'competition':{'competition_id':43},'season':{'season_id':106}},
                {'match_id':11,'stage':{'id':1,'name':'Regular Season'},'competition':{'competition_id':2},'season':{'season_id':1}},
                {'match_id':12,'stage':{'id':25,'name':'3rd Place Final'},'competition':{'competition_id':43},'season':{'season_id':106}}], 'next_offset':None}}
    class Workflow:model=None;service=Tools()
    app=Prototype(Workflow())
    try:
        assert [m['match_id'] for m in app.matches()['matches']]==[10,12]
        assert app.matches()['stages']==[{'id':33,'name':'Round of 16'}, {'id':25,'name':'Third Place'}]
        assert app.matches()['scope']=='ALL_2022_WORLD_CUP_MATCHES'
        assert app.matches()['sequence_match_ids']==[]
        assert app.matches()['moment_match_ids']==[10,12]
        assert app.matches()['source_ids_unchanged'] and app.workflow.service.calls==1
    finally:app.close()


def test_complete_sequence_catalogue_is_pinned_and_scoped_to_verified_matches():
    from tacticscopilot.web import MATCHES_WITH_COMPLETE_SEQUENCES
    from tacticscopilot.browse_catalogue import (REVISION as SEQUENCE_AUDIT_REVISION,
        WORLD_CUP_KNOCKOUT_IDS, WORLD_CUP_GROUP_IDS)
    from tacticscopilot.mcp_tools import REVISION
    assert REVISION==SEQUENCE_AUDIT_REVISION
    assert len(WORLD_CUP_KNOCKOUT_IDS)==13
    assert len(WORLD_CUP_GROUP_IDS)==39
    assert len(MATCHES_WITH_COMPLETE_SEQUENCES)==52
    assert len(set(MATCHES_WITH_COMPLETE_SEQUENCES))==52
    assert 3869685 in WORLD_CUP_KNOCKOUT_IDS
    assert set(WORLD_CUP_KNOCKOUT_IDS).isdisjoint(WORLD_CUP_GROUP_IDS)
    from tacticscopilot.web import MATCHES_WITHOUT_KEY_MOMENTS
    assert MATCHES_WITHOUT_KEY_MOMENTS==(3857272,)


def test_default_world_cup_provider_cannot_advertise_expanded_demo_sequences():
    class Service:
        expanded_demo_catalogue=False
        def local_match_catalogue(self):
            return [dict(match_id=mid, competition={'competition_id':43}, season={'season_id':106})
                    for mid in (3869685,3857276,3773386)]
    class Workflow:
        model=None
        service=Service()
    app=Prototype(Workflow())
    try:
        payload=app.matches()
        assert [row['match_id'] for row in payload['matches']]==[3869685]
        assert payload['sequence_match_ids']==[3869685]
        assert payload['scope']=='VERIFIED_WORLD_CUP_SEQUENCE_AND_MOMENT_CATALOGUE'
    finally:app.close()


def test_completed_sessions_do_not_permanently_disable_the_app(http_server):
    server,app=http_server
    for _ in range(23):
        with app.lock:
            job=app._reserve('synthetic')
            app.jobs[job].update(status='DONE')
    assert len(app.jobs)==20
    app.jobs[job]['status']='RUNNING'
    with pytest.raises(ValueError,match='ONE_LOCAL_JOB'):app._reserve('synthetic')


def test_busy_session_reports_actionable_error_without_private_content(http_server):
    server,app=http_server
    with app.lock:app._reserve('synthetic')
    headers={'Content-Type':'application/json','X-TacticsCopilot-Token':app.token}
    req=dict(match_id=10,candidate_id=CID,question='Explain T0.',condition='A')
    code,_,body=request(server,'POST','/api/analyze',json.dumps(req),headers)
    assert code==400 and json.loads(body)=={'error':'ONE_LOCAL_JOB_AT_A_TIME'}


def test_preview_uses_same_bounded_queue_and_exposes_progress_not_image_bytes(http_server):
    server,app=http_server
    image=b'SYNTHETIC-TEST-IMAGE'
    class Service:
        def invoke(self,name,args):return {'ok':True,'result':{'png_sha256':sha256(image).hexdigest()}}
    app.workflow.service=Service();app.workflow._image=lambda *a:image
    headers={'Content-Type':'application/json','X-TacticsCopilot-Token':app.token}
    code,_,body=request(server,'POST','/api/preview',json.dumps({'match_id':10,'candidate_id':CID}),headers)
    assert code==202;job=json.loads(body)['job_id']
    for _ in range(50):
        data=json.loads(request(server,'GET','/api/jobs/'+job)[2])
        if data['status']=='DONE':break
        time.sleep(.01)
    assert data['status']=='DONE' and data['result']['model_calls']==0
    assert data['progress'][-1]['status']=='DONE' and 'image' not in data


def test_workspace_research_context_loaders_and_inputs_have_real_feedback():
    from tacticscopilot.web import ASSETS
    html=workspace_markup()
    js=(ASSETS/'app.js').read_text(encoding='utf8')
    assert 'Research context' in html and 'A candidate pool is not a benchmark.' not in html
    assert 'id="snapshot-loader"' in html and 'id="modal-loader"' in html and 'id="shot3d-loader"' in html
    assert 'function setEvidenceLoader' in js and 'Loading this saved snapshot' in html
    assert 'Verifying this shot and building its 3D view' in js
    options = html.split('<select id="condition">', 1)[1].split('</select>', 1)[0]
    assert options == ('<option value="B">AI explanation + supporting research</option>'
                       '<option value="C" selected>AI explanation + research + pitch views</option>')
    assert "request('/api/matches')" in js and "addEventListener('input',filterMatches)" in js
    assert 'generation!==state.generation' in js and 'e.preventDefault()' in js
    assert 'id="verified-answer"' not in html and 'verified_direct_answer' in js
    assert 'browse-mode' not in html and 'browse-mode' not in js
    assert 'competition-filters' not in js
    assert 'Complete transition sequences' in html and 'Key match moments' in html
    assert '<optgroup label="Core match events">' in html
    assert '<optgroup label="Set pieces &amp; infringements">' in html
    assert all(f'<option value="{category}">' in html for category in (
        'goal', 'penalty', 'card', 'shootout', 'offside', 'foul', 'free_kick', 'corner'))
    assert 'StatsBomb event records for this match' in html
    assert 'competition_name' in js and 'season_name' in js and 'sequenceMatchIds' in js
    assert 'innerHTML' not in js and 'eval(' not in js


def test_key_moments_cover_all_offside_forms_and_keep_the_original_event_ids():
    from test_match_browser import event, overview

    passer = {'id': 1, 'name': 'Passer'}
    recipient = {'id': 2, 'name': 'Recipient'}
    pass_offside = {'outcome': {'id': 76, 'name': 'Pass Offside'}}
    events = [
        event(1, {'id': 8, 'name': 'Offside'}, player=recipient),
        event(2, {'id': 30, 'name': 'Pass'}, player=passer,
              **{'pass': dict(pass_offside, recipient=recipient, type={'id': 62, 'name': 'Free Kick'})}),
        event(3, {'id': 22, 'name': 'Foul Committed'}, player=recipient,
              foul_committed={'type': {'name': 'Offside'}}),
        event(4, {'id': 30, 'name': 'Pass'}, player=passer, **{'pass': pass_offside}),
    ]
    result = overview(events, frames=[{'event_uuid': events[1]['id']}])
    assert result['counts'] == {'offside': 4, 'free_kick': 1}
    standalone, restart, defensive, fallback = result['moments']
    assert [m['event_uuid'] for m in result['moments']] == [e['id'] for e in events]
    for m in (standalone, defensive):
        assert m['categories'] == ['offside']
        assert m['detail'] == 'Recipient was caught offside.'
    assert restart['categories'] == ['free_kick', 'offside']
    assert restart['player'] == recipient and restart['frame_available']
    assert 'Recipient was caught offside from a pass by Passer.' in restart['detail']
    assert (restart['period'], restart['clock']['label'], restart['timestamp']) == (2, '47:43', '00:02:43.564')
    assert fallback['player'] == passer and 'Passer was caught offside' in fallback['detail']


def test_key_moments_keep_all_foul_outcomes_in_one_event():
    from test_match_browser import event, overview

    foul = event(1, {'id': 22, 'name': 'Foul Committed'}, player={'id': 1, 'name': 'Defender'},
                 foul_committed={'type': {'id': 24, 'name': 'Handball'},
                                 'card': {'id': 7, 'name': 'Yellow Card'},
                                 'penalty': True, 'advantage': True, 'offensive': True})
    result = overview([foul, foul])
    assert result['counts'] == {'foul': 1, 'card': 1, 'penalty': 1}
    moment, = result['moments']
    assert moment['event_uuid'] == foul['id']
    assert set(moment['categories']) == {'foul', 'card', 'penalty'}
    for detail in ('Defender committed a foul (Handball)', 'Yellow Card', 'Penalty awarded',
                   'Advantage played', 'Offensive foul'):
        assert detail in moment['detail']


def test_key_moments_report_restart_passes_and_free_kick_shot_outcomes():
    from test_match_browser import event, overview, shot

    taker = {'id': 8, 'name': 'Taker'}
    free_kick = event(1, {'id': 30, 'name': 'Pass'}, player=taker,
                      **{'pass': {'type': {'id': 62, 'name': 'Free Kick'},
                                  'recipient': {'id': 9, 'name': 'Teammate'}}})
    corner = event(2, {'id': 30, 'name': 'Pass'}, player=taker,
                   **{'pass': {'type': {'id': 61, 'name': 'Corner'},
                               'outcome': {'id': 75, 'name': 'Out'},
                               'technique': {'id': 104, 'name': 'Inswinging'}}})
    scored = shot(3, shot_type=62, type_name='Free Kick', player=taker)
    scored['shot']['statsbomb_xg'] = 0.082
    saved = shot(4, outcome=100, name='Saved', shot_type=62, type_name='Free Kick', player=taker)
    kick, corner, goal, save = overview([free_kick, corner, scored, saved])['moments']
    assert kick['categories'] == ['free_kick'] and 'Pass completed to Teammate.' in kick['detail']
    assert corner['categories'] == ['corner']
    for detail in ('Taker', 'Inswinging', 'went out of play'):
        assert detail in corner['detail']
    assert goal['categories'] == ['goal', 'free_kick']
    assert 'Taker scored' in goal['detail'] and 'xG: 0.082' in goal['detail']
    assert save['categories'] == ['free_kick'] and 'Outcome: Saved' in save['detail']


def test_match_desk_lists_exactly_the_52_audited_qatar_fixtures():
    from tacticscopilot.web import MATCHES_WITH_COMPLETE_SEQUENCES

    app = Prototype()
    service = app.workflow.service
    service.local_match_catalogue = lambda: [
        dict(match_id=mid, competition={'competition_id': cid}, season={'season_id': sid})
        for mid, cid, sid in [
            *((mid, 43, 106) for mid in MATCHES_WITH_COMPLETE_SEQUENCES),
            (3773386, 11, 90), (3838017, 7, 235), (3895292, 9, 281), (3857272, 43, 106),
        ]
    ]
    try:
        payload = app.matches()
        assert payload['match_count'] == payload['complete_sequence_match_count'] == 52
        assert {row['match_id'] for row in payload['matches']} == set(MATCHES_WITH_COMPLETE_SEQUENCES)
        assert {(row['competition']['competition_id'], row['season']['season_id'])
                for row in payload['matches']} == {(43, 106)}
    finally:
        app.close()
