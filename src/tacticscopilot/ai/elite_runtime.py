"""One owned local elite tournament runtime and append-only attempt reservations.

No acquisition, inference or network activity on import. Model identity comes
from reviewed official manifests, not a response or caller-proposed fingerprint.
"""
from copy import deepcopy
import ctypes,json,os,re,socket,subprocess,threading,time,urllib.request,uuid
from pathlib import Path
from .document_extraction import config_hash
from .document_ingestion import LocalCorpusStore
from .local_llm_context import file_hash,NoRedirect,PINS,utcnow
from .tactical_geometry import require

TAGS={'A':'qwen3-vl:4b-instruct-q4_K_M','B':'qwen3-vl:8b-instruct-q4_K_M',
      'C':'qwen3-vl:8b-thinking-q4_K_M','D':'gemma4:e4b-it-q4_K_M',
      'E':'qwen3:8b-q4_K_M','F':'qwen3.5:9b-q4_K_M','G':'ministral-3:8b-instruct-2512-q4_K_M'}
NATIVE={'C','D','E','F'}
AREA='elite_tournament/'
ENDPOINT='http://127.0.0.1:11440'


class Budget:
    LIMIT=520
    CAPS={'qualification':100,'text':280,'real':40,'vision':72,'probe':8}

    def __init__(self,path,assignment_id,*,initialize=False):
        self.path=Path(path);self.path.mkdir(parents=True,exist_ok=True)
        value={'version':'elite-budget-v1','assignment_id':assignment_id,'limit':520,'phase_caps':self.CAPS,'probes_total':8}
        p=self.path/'binding.json'
        if initialize:
            with p.open('x',encoding='utf-8') as f:json.dump(value,f,sort_keys=True)
        require(json.loads(p.read_text())==value,'BUDGET_BINDING_CHANGED')

    def entries(self):
        paths=sorted(self.path.glob('attempt-*.json'))
        require([p.name for p in paths]==[f'attempt-{i:03d}.json' for i in range(1,len(paths)+1)] and len(paths)<=520,'BUDGET_GAP_OR_OVERRUN')
        return [json.loads(p.read_text()) for p in paths]

    def reserve(self,candidate,phase,trial,stage,request_hash,specification_id):
        require(candidate in TAGS and phase in (*self.CAPS,'probe') and stage in ('intent','perspective','vision','probe','explanation'), 'INVALID_RESERVATION')
        require(all(type(x) is str and re.fullmatch('[0-9a-f]{64}',x) for x in (request_hash,specification_id)),'INVALID_RESERVATION_HASH')
        require(type(trial) is str and re.fullmatch('[A-Za-z0-9_-]{1,40}',trial),'INVALID_TRIAL')
        entries=self.entries()
        require(len(entries)<520,'GLOBAL_BUDGET_EXHAUSTED')
        same=[e for e in entries if e['candidate']==candidate and e['phase']==phase]
        require(not any(e['trial']==trial and e['stage']==stage for e in same),'NO_AUTOMATIC_RETRY')
        require(sum(e['phase']==phase for e in entries)<self.CAPS[phase],'PHASE_BUDGET_EXHAUSTED')
        n=len(entries)+1;d={'number':n,'candidate':candidate,'phase':phase,'trial':trial,'stage':stage,
                          'request_sha256':request_hash,'specification_id':specification_id,'reserved_at':utcnow()}
        with (self.path/f'attempt-{n:03d}.json').open('x',encoding='utf-8') as f:json.dump(d,f,sort_keys=True)
        return n


def memory():
    class Status(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in
                  ('total','free','page_total','page_free','virtual_total','virtual_free','extended_free')]
    d=Status();d.length=ctypes.sizeof(d)
    require(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(d))!=0,'MEMORY_PROBE_FAILED')
    return {'ram_total_bytes':d.total,'ram_free_bytes':d.free}


def resources():
    d=memory()
    try:
        raw=subprocess.check_output(['nvidia-smi','--query-gpu=memory.used,memory.free,utilization.gpu,temperature.gpu',
             '--format=csv,noheader,nounits'],text=True,creationflags=0x08000000,timeout=5)
        values=[float(x.strip()) for x in raw.strip().split(',')]
        d.update(gpu_used_mib=values[0],gpu_free_mib=values[1],gpu_utilization=values[2],gpu_temperature=values[3])
    except (OSError,ValueError,subprocess.SubprocessError):d['gpu_probe']='UNAVAILABLE'
    return d


