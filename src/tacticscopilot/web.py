"""Explicit loopback-only research web prototype. No cloud/CDN/telemetry/export."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import threading
from urllib.parse import urlsplit
import uuid

import anyio
from mcp import Client
from tacticscopilot.mcp_server import create_server
from tacticscopilot.integration.workflow import FootballWorkflow, ROOT
from tacticscopilot.integration.benchmark import historical_inventory
from tacticscopilot.match_browser import MatchBrowser

ASSETS=Path(__file__).with_name('web_assets')


class Prototype:
    def __init__(self,workflow=None,model_factory=None):
        self.workflow=workflow or FootballWorkflow()
        self.match_browser=None  # Optional catalogue is initialized only when requested.
        self.factory=model_factory;self.token=secrets.token_urlsafe(32)
        self.jobs={};self.lock=threading.RLock();self.executor=ThreadPoolExecutor(max_workers=1)
        self.closed=False
        self.match_cache=None

    def status(self):
        return dict(version='local-web-research-v1',model_enabled=self.factory is not None,
            model_quality='NOT_QUALIFIED_FOR_INTERFACE_HANDOFF',benchmark='PENDING_INDEPENDENT_LABELS',
            rights='LOCAL_BROWSER_ONLY',csrf=self.token)

    def matches(self):
        """Bounded metadata-only lookup. UI filtering never changes source IDs."""
        from tacticscopilot.selection import STAGES
        with self.lock:
            if self.match_cache is None:
                rows=[];offset=0
                for _ in range(4):
                    response=self.workflow.service.invoke('find_match',dict(limit=20,offset=offset))
                    if not response.get('ok'):raise ValueError('MATCH_METADATA_UNAVAILABLE')
                    page=response['result'];rows.extend(page['matches'])
                    offset=page['next_offset']
                    if offset is None:break
                self.match_cache=[m for m in rows if STAGES.get(m['stage']['id'])==m['stage']['name']]
            return dict(matches=self.match_cache,scope='TITLE_ELIMINATION_MATCHES',source_ids_unchanged=True)

    def _reserve(self,kind):
        if self.closed:raise ValueError('SHUTTING_DOWN')
        if any(j['status']=='RUNNING' for j in self.jobs.values()):raise ValueError('ONE_LOCAL_JOB_AT_A_TIME')
        while len(self.jobs)>=20:self.jobs.pop(next(iter(self.jobs)))
        job=uuid.uuid4().hex
        self.jobs[job]=dict(status='RUNNING',kind=kind,result=None,image=None,display_images=(),progress=[])
        return job

    def moments(self,match_id,offset=0):
        with self.lock:
            if self.match_browser is None:self.match_browser=MatchBrowser(self.workflow.service)
            browser=self.match_browser
        return browser.local_match_moments(match_id,offset=offset)

    def progress(self,job,row):
        with self.lock:self.jobs[job]['progress'].append(row)

    def publish_evidence(self,job,evidence):
        with self.lock:self.jobs[job]['partial_result']=evidence

    def start(self,req):
        from tacticscopilot.integration.workflow import validate_request
        if type(req) is not dict or set(req)!={'match_id','candidate_id','question','condition'}:
            raise ValueError('INVALID_REQUEST')
        validate_request(**req)
        if req['condition']!='A' and self.factory is None:raise ValueError('RESEARCH_MODEL_NOT_ENABLED')
        with self.lock:
            job=self._reserve('analysis')
            self.executor.submit(self._run,job,req)
        return dict(job_id=job,status='RUNNING')

    def _run(self,job,req):
        try:
            if (req['condition']!='A' and self.workflow.model is not None
                    and hasattr(self.workflow.model,'is_alive') and not self.workflow.model.is_alive()):
                self.workflow.model=None  # Reload only on this new explicit user request.
            if req['condition']!='A' and self.workflow.model is None:
                self.progress(job,dict(action='load_local_model',status='RUNNING'))
                self.workflow.model=self.factory()
                self.progress(job,dict(action='load_local_model',status='DONE'))
            async def execute():
                if isinstance(self.workflow,FootballWorkflow):
                    return await self.workflow.run_assisted(req['match_id'],req['candidate_id'],req['question'],req['condition'],
                        on_progress=lambda row:self.progress(job,row),on_evidence=lambda data:self.publish_evidence(job,data))
                return await self.workflow.run(req['match_id'],req['candidate_id'],req['question'],req['condition'])
            result=anyio.run(execute)
            summary=result.safe();display_images=()
            if result.png and isinstance(self.workflow,FootballWorkflow):
                self.progress(job,dict(action='prepare_readable_snapshots',status='RUNNING'))
                display=self.workflow._display_panels(req['match_id'],req['candidate_id'])
                if [p['source']['event_uuid'] for p in display.panels]!=[p['source']['event_uuid'] for p in summary['panels']]:
                    raise ValueError('DISPLAY_SOURCE_MISMATCH')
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


def make_server(port,application=None):
    app=application or Prototype()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass  # Questions, source identifiers and private paths are not logged.

        def reply(self,status,body,kind='application/json'):
            if kind=='application/json':body=json.dumps(body,allow_nan=False).encode('utf8')
            self.send_response(status)
            self.send_header('Content-Type',kind)
            self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            self.end_headers();self.wfile.write(body)

        def trusted(self,post=False):
            host=f'127.0.0.1:{self.server.server_port}'
            if self.headers.get('Host')!=host:return False
            if self.headers.get('Origin') not in (None,'http://'+host):return False
            if self.headers.get('Sec-Fetch-Site') not in (None,'same-origin','none'):return False
            return not post or self.headers.get('X-TacticsCopilot-Token')==app.token

        def do_GET(self):
            if not self.trusted():self.reply(403,{'error':'LOCAL_ORIGIN_REQUIRED'});return
            path=urlsplit(self.path).path
            try:
                if path in ('/','/app.js','/language.js','/style.css'):
                    name,kind={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),'/language.js':('language.js','text/javascript; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8')}[path]
                    self.reply(200,(ASSETS/name).read_bytes(),kind)
                elif path=='/api/status':self.reply(200,app.status())
                elif path=='/api/matches':self.reply(200,app.matches())
                elif path=='/api/benchmark':self.reply(200,historical_inventory())
                elif path.startswith('/api/jobs/'):
                    job=path.removeprefix('/api/jobs/')
                    with app.lock:record=app.jobs.get(job)
                    if record is None:self.reply(404,{'error':'UNKNOWN_JOB'})
                    else:self.reply(200,{k:v for k,v in record.items() if k not in ('image','display_images')})
                elif path.startswith('/api/images/'):
                    parts=path.removeprefix('/api/images/').split('/');job=parts[0]
                    with app.lock:record=app.jobs.get(job)
                    image=None
                    if record is not None:
                        if len(parts)==1:image=record['image']
                        elif len(parts)==2 and parts[1] in ('0','1','2') and len(record.get('display_images',()))==3:
                            image=record['display_images'][int(parts[1])]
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
    p.add_argument('--corpus-root',type=Path,help='Explicit verified offline literature context, including its corpus metadata and .local_corpus.')
    p.add_argument('--private-root',type=Path,default=ROOT/'.local_corpus/prototype')
    a=p.parse_args()
    if not 1024<=a.port<=65535:p.error('Use an unprivileged loopback port')
    factory=None
    if a.enable_research_model:
        if not all((a.model_python,a.foundation,a.adapter)):p.error('Research model requires explicit model Python, pinned foundation and adapter paths')
        from tacticscopilot.integration.prototype_model import LocalModelProcess
        factory=lambda:LocalModelProcess(a.model_python,a.foundation,a.adapter,a.private_root/('worker-'+uuid.uuid4().hex))
    app=Prototype(FootballWorkflow(private_root=a.private_root,corpus_root=a.corpus_root),factory)
    server=make_server(a.port,app)
    print(f'Local research prototype: http://127.0.0.1:{a.port} (not a qualified model release)',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close();app.close()


if __name__=='__main__':main()
