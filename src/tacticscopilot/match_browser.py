"""Metadata-only browser projections of authenticated local event records.

Not a selector, benchmark gate or MCP tool. No positions, identities or raw
records are exported. Classification uses paired source IDs AND names.
"""
from collections import Counter
from .mcp_tools import FootballTools, _integer, REVISION

VERSION = 'match-moments-v1'
PERIODS = {1: 'First half', 2: 'Second half', 3: 'Extra time, first half',
           4: 'Extra time, second half', 5: 'Penalty shootout'}
SHOT_OUTCOMES = {96: 'Blocked', 97: 'Goal', 98: 'Off T', 99: 'Post',
                 100: 'Saved', 101: 'Wayward', 115: 'Saved Off Target', 116: 'Saved to Post'}
SHOT_TYPES = {61: 'Corner', 62: 'Free Kick', 65: 'Kick Off', 87: 'Open Play', 88: 'Penalty'}
# Pinned World Cup records confirm ID 5 = Red and ID 7 = Yellow. ID/name pairs
# are always checked together; ID 6 is shown only when its source name agrees.
CARD_TYPES = {5: 'Red Card', 6: 'Second Yellow', 7: 'Yellow Card'}


class MatchBrowser:
    """Host-only projection beside the exact original trusted provider.

    Shares that provider's pinned-source loader/cache without subclassing it or
    changing registered tools. TrustedFootballArtifacts requires the exact class.
    """
    def __init__(self, service=None):
        if service is not None and type(service) is not FootballTools:
            raise ValueError('ORIGINAL_FOOTBALL_PROVIDER_REQUIRED')
        self.service=service if service is not None else FootballTools()

    def local_match_moments(self, match_id, *, limit=100, offset=0):
        _integer(limit, 1, 100); _integer(offset, 0, 10000)
        with self.service._lock:
            entry = self.service._load(match_id)
            overview = build_overview(match_id, entry['events'], entry['frames'], entry['candidates'].values())
            rows = overview['moments']; overview['moments'] = rows[offset:offset + limit]
            overview.update(total=len(rows), next_offset=offset + limit if offset + limit < len(rows) else None,
                            dataset_revision=REVISION, source='StatsBomb Open Data', export='LOCAL_BROWSER_METADATA_ONLY')
            return overview


def _pair(value, mapping):
    return (type(value) is dict and type(value.get('id')) is int
            and mapping.get(value['id']) == value.get('name'))


def source_clock(event):
    """Keep source match clock separate from original period-local timestamp.

    Do not derive elapsed durations from minute/second or claim video sync.
    Shootout clocks are elapsed shootout time, not a normal match minute.
    """
    minute, second, period = (event.get(k) for k in ('minute', 'second', 'period'))
    valid = (type(minute) is int and 0 <= minute <= 240
             and type(second) is int and 0 <= second <= 59)
    return dict(minute=minute if valid else None, second=second if valid else None,
                label=f'{minute:02d}:{second:02d}' if valid and period != 5 else None,
                basis='SOURCE_MATCH_CLOCK' if valid and period != 5 else 'PERIOD_LOCAL_TIMESTAMP',
                period_label=PERIODS.get(period, 'Unknown period'))


