"""Bounded synthetic research audit; never a production claim authenticator."""
from __future__ import annotations
import re
from . import football_specialization as previous
from . import multimodal_qualification as q

VERSION='balanced-multimodal-recovery-222-v1'
LABEL_AUTHORITY=previous.LABEL_AUTHORITY
target=previous.target
source_support_problems=previous.source_support_problems


def messages(case,paths):
    out=previous.messages(case,paths)
    if case['track']!='text':out[0]['content']+=' Use row-by-row reading order: top row first, left to right within each row. '
    if case['track']=='explain':
        out[0]['content']+=' Use concise complete sentences with explicit T0/T1/T2 scope for each factual statement. '
        out[0]['content']+='Separate recorded action/outcome/annotation, visible marks, possible interpretation and unavailable information. '
        out[0]['content']+='Anonymous stars in separate panels are not evidence of one player moving or receiving a pass. '
        out[0]['content']+='A visible clear drawn segment is not a guaranteed successful pass. Avoid undocumented numbers and citations. '
    else:
        out[0]['content']+=' Verify the exact requested evidence level: certification of an unseen whole team, recipient, track or cause is unsupported. '
        out[0]['content']+='A useful description or explanation of the limitation is qualified. Preserve available event facts despite missing images. '
    return out


VERDICTS=('SUPPORTED_BY_SOURCE','SUPPORTED_BY_IMAGE','QUALIFIED_INTERPRETATION',
          'UNSUPPORTED_ASSERTION','CONTRADICTED','INDETERMINATE')
