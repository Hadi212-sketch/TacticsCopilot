"""Project-owned offline pictures and fake adapters; no genuine model invocation."""
from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
import base64
import json
from pathlib import Path
import socket
import struct
import subprocess
import urllib.request

import pytest
import requests

from test_football_evidence_adapter import setup as football_setup
import test_football_evidence_adapter as football_fixture
from tacticscopilot.ai import local_visual_grounding as v
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai import evidence_contracts as c
from tacticscopilot import mcp_tools

REAL_INIT=v.LocalVisionRuntime.__init__
REAL_REQUEST=v.LocalVisionRuntime.request
REAL_GENERATE=v.LocalVisionRuntime.generate


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def blocked(*args,**kwargs):raise AssertionError("OFFLINE_VISUAL_TEST_ONLY")
    for owner,name in ((socket.socket,"connect"),(socket.socket,"connect_ex"),(urllib.request,"urlopen"),
                       (requests.sessions.Session,"request"),(v.LocalVisionRuntime,"__init__"),
                       (v.LocalVisionRuntime,"generate"),(v.LocalVisionRuntime,"request")):
        monkeypatch.setattr(owner,name,blocked)


@pytest.fixture
def store(tmp_path):
    subprocess.run(["git","init","-q",str(tmp_path)],check=True)
    (tmp_path/".gitignore").write_text('/.local_corpus/\n',encoding='utf-8')
    return LocalCorpusStore(tmp_path)


def response(panel="T0"):
    return {"panels":[{"panel":panel,"plotted_markers":"YES","camera_region":"YES","label_readable":"YES","display_ambiguous":"NO"}],
        "recognizable_football_panel":"YES","uncertainty":"PRESENT"}


class FakeVision:
    identity={"backend":"SYNTHETIC_TEST_ONLY","model":"INVENTED_NOT_QWEN_EXECUTION"}
    def __init__(self,value=None,error=None):self.value=value or response();self.error=error
    def generate(self,request,config):
        if self.error:raise self.error
        return {"message":{"content":self.value if type(self.value) is str else json.dumps(self.value)},"eval_count":1,"prompt_eval_count":1}


@pytest.mark.parametrize("identifier,count,label",[("S01",5,"T0"),("S02",3,"T1"),("S03",2,"UNKNOWN"),("S04",0,"UNKNOWN"),("S05",0,"T2")])
def test_known_synthetic_marker_counts_and_labels(monkeypatch,identifier,count,label):
    from matplotlib.axes import Axes
    original=Axes.scatter;calls=[]
    def capture(ax,x,y,*args,**kwargs):calls.append((list(x),list(y)));return original(ax,x,y,*args,**kwargs)
    monkeypatch.setattr(Axes,"scatter",capture)
    image=v.synthetic_image(identifier)
    assert len(calls)==count
    if identifier=="S01":assert calls==[([2],[2]),([4],[3]),([5],[6]),([8],[2]),([10],[5])]
    assert image.metadata()["allowed_panels"]==[label]
    assert struct.unpack('>II',image._png[16:24])==(720,480)
    assert v.verify_input(image)["rights"]=="PROJECT_OWNED"


def test_unknown_fixture_and_arbitrary_paths_rejected():
    with pytest.raises(v.VisualError):v.synthetic_image('C:/untrusted/image.png')
    with pytest.raises(v.VisualError):v.verify_input('image.png')
    with pytest.raises(v.VisualError):v.verify_input(b'untrusted-image')
    with pytest.raises(v.VisualError):v.TrustedVisualInput(b'fake',{})


def test_input_immutability_and_independent_metadata():
    image=v.synthetic_image('S01');original=image.metadata();copy=image.metadata();copy['rights']='PUBLIC'
    assert image.metadata()==original
    with pytest.raises(FrozenInstanceError):image._png=b'changed'
    assert 'PNG' not in repr(image) and 'image_sha256' not in repr(image)


