"""Single weight experiment after the explicit AI-review amendment.

Original collapsed audit and all its quarantines remain immutable. This distinct
experimental eligibility manifest is never a human receipt or label upgrade.
"""
from collections import Counter
from tacticscopilot.ai import ministral_recovery as m
import run_ministral_recovery as r


def run():
    plan,dataset=r.check();adjudicated=r.read(r.AREA/'adjudication.json');r.pin(adjudicated,'adjudication_id')
    amendment=r.read(r.AREA/'audit_amendment.json');r.pin(amendment,'amendment_id')
    dev=r.read(r.AREA/'development.json');r.pin(dev,'development_id')
    assert adjudicated['amendment_id']==amendment['amendment_id']
    r.write(r.AREA/'started/adjudicated_training.json',{'adjudication_id':adjudicated['adjudication_id'],'maximum_training_runs':1})
    approved=[c for c in dataset['cases']if c['id']in adjudicated['approved_train_ids']]
    pairs=[(c,s)for c in approved for s in ('intent','answer_type','perspective')
           if s!='perspective'or c['target']['perspective']is not None and len(c['candidates'])>=2]
    manifest=r.save('experimental_eligibility_v2.json',{'adjudication_id':adjudicated['adjudication_id'],
        'amendment_id':amendment['amendment_id'],'examples':[{'id':c['id'],'example_id':c['example_id'],
         'label_state':'REVIEW_REQUIRED','authority':m.AUTHORITY,'human_verified':False}for c in approved],
        'pair_counts':dict(Counter(s for c,s in pairs)),'training_examples':len(approved),
        'training_families':len({c['family']for c in approved}),'sufficient':adjudicated['training_data_sufficient'],
        'implementation_sha256':r.prior.digest(__file__),'maximum_training_runs':1,
        'initial_review_status':'PRESERVED_AMBIGUOUS_NOT_RELABELED','production_authorized':False},'eligibility_id')
    runtime=r.Runtime(plan);runtime.load();arms=['base','rejected'];profile=dev['chosen_profile'];runtime.selected_profile=profile
    try:
        runtime.use('rejected')
        r.save('rejected_development.json',runtime.evaluate(plan['protocol_cases'],profile,'adapter_development'),'result_id')
        if adjudicated['training_data_sufficient']and dev['training_justified']:
            first={}
            for c in dataset['cases']:
                if c['partition']=='development':first.setdefault(c['family'][0],c)
            validation=[(c,s)for c in first.values()for s in ('intent','answer_type')]
            runtime.train_new('candidate_c',pairs,validation,r.POLICY['primary_lr']);arms.append('candidate_c')
            runtime.use('candidate_c')
            r.save('candidate_c/development.json',runtime.evaluate(plan['protocol_cases'],profile,'adapter_development'),'result_id')
        r.save('finalists.json',{'arms':arms,'profile':profile,'no_final_predictions_yet':True,
          'eligibility_id':manifest['eligibility_id'],'amendment_id':amendment['amendment_id'],
          'one_training_run_only':True,'reason_if_no_training':None if len(arms)>2 else'INSUFFICIENT_ADJUDICATED_LABELS_OR_TRAINING_NOT_JUSTIFIED'},'finalists_id')
        print(r.json.dumps({'phase':'adjudicated_training_finished','arms':arms,'examples':len(approved),'pair_count':len(pairs)}))
    finally:runtime.stop.set()


if __name__=='__main__':run()
