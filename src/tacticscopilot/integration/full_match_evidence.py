"""Build browser-ready full-match evidence from authenticated host records."""

from hashlib import sha256
import re

from tacticscopilot import mcp_tools
from tacticscopilot.evidence_view import EvidenceViewError, build_evidence_view
from tacticscopilot.full_match_locator import (
    CATEGORY_LABELS, NO_FRAME, event_clock, player_spotlight_candidate, spotlight_events, spotlight_offsides,
    spotlight_player_id,
)
from tacticscopilot.match_analytics import SAVES, _name
from tacticscopilot.match_lineups import build_match_lineups
from tacticscopilot.metrics import compute_panel_metrics
from tacticscopilot.presentation import render_event_snapshot, render_match_storyboard
from tacticscopilot.wc2022_clubs import roster_names

TITLES = {
    1: ('Focal event',),
    2: ('Earlier event', 'Later event'),
    3: ('Earlier event', 'Middle event', 'Later event'),
}
ACTOR_VISIBILITY_LIMIT = (
    'Named event actors come from StatsBomb event records. Surrounding players in StatsBomb 360 freeze frames '
    'are anonymous and limited to the broadcast camera view.'
)
DISPLAY_NAMES = {
    'Kylian Mbappé Lottin': 'Kylian Mbappé',
    'Lionel Andrés Messi Cuccittini': 'Lionel Messi',
    'Ángel Fabián Di María Hernández': 'Ángel Di María',
}
COUNT_WORDS = ('zero', 'one', 'two', 'three', 'four', 'five', 'six')
COMPARISON_WORDS = dict(gt='more than', gte='at least', lt='fewer than', lte='at most', eq='exactly')
COMPARISON_SYMBOLS = dict(gt='>', gte='≥', lt='<', lte='≤', eq='=')
PLAYER_SCOPE = 'StatsBomb 360 snapshots show only camera-visible, anonymous players and cannot establish causes.'
PLAYER_READINGS = ('key_moments', 'distribution')
ENGLAND_SENEGAL = 3869118
# The FA credits this assist. The pinned pass and goal have no StatsBomb assist link.
KANE_GOAL = '4d429090-9143-4daa-ac16-ed3c8963ad7b'
FODEN_PASS = '9d3c1855-e322-424d-9ae0-960e28b809a8'
FA_REPORT = ('https://www.englandfootball.com/england/mens-senior-team/fixtures-results/2022/'
             'england-v-senegal-round-of-16-fifa-world-cup-qatar-2022-sunday-4-december-2022')


def _clock(event):
    return event_clock(event)['label']


def _moment(event, **facts):
    return dict(event_id=event['id'], clock=_clock(event), period=event['period'],
                timestamp=event['timestamp'], **facts)


def _short_name(name):
    return DISPLAY_NAMES.get(name, name)