@pytest.mark.parametrize('field',('_png','_metadata','binding_id'))
def test_input_tampering_fails(field):
    image=v.synthetic_image('S01')
    object.__setattr__(image,field,b'changed' if field!='binding_id' else '0'*64)
    with pytest.raises(v.VisualError):v.verify_input(image)


def test_exact_authenticated_bytes_are_the_only_model_image():
    image=v.synthetic_image('S01');request=v.make_visual_request(image)
    assert base64.b64decode(request['messages'][1]['images'][0])==image._png
    assert request['model']=='qwen3-vl:2b-instruct'
    assert set(request['messages'][1])=={'role','content','images'}
    assert 'source_panels' not in json.dumps(request) and 'literature' not in request['messages'][1]['content']
    assert request['format']==v.schema()


def test_valid_visual_description_is_not_verified(store,capsys):
    image=v.synthetic_image('S01');record=v.generate_visual(image,FakeVision(),store=store)
    assert record['status']=='DRAFT_VISUAL_REVIEW_REQUIRED'
    assert record['execution_kind']=='SYNTHETIC_TEST_ADAPTER'
    assert record['human_review']=='PENDING' and record['semantic_faithfulness']=='NOT_EVALUATED'
    assert record['external_ai_transmission']=='NOT_AUTHORIZED'
    safe=v.safe_summary(record);serialized=json.dumps(safe)
    assert not {'request','raw_response','output','image_metadata'}.intersection(safe)
    assert base64.b64encode(image._png).decode() not in serialized
    assert 'VERIFIED_DETERMINISTIC_FACT' not in serialized
    assert capsys.readouterr().out==''
    path=store.path('visual_pilot/records/'+record['record_id']+'.json')
    original=path.read_bytes()
    with pytest.raises(Exception):store.write_json('visual_pilot/records/'+record['record_id']+'.json',{'changed':True})
    assert path.read_bytes()==original


@pytest.mark.parametrize('mutation',[
    lambda p:p.update(cause='attack succeeded'),lambda p:p.update(player_identity='Defender X'),
    lambda p:p.update(value=7),lambda p:p.update(unit='metres'),lambda p:p.update(pressure='NONE'),
    lambda p:p.update(citations=['invented']),lambda p:p.update(status='VERIFIED_DETERMINISTIC_FACT'),
    lambda p:p.update(uncertainty='NONE'),lambda p:p.pop('uncertainty'),lambda p:p.update(panels=[]),
    lambda p:p['panels'][0].update(panel='T9'),lambda p:p['panels'][0].update(panel='T1'),
    lambda p:p['panels'][0].update(plotted_markers='player number seven moved'),
    lambda p:p['panels'][0].update(camera_region=0),lambda p:p['panels'][0].pop('display_ambiguous'),
    lambda p:p['panels'][0].update(trajectory='tracked'),lambda p:p.update(whole_team_compact=True),
])
def test_forbidden_or_incomplete_visual_outputs(mutation):
    p=response();mutation(p)
    with pytest.raises(v.VisualError):v.parse_description(json.dumps(p),v.synthetic_image('S01'))


@pytest.mark.parametrize('raw',['{broken','[]','null','{"panels":[],"panels":[]}','x'*4097])
def test_malformed_or_oversized_json(raw):
    with pytest.raises(v.VisualError):v.parse_description(raw,v.synthetic_image('S01'))


def test_unknown_is_explicit_uncertainty():
    p=response('UNKNOWN')
    for key in v.ATTRIBUTES:p['panels'][0][key]='UNKNOWN'
    assert v.parse_description(json.dumps(p),v.synthetic_image('S01'))==p


