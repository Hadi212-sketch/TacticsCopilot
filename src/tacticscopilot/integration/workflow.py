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
from .mode_c_synthesis import research_query, screen_literature, synthesis_packet, render_synthesis

VERSION='local-react-research-v1'
ROOT=Path(__file__).resolve().parents[3]
# Bounded original excerpts leave room for the existing model's answer budget.
LOCAL_LITERATURE_EXCERPT_CHARACTERS=600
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


def validate_request(match_id,candidate_id,question,condition, *, allow_full_match=False):
    require(type(match_id) is int and 1<=match_id<=99999999,'INVALID_MATCH')
    if candidate_id is not None or not allow_full_match:
        require(type(candidate_id) is str and re.fullmatch(str(match_id)+r':[1-4]:[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}',candidate_id), 'INVALID_CANDIDATE')
    require(type(question) is str and 0<len(question.strip())<=1000 and not any(ord(x)<32 and x not in '\n\t' for x in question),'INVALID_QUESTION')
    require(condition in ('A','B','C'),'INVALID_CONDITION')


def readable_scope(question):
    """Explicit presentation aliases only; no guessed temporal relationships."""
    return re.sub(r'\b(start|middle|end)\s+(?:snapshot|view|moment)\b',
        lambda m:{'start':'T0','middle':'T1','end':'T2'}[m[1].lower()],question,flags=re.I)


def broad_sequence_intent(question):
    """Keep explicit overviews on the recorded actions across the selected panels."""
    text = re.sub(r'[^a-z0-9]+', ' ', question.lower()).strip()
    scope = (r'(?:(?:this|the|selected|whole|entire) )*'
             r'(?:sequence|transition|attack|actions|moments|play|spatial (?:shift|change\w*))')
    if re.search(r'\b(?:summari[sz]e|describe|explain|review|walk me through) ' + scope + r'\b'
                 r'|\b(?:explain )?how the defen[cs]\w* (?:broke down|shifted|recovered)\b'
                 r'|\bhow (?:did|does) ' + scope + r' (?:unfold|develop)\w*\b'
                 r'|\bwhat actions were recorded\b', text):
        return 'result'
    if re.fullmatch(r'what happened(?: (?:here|(?:in|during) ' + scope + r'|across the snapshots))?', text):
        return 'result'
    return None


def explicit_action_intent(question):
    """Resolve clear requests that otherwise compete with a more generic model label."""
    text = re.sub(r'[^a-z0-9]+', ' ', question.lower()).strip()
    domains = {
        'carry': r'\bcarrying (?:the )?ball\b|\b(?:space|room)\b.{0,45}\b(?:ball carrier|carry)\b',
        'shot': r'\b(?:shot|shots|shooting)\b',
        'pass_geometry': r'\b(?:passing lane|pass lane|pass options|passing options|pass geometry|passing corridor)\b',
        'pass_travel': r'\b(?:how far|where did)\b.{0,35}\bpass\b|\bpass (?:endpoints|travel distance)\b',
        'pressure': r'\b(?:pressing|under pressure|pressure marker|pressure annotation)\b',
        'shape': r'\b(?:how many|number of|count of)\b.{0,50}\b(?:defenders?|opponents?)\b',
    }
    matches = [intent for intent, pattern in domains.items() if re.search(pattern, text)]
    return matches[0] if len(matches) == 1 else None


def verified_visible_defender_count_answer(question,numeric_claims):
    """Build a narrow, deterministic answer from authenticated visible-count metrics.

    This is a host-rendered fact fallback for direct count questions, not model
    prose and not a count of the complete defending team.
    """
    text=re.sub(r'[^a-z0-9]+',' ',question.casefold()).strip()
    asks_count=bool(re.search(r'\bhow many\b',text) or re.search(r'\b(?:number|count) of\b',text))
    asks_defenders=bool(re.search(r'\b(?:defend\w*|defender\w*|opponent\w*|opposing players)\b',text))
    if (not (asks_count and asks_defenders)
            or re.search(r'\b(?:pressure|pressing|near|nearby|close|distance|lane|unseen|invisible|whole|entire|team|cause|tracking)\b',text)):
        return None
    labels=('at the start','in the middle','at the end')
    rows=[c for c in numeric_claims if c.get('metric_key')=='observed_defending_outfield_count']
    values=[];refs=[]
    for i,label in enumerate(labels):
        claim=rows[i] if i<len(rows) else None
        source=claim.get('source') if type(claim) is dict else None
        available=(type(claim) is dict and claim.get('availability')=='AVAILABLE'
                   and claim.get('unit')=='observed_rows' and type(claim.get('value')) is int
                   and claim['value']>=0 and type(source) is dict
                   and type(source.get('event_uuid')) is str)
        if available:
            values.append(f"{claim['value']} {label}")
            refs.append({k:source[k] for k in ('match_id','event_uuid','index','period','timestamp','dataset_revision') if k in source})
        else:values.append(f"unavailable {label}")
    if not refs:return dict(status='UNAVAILABLE',text='The selected source does not provide a reliable count of visible opposing players for these moments.',
        metric_key='observed_defending_outfield_count',unit='visible outfield players',source_references=[],
        authority='HOST_RENDERED_FROM_AUTHENTICATED_METRIC',benchmark_eligibility='NOT_ASSESSED')
    listed=', '.join(values[:2])+(' and '+values[2] if len(values)>2 else '')
    return dict(status='AVAILABLE' if len(refs)==3 else 'PARTIAL',
        text=(f"The camera shows {listed}. This counts opposing outfield players visible in each saved view, "
              "not the full defending team; players outside the camera view may also be on the pitch."),
        metric_key='observed_defending_outfield_count',unit='visible outfield players',source_references=refs,
        authority='HOST_RENDERED_FROM_AUTHENTICATED_METRIC',benchmark_eligibility='NOT_ASSESSED')


