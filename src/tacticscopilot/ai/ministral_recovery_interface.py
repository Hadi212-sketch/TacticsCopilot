"""Gold-free decision transport. Input validity never creates source authority.

The application host must use its original football/literature authentication
and numerical verifier. This component cannot authorize a factual publication.
"""
import math
import re
import json
from . import ministral_recovery as controller

FIELDS={'id','question','panels','evidence','candidates'}
FACT_FIELDS={'id','panel','kind','value','unit','availability','limitation'}


def validate_request(request):
    if type(request)is not dict or set(request)!=FIELDS:
        raise ValueError('GOLD_OR_UNKNOWN_REQUEST_FIELDS')
    if type(request['id'])is not str or re.fullmatch('[A-Za-z0-9_-]{1,80}',request['id'])is None:
        raise ValueError('INVALID_REQUEST_ID')
    if type(request['question'])is not str or not 1<=len(request['question'])<=1000:
        raise ValueError('INVALID_QUESTION')
    panels=request['panels']
    if type(panels)is not list or not panels or panels!=sorted(set(panels))or not set(panels)<={'T0','T1','T2'}:
        raise ValueError('INVALID_EXPLICIT_PANEL_SCOPE')
    facts=request['evidence']
    if type(facts)is not list or len(facts)>20:raise ValueError('INVALID_SCALAR_EVIDENCE')
    ids=set();slots=set()
    for f in facts:
        if type(f)is not dict or set(f)!=FACT_FIELDS or f['panel']not in panels:raise ValueError('INVALID_SCOPED_FACT')
        if any(type(f[k])is not str or not 1<=len(f[k])<=300 for k in ('id','kind','limitation')):raise ValueError('INVALID_FACT_METADATA')
        if f['id']in ids or(f['panel'],f['kind'])in slots:raise ValueError('DUPLICATE_FACT')
        ids.add(f['id']);slots.add((f['panel'],f['kind']))
        if type(f['value'])not in (str,int,float,bool,type(None)):raise ValueError('ARRAYS_OR_NESTED_SOURCE_DATA_FORBIDDEN')
        if type(f['value'])is str and len(f['value'])>300:raise ValueError('EXCESSIVE_FACT_TEXT')
        if type(f['value'])is float and not math.isfinite(f['value']):raise ValueError('NONFINITE_VALUE')
        if f['unit']is not None and(type(f['unit'])is not str or len(f['unit'])>80):raise ValueError('INVALID_UNIT')
        if(f['value']is None)!=(f['availability']=='UNAVAILABLE')or f['availability']not in ('AVAILABLE','UNAVAILABLE'):
            raise ValueError('MISSING_IS_NOT_ZERO_OR_FALSE')
    choices=request['candidates']
    if type(choices)is not list or len(set(choices))!=len(choices)or not set(choices)<=set(controller.ALLOWED['perspective']):
        raise ValueError('UNKNOWN_PERSPECTIVE_CATALOG')
    return request


def decide(request,predictor):
    """Predictor receives no gold; wrong model choices are returned unchanged."""
    c=validate_request(request);predictions={}
    def call(stage):
        value=predictor(c,stage)
        if value is None:return None
        try:return controller.parse(json.dumps(value),stage,c['candidates']if stage=='perspective'else None)
        except (ValueError,TypeError):return None
    for stage in ('intent','answer_type'):
        predictions[stage]=call(stage)
    if predictions['intent']and predictions['intent'].get('intent')=='factors'and len(c['candidates'])>=2:
        predictions['perspective']=call('perspective')
    return {'id':c['id'],'predictions':predictions,'semantic_or_numeric_facts_verified':False,
        'scope_authority':'EXPLICIT_CALLER_SELECTION_NO_MODEL_SCOPE_CREDIT',
        'source_authentication':'REQUIRED_FROM_ORIGINAL_TRUSTED_HOST_OUTSIDE_THIS_TRANSPORT',
        'status':'EXPERIMENTAL_MODEL_DECISIONS_NOT_PUBLICATION_AUTHORITY',
        'human_review':'PENDING','production_authorized':False,'gold_accessed':False}
