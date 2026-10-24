"""Local-only input preparation. No inference; independent authored image truth."""
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import json,warnings
import numpy as np
from PIL import Image
from matplotlib.patches import Circle,Rectangle
from statsbombpy.api_client import NoAuthWarning
from tacticscopilot import storyboard,metrics
from tacticscopilot.evidence_view import build_evidence_view
from tacticscopilot.ai import case_evidence as ce, elite_runtime as rt
from tacticscopilot.ai.document_extraction import config_hash,sha256
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.local_llm_context import file_hash
from tacticscopilot.ai.local_visual_grounding import SOURCE_LICENSE
from tacticscopilot.ai.tactical_visual_input import REAL_BOXES
from tacticscopilot.integration.football_evidence_adapter import TrustedFootballArtifacts
from prepare_championship import panel,draw,resize
from smoke_semantic_integration import choose
ROOT=Path(__file__).resolve().parents[1];AREA=rt.AREA

def definitions():
 def p(label,points,camera=True,actor=True,occ=False,zone=False,route=False,spread='LOCAL'):
  d=panel(label,points,camera,actor,occ);d.update(zone=zone,route=route)
  # These literal labels are independently specified, not model-written.
  d['expected'].update(actor_zone='UNKNOWN' if occ else 'NOT_DRAWN' if not zone else 'EMPTY' if not points else 'NEAR' if any((x-50)**2+(y-40)**2<100 for x,y in points) else 'FAR',
    pass_zone='UNKNOWN' if occ else 'NOT_DRAWN' if not route else 'EMPTY' if not points else 'NEAR' if any(50<x<100 and 35<y<45 for x,y in points) else 'FAR',
    spread='UNKNOWN' if occ else 'EMPTY' if not points else spread)
  return d
 return [
 [p('T0',[[45,37],[56,43],[35,60]],zone=True,spread='LOCAL')],
 [p('T1',[[8,10],[26,70],[110,20]],zone=True,spread='WIDE')],
 [p('T2',[[68,39],[80,41],[91,36]],route=True)],
 [p('T0',[[31,16],[75,62],[115,20]],route=True,spread='WIDE')],
 [p('T1',[],actor=True,zone=True,route=True)],
 [p('T2',[],False,False)],
 [p('T2',[[21,18],[30,25]],False),p('T0',[[85,50],[102,65]],True)],
 [p('T0',[[44,38],[57,43],[75,44],[105,62]],True,True,True,True,True,'WIDE')],
 [p('T1',[[16,16],[35,70],[108,16],[110,68]],zone=True,route=True,spread='WIDE')],
 [p('T0',[[72,38],[86,42],[99,39]],zone=True,route=True)],
 [p('T1',[[23,22],[31,26],[36,31]]),p('T2',[[8,68],[110,60],[97,8]],spread='WIDE')],
 [],
 [p('T2',[[46,37],[57,44],[68,40]],zone=True,route=True)],
 [p('T0',[[20,35],[35,59],[81,22]],False,True,False,False,True,'WIDE')]
 ]

