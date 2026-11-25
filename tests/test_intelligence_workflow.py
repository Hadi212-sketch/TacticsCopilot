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


class ModeCModel:
    def __init__(self, response=None):
        self.response = response
        self.calls = []

    def request(self, operation, question, packet, image_path=None):
        from tacticscopilot.integration.mode_c_synthesis import reading_choices
        self.calls.append((operation, packet, image_path))
        if operation == 'route':
            return {'draft': '{"intent":"carry"}'}
        if isinstance(self.response, Exception):
            raise self.response
        return {'draft': self.response if self.response is not None else reading_choices(packet['synthesis'])[0]}


@pytest.mark.parametrize(('question', 'intent'), [
    ('What happened in this sequence?', 'result'),
    ('Explain how the defense broke down during this transition', 'result'),
    ('Summarize the spatial shift across Start, Middle, and End', 'result'),
    ('Walk me through this attack', 'result'),
    ('Summarize this transition from the regain to the shot', 'result'),
    ('How much space did the ball carrier have while carrying the ball?', 'carry'),
    ('How far did the pass travel?', 'pass_travel'),
    ('What does the passing lane look like?', 'pass_geometry'),
    ('What happened on the shot?', 'shot'),
    ('Was there pressing in the middle snapshot?', 'pressure'),
])
def test_assisted_mode_c_routes_clear_questions_before_the_model_can_narrow_them(engine, question, intent):
    app, records = engine
    if intent in ('pass_travel', 'pass_geometry'):
        event = records[1][2]
        event['type'] = {'id': 30, 'name': 'Pass'}
        event['pass'] = event.pop('carry')
    app.model = ModeCModel()
    data = anyio.run(app.run_assisted, 10, CID, question, 'C').safe()
    assert data['route']['intent'] == intent
    assert data['draft']['synthesis'] == 'EVIDENCE_BOUND_MODE_C'
    assert [call[0] for call in app.model.calls] == ['draft']
    assert app.model.calls[0][2] is not None
    if intent == 'pass_travel':
        assert 'recorded pass length was 1.00 pitch-map units' in data['draft']['draft']
    if intent == 'pass_geometry':
        assert 'cannot establish whether the passing lane was open' in data['draft']['draft']
    if intent == 'pressure':
        assert [panel['label'] for panel in app.model.calls[0][1]['synthesis']['panels']] == ['Middle']


def _transition_literature(passage_text):
    chunk = 'synthetic-reviewed-transition-excerpt'
    return dict(status='MATCH', warnings=[], semantic_entailment='NOT_EVALUATED', citations=[
        dict(title='Synthetic citation control', doi='10.3390/sports4040054', chunk_id=chunk,
             canonical_url='https://example.invalid/transition', references=[{'evidence_id': 'synthetic'}],
             semantic_status='TRACEABLE_SEMANTIC_REVIEW_REQUIRED', limitations=[], source_warnings=[], rights={}),
    ], passages=[dict(chunk_id=chunk, text=passage_text, scientific_status='REVIEW_REQUIRED', truncated=False)])


@pytest.mark.parametrize('relevant', [True, False])
def test_mode_c_weaves_scoped_visual_facts_and_only_admitted_research(engine, monkeypatch, relevant):
    import re
    app, _ = engine
    app.model = ModeCModel()
    phrase = ('A team responds after losing possession while it is repositioning itself defensively.'
              if relevant else 'An unrelated passage on training-load monitoring.')
    monkeypatch.setattr(app, '_literature', lambda _: _transition_literature(phrase))
    data = anyio.run(app.run_assisted, 10, CID, 'Explain how the defense broke down during this transition', 'C').safe()
    draft = data['draft']['draft']
    assert 'draft_fallback' not in data and data['draft']['visual_inspection']
    assert all(label.lower() in draft.lower() for label in ('Start', 'Middle', 'End'))
    assert 'The pitch views' in draft or 'In the pitch view' in draft
    assert 'pitch-map units' in draft
    assert 'camera-visible' in draft and 'anonymous' in draft and 'explain why' in draft
    assert 2 <= len(draft.split('\n\n')) <= 3
    assert len(re.split(r'(?<=\.)\s+(?=[A-Z])', draft)) >= 6
    available = [c['value'] for c in data['numeric_claims'] if c['availability'] == 'AVAILABLE']
    assert {'360'} | {str(v) if isinstance(v, int) else f'{v:.2f}' for v in available} >= set(
        re.findall(r'(?<!\w)\d+(?:\.\d+)?', draft))
    assert ('[L1]' in draft) is relevant
    assert ('strict match-context relevance threshold' in draft) is not relevant
    assert data['literature']['status'] == ('MATCH' if relevant else 'REJECTED_MATCH_CONTEXT_RELEVANCE')
    assert bool(data['literature']['citations']) is relevant


@pytest.mark.parametrize(('response', 'error'), [
    ('{"reading":"proximity","claim":"Player 99 caused the goal"}', 'MODE_C_READING_VALIDATION_FAILED'),
    ('{"reading":"invented","reading":"proximity"}', 'MODE_C_READING_VALIDATION_FAILED'),
    (ValueError('LOCAL_MODEL_TIMEOUT'), 'LOCAL_MODEL_TIMEOUT'),
    (ValueError('LOCAL_MODEL_UNAVAILABLE'), 'LOCAL_MODEL_UNAVAILABLE'),
])
def test_mode_c_rejects_unguarded_output_and_keeps_verified_facts(engine, response, error):
    app, _ = engine
    app.model = ModeCModel(response)
    result = anyio.run(app.run_assisted, 10, CID, 'What happened in this sequence?', 'C')
    data = result.safe()
    assert data['status'] == 'EVIDENCE_READY_AI_UNAVAILABLE'
    assert data['error'] == error and data['draft'] is None and 'draft_fallback' not in data
    assert data['numeric_claims'] and data['verified_direct_answer']
    assert result.png and len(app.model.calls) == 1


def test_mode_c_worker_startup_failure_keeps_sequence_facts(engine):
    app, _ = engine
    partials = []

    def offline():
        assert partials and partials[0]['numeric_claims']
        raise OSError('Worker executable unavailable')

    result = anyio.run(lambda: app.run_assisted(
        10, CID, 'What happened in this sequence?', 'C', ensure_model=offline, on_evidence=partials.append)).safe()
    assert result['error_stage'] == 'load_local_model' and result['draft'] is None
    assert result['status'] == 'EVIDENCE_READY_AI_UNAVAILABLE'
    assert result['numeric_claims'] == partials[0]['numeric_claims']


def test_mode_c_keeps_a_requested_count_in_the_draft(engine):
    app, _ = engine
    app.model = ModeCModel()
    data = anyio.run(app.run_assisted, 10, CID, 'How many defenders were visible?', 'C').safe()
    assert data['route']['intent'] == 'shape'
    assert data['draft']['structured_draft'] == {'reading': 'visibility'}
    assert 'opposing outfield players' in data['draft']['draft']
