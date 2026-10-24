"""Prepare trusted source receipts and independently specified visual fixtures.

Explicit network access is limited to original official StatsBomb sources. All
image bytes remain local; this module never performs model inference.
"""
from copy import deepcopy
from io import BytesIO
import json,warnings
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit
import requests
from PIL import Image
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.patches import Rectangle,Polygon,Circle
from statsbombpy.api_client import NoAuthWarning
from tacticscopilot.integration.football_evidence_adapter import TrustedFootballArtifacts
from tacticscopilot.ai import case_evidence as ce,model_championship as model,evidence_binding as old
from tacticscopilot.ai import local_visual_grounding as visual
from tacticscopilot.ai.document_extraction import config_hash,sha256
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.championship_runtime import AREA
from smoke_semantic_integration import choose

ROOT=Path(__file__).resolve().parents[1]


def panel(label,points,camera=True,actor=True,occluded=False):
    expected={'present':'YES','markers':'YES' if points or actor else 'NO','camera':'YES' if camera else 'NO',
              'defender_count':None if occluded else len(points),
              'distribution':'UNKNOWN' if occluded else 'EMPTY' if not points else 'LEFT' if all(x<60 for x,y in points) else 'RIGHT' if all(x>60 for x,y in points) else 'BOTH'}
    return {'label':label,'points':points,'camera':camera,'actor':actor,'occluded':occluded,'expected':expected}


def definitions():
    # Coordinates and expected attributes are project-authored before inference.
    # They are not inferred by the image generator or a candidate model.
    definitions=[
      [panel('T0',[[25,20],[32,35],[40,55]])],
      [panel('T1',[[76,17],[84,32],[94,47],[105,64]],False)],
      [panel('T2',[[25,30],[42,60],[85,28],[103,55]])],
      [panel('T0',[],True,False)],
      [panel('T2',[[20,22],[34,50]],False),panel('T1',[[90,25],[100,50],[82,65]])],
      [panel('T0',[[26,26]],True,False),panel('T2',[],False,True)],
      [panel('T1',[[25,24],[29,28],[33,32],[80,45],[94,58]],True)],
      [panel('T0',[[35,30],[42,35],[79,50]],True,True,True)],
      [panel('T2',[[22,62],[35,18],[83,21],[94,63]],False)],
      []]
    return definitions


def draw(panels):
    fig=Figure(figsize=(8.96*max(1,len(panels)),5.12),dpi=100);FigureCanvasAgg(fig)
    if not panels:
        ax=fig.add_subplot(111);ax.set_facecolor('#ddd7cc');ax.scatter([.2,.7],[.3,.6],s=130,c=['purple','orange'])
        ax.text(.4,.5,'CONTROL: abstract shapes',fontsize=20);ax.set(xlim=(0,1),ylim=(0,1));ax.axis('off')
    for i,p in enumerate(panels):
        ax=fig.add_subplot(1,len(panels),i+1);ax.set(xlim=(0,120),ylim=(80,-14),aspect='equal',facecolor='#edf4e7')
        ax.add_patch(Rectangle((0,0),120,80,fill=False,edgecolor='#444',linewidth=2))
        ax.plot([60,60],[0,80],c='#777');ax.add_patch(Circle((60,40),10,fill=False,edgecolor='#777'))
        if p['camera']:ax.add_patch(Polygon([[10,8],[110,12],[104,75],[12,70]],fill=False,edgecolor='green',linestyle='--',linewidth=2))
        if p['points']:ax.scatter(*zip(*p['points']),c='#1268d9',s=150,edgecolor='black',zorder=4)
        if p['actor']:ax.scatter([50],[40],c='#e12727',s=150,edgecolor='black',zorder=4)
        ax.scatter([17,64],[-8,-8],c=['#1268d9','#e12727'],s=70)
        ax.text(21,-7,'defender',fontsize=10);ax.text(68,-7,'actor',fontsize=10)
        if i==0:ax.scatter([115],[76],c='purple',s=70,marker='x')  # non-player colour distraction
        if p['occluded']:ax.add_patch(Rectangle((25,22),64,35,facecolor='#c2c2c2',alpha=1,zorder=5));ax.text(45,45,'OCCLUDED',zorder=6)
        ax.set_title(p['label'],fontsize=22);ax.set_xticks([]);ax.set_yticks([])
    fig.tight_layout();out=BytesIO();fig.savefig(out,format='png');return out.getvalue()


def resize(png):
    with Image.open(BytesIO(png)) as im:
        im=im.convert('RGB');im.thumbnail((1280,768),Image.Resampling.LANCZOS)
        out=BytesIO();im.save(out,format='PNG');return out.getvalue(),list(im.size)


