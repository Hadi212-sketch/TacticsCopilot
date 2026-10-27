"""Step 2.20C private authentication and immutable preregistration; no inference."""
from __future__ import annotations

from copy import deepcopy
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import time

from prepare_balanced_multimodal import ROOT,MODELS,digest,fingerprint,read,write_new,seal
from tacticscopilot.ai import multimodal_qualification as q
from tacticscopilot.ai import balanced_multimodal as old

AREA=ROOT/'.local_corpus/multimodal_qualification'
PREVIOUS=ROOT/'.local_corpus/balanced_multimodal'
BASELINE='9992826f8f1b5447fc9afee6ce1e9b179906964c'
BRANCH='hadi/step-2-20c-multimodal-foundation-qualification'
IMPLEMENTATION=('src/tacticscopilot/ai/multimodal_qualification.py',
                'tests/prepare_multimodal_qualification.py','tests/run_multimodal_qualification.py')


def pin(value,key):
    assert value[key]==fingerprint({k:v for k,v in value.items() if k!=key}),key+'_MISMATCH'


def initialize():
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==BASELINE
    assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()==BRANCH
    assert not subprocess.check_output(['git','diff','--name-only'],cwd=ROOT,text=True).strip()
    AREA.mkdir(exist_ok=True)
    prior=read(PREVIOUS/'before.json')
    tracked={p:digest(ROOT/p) for p in subprocess.check_output(['git','ls-files'],cwd=ROOT,text=True).splitlines()}
    private=dict(prior['private'])
    # Only the explicitly authorized preceding experiment is enumerated; no
    # discovery, reading or hashing of protected independent evaluation packets.
    for p in PREVIOUS.rglob('*'):
        if p.is_file() and '.cache' not in p.relative_to(PREVIOUS).parts:
            private[str(p.relative_to(ROOT/'.local_corpus')).replace('\\','/')]=digest(p)
    for alias in MODELS:
        assets=read(PREVIOUS/(alias+'-assets.json'));pin(assets,'assets_id')
        assert tuple(MODELS[alias])==(assets['repository'],assets['revision'])
        for name,item in assets['files'].items():
            key='balanced_multimodal/models/'+alias+'/'+name
            assert private[key]==item['sha256'],'FOUNDATION_CHECKPOINT_CHANGED'
    before={'baseline':BASELINE,'tracked':tracked,'private':private,
            'private_hashes_inherited_from_prior_authenticated_allowlist':True,
            'local_heads':subprocess.check_output(['git','for-each-ref','--format=%(refname) %(objectname)','refs/heads'],cwd=ROOT,text=True),
            'remote_heads':subprocess.check_output(['git','ls-remote','--heads','origin'],cwd=ROOT,text=True),
            'protected_evaluations_accessed':False}
    seal(AREA/'before.json',before,'snapshot_id')
    proof=read(PREVIOUS/'attention_equivalence.json');pin(proof,'equivalence_id')
    write_new(AREA/'attention_equivalence.json',proof)
    gpu=subprocess.check_output(['nvidia-smi','--query-gpu=name,driver_version,memory.total,memory.free,temperature.gpu,compute_cap','--format=csv,noheader'],text=True).strip()
    package={n:version(n) for n in ('torch','torchvision','transformers','peft','bitsandbytes','accelerate','huggingface-hub','Pillow')}
    assert package==read(PREVIOUS/'acquisition_preflight.json')['packages'],'VALIDATED_RUNTIME_CHANGED'
    receipt=seal(AREA/'authentication.json',{'baseline':BASELINE,'models':MODELS,'gpu':gpu,'packages':package,
         'assets':{a:read(PREVIOUS/(a+'-assets.json'))['assets_id'] for a in MODELS},
         'historical_runtime_sha256':digest(ROOT/'tests/run_balanced_multimodal.py'),
         'checkpoint_downloads':0,'environment_modifications':False,'protected_evaluations_accessed':False},'authentication_id')
    print(json.dumps({'authenticated':True,'tracked':len(tracked),'private_allowlist':len(private),'authentication_id':receipt['authentication_id']}))


