"""Versioned, source-bound quantity proofs for project-owned schematics only.

Real football claims still require the original authenticated source registry.
This factory cannot brand caller-created data as StatsBomb or grant rights.
"""
from __future__ import annotations
from copy import deepcopy
import math
from .grounded_football import fingerprint

VERSION = 'schematic-quantity-proof-224-v1'
UNIT = 'synthetic_diagram_units'
FRAME = 'PROJECT_OWNED_SCHEMATIC_100X100'
OPERATIONS = ('nearest_actor', 'cohort_span_x', 'segment_clearance', 'count_defenders', 'endpoint_displacement')
_OWNER = object()


def point(value):
    return (isinstance(value, list) and len(value) == 2 and
            all(type(x) in (int, float) and math.isfinite(x) and 0 <= x <= 100 for x in value))


def _validate_endpoint_binding(source, *, strict=False):
    """Check the declared start against independent event/subject anchors.

    This is a synthetic-data integrity check, not authentication of a real
    football event or proof of continuous movement between two endpoints.
    Legacy fixtures without an explicit location remain usable, but the
    strict experimental registry requires that anchor and endpoint units.
    """
    endpoints = source.get('endpoints')
    if endpoints is None:
        return
    if not isinstance(endpoints, dict) or not point(endpoints.get('start')) or not point(endpoints.get('end')):
        raise ValueError('ACTION_ENDPOINTS')
    if endpoints.get('unit', UNIT) != UNIT or (strict and endpoints.get('unit') != UNIT):
        raise ValueError('ENDPOINT_UNIT')
    location = source.get('location')
    if strict and not point(location):
        raise ValueError('ENDPOINT_EVENT_LOCATION_REQUIRED')
    if location is not None and (not point(location) or endpoints['start'] != location):
        raise ValueError('ENDPOINT_EVENT_LOCATION_MISMATCH')
    entities = source['entities']
    if source.get('action') == 'Carry' and endpoints['start'] != entities[source['actor_id']]['position']:
        raise ValueError('CARRY_ACTOR_ENDPOINT_MISMATCH')
    balls = [entity for entity in entities.values() if entity.get('role') == 'ball']
    if len(balls) > 1:
        raise ValueError('MULTIPLE_SYNTHETIC_BALLS')
    if source.get('action') == 'Pass' and balls and endpoints['start'] != balls[0]['position']:
        raise ValueError('PASS_BALL_ENDPOINT_MISMATCH')


class SyntheticRegistry:
    def __init__(self, sources, token=None):
        if token is not _OWNER:
            raise ValueError('USE_PROJECT_OWNED_FACTORY_NOT_REAL_SOURCE_AUTHENTICATION')
        self._sources = deepcopy(sources)
        self.content_sha256 = fingerprint(sources)

    def source(self, event_uuid):
        if event_uuid not in self._sources:
            raise ValueError('SOURCE_EVENT_UNAVAILABLE')
        return deepcopy(self._sources[event_uuid])


def project_owned_registry(sources):
    if not isinstance(sources, dict) or not sources:
        raise ValueError('EMPTY_SYNTHETIC_REGISTRY')
    event_cores={}
    for key, source in sources.items():
        if source.get('origin') != 'PROJECT_OWNED_SYNTHETIC_NOT_STATSBOMB':
            raise ValueError('REAL_SOURCE_CANNOT_BE_AUTHENTICATED_HERE')
        if source.get('source_record_id',source.get('event_uuid')) != key or source.get('panel') not in ('T0', 'T1', 'T2'):
            raise ValueError('EVENT_SOURCE_IDENTITY')
        core={k:source.get(k)for k in('panel','action','outcome','pressure_annotation','endpoints','actor_id','location')}
        core['actor_position']=source.get('entities',{}).get(source.get('actor_id'),{}).get('position')
        previous=event_cores.setdefault(source['event_uuid'],core)
        if previous!=core:raise ValueError('CONFLICTING_RECORDED_EVENT_FACTS')
        if source.get('coordinate_frame') != FRAME or source.get('unit') != UNIT:
            raise ValueError('COORDINATE_FRAME_OR_UNITS')
        entities = source.get('entities', {})
        if source.get('actor_id') not in entities:
            raise ValueError('ACTOR_SOURCE_MISSING')
        if entities[source['actor_id']]['role'] != 'actor':
            raise ValueError('ACTOR_ROLE')
        for entity_id, entity in entities.items():
            if entity.get('event_uuid') != source['event_uuid'] or not point(entity.get('position')):
                raise ValueError('ENTITY_EVENT_OR_POSITION')
            if entity.get('role') not in ('actor', 'defender', 'attacker', 'ball'):
                raise ValueError('ENTITY_ROLE')
        cohort = source.get('cohort_ids')
        if not isinstance(cohort, list) or len(cohort) != len(set(cohort)):
            raise ValueError('COHORT')
        if set(cohort) != {k for k,v in entities.items() if v['role'] == 'defender' and v.get('source_observed') is True}:
            raise ValueError('COHORT_MEMBERSHIP')
        endpoints = source.get('endpoints')
        if endpoints is not None and (not point(endpoints.get('start')) or not point(endpoints.get('end'))):
            raise ValueError('ACTION_ENDPOINTS')
        if source.get('action') not in ('Pass', 'Carry', 'Shot', 'Ball Receipt'):
            raise ValueError('ACTION')
        _validate_endpoint_binding(source)
        if source.get('pressure_annotation')not in('TRUE','FALSE','NOT_RECORDED'):
            raise ValueError('EXPLICIT_ANNOTATION_STATE_REQUIRED')
        allowed={'Pass':(None,'Complete','Incomplete'),'Carry':(None,'Complete'),
                 'Shot':(None,'Goal','Saved'),'Ball Receipt':(None,'Complete')}
        if source.get('outcome')not in allowed[source['action']]:raise ValueError('ACTION_SPECIFIC_OUTCOME')
        if set(source.get('quantity_available', {})) != set(OPERATIONS):
            raise ValueError('QUANTITY_AVAILABILITY')
        if not all(type(v) is bool for v in source['quantity_available'].values()):
            raise ValueError('AVAILABILITY_NOT_BOOLEAN')
    return SyntheticRegistry(sources, _OWNER)


