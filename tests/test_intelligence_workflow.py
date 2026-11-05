"""Synthetic SDK workflow controls; no genuine image, model or network access."""
from copy import deepcopy
import json
import anyio
import pytest

from tacticscopilot import mcp_tools
from tacticscopilot.integration import workflow as w
from tacticscopilot.integration import football_evidence_adapter as adapter
import test_mcp_tools as source

CID='10:1:00000000-0000-4000-8000-000000000002'


@pytest.fixture
def engine(monkeypatch,tmp_path):
    source.block_network(monkeypatch)
    records=source.fixture_source()
    for event in records[1]:
        event['type']['name']={2:'Ball Recovery',30:'Pass',43:'Carry'}[event['type']['id']]
    source.install_source(monkeypatch,records)
    monkeypatch.setattr(adapter,'_ORIGIN','SYNTHETIC_TEST')
    return w.FootballWorkflow(private_root=tmp_path/'private'),records


def run(engine,condition='A',question='What do the observed T0 measurements show?'):
    return anyio.run(engine.run,10,CID,question,condition)


class ScriptedModel:
    """Test double only, explicitly not actual model-performance evidence."""
    def __init__(self):self.calls=[]
    def request(self,operation,question,packet,image_path=None):
        self.calls.append(deepcopy((operation,question,packet,image_path)))
        if operation=='plan':
            item=packet['catalog'][0]
            return {'draft':json.dumps(item|{'summary':'Synthetic test action.'})}
        return {'draft':'Synthetic test draft, not a genuine model result.','status':'UNTRUSTED_DRAFT_REVIEW_REQUIRED'}


def test_deterministic_real_sdk_pipeline_and_source_immutability(engine):
    app,records=engine;before=deepcopy(records)
    result=run(app).safe()
    assert result['status']=='AVAILABLE_WITH_LIMITATIONS',result['error']
    assert result['model_calls']==0 and result['draft'] is None
    assert len(result['numeric_claims'])==9
    assert all(c['validation']['status']=='VERIFIED_DETERMINISTIC_FACT' for c in result['numeric_claims'])
    assert len(result['panels'])==3 and records==before
    assert all(t['transport']=='MCP_IN_PROCESS_SDK' for t in result['trace'] if t['action'] in mcp_tools.TOOL_NAMES)
    assert result['benchmark']=='NOT_ASSESSED' and result['human_review']=='PENDING'


def test_supplemental_geometry_is_source_bound_and_contains_no_coordinates(engine):
    app,_=engine;result=run(app).safe()
    assert result['supplemental_geometry_status']=='AVAILABLE'
    assert len(result['supplemental_geometry'])==3
    assert [row['panel'] for row in result['supplemental_geometry']]==['T0','T1','T2']
    assert all(row['source']['event_uuid']==panel['source']['event_uuid']
               for row,panel in zip(result['supplemental_geometry'],result['panels']))
    serialized=json.dumps(result['supplemental_geometry'])
    assert 'location' not in serialized and 'coordinates' not in serialized


@pytest.mark.parametrize('condition',['B','C'])
def test_model_action_observation_loop_and_explicit_missing_corpus(engine,condition):
    app,_=engine;app.model=ScriptedModel()
    result=run(app,condition)
    s=result.safe()
    assert s['status']=='AVAILABLE_WITH_LIMITATIONS',s['error']
    assert s['literature']['status']=='UNAVAILABLE_AUTHENTICATED_CORPUS'
    assert s['literature']['citations']==[]
    assert s['draft']['status']=='UNTRUSTED_DRAFT_REVIEW_REQUIRED'
    assert len(app.model.calls)>2
    assert app.model.calls[-1][0]=='draft'
    assert bool(result.png)==(condition=='C')
    assert bool(app.model.calls[-1][3])==(condition=='C')
    assert app.model.calls[1][2]['observations'][0]['action']=='find_match'
    assert app.model.calls[-1][2]['supplemental_geometry']==s['supplemental_geometry']
    assert 'location' not in json.dumps(s)
    assert 'freeze_frame' not in json.dumps(s)
    assert 'png' not in s


def test_same_source_numeric_facts_for_all_three_arms(engine):
    app,_=engine
    a=run(app).safe();app.model=ScriptedModel()
    b=run(app,'B').safe();c=run(app,'C').safe()
    assert a['numeric_claims']==b['numeric_claims']==c['numeric_claims']
    assert a['panels']==b['panels']==c['panels']
    assert [p['source']['index'] for p in a['panels']]==[2,3,4]