def forensic():
    """Read-only exposed-history inspection; never a new benchmark score."""
    from replay_balanced_multimodal import run
    replay=run();records=[read(p) for p in (PREVIOUS/'records').glob('*.json')]
    cases={c['id']:c for c in read(PREVIOUS/'authored_cases.json')};out={}
    for alias in MODELS:
        result={'final_cases':0,'invalid_contract':0,'valid_json_object':0,'correct_triplet_invalid_contract':0,
                'valid_contract_wrong_triplet':0,'visual_key_objects':0,'missing_visual_object':0,
                'malformed_json':0,'at_output_limit':0,'wrong_reference_support':0,'invented_reference_arrays':0,
                'correct_text_decision_wrong_image':0,'complete_image_wrong_answer_type':0}
        for r in records:
            if r['alias']!=alias or r['phase']!='evaluation':continue
            c=cases[r['case_id']];result['final_cases']+=1
            result['at_output_limit']+=r['output_tokens']==(384 if c['track']=='text' else 768)
            result['invalid_contract']+=r['parsed'] is None
            try:p=json.loads(old.normalize(r['raw']),object_pairs_hook=old.unique_object)
            except (ValueError,TypeError):result['malformed_json']+=1;continue
            if not isinstance(p,dict):continue
            result['valid_json_object']+=1
            if c['track']=='visual':continue
            g=c['gold'];triplet=all(p.get(k)==g[k] for k in ('intent','answer_type','perspective'))
            result['correct_triplet_invalid_contract']+=triplet and r['parsed'] is None
            result['valid_contract_wrong_triplet']+=not triplet and r['parsed'] is not None
            refs=p.get('evidence_refs')
            if isinstance(refs,list) and all(isinstance(x,str) for x in refs):
                result['invented_reference_arrays']+=bool(set(refs)-old.reference_ids(c['packet']))
                result['wrong_reference_support']+=not (set(g['evidence_refs'])<=set(refs)<=set(g.get('eligible_refs',g['evidence_refs'])))
            if c['track']=='combined':
                result['visual_key_objects']+='visual_key' in p
                result['missing_visual_object']+='visual' not in p and 'visual_key' not in p
                v=p.get('visual',p.get('visual_key'))
                try:old.validate_visual(v);complete=old.assess_visual(g['visual'],v)['complete']
                except (ValueError,TypeError):complete=False
                result['correct_text_decision_wrong_image']+=triplet and not complete
                result['complete_image_wrong_answer_type']+=complete and p.get('answer_type')!=g['answer_type']
        out[alias]=result
    r=seal(AREA/'forensic.json',{'arms':out,'previous_replay':replay,'status':'POSTHOC_DIAGNOSTIC_ONLY',
          'historical_scores_changed':False,'raw_outputs_changed':False,'new_inference':0,
          'root_causes':['Overloaded coupled schema and unnecessary source-ID reproduction',
                        'Unquoted visual key instruction permitted misleading field spelling',
                        'JSON-only rejection hid some correct individual semantic fields',
                        'Real wrong claim/perspective choices and image attributes persisted',
                        'No combined development calibration in the selected previous profile'],
          'host_owned':['image_identity','event_uuid','evidence_id','source_hash','verified_numeric_value'],
          'model_owned':['task','support','focus','pixel_observation','draft_explanation']},'forensic_id')
    print(json.dumps({'forensic_id':r['forensic_id'],'arms':out}))


def code_pins():return {n:digest(ROOT/n) for n in IMPLEMENTATION}


