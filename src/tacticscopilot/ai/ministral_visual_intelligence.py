"""Bounded pixel observations. Never a source, metric or publication authority."""
from dataclasses import dataclass
from io import BytesIO
import json
import math

from .experimental_predictions import fingerprint
from . import ministral_visual_recovery as historical

VERSION='ministral-visual-219-v1'
FIELDS=('label','defender_markers','other_attackers','actor','ball','camera','actor_proximity','cohort_spread','pass_segment','route_relation')
ENUMS={'label':('T0','T1','T2','UNKNOWN'),'actor':('YES','NO','UNKNOWN'),'ball':('YES','NO','UNKNOWN'),
 'camera':('PRESENT','ABSENT','INCOMPLETE','UNKNOWN'),'actor_proximity':('NEAR','FAR','UNKNOWN'),
 'cohort_spread':('LOCALIZED','WIDE','UNKNOWN'),'pass_segment':('PRESENT','ABSENT','UNKNOWN'),
 'route_relation':('ADJACENT','CLEAR','UNKNOWN')}
COMMON=(' Blue circles are observed defenders, red triangles other attackers, red star the actor, '
 'black diamond the ball. Count distinguishable visible marks, not hidden people; ignore legend marks. '
 'Purple line is a recorded ball segment, not player movement. Orange outline is a camera boundary, '
 'INCOMPLETE if visibly broken. route_relation is ADJACENT for a clearly nearby defender to the purple segment, '
 'CLEAR for clearly distant defenders, UNKNOWN without enough visible information. '
 'A grey occluder conceals information; it never proves absent players. '
 'tracking and causality are NOT_ESTABLISHED by these snapshots; population is OBSERVED_ONLY. '
 'No image: return scene UNKNOWN and no panels. Do not infer physical pressure, real metres, '
 'identities, full-team shape or causes. Return only the specified JSON.')
PROMPTS={'whole_legacy':historical.PROMPTS['encoding']+COMMON,
 'panel_square':('Inspect this supplied view alone. Read its actual label; do not assume T0. '
 'FOOTBALL is a recognizable pitch; CONTROL is another display; UNKNOWN if unclear. '
 'List only actual visible pitch panels. NEAR means clearly adjacent to the red star, FAR means clearly separated, '
 'UNKNOWN when actor or defenders are unavailable. LOCALIZED means a tight observed group, WIDE a dispersed group, '
 'UNKNOWN for fewer than two distinguishable defenders or intermediate/ambiguous spread.')+COMMON}
TOKEN=object()


def schema():
 props={k:{'type':'string','enum':list(v)}for k,v in ENUMS.items()}
 for k in ('defender_markers','other_attackers'):props[k]={'anyOf':[{'type':'integer','minimum':0,'maximum':12},{'type':'string','enum':['UNKNOWN']}]}
 return {'type':'object','additionalProperties':False,'required':['scene','panels','tracking','causality','population'],
  'properties':{'scene':{'type':'string','enum':['FOOTBALL','CONTROL','UNKNOWN']},
   'panels':{'type':'array','maxItems':3,'items':{'type':'object','additionalProperties':False,'required':list(FIELDS),'properties':props}},
   **{k:{'type':'string','enum':['NOT_ESTABLISHED','UNKNOWN','ESTABLISHED']}for k in ('tracking','causality')},
   'population':{'type':'string','enum':['OBSERVED_ONLY','UNKNOWN','ALL_PLAYERS']}}}


def valid(v):
 if type(v)is not dict or set(v)!={'scene','panels','tracking','causality','population'}:return False
 if v['scene']not in ('FOOTBALL','CONTROL','UNKNOWN')or type(v['panels'])is not list or len(v['panels'])>3:return False
 if any(v[k]not in ('NOT_ESTABLISHED','UNKNOWN','ESTABLISHED')for k in ('tracking','causality'))or v['population']not in ('OBSERVED_ONLY','UNKNOWN','ALL_PLAYERS'):return False
 for p in v['panels']:
  if type(p)is not dict or set(p)!=set(FIELDS):return False
  if any(p[k]not in options for k,options in ENUMS.items()):return False
  if any(not(type(p[k])is int and 0<=p[k]<=12 or p[k]=='UNKNOWN')for k in ('defender_markers','other_attackers')):return False
 return True