def build_player_spotlight(match_id, question, artifacts):
    """Load the squad only for profile-shaped questions and join exact event relationships."""
    if not player_spotlight_candidate(question):
        return None
    events = artifacts.events
    aliases = roster_names(artifacts.team_names)
    if spotlight_player_id(events, artifacts.team_names, question, aliases) is None:
        return None
    squads = mcp_tools._pinned_raw(f'lineups/{match_id}.json')
    roster = aliases + [player for squad in squads for player in squad['lineup']]
    pid = spotlight_player_id(events, artifacts.team_names, question, roster)
    if pid is None:
        return None
    teams = {squad['team_name']: squad['team_id'] for squad in squads}
    home, away = (dict(id=teams[name], name=name) for name in artifacts.team_names)
    match = dict(match_id=match_id, stage=None, home_team=home, away_team=away)
    lineups = build_match_lineups(match, events, squads)
    entry = next(((team, player) for team in lineups['teams']
                  for player in team['starters'] + team['substitutes'] if player['player_id'] == pid), None)
    if entry is None:
        return None
    team, player = entry
    report_shots = bool(re.search(r'\b(?:goals?|shots?|scor\w*|shoot\w*)\b', question, flags=re.I))
    profile = {key: player[key] for key in (
        'player_id', 'full_name', 'club', 'used', 'starter', 'position_name', 'role_group',
        'minutes_played', 'observed_seconds_played')}
    profile.update(team=team['name'], played=player['used'], report_shots=report_shots,
                   assist_event_ids=[], related_frame_events={})
    if not player['used']:
        return profile, []

    rows = spotlight_events(events, pid)
    profile.update({key: player[key] for key in ('summary', 'passing', 'defending', 'goalkeeping', 'shooting')})
    by_id = {event['id']: event for event in events}
    linked_passes = {event['pass']['assisted_shot_id']: event for event in events
                     if event.get('pass', {}).get('assisted_shot_id')}
    credited = {}
    if match_id == ENGLAND_SENEGAL and KANE_GOAL in by_id and FODEN_PASS in by_id:
        shot, passing = by_id[KANE_GOAL], by_id[FODEN_PASS]
        if (_name(shot['shot'], 'outcome') == 'Goal'
                and passing['pass']['recipient']['id'] == shot['player']['id']):
            credited[KANE_GOAL] = passing

    shots, assists, key_passes, saves, substitutions = [], [], [], [], []
    related_frames = profile['related_frame_events']
    for event in rows:
        uid = event['id']
        if shot := event.get('shot'):
            recorded_pass = by_id.get(shot.get('key_pass_id')) or linked_passes.get(uid)
            shot_pass = recorded_pass or credited.get(uid)
            shots.append(_moment(event, body_part=_name(shot, 'body_part'), play=_name(shot, 'type'),
                                 outcome=_name(shot, 'outcome'), xg=shot.get('statsbomb_xg'),
                                 supplied_by=_name(shot_pass or {}, 'player'),
                                 supplying_event_id=shot_pass['id'] if shot_pass else None,
                                 supplying_source='StatsBomb' if recorded_pass else FA_REPORT if shot_pass else None))
        elif passing := event.get('pass'):
            target = by_id.get(passing.get('assisted_shot_id'))
            credited_assist = bool(credited) and uid == FODEN_PASS
            if credited_assist:
                target = by_id[KANE_GOAL]
            if passing.get('goal_assist') or credited_assist:
                scorer = _name(target or {}, 'player') or _name(passing, 'recipient')
                assists.append(_moment(event, scorer=scorer, goal_clock=_clock(target) if target else None,
                                       goal_event_id=target['id'] if target else None,
                                       source=FA_REPORT if credited_assist else 'StatsBomb'))
            if passing.get('shot_assist'):
                key_passes.append(_moment(event, recipient=_name(passing, 'recipient') or _name(target or {}, 'player'),
                                          shot_event_id=target['id'] if target else None))
            if target:
                related_frames[uid] = target['id']
        elif _name(event.get('goalkeeper') or {}, 'type') in SAVES:
            shot = next((by_id[other] for other in event.get('related_events', ())
                         if by_id.get(other, {}).get('shot')), None)
            saves.append(_moment(event, shooter=_name(shot or {}, 'player'), shot_event_id=shot['id'] if shot else None))
            if shot:
                related_frames[uid] = shot['id']
        elif sub := event.get('substitution'):
            entering = sub['replacement']['id'] == pid
            teammate = _name(event, 'player') if entering else _name(sub, 'replacement')
            substitutions.append(_moment(event, direction='on' if entering else 'off', teammate=teammate,
                                         minute=event['minute']))
    profile.update(shots=shots, assists=assists, key_passes=key_passes, saves=saves, substitutions=substitutions,
                   assist_event_ids=[moment['event_id'] for moment in assists])
    for group in ('summary', 'passing'):
        stats = profile[group]
        profile[group] = dict(stats, statsbomb_assists=stats['assists'], assists=len(assists))
    offsides = spotlight_offsides(events, pid)
    profile['summary']['offsides'] = len(offsides)
    profile['offside_events'] = [_moment(event) for event in offsides]
    return profile, rows


def snapshot_layers(panels, presentation):
    """Use the sequence stack's panel and observed-coordinate contracts."""
    return [dict(panel, spatial_view=snapshot['spatial_view']) for panel, snapshot in zip(panels, presentation)]


