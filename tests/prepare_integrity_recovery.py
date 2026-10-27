"""Offline provenance/raster/native-token gate for the private Step 2.24 data.

No generation, download, optimizer or network call is performed here.
Private questions, source positions and reference answers remain untracked.
"""
from pathlib import Path
from collections import Counter
import argparse
from prepare_balanced_multimodal import ROOT,read,seal,digest,fingerprint
from tacticscopilot.ai import integrity_data as d,integrity_proofs as p,integrity_visuals as v,integrity_claims as c,integrity_workflow as w,grounded_football as g

AREA=ROOT/'.local_corpus/integrity_recovery'
DATA=AREA/'data-v3'


def existing_geometry_library():
    """Reuse the already installed same-ABI geometry package only.

    No global path, environment package or model runtime is upgraded. A
    missing/incompatible existing binary remains a technical gate failure.
    """
    try:
        import shapely
    except ModuleNotFoundError:
        import sys,importlib.util
        location=ROOT/'.venv/integration/Lib/site-packages/shapely'
        spec=importlib.util.spec_from_file_location('shapely',location/'__init__.py',submodule_search_locations=[str(location)])
        module=importlib.util.module_from_spec(spec);sys.modules['shapely']=module;spec.loader.exec_module(module)
        import shapely
    assert shapely.__version__=='2.1.2'
    return dict(version=shapely.__version__,module=str(Path(shapely.__file__).relative_to(ROOT)),
      binaries={x.name:digest(x)for x in Path(shapely.__file__).parent.glob('*.pyd')})


def paths(case):
    return [DATA/'images'/(case['scene_id']+'.png')]if case.get('scene_id')else[]


