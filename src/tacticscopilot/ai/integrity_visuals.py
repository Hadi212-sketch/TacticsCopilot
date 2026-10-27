"""Clear schematic generation, separate coordinate/raster audits, native-sized PNGs."""
from copy import deepcopy
from io import BytesIO
import math,random
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from . import balanced_multimodal as original,football_specialization as pixels

VERSION='integrity-schematic-224-v1'
SCALE=(5.5,4.35)
NEAREST_TIE_PIXELS=8
DIRECTION_TIE_PIXELS=6
CAMERA_POINTS=((2,3),(98,3),(98,97),(2,97))


def screen(point):return (45+point[0]*SCALE[0],85+point[1]*SCALE[1])


def _relations(actor,defenders,segment):
    if actor is None:nearest=band='unknown';left=right=None
    elif not defenders:nearest=band='none';left=right=0
    else:
        ordered=sorted((math.dist(actor,p),p)for p in defenders)
        distance,p=ordered[0];dx,dy=p[0]-actor[0],p[1]-actor[1]
        tie=len(ordered)>1 and ordered[1][0]-distance<=NEAREST_TIE_PIXELS
        nearest='unknown'if tie or abs(abs(dx)-abs(dy))<=DIRECTION_TIE_PIXELS else('right'if dx>0 else'left')if abs(dx)>abs(dy)else('below'if dy>0 else'above')
        band='near'if distance<=90 else'far'if distance>=150 else'unknown'
        left=sum(p[0]<actor[0]-8 for p in defenders);right=sum(p[0]>actor[0]+8 for p in defenders)
    xs=[p[0]for p in defenders];ys=[p[1]for p in defenders]
    width=max(xs,default=0)-min(xs,default=0);height=max(ys,default=0)-min(ys,default=0)
    spread='none'if not defenders else'unknown'if len(defenders)==1 else'compact'if width<145 and height<155 else'wide'if width>290 or height>232.5 else'unknown'
    if not segment:route='absent'
    elif not defenders:route='unknown'
    else:
        a,b=segment;dx,dy=b[0]-a[0],b[1]-a[1];den=dx*dx+dy*dy
        distances=[]
        for p in defenders:
            t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/den))
            distances.append(math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy))
        d=min(distances);route='near'if d<32 else'clear'if d>70 else'unknown'
    return dict(nearest=nearest,distance_band=band,left_count=left,right_count=right,spread=spread,route=route)


def coordinate_reference(panel):
    actor=screen(panel['actor'])if panel.get('show_actor',True)and panel.get('actor')is not None else None
    # Exact coincident positions represent one distinguishable drawn mark,
    # never proof of how many real players are behind that mark.
    defenders=list(dict.fromkeys(screen(p)for p in panel['defenders']))
    occluded=panel.get('occluder')is not None
    boundary='unknown'if panel['camera']=='OCCLUDED'else{'CLOSED':'closed','PARTIAL':'open','ABSENT':'none'}[panel['camera']]
    ball=bool(panel.get('show_ball',True)and panel.get('ball')is not None)
    values={'label':panel['label'],'defenders':len(defenders),'attackers':len(panel['attackers']),
            'actor':'yes'if actor else'unknown'if occluded else'no','ball':'yes'if ball else'unknown'if occluded else'no','boundary':boundary}
    values.update(_relations(actor,defenders,[screen(p)for p in panel['segment']]if panel.get('segment')else None))
    return values