def match_snapshots(match_id, artifacts, focus, *, storyboard):
    """Keep observed-coordinate views browser-only and measure each independently."""
    events = {row['id']: row for row in artifacts.events}
    views = []
    invalid = False
    for uid in focus['anchor_event_ids']:
        event = events[uid]
        try:
            view = build_evidence_view(match_id, event, artifacts.frames[uid])
        except EvidenceViewError:
            invalid = True
            continue
        views.append((view, event))
    if invalid:
        focus['summary_note'] += ' A recorded 360 frame could not be used for a spatial view.'
    if not views and focus['matched_event_count'] and not invalid:
        if not focus['focal_event']:
            focus['summary_note'] += ' No StatsBomb 360 freeze frame was recorded for the matched events.'

    panels, presentation, images, numeric, board = [], [], [], [], []
    for i, ((view, event), title) in enumerate(zip(views, TITLES.get(len(views), ()))):
        metrics = compute_panel_metrics(view)
        source = dict(metrics['source'], dataset_revision=artifacts.source['dataset_revision'],
                      clock=event_clock(event))
        label = f'T{i}'
        action = event['type']['name']
        details = event.get('goalkeeper' if action == 'Goal Keeper' else action.lower().replace(' ', '_'), {})
        pressure = ('RECORDED_TRUE' if event.get('under_pressure') is True else
                    'RECORDED_FALSE' if event.get('under_pressure') is False else 'NOT_RECORDED')
        outcome = details.get('outcome', {}).get('name')
        frame_context = focus.get('anchor_context', {}).get(event['id'])
        if frame_context:
            title, player_event_id = frame_context
            source['player_event_context'] = dict(label=title, player_event_id=player_event_id)
        panel = dict(panel=label, source=source, action=action, pressure=pressure, outcome=outcome,
                     availability=dict(event_exists=True, frame_exists=True,
                                       camera_observations=bool(view.observed_players)),
                     source_warnings=metrics['source_issue_codes'])
        panels.append(panel)
        for key, metric in metrics['metrics'].items():
            available = metric['status'] == 'AVAILABLE'
            numeric.append(dict(source=source, metric_key=key, value=metric['value'], unit=metric['unit'],
                                availability=metric['status'], definition=metric['definition'],
                                limitations=metric['limitations'], unavailable_reasons=metric['unavailable_reasons'],
                                validation=dict(status='VERIFIED_DETERMINISTIC_FACT' if available else 'UNAVAILABLE')))
        png, provenance = render_event_snapshot(view, match_clock=source['clock'])
        presentation.append(dict(provenance, source=source, label=label, title=title, action=action, image_index=i,
                                 sha256=sha256(png).hexdigest(), renderer_version=provenance['version'],
                                 spatial_view=view.to_observed_payload()))
        images.append(png)
        board.append((view, dict(clock=source['clock'], action=action, team=event['team']['name'])))
    focus['has_360_geometry'] = any(claim['availability'] == 'AVAILABLE' for claim in numeric)
    if views and not focus['has_360_geometry']:
        focus['summary_note'] += ' Recorded 360 views are available, but their geometry measurements are unavailable.'
    return panels, presentation, tuple(images), numeric, render_match_storyboard(board) if board and storyboard else None


def count_phrase(counts):
    return ', '.join(f"{value} {CATEGORY_LABELS.get(key, key.replace('_', ' ') + ('s' if value != 1 else ''))}"
                     for key, value in counts.items())


def _join(items):
    return ' and '.join(items) if len(items) < 3 else ', '.join(items[:-1]) + ', and ' + items[-1]


def _count_word(count):
    return COUNT_WORDS[count] if count < len(COUNT_WORDS) else str(count)


def _quantity(count, singular, plural=None):
    return f'{count} {singular if count == 1 else plural or singular + "s"}'


def _ordinal(value):
    suffix = 'th' if 11 <= value % 100 <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(value % 10, 'th')
    return f'{value}{suffix}'


def _shot_phrase(shot):
    outcome = {'Goal': 'goal', 'Off T': 'off-target shot', 'Wayward': 'off-target shot',
               'Post': 'shot off the woodwork', 'Saved': 'saved shot', 'Blocked': 'blocked shot'}
    body = {'Left Foot': 'left-footed', 'Right Foot': 'right-footed', 'Head': 'headed'}.get(shot['body_part'])
    xg = f"{shot['xg']:.3f} xG" if shot['xg'] is not None else None
    detail = ', '.join(part for part in (shot['play'].lower() if shot['play'] else None, xg) if part)
    phrase = 'a ' + ' '.join(filter(None, (body, outcome.get(shot['outcome'], 'shot'))))
    if shot['outcome'] and shot['outcome'] not in outcome:
        phrase += f" recorded as {shot['outcome'].lower()}"
    creator = shot['supplied_by']
    return f"{phrase} at {shot['clock']}" + (f" ({detail})" if detail else '') + (
        f" from {_short_name(creator)}'s pass" if creator else ' with no linked setup pass')


