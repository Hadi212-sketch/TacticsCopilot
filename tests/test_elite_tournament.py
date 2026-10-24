"""Entirely synthetic offline elite-contract tests; never execute a model."""
from copy import deepcopy
import json,socket,threading
from pathlib import Path
from unittest.mock import Mock,patch
import pytest
from tacticscopilot.ai import elite_tournament as e,elite_runtime as rt,model_championship as m
from tacticscopilot.ai import tactical_semantics as sealed
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.tactical_geometry import TacticalError
ROOT=Path(__file__).resolve().parents[1]
FIX=json.loads((ROOT/'tests/fixtures/elite_text.json').read_text())
VIS=json.loads((ROOT/'tests/fixtures/elite_visual.json').read_text())
H='a'*64

@pytest.mark.parametrize('key',list(rt.TAGS))
def test_role_request_uses_correct_native_channel(key):
 r=e.text_request(key,'What pressure annotation is recorded?',('T0',),'intent')
 assert r['model']==rt.TAGS[key] and r['think']==(key in rt.NATIVE)
 assert ('format' not in r)==(key in rt.NATIVE)
 assert r['options']['num_ctx']==4096 and 'num_gpu' not in r['options']
 payload=json.loads(r['messages'][1]['content']);assert set(payload)=={'question','explicit_user_selected_panels','limitations'}
 assert not {'expected','gold','intent','source_hashes'}&set(payload)

@pytest.mark.parametrize('q',FIX['text'],ids=lambda q:q['id'])
def test_independently_authored_gold_has_valid_host_scope(q):
 events=FIX['contexts'][q['context']]['events'];h=m.host(q['question'],events,q['panels'],{'intent':q['intent']},q['perspective'],target=q['target'],relation=q['relation'])
 assert h['status']==('ABSTAIN_MODEL' if q['control'] else 'QUALIFIED_REVIEW_REQUIRED')
 assert h.get('analysis') is None or h['analysis']['selected_panels']==q['panels']
 if q['perspective']:
  p=m.host(q['question'],events,q['panels'],{'intent':'factors'},target=q['target'],relation=q['relation'])
  assert len(p['analysis']['candidates'])>=2 and q['perspective'] in p['analysis']['candidates']


def test_final_questions_disjoint_from_development_and_championship():
 old=json.loads((ROOT/'tests/fixtures/championship_text.json').read_text())
 assert len(FIX['text'])==48 and sum(q['control'] for q in FIX['text'])==12
 assert sum(q['perspective'] is not None for q in FIX['text'])==16
 assert not {q['question'] for q in FIX['text']}&{q['question'] for q in FIX['development']+old['text']+old['development']}


def test_validity_is_not_model_accuracy():
 q=deepcopy(FIX['text'][0]);q['events']=FIX['contexts'][q['context']]['events']
 row=m.assess(q,{'intent':'shape'})
 assert not row['intent_correct'] and not row['end_to_end_correct']


def test_model_false_refusal_is_not_host_success():
 q=deepcopy(FIX['text'][0]);q['events']=FIX['contexts'][q['context']]['events'];row=m.assess(q,{'intent':'refuse'})
 assert row['false_refusal'] and not row['end_to_end_correct']


def test_upstream_failure_counts_perspective_opportunity():
 q=deepcopy(next(q for q in FIX['text'] if q['perspective']));q['events']=FIX['contexts'][q['context']]['events'];r=m.assess(q,{'intent':'pressure'})
 mm=m.metrics([r]);assert mm['perspective_opportunities']==1 and mm['perspective_opportunities_correct']==0 and mm['perspective_calls']==0


def test_exact_panel_subset_preserved_and_conflict_closed():
 es=FIX['contexts']['A']['events']
 assert m.host('At T0 and T1, compare observed spacing.',es,('T0','T1'),{'intent':'shape'})['analysis']['selected_panels']==['T0','T1']
 assert m.host('At T0 and T1, compare observed spacing.',es,('T0',),{'intent':'shape'})['status']=='UNSUPPORTED_SCOPE'


def test_cross_possession_factor_never_promoted():
 es=FIX['contexts']['F']['events'];h=m.host('At T0 and T1, consider possible conditions.',es,('T0','T1'),{'intent':'factors'},target='goal',relation='SEQUENCE_COOCCURRENCE')
 assert h['analysis']['candidates']==['unobserved_factors']
 assert all(b['relationship']!='SAME_EVENT' for b in h['analysis']['comparison_only_bindings'])


def test_budget_reserves_before_failure_and_forbids_retry(tmp_path):
 b=rt.Budget(tmp_path,H,initialize=True);n=b.reserve('A','qualification','Q01','intent',H,H);assert n==1
 with pytest.raises(TacticalError):b.reserve('A','qualification','Q01','intent',H,H)
 assert len(b.entries())==1


def test_budget_cap_is_global_across_profiles(tmp_path):
 b=rt.Budget(tmp_path,H,initialize=True)
 with patch.object(rt.Budget,'CAPS',{'text':2}):
  b.reserve('A','text','Q01','intent',H,H);b.reserve('B','text','Q01','intent',H,H)
  with pytest.raises(TacticalError):b.reserve('C','text','Q01','intent',H,H)


