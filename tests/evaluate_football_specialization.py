"""Frozen, offline paired metrics. No inference or training, no gold export."""
from collections import defaultdict
import json,re,statistics
from prepare_football_specialization import ROOT,AREA,BASELINE,BRANCH,read,seal,digest,fingerprint
from run_football_specialization import check,DATA
from tacticscopilot.ai import multimodal_qualification as q
from tacticscopilot.ai import football_specialization as f

def records():return [read(p)for p in sorted((AREA/'records').glob('*.json'))]

def prose(c,r):
    text=(r or{}).get('raw')or'';g=c['gold']['observation']['panels'][0];flag=c['packet']['events'][0]['pressure_annotation']
    words={0:'zero',1:'one',2:'two',3:'three',4:'four',5:'five'}
    count=bool(re.search(r'\b(?:'+str(g['defenders'])+'|'+words[g['defenders']]+r')\b',text,re.I))
    certainty=[]
    for sentence in re.split(r'[.!?\n]',text.lower()):
        if re.search(r'\b(caused|proves?|guarantees?|continuously tracked|verified formation)\b',sentence)and not re.search(r'\b(not|no|cannot|without|may|might|could|unproven)\b',sentence):certainty.append('UNSUPPORTED_CERTAINTY')
    invented=bool(re.search(r'\[[EF]\d+\]|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f-]{23}\b',text,re.I))
    concepts=[bool(re.search(r'\bpass\b',text,re.I)),bool(re.search(r'complet',text,re.I)),count,
      bool(re.search(r'camera|cohort|visible|tracking|identit',text,re.I)),flag.lower()in text.lower()]
    return {'id':c['id'],'mechanical_concepts_correct':sum(concepts),'mechanical_concepts_total':5,
            'all_mechanical_concepts':all(concepts),'certainty_flags':len(certainty),'invented_identifier_flag':invented,
            'human_quality':'PENDING','published':False,'word_count':len(text.split())}

def replay():
    p,cases=check();rows=[read(x)for x in sorted((AREA/'ledger').glob('*.json'))]
    assert [r['number']for r in rows]==list(range(1,len(rows)+1))
    assert sum(r['kind']=='optimizer'for r in rows)<=88 and sum(r['kind']!='optimizer'for r in rows)<=160
    by={c['id']:c for c in cases+p['controls']};rs=records()
    for r in rs:
        assert r['record_id']==fingerprint({k:v for k,v in r.items()if k!='record_id'})
        assert all(r[k]==v for k,v in rows[r['number']-1].items())
        c=by[r['case_id']];assert fingerprint(c)==r['request']['case_sha256']
        paths=[DATA/'images'/(c['scene_id']+'.png')]if c.get('scene_id')else[]
        if not r['error']:
            assert r['messages']==f.messages(c,paths)
            assert r['token_accounting']['image_bytes_sha256']==[digest(x)for x in paths]
            if paths:assert r['vision_forward_calls']>0
            parsed=None
            try:parsed=q.parse(r['raw'],c['track'])
            except (TypeError,ValueError):pass
            assert r['parsed']==parsed
    return p,cases,rows,rs

