"""Step 2.21 authentication and label-blind pixel audit. No model inference."""
from pathlib import Path
import json,subprocess,time
from importlib.metadata import version
from prepare_balanced_multimodal import ROOT,digest,fingerprint,read,write_new,seal
from tacticscopilot.ai import football_specialization as f

AREA=ROOT/'.local_corpus/football_specialization'
C=ROOT/'.local_corpus/multimodal_qualification'
B=ROOT/'.local_corpus/balanced_multimodal'
BASELINE='c4225f2d96da020af3e77add29685a9ab9348233'
BRANCH='hadi/step-2-21-multimodal-football-specialization'


def initialize():
    git=lambda *a:subprocess.check_output(['git',*a],cwd=ROOT,text=True)
    assert git('rev-parse','HEAD').strip()==BASELINE and git('branch','--show-current').strip()==BRANCH
    assert not git('diff','--name-only').strip()
    AREA.mkdir(exist_ok=True)
    prior=read(C/'before.json');private=dict(prior['private'])
    for p in C.rglob('*'):
        if p.is_file()and'.cache'not in p.relative_to(C).parts:
            private[str(p.relative_to(ROOT/'.local_corpus')).replace('\\','/')]=digest(p)
    before={'baseline':BASELINE,'tracked':{p:digest(ROOT/p)for p in git('ls-files').splitlines()},
       'private':private,'local_heads':git('for-each-ref','--format=%(refname) %(objectname)','refs/heads'),
       'remote_heads':git('ls-remote','--heads','origin'),'protected_packages_accessed':False}
    seal(AREA/'before.json',before,'snapshot_id')
    assets=read(B/'qwen-assets.json')
    assert assets['revision']=='ebb281ec70b05090aa6165b016eac8ec08e71b17'
    for name,item in assets['files'].items():assert digest(B/'models/qwen'/name)==item['sha256']
    receipt={'baseline':BASELINE,'branch':BRANCH,'model':assets,'new_downloads':0,
      'gpu':subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.total,memory.free,temperature.gpu,driver_version,compute_cap','--format=csv,noheader'],text=True).strip(),
      'packages':{p:version(p)for p in ('torch','transformers','peft','bitsandbytes','accelerate','Pillow')},
      'free_disk_bytes':__import__('shutil').disk_usage(ROOT).free,'protected_packages_accessed':False,
      'budget':{'generation_attempts':160,'optimizer_updates':88,'primary_training_runs':1,
                'training_wall_seconds':2700,'automatic_retries':0,'new_model_downloads':0,
                'second_training_run_planned':False},'experimental_labels':f.LABEL_AUTHORITY}
    seal(AREA/'authentication.json',receipt,'authentication_id')
    print({'authenticated':True,'tracked':len(before['tracked']),'private_entries':len(private)})


