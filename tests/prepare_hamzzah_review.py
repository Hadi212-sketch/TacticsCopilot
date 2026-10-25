"""H-EVAL-1 explicit local preparation/verification. No models or old QA access.

Only the named new package is accepted; never search an ancestor/private tree.
Existing originals are read from a fixed Git baseline, not a caller's records.
Private evaluation questions and gold are never printed or written into Git.
"""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from html import escape
from pathlib import Path
import argparse
import json
import subprocess

from tacticscopilot.ai import independent_ministral_review as r
from tacticscopilot.ai import specialization_data as data, training_message_contract as messages
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.tactical_geometry import require

REPO=Path(__file__).resolve().parents[1]
PACKAGE_NAME='independent-ministral-h-eval1'
ORIGINAL='tests/fixtures/ministral_specialization_candidates.json'
SUPPLEMENT='tests/fixtures/ministral_readiness_supplement.json'
SPLITS='tests/fixtures/ministral_specialization_splits.json'
PRIOR='corpus/ministral_label_review_package.json'


def checked_package(value):
    # Lexical rejection BEFORE resolution/stat/open: a supplied old QA directory
    # cannot become a discovery target, even accidentally.
    p=Path(value)
    require(p.name==PACKAGE_NAME and p.is_absolute(),'ONLY_NEW_H_EVAL1_PACKAGE_ALLOWED')
    require(not p.is_symlink(),'PACKAGE_SYMLINK_FORBIDDEN')
    resolved=p.resolve()
    require(REPO!=resolved and REPO not in resolved.parents and p.name==resolved.name,'PACKAGE_MUST_BE_SEPARATE')
    for name in ('training_review','evaluation_sealed'):
        child=resolved/name;require(child.is_dir() and not child.is_symlink(),'ISOLATED_PACKAGE_DIRECTORY_REQUIRED')
    return resolved


def read(path):return json.loads(path.read_text(encoding='utf-8'))


def raw_baseline(name):
    return subprocess.check_output(['git','show',r.BASELINE+':'+name],cwd=REPO)


def baseline(name):
    raw=raw_baseline(name)
    require((REPO/name).read_bytes().replace(b'\r\n',b'\n')==raw,'FROZEN_ORIGINAL_FILE_CHANGED')
    return json.loads(raw)


def preservation():
    names=subprocess.check_output(['git','ls-tree','-r','--name-only',r.BASELINE],cwd=REPO,text=True).splitlines()
    hashes={}
    for name in names:
        raw=raw_baseline(name)
        require((REPO/name).read_bytes().replace(b'\r\n',b'\n')==raw,'PREEXISTING_TRACKED_FILE_CHANGED')
        hashes[name]=sha256(raw).hexdigest()
    return {'baseline':r.BASELINE,'baseline_tree':subprocess.check_output(['git','rev-parse',r.BASELINE+'^{tree}'],cwd=REPO,text=True).strip(),
            'files_verified':len(hashes),'original_files_sha256':hashes,'status':'PASS_TRACKED_BASELINE_PRESERVATION',
            'private_original_model_records_replayed':False,'old_blind_access':'NOT_ACCESSED'}


def public_history():
    """Only Git-tracked public fixture JSON. No filesystem/private recursion."""
    names=subprocess.check_output(['git','ls-tree','-r','--name-only',r.BASELINE,'tests/fixtures'],cwd=REPO,text=True).splitlines()
    found=[]
    def walk(value,source):
        if isinstance(value,dict):
            if type(value.get('question')) is str:
                found.append({'example_id':source+':'+str(value.get('id',value.get('example_id',len(found)))), 'question':value['question']})
            for v in value.values():walk(v,source)
        elif isinstance(value,list):
            for v in value:walk(v,source)
    for name in names:
        if name.endswith('.json'):walk(baseline(name),name)
    return found


