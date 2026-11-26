"""Explicit loopback-only research web prototype. No cloud/CDN/telemetry/export."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import threading
import re
from urllib.parse import parse_qs, urlsplit
import uuid

import anyio
from mcp import Client
from tacticscopilot.mcp_server import create_server
from tacticscopilot.integration.workflow import FootballWorkflow, ROOT
from tacticscopilot.integration.benchmark import historical_inventory
from tacticscopilot.match_browser import MatchBrowser, source_clock
from tacticscopilot.match_analytics import MatchAnalytics
from tacticscopilot.match_lineups import MatchLineups
from tacticscopilot.media_sync import DEFAULT_POST_SEC, DEFAULT_PRE_SEC, MediaError, MediaSync
from tacticscopilot.player_portraits import MIME_TYPES, PORTRAIT_URL, portrait_path, public_manifest, storage_root
from tacticscopilot.mcp_tools import REVISION
from tacticscopilot import mcp_tools
from tacticscopilot.demo_tools import create_demo_football_tools
from tacticscopilot.browse_catalogue import (
    MATCHES_WITH_COMPLETE_SEQUENCES as _AUDITED_BROWSE_MATCH_IDS,
    REVISION as BROWSE_AUDIT_REVISION,
    WORLD_CUP_KNOCKOUT_IDS,
    WORLD_CUP_STAGE_RANK,
    WORLD_CUP_STAGES,
)

ASSETS=Path(__file__).with_name('web_assets')
SEQUENCE_AUDIT_REVISION=BROWSE_AUDIT_REVISION
MATCHES_WITH_COMPLETE_SEQUENCES = _AUDITED_BROWSE_MATCH_IDS
# Pinned-source audit: England–USA has no event in the app's goals/cards/
# penalties catalogue. Hide it only from that browse mode; it remains a valid
# World Cup match record and is not removed from the source catalogue.
MATCHES_WITHOUT_KEY_MOMENTS=(3857272,)


def literature_context_root(explicit_root=None):
    """Select the prepared local context; authentication remains the reader's job."""
    if explicit_root is not None:
        return Path(explicit_root)
    prepared=ROOT/'.local_corpus/prototype-literature'
    return prepared if (prepared/'relocation-verified.json').is_file() else ROOT


