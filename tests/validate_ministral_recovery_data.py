"""Existing data contracts plus nullable-possession compatibility, offline only."""
import json
from pathlib import Path
from tacticscopilot.ai import specialization_data as d, experimental_specialization as e
from tacticscopilot.ai import ministral_recovery as m, experimental_predictions as score

ROOT=Path(__file__).resolve().parents[1]
AREA=ROOT/'.local_corpus/ministral_recovery'


def validate_case(c):
    # The old frozen toy diagnostic compares numeric possession IDs directly.
    # Do not pass None into that numeric comparison or change historical code.
    # Null stays in the actual evidence and yields unobserved-only eligibility.
    numeric_view={**c,'evidence':[f for f in c['evidence']if not
        (f['kind']in ('condition_possession','outcome_possession')and f['value']is None)]}
    assert not e.binding_diagnostics(numeric_view)['contradictions']
    mapped={'pressure':'pressure','shape':'shape','carry':'movement','pass_travel':'movement',
        'pass_geometry':'passing','defender_motion':'movement','result':'outcome','factors':'factor',
        'refuse':'unsupported','outside':'unsupported'}
    obj={'version':d.VERSION,'example_id':c['id'],'question':c['question'],'panels':c['panels'],
        'evidence':c['evidence'],'label_state':'REVIEW_REQUIRED','provenance':{
            'origin':'PROJECT_OWNED_SYNTHETIC','author':'AI_AUTHORED_STEP215','case_family':c['family'],
            'sequence_family':c['sequence_family'],'question_family':c['question_family'],
            'historically_exposed':False,'rights':'PROJECT_OWNED','external_ai_transmission':'NOT_AUTHORIZED','review_receipt':None},
        'target':{'intent':mapped[c['target']['intent']],'eligible_perspectives':c['candidates'],
            'selected_perspective':c['target']['perspective'],'answerable':c['target']['answer_type']!='REFUSE_UNSUPPORTED',
            'answer_type':c['target']['answer_type'],'permitted_fact_ids':[f['id']for f in c['evidence']],
            'mandatory_limitations':[m.LIMITS],'unavailable_evidence':[f['id']for f in c['evidence']if f['value']is None]}}
    d.validate_example(obj)
    return True


if __name__=='__main__':
    dataset=json.loads((AREA/'authored_dataset_v2.json').read_text())
    for case in dataset['cases']:validate_case(case)
    result={'dataset_id':dataset['dataset_id'],'validated_examples':len(dataset['cases']),
        'existing_data_and_binding_validators':'PASS','nullable_possession_compatibility':'MISSING_REMAINS_MISSING',
        'human_approvals':0,'authority':m.AUTHORITY}
    result['validation_id']=score.fingerprint(result)
    with (AREA/'data_validation.json').open('x',encoding='utf-8',newline='\n')as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps(result))