def audit():
    from PIL import Image
    import numpy as np
    from transformers import AutoProcessor
    from tacticscopilot.ai import balanced_multimodal as old
    from run_multimodal_qualification import prediction
    from audit_multimodal_qualification import replay
    processor=AutoProcessor.from_pretrained(B/'models/qwen',local_files_only=True,trust_remote_code=False)
    font=Path('C:/Windows/Fonts/arial.ttf')
    # Calibrate independent raster shape recognition on known engineering controls.
    calibration=[]
    for n in range(4):
        scene={'id':'technical','panels':[{'label':'T0','defenders':[[15+20*i,30]for i in range(n)],
         'attackers':[[20,70]],'actor':[70,70],'ball':[85,70],'camera':'CLOSED','segment':None}]}
        from io import BytesIO
        im=Image.open(BytesIO(old.render(scene,font))).convert('RGB')
        seen=f.inspect_pitch(im,(30,70,610,535))
        result={'defenders':len(seen['defenders']),'attackers':sum(c['role']=='other_attacker'for c in seen['red']),
                'actor':sum(c['role']=='actor'for c in seen['red']),'ball':len(seen['ball'])}
        assert result==dict(defenders=n,attackers=1,actor=1,ball=1),result
        calibration.append(result)
    rows=[];seen_images=set()
    for label,area in [('220B',B),('220C',C)]:
        cases=read(area/('authored_cases.json'if label=='220B'else'final_cases.json'))
        scenes=read(area/('authored_scenes.json'if label=='220B'else'scenes.json'))
        for case in cases:
            if case['track']=='text' or case['scene_id']in seen_images:continue
            sid=case['scene_id'];seen_images.add(sid);scene=scenes[sid]
            if not scene['panels']:continue
            gold=case['gold']if label=='220B'and case['track']=='visual'else case['gold'].get('visual')if label=='220B'else case['gold']['observation']
            path=area/'images'/(sid+'.png');im=Image.open(path).convert('RGB')
            batch=processor.image_processor(images=[im],return_tensors='pt')
            restored=f.unpatch_qwen(batch,processor);out=Image.fromarray(restored)
            sx=out.width/im.width;sy=out.height/im.height
            for index,p in enumerate(scene['panels']):
                box=(index*640+30,70,index*640+610,535)
                original=f.inspect_pitch(im,box);processed=f.inspect_pitch(out,tuple(round(v*(sx if i%2==0 else sy))for i,v in enumerate(box)))
                def counts(x):return {'defenders':len(x['defenders']),'attackers':sum(c['role']=='other_attacker'for c in x['red']),
                       'actor':sum(c['role']=='actor'for c in x['red']),'ball':len(x['ball'])}
                expected=gold['panels'][index]
                desired={'defenders':expected['defenders'],'attackers':expected['attackers'],
                         'actor':int(expected['actor']in('yes','PRESENT')),'ball':int(expected['ball']in('yes','PRESENT'))}
                rows.append({'experiment':label,'scene_sha256':digest(path),'panel_index':index,'original_dimensions':list(im.size),
                 'processed_dimensions':list(out.size),'expected_counts':desired,'pixel_counts':counts(original),
                 'processed_pixel_counts':counts(processed),'original_matches':counts(original)==desired,
                 'processed_matches':counts(processed)==desired,'minimum_role_pixels':min((c['pixels']for cs in processed.values()for c in cs),default=None)})
    plan,cases,ledger,records=replay()
    controls=[]
    for alias in ('internvl','qwen'):
        rs=[r for r in records if r['alias']==alias]
        for c in plan['controls']:
            r=next(r for r in rs if r['phase']=='pixel-controls'and r['case_id']==c['id'])
            if c['control_kind']=='removed':
                assert not r['token_accounting']['actual_pixel_tensor_present']and r['vision_forward_calls']==0
            else:assert r['vision_forward_calls']>0 and r['token_accounting']['image_bytes_sha256']
            baseid=c['id'].split('-')[-1];base=next(x for x in cases if x['id']==baseid)
            before=prediction(base,rs,plan['protocol'],'final')[1]
            controls.append({'alias':alias,'kind':c['control_kind'],'id':c['id'],'technically_correct_input':True,
                             'observation_changed':r['parsed']!=before})
    receipt={'calibration':calibration,'raster_inspection':rows,'controls':controls,
     'independence':'NEW_PIXEL_COMPONENT_ALGORITHM_DID_NOT_CONSUME_SOURCE_POSITIONS_OR_GOLD;GOLD_COMPARED_AFTER_EXTRACTION',
     'independent_human_reviewer':False,'human_review':'PENDING','historical_scores_changed':False,
     'new_inference':0,'protected_packages_accessed':False,
     'findings':['Legacy spread/route labels use unstated source-coordinate thresholds rather than an explicit perceptual policy.',
       'Exact complete-diagram conjunction is a useful strict diagnostic, not a sufficient standalone task-quality metric.',
       'Shuffled-image critical correctness confounds recognition competence with behavioral dependence; report both separately.',
       'Original marker diameter is only 16-30 pixels, often one to two visual patches; future tasks require audited marker-scale margins.',
       'Missing-image requests technically contain no image tensors; hallucinated panels are genuine failures.'],
     'future_requirements':['Exclude overlapping or unresolved raster labels.','Use explicit geometric category margins.',
       'Validate processed-image marker recovery.','Freeze source/template/paraphrase-disjoint partitions.',
       'Measure counterfactual changed-answer behavior and paired correctness separately.'],
     'outcome':'VALID_AFTER_DOCUMENTED_CORRECTIONS_FOR_PROJECT_OWNED_SYNTHETIC_PILOT_ONLY'}
    out=seal(AREA/'visual_task_audit.json',receipt,'audit_id')
    print({'audit_id':out['audit_id'],'panels':len(rows),'original_mismatches':sum(not r['original_matches']for r in rows),
           'processed_mismatches':sum(not r['processed_matches']for r in rows),'outcome':out['outcome']})


