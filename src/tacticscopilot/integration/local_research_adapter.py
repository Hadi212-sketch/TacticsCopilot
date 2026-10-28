"""Explicit host-only local draft worker; no import-time inference or service.

Use in a dedicated process: the reused offline loader denies networking in that
process. This prepares a future research interface, not a UI or new MCP tool.
Committed pins select the artifact; model input cannot supply replacement pins.
"""
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys
from importlib.metadata import version

from tacticscopilot.ai.readiness_experiment import fingerprint

ROOT = Path(__file__).resolve().parents[3]
MANIFEST = ROOT/'corpus/step114_readiness_handoff.json'
WARNINGS = (
    'Untrusted local model draft; human review required.',
    'Exact football quantities must come from the authenticated Python metrics.',
    'Anonymous partial snapshots do not establish identity, tracking, pressure absence or causation.',
    'No benchmark approval, whole-team inference or external source/image transmission is authorized.',
)


def file_digest(path):
    h=sha256()
    with path.open('rb')as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def validate_input(request_id, question, track, packet):
    if (not isinstance(request_id,str) or re.fullmatch(r'[A-Za-z0-9_-]{1,80}',request_id) is None
            or track not in ('text','visual','combined','explain')
            or not isinstance(question,str) or not question.strip() or len(question)>2400
            or (packet is not None and type(packet) is not dict)):
        raise ValueError('INVALID_LOCAL_DRAFT_INPUT')
    if packet is not None:
        def inspect(value):
            if isinstance(value,dict):
                if set(value)&{'gold','expected','target','answer_key','raw_event','raw_frame','freeze_frame','excluded_players'}:
                    raise ValueError('PRIVILEGED_OR_RAW_RECORD_IN_MODEL_INPUT')
                for v in value.values():inspect(v)
            elif isinstance(value,list):
                for v in value:inspect(v)
        inspect(packet)
        if len(json.dumps(packet,allow_nan=False))>24000:
            raise ValueError('MODEL_PACKET_TOO_LARGE')


def envelope(record, parameter_sha256):
    """No source packet, image bytes or local paths in the returned envelope.

The draft itself is untrusted model text and may contain errors. This function
does not certify, rewrite, publish or establish semantic entailment of it.
"""
    return dict(status='UNTRUSTED_DRAFT_REVIEW_REQUIRED',draft=record['raw'],
        structured_draft=deepcopy(record['parsed']),adapter_parameter_sha256=parameter_sha256,
        output_token_sha256=record['output_token_sha256'],
        source_authentication='NOT_ASSESSED_BY_MODEL',benchmark_eligibility='NOT_ASSESSED',
        human_review='PENDING',production_authorized=False,warnings=list(WARNINGS))