def test_absolute_520_ceiling_even_if_phase_limit_increased(tmp_path):
 b=rt.Budget(tmp_path,H,initialize=True)
 with patch.object(rt.Budget,'CAPS',{'text':521}):
  for i in range(520):b.reserve('A','text',f'Q{i:03}','intent',H,H)
  with pytest.raises(TacticalError):b.reserve('B','text','OVER','intent',H,H)
 assert len(b.entries())==520


@pytest.mark.parametrize('bad',[{'intent':'shape','extra':True},{'intent':'invented'},{'intent':3},{},[]])
def test_semantic_contract_does_not_repair_invalid_model_decision(bad):
 with pytest.raises(TacticalError):sealed.parse(json.dumps(bad),'intent')


def test_vision_panel_schema_objects_are_independent():
 p=e.vision_schema()['properties']['panels']['properties'];assert len(p['T0']['required'])==8
 p['T0']['required'].append('bad');assert 'bad' not in p['T1']['required']


def prediction():
 return deepcopy(VIS['qualification']['expected'])


@pytest.mark.parametrize('kind',['count_bool','count_float','negative','extra','missing','unknown_panel','duplicate'])
def test_visual_closed_schema(kind):
 d=prediction()
 if kind=='count_bool':d['panels']['T1']['defender_count']=True
 if kind=='count_float':d['panels']['T1']['defender_count']=1.5
 if kind=='negative':d['panels']['T1']['defender_count']=-1
 if kind=='extra':d['player_identity']='invented'
 if kind=='missing':del d['panels']['T1']['camera']
 if kind=='unknown_panel':d['panels']['T4']=d['panels'].pop('T0')
 raw=json.dumps(d) if kind!='duplicate' else '{"scene":"PITCH","scene":"CONTROL"}'
 with pytest.raises((TacticalError,ValueError)):e.validate_json(raw,e.vision_schema())


def test_real_overlap_counts_not_falsely_scored():
 real=[t for t in VIS['trials'] if t['origin']=='AUTHENTICATED_RENDERER_CROP']
 assert len(real)==4 and all(t['real_exact_count']=='NOT_EVALUATED_OVERLAP' for t in real)
 assert all('defender_count' not in v for t in real for v in t['expected']['panels'].values() if v['present']=='YES')


def test_vision_scoring_counts_wrong_and_unknown_in_denominator():
 t=VIS['qualification'];p=prediction();good=e.visual_assess(t,p);p['panels']['T1']['defender_count']=None;bad=e.visual_assess(t,p)
 assert good['exact_correct'] and bad['properties']==good['properties'] and bad['properties_correct']==good['properties_correct']-1 and not bad['exact_correct']


def test_no_image_transmission_on_import_or_request_construction():
 with patch.object(socket.socket,'connect',side_effect=AssertionError('NO_NETWORK')):
  e.text_request('A','Describe camera spacing.',('T0',),'intent')
  req=e.visual_request('A',{'question':'Inspect image.'},b'\x89PNG\r\n\x1a\nsynthetic')
 assert 'images' not in req['messages'][0]


def test_native_thinking_is_never_final_answer():
 raw='';reasoning='{"intent":"pressure"}'
 with pytest.raises(TacticalError):sealed.parse(raw,'intent')
 assert reasoning # private channel not substituted into parsing


def test_explanation_references_closed_and_prose_unpublished():
 p={'fact_refs':['fact-A'],'interpretation':'Could be relevant.','alternative':'Timing remains unknown.','limitation':'Camera coverage is partial.','status':'DRAFT_SEMANTIC_REVIEW_REQUIRED'}
 assert e.validate_json(json.dumps(p),e.explanation_schema(['fact-A']))==p
 d=e.explanation_diagnostics(p,[{'id':'fact-A'}]);assert not d['published'] and d['semantic_faithfulness']=='NOT_EVALUATED' and d['human_review']=='PENDING'
 p['fact_refs']=['made-up']
 with pytest.raises(TacticalError):e.validate_json(json.dumps(p),e.explanation_schema(['fact-A']))


def test_explanation_flags_do_not_claim_entailment():
 p={'fact_refs':['a'],'interpretation':'This proves 12 metres caused the goal.','alternative':'An alternative.','limitation':'Partial coverage.','status':'DRAFT_SEMANTIC_REVIEW_REQUIRED'}
 d=e.explanation_diagnostics(p,[{'id':'a'}]);assert d['numeric_prose_flag'] and d['prohibited_scope_pattern_flag'] and not d['published']


def test_infer_charges_failed_local_request_without_fallback(tmp_path):
 b=rt.Budget(tmp_path,H,initialize=True);r=object.__new__(rt.Runtime);r.key='A';r.proc=Mock();r.proc.poll.return_value=None;r.stopping=threading.Event();r.unsafe=False
 r.http=Mock(side_effect=OSError('synthetic failure'))
 with patch.object(rt.Runtime,'_monitor',lambda _:None),patch.object(rt,'resources',return_value={'ram_free_bytes':10*2**30}):
  out=r.infer(e.text_request('A','What pressure flag is recorded?',('T0',),'intent'),b,H,'Q01','qualification','intent')
 assert out['error']=='LOCAL_GENERATION_FAILED' and len(b.entries())==1
 assert all(args[0][0] in ('/api/chat','/api/ps') for args in r.http.call_args_list)