def build_overview(match_id, events, frames, candidates):
    """Pure projection; caller authenticates the source before entering here."""
    candidates = tuple(candidates)
    available = {f['event_uuid'] for f in frames}
    selected = {c[t]['id'] for c in candidates for t in ('T0', 'T1', 'T2')}
    frames_by_event = {f['event_uuid']: f for f in frames}
    clocks, moments, issues = {}, [], Counter()
    candidate_shot_3d = {}
    for event in events:
        if event['id'] in selected:
            clocks[event['id']] = source_clock(event)
            if _pair(event.get('type'), {16: 'Shot'}):
                from .shot_moment_3d import shot_scene_availability
                candidate_shot_3d[event['id']] = shot_scene_availability(
                    match_id, event, frames_by_event.get(event['id']))
        kind = event.get('type')
        categories, title, detail = [], None, ''
        if _pair(kind, {16: 'Shot'}):
            shot = event.get('shot')
            if type(shot) is not dict or not _pair(shot.get('outcome'), SHOT_OUTCOMES) or not _pair(shot.get('type'), SHOT_TYPES):
                issues['SHOT_CLASSIFICATION_UNAVAILABLE'] += 1
                continue
            goal = shot['outcome']['id'] == 97
            penalty = shot['type']['id'] == 88
            if event['period'] == 5:
                categories = ['shootout']; title = 'Shootout penalty'
                detail = 'Scored' if goal else 'Not scored · ' + shot['outcome']['name']
            elif goal or penalty:
                categories = (['goal'] if goal else []) + (['penalty'] if penalty else [])
                title = 'Penalty goal' if goal and penalty else 'Goal' if goal else 'Penalty attempt'
                detail = 'Recorded shot outcome: ' + shot['outcome']['name']
        elif _pair(kind, {22: 'Foul Committed'}):
            foul = event.get('foul_committed', {})
            if type(foul) is not dict or any(k in foul and type(foul[k]) is not bool for k in ('penalty', 'advantage')):
                issues['FOUL_CLASSIFICATION_UNAVAILABLE'] += 1
                continue
            categories=[]; title=None; details=[]
            card=foul.get('card')
            if card is not None:
                if not _pair(card,CARD_TYPES):
                    issues['CARD_CLASSIFICATION_UNAVAILABLE'] += 1
                else:
                    categories.append('card'); title=CARD_TYPES[card['id']]
                    details.append('StatsBomb records this card for the named player.')
            if foul.get('penalty') is True:
                categories.append('penalty')
                title=('Penalty awarded · '+title) if title else 'Penalty awarded'
                details.append('Penalty award recorded on the foul event.')
            if not categories:
                continue
            detail=' '.join(details)
        elif _pair(kind,{24:'Bad Behaviour'}):
            behaviour=event.get('bad_behaviour')
            card=behaviour.get('card') if type(behaviour) is dict else None
            if not _pair(card,CARD_TYPES):
                issues['CARD_CLASSIFICATION_UNAVAILABLE'] += 1
                continue
            categories=['card']; title=CARD_TYPES[card['id']]
            detail='StatsBomb records this card for the named player.'
        elif _pair(kind, {20: 'Own Goal Against'}):
            # One side of the paired own-goal annotations, to avoid two goals.
            categories = ['goal']; title = 'Own goal against this team'
            detail = 'Team shown conceded the own goal.'
        if not categories:
            continue
        if event.get('period') not in PERIODS:
            issues['UNKNOWN_PERIOD'] += 1; continue
        clock = source_clock(event)
        if clock['label'] is None and event['period'] != 5:
            issues['MATCH_CLOCK_UNAVAILABLE'] += 1
        scene_availability = candidate_shot_3d.get(event['id'])
        if scene_availability is None and _pair(event.get('type'), {16: 'Shot'}):
            from .shot_moment_3d import shot_scene_availability
            scene_availability = shot_scene_availability(
                match_id, event, frames_by_event.get(event['id']))
        moments.append(dict(event_uuid=event['id'], index=event['index'], period=event['period'],
            timestamp=event['timestamp'], clock=clock, categories=categories, title=title, detail=detail,
            team=dict(id=event['team']['id'], name=event['team']['name']),
            player=({'id':event['player']['id'],'name':event['player']['name']}
                    if type(event.get('player')) is dict and type(event['player'].get('id')) is int
                    and type(event['player'].get('name')) is str else None),
            frame_available=event['id'] in available,
            three_d_available=bool(scene_availability and scene_availability['available']),
            three_d_reason=scene_availability['reason'] if scene_availability else 'NOT_A_SHOT_EVENT',
            benchmark_eligibility='NOT_ASSESSED'))
    moments.sort(key=lambda m: (m['period'], m['index']))
    return dict(version=VERSION, match_id=match_id, candidate_clocks=clocks, moments=moments,
        candidate_shot_3d=candidate_shot_3d,
        counts=dict(Counter(category for m in moments for category in m['categories'])),
        diagnostics=dict(sorted(issues.items())),
        limitations=['Event catalogue, not match video or new defensive-transition candidates.',
            'Frame availability does not establish observed-player eligibility.',
            'Shootout attempts are separate from match goals.',
            'Displayed scorer and card recipient are source event actors; they are not independently verified by this view.',
            'Source match clocks are not guaranteed to synchronize with broadcast video.'])