def verified_plain_language_answer(question,panels,numeric_claims,trace):
    """Answer common factual questions from authenticated, non-coordinate evidence.

    This is a bounded UI answer layer, not generated prose or a new football
    metric. It answers only questions whose meaning maps to existing source
    annotations or measurements. Spatial claims remain camera-local.
    """
    if type(question) is not str or type(panels) is not list:
        return None
    text=re.sub(r'[^a-z0-9]+',' ',question.casefold()).strip()
    refs={p.get('source',{}).get('event_uuid'):p for p in panels
          if type(p) is dict and type(p.get('source')) is dict}
    by_uid={}
    for row in trace if type(trace) is list else []:
        if type(row) is dict and row.get('action')=='get_360_frame' and type(row.get('observation')) is dict:
            observation=row['observation']
            if type(observation.get('event_uuid')) is str:
                by_uid[observation['event_uuid']]=observation
    ordered=[p for p in panels if type(p) is dict]
    ordered.sort(key=lambda p:('T0','T1','T2').index(p['panel']) if p.get('panel') in ('T0','T1','T2') else 3)
    labels=('at the start','in the middle','at the end')
    source_refs=[p['source'] for p in ordered if type(p.get('source')) is dict]
    source_warnings=[{'panel':p.get('panel'),'codes':by_uid.get(p.get('source',{}).get('event_uuid'),{}).get('source_issue_codes',[])}
                     for p in ordered if by_uid.get(p.get('source',{}).get('event_uuid'),{}).get('source_review_required')]

    def result(status,answer,*,metric_key=None,unit=None,limitations=()):
        return {'status':status,'text':answer,'metric_key':metric_key,'unit':unit,
            'source_references':source_refs,'authority':'HOST_RENDERED_FROM_AUTHENTICATED_SOURCE',
            'benchmark_eligibility':'NOT_ASSESSED','limitations':list(limitations),
            'source_warnings':source_warnings}

    # User-facing shortcut: answer camera-visible opponent counts, even if the
    # local language model fails before writing its draft.
    count=verified_visible_defender_count_answer(question,numeric_claims)
    if count is not None:
        return {**count,'authority':'HOST_RENDERED_FROM_AUTHENTICATED_METRIC',
                'source_warnings':source_warnings}

    if any(word in text.split() for word in ('critical','important')) or 'key moment' in text or 'big moment' in text:
        return result('NOT_SUPPORTED',
            'This sequence has no objective “critical moment” score. I can report recorded actions and match events, but the data does not rank how important a moment was.',
            limitations=('No criticality label or score is present in this dataset.',
                         'Importance is a human interpretation, not a verified source fact.'))

    if re.search(r'\b(pressure|pressed|pressing)\b',text):
        if not ordered:return result('UNAVAILABLE','The selected event annotations are unavailable.')
        grouped={key:[] for key in ('RECORDED_TRUE','RECORDED_FALSE','NOT_RECORDED','UNAVAILABLE')}
        phase_labels=('Start','Middle','End')
        for i,p in enumerate(ordered):
            code=p.get('pressure')
            grouped[code if code in grouped else 'UNAVAILABLE'].append(phase_labels[i] if i<len(phase_labels) else 'this view')
        def phase_names(items):
            return items[0] if len(items)==1 else ' and '.join(items) if len(items)==2 else ', '.join(items[:-1])+', and '+items[-1]
        if len(grouped['NOT_RECORDED'])==len(ordered):
            answer='No pressure marker was recorded for any of the three selected actions.'
        elif len(grouped['RECORDED_TRUE'])==len(ordered):
            answer='The source marked all three selected actions as under pressure.'
        elif len(grouped['RECORDED_FALSE'])==len(ordered):
            answer='None of the three selected actions was marked as under pressure. That does not prove no opponent applied pressure.'
        else:
            parts=[]
            if grouped['RECORDED_TRUE']:parts.append('marked under pressure at '+phase_names(grouped['RECORDED_TRUE']))
            if grouped['RECORDED_FALSE']:parts.append('not marked under pressure at '+phase_names(grouped['RECORDED_FALSE']))
            if grouped['NOT_RECORDED']:parts.append('no pressure marker recorded at '+phase_names(grouped['NOT_RECORDED']))
            if grouped['UNAVAILABLE']:parts.append('pressure data unavailable at '+phase_names(grouped['UNAVAILABLE']))
            answer='Pressure markers: '+'; '.join(parts)+'.'
        return result('AVAILABLE',answer+' This is a source annotation, not a measurement of every nearby opponent.',
            limitations=('A false or missing marker does not prove that no opponent applied pressure.',))

    asks_count=bool(re.search(r'\bhow many\b|\bnumber of\b|\bcount of\b',text))
    asks_visible=bool(re.search(r'\bvisible\b|\bin the camera\b|\bshown\b',text))
    asks_near=bool(re.search(r'\b(around|near|nearby|close to)\b',text))
    asks_keeper=bool(re.search(r'\b(goalkeeper|goalie|keeper)\b',text))
    if asks_keeper and (asks_visible or asks_count or re.search(r'\b(can i see|could i see|can we see|was there|is there|available)\b',text)):
        rows=[]
        for i,p in enumerate(ordered):
            observation=by_uid.get(p.get('source',{}).get('event_uuid'),{})
            keepers=observation.get('observed_goalkeepers')
            if type(keepers) is not dict:
                rows.append(f"{labels[i]}: unavailable")
                continue
            same=keepers.get('same_event_actor_team');opponent=keepers.get('opponent_to_event_actor')
            if type(same) is not int or type(opponent) is not int:
                rows.append(f"{labels[i]}: unavailable")
            elif asks_count:
                rows.append(f"{labels[i]}: {same} for the event actor's team and {opponent} for the opposing team")
            else:
                rows.append(f"{labels[i]}: {'yes' if same or opponent else 'no goalkeeper marker is visible'}")
        available=sum('unavailable' not in row for row in rows)
        status='AVAILABLE' if available==len(ordered) and bool(ordered) else 'PARTIAL' if available else 'UNAVAILABLE'
        return result(status,'Goalkeeper markers inside each camera view: '+'; '.join(rows)+'. A “no” means no goalkeeper marker is visible in that frame; it does not mean the goalkeeper was absent from the pitch.',
            limitations=('Goalkeeper counts use source flags on camera-observed rows only.',))

    if asks_count and (asks_near or re.search(r'\b(players?|people)\b',text)) and (asks_visible or asks_near or 'defending' in text or 'action player' in text):
        rows=[]
        for i,p in enumerate(ordered):
            observation=by_uid.get(p.get('source',{}).get('event_uuid'),{})
            visible=observation.get('observed_player_count')
            teammates=observation.get('observed_teammate_count')
            opponents=observation.get('observed_opponent_count')
            if any(type(v) is not int for v in (visible,teammates,opponents)):
                rows.append(f"{labels[i]}: unavailable")
            else:
                rows.append(f"{labels[i]}: {visible} visible player markers total ({teammates} on the event actor's team, {opponents} opponents)")
        available=sum('unavailable' not in row for row in rows)
        status='AVAILABLE' if available==len(ordered) and bool(ordered) else 'PARTIAL' if available else 'UNAVAILABLE'
        tail=(' “Around” has no defined distance radius here, so these are all camera-visible markers, not a count within a chosen distance.'
              if asks_near else ' This is a camera-visible count, not everyone on the pitch.')
        return result(status,'The camera shows '+'; '.join(rows)+'.'+tail,
            metric_key='camera_observed_player_count',unit='visible player markers',
            limitations=('Anonymous rows are not persistent player identities.','Players outside the camera view may still be on the pitch.'))

    if re.search(r'\b(nearest|closest|how far|distance)\b',text):
        claims=[c for c in numeric_claims if type(c) is dict and c.get('metric_key')=='nearest_observed_defender_distance']
        values=[]
        for i,label in enumerate(labels):
            c=claims[i] if i<len(claims) else None
            if type(c) is dict and c.get('availability')=='AVAILABLE' and type(c.get('value')) in (int,float) and c.get('unit')=='StatsBomb_coordinate_units':
                values.append(f"{label}: {c['value']:g} pitch-map units")
            else:values.append(f"{label}: unavailable")
        available=sum('unavailable' not in row for row in values)
        explicit_scope=bool(re.search(r'\b(defend\w*|opponent\w*|opposing)\b',text)
                            and re.search(r'\b(camera|visible|observed|shown)\b',text))
        status=('AVAILABLE' if available==3 and explicit_scope else 'PARTIAL' if available else 'UNAVAILABLE')
        lead=('Nearest camera-observed opposing outfield player to the event actor: '
              if explicit_scope else
              'I cannot identify the nearest player of any kind. The available, narrower measure is the distance from the event actor to the nearest camera-observed opposing outfield player: ')
        return result(status,lead+'; '.join(values)+'. This is not necessarily the nearest player on the full pitch, and the units are not metres.',
            metric_key='nearest_observed_defender_distance',unit='StatsBomb coordinate units',
            limitations=('Only camera-observed opposing outfield rows are considered; a generic nearest-player question therefore receives a partial answer.',
                         'Separate views do not track the same player over time.'))

    if re.search(r'\b(what happened|summari[sz]e|walk me through|tell me what happened)\b',text):
        if not ordered:return result('UNAVAILABLE','The selected action records are unavailable.')
        friendly={'Ball Receipt*':'a ball reception','Ball Recovery':'a ball recovery',
                  'Dispossessed':'the recorded actor losing the ball','Miscontrol':'a miscontrol',
                  'Interception':'an interception','Carry':'a carry','Pass':'a pass',
                  'Shot':'a shot','Duel':'a duel','50/50':'a 50/50 contest'}
        phase_labels=('Start','Middle','End');groups={}
        for i,p in enumerate(ordered):
            action=p.get('action')
            if type(action) is str:
                phrase=friendly.get(action,'the recorded action was '+action.casefold())
                groups.setdefault(phrase,[]).append(phase_labels[i] if i<len(phase_labels) else 'Later')
        if not groups:return result('UNAVAILABLE','Recorded actions are unavailable for this sequence.')
        when={'Start':'at the start','Middle':'in the middle','End':'at the end','Later':'later in the sequence'}
        def phase_group(items):
            phrases=[when.get(item,'later in the sequence') for item in items]
            return phrases[0] if len(phrases)==1 else ' and '.join(phrases) if len(phrases)==2 else ', '.join(phrases[:-1])+', and '+phrases[-1]
        events=[f"{action} {phase_group(phases)}" for action,phases in groups.items()]
        answer='The source records '+', then '.join(events)+'.'
        return result('AVAILABLE',answer+' These are three separate event records, not a video replay.',
            limitations=('The three snapshots do not show movement between events.','Source labels do not establish cause or tactical importance.'))
    return None


