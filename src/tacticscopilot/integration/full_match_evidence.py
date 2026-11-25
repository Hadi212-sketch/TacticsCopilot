"""Build browser-ready full-match evidence from authenticated host records."""

from hashlib import sha256

from tacticscopilot.evidence_view import EvidenceViewError, build_evidence_view
from tacticscopilot.full_match_locator import CATEGORY_LABELS, event_clock
from tacticscopilot.metrics import compute_panel_metrics
from tacticscopilot.presentation import render_event_snapshot, render_match_storyboard

TITLES = {
    1: ('Focal event',),
    2: ('Earlier event', 'Later event'),
    3: ('Earlier event', 'Middle event', 'Later event'),
}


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


def verified_match_answer(focus):
    """Give useful event and count facts even when local drafting is unavailable."""
    events = focus['matched_events']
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
    parts.extend(f"{event['clock']['label']} · {event['team']} · {event['detail']}." for event in display)
    if focus['matched_event_count'] > len(display) and focus['locator_kind'] != 'timestamp':
        parts.append(f"{focus['matched_event_count']} event records matched in total.")
    parts.append(focus['summary_note'])
    return dict(status='AVAILABLE', text=' '.join(parts), source_references=display, source_warnings=[])
