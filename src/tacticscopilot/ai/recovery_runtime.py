"""Explicit local calls through existing pinned, owned runtime implementations.

No model download or remote fallback. Historical runtime code stays unchanged.
"""
from copy import deepcopy
import json,os,socket,subprocess,time,urllib.request,uuid
from pathlib import Path
from .local_llm_context import LocalOllama
from .local_llm_context import file_hash,NoRedirect,PINS
from .document_ingestion import LocalCorpusStore
from .local_visual_grounding import LocalVisionRuntime
from .tactical_local_runtime import TacticalVisionRuntime
from .tactical_geometry import require

MODELS=("granite4:3b","qwen3-vl:2b-instruct","qwen3-vl:4b-instruct-q4_K_M")
OPTIONAL="qwen2.5vl:3b"


class OptionalVisionRuntime:
    """The single conditional official acquisition, integrated vision GGUF."""
    def __init__(self,root):
        self.store=LocalCorpusStore(root);self.models=self.store.path("tactical_model_recovery/models")
        self.exe=Path(os.environ["LOCALAPPDATA"])/"Programs/Ollama/ollama.exe";self.proc=None;self.log=None
        require(file_hash(self.exe)==PINS["runtime_executable_sha256"],"RUNTIME_CHANGED")
        path=self.models/"manifests/registry.ollama.ai/library/qwen2.5vl/3b"
        require(file_hash(path)=="85ba0d3634ea7ffa04c0d5d39d7830c94a69c5c63fdb5e4bf1af6251440aae96","OPTIONAL_MANIFEST_CHANGED")
        m=json.loads(path.read_text());layers=[]
        for d in [m["config"],*m["layers"]]:
            h=d["digest"].removeprefix("sha256:");require(len(h)==64 and all(c in "0123456789abcdef" for c in h),"BAD_LAYER_DIGEST")
            p=self.models/"blobs"/("sha256-"+h)
            require(p.is_file() and not p.is_symlink() and p.stat().st_size==d["size"] and file_hash(p)==h,"OPTIONAL_MODEL_LAYER_CHANGED")
            layers.append({"sha256":h,"bytes":d["size"],"media_type":d["mediaType"]})
        self.identity={"model":OPTIONAL,"runtime_version":"0.40.8","runtime_sha256":file_hash(self.exe),
            "manifest_sha256":file_hash(path),"api_model_digest":"fb90415cde1ef08aa669ae74b082d49b158729b6db1ab183c941417d507e71a1",
            "weights_sha256":"e9758e589d443f653821b7be9bb9092c1bf7434522b70ec6e83591b1320fdb4d",
            "projector":"INTEGRATED_VISION_IN_PINNED_GGUF_NO_SEPARATE_PROJECTOR_LAYER",
            "license":"Apache-2.0","license_sha256":"832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e","layers":layers}
        require(sum(l["bytes"] for l in layers)<4000000000 and {self.identity["weights_sha256"],self.identity["api_model_digest"],self.identity["license_sha256"]}<={l["sha256"] for l in layers},"OPTIONAL_MODEL_PINS_CHANGED")
        self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())

    def request(self,route,value=None,timeout=20):
        require(route in ("/api/version","/api/show","/api/tags","/api/chat","/api/ps","/api/generate"),"OPTIONAL_ROUTE_FORBIDDEN")
        raw=None if value is None else json.dumps(value).encode();require(raw is None or len(raw)<12000000,"REQUEST_LIMIT")
        try:
            req=urllib.request.Request("http://127.0.0.1:11438"+route,data=raw,headers={"Content-Type":"application/json"})
            with self.opener.open(req,timeout=timeout) as r:
                require(r.status==200 and r.geturl()=="http://127.0.0.1:11438"+route and r.headers.get_content_type()=="application/json","LOCAL_HTTP_BOUNDARY")
                data=r.read(131073);require(len(data)<=131072,"RESPONSE_LIMIT");return json.loads(data)
        except (OSError,ValueError):raise ValueError("OPTIONAL_LOCAL_RUNTIME_UNAVAILABLE") from None

    def __enter__(self):
        with socket.socket() as sock:require(sock.connect_ex(("127.0.0.1",11438))!=0,"PORT_IN_USE_NO_ATTACH")
        env={k:v for k,v in os.environ.items() if k.upper() not in ("HTTP_PROXY","HTTPS_PROXY","ALL_PROXY","OLLAMA_API_KEY")}
        env.update(OLLAMA_HOST="127.0.0.1:11438",OLLAMA_MODELS=str(self.models),OLLAMA_NO_CLOUD="1",OLLAMA_NOHISTORY="1",OLLAMA_DEBUG="false",OLLAMA_NUM_PARALLEL="1",OLLAMA_MAX_LOADED_MODELS="1")
        path=self.store.path("tactical_model_recovery/runtime/"+uuid.uuid4().hex+".log");path.parent.mkdir(parents=True,exist_ok=True);self.log=path.open("xb")
        self.proc=subprocess.Popen([str(self.exe),"serve"],env=env,stdin=subprocess.DEVNULL,stdout=self.log,stderr=self.log,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        try:
            for _ in range(120):
                require(self.proc.poll() is None,"OWNED_PROCESS_EXITED")
                try:
                    if self.request("/api/version")["version"]=="0.40.8":break
                except ValueError:time.sleep(.25)
            else:raise ValueError("OWNED_PROCESS_START_TIMEOUT")
            self.log.flush();require(b"Ollama cloud disabled: true" in path.read_bytes(),"CLOUD_DISABLE_NOT_CONFIRMED")
            show=self.request("/api/show",{"model":OPTIONAL});tags=self.request("/api/tags")
            entry=next(x for x in tags["models"] if x["name"]==OPTIONAL)
            require(entry["digest"]==self.identity["api_model_digest"] and "vision" in show.get("capabilities",[]) and not show.get("remote_host") and not show.get("remote_model"),"OPTIONAL_VISION_IDENTITY_CHANGED")
            self.identity.update(process_id=self.proc.pid,capabilities=show["capabilities"],cloud_disable_log_confirmed=True)
            return self
        except BaseException:self.__exit__(None,None,None);raise

    def __exit__(self,*args):
        if self.proc is not None and self.proc.poll() is None:
            try:self.request("/api/generate",{"model":OPTIONAL,"keep_alive":0},timeout=10)
            except ValueError:pass
            self.proc.terminate()
            try:self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait(timeout=10)
        if self.log is not None:self.log.close()


class RecoveryRuntime:
    def __init__(self,root,model):
        require(model in (*MODELS,OPTIONAL),"UNAPPROVED_RECOVERY_MODEL")
        self.backend={MODELS[0]:LocalOllama,MODELS[1]:LocalVisionRuntime,MODELS[2]:TacticalVisionRuntime,OPTIONAL:OptionalVisionRuntime}[model](root)
        self.model=model;self.identity=deepcopy(self.backend.identity)

    def __enter__(self):
        self.backend.__enter__();self.identity=deepcopy(self.backend.identity)
        require(self.identity.get("cloud_disable_log_confirmed") is True,"CLOUD_DISABLE_NOT_CONFIRMED")
        return self

    def generate(self,request):
        require(request.get("model")==self.model and request.get("stream") is False,"RECOVERY_REQUEST_MODEL_MISMATCH")
        require(set(request)<= {"model","stream","keep_alive","format","options","messages"},"UNSUPPORTED_RUNTIME_FIELDS")
        require(self.backend.proc is not None and self.backend.proc.poll() is None,"OWNED_RUNTIME_NOT_RUNNING")
        reply=self.backend.request("/api/chat",request,timeout=180)
        require(reply.get("model")==self.model and reply.get("done") is True and reply.get("done_reason")=="stop"
                and reply.get("eval_count",0)>0 and reply.get("prompt_eval_count",0)>0,"INCOMPLETE_LOCAL_EXECUTION")
        return reply

    def __exit__(self,*args):return self.backend.__exit__(*args)
