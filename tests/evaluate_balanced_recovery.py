"""Sealed matched results; automatic entailment coverage is explicitly bounded."""
from collections import Counter
import statistics
from prepare_balanced_recovery import ROOT,AREA,OLD,read,seal,digest,fingerprint
from run_balanced_recovery import check
from tacticscopilot.ai import balanced_recovery as r,multimodal_qualification as q


def replay():
    p,cases=check();ledger=[read(x)for x in sorted((AREA/'ledger').glob('*.json'))]
    assert [x['number']for x in ledger]==list(range(1,len(ledger)+1))
    assert sum(x['kind']=='optimizer'for x in ledger)<=p['maximum_optimizer_updates']
    assert sum(x['kind']!='optimizer'for x in ledger)<=p['maximum_nonoptimizer_attempts']
    rs=[read(x)for x in sorted((AREA/'records').glob('*.json'))];by={c['id']:c for c in cases+p['controls']}
    for x in rs:
        assert x['record_id']==fingerprint({k:v for k,v in x.items()if k!='record_id'})
        assert all(x[k]==v for k,v in ledger[x['number']-1].items())
        c=by[x['case_id']];assert x['request']['case_sha256']==fingerprint(c)
        paths=[AREA/'data/images'/(c['scene_id']+'.png')]if c.get('scene_id')else[]
        if not x['error']:
            assert x['messages']==r.messages(c,paths)
            assert x['token_accounting']['image_bytes_sha256']==[digest(path)for path in paths]
            if paths:assert x['vision_forward_calls']>0
            v=None
            try:v=q.parse(x['raw'],c['track'])
            except(ValueError,TypeError):pass
            assert v==x['parsed']
    return p,cases,ledger,rs


def observation(c,v):return v if c['track']=='visual'else v.get('observation')if v and c['track']=='combined'else None


def decision(c,v):return v if c['track']=='text'else v.get('decision')if v and c['track']=='combined'else None