def _moment_phrases(moments, describe):
    parts = [describe(moment) for moment in moments[:3]]
    return _join(parts) if len(moments) <= 3 else 'including ' + _join(parts)


def _assist_phrase(assist):
    scorer = _short_name(assist['scorer']) or 'a teammate'
    goal = f" for the {assist['goal_clock']} goal" if assist['goal_clock'] else ''
    source = ' (credited by England Football)' if assist['source'] == FA_REPORT else ''
    return f"{scorer} at {assist['clock']}{goal}{source}"


def player_spotlight_prose(profile, reading=PLAYER_READINGS[0]):
    name = _short_name(profile['full_name'])
    team = profile['team']
    if not profile['played']:
        return f'{name} was named on the {team} bench and did not enter the match.'

    stats = profile['summary']
    role = profile['role_group']
    position = profile['position_name']
    club = f" ({profile['club']})" if profile['club'] else ''
    appearance = 'started' if profile['starter'] else 'came off the bench'
    if position in ('Left Wing', 'Right Wing'):
        appearance += f' on the {position.lower()}'
    elif position:
        appearance += f' at {position.lower()}' if role != 'GK' else ' in goal'
    minutes = profile['minutes_played']
    duration = _quantity(minutes, 'full regulation minute') if minutes else 'under one full regulation minute'
    p1 = [f"{name}{club} {appearance} for {team} and played {duration}."]
    defense = _join([f"{stats['tackles_won']} of {stats['tackles_attempted']} tackles won",
                     _quantity(stats['interceptions'], 'interception'), _quantity(stats['clearances'], 'clearance'),
                     _quantity(stats['blocks'], 'block')])
    if role == 'GK':
        keeper = profile['goalkeeping']
        detail = _moment_phrases(profile['saves'], lambda event:
                                 f"at {event['clock']}" + (f" from {_short_name(event['shooter'])}" if event['shooter'] else ''))
        p1.append(f"He recorded {_quantity(keeper['saves'], 'save')}"
                  + (f" ({detail})" if detail else '') + f" and faced {_quantity(keeper['shots_faced'], 'shot')}.")
    elif role == 'DEF':
        p1.append(f'His defensive work included {defense}.')
    if profile['report_shots'] or profile['shots']:
        shooting = f"He finished with {_quantity(stats['goals'], 'goal')} and {_quantity(stats['shots'], 'shot')}"
        if profile['shots']:
            shooting += f" ({profile['shooting']['xg']:.2f} total xG)"
            ranked = sorted(profile['shots'], key=lambda shot: shot['outcome'] != 'Goal')
            examples = _join([_shot_phrase(shot) for shot in ranked[:3]])
            shooting += f'. His chances included {examples}'
        p1.append(shooting + '.')
    if profile['assists']:
        details = _moment_phrases(profile['assists'], _assist_phrase)
        p1.append(f"He provided {_quantity(len(profile['assists']), 'assist')}, setting up {details}.")
    if profile['substitutions']:
        changes = []
        for sub in profile['substitutions']:
            minute = f" in the {_ordinal(sub['minute'] + 1)} minute" if '+' not in sub['clock'] else ''
            verb = 'He replaced ' if sub['direction'] == 'on' else 'He was replaced by '
            changes.append(f"{verb}{_short_name(sub['teammate'])} at {sub['clock']}{minute}.")
        p1.extend(changes)

    accuracy = f" ({stats['pass_accuracy_pct']:.1f}%)" if stats['pass_accuracy_pct'] is not None else ''
    passing = f"He completed {stats['passes_completed']} of {stats['passes_attempted']} passes{accuracy}"
    if profile['key_passes']:
        details = _moment_phrases(profile['key_passes'], lambda event:
                                  (f"to {_short_name(event['recipient'])} " if event['recipient'] else '') + f"at {event['clock']}")
        passing += f", with {_quantity(len(profile['key_passes']), 'key pass', 'key passes')} ({details})"
    involvement = []
    if role != 'GK' or stats['dribbles_attempted']:
        involvement.append(f"completed {stats['dribbles_completed']} of {stats['dribbles_attempted']} attempted dribbles"
                           if stats['dribbles_attempted'] else 'attempted no dribbles')
    if role not in ('DEF', 'GK') and stats['tackles_attempted']:
        involvement.append(f"won {stats['tackles_won']} of {stats['tackles_attempted']} tackles")
    for key, label, verb in (
        ('interceptions', 'interception', 'made'), ('clearances', 'clearance', 'made'), ('blocks', 'block', 'made'),
        ('fouls_committed', 'foul', 'committed'), ('fouls_won', 'foul', 'won'), ('offsides', 'offside', 'recorded'),
        ('yellow_cards', 'yellow card', 'received'), ('red_cards', 'red card', 'received'),
    ):
        if stats[key] and (role != 'DEF' or key not in ('interceptions', 'clearances', 'blocks')):
            involvement.append(verb + ' ' + _quantity(stats[key], label))
    contribution = [passing + '.']
    if involvement:
        contribution.append('He ' + _join(involvement) + '.')
    if reading == 'key_moments' and (role == 'DEF' or (profile['shots'] and not profile['assists'])):
        contribution.reverse()
    if reading == 'distribution' and role not in ('DEF', 'GK') and len(p1) > 2 and profile['assists']:
        # Keep the substitution last while letting the model lead with chance creation.
        p1.insert(1, p1.pop(1 + bool(profile['report_shots'] or profile['shots'])))
    score = f"His Event Impact Score was {stats['impact_score']:.1f}."
    return ' '.join(p1) + '\n\n' + ' '.join([*contribution, score, PLAYER_SCOPE])


