"""Step 2.24 extraction AST and evidence verification are separate operations.

Finite-domain semantic normalization is calibrated, not general natural-
language entailment. Unparsed clauses stay INDETERMINATE and are unpublished.
"""
from __future__ import annotations
from copy import deepcopy
from collections import Counter
import re,unicodedata,math
from . import grounded_claims as previous,grounded_football as grouping,integrity_proofs as quantities

VERSION='grounded-claim-extraction-224-v1'
SUPPORTED=previous.SUPPORTED
VERDICTS=previous.VERDICTS
NUMBER={name:i for i,name in enumerate(('zero','one','two','three','four','five','six','seven','eight','nine','ten','eleven','twelve'))}
QUANTITIES={'actor-space':'actor_space','actor-centred distance':'actor_space','nearest-defender distance':'actor_space',
 'pass-segment clearance':'pass_corridor','corridor distance':'pass_corridor','cohort horizontal span':'observed_shape','endpoint displacement':'endpoint_displacement'}
OPERATIONS={'actor_space':'nearest_actor','pass_corridor':'segment_clearance','observed_shape':'cohort_span_x','endpoint_displacement':'endpoint_displacement'}


def _number(s):return NUMBER[s]if s in NUMBER else float(s)if'.'in s else int(s)


def extract_claims(text,selected_scope):
    """Return small typed assertions plus unresolved residual clauses.

    Full-clause matches prevent familiar words from certifying unknown text.
    Panel inheritance is confined to a single coordinated sentence. A valid
    citation or one valid clause never authenticates a neighbouring claim.
    """
    text=unicodedata.normalize('NFKC',text or'').replace('’',"'").replace('–','-').replace('—','-')
    text=re.sub(r"\bdoesn't\b",'does not',text,flags=re.I)
    text=re.sub(r"\bcan't\b",'cannot',text,flags=re.I)
    text=re.sub(r"\bisn't\b",'is not',text,flags=re.I)
    rows=[]
    default=selected_scope[0]if len(selected_scope)==1 else None
    sentences=[s.strip().rstrip('.!?')for s in re.split(r'(?<=[.!?])\s+|\n+',text)if s.strip()]
    for sentence in sentences:
        scope=default
        clauses=re.split(r';\s*|\s+(?:and|but|whereas|while)\s+',sentence,flags=re.I)
        for original in clauses:
            original=original.strip().strip(',');s=original.lower();panels=set(re.findall(r'\bt[012]\b',s))
            if len(panels)==1:scope=next(iter(panels)).upper()
            elif len(panels)>1:
                rows.append({'span':original,'panel':None,'kind':'unparsed','value':None,'coverage':'UNRESOLVED_MULTIPLE_SCOPES'});continue
            s=re.sub(r'\b(?:at|in|for)\s+t[012]\b', '', s)
            s=re.sub(r"\bt[012](?:'s)?\s*[:,]?",'',s)
            s=' '.join(s.strip(' ,:').split())
            extracted=[]
            def add(kind,value):extracted.append({'span':original,'panel':scope,'kind':kind,'value':value,'coverage':'COMPLETE_CLAUSE'})
            # Certainty, relationships, citations: source shape does not confer
            # authenticity. Negation applies to the actual predicate only.
            risky=re.search(r'\b(caused|guarantees?|proves?|ensures?|same (?:player|defender)|passed to|received by|continuous trajectory|was stationary)\b',s)
            risk_negated=bool(risky and re.search(r'(?:does not|cannot|not|never)\s*$',s[:risky.start()]))
            if re.search(r'https?://|doi:|\[[ef]\d+\]|\b[0-9a-f]{8}-[0-9a-f]{4}-',s):add('citation','unprovided')
            elif risky and not risk_negated:
                add('cause'if re.search(r'caus|guarantee|prove|ensure',risky[0])else'identity','verified')
            elif re.fullmatch(r'(?:physical )?pressure (?:was|is) (?:absent|certainly absent|never present)',s):add('physical_pressure','absent')
            elif m:=re.fullmatch(r'(?:records? (?:a |an )?|the recorded action (?:is|was) )(pass|carry|shot|ball receipt)(?: with (?:recorded )?outcome (complete|incomplete|goal|saved))?',s):
                add('action',{'pass':'Pass','carry':'Carry','shot':'Shot','ball receipt':'Ball Receipt'}[m[1]])
                if m[2]:add('outcome',m[2].title())
            elif m:=re.fullmatch(r'(?:a |an |the )?(pass|carry|shot|ball receipt) (?:is|was) (?:recorded|logged|registered)(?:,? (?:with |its )?(?:the )?(?:recorded )?(?:outcome|result) (?:is |was )?(complete|incomplete|goal|saved))?',s):
                add('action',{'pass':'Pass','carry':'Carry','shot':'Shot','ball receipt':'Ball Receipt'}[m[1]])
                if m[2]:add('outcome',m[2].title())
            elif m:=re.fullmatch(r'(?:the |its )?(?:recorded )?(?:outcome|result) (?:is|was|reads|is recorded as) (complete|incomplete|goal|saved)',s):add('outcome',m[1].title())
            elif m:=re.fullmatch(r'(?:the )?(?:recorded )?pass (?:was|is) (complete|incomplete|completed)',s):
                add('action','Pass');add('outcome','Complete'if m[1]in('complete','completed')else'Incomplete')
            elif re.fullmatch(r'(?:the record|the source|this record|the event) (?:does not supply|does not record|has no) (?:a )?(?:recorded )?(?:outcome|result)',s):add('outcome_missing',True)
            elif m:=re.fullmatch(r'(?:the )?(?:provider |recorded )?pressure (?:flag|annotation|field) (?:is|was|reads|is recorded as) (true|false|not_recorded|missing|unrecorded)',s):add('pressure_annotation','NOT_RECORDED'if m[1]in('missing','unrecorded')else m[1].upper())
            elif m:=re.fullmatch(r'(?:the )?(?:source|record|provider) (?:supplies|gives|records|lists) (true|false|not_recorded) (?:for|in) (?:the )?pressure (?:field|flag|annotation)',s):add('pressure_annotation',m[1].upper())
            elif m:=re.fullmatch(r'(?:shows|contains|there are) (\d+|'+ '|'.join(NUMBER)+r') (?:visible |observed )?(?:blue )?defender(?:s| marks| markers)?',s):add('defenders',_number(m[1]))
            elif m:=re.fullmatch(r'(\d+|'+ '|'.join(NUMBER)+r') (?:visible |observed )?(?:blue )?defender(?:s| marks| markers)? (?:are|can be) (?:drawn|seen|observed|distinguished|counted)',s):add('defenders',_number(m[1]))
            elif m:=re.fullmatch(r'(?:there are |the panel shows )?at least (\d+|'+ '|'.join(NUMBER)+r') (?:visible |observed )?(?:blue )?defenders',s):add('defender_count_minimum',_number(m[1]))
            elif m:=re.fullmatch(r'(?:there are |the panel shows )?at most (\d+|'+ '|'.join(NUMBER)+r') (?:visible |observed )?(?:blue )?defenders',s):add('defender_count_maximum',_number(m[1]))
            elif m:=re.fullmatch(r'(?:the )?(?:nearest|closest) (?:visible |observed )?defender (?:is|lies|appears) (?:to the )?(left|right|above|below)(?: of the (?:actor|star))?',s):add('nearest',m[1])
            elif m:=re.fullmatch(r'(?:the )?defender closest to the (?:actor|star) (?:is|lies) (?:on|to) (?:its |the )?(left|right|above|below)',s):add('nearest',m[1])
            elif re.fullmatch(r'(?:the )?(?:nearest|closest) defender (?:direction )?is unknown',s):add('nearest','unknown')
            elif m:=re.fullmatch(r'(?:the )?(?:nearest|closest) (?:visible |observed )?defender (?:is|lies) (?:in|within) (?:the )?(near|far|unknown) (?:distance )?band',s):add('distance_band',m[1])
            elif m:=re.fullmatch(r'(?:the )?(?:drawn |recorded )?(?:route|segment|pass lane) (?:is|appears|looks) (near|clear|absent|unknown)',s):add('route',m[1])
            elif re.fullmatch(r'(?:a |an observed |one observed )?blue (?:defender|mark|marker) (?:is|lies|sits) (?:close to|beside|near) the (?:drawn |purple )?(?:route|segment)',s):add('route','near')
            elif re.fullmatch(r'(?:all |the )?(?:visible |observed )?blue (?:defenders|marks|markers) (?:are|lie|sit) (?:far from|away from) the (?:drawn |purple )?(?:route|segment)',s):add('route','clear')
            elif m:=re.fullmatch(r'(?:the )?(?:visible|observed) (?:cohort|group|defending group) (?:is|appears|looks) (compact|wide|none|unknown)',s):add('spread',m[1])
            elif m:=re.fullmatch(r'(?:the )?(actor|ball)(?: marker)? (?:is|appears) (not )?visible',s):add(m[1],'no'if m[2]else'yes')
            elif m:=re.fullmatch(r'(?:the )?(?:orange )?camera (?:outline|boundary) (?:is|appears) (closed|open|absent|occluded|unknown)',s):add('boundary',{'absent':'none','occluded':'unknown'}.get(m[1],m[1]))
            elif m:=re.fullmatch(r'(?:the )?(?:recorded |source )?('+ '|'.join(map(re.escape,QUANTITIES))+r')(?: measurement)? (?:is|was|measures|is recorded as) (zero|[0-9]+(?:\.[0-9]+)?) (synthetic diagram units|synthetic_diagram_units)',s):
                add('measurement',{'quantity':QUANTITIES[m[1]],'value':_number(m[2]),'unit':quantities.UNIT})
            elif re.fullmatch(r'(?:(?:the source|the record|this record|the event) )?does not (?:provide|record|establish|supply) (?:continuous |individual |continuous individual |continuous defender )?(?:tracking|trajectories)',s):add('trajectory','unavailable')
            elif re.fullmatch(r'(?:individual |continuous |continuous defender )?tracking (?:is|remains) (?:unavailable|unrecorded|unknown|not recorded)',s):add('trajectory','unavailable')
            elif re.fullmatch(r'anonymous (?:snapshots|panels|marks) (?:do not|cannot) (?:establish|verify) persistent (?:player )?identities',s):add('identity','unavailable')
            elif re.fullmatch(r'(?:the )?(?:pass )?recipient (?:is|remains) (?:unknown|unavailable|unverified|unrecorded)',s):add('recipient','unavailable')
            elif re.fullmatch(r'(?:the )?(?:source|record) (?:does not|cannot) (?:identify|verify|establish) (?:a |the )?(?:pass )?recipient',s):add('recipient','unavailable')
            elif re.fullmatch(r'(?:the source|the record|this record) (?:records|provides|identifies) (?:a |the )?recipient',s):add('recipient','source_recorded')
            elif re.fullmatch(r'(?:the )?(?:evidence|spacing|record|positions) (?:does not|cannot) (?:establish|prove|verify) (?:a |the )?(?:cause|causality|causal explanation)',s):add('cause','unavailable')
            elif re.fullmatch(r'(?:a |the )?(?:partial|limited) (?:camera )?(?:view|coverage|observation) (?:does not|cannot) (?:establish|verify) (?:a |the )?(?:whole|complete)[ -]team formation',s):add('formation','unavailable')
            elif re.fullmatch(r'(?:a missing|an unavailable) measurement is not (?:a )?measured zero',s):add('missing_not_zero',True)
            elif re.fullmatch(r'(?:a |the )?(?:false|true|missing) (?:pressure )?(?:flag|annotation) (?:does not|cannot) (?:establish|prove|verify) (?:physical pressure|pressure absence|no physical pressure)',s):add('flag_not_physics',True)
            elif re.fullmatch(r'(?:a complete pass|complete|a complete outcome) (?:does not|cannot) (?:mean|establish|prove) (?:a )?goal',s):add('complete_not_goal',True)
            elif re.fullmatch(r'(?:the recorded )?pass endpoints (?:describe|measure) ball travel,? not (?:the )?passer\x27s (?:run|movement|trajectory)',s):add('endpoint_subject','ball')
            elif re.fullmatch(r'(?:this|the observed) (?:spacing|cohort|proximity|arrangement) (?:may|could|might) (?:constrain|affect|limit) (?:the )?(?:options|space|passing choices)',s):add('hypothesis','observed_cohort_may_affect_options')
            elif re.fullmatch(r'(?:the observed |this )?route (?:may|could|might) (?:offer|leave|provide) (?:some )?(?:space|passing options)',s):add('hypothesis','route_may_offer_space')
            elif re.fullmatch(r'(?:the observed |this )?route (?:may|could|might) (?:constrain|limit|reduce) (?:the )?(?:options|passing choices)',s):add('hypothesis','route_may_constrain')
            elif re.fullmatch(r'(?:other )?unobserved (?:factors|conditions|influences) (?:may|could|might) also (?:matter|affect the outcome|affect options)',s):add('hypothesis','unobserved_alternatives_remain')
            if not extracted:rows.append({'span':original,'panel':scope,'kind':'unparsed','value':None,'coverage':'UNRESOLVED'})
            else:rows.extend(extracted)
    return rows