def inventory(root):
    store=LocalCorpusStore(root);initial=json.loads(store.path(AREA+'candidate_inventory_initial.json').read_text())
    rows=[]
    for item in initial:
        key=item['id'];name,tag=TAGS[key].split(':');path=store.path(AREA+f'models/manifests/registry.ollama.ai/library/{name}/{tag}')
        if not path.exists():rows.append({'id':key,'tag':TAGS[key],'status':'ACQUISITION_FAILED'});continue
        m=json.loads(path.read_text());layers=[]
        if key in ('B','C','D','G'):
            receipt=store.path(AREA+f'official/{key}-manifest.json')
            official=json.loads(receipt.read_text())
            # Ollama 0.40.8 retains the exact upstream manifest as one extra
            # content-addressed layer. Accept only that authenticated receipt.
            appended={'mediaType':'application/vnd.docker.distribution.manifest.v2+json',
                      'digest':'sha256:'+file_hash(receipt),'size':receipt.stat().st_size}
            require(m=={**official,'layers':official['layers']+[appended]},'OFFICIAL_MANIFEST_SUBSTITUTED')
        if key not in ('B','C','D','G'):
            require(file_hash(path)==item['manifest_sha256'],'REUSED_MANIFEST_SUBSTITUTED')
        for layer in [m['config'],*m['layers']]:
            h=layer['digest'].removeprefix('sha256:');require(re.fullmatch('[0-9a-f]{64}',h),'INVALID_LAYER_DIGEST')
            p=store.path(AREA+'models/blobs/sha256-'+h)
            require(not p.is_symlink() and p.stat().st_size==layer['size'] and file_hash(p)==h,'MODEL_LAYER_CHANGED')
            layers.append({'sha256':h,'bytes':layer['size'],'media_type':layer['mediaType']})
        config=json.loads(store.path(AREA+'models/blobs/sha256-'+m['config']['digest'].split(':')[1]).read_text())
        license_layer=next(x for x in layers if x['media_type'].endswith('.license'))
        license_text=store.path(AREA+'models/blobs/sha256-'+license_layer['sha256']).read_text(encoding='utf-8')
        require('Apache License' in license_text and '2.0' in license_text,'LICENSE_NOT_REVIEWED')
        row={'id':key,'tag':TAGS[key],'status':'INSTALLED_AUTHENTICATED','family':config.get('model_family'),
             'quantization':config.get('file_type'),'manifest_sha256':file_hash(path),'config_sha256':m['config']['digest'].split(':')[1],
             'license':'Apache-2.0','license_sha256':license_layer['sha256'],'layers':layers,
             'bytes':sum(x['bytes'] for x in layers),'vision':key!='E',
             'weights_sha256':next(x['sha256'] for x in layers if x['media_type'].endswith('.model')),
             'projector_sha256':next((x['sha256'] for x in layers if x['media_type'].endswith('.projector')),None),'projector_binding':'EMBEDDED_MAIN_GGUF' if key=='G' else 'SEPARATE_LAYER' if key!='E' else 'NOT_APPLICABLE'}
        rows.append(row)
    return rows