class Prototype:
    def __init__(self,workflow=None,model_factory=None):
        self.workflow=workflow or FootballWorkflow(service=create_demo_football_tools(),
                                                  corpus_root=literature_context_root())
        self.match_browser=None  # Optional catalogue is initialized only when requested.
        self.match_analytics=MatchAnalytics()
        self.match_lineups=MatchLineups()
        self.factory=model_factory;self.token=secrets.token_urlsafe(32)
        self.jobs={};self.lock=threading.RLock();self.executor=ThreadPoolExecutor(max_workers=1)
        self.closed=False
        self.match_cache=None

    def status(self):
        return dict(version='local-web-research-v1',model_enabled=self.factory is not None,
            model_quality='NOT_QUALIFIED_FOR_INTERFACE_HANDOFF',benchmark='PENDING_INDEPENDENT_LABELS',
            rights='LOCAL_BROWSER_ONLY',csrf=self.token,
            match_linked_3d_scene='match-linked-shot-scene-v1')

    def matches(self):
        """Return only revision-audited matches with both moments and sequences."""
        with self.lock:
            if self.match_cache is None:
                if hasattr(self.workflow.service,'local_match_catalogue'):
                    rows=self.workflow.service.local_match_catalogue()
                    catalogue_ids=(_AUDITED_BROWSE_MATCH_IDS if getattr(self.workflow.service,'expanded_demo_catalogue',False)
                                   else WORLD_CUP_KNOCKOUT_IDS)
                    ids=set(catalogue_ids) if REVISION==BROWSE_AUDIT_REVISION else set()
                    self.match_cache=[m for m in rows if m['match_id'] in ids
                        and m.get('competition', {}).get('competition_id') == 43
                        and m.get('season', {}).get('season_id') == 106]
                else:
                    rows=[];offset=0
                    for _ in range(4):
                        response=self.workflow.service.invoke('find_match',dict(limit=20,offset=offset))
                        if not response.get('ok'):raise ValueError('MATCH_METADATA_UNAVAILABLE')
                        page=response['result'];rows.extend(page['matches'])
                        offset=page['next_offset']
                        if offset is None:break
                    self.match_cache=[m for m in rows
                        if m.get('competition',{}).get('competition_id')==43
                        and m.get('season',{}).get('season_id')==106]
                self.match_cache.sort(key=lambda match: WORLD_CUP_STAGE_RANK.get(
                    match.get('stage', {}).get('id'), len(WORLD_CUP_STAGE_RANK)))
            listed_ids={m['match_id'] for m in self.match_cache}
            stage_ids={m.get('stage', {}).get('id') for m in self.match_cache}
            stages=[dict(id=stage_id, name=name) for stage_id, name in WORLD_CUP_STAGES.items()
                    if stage_id in stage_ids]
            sequence_ids=([mid for mid in MATCHES_WITH_COMPLETE_SEQUENCES if mid in listed_ids]
                          if REVISION==BROWSE_AUDIT_REVISION else [])
            moment_ids=(list(sequence_ids) if hasattr(self.workflow.service,'local_match_catalogue') else
                        [m['match_id'] for m in self.match_cache
                         if m['match_id'] not in MATCHES_WITHOUT_KEY_MOMENTS]
                        if REVISION==BROWSE_AUDIT_REVISION else [])
            scope=('VERIFIED_WORLD_CUP_SEQUENCE_AND_MOMENT_CATALOGUE' if hasattr(self.workflow.service,'local_match_catalogue') else
                   'ALL_2022_WORLD_CUP_MATCHES')
            return dict(matches=self.match_cache,stages=stages,scope=scope,source_ids_unchanged=True,
                        match_count=len(self.match_cache),sequence_match_ids=sequence_ids,
                        moment_match_ids=moment_ids,
                        sequence_audit_revision=BROWSE_AUDIT_REVISION if sequence_ids else None,
                        moment_audit_revision=BROWSE_AUDIT_REVISION if moment_ids else None,
                        complete_sequence_match_count=len(sequence_ids),
                        key_moment_match_count=len(moment_ids),
                        catalogue_note=('Listed FIFA World Cup Qatar 2022 matches were audited for three-snapshot sequences and key moments.' if scope=='VERIFIED_WORLD_CUP_SEQUENCE_AND_MOMENT_CATALOGUE' else None))

    def _reserve(self,kind):
        if self.closed:raise ValueError('SHUTTING_DOWN')
        if any(j['status']=='RUNNING' for j in self.jobs.values()):raise ValueError('ONE_LOCAL_JOB_AT_A_TIME')
        while len(self.jobs)>=20:self.jobs.pop(next(iter(self.jobs)))
        job=uuid.uuid4().hex
        self.jobs[job]=dict(status='RUNNING',kind=kind,result=None,image=None,display_images=(),incident_image=None,progress=[])
        return job

    def moments(self,match_id,offset=0):
        with self.lock:
            if self.match_browser is None:self.match_browser=MatchBrowser(self.workflow.service)
            browser=self.match_browser
        return browser.local_match_moments(match_id,offset=offset)

    def broadcast_event(self, match_id, event_id):
        mcp_tools._uuid(event_id)
        service = self.workflow.service
        with service._lock:
            event = service._load(int(match_id))['by_event'].get(event_id)
        if event is None:
            raise MediaError(404, 'BROADCAST_EVENT_UNAVAILABLE', 'This event is not in the match log.')
        label = event['type']['name']
        if label == 'Shot':
            shot = event['shot']
            label = shot['outcome']['name'] + ' · ' + shot['type']['name']
        return dict(player=event.get('player'), team=event.get('team'), clock=source_clock(event), label=label)

    def moment_preview(self,req):
        from uuid import UUID
        if (type(req) is not dict or set(req)!={'match_id','event_uuid'} or type(req['match_id']) is not int
                or not 1<=req['match_id']<=99999999 or type(req['event_uuid']) is not str):
            raise ValueError('INVALID_REQUEST')
        try:
            if str(UUID(req['event_uuid']))!=req['event_uuid']:raise ValueError
        except ValueError:raise ValueError('INVALID_REQUEST') from None
        with self.lock:
            job=self._reserve('moment-preview');self.executor.submit(self._moment_preview,job,req)
        return dict(job_id=job,status='RUNNING')

    def _moment_preview(self,job,req):
        try:
            artifacts=self.workflow.service.authenticated_local_artifacts(req['match_id'],event_uuids=[req['event_uuid']])
            event,frame=artifacts.events[0],artifacts.frames[0]
            if frame is None:
                with self.lock:self.jobs[job].update(status='DONE',result=dict(status='NO_360_FRAME',image_available=False))
                return
            from tacticscopilot.evidence_view import build_evidence_view
            from tacticscopilot.presentation import render_event_snapshot
            view=build_evidence_view(req['match_id'],event,frame)
            image,provenance=render_event_snapshot(view,match_clock=source_clock(event))
            with self.lock:self.jobs[job].update(status='DONE',incident_image=image,
                result=dict(status='AVAILABLE_WITH_LIMITATIONS',image_available=True,provenance=provenance,
                    limitations=['One authentic event-associated freeze frame; not match video or a goal replay.',
                                  'Only camera-observed players are drawn; excluded positions stay hidden.']))
        except Exception:
            with self.lock:self.jobs[job].update(status='ERROR',result=dict(error='EVENT_SNAPSHOT_UNAVAILABLE'))

    def shot_moment_3d(self,req):
        from uuid import UUID
        if (type(req) is not dict or set(req)!={'match_id','event_uuid'}
                or type(req['match_id']) is not int or not 1<=req['match_id']<=99999999
                or type(req['event_uuid']) is not str):
            raise ValueError('INVALID_REQUEST')
        try:
            if str(UUID(req['event_uuid'])) != req['event_uuid']:raise ValueError
        except ValueError:raise ValueError('INVALID_REQUEST') from None
        with self.lock:
            job=self._reserve('match-shot-3d')
            self.executor.submit(self._shot_moment_3d,job,req)
        return dict(job_id=job,status='RUNNING')

    def _shot_moment_3d(self,job,req):
        from tacticscopilot.shot_moment_3d import build_shot_moment_scene, ShotSceneUnavailable
        try:
            artifacts=self.workflow.service.authenticated_local_artifacts(
                req['match_id'],event_uuids=[req['event_uuid']])
            scene=build_shot_moment_scene(req['match_id'],artifacts.events[0],artifacts.frames[0])
            scene['source']['dataset_revision']=artifacts.dataset_revision
            scene['source']['events_canonical_sha256']=artifacts.events_sha256
            scene['source']['frames_canonical_sha256']=artifacts.frames_sha256
            scene['source']['fingerprint_kind']='PINNED_CANONICAL_JSON_RECORDS_NOT_RAW_HTTP_BYTES'
            with self.lock:self.jobs[job].update(status='DONE',result=scene)
        except ShotSceneUnavailable as exc:
            with self.lock:self.jobs[job].update(status='DONE',result={
                'status':'UNAVAILABLE','reason':exc.code,
                'message':'This shot does not have a verified 3D endpoint and camera snapshot for display.'})
        except Exception:
            with self.lock:self.jobs[job].update(status='DONE',result={
                'status':'UNAVAILABLE','reason':'SOURCE_OR_SCENE_UNAVAILABLE',
                'message':'The selected source could not be verified. No substitute moment was used.'})

    def progress(self,job,row):
        with self.lock:self.jobs[job]['progress'].append(row)

    def publish_evidence(self,job,evidence,png=None,display_images=()):
        with self.lock:
            self.jobs[job].update(partial_result=evidence,image=png,display_images=display_images)

    def start(self,req):
        from tacticscopilot.integration.workflow import validate_request
        required={'match_id','question','condition'}
        aliases={'candidate_id','sequence_id','transition_id'}
        if type(req) is not dict or not required <= req.keys() <= required | aliases:
            raise ValueError('INVALID_REQUEST')
        candidate_id=None
        for key in sorted(aliases & req.keys()):
            value=req[key]
            if value is None or (type(value) is str and not value.strip()):
                continue
            if type(value) is not str or (candidate_id is not None and value!=candidate_id):
                raise ValueError('INVALID_REQUEST')
            candidate_id=value
        req={key:req[key] for key in required} | {'candidate_id':candidate_id}
        validate_request(**req,allow_full_match=True)
        if (candidate_id is not None and req['condition']!='A' and self.factory is None
                and not isinstance(self.workflow, FootballWorkflow)):
            raise ValueError('RESEARCH_MODEL_NOT_ENABLED')
        if candidate_id is None and not any(row['match_id']==req['match_id'] for row in self.matches()['matches']):
            raise ValueError('INVALID_MATCH')
        with self.lock:
            job=self._reserve('analysis')
            self.executor.submit(self._run,job,req)
        return dict(job_id=job,status='RUNNING')

    def _ensure_model(self,job):
        if (self.workflow.model is not None and hasattr(self.workflow.model,'is_alive')
                and not self.workflow.model.is_alive()):
            self.workflow.model=None
        if self.workflow.model is None and self.factory is not None:
            self.progress(job,dict(action='load_local_model',status='RUNNING'))
            self.workflow.model=self.factory()
            self.progress(job,dict(action='load_local_model',status='DONE'))

    def _run(self,job,req):
        try:
            full_match=req['candidate_id'] is None
            if not isinstance(self.workflow, FootballWorkflow) and not full_match and req['condition']!='A':
                self._ensure_model(job)
            async def execute():
                if isinstance(self.workflow,FootballWorkflow):
                    if full_match:
                        return await self.workflow.run_full_match(req['match_id'],req['question'],req['condition'],
                            on_progress=lambda row:self.progress(job,row),
                            on_evidence=lambda data,png,images:self.publish_evidence(job,data,png,images),
                            ensure_model=lambda:self._ensure_model(job))
                    return await self.workflow.run_assisted(req['match_id'],req['candidate_id'],req['question'],req['condition'],
                            on_progress=lambda row:self.progress(job,row),
                            on_evidence=lambda data:self.publish_evidence(job,dict(data,analysis_scope='sequence')),
                            ensure_model=lambda:self._ensure_model(job))
                return await self.workflow.run(req['match_id'],req['candidate_id'],req['question'],req['condition'])
            result=anyio.run(execute)
            summary=result.safe();display_images=result.display_images
            summary.setdefault('analysis_scope','full_match' if full_match else 'sequence')
            if result.browser_passages and summary.get('literature',{}).get('status')=='MATCH':
                excerpts={}
                for passage in result.browser_passages:
                    text=' '.join(passage['text'].split())
                    short=text[:240].rsplit(' ',1)[0] if len(text)>240 else text
                    excerpts[passage['chunk_id']]=short+('…' if len(short)<len(text) or passage['truncated'] else '')
                for citation in summary['literature']['citations']:
                    if citation['chunk_id'] in excerpts:
                        citation['excerpt']=excerpts[citation['chunk_id']]
            fallback_views = req['condition'] == 'C' and summary.get('error') and len(summary.get('panels', [])) == 3
            if not full_match and isinstance(self.workflow,FootballWorkflow) and (result.png or fallback_views):
                self.progress(job,dict(action='prepare_readable_snapshots',status='RUNNING'))
                try:
                    display=self.workflow._display_panels(req['match_id'],req['candidate_id'])
                    if [p['source']['event_uuid'] for p in display.panels]!=[p['source']['event_uuid'] for p in summary['panels']]:
                        raise ValueError('DISPLAY_SOURCE_MISMATCH')
                except (ValueError, OSError, KeyError, RuntimeError):
                    if not fallback_views:
                        raise
                    self.progress(job,dict(action='prepare_readable_snapshots',status='UNAVAILABLE'))
                else:
                    summary['presentation']=list(display.panels);display_images=display.images
                    self.progress(job,dict(action='prepare_readable_snapshots',status='DONE'))
            with self.lock:self.jobs[job].update(status='DONE',result=summary,image=result.png,display_images=display_images)
        except Exception:
            with self.lock:self.jobs[job].update(status='ERROR',result={'error':'LOCAL_WORKFLOW_UNAVAILABLE'},image=None)

    def preview(self,req):
        from tacticscopilot.integration.workflow import validate_request
        if type(req) is not dict or set(req)!={'match_id','candidate_id'}:raise ValueError('INVALID_REQUEST')
        validate_request(req['match_id'],req['candidate_id'],'Local observed-only preview','A')
        with self.lock:
            job=self._reserve('preview');self.executor.submit(self._preview,job,req)
        return dict(job_id=job,status='RUNNING')

    def _preview(self,job,req):
        from hashlib import sha256
        try:
            self.progress(job,dict(action='render_tactical_storyboard',status='RUNNING'))
            proof=self.workflow.service.invoke('render_tactical_storyboard',req)
            if not proof.get('ok'):raise ValueError()
            image=self.workflow._image(req['match_id'],req['candidate_id'])
            if sha256(image).hexdigest()!=proof['result']['png_sha256']:raise ValueError()
            display=self.workflow._display_panels(req['match_id'],req['candidate_id']) if isinstance(self.workflow,FootballWorkflow) else None
            if display and [p['source']['event_uuid'] for p in display.panels]!=[p['source']['event_uuid'] for p in proof['result']['ordered_panels']]:
                raise ValueError('DISPLAY_SOURCE_MISMATCH')
            self.progress(job,dict(action='render_tactical_storyboard',status='DONE'))
            with self.lock:self.jobs[job].update(status='DONE',image=image,result=dict(local_preview_only=True,
                provenance=proof['result'],presentation=list(display.panels) if display else [],model_calls=0,external_ai_transmission=False),
                display_images=display.images if display else ())
        except Exception:
            with self.lock:self.jobs[job].update(status='ERROR',result={'error':'STORYBOARD_UNAVAILABLE'})

    def close(self):
        with self.lock:self.closed=True
        self.executor.shutdown(wait=True)
        if self.workflow.model is not None:self.workflow.model.close()