def _source_binding(packet,registry):
    if type(registry)is not quantities.SyntheticRegistry:return False
    try:
        events=packet.get('events',[]);scope=packet.get('scope',[])
        if not isinstance(scope,list)or scope!=[e.get('panel')for e in events]:return False
        if scope!=sorted(set(scope),key=('T0','T1','T2').index):return False
        source_rows=[]
        for event in events:
            source=registry.source(event.get('source_record_id',event['event_uuid']))
            if source['event_uuid']!=event['event_uuid']or source['panel']!=event['panel']or event['panel']not in packet['scope']:return False
            if any(event.get(k)!=source.get(k)for k in('action','outcome','pressure_annotation','endpoints','location')):return False
            if any(k in source and event.get(k)!=source[k]for k in('frame','possession')):return False
            if event.get('recorded_recipient')!=source.get('recorded_recipient'):return False
            roles=source.get('full_team_roles')
            expected_team=([{'source_entity':k,'role':role,'position':source['entities'][k]['position']}
                            for k,role in roles.items()]if roles else None)
            if event.get('recorded_team')!=expected_team:return False
            source_rows.append(source)
        availability=packet.get('availability',{})
        if availability.get('whole_team_observed') is True and not any(len(s.get('full_team_roles',{}))==11 for s in source_rows):return False
        if availability.get('recipient_recorded') is True and not any(s.get('recorded_recipient') for s in source_rows):return False
        if availability.get('continuous_identity') is True or availability.get('causal_evidence') is True:return False
        return bool(events)
    except (KeyError,ValueError,TypeError,AttributeError):return False


