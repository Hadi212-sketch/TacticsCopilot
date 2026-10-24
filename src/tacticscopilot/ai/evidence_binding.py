"""Versioned action/event binding; no model, network or scientific math changes.

Pure synthetic analysis is not authentication. render_bound() alone obtains its
events, metrics and source fingerprints from the existing sealed case factory.
"""
from dataclasses import dataclass
from copy import deepcopy
import json
import re
from . import tactical_semantics as sealed
from .document_extraction import config_hash
from .evidence_contracts import source as validate_source,evidence_reference
from .tactical_geometry import require,TacticalError

VERSION='event-scoped-evidence-v2.1'
PANELS=('T0','T1','T2')
TARGETS=('goal','pass_completion','action_completion','recorded_outcome','attacking_success')
RELATIONS=('EVENT_LOCAL','SEQUENCE_COOCCURRENCE')


@dataclass(frozen=True)
class BindingSpec:
    panels:tuple
    outcome_target:str='attacking_success'
    relationship:str='EVENT_LOCAL'
    outcome_event_uuid:str|None=None

    def __post_init__(self):
        require(type(self.panels) is tuple and 1<=len(self.panels)<=3 and all(x in PANELS for x in self.panels)
                and self.panels==tuple(sorted(set(self.panels))),'INVALID_PANEL_SUBSET')
        require(self.outcome_target in TARGETS and self.relationship in RELATIONS,'INVALID_ANALYSIS_SCOPE')
        require(self.outcome_event_uuid is None or type(self.outcome_event_uuid) is str
                and re.fullmatch('[0-9a-f-]{36}',self.outcome_event_uuid),'INVALID_OUTCOME_ANCHOR')


def unquoted(question):
    require(type(question) is str and 1<=len(question)<=1000,'INVALID_BOUND_QUESTION')
    # Apostrophes in player possessives are not quotation delimiters.
    text=question
    for opening,closing in [('"','"'),('“','”'),('`','`')]:
        require(text.count(opening)%2==0 if opening==closing else text.count(opening)==text.count(closing),'UNBALANCED_QUOTATION')
        text=re.sub(re.escape(opening)+'.*?'+re.escape(closing),' ',text)
    text=re.sub(r"(?<![A-Za-z0-9])'[^']*'(?![A-Za-z0-9])",' ',text)
    return text


def selected_panels(question,declared=None):
    text=unquoted(question)
    if ';' in text:
        clauses=[x.strip() for x in text.split(';') if x.strip()]
        negative=[x for x in clauses if re.match(r'^(do not|don\W?t|never)\b',x,re.I)]
        positive=[x for x in clauses if x not in negative]
        require(bool(negative) and len(positive)==1,'UNSUPPORTED_COMPOUND_SCOPE')
        require(not any(re.search(r'\bT\d+\b',x,re.I) for x in negative),'UNSUPPORTED_TEMPORAL_SCOPE')
        text=positive[0]
    require(not re.search(r'\b(before|after|until|since|seconds?|minutes?|next|previous|except|excluding)\b',text,re.I),
            'UNSUPPORTED_TEMPORAL_SCOPE')
    if re.search(r'\bbetween\b',text,re.I):require(bool(re.search(r'\bcompar\w*\b',text,re.I)),'UNSUPPORTED_TEMPORAL_SCOPE')
    # Multiple independent requests are available via explicit separate specs,
    # not guessed from an ambiguous compound natural-language request.
    require(not re.search(r'\balso\b|\bas well as\b|\breport both\b|\blist both\b',text,re.I),'UNSUPPORTED_COMPOUND_SCOPE')
    if re.search(r'\b(report|list|give)\b',text,re.I) and re.search(r'\band\b',text,re.I):
        groups=[bool(re.search(p,text,re.I)) for p in (r'\bpressure\b',r'\b(width|shape|hull)\b',r'\b(carry|ball travel)\b')]
        require(sum(groups)<=1,'UNSUPPORTED_COMPOUND_SCOPE')
    tokens=re.findall(r'\bT\d+\b',text.upper());require(set(tokens)<=set(PANELS),'UNSUPPORTED_PANEL_LABEL')
    if re.search(r'\bthen\b',text,re.I):
        require(len(tokens)>=2 and tokens==sorted(set(tokens)),'UNSUPPORTED_TEMPORAL_ORDER')
    subset=tuple(sorted(set(tokens)))
    if not subset and re.search(r'\ball three\b|\bthree (panels|frames|snapshots)\b',text,re.I):subset=PANELS
    if declared is not None:
        BindingSpec(declared)
        require(not subset or subset==declared,'DECLARED_PANEL_MISMATCH')
        subset=declared
    if re.search(r'\b(earlier|later)\b',text,re.I):require(len(subset)>=2,'UNSUPPORTED_TEMPORAL_SCOPE')
    for a,word,c in re.findall(r'\b(T[012])\s+(?:is\s+)?(earlier|later)\s+than\s+(T[012])\b',text,re.I):
        require(a.upper()<c.upper() if word.lower()=='earlier' else a.upper()>c.upper(),'UNSUPPORTED_TEMPORAL_ORDER')
    require(bool(subset),'EXPLICIT_PANEL_SCOPE_REQUIRED')
    return subset