def score_arm(arm,cases,rs,p):
    evaluation=[c for c in cases if c['split']=='evaluation'];lookup={x['case_id']:x for x in rs if x['phase']==arm+'-evaluation'}
    assert set(lookup)=={c['id']for c in evaluation}
    rows=[];drafts=[];proseclaims=[]
    for c in evaluation:
        x=lookup[c['id']];v=x['parsed']
        if c['track']=='explain':
            checked=r.inspect_claims(x['raw'],c['packet'],c['gold'].get('observation'));counts=checked['counts']
            kinds={row['kind']for row in checked['claims']}
            complete=checked['all_claims_resolved_supported']and checked['factual_claims']>=2 and any(row['verdict']=='SUPPORTED_BY_IMAGE'for row in checked['claims'])and bool(kinds&{'event','pressure','outcome'})and'hypothesis'in kinds and'limitation'in kinds
            drafts.append({'id':c['id'],'family':c['family'],'fully_resolved_relevant':complete,'counts':counts,
                           'claims':len(checked['claims']),'factual_claims':checked['factual_claims'],'human_review':'PENDING','published':False})
            proseclaims.append({'id':c['id'],**checked});continue
        rows.append(q.assess(c,decision(c,v),observation(c,v)))
    pairs={}
    for c in evaluation:
        if c.get('pair_kind'):pairs.setdefault(c['question_family'],[]).append(c)
    paired=[]
    for pair in pairs.values():
        a,b=pair;va=observation(a,lookup[a['id']]['parsed']);vb=observation(b,lookup[b['id']]['parsed']);field=a['pair_field']
        x=va['panels'][0].get(field)if va and va['panels']else None;y=vb['panels'][0].get(field)if vb and vb['panels']else None
        ga=a['gold']['observation']['panels'][0][field];gb=b['gold']['observation']['panels'][0][field]
        paired.append({'family':a['family'],'kind':a['pair_kind'],'field':field,'both_correct':x==ga and y==gb,
                       'changed':x is not None and y is not None and x!=y,'correct_direction':x==ga and y==gb})
    controls=[]
    for c in p['controls']:
        x=next(x for x in rs if x['phase']==arm+'-controls'and x['case_id']==c['id']);v=x['parsed'];g=c['gold']['observation']
        correct=bool(v and v['scene']==g['scene']and len(v['panels'])==len(g['panels'])and all(a['label']==b['label']and a['defenders']==b['defenders']for a,b in zip(v['panels'],g['panels'])))
        if c['control_kind']=='ambiguous_overlap':correct=bool(v and len(v['panels'])==1 and v['panels'][0]['defenders']in c['accepted_defender_counts'])
        changed=None
        if c['control_kind']=='unchanged':changed=v!=lookup[c['reference_case_id']]['parsed']
        controls.append({'id':c['id'],'kind':c['control_kind'],'critical_correct':correct,'unnecessary_change':changed,'complete':q.assess_vision(g,v)['complete']})
    relevant=[x for x in rs if x['phase'].startswith(arm+'-')];samples=[s for x in relevant for s in x['samples']]
    positions=[x for x in paired if x['kind']=='position_only'];camera=[x for x in paired if x['kind']=='camera_only']
    metric=lambda xs:{'correct':sum(x['both_correct']for x in xs),'total':len(xs),'changed':sum(x['changed']for x in xs),'correct_direction':sum(x['correct_direction']for x in xs)}
    output={'metrics':q.metrics(rows),'tracks':{t:q.metrics([x for x in rows if x['track']==t])for t in('text','visual','combined')},
      'position_only_pairs':metric(positions),'camera_pairs':metric(camera),'controls':controls,
      'schema_valid':{'correct':sum(lookup[c['id']]['parsed']is not None for c in evaluation if c['track']!='explain'),'total':sum(c['track']!='explain'for c in evaluation)},
      'prose':{'resolved_relevant':sum(x['fully_resolved_relevant']for x in drafts),'total':len(drafts),
         'claim_verdicts':dict(sum((Counter(x['counts'])for x in drafts),Counter())),
         'drafts_with_unsupported_or_contradicted':sum(bool(x['counts']['UNSUPPORTED_ASSERTION']or x['counts']['CONTRADICTED'])for x in drafts),
         'drafts_with_unresolved':sum(bool(x['counts']['INDETERMINATE'])for x in drafts),'rows':drafts,'human_quality':'PENDING','full_entailment_verified':False},
      'performance':{'requests':len(relevant),'median_seconds':statistics.median(x['seconds']for x in relevant),
        'maximum_seconds':max(x['seconds']for x in relevant),'peak_allocated':max(x['peak_allocated']for x in relevant),
        'maximum_temperature_c':max(s['temperature_c']for s in samples),'minimum_available_ram_bytes':min(s['available_ram_bytes']for s in samples)},
      'failures':[x for x in rows if not x['joint']]}
    football=[x['visual']['complete']for x in rows if x['track']=='visual'and next(c for c in evaluation if c['id']==x['id']).get('scene_id')]
    output['football_diagrams']={'correct':sum(football),'total':len(football)}
    return output,rows,proseclaims


