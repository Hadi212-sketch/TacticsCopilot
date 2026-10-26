"""One bounded independent-AI adjudication after the collapsed first review.

Frozen installed Qwen is an auditor only, never a training/model candidate.
No human approvals, historical edits or protected evaluation access.
"""
from copy import deepcopy
import json
from pathlib import Path
import time

from tacticscopilot.ai import elite_runtime as rt, ministral_recovery as m, experimental_predictions as score
import run_ministral_recovery as study

ROOT=study.ROOT;AREA=study.AREA
SCHEMA={'type':'object','additionalProperties':False,'required':['decision','reason'],
 'properties':{'decision':{'type':'string','enum':['AGREE','CONFLICT','AMBIGUOUS']},
 'reason':{'type':'string','enum':['SUPPORTED','WRONG_INTENT','WRONG_RESPONSE_CLASS','WRONG_PERSPECTIVE','AMBIGUOUS_QUESTION','MISSING_EVIDENCE']}}}
PROMPT=('Independently adjudicate a proposed synthetic football training target. This is AI review, never human approval. '
 'Read the full definitions below. Decide AGREE/SUPPORTED only when the proposed question intent, response class and perspective fit. '
 'A missing fact can correctly support a limitation answer. Null differs from false and zero. Same-possession context is not causation; '
 'different/unknown possession disallows contribution. Source Carry endpoints move actor; Pass endpoints move ball. '
 'Quoted/negated demands often ask for a useful limitation explanation rather than demanding certainty. '
 'Selected perspective may be null when no factor selection is requested. Multiple eligible candidates are not all relevant. '
 'Return only the decision and categorical reason.\n'+json.dumps(m.PROMPTS,sort_keys=True))


class Bridge:
    def __init__(self,plan):self.plan=plan
    def reserve(self,candidate,phase,trial,stage,request_hash,spec):
        entry=study.reserve(self.plan,phase,'AUDITOR-QWEN4B',trial,stage,{'request_sha256':request_hash},'independent_audit_v2')
        return entry['number']