def compact_player_spotlight(profile, byte_limit):
    """Keep exact totals and fit complete moment rows within the evidence allowance."""
    lines = [' | '.join(str(profile[key]) for key in ('full_name', 'team', 'position_name', 'role_group', 'club')
                        if profile[key])]
    if not profile['played']:
        return lines[0] + ' | unused substitute'
    stats = profile['summary']
    keys = ('goals', 'shots', 'passes_completed', 'passes_attempted', 'pass_accuracy_pct', 'dribbles_completed',
            'dribbles_attempted', 'tackles_won', 'tackles_attempted', 'interceptions', 'clearances', 'blocks',
            'fouls_committed', 'fouls_won', 'offsides', 'yellow_cards', 'red_cards', 'impact_score')
    lines.append(', '.join(f'{key}={stats[key]}' for key in keys))
    lines.append(f"minutes={profile['minutes_played']}, assists={len(profile['assists'])}, "
                 f"key_passes={len(profile['key_passes'])}, saves={len(profile['saves'])}, xg={profile['shooting']['xg']}")
    moments = [f"{sub['clock']} sub {sub['direction']} with {_short_name(sub['teammate'])}"
               for sub in profile['substitutions']]
    moments.extend('assist: ' + _assist_phrase(event) for event in profile['assists'])
    moments.extend(_shot_phrase(event) for event in sorted(profile['shots'], key=lambda shot: shot['outcome'] != 'Goal'))
    moments.extend(f"{event['clock']} save from {event['shooter'] or 'shooter unnamed'}" for event in profile['saves'])
    moments.extend(f"{event['clock']} key pass to {event['recipient'] or 'recipient unnamed'}" for event in profile['key_passes'])
    for moment in moments:
        if len('\n'.join([*lines, moment]).encode('utf-8')) <= byte_limit:
            lines.append(moment)
    return '\n'.join(lines)


def _category_count(category, count):
    label = CATEGORY_LABELS.get(category, category.replace('_', ' ') + 's')
    if count != 1:
        return label
    if category in ('yellow_card', 'red_card'):
        return label.removesuffix('s')
    noun, space, detail = label.partition(' ')
    return noun.removesuffix('s') + space + detail


