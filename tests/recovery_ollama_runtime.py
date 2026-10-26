"""Owned current signed runtime; historical 0.40.8 pins remain unchanged.

The already-installed official executable is 0.40.11. It was not upgraded by this
assignment. A separate explicit binding prevents silently relabeling history.
"""
from copy import deepcopy
import json
import os
from pathlib import Path
import socket
import subprocess
import threading
import time
import urllib.request
import uuid

from tacticscopilot.ai import elite_runtime as legacy
from tacticscopilot.ai.local_llm_context import file_hash,NoRedirect
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
import run_ministral_recovery as study

EXE_SHA='cc00918e2d25577969c929a1004be054781b8bff25819c1be19ca2f7b7bb4012'
VERSION='0.40.11'
ENDPOINT='http://127.0.0.1:11442'


class OwnedRuntime(legacy.Runtime):
    def __init__(self,root,candidate,identity):
        assert candidate in ('A','G')and identity['id']==candidate and identity['status']=='INSTALLED_AUTHENTICATED'
        self.store=LocalCorpusStore(root);self.key=candidate;self.identity=deepcopy(identity)
        self.exe=Path(os.environ['LOCALAPPDATA'])/'Programs/Ollama/ollama.exe'
        assert file_hash(self.exe)==EXE_SHA,'CURRENT_RUNTIME_DRIFT_REFUSE_AUTOMATIC_UPDATE'
        self.identity.update(runtime=VERSION,runtime_sha256=EXE_SHA,
            historical_runtime_preserved_as_record=True,global_runtime_updated_by_assignment=False)
        self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
        self.proc=None;self.log=None;self.stopping=threading.Event();self.samples=[];self.unsafe=False

    def http(self,route,payload=None,timeout=15):
        assert route in ('/api/version','/api/tags','/api/show','/api/ps','/api/chat','/api/generate')
        req=urllib.request.Request(ENDPOINT+route,data=None if payload is None else json.dumps(payload).encode(),
            headers={'Content-Type':'application/json'})
        with self.opener.open(req,timeout=timeout)as result:
            data=result.read(2097153);assert len(data)<=2097152;return json.loads(data)

    def __enter__(self):
        with socket.socket()as sock:assert sock.connect_ex(('127.0.0.1',11442))!=0,'PORT_IN_USE_DO_NOT_ATTACH'
        env={k:v for k,v in os.environ.items()if k.upper()not in ('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','OLLAMA_API_KEY')}
        env.update(OLLAMA_HOST='127.0.0.1:11442',OLLAMA_MODELS=str(self.store.path(legacy.AREA+'models')),
            OLLAMA_NO_CLOUD='1',OLLAMA_NOHISTORY='1',OLLAMA_DEBUG='false',OLLAMA_NUM_PARALLEL='1',
            OLLAMA_MAX_LOADED_MODELS='1',OLLAMA_GPU_OVERHEAD='536870912',OLLAMA_MAX_QUEUE='1')
        path=study.AREA/'runtime_logs'/(uuid.uuid4().hex+'.log');path.parent.mkdir(exist_ok=True);self.log=path.open('xb')
        self.proc=subprocess.Popen([str(self.exe),'serve'],env=env,stdin=subprocess.DEVNULL,stdout=self.log,
                                   stderr=self.log,creationflags=0x08000000)
        try:
            for _ in range(100):
                assert self.proc.poll()is None,'OWNED_RUNTIME_EXITED'
                try:
                    if self.http('/api/version')['version']==VERSION:break
                except OSError:time.sleep(.2)
            else:raise RuntimeError('OWNED_RUNTIME_START_TIMEOUT')
            self.log.flush();assert b'Ollama cloud disabled: true'in path.read_bytes(),'CLOUD_DISABLE_NOT_CONFIRMED'
            show=self.http('/api/show',{'model':legacy.TAGS[self.key]});tags=self.http('/api/tags')
            tag=next(t for t in tags['models']if t['name']==legacy.TAGS[self.key])
            assert not show.get('remote_host')and not show.get('remote_model')and not tag.get('remote_host')
            assert 'vision'in show.get('capabilities',[])
            self.identity.update(process_id=self.proc.pid,cloud_disable_log_confirmed=True,api_digest=tag['digest'],
                capabilities=show.get('capabilities',[]),details=show.get('details'))
            return self
        except BaseException:self.__exit__();raise

    def _monitor(self):
        while not self.stopping.is_set():
            r=legacy.resources();self.samples.append(r)
            if r['ram_free_bytes']<4*1024**3 or r.get('gpu_temperature',0)>=83:
                self.unsafe=True
                if self.proc and self.proc.poll()is None:self.proc.terminate()
                return
            self.stopping.wait(.5)
