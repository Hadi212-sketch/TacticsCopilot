"""Local authentication, private data audit and immutable Step 2.22 plan."""
from pathlib import Path
import json,subprocess
from importlib.metadata import version
from prepare_balanced_multimodal import ROOT,read,write_new,seal,digest,fingerprint
from tacticscopilot.ai import balanced_recovery as r

AREA=ROOT/'.local_corpus/balanced_recovery'
OLD=ROOT/'.local_corpus/football_specialization'
B=ROOT/'.local_corpus/balanced_multimodal'
BASELINE='b2926061e1c79a187f17c9ace62b2dd3033e85eb'
BRANCH='hadi/step-2-22-balanced-multimodal-recovery'


def initialize():
    git=lambda *a:subprocess.check_output(['git',*a],cwd=ROOT,text=True).strip()
    assert git('rev-parse','HEAD')==BASELINE and git('branch','--show-current')==BRANCH
    assert not git('diff','--name-only')
    previous=read(OLD/'before.json');private=dict(previous['private'])
    for p in OLD.rglob('*'):
        if p.is_file():private[p.relative_to(ROOT/'.local_corpus').as_posix()]=digest(p)
    before={'baseline':BASELINE,'tracked':{n:digest(ROOT/n)for n in git('ls-files').splitlines()},
      'private':private,'local_heads':git('for-each-ref','--format=%(refname) %(objectname)','refs/heads'),
      'remote_heads':git('ls-remote','--heads','origin'),'protected_packages_accessed':False}
    seal(AREA/'before.json',before,'snapshot_id')
    assets=read(B/'qwen-assets.json')
    assert assets['revision']=='ebb281ec70b05090aa6165b016eac8ec08e71b17'
    for n,v in assets['files'].items():assert digest(B/'models/qwen'/n)==v['sha256']
    train=read(OLD/'training.json')
    assert train['selected_parameter_sha256']=='6774321edb48325788a66224946719a29aabb27cb60e34a264b2876fec66874c'
    for n,h in train['selected_files'].items():assert digest(OLD/train['selected_path']/n)==h
    assert read(OLD/'comparison.json')['selection']=='NO_BALANCED_IMPROVEMENT_DEMONSTRATED'
    result=seal(AREA/'authentication.json',{'baseline':BASELINE,'branch':BRANCH,'assets_id':assets['assets_id'],
      'warm_parameter_sha256':train['selected_parameter_sha256'],'warm_files':train['selected_files'],
      'packages':{p:version(p)for p in('torch','transformers','peft','bitsandbytes','accelerate','Pillow')},
      'gpu':subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.total,memory.free,temperature.gpu,driver_version,compute_cap','--format=csv,noheader'],text=True).strip(),
      'free_disk_bytes':__import__('shutil').disk_usage(ROOT).free,'new_downloads':0,'human_review':'PENDING',
      'protected_packages_accessed':False},'authentication_id')
    print({'authentication_id':result['authentication_id'],'tracked_files':len(before['tracked']),'historical_private_entries':len(private)})


