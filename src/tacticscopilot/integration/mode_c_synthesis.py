"""Render a Mode C reading from authenticated facts and a bounded VLM selection."""
import json
import re

METRICS = {
    'proximity': ('nearest_observed_defender_distance', 'The nearest visible opponent was', 'pitch-map units away'),
    'spread': ('observed_defending_cohort_hull_area', 'The area inside the outermost visible defenders covered',
               'square pitch-map units'),
    'visibility': ('observed_defending_outfield_count', 'The camera showed', 'opposing outfield players'),
}
SEQUENCE_LABELS = {'T0': 'Start', 'T1': 'Middle', 'T2': 'End'}
SEQUENCE_POSITIONS = {'Start': 'at the start', 'Middle': 'in the middle', 'End': 'at the end'}
LITERATURE_TOPICS = (
    (
        re.compile(r'\b(transition\w*|counterpress\w*|regain\w*|broke down|winning the ball|losing possession)\b', re.I),
        'defensive transitions lost possession repositioning defensively',
        False,
        '10.3390/sports4040054',
        'while it is repositioning itself defensively',
        'Casal and colleagues describe defensive transition as the reorganization that follows loss of possession',
        'The snapshots sample the situation around the recorded actions and cannot show the full reorganization.',
    ),
    (
        re.compile(r'\b(spac\w*|spatial|compact\w*|spread|width|shape|distance\w*|nearby)\b', re.I),
        'spatial control pitch control space quality distance',
        True,
        '10.3389/fspor.2021.676179',
        'pitch control measures the amount of dominance',
        'Martens and colleagues distinguish control of a pitch location from the value of that location',
        'Visible spacing provides a local comparison and cannot measure control or value across the pitch.',
    ),
)


def research_query(question):
    """Search the same authenticated index with vocabulary used in the literature."""
    terms = [topic[1] for topic in LITERATURE_TOPICS if topic[0].search(question)]
    return (' '.join(terms) + ' ' + question).strip()[:1000] if terms else question


def screen_literature(question, literature, *, observed_space):
    """Admit only authenticated excerpts that contain the reviewed contextual claim."""
    if literature['status'] != 'MATCH':
        return dict(literature, citations=[], passages=[])
    passages = {p['chunk_id']: p for p in literature['passages']}
    citations, accepted = [], []
    for pattern, _, needs_spacing, doi, anchor, context, bridge in LITERATURE_TOPICS:
        if not pattern.search(question) or (needs_spacing and not observed_space):
            continue
        for citation in literature['citations']:
            passage = passages.get(citation['chunk_id'])
            if (citation.get('doi') == doi and citation.get('references')
                    and citation.get('semantic_status') == 'TRACEABLE_SEMANTIC_REVIEW_REQUIRED' and passage
                    and passage['scientific_status'] == 'REVIEW_REQUIRED'
                    and anchor in ' '.join(passage['text'].lower().split())):
                alias = f'L{len(citations) + 1}'
                citations.append(dict(citation, alias=alias))
                accepted.append(dict(passage, alias=alias, context=context, bridge=bridge))
                break
    status = 'MATCH' if citations else 'REJECTED_MATCH_CONTEXT_RELEVANCE'
    return dict(literature, status=status, citations=citations, passages=accepted)


