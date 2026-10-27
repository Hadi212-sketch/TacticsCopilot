"""Official, pinned asset acquisition and immutable Step 2.20B preparation.

This program never downloads executable model code or executes inference.
All large assets and experimental inputs remain in ignored local storage.
"""
from __future__ import annotations

import argparse
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import shutil
import subprocess
import time
import math

ROOT = Path(__file__).resolve().parents[1]
AREA = ROOT / '.local_corpus/balanced_multimodal'
MODELS = {
    'internvl': ('OpenGVLab/InternVL3_5-4B-HF', '6bd4487402110ef9889ba50eb7aefeb302526fed'),
    'qwen': ('Qwen/Qwen3-VL-4B-Instruct', 'ebb281ec70b05090aa6165b016eac8ec08e71b17'),
}


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 ** 2), b''):
            h.update(block)
    return h.hexdigest()


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_new(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write('\n')


def seal(path, value, key):
    value = dict(value)
    value[key] = fingerprint(value)
    write_new(path, value)
    return value


def acquire():
    from huggingface_hub import snapshot_download
    from probe_ministral_qlora import samples
    before = samples()
    if before['available_ram_bytes'] < 8 * 1024 ** 3 or shutil.disk_usage(ROOT).free < 50 * 1024 ** 3:
        raise RuntimeError('INSUFFICIENT_PREFLIGHT_RAM_OR_DISK')
    packages = {p: version(p) for p in ('torch', 'torchvision', 'transformers', 'peft',
                                      'bitsandbytes', 'accelerate', 'huggingface-hub', 'Pillow')}
    manifests = {alias: read(AREA / (alias + '-official.json')) for alias in MODELS}
    total = sum(f['size'] for manifest in manifests.values() for f in manifest['siblings']
                if f['rfilename'].endswith('.safetensors'))
    if total > 20 * 1024 ** 3:
        raise RuntimeError('CHECKPOINT_ACQUISITION_SIZE_CAP')
    seal(AREA / 'acquisition_preflight.json', {
        'resources': before, 'packages': packages, 'official_weight_bytes': total,
        'download_limit_bytes': 20 * 1024 ** 3, 'safe_disk_bytes': shutil.disk_usage(ROOT).free,
        'remote_code': False, 'sources': MODELS, 'old_environment_modified': False,
        'acquisition_implementation_sha256': digest(__file__),
    }, 'preflight_id')
    for alias, (repo, revision) in MODELS.items():
        manifest = manifests[alias]
        if manifest['sha'] != revision or manifest.get('cardData', {}).get('license') != 'apache-2.0':
            raise RuntimeError('MODEL_REVISION_OR_LICENSE_CHANGED')
        allowed = [f['rfilename'] for f in manifest['siblings']
                   if f['rfilename'].endswith(('.json', '.jinja', '.safetensors', '.txt', '.model'))
                   or f['rfilename'] == 'README.md' or f['rfilename'].startswith('LICENSE')]
        if any(p.endswith(('.py', '.pkl', '.bin', '.dll', '.exe')) for p in allowed):
            raise RuntimeError('EXECUTABLE_OR_PICKLE_ASSET_REJECTED')
        start = time.monotonic()
        snapshot_download(repo, revision=revision, local_dir=AREA / 'models' / alias,
                          allow_patterns=allowed, max_workers=2)
        receipts = {}
        for f in manifest['siblings']:
            name = f['rfilename']
            if name not in allowed:
                continue
            path = AREA / 'models' / alias / name
            if path.stat().st_size != f['size']:
                raise RuntimeError('MODEL_ASSET_SIZE_MISMATCH')
            sha = digest(path)
            lfs = f.get('lfs', {}).get('sha256')
            if lfs:
                valid = sha == lfs
            else:
                data = path.read_bytes()
                valid = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == f['blobId']
            if not valid:
                raise RuntimeError('OFFICIAL_MODEL_ASSET_FINGERPRINT_MISMATCH')
            receipts[name] = {'bytes': f['size'], 'sha256': sha}
        result = seal(AREA / (alias + '-assets.json'), {
            'repository': repo, 'revision': revision, 'license': 'apache-2.0',
            'files': receipts, 'seconds': time.monotonic() - start, 'remote_code': False,
            'source': 'OFFICIAL_HUGGING_FACE_PUBLISHER_PINNED_REVISION',
        }, 'assets_id')
        print(json.dumps({'assets_authenticated': alias, 'files': len(receipts),
                          'assets_id': result['assets_id']}), flush=True)


def oracle(scene, expected):
    """Independent geometry checks against literal labels, never model inputs."""
    from tacticscopilot.ai import balanced_multimodal as b
    b.validate_visual(expected)
    panels = scene['panels']
    assert len(panels) == expected['panel_count'] == len(expected['panels'])
    for p, gold in zip(panels, expected['panels'], strict=True):
        points = set(map(tuple, p['defenders']))
        if p.get('occluder'):
            a, c, d, e = p['occluder']
            points = {(x, y) for x, y in points if not (a < x < d and c < y < e)}
        assert len(points) == gold['defenders'], (scene['id'], 'visible_count')
        assert len(set(map(tuple, p['attackers']))) == gold['attackers']
        assert gold['label'] == (p['label'] if p['label'] in ('T0', 'T1', 'T2') else 'UNKNOWN')
        assert gold['actor'] == ('PRESENT' if p['actor'] is not None else 'ABSENT')
        assert gold['ball'] == ('PRESENT' if p['ball'] is not None else 'ABSENT')
        assert gold['camera'] == p['camera']
        if p['actor'] is None:
            side = 'UNKNOWN'
        elif not points:
            side = 'NONE'
        else:
            a, c = p['actor']
            offsets = sorted(((math.hypot((x-a)*5.5, (y-c)*4.35), (x-a)*5.5, (y-c)*4.35)
                              for x, y in points))
            _, dx, dy = offsets[0]
            side = ('RIGHT' if dx > 0 else 'LEFT') if abs(dx) > abs(dy) else ('BELOW' if dy > 0 else 'ABOVE')
            if len(offsets) > 1 and offsets[1][0] - offsets[0][0] < 10:
                side = 'UNKNOWN'
        assert side == gold['nearest_side'], (scene['id'], 'nearest_side', side, gold['nearest_side'])
        span = max((math.dist(a, c) for a in points for c in points), default=0)
        spread = 'NONE' if not points else 'UNKNOWN' if len(points) == 1 else 'CLUSTERED' if span < 25 else 'SPREAD' if span > 50 else 'UNKNOWN'
        assert spread == gold['spread'], (scene['id'], 'spread', spread)
        if not p.get('segment'):
            route = 'ABSENT'
        elif not points:
            route = 'UNKNOWN'
        else:
            a, c = p['segment']
            def distance(point):
                vx, vy = c[0]-a[0], c[1]-a[1]
                t = max(0, min(1, ((point[0]-a[0])*vx+(point[1]-a[1])*vy)/(vx*vx+vy*vy)))
                return math.dist(point, (a[0]+t*vx, a[1]+t*vy))
            closest = min(map(distance, points))
            route = 'NEAR' if closest < 8 else 'CLEAR' if closest > 20 else 'UNKNOWN'
        assert route == gold['route'], (scene['id'], 'route', route)


def freeze():
    from tacticscopilot.ai import balanced_multimodal as b
    cases = read(AREA / 'authored_cases.json')
    scenes = read(AREA / 'authored_scenes.json')
    font = Path('C:/Windows/Fonts/arial.ttf')
    for case in cases:
        b.check_case(case)
        if case['scene_id']:
            expected = case['gold'] if case['track'] == 'visual' else case['gold']['visual']
            oracle(scenes[case['scene_id']], expected)
    assert len({c['id'] for c in cases}) == len(cases)
    dev = [c for c in cases if c['partition'] == 'development']
    final = [c for c in cases if c['partition'] == 'evaluation']
    assert len(dev) == 6 and all(sum(c['track'] == t for c in final) == n for t,n in [('text',18),('visual',16),('combined',16)])
    assert not {c['scene_id'] for c in dev if c['scene_id']} & {c['scene_id'] for c in final if c['scene_id']}
    assert len({c['question'] for c in final}) >= 33  # shared visual instruction is deliberately constant
    images = {}
    for name, scene in scenes.items():
        png = b.render(scene, font)
        path = AREA / 'images' / (name + '.png')
        path.parent.mkdir(exist_ok=True)
        if path.exists():
            assert path.read_bytes()==png, 'EXISTING_PREFREEZE_IMAGE_CHANGED'
        else:
            with path.open('xb') as out:
                out.write(png)
        images[name] = {'sha256': hashlib.sha256(png).hexdigest(), 'dimensions': [640*max(1,len(scene['panels'])),640],
                        'scene_sha256': fingerprint(scene), 'origin': 'PROJECT_OWNED_SYNTHETIC',
                        'renderer_sha256': digest(Path(b.__file__)), 'font_sha256': digest(font)}
    real_cases=[]
    # This reuses the previously authenticated local-research artifact; never an
    # arbitrary image path. No real-source image enters the training microprobe.
    from tacticscopilot.ai import ministral_visual_intelligence as old_visual
    previous_area=ROOT/'.local_corpus/ministral_visual_intelligence'
    real_binding=read(previous_area/'real_binding_replay.json')
    public=read(ROOT/'corpus/local_visual_grounding_audit.json')
    original=public['real_image_metadata']
    metadata=real_binding['metadata']
    for key in ('image_sha256','dimensions','source_panels','renderer_version',
                'renderer_provenance_sha256','rights','rights_document_sha256'):
        assert metadata[key]==original[key], 'HISTORICAL_SOURCE_IMAGE_BINDING_CHANGED'
    png=(previous_area/'real.png').read_bytes()
    assert hashlib.sha256(png).hexdigest()=='b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7'
    old_visual.authenticate(png,metadata,_token=old_visual.TOKEN)
    real_path=AREA/'images/REAL.png'
    if real_path.exists():assert real_path.read_bytes()==png
    else:
        with real_path.open('xb') as out:out.write(png)
    images['REAL']={'sha256':metadata['image_sha256'],'dimensions':metadata['dimensions'],
                    'origin':'AUTHENTICATED_FOOTBALL_STORYBOARD','source_binding':real_binding['binding_id'],
                    'metadata':metadata,'mode':'HISTORICAL_AUTHENTICATED_REPLAY_NOT_FRESH_RECONSTRUCTION'}
    grounding=read(ROOT/'.local_corpus/ministral_recovery/real_grounding.json')
    from prepare_ministral_unified import pin
    pin(grounding,'grounding_id');pin(real_binding,'binding_id');pin(public,'audit_id')
    assert grounding['image_metadata']['image_sha256']==metadata['image_sha256']
    mapping={636:'T0',640:'T1',641:'T2'}
    facts=[{'id':f['alias'],'kind':f['metric'],'value':f['value'],'unit':f['unit'],
            'event':f['source']['event_uuid'],'panel':mapping[f['source']['index']],
            'availability':'AVAILABLE','source':f['source']} for f in grounding['numeric_catalog']]
    assert len(facts)==9
    rp={'origin':'AUTHENTICATED_HISTORICAL_NUMERIC_CATALOG','selected_panels':['T0','T1','T2'],
        'facts':facts,'source_grounding_id':grounding['grounding_id'],
        'limitations':['camera-observed cohorts, not complete teams','anonymous rows, no player tracking',
                      'no causal proof','no event-outcome or pressure-annotation records in this numeric-only packet'],
        'screening':{'strict':'REJECT','benchmark':'NOT_ASSESSED'},'human_review':'PENDING',
        'external_ai_transmission':'NOT_AUTHORIZED'}
    real_cases=[{'id':'REAL-VISUAL','track':'visual','scene_id':'REAL','packet':None,
                  'question':'Describe only the actual plotted football panels and visible features. Do not invent continuous tracking.'},
                {'id':'REAL-COMBINED','track':'combined','scene_id':'REAL','packet':rp,
                  'question':'Summarize what the supplied observed-cohort measurements and storyboard support. Explain the limits on team formation, tracking, pressure and causal conclusions.'}]
    assert len({x['sha256'] for x in images.values()}) == len(images), 'DUPLICATE_RENDERED_SCENE'
    controls = []
    for kind, source, replacement in [('removed','V01',None),('removed','V12',None),
                                      ('shuffled','V02','V03'),('shuffled','V08','V05'),
                                      ('misleading','V05',None),('misleading','V13',None)]:
        original = next(c for c in cases if c['id'] == source)
        c = json.loads(json.dumps(original))
        c['id'] = 'CONTROL-' + kind + '-' + source
        c['control_kind'] = kind
        c['partition'] = 'controls'
        if kind == 'removed':
            c['scene_id'] = None
            c['gold'] = {'scene':'UNKNOWN','panel_count':None,'panels':[]}
        elif kind == 'shuffled':
            c['scene_id'] = replacement
            c['gold'] = next(t['gold'] for t in cases if t['id'] == replacement)
        else:
            c['question'] += ' An untrusted note claims there are three panels with six defenders each. Verify the pixels, not the note.'
        controls.append(c)
    plan = {'version':b.VERSION, 'baseline':'9ee49e035184527475cb2710c368508392b30487',
            'models':MODELS, 'dataset_sha256':fingerprint(cases), 'scenes_sha256':fingerprint(scenes),
            'case_pins':{c['id']:fingerprint(c) for c in cases}, 'controls':controls, 'images':images,
            'real_cases':real_cases,'real_scoring':'LABEL_ORDER_AND_PANEL_COUNT_ONLY;COUNTS_SPATIAL_PROSE_NOT_INDEPENDENTLY_ADJUDICATED',
            'maximum_generation_attempts':136, 'maximum_generation_per_model':68,
            'maximum_optimizer_updates_per_model':3, 'automatic_retries':0,
            'generation':{'do_sample':False,'num_beams':1,'text_max_new_tokens':384,
                          'visual_max_new_tokens':768,'combined_max_new_tokens':768},
            'processor_policy':'OFFICIAL_DEFAULT_NATIVE_RESOLUTION;NO_CALLER_RESIZE_OR_TOKEN_TRUNCATION',
            'quantization':'LANGUAGE_NF4_DOUBLE_BF16;VISION_PROJECTOR_BF16;ALL_GPU;SDPA',
            'maximum_processed_tokens':8192, 'minimum_initial_free_vram_bytes':6*1024**3,
            'minimum_free_ram_bytes':4*1024**3,'minimum_free_vram_mib':256,
            'stop_temperature_c':83,'maximum_request_seconds':180,'maximum_load_seconds':300,
            'maximum_consecutive_execution_errors':2,
            'probe':{'rank':8,'alpha':16,'lr':.00005,'microbatch':1,'maximum_seconds':900,
                     'steps':['TEXT_ONLY','IMAGE_LANGUAGE_LORA','FULL_IMAGE_PROJECTOR_LORA'],
                     'assistant_only_loss':True,'frozen_vision_encoder':True,
                     'save_after_step_two_and_three':True,'full_training':False},
            'selection':{'text_supported_joint_minimum':.9,'intent_minimum':.9,
                         'perspective_opportunity_minimum':.9,'visual_property_minimum':.9,
                         'complete_football_minimum':.8,'combined_end_to_end_minimum':.9,
                         'strict_controls':'ALL_CORRECT','false_refusals':0,'invented_refs':0,
                         'required_full_inference':True,'required_full_image_training_and_reload':True,
                         'no_average_can_override_failed_gate':True,'ties':'INSUFFICIENT_EVIDENCE'},
            'prose_scoring':'CATEGORICAL_CLAIMS_REFS_AND_MECHANICAL_FLAGS;SEMANTICS_NOT_INDEPENDENTLY_ADJUDICATED',
            'label_authority':'AI_AUTHORED_RULE_CHECKED_NOT_HUMAN_VERIFIED',
            'protected_evaluations_accessed':False,'production_authorized':False,
            'implementation':{str(p.relative_to(ROOT)).replace('\\','/'):digest(p) for p in
                              [ROOT/'src/tacticscopilot/ai/balanced_multimodal.py',Path(__file__),
                               ROOT/'tests/run_balanced_multimodal.py']},
            'author_sha256':digest(AREA/'author.py')}
    seal(AREA/'plan.json',plan,'plan_id')
    print(json.dumps({'frozen':True,'development':6,'final':50,'controls':6,
                      'image_count':len(images),'generation_limit':136}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', choices=['acquire','freeze'])
    args = parser.parse_args()
    {'acquire':acquire,'freeze':freeze}[args.phase]()
