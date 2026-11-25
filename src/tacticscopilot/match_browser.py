"""Metadata-only browser projections of authenticated local event records.

Not a selector, benchmark gate or MCP tool. No positions or raw records are
exported. Player names are source annotations.
"""
from collections import Counter
from .mcp_tools import FootballTools, _integer, REVISION
from .selection import PASS_OUTCOMES, PASS_TYPES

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
            and value['id'] in mapping and mapping[value['id']] == value.get('name'))


def _name(value):
    name = value.get('name') if type(value) is dict else None
    return name if isinstance(name, str) and name.strip() else None


def _offside_detail(player, passer=None):
    detail = f'{player} was caught offside' if player else 'A player was caught offside'
    return f'{detail} from a pass by {passer}.' if passer else f'{detail}.'


def _pass_moment(passing, actor, issues):
    """Describe restart passes and offsides using the same source event."""
    outcome = passing.get('outcome')
    outcome_name = outcome['name'] if _pair(outcome, PASS_OUTCOMES) else None
    offside = outcome_name == 'Pass Offside'
    restart = passing.get('type')
    restart_name = restart['name'] if _pair(restart, PASS_TYPES) else None
    categories, title, details = [], None, []
    recipient = passing.get('recipient')
    player = actor
    if restart_name in ('Corner', 'Free Kick'):
        corner = restart_name == 'Corner'
        categories.append('corner' if corner else 'free_kick')
        title = 'Corner kick' if corner else 'Free kick pass'
        kick = 'corner kick' if corner else 'free kick'
        technique = _name(passing.get('technique')) if corner else None
        taker = _name(actor) or 'Unknown taker'
        details.append(f'{taker} took the {kick} ({technique}).' if technique else
                       f'{taker} took the {kick}.')
        if 'outcome' not in passing:
            name = _name(recipient)
            details.append(f'Pass completed to {name}.' if name else 'Pass completed.')
        elif outcome_name:
            descriptions = {'Incomplete': 'Pass incomplete.',
                            'Injury Clearance': 'Ball cleared for an injury stoppage.',
                            'Out': 'Pass went out of play.',
                            'Unknown': 'Pass outcome recorded as unknown.'}
            if not offside:
                details.append(descriptions[outcome_name])
        else:
            issues['PASS_OUTCOME_UNAVAILABLE'] += 1
            details.append('Pass outcome unavailable.')
    if offside:
        categories.append('offside')
        title = title + ' · Offside' if title else 'Offside'
        if _name(recipient):
            player = recipient
            details.append(_offside_detail(_name(player), _name(actor)))
        else:
            details.append(_offside_detail(_name(actor)))
            if _name(actor):
                details.append('StatsBomb names this player as the passer and gives no recipient.')
    return categories, title, ' '.join(details), player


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
    clocks, moments, issues = {}, {}, Counter()
    candidate_shot_3d = {}
    for event in events:
        if event['id'] in selected:
            clocks[event['id']] = source_clock(event)
            if _pair(event.get('type'), {16: 'Shot'}):
                from .shot_moment_3d import shot_scene_availability
                candidate_shot_3d[event['id']] = shot_scene_availability(
                    match_id, event, frames_by_event.get(event['id']))
        kind = event.get('type')
        player = event.get('player')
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
            if event['period'] != 5 and shot['type']['id'] == 62:
                categories.append('free_kick')
                title = 'Free kick goal' if goal else 'Free kick shot'
                shooter = _name(player) or 'Unknown shooter'
                outcome = shot['outcome']['name']
                outcome = 'Off target' if outcome == 'Off T' else outcome
                detail = (f'{shooter} scored from a free kick.' if goal else
                          f'{shooter} shot from a free kick. Outcome: {outcome}.')
                xg = shot.get('statsbomb_xg')
                if type(xg) in (int, float) and 0 <= xg <= 1:
                    detail += f' StatsBomb xG: {xg}.'
        elif _pair(kind, {8: 'Offside'}):
            categories = ['offside']
            title = 'Offside'
            detail = _offside_detail(_name(player))
        elif _pair(kind, {30: 'Pass'}):
            passing = event.get('pass')
            if type(passing) is dict:
                categories, title, detail, player = _pass_moment(passing, player, issues)
        elif _pair(kind, {22: 'Foul Committed'}):
            foul = event.get('foul_committed', {})
            if type(foul) is not dict or any(
                    k in foul and type(foul[k]) is not bool
                    for k in ('penalty', 'advantage')):
                issues['FOUL_CLASSIFICATION_UNAVAILABLE'] += 1
                continue
            foul_type = _name(foul.get('type'))
            offside = foul_type == 'Offside'
            categories.append('offside' if offside else 'foul')
            actor = _name(player) or 'An unnamed player'
            description = f'{actor} committed a foul'
            if foul_type:
                description += f' ({foul_type})'
            details = [_offside_detail(_name(player)) if offside else description + '.']
            card=foul.get('card')
            if card is not None:
                if not _pair(card,CARD_TYPES):
                    issues['CARD_CLASSIFICATION_UNAVAILABLE'] += 1
                else:
                    categories.append('card'); title=CARD_TYPES[card['id']]
                    details.append(f'Card: {title}.')
            if foul.get('penalty') is True:
                categories.append('penalty')
                title=('Penalty awarded · '+title) if title else 'Penalty awarded'
                details.append('Penalty awarded.')
            if foul.get('advantage') is True:
                details.append('Advantage played.')
            if foul.get('offensive') is True:
                details.append('Offensive foul.')
            if offside:
                title = 'Offside · ' + title if title else 'Offside'
            elif not title:
                title = f'Foul · {foul_type}' if foul_type else 'Foul'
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
        if not categories or event['id'] in moments:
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
        moments[event['id']] = dict(event_uuid=event['id'], index=event['index'], period=event['period'],
            timestamp=event['timestamp'], clock=clock, categories=categories, title=title, detail=detail,
            team=dict(id=event['team']['id'], name=event['team']['name']),
            player=({'id': player.get('id') if type(player.get('id')) is int else None,
                     'name': _name(player)} if _name(player) else None),
            frame_available=event['id'] in available,
            three_d_available=bool(scene_availability and scene_availability['available']),
            three_d_reason=scene_availability['reason'] if scene_availability else 'NOT_A_SHOT_EVENT',
            benchmark_eligibility='NOT_ASSESSED')
    moments = sorted(moments.values(), key=lambda m: (m['period'], m['index']))
    return dict(version=VERSION, match_id=match_id, candidate_clocks=clocks, moments=moments,
        candidate_shot_3d=candidate_shot_3d,
        counts=dict(Counter(category for m in moments for category in m['categories'])),
        diagnostics=dict(sorted(issues.items())),
        limitations=['Event catalogue, not match video or new defensive-transition candidates.',
            'Frame availability does not establish observed-player eligibility.',
            'Shootout attempts are separate from match goals.',
            'Displayed scorer and card recipient are source event actors; they are not independently verified by this view.',
            'Source match clocks are not guaranteed to synchronize with broadcast video.'])
