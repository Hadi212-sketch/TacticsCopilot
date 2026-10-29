"""Bounded local ReAct research workflow over the unchanged football tools.

Operational action summaries are visible; no private model reasoning is requested.
Models never supply source records, trusted pins, metric values or file paths.
"""
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import time

from mcp import Client

from tacticscopilot import mcp_tools, storyboard
from tacticscopilot.mcp_server import create_server, SCHEMAS,DESCRIPTIONS
from tacticscopilot.ai.case_evidence import authenticate_case, AuthenticatedCase
from tacticscopilot.ai.literature_evidence_adapter import TrustedLiteratureCorpus, AdapterError
from tacticscopilot.ai.retrieval_index import verify_corpus, RetrievalError
from tacticscopilot.ai.evidence_contracts import canonical
from tacticscopilot.ai import evidence_binding, case_evidence
from tacticscopilot.integration.football_evidence_adapter import TrustedFootballArtifacts
from .agent_tools import create_agent_server,LITERATURE_SCOPE

VERSION='local-react-research-v1'
ROOT=Path(__file__).resolve().parents[3]
LIMITATIONS=[
    'Camera-observed anonymous rows are not the complete team.',
    'Separate snapshots do not establish continuous tracking or persistent identity.',
    'Distance is not pressure or proof of pressure absence; no causal effect is established.',
    'Source-coordinate units are not automatically metres.',
    'Machine screening is not benchmark approval; human review remains pending.',
    'Model prose is an untrusted draft, never verified by a numeric match.',
    'Literature is context requiring relevance and entailment review, not event proof.',
    'Football images and source content stay inside trusted local processing.',
]
ACTIONS=tuple(SCHEMAS)+('search_tactical_literature','validate_evidence','finish','abstain')


class WorkflowError(ValueError): pass


def require(value,code):
    if not value: raise WorkflowError(code)


def decode_action(raw):
    def unique(pairs):
        result={}
        for k,v in pairs:
            require(k not in result,'DUPLICATE_ACTION_FIELD'); result[k]=v
        return result
    require(type(raw) is str and len(raw)<=4096,'ACTION_SIZE')
    try: action=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,TypeError): raise WorkflowError('INVALID_MODEL_ACTION') from None
    require(type(action) is dict and set(action)=={'action','arguments','summary'},'INVALID_MODEL_ACTION')
    require(action['action'] in ACTIONS and type(action['arguments']) is dict
            and type(action['summary']) is str and len(action['summary'])<=240,'INVALID_MODEL_ACTION')
    return action


def validate_request(match_id,candidate_id,question,condition):
    require(type(match_id) is int and 1<=match_id<=99999999,'INVALID_MATCH')
    require(type(candidate_id) is str and re.fullmatch(str(match_id)+r':[1-4]:[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}',candidate_id), 'INVALID_CANDIDATE')
    require(type(question) is str and 0<len(question.strip())<=1000 and not any(ord(x)<32 and x not in '\n\t' for x in question),'INVALID_QUESTION')
    require(condition in ('A','B','C'),'INVALID_CONDITION')


def readable_scope(question):
    """Explicit presentation aliases only; no guessed temporal relationships."""
    return re.sub(r'\b(start|middle|end)\s+(?:snapshot|view|moment)\b',
        lambda m:{'start':'T0','middle':'T1','end':'T2'}[m[1].lower()],question,flags=re.I)