def _byte_range(value, size):
    match = re.fullmatch(r'bytes=([0-9]{0,20})-([0-9]{0,20})', value)
    if not match:
        return None
    first, last = match.groups()
    if first:
        start = int(first)
        end = min(int(last), size - 1) if last else size - 1
    elif last:
        start, end = max(0, size - int(last)), size - 1
    else:
        return None
    return (start, end) if start <= end else None


def make_server(port,application=None,*,media_root=None,portrait_root=None):
    app=application or Prototype()
    media=MediaSync(media_root)
    portraits=storage_root(portrait_root)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass  # Questions, source identifiers and private paths are not logged.

        def reply(self,status,body,kind='application/json',*,cache_control='no-store'):
            if kind=='application/json':body=json.dumps(body,allow_nan=False).encode('utf8')
            self.send_response(status)
            self.send_header('Content-Type',kind)
            self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control',cache_control)
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; frame-src https:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            self.end_headers();self.wfile.write(body)

        def media_reply(self, path, kind):
            with path.open('rb') as source:
                source.seek(0, 2)
                size = source.tell()
                clip = kind == 'video/mp4'
                requested = self.headers.get('Range') if clip else None
                bounds = (0, size - 1) if requested is None else _byte_range(requested, size)
                status = 416 if bounds is None else 206 if requested is not None else 200
                self.send_response(status)
                self.send_header('Content-Type', kind)
                self.send_header('Cache-Control', 'no-store')
                self.send_header('X-Content-Type-Options', 'nosniff')
                if clip:
                    self.send_header('Accept-Ranges', 'bytes')
                if bounds is None:
                    self.send_header('Content-Range', f'bytes */{size}')
                    self.send_header('Content-Length', '0')
                    self.end_headers()
                    return
                start, end = bounds
                remaining = end - start + 1
                self.send_header('Content-Length', str(remaining))
                if status == 206:
                    self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
                self.end_headers()
                source.seek(start)
                try:
                    while remaining and (chunk := source.read(min(65536, remaining))):
                        self.wfile.write(chunk)
                        remaining -= len(chunk)
                except ConnectionError:
                    pass  # Closing a preview may cancel an in-flight media request.

        def serve_media(self, path, query):
            try:
                params = {key: values[0] for key, values in
                          parse_qs(query, keep_blank_values=True, max_num_fields=12).items()}
                match_id = params.get('match_id')
                if path == '/api/media/status':
                    self.reply(200, media.status(match_id))
                    return
                if path == '/api/media/event':
                    if not media.status(match_id)['available']:
                        raise MediaError(404, 'BROADCAST_EVENT_UNAVAILABLE', 'No broadcast is configured for this match.')
                    self.reply(200, app.broadcast_event(match_id, params.get('event_id')))
                    return
                event = (match_id, params.get('period'), params.get('timestamp'))
                nudge = params.get('nudge_sec', 0)
                if path == '/api/media/embed':
                    self.reply(200, {'url': media.embed_for_event(*event, event_id=params.get('event_id'),
                                                                 nudge_sec=nudge, pre_roll=params.get('pre_roll', 0))})
                elif path == '/api/media/frame':
                    lead = params.get('action_lead')
                    if lead not in (None, '0', '1'):
                        raise ValueError()
                    frame = media.extract_frame(*event, nudge_sec=nudge, category=params.get('category'),
                                                event_type=params.get('event_type'),
                                                action_lead=None if lead is None else lead == '1')
                    self.media_reply(frame, 'image/jpeg')
                else:
                    clip = media.extract_clip(*event, duration=params.get('duration', DEFAULT_PRE_SEC + DEFAULT_POST_SEC),
                                              pre_roll=params.get('pre_roll'),
                                              end_period=params.get('end_period'),
                                              end_timestamp=params.get('end_timestamp'), nudge_sec=nudge)
                    self.media_reply(clip, 'video/mp4')
            except MediaError as exc:
                self.reply(exc.status, {'error': exc.code, 'message': str(exc)})
            except ValueError:
                self.reply(422, {'error': 'INVALID_MEDIA_QUERY', 'message': 'Provide a valid media query.'})

        def trusted(self,post=False):
            host=f'127.0.0.1:{self.server.server_port}'
            if self.headers.get('Host')!=host:return False
            if self.headers.get('Origin') not in (None,'http://'+host):return False
            if self.headers.get('Sec-Fetch-Site') not in (None,'same-origin','none'):return False
            return not post or self.headers.get('X-TacticsCopilot-Token')==app.token

        def do_GET(self):
            if not self.trusted():self.reply(403,{'error':'LOCAL_ORIGIN_REQUIRED'});return
            url=urlsplit(self.path)
            path=url.path
            try:
                if path in ('/','/app.js','/visualizations.js','/language.js','/d3.min.js','/style.css','/experience.css'):
                    name,kind={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),'/visualizations.js':('visualizations.js','text/javascript; charset=utf-8'),'/language.js':('language.js','text/javascript; charset=utf-8'),'/d3.min.js':('d3.min.js','text/javascript; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8'),'/experience.css':('experience.css','text/css; charset=utf-8')}[path]
                    self.reply(200,(ASSETS/name).read_bytes(),kind)
                elif path=='/api/status':self.reply(200,app.status())
                elif path=='/api/matches':self.reply(200,app.matches())
                elif re.fullmatch(r'/api/matches/[1-9][0-9]{0,7}/(?:stats|lineups)', path):
                    match_id=int(path.split('/')[3])
                    match=next((row for row in app.matches()['matches'] if row['match_id']==match_id),None)
                    if match is None:self.reply(404,{'error':'UNKNOWN_MATCH'})
                    else:
                        cache=app.match_lineups if path.endswith('/lineups') else app.match_analytics
                        self.reply(200,cache.get(match))
                elif path=='/api/benchmark':self.reply(200,historical_inventory())
                elif path=='/api/media/portraits/manifest':
                    self.reply(200,public_manifest(portraits))
                elif path.startswith(PORTRAIT_URL):
                    image=portrait_path(portraits,path.removeprefix(PORTRAIT_URL))
                    try:
                        content=image.read_bytes() if image else None
                    except OSError:
                        content=None
                    if not content:self.reply(404,{'error':'PORTRAIT_UNAVAILABLE'})
                    else:self.reply(200,content,MIME_TYPES[image.suffix],cache_control='public, max-age=86400')
                elif path in ('/api/media/status', '/api/media/frame', '/api/media/clip', '/api/media/embed', '/api/media/event'):
                    self.serve_media(path, url.query)
                elif path.startswith('/api/jobs/'):
                    job=path.removeprefix('/api/jobs/')
                    with app.lock:
                        record=app.jobs.get(job)
                        if record is not None:
                            record={k:v for k,v in record.items() if k not in ('image','display_images','incident_image')}
                            record['progress']=list(record['progress'])
                    if record is None:self.reply(404,{'error':'UNKNOWN_JOB'})
                    else:self.reply(200,record)
                elif path.startswith('/api/images/'):
                    parts=path.removeprefix('/api/images/').split('/');job=parts[0]
                    image=None
                    with app.lock:
                        record=app.jobs.get(job)
                        if record is not None:
                            if len(parts)==1:image=record['image']
                            elif len(parts)==2 and parts[1] in ('0','1','2'):
                                index=int(parts[1])
                                if index<len(record['display_images']):image=record['display_images'][index]
                            elif len(parts)==2 and parts[1]=='incident':image=record.get('incident_image')
                    if image is None:self.reply(404,{'error':'IMAGE_UNAVAILABLE'})
                    else:self.reply(200,image,'image/png')
                else:self.reply(404,{'error':'NOT_FOUND'})
            except (OSError,ValueError):self.reply(503,{'error':'LOCAL_RESOURCE_UNAVAILABLE'})

        def do_POST(self):
            if not self.trusted(post=True):
                # Windows may reset a closing TCP connection with unread input.
                # Discard only a bounded body, without parsing/acting on it.
                previous=self.connection.gettimeout()
                try:
                    length=int(self.headers.get('Content-Length','0'))
                    self.connection.settimeout(1)
                    if 0<length<=8192:self.rfile.read(length)
                except (ValueError,OSError):pass
                finally:self.connection.settimeout(previous)
                self.reply(403,{'error':'LOCAL_ORIGIN_AND_TOKEN_REQUIRED'});return
            try:
                length=int(self.headers.get('Content-Length','-1'))
                if not 0<length<=8192 or self.headers.get('Content-Type')!='application/json':raise ValueError()
                def unique(pairs):
                    result={}
                    for k,v in pairs:
                        if k in result:raise ValueError()
                        result[k]=v
                    return result
                req=json.loads(self.rfile.read(length),object_pairs_hook=unique)
                path=urlsplit(self.path).path
                if path=='/api/analyze':self.reply(202,app.start(req))
                elif path=='/api/preview':self.reply(202,app.preview(req))
                elif path=='/api/moments':
                    if type(req) is not dict or set(req)!={'match_id','offset'}:raise ValueError()
                    self.reply(200,app.moments(req['match_id'],offset=req['offset']))
                elif path=='/api/moment-preview':
                    if type(req) is not dict or set(req)!={'match_id','event_uuid'}:raise ValueError()
                    self.reply(202,app.moment_preview(req))
                elif path=='/api/shot-3d':
                    if type(req) is not dict or set(req)!={'match_id','event_uuid'}:raise ValueError()
                    self.reply(202,app.shot_moment_3d(req))
                elif path=='/api/discover':
                    if type(req) is not dict or set(req)!={'match_id','query','offset'}:raise ValueError()
                    async def discover():
                        async with Client(create_server(app.workflow.service),read_timeout_seconds=180) as client:
                            if req['match_id'] is None:
                                result=await client.call_tool('find_match',dict(query=req['query'],limit=20,offset=req['offset']))
                            else:
                                result=await client.call_tool('find_transition_events',dict(match_id=req['match_id'],limit=20,offset=req['offset']))
                            return result.structured_content
                    self.reply(200,anyio.run(discover))
                else:self.reply(404,{'error':'NOT_FOUND'})
            except (ValueError,KeyError,TypeError) as exc:
                code=str(exc)
                allowed={'ONE_LOCAL_JOB_AT_A_TIME','RESEARCH_MODEL_NOT_ENABLED','SHUTTING_DOWN'}
                self.reply(400,{'error':code if code in allowed else 'INVALID_OR_UNAVAILABLE_REQUEST'})
            except Exception:self.reply(503,{'error':'LOCAL_SOURCE_UNAVAILABLE'})
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    server.daemon_threads=True
    server.application=app
    return server


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port',type=int,default=8765)
    p.add_argument('--enable-research-model',action='store_true',help='Explicitly enable unqualified, review-required local drafts and experimental model tool selection.')
    p.add_argument('--model-python',type=Path)
    p.add_argument('--foundation',type=Path)
    p.add_argument('--adapter',type=Path)
    p.add_argument('--corpus-root',type=Path,help='Verified offline literature context. Defaults to a prepared .local_corpus/prototype-literature context when present; otherwise the repository root. All source/index checks remain required.')
    p.add_argument('--private-root',type=Path,default=ROOT/'.local_corpus/prototype')
    a=p.parse_args()
    if not 1024<=a.port<=65535:p.error('Use an unprivileged loopback port')
    factory=None
    if a.enable_research_model:
        if not all((a.model_python,a.foundation,a.adapter)):p.error('Research model requires explicit model Python, pinned foundation and adapter paths')
        from tacticscopilot.integration.prototype_model import LocalModelProcess
        factory=lambda:LocalModelProcess(a.model_python,a.foundation,a.adapter,a.private_root/('worker-'+uuid.uuid4().hex))
    app=Prototype(FootballWorkflow(service=create_demo_football_tools(),
                                   private_root=a.private_root,corpus_root=literature_context_root(a.corpus_root)),factory)
    server=make_server(a.port,app)
    print(f'Local research prototype: http://127.0.0.1:{a.port} (not a qualified model release)',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close();app.close()


if __name__=='__main__':main()