@pytest.mark.parametrize('error',[TimeoutError('private prompt must not appear'),ConnectionError('private image must not appear')])
def test_timeout_or_unavailable_no_fallback(store,error,capsys):
    record=v.generate_visual(v.synthetic_image('S01'),FakeVision(error=error),store=store)
    assert record['status']=='UNAVAILABLE' and record['output'] is None
    assert record['validation_errors']==['LOCAL_VISION_UNAVAILABLE']
    assert 'private' not in json.dumps(v.safe_summary(record))
    assert capsys.readouterr().out==''


def test_malformed_response_rejected_privately(store):
    record=v.generate_visual(v.synthetic_image('S01'),FakeVision('{bad'),store=store)
    assert record['status']=='REJECTED' and record['human_review']=='PENDING'


def test_record_hash_tampering_is_rejected(store):
    record=v.generate_visual(v.synthetic_image('S01'),FakeVision(),store=store);record['human_review']='COMPLETED'
    with pytest.raises(v.VisualError):v.safe_summary(record)


@pytest.mark.parametrize('field,value',[('human_review','COMPLETED'),('status','VERIFIED_DETERMINISTIC_FACT'),
    ('scientific_status','VERIFIED'),('semantic_faithfulness','VERIFIED'),('external_ai_transmission','AUTHORIZED'),
    ('benchmark_status','APPROVED')])
def test_rehashed_record_cannot_promote_review_or_permissions(store,field,value):
    record=v.generate_visual(v.synthetic_image('S01'),FakeVision(),store=store)
    record[field]=value
    record['record_id']=config_hash({k:x for k,x in record.items() if k!='record_id'})
    with pytest.raises(v.VisualError):v.safe_summary(record)


@pytest.mark.parametrize('endpoint',['https://api.example.com','http://localhost:11436','http://127.0.0.1:11434','http://127.0.0.1:11436/evil'])
def test_no_remote_or_alternative_endpoint(endpoint):
    with pytest.raises(v.VisualError,match='ONLY_FIXED_VISION_LOOPBACK_ALLOWED'):
        REAL_INIT(object.__new__(v.LocalVisionRuntime),Path.cwd(),endpoint=endpoint)


@pytest.mark.parametrize('kwargs',[{'num_predict':500},{'num_gpu':0},{'seed':999},{'temperature':False},{'num_thread':True}])
def test_unreviewed_config_fails(kwargs):
    with pytest.raises(v.VisualError):v.VisualConfig(**kwargs)


def test_fixed_case_rejects_untrusted_provider_and_new_candidate():
    for provider,match,cid in ((object(),v.MID,v.CID),(None,10,v.CID),(None,v.MID,'substituted')):
        with pytest.raises(v.VisualError):v.authenticate_storyboard(provider,match,cid)


@pytest.fixture
def rendered(football_setup,monkeypatch):
    provider=football_setup[0];monkeypatch.setattr(v,'CID',football_fixture.CID)
    bundle=provider.build(10,candidate_id=football_fixture.CID,include_visual=True)
    artifacts=provider._football.authenticated_local_artifacts(10,candidate_id=football_fixture.CID)
    views=[v.build_evidence_view(10,e,f) for e,f in zip(artifacts.events,artifacts.frames)]
    rendered=v.storyboard.render_storyboard(views,[v.metrics.compute_panel_metrics(view) for view in views],context=artifacts.context)
    visual=next(r for r in bundle.records() if r['category']=='VISUAL');data=[r for r in bundle.records() if r['category']=='DATA']
    return rendered,visual,data


def test_internal_synthetic_binding_control(rendered):
    v._check_render_binding(*rendered)


@pytest.mark.parametrize('kind',['image','renderer','panel-order','source','camera'])
def test_wrong_image_provenance_or_panels(rendered,kind):
    image,visual,data=deepcopy(rendered)
    if kind=='image':image=replace(image,png=image.png+b'changed')
    elif kind=='renderer':image.provenance['renderer_version']='fabricated'
    elif kind=='panel-order':image.provenance['panels'][0],image.provenance['panels'][1]=image.provenance['panels'][1],image.provenance['panels'][0]
    elif kind=='source':data[0]['payload']['source']['event_uuid']='00000000-0000-4000-8000-000000000099'
    elif kind=='camera':visual['payload']['panels'][0]['camera_polygon_sha256']='0'*64
    with pytest.raises((v.VisualError,c.ContractError)):v._check_render_binding(image,visual,data)