def strict_project_owned_registry(sources):
    """Require event-anchored endpoint evidence for new experimental data."""
    registry = project_owned_registry(sources)
    for source in sources.values():
        _validate_endpoint_binding(source, strict=True)
    return registry


def _calculate(source, operation):
    if not source['quantity_available'][operation]:
        return None, 'SOURCE_QUANTITY_UNAVAILABLE'
    actor = source['entities'][source['actor_id']]['position']
    defenders = [source['entities'][k]['position'] for k in source['cohort_ids']]
    if operation == 'count_defenders': return len(defenders), None
    if operation == 'nearest_actor':
        return (min(math.dist(actor,p) for p in defenders), None) if defenders else (None, 'EMPTY_OBSERVED_COHORT')
    if operation == 'cohort_span_x':
        return (max(p[0]for p in defenders)-min(p[0]for p in defenders), None) if defenders else (None, 'EMPTY_OBSERVED_COHORT')
    if operation == 'endpoint_displacement':
        end = source.get('endpoints')
        if source['action'] not in ('Pass', 'Carry') or not end: return None, 'ACTION_ENDPOINTS_UNAVAILABLE'
        return math.dist(end['start'], end['end']), None
    if operation == 'segment_clearance':
        end = source.get('endpoints')
        if source['action'] != 'Pass' or not end or end['start'] == end['end']: return None, 'VALID_PASS_SEGMENT_UNAVAILABLE'
        if not defenders:return None, 'EMPTY_OBSERVED_COHORT'
        a,b = end['start'],end['end'];dx,dy=b[0]-a[0],b[1]-a[1];den=dx*dx+dy*dy
        distances=[]
        for p in defenders:
            t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/den))
            distances.append(math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy))
        return min(distances), None
    raise ValueError('QUANTITY_OPERATION')


def make_proof(registry, event_uuid, operation, selected_scope):
    if type(registry) is not SyntheticRegistry or operation not in OPERATIONS:
        raise ValueError('TYPED_SYNTHETIC_REGISTRY_REQUIRED')
    if list(selected_scope)!=sorted(set(selected_scope),key=('T0','T1','T2').index):raise ValueError('CHRONOLOGICAL_SCOPE')
    source_record_id=event_uuid
    source = registry.source(source_record_id)
    event_uuid=source['event_uuid']
    if source['panel'] not in selected_scope:
        raise ValueError('EVENT_OUTSIDE_SELECTED_SCOPE')
    value,reason = _calculate(source,operation)
    ids = [source['actor_id']] + source['cohort_ids']
    proof = {'version':VERSION,'event_uuid':event_uuid,'source_record_id':source_record_id,
        'observation_id':source.get('observation_id',source_record_id),'panel':source['panel'],'selected_scope':list(selected_scope),
        'operation':operation,'actor_id':source['actor_id'],'cohort_ids':list(source['cohort_ids']),
        'coordinate_frame':source['coordinate_frame'],'unit':'visible_source_entities'if operation=='count_defenders'else source['unit'],
        'source_kind':'PROJECT_OWNED_SYNTHETIC_NOT_STATSBOMB','source_evidence_sha256':fingerprint(source),
        'source_position_refs':[{ 'entity_id':i,'event_uuid':event_uuid,'position_sha256':fingerprint(source['entities'][i]['position'])}for i in ids],
        'endpoint_subject':'ball'if source['action']=='Pass'else'actor'if source['action']=='Carry'else'not_applicable',
        'availability':'UNAVAILABLE'if reason else'AVAILABLE','value':value,'missing_reason':reason,
        'uncertainty':'Camera-observed/project-owned source cohort only; not physical pressure, tracking or causal proof.'}
    return dict(proof,proof_id=fingerprint(proof))