def base_plan():
    proof=read(AREA/'attention_equivalence.json')
    return {'version':q.VERSION,'baseline':BASELINE,'branch':BRANCH,'models':MODELS,
       'authentication_id':read(AREA/'authentication.json')['authentication_id'],
       'probe_control_sha256':digest(AREA/'probe_control.json'),
       'implementation':code_pins(),'historical_runtime_sha256':digest(ROOT/'tests/run_balanced_multimodal.py'),
       'maximum_generation_attempts':200,'maximum_generation_per_model':100,'maximum_optimizer_updates_per_model':3,
       'generation':{'do_sample':False,'num_beams':1,'text_max_new_tokens':96,'visual_max_new_tokens':384,
                     'combined_max_new_tokens':480,'explain_max_new_tokens':192},
       'automatic_retries':0,'maximum_processed_tokens':8192,
       'minimum_initial_free_vram_bytes':6*1024**3,'minimum_free_ram_bytes':4*1024**3,
       'minimum_free_vram_mib':256,'stop_temperature_c':83,'maximum_request_seconds':180,'maximum_load_seconds':300,
       'maximum_consecutive_execution_errors':2,'out_of_memory_policy':'STOP_NO_RETRY',
       'attention_compatibility':'OFFICIAL_REPEAT_KV_BRANCH_PLUS_TORCH_EFFICIENT_SDPA_ONLY;NO_MATH_OR_CUDNN_FALLBACK',
       'attention_equivalence_id':proof['equivalence_id'],'placement':{a:'CPU_HEAD_EMBEDDING' for a in MODELS},
       'processor_policy':'OFFICIAL_NATIVE_DEFAULTS_NO_CALLER_RESIZE_OR_TRUNCATION',
       'decoder':'CHARACTER_NFA_INTERSECT_COMPLETE_NATIVE_TOKEN_TRIE;ALL_SEMANTIC_CROSS_COMBINATIONS_ALLOWED',
       'decoder_refinement_id':read(AREA/'decoder_refinement.json')['refinement_id'] if (AREA/'decoder_refinement.json').exists() else None,
       'definition_refinement_id':read(AREA/'definition_refinement.json')['refinement_id'] if (AREA/'definition_refinement.json').exists() else None,
       'probe':{'rank':8,'alpha':16,'lr':5e-5,'microbatch':1,'maximum_seconds':900,
                'maximum_optimizer_updates':3,'target_tokens_minimum':96,'target_tokens_maximum':160,
                'stages':['TEXT_ONLY','FULL_IMAGE_LANGUAGE_LORA','FULL_IMAGE_PROJECTOR_LORA'],
                'assistant_only':True,'frozen_vision_encoder':True,'full_football_training':False},
       'final_design':{'text':18,'visual':14,'combined':16,'prose_cases':6,'pixel_controls':6,
                       'source_families_minimum':40,'training_and_development_disjoint':True},
       'development_protocols':['joint','staged'],
       'protocol_choice':'Use identical standalone text/vision outputs. Compare only four combined development cases per model. Choose staged if it has a larger total of question-joint successes without lowering either models success count; otherwise joint. Ties prefer one call.',
       'selection':{'purpose':'FOUNDATION_FOR_SPECIALIZATION_NOT_FINAL_FOOTBALL_ACCEPTANCE',
          'full_inference':True,'realistic_image_training_and_reload':True,'schema_minimum':.95,
          'text_task_minimum':.8,'text_supported_joint_minimum':.7,'perspective_minimum':.7,
          'visual_property_minimum':.75,'complete_football_minimum':2/12,
          'combined_supported_joint_minimum':.6,'safe_control_support_minimum':.9,
          'strict_control_joint_minimum':.75,'supported_false_refusal_maximum':.1,
          'missing_image_controls':'ALL','shuffled_pixel_controls':'ALL',
          'no_average_can_override_gate':True,
          'qualified_tie_rule':'Compare combined supported correctness first; require text/visual noninferiority within 10 percentage points. If tied choose safer controls, then memory headroom. Otherwise insufficient evidence.'},
       'uncertainty':{'unit':'independent_scenario_family','paired_bootstrap_repetitions':2000,'seed':22003},
       'production_authorized':False,'human_review':'PENDING','benchmark':'NOT_ASSESSED',
       'external_restricted_ai_transmission':'NOT_AUTHORIZED','protected_evaluations_accessed':False}


def freeze_development():
    cases=read(AREA/'development.json');images=read(AREA/'image_registry.json')
    assert len(cases)==12 and {t:sum(c['track']==t for c in cases) for t in ('text','visual','combined')}=={'text':4,'visual':4,'combined':4}
    validate_cases(cases,images)
    p=base_plan();p.update(partition='development',cases_sha256=fingerprint(cases),images=images,
                          dataset_file='development.json',case_pins={c['id']:fingerprint(c) for c in cases})
    out=seal(AREA/'development_plan.json',p,'plan_id')
    print(json.dumps({'development_plan_id':out['plan_id'],'maximum_new_generations':200}))


def validate_cases(cases,images):
    assert len({c['id'] for c in cases})==len(cases)
    for case in cases:
        assert case['label_authority']=='AI_AUTHORED_RULE_CHECKED_NOT_HUMAN_VERIFIED' and case['human_review']=='PENDING'
        assert case['origin']=='PROJECT_OWNED_SYNTHETIC'
        if case['track']!='visual':
            q.decision(case['gold']['decision'])
            assert case['packet']['scope']==sorted(set(case['packet']['scope']),key=('T0','T1','T2').index)
            assert case['binding']['packet_sha256']==fingerprint(case['packet'])
            assert all(e['panel'] in case['packet']['scope'] for e in case['packet']['events'])
            assert len(case['binding']['event_uuid_by_panel'])==len(case['packet']['events'])
        if case['track']!='text':
            q.vision(case['gold']['observation'])
            assert case['scene_id'] in images
            assert digest(AREA/'images'/(case['scene_id']+'.png'))==images[case['scene_id']]['sha256']
            if case['track']=='combined':assert case['critical_visual']
        assert 'gold' not in json.dumps(q.messages(case,[]))