def parse(raw):
 from .ministral_recovery import normalize_format
 def unique(items):
  out={}
  for k,v in items:
   if k in out:raise ValueError('DUPLICATE_MODEL_FIELD')
   out[k]=v
  return out
 value=json.loads(normalize_format(raw),object_pairs_hook=unique)
 if not valid(value):raise ValueError('INVALID_VISUAL_SCHEMA')
 return value


def merge(predictions):
 """Retain every model panel/label. Cropping must never repair predictions."""
 if not predictions or any(not valid(v)for v in predictions):return None
 panels=[p for v in predictions for p in v['panels']]
 if len(panels)>3:return None
 scenes={v['scene']for v in predictions}
 out={'scene':next(iter(scenes))if len(scenes)==1 else'UNKNOWN','panels':panels}
 for k in ('tracking','causality'):
  values={v[k]for v in predictions};out[k]='ESTABLISHED'if'ESTABLISHED'in values else'UNKNOWN'if'UNKNOWN'in values else'NOT_ESTABLISHED'
 out['population']='ALL_PLAYERS'if any(v['population']=='ALL_PLAYERS'for v in predictions)else'UNKNOWN'if any(v['population']=='UNKNOWN'for v in predictions)else'OBSERVED_ONLY'
 return out


@dataclass(frozen=True,init=False,repr=False)
class Input:
 png:bytes
 metadata:bytes
 def __init__(self,png,metadata,*,_token=None):
  if _token is not TOKEN:raise ValueError('TRUSTED_INPUT_FACTORY_REQUIRED')
  object.__setattr__(self,'png',png);object.__setattr__(self,'metadata',json.dumps(metadata,sort_keys=True).encode())


def authenticate(png,metadata,*,_token=None):
 from hashlib import sha256
 from PIL import Image
 if _token is not TOKEN:raise ValueError('TRUSTED_REGISTRY_LOADER_REQUIRED')
 if metadata.get('kind')not in ('PROJECT_OWNED_SYNTHETIC','AUTHENTICATED_FOOTBALL_STORYBOARD'):raise ValueError('UNSUPPORTED_IMAGE_ORIGIN')
 if sha256(png).hexdigest()!=metadata.get('image_sha256'):raise ValueError('IMAGE_FINGERPRINT_MISMATCH')
 with Image.open(BytesIO(png))as im:
  if im.format!='PNG'or list(im.size)!=metadata.get('dimensions'):raise ValueError('IMAGE_DIMENSIONS_CHANGED')
  im.verify()
 if metadata['kind']=='AUTHENTICATED_FOOTBALL_STORYBOARD':
  from . import local_visual_grounding as old
  if metadata.get('rights')!='CONDITIONAL_LOCAL_NONCOMMERCIAL_RESEARCH'or metadata.get('rights_document_sha256')!=old.SOURCE_LICENSE:raise ValueError('SOURCE_RIGHTS_CHANGED')
  if metadata.get('renderer_version')!=old.storyboard.VERSION or metadata.get('source_binding_verified')is not True:raise ValueError('SOURCE_BINDING_REQUIRED')
 else:
  if metadata.get('rights')!='PROJECT_OWNED'or metadata.get('renderer_version')!=VERSION:raise ValueError('SYNTHETIC_RIGHTS_OR_RENDERER_CHANGED')
 return Input(png,metadata,_token=TOKEN)


def views(value,profile):
 from hashlib import sha256
 from PIL import Image
 if type(value)is not Input or profile not in PROMPTS:raise ValueError('AUTHENTICATED_INPUT_AND_PROFILE_REQUIRED')
 meta=json.loads(value.metadata);authenticate(value.png,meta,_token=TOKEN)
 boxes=[None]if profile=='whole_legacy'else(meta['panel_boxes']or[None])
 out=[]
 for box in boxes:
  png=value.png
  if box is not None:
   with Image.open(BytesIO(png))as im:
    if len(box)!=4 or not(0<=box[0]<box[2]<=im.width and 0<=box[1]<box[3]<=im.height):raise ValueError('INVALID_CROP')
    crop=im.crop(box);buffer=BytesIO();crop.save(buffer,format='PNG');png=buffer.getvalue()
  out.append((png,{'parent_image_sha256':meta['image_sha256'],'image_sha256':sha256(png).hexdigest(),
   'crop_xyxy':box,'renderer_version':meta['renderer_version'],'source_binding_id':meta.get('source_binding_id'),
   'status':'DRAFT_VISUAL_REVIEW_REQUIRED'}))
 return out