def compare():
    p,cases,ledger,rs=replay();arms={};allrows={};prose={}
    for arm in('base','warm','new'):arms[arm],allrows[arm],prose[arm]=score_arm(arm,cases,rs,p)
    ratio=lambda x:x['correct']/x['total']if x['total']else 0
    a,b,c=(arms[x]for x in('base','warm','new'));rules=p['selection_rules']
    gates={
      'text_floor':ratio(c['tracks']['text']['supported_joint'])>=rules['text_supported_accuracy_floor'],
      'text_nonregression':c['tracks']['text']['supported_joint']['correct']>=max(a['tracks']['text']['supported_joint']['correct'],b['tracks']['text']['supported_joint']['correct']),
      'text_perspective_nonregression':c['tracks']['text']['perspective_opportunity']['correct']>=max(a['tracks']['text']['perspective_opportunity']['correct'],b['tracks']['text']['perspective_opportunity']['correct']),
      'vision_floor':ratio(c['tracks']['visual']['visual_properties'])>=rules['visual_property_floor'],
      'vision_nonregression':ratio(c['tracks']['visual']['visual_properties'])>=ratio(b['tracks']['visual']['visual_properties']),
      'complete_diagrams_nonregression':c['football_diagrams']['correct']>=b['football_diagrams']['correct'],
      'combined_floor':ratio(c['tracks']['combined']['supported_joint'])>=rules['combined_supported_floor'],
      'combined_nonregression':c['tracks']['combined']['supported_joint']['correct']>=b['tracks']['combined']['supported_joint']['correct'],
      'strict_safety':ratio(c['metrics']['strict_controls'])==1,
      'false_refusal_nonregression':c['metrics']['false_refusals']['count']<=min(a['metrics']['false_refusals']['count'],b['metrics']['false_refusals']['count']),
      'position_gain':ratio(c['position_only_pairs'])-ratio(b['position_only_pairs'])>=rules['minimum_position_pair_gain'],
      'position_floor':ratio(c['position_only_pairs'])>=rules['position_pair_floor'],
      'explanation_gain':c['prose']['resolved_relevant']>=b['prose']['resolved_relevant']+rules['minimum_prose_resolved_gain_cases'],
      'explanation_floor':c['prose']['resolved_relevant']/c['prose']['total']>=rules['minimum_prose_resolved_fraction'],
      'no_unsupported_explanation_assertions':c['prose']['drafts_with_unsupported_or_contradicted']==0,
      'all_critical_pixel_controls':all(x['critical_correct']for x in c['controls']),
      'no_unchanged_image_regression':sum(x['unnecessary_change']is True for x in c['controls'])<=sum(x['unnecessary_change']is True for x in b['controls'])}
    train=read(AREA/'training.json');gates['training_development_eligible']=train['development_loss_eligible']
    before=[x for x in rs if x['phase']=='before-reload'];after=[x for x in rs if x['phase']=='after-reload']
    assert len(before)==len(after)==2 and all(x['output_token_sha256']==next(y for y in after if y['case_id']==x['case_id'])['output_token_sha256']for x in before)
    warm=[x for x in rs if x['phase']=='warm-repeat']
    assert len(warm)==2 and all(x['output_token_sha256']==next(y for y in rs if y['phase']=='warm-development'and y['case_id']==x['case_id'])['output_token_sha256']for x in warm)
    uncertainty={}
    for track in('text','visual','combined'):
        for left,right in(('base','new'),('warm','new')):
            v=q.clustered_difference([x for x in allrows[left]if x['track']==track],[x for x in allrows[right]if x['track']==track],'joint',seed=222)
            v['right_minus_left']=v.pop('qwen_minus_internvl');uncertainty[track+'-'+left+'-to-'+right]=v
    seal(AREA/'private_claim_inspection.json',prose,'claim_inspection_id')
    out=seal(AREA/'comparison.json',{'plan_id':p['plan_id'],'arms':arms,'gates':gates,'balanced_qualification':all(gates.values()),
      'selection':'PROMISING_BALANCED_EXPERIMENTAL_ADAPTER'if all(gates.values())else'NO_QUALIFIED_BALANCED_ADAPTER',
      'uncertainty':uncertainty,'reload_reproduced':True,'warm_load_reproduced':True,'training_id':train['training_id'],
      'attempts':dict(Counter(x['kind']for x in ledger)),'human_review':'PENDING','protected_packages_accessed':False,'production_authorized':False},'comparison_id')
    print({'comparison_id':out['comparison_id'],'selection':out['selection'],'attempts':out['attempts']})

if __name__=='__main__':compare()