class LocalResearchAdapter:
    """One explicitly loaded artifact and bounded requests, with private receipts.

Supply trusted host-generated evidence projections only, never model-generated
replacement source records. Source authentication remains the original adapter's
job. A schema-valid draft is not authenticated football evidence.
"""
    def __init__(self, foundation_path, adapter_path, work_root, *, diagnostic_only=False):
        self.runtime=None
        manifest=json.loads(MANIFEST.read_text(encoding='utf8'))
        if manifest['handoff_id']!=fingerprint({k:v for k,v in manifest.items()if k!='handoff_id'}):
            raise ValueError('HANDOFF_MANIFEST_CHANGED')
        if manifest['status']!='SYNTHETIC_RESEARCH_CRITERIA_MET' and not diagnostic_only:
            raise ValueError('ARTIFACT_NOT_QUALIFIED_FOR_INTERFACE_HANDOFF')
        for name,pin in manifest['implementation'].items():
            if file_digest(ROOT/name)!=pin:
                raise ValueError('PINNED_LOADER_CHANGED')
        if any(version(name)!=pin for name,pin in manifest['packages'].items()):
            raise ValueError('TESTED_MODEL_ENVIRONMENT_REQUIRED')
        foundation=json.loads((ROOT/'corpus/balanced_multimodal_foundation_manifest.json').read_text())['models']['qwen']
        assets=foundation['weight_shards']|foundation['tokenizer_template_config_and_license_declaration']
        if manifest['foundation_revision']!=foundation['revision']:
            raise ValueError('FOUNDATION_REVISION_MISMATCH')
        paths=[Path(p).resolve(strict=True)for p in (foundation_path,adapter_path)]
        for directory,pins in ((paths[0],assets),(paths[1],manifest['adapter_files'])):
            for name,pin in pins.items():
                if Path(name).name!=name:raise ValueError('NONLOCAL_ASSET_NAME')
                path=directory/name
                if path.stat().st_size!=pin['bytes'] or file_digest(path)!=pin['sha256']:
                    raise ValueError('PINNED_MODEL_ASSET_CHANGED')
        self.area=Path(work_root)
        if not self.area.is_absolute() or self.area.exists():raise ValueError('NEW_ABSOLUTE_PRIVATE_WORK_ROOT_REQUIRED')
        self.area.mkdir(parents=False)
        if sys.platform=='win32':
            import getpass,subprocess
            subprocess.run(['icacls',str(self.area),'/inheritance:r','/grant:r',
                getpass.getuser()+':(OI)(CI)F','SYSTEM:(OI)(CI)F'],check=True,capture_output=True)
        else:self.area.chmod(0o700)
        for name in ('loads','stops','ledger','records','data/images'):(self.area/name).mkdir(parents=True,exist_ok=True)
        self.manifest=manifest
        plan=deepcopy(manifest['runtime']);plan.update(images={},plan_id=manifest['handoff_id'],foundation_path=str(paths[0]))
        proof=manifest['attention_equivalence']
        (self.area/'attention_equivalence.json').write_text(json.dumps(proof),encoding='utf8')
        # Reuse the tested loader and generation implementation. This research
        # checkout, including tests/, is required; no historical campaign runs.
        tests=str(ROOT/'tests');sys.path.insert(0,tests)
        try:
            spec=importlib.util.spec_from_file_location('local_readiness_worker_runtime',ROOT/'tests/run_step114_readiness.py')
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            Runtime,native=module.runtime_class(self.area,plan,[],foundation,assets)
            from tacticscopilot.integration import local_draft_policy
            native.b=local_draft_policy
            # resources() imports this helper lazily; preload it from the
            # trusted checkout before restoring the caller's import path.
            __import__('probe_ministral_qlora')
            from run_step114_assessment_recovery import ActiveComputation
            self._active=ActiveComputation
        finally:sys.path.remove(tests)
        import torch
        torch.set_num_threads(plan['cpu_threads'])
        self.runtime=Runtime()
        try:
            with self._active():
                self.runtime.load()
                self.runtime.attach(paths[1],manifest['adapter_parameter_sha256'])
        except BaseException:
            self.close();raise

    def generate(self,request_id,question,track,*,packet=None,image_path=None,image_profile=None):
        validate_input(request_id,question,track,packet)
        if image_profile not in (None,'project_schematic','football_storyboard'):
            raise ValueError('EXPLICIT_KNOWN_IMAGE_PROFILE_REQUIRED')
        if image_path is not None and image_profile not in ('project_schematic','football_storyboard'):
            raise ValueError('EXPLICIT_KNOWN_IMAGE_PROFILE_REQUIRED')
        if image_profile=='football_storyboard' and (track!='explain' or image_path is None):
            raise ValueError('FOOTBALL_STORYBOARD_REQUIRES_LOCAL_IMAGE_AND_EXPLANATION')
        if self.runtime is None:raise RuntimeError('LOCAL_WORKER_CLOSED')
        if (self.area/'ledger'/f'local-draft-{request_id}-generation.json').exists():
            raise ValueError('REQUEST_ID_ALREADY_RESERVED')
        scene=None
        if image_path is not None:
            from PIL import Image
            path=Path(image_path).resolve(strict=True)
            if path.stat().st_size>12*1024**2:raise ValueError('IMAGE_FILE_TOO_LARGE')
            with Image.open(path)as image:
                if image.format!='PNG' or image.width*image.height>4_500_000:
                    raise ValueError('BOUNDED_LOCAL_PNG_REQUIRED')
                image.verify()
            with Image.open(path)as image:dimensions=list(image.size)
            scene='input-'+request_id;target=self.area/'data/images'/(scene+'.png')
            if target.exists():raise ValueError('IMAGE_REQUEST_ALREADY_RESERVED')
            shutil.copyfile(path,target)
            self.runtime.plan['images'][scene]=dict(file=target.name,dimensions=dimensions,
                sha256=sha256(target.read_bytes()).hexdigest())
        case=dict(id=request_id,track=track,question=question,packet=deepcopy(packet),scene_id=scene,image_profile=image_profile)
        with self._active():
            record=self.runtime.generate(case,'local-draft')
        result=envelope(record,self.manifest['adapter_parameter_sha256'])
        if self.manifest['status']!='SYNTHETIC_RESEARCH_CRITERIA_MET':
            result['artifact_status']='DIAGNOSTIC_ONLY_NOT_QUALIFIED'
        return result

    def close(self):
        if self.runtime is not None:
            self.runtime.stop.set();self.runtime.model=None;self.runtime=None
            import gc,torch
            gc.collect();torch.cuda.empty_cache()

    def __enter__(self):return self
    def __exit__(self,*_):self.close()