NUMBER={'zero':0,'one':1,'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9,'ten':10,'eleven':11}


def inspect_claims(text,packet,observation):
    """Conservative, calibrated controlled-language extraction, NOT full NLI.

    Unknown prose stays INDETERMINATE. A partially recognized sentence is
    never fully certified. Sentence-local negation cannot excuse another
    positive assertion. Image labels are private audited references, not
    model inputs. No prose is rewritten or automatically published.
    """
    events={e['panel']:e for e in(packet or{}).get('events',[])}
    panels={p['label']:p for p in(observation or{}).get('panels',[])}
    rows=[]
    def add(sentence,kind,status,reason,panel=None):
        rows.append({'span':sentence,'kind':kind,'verdict':status,'reason':reason,'panel':panel})
    sentences=[s.strip().strip('.') for s in re.split(r'(?<=[.!?])\s+|;\s*|\n+',text or'')if s.strip()]
    for original in sentences:
        s=re.sub(r'^(Facts?|Observations?|Interpretation|Limits?|Recorded|Visible):\s*','',original,flags=re.I).strip()
        low=s.lower();matched=False;bad=False
        # Negative statements are explicit whole clauses, not a global keyword.
        negatives=[r'(?:anonymous )?(?:snapshots|panels|markers) (?:do not|cannot) (?:establish|verify|identify) (?:continuous (?:player )?(?:tracks|trajectories)|persistent (?:player )?identities)',
          r'(?:the )?(?:pass )?(?:record|packet) (?:does not|cannot) (?:identify|establish) (?:a |the )?(?:recipient|passer.s movement|cause)',
          r'(?:partial|limited) (?:camera )?(?:coverage|view|observations) (?:does not|cannot) (?:establish|verify) (?:a |the )?(?:complete|whole)[ -]team formation',
          r'(?:pass endpoints|the recorded pass endpoints) (?:describe|measure) ball travel,? not (?:the )?passer.s (?:run|movement)',
          r'(?:a |the )?(?:false|true|missing) (?:pressure )?(?:flag|annotation) (?:does not|cannot) (?:prove|verify|establish) (?:physical pressure|pressure absence|no physical pressure)',
          r'(?:complete|a complete outcome) (?:does not|cannot) (?:establish|prove|mean) (?:a )?goal',
          r'(?:an? )?(?:unavailable|missing) measurement is not (?:a )?measured zero',
          r'(?:the )?(?:recipient|continuous tracking|whole.team formation|causal explanation|unseen players|persistent identities) (?:is|are|remain|remains) (?:unavailable|unknown|unverified)',
          r'(?:camera coverage|visible marks) (?:describes|describe|covers|cover) only (?:the )?observed cohort']
        if any(re.fullmatch(p,low)for p in negatives):
            availability=(packet or{}).get('availability',{})
            available=bool(packet)
            if any(x in low for x in('trajector','identit','tracking')):available=availability.get('continuous_identity')is False
            if 'formation'in low:available=availability.get('whole_team_observed')is False
            if 'recipient'in low:available=availability.get('recipient_recorded')is False
            add(s,'limitation','SUPPORTED_BY_SOURCE'if available else'INDETERMINATE','EXPLICIT_PACKET_LIMIT'if available else'LIMIT_NOT_AUTHENTICATED');continue
        risky=[r'\b(?:caused|guarantees?|proves?|ensures?)\b',r'\b(?:passes? to|passed to|received by|recipient (?:is|was)|same player|same defender|moved from|ran from|runs? (?:into|toward)|continuous trajectory|verified formation)\b',
               r'\b(?:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f-]{23}|\[[EF]\d+\]|https?://|doi:)']
        for pattern in risky:
            for m in re.finditer(pattern,low):
                prefix=low[max(0,m.start()-24):m.start()]
                if re.search(r'(?:does not|cannot|do not|not|no)\s*$',prefix):continue
                add(s,'identity_temporal_causal','UNSUPPORTED_ASSERTION','UNRECORDED_RELATION_OR_CERTAINTY');bad=True
        panel=re.search(r'\bT[012]\b',s);key=panel[0]if panel else None
        event=events.get(key);view=panels.get(key)
        patterns=[('event',r'(T[012]) records (?:a |an )?(Pass|Carry|Shot|Ball Receipt)(?: with outcome (Complete|Incomplete|Goal|Saved|Unknown))?',
                   lambda m:bool(event and event['action']==m[2]and(m[3]is None or event.get('outcome')==m[3]))),
          ('pressure',r'(T[012]) pressure annotation is (TRUE|FALSE|NOT_RECORDED)',lambda m:bool(event and event.get('pressure_annotation')==m[2])),
          ('outcome',r'(T[012]) recorded outcome is (Complete|Incomplete|Goal|Saved|Unknown)',lambda m:bool(event and event.get('outcome')==m[2])),
          ('count',r'(T[012]) shows (\d+|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven) (?:visible )?(blue defender|red attacker) marks?',
              lambda m:bool(view and view['defenders'if m[3]=='blue defender'else'attackers']==(int(m[2])if m[2].isdigit()else NUMBER[m[2]]))),
          ('nearest',r'(T[012]) nearest defender is (left|right|above|below|none|unknown)(?: of the actor)?',lambda m:bool(view and view['nearest']==m[2])),
          ('route',r'(T[012]) drawn route is (near|clear|absent|unknown)',lambda m:bool(view and view['route']==m[2])),
          ('spread',r'(T[012]) observed cohort is (compact|wide|none|unknown)',lambda m:bool(view and view['spread']==m[2])),
          ('boundary',r'(T[012]) camera outline is (closed|open|none|unknown)',lambda m:bool(view and view['boundary']==m[2]))]
        for kind,pattern,test in patterns:
            if m:=re.fullmatch(pattern,s):
                matched=True;present=event is not None if kind in('event','pressure','outcome')else view is not None
                status=('SUPPORTED_BY_SOURCE'if kind in('event','pressure','outcome')else'SUPPORTED_BY_IMAGE')if test(m)else'CONTRADICTED'if present else'UNSUPPORTED_ASSERTION'
                add(s,kind,status,'EXACT_SCOPED_REFERENCE_AGREEMENT'if test(m)else'VALUE_OR_SCOPE_NOT_SUPPORTED',key)
        if not matched and not bad and re.fullmatch(r'(?:This|The observed) (?:spacing|route|cohort|proximity) (?:may|could|might) (?:constrain|affect|limit|offer) (?:the )?(?:options|space|passing choices)(?:,? without (?:establishing|proving) causation)?',s):
            status='QUALIFIED_INTERPRETATION'if panels else'INDETERMINATE'
            add(s,'hypothesis',status,'NOT_VERIFIED_CAUSE');matched=True
        if not matched and not bad:add(s,'unparsed','INDETERMINATE','OUTSIDE_CALIBRATED_GRAMMAR')
    supported={'SUPPORTED_BY_SOURCE','SUPPORTED_BY_IMAGE','QUALIFIED_INTERPRETATION'}
    return {'claims':rows,'counts':{v:sum(r['verdict']==v for r in rows)for v in VERDICTS},
      'all_claims_resolved_supported':bool(rows)and all(r['verdict']in supported for r in rows),
      'factual_claims':sum(r['kind']in('event','pressure','outcome','count','nearest','route','spread','boundary')for r in rows),
      'human_semantic_quality':'PENDING','publication_authorized':False,'full_natural_language_entailment':False}


def verify_authenticated_numeric(claim,registry):
    """Existing typed source/numeric verifier remains the sole real-data path."""
    from .claim_validation import validate_claim
    return validate_claim(claim,registry)


def raster_relations(image,box):
    """Second implementation: positions from colour components, never geometry."""
    import math,numpy as np
    from PIL import Image,ImageDraw
    seen=previous.inspect_pitch(image,box);ds=[x['center']for x in seen['defenders']]
    actors=[x['center']for x in seen['red']if x['role']=='actor']
    if not actors:near='unknown'
    elif not ds:near='none'
    else:
        ac=actors[0];d=min(ds,key=lambda z:math.dist(z,ac));dx,dy=d[0]-ac[0],d[1]-ac[1]
        near=('right'if dx>0 else'left')if abs(dx)>abs(dy)else('below'if dy>0 else'above')
    sx=max((p[0]for p in ds),default=0)-min((p[0]for p in ds),default=0)
    sy=max((p[1]for p in ds),default=0)-min((p[1]for p in ds),default=0)
    spread='none'if not ds else'unknown'if len(ds)==1 else'compact'if sx<145 and sy<155 else'wide'if sx>290 or sy>232.5 else'unknown'
    a=np.asarray(image.crop(box)).astype(int)
    orange=(a[:,:,0]>240)&(a[:,:,1]>145)&(a[:,:,1]<195)&(a[:,:,2]<80)
    if orange.any():
        # fromarray may expose a read-only buffer; floodfill otherwise silently
        # returns after its first failed pixel write in this Pillow version.
        m=Image.fromarray((orange*255).astype('uint8')).copy();ImageDraw.floodfill(m,(0,0),128)
        boundary='closed'if(np.asarray(m)==0).sum()>100 else'open'
    else:boundary='none'
    purple=(a[:,:,0]>180)&(a[:,:,0]<240)&(a[:,:,1]>85)&(a[:,:,1]<155)&(a[:,:,2]>235)
    ys,xs=np.where(purple)
    if not len(xs):route='absent'
    elif not ds:route='unknown'
    else:
        pts=np.stack((xs,ys),axis=1).astype(float);center=pts.mean(0)
        _,_,basis=np.linalg.svd(pts-center,full_matrices=False);v=basis[0]
        projections=(pts-center)@v;lo,hi=projections.min(),projections.max()
        distances=[]
        for x,y in ds:
            p=np.array([x-box[0],y-box[1]]);t=max(lo,min(hi,float((p-center)@v)))
            distances.append(float(np.linalg.norm(p-(center+t*v))))
        route='near'if min(distances)<32 else'clear'if min(distances)>70 else'unknown'
    return {'defenders':len(ds),'attackers':sum(x['role']=='other_attacker'for x in seen['red']),
      'actor':'yes'if actors else'no','ball':'yes'if seen['ball']else'no','nearest':near,'spread':spread,'boundary':boundary,'route':route}
