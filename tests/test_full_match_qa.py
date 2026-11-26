"""Full-match clocks, factual grounding, HTTP modes and the bounded model payload."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import threading
import time

from PIL import Image
import anyio
import pytest

from tacticscopilot import mcp_tools
from tacticscopilot.full_match_locator import MAX_EVENT_SUMMARIES, locate_full_match
from tacticscopilot.integration.full_match_evidence import fallback_match_prose
from tacticscopilot.integration.mode_c_synthesis import reading_choices
from tacticscopilot.integration.prototype_model import (
    FULL_MATCH_EVIDENCE_BYTES, FULL_MATCH_TEXT_BYTES, _bounded_storyboard_file,
    WORKER_TOKEN_LIMIT, generation_cap, workflow_messages,
)
from tacticscopilot.integration.workflow import FootballWorkflow, LOCAL_LITERATURE_EXCERPT_CHARACTERS
from tacticscopilot.web import Prototype, make_server

from test_local_web import request
from test_mcp_tools import fixture_source, install_source


MID = 10
ARGENTINA = {'id': 1, 'name': 'Argentina'}
FRANCE = {'id': 2, 'name': 'France'}
MESSI = {'id': 1, 'name': 'Lionel Andrés Messi Cuccittini'}
MBAPPE = {'id': 2, 'name': 'Kylian Mbappé Lottin'}
DI_MARIA = {'id': 3, 'name': 'Ángel Fabián Di María Hernández'}
GRIEZMANN = {'id': 4, 'name': 'Antoine Griezmann'}
TEAMS = ('Argentina', 'France')
PLAYER_QUESTION = 'Which players were involved in fouls, free kicks, or corners in this match please?'
GOAL_QUESTION = 'who scored more than two goals in this match and what are the exact timestamps?'
FINAL_ANSWER = (
    'Only Kylian Mbappé scored more than two goals in Argentina vs. France (excluding the penalty shootout), '
    'finishing with three goals at 79:24 (penalty), 80:59 (open play), and 117:05 (penalty). '
    'Lionel Messi scored twice (22:24 and 107:58) and Ángel Di María scored once (35:22), so neither exceeded '
    'two goals. StatsBomb 360 shows only camera-visible players and cannot establish why the goals were scored.'
)
ACTOR_CAVEAT = ('Named event actors come from StatsBomb event records. Surrounding players in StatsBomb 360 '
                'freeze frames are anonymous and limited to the broadcast camera view.')
PNG_SIGNATURE = b'\x89PNG\r\n\x1a\n'
TYPE_IDS = {'Shot': 16, 'Pass': 30, 'Offside': 8, 'Foul Committed': 22, 'Foul Won': 21,
            'Bad Behaviour': 24, 'Substitution': 19, 'Carry': 43, 'Goal Keeper': 23,
            'Interception': 10, 'Duel': 4, 'Own Goal For': 25, 'Own Goal Against': 20}


def source_events():
    events, frames = [], []

    def add(period, minute, second, kind, team, player, *, frame=True, action=None, extras=None):
        index = len(events) + 1
        uid = f'12345678-0000-4000-8000-{index:012d}'
        elapsed = minute - (0, 45, 90, 105, 120)[period - 1]
        event = dict(id=uid, index=index, period=period, minute=minute, second=second, match_id=MID,
                     timestamp=f'00:{elapsed:02d}:{second:02d}.125', location=[65, 40],
                     type={'id': TYPE_IDS[kind], 'name': kind}, team=team, player=player)
        if action is not None:
            key = 'goalkeeper' if kind == 'Goal Keeper' else kind.lower().replace(' ', '_')
            event[key] = action
        events.append(event | (extras or {}))
        if frame:
            frames.append(dict(match_id=MID, event_uuid=uid, visible_area=[0, 0, 120, 0, 120, 80, 0, 80, 0, 0],
                freeze_frame=[dict(actor=True, teammate=True, keeper=False, location=[65, 40])] + [
                    dict(actor=False, teammate=False, keeper=False, location=point)
                    for point in ([70, 40], [75, 35], [75, 45], [121, 40])]))
        return uid

    goal = {'outcome': {'id': 97, 'name': 'Goal'}, 'type': {'id': 87, 'name': 'Open Play'}, 'statsbomb_xg': 0.27}
    add(1, 2, 15, 'Offside', ARGENTINA, MESSI, frame=False)
    add(1, 20, 15, 'Shot', ARGENTINA, DI_MARIA, action=goal)
    add(1, 44, 42, 'Pass', ARGENTINA, MESSI, action={'type': {'id': 61, 'name': 'Corner'}})
    add(1, 46, 20, 'Pass', FRANCE, MBAPPE)
    add(1, 47, 10, 'Pass', ARGENTINA, MESSI)
    add(1, 48, 10, 'Pass', ARGENTINA, DI_MARIA)
    add(2, 46, 10, 'Carry', ARGENTINA, MESSI)
    add(2, 46, 20, 'Pass', FRANCE, GRIEZMANN)
    add(2, 46, 20, 'Interception', ARGENTINA, DI_MARIA)
    add(2, 46, 40, 'Pass', FRANCE, MBAPPE)
    add(2, 52, 14, 'Bad Behaviour', FRANCE, GRIEZMANN, frame=False,
        action={'card': {'id': 7, 'name': 'Yellow Card'}})
    add(2, 70, 11, 'Duel', FRANCE, GRIEZMANN, action={'type': {'id': 11, 'name': 'Tackle'}})
    add(2, 76, 0, 'Pass', ARGENTINA, MESSI, action={'type': {'id': 61, 'name': 'Corner'}})
    add(2, 78, 11, 'Pass', FRANCE, GRIEZMANN,
        action={'recipient': MBAPPE, 'outcome': {'id': 76, 'name': 'Pass Offside'}})
    add(2, 78, 12, 'Foul Committed', ARGENTINA, DI_MARIA,
        action={'type': {'name': 'Offside'}}, frame=False)
    add(2, 78, 30, 'Foul Committed', FRANCE, GRIEZMANN)
    add(2, 79, 5, 'Pass', FRANCE, GRIEZMANN, action={'goal_assist': True, 'shot_assist': True},
        extras={'play_pattern': {'name': 'From Counter'}, 'possession': 50, 'possession_team': FRANCE})
    add(2, 79, 23, 'Shot', FRANCE, MBAPPE, action=goal,
        extras={'play_pattern': {'name': 'From Counter'}, 'possession': 50, 'possession_team': FRANCE})
    add(2, 80, 31, 'Pass', FRANCE, GRIEZMANN, action={'type': {'id': 62, 'name': 'Free Kick'}})
    add(2, 93, 9, 'Substitution', ARGENTINA, DI_MARIA,
        action={'replacement': MESSI, 'outcome': {'name': 'Tactical'}}, frame=False)
    add(3, 91, 42, 'Shot', FRANCE, MBAPPE, action=goal | {'outcome': {'id': 100, 'name': 'Saved'}})
    add(3, 91, 43, 'Goal Keeper', ARGENTINA, MESSI, action={'type': {'name': 'Shot Saved'}})
    add(3, 106, 0, 'Carry', ARGENTINA, DI_MARIA)
    add(4, 118, 5, 'Shot', FRANCE, MBAPPE, action=goal)
    add(4, 118, 10, 'Carry', ARGENTINA, MESSI)
    add(4, 122, 21, 'Pass', ARGENTINA, MESSI)
    add(5, 120, 30, 'Shot', ARGENTINA, MESSI, action=goal | {'type': {'id': 88, 'name': 'Penalty'}})
    add(5, 121, 25, 'Shot', FRANCE, MBAPPE, action=goal | {
        'outcome': {'id': 100, 'name': 'Saved'}, 'type': {'id': 88, 'name': 'Penalty'}})
    return events, frames


@pytest.fixture
def match_records():
    return source_events()


def focus(records, question):
    events, frames = records
    return locate_full_match(MID, events, {frame['event_uuid']: frame for frame in frames}, TEAMS, question)


def test_exact_timestamp_excludes_first_half_stoppage_with_the_same_raw_clock(match_records):
    found = focus(match_records, 'What happened at minute 46:20?')
    assert found['locator_kind'] == 'timestamp'
    assert found['periods'] == [2] and found['exact_event_count'] == 2
    assert found['context_margin_seconds'] == 30
    assert len(found['matched_events']) == 4
    exact = [event for event in found['matched_events'] if event['exact_clock_match']]
    assert {event['clock']['label'] for event in exact} == {'46:20'}
    assert {event['timestamp'] for event in exact} == {'00:01:20.125'}
    assert {event['period'] for event in found['matched_events']} == {2}
    assert len(found['anchor_event_ids']) == 3


@pytest.mark.parametrize(('question', 'period', 'first_clock'), [
    ('What happened at 45+2?', 1, '45+2:10'),
    ('What happened at 45+3:10?', 1, '45+3:10'),
    ('90+3', 2, '90+3:09'),
    ('105+1', 3, '105+1:00'),
    ('120+2', 4, '120+2:21'),
    ("118'", 4, '118:05'),
    ('118:10', 4, '118:10'),
    ('02:15', 1, '02:15'),
    ('79:05', 2, '79:05'),
    ('minute 46', 2, '46:10'),
    ('79th minute', 2, '79:05'),
    ('around 80 minutes', 2, '80:31'),
])
def test_source_periods_and_clocks(match_records, question, period, first_clock):
    found = focus(match_records, question)
    assert found['periods'] == [period]
    focal = found['focal_event'] if found['locator_kind'] == 'timestamp' else found['matched_events'][0]
    assert focal['clock']['label'] == first_clock and focal['period'] == period


def test_ranges_phases_and_shootout_are_separate(match_records):
    for question in ('between 75 and 82', "70'-80'"):
        found = focus(match_records, question)
        assert found['locator_kind'] == 'minute_range' and found['periods'] == [2]
        assert all(70 <= event['clock']['minute'] <= 82 for event in found['matched_events'])
    crossover = focus(match_records, 'between 44 and 46')
    assert crossover['periods'] == [1, 2]
    assert any(event['clock']['label'] == '45+3:10' for event in crossover['matched_events'])
    for phase, expected in [('first half', [1]), ('second half', [2]), ('extra time', [3, 4]),
                            ('first half of extra time', [3]), ('second half of extra time', [4])]:
        assert focus(match_records, phase)['periods'] == expected
    found = focus(match_records, 'penalty shootout')
    assert found['periods'] == [5]
    assert found['category_counts']['counts'] == {'penalty': 2, 'goal': 1}
    assert found['matched_events'][0]['clock']['label'] == 'Shootout 00:30'
    assert found['matched_events'][0]['timestamp'] == '00:00:30.125'
    assert all(event['period'] != 5 for event in focus(match_records, 'goals')['matched_events'])
    question = 'What were the decisive moments in stoppage time or extra time?'
    for available in ({1, 2}, {1, 2, 3, 4, 5}):
        events, frames = match_records
        found = focus(([e for e in events if e['period'] in available], frames), question)
        assert {e['period'] for e in found['matched_events']} == available - {5}
        assert all(e['clock']['minute'] >= {1: 45, 2: 90}.get(e['period'], 90) for e in found['matched_events'])


@pytest.mark.parametrize(('question', 'counts'), [
    ('Mbappe goals', {'goal': 2}),
    ('Mbappé goals', {'goal': 2}),
    ('Di Maria opening goal', {'goal': 1}),
    ('Messi offside', {'offside': 1}),
    ('Mbappe offside', {'offside': 1}),
    ('Griezmann fouls', {'foul': 1}),
    ('Griezmann yellow card', {'yellow_card': 1}),
    ('Griezmann red card', {'red_card': 0}),
    ('France free kicks', {'free_kick': 1}),
    ('Argentina last corner', {'corner': 1}),
    ('How many corners and offsides did Argentina have?', {'corner': 2, 'offside': 2}),
    ('How many offsides?', {'offside': 3}),
    ('Griezmann goal assists', {'assist': 1}),
    ('Griezmann shot assists', {'shot_assist': 1}),
    ('France tackles and interceptions', {'tackle': 1, 'interception': 0}),
    ('Argentina saves', {'save': 1}),
    ('When was Di Maria substituted?', {'substitution': 1}),
    ("Summarize France's second-half transitions", {'transition': 1}),
])
def test_player_team_and_event_resolution(match_records, question, counts):
    assert focus(match_records, question)['category_counts']['counts'] == counts


def test_ordinals_comparison_and_broad_match_question(match_records):
    assert focus(match_records, 'third goal')['matched_events'][0]['clock']['label'] == '118:05'
    assert focus(match_records, 'Who scored the third goal?')['matched_events'][0]['clock']['label'] == '118:05'
    assert focus(match_records, 'Who scored the opening goal?')['matched_events'][0]['player'] == DI_MARIA['name']
    assert focus(match_records, 'second goal')['matched_events'][0]['player'] == MBAPPE['name']
    assert focus(match_records, 'Argentina last corner')['matched_events'][0]['clock']['label'] == '76:00'
    found = focus(match_records, 'Compare shooting chances in extra time')
    assert found['counts_by_team']['France'] == dict(counts={'shot': 2, 'goal': 1},
                                                    total_xg=0.54, shots_with_xg=2)
    broad = focus(match_records, 'Summarize the tactical story of the match')
    assert broad['locator_kind'] == 'match_summary' and len(broad['anchor_event_ids']) == 3
    assert broad['matched_event_count'] == 26
    assert broad['category_counts']['counts']['goal'] == 3
    assert len(broad['matched_events']) <= MAX_EVENT_SUMMARIES


@pytest.fixture
def final_scorers(match_records):
    events, frames = match_records
    goals = [event for event in events if event.get('shot', {}).get('outcome', {}).get('name') == 'Goal'
             and event['period'] < 5]
    penalty = {'id': 88, 'name': 'Penalty'}
    goals[0].update(minute=35, second=22, timestamp='00:35:22.647')
    goals[1].update(minute=79, second=24, timestamp='00:34:24.975', shot=dict(goals[1]['shot'], type=penalty))
    goals[2].update(minute=117, second=5, timestamp='00:12:05.189', shot=dict(goals[2]['shot'], type=penalty))
    for i, (template, player, team, period, minute, second, time, shot_type) in enumerate((
        (goals[0], MESSI, ARGENTINA, 1, 22, 24, '00:22:24.114', penalty),
        (goals[1], MBAPPE, FRANCE, 2, 80, 59, '00:35:59.025', goals[0]['shot']['type']),
        (goals[2], MESSI, ARGENTINA, 4, 107, 58, '00:02:58.079', goals[0]['shot']['type']),
    ), start=50):
        uid = f'12345678-0000-4000-8000-{i:012d}'
        events.append(dict(template, id=uid, index=i, player=player, team=team, period=period, minute=minute,
                           second=second, timestamp=time, shot=dict(template['shot'], type=shot_type)))
        template_frame = next(frame for frame in frames if frame['event_uuid'] == template['id'])
        frames.append(dict(template_frame, event_uuid=uid))
    events.sort(key=lambda e: (e['period'], e['minute'], e['second'], e['index']))
    for i, event in enumerate(events, 1):
        event['index'] = i
    return events, frames


@pytest.mark.parametrize(('phrase', 'expected'), [
    ('more than two goals', [MBAPPE]), ('over 2 goals', [MBAPPE]), ('greater than two goals', [MBAPPE]),
    ('above 2 goals', [MBAPPE]), ('> 2 goals', [MBAPPE]), ('at least two goals', [MBAPPE, MESSI]),
    ('2 or more goals', [MBAPPE, MESSI]), ('two goals or more', [MBAPPE, MESSI]),
    ('>= 2 goals', [MBAPPE, MESSI]), ('a brace', [MBAPPE, MESSI]), ('a hat-trick', [MBAPPE]),
    ('fewer than two goals', [DI_MARIA]), ('less than 2 goals', [DI_MARIA]), ('under two goals', [DI_MARIA]),
    ('at most two goals', [MESSI, DI_MARIA]), ('<= 2 goals', [MESSI, DI_MARIA]), ('exactly two goals', [MESSI]),
    ('the most goals', [MBAPPE]), ('the highest number of goals', [MBAPPE]), ('more than five goals', []),
])
def test_goal_comparators_do_not_mix_qualifiers_and_other_scorers(final_scorers, phrase, expected):
    result = focus(final_scorers, 'Who scored ' + phrase + '?')
    names = [player['name'] for player in expected]
    assert [row['player'] for row in result['filtered_matches']] == names
    assert {row['player'] for row in result['excluded_context']} == {
        player['name'] for player in (MBAPPE, MESSI, DI_MARIA) if player['name'] not in names
    }
    assert {event['player'] for event in result['matched_events']} == set(names)
    assert result['shootout_scope'] == 'excluded'


def test_comparison_categories_ties_and_explicit_shootout(final_scorers):
    assert focus(final_scorers, 'Who was the top scorer?')['filtered_matches'][0]['player'] == MBAPPE['name']
    assert focus(final_scorers, 'Who was the goal leader?')['filtered_matches'][0]['player'] == MBAPPE['name']
    assert focus(final_scorers, 'Who committed the most fouls?')['filtered_matches'][0]['player'] == GRIEZMANN['name']
    assert not focus(final_scorers, 'Who took at least 3 corners?')['filtered_matches']
    assert focus(final_scorers, 'Which team took the most corners?')['filtered_matches'][0]['team'] == 'Argentina'
    shootout = focus(final_scorers, 'Who scored the most goals in the penalty shootout?')
    assert shootout['shootout_scope'] == 'shootout_only'
    assert shootout['filtered_matches'][0]['moments'] == [
        dict(clock='Shootout 00:30', period=5, kind='shootout kick')]
    inclusive = focus(final_scorers, 'Who scored the most goals including the shootout?')
    assert inclusive['shootout_scope'] == 'included'
    assert [row['player'] for row in inclusive['filtered_matches']] == [MBAPPE['name'], MESSI['name']]
    assert [row['count'] for row in inclusive['filtered_matches']] == [3, 3]


def test_player_rollup_offside_recipients_cards_and_assists(match_records):
    question = 'Who was caught offside, received cards, or gave assists?'
    found = focus(match_records, question)
    players = {group['category']: [p for team in group['teams'] for p in team['players']]
               for group in found['player_rollups']}
    assert {(row['player'], row['moments'][0]['clock']) for row in players['offside']} == {
        (MESSI['name'], '02:15'), (MBAPPE['name'], '78:11'), (DI_MARIA['name'], '78:12')
    }
    assert players['card'] == [
        dict(player=GRIEZMANN['name'], count=1, moments=[dict(clock='52:14', outcome='Yellow Card')])
    ]
    assert players['assist'] == [
        dict(player=GRIEZMANN['name'], count=1, moments=[dict(clock='79:05', outcome=None)])
    ]


def test_penalty_awards_count_related_fouls_once_and_credit_the_benefitting_team(match_records):
    events, _ = match_records
    foul = next(event for event in events if event['type']['name'] == 'Foul Committed')
    paired = dict(foul, id='12345678-0000-4000-8000-000000000096', index=96,
                  team=FRANCE, foul_committed={'penalty': True},
                  related_events=['12345678-0000-4000-8000-000000000097'])
    won = dict(paired, id=paired['related_events'][0], index=97, type={'id': 21, 'name': 'Foul Won'},
               team=ARGENTINA, player=DI_MARIA, foul_won={'penalty': True}, related_events=[])
    del won['foul_committed']
    unpaired = dict(paired, id='12345678-0000-4000-8000-000000000098', index=98,
                    team=ARGENTINA, related_events=[])
    events.extend([paired, won, unpaired])
    found = focus(match_records, 'How many penalties were awarded?')
    assert found['category_counts']['counts'] == {'penalty_awarded': 2}
    assert [(event['team'], event['penalty_awarded_to']) for event in found['matched_events']] == [
        ('Argentina', 'Argentina'), ('Argentina', 'France')]
    france = focus(match_records, 'How many penalties were awarded to France?')
    assert france['matched_event_count'] == 1 and france['counts_by_team']['France']['counts'] == {'penalty_awarded': 1}


def long_literature():
    literature = dict(status='MATCH', citations=[], passages=[], warnings=[], semantic_entailment='NOT_EVALUATED')
    for i in range(3):
        title = f'Synthetic counterattack study {i}'
        passage = ('Transition analysis describes how attacking teams create space after gaining possession. ' * 20)
        literature['citations'].append(dict(chunk_id=f'chunk-{i}', title=title))
        literature['passages'].append(dict(chunk_id=f'chunk-{i}', text=passage[:600], truncated=True))
    return literature


class Model:
    def __init__(self):
        self.calls = []
        self.fails = False
        self.entered = threading.Event()
        self.release = None

    def request(self, operation, question, packet, image_path=None):
        self.calls.append((operation, deepcopy(packet), Path(image_path).read_bytes() if image_path else None))
        if operation == 'route':
            return {'draft': '{"intent":"shape"}'}
        self.entered.set()
        if self.release is not None:
            assert self.release.wait(5)
        if self.fails:
            raise ValueError('LOCAL_MODEL_TIMEOUT')
        if 'player_spotlight' in packet:
            draft = reading_choices(packet['player_spotlight'])[0]
        elif 'prose' in packet:
            prose = deepcopy(packet['prose'])
            if prose['optional'] and len(prose['context']) < 2:
                prose['context'].append(prose['optional'][0])
            draft = fallback_match_prose(prose)
        else:
            draft = reading_choices(packet['synthesis'])[0] if 'synthesis' in packet else 'Synthetic text for contract verification.'
        return {'draft': draft, 'status': 'UNTRUSTED_DRAFT_REVIEW_REQUIRED'}

    def close(self):
        pass


@pytest.fixture
def serve():
    running = []

    def start(workflow, model_factory):
        app = Prototype(workflow, model_factory)
        server = make_server(0, app)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        running.append((server, app, thread))
        return server, app

    yield start
    for server, app, thread in running:
        server.shutdown()
        server.server_close()
        app.close()
        thread.join(timeout=5)


@pytest.fixture
def match_workflow(monkeypatch, tmp_path, match_records):
    events, frames = match_records
    matches, _, _ = fixture_source()
    for match in matches:
        match['home_team']['home_team_name'], match['away_team']['away_team_name'] = TEAMS
    install_source(monkeypatch, (matches, events, frames))
    workflow = FootballWorkflow(private_root=tmp_path)
    monkeypatch.setattr(workflow, '_literature', lambda query: long_literature())
    return workflow


def submit(server, app, condition, question, **body):
    return request(server, 'POST', '/api/analyze', json.dumps(dict(
        match_id=body.pop('match_id', MID), question=question, condition=condition, **body)),
        {'Content-Type': 'application/json', 'X-TacticsCopilot-Token': app.token})


def start_analysis(server, app, condition, question, **body):
    status, _, response = submit(server, app, condition, question, **body)
    assert status == 202, response
    return json.loads(response)['job_id']


def poll(server, job, *, done=True):
    for _ in range(250):
        data = json.loads(request(server, 'GET', f'/api/jobs/{job}')[2])
        if data['status'] != 'RUNNING' or (not done and data.get('partial_result')):
            return data
        time.sleep(.02)
    pytest.fail('Analysis job did not finish')


@pytest.mark.parametrize('condition', ['A', 'B', 'C'])
def test_full_match_http_modes_without_sequence(serve, match_workflow, condition):
    model = Model()
    server, app = serve(match_workflow, lambda: model)
    job = start_analysis(server, app, condition, 'Compare shooting chances in extra time')
    record = poll(server, job)
    assert record['status'] == 'DONE', record['result']
    result = record['result']
    assert result['analysis_scope'] == 'full_match' and result['candidate_id'] is None
    assert result['full_match_focus'] == dict(locator_kind='phase', clock_window_label='Extra time',
        matched_event_count=2, has_360_geometry=True, summary_note='Counts use the StatsBomb events in this scope.')
    assert result['verified_facts']['counts_by_team']['France']['counts'] == {'shot': 2, 'goal': 1}
    assert len(result['numeric_claims']) == 6
    assert len(result['presentation']) == len(result['snapshots']) == 2
    assert len(result['layers']) == 2
    assert 'image' not in record and 'display_images' not in record
    for index, panel in enumerate(result['snapshots']):
        status, headers, image = request(server, 'GET', f'/api/images/{job}/{index}')
        assert status == 200 and headers['Content-Type'] == 'image/png'
        assert image.startswith(PNG_SIGNATURE) and sha256(image).hexdigest() == panel['sha256']
        assert panel['source']['period'] in (3, 4) and panel['source']['timestamp']
        assert panel['source']['clock']['label'] in ('91:42', '118:05')
        layer = result['layers'][index]
        assert layer['source'] == panel['source']
        assert layer['spatial_view'] == panel['spatial_view']
        assert layer['spatial_view']['visibility']['camera_polygon'][0] == [0, 0]
        assert any(player['actor'] and player['teammate'] for player in layer['spatial_view']['observed_players'])
        assert any(not player['teammate'] for player in layer['spatial_view']['observed_players'])
    assert request(server, 'GET', f'/api/images/{job}/2')[0] == 404
    board_status, _, board = request(server, 'GET', f'/api/images/{job}')
    if condition == 'B':
        assert board_status == 404
    else:
        assert board_status == 200 and board.startswith(PNG_SIGNATURE)
    if condition == 'A':
        assert not model.calls and result['draft'] is None and result['literature']['status'] == 'NOT_REQUESTED'
    else:
        assert result['draft']['status'] == 'UNTRUSTED_DRAFT_REVIEW_REQUIRED'
        if condition == 'C':
            assert result['literature']['status'] == 'REJECTED_MATCH_CONTEXT_RELEVANCE'
            assert result['literature']['citations'] == []
            assert result['draft']['visual_inspection']
            assert 'The matched snapshots show' in result['draft']['draft']
        else:
            assert result['literature']['status'] == 'MATCH'
            assert all(0 < len(c['excerpt']) <= 241 for c in result['literature']['citations'])
        assert len(model.calls) == 1 and model.calls[0][0] == 'draft'
        assert model.calls[0][1]['analysis_scope'] == 'full_match'
        assert model.calls[0][2] == (board if condition == 'C' else None)


@pytest.mark.parametrize('condition', ['A', 'C'])
def test_no_360_frame_returns_card_facts_and_empty_spatial_fields(serve, match_workflow, condition):
    model = Model()
    server, app = serve(match_workflow, lambda: model)
    job = start_analysis(server, app, condition, 'When was Griezmann shown a yellow card?', sequence_id='')
    result = poll(server, job)['result']
    assert result['status'] == 'AVAILABLE_WITH_LIMITATIONS'
    assert result['analysis_scope'] == 'full_match'
    assert result['full_match_focus']['has_360_geometry'] is False
    assert 'No StatsBomb 360 freeze frame was recorded' in result['verified_direct_answer']['text']
    assert result['snapshots'] == result['presentation'] == result['numeric_claims'] == result['layers'] == []
    card = result['verified_facts']['matched_events'][0]
    assert card['card'] == 'Yellow Card' and card['player'] == GRIEZMANN['name']
    assert (card['clock']['label'], card['period'], card['timestamp']) == ('52:14', 2, '00:07:14.125')
    assert request(server, 'GET', f'/api/images/{job}')[0] == 404
    if condition == 'C':
        assert result['draft']['visual_inspection'] is False
        assert '52:14' in result['draft']['draft']
        assert 'No StatsBomb 360 freeze frame was recorded for this event' in result['draft']['draft']
        assert model.calls[0][1]['prose']['context']


def test_timeout_keeps_partial_facts_and_assets(serve, match_workflow):
    model = Model()
    model.fails = True
    model.release = threading.Event()
    server, app = serve(match_workflow, lambda: model)
    job = start_analysis(server, app, 'C', 'First goal')
    try:
        assert model.entered.wait(5)
        running = poll(server, job, done=False)
        assert running['status'] == 'RUNNING'
        assert running['partial_result']['verified_facts']['matched_events'][0]['player'] == DI_MARIA['name']
        assert request(server, 'GET', f'/api/images/{job}/0')[0] == 200
        assert request(server, 'GET', f'/api/images/{job}')[0] == 200
        assert submit(server, app, 'A', 'First goal')[0] == 400
    finally:
        model.release.set()
    final = poll(server, job)['result']
    assert final['status'] == 'EVIDENCE_READY_AI_UNAVAILABLE' and final['error'] == 'LOCAL_MODEL_TIMEOUT'
    assert final['draft'] is None and final['numeric_claims'] == running['partial_result']['numeric_claims']
    assert 'Ángel Di María' in final['answer_fallback'] and '20:15' in final['answer_fallback']


def test_player_question_rolls_up_unsampled_events_and_mode_c_uses_event_actors(
        serve, match_workflow, match_records):
    events, _ = match_records
    foul = next(e for e in events if e['type']['name'] == 'Foul Committed' and e['team'] == FRANCE)
    events.extend(dict(foul, id=f'12345678-0000-4000-8000-{i:012d}', index=i,
                       minute=88, second=5, timestamp='00:43:05.000') for i in range(100, 125))
    model = Model()
    server, app = serve(match_workflow, lambda: model)
    record = poll(server, start_analysis(server, app, 'C', PLAYER_QUESTION))
    result = record['result']
    assert record['status'] == 'DONE' and result['status'] == 'AVAILABLE_WITH_LIMITATIONS'
    assert result['verified_facts']['event_summary_sampled']
    expected = (
        f"France\n• {GRIEZMANN['name']} (26 · 78:30",
        f"France\n• {GRIEZMANN['name']} (1 · 80:31, Complete)",
        f"Argentina\n• {MESSI['name']} (2 · 44:42, Complete / 76:00, Complete)",
        ACTOR_CAVEAT,
    )
    verified, draft = result['verified_direct_answer']['text'], result['draft']['draft']
    for snippet in expected:
        assert snippet in verified
    assert 'France recorded 26 fouls committed' in verified
    assert draft.startswith('Antoine Griezmann recorded 26 fouls committed')
    assert 'Lionel Messi recorded 2 corners taken' in draft
    assert 'anonymous players inside the camera view' in draft
    assert not any(phrase in draft for phrase in ('pitch-map units', 'nearest visible opponent', 'footprint'))
    packet = model.calls[-1][1]
    assert packet['prose']['lead'] and 'synthesis' not in packet
    assert f"foul · France · {GRIEZMANN['name']}=26 (78:30)" in packet['evidence']
    assert 'hull area' not in packet['evidence']


def test_offline_startup_keeps_verified_facts_and_literature(serve, match_workflow):
    def offline():
        raise ValueError('LOCAL_MODEL_UNAVAILABLE')

    server, app = serve(match_workflow, offline)
    result = poll(server, start_analysis(server, app, 'B', 'First goal'))['result']
    assert result['status'] == 'EVIDENCE_READY_AI_UNAVAILABLE'
    assert result['error'] == 'LOCAL_MODEL_UNAVAILABLE' and result['draft'] is None
    assert 'Ángel Di María' in result['answer_fallback']
    assert result['literature']['status'] == 'MATCH' and result['full_match_focus']['matched_event_count'] == 1


@pytest.mark.parametrize('condition', ['B', 'C'])
def test_comparative_prose_filters_goals_and_rejects_invented_details(
        serve, match_workflow, final_scorers, condition):
    class DraftModel(Model):
        replacement = None

        def request(self, *args):
            reply = super().request(*args)
            if self.replacement:
                before, after = self.replacement
                reply['draft'] = reply['draft'].replace(before, after, 1)
            return reply

    model = DraftModel()
    server, app = serve(match_workflow, lambda: model)
    result = poll(server, start_analysis(server, app, condition, GOAL_QUESTION))['result']
    facts = result['verified_facts']
    assert [row['player'] for row in facts['filtered_matches']] == [MBAPPE['name']]
    assert [row['count'] for row in facts['excluded_context']] == [2, 1]
    assert [layer['source']['clock']['label'] for layer in result['layers']] == ['79:24', '80:59', '117:05']
    assert result['draft']['draft'] == result['answer_fallback'] == FINAL_ANSWER
    model.replacement = (' StatsBomb 360 shows only camera-visible players and cannot establish why the goals were scored.', '')
    short = poll(server, start_analysis(server, app, condition, GOAL_QUESTION))['result']
    assert short['draft']['draft'] == FINAL_ANSWER and short['error'] is None
    for model.replacement in [('117:05', '117:30'), ('Kylian Mbappé', 'Lionel Messi'), ('three goals', 'four goals')]:
        rejected = poll(server, start_analysis(server, app, condition, GOAL_QUESTION))['result']
        assert rejected['draft'] is None and rejected['error'] == 'FULL_MATCH_PROSE_VALIDATION_FAILED'
        assert rejected['answer_fallback'] == FINAL_ANSWER
    model.replacement = None
    no_results = poll(server, start_analysis(server, app, condition, 'Who scored more than five goals?'))['result']
    assert no_results['verified_facts']['filtered_matches'] == [] and no_results['layers'] == []
    assert no_results['draft']['draft'].startswith('No player met the threshold (> 5) in this match')


def test_invalid_full_match_requests_and_alias_conflicts(serve, match_workflow):
    server, app = serve(match_workflow, None)
    for body in ({'match_id': 1000}, {'match_id': True}, {'transition_id': 0}, {'sequence_id': []},
                 {'sequence_id': 'bad', 'candidate_id': 'conflict'}, {'transition_id': 'not-a-sequence'}):
        assert submit(server, app, 'A', 'First goal', **body)[0] == 400
    assert submit(server, app, 'A', '   ')[0] == 400


@pytest.mark.parametrize(('condition', 'field'), [('A', 'candidate_id'), ('B', 'sequence_id'), ('C', 'transition_id')])
def test_sequence_jobs_keep_the_existing_assisted_path(serve, monkeypatch, tmp_path, condition, field):
    records = fixture_source()
    for event in records[1]:
        event['type']['name'] = {2: 'Ball Recovery', 30: 'Pass', 43: 'Carry'}[event['type']['id']]
    install_source(monkeypatch, records)
    workflow = FootballWorkflow(private_root=tmp_path)
    model = Model()
    server, app = serve(workflow, lambda: model)
    candidate = '10:1:00000000-0000-4000-8000-000000000002'
    job = start_analysis(server, app, condition, 'How far away is the nearest defender?', **{field: candidate})
    record = poll(server, job)
    assert record['status'] == 'DONE', record['result']
    result = record['result']
    assert result['analysis_scope'] == 'sequence' and result['candidate_id'] == candidate
    assert result['status'] == 'AVAILABLE_WITH_LIMITATIONS', result['error']
    assert [panel['source']['index'] for panel in result['panels']] == [2, 3, 4]
    assert len(result['numeric_claims']) == 9 and 'full_match_focus' not in result
    if condition == 'A':
        assert result['draft'] is None
    else:
        assert result['draft']['status'] == 'UNTRUSTED_DRAFT_REVIEW_REQUIRED'
        assert [row[0] for row in model.calls] == ['route', 'draft']
        assert bool(model.calls[-1][2]) is (condition == 'C')


def check_prompt(packet, question, image_path):
    assert LOCAL_LITERATURE_EXCERPT_CHARACTERS == 600
    assert len(packet['evidence'].encode()) <= FULL_MATCH_EVIDENCE_BYTES
    assert len(packet['evidence'].splitlines()) <= 2 + 2 + 9 + 8
    assert all(len(p['text']) <= 600 for p in packet['literature']['passages'])
    paths = [image_path] if image_path else []
    messages = workflow_messages(dict(question=question, packet=dict(packet, workflow_operation='draft')), paths)
    wire = messages[1]['content'][-1]['text']
    assert len((messages[0]['content'] + wire).encode()) <= FULL_MATCH_TEXT_BYTES
    projected = json.loads(wire)['permitted_evidence']
    projected_literature = projected['literature']
    assert all(len(p['text']) <= 600 for p in projected_literature['passages'])
    visual_budget = 0
    if image_path:
        with Image.open(image_path) as image:
            width, height = image.size
        # Qwen merges 32-by-32 patches after factor-aligned resizing.
        visual_budget = ((width + 31) // 32) * ((height + 31) // 32)
    assert len((messages[0]['content'] + wire).encode()) + 128 + generation_cap('draft', packet) + visual_budget < 6144
    return messages


def test_prompt_pack_is_bounded_on_large_offline_match(tmp_path, match_workflow, match_records):
    events, _ = match_records
    for i in range(4400):
        event = deepcopy(events[1])
        event.update(id=f'87654321-0000-4000-8000-{i:012d}', index=100 + i,
                     period=4, minute=115, second=0, timestamp='00:10:00.125')
        events.append(event)
    model = Model()
    match_workflow.model = model
    question = 'Summarize the match. ' + 'A review of the tactical context. ' * 28
    result = anyio.run(match_workflow.run_full_match, MID, question, 'C')
    assert result.safe()['verified_facts']['event_summary_sampled']
    assert result.safe()['full_match_focus']['matched_event_count'] == 4426
    packet = model.calls[0][1]
    raw = tmp_path / 'test-match-board.png'
    raw.write_bytes(result.png)
    bounded = _bounded_storyboard_file(raw, tmp_path, 'test')
    check_prompt(packet, question, bounded)
    anyio.run(match_workflow.run_full_match, MID, question, 'B')
    packet = model.calls[-1][1]
    assert {len(p['text']) for p in packet['literature']['passages']} == {600}
    check_prompt(packet, question, None)


ENGLAND_SENEGAL = 3869118
FODEN_QUESTION = "Analyze Philip Foden's goals, shots, and key moments in this match."
SAKA_QUESTION = "Analyze Bukayo Saka's goals, shots, and key moments in this match."


def pinned_spotlight_workflow(match_id, teams, tmp_path, monkeypatch):
    from tacticscopilot import mcp_tools

    root = Path(__file__).resolve().parents[1] / '.pytest_cache' / 'match-stats' / mcp_tools.REVISION
    files = {kind: root / kind / f'{match_id}.json' for kind in ('events', 'lineups', 'three-sixty')}
    if not all(path.is_file() for path in files.values()):
        pytest.skip(f'Requires pinned event, lineup and 360 cache for match {match_id}')
    data = {kind: json.loads(path.read_bytes()) for kind, path in files.items()}
    match = mcp_tools.LocalMatchArtifacts(
        tuple(dict(row, match_id=match_id) for row in data['events']),
        {row['event_uuid']: dict(row, match_id=match_id) for row in data['three-sixty']},
        teams, dict(dataset_revision=mcp_tools.REVISION))
    app = Prototype()
    app.workflow.private_root = tmp_path
    app.workflow.model = Model()
    monkeypatch.setattr(app.workflow.service, 'authenticated_match_log', {match_id: match}.__getitem__)
    monkeypatch.setattr(mcp_tools, '_pinned_raw', {f'lineups/{match_id}.json': data['lineups']}.__getitem__)
    try:
        yield app.workflow
    finally:
        app.close()


@pytest.fixture
def england_senegal(tmp_path, monkeypatch):
    yield from pinned_spotlight_workflow(ENGLAND_SENEGAL, ('England', 'Senegal'), tmp_path, monkeypatch)


@pytest.mark.parametrize('question, role, evidence', [
    (FODEN_QUESTION, 'FWD', ('0 goals and 0 shots', '2 assists', 'Harry Kane at 45+2:14',
                            '45+2:17 goal', 'Bukayo Saka at 56:42', '56:43 goal', 'Jack Grealish at 64:27',
                            '27 of 34 passes (79.4%)', 'Event Impact Score was 7.2')),
    (SAKA_QUESTION, 'FWD', ('1 goal and 2 shots', '56:43', 'Philip Foden', '53:40', 'Harry Kane',
                           '0.25 total xG', 'off-target', 'Marcus Rashford at 64:19',
                           '24 of 30 passes (80.0%)', 'Event Impact Score was 7.7')),
    ("How did Harry Maguire play?", 'DEF', ('2 of 4 tackles won', '3 clearances', '1 block',
                                           '63 of 75 passes (84.0%)')),
    ("Tell me about Jordan Pickford's saves and distribution.", 'GK',
     ('1 save', '31:01 from Boulaye Dia', '38 of 48 passes (79.2%)')),
])
def test_pinned_player_spotlight_matches_the_full_profile(england_senegal, question, role, evidence):
    for mode in ('B', 'C'):
        safe = anyio.run(england_senegal.run_full_match, ENGLAND_SENEGAL, question, mode).safe()
        assert safe['full_match_focus']['locator_kind'] == 'player_spotlight'
        assert safe['full_match_focus']['matched_event_count'] > 0
        assert safe['verified_facts']['player_profile']['role_group'] == role
        assert 1 <= len(safe['layers']) == len(safe['snapshots']) <= 3
        assert all(layer['spatial_view'] for layer in safe['layers'])
        assert all(snapshot['sha256'] for snapshot in safe['snapshots'])
        draft = safe['draft']
        assert draft['visual_inspection'] == (mode == 'C')
        assert draft['synthesis'] == 'EVIDENCE_BOUND_PLAYER_PROFILE'
        assert draft['draft'] == safe['answer_fallback']
        assert len(draft['draft'].split('\n\n')) == 2
        assert 'StatsBomb 360' in draft['draft'] and 'cannot establish causes' in draft['draft']
        for fact in evidence:
            assert fact in draft['draft']
        if question == FODEN_QUESTION:
            profile = safe['verified_facts']['player_profile']
            assert profile['club'] == 'Manchester City'
            assert (profile['summary']['assists'], profile['summary']['statsbomb_assists']) == (2, 1)
            assert [(assist['clock'], assist['goal_clock']) for assist in profile['assists']] == [
                ('45+2:14', '45+2:17'), ('56:42', '56:43')]
            assert {assist['event_id'] for assist in profile['assists']} <= {
                layer['source']['event_uuid'] for layer in safe['layers']}
        elif role == 'GK':
            save = safe['verified_facts']['player_profile']['saves'][0]
            assert save['event_id'] in {layer['source']['event_uuid'] for layer in safe['layers']}


def test_player_spotlight_unused_substitute_and_grounded_fallback(england_senegal, monkeypatch):
    workflow = england_senegal
    for name, team in [('Aaron Ramsdale', 'England'), ('Timothy Dieng', 'Senegal')]:
        question = f'Did {name} play in this match?'
        safe = anyio.run(workflow.run_full_match, ENGLAND_SENEGAL, question, 'C').safe()
        assert safe['verified_facts']['player_profile']['played'] is False
        assert safe['answer_fallback'] == f'{name} was named on the {team} bench and did not enter the match.'
        assert safe['model_calls'] == 0 and safe['layers'] == []

    def injected_stats(*args):
        return {'draft': '{"reading":"key_moments","goals":9,"minute":"91:64"}'}

    monkeypatch.setattr(workflow.model, 'request', injected_stats)
    safe = anyio.run(workflow.run_full_match, ENGLAND_SENEGAL, FODEN_QUESTION, 'C').safe()
    assert safe['error'] == 'FULL_MATCH_PROSE_VALIDATION_FAILED'
    assert safe['draft'] is None and '91:64' not in safe['answer_fallback']
    assert '0 goals and 0 shots' in safe['answer_fallback'] and '2 assists' in safe['answer_fallback']
    assert len(safe['answer_fallback'].split('\n\n')) == 2 and safe['layers']


@pytest.mark.parametrize('match_id, teams, player, label', [
    (3869685, ('Argentina', 'France'), 'Axel Disasi', 'After substitution'),
    (3857284, ('Germany', 'Japan'), 'Youssoufa Moukoko', 'Related event'),
])
def test_late_substitute_frames_are_clearly_labeled(match_id, teams, player, label, tmp_path, monkeypatch):
    question = f"Analyze {player}'s performance in this match."
    sources = pinned_spotlight_workflow(match_id, teams, tmp_path, monkeypatch)
    try:
        safe = anyio.run(next(sources).run_full_match, match_id, question, 'C').safe()
        assert safe['verified_facts']['player_profile']['played']
        assert safe['full_match_focus']['matched_event_count'] > 0
        assert safe['snapshots'] and safe['layers']
        assert safe['verified_facts']['context_events']
        assert all(view['title'] == label for view in safe['snapshots'])
        assert all(panel['source']['player_event_context']['label'] == label for panel in safe['panels'])
    finally:
        sources.close()


@pytest.mark.skipif(not os.getenv('TACTICSCOPILOT_REAL_FULL_MATCH_SMOKE'),
                    reason='Opt-in pinned StatsBomb and Qwen processor check')
def test_pinned_world_cup_final_with_actual_qwen_processor(tmp_path, monkeypatch):
    from tacticscopilot.web import literature_context_root

    app = Prototype()
    app.workflow.private_root = tmp_path
    app.workflow.model = model = Model()
    try:
        sources = {mid: app.workflow.service.authenticated_match_log(mid) for mid in (3869685, 3869354, ENGLAND_SENEGAL)}
        source = sources[3869685]
        monkeypatch.setattr(app.workflow.service, 'authenticated_match_log', sources.__getitem__)
        assert len(source.events) == 4407
        assert app.workflow.corpus_root == literature_context_root()
        menu = app.matches()
        assert menu['match_count'] == 52
        assert [stage['name'] for stage in menu['stages']] == [
            'Group Stage', 'Round of 16', 'Quarter-finals', 'Semi-finals', 'Final'
        ]
        question = 'Compare shooting chances in extra time for Argentina and France.'
        result = anyio.run(app.workflow.run_full_match, 3869685, question, 'C')
        facts = result.safe()['verified_facts']
        assert facts['category_counts']['counts'] == {'shot': 12, 'goal': 2}
        assert facts['counts_by_team']['Argentina']['counts'] == {'shot': 8, 'goal': 1}
        timing = locate_full_match(3869685, source.events, source.frames, TEAMS, '46:20')
        assert timing['exact_event_count'] == 0 and timing['periods'] == [2]
        assert 'No event was recorded at the exact second' in timing['summary_note']
        assert any(e['period'] == 1 and (e['minute'], e['second']) == (46, 20) for e in source.events)
        awards = locate_full_match(3869685, source.events, source.frames, TEAMS, 'How many penalties were awarded?')
        assert awards['category_counts']['counts'] == {'penalty_awarded': 3}
        for question, expected in (
            (GOAL_QUESTION, [(MBAPPE['name'], 3)]),
            ('Who scored at least two goals?', [(MBAPPE['name'], 3), (MESSI['name'], 2)]),
            ('Who scored more than five goals?', []),
            ('Who committed the most fouls?', [('Julián Álvarez', 8)]),
            ('Who took at least 3 corners?', [(MESSI['name'], 6), ('Kingsley Coman', 3)]),
        ):
            found = locate_full_match(3869685, source.events, source.frames, TEAMS, question)
            assert [(row['player'], row['count']) for row in found['filtered_matches']] == expected
        inputs = []
        candidate = '3857259:2:671b9f57-dfe1-479d-84fd-8b7a9130cbce'
        cases = [
            ('sequence', 3857259, candidate, 'Explain how the defense broke down during this transition'),
            ('full-match', 3869685, None,
             'Compare shooting chances in extra time for Argentina and France. What does the visible space show?'),
            ('player-rollups', 3869354, None, PLAYER_QUESTION),
            ('comparative-goals', 3869685, None, GOAL_QUESTION),
            ('Foden', ENGLAND_SENEGAL, None, FODEN_QUESTION),
            ('Saka', ENGLAND_SENEGAL, None, SAKA_QUESTION),
        ]
        for label, match, candidate, question in cases:
            for mode in ('B', 'C'):
                result = anyio.run(app.workflow.run_assisted, match, candidate, question, mode)
                assert result.safe()['status'] == 'AVAILABLE_WITH_LIMITATIONS'
                packet, image = model.calls[-1][1:]
                paths = []
                if label == 'player-rollups':
                    safe = result.safe()
                    verified = safe['verified_direct_answer']['text']
                    assert safe['full_match_focus']['matched_event_count'] == 82
                    for name, count, clock in (('Bukayo Saka', 3, '48:14'), ('Adrien Rabiot', 3, '18:43'),
                                               ('Antoine Griezmann', 3, '38:40'), ('Philip Foden', 4, '29:19')):
                        assert f'{name} ({count} · {clock}' in verified
                        assert f'{name}={count} ({clock}' in packet['evidence']
                    if mode == 'C':
                        assert 'anonymous players inside the camera view' in safe['draft']['draft']
                        assert 'pitch-map units' not in safe['draft']['draft']
                if label == 'comparative-goals':
                    safe = result.safe()
                    assert safe['draft']['draft'] == FINAL_ANSWER
                    assert [(layer['source']['period'], layer['source']['timestamp']) for layer in safe['layers']] == [
                        (2, '00:34:24.975'), (2, '00:35:59.025'), (4, '00:12:05.189'),
                    ]
                if mode == 'C':
                    assert result.safe()['draft']['visual_inspection']
                    if label == 'sequence':
                        assert '[L1]' in result.safe()['draft']['draft']
                    raw = tmp_path / f'{label}.png'
                    raw.write_bytes(image)
                    paths = [_bounded_storyboard_file(raw, tmp_path, label)]
                messages = workflow_messages(
                    dict(question=question, packet=dict(packet, workflow_operation='draft')), paths)
                if label == 'player-rollups':
                    messages = check_prompt(packet, question, paths[0] if paths else None)
                    assert 'Philip Foden=4' in messages[1]['content'][-1]['text']
                if label == 'comparative-goals':
                    check_prompt(packet, question, paths[0] if paths else None)
                if label in ('Foden', 'Saka'):
                    wire = json.loads(messages[1]['content'][-1]['text'])
                    assert len(wire['permitted_evidence'].encode()) <= FULL_MATCH_EVIDENCE_BYTES
                    assert packet['player_spotlight']['choices']
                inputs.append((f'{label}-{mode}', messages, generation_cap('draft', packet)))
        code = """
import json, sys
from transformers import AutoProcessor
processor = AutoProcessor.from_pretrained(sys.argv[1], local_files_only=True)
results = {}
for label, messages, cap in json.load(sys.stdin):
    batch = processor.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                          return_dict=True, return_tensors='pt')
    ids = batch['input_ids']
    visual = int((ids == processor.tokenizer.convert_tokens_to_ids('<|image_pad|>')).sum())
    results[label] = (ids.shape[1], visual, cap)
print(json.dumps(results))
"""
        reply = subprocess.run([os.environ['TACTICSCOPILOT_TOKENIZER_PYTHON'], '-c', code,
                                os.environ['TACTICSCOPILOT_QWEN_FOUNDATION']], input=json.dumps(inputs),
                               text=True, capture_output=True, check=True, timeout=120)
        for label, (tokens, visual, cap) in json.loads(reply.stdout).items():
            print(f'Pinned Qwen {label}: {tokens} input ({visual} visual) + {cap} generation = {tokens + cap}.')
            assert bool(visual) == label.endswith('-C')
            assert tokens + cap < WORKER_TOKEN_LIMIT
    finally:
        app.close()