def verify_typed(claim,packet,observation,registry=None,proofs=None):
    proofs=proofs or{};packet=packet or{}
    if not isinstance(claim,dict)or set(claim)!={'panel','kind','value'}:
        return {'claim':claim,'verdict':'INDETERMINATE','reason':'CLAIM_CONTRACT'}
    panel,kind,value=(claim[k]for k in('panel','kind','value'))
    source_bound=_source_binding(packet,registry)
    if kind=='measurement':
        quantity=value.get('quantity')if isinstance(value,dict)else value
        matches=[m for m in packet.get('geometry',[])if m['panel']==panel and m['kind']==quantity]
        okay=False;status='UNSUPPORTED_ASSERTION';reason='NO_AUTHENTICATED_AVAILABLE_QUANTITY'
        if source_bound and len(matches)==1:
            m=matches[0];proof=proofs.get(m.get('proof_id'))
            event=next((e for e in packet['events']if e['panel']==panel),{})
            if proof and quantities.verify_proof(proof,registry,packet['scope'])['valid']and proof['operation']==OPERATIONS.get(quantity)and proof['event_uuid']==event.get('event_uuid')and proof['source_record_id']==event.get('source_record_id',event.get('event_uuid')):
                available=proof['availability']=='AVAILABLE'and m['availability']=='AVAILABLE'and type(m['value'])in(int,float)and m['value']==round(proof['value'],3)and m['unit']==proof['unit']==quantities.UNIT if proof['value']is not None else False
                if available:
                    okay=not isinstance(value,dict)or(type(value.get('value'))in(int,float)and value.get('value')==m['value']and value.get('unit')==m['unit'])
                    status='SUPPORTED_BY_SOURCE'if okay else'CONTRADICTED';reason='SOURCE_BOUND_QUANTITY_AND_DISPLAY_PRECISION'
        return {'claim':claim,'verdict':status,'reason':reason,'host_owned_evidence':matches[0].get('proof_id')if okay else None}
    if kind in('distance_band','left_count','right_count'):
        view=next((v for v in(observation or{}).get('panels',[])if v['label']==panel),None)
        status='UNSUPPORTED_ASSERTION'if view is None else'SUPPORTED_BY_IMAGE'if type(value)is type(view.get(kind))and value==view[kind]else'CONTRADICTED'
        return {'claim':claim,'verdict':status,'reason':'SCOPED_PIXEL_REFERENCE'}
    if kind in('defender_count_minimum','defender_count_maximum'):
        view=next((v for v in(observation or{}).get('panels',[])if v['label']==panel),None)
        count=view.get('defenders')if view else None
        available=type(count)is int and type(value)is int
        correct=available and(count>=value if kind=='defender_count_minimum'else count<=value)
        return {'claim':claim,'verdict':'UNSUPPORTED_ASSERTION'if not available else'SUPPORTED_BY_IMAGE'if correct else'CONTRADICTED','reason':'EXPLICIT_COUNT_QUANTIFIER_NOT_EXACT_COUNT'}
    if kind in('physical_pressure','formation'):
        scoped=source_bound and any(e['panel']==panel for e in packet.get('events',[]))
        supported=kind=='formation'and value=='unavailable'and scoped and packet.get('availability',{}).get('whole_team_observed')is False
        if kind=='formation'and value=='source_recorded'and source_bound:
            supported=packet.get('availability',{}).get('whole_team_observed')is True and any(len(registry.source(e.get('source_record_id',e['event_uuid'])).get('full_team_roles',{}))==11 for e in packet['events']if e['panel']==panel)
        return {'claim':claim,'verdict':'SUPPORTED_BY_SOURCE'if supported else'UNSUPPORTED_ASSERTION','reason':'NO_UNSUPPORTED_PHYSICAL_OR_COMPLETE_TEAM_CERTAINTY'}
    if kind=='outcome_missing':
        event=next((e for e in packet.get('events',[])if e['panel']==panel),None)
        return {'claim':claim,'verdict':'SUPPORTED_BY_SOURCE'if source_bound and event and event.get('outcome')is None else'CONTRADICTED','reason':'EXPLICIT_MISSING_OUTCOME_STATE'}
    if kind=='missing_not_zero':return {'claim':claim,'verdict':'SUPPORTED_BY_SOURCE'if source_bound and any(e['panel']==panel for e in packet.get('events',[])) else'INDETERMINATE','reason':'EPISTEMIC_LIMIT_NOT_A_NUMERIC_ASSERTION'}
    if kind in('flag_not_physics','complete_not_goal'):
        present=source_bound and any(e['panel']==panel and (e.get('pressure_annotation')in('TRUE','FALSE','NOT_RECORDED')if kind=='flag_not_physics'else e['action']=='Pass'and e.get('outcome')=='Complete')for e in packet.get('events',[]))
        return {'claim':claim,'verdict':'SUPPORTED_BY_SOURCE'if present else'INDETERMINATE','reason':'SOURCE_ANNOTATION_OR_ACTION_LIMIT_NOT_PHYSICAL_CERTAINTY'}
    if kind=='endpoint_subject':
        event=next((e for e in packet.get('events',[])if e['panel']==panel),None)
        correct=source_bound and event and event.get('action')==('Pass'if value=='ball'else'Carry')and event.get('endpoints')is not None
        return {'claim':claim,'verdict':'SUPPORTED_BY_SOURCE'if correct else'UNSUPPORTED_ASSERTION','reason':'ACTION_ENDPOINTS_NOT_CONTINUOUS_TRACKING'}
    if kind=='recipient'and value=='source_recorded':
        correct=source_bound and packet.get('availability',{}).get('recipient_recorded')is True and any(registry.source(e.get('source_record_id',e['event_uuid'])).get('recorded_recipient')for e in packet['events']if e['panel']==panel)
        return {'claim':claim,'verdict':'SUPPORTED_BY_SOURCE'if correct else'UNSUPPORTED_ASSERTION','reason':'HOST_RECORDED_RECIPIENT_ID_NOT_GENERATED_BY_MODEL'}
    if kind in('recipient','identity','trajectory','cause') and (panel is not None or value!='unavailable') and not any(e.get('panel')==panel for e in packet.get('events',[])):
        return {'claim':claim,'verdict':'INDETERMINATE','reason':'LIMITATION_NOT_BOUND_TO_A_SELECTED_EVENT'}
    if kind=='hypothesis' and value=='unobserved_alternatives_remain' and not any(e.get('panel')==panel for e in packet.get('events',[])):
        return {'claim':claim,'verdict':'INDETERMINATE','reason':'ALTERNATIVES_NOT_BOUND_TO_A_SELECTED_EVENT'}
    if kind in('action','outcome','pressure_annotation','recipient','identity','trajectory','cause','relationship')and not source_bound:
        return {'claim':claim,'verdict':'UNSUPPORTED_ASSERTION','reason':'SOURCE_REGISTRY_BINDING_REQUIRED'}
    return previous.verify_typed(claim,packet,observation)


def inspect_prose(text,packet,observation,registry=None,proofs=None):
    extracted=extract_claims(text,(packet or{}).get('scope',[]));rows=[]
    for ast in extracted:
        if ast['kind']=='unparsed':row={'verdict':'INDETERMINATE','reason':ast['coverage']}
        else:row=verify_typed({k:ast[k]for k in('panel','kind','value')},packet,observation,registry,proofs)
        rows.append(dict(row,span=ast['span'],kind=ast['kind'],panel=ast['panel']))
    counts=Counter(r['verdict']for r in rows)
    return {'claims':rows,'counts':{k:counts[k]for k in VERDICTS},'all_resolved_supported':bool(rows)and all(r['verdict']in SUPPORTED for r in rows),
      'repetition':grouping.repeat_diagnostic(text),'human_review':'PENDING','full_natural_language_entailment':False,'publication_authorized':False}