def write_json(path,value):
    raw=(json.dumps(value,sort_keys=True,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    if path.exists() and path.read_bytes()==raw:return
    path.write_bytes(raw)


def review_book(path,title,rows):
    out=['<!doctype html><meta charset="utf-8"><title>'+escape(title)+'</title>',
        '<style>body{font:16px system-ui;max-width:1100px;margin:35px auto;padding:20px}details{border:1px solid #ccc;padding:12px;margin:12px 0}pre{white-space:pre-wrap;font-size:13px}.pending{color:#8b4300}td,th{border:1px solid #ddd;padding:7px}table{border-collapse:collapse;width:100%}</style>',
        '<h1>'+escape(title)+'</h1><p class="pending">AI-assisted proposals only. Every label is REVIEW_REQUIRED. No human approval or training authority is created by this document.</p>',
        '<p>Review disagreements first, then all other examples. Read the original question, supplied toy facts, recommendation and any correction. Batch attestation is valid only after personally reviewing every included item. Use the content-bound pending template; an external trusted host must authenticate identity and receipts.</p>']
    for x in rows:
        out.append('<details><summary>'+escape(x['id']+' — '+x['decision'])+'</summary>')
        for label,value in x.items():
            if label in ('id','decision'):continue
            out.append('<h3>'+escape(label.replace('_',' '))+'</h3><pre>'+escape(json.dumps(value,ensure_ascii=False,indent=2) if not isinstance(value,str) else value)+'</pre>')
        out.append('</details>')
    path.write_text('\n'.join(out)+'\n',encoding='utf-8')


def prepare(root):
    require(not (root/'seal.lock.json').exists(),'SEALED_PACKAGE_CANNOT_BE_REPREPARED_USE_A_NEW_VERSION')
    originals=baseline(ORIGINAL)+baseline(SUPPLEMENT); split=baseline(SPLITS)
    previous=baseline(PRIOR)
    require(config_hash({k:v for k,v in previous.items() if k!='package_id'})==previous['package_id'],'PRIOR_REVIEW_PACKAGE_HASH')
    recommendations=read(REPO/'corpus/hamzzah_ministral_recommendations.json')
    require(recommendations['baseline']==r.BASELINE,'RECOMMENDATION_BASELINE')
    report,revisions=r.audit_training(originals,recommendations['recommendations'],split['assignment'],previous['records'])
    new=read(root/'training_review/new_training_candidates.json');new_es=[x['example'] for x in new]
    data.validate_dataset(new_es)
    heldout={e['provenance']['case_family'] for e in originals[:80] if split['assignment'][e['example_id']]=='heldout_candidate'}
    require(all(e['provenance']['case_family'] not in heldout and e['label_state']=='REVIEW_REQUIRED' for e in new_es),'HELDOUT_FAMILY_MOVED_TO_TRAINING')
    for c in new:
        r.runtime_target(c['runtime_target'])
        require(c['runtime_target']['perspective'] in r.eligible_perspectives(c['example']) or c['runtime_target']['perspective'] is None,'NEW_LABEL_PERSPECTIVE_BASIS')
        if 'derived_from' in c:
            parent=next(e for e in originals if e['example_id']==c['derived_from']['example_id'])
            require(config_hash(parent)==c['derived_from']['sha256'] and parent['example_id'].startswith('READINESS-'),'INVALID_NEW_CHILD_LINEAGE')
            require([(f['panel'],f['kind'],f['value']) for f in parent['evidence']]==[(f['panel'],f['kind'],f['value']) for f in c['example']['evidence']],'CHILD_SOURCE_CHANGED')
    evaluation=read(root/'evaluation_sealed/candidates.json')
    eval_report=r.validate_evaluation(evaluation,originals+new_es,extra_exposed=public_history())
    require(not eval_report['lexical_alerts'],'EVALUATION_PARAPHRASE_ALERT_REQUIRES_REVIEW')
    # No original assignment changes. Quarantine the whole training family
    # associated with a cross-split lexical alert; never move heldout to train.
    cross={key for p in report['overlap_alerts'] if p['cross_partition'] for key in p['ids']}
    quarantine_families={e['provenance']['case_family'] for e in originals[:80]
        if e['example_id'] in cross and split['assignment'][e['example_id']]=='train'}
    quarantined=[e['example_id'] for e in originals[:80] if e['provenance']['case_family'] in quarantine_families]
    report['proposed_training_quarantine']=quarantined
    report['quarantine_authority']='PROPOSAL_ONLY_ORIGINAL_ASSIGNMENT_UNCHANGED'
    report['diversity']={'original_source_families':20,'supplement_families':4,
        'original_evidence_packets':len({r.source_signature(e) for e in originals[:80]}),
        'canonical_intents':dict(Counter(x['recommended_runtime_target']['intent'] for x in report['records'] if x['recommended_runtime_target'])),
        'original_training_examples':48,'training_families':12,'potential_train_after_quarantine':48-len(quarantined),
        'new_training_candidates':len(new),'new_family_count':len({e['provenance']['case_family'] for e in new_es}),
        'new_children_of_unassigned_supplement':sum('derived_from' in c for c in new),
        'new_intents':dict(Counter(c['runtime_target']['intent'] for c in new)),
        'new_selected_perspectives':dict(Counter(c['runtime_target']['perspective'] for c in new if c['runtime_target']['perspective'])),
        'new_training_partition':'UNASSIGNED_REVIEW_ONLY','new_exact_tokenization':'PENDING_PINNED_TOKENIZER_NOT_AVAILABLE_HERE',
        'assessment':'HIGH_MEMORIZATION_RISK_SMALL_FAMILY_COUNT_NOT_BROAD_FOOTBALL_GENERALIZATION'}
    report.pop('report_sha256');report['report_sha256']=config_hash(report)
    pending=r.pending_review_batch(report,revisions)
    write_json(root/'training_review/proposed_revisions.json',revisions)
    write_json(root/'training_review/automated_audit.json',report)
    write_json(root/'training_review/pending_human_review.json',pending)
    require(not any(data.eligible_for_training(e) for e in originals+new_es),'UNREVIEWED_TRAINING_ELIGIBLE')
    rev={c['example_id']:c for c in revisions}; old={e['example_id']:e for e in originals}
    ordered=sorted(report['records'],key=lambda x:(x['recommendation']=='ACCEPT',not bool(x['human_adjudication_flags']),x['example_id']))
    rows=[{'id':x['example_id'],'decision':x['recommendation'],'original_question':old[x['example_id']]['question'],
        'evidence':old[x['example_id']]['evidence'],'original_target':x['original_target'],
        'recommended_target':x['recommended_runtime_target'],'rationale':x['rationale'],
        'correction':rev[x['example_id']]['example'] if x['recommendation']=='CORRECT' else None,
        'human_flags':x['human_adjudication_flags'],'original_sha256':x['original_sha256'],
        'review_record_sha256':x['record_sha256']} for x in ordered]
    review_book(root/'training_review/review_book.html','Hamzzah: 88 independent training-label recommendations',rows)
    review_book(root/'training_review/additional_candidates.html','12 new training candidates — independent human review still required',[
        {'id':c['example']['example_id'],'decision':'REVIEW_REQUIRED','candidate':c['example'],'canonical_target':c['runtime_target'],
         'rationale':c['rationale'],'lineage':c.get('derived_from')} for c in new])
    review_book(root/'evaluation_sealed/gold_review_book.html','PRIVILEGED: new independent evaluation gold candidates',[
        {'id':c['example']['example_id'],'decision':'REVIEW_REQUIRED','candidate':c['example'],
         'canonical_gold_candidate':c['runtime_target'],'rationale':c['rationale'],'composition':c['composition_features']} for c in evaluation])
    inputs=[{'id':c['example']['example_id'],**data.model_input(c['example']),
             'eligible_perspectives':c['example']['target']['eligible_perspectives']} for c in evaluation]
    gold=[{'id':c['example']['example_id'],'runtime_target':c['runtime_target'],'example_sha256':config_hash(c['example']),
           'rationale':c['rationale'],'human_review':'PENDING','review_receipt':None} for c in evaluation]
    require(not any(k in json.dumps(inputs) for k in ('runtime_target','answer_type','selected_perspective','review_receipt','rationale')),'GOLD_LEAK_IN_MODEL_INPUTS')
    write_json(root/'evaluation_sealed/model_inputs.json',inputs);write_json(root/'evaluation_sealed/gold_candidates.json',gold)
    write_json(root/'evaluation_sealed/pending_human_review.json',{'reviewer_identity':None,'receipt':None,
        'attestation_reviewed_all':False,'items':[{'id':c['example']['example_id'],'example_sha256':config_hash(c['example']),
            'decision':None,'reviewed':False,'reason':None} for c in evaluation]})
    write_json(root/'evaluation_sealed/validation.json',eval_report)
    proof=preservation()
    write_json(root/'tracked_preservation.json',proof)
    env=baseline('corpus/ministral_training_environment.json')
    readiness=baseline('corpus/ministral_training_readiness_audit.json')
    require(config_hash({k:v for k,v in env.items() if k!='environment_id'})==env['environment_id'],'MODEL_MANIFEST_HASH')
    require(config_hash({k:v for k,v in readiness.items() if k!='audit_id'})==readiness['audit_id'],'READINESS_AUDIT_HASH')
    manifest={'version':r.VERSION,'baseline':r.BASELINE,'training_review_id':report['report_sha256'],
        'evaluation':eval_report,'evaluation_candidate_content_sha256':config_hash(evaluation),
        'evaluation_candidate_file_sha256':sha256((root/'evaluation_sealed/candidates.json').read_bytes()).hexdigest(),
        'model_inputs_sha256':config_hash(inputs),'privileged_gold_sha256':config_hash(gold),
        'new_training_candidates_sha256':config_hash(new),'human_approved_training_labels':0,'human_approved_evaluation_labels':0,
        'checkpoint':{'repository':env['training_checkpoint']['repository'],'revision':env['training_checkpoint']['revision'],
            'tokenizer_sha256':env['training_checkpoint']['assets']['tekken.json']['sha256'],
            'weight_bytes':env['training_checkpoint']['weight_bytes'],'environment_manifest_id':env['environment_id'],
            'locked_ollama_tag':readiness['locked_model'],'local_weights_rehashed':False,
            'private_original_experiment_records_replayed':False,'confirmation_scope':'PINNED_COMMITTED_MANIFESTS_ONLY'},
        'prompt_contract_id':messages.PROMPT_ID,'canonical_schema_id':messages.SCHEMA_ID,
        'tooling_source_sha256':{name:sha256((REPO/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest() for name in
            ('src/tacticscopilot/ai/independent_ministral_review.py','tests/prepare_hamzzah_review.py',
             'corpus/hamzzah_ministral_recommendations.json')},
        'original_files_verified':proof['files_verified'],'source_rights':'PROJECT_OWNED_SYNTHETIC_ONLY_NO_AUTHENTIC_FOOTBALL_MEASUREMENTS',
        'original_24_question_blind':'UNTOUCHED_NOT_ENUMERATED_NOT_OPENED_NOT_EXECUTED',
        'training_calls':0,'model_inference_calls':0,'external_data_transfers':0,
        'evaluation_status':'SEALED_AI_CANDIDATES_NOT_HUMAN_GOLD_NOT_RUNTIME_FROZEN',
        'frozen_governance_gate':'AUTHENTICATED_HUMAN_AUTHOR_AND_DISTINCT_GOLD_REVIEWER_STILL_REQUIRED',
        'step214b':'CONDITIONAL_FUTURE_NOT_AUTHORIZED_NOW'}
    manifest['manifest_id']=config_hash(manifest)
    write_json(REPO/'corpus/hamzzah_ministral_audit.json',report)
    write_json(REPO/'corpus/hamzzah_independent_evaluation_manifest.json',manifest)
    # Only explicitly named new files; never walk old private directories.
    names=['training_review/automated_audit.json','training_review/proposed_revisions.json',
        'training_review/new_training_candidates.json','training_review/pending_human_review.json',
        'training_review/review_book.html','training_review/additional_candidates.html',
        'evaluation_sealed/candidates.json','evaluation_sealed/model_inputs.json','evaluation_sealed/gold_candidates.json',
        'evaluation_sealed/gold_review_book.html','evaluation_sealed/pending_human_review.json','evaluation_sealed/validation.json',
        'tracked_preservation.json']
    files={name:sha256((root/name).read_bytes()).hexdigest() for name in names}
    write_json(root/'seal_manifest.json',{'version':r.VERSION,'public_manifest_id':manifest['manifest_id'],
        'files_sha256':files,'human_reviews':0,'training_authorized':False,'release_gate':'FINAL_ADAPTER_AND_EVALUATION_SETTINGS_MUST_BE_FROZEN'})
    return manifest


def verify(root):
    seal=read(root/'seal_manifest.json'); public=read(REPO/'corpus/hamzzah_independent_evaluation_manifest.json')
    require(config_hash({k:v for k,v in public.items() if k!='manifest_id'})==public['manifest_id']==seal['public_manifest_id'],'PUBLIC_MANIFEST_CHANGED')
    if (root/'seal.lock.json').exists():
        lock=read(root/'seal.lock.json')
        require(lock=={'manifest_id':public['manifest_id'],'seal_file_sha256':sha256((root/'seal_manifest.json').read_bytes()).hexdigest()},'PACKAGE_SEAL_CHANGED')
    for name,digest in public['tooling_source_sha256'].items():
        require(sha256((REPO/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==digest,'REVIEW_TOOLING_CHANGED')
    allowed_prefixes=('training_review/','evaluation_sealed/')
    for name,digest in seal['files_sha256'].items():
        require((name=='tracked_preservation.json' or name.startswith(allowed_prefixes)) and '..' not in Path(name).parts,'UNAPPROVED_PRIVATE_PATH')
        require(sha256((root/name).read_bytes()).hexdigest()==digest,'SEALED_PRIVATE_FILE_CHANGED')
    preservation()
    originals=baseline(ORIGINAL)+baseline(SUPPLEMENT)
    new=read(root/'training_review/new_training_candidates.json')
    result=r.validate_evaluation(read(root/'evaluation_sealed/candidates.json'),originals+[c['example'] for c in new],extra_exposed=public_history())
    require(result==public['evaluation'],'EVALUATION_VALIDATION_DIVERGED')
    require(all(not data.eligible_for_training(e) for e in originals+[c['example'] for c in new]),'UNREVIEWED_EXPORT')
    return public


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--package-root',required=True)
    p.add_argument('--prepare',action='store_true');p.add_argument('--verify',action='store_true')
    p.add_argument('--seal',action='store_true');a=p.parse_args()
    require(sum((a.prepare,a.verify,a.seal))==1,'CHOOSE_ONE_MODE')
    root=checked_package(a.package_root)
    result=prepare(root) if a.prepare else verify(root)
    if a.seal:
        lock={'manifest_id':result['manifest_id'],'seal_file_sha256':sha256((root/'seal_manifest.json').read_bytes()).hexdigest()}
        path=root/'seal.lock.json'
        if path.exists():require(read(path)==lock,'EXISTING_SEAL_CHANGED')
        else:write_json(path,lock)
    print(json.dumps({'status':'PASS_AUTOMATED_PREPARATION_HUMAN_GATE_PENDING','evaluation_count':result['evaluation']['candidate_count'],
        'manifest_id':result['manifest_id'],'human_approved':0,'original_blind':'UNTOUCHED','training_authorized':False},sort_keys=True))
