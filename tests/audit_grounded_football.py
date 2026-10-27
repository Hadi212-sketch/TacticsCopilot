"""Source-blind-to-predictions Step 2.23 pretraining gates and safe summaries."""
from collections import Counter,defaultdict
from copy import deepcopy
import math
from pathlib import Path
import uuid
from prepare_balanced_multimodal import ROOT,read,write_new,seal,digest
from tacticscopilot.ai import grounded_football as g,football_specialization as original

AREA=ROOT/'.local_corpus/grounded_football'
DATA=AREA/'data'


def geometric_reference(p):
    """Reference from renderer coordinates, independent of raster label reader."""
    ds=p['defenders'];ac=p['actor'];points=[(5.5*x,4.35*y)for x,y in ds]
    if ac is None:nearest='unknown'
    elif not points:nearest='none'
    else:
        origin=(5.5*ac[0],4.35*ac[1]);ordered=sorted((math.dist(origin,x),x)for x in points)
        dx,dy=ordered[0][1][0]-origin[0],ordered[0][1][1]-origin[1]
        if max(abs(dx),abs(dy))<1.6*min(abs(dx),abs(dy)):raise ValueError('AMBIGUOUS_DOMINANT_DIRECTION')
        if len(ordered)>1 and ordered[1][0]-ordered[0][0]<5:raise ValueError('AMBIGUOUS_NEAREST_DISTANCE')
        nearest=('left'if dx<0 else'right')if abs(dx)>abs(dy)else('above'if dy<0 else'below')
    xspan=max((x for x,y in points),default=0)-min((x for x,y in points),default=0)
    yspan=max((y for x,y in points),default=0)-min((y for x,y in points),default=0)
    spread='none'if not points else'unknown'if len(points)==1 else'compact'if xspan<145 and yspan<155 else'wide'if xspan>290 or yspan>232.5 else'unknown'
    if not p['segment']:route='absent'
    elif not ds:route='unknown'
    else:
        a,b=p['segment'];vx,vy=b[0]-a[0],b[1]-a[1]
        distances=[]
        for x,y in ds:
            t=max(0,min(1,((x-a[0])*vx+(y-a[1])*vy)/(vx*vx+vy*vy)))
            distances.append(math.hypot(5.5*(x-a[0]-t*vx),4.35*(y-a[1]-t*vy)))
        minimum=min(distances)
        if 24<minimum<80:raise ValueError('AMBIGUOUS_SEGMENT_DISTANCE')
        route='near'if minimum<24 else'clear'
    return dict(label=p['label'],defenders=len(ds),attackers=len(p['attackers']),actor='yes'if ac else'no',
                ball='yes'if p['ball']else'no',nearest=nearest,spread=spread,route=route,
                boundary={'CLOSED':'closed','PARTIAL':'open','ABSENT':'none'}[p['camera']])


def independent_packet_intersections(cases):
    """Second check uses pairwise sorted serialized values, not DSU results.

    Shared canonicalization rules are explicit; this checks their application
    independently, not the correctness of every possible future source schema.
    """
    packets={s:[]for s in g.SPLITS};events={s:[]for s in g.SPLITS}
    for c in cases:
        if not c.get('packet'):continue
        p=g.packet_content(c['packet']);packets[c['split']].append(g.fingerprint(p))
        for e in p.get('events',[]):events[c['split']].append(g.fingerprint({k:v for k,v in e.items()if k not in('panel','possession')}))
    return {a+'-to-'+b:{'packet_intersection':len(set(packets[a])&set(packets[b])),
                          'partial_event_intersection':len(set(events[a])&set(events[b]))}
            for a,b in [('train','development'),('train','evaluation'),('development','evaluation')]}