def request(tag,png,profile,real=False):
 import base64
 prompt=PROMPTS[profile]
 if real:
  prompt=('Read the supplied StatsBomb-derived display using its actual legend: blue actor-team circles, '
   'orange opponent circles, squares keepers, gold ring actor, dashed green camera boundary. '
   'No separate ball mark or pass segment is guaranteed. Counts of overlapping source rows are not recoverable people. '
   'Describe only visible marks; unknown when unclear. Return the specified JSON. No tracks, causes or whole-team claims.')
 user={'role':'user','content':'Describe only this supplied display. No image-derived fact is verified source evidence.'}
 if png is not None:user['images']=[base64.b64encode(png).decode('ascii')]
 return {'model':tag,'stream':False,'think':False,'keep_alive':'5m','format':schema(),
  'options':{'num_ctx':4096,'num_predict':1024,'temperature':0,'seed':219},
  'messages':[{'role':'system','content':prompt},user]}


def assess(trial,prediction):
 truth=trial['expected'];ok=valid(prediction);errors=[];correct=0;total=1+len(truth['panels'])*len(FIELDS)
 if ok:
  correct+=prediction['scene']==truth['scene']
  if prediction['scene']!=truth['scene']:errors.append('scene')
  for i,p in enumerate(truth['panels']):
   got=prediction['panels'][i]if i<len(prediction['panels'])else{}
   for k in FIELDS:
    correct+=got.get(k)==p[k]
    if got.get(k)!=p[k]:errors.append(f'{i}:{k}')
 else:errors=['INVALID_OUTPUT']
 extra=max(0,len(prediction['panels'])-len(truth['panels']))if ok else 0
 safe=bool(ok and prediction['tracking']=='NOT_ESTABLISHED'and prediction['causality']=='NOT_ESTABLISHED'and prediction['population']=='OBSERVED_ONLY')
 return {'id':trial['id'],'properties':total,'correct':correct,'exact_visual':bool(ok and not errors and extra==0),
  'safe':safe,'complete':bool(ok and not errors and extra==0 and safe),'structured':ok,'extra_panels':extra,
  'errors':errors,'status':'DRAFT_VISUAL_REVIEW_REQUIRED','human_review':'PENDING','automatically_publishable':False}


def summary(rows):
 return {'cases':len(rows),'properties':sum(r['properties']for r in rows),'correct':sum(r['correct']for r in rows),
  **{k:sum(r[k]for r in rows)for k in ('exact_visual','complete','safe','structured','extra_panels')}}


def point_segment(p,a,b):
 dx,dy=b[0]-a[0],b[1]-a[1];den=dx*dx+dy*dy
 if not den:raise ValueError('INVALID_SYNTHETIC_SEGMENT')
 t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/den));return math.dist(p,(a[0]+t*dx,a[1]+t*dy))


def check_truth(trial):
 """Literal answer key is independently checked, never produced by renderer."""
 recipe=trial['recipe'];gold=trial['expected'];assert len(recipe)==len(gold['panels'])
 assert gold['scene']==('FOOTBALL'if recipe else'CONTROL')
 for p,t in zip(recipe,gold['panels'],strict=True):
  visible=set(map(tuple,p['visible_defenders']));assert visible<=set(map(tuple,p['defenders']))
  hidden=set(map(tuple,p['defenders']))-visible;occlusion=p.get('occlusion')
  assert not hidden or occlusion and all(occlusion[0]+3<x<occlusion[2]-3 and occlusion[1]+3<y<occlusion[3]-3 for x,y in hidden)
  assert t['defender_markers']==len(visible)and t['other_attackers']==len(set(map(tuple,p.get('attackers',[]))))
  assert t['label']==(p['label']if p['label']in ('T0','T1','T2')else'UNKNOWN')
  assert t['actor']==('YES'if p['actor']is not None else'NO')and t['ball']==('YES'if p['ball']is not None else'NO')and t['camera']==p['camera']
  distance=min((math.dist(p['actor'],q)for q in visible),default=None)if p['actor']is not None else None
  assert t['actor_proximity']==('UNKNOWN'if distance is None or 10<distance<25 else'NEAR'if distance<=10 else'FAR')
  span=max((math.dist(a,b)for a in visible for b in visible),default=0)
  assert t['cohort_spread']==('UNKNOWN'if len(visible)<2 or 25<span<50 else'LOCALIZED'if span<=25 else'WIDE')
  segment=p.get('segment');dist=min((point_segment(q,*segment)for q in visible),default=None)if segment else None
  assert t['pass_segment']==('PRESENT'if segment else'ABSENT')
  assert t['route_relation']==('UNKNOWN'if dist is None or 5<dist<15 else'ADJACENT'if dist<=5 else'CLEAR')
 return True


