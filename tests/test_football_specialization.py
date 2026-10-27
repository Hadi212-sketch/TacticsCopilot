"""Offline experimental-data boundaries; no private datasets or models."""
from copy import deepcopy
import json
import numpy as np
import pytest
from PIL import Image,ImageDraw
from tacticscopilot.ai import football_specialization as f
import run_football_specialization as runtime

def example():
 return {'id':'unit','family':'source-a','template':'train-layout','question_family':'wording-a','split':'train','track':'text',
  'question':'Explain the recorded flag.','packet':{'scope':['T0'],'events':[{'panel':'T0'}]},
  'binding':{'event_uuid':'HOST-SECRET','event_uuid_by_panel':{'T0':'00000000-0000-4000-8000-000000000001'},
             'packet_sha256':f.content_digest({'scope':['T0'],'events':[{'panel':'T0'}]})},
  'scene_id':None,'gold':{'decision':{'task':'pressure','support':'answer','focus':'pressure_record'}},
  'authority':f.LABEL_AUTHORITY,'human_review':'PENDING','origin':'PROJECT_OWNED_SYNTHETIC_NOT_STATSBOMB'}

def test_raster_components_are_independent_of_gold():
 a=np.zeros((30,40),dtype=bool);a[3:8,4:9]=True;a[20:25,30:35]=True
 assert [r['pixels']for r in f.components(a)]==[25,25]

def test_small_fragment_is_not_a_recoverable_person():
 a=np.zeros((20,20),dtype=bool);a[2,2]=True
 assert f.components(a)==[]

def test_pitch_crop_excludes_legend_marks():
 im=Image.new('RGB',(100,150),'#39674f');d=ImageDraw.Draw(im)
 d.ellipse((20,30,40,50),fill='#269cff');d.ellipse((20,120,40,140),fill='#269cff')
 assert len(f.inspect_pitch(im,(0,0,100,100))['defenders'])==1

@pytest.mark.parametrize('field,value',[('human_review','APPROVED'),('origin','STATSBOMB'),('authority','VERIFIED_LABEL')])
def test_experimental_authority_never_fakes_human_approval(field,value):
 c=example();c[field]=value
 with pytest.raises(AssertionError):f.validate_example(c,{})

def test_host_binding_and_gold_are_not_model_inputs():
 c=example();payload=json.dumps(f.messages(c,[]))
 assert 'HOST-SECRET'not in payload and '"gold"'not in payload

def test_training_target_is_separate_from_question():
 c=example();assert f.target(c)=='{"task":"pressure","support":"answer","focus":"pressure_record"}'
 assert 'pressure_record'not in json.loads(f.messages(c,[])[1]['content'][-1]['text'])['question']

@pytest.mark.parametrize('key',['family','template','question_family'])
def test_real_split_groups_cannot_cross_partitions(key):
 a=example();b=deepcopy(a);b.update(id='other',split='evaluation',family='b',template='b',question_family='b');b[key]=a[key]
 with pytest.raises(AssertionError,match='LEAKAGE'):f.validate_splits([a,b],{})

def test_image_content_hash_prevents_renamed_file_leakage():
 a=example();a.update(scene_id='opaque-a',image_sha256='same')
 b=deepcopy(a);b.update(id='b',split='evaluation',family='b',template='b',question_family='b',scene_id='opaque-b')
 with pytest.raises(AssertionError,match='IMAGE_LEAKAGE'):f.validate_splits([a,b],{'opaque-a':{'sha256':'same'},'opaque-b':{'sha256':'same'}})

def test_explanation_requires_meaningful_target():
 c=example();c.update(track='explain',target='safe')
 with pytest.raises(AssertionError):f.validate_example(c,{})

def test_failed_attempts_consume_budget_and_cannot_retry(tmp_path,monkeypatch):
 monkeypatch.setattr(runtime,'AREA',tmp_path)
 p={'plan_id':'unit'};runtime.reserve(p,'base','one','generation',{'input':'one'})
 with pytest.raises(AssertionError,match='NO_RETRY'):runtime.reserve(p,'base','one','generation',{'input':'one'})
 assert len(list((tmp_path/'ledger').glob('*.json')))==1

def test_training_ledger_reserves_before_update(tmp_path,monkeypatch):
 monkeypatch.setattr(runtime,'AREA',tmp_path)
 r=runtime.reserve({'plan_id':'unit'},'train','one','optimizer',{'target_hash':'fake-control'})
 assert r['reserved_before_execution']and r['kind']=='optimizer'

def test_missing_scope_panel_is_invalid():
 c=example();c['packet']['scope']=['T1','T0']
 with pytest.raises(AssertionError):f.validate_example(c,{})

def test_old_runtime_output_directory_is_not_mutated():
 import run_balanced_multimodal as old
 assert old.AREA.name=='balanced_multimodal'
 assert runtime.native.AREA.name=='football_specialization'and runtime.native is not old

def test_frame_exists_is_not_observed_cohort_evidence():
 c=example();c['gold']['decision']={'task':'movement','support':'qualified','focus':'snapshot_comparison'}
 c['packet']['events']=[{'panel':'T0','frame':'available'}]
 assert f.source_support_problems(c)==['SNAPSHOT_COMPARISON_WITHOUT_TWO_OBSERVED_COHORTS']

def test_real_cohort_records_can_support_snapshot_comparison():
 c=example();c['gold']['decision']={'task':'movement','support':'qualified','focus':'snapshot_comparison'}
 c['packet']['scope']=['T0','T1']
 c['packet']['observed_cohorts']=[{'panel':'T0','availability':'AVAILABLE','positions':[]},{'panel':'T1','availability':'AVAILABLE','positions':[[2,3]]}]
 assert not f.source_support_problems(c)

def test_missing_camera_does_not_remove_carry_endpoint_fact():
 c=example();c['gold']['decision']={'task':'movement','support':'answer','focus':'actor_endpoints'}
 c['packet']['events']=[{'panel':'T0','action':'Carry','frame':'unavailable','endpoints':{'start':[0,0],'end':[2,3]}}]
 assert not f.source_support_problems(c)

def test_pass_endpoints_cannot_be_actor_displacement_supervision():
 c=example();c['gold']['decision']={'task':'movement','support':'answer','focus':'actor_endpoints'}
 c['packet']['events']=[{'panel':'T0','action':'Pass','endpoints':{'start':[0,0],'end':[2,3]}}]
 assert f.source_support_problems(c)==['ACTION_ENDPOINT_BINDING_UNAVAILABLE']
