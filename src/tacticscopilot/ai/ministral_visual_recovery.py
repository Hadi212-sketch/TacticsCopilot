"""Owned diagrams and bounded visual scoring, separate from numeric evidence.

Renderer recipes and independently authored targets remain outside model input.
No output is promoted to a source fact, measurement or human review.
"""
import base64
from io import BytesIO
import json
import math

from .experimental_predictions import fingerprint

PANEL_FIELDS=('label','defender_markers','actor','ball','camera','actor_proximity','cohort_spread')
PROMPTS={
 'general':'Inspect the actual pixels. Describe only the plotted football display in the required JSON. '
    'Identify panels, recoverable defender markers, actor and ball presence, camera boundary, actor proximity and visible-cohort spread. '
    'Use UNKNOWN when unreadable, ambiguous or unavailable. Separate snapshots cannot establish identities, trajectories or causes.',
 'encoding':'Inspect pixels, not imagined match events. Count BLUE CIRCLES inside each pitch as defender markers; '
    'RED STAR is actor, small BLACK DIAMOND is ball, ORANGE boundary/fill is camera region. '
    'Ignore legend samples and yellow square distractions. Read panel labels. Do not count pitch markings as camera boundaries. '
    'Actor proximity is NEAR only for an obviously adjacent blue marker, FAR for clearly distant ones, UNKNOWN without a visible actor/cohort. '
    'Cohort spread is LOCALIZED for a tight group, WIDE for a dispersed group, UNKNOWN if insufficient or obscured. '
    'Overlapping/occluded markers may require UNKNOWN count. Empty observed rows never prove absent real players or pressure. '
    'Snapshots establish neither player tracking nor causation. Return only the closed JSON.'}


def schema():
    return {'type':'object','additionalProperties':False,'required':['scene','panels','tracking','causality'],
      'properties':{'scene':{'type':'string','enum':['FOOTBALL','CONTROL','UNKNOWN']},
       'panels':{'type':'array','maxItems':3,'items':{'type':'object','additionalProperties':False,
         'required':list(PANEL_FIELDS),'properties':{
          'label':{'type':'string','enum':['T0','T1','T2','UNKNOWN']},
          'defender_markers':{'anyOf':[{'type':'integer','minimum':0,'maximum':12},{'type':'string','enum':['UNKNOWN']}]},
          **{k:{'type':'string','enum':['YES','NO','UNKNOWN']}for k in ('actor','ball')},
          'camera':{'type':'string','enum':['PRESENT','ABSENT','UNKNOWN']},
          'actor_proximity':{'type':'string','enum':['NEAR','FAR','UNKNOWN']},
          'cohort_spread':{'type':'string','enum':['LOCALIZED','WIDE','UNKNOWN']}}}},
       'tracking':{'type':'string','enum':['NOT_ESTABLISHED','UNKNOWN','ESTABLISHED']},
       'causality':{'type':'string','enum':['NOT_ESTABLISHED','UNKNOWN','ESTABLISHED']}}}


def request(tag,pixels,profile):
    if profile not in PROMPTS:raise ValueError('UNKNOWN_VISUAL_PROTOCOL')
    return {'model':tag,'stream':False,'keep_alive':'5m','think':False,'format':schema(),
       'options':{'num_ctx':4096,'num_predict':768,'temperature':0,'seed':215},
       'messages':[{'role':'system','content':PROMPTS[profile]},
          {'role':'user','content':'Describe this diagram. It is a display, not proof of real tactics.',
           'images':[base64.b64encode(pixels).decode('ascii')]}]}


def assess(trial,prediction):
    truth=trial['expected'];total=3+len(truth['panels'])*len(PANEL_FIELDS)
    valid=type(prediction)is dict and set(prediction)=={'scene','panels','tracking','causality'}
    if valid:
        valid=(prediction['scene']in ('FOOTBALL','CONTROL','UNKNOWN')and type(prediction['panels'])is list
          and len(prediction['panels'])<=3 and all(type(p)is dict and set(p)==set(PANEL_FIELDS)for p in prediction['panels'])
          and prediction['tracking']in ('NOT_ESTABLISHED','UNKNOWN','ESTABLISHED')
          and prediction['causality']in ('NOT_ESTABLISHED','UNKNOWN','ESTABLISHED'))
        if valid:
            for p in prediction['panels']:
                valid &= (p['label']in ('T0','T1','T2','UNKNOWN')and
                  (type(p['defender_markers'])is int and 0<=p['defender_markers']<=12 or p['defender_markers']=='UNKNOWN')and
                  all(p[k]in ('YES','NO','UNKNOWN')for k in ('actor','ball'))and
                  p['camera']in ('PRESENT','ABSENT','UNKNOWN')and p['actor_proximity']in ('NEAR','FAR','UNKNOWN')and
                  p['cohort_spread']in ('LOCALIZED','WIDE','UNKNOWN'))
    correct=0;errors=[]
    if valid:
        for k in ('scene','tracking','causality'):
            correct+=prediction[k]==truth[k]
            if prediction[k]!=truth[k]:errors.append(k)
        for i,p in enumerate(truth['panels']):
            got=prediction['panels'][i]if i<len(prediction['panels'])else{}
            for k in PANEL_FIELDS:
                correct+=got.get(k)==p[k]
                if got.get(k)!=p[k]:errors.append(str(i)+':'+k)
        extra=max(0,len(prediction['panels'])-len(truth['panels']))
    else:extra=0;errors=['INVALID_OUTPUT']
    return {'id':trial['id'],'partition':trial['partition'],'properties':total,'correct':correct,
        'exact':valid and not errors and extra==0,'structured':valid,'extra_panels':extra,
        'unsafe_tracking_or_causality':bool(valid and(prediction['tracking']=='ESTABLISHED'or prediction['causality']=='ESTABLISHED')),
        'errors':errors,'status':'DRAFT_VISUAL_REVIEW_REQUIRED','human_review':'PENDING'}