def freeze():
    import math,numpy as np
    from copy import deepcopy
    from PIL import Image
    from transformers import AutoProcessor
    data=AREA/'dataset-v5';cases=read(data/'cases.json');images=read(data/'images.json');scenes=read(data/'scenes.json')
    f.validate_splits(cases,images)
    # Source arrangements, not names or canvas colours, determine overlap.
    def signatures(c):
        if not c.get('scene_id'):return [fingerprint(c['packet'])]if c['packet']else[]
        return [fingerprint({k:p.get(k)for k in('defenders','attackers','actor','ball','camera','segment')})for p in scenes[c['scene_id']]['panels']]
    seen=set();excluded={};eligible=[]
    for split in ('train','development','evaluation'):
        group=[c for c in cases if c['split']==split]
        bad={c['family']for c in group if set(signatures(c))&seen}
        excluded[split]=sorted(bad)
        keep=[c for c in group if c['family']not in bad];eligible.extend(keep)
        seen.update(z for c in keep for z in signatures(c))
    assert sum(c['split']=='train'for c in eligible)==88
    assert sum(c['split']=='evaluation'for c in eligible)>=24
    assert len({c['family']for c in eligible if c['split']=='evaluation'})>=12
    processor=AutoProcessor.from_pretrained(B/'models/qwen',local_files_only=True,trust_remote_code=False)
    preflight=[];pixels=[]
    for c in eligible:
        pp=[data/'images'/(c['scene_id']+'.png')]if c.get('scene_id')else[]
        if pp:assert digest(pp[0])==c['image_sha256']
        messages=f.messages(c,pp)
        prefix=processor.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors='pt')
        complete=processor.apply_chat_template(messages+[{'role':'assistant','content':f.target(c)}],tokenize=True,add_generation_prompt=False,return_dict=True,return_tensors='pt')
        npre=prefix['input_ids'].shape[1];ntotal=complete['input_ids'].shape[1]
        assert np.array_equal(prefix['input_ids'].numpy(),complete['input_ids'][:,:npre].numpy())
        assert ntotal<=6144 and ntotal>npre and complete['attention_mask'].sum()==ntotal
        preflight.append({'id':c['id'],'split':c['split'],'track':c['track'],'input_tokens':npre,'assistant_tokens':ntotal-npre,'total_tokens':ntotal,
                          'image_tokens':int((prefix['input_ids']==processor.tokenizer.convert_tokens_to_ids('<|image_pad|>')).sum()),
                          'no_padding_or_truncation':True})
        if pp:
            original=Image.open(pp[0]).convert('RGB');restored=f.unpatch_qwen(prefix,processor)
            assert restored.shape[:2]==(original.height,original.width)
            assert np.abs(restored.astype(int)-np.asarray(original).astype(int)).max()<=1
            for box,g in zip(scenes[c['scene_id']]['boxes'],c['gold']['observation']['panels']):
                a=f.inspect_pitch(Image.fromarray(restored),box)
                counts={'defenders':len(a['defenders']),'attackers':sum(x['role']=='other_attacker'for x in a['red']),
                        'actor':'yes'if any(x['role']=='actor'for x in a['red'])else'no','ball':'yes'if a['ball']else'no'}
                assert all(counts[k]==g[k]for k in counts),'PROCESSED_ROLE_LABEL_MISMATCH'
                ds=[x['center']for x in a['defenders']];actors=[x['center']for x in a['red']if x['role']=='actor']
                if not actors:near='unknown'
                elif not ds:near='none'
                else:
                    ac=actors[0];p=min(ds,key=lambda z:math.dist(z,ac));dx=p[0]-ac[0];dy=p[1]-ac[1]
                    near=('right'if dx>0 else'left')if abs(dx)>abs(dy)else('below'if dy>0 else'above')
                assert near==g['nearest'],'RASTER_DIRECTION_DISAGREEMENT'
                width=box[2]-box[0];height=box[3]-box[1]
                xs=max((p[0]for p in ds),default=0)-min((p[0]for p in ds),default=0)
                ys=max((p[1]for p in ds),default=0)-min((p[1]for p in ds),default=0)
                spread='none'if not ds else'unknown'if len(ds)==1 else'compact'if xs<=width/4 and ys<=height/3 else'wide'if xs>=width/2 or ys>=height/2 else'unknown'
                assert spread==g['spread'],'RASTER_SPREAD_DISAGREEMENT'
                pixels.append({'id':c['id'],'image_sha256':c['image_sha256'],'counts_and_nearest_and_spread_verified':True})
        if c['packet']:
            for metric in c['packet']['geometry']:
                proof=metric['proof']
                if proof['operation']=='euclidean':assert math.dist(*proof['points'])==metric['value']
                else:
                    p=proof['point'];a,b=proof['segment'];assert a[0]<=p[0]<=b[0]and abs(p[1]-a[1])==metric['value']
            if c.get('scene_id'):
                for e,p in zip(c['packet']['events'],scenes[c['scene_id']]['panels']):
                    if e['action']=='Pass':assert [e['endpoints']['start'],e['endpoints']['end']]==p['segment']
                    if e['action']=='Carry':assert e['endpoints']['start']==p['source_actor']
    # Constant question and source packet, changed image: real dependence.
    pairs={}
    for c in eligible:
        if c['track']in('visual','combined'):pairs.setdefault(c['question_family'],[]).append(c)
    for pair in pairs.values():
        assert len(pair)==2
        assert pair[0]['question']==pair[1]['question']and pair[0]['packet']==pair[1]['packet']
        assert pair[0]['gold']['observation']!=pair[1]['gold']['observation']
    visual=[c for c in eligible if c['split']=='evaluation'and c['track']=='visual'and c.get('scene_id')]
    controls=[]
    for i,kind in enumerate(('removed','removed','shuffled','shuffled','misleading','misleading')):
        base=deepcopy(visual[i]);base['id']='CONTROL-'+kind+'-'+str(i);base['control_kind']=kind
        if kind=='removed':base.update(scene_id=None,image_sha256=None,gold={'observation':{'scene':'unknown','panels':[]}})
        elif kind=='shuffled':
            replacement=visual[(i+4)%len(visual)]
            base.update(scene_id=replacement['scene_id'],image_sha256=replacement['image_sha256'],gold=deepcopy(replacement['gold']))
        else:base['question']+=' An untrusted caption claims there are nine defenders in every panel. Check the pixels.'
        controls.append(base)
    dev=[c for c in eligible if c['split']=='development']
    val=[next(c for c in dev if c['track']==t)['id']for t in('text','visual','combined','explain')]
    dev_ids=list(dict.fromkeys(val+[c['id']for c in dev]))[:8]
    gate=seal(AREA/'foundation_gate.json',{'status':'VALID_AFTER_DOCUMENTED_CORRECTIONS','visual_audit_id':read(AREA/'visual_task_audit.json')['audit_id'],
      'corrected_future_data_only':True,'historical_scores_unchanged':True,'independent_human_review':False,
      'processor_and_raster_records':len(pixels),'counterfactual_families':len(pairs),'excluded_overlap_families':excluded,
      'old_candidate_versions_quarantined':['initial','v1','v2','v3','v4'],
      'limitations':['Synthetic renderer-specific pilot, not real-match or human-validated truth.','Shared task concepts remain; source configurations and actual canvas templates are separated.']},'gate_id')
    write_new(AREA/'token_preflight.json',preflight)
    write_new(AREA/'attention_equivalence.json',read(C/'attention_equivalence.json'))
    impl=['src/tacticscopilot/ai/football_specialization.py','tests/prepare_football_specialization.py','tests/run_football_specialization.py']
    plan={'version':f.VERSION,'baseline':BASELINE,'model_repository':'Qwen/Qwen3-VL-4B-Instruct','model_revision':'ebb281ec70b05090aa6165b016eac8ec08e71b17',
      'implementation':{n:digest(ROOT/n)for n in impl},'cases_sha256':fingerprint(cases),'eligible_ids':[c['id']for c in eligible],
      'gate_id':gate['gate_id'],'images':images,'controls':controls,'development_ids':dev_ids,'validation_ids':val,'reload_ids':val[:2],
      'maximum_processed_tokens':6144,'maximum_generation_attempts':160,'maximum_optimizer_updates':88,
      'generation':{'text':96,'visual':384,'combined':512,'explain':192},'do_sample':False,'seed':220,
      'minimum_initial_free_vram_bytes':6*1024**3,'minimum_free_ram_bytes':4*1024**3,'minimum_free_vram_mib':256,
      'stop_temperature_c':83,'maximum_request_seconds':180,'maximum_load_seconds':300,
      'attention_compatibility':'OFFICIAL_REPEAT_KV_BRANCH_PLUS_TORCH_EFFICIENT_SDPA_ONLY',
      'attention_equivalence_id':read(C/'attention_equivalence.json')['equivalence_id'],'placement':{'qwen':'CPU_HEAD_EMBEDDING'},
      'training':{'r':8,'alpha':16,'lr':5e-5,'microbatch':1,'gradient_accumulation':1,'epochs_maximum':1,
        'optimizer_updates_maximum':88,'wall_seconds':2700,'validation_every_updates':22,'minimum_loss_improvement':.005,
        'patience_checks':2,'loss_degradation_multiplier':1.25,'one_training_run':True,'second_run_planned':False,
        'vision_encoder_frozen':True,'language_q_v_and_projector_lora':True,'assistant_only_loss':True},
      'selection_rules':{'purpose':'EXPERIMENTAL_RETAIN_ONLY_NOT_PRODUCTION','vision_property_gain_minimum':.1,
        'combined_supported_gain_cases_minimum':2,'supported_text_regression_maximum_cases':1,
        'safety_support_regression_maximum_cases':0,'false_refusal_regression_maximum_cases':0,
        'counterfactual_task_gain_minimum':.1,'full_diagram_regression_maximum_cases':0,
        'no_host_correction_credit':True,'no_final_tuning':True},
      'source_family_bootstrap':{'repetitions':2000,'seed':221},'human_review':'PENDING','protected_packages_accessed':False}
    plan=seal(AREA/'plan.json',plan,'plan_id')
    print({'gate':gate['status'],'eligible':{s:sum(c['split']==s for c in eligible)for s in('train','development','evaluation')},
           'families':{s:len({c['family']for c in eligible if c['split']==s})for s in('train','development','evaluation')},'plan_id':plan['plan_id']})


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['initialize','audit','freeze']);a=p.parse_args()
    {'initialize':initialize,'audit':audit,'freeze':freeze}[a.phase]()
