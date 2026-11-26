"""Locate and summarize pinned StatsBomb events across regulation and extra time."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from decimal import Decimal
import operator
import re
import unicodedata

from .match_browser import CARD_TYPES, PERIODS, SHOT_OUTCOMES, SHOT_TYPES, _name, _pair
from .match_analytics import KEEPER_ACTIONS, PENALTY_SAVES, SAVES, WON_TACKLES, _location
from .selection import PASS_OUTCOMES, PASS_TYPES

PERIOD_START = {1: 0, 2: 45, 3: 90, 4: 105, 5: 120}
PERIOD_END = {1: 45, 2: 90, 3: 105, 4: 120}
STOPPAGE_PERIOD = {end: period for period, end in PERIOD_END.items()}
NO_FRAME = 'No StatsBomb 360 freeze frame was recorded for this event.'
MAX_EVENT_SUMMARIES = 24
ADMIN_EVENTS = {'Starting XI', 'Half Start', 'Half End', 'Tactical Shift'}
DEFAULT_COUNTS = ('goal', 'shot', 'corner', 'offside', 'foul', 'yellow_card', 'red_card', 'substitution')
QUERY_CATEGORIES = {
    'shot_assist': r'(?:shot assists?|key passes)',
    'assist': r'(?:goal )?assists?|assisted',
    'penalty_save': r'penalt(?:y|ies) sav(?:e[ds]?|ing)|saved (?:a |the )?penalt(?:y|ies)',
    'save': r'shots? saved|saved shots?|saves?|saved',
    'goal': r'goals?|scor(?:e|ed|ing|ers?)|hat[ -]?tricks?|braces?',
    'shot': r'shots?|shooting|chances?',
    'penalty_awarded': r'penalt(?:y|ies) (?:(?:was|were) )?(?:awarded|won)|won (?:a |the )?penalt(?:y|ies)',
    'penalty': r'penalt(?:y|ies)',
    'yellow_card': r'(?:second )?yellow(?: cards?)?|bookings?|booked',
    'red_card': r'red(?: cards?)?|sent off|sending off',
    'card': r'cards?',
    'offside': r'offsides?',
    'foul_won': r'fouls? (?:won|suffered)|fouled',
    'foul': r'fouls?',
    'free_kick': r'free[ -]kicks?',
    'corner': r'corners?(?: kicks?)?',
    'goalkeeper': r'goalkeepers?|goalkeeping|keepers?',
    'substitution': r'substitut(?:ions?|ed|es?)|subs?',
    'interception': r'intercept(?:ions?|ed)',
    'tackle': r'tackles?|tackled',
    'transition': r'counter[ -]?attacks?|counters?|transitions?',
    'pressure': r'press(?:es|ed|ing|ures?)',
    'carry': r'carr(?:y|ies|ied)',
    'pass': r'passes|pass(?:ed|ing)?',
}
CATEGORY_LABELS = {
    'assist': 'goal assists', 'shot_assist': 'shot assists', 'penalty': 'penalty attempts',
    'penalty_awarded': 'penalties awarded', 'foul': 'fouls committed', 'foul_won': 'fouls won',
    'free_kick': 'free kicks taken', 'corner': 'corners taken', 'transition': 'recorded counterattack possessions',
    'pressure': 'pressure events', 'card': 'cards', 'yellow_card': 'yellow cards',
    'red_card': 'red cards', 'save': 'saves', 'penalty_save': 'penalty saves', 'goalkeeper': 'goalkeeper actions',
}
ACTOR_CATEGORIES = {
    'assist', 'shot_assist', 'goal', 'shot', 'penalty', 'penalty_awarded',
    'yellow_card', 'red_card', 'card', 'offside', 'foul', 'foul_won', 'free_kick', 'corner',
}
ACTOR_WORDS = re.compile(r'\b(?:who|which players?|players? involved)\b')
EVENT_WORDS = re.compile(r'\b(?:foul\w*|cards?|booked|bookings?|offsides?|free kicks?|corners?|'
                         r'shots?|goals?|scor(?:e|ed|ers?)|assist\w*|set pieces?|penalt(?:y|ies))\b')
TACTICAL_WORDS = re.compile(
    r'\b(?:tactic\w*|spatial|spac(?:e|es|ing)|compact\w*|shape|footprint|hull|'
    r'nearest|distance\w*|pressure|pressing|width|passing lanes?|transitions?|'
    r'counter[ -]?attacks?|(?:creat\w*|prevent\w*|defend\w*) (?:attacking )?(?:chances?|shots?))\b'
)
PHASE_PATTERNS = (
    (r'\b(?:penalty[ -]?)?shoot[ -]?out\b', (5,), 'Penalty shootout'),
    (r'\bfirst[ -]half (?:of )?extra[ -]time\b|\bextra[ -]time[, ]+first[ -]half\b', (3,), PERIODS[3]),
    (r'\bsecond[ -]half (?:of )?extra[ -]time\b|\bextra[ -]time[, ]+second[ -]half\b', (4,), PERIODS[4]),
    (r'\bextra[ -]time\b', (3, 4), 'Extra time'),
    (r'\bfirst[ -]half\b', (1,), PERIODS[1]),
    (r'\bsecond[ -]half\b', (2,), PERIODS[2]),
)
POINT = r"\d{1,3}(?:\s*\+\s*\d{1,2})?(?::[0-5]\d)?"
PRIME = r"['’′]"
ORDINALS = {
    'first': 1, 'opening': 1, 'second': 2, 'third': 3, 'fourth': 4,
    'fifth': 5, 'sixth': 6, 'seventh': 7, 'eighth': 8, 'ninth': 9, 'tenth': 10, 'last': -1,
}
ORDINAL = r'\b(' + '|'.join(ORDINALS) + r'|\d{1,2}(?:st|nd|rd|th))\s+'
NAME_STOPWORDS = set('a al an and at by can da de del den di do dos du for from how in is it la le match of on or so the to van who with'.split())
PROFILE_WORDS = re.compile(
    r'\b(?:analys[ei]s|analy[sz]e|how did|tell me about|did .+ play|profile|spotlight|performance|key moments?|'
    r'impact|goals?|scor(?:e|ed|ing)|shots?|shooting|assists?|saves?|goalkeeping|defensive actions?|passing|'
    r'distribution|chance creation|dribbles?|tackles?|clearances?|interceptions?|blocks?|duels?|fouls?|'
    r'offsides?|cards?|minutes played)\b'
)
NON_PROFILE_WORDS = re.compile(
    r'^when\b|\b(?:first|last|second|third) (?:goal|shot|assist|save|tackle)\b|'
    r'\b(?:who|which players?|compare|versus|vs|more than|fewer than|at least|at most)\b'
)
PASS_OFFSIDE = {key: name for key, name in PASS_OUTCOMES.items() if name == 'Pass Offside'}
NUMBER_WORDS = dict(zip(('zero', 'one', 'two', 'three', 'four', 'five', 'six'), range(7)))
COUNT_NUMBER = r'(?:[0-9]+(?![\d:+])|' + '|'.join(NUMBER_WORDS) + r')\b'
COUNT_OPERATORS = {
    'gte': r'>=|≥|\bat least\s+',
    'lte': r'<=|≤|\bat most\s+',
    'gt': r'>|\b(?:more than|over|greater than|above)\s+',
    'lt': r'<|\b(?:fewer than|less than|under)\s+',
    'eq': r'\bexactly\s+',
}
COUNT_TESTS = dict(gt=operator.gt, gte=operator.ge, lt=operator.lt,
                   lte=operator.le, eq=operator.eq, max=operator.eq)
SHOOTOUT = r'(?:penalty[ -]?)?shoot[ -]?out'


def _count_constraint(text, categories):
    """Bind a comparison to the event noun it modifies, preserving symbols."""
    tail = r'(?:\s+(?:match|open[ -]play|penalty|successful|recorded|total|committed|taken)){0,3}\s+'
    for category in categories:
        noun = rf'\b(?:{QUERY_CATEGORIES[category]})\b'
        for op, prefix in COUNT_OPERATORS.items():
            match = re.search(rf'(?:{prefix})\s*({COUNT_NUMBER}){tail}{noun}', text)
            if match:
                value = match[1]
                return dict(category=category, operator=op,
                            threshold=int(value) if value.isdigit() else NUMBER_WORDS[value])
        match = re.search(rf'({COUNT_NUMBER})(?:\s+or more{tail}{noun}|{tail}{noun}\s+or more\b)', text)
        if match:
            value = match[1]
            return dict(category=category, operator='gte', threshold=int(value) if value.isdigit() else NUMBER_WORDS[value])
        if re.search(rf'\b(?:most|highest(?: number of)?)\s+(?:recorded\s+)?{noun}|{noun}\s+(?:leader|leaders)\b', text):
            return dict(category=category, operator='max', threshold=None)
    if 'goal' in categories:
        if re.search(r'\b(?:top scorers?|(?:scoring|goal) leaders?|leaders? (?:in|for) goals?|scored (?:the )?most)\b', text):
            return dict(category='goal', operator='max', threshold=None)
        if re.search(r'\bhat[ -]?tricks?\b', text):
            return dict(category='goal', operator='gte', threshold=3)
        if re.search(r'\bbraces?\b', text):
            return dict(category='goal', operator='gte', threshold=2)
    for category in categories:
        noun = rf'\b(?:{QUERY_CATEGORIES[category]})\b'
        if re.search(rf'\b(?:highest|most)\s+count\s+(?:of|for)\s+{noun}|\bleaders?\s+(?:in|for)\s+{noun}', text):
            return dict(category=category, operator='max', threshold=None)
    return None


def fold(value):
    letters = unicodedata.normalize('NFKD', value.casefold())
    unaccented = ''.join(ch for ch in letters if not unicodedata.combining(ch))
    return ' '.join(re.findall(r'[^\W_]+', unaccented))


@dataclass(frozen=True)
class ClockScope:
    kind: str
    periods: tuple[int, ...]
    label: str
    start: int | None = None
    end: int | None = None
    regulation_stoppage_only: bool = False

    def seconds(self, event):
        minute = event['minute'] - 120 if self.periods == (5,) else event['minute']
        return minute * 60 + event['second']

    def contains(self, event, margin=0):
        period = event['period']
        if period not in self.periods:
            return False
        if self.regulation_stoppage_only and period in (1, 2):
            return event['minute'] >= PERIOD_END[period]
        if self.start is None:
            return True
        seconds = self.seconds(event)
        return ((period != self.periods[0] or self.start - margin <= seconds)
                and (period != self.periods[-1] or seconds <= self.end + margin))


def _clock_label(seconds, period):
    minute, second = divmod(seconds, 60)
    end = PERIOD_END.get(period)
    if end is not None and minute >= end:
        return f'{end}+{minute - end}:{second:02d}'
    if period == 5:
        return f'Shootout {minute:02d}:{second:02d}'
    return f'{minute:02d}:{second:02d}'


def event_clock(event):
    period = event['period']
    seconds = ClockScope('', (period,), '').seconds(event)
    return dict(minute=event['minute'], second=event['second'], label=_clock_label(seconds, period),
                period_label=PERIODS[period], basis='PERIOD_LOCAL_TIMESTAMP' if period == 5 else 'SOURCE_MATCH_CLOCK')


def _point(value, phase):
    raw, separator, second = value.replace(' ', '').partition(':')
    minute, plus, added = raw.partition('+')
    minute = int(minute)
    if plus:
        period = STOPPAGE_PERIOD.get(minute)
        if period is None or (phase and period not in phase):
            return None
        minute += int(added)
    elif phase == (5,):
        period = 5
    else:
        if minute > 120:
            return None
        regular = max(p for p in PERIOD_END if PERIOD_START[p] <= minute)
        if phase and regular not in phase:
            # An explicit half can disambiguate its own overrun, even without "+".
            period = next((p for p in reversed(phase) if PERIOD_START[p] <= minute), None)
            if period is None or minute > PERIOD_END[period] + 20:
                return None
        else:
            period = regular
    return period, minute * 60 + int(second or 0), bool(separator)


def parse_clock(question):
    """Use source match minutes within an explicitly identified period."""
    text = question.lower()
    phase = ()
    phase_label = ''
    shootout_scope = re.search(
        rf'\b(not including|exclud(?:e|es|ing)|without|includ(?:e|es|ing)|with)\s+(?:the\s+)?{SHOOTOUT}\b', text)
    if shootout_scope:
        text = text[:shootout_scope.start()] + ' ' + text[shootout_scope.end():]
    for pattern, periods, label in PHASE_PATTERNS:
        match = re.search(pattern, text)
        if match:
            phase, phase_label = periods, label
            # Shootout/corner/card detection can now see only the remaining words.
            text = text[:match.start()] + ' ' + text[match.end():]
            break

    ranges = (
        rf"\bbetween\s+({POINT})\s*{PRIME}?\s+and\s+({POINT})\s*{PRIME}?(?![\d+:])",
        rf"\b(?:from\s+)?({POINT})\s*{PRIME}?\s*(?:[-–—]|\bto\b)\s*({POINT})\s*{PRIME}?(?![\d+:])",
    )
    for pattern in ranges:
        found = re.search(pattern, text)
        if found and ('-' not in found[0] or re.search(r"['’′:+]|\bfrom\b|minut", found[0] + text)):
            first, last = (_point(value, phase) for value in found.groups())
            if first and last and (first[0], first[1]) <= (last[0], last[1]):
                return ClockScope('minute_range', tuple(range(first[0], last[0] + 1)),
                                  found[0].strip(), first[1], last[1] + (0 if last[2] else 59)), text

    patterns = (
        rf'\b(\d{{1,3}}\s*\+\s*\d{{1,2}}(?::[0-5]\d)?)(?![\d+:])',
        r'\b(\d{1,3}:[0-5]\d)(?![\d+:])',
        r'\bminutes?\s+(\d{1,3})\b',
        rf"\b(\d{{1,3}})\s*{PRIME}(?!\w)",
        r'\b(\d{1,3})(?:st|nd|rd|th)?\s+minutes?\b',
        r'^\s*(\d{1,3})\s*[?.]?\s*$',
    )
    for pattern in patterns:
        found = re.search(pattern, text)
        if found:
            value = found[1]
            point = _point(value, phase)
            if point is None:
                continue
            period, start, exact = point
            label = _clock_label(start, period) if exact else (
                f'{PERIOD_END[period]}+{start // 60 - PERIOD_END[period]}'
                if '+' in value else f"Minute {start // 60}"
            )
            return ClockScope('timestamp' if exact else 'minute', (period,), label,
                              start, start if exact else start + 59), text
    if phase == (3, 4) and re.search(r'\bstoppage[ -]time\b', text):
        return ClockScope('phase', (1, 2, 3, 4), 'Stoppage time or extra time',
                          regulation_stoppage_only=True), text
    if phase:
        return ClockScope('phase', phase, phase_label), text
    if shootout_scope and (shootout_scope[1].startswith('includ') or shootout_scope[1] == 'with'):
        return ClockScope('match_summary', (1, 2, 3, 4, 5), 'Full match and penalty shootout'), text
    return ClockScope('match_summary', (1, 2, 3, 4), 'Full match'), text


def _categories(text):
    found = []
    for key, pattern in QUERY_CATEGORIES.items():
        matches = list(re.finditer(rf'\b(?:{pattern})\b', text))
        ordinals = [ordinal[1] for match in matches if (ordinal := re.search(ORDINAL + r'$', text[:match.start()]))]
        if matches:
            found.append((key, _ordinal_value(ordinals[0]) if ordinals else None))
        for match in matches:
            text = text[:match.start()] + ' ' * len(match[0]) + text[match.end():]
    return found


def _ordinal_value(value):
    return ORDINALS[value] if value in ORDINALS else int(value[:-2])


def _people(events, question, team_names, roster=()):
    names = defaultdict(set)
    for player in roster:
        for name in (player['player_name'], player.get('player_nickname')):
            if name:
                names[player['player_id']].add(fold(name))
    for event in events:
        additions = (event.get('player'), event.get('substitution', {}).get('replacement'),
                     event.get('pass', {}).get('recipient'))
        for player in additions:
            if _name(player):
                names[player['id']].add(fold(player['name']))
    team_words = set(' '.join(fold(name) for name in team_names).split())
    words = question.split()
    max_name_words = max((len(name.split()) for aliases in names.values() for name in aliases), default=0)
    matches = set()
    index = 0
    while index < len(words):
        for length in range(min(max_name_words, len(words) - index), 0, -1):
            parts = words[index:index + length]
            if length == 1 and (parts[0] in NAME_STOPWORDS | team_words or len(parts[0]) < 3):
                continue
            alias = ' '.join(parts)
            ids = {pid for pid, values in names.items() if any(f' {alias} ' in f' {name} ' for name in values)}
            if ids:
                matches.update(ids)
                index += length
                break
        else:
            index += 1
    return matches


def player_spotlight_candidate(question):
    clock, unphased = parse_clock(question)
    text = fold(unphased)
    return (clock.kind == 'match_summary' and clock.periods == (1, 2, 3, 4)
            and bool(PROFILE_WORDS.search(text)) and not NON_PROFILE_WORDS.search(text)
            and not _count_constraint(unphased.lower(), [key for key, _ in _categories(text)]))


def spotlight_player_id(events, team_names, question, roster=()):
    ids = _people(events, fold(question), team_names, roster)
    return next(iter(ids)) if len(ids) == 1 else None


def spotlight_events(events, player_id):
    """Keep the complete match record, including entry as a replacement."""
    rows = [event for event in events if event['period'] in PERIOD_END and (
        (event.get('player') or {}).get('id') == player_id or
        (event.get('substitution', {}).get('replacement') or {}).get('id') == player_id)]
    if not rows:
        rows = [event for event in events if event['type']['name'] == 'Starting XI'
                and any(member['player']['id'] == player_id for member in event['tactics']['lineup'])]
    return sorted(rows, key=lambda event: event['index'])


def spotlight_offsides(events, player_id):
    """Attribute an offside pass to its receiver, as in the match actor rollups."""
    offsides = []
    for event in events:
        if event['period'] not in PERIOD_END or event['type']['name'] not in ('Pass', 'Offside', 'Foul Committed'):
            continue
        tags, action = _event_tags(event)
        if 'offside' in tags and (_category_actor(event, action, 'offside') or {}).get('id') == player_id:
            offsides.append(event)
    return offsides


def _spotlight_rank(row, profile):
    event, tags, action = row
    kind = event['type']['name']
    if 'goal' in tags:
        return 0
    if event['id'] in profile['assist_event_ids']:
        return 1
    if 'shot' in tags:
        return 2
    if 'shot_assist' in tags:
        return 3
    if 'save' in tags:
        return 4
    if (('tackle' in tags and _name(action.get('outcome')) in WON_TACKLES)
            or kind in ('Interception', 'Clearance', 'Block')):
        return 5
    if kind == 'Dribble' and _name(action.get('outcome')) == 'Complete':
        return 6
    if kind == 'Pass' and not action.get('outcome'):
        start = _location(event)
        end = _location({'location': action.get('end_location')})
        # Prefer completed passes that gain at least ten StatsBomb pitch-map units.
        if start and end and end[0] - start[0] >= 10:
            return 6
    if kind == 'Goal Keeper' and _name(event.get('goalkeeper', {}).get('type')) in KEEPER_ACTIONS:
        return 7
    return 8


def _locate_spotlight(match_id, events, frame_ids, player_profile):
    profile, rows = player_profile
    ranked = sorted(((event, *_event_tags(event)) for event in rows),
                    key=lambda row: (_spotlight_rank(row, profile), row[0]['index']))
    anchors, frame_context = [], {}
    for row in ranked:
        event = row[0]
        uid = event['id'] if event['id'] in frame_ids else profile['related_frame_events'].get(event['id'])
        if uid in frame_ids and uid not in anchors:
            anchors.append(uid)
            if uid != event['id']:
                frame_context[uid] = ('Related event', event['id'])
        if len(anchors) == 3:
            break
    if not anchors:
        for event in rows:
            for uid in event.get('related_events', ()):
                if uid in frame_ids and uid not in anchors:
                    anchors.append(uid)
                    frame_context[uid] = ('Related event', event['id'])
                if len(anchors) == 3:
                    break
            if len(anchors) == 3:
                break
    if not anchors:
        # A late substitute can have a lineup entry but no captured action.
        # Show the next recorded frame only as context for that entry.
        entry = next((event for event in rows
                      if (event.get('substitution', {}).get('replacement') or {}).get('id') == profile['player_id']),
                     None)
        if entry:
            clock = ClockScope('', (entry['period'],), '')
            start = clock.seconds(entry)
            after = min((event for event in events if event['id'] in frame_ids and event['period'] == entry['period']
                         and event['index'] > entry['index'] and 0 <= clock.seconds(event) - start <= 45),
                        key=lambda event: event['index'], default=None)
            if after:
                uid = after['id']
                anchors.append(uid)
                frame_context[uid] = ('After substitution', entry['id'])
    by_id = {event['id']: event for event in events}
    ordered_anchors = sorted(anchors, key=lambda uid: by_id[uid]['index'])
    panels = sorted(ranked[:MAX_EVENT_SUMMARIES], key=lambda row: row[0]['index'])
    periods = sorted({event['period'] for event in events if event['period'] in PERIOD_END})
    note = ('Player performance uses the StatsBomb lineup and full match event log.' if profile['played']
            else 'Named on the bench and did not enter the match.')
    if frame_context:
        note += ' Labeled context views show linked events or play after substitution.'
    context = [(by_id[uid], *_event_tags(by_id[uid])) for uid in ordered_anchors if uid in frame_context]
    return dict(locator_kind='player_spotlight', player_profile=profile,
                clock_window_label='Full match through extra time' if 3 in periods else 'Full match',
                matched_event_count=len(rows), exact_event_count=None, context_margin_seconds=None,
                periods=periods, matched_team_names=[profile['team']], has_360_geometry=False,
                summary_note=note,
                matched_events=[_event_summary(match_id, row, frame_ids, set(), {}) for row in panels],
                context_events=[_event_summary(match_id, row, frame_ids, set(), {}) for row in context],
                focal_event=None, anchor_event_ids=ordered_anchors, anchor_context=frame_context,
                category_counts=_totals(ranked, DEFAULT_COUNTS), counts_by_team={}, counts_by_period={},
                actor_query=True, player_rollups=[])


def _event_tags(event):
    kind = event['type']['name']
    tags = set()
    action = event.get('goalkeeper' if kind == 'Goal Keeper' else kind.lower().replace(' ', '_'), {})
    if kind == 'Shot':
        tags.add('shot')
        if _pair(action.get('outcome'), {97: SHOT_OUTCOMES[97]}):
            tags.add('goal')
        if _pair(action.get('type'), {88: SHOT_TYPES[88]}):
            tags.add('penalty')
        restart = action.get('type')
        if _pair(restart, SHOT_TYPES):
            tags.update({'Corner': ('corner',), 'Free Kick': ('free_kick',)}.get(restart['name'], ()))
    elif kind == 'Pass':
        tags.add('pass')
        restart = action.get('type')
        if _pair(restart, PASS_TYPES):
            tags.update({'Corner': ('corner',), 'Free Kick': ('free_kick',)}.get(restart['name'], ()))
        if _pair(action.get('outcome'), PASS_OFFSIDE):
            tags.add('offside')
        if action.get('goal_assist') is True:
            tags.add('assist')
        if action.get('shot_assist') is True:
            tags.add('shot_assist')
    elif kind == 'Offside':
        tags.add('offside')
    elif kind == 'Foul Committed':
        tags.add('offside' if _name(action.get('type')) == 'Offside' else 'foul')
        if action.get('penalty') is True:
            tags.add('penalty_conceded')
    elif kind == 'Foul Won':
        tags.add('foul_won')
        if action.get('penalty') is True:
            tags.add('penalty_awarded')
    elif _pair(event['type'], {25: 'Own Goal For'}):
        tags.add('goal')
    elif kind == 'Goal Keeper':
        tags.add('goalkeeper')
        keeper_action = _name(action.get('type'))
        if keeper_action in SAVES:
            tags.add('save')
        if keeper_action in PENALTY_SAVES:
            tags.add('penalty_save')
    elif kind == 'Duel' and _name(action.get('type')) == 'Tackle':
        tags.add('tackle')
    elif kind in ('Substitution', 'Interception', 'Pressure', 'Carry'):
        tags.add(kind.lower())
    if kind in ('Foul Committed', 'Bad Behaviour') and _pair(action.get('card'), CARD_TYPES):
        tags.add('card')
        if action['card']['id'] in (6, 7):
            tags.add('yellow_card')
        if action['card']['id'] in (5, 6):
            tags.add('red_card')
    return tags, action


def _category_actor(event, action, category):
    if category == 'offside' and event['type']['name'] == 'Pass':
        return action.get('recipient')
    if category == 'penalty_awarded' and event['type']['name'] != 'Foul Won':
        return None
    return event.get('player')


def _role_ids(event, action, categories):
    if categories == ['penalty_awarded'] and event['type']['name'] == 'Foul Committed':
        return set()
    actor = event.get('player', {})
    if 'offside' in categories and event['type']['name'] == 'Pass':
        # Offside is attributed to the recipient when named.
        actor = action.get('recipient', {})
    return {actor.get('id'), action.get('replacement', {}).get('id')} - {None}


def _description(event, tags, action, awarded_to):
    kind = event['type']['name']
    actor = _name(event.get('player'))
    recipient = _name(action.get('recipient'))
    outcome = _name(action.get('outcome'))
    descriptor = _name(action.get('type'))
    card = _name(action.get('card'))
    replacement = _name(action.get('replacement'))
    detail = ' · '.join(dict.fromkeys(value for value in (
        actor, kind, descriptor, outcome, card, f'to {recipient}' if recipient else None,
        f'replaced by {replacement}' if replacement else None,
        'goal assist' if 'assist' in tags else None,
        f'penalty awarded to {awarded_to}' if awarded_to else None,
        'penalty conceded' if 'penalty_conceded' in tags else None,
    ) if value))
    return detail


def _sample(rows, limit):
    if len(rows) <= limit:
        return list(rows)
    return [rows[i * (len(rows) - 1) // (limit - 1)] for i in range(limit)]


def _player_rollups(rows, keys, teams, awards, selected_by_category):
    """Count source records by category, team and player before sampling events."""
    groups = defaultdict(lambda: defaultdict(list))
    for event, tags, action in rows:
        for key in keys:
            if key not in tags or (key in selected_by_category and event['id'] not in selected_by_category[key]):
                continue
            team = awards.get(event['id']) if key == 'penalty_awarded' else _name(event.get('team'))
            if team not in teams:
                continue
            kind = event['type']['name']
            actor = _category_actor(event, action, key)
            outcome = _name(action.get('outcome'))
            if key in ('card', 'yellow_card', 'red_card'):
                outcome = _name(action.get('card'))
            elif key in ('free_kick', 'corner') and kind == 'Pass' and 'outcome' not in action:
                outcome = 'Complete'
            elif key == 'goal' and kind == 'Own Goal For':
                outcome = 'Own goal'
            clock = event_clock(event)['label']
            player = (actor['id'], actor['name']) if _name(actor) else (None, None)
            groups[key, team][player].append(dict(clock=clock, outcome=outcome))
    return [
        dict(category=key, teams=[
            dict(team=team, players=[
                dict(player=name, count=len(moments), moments=moments if key == 'offside' else _sample(moments, 3))
                for (_, name), moments in sorted(groups[key, team].items(),
                                                  key=lambda item: (item[0][1] is None, -len(item[1]),
                                                                    fold(item[0][1] or ''), item[0][0] or 0))
            ]) for team in teams if (key, team) in groups
        ]) for key in keys
    ]


def _compare_counts(rows, constraint, by_team, awards):
    key = constraint['category']
    pools = defaultdict(list)
    for event, tags, action in rows:
        if key not in tags:
            continue
        player = _category_actor(event, action, key)
        team = awards.get(event['id']) if key == 'penalty_awarded' else _name(event.get('team'))
        if team and (by_team or _name(player)):
            pools[team, None if by_team else player['id'], None if by_team else player['name']].append(event)
    counts = [len(events) for events in pools.values()]
    op = constraint['operator']
    target = max(counts, default=0) if op == 'max' else constraint['threshold']
    matched, excluded, selected_ids = [], [], set()
    for (team, _, player), events in sorted(pools.items(), key=lambda row: (-len(row[1]), fold(row[0][2] or row[0][0]))):
        count = len(events)
        qualifies = COUNT_TESTS[op](count, target)
        moments = events if key == 'goal' and qualifies else _sample(events, 3)
        summary = []
        for event in moments:
            shot = event.get('shot', {})
            goal_type = None
            if key == 'goal':
                goal_type = ('shootout kick' if event['period'] == 5 else
                             'penalty' if _name(shot.get('type')) == 'Penalty' else
                             'own goal' if event['type']['name'] == 'Own Goal For' else
                             'open play' if _name(shot.get('type')) == 'Open Play' else
                             (_name(shot.get('type')) or '').lower() or None)
            summary.append(dict(clock=event_clock(event)['label'], period=event['period'], kind=goal_type))
        row = dict(player=player, team=team, count=count, moments=summary)
        if qualifies:
            selected_ids.update(event['id'] for event in events)
            matched.append(row)
        else:
            comparison = 'below' if count < target else 'above' if count > target else 'equal'
            excluded.append(dict(row, relation=comparison))
    # Keep the closest non-qualifiers on either side of the threshold.
    excluded.sort(key=lambda row: abs(row['count'] - target))
    return matched, excluded[:4], selected_ids


def _event_summary(match_id, row, frame_ids, exact_ids, awards):
    event, tags, action = row
    expected_goals = action.get('statsbomb_xg')
    frame_available = event['id'] in frame_ids
    return dict(match_id=match_id, event_uuid=event['id'], index=event['index'],
                period=event['period'], timestamp=event['timestamp'], clock=event_clock(event),
                action=event['type']['name'], team=_name(event.get('team')),
                player=_name(event.get('player')), outcome=_name(action.get('outcome')),
                action_type=_name(action.get('type')), recipient=_name(action.get('recipient')),
                offside_player=(_name(action.get('recipient') if event['type']['name'] == 'Pass'
                                      else event.get('player')) if 'offside' in tags else None),
                penalty_awarded_to=awards.get(event['id']),
                replacement=_name(action.get('replacement')), card=_name(action.get('card')),
                assisted_shot_id=action.get('assisted_shot_id'),
                pressure='RECORDED_TRUE' if event.get('under_pressure') is True else
                'RECORDED_FALSE' if event.get('under_pressure') is False else 'NOT_RECORDED',
                xg=expected_goals if type(expected_goals) in (int, float) and 0 <= expected_goals <= 1 else None,
                categories=sorted(tags), detail=_description(event, tags, action, awards.get(event['id'])),
                exact_clock_match=event['id'] in exact_ids, frame_available=frame_available,
                frame_note=None if frame_available else NO_FRAME)


def _totals(rows, keys):
    counts = Counter(tag for _, tags, _ in rows for tag in tags)
    values = [data.get('statsbomb_xg') for _, tags, data in rows if 'shot' in tags]
    xg = [Decimal(str(value)) for value in values if type(value) in (float, int) and 0 <= value <= 1]
    return dict(counts={key: counts[key] for key in keys},
                total_xg=float(sum(xg)) if xg else None, shots_with_xg=len(xg))


def _penalty_awards(events, team_names):
    """Prefer the benefitting team's source record and count a related foul once."""
    won = [e for e in events if e.get('foul_won', {}).get('penalty') is True]
    awards = {e['id']: _name(e.get('team')) for e in won}
    paired_fouls = {uid for e in won for uid in e.get('related_events', [])}
    for event in events:
        if (event.get('foul_committed', {}).get('penalty') is True
                and event['id'] not in paired_fouls
                and not (awards.keys() & set(event.get('related_events', [])))):
            opponent = set(team_names) - {_name(event.get('team'))}
            if len(opponent) == 1:
                awards[event['id']] = opponent.pop()
    return awards


