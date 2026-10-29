"""Joint synthetic-panel practice without changing football evidence contracts.

Teacher-value weights are training-only. Generation never reads a teacher,
reference position, pixel oracle or expected answer. Historical artifacts stay
unchanged; genuine football-image claims still require separate human review.
"""
import re

from . import panel_reasoning_repair as previous

VERSION = 'panel-consistency-repair-v1'
VALUE_WEIGHTS = {'defenders': 6.0, 'spread': 6.0, 'nearest': 4.0}
JOINT_RULES = '''Complete each panel independently before proceeding to the next panel.
Count blue circle centres INSIDE the green pitch rectangle only. A blue legend symbol below the pitch is not a player marker.
For spread, ignore the star, diamond, red triangles, legend and camera outline. Use blue centres only.
With two or more distinguishable blue centres: compact requires horizontal span less than one quarter of the full green pitch width AND vertical span less than one third of its height.
Wide requires horizontal span greater than half that green width OR vertical span greater than half that height. Otherwise spread is unknown, including intermediate layouts.
Zero blue centres means spread none; exactly one means spread unknown. Do not force an intermediate layout into compact or wide.
Nearest concerns the star-to-blue-centre direction, not the direction to the ball or legend. Near distance ties or near diagonal direction ties mean unknown.
Use the same visible blue markers consistently for count, nearest and spread. Each panel still requires every original field; no trajectories, full-team or pressure conclusions follow.'''


def messages(case, paths):
    if case['track'] in ('visual', 'combined'):
        if case.get('image_profile') not in (None, 'project_schematic'):
            raise ValueError('SCHEMATIC_JOINT_TASK_REQUIRED')
    result = previous.messages(case, paths)
    if case['track'] in ('visual', 'combined'):
        result[0]['content'] += '\n' + JOINT_RULES
    return result


target = previous.target
assess = previous.assess


def assistant_value_weights(prefixes, teacher, track):
    """One weight per native assistant token, using actual decoded prefixes.

    ``prefixes`` contains the empty prefix followed by each cumulative native
    decode (including EOS). The full decode must start with the exact teacher.
    A BPE piece overlapping more than one value receives the maximum weight.
    Keys, punctuation and EOS retain unit weight unless that same indivisible
    token overlaps a weighted value. No token is removed. This is not inference
    postprocessing and never changes a generated answer or assessment label.
    """
    if track not in ('text', 'visual', 'combined', 'explain'):
        raise ValueError('UNKNOWN_WEIGHT_TRACK')
    if (not isinstance(teacher, str) or not teacher or not isinstance(prefixes, list)
            or len(prefixes) < 2 or prefixes[0] != ''
            or any(not isinstance(p, str) for p in prefixes)
            or not prefixes[-1].startswith(teacher)
            or any(not b.startswith(a) for a, b in zip(prefixes, prefixes[1:]))):
        raise ValueError('NONEXACT_ASSISTANT_TOKEN_ALIGNMENT')
    spans = []
    if track in ('visual', 'combined'):
        pattern = r'"(defenders|spread|nearest)":(null|[0-9]+|"[^"\\]*")'
        for match in re.finditer(pattern, teacher):
            spans.append((*match.span(2), VALUE_WEIGHTS[match.group(1)]))
        if not spans:
            raise ValueError('NO_JOINT_TEACHER_VALUES')
    return [max([1.0] + [weight for lo, hi, weight in spans
                         if len(a) < hi and len(b) > lo])
            for a, b in zip(prefixes, prefixes[1:])]