def draft_packet(data,numeric,analysis,literature,condition):
    """Bounded local projection: values stay literal, full references stay host-owned."""
    panels={p['source']['event_uuid']:p['panel'] for p in data['panels']}
    require(condition in ('B','C'),'GENAI_CONDITION_REQUIRED')
    return dict(
        panels=[{**{k:p[k] for k in ('panel','action','pressure','outcome','availability')},
                 'index':p['source']['index'],'timestamp':p['source']['timestamp']} for p in data['panels']],
        numeric_claims=[dict(panel=panels[c['source']['event_uuid']],
            **{k:c[k] for k in ('metric_key','value','unit','availability')}) for c in numeric],
        literature=dict(status=literature['status'],
            citations=[dict(alias='L'+str(i+1),title=c['title'],doi=c['doi'],limitations=c.get('limitations',[]),
                            source_warnings=c.get('source_warnings',[])) for i,c in enumerate(literature['citations'])],
            passages=[dict(alias='L'+str(i+1),text=p['text'],scientific_status=p['scientific_status'],
                           truncated=p['truncated']) for i,p in enumerate(literature.get('passages',[]))],
            warnings=literature.get('warnings',[]),semantic_entailment='NOT_EVALUATED'),
        source_analysis=dict(selected_panels=analysis['selected_panels'],outcomes=analysis['outcomes'],
            causal_certainty=analysis['causal_certainty'],attacking_success=analysis['attacking_success'],
            claim_types=[dict(kind=c['kind'],status=c['status']) for c in analysis['claims']]),
        limitations=LIMITATIONS,source_warnings=data['warnings'],strict_screen=data['screening']['strict_status'])


@dataclass(frozen=True)
class LocalResult:
    """PNG is host-only; safe() explicitly omits it and all local paths."""
    _summary: bytes
    png: bytes|None=None

    def safe(self): return json.loads(self._summary)


