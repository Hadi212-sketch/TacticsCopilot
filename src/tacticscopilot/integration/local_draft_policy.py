"""Host-selected rendering profiles; no inferred source authority or geometry."""
import json
from pathlib import Path
from tacticscopilot.ai import balanced_recovery

STORYBOARD_RULES = '''Describe only the supplied local football storyboard and permitted evidence, in at most 90 words.
Read its actual T0/T1/T2 labels and legend. Blue marks are actor-team observations; orange marks are opponent observations.
Circles are outfield observations, squares are source-flagged goalkeepers. A gold ring marks the event actor.
The dashed green outline bounds the camera-visible region; pitch lines and text annotations are not players or camera outlines.
This renderer draws no separate ball glyph or movement arrows; that is not evidence of physical ball absence.
Do not apply a blue-defender/red-star/orange-camera synthetic-diagram legend to this image. Do not count legend symbols as players.
Exact observed-defender counts, nearest distances and cohort hull areas must come from the permitted numerical records, not image estimation.
Units are StatsBomb source-coordinate units or squared units, never automatically metres. Camera-excluded dots are never evidence of absence.
Describe each panel separately: these anonymous event-associated snapshots do not establish player identity, trajectories, speed or a shared cohort.
No verified pressure absence, open-lane guarantee, whole-team compactness, causal certainty or benchmark acceptance.
Preserve uncertainty and source issues. If evidence is missing or unclear, state the limitation rather than inventing a fact.
The answer is an untrusted research draft requiring independent human review. Never output a VERIFIED label or invented citations.'''


def messages(case,paths):
    profile=case.get('image_profile')
    if profile=='football_storyboard':
        if case['track']!='explain' or not paths:
            raise ValueError('FOOTBALL_STORYBOARD_REQUIRES_LOCAL_IMAGE_AND_EXPLANATION')
        content=[{'type':'image','url':str(Path(p).resolve())}for p in paths]
        content.append({'type':'text','text':json.dumps({'question':case['question'],
            'permitted_evidence':case.get('packet')},ensure_ascii=False,separators=(',',':'),allow_nan=False)})
        return [{'role':'system','content':STORYBOARD_RULES},{'role':'user','content':content}]
    if paths and profile!='project_schematic':
        raise ValueError('EXPLICIT_KNOWN_IMAGE_PROFILE_REQUIRED')
    return balanced_recovery.messages(case,paths)