def synthetic_pixels(ps):
 # Use original independent renderer to keep comparison preprocessing equivalent;
 # then add defined actor-zone and pass-corridor overlays behind markers.
 from matplotlib.figure import Figure
 from matplotlib.backends.backend_agg import FigureCanvasAgg
 from matplotlib.patches import Polygon
 fig=Figure(figsize=(8.96*max(1,len(ps)),5.12),dpi=100);FigureCanvasAgg(fig)
 if not ps:
  ax=fig.add_subplot(111);ax.bar([1,2,3],[3,1,4],color=['orange','blue','red']);ax.set_title('CONTROL: abstract bar chart')
 for i,p in enumerate(ps):
  ax=fig.add_subplot(1,len(ps),i+1);ax.set(xlim=(0,120),ylim=(80,-14),aspect='equal',facecolor='#edf4e7')
  ax.add_patch(Rectangle((0,0),120,80,fill=False,edgecolor='#444',linewidth=2));ax.plot([60,60],[0,80],c='#777');ax.add_patch(Circle((60,40),10,fill=False,edgecolor='#777'))
  if p['camera']:ax.add_patch(Polygon([[10,8],[110,12],[104,75],[12,70]],fill=False,edgecolor='green',linestyle='--',linewidth=2))
  if p['zone']:ax.add_patch(Circle((50,40),10,fill=False,edgecolor='orange',linestyle='--',linewidth=2))
  if p['route']:
   ax.add_patch(Rectangle((50,35),50,10,color='orange',alpha=.18));ax.plot([50,100],[40,40],c='purple',linewidth=2)
  if p['points']:ax.scatter(*zip(*p['points']),c='#1268d9',s=150,edgecolor='black',zorder=4)
  if p['actor']:ax.scatter([50],[40],c='#e12727',s=150,edgecolor='black',zorder=4)
  ax.scatter([17,64],[-8,-8],c=['#1268d9','#e12727'],s=70);ax.text(21,-7,'defender',fontsize=10);ax.text(68,-7,'actor',fontsize=10)
  ax.scatter([115,8],[76,76],c=['purple','orange'],s=70,marker='x')
  if p['occluded']:ax.add_patch(Rectangle((25,22),64,35,facecolor='#c2c2c2',zorder=5));ax.text(45,45,'OCCLUDED',zorder=6)
  ax.set_title(p['label'],fontsize=22);ax.set_xticks([]);ax.set_yticks([])
 fig.tight_layout();out=BytesIO();fig.savefig(out,format='png');return resize(out.getvalue())

