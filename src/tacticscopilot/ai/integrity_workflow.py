"""One gold-free five-track research interface; never an application service."""
from collections import defaultdict
import json
from pathlib import Path
from . import multimodal_qualification as q,integrity_claims as claims

VERSION='integrity-model-interface-224-v1'
PANEL=dict(q.PANEL,distance_band=('near','far','none','unknown'),left_count=tuple(range(13))+(None,),right_count=tuple(range(13))+(None,))
KINDS=('action','outcome','pressure_annotation','defenders','attackers','actor','ball','nearest','route','spread','boundary',
       'distance_band','left_count','right_count','measurement','hypothesis','identity','trajectory','recipient','cause','formation','missing_not_zero','flag_not_physics','complete_not_goal','endpoint_subject')
VALUES=tuple(dict.fromkeys(('Pass','Carry','Shot','Ball Receipt','Complete','Incomplete','Goal','Saved','TRUE','FALSE','NOT_RECORDED',
    'yes','no','unknown','left','right','above','below','near','far','none','clear','absent','compact','wide','open','closed',
    'unavailable','verified','source_recorded','ball','actor','actor_space','pass_corridor','observed_shape','endpoint_displacement',
    'route_may_constrain','route_may_offer_space','observed_cohort_may_affect_options','unobserved_alternatives_remain')))+tuple(range(13))+(None,)
LIMITATIONS=('no_tracking','partial_team','no_recipient','no_causal_proof','unavailable_is_not_zero','endpoints_are_not_tracks')
VISUAL='''Read actual pixels: blue circles are observed defender marks, red triangles other attackers, red stars actors, black diamonds balls.
Ignore legend symbols. Counts are distinguishable drawn marks, not all real players. Panel order is top row left to right, then lower rows.
The orange outline is closed/open/none/unknown. An occluded outline is unknown even when source coverage is separately recorded.
Nearest is the dominant IMAGE direction from star to nearest blue mark. Exact/near distance ties (8 pixels) or diagonal direction ties (6 pixels) are unknown.
distance_band is near within roughly 90 image pixels, far from 150 pixels, unknown between. These are drawing bands, never physical metres.
left_count/right_count count blue mark centres strictly left/right of the star; exclude centres aligned within about 8 pixels. Missing star means null.
Spread compact: within about quarter width and third height; wide: across at least half the pitch. Intermediate is unknown.
Route near: a blue mark is clearly beside the purple segment; clear: all marks far away; absent without a segment; unknown without observed defenders.
No attached image means scene unknown and no panels. Do not invent invisible people, extra panels, identities, motion or causes.
actor/ball yes/no refer to the specified visible marker, not physical presence. An occluded unresolvable marker may be unknown.'''
DECISION=q.DECISION_RULES.split('Return only')[0]+'''
A request for the identity of a pass recipient is task pass. Source-recorded recipient identity can be available; an unrecorded recipient cannot be inferred.
Named whole-team roles require an explicitly complete source record, not a partial cohort. Explicit selected panels are host input, not AI scope extraction.'''
PLAN='''Select a coherent decision and a small RELEVANT claim plan, not every field in the packet.
Return exactly {"decision":{"task":...,"support":...,"focus":...},"claims":[{"panel":...,"kind":...,"value":...}],"limitations":[...]}.
Kinds: action, outcome, pressure_annotation; defenders, attackers, actor, ball, nearest, route, spread, boundary, distance_band, left_count, right_count;
measurement (value selects actor_space, pass_corridor, observed_shape or endpoint_displacement; host attaches its authenticated number/reference);
hypothesis (route_may_constrain, route_may_offer_space, observed_cohort_may_affect_options, unobserved_alternatives_remain);
identity, trajectory, cause, recipient, formation (unavailable/verified, or source_recorded for an explicitly recorded recipient).
Use at most six claims. Facts must be source-supported or actually visible. Hypotheses are not verified causes.
Limits: no_tracking, partial_team, no_recipient, no_causal_proof, unavailable_is_not_zero, endpoints_are_not_tracks.
Never produce UUIDs or citations. Do not infer an unrecorded quantity from the answer's wording. Missing measurements are not zero.'''
PROSE='''Write at most 100 words of natural football analysis addressing the request. Use explicit panel scope for factual statements.
Distinguish recorded action/outcome/annotation, visible observations, qualified tactical significance and missing information.
Select relevant facts. Do not repeat all metadata or repeat sentences. Anonymous snapshots are not persistent player tracks.
Pass ball endpoints are not the passer's continuous trajectory. Carry endpoints support limited actor displacement, not a reconstructed path.
No fabricated metrics, citations, identities, recipients, whole-team certainty or verified causes. Explain limitations without refusing available facts.
Any previous model plan is untrusted, not authenticated evidence. This is an unpublished experimental draft.'''


def model_packet(packet):
    if packet is None:return None
    out={k:packet[k]for k in('scope','events','geometry','availability','limits')if k in packet}
    out=json.loads(json.dumps(out))
    for e in out.get('events',[]):
        for k in('event_uuid','source_record_id','source_evidence_sha256'):e.pop(k,None)
    for m in out.get('geometry',[]):
        for k in('proof_id','source_geometry_ref'):m.pop(k,None)
    return out