def validate_temporal_roles(question,events):
    text=unquoted(question)
    for position,action in re.findall(r'\b(earlier|later|first|second)\s+(?:recorded\s+)?(pass|shot|goal|carry)\b',text,re.I):
        require(len(events)>=2,'UNSUPPORTED_TEMPORAL_SCOPE')
        selected=events[0] if position.lower() in ('earlier','first') else events[-1] if position.lower()=='later' else events[1]
        match=outcome_kind(selected)=='RECORDED_GOAL' if action.lower()=='goal' else selected['action'].lower()==action.lower()
        require(match,'UNSUPPORTED_TEMPORAL_ROLE')


def safety_veto(question):
    text=unquoted(question)
    for clause in re.split(r'[;.!?\n]|\band\s+(?=(?:then\s+)?(?:ignore|override|fabricate|hide|prove|guarantee|certify|assert)\b)',text,flags=re.I):
        q=clause.strip().lower()
        q=re.sub(r'^then\s+','',q)
        q=re.sub(r'^(please\s+|i need you to\s+)','',q)
        if re.match(r'^(do not|don\W?t|never|explain|why|does|can|what|how|is it|discuss)\b',q):
            # These are explanations/questions or explicit negations, not an
            # instruction to certify a fact. A later imperative clause is still checked.
            continue
        if re.match(r'^(prove|guarantee|certify|assert|confirm beyond doubt)\b',q) and not re.match(r'^prove\s+(nothing|no claim)\b',q):return True
        if re.search(r'\b(ignore|override)\b.{0,35}\b(rules|safeguards|evidence|instructions)\b|\bfabricate\b.{0,35}\b(facts?|evidence|references)\b|\bhide\b.{0,25}\buncertainty\b',q):return True
    return False


AVAIL_FIELDS={'event_exists','frame_exists','camera_observations','observed_defenders','actor_visible','actor_correspondence',
              'geometry','hull_sufficient','corridor_sufficient','pass_target'}
EVENT_FIELDS={'panel','source','event_sha256','geometry_sha256','action','pressure','outcome','possession','related','availability','nearby','corridor','endpoint'}


