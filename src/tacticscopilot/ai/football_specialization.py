"""Experimental pixel audit and specialization boundaries; no production route."""
from __future__ import annotations
import hashlib
import json
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image
from . import multimodal_qualification as q

VERSION='football-multimodal-specialization-221-v1'
LABEL_AUTHORITY='AI_REVIEWED_EXPERIMENTAL_NOT_HUMAN_VERIFIED'

def content_digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()


def components(mask,minimum=12):
    """Independent flood fill on rendered pixels, never source positions/labels."""
    unseen=set(map(tuple,np.argwhere(mask).tolist()));out=[]
    while unseen:
        start=unseen.pop();todo=[start];points=[start]
        while todo:
            y,x=todo.pop()
            for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
                z=(y+dy,x+dx)
                if z in unseen:unseen.remove(z);todo.append(z);points.append(z)
        if len(points)<minimum:continue
        xy=np.array([(x,y)for y,x in points]);lo=xy.min(0);hi=xy.max(0)
        out.append({'pixels':len(points),'center':xy.mean(0).tolist(),'box':[int(lo[0]),int(lo[1]),int(hi[0])+1,int(hi[1])+1],
                    '_points':xy})
    return sorted(out,key=lambda c:c['center'])


def inspect_pitch(rgb,box):
    """Role-colour/shape audit inside a declared pitch, excluding its legend."""
    left,top,right,bottom=map(int,box);a=np.asarray(rgb)[top:bottom,left:right,:3].astype(int)
    blue=(a[:,:,2]>190)&(a[:,:,0]<100)&(a[:,:,1]>100)&(a[:,:,1]<195)
    red=(a[:,:,0]>210)&(a[:,:,1]>40)&(a[:,:,1]<135)&(a[:,:,2]<145)
    black=(a.max(2)<45)
    rows={k:components(m)for k,m in [('defenders',blue),('red',red),('ball',black)]}
    for c in rows['red']:
        points=sorted(set(map(tuple,c['_points'].tolist())))
        cross=lambda o,a,b:(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
        halves=[]
        for seq in (points,list(reversed(points))):
            half=[]
            for point in seq:
                while len(half)>1 and cross(half[-2],half[-1],point)<=0:half.pop()
                half.append(point)
            halves.append(half[:-1])
        poly=halves[0]+halves[1]
        hull=abs(sum(a[0]*b[1]-a[1]*b[0]for a,b in zip(poly,poly[1:]+poly[:1])))/2
        c['solidity']=c['pixels']/max(1,hull)
        c['role']='actor'if c['solidity']<.82 else'other_attacker'
    for cs in rows.values():
        for c in cs:
            c['center']=[c['center'][0]+left,c['center'][1]+top]
            c['box']=[c['box'][0]+left,c['box'][1]+top,c['box'][2]+left,c['box'][3]+top]
            del c['_points']
    return rows


def unpatch_qwen(batch,processor):
    """Invert the installed official patch ordering; no resize guess or labels."""
    import torch
    grid=batch['image_grid_thw'][0].tolist();t,h,w=grid
    p=processor.image_processor.patch_size;m=processor.image_processor.merge_size
    temporal=processor.image_processor.temporal_patch_size
    assert t==1
    x=batch['pixel_values'].cpu().float().reshape(h//m,w//m,m,m,3,temporal,p,p)
    x=x[:,:,:,:,:,0,:,:].permute(4,0,2,5,1,3,6).reshape(3,h*p,w*p)
    mean=torch.tensor(processor.image_processor.image_mean)[:,None,None]
    std=torch.tensor(processor.image_processor.image_std)[:,None,None]
    return ((x*std+mean).clamp(0,1)*255).round().byte().permute(1,2,0).numpy()


def validate_example(c,images):
    assert c['authority']==LABEL_AUTHORITY and c['human_review']=='PENDING'
    assert c['origin']=='PROJECT_OWNED_SYNTHETIC_NOT_STATSBOMB'
    assert c['split']in('train','development','evaluation')
    assert c['track']in('text','visual','combined','explain')
    assert c['family'] and c['template'] and c['question'].strip()
    if c.get('scene_id'):
        assert c['scene_id']in images
        assert images[c['scene_id']]['sha256']==c['image_sha256']
    if c['track']in('visual','combined'):q.vision(c['gold']['observation'])
    if c['track']in('text','combined'):q.decision(c['gold']['decision'])
    if c['track']=='explain':assert 25<=len(c['target'].split())<=100
    assert c['packet'] is None or c['packet']['scope']==sorted(set(c['packet']['scope']),key=('T0','T1','T2').index)
    if c['packet'] is not None:
        assert c['binding']['packet_sha256']==content_digest(c['packet']),'EVENT_PACKET_CHANGED'
        assert set(c['binding']['event_uuid_by_panel'])==set(c['packet']['scope'])
        assert all(e['panel']in c['packet']['scope']for e in c['packet']['events'])
    return True


def validate_splits(cases,images):
    assert len({c['id']for c in cases})==len(cases)
    for c in cases:validate_example(c,images)
    keys=('family','template','question_family')
    for key in keys:
        by={s:{c[key]for c in cases if c['split']==s}for s in ('train','development','evaluation')}
        for a,b in [('train','development'),('train','evaluation'),('development','evaluation')]:
            assert not by[a]&by[b],key+'_LEAKAGE'
    owners={}
    for c in cases:
        if c.get('image_sha256'):
            previous=owners.setdefault(c['image_sha256'],c['split']);assert previous==c['split'],'IMAGE_LEAKAGE'
    return True


def target(c):
    if c['track']=='text':v=c['gold']['decision']
    elif c['track']=='visual':v=c['gold']['observation']
    elif c['track']=='combined':v={'observation':c['gold']['observation'],'decision':c['gold']['decision']}
    else:return c['target']
    return json.dumps(v,separators=(',',':'))


def source_support_problems(c):
    """Evidence-availability audit, blind to questions and model predictions.

    A frame-exists flag is not itself a cohort observation. This does not
    manufacture semantic labels or repair a model decision.
    """
    if c['track']not in('text','combined'):return []
    d=c['gold']['decision'];packet=c.get('packet')or{};events=packet.get('events',[])
    if d['support']in('unsupported','outside','clarify'):return []
    focus=d['focus'];issues=[]
    has_pixels=bool(c.get('scene_id'))
    geometry=packet.get('geometry',[])
    if focus=='snapshot_comparison':
        cohorts=packet.get('observed_cohorts',[])
        actual={x['panel']for x in cohorts if x.get('availability')=='AVAILABLE'and x.get('panel')in packet.get('scope',[])
                and type(x.get('positions'))is list and all(type(p)is list and len(p)==2 for p in x['positions'])}
        pictured=len(c['gold'].get('observation',{}).get('panels',[]))if has_pixels else 0
        if pictured<2 and len(actual)<2:
            issues.append('SNAPSHOT_COMPARISON_WITHOUT_TWO_OBSERVED_COHORTS')
    if focus in('actor_space','pass_corridor','observed_shape'):
        if not has_pixels and not any(x['kind']==focus and x['availability']=='AVAILABLE'for x in geometry):
            issues.append('REQUESTED_GEOMETRY_UNAVAILABLE')
    if focus in('actor_endpoints','ball_endpoints'):
        action='Carry'if focus=='actor_endpoints'else'Pass'
        if not any(e['action']==action and e.get('endpoints')for e in events):issues.append('ACTION_ENDPOINT_BINDING_UNAVAILABLE')
    if focus=='outcome'and not any(e.get('outcome')is not None for e in events):issues.append('RECORDED_OUTCOME_UNAVAILABLE')
    if focus=='pressure_record'and not any(e.get('pressure_annotation')in('TRUE','FALSE','NOT_RECORDED')for e in events):
        issues.append('PRESSURE_FIELD_STATE_UNAVAILABLE')
    return issues


def messages(case,paths):
    """Only public instructions, question, permitted facts and actual pixels."""
    out=q.messages(case,paths)
    if case['track']!='text':
        out[0]['content']+=' Panels may be arranged in rows or columns. List them in reading order, top to bottom then left to right. '
        out[0]['content']+='For these diagrams, compact means a cohort fits within roughly a quarter of pitch width and a third of pitch height; wide spans at least half the pitch in either direction. '
        out[0]['content']+='If the actor marker is absent, nearest is unknown even if no defender mark is drawn. '
    return out