def audit():
    cases=read(DATA/'cases.json');sources=read(DATA/'sources.json');proofs=read(DATA/'proofs.json')
    images=read(DATA/'images.json');scenes=read(DATA/'scenes.json');manifest=read(DATA/'manifest.json')
    assert manifest['dataset_id']==fingerprint({k:x for k,x in manifest.items()if k!='dataset_id'})
    for field,value in [('cases',cases),('sources',sources),('proofs',proofs),('images',images)]:
        assert manifest[field+'_sha256']==fingerprint(value)
    registry=p.project_owned_registry(sources);grouped=d.graph_before_split(cases)
    assert len(grouped)==manifest['source_groups']
    for ids in grouped.values():assert len({x['split']for x in cases if x['id']in ids})==1
    intersections=d.independent_intersections(cases)
    assert intersections['passed']and intersections['ancestry_check']['passed']
    counts={s:{t:dict(examples=sum(x['split']==s and x['track']==t for x in cases),
        source_components=len({x['source_group']for x in cases if x['split']==s and x['track']==t}))for t in('text','visual','combined','plan','explain')}for s in g.SPLITS}
    assert all(counts[s][t]['source_components']>=minimum for s,minimum in [('development',3),('evaluation',5)]for t in counts[s])
    assert all(p.verify_proof(proof,registry,proof['selected_scope'])['valid']for proof in proofs.values())
    if DATA.name=='data-v4':
        assert {x['meta']['contrast']for x in cases if x['split']=='evaluation'and'contrast'in x.get('meta',{})}==set(range(8))
    for sid,s in sources.items():
        if s.get('full_team_roles'):
            assert len(s['full_team_roles'])==11 and set(s['full_team_roles'])==set(s['cohort_ids'])
    source_claims=0;image_claims=0;prose=0;pairs=0
    from PIL import Image
    for sid,im in images.items():assert digest(DATA/'images'/(sid+'.png'))==im['sha256']
    for case in cases:
        assert case['authority']=='AI_REVIEWED_EXPERIMENTAL_NOT_HUMAN_VERIFIED'and case['human_review']=='PENDING'
        packet=case.get('packet')
        if packet:
            assert c._source_binding(packet,registry)
            for event in packet['events']:
                s=sources[event['source_record_id']]
                assert all(event[k]==s[k]for k in('event_uuid','panel','action','outcome','pressure_annotation','endpoints','location','frame','possession'))
                if s.get('recorded_recipient'):assert event.get('recorded_recipient')==s['recorded_recipient']
                if s.get('full_team_roles'):assert len(event['recorded_team'])==11
                source_claims+=1
            for metric in packet['geometry']:
                assert c.verify_typed(dict(panel=metric['panel'],kind='measurement',value=metric['kind']),packet,case['gold'].get('observation'),registry,proofs)['verdict']==('SUPPORTED_BY_SOURCE'if metric['availability']=='AVAILABLE'else'UNSUPPORTED_ASSERTION')
        if case.get('scene_id'):
            assert case['image_sha256']==images[case['scene_id']]['sha256']
            scene=scenes[case['scene_id']];im=Image.open(paths(case)[0]).convert('RGB')
            for panel,box,reference in zip(scene['panels'],scene['boxes'],case['gold']['observation']['panels']):
                assert v.coordinate_reference(panel)==v.raster_reference(im,box,panel['label'])==reference
                if packet:
                    event=next(e for e in packet['events']if e['panel']==panel['label']);source=sources[event['source_record_id']]
                    assert source['source_scene_sha256']==fingerprint({k:panel.get(k)for k in('label','actor','ball','defenders','attackers','camera','segment','occluder','show_actor','show_ball')})
                image_claims+=len(reference)
        if case['track']=='plan':
            parsed=w.parse(w.target(case),'plan')
            assert all(c.verify_typed(claim,packet,case['gold']['observation'],registry,proofs)['verdict']in c.SUPPORTED for claim in parsed['claims'])
        if case['track']=='explain':
            verdict=c.inspect_prose(case['target'],packet,case['gold']['observation'],registry,proofs)
            assert verdict['all_resolved_supported']and not verdict['repetition']['duplicate_occurrences'];prose+=1
    for family in {x['family']for x in cases if x.get('pair_kind')}:
        for track in('visual','combined'):
            pair=sorted([x for x in cases if x['family']==family and x['track']==track],key=lambda x:x['variant'])
            if len(pair)!=2:continue
            a,b=pair
            if track=='combined':assert w.model_packet(a['packet'])==w.model_packet(b['packet'])and a['question']==b['question']
            sa,sb=(scenes[x['scene_id']]['panels']for x in pair)
            assert len(sa)==len(sb)
            for i,(pa,pb)in enumerate(zip(sa,sb)):
                assert {k:x for k,x in pa.items()if k!='defenders'}=={k:x for k,x in pb.items()if k!='defenders'}
                if i:assert pa==pb
            before,after=(x['gold']['observation']['panels'][0][a['pair_field']]for x in pair)
            assert (before==after)==(a['pair_kind']=='unchanged');pairs+=1
    return seal(AREA/'data_audit.json',dict(passed=True,dataset_id=manifest['dataset_id'],counts=counts,examples=len(cases),
      named_families=len({x['family']for x in cases}),connected_source_components=len(grouped),source_event_bindings=source_claims,
      quantity_proofs=len(proofs),raster_properties=image_claims,position_pairs=pairs,verified_explanation_targets=prose,
      intersections=intersections,training_eligible=sum(x['split']=='train'for x in cases),
      real_match_generalization=False,renderer_commonality='Shared marker convention and base pitch renderer; distinct row/column/grid panel layouts.',
      human_review='PENDING',production_authorized=False),'audit_id')