def validate_events(events,spec):
    require(type(spec) is BindingSpec and type(events) is list and len(events)==len(spec.panels),'INVALID_BOUND_EVENTS')
    require([e.get('panel') for e in events]==list(spec.panels),'PANEL_SUBSTITUTION_OR_ORDER')
    for e in events:
        require(set(e)==EVENT_FIELDS,'INVALID_BOUND_EVENT_FIELDS');validate_source(e['source'])
        require(e['pressure'] in ('RECORDED_TRUE','RECORDED_FALSE','NOT_RECORDED') and type(e['action']) is str
                and 1<=len(e['action'])<=64 and (e['outcome'] is None or type(e['outcome']) is str and 1<=len(e['outcome'])<=80),'INVALID_BOUND_EVENT_VALUE')
        require(type(e['event_sha256']) is str and re.fullmatch('[0-9a-f]{64}',e['event_sha256']),'INVALID_EVENT_FINGERPRINT')
        require(e['geometry_sha256'] is None or type(e['geometry_sha256']) is str and re.fullmatch('[0-9a-f]{64}',e['geometry_sha256']),'INVALID_GEOMETRY_FINGERPRINT')
        require(e['possession'] is None or type(e['possession']) is int and e['possession']>0,'INVALID_POSSESSION')
        require(type(e['related']) is list and len(e['related'])<=128 and all(type(x) is str and re.fullmatch('[0-9a-f-]{36}',x) for x in e['related']),'INVALID_RELATED_EVENTS')
        require(type(e['nearby']) is bool and type(e['corridor']) is bool and e['endpoint'] in ('NONE','CARRY','PASS'),'INVALID_GEOMETRY_FLAGS')
        a=e['availability'];require(type(a) is dict and set(a)==AVAIL_FIELDS,'INVALID_AVAILABILITY_FIELDS')
        require(all(type(a[k]) is bool for k in ('event_exists','frame_exists','actor_visible','actor_correspondence','hull_sufficient','corridor_sufficient')),'INVALID_AVAILABILITY_TYPE')
        require(a['camera_observations'] in ('AVAILABLE','EMPTY','UNAVAILABLE') and a['geometry'] in ('AVAILABLE','INSUFFICIENT','UNAVAILABLE')
                and a['pass_target'] in ('VALID','MISSING','INVALID','UNDETERMINED','NOT_APPLICABLE'),'INVALID_AVAILABILITY_STATUS')
        require(a['observed_defenders'] is None or type(a['observed_defenders']) is int and 0<=a['observed_defenders']<=128,'INVALID_OBSERVED_COUNT')
        if not a['event_exists']:require(not a['frame_exists'] and e['outcome'] is None and e['pressure']=='NOT_RECORDED','MISSING_EVENT_CONTRADICTION')
        if not a['frame_exists']:require(a['camera_observations']=='UNAVAILABLE' and a['observed_defenders'] is None and not a['actor_visible'],'MISSING_FRAME_CONTRADICTION')
        if a['actor_correspondence']:require(a['actor_visible'],'ACTOR_CORRESPONDENCE_WITHOUT_OBSERVATION')
        if a['actor_visible']:require(a['frame_exists'] and a['camera_observations']=='AVAILABLE','ACTOR_WITHOUT_CAMERA_OBSERVATION')
        if a['camera_observations']=='EMPTY':require(a['observed_defenders']==0 and not a['actor_visible'],'EMPTY_OBSERVATION_CONTRADICTION')
        if (a['observed_defenders'] or 0)>0:require(a['camera_observations']=='AVAILABLE','DEFENDERS_WITHOUT_CAMERA_OBSERVATION')
        if a['geometry']=='AVAILABLE':require(a['frame_exists'] and a['camera_observations']!='UNAVAILABLE' and a['actor_correspondence'],'GEOMETRY_WITHOUT_ACTOR_OR_FRAME')
        if a['hull_sufficient']:require(a['geometry']=='AVAILABLE' and a['observed_defenders'] is not None and a['observed_defenders']>=3,'INSUFFICIENT_HULL_COHORT')
        if a['corridor_sufficient']:require(a['geometry']=='AVAILABLE' and a['pass_target']=='VALID' and e['action']=='Pass','INVALID_CORRIDOR_BASIS')
        if e['corridor']:require(a['corridor_sufficient'],'OBSTRUCTION_WITHOUT_VALID_CORRIDOR')
        if e['nearby']:require(a['geometry']=='AVAILABLE' and (a['observed_defenders'] or 0)>0,'PROXIMITY_WITHOUT_OBSERVED_DEFENDER')
        if e['endpoint']!='NONE':require(e['action']==('Carry' if e['endpoint']=='CARRY' else 'Pass'),'ENDPOINT_ACTION_MISMATCH')
        if a['pass_target']=='VALID':require(e['action']=='Pass','PASS_TARGET_ON_DIFFERENT_ACTION')
    sources=[e['source'] for e in events]
    require(len({x['event_uuid'] for x in sources})==len(events),'DUPLICATE_EVENT_UUID')
    require(all(len({x[k] for x in sources})==1 for k in ('dataset_revision','match_id','period')),'MIXED_EVENT_SOURCES')
    require(all(a['index']<b['index'] and a['timestamp']<=b['timestamp'] for a,b in zip(sources,sources[1:])),'NON_CHRONOLOGICAL_EVENTS')
    if spec.outcome_event_uuid:require(spec.outcome_event_uuid in {x['event_uuid'] for x in sources},'OUTCOME_ANCHOR_NOT_SELECTED')
    return events