def test_original_scientific_and_mcp_code_unchanged():
    assert mcp_tools.TOOL_NAMES==('find_match','find_transition_events','get_360_frame','compute_tactical_metrics','render_tactical_storyboard')
    root=Path(__file__).resolve().parents[1]
    baseline='0bf7e3dfa5ccfae5f05a3a39d39e62ecacd5becf'
    names=(
        'src/tacticscopilot/data/__init__.py',
        'src/tacticscopilot/selection.py',
        'src/tacticscopilot/spatial.py',
        'src/tacticscopilot/evidence_view.py',
        'src/tacticscopilot/metrics.py',
        'src/tacticscopilot/storyboard.py',
        'src/tacticscopilot/mcp_tools.py',
        'src/tacticscopilot/integration/football_evidence_adapter.py',
    )
    for name in names:
        original=subprocess.check_output(['git','show',baseline+':'+name],cwd=root)
        assert original== (root/name).read_bytes().replace(b'\r\n',b'\n'),name


def test_independent_property_comparison_counts():
    from smoke_local_visual_grounding import compare_properties
    expected={'recognizable_football_panel':'YES','panels':[{'panel':'T0','plotted_markers':'YES','camera_region':'NO'}]}
    actual=response();actual['panels'][0]['plotted_markers']='UNKNOWN'
    result=compare_properties(actual,expected)
    assert result=={'correct':2,'incorrect':1,'unknown':1,'not_scored':False,'mismatched_fields':['panel-0-plotted_markers','panel-0-camera_region']}


def test_review_template_is_blank_and_independent(store):
    from smoke_local_visual_grounding import review_entry
    record=v.generate_visual(v.synthetic_image('S01'),FakeVision(),store=store)
    before=deepcopy(record);template=review_entry(record)
    assert template['decision']=='PENDING' and template['reviewer_code'] is None
    assert len(template['criteria'])==5 and set(template['criteria'].values())=={'UNJUDGED'}
    template['criteria']['VISIBLE_FEATURE_FAITHFULNESS']='PASS'
    assert record==before and record['human_review']=='PENDING'


@pytest.mark.parametrize('route',['/api/pull','/api/create','/api/delete','https://external.invalid/api/chat'])
def test_inference_runtime_has_no_download_or_external_route(route):
    with pytest.raises(v.VisualError,match='VLM_ROUTE_FORBIDDEN'):
        REAL_REQUEST(object.__new__(v.LocalVisionRuntime),route)


def test_missing_runtime_does_not_issue_request():
    runtime=object.__new__(v.LocalVisionRuntime);runtime.proc=None
    with pytest.raises(v.VisualError,match='VLM_NOT_RUNNING'):
        REAL_GENERATE(runtime,{},v.VisualConfig())


@pytest.mark.parametrize('mutation',[{'model':'remote-model'},{'done':False},{'done_reason':'length'},{'eval_count':0},{'prompt_eval_count':0}])
def test_wrong_or_incomplete_local_execution_is_rejected(mutation):
    from types import SimpleNamespace
    runtime=object.__new__(v.LocalVisionRuntime);runtime.proc=SimpleNamespace(poll=lambda:None)
    reply={'model':v.MODEL,'done':True,'done_reason':'stop','eval_count':3,'prompt_eval_count':10}
    reply.update(mutation);runtime.request=lambda *args,**kwargs:reply
    with pytest.raises(v.VisualError,match='VLM_EXECUTION_INCOMPLETE'):
        REAL_GENERATE(runtime,{'model':v.MODEL},v.VisualConfig())
