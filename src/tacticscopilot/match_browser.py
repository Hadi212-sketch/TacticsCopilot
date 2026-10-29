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
    available = {f['event_uuid'] for f in frames}
    selected = {c[t]['id'] for c in candidates for t in ('T0', 'T1', 'T2')}
    clocks, moments, issues = {}, [], Counter()
    for event in events:
        if event['id'] in selected:
            clocks[event['id']] = source_clock(event)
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
            categories = ['foul']
            title = 'Foul committed'
            if foul.get('penalty') is True:
                categories.append('penalty'); title = 'Penalty awarded · foul committed'
            detail = 'Advantage recorded; this is not necessarily a stoppage.' if foul.get('advantage') is True else 'Source-recorded foul; the team shown committed it.'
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
        moments.append(dict(event_uuid=event['id'], index=event['index'], period=event['period'],
            timestamp=event['timestamp'], clock=clock, categories=categories, title=title, detail=detail,
            team=dict(id=event['team']['id'], name=event['team']['name']),
            frame_available=event['id'] in available, benchmark_eligibility='NOT_ASSESSED'))
    moments.sort(key=lambda m: (m['period'], m['index']))
    return dict(version=VERSION, match_id=match_id, candidate_clocks=clocks, moments=moments,
        counts=dict(Counter(category for m in moments for category in m['categories'])),
        diagnostics=dict(sorted(issues.items())),
        limitations=['Event catalogue, not match video or new defensive-transition candidates.',
            'Frame availability does not establish observed-player eligibility.',
            'Shootout attempts are separate from match goals.',
            'Source match clocks are not guaranteed to synchronize with broadcast video.'])