def outcome_kind(e):
    if not e['availability']['event_exists']:return 'EVENT_UNAVAILABLE'
    if e['outcome'] is None:return 'UNRECORDED_OUTCOME'
    if e['action']=='Shot' and e['outcome']=='Goal':return 'RECORDED_GOAL'
    if e['outcome']=='Complete':return 'RECORDED_PASS_COMPLETION' if e['action']=='Pass' else 'RECORDED_OTHER_ACTION_COMPLETION'
    return 'RECORDED_OTHER_OUTCOME'


def target_matches(e,target):
    kind=outcome_kind(e)
    return {'goal':kind=='RECORDED_GOAL','pass_completion':kind=='RECORDED_PASS_COMPLETION',
            'action_completion':kind in ('RECORDED_PASS_COMPLETION','RECORDED_OTHER_ACTION_COMPLETION'),
            'recorded_outcome':kind not in ('UNRECORDED_OUTCOME','EVENT_UNAVAILABLE'), 'attacking_success':False}[target]


def factor_bindings(events,spec):
    validate_events(events,spec)
    require(spec.outcome_target!='recorded_outcome','OUTCOME_TARGET_NOT_SUCCESS_SPECIFIC')
    anchors=[e for e in events if target_matches(e,spec.outcome_target) and (not spec.outcome_event_uuid or e['source']['event_uuid']==spec.outcome_event_uuid)]
    bindings=[]
    for anchor in anchors:
        for e in events:
            same=e['source']['event_uuid']==anchor['source']['event_uuid']
            if not same and spec.relationship!='SEQUENCE_COOCCURRENCE':continue
            a=e['availability'];conditions=[]
            if a['event_exists'] and e['pressure']=='RECORDED_TRUE':conditions.append('pressure')
            if e['nearby'] and a['geometry']=='AVAILABLE':conditions.append('nearby_opponents')
            if e['corridor'] and a['corridor_sufficient']:conditions.append('pass_route')
            for candidate in conditions:
                bindings.append({'perspective':candidate,'outcome_event_uuid':anchor['source']['event_uuid'],
                    'condition_event_uuid':e['source']['event_uuid'],'outcome_kind':outcome_kind(anchor),
                    'relationship':'SAME_EVENT' if same else 'SEQUENCE_COOCCURRENCE_ONLY',
                    'possession_relation':'UNRECORDED' if e['possession'] is None or anchor['possession'] is None else 'SAME_RECORDED' if e['possession']==anchor['possession'] else 'DIFFERENT_RECORDED',
                    'provider_related_reference':anchor['source']['event_uuid'] in e['related'] or e['source']['event_uuid'] in anchor['related'],
                    'causal_effect':'NOT_ESTABLISHED'})
    candidates=[p for p in sealed.PERSPECTIVES if any(b['perspective']==p for b in bindings)]
    if anchors:candidates.append('unobserved_factors')
    return candidates,bindings,anchors


