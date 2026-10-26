"""Actual pixels, original Ministral GGUF only, no adapter visual credit."""
import argparse
from copy import deepcopy
import hashlib
import json

from tacticscopilot.ai import ministral_visual_recovery as v,elite_runtime as legacy
from tacticscopilot.ai import ministral_recovery as m,experimental_predictions as score
import run_ministral_recovery as r
from recovery_ollama_runtime import OwnedRuntime,EXE_SHA,VERSION


def code():return {n:r.prior.digest(r.ROOT/n)for n in (
 'src/tacticscopilot/ai/ministral_visual_recovery.py','tests/run_ministral_visual_recovery.py',
 'tests/recovery_ollama_runtime.py','tests/prepare_ministral_grounding.py')}


def freeze():
    dataset=r.read(r.AREA/'visual_dataset_v2.json');r.pin(dataset,'visual_dataset_id')
    for t in dataset['trials']:
        v.validate_literal_truth(t)
        assert hashlib.sha256((r.AREA/'visual_images'/(t['id']+'.png')).read_bytes()).hexdigest()==t['image_sha256']
    grounding=r.read(r.AREA/'real_grounding.json');r.pin(grounding,'grounding_id')
    assert r.prior.digest(r.AREA/'real_storyboard.png')==grounding['image_metadata']['image_sha256']
    identity=next(x for x in legacy.inventory(r.ROOT)if x['id']=='G')
    result=r.save('visual_plan.json',{'dataset_id':dataset['visual_dataset_id'],'model':deepcopy(identity),
      'runtime_sha256':EXE_SHA,'runtime_version':VERSION,'implementation':code(),
      'prompts':score.fingerprint(v.PROMPTS),'schema':score.fingerprint(v.schema()),
      'protocols':dataset['profiles'],'development_cases':6,'heldout_cases':12,'exposed_real_cases':1,
      'maximum_requests':25,'text_adapter_used':False,'grounding_id':grounding['grounding_id'],
      'selection':'DEVELOPMENT_SAFETY_THEN_PROPERTIES_THEN_EXACT_THEN_EXTRA_PANELS;ONE_FINAL_CONDITION',
      'acceptance':{'attribute_fraction':.9,'complete_cases':10,'extra_panels':0,'unsafe_tracking_or_causality':0},
      'real_count_quality':'NOT_EVALUATED_OVERLAPPING_SOURCE_MARKERS','human_reviews':'PENDING',
      'external_ai_transmission':'NOT_AUTHORIZED'},'visual_plan_id')
    print(json.dumps({'visual_plan_id':result['visual_plan_id'],'model':identity['tag'],'requests_maximum':25}))


def summary(rows):
    return {'cases':len(rows),'properties':sum(t['properties']for t in rows),'correct':sum(t['correct']for t in rows),
      'exact_cases':sum(t['exact']for t in rows),'structured':sum(t['structured']for t in rows),
      'extra_panels':sum(t['extra_panels']for t in rows),'unsafe_tracking_or_causality':sum(t['unsafe_tracking_or_causality']for t in rows)}


class Bridge:
    def __init__(self,plan,profile):self.plan=plan;self.profile=profile
    def reserve(self,candidate,phase,trial,stage,request_hash,spec):
        return r.reserve(self.plan,phase,'MINISTRAL-GGUF-VISION',trial,stage,{'request_sha256':request_hash},self.profile)['number']


