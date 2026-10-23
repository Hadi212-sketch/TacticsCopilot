"""One pinned 4B vision runtime. No downloads, external endpoints or fallback."""
from copy import deepcopy
import json
import os
from pathlib import Path
import socket
import subprocess
import time
import urllib.request
import uuid
from .document_ingestion import LocalCorpusStore
from .local_llm_context import file_hash, NoRedirect, PINS
from .tactical_geometry import require, TacticalError

MODEL="qwen3-vl:4b-instruct-q4_K_M"
ENDPOINT="http://127.0.0.1:11437"
REGISTRY="84f7ed8042fa7cdbd902f7dcb7d0370e032095047cc3244179f263b77b5bc318"
MANIFEST="8708ab6acc5eed95c57d3d4b68c08f85eb197840827c097c7d9ed49f2a030c6e"
WEIGHTS="3a859c4dca6883593e389a08987f04762f2a374d475cabc1538360473a72b1da"
PROJECTOR="70ac570fd36b65a64fbb99883c34d5196368c1cf8f63d8402802a34a0ed2b363"
LICENSE="7339fa418c9ad3e8e12e74ad0fd26a9cc4be8703f9c110728a992b193be85cb2"
OPTIONS={"seed":212,"temperature":0,"num_predict":512,"num_ctx":4096,"num_thread":4,"num_gpu":99,"repeat_penalty":1.1}


class TacticalVisionRuntime:
    def __init__(self,root,endpoint=ENDPOINT):
        require(endpoint==ENDPOINT,"ONLY_OWNED_TACTICAL_LOOPBACK_ALLOWED")
        self.store=LocalCorpusStore(root);self.models=self.store.path("tactical_intelligence/models")
        self.exe=Path(os.environ["LOCALAPPDATA"])/"Programs/Ollama/ollama.exe"
        require(self.exe.is_file() and file_hash(self.exe)==PINS["runtime_executable_sha256"],"RUNTIME_CHANGED")
        path=self.models/"manifests/registry.ollama.ai/library/qwen3-vl/4b-instruct-q4_K_M"
        require(path.is_file() and file_hash(path)==MANIFEST,"MODEL_MANIFEST_CHANGED")
        m=json.loads(path.read_text(encoding="utf-8"));layers=[]
        for layer in [m["config"],*m["layers"]]:
            h=layer["digest"].removeprefix("sha256:")
            require(len(h)==64 and all(c in "0123456789abcdef" for c in h),"INVALID_LAYER_DIGEST")
            p=self.models/"blobs"/("sha256-"+h)
            require(p.is_file() and not p.is_symlink() and p.stat().st_size==layer["size"] and file_hash(p)==h,"MODEL_LAYER_CHANGED")
            layers.append({"sha256":h,"bytes":layer["size"],"media_type":layer["mediaType"]})
        require({WEIGHTS,PROJECTOR,LICENSE,REGISTRY}<={l["sha256"] for l in layers}
                and sum(l["bytes"] for l in layers)<4000000000,"MODEL_PIN_OR_SIZE_CHANGED")
        self.identity={"model":MODEL,"runtime":"0.40.8","runtime_sha256":file_hash(self.exe),"manifest_sha256":MANIFEST,
                       "registry_sha256":REGISTRY,"weights_sha256":WEIGHTS,"projector_sha256":PROJECTOR,
                       "license":"Apache-2.0","license_sha256":LICENSE,"layers":layers}
        self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
        self.proc=None;self.log=None

    def request(self,route,value=None,timeout=20):
        require(route in ("/api/version","/api/show","/api/tags","/api/chat","/api/ps","/api/generate"),"INFERENCE_ROUTE_FORBIDDEN")
        raw=None if value is None else json.dumps(value).encode()
        require(raw is None or len(raw)<=12*1024*1024,"REQUEST_SIZE_LIMIT")
        try:
            req=urllib.request.Request(ENDPOINT+route,data=raw,headers={"Content-Type":"application/json"})
            with self.opener.open(req,timeout=timeout) as r:
                require(r.status==200 and r.geturl()==ENDPOINT+route and r.headers.get_content_type()=="application/json","LOCAL_HTTP_BOUNDARY")
                data=r.read(131073);require(len(data)<=131072,"RESPONSE_SIZE_LIMIT")
                return json.loads(data)
        except (OSError,ValueError):raise TacticalError("LOCAL_VLM_UNAVAILABLE") from None

    def __enter__(self):
        with socket.socket() as sock:require(sock.connect_ex(("127.0.0.1",11437))!=0,"PORT_IN_USE_NO_ATTACH")
        env={k:v for k,v in os.environ.items() if k.upper() not in ("HTTP_PROXY","HTTPS_PROXY","ALL_PROXY","OLLAMA_API_KEY")}
        env.update(OLLAMA_HOST="127.0.0.1:11437",OLLAMA_MODELS=str(self.models),OLLAMA_NO_CLOUD="1",OLLAMA_NOHISTORY="1",
                   OLLAMA_DEBUG="false",OLLAMA_NUM_PARALLEL="1",OLLAMA_MAX_LOADED_MODELS="1",OLLAMA_MAX_QUEUE="1")
        path=self.store.path("tactical_intelligence/runtime/"+uuid.uuid4().hex+".log");path.parent.mkdir(parents=True,exist_ok=True)
        self.log=path.open("wb")
        self.proc=subprocess.Popen([str(self.exe),"serve"],env=env,stdin=subprocess.DEVNULL,stdout=self.log,stderr=self.log,
                                   creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        try:
            for _ in range(120):
                require(self.proc.poll() is None,"LOCAL_PROCESS_EXITED")
                try:
                    if self.request("/api/version")["version"]=="0.40.8":break
                except TacticalError:time.sleep(.25)
            else:raise TacticalError("LOCAL_START_TIMEOUT")
            self.log.flush();require(b"Ollama cloud disabled: true" in path.read_bytes(),"CLOUD_DISABLE_NOT_CONFIRMED")
            show=self.request("/api/show",{"model":MODEL});tags=self.request("/api/tags")
            entry=next(m for m in tags["models"] if m["name"]==MODEL)
            require(entry["digest"]==REGISTRY and "vision" in show.get("capabilities",[]) and not show.get("remote_host")
                    and not show.get("remote_model") and not entry.get("remote_host"),"LOCAL_VISION_IDENTITY_MISMATCH")
            self.identity.update(process_id=self.proc.pid,cloud_disable_log_confirmed=True,capabilities=show["capabilities"])
            return self
        except BaseException:
            self.__exit__(None,None,None);raise

    def generate(self,request):
        require(self.proc is not None and self.proc.poll() is None,"OWNED_RUNTIME_NOT_RUNNING")
        require(request.get("model")==MODEL and request.get("options")==OPTIONS
                and request.get("stream") is False,"UNREGISTERED_GENERATION_CONFIG")
        reply=self.request("/api/chat",request,timeout=180)
        require(reply.get("model")==MODEL and reply.get("done") is True and reply.get("done_reason")=="stop"
                and reply.get("eval_count",0)>0 and reply.get("prompt_eval_count",0)>0,"INFERENCE_INCOMPLETE")
        return reply

    def __exit__(self,*args):
        if self.proc is not None and self.proc.poll() is None:
            try:self.request("/api/generate",{"model":MODEL,"keep_alive":0},timeout=10)
            except TacticalError:pass
            self.proc.terminate()
            try:self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait(timeout=10)
        if self.log is not None:self.log.close()