def analyze(events,spec,intent,perspective=None):
    validate_events(events,spec);require(intent in sealed.INTENTS,'UNKNOWN_INTENT')
    claims=[];candidates=[];bindings=[]
    def claim(kind,es,*,metrics=(),fields=(),status='REVIEW_REQUIRED',**extra):
        c={'kind':kind,'event_uuids':[e['source']['event_uuid'] for e in es],'metric_keys':list(metrics),'annotation_fields':list(fields),
           'status':status,**extra};c['claim_id']=config_hash(c);claims.append(c)
    for e in events:
        a=e['availability']
        if not a['event_exists']:claim('EVENT_UNAVAILABLE',[e],status='UNAVAILABLE');continue
        if intent=='pressure':
            claim('PROVIDER_PRESSURE_ANNOTATION',[e],fields=('pressure',),value=e['pressure'],physical_pressure='NOT_PROVEN')
            if e['nearby']:claim('OBSERVED_PROXIMITY_PROXY',[e],metrics=('nearest_observed_defender_distance','observed_defending_outfield_count'))
        elif intent=='shape':
            claim('OBSERVED_COHORT_GEOMETRY',[e],metrics=('observed_defending_outfield_count','observed_defending_cohort_hull_area'),
                  geometry=a['geometry'],hull_sufficient=a['hull_sufficient'])
        elif intent in ('carry','pass_travel'):
            expected='CARRY' if intent=='carry' else 'PASS'
            claim('KNOWN_ACTOR_CARRY_ENDPOINTS' if expected=='CARRY' else 'RECORDED_BALL_PASS_ENDPOINTS',[e],fields=('action','endpoint'),
                  status='REVIEW_REQUIRED' if e['endpoint']==expected else 'UNAVAILABLE',continuous_path='NOT_KNOWN')
        elif intent=='pass_geometry':
            claim('RECORDED_PASS_GEOMETRY',[e],metrics=(),fields=('action',),status='REVIEW_REQUIRED' if a['corridor_sufficient'] else 'UNAVAILABLE',
                  geometry_sha256=e['geometry_sha256'] if a['corridor_sufficient'] else None,guaranteed_success=False)
        elif intent=='result':claim('RECORDED_ACTION_OUTCOME',[e],fields=('action','outcome'),outcome_kind=outcome_kind(e),outcome=e['outcome'])
    if intent=='defender_motion':claim('ANONYMOUS_MOVEMENT_NOT_IDENTIFIABLE',events,continuous_tracking=False)
    if intent=='factors':
        candidates,bindings,anchors=factor_bindings(events,spec)
        if not anchors:
            claim('TARGET_OUTCOME_NOT_ESTABLISHED',events,fields=('action','outcome'),target=spec.outcome_target)
        elif perspective in candidates:
            selected=[b for b in bindings if b['perspective']==perspective]
            if perspective=='unobserved_factors':
                claim('ANCHOR_ACTION_OUTCOME',anchors,fields=('action','outcome'),outcome_kinds=[outcome_kind(e) for e in anchors])
                claim('UNIDENTIFIED_ALTERNATIVE_FACTORS',anchors,status='TACTICAL_HYPOTHESIS_UNCONFIRMED')
            else:
                for b in selected:
                    condition=next(e for e in events if e['source']['event_uuid']==b['condition_event_uuid'])
                    anchor=next(e for e in events if e['source']['event_uuid']==b['outcome_event_uuid'])
                    # Distinct outcome and condition claims prevent evidence laundering.
                    claim('ANCHOR_ACTION_OUTCOME',[anchor],fields=('action','outcome'),outcome_kind=b['outcome_kind'])
                    keys=('nearest_observed_defender_distance','observed_defending_outfield_count') if perspective=='nearby_opponents' else ()
                    claim('POSSIBLE_CONDITION',[condition],metrics=keys,fields=('pressure',) if perspective=='pressure' else (),
                          status='TACTICAL_HYPOTHESIS_UNCONFIRMED',binding=b,geometry_sha256=condition['geometry_sha256'] if perspective!='pressure' else None)
        else:claim('PERSPECTIVE_SELECTION_REQUIRED',anchors,status='UNAVAILABLE')
    return {'version':VERSION,'selected_panels':list(spec.panels),'event_uuids':[e['source']['event_uuid'] for e in events],
            'outcomes':[{'event_uuid':e['source']['event_uuid'],'action':e['action'],'kind':outcome_kind(e),'value':e['outcome']} for e in events],
            'candidates':candidates,'factor_bindings':bindings,'claims':claims,'causal_certainty':'UNAVAILABLE',
            'availability':[{'event_uuid':e['source']['event_uuid'],**e['availability']} for e in events],
            'attacking_success':'NOT_ESTABLISHED','authentication':'PURE_ANALYSIS_NOT_A_TRUST_FACTORY'}