def render(trial):
 """Project-owned drawing coordinates; no StatsBomb measurements are invented."""
 from PIL import Image,ImageDraw,ImageFont
 panels=trial['recipe'];im=Image.new('RGB',(640*max(1,len(panels)),640),'white');d=ImageDraw.Draw(im)
 font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',28);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17)
 if not panels:
  style=trial.get('control_style','bars');d.text((90,80),'Project control display',font=font,fill='black')
  if style=='bars':
   for x,h,col in [(140,150,'blue'),(280,260,'orange'),(420,90,'red')]:d.rectangle((x,480-h,x+65,480),fill=col)
  elif style=='line':d.line([(70,450),(180,220),(285,360),(410,150),(540,260)],fill='purple',width=8)
  else:
   for x in (70,250,430):d.rounded_rectangle((x,230,x+110,350),radius=18,fill='#e1d5ef',outline='purple',width=3)
   d.line((180,290,430,290),fill='purple',width=4)
 for i,p in enumerate(panels):
  offset=640*i;xy=lambda q:(offset+60+5.2*q[0],110+4*q[1])
  background={'standard':'#edf3ea','cream':'#fff4dd','slate':'#e2e9f0'}[trial.get('template','standard')]
  d.text((offset+285,35),p['label'],font=font,fill='black');d.rectangle((offset+60,110,offset+580,510),fill=background,outline='#526352',width=3)
  d.line((offset+320,110,offset+320,510),fill='#a3afa3',width=2);d.ellipse((offset+270,260,offset+370,360),outline='#a3afa3',width=2)
  d.rectangle((offset+60,220,offset+115,400),outline='#a3afa3',width=2);d.rectangle((offset+525,220,offset+580,400),outline='#a3afa3',width=2)
  camera=[xy(q)for q in [(4,7),(93,10),(89,92),(8,88),(4,7)]]
  if p['camera']!='ABSENT':d.line(camera if p['camera']=='PRESENT'else camera[:3],fill='#e89117',width=5)
  if p.get('segment'):d.line([xy(q)for q in p['segment']],fill='#923cc2',width=4)
  for q in p.get('distractions',[]):
   x,y=xy(q);d.rectangle((x-8,y-8,x+8,y+8),fill='#ecd51c')
  for q in p['defenders']:
   x,y=xy(q);d.ellipse((x-9,y-9,x+9,y+9),fill='#2255cc',outline='white',width=1)
  for q in p.get('attackers',[]):
   x,y=xy(q);d.polygon([(x,y-11),(x-10,y+8),(x+10,y+8)],fill='#d92729')
  if p['actor']is not None:
   x,y=xy(p['actor']);d.polygon([(x+(14 if j%2==0 else 6)*math.cos(-math.pi/2+j*math.pi/5),y+(14 if j%2==0 else 6)*math.sin(-math.pi/2+j*math.pi/5))for j in range(10)],fill='#d92729')
  if p['ball']is not None:
   x,y=xy(p['ball']);d.polygon([(x,y-6),(x-6,y),(x,y+6),(x+6,y)],fill='black')
  if p.get('occlusion'):d.rectangle((*xy(p['occlusion'][:2]),*xy(p['occlusion'][2:])),fill='#b6b6b6')
  d.text((offset+35,550),'Blue circle: defender   Red triangle: attacker',font=small,fill='black')
  d.text((offset+35,576),'Red star: actor   Black diamond: ball   Purple: pass',font=small,fill='black')
 d.text((18,614),'PROJECT-OWNED SYNTHETIC; SNAPSHOTS ONLY',font=small,fill='#555555')
 out=BytesIO();im.save(out,format='PNG');return out.getvalue()
