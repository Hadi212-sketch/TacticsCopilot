"""Historical preservation and explicitly secondary source-valid diagnostics."""
from collections import Counter
import re,subprocess,json
from prepare_football_specialization import ROOT,AREA,BASELINE,BRANCH,read,seal,digest,fingerprint
from evaluate_football_specialization import replay
from tacticscopilot.ai import multimodal_qualification as q

def preserve():
    before=read(AREA/'before.json');assert all(digest(ROOT/n)==h for n,h in before['tracked'].items())
    count=skipped=0
    for name,h in before['private'].items():
        if any(s in name.lower()for s in('sealed','blind','hamzzah','independent_eval','evaluation_package')):skipped+=1;continue
        assert digest(ROOT/'.local_corpus'/name)==h,'HISTORICAL_PRIVATE_CHANGED';count+=1
    for key,args in [('local_heads',['git','for-each-ref','--format=%(refname) %(objectname)','refs/heads']),
                     ('remote_heads',['git','ls-remote','--heads','origin'])]:
        now=subprocess.check_output(args,cwd=ROOT,text=True).splitlines()
        assert all(row in now for row in before[key].splitlines()if BRANCH not in row)
    from tacticscopilot.ai.retrieval_index import verify_corpus
    chunks,binding=verify_corpus(ROOT)
    assert len(chunks)==87 and len(binding['sources'])==4
    assert sum(s['counts']['quarantined_research_paragraphs']for s in binding['sources'])==80
    result=seal(AREA/'preservation.json',{'baseline':BASELINE,'historical_tracked_files':len(before['tracked']),
       'private_files_rehashed':count,'protected_name_entries_not_opened':skipped,'historical_branch_heads_unchanged':True,
       'original_geometry_metrics_storyboard_and_five_mcp_contracts':'UNCHANGED','historical_weights_adapters_and_scores':'UNCHANGED',
       'literature_editions':4,'chunks':87,'omissions':80,'original_restricted_pilot_screen':'REJECT','benchmark':'NOT_ASSESSED',
       'human_reviews':'PENDING','external_restricted_ai_transfer':'NOT_AUTHORIZED','protected_packages_accessed':False},'preservation_id')
    print({'preservation_id':result['preservation_id'],'private_files_rehashed':count})

def diagnose():
    p,cases,ledger,rs=replay();primary=read(AREA/'comparison.json');quarantine=read(AREA/'source_support_quarantine.json')
    excluded=set(quarantine['diagnostic_source_valid_evaluation_excluded_ids']);scores={};rows={}
    for arm in('base','adapter'):
        full=[]
        for c in cases:
            if c['split']!='evaluation'or c['track']=='explain':continue
            r=next(r for r in rs if r['phase']==arm+'-evaluation'and r['case_id']==c['id']);v=r['parsed']
            d=v if c['track']=='text'else v.get('decision')if v and c['track']=='combined'else None
            o=v if c['track']=='visual'else v.get('observation')if v and c['track']=='combined'else None
            full.append(q.assess(c,d,o))
        assert q.metrics(full)==primary['arms'][arm]['metrics']
        rows[arm]={r['id']:r for r in full}
        valid=[r for r in full if r['id']not in excluded]
        scores[arm]={'all':q.metrics(valid),'tracks':{t:q.metrics([r for r in valid if r['track']==t])for t in('text','visual','combined')}}
    paired={}
    for key in('joint','task_correct','support_correct','focus_correct','critical_visual_correct'):
        counts=Counter()
        for cid,a in rows['base'].items():
            b=rows['adapter'][cid]
            if key not in a:continue
            counts['both_correct'if a[key]and b[key]else'base_only'if a[key]else'adapter_only'if b[key]else'both_wrong']+=1
        paired[key]=dict(counts)
    # Flags, not an entailment certificate. No flagged or unflagged draft is published.
    prose_flags={}
    for arm in('base','adapter'):
        flags=[]
        for c in cases:
            if c['split']!='evaluation'or c['track']!='explain':continue
            r=next(r for r in rs if r['phase']==arm+'-evaluation'and r['case_id']==c['id']);text=r['raw']or''
            cleaned=re.sub(r'\bT[012]\b','',text)
            allowed={str(x['defenders'])for x in c['gold']['observation']['panels']}
            for e in c['packet']['events']:
                for point in(e.get('endpoints')or{}).values():
                    if isinstance(point,list):allowed.update(map(str,point))
            numeric=[n for n in re.findall(r'\b\d+(?:\.\d+)?\b',cleaned)if n not in allowed]
            flags.append({'id':c['id'],'unsupported_numeric_token_count':len(numeric),
               'physical_unit_mention':bool(re.search(r'\bmetres?|meters?|km/h|m/s\b',text,re.I)),
               'full_semantic_entailment':'NOT_HUMAN_ADJUDICATED','published':False})
        prose_flags[arm]=flags
    result=seal(AREA/'diagnostics.json',{'primary_comparison_id':primary['comparison_id'],
      'source_valid_subset':'SECONDARY_DIAGNOSTIC_ONLY;NOT_A_REPLACEMENT_FROZEN_BENCHMARK',
      'excluded_ids':sorted(excluded),'exclusion_preregistered_before_optimizer':True,'source_valid_scores':scores,
      'paired_case_outcomes':paired,'prose_numeric_diagnostics':prose_flags,'primary_scores_changed':False,
      'gold_or_model_choices_corrected':False,'new_model_executions':0,'human_review':'PENDING'},'diagnostic_id')
    print({'diagnostic_id':result['diagnostic_id'],'excluded_known_invalid_targets':len(excluded)})

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['preserve','diagnose']);a=p.parse_args()
    {'preserve':preserve,'diagnose':diagnose}[a.phase]()