def audit_data():
    from PIL import Image
    cases=read(DATA/'cases.json');images=read(DATA/'images.json');scenes=read(DATA/'scenes.json');manifest=read(DATA/'manifest.json')
    assert g.fingerprint(cases)==manifest['cases_sha256']and g.fingerprint(images)==manifest['images_sha256']
    assert digest(AREA/'author.py')==manifest['author_sha256']
    errors=[];bad=set();panels=events=measurements=0
    for c in cases:
        family=c['family'];packet=c.get('packet');faults=[]
        if c['authority']!=g.AUTHORITY or c['human_review']!='PENDING':faults.append('LABEL_AUTHORITY')
        if packet:
            scope=packet['scope']
            if scope!=sorted(set(scope),key=('T0','T1','T2').index):faults.append('SCOPE')
            if [e['panel']for e in packet['events']]!=scope:faults.append('EVENT_SCOPE')
            for e in packet['events']:
                events+=1
                if e['event_uuid']!=str(uuid.uuid5(uuid.NAMESPACE_URL,'223-source-'+family+'-'+e['panel'])):faults.append('SOURCE_UUID_BINDING')
                if e['pressure_annotation']not in('TRUE','FALSE','NOT_RECORDED'):faults.append('PRESSURE')
                subject={'Pass':'ball','Carry':'actor'}.get(e['action'],'not_applicable')
                if e['endpoint_subject']!=subject:faults.append('ENDPOINT_SUBJECT')
            for m in packet['geometry']:
                measurements+=1
                if m['panel']not in scope or m['availability']!='AVAILABLE' or m['value']is None:faults.append('MEASUREMENT_BINDING')
                if abs(math.dist(*m['proof']['points'])-m['value'])>1e-10:faults.append('MEASUREMENT_VALUE')
                if m['unit']!='synthetic_diagram_units':faults.append('SYNTHETIC_UNITS')
        if c.get('scene_id'):
            sid=c['scene_id'];path=DATA/'images'/(sid+'.png')
            if digest(path)!=images[sid]['sha256']or c['image_sha256']!=images[sid]['sha256']:faults.append('IMAGE_BINDING')
            im=Image.open(path)
            if list(im.size)!=images[sid]['dimensions']:faults.append('IMAGE_DIMENSIONS')
            for p,reference in zip(scenes[sid]['panels'],c['gold']['observation']['panels'],strict=True):
                panels+=1
                try:
                    actual=geometric_reference(p)
                    faults.extend('PIXEL_GEOMETRY_'+k for k,v in actual.items()if reference.get(k)!=v)
                except ValueError as exc:faults.append(str(exc))
        if c['track']in('text','combined'):faults.extend(original.source_support_problems(c))
        if faults:bad.add(family);errors.append({'case_id':c['id'],'family':family,'errors':sorted(set(faults))})
    # All variants of a rejected parent stay quarantined, before inference.
    kept=[c for c in cases if c['family']not in bad]
    grouping=g.audit_partitions(kept);overlap=independent_packet_intersections(kept)
    assert grouping['passed']and all(not any(x.values())for x in overlap.values())
    observed=defaultdict(list)
    for c in kept:
        if c.get('pair_kind'):observed[c['family']].append(c)
    pair_counts=Counter()
    for family,views in observed.items():
        if {v['track']for v in views}=={'plan','explain'}:continue
        a,b=views;assert a['question']==b['question']and a['packet']==b['packet']
        pa,pb=scenes[a['scene_id']]['panels'],scenes[b['scene_id']]['panels']
        for x,y in zip(pa,pb,strict=True):
            assert len(x['defenders'])==len(y['defenders'])and all(x[k]==y[k]for k in('attackers','actor','ball','camera','segment','label'))
        field=a['pair_field'];same=a['gold']['observation']['panels'][0][field]==b['gold']['observation']['panels'][0][field]
        assert same==(a['pair_kind']=='unchanged_position')
        pair_counts[a['pair_kind']]+=1
    counts={s:{'cases':sum(c['split']==s for c in kept),'groups':len({c['source_group']for c in kept if c['split']==s}),
               'tracks':dict(Counter(c['track']for c in kept if c['split']==s))}for s in g.SPLITS}
    sufficient=counts['train']['cases']>=80 and counts['evaluation']['cases']>=40 and counts['evaluation']['groups']>=20
    write_new(DATA/'qualified_cases.json',kept)
    write_new(AREA/'data_audit_rows.json',errors)
    report={'passed':sufficient,'candidate_cases':len(cases),'qualified_cases':len(kept),'quarantined_families':len(bad),
        'quarantined_cases':len(cases)-len(kept),'error_types':dict(Counter(k for row in errors for k in row['errors'])),
        'source_events_checked':events,'synthetic_measurements_recomputed':measurements,'pixel_geometry_panel_checks':panels,
        'groups_before_split':len(read(DATA/'source-groups.json')),'grouping':grouping,'independent_packet_intersections':overlap,
        'counts':counts,'pair_counts':dict(pair_counts),'original_cases_preserved':True,'any_model_predictions':False,
        'synthetic_not_real_match':True,'gold_semantics':'AI_AUTHORED_RULE_GROUNDED_NOT_HUMAN_REVIEWED',
        'statistical_independence_proven':False,'residual_dependence':['Shared renderer palette and shape conventions.','Repeated general task concepts and hypothetical scenario rules.','Finite diagram conventions do not establish real-match generalization.'],
        'author_sha256':manifest['author_sha256'],'auditor_sha256':digest(Path(__file__)),
        'qualified_content_sha256':g.fingerprint(kept),'protected_packages_accessed':False}
    out=seal(AREA/'data_audit.json',report,'audit_id')
    print({k:out[k]for k in('passed','qualified_cases','quarantined_families','counts','error_types')})


if __name__=='__main__':audit_data()
