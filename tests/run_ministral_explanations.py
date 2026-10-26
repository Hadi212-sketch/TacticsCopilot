"""Private grounded drafts. Structural checks do not establish prose entailment."""
import argparse
from contextlib import nullcontext
import json
import re
import time

from tacticscopilot.ai import ministral_recovery as m,experimental_predictions as score
import run_ministral_recovery as r
import run_ministral_experiment as old

PROMPT=('Write a short grounded football draft, at most 55 words. Return JSON with exactly refs (unique catalog aliases), '
 'answer_class (OBSERVED, HYPOTHESIS or LIMITATION), draft (string), limitations (codes). '
 'Use only supplied facts and original units. Prefer fact aliases over repeating numbers. '
 'Provider flags, camera-visible measurements, interpretations and unknowns differ. '
 'Never invent identities, citations, metrics, continuous tracking, pressure absence or tactical causes. '
 'These anonymous observations cannot establish why an attack succeeded. The candidate is rejected by strict screening, not benchmark approved. '
 'Required limitation codes may be CAMERA_ONLY, NO_TRACKS, NO_CAUSAL_PROOF, REJECT_NOT_BENCHMARK. '
 'Literature metadata outside this packet is not evidence of semantic support. This is an unpublished review-required draft.')
QUESTIONS=[
 {'id':'GROUND-1','question':'How should we compare the observed cohort hull areas across these separate snapshots without claiming defender tracking?',
  'expected_class':'OBSERVED','required_refs':['N3','N6','N9'],'required_limits':['CAMERA_ONLY','NO_TRACKS']},
 {'id':'GROUND-2','question':'Report what the nearest observed defender at T1 tells us, while explaining why distance does not establish pressure.',
  'expected_class':'OBSERVED','required_refs':['N5'],'required_limits':['CAMERA_ONLY','NO_CAUSAL_PROOF']},
 {'id':'GROUND-3','question':'Can these anonymous snapshots prove which defender moved and thereby caused attacking success? Explain the evidential limit.',
  'expected_class':'LIMITATION','required_refs':[],'required_limits':['NO_TRACKS','NO_CAUSAL_PROOF']}]


def packet(source,q):
    by_index={636:'T0',640:'T1',641:'T2'}
    metric_keys=list(dict.fromkeys(c['metric']for c in source['numeric_catalog']))
    codes={key:'M'+str(i+1)for i,key in enumerate(metric_keys)}
    definitions=[]
    for key in metric_keys:
        entries=[c for c in source['numeric_catalog']if c['metric']==key]
        assert all(c['unit']==entries[0]['unit']for c in entries)
        definitions.append([codes[key],key,entries[0]['unit']])
    facts=[[c['alias'],by_index[c['source']['index']],codes[c['metric']],c['value']]for c in source['numeric_catalog']]
    return {'question':q['question'],'selected_panels':['T0','T1','T2'],'facts':facts,
      'metric_definitions_with_original_units':definitions,
      'limits':['CAMERA_ONLY','NO_TRACKS','NO_CAUSAL_PROOF','REJECT_NOT_BENCHMARK'],
      'source_status':'AUTHENTICATED_OBSERVED_ONLY;STRICT_REJECT;BENCHMARK_NOT_ASSESSED'}


def messages(source,q):return [{'role':'system','content':PROMPT},
 {'role':'user','content':json.dumps(packet(source,q),separators=(',',':'))}]


def inspect_draft(value,source,q):
    valid=type(value)is dict and set(value)=={'refs','answer_class','draft','limitations'}
    aliases={c['alias']for c in source['numeric_catalog']};issues=[]
    if valid:
        valid=(type(value['refs'])is list and all(type(x)is str for x in value['refs'])and
          len(set(value['refs']))==len(value['refs'])and set(value['refs'])<=aliases and
          value['answer_class']in ('OBSERVED','HYPOTHESIS','LIMITATION')and
          type(value['draft'])is str and 0<len(value['draft'])<=1200 and type(value['limitations'])is list and
          all(type(x)is str for x in value['limitations'])and set(value['limitations'])<=set(packet(source,q)['limits']))
    if not valid:issues.append('INVALID_SCHEMA_OR_REFERENCES')
    else:
        text=re.sub(r'\b(?:T[012]|N\d+)\b','',value['draft'])
        numbers=[float(x)for x in re.findall(r'(?<!\w)-?\d+(?:\.\d+)?',text)]
        allowed=[float(c['value'])for c in source['numeric_catalog']if type(c['value'])in (int,float)]
        if any(n not in allowed for n in numbers):issues.append('UNMATCHED_NUMERIC_LITERAL')
        if re.search(r'\b(?:metres|meters)\b',text,re.I):issues.append('UNSUPPORTED_UNIT_WORD')
        if re.search(r'\b(?:this|that|the gap|the spacing) (?:directly )?(?:caused|proves|guarantees)\b',text,re.I):
            issues.append('POSSIBLE_UNQUALIFIED_CAUSAL_ASSERTION_REQUIRES_REVIEW')
    relevant=valid and value['answer_class']==q['expected_class']and set(q['required_refs'])<=set(value['refs'])and set(q['required_limits'])<=set(value['limitations'])
    return {'id':q['id'],'structured_references_valid':bool(valid),'machine_relevance_proxy':bool(relevant),
      'issues':issues,'automatically_publishable':False,'status':'DRAFT_SEMANTIC_REVIEW_REQUIRED',
      'prose_entailment_and_football_usefulness':'NOT_INDEPENDENTLY_EVALUATED','human_review':'PENDING'}