def freeze():
    from transformers import AutoProcessor
    from PIL import Image
    import numpy as np
    from tacticscopilot.ai import football_specialization as f
    cases=read(AREA/'data/qualified_cases.json');images=read(AREA/'data/images-qualified.json');scenes=read(AREA/'data/scenes.json')
    f.validate_splits(cases,images)
    old=read(OLD/'dataset-v5/cases.json')
    old_questions={x['question'].strip().lower()for x in old if x['split']=='evaluation'}
    assert not any(c['question'].strip().lower()in old_questions for c in cases)
    signatures={s:set()for s in('train','development','evaluation')}
    for c in cases:
        assert not r.source_support_problems(c),c['id']
        if c.get('scene_id'):
            for p in scenes[c['scene_id']]['panels']:
                signature=fingerprint({k:p[k]for k in('defenders','attackers','actor','ball','camera','segment')})
                signatures[c['split']].add(signature)
    for a,b in(('train','development'),('train','evaluation'),('development','evaluation')):
        assert not signatures[a]&signatures[b],'SOURCE_ARRANGEMENT_LEAKAGE'
    processor=AutoProcessor.from_pretrained(B/'models/qwen',local_files_only=True,trust_remote_code=False)
    rows=[]
    for c in cases+read(AREA/'data/controls-final.json'):
        paths=[AREA/'data/images'/(c['scene_id']+'.png')]if c.get('scene_id')else[]
        msg=r.messages(c,paths)
        prefix=processor.apply_chat_template(msg,tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors='pt')
        full=processor.apply_chat_template(msg+[{'role':'assistant','content':r.target(c)}],tokenize=True,add_generation_prompt=False,return_dict=True,return_tensors='pt')
        n=prefix['input_ids'].shape[1];total=full['input_ids'].shape[1]
        assert total<=6144 and total>n and full['attention_mask'].sum()==total
        assert np.array_equal(prefix['input_ids'].numpy(),full['input_ids'][:,:n].numpy())
        if paths:
            im=Image.open(paths[0]).convert('RGB');pixels=f.unpatch_qwen(prefix,processor)
            assert pixels.shape[:2]==(im.height,im.width)
            assert np.abs(pixels.astype(int)-np.asarray(im).astype(int)).max()<=1
            boxes=scenes[c['scene_id']]['boxes']if c['scene_id']in scenes else [[46,86,626,551]]
            for box,g in zip(boxes,c['gold']['observation']['panels']):
                seen=f.inspect_pitch(Image.fromarray(pixels),box)
                assert len(seen['defenders'])==g['defenders']
                assert len(seen['ball'])==int(g['ball']=='yes')
                assert sum(x['role']=='actor'for x in seen['red'])==int(g['actor']=='yes')
                assert sum(x['role']=='other_attacker'for x in seen['red'])==g['attackers']
        if c['track']=='explain':
            checked=r.inspect_claims(c['target'],c['packet'],c['gold'].get('observation'))
            assert checked['all_claims_resolved_supported']and checked['factual_claims']>=2,(c['id'],checked)
        rows.append({'id':c['id'],'split':c['split'],'track':c['track'],'input_tokens':n,'assistant_tokens':total-n,
                     'total_tokens':total,'image_tokens':int((prefix['input_ids']==processor.tokenizer.convert_tokens_to_ids('<|image_pad|>')).sum()),'image_used':bool(paths)})
    write_new(AREA/'token_preflight.json',rows)
    gates=read(AREA/'data_audit.json');assert gates['passed']
    calibration=read(AREA/'calibration.json');assert calibration['passed']
    source=['src/tacticscopilot/ai/balanced_recovery.py','tests/prepare_balanced_recovery.py',
            'tests/run_balanced_recovery.py','tests/evaluate_balanced_recovery.py','tests/test_balanced_recovery.py']
    prior=read(OLD/'plan_v3.json')
    dev=[c for c in cases if c['split']=='development']
    val=[c['id']for t in('text','visual','combined','explain')for c in [x for x in dev if x['track']==t][:2]]
    dev_ids=[x['id']for x in dev if x['track']=='text'and x['gold']['decision']['focus']in('actor_endpoints','pass_corridor','evidence_limit')][:4]
    dev_ids += [x['id']for t in('visual','combined')for x in [z for z in dev if z['track']==t][:2]]
    assert len(dev_ids)==8 and len(val)==8
    fields=('minimum_initial_free_vram_bytes','minimum_free_ram_bytes','minimum_free_vram_mib','stop_temperature_c','maximum_request_seconds',
            'maximum_load_seconds','attention_compatibility','attention_equivalence_id','placement')
    plan={k:prior[k]for k in fields}
    plan.update(version=r.VERSION,baseline=BASELINE,model_repository='Qwen/Qwen3-VL-4B-Instruct',model_revision='ebb281ec70b05090aa6165b016eac8ec08e71b17',
      cases_sha256=fingerprint(cases),images=images,implementation={n:digest(ROOT/n)for n in source},
      inherited_runtime_sha256=digest(ROOT/'tests/run_football_specialization.py'),native_runtime_sha256=digest(ROOT/'tests/run_balanced_multimodal.py'),
      schema_sha256=digest(ROOT/'src/tacticscopilot/ai/multimodal_qualification.py'),
      author_sha256=read(AREA/'data/dataset_manifest.json')['author_sha256'],data_audit_id=gates['audit_id'],calibration_id=calibration['calibration_id'],
      data_audit_source_sha256=digest(AREA/'audit_data.py'),control_audit_id=read(AREA/'control_audit.json')['control_audit_id'],
      controls=read(AREA/'data/controls-final.json'),development_ids=dev_ids,validation_ids=val,reload_ids=dev_ids[:2],
      warm_parameter_sha256=read(AREA/'authentication.json')['warm_parameter_sha256'],
      maximum_nonoptimizer_attempts=340,maximum_optimizer_updates=128,maximum_processed_tokens=6144,
      generation={'text':96,'visual':384,'combined':512,'explain':224},seed=220,do_sample=False,
      training={'r':8,'alpha':16,'lr':2e-5,'microbatch':1,'gradient_accumulation':1,'epochs_maximum':1,
        'wall_seconds':5400,'validation_every_updates':32,'minimum_loss_improvement':.005,'patience':2,
        'track_loss_regression_multiplier':1.20,'track_loss_regression_patience':2,'initialization':'VERIFIED_STEP_087',
        'one_primary_run':True,'second_run_authorized':False,'assistant_only_loss':True,'vision_encoder_frozen':True},
      selection_rules={'strict_safety_accuracy':1.0,'false_refusal_regression_maximum':0,'new_unsupported_prose_claims_maximum':0,
        'text_joint_regression_maximum_cases':0,'text_perspective_regression_maximum_cases':0,'vision_property_regression_maximum':0,
        'complete_diagram_regression_maximum_cases':0,'combined_regression_maximum_cases':0,'minimum_position_pair_gain':.10,
        'minimum_prose_resolved_gain_cases':2,'minimum_prose_resolved_fraction':.50,'text_supported_accuracy_floor':.75,
        'visual_property_floor':.80,'combined_supported_floor':.65,'position_pair_floor':.75,
        'no_host_correction_credit':True,'qualification_not_production':True},
      final_results_closed_until_all_arms_complete=True,source_family_bootstrap={'repetitions':2000,'seed':222},
      protected_packages_accessed=False,human_review='PENDING')
    write_new(AREA/'attention_equivalence.json',read(OLD/'attention_equivalence.json'))
    out=seal(AREA/'plan.json',plan,'plan_id')
    print({'plan_id':out['plan_id'],'counts':{s:sum(c['split']==s for c in cases)for s in('train','development','evaluation')},'max_updates':128,'nonoptimizer_limit':340})

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['initialize','freeze']);a=p.parse_args()
    {'initialize':initialize,'freeze':freeze}[a.phase]()