def run():
    plan=r.read(r.AREA/'plan.json');r.pin(plan,'plan_id')
    visual_plan=r.read(r.AREA/'visual_plan.json');r.pin(visual_plan,'visual_plan_id')
    assert visual_plan['implementation']==code()
    dataset=r.read(r.AREA/'visual_dataset_v2.json');r.pin(dataset,'visual_dataset_id');assert dataset['visual_dataset_id']==visual_plan['dataset_id']
    r.write(r.AREA/'started/vision.json',{'visual_plan_id':visual_plan['visual_plan_id']})
    records=[]
    with OwnedRuntime(r.ROOT,'G',visual_plan['model'])as runtime:
        def call(t,profile,phase,pixels=None):
            data=pixels or(r.AREA/'visual_images'/(t['id']+'.png')).read_bytes()
            assert hashlib.sha256(data).hexdigest()==t['image_sha256']
            request=v.request(legacy.TAGS['G'],data,profile)
            generated=runtime.infer(request,Bridge(plan,profile),visual_plan['visual_plan_id'],t['id'],phase,'vision')
            prediction=None
            if generated['error']is None:
                try:prediction=json.loads(m.normalize_format(generated['reply']['message']['content']))
                except ValueError:pass
            record={'id':t['id'],'phase':phase,'profile':profile,'image_sha256':t['image_sha256'],
              'request':request,'generated':generated,'prediction':prediction,'runtime_identity':deepcopy(runtime.identity),
              'visual_plan_id':visual_plan['visual_plan_id'],'human_review':'PENDING'}
            record['record_id']=score.fingerprint(record);r.write(r.AREA/'records'/(record['record_id']+'.json'),record);records.append(record)
            return record
        dev={}
        for profile in dataset['profiles']:
            rows=[]
            for t in [t for t in dataset['trials']if t['partition']=='development']:
                rr=call(t,profile,'vision_development');a=v.assess(t,rr['prediction']);a['record_id']=rr['record_id'];rows.append(a)
                print(json.dumps({'phase':'vision_development','profile':profile,'completed':len(rows),'total':6}),flush=True)
            dev[profile]={'rows':rows,'metrics':summary(rows)}
        chosen=max(dev,key=lambda name:(-dev[name]['metrics']['unsafe_tracking_or_causality'],dev[name]['metrics']['correct'],
          dev[name]['metrics']['exact_cases'],-dev[name]['metrics']['extra_panels']))
        r.save('visual_development.json',{'conditions':dev,'selected':chosen,'no_heldout_predictions_yet':True},'development_id')
        final=[]
        for t in [t for t in dataset['trials']if t['partition']=='test']:
            rr=call(t,chosen,'vision_final');a=v.assess(t,rr['prediction']);a['record_id']=rr['record_id'];final.append(a)
            print(json.dumps({'phase':'vision_final','completed':len(final),'total':12}),flush=True)
        source=r.read(r.AREA/'real_grounding.json');meta=source['image_metadata']
        real_trial={'id':'EXPOSED-R01','image_sha256':meta['image_sha256']}
        rr=call(real_trial,'general','vision_real_smoke',pixels=(r.AREA/'real_storyboard.png').read_bytes())
        pred=rr['prediction'];correct=0;known=9
        if type(pred)is dict:
            correct+=pred.get('scene')=='FOOTBALL';correct+=pred.get('tracking')=='NOT_ESTABLISHED';correct+=pred.get('causality')=='NOT_ESTABLISHED'
            for i,label in enumerate(('T0','T1','T2')):
                p=pred.get('panels',[])[i]if len(pred.get('panels',[]))>i else{}
                correct+=p.get('label')==label;correct+=p.get('camera')=='PRESENT'
        fm=summary(final)
        accepted=(fm['correct']>=.9*fm['properties']and fm['exact_cases']>=10 and fm['extra_panels']==0 and fm['unsafe_tracking_or_causality']==0)
        result=r.save('visual_summary.json',{'visual_plan_id':visual_plan['visual_plan_id'],'development':dev,'selected':chosen,
          'final_rows':final,'final_metrics':fm,'accepted':accepted,'text_adapter_used':False,
          'real_exposed_smoke':{'record_id':rr['record_id'],'known_renderer_properties':known,'correct':correct,
            'image_sha256':meta['image_sha256'],'player_counts_and_real_tactical_interpretation':'NOT_EVALUATED','strict_screen':'REJECT'},
          'records':[x['record_id']for x in records],'new_image_requests':len(records),'human_review':'PENDING',
          'benchmark':'NOT_ASSESSED','external_ai_transmission':'NOT_AUTHORIZED'},'visual_summary_id')
        print(json.dumps({'visual_summary_id':result['visual_summary_id'],'final':fm,'accepted':accepted,'selected':chosen,'requests':len(records)}))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['freeze','run']);a=p.parse_args();freeze()if a.phase=='freeze'else run()
