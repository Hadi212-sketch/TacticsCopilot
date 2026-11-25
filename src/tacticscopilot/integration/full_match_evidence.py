"""Build browser-ready full-match evidence from authenticated host records."""

from hashlib import sha256

from tacticscopilot.evidence_view import EvidenceViewError, build_evidence_view
from tacticscopilot.full_match_locator import CATEGORY_LABELS, NO_FRAME, event_clock
from tacticscopilot.metrics import compute_panel_metrics
from tacticscopilot.presentation import render_event_snapshot, render_match_storyboard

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
        details = event.get(action.lower().replace(' ', '_'), {})
        pressure = ('RECORDED_TRUE' if event.get('under_pressure') is True else
                    'RECORDED_FALSE' if event.get('under_pressure') is False else 'NOT_RECORDED')
        outcome = details.get('outcome', {}).get('name')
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