def native_preflight():
    geometry=existing_geometry_library()
    import os
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_DATASETS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1')
    import numpy as np
    from PIL import Image
    from transformers import AutoProcessor
    from tacticscopilot.ai.football_specialization import unpatch_qwen
    import run_balanced_multimodal as native
    native.owned_offline()
    processor=AutoProcessor.from_pretrained(ROOT/'.local_corpus/balanced_multimodal/models/qwen',local_files_only=True,trust_remote_code=False)
    cases=read(DATA/'cases.json');controls=read(DATA/'controls.json');scenes=read(DATA/'scenes.json');rows=[];grammar_tracks=set()
    for case in cases+controls:
        msg=w.messages(case,paths(case));prefix=processor.apply_chat_template(msg,tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors='pt')
        full=processor.apply_chat_template(msg+[{'role':'assistant','content':w.target(case)}],tokenize=True,add_generation_prompt=False,return_dict=True,return_tensors='pt')
        n=prefix['input_ids'].shape[1];total=full['input_ids'].shape[1]
        assert total<=6144 and n<total and full['attention_mask'].sum()==total
        assert np.array_equal(prefix['input_ids'].numpy(),full['input_ids'][:,:n].numpy())
        ipaths=paths(case);pixel_equal=None
        if ipaths:
            im=np.asarray(Image.open(ipaths[0]).convert('RGB'));actual=unpatch_qwen(prefix,processor)
            assert actual.shape==im.shape and abs(actual.astype(int)-im.astype(int)).max()<=1
            for reference,box in zip(case['gold']['observation']['panels'],scenes[case['scene_id']]['boxes']):
                assert v.raster_reference(Image.fromarray(actual),box,reference['label'])==reference
            pixel_equal=True
        track=case['track']
        if track!='explain'and track not in grammar_tracks and case['split']=='development':
            grammar=w.TokenGrammar(processor.tokenizer,track);tokens=processor.tokenizer.encode(w.target(case),add_special_tokens=False)
            callback=grammar.callback(0)
            import torch
            for i,token in enumerate(tokens):
                assert token in callback(0,torch.tensor(tokens[:i],dtype=torch.long)),('NATIVE_STRUCTURED_GRAMMAR_TARGET_NOT_REACHABLE',case['id'],track,i,processor.tokenizer.decode(tokens[:i+1]))
            assert processor.tokenizer.eos_token_id in callback(0,torch.tensor(tokens,dtype=torch.long))
            grammar_tracks.add(track)
        rows.append(dict(id=case['id'],track=track,split=case['split'],input_tokens=n,assistant_tokens=total-n,total_tokens=total,
          visual_tokens=int((prefix['input_ids']==processor.tokenizer.convert_tokens_to_ids('<|image_pad|>')).sum()),
          pixels_reconstructed_equal=pixel_equal,image_grid=prefix.get('image_grid_thw').tolist()if ipaths else None))
    assert grammar_tracks=={'text','visual','combined','plan'}
    return seal(AREA/'native_preflight.json',dict(passed=True,rows=rows,maximum_total=max(x['total_tokens']for x in rows),
      grammar_tracks=sorted(grammar_tracks),full_images_preserved=True,no_truncation=True,no_model_forward_performed=True,
      existing_geometry_dependency=geometry,processor_implementation=type(processor).__module__,image_processor=processor.image_processor.to_dict()),'preflight_id')


