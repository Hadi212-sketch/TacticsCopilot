"""Source-bound synthetic research curriculum and conservative prose parsing.

Historical scorers, football algorithms and real numeric authentication stay
unchanged. This module cannot authenticate arbitrary JSON as StatsBomb evidence.
"""
from collections import Counter
import json
import re
import unicodedata

from . import balanced_recovery as previous, integrity_workflow as projection
from . import integrity_claims as claims, multimodal_qualification as schema
from . import readiness_experiment as audit
from tacticscopilot.integration import local_draft_policy as profiles

VERSION='panel-reasoning-repair-v3-profile-aware'
VISUAL_DETAILS='''For schematic images only: compare the star with blue circles, not red triangles or legend symbols.
Nearest means the closest drawn blue centre in image pixels. An absent star means unknown; zero blue marks with a star means none.
Read left/right/above/below from the star toward that closest mark. A near distance tie or a diagonal direction tie is unknown.
Spread concerns blue centres only: compact is below roughly quarter pitch width AND third pitch height; wide spans over half either dimension; intermediate is unknown.
Camera is the orange outline only: closed, open, none, or unknown when obscured. White pitch markings are not camera lines.
These are schematic image properties, not metres, pressure, complete formations or tracking.'''


def messages(case,paths):
    # IDs/proof pins are host-owned; model inputs carry permitted facts only.
    safe=dict(case,packet=projection.model_packet(case.get('packet')))
    if case['track']=='attribute':
        attribute=case['attribute']
        if attribute not in ('nearest','spread','boundary'):raise ValueError('ATTRIBUTE')
        content=previous.messages(dict(safe,track='visual'),paths)
        content[0]['content']=schema.VISION_RULES+'\n'+VISUAL_DETAILS+(
            '\nThis is a single-panel focused practice question. Return only '+
            '{"label":"T0|T1|T2|unknown","'+attribute+'":"one permitted value"}.'+
            ' Choose the literal label and value, not the enum description.')
        return content
    if case.get('image_profile')=='football_storyboard':
        out=profiles.messages(safe,paths)
        out[0]['content']=out[0]['content'].replace(
            'Units are StatsBomb source-coordinate units or squared units, never automatically metres.',
            'Keep the units supplied by the trusted host; never convert them to metres. Project-owned synthetic fixtures are not authenticated StatsBomb data.')
        return out
    out=previous.messages(safe,paths)
    if case['track']in('visual','combined'):out[0]['content']+='\n'+VISUAL_DETAILS
    if case['track']=='explain':
        out[0]['content']+='\nAddress the requested source facts first. Use explicit panel scope and concise sentences. '
        out[0]['content']+='State recipient/tracking/causal limitations only when supported. Describe only attached images. '
        out[0]['content']+='Different wording is allowed; never imitate an answer key or invent a number.'
    return out


def target(reference,track):
    if track=='attribute':
        value=reference['attribute'];key=next(k for k in value if k!='label')
        if set(value)!={'label',key}or key not in('nearest','spread','boundary'):
            raise ValueError('ATTRIBUTE_TARGET')
        if value['label']not in schema.PANEL['label']or value[key]not in schema.PANEL[key]:
            raise ValueError('ATTRIBUTE_ENUM')
        return json.dumps(value,separators=(',',':'))
    return audit.target(reference,track)


def _alias(ast,scope,profile):
    """Full-clause aliases only. No global negation or positive-neighbour rescue."""
    s=unicodedata.normalize('NFKC',ast['span']).replace('’',"'").strip().rstrip('.!?').lower()
    panel=ast.get('panel')
    if panel is None and len(scope)==1:panel=scope[0]
    if re.fullmatch(r'(?:the )?(?:pass )?recipient (?:is|was) not (?:recorded|identified|provided)',s):
        return dict(panel=panel,kind='recipient',value='unavailable')
    if re.fullmatch(r'anonymous snapshots (?:do not|cannot) establish continuous (?:player )?tracks',s):
        return dict(panel=panel,kind='trajectory',value='unavailable')
    if re.fullmatch(r'(?:the diagram does not attach|no (?:diagram|image) is attached|there is no attached (?:diagram|image))',s):
        return dict(panel=panel,kind='image_attached',value=False)
    m=re.fullmatch(r'(t[012]) (?:the )?orange (?:outline|boundary) is (closed|open|none|unknown)',s)
    if m and profile=='project_schematic':
        return dict(panel=m[1].upper(),kind='boundary',value=m[2])
    return None


