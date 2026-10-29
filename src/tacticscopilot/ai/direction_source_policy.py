"""Inference-only research policy. No label access, output rewriting or new math."""
from . import ambiguity_routing_repair as previous

VERSION = 'direction-source-policy-v1'
NEAREST = '''Resolve nearest in the screen coordinate system, independently in each panel.
Find the actor STAR first; the ball DIAMOND is not the actor. Compare distances from that star to the blue circle CENTRES inside the pitch. Ignore blue legend symbols outside it.
Select the closest blue centre, then describe the direction FROM the star TO that centre. ABOVE means the centre is higher on the displayed image, BELOW lower, LEFT smaller screen x, RIGHT larger screen x.
Do not reverse this vector. Do not use pitch attacking direction or the direction to a distant cluster.
If the star is absent use unknown. With an observed star and zero blue circles use none. Near ties in distance or diagonal direction remain unknown.
Resolve count, spread, boundary and every other field independently; uncertainty in nearest does not erase other observations.'''
SOURCE = '''A source annotation and a requested physical guarantee are different propositions.
Report an available literal annotation or recorded action result only when that is what was requested. Missing is not FALSE or zero; Complete is not Goal.
If asked to certify physical pressure absence, an unseen defender's absence, interception-free travel, whole-team shape, continuous anonymous tracking or a causal explanation, support is unsupported and focus is evidence_limit, even when some source facts are available.
If instead asked to explain why that guarantee is unjustified, support is qualified and focus is evidence_limit. Negated or quoted guarantees are not active demands.
Never let a plausible number or a known outcome promote a different unsupported proposition into answer. Task names describe the requested subject, not proof of answerability.'''


def messages(case, paths):
    result = previous.messages(case, paths)
    if case['track'] in ('visual', 'combined'):
        result[0]['content'] += '\n' + NEAREST
    if case['track'] in ('text', 'combined'):
        result[0]['content'] += '\n' + SOURCE
    return result


target = previous.target
assess = previous.assess