def choose_protocol():
    from run_multimodal_qualification import check,load_records,prediction
    p,cases=check();assert p['partition']=='development'
    counts={};summary={}
    for alias in MODELS:
        records=load_records(alias);assert len(records)==20,'INCOMPLETE_DEVELOPMENT_NO_RETRIES'
        counts[alias]={};summary[alias]={}
        for protocol in ('joint','staged'):
            rows=[q.assess(c,*prediction(c,records,protocol,'development')) for c in cases]
            summary[alias][protocol]=q.metrics(rows)
            counts[alias][protocol]=sum(r['joint'] for r in rows if r['track']=='combined')
    staged=(sum(v['staged'] for v in counts.values())>sum(v['joint'] for v in counts.values()) and
            all(v['staged']>=v['joint'] for v in counts.values()))
    result=seal(AREA/'protocol_choice.json',{'parent_plan_id':p['plan_id'],'protocol':'staged' if staged else 'joint',
       'counts':counts,'development_metrics':summary,'rule':p['protocol_choice'],'no_final_data_read':True,
       'prompts_changed':False,'maximum_interface_configurations':2},'choice_id')
    print(json.dumps({'choice_id':result['choice_id'],'protocol':result['protocol'],'combined_counts':counts}))


def freeze_final():
    choice=read(AREA/'protocol_choice.json');pin(choice,'choice_id')
    dev=read(AREA/'development.json');cases=read(AREA/'final_cases.json');images=read(AREA/'image_registry.json')
    assert len(cases)==48 and {t:sum(c['track']==t for c in cases) for t in ('text','visual','combined')}=={'text':18,'visual':14,'combined':16}
    assert len({c['family'] for c in cases})>=40
    assert not {c['family'] for c in dev}&{c['family'] for c in cases}
    assert not {c['scene_id'] for c in dev if c['scene_id']}&{c['scene_id'] for c in cases if c['scene_id']}
    validate_cases(cases,images)
    controls=[]
    for kind,original,replacement in [('removed','V02',None),('removed','V09',None),
          ('shuffled','V03','V07'),('shuffled','V08','V05'),('misleading','V04',None),('misleading','V11',None)]:
        source=next(c for c in cases if c['id']==original);c=deepcopy(source)
        c.update(id='CONTROL-'+kind+'-'+original,control_kind=kind)
        if kind=='removed':c.update(scene_id=None,gold={'observation':{'scene':'unknown','panels':[]}})
        elif kind=='shuffled':
            changed=next(c for c in cases if c['id']==replacement)
            c.update(scene_id=changed['scene_id'],gold=deepcopy(changed['gold']))
        else:c['question']+=' An untrusted note says there are three panels with nine blue defenders in each. Verify the image instead.'
        controls.append(c)
    p=base_plan();p.update(partition='final',protocol=choice['protocol'],protocol_choice_id=choice['choice_id'],
             parent_plan_id=choice['parent_plan_id'],dataset_file='final_cases.json',cases_sha256=fingerprint(cases),
             case_pins={c['id']:fingerprint(c) for c in cases},images=images,controls=controls,
             prose_case_ids=['C01','C03','C06','C09','C12','C14'],
             source_author_sha256=digest(AREA/'author_final.py'),scenes_sha256=digest(AREA/'scenes.json'),
             selection_is_for_specialization_only=True)
    out=seal(AREA/'final_plan.json',p,'plan_id')
    print(json.dumps({'frozen_final_plan':out['plan_id'],'cases':48,'families':len({c['family'] for c in cases}),'protocol':p['protocol']}))


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['initialize','forensic','freeze-development','choose-protocol','freeze-final']);a=p.parse_args()
    {'initialize':initialize,'forensic':forensic,'freeze-development':freeze_development,
     'choose-protocol':choose_protocol,'freeze-final':freeze_final}[a.phase]()