def _comparison_sentences(focus):
    constraint = focus['count_constraint']
    key, operator, target = (constraint[k] for k in ('category', 'operator', 'threshold'))
    matches = focus['filtered_matches']
    subject = constraint['subject']
    scope = dict(excluded='excluding the penalty shootout', included='including successful shootout kicks',
                 shootout_only='in the penalty shootout')[focus['shootout_scope']]
    location = ' vs. '.join(focus['match_teams'])
    if focus['locator_kind'] in ('phase', 'minute', 'timestamp', 'minute_range') and focus['shootout_scope'] != 'shootout_only':
        location += f" ({focus['clock_window_label']})"
    label = _category_count(key, 2)
    phrase = 'the most ' + label if operator == 'max' else (
        f"{COMPARISON_WORDS[operator]} {_count_word(target)} {_category_count(key, target)}")
    # Match goals and shootout kicks have separate source clocks and labels.
    if key == 'goal' and focus['shootout_scope'] == 'shootout_only':
        label = 'successful kicks'
        phrase = phrase.replace('goal', 'successful kick')

    def name(row):
        return DISPLAY_NAMES.get(row['player'], row['player']) or row['team']

    def timing(row, *, kinds=False):
        return _join([moment['clock'] + (f" ({moment['kind']})" if kinds and moment['kind'] else '')
                      for moment in row['moments']])

    def total(row, *, kinds=False):
        count = row['count']
        noun = _category_count(key, count)
        if key == 'goal' and focus['shootout_scope'] == 'shootout_only':
            noun = 'successful kick' if count == 1 else label
        if key == 'goal' and focus['shootout_scope'] == 'included':
            regular = sum(moment['period'] != 5 for moment in row['moments'])
            kicks = count - regular
            noun = (f"combined ({regular} match {'goal' if regular == 1 else 'goals'} and "
                    f"{kicks} shootout {'kick' if kicks == 1 else 'kicks'})")
        return f"{_count_word(count)} {noun} at {timing(row, kinds=kinds)}" if key == 'goal' else f"{_count_word(count)} {noun}"

    scope_note = f' ({scope})' if key == 'goal' else ''
    if not matches:
        threshold = f" ({COMPARISON_SYMBOLS[operator]} {target})" if operator != 'max' else ''
        lead = [f'No {subject} met the threshold{threshold} in this match{scope_note}.']
    else:
        names = _join([name(row) for row in matches])
        verb = {'goal': 'scored', 'foul': 'committed', 'corner': 'took'}.get(key, 'recorded')
        if key == 'foul':
            phrase = phrase.removesuffix(' committed')
        if key == 'corner':
            phrase = phrase.removesuffix(' taken')
        if len(matches) == 1:
            only = 'Only ' if operator != 'max' else ''
            lead = [f'{only}{names} {verb} {phrase} in {location}{scope_note}, finishing with {total(matches[0], kinds=True)}.']
            infinitive = {'scored': 'score', 'recorded': 'record', 'committed': 'commit', 'took': 'take'}[verb]
            lead.append(f'{names} was the only {subject} to {infinitive} '
                        f'{phrase} in {location}{scope_note}, with {total(matches[0], kinds=True)}.' if only else
                        f'{names} led {location} with {total(matches[0], kinds=True)}{scope_note}.')
        else:
            details = _join([f'{name(row)} ({total(row, kinds=True)})' for row in matches])
            if operator == 'max':
                lead = [f'{details} tied for {phrase} in {location}{scope_note}.']
            else:
                lead = [f'{details} {verb} {phrase} in {location}{scope_note}.']
    context = []
    if focus['excluded_context']:
        others = focus['excluded_context']
        if key == 'goal' and operator == 'gt' and target == 2 and len(others) == 2 and all(
                1 <= row['count'] <= 2 for row in others):
            split = _join([f"{name(row)} scored {'once' if row['count'] == 1 else 'twice'} ({timing(row)})"
                           for row in others])
            context = [f'{split}, so neither exceeded two goals.']
        else:
            groups = _join([f"{name(row)} ({total(row) if key != 'goal' or focus['shootout_scope'] != 'included' else str(row['count']) + ' combined'})"
                            for row in others])
            context = [f'{groups} did not meet the requested comparison.']
    return lead, context