def synthesis_packet(panels, numeric, literature, *, question, intent, selected=None, visual, full_match=False,
                     supplemental=(), event_actors=False):
    """Keep only scoped facts and source-verified numbers in the synthesis prompt."""
    if event_actors:
        return dict(intent='event_actors', visual=visual, choices=['events'],
                    example_clocks=[p['source']['clock']['label'] for p in panels],
                    research={'status': literature['status'], 'passages': []})
    readings = []
    for panel in panels:
        label = panel['panel']
        if selected is not None and label not in selected:
            continue
        if intent == 'shot' and panel['action'] != 'Shot':
            continue
        if intent in ('carry', 'pass_geometry', 'pass_travel') and panel['action'] != (
                'Carry' if intent == 'carry' else 'Pass'):
            continue
        source = panel['source']
        facts = {
            c['metric_key']: c['value'] for c in numeric
            if c['source']['event_uuid'] == source['event_uuid']
            and c['availability'] == 'AVAILABLE'
            and c['validation']['status'] == 'VERIFIED_DETERMINISTIC_FACT'
        }
        readings.append(dict(
            label=source['clock']['label'] if full_match else SEQUENCE_LABELS[label],
            action=panel['action'], outcome=panel['outcome'], pressure=panel['pressure'],
            measurements={key: facts.get(metric[0]) for key, metric in METRICS.items()},
        ))
        if intent in ('pass_geometry', 'pass_travel'):
            readings[-1]['pass_segment'] = {
                m['key']: m['value'] for row in supplemental for m in row.get('measurements', [])
                if row['source']['event_uuid'] == source['event_uuid'] and m['status'] == 'AVAILABLE'
                and m['key'] in ('recorded_pass_segment_length', 'observed_defenders_near_recorded_pass_segment')
            }
    choices = [key for key in METRICS if any(r['measurements'][key] is not None for r in readings)]
    explicit_metric = None
    if re.search(r'\b(?:how many|number of|count of)\b.{0,70}\b(?:defenders?|opponents?|opposing outfield players)\b',
                 question, re.I):
        explicit_metric = 'visibility'
    elif re.search(r'\b(?:nearest|closest)\s+(?:visible\s+)?(?:defender|opponent)\b', question, re.I):
        explicit_metric = 'proximity'
    if explicit_metric in choices:
        choices = [explicit_metric]
    if intent == 'shape' and 'spread' in choices:
        choices.remove('spread')
        choices.insert(0, 'spread')
    return dict(intent=intent, visual=visual, panels=readings, choices=choices or ['events'],
                research={'status': literature['status'], 'passages': [
                    {'alias': p['alias'], 'text': p['text']} for p in literature['passages']
                ]})


def reading_choices(packet):
    return [json.dumps({'reading': choice}, separators=(',', ':')) for choice in packet['choices']]


def _join(parts):
    return ' and '.join(parts) if len(parts) <= 2 else ', '.join(parts[:-1]) + ' and ' + parts[-1]


def _action(panel):
    action = panel['action'].lower().replace('ball receipt*', 'ball reception')
    if action == '50/50':
        return 'a loose-ball contest'
    outcome = panel['outcome']
    article = 'an' if action[:1] in 'aeiou' else 'a'
    if action == 'pass' and outcome == 'Complete':
        return 'a completed pass'
    if action == 'shot':
        return {'Goal': 'a goal', 'Off T': 'a shot off target', 'Saved': 'a saved shot',
                'Blocked': 'a blocked shot'}.get(outcome, 'a shot')
    if action == 'interception' and outcome == 'Success In Play':
        return 'an interception that kept play going'
    return f'{article} {action}' + (f' ({outcome.lower()})' if outcome else '')


def _position(label):
    return SEQUENCE_POSITIONS.get(label, f'at {label}')


def _format_measurement(value):
    if value is None:
        return 'unavailable'
    if isinstance(value, float):
        return f'{value:.2f}'
    return str(value)