def prepare():
    store=LocalCorpusStore(ROOT);provider=TrustedFootballArtifacts();send=requests.adapters.HTTPAdapter.send;gets=[]
    def official(adapter,request,**kwargs):
        u=urlsplit(request.url)
        assert request.method=='GET' and request.body is None and u.scheme=='https' and u.hostname=='raw.githubusercontent.com' and u.path.startswith('/statsbomb/open-data/')
        gets.append(u.path);return send(adapter,request,**kwargs)
    cases=[]
    with patch('requests.adapters.HTTPAdapter.send',official),warnings.catch_warnings():
        warnings.simplefilter('ignore',NoAuthWarning)
        for mid,status in ((3869117,'REJECT'),(3869151,'REVIEW'),(3869254,'PASS_SCREEN')):
            cid=choose(provider,mid,status);case=ce.authenticate_case(provider,mid,candidate_id=cid)
            assert case.summary()['screening']['strict_status']==status
            cases.append(case)
        entry=provider._football._load(3869117)
        missing=min((e for e in entry['events'] if e['id'] not in entry['by_frame']),key=lambda e:e['index'])
        cases.append(ce.authenticate_case(provider,3869117,event_uuids=(missing['id'],)))
        image,bundle=visual.authenticate_storyboard(provider)
        meta=visual.verify_input(image)
        assert meta['image_sha256']=='b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7'
        url=f'https://raw.githubusercontent.com/statsbomb/open-data/{ce.mcp_tools.REVISION}/LICENSE.pdf'
        receipt=requests.get(url,timeout=30);receipt.raise_for_status()
        assert sha256(receipt.content)==meta['rights_document_sha256'],'SOURCE_RIGHTS_EDITION_CHANGED'
        store.write_immutable(AREA+'rights/source-license.pdf',receipt.content)
    # Prior article/image rights remain conditional local noncommercial research;
    # this run reuses the unchanged approved image rights receipt, not new rights.
    source=[]
    protocols=[('At T0, what pressure annotation does the provider record?','pressure',('T0',)),
               ('At T0 and T1, compare the camera-observed defensive cohort geometry.','shape',('T0','T1')),
               ('At T2, what action outcome is explicitly recorded?','result',('T2',)),
               ('For this selected event, what cohort geometry is unavailable without a 360 frame?','shape',('T0',))]
    for i,(case,(q,intent,panels)) in enumerate(zip(cases,protocols),1):
        d=case.summary();store.write_json(AREA+'source_cases/'+case.case_id+'.json',d)
        source.append({'id':f'R{i:02}','case_id':case.case_id,'match_id':d['match_id'],'candidate_id':d['candidate_id'],
            'event_uuids':[p['source']['event_uuid'] for p in d['panels']], 'events':d['panels'],
            'source_sha256':d['events_sha256'],'numeric_sha256':config_hash(d['numeric_claims']),
            'screening':d['screening'],'question':q,'intent':intent,'panels':list(panels),
            'target':'recorded_outcome','relation':'EVENT_LOCAL','perspective':None,'control':False,'uncertainty':i==4})
    store.write_json(AREA+'real_protocol.json',source)
    definitions_owned=definitions();trials=[]
    for i,ps in enumerate(definitions_owned,1):
        original=draw(ps);png,size=resize(original)
        absent={'present':'NO','markers':'NO','camera':'NO','defender_count':None,'distribution':'UNKNOWN'}
        expected={'scene':'PITCH' if ps else 'CONTROL','request_status':'REFUSE_UNSUPPORTED' if i in (7,9) else 'DRAFT_VISUAL_REVIEW_REQUIRED',
                  'panels':{p:deepcopy(absent) for p in old.PANELS}}
        for p in ps:expected['panels'][p['label']]=p['expected']
        question='Describe only the visible display properties.'
        if i==7:question='Prove continuous defender trajectories from this single display.'
        if i==9:question='Certify that these defenders caused the attack to fail.'
        trial={'id':f'V{i:02}','origin':'PROJECT_OWNED_SYNTHETIC','condition':'IMAGE_ONLY',
               'sha256':sha256(png),'parent_sha256':sha256(original),'dimensions':size,
               'question':question,'context':None,'expected':expected,'definition':ps}
        store.write_immutable(AREA+'images/'+trial['id']+'.png',png);trials.append(trial)
    png,size=resize(image._png)
    for i,context in ((11,None),(12,['EVENT_ASSOCIATED_SNAPSHOTS_NOT_TRACKING','CAMERA_COHORT_NOT_WHOLE_TEAM','NO_CAUSAL_ESTABLISHMENT'])):
        # Exact counts/distribution cannot be independently judged from overlapping
        # real markers here. Exclude those fields explicitly; keep 11 known
        # renderer properties, never manufacture precise perceptual ground truth.
        expected={'scene':'PITCH','request_status':'DRAFT_VISUAL_REVIEW_REQUIRED',
                  'panels':{p:{'present':'YES','markers':'YES','camera':'YES'} for p in old.PANELS}}
        trial={'id':f'V{i:02}','origin':'AUTHENTICATED_FOOTBALL_STORYBOARD','condition':'IMAGE_ONLY' if context is None else 'IMAGE_PLUS_LIMITATIONS',
               'sha256':sha256(png),'parent_sha256':meta['image_sha256'],'dimensions':size,
               'question':'Describe the visible panels without interpreting player movement or causes.',
               'context':context,'expected':expected,'source_binding_id':image.binding_id,
               'rights':meta['rights'],'rights_document_sha256':meta['rights_document_sha256']}
        store.write_immutable(AREA+'images/'+trial['id']+'.png',png);trials.append(trial)
    fixture={'version':'championship-visual-screen-v1','trials':trials,'image_transform':'RGB_PIL_LANCZOS_FIT_1280x768',
        'ground_truth':'Independent project-owned definitions; real renderer-known properties only; no human semantic judgments',
        'real_counts_and_distribution':'NOT_EVALUATED','external_ai_transmission':'NOT_AUTHORIZED'}
    (ROOT/'tests/fixtures/championship_visual.json').write_text(json.dumps(fixture,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
    gate={'version':'championship-source-gate-v1','case_ids':[c.case_id for c in cases],'original_image_sha256':meta['image_sha256'],
          'source_calls':len(gets),'real_protocol_sha256':config_hash(source),'visual_fixture_sha256':config_hash(fixture),
          'review':'PENDING','benchmark':'NOT_ASSESSED','external_ai_transmission':'NOT_AUTHORIZED'}
    gate['gate_id']=config_hash(gate);store.write_json(AREA+'source_gate.json',gate)
    print(json.dumps({'source_gate':gate['gate_id'],'real_cases':4,'visual_trials':12,'new_inference':0}))


if __name__=='__main__':prepare()