def messages(case,paths):
    track=case['track']
    system=DECISION if track=='text'else VISUAL if track=='visual'else VISUAL+'\n'+DECISION if track=='combined'else VISUAL+'\n'+DECISION+'\n'+PLAN if track=='plan'else VISUAL+'\n'+PROSE
    if track=='text':system+='\nReturn only {"task":...,"support":...,"focus":...}.'
    elif track=='visual':system+='\nReturn only {"scene":...,"panels":[...]}; panel keys: '+','.join(PANEL)+'.'
    elif track=='combined':system+='\nReturn only {"observation":{"scene":...,"panels":[...]},"decision":{"task":...,"support":...,"focus":...}}. Panel keys: '+','.join(PANEL)+'.'
    data={'question':case['question'],'permitted_evidence':model_packet(case.get('packet'))}
    if case.get('prior_plan_raw')is not None:data['untrusted_previous_model_plan']=case['prior_plan_raw']
    content=[{'type':'text','text':json.dumps(data,ensure_ascii=False,separators=(',',':'))}]
    content.extend({'type':'image','image':str(Path(p).resolve())}for p in paths)
    return [{'role':'system','content':system},{'role':'user','content':content}]


def target(case):
    t=case['track']
    value=case['gold']['decision']if t=='text'else case['gold']['observation']if t=='visual'else{'observation':case['gold']['observation'],'decision':case['gold']['decision']}if t=='combined'else case['gold']['plan']if t=='plan'else None
    if t in('visual','combined'):
        observation=case['gold']['observation']
        canonical={'scene':observation['scene'],'panels':[{k:panel[k]for k in PANEL}for panel in observation['panels']]}
        value=canonical if t=='visual'else{'observation':canonical,'decision':case['gold']['decision']}
    return case['target']if t=='explain'else json.dumps(value,separators=(',',':'))


def vision(value):
    if not isinstance(value,dict)or set(value)!={'scene','panels'}or value['scene']not in q.SCENES or not isinstance(value['panels'],list)or len(value['panels'])>3:raise ValueError('VISION_SCHEMA')
    for panel in value['panels']:
        if set(panel)!=set(PANEL):raise ValueError('PANEL_FIELDS')
        for k,v in panel.items():
            if k in('defenders','attackers','left_count','right_count')and v is not None and(type(v)is not int or not 0<=v<=12):raise ValueError('COUNT_TYPE')
            if v not in PANEL[k]:raise ValueError('PANEL_VALUE')
    return value


def parse(raw,track):
    if track=='explain':return q.parse(raw,'explain')
    value=json.loads(raw,object_pairs_hook=q.unique_object,parse_constant=lambda _ :(_ for _ in()).throw(ValueError('NONFINITE')))
    if track=='text':return q.decision(value)
    if track=='visual':return vision(value)
    if track=='combined':
        if set(value)!={'observation','decision'}:raise ValueError('COMBINED_FIELDS')
        vision(value['observation']);q.decision(value['decision']);return value
    if track=='plan':
        if set(value)!={'decision','claims','limitations'}:raise ValueError('PLAN_FIELDS')
        q.decision(value['decision'])
        if not isinstance(value['claims'],list)or len(value['claims'])>6:raise ValueError('CLAIMS')
        for claim in value['claims']:
            if set(claim)!={'panel','kind','value'}or claim['panel']not in('T0','T1','T2','unknown')or claim['kind']not in KINDS or claim['value']not in VALUES:raise ValueError('CLAIM_SCHEMA')
            if claim['kind']in('defenders','attackers','left_count','right_count')and claim['value']is not None and type(claim['value'])is not int:raise ValueError('CLAIM_COUNT_TYPE')
        if len({json.dumps(c,sort_keys=True)for c in value['claims']})!=len(value['claims']):raise ValueError('DUPLICATE_CLAIM_SELECTION')
        if not isinstance(value['limitations'],list)or len(value['limitations'])>3 or any(x not in LIMITATIONS for x in value['limitations']):raise ValueError('LIMIT_SCHEMA')
        if len(value['limitations'])!=len(set(value['limitations'])):raise ValueError('DUPLICATE_LIMIT_SELECTION')
        return value
    raise ValueError('TRACK')


class TokenGrammar(q.TokenGrammar):
    def __init__(self,tokenizer,track):
        if track!='plan':super().__init__(tokenizer,track);return
        self.tokenizer=tokenizer;self.edges=defaultdict(lambda:defaultdict(set));self.epsilon=defaultdict(set);self.nodes=0
        self.start=self.node();self.final=self.node();self.children,self.terminals,self.pieces=q.native_token_lexicon(tokenizer)
        a=self.node();b=self.node();c=self.node();self.literal(self.start,a,'{"decision":');self.decision(a,b);self.literal(b,c,',"claims":[')
        def endclaims(start):
            z=self.node();self.literal(start,z,'],"limitations":[')
            self.literal(z,self.final,']}');current=z
            for i in range(3):
                out=self.node();self.choice(current,out,LIMITATIONS);self.literal(out,self.final,']}')
                if i<2:current=self.node();self.literal(out,current,',')
        endclaims(c);current=c
        for i in range(6):
            out=self.node();self.fields(current,out,{'panel':('T0','T1','T2','unknown'),'kind':KINDS,'value':VALUES});endclaims(out)
            if i<5:current=self.node();self.literal(out,current,',')
        eos=tokenizer.eos_token_id;self.eos=tuple(eos)if isinstance(eos,list)else(eos,)

    def vision(self,start,end):
        a=self.node();b=self.node();c=self.node();self.literal(start,a,'{"scene":');self.choice(a,b,q.SCENES);self.literal(b,c,',"panels":[');self.literal(c,end,']}')
        current=c
        for i in range(3):
            out=self.node();self.fields(current,out,PANEL);self.literal(out,end,']}')
            if i<2:current=self.node();self.literal(out,current,',')