def run(runtime_class=None,resume=False):
    plan=study.read(AREA/'plan.json');study.pin(plan,'plan_id')
    assert study.code()==plan['implementation']and plan['policy']==study.POLICY
    dataset=study.read(AREA/'authored_dataset_v2.json');study.pin(dataset,'dataset_id')
    assert dataset['dataset_id']==plan['dataset_id']
    dev=study.read(AREA/'development.json');study.pin(dev,'development_id')
    assert dev['review_decisions'].get('AMBIGUOUS',0)>=.95*len(dev['review'])
    inventory=rt.inventory(ROOT);identity=next(r for r in inventory if r['id']=='A')
    proposed={'original_plan_id':plan['plan_id'],'original_development_id':dev['development_id'],
        'trigger':'FIRST_AUDIT_COLLAPSED_123_OF_124_AMBIGUOUS_WITH_INCOMPLETE_LABEL_TAXONOMY',
        'reviewer':deepcopy(identity),'reviewer_role':'INDEPENDENT_AI_DATA_ADJUDICATOR_NOT_MODEL_CANDIDATE',
        'prompt_id':score.fingerprint(PROMPT),'schema_id':score.fingerprint(SCHEMA),
        'implementation_sha256':study.prior.digest(__file__),'maximum_additional_reviews':124,
        'maximum_actual_training_runs_after_amendment':1,'global_inference_limit_unchanged':850,
        'eligibility':'AGREE_AND_SUPPORTED_PLUS_ORIGINAL_DETERMINISTIC_DATA_GATES;OTHERWISE_QUARANTINE',
        'frozen_final_test_pins_unchanged':plan['test_case_pins'],'test_predictions_seen':False,
        'human_approvals':0,'no_more_review_iterations':True}
    execution=None
    if resume:
        amended=study.read(AREA/'audit_amendment.json');study.pin(amended,'amendment_id')
        assert not any(study.read(p)['phase']=='label_adjudication'for p in (AREA/'budget').glob('attempt-*.json'))
        assert amended['prompt_id']==proposed['prompt_id']and amended['schema_id']==proposed['schema_id']
        from recovery_ollama_runtime import EXE_SHA,VERSION
        execution=study.save('review_runtime_execution.json',{'amendment_id':amended['amendment_id'],
            'initial_failure':'HISTORICAL_RUNTIME_PIN_REFUSED_ALREADY_INSTALLED_0_40_11_BEFORE_ANY_INFERENCE',
            'initial_source_sha256':amended['implementation_sha256'],'actual_source_sha256':study.prior.digest(__file__),
            'runtime_adapter_sha256':study.prior.digest(AREA.parents[1]/'tests/recovery_ollama_runtime.py'),
            'runtime_sha256':EXE_SHA,'runtime_version':VERSION,'publisher_signature_verified':'Ollama Inc.',
            'global_runtime_changed_by_assignment':False,'downloads':0,'prompt_or_labels_changed':False},'execution_id')
    else:
        amended=study.save('audit_amendment.json',proposed,'amendment_id')
        study.write(AREA/'started/adjudication.json',{'amendment_id':amended['amendment_id']})
    cases=[c for c in dataset['cases']if c['partition']in ('train','development')];rows=[]
    with (runtime_class or rt.Runtime)(ROOT,'A',identity)as runtime:
        for c in cases:
            body={'input':m.compact(c),'proposed_target':c['target'],'eligible_perspectives':c['candidates']}
            request={'model':rt.TAGS['A'],'stream':False,'think':False,'keep_alive':'5m','format':SCHEMA,
               'options':{'num_ctx':4096,'num_predict':160,'temperature':0,'seed':215},
               'messages':[{'role':'system','content':PROMPT},{'role':'user','content':json.dumps(body,separators=(',',':'))}]}
            generated=runtime.infer(request,Bridge(plan),amended['amendment_id'],c['id'],'label_adjudication','review')
            parsed=None
            if generated['error']is None:
                try:
                    parsed=json.loads(m.normalize_format(generated['reply']['message']['content']))
                    assert type(parsed)is dict and set(parsed)=={'decision','reason'}
                    assert parsed['decision']in SCHEMA['properties']['decision']['enum']and parsed['reason']in SCHEMA['properties']['reason']['enum']
                except (ValueError,AssertionError):parsed=None
            record={'number':generated['number'],'request':request,'generated':generated,'parsed':parsed,
                'runtime_identity':deepcopy(runtime.identity),'amendment_id':amended['amendment_id'],'authority':m.AUTHORITY}
            record['record_id']=score.fingerprint(record);study.write(AREA/'records'/(record['record_id']+'.json'),record)
            approved=parsed=={'decision':'AGREE','reason':'SUPPORTED'}
            rows.append({'id':c['id'],'example_id':c['example_id'],'approved_for_experiment':approved,
                'review':parsed,'record_id':record['record_id'],'label_state':'REVIEW_REQUIRED','human_verified':False})
            print(json.dumps({'phase':'independent_ai_adjudication','completed':len(rows),'total':len(cases)}),flush=True)
    training=[c for c in cases if c['partition']=='train'and any(r['id']==c['id']and r['approved_for_experiment']for r in rows)]
    perspectives=[c for c in training if c['target']['perspective']is not None and len(c['candidates'])>=2]
    counts={k:sum(c['target']['intent']==k for c in training)for k in m.ALLOWED['intent']}
    enough=len(training)>=64 and len({c['family']for c in training})>=32 and len(perspectives)>=10 and all(counts.values())
    result=study.save('adjudication.json',{'amendment_id':amended['amendment_id'],'rows':rows,
        'approved_train_ids':sorted(c['id']for c in training),'training_data_sufficient':bool(enough),
        'train_examples':len(training),'train_families':len({c['family']for c in training}),
        'intent_counts':counts,'perspective_pairs':len(perspectives),'human_approvals':0,
        'authority':m.AUTHORITY,'initial_ambiguous_results_preserved':True,'canonical_targets_changed':False,
        'actual_base_model_unchanged':'MINISTRAL_3_8B','protected_tests_accessed':False,
        'runtime_execution_id':execution['execution_id']if execution else None},'adjudication_id')
    print(json.dumps({k:v for k,v in result.items()if k not in ('rows','approved_train_ids')}))


if __name__=='__main__':
    import sys
    if sys.argv[1:]==['--resume-current-runtime']:
        from recovery_ollama_runtime import OwnedRuntime
        run(OwnedRuntime,True)
    else:
        assert not sys.argv[1:];run()