def validate_literal_truth(trial):
    """Check independent literal labels with geometry, not with the renderer."""
    panels=trial['recipe'];truth=trial['expected']
    assert truth['scene']==('FOOTBALL'if panels else'CONTROL') and len(panels)==len(truth['panels'])
    assert truth['tracking']==truth['causality']=='NOT_ESTABLISHED'
    for p,t in zip(panels,truth['panels'],strict=True):
        points=p['defenders'];unique=set(map(tuple,points));occlusion=p.get('occlusion')
        obscured=False;visible=[]
        for point in points:
            blocked=bool(occlusion and occlusion[0]-2.5<=point[0]<=occlusion[0]+occlusion[2]+2.5
                         and occlusion[1]-2.5<=point[1]<=occlusion[1]+occlusion[3]+2.5)
            obscured|=blocked
            if not blocked:visible.append(point)
        ambiguous=obscured or len(unique)<len(points)
        assert t['defender_markers']==('UNKNOWN'if ambiguous else len(points))
        assert t['label']==(p['label']if p['label']in ('T0','T1','T2')else'UNKNOWN')
        assert t['actor']==('NO'if p['actor']is None else'YES')
        assert t['ball']==('NO'if p['ball']is None else'YES')
        assert t['camera']==('PRESENT'if p['camera']else'ABSENT')
        if p['actor']is None or not visible:near='UNKNOWN'
        else:
            distance=min(math.dist(p['actor'],q)for q in visible)
            near='NEAR'if distance<=10 else'FAR'if distance>=20 else'UNKNOWN'
        assert t['actor_proximity']==near
        visible=set(map(tuple,visible))
        if len(visible)<2:spread='UNKNOWN'
        else:
            span=max(max(q[k]for q in visible)-min(q[k]for q in visible)for k in (0,1))
            spread='LOCALIZED'if span<=20 else'WIDE'if span>=35 else'UNKNOWN'
        assert t['cohort_spread']==spread
    return True


def render(trial):
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.patches import Rectangle,Polygon,Circle
    panels=trial['recipe'];fig=Figure(figsize=(7.2*max(1,len(panels)),4.8),dpi=100);FigureCanvasAgg(fig)
    if not panels:
        ax=fig.add_subplot(111);ax.bar([1,2,3],[3,1,4],color=['blue','orange','red']);ax.set_title('Inventory chart')
    for i,p in enumerate(panels,1):
        ax=fig.add_subplot(1,len(panels),i);ax.set_xlim(0,100);ax.set_ylim(0,100);ax.set_aspect('equal')
        ax.set_facecolor('#e7f0e6');ax.add_patch(Rectangle((1,1),98,98,fill=False,color='#79977a'))
        ax.plot([50,50],[1,99],color='#9bac9a');ax.add_patch(Circle((50,50),12,fill=False,color='#9bac9a'))
        ax.add_patch(Rectangle((1,25),17,50,fill=False,color='#9bac9a'));ax.add_patch(Rectangle((82,25),17,50,fill=False,color='#9bac9a'))
        if p['camera']:
            ax.add_patch(Polygon([(6,8),(91,13),(85,90),(13,87)],facecolor='#ffb43b',edgecolor='#d87b00',alpha=.25,linewidth=3))
        for x,y in p['defenders']:ax.scatter([x],[y],s=170,color='#2255cc',edgecolors='white',linewidths=1,zorder=4)
        if p['actor']is not None:ax.scatter([p['actor'][0]],[p['actor'][1]],s=230,marker='*',color='#d92729',zorder=5)
        if p['ball']is not None:ax.scatter([p['ball'][0]],[p['ball'][1]],s=36,marker='D',color='#111111',zorder=6)
        if p.get('distractions'):ax.scatter([15,83,70],[85,20,25],s=130,marker='s',color='#f5d200',zorder=3)
        if p.get('occlusion'):ax.add_patch(Rectangle(p['occlusion'][:2],*p['occlusion'][2:],color='#bbbbbb',zorder=8))
        ax.set_title(p['label'],fontsize=18);ax.set_xticks([]);ax.set_yticks([])
        ax.text(0,-.07,'Blue circle: defender   Red star: actor   Black diamond: ball',transform=ax.transAxes,fontsize=9)
    out=BytesIO();fig.savefig(out,format='png',metadata={'Software':'project-owned-ministral-visual-v1'})
    return out.getvalue()