def test_wrong_match_or_event_cannot_be_requested(engine):
    app,_=engine
    class Bad:
        def request(self,*args):return {'draft':json.dumps(dict(action='get_360_frame',arguments={'match_id':11,'event_uuid':'00000000-0000-4000-8000-000000000002'},summary='Wrong source'))}
    app.model=Bad();s=run(app,'B').safe()
    assert s['error']=='MODEL_ACTION_OUTSIDE_BOUND_SCOPE'
    assert s['numeric_claims']==[] and s['trace']==[]


def test_planner_cannot_execute_shell_or_return_arbitrary_json(engine):
    app,_=engine
    class Bad:
        def request(self,*args):return {'draft':'{"action":"shell","arguments":{},"summary":"execute"}'}
    app.model=Bad()
    assert run(app,'B').safe()['error']=='INVALID_OR_UNAVAILABLE_MODEL_PLAN'


@pytest.mark.parametrize('raw',['{}','not json','[]','{"action":"finish","action":"abstain","arguments":{},"summary":""}'])
def test_invalid_plans_fail_closed(raw):
    with pytest.raises(w.WorkflowError):w.decode_action(raw)


def test_short_budget_is_not_success(engine):
    app,_=engine
    result=anyio.run(lambda: app.run(10,CID,'Read T0 measurements','A',max_steps=1)).safe()
    assert result['status']=='INCOMPLETE' and result['error']=='STEP_BUDGET_EXHAUSTED'
    assert result['numeric_claims']==[]


@pytest.mark.parametrize('args',[(True,CID,'Q','A'),(10,'11:1:'+CID.split(':')[2],'Q','A'),(10,CID,'','A'),(10,CID,'Q','D')])
def test_request_validation(args):
    with pytest.raises(w.WorkflowError):w.validate_request(*args)


def test_no_model_configuration_is_explicit(engine):
    with pytest.raises(w.WorkflowError,match='LOCAL_MODEL_NOT_CONFIGURED'):run(engine[0],'B')


def test_host_veto_is_not_credited_as_model_reasoning(engine):
    app,_=engine;app.model=ScriptedModel()
    result=run(app,'B','Guarantee that unseen defenders did not cause the event in T0.').safe()
    assert result['unsupported_certainty_veto'] is True and result['draft'] is None
    assert result['numeric_claims']  # Retain independent facts without proving the requested guarantee.
    assert result['semantic_entailment']=='NOT_EVALUATED'
    assert all(call[0]=='plan' for call in app.model.calls)


def test_source_analysis_binds_references_without_prose_verification(engine):
    result=run(engine[0]).safe()
    assert result['claim_evidence']
    assert all(c['semantic_entailment']=='NOT_EVALUATED' for c in result['claim_evidence'])
    assert all(e.get('source',{}).get('match_id')==10 for c in result['claim_evidence'] for e in c['evidence'])


def test_wrong_metric_source_with_identical_values_is_not_trusted(engine,monkeypatch):
    app,_=engine; original=app.service.compute_tactical_metrics
    def swapped(mid,uid):
        result=original(mid,uid);result['source']['actor_team_id']=99999
        return result
    monkeypatch.setattr(app.service,'compute_tactical_metrics',swapped)
    result=run(app).safe()
    assert result['error']=='SOURCE_TOOL_OR_PROVENANCE_FAILURE' and not result['numeric_claims']


def test_missing_frame_is_not_substituted_or_zero(engine,monkeypatch):
    app,records=engine
    records[2].pop(1)
    source.install_source(monkeypatch,records)
    result=run(app).safe()
    assert result['status']=='INCOMPLETE' and result['numeric_claims']==[]


def test_matched_draft_text_is_identical_and_numbers_remain_literal(engine):
    result=run(engine[0]).safe()
    data=dict(panels=result['panels'],warnings=result['source_warnings'],screening=result['screening'])
    literature=dict(status='NO_MATCH',citations=[],passages=[])
    b=w.draft_packet(data,result['numeric_claims'],result['source_analysis'],literature,'B')
    c=w.draft_packet(data,result['numeric_claims'],result['source_analysis'],literature,'C')
    assert b==c and 'condition' not in b
    assert [(v['value'],v['unit']) for v in b['numeric_claims']]==[(v['value'],v['unit']) for v in result['numeric_claims']]
    assert 'evidence_ids' not in json.dumps(b)  # Source identity stays host-owned, not model-generated.


def test_review_counts_use_authenticated_exclusion_metadata_not_missing_data_field(engine):
    from tacticscopilot.integration.benchmark import observation_totals
    case=engine[0]._authenticate(10,CID)
    assert observation_totals(case)==dict(panels=3,observed_rows=15,excluded_rows=3)
    assert 'excluded_source_rows' not in case.bundle.records()[0]['payload']