class FootballWorkflow:
    def __init__(self, *, model=None, repository_root=ROOT, corpus_root=None, service=None, private_root=None):
        self.model=model
        self.root=Path(repository_root).resolve()
        self.corpus_root=Path(corpus_root).resolve() if corpus_root else self.root
        self.service=service if service is not None else mcp_tools.FootballTools()
        self.private_root=Path(private_root) if private_root else self.root/'.local_corpus/prototype'

    def _authenticate(self,match_id,candidate_id,visual=False):
        return authenticate_case(TrustedFootballArtifacts(self.service),match_id,
                                 candidate_id=candidate_id,include_visual=visual)

    def _image(self,match_id,candidate_id):
        a=self.service.authenticated_local_artifacts(match_id,candidate_id=candidate_id)
        from tacticscopilot.evidence_view import build_evidence_view
        from tacticscopilot.metrics import compute_panel_metrics
        views=tuple(build_evidence_view(match_id,e,f) for e,f in zip(a.events,a.frames))
        metrics=tuple(compute_panel_metrics(v) for v in views)
        result=storyboard.render_storyboard(views,metrics,context=a.context)
        return result.png

    def _display_panels(self,match_id,candidate_id):
        """Local browser presentation only; never replaces the VLM/evidence PNG."""
        from tacticscopilot.evidence_view import build_evidence_view
        from tacticscopilot.metrics import compute_panel_metrics
        from tacticscopilot.presentation import render_snapshots
        from tacticscopilot.match_browser import source_clock
        a=self.service.authenticated_local_artifacts(match_id,candidate_id=candidate_id)
        views=tuple(build_evidence_view(match_id,e,f) for e,f in zip(a.events,a.frames))
        metrics=tuple(compute_panel_metrics(v) for v in views)
        return render_snapshots(views,metrics,context=a.context,
            match_clocks={e['id']:source_clock(e) for e in a.events})

    def _literature(self,query):
        try:
            corpus=TrustedLiteratureCorpus(self.corpus_root)
            results=corpus.search(query,'BM25',3)
            chunks,_=verify_corpus(self.corpus_root)
            by_id={c['chunk_id']:c for c in chunks}
            # Private host-to-local-worker passages only; never MCP responses.
            passages=[]; citations=[]
            for hit in results['results']:
                chunk=by_id[hit['chunk_id']]
                passages.append(dict(chunk_id=hit['chunk_id'],text=chunk['text'][:1200],
                    scientific_status='REVIEW_REQUIRED',truncated=len(chunk['text'])>1200))
                citations.append({**{k:deepcopy(hit[k]) for k in ('title','doi','canonical_url','chunk_id','references','semantic_status')},
                    'limitations':deepcopy(hit['source_limitations']),
                    'source_warnings':deepcopy(hit['source_extraction_warnings']),
                    'rights':deepcopy(hit['source_rights'])})
            return dict(status=results['status'],citations=citations,passages=passages,
                        warnings=results['warnings']+['BOUNDED_PASSAGE_EXCERPTS_NOT_COMPLETE_ARTICLES'],
                        semantic_entailment='NOT_EVALUATED')
        except (AdapterError,RetrievalError,OSError,KeyError,ValueError):
            return dict(status='UNAVAILABLE_AUTHENTICATED_CORPUS',citations=[],passages=[],
                        warnings=['AUTHENTICATED_CORPUS_UNAVAILABLE'],
                        semantic_entailment='NOT_EVALUATED')

    async def run(self,match_id,candidate_id,question,condition='A', *, max_steps=14,on_progress=None):
        validate_request(match_id,candidate_id,question,condition)
        require(type(max_steps) is int and 1<=max_steps<=18,'INVALID_STEP_BUDGET')
        require(condition=='A' or self.model is not None,'LOCAL_MODEL_NOT_CONFIGURED')
        started=time.monotonic(); trace=[]; completed=set(); case=None; image=None
        literature={'status':'NOT_REQUESTED','citations':[],'passages':[]}
        metrics={}; frames={}; validated=False; aborted=None; model_calls=0
        analysis=None; claim_evidence=[]; source_veto=False
        def search_local():
            nonlocal literature
            literature=self._literature(question)
            return {k:v for k,v in literature.items() if k!='passages'}

        def validate_local(intent):
            nonlocal analysis,claim_evidence,source_veto
            require(type(case) is AuthenticatedCase,'AUTHENTICATED_CASE_REQUIRED')
            numeric=case.bundle.safe_summary()['numeric_claims']
            require(all(c['availability']!='AVAILABLE' or c['validation']['status']=='VERIFIED_DETERMINISTIC_FACT' for c in numeric),'NUMERIC_VALIDATION_FAILED')
            by_uid={p['source']['event_uuid']:p for p in case.summary()['panels']}
            require(set(metrics)==set(by_uid) and set(frames)==set(by_uid),'MISSING_SELECTED_OBSERVATIONS')
            for claim in numeric:
                original=metrics[claim['source']['event_uuid']]['metrics'][claim['metric_key']]
                require((claim['value'],claim['unit'],claim['availability'])==(original['value'],original['unit'],original['status']),'METRIC_SNAPSHOT_CHANGED')
            summary=case.summary()
            try: scope=evidence_binding.selected_panels(question)
            except ValueError as exc:
                if str(exc)!='EXPLICIT_PANEL_SCOPE_REQUIRED':raise
                scope=('T0','T1','T2')  # Explicit selected-candidate scope; no identity continuity.
            selected=[p for p in summary['panels'] if p['panel'] in scope]
            evidence_binding.validate_temporal_roles(question,selected)
            analysis=evidence_binding.analyze(selected,evidence_binding.BindingSpec(scope),intent)
            claim_evidence=case_evidence.attach_claims(case,analysis)
            source_veto=evidence_binding.safety_veto(question) or intent in ('refuse','outside')
            return dict(status='EXACT_TYPED_NUMERIC_CHECKS_PASSED',model_intent=intent,
                source_claim_types=[c['kind'] for c in analysis['claims']],unsupported_certainty_veto=source_veto,
                semantic_entailment='NOT_EVALUATED',benchmark='NOT_ASSESSED')

        async with Client(create_agent_server(self.service,search_local,validate_local)) as client:
            listing=await client.list_tools()
            require(tuple(t.name for t in listing.tools)==mcp_tools.TOOL_NAMES+('search_tactical_literature','validate_evidence'),'MCP_REGISTRATION_CHANGED')
            for step in range(max_steps):
                uid=[p['source']['event_uuid'] for p in case.summary()['panels']] if case else []
                pending=[]
                if 'find_match' not in completed: pending=[('find_match',{'match_id':match_id,'limit':1})]
                elif 'find_transition_events' not in completed: pending=[('find_transition_events',{'match_id':match_id,'limit':20})]
                else:
                    for u in uid:
                        if u not in frames: pending.append(('get_360_frame',{'match_id':match_id,'event_uuid':u}))
                        if u in frames and u not in metrics: pending.append(('compute_tactical_metrics',{'match_id':match_id,'event_uuid':u}))
                    if condition=='C' and image is None: pending.append(('render_tactical_storyboard',{'match_id':match_id,'candidate_id':candidate_id}))
                    if condition!='A' and 'search_tactical_literature' not in completed: pending.append(('search_tactical_literature',{}))
                    if not pending and not validated:
                        intents=('shape','pressure','defender_motion','carry','pass_travel','pass_geometry','result','factors','refuse','outside')
                        pending=[('validate_evidence',{'intent':intent}) for intent in intents]
                    if not pending and validated: pending=[('finish',{})]
                catalog=[dict(action=n,arguments=a) for n,a in pending]+[dict(action='abstain',arguments={})]
                state=dict(condition=condition,match_id=match_id,candidate_id=candidate_id,
                    selected_event_uuids=uid,catalog=catalog,
                    tool_contracts=DESCRIPTIONS|{'search_tactical_literature':'Retrieve authenticated local literature context. Unavailable context never creates a citation.',
                        'validate_evidence':'Validate exact original numbers and source references; semantic interpretation remains review-required.'},
                    observations=[{k:r[k] for k in ('action','observation')} for r in trace[-8:]],
                    source_restrictions=LIMITATIONS)
                if condition=='A':
                    action=dict(action=pending[0][0],arguments=pending[0][1],summary='Deterministic evidence workflow; no model.')
                    summary_authority='HOST_DETERMINISTIC_DESCRIPTION';protocol='DETERMINISTIC'
                else:
                    try:
                        generated=self.model.request('plan',question,state)
                        model_calls+=1; action=decode_action(generated['draft'])
                        summary_authority=generated.get('summary_authority','MODEL_OPERATIONAL_SUMMARY')
                        protocol=generated.get('planning_protocol','UNCONSTRAINED_TEST_OR_EXTERNAL_HOST')
                    except (ValueError,KeyError,TypeError):
                        aborted='INVALID_OR_UNAVAILABLE_MODEL_PLAN'; break
                name,args=action['action'],action['arguments']
                if name=='abstain': aborted='MODEL_ABSTAINED'; break
                if not any(n==name and a==args for n,a in pending):
                    aborted='MODEL_ACTION_OUTSIDE_BOUND_SCOPE'; break
                tick=time.monotonic()
                if name=='finish': break
                if on_progress:on_progress(dict(action=name,status='RUNNING',step=step+1))
                try:
                    if name in SCHEMAS:
                        response=await client.call_tool(name,args)
                        payload=response.structured_content
                        require(type(payload) is dict and payload.get('scope')==mcp_tools.SCOPE,'MCP_SCOPE_CHANGED')
                        require(payload.get('ok') is True,'FOOTBALL_TOOL_UNAVAILABLE')
                        value=payload['result']
                        if name=='find_transition_events':
                            # Independent host authentication; never a model-supplied artifact.
                            case=self._authenticate(match_id,candidate_id)
                            observation=dict(candidate_id=candidate_id,source_revision=case.summary()['source_revision'],
                                selected_event_uuids=[p['source']['event_uuid'] for p in case.summary()['panels']],
                                strict_screen=case.summary()['screening']['strict_status'],benchmark='NOT_ASSESSED')
                        elif name=='get_360_frame':
                            expected=next(p['source'] for p in case.summary()['panels'] if p['source']['event_uuid']==args['event_uuid'])
                            require(value.get('view_version')=='0.1-evidence-view.1' and value.get('coordinates_exported') is False
                                and all(value['source'].get(k)==expected[k] for k in ('match_id','event_uuid','index','period','timestamp','actor_team_id')),'FRAME_SOURCE_MISMATCH')
                            frames[args['event_uuid']]=value
                            observation=dict(event_uuid=args['event_uuid'],observed_defenders=value['observed_defending_outfield_count'],
                                source_review_required=value['source_review_required'])
                        elif name=='compute_tactical_metrics':
                            expected=next(p['source'] for p in case.summary()['panels'] if p['source']['event_uuid']==args['event_uuid'])
                            require(value.get('metric_version')=='0.1-panel-metrics.1'
                                and value.get('evidence_view_version')=='0.1-evidence-view.1'
                                and all(value['source'].get(k)==expected[k] for k in ('match_id','event_uuid','index','period','timestamp','actor_team_id')),'METRIC_SOURCE_MISMATCH')
                            metrics[args['event_uuid']]=value
                            observation=dict(event_uuid=args['event_uuid'],
                                metrics={k:{n:v[n] for n in ('status','value','unit')} for k,v in value['metrics'].items()},
                                source_issue_codes=value['source_issue_codes'])
                        elif name=='render_tactical_storyboard':
                            image=self._image(match_id,candidate_id)
                            require(sha256(image).hexdigest()==value['png_sha256'],'RENDER_SNAPSHOT_CHANGED')
                            observation=dict(rendered_locally=True,png_sha256=value['png_sha256'],image_exported=False)
                        else: observation=dict(matches=value['matches'])
                    else:
                        response=await client.call_tool(name,args)
                        payload=response.structured_content
                        require(type(payload) is dict and payload.get('scope')==(LITERATURE_SCOPE if name=='search_tactical_literature' else mcp_tools.SCOPE)
                                and payload.get('ok') is True,'LOCAL_TOOL_UNAVAILABLE')
                        observation=payload['result']
                        if name=='validate_evidence':validated=True
                    completed.add(name)
                    trace.append(dict(step=step+1,action=name,arguments=deepcopy(args),
                        summary=action['summary'],observation=observation,seconds=time.monotonic()-tick,
                        selection='DETERMINISTIC' if condition=='A' else 'LOCAL_MODEL',
                        summary_authority=summary_authority,planning_protocol=protocol,
                        eligible_action_count=len(pending),transport='MCP_IN_PROCESS_SDK'))
                    if on_progress:on_progress(dict(action=name,status='DONE',step=step+1))
                except (ValueError,KeyError,TypeError,OSError):
                    aborted='SOURCE_TOOL_OR_PROVENANCE_FAILURE'; break
            else: aborted='STEP_BUDGET_EXHAUSTED'
        data=case.summary() if case else None
        numeric=case.bundle.safe_summary()['numeric_claims'] if validated else []
        draft=None
        if condition!='A' and not aborted and validated and not source_veto:
            packet=draft_packet(data,numeric,analysis,literature,condition)
            path=None
            if image is not None:
                self.private_root.mkdir(parents=True,exist_ok=True)
                path=self.private_root/('storyboard-'+sha256(image).hexdigest()+'.png')
                if path.exists(): require(path.read_bytes()==image,'LOCAL_IMAGE_COLLISION')
                else:
                    with path.open('xb') as output: output.write(image)
            try:
                draft=self.model.request('draft',question,packet,str(path) if path else None)
                model_calls+=1
            except (ValueError,KeyError,TypeError): aborted='LOCAL_DRAFT_UNAVAILABLE'
        result=dict(version=VERSION,status='AVAILABLE_WITH_LIMITATIONS' if validated and not aborted else 'INCOMPLETE',
            condition=condition,question=question,match_id=match_id,candidate_id=candidate_id,
            source_revision=mcp_tools.REVISION,trace=trace,numeric_claims=numeric,
            authentication_reference={k:data[k] for k in ('records_sha256','authentication_sha256')} if data else None,
            panels=data['panels'] if data else [],screening=data['screening'] if data else None,
            literature={k:v for k,v in literature.items() if k!='passages'},
            draft=draft,model_calls=model_calls,model_quality='NOT_QUALIFIED_FOR_INTERFACE_HANDOFF' if self.model else 'NOT_USED',
            source_analysis=analysis,claim_evidence=claim_evidence,unsupported_certainty_veto=source_veto,
            benchmark='NOT_ASSESSED',human_review='PENDING',semantic_entailment='NOT_EVALUATED',
            limitations=LIMITATIONS,source_warnings=data['warnings'] if data else [],
            error=aborted,seconds=time.monotonic()-started,
            image=dict(available=image is not None,sha256=sha256(image).hexdigest() if image else None,
                       transmission='LOCAL_BROWSER_ONLY_NOT_MCP_OR_EXTERNAL_AI'))
        return LocalResult(canonical(result),image)

    async def run_assisted(self,match_id,candidate_id,question,condition='C',*,on_progress=None,on_evidence=None):
        """Evidence-first product path, distinct from experimental autonomous run().

        Required factual retrieval is host orchestration. The local model chooses
        a bounded analytical intent and drafts after genuine SDK observations.
        No failed model decision is replaced by an invented successful decision.
        """
        validate_request(match_id,candidate_id,question,condition)
        if condition=='A':return await self.run(match_id,candidate_id,question,'A',on_progress=on_progress)
        require(self.model is not None,'LOCAL_MODEL_NOT_CONFIGURED')
        started=time.monotonic()
        result=(await self.run(match_id,candidate_id,'What do the observed T0, T1 and T2 measurements show?','A',on_progress=on_progress)).safe()
        result.update(condition=condition,question=question,execution='MODEL_ROUTED_HOST_ORCHESTRATED',model_calls=0,
                      model_quality='NOT_QUALIFIED_FOR_INTERFACE_HANDOFF')
        if result['status']!='AVAILABLE_WITH_LIMITATIONS':return LocalResult(canonical(result))
        if on_evidence:on_evidence(deepcopy(result))
        image=None;literature={'status':'NOT_REQUESTED','citations':[],'passages':[]}
        progress_steps={}
        def progress(name,status='RUNNING'):
            if status=='RUNNING':progress_steps[name]=len(result['trace'])+1
            if on_progress:on_progress(dict(action=name,status=status,step=progress_steps[name]))
        try:
            progress('route_question')
            route=self.model.request('route',question,dict(panels=[
                {k:p[k] for k in ('panel','action','pressure','outcome','availability')} for p in result['panels']],
                observations_available=True))
            result['model_calls']+=1
            def unique(pairs):
                d={}
                for k,v in pairs:
                    require(k not in d,'DUPLICATE_INTENT');d[k]=v
                return d
            choice=json.loads(route['draft'],object_pairs_hook=unique)
            require(type(choice) is dict and set(choice)=={'intent'} and choice['intent'] in
                ('shape','pressure','defender_motion','carry','pass_travel','pass_geometry','result','factors','refuse','outside','abstain'),
                'INVALID_MODEL_INTENT')
            progress('route_question','DONE')
            result['route']=dict(intent=choice['intent'],selection='LOCAL_MODEL',protocol='NATIVE_INTENT_ENUM')
            require(choice['intent']!='abstain','MODEL_ABSTAINED')
            case=self._authenticate(match_id,candidate_id)
            require({k:case.summary()[k] for k in ('records_sha256','authentication_sha256')}==result['authentication_reference'],
                'AUTHENTICATED_SNAPSHOT_CHANGED')
            def search():
                nonlocal literature
                literature=self._literature(question)
                return {k:v for k,v in literature.items() if k!='passages'}
            def validate(intent):
                scoped_question=readable_scope(question)
                try:scope=evidence_binding.selected_panels(scoped_question)
                except ValueError as exc:
                    if str(exc)!='EXPLICIT_PANEL_SCOPE_REQUIRED':raise
                    scope=('T0','T1','T2')
                selected=[p for p in case.summary()['panels'] if p['panel'] in scope]
                evidence_binding.validate_temporal_roles(scoped_question,selected)
                analysis=evidence_binding.analyze(selected,evidence_binding.BindingSpec(scope),intent)
                result['source_analysis']=analysis
                result['claim_evidence']=case_evidence.attach_claims(case,analysis)
                result['unsupported_certainty_veto']=evidence_binding.safety_veto(question) or intent in ('refuse','outside')
                return dict(status='EXACT_TYPED_NUMERIC_CHECKS_PASSED',model_intent=intent,
                    source_claim_types=[c['kind'] for c in analysis['claims']],
                    unsupported_certainty_veto=result['unsupported_certainty_veto'],
                    semantic_entailment='NOT_EVALUATED',benchmark='NOT_ASSESSED')
            async with Client(create_agent_server(self.service,search,validate)) as client:
                calls=[('search_tactical_literature',{}),('validate_evidence',{'intent':choice['intent']})]
                if condition=='C':calls.append(('render_tactical_storyboard',{'match_id':match_id,'candidate_id':candidate_id}))
                for name,args in calls:
                    progress(name);tick=time.monotonic()
                    response=await client.call_tool(name,args);payload=response.structured_content
                    require(type(payload) is dict and payload.get('ok') is True,'LOCAL_TOOL_UNAVAILABLE')
                    if name=='render_tactical_storyboard':
                        image=self._image(match_id,candidate_id)
                        require(sha256(image).hexdigest()==payload['result']['png_sha256'],'RENDER_SNAPSHOT_CHANGED')
                    result['trace'].append(dict(step=len(result['trace'])+1,action=name,arguments=args,
                        summary='Required local evidence operation.',observation=payload['result'],
                        selection='MODEL_ROUTED_HOST_ORCHESTRATED' if name=='validate_evidence' else 'HOST_REQUIRED_PREREQUISITE',
                        transport='MCP_IN_PROCESS_SDK',summary_authority='HOST_OPERATIONAL_DESCRIPTION',
                        planning_protocol='EVIDENCE_FIRST_ASSISTED',eligible_action_count=1,seconds=time.monotonic()-tick))
                    progress(name,'DONE')
            result['literature']={k:v for k,v in literature.items() if k!='passages'}
            if not result['unsupported_certainty_veto']:
                data=dict(panels=result['panels'],warnings=result['source_warnings'],screening=result['screening'])
                packet=draft_packet(data,result['numeric_claims'],result['source_analysis'],literature,condition)
                path=None
                if image:
                    self.private_root.mkdir(parents=True,exist_ok=True)
                    path=self.private_root/('storyboard-'+sha256(image).hexdigest()+'.png')
                    if path.exists():require(path.read_bytes()==image,'LOCAL_IMAGE_COLLISION')
                    else:
                        with path.open('xb') as f:f.write(image)
                progress('draft_explanation')
                result['draft']=self.model.request('draft',question,packet,str(path) if path else None)
                result['model_calls']+=1
                require(type(result['draft'].get('draft')) is str and bool(result['draft']['draft'].strip()),'EMPTY_MODEL_DRAFT')
                progress('draft_explanation','DONE')
            result.update(status='AVAILABLE_WITH_LIMITATIONS',error=None)
        except (ValueError,KeyError,TypeError,OSError):
            result.update(status='EVIDENCE_READY_AI_UNAVAILABLE',error='AI_STAGE_UNAVAILABLE',draft=None)
        result.update(seconds=time.monotonic()-started,image=dict(available=image is not None,
            sha256=sha256(image).hexdigest() if image else None,transmission='LOCAL_BROWSER_ONLY_NOT_MCP_OR_EXTERNAL_AI'))
        return LocalResult(canonical(result),image)
