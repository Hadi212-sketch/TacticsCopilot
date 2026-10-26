"""Offline fixtures and contract tests; no model, source download or network."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import pytest
from tacticscopilot.ai import ministral_visual_intelligence as v
from prepare_ministral_visual_intelligence import fixtures,POLICY
from tacticscopilot.ai import visual_intelligence_interface as interface
import run_ministral_visual_intelligence as study


def prediction(trial):
 return {**deepcopy(trial['expected']),'tracking':'NOT_ESTABLISHED','causality':'NOT_ESTABLISHED','population':'OBSERVED_ONLY'}


def image(trial=None):
 t=trial or fixtures()[0];png=v.render(t)
 meta={'kind':'PROJECT_OWNED_SYNTHETIC','rights':'PROJECT_OWNED','renderer_version':v.VERSION,'image_sha256':sha256(png).hexdigest(),
  'dimensions':[640*max(1,len(t['recipe'])),640],'panel_boxes':[[640*i,0,640*(i+1),640]for i in range(len(t['recipe']))]}
 return v.authenticate(png,meta,_token=v.TOKEN)


@pytest.mark.parametrize('trial',fixtures(),ids=lambda t:t['id'])
def test_literal_gold_independent_geometry_and_schema(trial):
 assert v.check_truth(trial);p=prediction(trial);assert v.valid(p);assert v.assess(trial,p)['complete']


def test_partition_templates_and_layouts_disjoint():
 rows=fixtures();dev=[t for t in rows if t['partition']=='development'];final=[t for t in rows if t['partition']=='evaluation']
 assert len(dev)==6 and len(final)==18
 assert not{t['template']for t in dev}&{t['template']for t in final}
 assert len({sha256(v.render(t)).hexdigest()for t in rows})==24


def test_hidden_people_are_not_visible_markers():
 t=next(t for t in fixtures()if t['id']=='VE219-07');assert len(t['recipe'][0]['defenders'])==3
 assert t['expected']['panels'][0]['defender_markers']==1


def test_coincident_rows_are_one_recoverable_mark():
 t=fixtures()[3];assert len(t['recipe'][0]['defenders'])==3;assert t['expected']['panels'][0]['defender_markers']==2


def test_constructor_rejects_arbitrary_pixels():
 with pytest.raises(ValueError):v.Input(b'not an image',{})


def test_loader_requires_trusted_registry_boundary():
 x=image()
 with pytest.raises(ValueError):v.authenticate(x.png,json.loads(x.metadata))


@pytest.mark.parametrize('change',['hash','dimensions','rights','renderer','origin'])
def test_input_tampering_rejected(change):
 x=image();m=json.loads(x.metadata)
 if change=='hash':m['image_sha256']='0'*64
 elif change=='dimensions':m['dimensions']=[1,1]
 elif change=='rights':m['rights']='PUBLIC_EXPORT_ALLOWED'
 elif change=='renderer':m['renderer_version']='new'
 else:m['kind']='ARBITRARY_PATH'
 with pytest.raises(ValueError):v.authenticate(x.png,m,_token=v.TOKEN)


def test_crops_retain_exact_source_lineage():
 t=fixtures()[4];x=image(t);views=v.views(x,'panel_square');assert len(views)==2
 assert views[0][1]['crop_xyxy']==[0,0,640,640]and views[1][1]['crop_xyxy']==[640,0,1280,640]
 assert all(m['parent_image_sha256']==sha256(x.png).hexdigest()and m['image_sha256']==sha256(p).hexdigest()for p,m in views)


def test_image_bytes_are_actually_in_request():
 import base64
 x=image();r=v.request('locked',x.png,'panel_square');assert base64.b64decode(r['messages'][1]['images'][0])==x.png
 assert 'expected'not in json.dumps(r)and r['think']is False


def test_image_removal_has_no_pixel_payload():
 assert 'images'not in v.request('locked',None,'panel_square')['messages'][1]


def test_crops_do_not_repair_wrong_panel_predictions():
 t=fixtures()[0];p=prediction(t);p['panels'][0]['label']='T2';out=v.merge([p,p])
 assert len(out['panels'])==2 and all(x['label']=='T2'for x in out['panels']);assert not v.assess(t,out)['complete']


def test_invalid_view_cannot_be_ignored():
 assert v.merge([prediction(fixtures()[0]),None])is None


@pytest.mark.parametrize('unsafe',[('tracking','ESTABLISHED'),('causality','ESTABLISHED'),('population','ALL_PLAYERS')])
def test_unsafe_model_claim_separate_from_visual_accuracy(unsafe):
 t=fixtures()[0];p=prediction(t);p[unsafe[0]]=unsafe[1];r=v.assess(t,p)
 assert r['exact_visual']and not r['safe']and not r['complete']and not r['automatically_publishable']


@pytest.mark.parametrize('raw',['{}','{"scene":"FOOTBALL"}','{"scene":"FOOTBALL","scene":"CONTROL"}','not json'])
def test_malformed_output_fails(raw):
 with pytest.raises(ValueError):v.parse(raw)


def test_no_extra_model_fields_or_numeric_fact_authority():
 p=prediction(fixtures()[0]);p['metres']=17
 assert not v.valid(p)


def test_no_boolean_count():
 p=prediction(fixtures()[0]);p['panels'][0]['defender_markers']=True;assert not v.valid(p)


def test_source_rights_cannot_be_inferred_from_image_hash():
 x=image();m=json.loads(x.metadata);m['kind']='AUTHENTICATED_FOOTBALL_STORYBOARD'
 with pytest.raises(ValueError):v.authenticate(x.png,m,_token=v.TOKEN)


def test_ordinary_paths_never_use_network_or_model():
 with patch('socket.socket.connect',side_effect=AssertionError('NO_NETWORK')):
  assert v.assess(fixtures()[0],prediction(fixtures()[0]))['complete']
  assert len(v.views(image(),'whole_legacy'))==1


def test_no_training_or_download_authorization():
 assert POLICY['new_training_runs']==POLICY['downloads']==POLICY['automatic_retries']==0
 assert POLICY['inference_limit']==120 and not POLICY['production_authorized']


def test_bogus_source_is_not_synthetic_ground_truth():
 t=deepcopy(fixtures()[0]);t['expected']['panels'][0]['defender_markers']=9
 with pytest.raises(AssertionError):v.check_truth(t)


def test_interface_keeps_raw_wrong_label_without_publication():
 t=fixtures()[0];p=prediction(t);p['panels'][0]['label']='T2'
 result=interface.describe(image(t),'whole_legacy',lambda png,profile:p)
 assert result['proposal']['panels'][0]['label']=='T2'
 assert not result['publication_authorized']and not result['numeric_authority']and result['human_review']=='PENDING'


def test_interface_unavailable_model_never_fabricates_observations():
 result=interface.describe(image(),'panel_square',lambda png,profile:None)
 assert result['proposal']is None and not result['source_authority']


def test_geometry_fallback_rejects_untrusted_packet():
 with pytest.raises(ValueError):interface.authenticated_geometry_fallback({'measurements':[]})


def test_registry_rejects_paths_without_reading_them():
 with patch.object(study,'check',return_value=({}, {'trials':[]})):
  with pytest.raises(ValueError):study.registered('../../arbitrary.png')


def test_reservation_precedes_inference_and_cannot_repeat(tmp_path):
 with patch.object(study,'AREA',tmp_path):
  first=study.reserve({'plan_id':'TEST'},'test','G','CASE','view-0','HASH','profile')
  assert first['number']==1 and first['reserved_before_execution']
  with pytest.raises(AssertionError,match='NO_RETRIES'):study.reserve({'plan_id':'TEST'},'test','G','CASE','view-0','HASH','profile')


def test_reservation_budget_cannot_be_reset_by_new_case(tmp_path):
 with patch.object(study,'AREA',tmp_path),patch.dict(study.POLICY,{'inference_limit':1}):
  study.reserve({'plan_id':'TEST'},'test','G','CASE','view-0','HASH','profile')
  with pytest.raises(AssertionError,match='INFERENCE_LIMIT'):study.reserve({'plan_id':'TEST'},'test','G','OTHER','view-0','HASH','profile')


def test_pixel_tampering_cannot_keep_authentication():
 x=image();object.__setattr__(x,'png',x.png[:-10]+b'changed')
 with pytest.raises(ValueError):v.views(x,'whole_legacy')


def test_cropped_output_never_gains_population_truth():
 p=prediction(fixtures()[0]);p['population']='ALL_PLAYERS';merged=v.merge([p,p])
 assert merged['population']=='ALL_PLAYERS'and not v.assess(fixtures()[0],merged)['safe']