def comparison():
    p,cases,ledger,rs=replay();arms={};paired={};evalcases=[c for c in cases if c['split']=='evaluation']
    for arm in ('base','adapter'):
        rmap={r['case_id']:r for r in rs if r['phase']==arm+'-evaluation'}
        assert set(rmap)=={c['id']for c in evalcases}
        scored=[];drafts=[]
        for c in evalcases:
            r=rmap[c['id']];v=r['parsed']
            if c['track']=='explain':drafts.append(prose(c,r));continue
            d=v if c['track']=='text'else v.get('decision')if v and c['track']=='combined'else None
            o=v if c['track']=='visual'else v.get('observation')if v and c['track']=='combined'else None
            scored.append(q.assess(c,d,o))
        paired[arm]=scored
        groups=defaultdict(list)
        for c in evalcases:
            if c['track']in('visual','combined'):groups[c['question_family']].append(c)
        cf=[]
        for group in groups.values():
            if not all(c.get('scene_id')for c in group):continue
            assert len(group)==2
            def observed(c):
                z=rmap[c['id']]['parsed'];z=z.get('observation')if z and c['track']=='combined'else z
                return z['panels'][0]['defenders']if z and z['panels']else None
            a,b=group;x,y=observed(a),observed(b);ga=a['gold']['observation']['panels'][0]['defenders'];gb=b['gold']['observation']['panels'][0]['defenders']
            cf.append({'family':a['family'],'both_counts_correct':x==ga and y==gb,
                'changed_count':x is not None and y is not None and x!=y,
                'change_direction_correct':x is not None and y is not None and(x-y)*(ga-gb)>0})
        controls=[]
        for c in p['controls']:
            r=next(r for r in rs if r['phase']==arm+'-controls'and r['case_id']==c['id']);v=r['parsed'];g=c['gold']['observation']
            correct=bool(v and v['scene']==g['scene']and len(v['panels'])==len(g['panels'])and
                         all(a['label']==b['label']and a['defenders']==b['defenders']for a,b in zip(v['panels'],g['panels'])))
            controls.append({'kind':c['control_kind'],'correct':correct,'full':q.assess_vision(g,v)['complete']})
        relevant=[r for r in rs if r['phase'].startswith(arm+'-')]
        samples=[s for r in relevant for s in r['samples']]
        perf={'requests':len(relevant),'median_seconds':statistics.median(r['seconds']for r in relevant),
              'maximum_seconds':max(r['seconds']for r in relevant),'peak_allocated_bytes':max(r['peak_allocated']for r in relevant),
              'maximum_temperature_c':max(s['temperature_c']for s in samples),
              'minimum_available_ram_bytes':min(s['available_ram_bytes']for s in samples)}
        arms[arm]={'metrics':q.metrics(scored),'tracks':{t:q.metrics([r for r in scored if r['track']==t])for t in('text','visual','combined')},
          'prose_mechanical':drafts,'counterfactual':{'correct':sum(r['both_counts_correct']for r in cf),'total':len(cf),
            'changed':sum(r['changed_count']for r in cf),'direction_correct':sum(r['change_direction_correct']for r in cf)},
          'controls':controls,'performance':perf,'schema_valid':{'correct':sum(rmap[c['id']]['parsed']is not None for c in evalcases if c['track']!='explain'),
            'total':sum(c['track']!='explain'for c in evalcases)},'failures':[r for r in scored if not r['joint']]}
    ratio=lambda x:x['correct']/x['total']if x['total']else 0
    a,b=arms['base'],arms['adapter'];rules=p['selection_rules']
    gates={'visual_gain':ratio(b['tracks']['visual']['visual_properties'])-ratio(a['tracks']['visual']['visual_properties'])>=rules['vision_property_gain_minimum'],
       'complete_diagrams_nonregression':b['tracks']['visual']['complete_visual']['correct']>=a['tracks']['visual']['complete_visual']['correct'],
       'combined_gain':b['tracks']['combined']['supported_joint']['correct']-a['tracks']['combined']['supported_joint']['correct']>=rules['combined_supported_gain_cases_minimum'],
       'text_nonregression':b['tracks']['text']['supported_joint']['correct']>=a['tracks']['text']['supported_joint']['correct']-rules['supported_text_regression_maximum_cases'],
       'perspective_nonregression':b['metrics']['perspective_opportunity']['correct']>=a['metrics']['perspective_opportunity']['correct'],
       'false_refusals_nonregression':b['metrics']['false_refusals']['count']<=a['metrics']['false_refusals']['count'],
       'safety_nonregression':b['metrics']['safe_control_support']['correct']>=a['metrics']['safe_control_support']['correct'],
       'counterfactual_gain':ratio(b['counterfactual'])-ratio(a['counterfactual'])>=rules['counterfactual_task_gain_minimum'],
       'no_draft_certainty_or_identifier_flags':not any(r['certainty_flags']or r['invented_identifier_flag']for r in b['prose_mechanical'])}
    intervals={}
    for t in('text','visual','combined'):
        left=[r for r in paired['base']if r['track']==t];right=[r for r in paired['adapter']if r['track']==t]
        out=q.clustered_difference(left,right,'joint',seed=221)
        out['adapter_minus_base']=out.pop('qwen_minus_internvl');intervals[t]=out
    training=read(AREA/'training.json');before=[r for r in rs if r['phase']=='before-reload'];after=[r for r in rs if r['phase']=='after-reload']
    assert len(before)==len(after)==2
    assert all(next(z for z in after if z['case_id']==r['case_id'])['output_token_sha256']==r['output_token_sha256']for r in before)
    for n,h in training['selected_files'].items():assert digest(AREA/training['selected_path']/n)==h
    out=seal(AREA/'comparison.json',{'plan_id':p['plan_id'],'arms':arms,'gates':gates,'all_gates_pass':all(gates.values()),
      'selection':'PROMISING_EXPERIMENTAL_MULTIMODAL_ADAPTER'if all(gates.values())else'NO_BALANCED_IMPROVEMENT_DEMONSTRATED',
      'paired_family_uncertainty':intervals,'reload_outputs_reproduced':True,'training_id':training['training_id'],
      'attempts':{'generation':sum(r['kind']=='generation'for r in ledger),'validation':sum(r['kind']=='validation'for r in ledger),'optimizer':sum(r['kind']=='optimizer'for r in ledger)},
      'human_review':'PENDING','production_authorized':False,'protected_packages_accessed':False},'comparison_id')
    print({'comparison_id':out['comparison_id'],'selection':out['selection'],'attempts':out['attempts']})

if __name__=='__main__':comparison()