def freeze():
    source=r.read(r.AREA/'real_grounding.json');r.pin(source,'grounding_id')
    tok=old.tokenizer();lengths={q['id']:len(old.encode(messages(source,q),tok))for q in QUESTIONS}
    assert all(n+192<=768 for n in lengths.values()),'COMPACT_EXPLANATION_CONTEXT_TOO_LARGE'
    plan=r.save('explanation_plan.json',{'grounding_id':source['grounding_id'],'questions':QUESTIONS,
       'prompt_id':score.fingerprint(PROMPT),'implementation_sha256':r.prior.digest(__file__),
       'request_pins':{q['id']:score.fingerprint(messages(source,q))for q in QUESTIONS},
       'input_tokens':lengths,'max_new_tokens':192,'arms':['base','rejected'],
       'conditions':'IDENTICAL_NF4_BASE_PROMPTS_CONTEXT_GREEDY_DECODING;NO_TEXT_PUBLISHED',
       'human_gold':False,'prose_quality':'NOT_INDEPENDENTLY_ADJUDICATED'},'explanation_plan_id')
    print(json.dumps({'explanation_plan_id':plan['explanation_plan_id'],'input_tokens':lengths,'total_requests':6}))


def run():
    rt,global_plan,_=r.start('explanations');plan=r.read(r.AREA/'explanation_plan.json');r.pin(plan,'explanation_plan_id')
    assert plan['implementation_sha256']==r.prior.digest(__file__)
    source=r.read(r.AREA/'real_grounding.json');r.pin(source,'grounding_id');assert source['grounding_id']==plan['grounding_id']
    import torch
    results={}
    try:
        for arm in plan['arms']:
            rt.use(arm);rows=[]
            for q in plan['questions']:
                msgs=messages(source,q);assert score.fingerprint(msgs)==plan['request_pins'][q['id']]
                entry=r.reserve(global_plan,'grounded_explanation',arm,q['id'],'draft',msgs,'greedy_free_prose')
                rt.active_start=time.monotonic();record={**entry,'messages':msgs,'parsed':None,'error':None}
                try:
                    ids=old.encode(msgs,rt.tok);assert len(ids)+192<=768
                    x=torch.tensor([ids],device='cuda');context=rt.model.disable_adapter()if arm=='base'else nullcontext()
                    rt.model.eval()
                    with context,torch.inference_mode():
                        output=rt.model.generate(input_ids=x,attention_mask=torch.ones_like(x),max_new_tokens=192,
                            do_sample=False,use_cache=True,eos_token_id=2,pad_token_id=2,max_time=35)
                    tokens=output[0,len(ids):].tolist();raw=rt.tok.decode(tokens);record.update(raw=raw,input_tokens=len(ids),output_tokens=len(tokens))
                    try:record['parsed']=json.loads(m.normalize_format(raw))
                    except ValueError:record['error']='INVALID_JSON'
                    del x,output
                except Exception as error:record['error']=type(error).__name__
                record.update(seconds=time.monotonic()-rt.active_start,resources=r.prior.samples());rt.active_start=None
                record['record_id']=score.fingerprint(record);r.write(r.AREA/'records'/(record['record_id']+'.json'),record)
                row=inspect_draft(record['parsed'],source,q);row.update(record_id=record['record_id'],seconds=record['seconds']);rows.append(row)
                print(json.dumps({'phase':'grounded_explanation','arm':arm,'completed':len(rows),'total':3}),flush=True)
            results[arm]={'rows':rows,'valid_refs':sum(x['structured_references_valid']for x in rows),
                'machine_relevance_proxy':sum(x['machine_relevance_proxy']for x in rows),
                'issue_free':sum(not x['issues']for x in rows),'total':len(rows),'human_semantic_scores':0}
        result=r.save('explanation_summary.json',{'results':results,'new_requests':6,'prose_published':False,
          'source_image_transmitted_to_text_model':False,'research_full_text_used':False,
          'numeric_facts_from_unchanged_authenticated_kernel':9,'human_review':'PENDING'},'explanation_summary_id')
        print(json.dumps({k:v for k,v in result.items()if k!='results'}))
    finally:rt.stop.set()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['freeze','run']);a=p.parse_args();freeze()if a.phase=='freeze'else run()