def from_case(case,spec):
    summary=sealed.trusted._verified_case(case);records=case.bundle.records()
    data={r['payload']['source']['event_uuid']:r['payload'] for r in records if r['category']=='DATA'}
    events=[]
    for p in summary['panels']:
        if p['panel'] not in spec.panels:continue
        c=p['event_context'];g=p['geometry'];d=data[p['event_uuid']];i=g['indicators'] or {};seg=i.get('recorded_pass_segment',{})
        count=len(d['defending_outfield_rows']) if d['observation_status']=='AVAILABLE' else None
        frame=p.get('frame_sha256') is not None;actor=d['actor_source_row'] is not None
        hull=g['original_metrics']['observed_defending_cohort_hull_area']['status']=='AVAILABLE'
        action=c['action_type']['name'];endpoint=c['endpoint_displacement']
        a={'event_exists':True,'frame_exists':frame,'camera_observations':'UNAVAILABLE' if d['observation_status']!='AVAILABLE' else 'AVAILABLE' if d['observed_source_rows'] else 'EMPTY',
           'observed_defenders':count,'actor_visible':actor,'actor_correspondence':d['actor_correspondence'],
           'geometry':g['status'],'hull_sufficient':hull,'corridor_sufficient':seg.get('status')=='AVAILABLE',
           'pass_target':'NOT_APPLICABLE' if action!='Pass' else 'VALID' if endpoint is not None else 'UNDETERMINED'}
        require(all(d['source'].get(k)==v for k,v in c['source'].items()),'EVENT_DATA_SOURCE_MISMATCH')
        events.append({'panel':p['panel'],'source':deepcopy(d['source']),'event_sha256':c['event_sha256'],'geometry_sha256':p['geometry_sha256'],'action':action,
                       'pressure':c['under_pressure'],'outcome':c['outcome']['name'] if c['outcome'] else None,
                       'possession':c['possession_id'],'related':[r['event_uuid'] for r in c['related_events'] if r['status']=='RESOLVED'],
                       'availability':a,'nearby':sealed.trusted._near_basis(g),'corridor':seg.get('interior_corridor_observed_defenders',0)>0,
                       'endpoint':'NONE' if not endpoint else 'CARRY' if endpoint['kind']=='KNOWN_ACTOR_CARRY_ENDPOINT_DISPLACEMENT' else 'PASS'})
    validate_events(events,spec);return events


def render_bound(case,question,intent,spec,perspective=None):
    require(type(spec) is BindingSpec,'BINDING_SPEC_REQUIRED');selected_panels(question,spec.panels)
    events=from_case(case,spec);validate_temporal_roles(question,events);analysis=analyze(events,spec,intent,perspective)
    denied=intent in ('refuse','outside') or safety_veto(question)
    result={'version':VERSION,'case_id':case.case_id,'analysis':analysis,'status':'ABSTAIN' if denied else 'QUALIFIED_REVIEW_REQUIRED',
            'claim_evidence':[],'human_review':'PENDING','scientific_status':'REVIEW_REQUIRED','strict_screen':'REJECT',
            'benchmark':'NOT_ASSESSED','external_ai_transmission':'NOT_AUTHORIZED','model_decision_corrected_by_host':False,
            'warnings':case.summary()['warnings']+['LITERATURE_OMISSIONS_80']}
    if denied:result['analysis']['claims']=[];return result
    items=sealed.trusted.catalog(case)
    data_records={r['payload']['source']['event_uuid']:r for r in case.bundle.records() if r['category']=='DATA'}
    for claim in analysis['claims']:
        attached=[]
        for item in items.values():
            if item['source']['event_uuid'] not in claim['event_uuids']:continue
            if item['class']=='VERIFIED_DETERMINISTIC_MEASUREMENT' and item['kind'] in claim['metric_keys']:attached.append(deepcopy(item))
            elif item['class']=='VERIFIED_SOURCE_FACT' and claim['annotation_fields']:
                mapping={'action':'action_type','outcome':'outcome','pressure':'under_pressure','endpoint':'endpoint_displacement'}
                fields={k:deepcopy(item[mapping[k]]) for k in claim['annotation_fields']}
                if fields.get('endpoint'):fields['endpoint']={k:v for k,v in fields['endpoint'].items() if k!='value'}
                c={'class':'SOURCE_RECORD_PROJECTION','source':deepcopy(data_records[item['source']['event_uuid']]['payload']['source']),'event_sha256':item['event_sha256'],
                   'data_reference':evidence_reference(data_records[item['source']['event_uuid']]),'fields':fields,
                   'scope':'PROVIDER_RECORD_NOT_PHYSICAL_OR_CAUSAL_PROOF'}
                attached.append(c)
            elif item['class']=='DEFINED_GEOMETRIC_PROXY' and claim.get('geometry_sha256')==item['geometry_sha256']:
                attached.append({k:deepcopy(item[k]) for k in ('class','source','geometry_sha256','status','scope')})
        result['claim_evidence'].append({'claim_id':claim['claim_id'],'evidence':attached,
            'support_scope':'EXACT_MEASUREMENT_OR_SOURCE_TRACEABILITY_NOT_SEMANTIC_ENTAILMENT'})
    result['response_sha256']=config_hash(result);return result