def render_synthesis(draft, packet, literature, focus=None):
    """Accept only a known selection. Display no generated claims or citations."""
    raw = draft.get('draft') if isinstance(draft, dict) else None
    if raw not in reading_choices(packet):
        raise ValueError('MODE_C_READING_VALIDATION_FAILED')
    primary = json.loads(raw)['reading']
    if packet['intent'] == 'event_actors':
        from .full_match_evidence import ACTOR_VISIBILITY_LIMIT, player_breakdown

        examples = packet['example_clocks']
        visual_note = ('The pitch snapshots illustrate selected records at ' + _join(examples) + '.' if examples
                       else 'No storyboard was available for the matched events.')
        text = f"{player_breakdown(focus['player_rollups'])}\n\n{visual_note} {ACTOR_VISIBILITY_LIMIT}"
        return dict(draft, draft=text, structured_draft={'reading': primary},
                    synthesis='EVIDENCE_BOUND_MODE_C', visual_inspection=packet['visual'])
    panels, visual = packet['panels'], packet['visual']
    if focus is not None:
        from .full_match_evidence import count_phrase
        counts = count_phrase(focus['category_counts']['counts'])
        events = f"The StatsBomb event log records {_join(counts.split(', '))} in the requested match window." if counts else (
            'The StatsBomb event log contains the matching actions for this match window.')
    elif panels:
        events = 'The event log records ' + _join([
            f"{_action(p)} {_position(p['label'])}" for p in panels
        ]) + '.'
    else:
        events = 'The selected snapshots have no recorded ' + {
            'carry': 'carry', 'pass_geometry': 'pass', 'pass_travel': 'pass', 'shot': 'shot',
        }[packet['intent']] + '.'
    visual_notes = []
    if focus is not None and len(focus['matched_events']) == 1:
        event = focus['matched_events'][0]
        visual_notes.append(f"The matching event was recorded at {event['clock']['label']}.")
    if panels and focus is not None:
        visual_notes.append('The matched snapshots show ' + _join([
            f"{_action(p)} {_position(p['label'])}" for p in panels
        ]) + '.')
    if focus is not None and len(focus['counts_by_team']) > 1:
        teams = [f"{team} ({count_phrase(values['counts'])})" for team, values in focus['counts_by_team'].items()
                 if values['counts']]
        if len(teams) > 1:
            visual_notes.insert(0, f"The logged actions break down by team as {_join(teams)}.")
    if visual and panels and primary != 'events':
        description, comparison = {
            'proximity': ('The pitch views show the smallest gap to a visible opponent', 'the largest gap'),
            'spread': ('The pitch views show the smallest visible defensive footprint', 'the largest footprint'),
            'visibility': ('The pitch views show the fewest visible opposing outfield players', 'the most'),
        }[primary]
        values = [(p['measurements'][primary], p['label']) for p in panels
                  if p['measurements'][primary] is not None]
        if len(values) > 1 and min(v for v, _ in values) != max(v for v, _ in values):
            low, high = min(values)[0], max(values)[0]
            low_labels = _join([_position(label) for value, label in values if value == low])
            high_labels = _join([_position(label) for value, label in values if value == high])
            visual_notes.append(f'{description} {low_labels} and {comparison} {high_labels}.')
        else:
            visual_notes.append('In the pitch view, the camera boundary shows the area where player positions were recorded.')
    if not visual and focus is not None:
        visual_notes.append('No storyboard was available for visual comparison in this match window.')

    measurements = []
    if packet['intent'] in ('pass_geometry', 'pass_travel'):
        lengths, counts = [], []
        for panel in panels:
            at = _position(panel['label'])
            length = panel['pass_segment'].get('recorded_pass_segment_length')
            count = panel['pass_segment'].get('observed_defenders_near_recorded_pass_segment')
            if length is not None:
                lengths.append(f"{_format_measurement(length)} pitch-map units {at}")
            if count is not None:
                counts.append(f"{count} {at}")
        if lengths:
            measurements.append(f"The recorded pass length was {_join(lengths)}.")
        if packet['intent'] == 'pass_geometry' and panels:
            measurements.append(f"The count of visible defenders in the pass corridor was {_join(counts)}." if counts
                                else 'The selected pass has no available corridor measurement.')
            measurements.append('The snapshot cannot establish whether the passing lane was open.')
    for key in [primary] + [k for k in METRICS if k != primary]:
        if key == 'events' or not any(p['measurements'][key] is not None for p in panels):
            continue
        _, lead, unit = METRICS[key]
        available = [p for p in panels if p['measurements'][key] is not None]
        missing = [p for p in panels if p['measurements'][key] is None]
        parts = [f"{_format_measurement(p['measurements'][key])}{' ' + unit if index == 0 else ''} "
                 f"{_position(p['label'])}" for index, p in enumerate(available)]
        measurements.append(f"{lead} {_join(parts)}.")
        if missing:
            measurements.append(f"The same measurement was unavailable {_join([_position(p['label']) for p in missing])}.")
        if key != primary:
            break
    if not measurements and panels:
        measurements.append('The selected events have no usable measurements for comparing visible defenders.')
    if packet['intent'] == 'pressure' and panels:
        marked = _join([_position(p['label']) for p in panels if p['pressure'] == 'RECORDED_TRUE'])
        measurements.append(f'StatsBomb marks the action as under pressure {marked}.' if marked
                            else 'The selected actions have no recorded positive pressure marker.')
    if primary == 'proximity' or packet['intent'] == 'pressure':
        measurements.append('A nearby visible opponent gives a local spacing cue. Physical pressure and playable space remain uncertain.')

    research = 'The literature search returned no passage that met the strict match-context relevance threshold.'
    if literature['status'] == 'UNAVAILABLE_AUTHENTICATED_CORPUS':
        research = 'The authenticated research library was unavailable for this answer.'
    elif literature['passages']:
        passages = literature['passages']
        research = ' '.join(f"{p['context']} [{p['alias']}]." for p in passages)
        research += ' ' + passages[0]['bridge']
    limits = ('StatsBomb 360 shows only the camera-visible part of the pitch. The anonymous views cannot identify '
              'or track individual players between events, establish whole-team shape, or explain why the play unfolded this way.')
    paragraphs = [' '.join([events, *visual_notes]), ' '.join(measurements), f'{research} {limits}']
    return dict(draft, draft='\n\n'.join(p for p in paragraphs if p), structured_draft={'reading': primary},
                synthesis='EVIDENCE_BOUND_MODE_C', visual_inspection=visual)