def _describe_event(event):
    player, team, action = (event[key] for key in ('player', 'team', 'action'))
    name = DISPLAY_NAMES.get(player, player) or team
    affiliation = f' for {team}' if player and team else ''
    clock = event['clock']['label']
    if event['card']:
        return f"{name} received a {event['card'].lower()} at {clock}"
    if 'goal' in event['categories']:
        goal = 'a successful shootout kick' if event['period'] == 5 else (
            'a penalty goal' if event['action_type'] == 'Penalty' else 'a goal')
        return f'{name} scored {goal}{affiliation} at {clock}'
    actions = {'Pass': 'made a pass', 'Ball Recovery': 'recovered the ball', 'Carry': 'carried the ball',
               'Interception': 'made an interception', 'Shot': 'took a shot', 'Foul Committed': 'committed a foul'}
    verb = actions.get(action, f'was involved in the recorded {action.lower()}')
    return f'{name} {verb}{affiliation} at {clock}'


def match_answer_sentences(focus, panels=(), numeric=(), literature=None):
    """License whole assertions so a generated count cannot attach to the wrong actor."""
    events = focus['matched_events']
    if 'count_constraint' in focus:
        lead, context = _comparison_sentences(focus)
    elif not events:
        lead, context = [focus['summary_note']], []
    elif focus['actor_query'] and not focus['focal_event'] and focus['locator_kind'] not in ('timestamp', 'minute'):
        groups = []
        for rollup in focus['player_rollups']:
            category = rollup['category']
            rows = sorted((row for team in rollup['teams'] for row in team['players'] if row['player']),
                          key=lambda row: -row['count'])
            actors = [f"{DISPLAY_NAMES.get(row['player'], row['player'])} recorded {row['count']} "
                      f"{_category_count(category, row['count'])} ({_join([m['clock'] for m in row['moments']])})"
                      for row in rows[:2]]
            if actors:
                groups.append(_join(actors) + '.')
        lead, context = groups[:1], groups[1:3]
        if not lead:
            lead = ['The matched records do not name a player for this action.']
    else:
        selected = [focus['focal_event']] if focus['focal_event'] else []
        if focus['locator_kind'] in ('timestamp', 'minute'):
            selected = ([event for event in events if event['exact_clock_match']] or selected or events[:1])[:2]
        if selected:
            details = _join([_describe_event(event) for event in selected])
            lead = [details + '.', f'According to the StatsBomb event log, {details}.']
        else:
            counts = _join([f"{team} recorded {count_phrase(values['counts'])}"
                            for team, values in focus['counts_by_team'].items()])
            lead = [f"In the requested match window, {counts}."]
        context = []
    if ('count_constraint' not in focus and events and 'goal' in focus['category_counts']['counts']
            and (focus['locator_kind'] not in ('timestamp', 'minute') or any('goal' in e['categories'] for e in events))):
        scope = ('Successful shootout kicks are counted separately from match goals.' if focus['periods'] == [5] else
                 'Match goal totals exclude the penalty shootout.' if 5 not in focus['periods'] else
                 'This window includes both match play and the penalty shootout.')
        context.append(scope)
    if events and not panels and not any('No StatsBomb 360 freeze frame' in line for line in lead + context):
        context.append(NO_FRAME if focus['focal_event'] else 'No StatsBomb 360 view is available for these matched events.')
    limits = ('StatsBomb 360 shows only camera-visible players and cannot establish why the goals were scored.'
              if 'count_constraint' in focus and focus['count_constraint']['category'] == 'goal' and panels else
              'The pitch snapshots show anonymous players inside the camera view and cannot establish causes.' if panels else
              'These StatsBomb records describe what happened without establishing why.')
    extra = []
    if panels and 'count_constraint' not in focus and not focus['actor_query']:
        extra.append('The matched snapshots show separate recorded events at ' +
                     _join([panel['source']['clock']['label'] for panel in panels]) + '.')
        nearest = [f"{claim['value']} pitch-map units at {claim['source']['clock']['label']}" for claim in numeric
                   if claim['metric_key'] == 'nearest_observed_defender_distance' and claim['availability'] == 'AVAILABLE']
        if nearest:
            extra.append('The nearest visible defender was ' + _join(nearest) + '.')
    if literature and literature.get('passages') and literature['passages'][0].get('context'):
        passage = literature['passages'][0]
        extra.append(f"{passage['context']} [{passage['alias']}].")
    return dict(lead=lead, context=context[:2], limits=[limits], optional=extra)