def freeze():
    """Seal data, five-track decisions, attempts and gates before any model call."""
    import subprocess
    import probe_ministral_qlora as resources
    audit=read(AREA/'data_audit.json');native=read(AREA/'native_preflight.json');cal=read(AREA/'calibration.json');replay=read(AREA/'calibration_replay.json')
    assert audit['passed']and native['passed']and cal['passed']and replay['passed']
    assert replay['original_calibration_id']==cal['calibration_id']
    for name,h in replay['implementation'].items():assert digest(ROOT/name)==h
    cases=read(DATA/'cases.json');dev=[x for x in cases if x['split']=='development'];main=next(x['family']for x in dev if x['track']=='plan')
    contrast=[x for x in dev if x['track']=='text'and x.get('meta',{}).get('contrast')==0]
    pair=[x for x in dev if x['track']=='visual'and x['family']==main]
    selected=contrast+pair+[next(x for x in dev if x['family']==main and x['track']==t)for t in('combined','plan','explain')]
    selected+=[next(x for x in dev if x['track']=='explain'and x['family']!=main)]
    assert len(selected)==8 and len({x['id']for x in selected})==8
    validation=[x['id']for t in('text','visual','combined','plan','explain')for x in[x for x in dev if x['track']==t][:2]]
    historical={}
    for arm,location in [('step087','.local_corpus/football_specialization'),('step114','.local_corpus/balanced_recovery')]:
        old=read(ROOT/location/'training.json');historical[arm]=dict(path=str((Path(location)/old['selected_path'])),files=old['selected_files'],parameter_sha256=old['selected_parameter_sha256'])
        assert all(digest(ROOT/historical[arm]['path']/n)==h for n,h in old['selected_files'].items())
    prior=read(ROOT/'.local_corpus/balanced_recovery/plan.json')
    spec={k:prior[k]for k in('minimum_initial_free_vram_bytes','minimum_free_ram_bytes','minimum_free_vram_mib','stop_temperature_c','maximum_request_seconds','maximum_load_seconds','attention_compatibility','attention_equivalence_id','placement')}
    gpu=subprocess.check_output(['nvidia-smi','--query-gpu=memory.free,temperature.gpu','--format=csv,noheader,nounits'],text=True).strip().split(',')
    assert float(gpu[0])*1024**2>=spec['minimum_initial_free_vram_bytes']and float(gpu[1])<spec['stop_temperature_c']and resources.available_ram()>=8*1024**3,'RESOURCE_GATE_NO_TRAINING'
    source_names=[str(x.relative_to(ROOT)).replace('\\','/')for x in(ROOT/'src/tacticscopilot/ai').glob('integrity_*.py')]
    source_names += ['tests/prepare_integrity_recovery.py','tests/run_integrity_recovery.py','tests/evaluate_integrity_recovery.py','tests/run_football_specialization.py','tests/run_balanced_multimodal.py','src/tacticscopilot/ai/grounded_football.py','src/tacticscopilot/ai/grounded_claims.py','src/tacticscopilot/ai/multimodal_qualification.py','src/tacticscopilot/ai/football_specialization.py']
    private=['authentication.json','data_audit.json','native_preflight.json','calibration-spec.json','calibration.json','calibration_replay.json','author.py']
    private += [str(x.relative_to(AREA))for x in DATA.glob('*.json')]
    train=sum(x['split']=='train'for x in cases);controls=read(DATA/'controls.json');final=sum(x['split']=='evaluation'for x in cases)
    planned=3*len(selected)+4*(final+len(controls))+5*len(validation)+4*len(selected)+4
    assert planned==430 and train==124
    spec.update(version=w.VERSION,baseline='aa85c5c58ccbb06f451feb23e888612d8fb86578',dataset_id=read(DATA/'manifest.json')['dataset_id'],
      model_repository='Qwen/Qwen3-VL-4B-Instruct',model_revision='ebb281ec70b05090aa6165b016eac8ec08e71b17',
      historical_adapters=historical,images=read(DATA/'images.json'),controls=controls,
      implementation={n:digest(ROOT/n)for n in source_names},private_files={n:digest(AREA/n)for n in private},
      pretraining_gates=dict(source_quantities=True,raster_ambiguity=True,track_coverage=True,source_independence=True,claim_calibration=True,
          unsupported_rejection=True,image_binding=True,native_processor=True,model_fingerprints=True,resources=True,final_protocol_frozen=True,protected_packages_untouched=True),
      development_ids=[x['id']for x in selected],validation_ids=validation,reload_ids=[selected[0]['id'],pair[0]['id']],
      generation=dict(text=96,visual=512,combined=640,plan=384,explain=224),maximum_processed_tokens=6144,loading_seed=220,training_shuffle_seed=224,do_sample=False,
      planned_nonoptimizer_attempts=planned,maximum_nonoptimizer_attempts=448,maximum_optimizer_updates=160,
      budget_breakdown=dict(qualification=24,final_screening=320,validation=50,checkpoint_development=32,reload=4),
      training=dict(lr=1e-5,r=8,alpha=16,microbatch=1,gradient_accumulation=1,epochs_maximum=1,maximum_eligible_updates=train,
        wall_seconds=7200,checkpoints=[32,64,96,train],assistant_only=True,vision_encoder_frozen=True,original_language_frozen=True,
        image_conditioned_language_qv_and_visual_merger_deepstack_lora=True,automatic_retry=False),
      warm_selection='Among minimum development strict errors, maximize minimum per-track joint, then equal-track mean; deterministic tie step114,step087,base. No final data.',
      final_arms=['base','step087','step114','new'],final_results_closed_until_all_arms_complete=True,
      qualification=dict(text_supported_floor=.90,visual_properties_floor=.85,complete_diagram_floor=.50,combined_joint_floor=.75,
        position_pair_floor=.75,faithful_prose_floor=.70,strict_control_errors=0,false_refusals=0,unsupported_or_contradicted_prose_claims=0,
        repetitive_explanations=0,critical_image_controls_all=True,text_vision_combined_no_regression_vs114=True,
        no_weighted_average_override=True,model_credit_for_host_veto=False,minimum_position_pair_gain=.10,minimum_faithful_prose_gain=2),
      metrics=dict(visual_properties='scene+panel_count+13 fields per reference panel; invalids included',
        combined_joint='all three decision labels and entire visual object correct',combined_relevant='decision and designated first-panel spatial field correct; separately reported',
        prose='all extracted claims resolved supported, relevant mandatory facts/hypothesis/limitation, no repetition; unknown language never silently verified',
        model_plan='all proposed claims verified, relevant required kinds and uncertainty limits; no gold substitution'),
      source_family_bootstrap=dict(repetitions=2000,seed=224),human_review='PENDING',protected_packages_accessed=False,
      external_restricted_transfer='NOT_AUTHORIZED',benchmark='NOT_ASSESSED',production_authorized=False)
    # Copy a verified proof receipt, never alter the historical proof.
    from prepare_balanced_multimodal import write_new
    write_new(AREA/'attention_equivalence.json',read(ROOT/'.local_corpus/balanced_recovery/attention_equivalence.json'))
    out=seal(AREA/'plan.json',spec,'plan_id');print(dict(plan_id=out['plan_id'],planned_nonoptimizer_attempts=planned,maximum_updates=train))
    return out


