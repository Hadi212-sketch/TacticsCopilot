"""Authenticated experimental export. No hidden evaluation data or inference."""
from collections import Counter
import json
from pathlib import Path

from tacticscopilot.ai import experimental_specialization as e
from tacticscopilot.ai import training_message_contract as fmt
from tacticscopilot.ai.document_extraction import config_hash

ROOT = Path(__file__).resolve().parents[1]
AREA = ROOT/'.local_corpus/ministral_experimental'


def prepare():
    rows, dispositions, provenance = e.curate(ROOT)
    train = [e.experimental_pair(row, stage) for row in rows if row['partition']=='train'
             for stage in ('intent', 'perspective', 'answer_type')]
    train = [p for p in train if p is not None]
    assert 1 <= len(train) <= 106
    evaluation = []
    for row in rows:
        if row['partition'] not in ('development','provisional_test'): continue
        evaluation.append({'id':row['example_id'], 'input':{k:row['example'][k] for k in ('question','panels','evidence')},
            'candidates':row['candidates'], 'runtime_target':row['runtime_target'], 'partition':row['partition'],
            'case_family':row['source_case_family'], 'authority':e.AUTHORITY,
            'corrected_sha256':row['corrected_sha256'], 'human_verified':False})
    for source_id in ('SPEC-04-0','SPEC-05-0'):
        row = next(x for x in rows if x['example_id']==source_id)
        evaluation.append({'id':'DIAGNOSTIC-'+source_id, 'input':{k:row['example'][k] for k in ('question','panels','evidence')},
            'candidates':row['candidates'], 'runtime_target':row['runtime_target'],
            'partition':'exposed_training_diagnostic', 'case_family':row['source_case_family'],
            'authority':e.AUTHORITY, 'corrected_sha256':row['corrected_sha256'], 'human_verified':False})
    first = {}
    for row in rows:
        if row['partition']=='development': first.setdefault(row['source_case_family'],row)
    validation = [e.experimental_pair(row,s) for row in first.values() for s in ('intent','answer_type')]
    result = {'version':e.VERSION, 'authority':e.AUTHORITY, 'baseline':e.BASELINE,
        'training_pairs':train, 'evaluation_cases':evaluation, 'validation_pairs':validation,
        'dispositions':dispositions, 'provenance':provenance, 'prompt_id':fmt.PROMPT_ID,'schema_id':fmt.SCHEMA_ID,
        'human_approvals':0, 'original_label_states_unchanged':True,
        'independent_64_accessed':False,'original_blind_24_accessed':False}
    result['dataset_id']=config_hash(result)
    path=AREA/'experimental_dataset.json'
    with path.open('x',encoding='utf-8',newline='\n')as f:json.dump(result,f,indent=2,ensure_ascii=False);f.write('\n')
    print(json.dumps({'dataset_id':result['dataset_id'],'training_pairs':len(train),
        'training_stage_counts':dict(Counter(p['stage']for p in train)),
        'evaluation_cases':dict(Counter(p['partition']for p in evaluation)), 'validation_pairs':len(validation)}))
    return result


if __name__=='__main__':prepare()