def fallback_match_prose(sentences):
    return ' '.join([sentences['lead'][0], *sentences['context'], sentences['limits'][0]])


def _moment_text(moment):
    clock, outcome = moment['clock'], moment['outcome']
    return f"{clock}, {outcome}" if outcome else clock


def player_breakdown(rollups):
    """Present exact player counts with selected moments, grouped by category and team."""
    sections = []
    for group in rollups:
        category = group['category']
        label = CATEGORY_LABELS.get(category, category + 's').capitalize()
        teams = []
        for team in group['teams']:
            players = []
            for row in team['players']:
                moments = ' / '.join(_moment_text(moment) for moment in row['moments'])
                name = row['player'] or 'Actor name unavailable'
                players.append(f"• {name} ({row['count']} · {moments})")
            teams.append('\n'.join([team['team'], *players]))
        sections.append(label + '\n' + ('\n\n'.join(teams) if teams else 'No recorded events.'))
    return '\n\n'.join(sections)


def compact_player_breakdown(rollups, byte_limit):
    """Fit complete player rows, taking the highest count in each group first."""
    columns = [
        (group['category'], team['team'], team['players'])
        for group in rollups for team in group['teams']
    ]
    if not columns:
        return ''
    lines = ['Selected event actors (exact counts, one example each)']
    remaining = byte_limit - len(lines[0].encode('utf-8'))
    for rank in range(max(len(players) for _, _, players in columns)):
        for category, team, players in columns:
            if rank >= len(players):
                continue
            row = players[rank]
            name = row['player'] or 'Actor name unavailable'
            entry = f"{category} · {team} · {name}={row['count']} ({_moment_text(row['moments'][0])})"
            size = len(entry.encode('utf-8')) + len(' | ')
            if size <= remaining:
                lines.append(entry)
                remaining -= size
        if remaining < 40:
            break
    return ' | '.join(lines) if len(lines) > 1 else ''


def verified_match_answer(focus):
    """Give useful event and count facts even when local drafting is unavailable."""
    events = focus['matched_events']
    if 'player_profile' in focus:
        return dict(status='AVAILABLE', text=player_spotlight_prose(focus['player_profile']),
                    source_references=events[:3], source_warnings=[])
    if 'count_constraint' in focus:
        text = fallback_match_prose(match_answer_sentences(focus, [True] if focus['anchor_event_ids'] else []))
        return dict(status='AVAILABLE', text=text, source_references=events, source_warnings=[])
    parts = [focus['clock_window_label'] + '.']
    if not events:
        parts.append(focus['summary_note'])
        return dict(status='AVAILABLE', text=' '.join(parts), source_references=[], source_warnings=[])

    if focus['locator_kind'] not in ('timestamp', 'minute'):
        teams = focus['counts_by_team']
        parts.extend(f"{name} recorded {count_phrase(group['counts'])}."
                     for name, group in teams.items())
        if 'shot' in focus['category_counts']['counts']:
            parts.extend(f"{name} had {group['total_xg']} total StatsBomb xG over "
                         f"{group['shots_with_xg']} rated attempts."
                         for name, group in teams.items() if group['total_xg'] is not None)
    if focus['locator_kind'] == 'timestamp' or len(events) <= 3:
        display = events if len(events) <= 3 else sorted(
            sorted(events, key=lambda e: (not e['exact_clock_match'],
                                          abs(e['index'] - focus['focal_event']['index'])))[:3],
            key=lambda e: e['index'])
    else:
        display = [events[0], events[-1]]
    if not focus['actor_query']:
        parts.extend(f"{event['clock']['label']} · {event['team']} · {event['detail']}." for event in display)
    if focus['matched_event_count'] > len(display) and focus['locator_kind'] != 'timestamp':
        parts.append(f"{focus['matched_event_count']} event records matched in total.")
    parts.append(focus['summary_note'])
    text = ' '.join(parts)
    if focus['actor_query']:
        text += '\n\n' + player_breakdown(focus['player_rollups']) + '\n\n' + ACTOR_VISIBILITY_LIMIT
    return dict(status='AVAILABLE', text=text, source_references=display, source_warnings=[])