class Runtime:
    def __init__(self,root,candidate,identity):
        require(candidate in TAGS and identity['id']==candidate and identity['tag']==TAGS[candidate]
                and identity['status']=='INSTALLED_AUTHENTICATED','UNREVIEWED_CANDIDATE')
        self.store=LocalCorpusStore(root);self.key=candidate;self.identity=deepcopy(identity)
        self.exe=Path(os.environ['LOCALAPPDATA'])/'Programs/Ollama/ollama.exe'
        require(file_hash(self.exe)==PINS['runtime_executable_sha256'],'RUNTIME_CHANGED_NO_UPGRADE')
        self.identity.update(runtime='0.40.8',runtime_sha256=file_hash(self.exe))
        self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
        self.proc=None;self.log=None;self.stopping=threading.Event();self.samples=[];self.unsafe=False

    def http(self,route,payload=None,timeout=15):
        require(route in ('/api/version','/api/tags','/api/show','/api/ps','/api/chat','/api/generate'),'UNSUPPORTED_ROUTE')
        req=urllib.request.Request(ENDPOINT+route,data=None if payload is None else json.dumps(payload).encode('utf-8'),headers={'Content-Type':'application/json'})
        with self.opener.open(req,timeout=timeout) as r:
            require(r.status==200 and r.geturl()==ENDPOINT+route and r.headers.get_content_type()=='application/json','LOCAL_HTTP_BOUNDARY')
            data=r.read(2097153);require(len(data)<=2097152,'RESPONSE_TOO_LARGE');return json.loads(data)

    def __enter__(self):
        with socket.socket() as sock:require(sock.connect_ex(('127.0.0.1',11440))!=0,'PORT_IN_USE_DO_NOT_ATTACH')
        env={k:v for k,v in os.environ.items() if k.upper() not in ('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','OLLAMA_API_KEY')}
        env.update(OLLAMA_HOST='127.0.0.1:11440',OLLAMA_MODELS=str(self.store.path(AREA+'models')),OLLAMA_NO_CLOUD='1',
                   OLLAMA_NOHISTORY='1',OLLAMA_DEBUG='false',OLLAMA_NUM_PARALLEL='1',OLLAMA_MAX_LOADED_MODELS='1',
                   OLLAMA_GPU_OVERHEAD='536870912',OLLAMA_MAX_QUEUE='1')
        path=self.store.path(AREA+'runtime/'+uuid.uuid4().hex+'.log');path.parent.mkdir(exist_ok=True);self.log=path.open('xb')
        self.proc=subprocess.Popen([str(self.exe),'serve'],env=env,stdin=subprocess.DEVNULL,stdout=self.log,stderr=self.log,creationflags=0x08000000)
        try:
            for _ in range(100):
                require(self.proc.poll() is None,'RUNTIME_EXITED')
                try:
                    if self.http('/api/version')['version']=='0.40.8':break
                except OSError:time.sleep(.2)
            else:raise ValueError('RUNTIME_START_TIMEOUT')
            self.log.flush();require(b'Ollama cloud disabled: true' in path.read_bytes(),'CLOUD_NOT_DISABLED')
            show=self.http('/api/show',{'model':TAGS[self.key]});tags=self.http('/api/tags')
            tag=next(t for t in tags['models'] if t['name']==TAGS[self.key])
            require(not show.get('remote_host') and not show.get('remote_model') and not tag.get('remote_host'),'REMOTE_MODEL_FORBIDDEN')
            require(('vision' in show.get('capabilities',[]))==self.identity['vision'],'VISION_CAPABILITY_MISMATCH')
            self.identity.update(process_id=self.proc.pid,cloud_disable_log_confirmed=True,api_digest=tag['digest'],
                                 capabilities=show.get('capabilities',[]),thinking=show.get('thinking'),details=show.get('details'))
            return self
        except BaseException:self.__exit__();raise

    def _monitor(self):
        while not self.stopping.is_set():
            sample=resources();self.samples.append(sample)
            if sample['ram_free_bytes']<int(2.5*2**30) or sample.get('gpu_temperature',0)>=88:
                self.unsafe=True
                if self.proc and self.proc.poll() is None:self.proc.terminate()
                return
            self.stopping.wait(.5)

    def infer(self,request,budget,spec,trial,phase,stage):
        require(self.proc is not None and self.proc.poll() is None,'OWNED_RUNTIME_REQUIRED')
        require(request['model']==TAGS[self.key] and request['stream'] is False and set(request)<=
                {'model','stream','keep_alive','format','options','messages','think'},'REQUEST_BOUNDARY')
        require(request.get('think')==(self.key in NATIVE),'NATIVE_ROLE_MUST_BE_PRESERVED')
        require(request['options'].get('num_ctx')==4096 and 1<=request['options'].get('num_predict',0)<=3072,'RESOURCE_CONFIG_CHANGED')
        require(self.key not in NATIVE or 'format' not in request,'NATIVE_GRAMMAR_INTERFERENCE')
        n=budget.reserve(self.key,phase,trial,stage,config_hash(request),spec)
        start=time.perf_counter();reply=None;error=None;self.samples=[resources()];self.unsafe=False;self.stopping.clear()
        monitor=threading.Thread(target=self._monitor,daemon=True);monitor.start()
        try:
            reply=self.http('/api/chat',request,timeout=180)
            require(reply.get('model')==TAGS[self.key] and reply.get('done') is True and reply.get('done_reason')=='stop'
                    and reply.get('eval_count',0)>0 and reply.get('prompt_eval_count',0)>0,'INCOMPLETE_GENERATION')
        except Exception:error='RESOURCE_SAFETY_STOP' if self.unsafe else 'LOCAL_GENERATION_FAILED'
        finally:self.stopping.set();monitor.join(timeout=7)
        loaded=None
        if self.proc.poll() is None:
            try:loaded=self.http('/api/ps')
            except Exception:pass
        return {'number':n,'reply':reply,'error':error,'seconds':time.perf_counter()-start,'samples':deepcopy(self.samples),
                'loaded':loaded}

    def __exit__(self,*args):
        self.stopping.set()
        if self.proc and self.proc.poll() is None:
            try:self.http('/api/generate',{'model':TAGS[self.key],'keep_alive':0},timeout=10)
            except Exception:pass
            self.proc.terminate()
            try:self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait()
        if self.log:self.log.close()
