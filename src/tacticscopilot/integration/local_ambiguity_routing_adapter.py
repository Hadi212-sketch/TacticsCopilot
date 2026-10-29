"""Explicit host-only worker for the separately pinned joint-panel artifact.

Run in a dedicated local process. Loading denies networking in that process.
Importing this module does not load a model, open images or start a service.
The historical adapter, manifest and failed qualification remain unchanged.
"""
from copy import deepcopy
from importlib.metadata import version
import json
from pathlib import Path
import sys

from tacticscopilot.ai.readiness_experiment import fingerprint
from tacticscopilot.ai.ambiguity_routing_repair import VERSION as POLICY_VERSION, VALUE_WEIGHTS
from .local_research_adapter import LocalResearchAdapter, ROOT, file_digest

MANIFEST = ROOT / 'corpus/step114_ambiguity_routing_handoff.json'
VERSION = 'step114-ambiguity-routing-handoff-v6'


def verified_manifest(*, diagnostic_only=False):
    """Pins come from the trusted checkout, never a model or request payload."""
    manifest = json.loads(MANIFEST.read_text(encoding='utf8'))
    if (manifest.get('version') != VERSION or manifest.get('handoff_id') !=
            fingerprint({k: v for k, v in manifest.items() if k != 'handoff_id'})):
        raise ValueError('HANDOFF_MANIFEST_CHANGED')
    if manifest['status'] != 'SYNTHETIC_RESEARCH_CRITERIA_MET' and not diagnostic_only:
        raise ValueError('ARTIFACT_NOT_QUALIFIED_FOR_INTERFACE_HANDOFF')
    if manifest.get('training_policy') != POLICY_VERSION or manifest.get('training_value_weights') != VALUE_WEIGHTS:
        raise ValueError('TESTED_JOINT_TRAINING_POLICY_REQUIRED')
    if manifest.get('runtime', {}).get('output_head_placement') != 'CUDA_FLOAT32_CHECKED':
        raise ValueError('TESTED_OUTPUT_HEAD_PLACEMENT_REQUIRED')
    for name, pin in manifest['implementation'].items():
        path = (ROOT / name).resolve(strict=True)
        if not path.is_relative_to(ROOT.resolve()) or file_digest(path) != pin:
            raise ValueError('PINNED_LOADER_CHANGED')
    if any(version(name) != pin for name, pin in manifest['packages'].items()):
        raise ValueError('TESTED_MODEL_ENVIRONMENT_REQUIRED')
    return manifest


class LocalAmbiguityRoutingAdapter(LocalResearchAdapter):
    """Four bounded draft modes; auxiliary attribute lessons are not an API.

The inherited request/envelope checks preserve explicit image profiles,
explanation-only genuine storyboards, private receipts, no source export and
PENDING human review. This is not benchmark or production authorization.
"""
    def __init__(self, foundation_path, adapter_path, work_root, *, diagnostic_only=False):
        self.runtime = None
        manifest = verified_manifest(diagnostic_only=diagnostic_only)
        foundation = json.loads((ROOT / 'corpus/balanced_multimodal_foundation_manifest.json')
                                .read_text(encoding='utf8'))['models']['qwen']
        assets = foundation['weight_shards'] | foundation['tokenizer_template_config_and_license_declaration']
        if manifest['foundation_revision'] != foundation['revision']:
            raise ValueError('FOUNDATION_REVISION_MISMATCH')
        paths = [Path(p).resolve(strict=True) for p in (foundation_path, adapter_path)]
        for directory, pins in ((paths[0], assets), (paths[1], manifest['adapter_files'])):
            for name, pin in pins.items():
                if Path(name).name != name:
                    raise ValueError('NONLOCAL_ASSET_NAME')
                path = directory / name
                if path.stat().st_size != pin['bytes'] or file_digest(path) != pin['sha256']:
                    raise ValueError('PINNED_MODEL_ASSET_CHANGED')
        self.area = Path(work_root)
        if not self.area.is_absolute() or self.area.exists():
            raise ValueError('NEW_ABSOLUTE_PRIVATE_WORK_ROOT_REQUIRED')
        self.area.mkdir(parents=False)
        if sys.platform == 'win32':
            import getpass
            import subprocess
            subprocess.run(['icacls', str(self.area), '/inheritance:r', '/grant:r',
                getpass.getuser() + ':(OI)(CI)F', 'SYSTEM:(OI)(CI)F'],
                check=True, capture_output=True)
        else:
            self.area.chmod(0o700)
        for name in ('loads', 'stops', 'ledger', 'records', 'data/images'):
            (self.area / name).mkdir(parents=True, exist_ok=True)
        self.manifest = manifest
        plan = deepcopy(manifest['runtime'])
        plan.update(images={}, plan_id=manifest['handoff_id'], foundation_path=str(paths[0]))
        (self.area / 'attention_equivalence.json').write_text(
            json.dumps(manifest['attention_equivalence']), encoding='utf8')
        tests = str(ROOT / 'tests')
        sys.path.insert(0, tests)
        try:
            from run_ambiguity_routing_repair import runtime_class
            from run_step114_assessment_recovery import ActiveComputation
            Runtime, _ = runtime_class(self.area, plan, [], foundation, assets)
            __import__('probe_ministral_qlora')
            self._active = ActiveComputation
        finally:
            sys.path.remove(tests)
        import torch
        torch.set_num_threads(plan['cpu_threads'])
        self.runtime = Runtime()
        try:
            with self._active():
                self.runtime.load()
                self.runtime.attach(paths[1], manifest['adapter_parameter_sha256'])
        except BaseException:
            self.close()
            raise