def verify_proof(proof, registry, selected_scope):
    """Reconstruct from bound source entities with an independent math library."""
    from shapely.geometry import Point, LineString
    errors=[]
    if type(registry) is not SyntheticRegistry or not isinstance(proof,dict):
        return {'valid':False,'errors':['AUTHENTICATED_SYNTHETIC_REGISTRY_REQUIRED']}
    try:
        source=registry.source(proof['source_record_id']);operation=proof['operation']
        if list(selected_scope)!=sorted(set(selected_scope),key=('T0','T1','T2').index):errors.append('CHRONOLOGICAL_SCOPE')
        expected_fields={'version','event_uuid','source_record_id','observation_id','panel','selected_scope','operation','actor_id','cohort_ids','coordinate_frame','unit',
            'source_kind','source_evidence_sha256','source_position_refs','endpoint_subject','availability','value','missing_reason','uncertainty','proof_id'}
        if set(proof)!=expected_fields:errors.append('PROOF_FIELDS')
        if operation not in OPERATIONS:raise ValueError('OPERATION')
        if proof.get('proof_id')!=fingerprint({k:v for k,v in proof.items()if k!='proof_id'}):errors.append('PROOF_MUTATED')
        for key,expected in [('version',VERSION),('event_uuid',source['event_uuid']),('observation_id',source.get('observation_id',proof['source_record_id'])),('panel',source['panel']),('actor_id',source['actor_id']),
            ('cohort_ids',source['cohort_ids']),('selected_scope',list(selected_scope)),('coordinate_frame',FRAME),
            ('unit','visible_source_entities'if operation=='count_defenders'else UNIT),
            ('source_kind','PROJECT_OWNED_SYNTHETIC_NOT_STATSBOMB'),('source_evidence_sha256',fingerprint(source))]:
            if proof.get(key)!=expected:errors.append('BINDING_'+key.upper())
        if source['panel'] not in selected_scope:errors.append('EVENT_OUTSIDE_SCOPE')
        ids=[source['actor_id']]+source['cohort_ids']
        refs=[{'entity_id':i,'event_uuid':source['event_uuid'],'position_sha256':fingerprint(source['entities'][i]['position'])}for i in ids]
        if proof.get('source_position_refs')!=refs:errors.append('UNRELATED_OR_UNAUTHENTICATED_POSITIONS')
        subject='ball'if source['action']=='Pass'else'actor'if source['action']=='Carry'else'not_applicable'
        if proof.get('endpoint_subject')!=subject:errors.append('ACTION_SUBJECT_BINDING')
        a=Point(source['entities'][source['actor_id']]['position'])
        ds=[Point(source['entities'][i]['position'])for i in source['cohort_ids']]
        end=source.get('endpoints');value=None;reason=None
        if not source['quantity_available'][operation]:reason='SOURCE_QUANTITY_UNAVAILABLE'
        elif operation=='count_defenders':value=len(ds)
        elif operation in('nearest_actor','cohort_span_x'):
            if not ds:reason='EMPTY_OBSERVED_COHORT'
            elif operation=='nearest_actor':value=min(a.distance(d)for d in ds)
            else:value=max(p.x for p in ds)-min(p.x for p in ds)
        elif operation=='endpoint_displacement':
            if source['action']not in('Pass','Carry')or not end:reason='ACTION_ENDPOINTS_UNAVAILABLE'
            else:value=Point(end['start']).distance(Point(end['end']))
        elif operation=='segment_clearance':
            if source['action']!='Pass'or not end or end['start']==end['end']:reason='VALID_PASS_SEGMENT_UNAVAILABLE'
            elif not ds:reason='EMPTY_OBSERVED_COHORT'
            else:value=min(LineString([end['start'],end['end']]).distance(d)for d in ds)
        if proof.get('availability')!=('UNAVAILABLE'if reason else'AVAILABLE')or proof.get('missing_reason')!=reason:errors.append('MISSING_DATA_SEMANTICS')
        actual=proof.get('value')
        if value is None:
            if actual is not None:errors.append('NULL_TO_ZERO_OR_INVENTED_VALUE')
        elif type(actual)not in(int,float)or not math.isfinite(actual)or abs(actual-value)>1e-9:
            errors.append('VALUE_NOT_DERIVED_FROM_BOUND_SOURCE')
        elif operation=='count_defenders'and type(actual)is not int:errors.append('COUNT_NOT_INTEGER')
    except (KeyError,TypeError,ValueError,IndexError):errors.append('INVALID_PROOF_OR_SOURCE')
    return {'valid':not errors,'errors':sorted(set(errors)),'authority':'SYNTHETIC_SOURCE_ONLY_NOT_STATSBOMB',
            'publication_authorized':False,'human_review':'PENDING'}