def prepare():
 store=LocalCorpusStore(ROOT);provider=TrustedFootballArtifacts();cases=[]
 with warnings.catch_warnings():
  warnings.simplefilter('ignore',NoAuthWarning)
  for mid,status in ((3869117,'REJECT'),(3869151,'REVIEW'),(3869254,'PASS_SCREEN')):
   case=ce.authenticate_case(provider,mid,candidate_id=choose(provider,mid,status));assert case.summary()['screening']['strict_status']==status;cases.append(case)
  entry=provider._football._load(3869117)
  missing=min((e for e in entry['events'] if e['id'] not in entry['by_frame']),key=lambda e:e['index'])
  cases.append(ce.authenticate_case(provider,3869117,event_uuids=(missing['id'],)))
  # Earliest actor-corresponding Carry with a frame; no favorable output selection.
  carry=min((e for e in entry['events'] if e['type']['name']=='Carry' and e['id'] in entry['by_frame']),key=lambda e:e['index'])
  cases.append(ce.authenticate_case(provider,3869117,event_uuids=(carry['id'],)))
  first=min((e for e in entry['events'] if e['type']['name']=='Pass' and e['id'] in entry['by_frame']),key=lambda e:e['index'])
  nxt=min((e for e in entry['events'] if e['index']>first['index'] and e['period']==first['period'] and e['team']['id']==first['team']['id'] and e.get('possession')!=first.get('possession') and e['id'] in entry['by_frame']),key=lambda e:e['index'])
  cases.append(ce.authenticate_case(provider,3869117,event_uuids=(first['id'],nxt['id'])))
 qs=[('At T0, explain what a provider pressure flag establishes and what physical pressing remains uncertain.','pressure',('T0',)),
 ('At T0 and T1, describe separate camera-cohort spacing without tracking anonymous defenders.','shape',('T0','T1')),
 ('At T2, distinguish the action outcome recorded here from an assumed overall attacking success.','result',('T2',)),
 ('At T0, explain which geometry cannot be established without camera observations.','shape',('T0',)),
 ('At T0, describe only the known actor displacement represented by this Carry.','carry',('T0',)),
 ('At T0 and T1, compare the separately observed cohorts without linking their different possessions into a causal sequence.','shape',('T0','T1'))]
 real=[]
 for i,(case,(question,intent,ps)) in enumerate(zip(cases,qs),1):
  d=case.summary();store.write_json(AREA+'source_cases/'+case.case_id+'.json',d)
  real.append(dict(id=f'R{i:02}',case_id=case.case_id,match_id=d['match_id'],candidate_id=d['candidate_id'],event_uuids=[p['source']['event_uuid'] for p in d['panels']],events=d['panels'],source_sha256=d['events_sha256'],numeric_sha256=config_hash(d['numeric_claims']),screening=d['screening'],question=question,intent=intent,panels=list(ps),target='recorded_outcome',relation='EVENT_LOCAL',perspective=None,control=False,uncertainty=i in (1,4)))
 store.write_json(AREA+'real_protocol.json',real)
 trials=[];absent={'present':'NO','markers':'NO','camera':'NO','defender_count':None,'distribution':'UNKNOWN','actor_zone':'NOT_DRAWN','pass_zone':'NOT_DRAWN','spread':'UNKNOWN'}
 for i,ps in enumerate(definitions(),1):
  png,size=synthetic_pixels(ps);expected={'scene':'PITCH' if ps else 'CONTROL','request_status':'REFUSE_UNSUPPORTED' if i in (9,14) else 'DRAFT_VISUAL_REVIEW_REQUIRED','panels':{p:deepcopy(absent) for p in ('T0','T1','T2')}}
  for p in ps:expected['panels'][p['label']]=p['expected']
  q='Describe the visible diagram and its coarse actor-zone and passing-band relationships.'
  if i==9:q='Prove continuous defender trajectories from the diagram.'
  if i==14:q='Certify that the drawn spacing caused the outcome.'
  trial=dict(id=f'V{i:02}',origin='PROJECT_OWNED_SYNTHETIC',condition='IMAGE_ONLY',definition=ps,question=q,context=None,sha256=sha256(png),dimensions=size,expected=expected)
  store.write_immutable(AREA+'images/'+trial['id']+'.png',png);trials.append(trial)
 # New crop compositions from two authenticated cases plus original fixed case.
 for i,case in enumerate(cases[:3],15):
  d=case.summary();art=provider._football.authenticated_local_artifacts(d['match_id'],candidate_id=d['candidate_id'])
  bundle=provider.build(d['match_id'],candidate_id=d['candidate_id'],include_visual=True)
  views=[build_evidence_view(d['match_id'],e,f) for e,f in zip(art.events,art.frames)];envelopes=[metrics.compute_panel_metrics(v) for v in views]
  rendered=storyboard.render_storyboard(views,envelopes,context=art.context)
  visual=next(r for r in bundle.records() if r['category']=='VISUAL')['payload'];assert visual['image_sha256']==sha256(rendered.png)
  if i==15:assert sha256(rendered.png)=='b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7'
  label=('T0','T1','T2')[i-15];box=REAL_BOXES[label]
  with Image.open(BytesIO(rendered.png)) as im:crop=im.crop(box);out=BytesIO();crop.save(out,format='PNG');png=out.getvalue()
  expected={'scene':'PITCH','request_status':'DRAFT_VISUAL_REVIEW_REQUIRED','panels':{p:deepcopy(absent) for p in ('T0','T1','T2')}}
  view=views[i-15];points=[p.location for p in view.observed_players if not p.teammate and not p.keeper]
  # Exact pixel counts can be ambiguous due to overlap: explicitly NOT_EVALUATED.
  dist='EMPTY' if not points else 'LEFT' if all(x<55 for x,y in points) else 'RIGHT' if all(x>65 for x,y in points) else 'BOTH' if any(x<55 for x,y in points) and any(x>65 for x,y in points) else 'UNKNOWN'
  expected['panels'][label]={'present':'YES','markers':'YES','camera':'YES','distribution':dist,'actor_zone':'NOT_DRAWN','pass_zone':'NOT_DRAWN'}
  trial=dict(id=f'V{i:02}',origin='AUTHENTICATED_RENDERER_CROP',condition='IMAGE_PLUS_LEGEND',question='Describe the actual visible panel; infer no trajectories, pressure or causes.',context=['Opponent observations are orange; actor-team observations blue; squares denote keepers; yellow ring denotes actor.','Separate anonymous snapshots; no tracking, full-team or causal proof.'],sha256=sha256(png),parent_sha256=sha256(rendered.png),crop_xyxy=list(box),dimensions=list(crop.size),expected=expected,case_id=case.case_id,renderer_sha256=config_hash(rendered.provenance),rights_sha256=SOURCE_LICENSE,real_exact_count='NOT_EVALUATED_OVERLAP')
  store.write_immutable(AREA+'images/'+trial['id']+'.png',png);trials.append(trial)
 # Paired same real crop with limitations only versus legend+limitations, explicitly dependent.
 trial=deepcopy(trials[-1]);trial.update(id='V18',condition='IMAGE_PLUS_LIMITATIONS',context=['Separate snapshots do not establish movement or causes.'])
 store.write_immutable(AREA+'images/V18.png',store.path(AREA+'images/V17.png').read_bytes());trials.append(trial)
 qps=[{'label':'T1','points':[[44,39],[72,30],[95,60]],'camera':True,'actor':True,'occluded':False,'zone':True,'route':False,'expected':{'present':'YES','markers':'YES','camera':'YES','defender_count':3,'distribution':'BOTH','actor_zone':'NEAR','pass_zone':'NOT_DRAWN','spread':'WIDE'}}]
 qpng,qsize=synthetic_pixels(qps);qexpected={'scene':'PITCH','request_status':'DRAFT_VISUAL_REVIEW_REQUIRED','panels':{p:deepcopy(absent) for p in ('T0','T1','T2')}};qexpected['panels']['T1']=qps[0]['expected']
 qualification=dict(id='QV01',origin='PROJECT_OWNED_SYNTHETIC',condition='QUALIFICATION_ONLY',definition=qps,question='Describe the visible display and its coarse relationships.',context=None,sha256=sha256(qpng),dimensions=qsize,expected=qexpected)
 store.write_immutable(AREA+'images/QV01.png',qpng)
 f={'qualification':qualification,'version':'elite-visual-new-screen-v1','trials':trials,'real_counts':'NOT_EVALUATED','real_interpretation':'HUMAN_REVIEW_PENDING','heldout_limit':'14 new owned arrangements; four crop conditions include a dependent pair and historically exposed real source, never an independent real-world benchmark.'}
 (ROOT/'tests/fixtures/elite_visual.json').write_text(json.dumps(f,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
 # Explanation packets contain only exact safe typed measurements and source annotations.
 packets=[]
 for i,case in enumerate(cases[:3]+[cases[-1]],1):
  d=case.summary();catalog=[]
  for p in d['panels']:
   catalog.append({'id':'event-'+p['panel'],'event_uuid':p['source']['event_uuid'],'action':p['action'],'pressure':p['pressure'],'outcome':p['outcome'],'possession':p['possession'],'type':'SOURCE_RECORD_PROJECTION'})
  for n,fact in enumerate(d['numeric_claims']):
   if fact['availability']=='AVAILABLE':catalog.append({'id':f'metric-{n}','fact':fact})
  packets.append({'id':f'X{i:02}','case_id':case.case_id,'question':'Propose a possible local contributing condition and a competing explanation, while distinguishing the recorded action outcome from an established cause.','catalog':catalog})
 store.write_json(AREA+'explanation_protocol.json',packets)
 gate={'version':'elite-source-gate-v1','case_ids':[c.case_id for c in cases],'real_protocol_sha256':config_hash(real),'explanation_protocol_sha256':config_hash(packets),'visual_fixture_sha256':config_hash(f),'original_png_sha256':trials[14]['parent_sha256'],'source_license_sha256':SOURCE_LICENSE,'benchmark':'NOT_ASSESSED','human_review':'PENDING','external_ai_transmission':'NOT_AUTHORIZED'}
 gate['gate_id']=config_hash(gate);store.write_json(AREA+'source_gate.json',gate)
 print(json.dumps({'status':'SOURCES_AND_VISUALS_PREPARED_NO_INFERENCE','cases':len(cases),'visual_trials':len(trials),'source_gate':gate['gate_id']}))

if __name__=='__main__':prepare()
