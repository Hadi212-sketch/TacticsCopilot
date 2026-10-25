"""Gold-free external classification transport, not an evaluator or trainer.

The separate owner of an evaluation set constructs requests and scores replies.
Neither this interface nor the training agent needs its privileged answer key.
"""
import math
from . import experimental_predictions as predictions

AUTHORITY = predictions.AUTHORITY
FACT_FIELDS = {'id','panel','kind','value','unit','availability','limitation'}


def validate_request(request):
    messages=predictions.validate_external_request(request)
    view=request['input']
    if type(view['question'])is not str or not 1<=len(view['question'])<=1000:
        raise ValueError('INVALID_GOLD_FREE_QUESTION')
    panels=view['panels']
    if type(panels)is not list or not panels or len(panels)>3 or panels!=sorted(set(panels))or not set(panels)<={'T0','T1','T2'}:
        raise ValueError('INVALID_GOLD_FREE_SCOPE')
    facts=view['evidence']
    if type(facts)is not list or len(facts)>20:raise ValueError('INVALID_GOLD_FREE_EVIDENCE')
    for f in facts:
        if type(f)is not dict or set(f)!=FACT_FIELDS or f['panel']not in panels:
            raise ValueError('UNKNOWN_OR_PRIVILEGED_EVIDENCE_FIELDS')
        if type(f['value'])not in (str,int,float,bool,type(None))or isinstance(f['value'],str)and len(f['value'])>400:
            raise ValueError('NONSCALAR_OR_SOURCE_BEARING_INPUT')
        if type(f['value'])is float and not math.isfinite(f['value']):raise ValueError('NONFINITE_EXTERNAL_VALUE')
    return messages


def predict_only(request,arm,predictor):
    if arm not in ('base','adapter'):raise ValueError('UNKNOWN_FROZEN_ARM')
    messages=validate_request(request)
    raw=predictor(messages,arm)
    try:
        prediction=predictions.parse(raw,request['stage'],request['input'].get('eligible_perspectives'))
        status='STRUCTURED_PREDICTION_NOT_SCIENTIFIC_VERIFICATION'
    except ValueError:
        prediction=None;status='INVALID_MODEL_OUTPUT_NO_RETRY'
    return {'id':request['id'],'stage':request['stage'],'arm':arm,'prediction':prediction,'status':status,
            'authority':AUTHORITY,'gold_accessed':False,'scored':False,'human_verified':False,
            'production_authorized':False}