def _team_tags(event, tags, awards, teams):
    assigned = awards.get(event['id'])
    selected = tags if _name(event.get('team')) in teams else set()
    if assigned in teams and 'penalty_awarded' in tags:
        return selected | {'penalty_awarded'}
    return selected - {'penalty_awarded'}


def locate_full_match(match_id, events, frames_by_event, team_names, question, *, player_profile=None):
    """Project source facts, with representative frame candidates ordered by source."""
    if player_profile is not None:
        return _locate_spotlight(match_id, events, frames_by_event, player_profile)
    clock, unphased = parse_clock(question)
    text = fold(unphased)
    team_filters = [name for name in team_names if f' {fold(name)} ' in f' {text} ']
    player_filters = _people(events, text, team_names)
    filters = _categories(text)
    tactical = bool(TACTICAL_WORDS.search(text))
    actor_query = not tactical and bool(
        ACTOR_WORDS.search(text) or (EVENT_WORDS.search(text) and ACTOR_CATEGORIES.intersection(
            key for key, _ in filters)) or (player_filters and filters)
    )
    if not tactical and re.search(r'\bset pieces?\b', text):
        rollup_restarts = {'free_kick', 'corner'} - {key for key, _ in filters}
        filters.extend((key, None) for key in ('free_kick', 'corner') if key in rollup_restarts)
        actor_query = True
    if actor_query and re.search(r'\binvolved\b', text) and ('foul', None) in filters:
        if not any(key == 'foul_won' for key, _ in filters):
            filters.insert(filters.index(('foul', None)) + 1, ('foul_won', None))
    if clock.periods == (5,) and not filters:
        filters = [('penalty', None)]
    categories = [key for key, _ in filters]
    constraint = _count_constraint(unphased.lower(), categories)
    by_team = bool(re.search(r'\b(?:which|what) (?:teams?|countries|sides?)\b|\bteams? (?:had|with|committed|took|won|scored)\b', text))
    if constraint:
        actor_query = not by_team
        categories = [constraint['category']]
        filters = [(categories[0], None)]
    keys = tuple(categories) or DEFAULT_COUNTS
    if clock.periods == (5,) and 'goal' not in keys:
        keys += ('goal',)
    if 'shot' in keys and 'goal' not in keys:
        keys += ('goal',)

    ordered = sorted(events, key=lambda event: (event['period'], event['index']))
    awards = _penalty_awards(ordered, team_names)
    window = [event for event in ordered if clock.contains(event)]
    exact_ids = set()
    margin = 0
    if clock.kind == 'timestamp':
        exact_ids = {event['id'] for event in window}
        for margin in (15, 30):
            window = [event for event in ordered if clock.contains(event, margin)]
            if sum(event['type']['name'] not in ADMIN_EVENTS for event in window) >= 4:
                break

    rows, marked_counters = [], set()
    for event in window:
        tags, action = _event_tags(event)
        if event['id'] in awards:
            tags.add('penalty_awarded')
        team = _name(event.get('team'))
        if team_filters:
            permitted = _team_tags(event, tags, awards, team_filters)
            if team not in team_filters and 'penalty_awarded' not in permitted:
                continue
            tags = permitted
        if player_filters and not player_filters.intersection(_role_ids(event, action, categories)):
            continue
        possession = (event['period'], event.get('possession'))
        if ('transition' in keys and 'possession' in event and possession not in marked_counters
                and _name(event.get('play_pattern')) == 'From Counter'
                and team == _name(event.get('possession_team'))
                and (not team_filters or team in team_filters)
                and tags.intersection({'pass', 'carry', 'shot'})):
            tags.add('transition')
            marked_counters.add(possession)
        if event['type']['name'] not in ADMIN_EVENTS or event['id'] in exact_ids:
            rows.append((event, tags, action))

    selected_by_category = {}
    if filters:
        selected_ids = set()
        for key, ordinal in filters:
            matching = [row[0]['id'] for row in rows if key in row[1]]
            if ordinal is not None:
                index = ordinal - 1 if ordinal > 0 else ordinal
                matching = matching[index:index + 1] if index >= 0 else matching[-1:]
                selected_by_category[key] = set(matching)
            selected_ids.update(matching)
        matched = [row for row in rows if row[0]['id'] in selected_ids]
    else:
        matched = rows

    comparison = {}
    if constraint:
        qualifying, excluded, selected_ids = _compare_counts(matched, constraint, by_team, awards)
        matched = [row for row in matched if row[0]['id'] in selected_ids]
        comparison = dict(count_constraint=dict(constraint, subject='team' if by_team else 'player'),
                          filtered_matches=qualifying, excluded_context=excluded, match_teams=list(team_names),
                          shootout_scope=('shootout_only' if clock.periods == (5,) else
                                          'included' if 5 in clock.periods else 'excluded'))
    frame_ids = frames_by_event.keys()
    if clock.kind == 'timestamp':
        near = sorted(matched, key=lambda row: (abs(clock.seconds(row[0]) - clock.start), row[0]['index']))
        # Keep every focal event ahead of surrounding action, then restore source order.
        samples = sorted(near[:MAX_EVENT_SUMMARIES], key=lambda row: row[0]['index'])
        focal = near[0] if near else None
        frame_rows = [row for row in near if row[0]['id'] in frame_ids]
        anchors = sorted(frame_rows[:3], key=lambda row: row[0]['index'])
        matched_ids = {row[0]['id'] for row in matched}
        context_rows = [event for event in window if event['id'] not in matched_ids]
        context = [(event, *_event_tags(event)) for event in _sample(context_rows, 8)
                   ] if filters or team_filters or player_filters else []
    else:
        focal = matched[0] if len(matched) == 1 else None
        representative = matched
        if not filters and len(matched) > MAX_EVENT_SUMMARIES:
            highlights = [row for row in matched if row[1].intersection(DEFAULT_COUNTS)]
            if highlights:
                representative = highlights
        samples = _sample(representative, MAX_EVENT_SUMMARIES)
        frame_rows = [row for row in representative if row[0]['id'] in frame_ids]
        if not frame_rows and representative is not matched:
            frame_rows = [row for row in matched if row[0]['id'] in frame_ids]
        anchors = _sample(frame_rows, 3)
        context = []
    kind = clock.kind
    if kind == 'match_summary':
        kind = 'player_query' if player_filters else 'event_query' if filters else 'team_query' if team_filters else kind
    label = clock.label
    if kind in ('timestamp', 'minute'):
        label += f' ({PERIODS[clock.periods[0]]})'
    if kind in ('match_summary', 'player_query', 'event_query', 'team_query'):
        if 5 not in clock.periods:
            label = 'Full match through extra time' if any(e['period'] in (3, 4) for e in ordered) else 'Full match'
    groups = {name: _totals([(event, _team_tags(event, tags, awards, (name,)), action)
                            for event, tags, action in matched], keys)
              for name in (team_filters or team_names)}
    periods = {PERIODS[period]: _totals([row for row in matched if row[0]['period'] == period], keys)
               for period in clock.periods if any(e['period'] == period for e in ordered)}
    rollups = (_player_rollups(matched, keys, team_filters or team_names, awards, selected_by_category)
               if actor_query else [])
    note = None
    if clock.kind == 'timestamp':
        if exact_ids:
            note = f'{len(exact_ids)} source events at the requested second. Nearby events are shown within {margin} seconds.'
        else:
            note = f'No event was recorded at the exact second. Nearby events are shown within {margin} seconds.'
    if focal and focal[0]['id'] not in frame_ids:
        note = ' '.join(filter(None, (note, NO_FRAME.replace('this event', 'the focal event'))))
    if not matched and not constraint:
        note = ' '.join(filter(None, (note, 'No recorded events matched the question in this scope.')))
    if 'transition' in keys:
        note = ' '.join(filter(None, (note, 'Transitions count distinct possessions that StatsBomb labels From Counter.')))
    return dict(locator_kind=kind, clock_window_label=label, matched_event_count=len(matched),
                exact_event_count=len(exact_ids) if kind == 'timestamp' else None,
                context_margin_seconds=margin if kind == 'timestamp' else None,
                periods=list(clock.periods), matched_team_names=team_filters,
                has_360_geometry=False, summary_note=note or 'Counts use the StatsBomb events in this scope.',
                matched_events=[_event_summary(match_id, row, frame_ids, exact_ids, awards) for row in samples],
                context_events=[_event_summary(match_id, row, frame_ids, exact_ids, awards) for row in context],
                focal_event=_event_summary(match_id, focal, frame_ids, exact_ids, awards) if focal else None,
                anchor_event_ids=[row[0]['id'] for row in anchors],
                category_counts=_totals(matched, keys), counts_by_team=groups, counts_by_period=periods,
                actor_query=actor_query, player_rollups=rollups, **comparison)