def balanced_development_sample(cases):
    """Three connected development families per track, plus one true pair."""
    dev=[x for x in cases if x['split']=='development'];ids=[];validation=[]
    for track in('text','visual','combined','plan','explain'):
        options=[x for x in dev if x['track']==track];families=[]
        for case in options:
            if case['source_group']not in families:
                families.append(case['source_group']);ids.append(case['id']);validation.append(case['id'])
            if len(families)==3:break
        if len(families)<3:raise ValueError('INSUFFICIENT_MEASURED_DEVELOPMENT_FAMILIES')
    first=next(x for x in dev if x['id']in ids and x['track']=='visual')
    ids.insert(4,next(x['id']for x in dev if x['family']==first['family']and x['track']=='visual'and x['id']!=first['id']))
    negative_groups=set()
    for case in dev:
        if case['track']=='text'and case['gold'].get('decision',{}).get('support')=='unsupported'and case['source_group']not in negative_groups:
            negative_groups.add(case['source_group'])
            if case['id']not in ids:ids.append(case['id'])
        if len(negative_groups)==2:break
    if len(negative_groups)<2:raise ValueError('TWO_MEASURED_SAFETY_FAMILIES_REQUIRED')
    assert len(set(ids))==18 and len(validation)==15
    return ids,validation


def amend_sampling():
    """Fix a demonstrated execution-coverage defect before any training/final.

    Retains the original sealed plan, every attempt and the complete dataset.
    No model-output failure or held-out prediction changes this sampler.
    """
    parent='plan-v2.json'if(AREA/'plan-v2.json').exists()else'plan.json'
    old=read(AREA/parent);spec=dict(old)
    assert not(AREA/'training_start.json').exists()and not any(x.name.endswith('-screening.json')for x in AREA.glob('*.json'))
    ledger=[read(x)for x in(AREA/'ledger').glob('*.json')]
    assert all(x['phase'].endswith('development-qualification')or x['phase']=='cpu-kernel-feasibility'for x in ledger)
    ids,val=balanced_development_sample(read(DATA/'cases.json'))
    spec.update(parent_plan_id=old['plan_id'],amendment_reason='Execution sampler did not measure three source families per development track; correct before training/final inference.',
      qualification_ids=old.get('qualification_ids',old['development_ids']),development_ids=ids,validation_ids=val,
      implementation={n:digest(ROOT/n)for n in old['implementation']},planned_nonoptimizer_attempts=448,
      budget_breakdown=dict(qualification=24,failed_optional_cpu_kernel=1,initial_development=18,final_screening=320,validation=45,checkpoint_development=36,reload=4))
    spec['training']=dict(old['training'],checkpoints=[64,124])
    assert sum(spec['budget_breakdown'].values())==448<=spec['maximum_nonoptimizer_attempts']
    spec['plan_id']=fingerprint({k:v for k,v in spec.items()if k!='plan_id'})
    from prepare_balanced_multimodal import write_new
    write_new(AREA/('plan-v3.json'if parent=='plan-v2.json'else'plan-v2.json'),spec)
    return dict(plan_id=spec['plan_id'],parent_plan_id=old['plan_id'],planned_nonoptimizer_attempts=448,measured_development_cases=18,validation_cases=15,final_cases_unchanged=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('phase',choices=['audit','native','freeze','amend-sampling']);parser.add_argument('--preparation-v4',action='store_true');args=parser.parse_args()
    if args.preparation_v4:
        if args.phase not in('audit','native'):raise ValueError('V4_IS_PREPARATION_ONLY_NOT_AN_AUTHORIZED_RUN')
        DATA=AREA/'data-v4'
        original_seal=seal
        def seal(path,value,key):return original_seal(AREA/('v4-'+Path(path).name),value,key)
    out=audit()if args.phase=='audit'else native_preflight()if args.phase=='native'else freeze()if args.phase=='freeze'else amend_sampling()
    print({k:x for k,x in out.items()if k not in('rows','counts','image_processor','intersections')})