def inspect_prose(text,packet,reference_observation,registry=None,proofs=None,*,has_image=False,profile='project_schematic'):
    """Offline synthetic referee; reference pixels must not be model predictions.

Real numeric claims still use the original immutable EvidenceRegistry. Image
faithfulness/human judgment is not established by this finite-domain parser.
"""
    if profile not in ('project_schematic','football_storyboard'):
        raise ValueError('UNKNOWN_IMAGE_PROFILE')
    packet=packet or{};rows=[]
    for ast in claims.extract_claims(text,packet.get('scope',[])):
        typed=_alias(ast,packet.get('scope',[]),profile)if ast['kind']=='unparsed'else None
        typed=typed or{k:ast[k]for k in('panel','kind','value')}
        if profile=='football_storyboard'and typed['kind']in(
                'defenders','attackers','actor','ball','boundary','nearest','spread','route',
                'distance_band','left_count','right_count','defender_count_minimum','defender_count_maximum'):
            # The legacy pixel oracle describes BLUE schematic defenders and
            # an ORANGE camera outline. It is not an oracle for the original
            # renderer's orange opponents and green boundary. Placeholder
            # values in a style fixture must never become visual ground truth.
            # Source-backed event/quantity clauses still use their registry.
            verdict=dict(verdict='INDETERMINATE',reason='FOOTBALL_IMAGE_CLAIM_REQUIRES_SEPARATE_PROFILE_REFERENCE_OR_PERSONAL_REVIEW')
        elif typed['kind']=='unparsed':verdict=dict(verdict='INDETERMINATE',reason=ast['coverage'])
        elif typed['kind']=='image_attached':
            verdict=dict(verdict='SUPPORTED_BY_SOURCE'if has_image is typed['value']else'CONTRADICTED',reason='ACTUAL_REQUEST_ATTACHMENT_STATE')
        else:verdict=claims.verify_typed(typed,packet,reference_observation,registry,proofs)
        rows.append(dict(verdict,span=ast['span'],kind=typed['kind'],panel=typed['panel']))
    counts=Counter(r['verdict']for r in rows)
    return dict(claims=rows,counts={k:counts[k]for k in claims.VERDICTS},
        all_claims_resolved_supported=bool(rows)and all(r['verdict']in claims.SUPPORTED for r in rows),
        factual_claims=sum(r['kind']in('action','outcome','pressure_annotation','defenders','boundary','nearest','spread','route')
                           and r['verdict']in claims.SUPPORTED for r in rows),
        human_semantic_quality='PENDING',publication_authorized=False,full_natural_language_entailment=False,
        reference_scope='SOURCE_BOUND_PROJECT_OWNED_SYNTHETIC_ONLY')


def assess(case,record,reference,registry,proofs):
    row=audit.assess(case,record,reference)
    if case['track']=='explain':
        prose=inspect_prose(record.get('raw',''),case.get('packet'),reference.get('observation'),registry,proofs,
                            has_image=bool(case.get('scene_id')),profile=case.get('image_profile','project_schematic'))
        sentences=[s.strip().casefold()for s in re.split(r'(?<=[.!?])\s+|\n+',record.get('raw',''))if s.strip()]
        prose.update(word_count=len(record.get('raw','').split()),repeated_sentences=len(sentences)!=len(set(sentences)))
        required=reference.get('required_facts',[])
        present={(r['panel'],r['kind'])for r in prose['claims']if r['verdict']in claims.SUPPORTED}
        prose['requested_fact_coverage']=all(tuple(x)in present for x in required)
        prose['within_budget']=0<prose['word_count']<=90 and not record.get('hit_token_cap',False)
        prose['all_claims_resolved_supported']&=prose['requested_fact_coverage']and prose['factual_claims']>=2
        row['prose']=prose
    return row