def render_panels(panels,layout='row',font_path=Path('C:/Windows/Fonts/arial.ttf'),pitch='#39674f'):
    if not 1<=len(panels)<=3 or layout not in('row','column','grid'):raise ValueError('PANEL_LAYOUT')
    offsets=[(672*i,0)if layout=='row'else(0,672*i)if layout=='column'else(672*(i%2),672*(i//2))for i in range(len(panels))]
    canvas=Image.new('RGB',(max(x for x,y in offsets)+672,max(y for x,y in offsets)+672),'#e9e5db');boxes=[]
    for panel,(ox,oy)in zip(panels,offsets):
        p=deepcopy(panel);p['camera']='ABSENT';p['occluder']=None
        if not p.get('show_actor',True):p['actor']=None
        if not p.get('show_ball',True):p['ball']=None
        cell=Image.open(BytesIO(original.render({'panels':[p],'pitch':pitch},font_path))).convert('RGB');draw=ImageDraw.Draw(cell)
        if panel['camera']!='ABSENT':
            points=[screen(p)for p in CAMERA_POINTS]
            draw.line(points+([points[0]]if panel['camera']in('CLOSED','OCCLUDED')else[]),fill='#ffb22c',width=5)
        if panel.get('occluder'):
            a,b,c,d=panel['occluder'];draw.rectangle((*screen([a,b]),*screen([c,d])),fill='#a1a5a8')
        canvas.paste(cell,(ox+16,oy+16));boxes.append([ox+46,oy+86,ox+626,oy+551])
    return canvas,boxes


def raster_reference(image,box,label):
    """Only raster components/centroids/topology; no source player positions."""
    visible=pixels.inspect_pitch(image,box);defenders=[d['center']for d in visible['defenders']]
    actors=[x['center']for x in visible['red']if x['role']=='actor'];a=actors[0]if len(actors)==1 else None
    arr=np.asarray(image.crop(box)).astype(int)
    orange=(arr[:,:,0]>240)&(arr[:,:,1]>145)&(arr[:,:,1]<195)&(arr[:,:,2]<80)
    gray=(abs(arr[:,:,0]-161)<3)&(abs(arr[:,:,1]-165)<3)&(abs(arr[:,:,2]-168)<3)
    near_orange=orange.copy()
    for _ in range(6):
        previous=near_orange.copy()
        near_orange[1:]|=previous[:-1];near_orange[:-1]|=previous[1:]
        near_orange[:,1:]|=previous[:,:-1];near_orange[:,:-1]|=previous[:,1:]
    if not orange.any():boundary='none'
    elif (gray&near_orange).any():boundary='unknown'
    else:
        mask=Image.fromarray((orange*255).astype('uint8')).copy();ImageDraw.floodfill(mask,(0,0),128)
        boundary='closed'if(np.asarray(mask)==0).sum()>100 else'open'
    purple=(arr[:,:,0]>180)&(arr[:,:,0]<240)&(arr[:,:,1]>85)&(arr[:,:,1]<155)&(arr[:,:,2]>235)
    ys,xs=np.where(purple);segment=None
    if len(xs):
        coords=np.stack((xs,ys),axis=1).astype(float);center=coords.mean(0)
        _,_,vectors=np.linalg.svd(coords-center,full_matrices=False);axis=vectors[0]
        t=(coords-center)@axis;segment=[(center+t.min()*axis+np.array(box[:2])).tolist(),(center+t.max()*axis+np.array(box[:2])).tolist()]
    values=dict(label=label,defenders=len(defenders),attackers=sum(x['role']=='other_attacker'for x in visible['red']),
                actor='yes'if a else'unknown'if gray.any()else'no',ball='yes'if visible['ball']else'unknown'if gray.any()else'no',boundary=boundary)
    # This implementation uses array norms/ordering and Shapely finite-line
    # distances instead of the coordinate reference's scalar formulas.
    from shapely.geometry import Point,LineString
    points=np.asarray(defenders,dtype=float).reshape(-1,2)
    if a is None:nearest=band='unknown';left=right=None
    elif not len(points):nearest=band='none';left=right=0
    else:
        delta=points-np.asarray(a);distances=np.linalg.norm(delta,axis=1);order=np.argsort(distances)
        distance=distances[order[0]];dx,dy=delta[order[0]]
        tied=len(order)>1 and distances[order[1]]-distance<=8
        nearest='unknown'if tied or abs(abs(dx)-abs(dy))<=6 else('right'if dx>0 else'left')if abs(dx)>abs(dy)else('below'if dy>0 else'above')
        band='near'if distance<=90 else'far'if distance>=150 else'unknown'
        left=int((delta[:,0]<-8).sum());right=int((delta[:,0]>8).sum())
    width,height=np.ptp(points,axis=0)if len(points)else(0,0)
    spread='none'if not len(points)else'unknown'if len(points)==1 else'compact'if width<145 and height<155 else'wide'if width>290 or height>232.5 else'unknown'
    if not segment:route='absent'
    elif not defenders:route='unknown'
    else:
        distance=min(LineString(segment).distance(Point(p))for p in defenders)
        route='near'if distance<32 else'clear'if distance>70 else'unknown'
    values.update(nearest=nearest,distance_band=band,left_count=left,right_count=right,spread=spread,route=route)
    return values


def sample_pair(seed,mode=0,panels=1,labels=None):
    """Bounded pre-label geometric sampling; never consults model predictions."""
    rng=random.Random(seed);views=[[],[]];trials=0
    labels=labels or list(('T0','T1','T2')[:panels])
    for j in range(panels):
        for trial in range(160):
            trials+=1;n=rng.randint(2,6);actor=[rng.uniform(32,63),rng.uniform(30,63)];segment=None
            d=rng.uniform(14,19);horizontal=rng.choice([True,False]);sign=rng.choice([-1,1])
            nearest=[actor[0]+sign*d,actor[1]]if horizontal else[actor[0],actor[1]+sign*d]
            other=[2*actor[0]-nearest[0],2*actor[1]-nearest[1]]
            rest=[[rng.uniform(11,89),rng.uniform(12,88)]for _ in range(n-1)]
            if any(math.dist(screen(actor),screen(z))<max(math.dist(screen(actor),screen(nearest)),math.dist(screen(actor),screen(other)))+45 for z in rest):continue
            first,second=[nearest]+rest,[other]+rest
            if mode==1:
                actor=[rng.uniform(15,24),rng.uniform(28,43)];segment=[[actor[0]+9,actor[1]],[rng.uniform(79,88),actor[1]]]
                rest=[[rng.uniform(14,89),rng.uniform(73,87)]for _ in range(n-1)]
                first=[[rng.uniform(45,67),actor[1]+2]]+rest;second=[[first[0][0],actor[1]+28]]+rest
            elif mode==2:
                actor=[rng.uniform(25,40),rng.uniform(19,31)];cx=rng.uniform(54,63);cy=rng.uniform(59,66)
                first=[[cx+9*(k%3),cy+11*(k//3)]for k in range(n)]
                second=[[11,70],[89,75]]+[[rng.uniform(28,73),rng.uniform(59,84)]for _ in range(n-2)]
            elif mode in(3,4):
                actor=[rng.uniform(13,21),rng.uniform(16,24)];rest=[[rng.uniform(75,88),rng.uniform(66,86)]for _ in range(n-1)]
                first=[[actor[0]+14,actor[1]]]+rest;second=[[actor[0]+(35 if mode==3 else 16),actor[1]]]+rest
            attackers=[[rng.uniform(12,24),rng.uniform(12,22)],[rng.uniform(77,88),rng.uniform(12,22)]][:rng.randint(0,2)]
            ball=segment[0]if segment else[actor[0]+8,actor[1]+8]
            pair=[]
            try:
                for v,ds in enumerate((first,second)):
                    p=dict(label=labels[j],defenders=deepcopy(ds if j==0 else first),attackers=deepcopy(attackers),actor=actor,ball=ball,
                           segment=segment,camera=('CLOSED','PARTIAL','ABSENT')[(seed+j)%3])
                    points=p['defenders']+p['attackers']+[actor,ball]
                    if any(not(10<x<91 and 10<y<90)for x,y in points):raise ValueError('PITCH_PADDING')
                    if any(math.dist(screen(a),screen(b))<42 for i,a in enumerate(points)for b in points[i+1:]):raise ValueError('MARKER_COLLISION')
                    ref=coordinate_reference(p)
                    image,boxes=render_panels([p]);actual=raster_reference(image,boxes[0],p['label'])
                    if ref!=actual:raise ValueError('RASTER_DISAGREEMENT')
                    pair.append(p)
                field=('nearest','route','spread','distance_band','nearest')[mode]
                a,b=(coordinate_reference(p)[field]for p in pair)
                if (a==b)!=(mode==4)and j==0:raise ValueError('POSITION_CONTRAST')
                if mode==0 and j==0 and'unknown'in(a,b):raise ValueError('UNCLEAR_NEAREST')
            except ValueError:continue
            for v,p in enumerate(pair):views[v].append(p)
            break
        else:raise RuntimeError('BOUNDED_GEOMETRY_GENERATOR_EXHAUSTED')
    return views,{'sampling_trials':trials,'main_marker_margin_pixels':42,'nearest_tie_pixels':NEAREST_TIE_PIXELS,'direction_tie_pixels':DIRECTION_TIE_PIXELS}