def draft_packet(data,numeric,analysis,literature,condition,supplemental_geometry=None):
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
        supplemental_geometry=deepcopy(supplemental_geometry or []),
        limitations=LIMITATIONS,source_warnings=data['warnings'],strict_screen=data['screening']['strict_status'])


@dataclass(frozen=True)
class LocalResult:
    """Keep browser-only assets outside the workflow's safe summary."""
    _summary: bytes
    png: bytes|None=None
    browser_passages: tuple[dict, ...]=()
    display_images: tuple[bytes, ...]=()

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

    def _supplemental_geometry(self,match_id,candidate_id,case):
        """Project existing authenticated single-panel geometry without exporting points."""
        from tacticscopilot.evidence_view import build_evidence_view
        from tacticscopilot.ai.tactical_geometry import derive_geometry
        from tacticscopilot.ai.tactical_geometry import UNIT
        from tacticscopilot.ai.document_extraction import config_hash
        artifacts=self.service.authenticated_local_artifacts(match_id,candidate_id=candidate_id)
        summary=case.summary(); rows=[]
        require(artifacts.dataset_revision==summary['source_revision']
                and len(artifacts.events)==len(artifacts.frames)==len(summary['panels'])==3,
                'SUPPLEMENTAL_GEOMETRY_SOURCE_MISMATCH')
        for label,event,frame,expected in zip(('T0','T1','T2'),artifacts.events,artifacts.frames,summary['panels']):
            require(event['id']==expected['source']['event_uuid'] and event['index']==expected['source']['index'],
                    'SUPPLEMENTAL_GEOMETRY_EVENT_MISMATCH')
            if frame is None:
                rows.append({'panel':label,'source':expected['source'],'status':'UNAVAILABLE',
                             'reason':'FRAME_MISSING','geometry_sha256':None})
                continue
            view=build_evidence_view(match_id,event,frame)
            geometry=derive_geometry(view,event)
            digest=config_hash(geometry)
            require(digest==expected['geometry_sha256'],'SUPPLEMENTAL_GEOMETRY_DIGEST_MISMATCH')
            indicators=geometry['indicators'] or {}
            valid=geometry['status']=='AVAILABLE'
            distinct_defender_positions={p.location for p in view.observed_defending_outfield}
            span_available=valid and len(distinct_defender_positions)>=2
            count=geometry['original_metrics']['observed_defending_outfield_count']
            segment=indicators.get('recorded_pass_segment',{})
            def measure(key,value,unit,definition,limitation,available=True):
                return {'key':key,'status':'AVAILABLE' if available else 'UNAVAILABLE',
                        'value':value if available else None,'unit':unit,'definition':definition,
                        'limitation':limitation}
            rows.append({'panel':label,'source':expected['source'],'status':'AVAILABLE' if valid else 'UNAVAILABLE',
                'geometry_sha256':digest,'source_issue_codes':geometry['source_issue_codes'],
                'observed_defender_count':count['value'] if count['status']=='AVAILABLE' else None,
                'measurements':[
                    measure('observed_defending_y_span',indicators.get('raw_y_width'),UNIT,
                        'max(y)-min(y) for camera-observed defending outfield rows in this panel.',
                        'Observed dots only; not complete-team width or a cross-panel change.',span_available and indicators.get('raw_y_width') is not None),
                    measure('observed_defending_x_span',indicators.get('raw_x_depth'),UNIT,
                        'max(x)-min(x) for camera-observed defending outfield rows in this panel.',
                        'Source x orientation may vary by event; not complete-team depth or movement.',span_available and indicators.get('raw_x_depth') is not None)],
                'recorded_pass_segment':{'status':segment.get('status','UNAVAILABLE'),
                    'interior_observed_defenders_within_2_units':segment.get('interior_corridor_observed_defenders'),
                    'nearest_interior_observed_defender_distance':segment.get('nearest_interior_perpendicular_distance'),
                    'unit':UNIT,'limitation':'Recorded pass segment only; not an open-lane, interception, or success prediction.'}})
            measurements=rows[-1]['measurements']
            if valid:
                for entry in indicators.get('observed_defenders_within_radii',[]):
                    radius=entry.get('radius')
                    if type(radius) in (int,float) and type(entry.get('inclusive_count')) is int:
                        measurements.append(measure(f'observed_defenders_within_{radius}_units',entry['inclusive_count'],'players',
                            f'Camera-observed opposing outfield rows no farther than {radius} StatsBomb pitch-map units from the recorded event actor.',
                            'A local count around the event actor; not a pressure label or a count of every defender.',True))
                for key,value,definition,limitation in (
                    ('camera_pitch_coverage_percent',indicators.get('camera_pitch_fraction'),
                     'Area of the valid camera polygon clipped to the 120 × 80 pitch, divided by pitch area.',
                     'Describes the camera polygon, not how many players are visible.'),
                    ('local_window_camera_coverage_percent',indicators.get('local_window_camera_coverage_fraction'),
                     'Share of the pitch-clipped 10-unit-radius area around the event actor covered by the camera polygon.',
                     'A geometric camera-coverage estimate around the action; not player presence or tactical control.')):
                    available=type(value) in (int,float)
                    measurements.append(measure(key,value*100 if available else None,'percent',definition,limitation,available))
                if segment.get('status')=='AVAILABLE':
                    measurements.extend((
                        measure('recorded_pass_segment_length',segment.get('segment_length'),UNIT,
                            'Euclidean length from the source pass location to its source end_location.',
                            'The recorded pass segment only; not ball-flight time or pass success.',segment.get('segment_length') is not None),
                        measure('observed_defenders_near_recorded_pass_segment',segment.get('interior_observed_defenders_within_2_units'),'players',
                            'Camera-observed opposing outfield rows within 2 pitch-map units of the interior of the recorded pass segment.',
                            'Not proof that a passing lane was open, blocked, or interceptable.',segment.get('interior_observed_defenders_within_2_units') is not None),
                        measure('nearest_observed_defender_to_recorded_pass_segment',segment.get('nearest_interior_perpendicular_distance'),UNIT,
                            'Smallest perpendicular distance from an observed opposing outfield row to the interior of this recorded pass segment.',
                            'Not a lane-availability or interception prediction.',segment.get('nearest_interior_perpendicular_distance') is not None)))
        return rows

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
            # Keep passages on the host for local drafting and bounded browser excerpts.
            # MCP responses carry citation metadata only.
            passages=[]; citations=[]
            for hit in results['results']:
                chunk=by_id[hit['chunk_id']]
                passages.append(dict(chunk_id=hit['chunk_id'],text=chunk['text'][:LOCAL_LITERATURE_EXCERPT_CHARACTERS],
                    scientific_status='REVIEW_REQUIRED',truncated=len(chunk['text'])>LOCAL_LITERATURE_EXCERPT_CHARACTERS))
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

    def _mode_c_literature(self, question, numeric):
        observed_space = any(c['metric_key'] in ('nearest_observed_defender_distance',
                            'observed_defending_cohort_hull_area') and c['availability'] == 'AVAILABLE'
                             for c in numeric)
        return screen_literature(question, self._literature(research_query(question)), observed_space=observed_space)

    async def run_full_match(self, match_id, question, condition='A', *,
                             on_progress=None, on_evidence=None, ensure_model=None):
        from tacticscopilot.full_match_locator import locate_full_match
        from .full_match_evidence import (
            build_player_spotlight, fallback_match_prose, match_answer_sentences,
            match_snapshots, snapshot_layers, verified_match_answer,
        )
        from .mode_c_synthesis import verify_match_prose, verify_player_spotlight
        from .prototype_model import full_match_draft_packet

        validate_request(match_id, None, question, condition, allow_full_match=True)
        started = time.monotonic()
        trace = []

        def progress(action, status, observation=None):
            if on_progress:
                on_progress(dict(action=action, status=status, step=len(trace) + 1))
            if status == 'DONE':
                trace.append(dict(step=len(trace) + 1, action=action, arguments={},
                                  observation=observation or {}, transport='LOCAL_HOST',
                                  selection='HOST_REQUIRED_PREREQUISITE'))

        progress('locate_full_match', 'RUNNING')
        artifacts = self.service.authenticated_match_log(match_id)
        spotlight = build_player_spotlight(match_id, question, artifacts)
        focus = locate_full_match(match_id, artifacts.events, artifacts.frames, artifacts.team_names, question,
                                  player_profile=spotlight)
        progress('locate_full_match', 'DONE', {'matched_event_count': focus['matched_event_count']})
        progress('prepare_readable_snapshots', 'RUNNING')
        panels, presentation, images, numeric, png = match_snapshots(
            match_id, artifacts, focus, storyboard=condition != 'B')
        progress('prepare_readable_snapshots', 'DONE', {'snapshot_count': len(presentation)})
        literature = dict(status='NOT_REQUESTED', citations=[], passages=[], warnings=[])
        facts = {key: focus[key] for key in (
            'matched_events', 'context_events', 'focal_event', 'category_counts', 'counts_by_team',
            'counts_by_period', 'matched_team_names', 'exact_event_count', 'context_margin_seconds', 'periods',
            'player_rollups')}
        facts['reported_event_count'] = len(facts['matched_events'])
        facts['event_summary_sampled'] = facts['reported_event_count'] < focus['matched_event_count']
        for key in ('count_constraint', 'filtered_matches', 'excluded_context', 'shootout_scope', 'player_profile'):
            if key in focus:
                facts[key] = focus[key]
        result = dict(version=VERSION, analysis_scope='full_match', condition=condition,
                      match_id=match_id, candidate_id=None, question=question, trace=trace,
                      status='AVAILABLE_WITH_LIMITATIONS', error=None, draft=None, model_calls=0,
                      full_match_focus={k: focus[k] for k in (
                          'locator_kind', 'clock_window_label', 'matched_event_count', 'has_360_geometry', 'summary_note')},
                      verified_facts=facts, verified_direct_answer=verified_match_answer(focus),
                      panels=panels, presentation=presentation, snapshots=presentation, numeric_claims=numeric,
                      layers=snapshot_layers(panels, presentation),
                      supplemental_geometry=[], supplemental_geometry_status='NOT_REQUESTED',
                      source_revision=artifacts.source['dataset_revision'], authentication_reference=artifacts.source,
                      source_analysis=None, claim_evidence=[], screening=None,
                      source_warnings=sorted({code for p in panels for code in p['source_warnings']}),
                      limitations=LIMITATIONS + [
                          'StatsBomb event counts follow the requested source scope. Shootout attempts are separate from match goals.',
                          'Match clocks preserve StatsBomb period and timestamp and do not establish broadcast alignment.',
                      ],
                      unsupported_certainty_veto=evidence_binding.safety_veto(question),
                      benchmark='NOT_ASSESSED', human_review='PENDING', semantic_entailment='NOT_EVALUATED',
                      image=dict(available=png is not None, sha256=sha256(png).hexdigest() if png else None,
                                 transmission='LOCAL_BROWSER_ONLY_NOT_MCP_OR_EXTERNAL_AI'))
        if condition != 'A':
            result['answer_fallback'] = (result['verified_direct_answer']['text'] if spotlight else
                                         fallback_match_prose(match_answer_sentences(focus, panels)))
            if on_evidence:
                on_evidence(deepcopy(dict(result, literature=dict(status='NOT_REQUESTED', citations=[]))), png, images)
            progress('search_tactical_literature', 'RUNNING')
            literature = self._mode_c_literature(question, numeric) if condition == 'C' else self._literature(question)
            progress('search_tactical_literature', 'DONE', {'status': literature['status']})
            if not result['unsupported_certainty_veto'] and (focus['matched_event_count'] or 'count_constraint' in focus):
                stage = 'load_local_model'
                draft = None
                try:
                    if ensure_model is not None:
                        ensure_model()
                    require(self.model is not None, 'LOCAL_MODEL_UNAVAILABLE')
                    stage = 'draft_explanation'
                    packet = full_match_draft_packet(focus, numeric, literature, LOCAL_LITERATURE_EXCERPT_CHARACTERS,
                                                     panels=panels)
                    progress(stage, 'RUNNING')
                    result['model_calls'] += 1
                    if png:
                        from tempfile import TemporaryDirectory
                        self.private_root.mkdir(parents=True, exist_ok=True)
                        with TemporaryDirectory(dir=self.private_root) as image_directory:
                            path = Path(image_directory) / 'match-storyboard.png'
                            path.write_bytes(png)
                            draft = self.model.request('draft', question.strip(), packet, str(path))
                    else:
                        draft = self.model.request('draft', question.strip(), packet)
                    result['draft'] = (verify_player_spotlight(draft, focus['player_profile'], visual=bool(png))
                                       if spotlight else verify_match_prose(draft, packet['prose'], visual=bool(png)))
                    progress(stage, 'DONE')
                except Exception as exc:
                    # Worker startup, timeout and failed drafts all leave the same verified facts.
                    error = str(exc) if isinstance(exc, ValueError) else ''
                    if isinstance(draft, dict) and 'token_accounting' in draft:
                        result['draft_token_accounting'] = draft['token_accounting']
                    result.update(status='EVIDENCE_READY_AI_UNAVAILABLE', error_stage=stage,
                                  error=error if error in ('LOCAL_MODEL_TIMEOUT', 'LOCAL_MODEL_UNAVAILABLE',
                                                           'FULL_MATCH_PROSE_VALIDATION_FAILED')
                                  else 'AI_STAGE_UNAVAILABLE')
                    progress(stage, 'UNAVAILABLE')
        result.update(literature={k: v for k, v in literature.items() if k != 'passages'},
                      seconds=time.monotonic() - started,
                      model_quality='NOT_QUALIFIED_FOR_INTERFACE_HANDOFF' if result['model_calls'] else 'NOT_USED')
        encoded = json.dumps(result, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')
        require(len(encoded) <= 1_000_000, 'FULL_MATCH_RESULT_SIZE')
        return LocalResult(encoded, png, tuple(literature['passages']), images)

    async def run(self,match_id,candidate_id=None,question=None,condition='A', *, max_steps=14,on_progress=None):
        if candidate_id is None:
            return await self.run_full_match(match_id, question, condition, on_progress=on_progress)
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
                            # The public MCP response deliberately omits player flags.
                            # The local host derives only bounded counts from the same
                            # authenticated EvidenceView; no positions leave this scope.
                            view=self.service._view(match_id,args['event_uuid'])
                            require(view.match_id==match_id and view.event_uuid==args['event_uuid']
                                and len(view.observed_defending_outfield)==value['observed_defending_outfield_count'],
                                'FRAME_SOURCE_MISMATCH')
                            observation=dict(event_uuid=args['event_uuid'],
                                observed_player_count=len(view.observed_players),
                                observed_teammate_count=sum(p.teammate for p in view.observed_players),
                                observed_opponent_count=sum(not p.teammate for p in view.observed_players),
                                observed_goalkeepers={
                                    'same_event_actor_team':sum(p.keeper and p.teammate for p in view.observed_players),
                                    'opponent_to_event_actor':sum(p.keeper and not p.teammate for p in view.observed_players)},
                                actor_visible=view.actor_observation is not None,
                                observed_defenders=value['observed_defending_outfield_count'],
                                source_review_required=value['source_review_required'],
                                source_issue_codes=[issue.code for issue in view.issues])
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
        supplemental=[]
        supplemental_status='NOT_COMPUTED'
        if validated and case is not None:
            try:
                supplemental=self._supplemental_geometry(match_id,candidate_id,case)
                supplemental_status='AVAILABLE'
            except (ValueError,KeyError,TypeError,OSError):
                supplemental_status='UNAVAILABLE_SOURCE_CHECK'
        if condition!='A' and not aborted and validated and not source_veto:
            packet=draft_packet(data,numeric,analysis,literature,condition,supplemental)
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
            source_analysis=analysis,claim_evidence=claim_evidence,supplemental_geometry=supplemental,
            supplemental_geometry_status=supplemental_status,
            unsupported_certainty_veto=source_veto,
            benchmark='NOT_ASSESSED',human_review='PENDING',semantic_entailment='NOT_EVALUATED',
            limitations=LIMITATIONS,source_warnings=data['warnings'] if data else [],
            error=aborted,seconds=time.monotonic()-started,
            image=dict(available=image is not None,sha256=sha256(image).hexdigest() if image else None,
                       transmission='LOCAL_BROWSER_ONLY_NOT_MCP_OR_EXTERNAL_AI'))
        direct=verified_plain_language_answer(question,result['panels'],result['numeric_claims'],result['trace'])
        if direct is not None:result['verified_direct_answer']=direct
        return LocalResult(canonical(result),image)

    async def run_assisted(self,match_id,candidate_id=None,question=None,condition='C',*,on_progress=None,
                           on_evidence=None,ensure_model=None):
        """Evidence-first product path, distinct from experimental autonomous run().

        Required factual retrieval is host orchestration. The local model chooses
        a bounded analytical intent and drafts after genuine SDK observations.
        No failed model decision is replaced by an invented successful decision.
        """
        from .prototype_model import ROUTE_INTENTS

        if candidate_id is None:
            return await self.run_full_match(match_id, question, condition,
                on_progress=on_progress, ensure_model=ensure_model,
                on_evidence=(lambda data, _png, _images: on_evidence(data)) if on_evidence else None)
        validate_request(match_id,candidate_id,question,condition)
        if condition=='A':return await self.run(match_id,candidate_id,question,'A',on_progress=on_progress)
        started=time.monotonic()
        result=(await self.run(match_id,candidate_id,'What do the observed T0, T1 and T2 measurements show?','A',on_progress=on_progress)).safe()
        result.update(condition=condition,question=question,execution='MODEL_ROUTED_HOST_ORCHESTRATED',model_calls=0,
                      model_quality='NOT_QUALIFIED_FOR_INTERFACE_HANDOFF')
        if result['status']!='AVAILABLE_WITH_LIMITATIONS':return LocalResult(canonical(result))
        direct=verified_plain_language_answer(question,result['panels'],result['numeric_claims'],result['trace'])
        if on_evidence:
            # Publish a useful source-backed answer as soon as facts are ready;
            # keep the canonical result itself within its unchanged contract.
            early=deepcopy(result)
            if direct is not None:early['verified_direct_answer']=direct
            on_evidence(early)
        image=None;literature={'status':'NOT_REQUESTED','citations':[],'passages':[]};stage='route_question'
        progress_steps={}
        def progress(name,status='RUNNING'):
            if status=='RUNNING':progress_steps[name]=len(result['trace'])+1
            if on_progress:on_progress(dict(action=name,status=status,step=progress_steps[name]))
        try:
            if self.model is None and ensure_model is not None:
                stage = 'load_local_model'
                ensure_model()
            require(self.model is not None, 'LOCAL_MODEL_UNAVAILABLE')
            stage = 'route_question'
            progress('route_question')
            broad_intent = broad_sequence_intent(question)
            action_intent = explicit_action_intent(question)
            if broad_intent:
                choice={'intent':broad_intent}
                result['route']=dict(intent=broad_intent,selection='HOST_BROAD_SEQUENCE_RULE',protocol='RECORDED_ACTION_OVERVIEW')
            elif action_intent and not evidence_binding.safety_veto(question):
                choice={'intent':action_intent}
                result['route']=dict(intent=action_intent,selection='HOST_EXPLICIT_ACTION_RULE',protocol='EXPLICIT_ACTION_FOCUS')
            else:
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
                require(type(choice) is dict and set(choice)=={'intent'} and choice['intent'] in ROUTE_INTENTS,
                    'INVALID_MODEL_INTENT')
                result['route']=dict(intent=choice['intent'],selection='LOCAL_MODEL',protocol='NATIVE_INTENT_ENUM')
            progress('route_question','DONE')
            require(choice['intent']!='abstain','MODEL_ABSTAINED')
            stage='source_validation'
            case=self._authenticate(match_id,candidate_id)
            require({k:case.summary()[k] for k in ('records_sha256','authentication_sha256')}==result['authentication_reference'],
                'AUTHENTICATED_SNAPSHOT_CHANGED')
            def search():
                nonlocal literature
                literature=(self._mode_c_literature(question, result['numeric_claims']) if condition == 'C'
                            else self._literature(question))
                return {k:v for k,v in literature.items() if k not in ('passages', 'citations')} | {
                    'citations': [{k:v for k,v in citation.items() if k != 'alias'}
                                  for citation in literature['citations']],
                }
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
            tool_unavailable = False
            async with Client(create_agent_server(self.service,search,validate)) as client:
                stage='local_evidence_tools'
                binding_intent = 'result' if choice['intent'] == 'shot' else choice['intent']
                calls=[('search_tactical_literature',{}),('validate_evidence',{'intent':binding_intent})]
                if condition=='C':calls.append(('render_tactical_storyboard',{'match_id':match_id,'candidate_id':candidate_id}))
                for name,args in calls:
                    progress(name);tick=time.monotonic()
                    response=await client.call_tool(name,args);payload=response.structured_content
                    if type(payload) is not dict or payload.get('ok') is not True:
                        tool_unavailable = True
                        break
                    if name=='render_tactical_storyboard':
                        image=self._image(match_id,candidate_id)
                        require(sha256(image).hexdigest()==payload['result']['png_sha256'],'RENDER_SNAPSHOT_CHANGED')
                    result['trace'].append(dict(step=len(result['trace'])+1,action=name,arguments=args,
                        summary='Required local evidence operation.',observation=payload['result'],
                        selection='MODEL_ROUTED_HOST_ORCHESTRATED' if name=='validate_evidence' else 'HOST_REQUIRED_PREREQUISITE',
                        transport='MCP_IN_PROCESS_SDK',summary_authority='HOST_OPERATIONAL_DESCRIPTION',
                        planning_protocol='EVIDENCE_FIRST_ASSISTED',eligible_action_count=1,seconds=time.monotonic()-tick))
                    progress(name,'DONE')
            require(not tool_unavailable, 'LOCAL_TOOL_UNAVAILABLE')
            result['literature']={k:v for k,v in literature.items() if k!='passages'}
            if not result['unsupported_certainty_veto']:
                if condition == 'C':
                    packet = dict(synthesis=synthesis_packet(
                        result['panels'], result['numeric_claims'], literature, question=question, intent=choice['intent'],
                        selected=result['source_analysis']['selected_panels'], visual=image is not None,
                        supplemental=result['supplemental_geometry']))
                else:
                    data=dict(panels=result['panels'],warnings=result['source_warnings'],screening=result['screening'])
                    packet=draft_packet(data,result['numeric_claims'],result['source_analysis'],literature,condition,
                                        result.get('supplemental_geometry',[]))
                path=None
                if image:
                    self.private_root.mkdir(parents=True,exist_ok=True)
                    path=self.private_root/('storyboard-'+sha256(image).hexdigest()+'.png')
                    if path.exists():require(path.read_bytes()==image,'LOCAL_IMAGE_COLLISION')
                    else:
                        with path.open('xb') as f:f.write(image)
                stage='draft_explanation';progress('draft_explanation')
                try:
                    result['model_calls']+=1
                    draft=self.model.request('draft',question,packet,str(path) if path else None)
                except (ValueError,KeyError,TypeError,OSError) as exc:
                    # If image-conditioned generation fails but the worker is
                    # still healthy, make one explicitly text-only attempt.
                    # This cannot be presented as visual analysis.
                    health=getattr(self.model,'is_alive',None)
                    try:worker_healthy=health is None or bool(health())
                    except Exception:worker_healthy=False
                    if (condition!='C' or path is None or not worker_healthy
                            or str(exc) in ('LOCAL_MODEL_TIMEOUT', 'LOCAL_MODEL_UNAVAILABLE')):raise
                    result['model_calls']+=1
                    packet = dict(packet, synthesis=dict(packet['synthesis'], visual=False))
                    draft=self.model.request('draft',question,packet,None)
                    result['draft_fallback']=dict(
                        mode='VERIFIED_TEXT_ONLY_AFTER_IMAGE_FAILURE',
                        visual_inspection='UNAVAILABLE',
                        reason='IMAGE_CONDITIONED_DRAFT_UNAVAILABLE',
                        message='The local AI could not use the pitch image. This explanation uses verified text facts only and has not visually inspected the snapshots.')
                if condition == 'C':
                    draft = render_synthesis(draft, packet['synthesis'], literature)
                require(type(draft) is dict and type(draft.get('draft')) is str
                        and bool(draft['draft'].strip()),'EMPTY_MODEL_DRAFT')
                result['draft']=draft
                progress('draft_explanation','DONE')
            result.update(status='AVAILABLE_WITH_LIMITATIONS',error=None)
        except (ValueError,KeyError,TypeError,OSError,RuntimeError) as exc:
            error = str(exc)
            result.pop('draft_fallback', None)
            result.update(status='EVIDENCE_READY_AI_UNAVAILABLE', error_stage=stage, draft=None,
                          error=error if error in ('LOCAL_MODEL_TIMEOUT', 'LOCAL_MODEL_UNAVAILABLE',
                                                   'MODE_C_READING_VALIDATION_FAILED') else 'AI_STAGE_UNAVAILABLE')
        result.update(seconds=time.monotonic()-started,image=dict(available=image is not None,
            sha256=sha256(image).hexdigest() if image else None,transmission='LOCAL_BROWSER_ONLY_NOT_MCP_OR_EXTERNAL_AI'))
        encoded=canonical(result)
        direct=verified_plain_language_answer(question,result.get('panels',[]),
            result.get('numeric_claims',[]),result.get('trace',[]))
        if direct is not None:
            # This bounded server-authored presentation extension is added only
            # after the normal workflow result passes the existing contract.
            payload=json.loads(encoded)
            payload['verified_direct_answer']=direct
            encoded=json.dumps(payload,sort_keys=True,ensure_ascii=False,
                separators=(',',':'),allow_nan=False).encode('utf-8')
            require(len(encoded)<=1_000_000,'DIRECT_ANSWER_SIZE')
        return LocalResult(encoded,image,tuple(literature['passages']))