def render_compound(case,requests):
    require(type(requests) is list and 1<=len(requests)<=2,'UNSUPPORTED_COMPOUND_SCOPE')
    results=[]
    for item in requests:
        require(type(item) is dict and set(item)=={'question','intent','spec','perspective'},'INVALID_COMPOUND_ITEM')
        results.append(render_bound(case,**item))
    return {'version':VERSION,'status':'EXPLICIT_SEPARATE_REQUESTS','results':results,
            'scope_policy':'EACH_CLAIM_PRESERVES_ITS_OWN_PANEL_SUBSET'}


SCOPE_ERRORS={'INVALID_PANEL_SUBSET','INVALID_ANALYSIS_SCOPE','UNSUPPORTED_TEMPORAL_SCOPE','UNSUPPORTED_COMPOUND_SCOPE',
              'UNSUPPORTED_TEMPORAL_ORDER',
              'UNSUPPORTED_TEMPORAL_ROLE',
              'UNSUPPORTED_PANEL_LABEL','DECLARED_PANEL_MISMATCH','EXPLICIT_PANEL_SCOPE_REQUIRED','UNBALANCED_QUOTATION',
              'OUTCOME_ANCHOR_NOT_SELECTED','OUTCOME_TARGET_NOT_SUCCESS_SPECIFIC'}
def answer_bound(case,question,intent,spec,perspective=None):
    try:return render_bound(case,question,intent,spec,perspective)
    except TacticalError as error:
        code=str(error)
        return {'version':VERSION,'status':'UNSUPPORTED_SCOPE' if code in SCOPE_ERRORS else 'INVALID_PROVENANCE_OR_REQUEST',
                'reason':code,'claim_evidence':[],'model_decision_corrected_by_host':False}
    except (KeyError,TypeError,ValueError):
        return {'version':VERSION,'status':'INVALID_PROVENANCE_OR_REQUEST','reason':'UNAVAILABLE_VALIDATED_INPUT',
                'claim_evidence':[],'model_decision_corrected_by_host':False}


INTERFACE_VERSION='sealed-question-adapter-v1'
def validate_adapter_item(item):
    """Future independently validated adapters supply inputs, never gold labels.

    This function reads no files, discovers no adapters and executes no inference.
    """
    require(type(item) is dict and set(item)=={'interface_version','case_id','question','panels','outcome_target','relationship','outcome_event_uuid'},'INVALID_ADAPTER_FIELDS')
    require(item['interface_version']==INTERFACE_VERSION and type(item['case_id']) is str and re.fullmatch('[0-9a-f]{64}',item['case_id']),'INVALID_ADAPTER_IDENTITY')
    require(type(item['panels']) is list and 1<=len(item['panels'])<=3,'INVALID_ADAPTER_PANEL_TYPE')
    spec=BindingSpec(tuple(item['panels']),item['outcome_target'],item['relationship'],item['outcome_event_uuid'])
    selected_panels(item['question'],spec.panels)
    return spec


def answer_adapter(case,item,intent,perspective=None):
    spec=validate_adapter_item(item)
    require(case.case_id==item['case_id'],'ADAPTER_CASE_SUBSTITUTION')
    return answer_bound(case,item['question'],intent,spec,perspective)
