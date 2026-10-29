"""Explicit pinned-source prototype smoke. Stdout is metadata only."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import uuid

import anyio
from tacticscopilot.integration.workflow import FootballWorkflow, ROOT, draft_packet
from tacticscopilot.integration.prototype_model import LocalModelProcess

MID=3869117
CID='3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674'
QUESTION='What do the camera-observed defending-cohort measurements show in T0, T1 and T2, and what remains uncertain?'


async def run(area,model=None,corpus_root=None,assisted=False):
    area.mkdir(parents=True,exist_ok=False)
    workflow=FootballWorkflow(model=model,private_root=area,corpus_root=corpus_root)
    original=json.loads((ROOT/'corpus/local_joint_integration_audit.json').read_text(encoding='utf8'))
    expected=original['panels']
    results=[]
    try:
        for arm in ('A','B','C') if model else ('A',):
            output=await (workflow.run_assisted if assisted else workflow.run)(MID,CID,QUESTION,arm)
            s=output.safe()
            with (area/(arm+'.json')).open('x',encoding='utf8') as f:json.dump(s,f,indent=2)
            if output.png:
                with (area/(arm+'.png')).open('xb') as f:f.write(output.png)
            exact=s['status']=='AVAILABLE_WITH_LIMITATIONS'
            if s['panels']:
                assert [p['source']['index'] for p in s['panels']]==[636,640,641]
                assert s['screening']['strict_status']=='REJECT' and s['benchmark']=='NOT_ASSESSED'
            if s['numeric_claims']:
                for claim in s['numeric_claims']:
                    panel=next(p for p in expected if p['source']['event_uuid']==claim['source']['event_uuid'])
                    old=panel['metrics'][claim['metric_key']]
                    assert (claim['value'],claim['unit'],claim['availability'])==(old['value'],old['unit'],old['status'])
                    assert claim['availability']!='AVAILABLE' or claim['validation']['status']=='VERIFIED_DETERMINISTIC_FACT'
            if output.png:
                assert sha256(output.png).hexdigest()==original['storyboard']['png_sha256']
            results.append(dict(condition=arm,status=s['status'],error=s['error'],
                actual_model_calls=s['model_calls'],tool_calls=len(s['trace']),
                numeric_checks=len(s['numeric_claims']),historical_numeric_identity_preserved=True if s['numeric_claims'] else None,
                numeric_comparison_status='MATCH' if s['numeric_claims'] else 'NOT_REACHED',
                source_panels=[p['source']['event_uuid'] for p in s['panels']],
                local_image=bool(output.png),local_image_sha256=s['image']['sha256'],
                literature_status=s['literature']['status'],human_review='PENDING',
                model_quality=s['model_quality'],seconds=s['seconds']))
        report=dict(status='ENGINEERING_SMOKE_COMPLETE' if all(x['status']=='AVAILABLE_WITH_LIMITATIONS' for x in results) else 'PARTIAL_WITH_EXPLICIT_FAILURES',
                    case_id=CID,results=results,official_benchmark='NOT_EXECUTED_HUMAN_APPROVAL_PENDING',
                    human_scores_created=0,external_ai_calls=0,source_or_images_printed=False)
        (area/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
        print(json.dumps(report))
        return report
    finally:
        if model:model.close()


async def matched_draft_pilot(area,model,corpus_root):
    """Explicit one-case generation diagnostic, never a planner fallback or benchmark."""
    if model is None:raise ValueError('EXPLICIT_LOCAL_RESEARCH_MODEL_REQUIRED')
    area.mkdir(parents=True,exist_ok=False)
    workflow=FootballWorkflow(model=model,private_root=area,corpus_root=corpus_root)
    try:
        source=(await workflow.run(MID,CID,QUESTION,'A')).safe()
        assert source['status']=='AVAILABLE_WITH_LIMITATIONS'
        assert source['screening']['strict_status']=='REJECT' and source['benchmark']=='NOT_ASSESSED'
        literature=workflow._literature(QUESTION)
        assert literature['status'] in ('MATCH','NO_MATCH')
        image=workflow._image(MID,CID)
        original=json.loads((ROOT/'corpus/local_joint_integration_audit.json').read_text(encoding='utf8'))
        assert sha256(image).hexdigest()==original['storyboard']['png_sha256']
        path=area/'local-storyboard.png';path.write_bytes(image)
        data=dict(panels=source['panels'],warnings=source['source_warnings'],screening=source['screening'])
        packet=draft_packet(data,source['numeric_claims'],source['source_analysis'],literature,'B')
        assert packet==draft_packet(data,source['numeric_claims'],source['source_analysis'],literature,'C')
        rows=[]
        for arm in ('B','C'):
            try:
                result=model.request('draft',QUESTION,packet,str(path) if arm=='C' else None)
                assert type(result.get('draft')) is str and bool(result['draft'].strip())
                with (area/(arm+'-private-draft.json')).open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
                rows.append(dict(condition=arm,generation='RETURNED_UNTRUSTED_DRAFT',image_input=arm=='C',human_review='PENDING'))
            except (ValueError,KeyError,TypeError,AssertionError):
                rows.append(dict(condition=arm,generation='LOCAL_DRAFT_UNAVAILABLE',image_input=arm=='C',human_review='PENDING'))
        report=dict(status='GENERATION_DIAGNOSTIC_ONLY',conditions=rows,source_case=CID,
            autonomous_planner_executed=False,autonomous_success_credit=False,
            numeric_claims=len(source['numeric_claims']),literature_status=literature['status'],
            authenticated_citations=len(literature['citations']),identical_B_C_text=True,
            png_sha256=sha256(image).hexdigest(),strict_screen='REJECT',benchmark='NOT_ASSESSED',
            semantic_faithfulness='NOT_EVALUATED',official_scores='PENDING',external_ai_calls=0)
        (area/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
        print(json.dumps(report));return report
    finally:model.close()


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--live',action='store_true',required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--research-model',action='store_true')
    p.add_argument('--assisted',action='store_true',help='Evidence-first model-routed product workflow; not autonomous-planner success.')
    p.add_argument('--matched-draft-pilot',action='store_true',help='One-case generation diagnostic; no autonomous-agent or benchmark success credit.')
    p.add_argument('--model-python',type=Path)
    p.add_argument('--foundation',type=Path)
    p.add_argument('--adapter',type=Path)
    p.add_argument('--corpus-root',type=Path)
    a=p.parse_args();model=None
    if a.research_model:
        if not all((a.model_python,a.foundation,a.adapter)):p.error('Explicit model paths required')
        model=LocalModelProcess(a.model_python,a.foundation,a.adapter,a.output.parent/('worker-'+uuid.uuid4().hex))
    if a.matched_draft_pilot and model is None:p.error('Matched draft pilot requires explicit research model')
    if a.matched_draft_pilot:anyio.run(matched_draft_pilot,a.output,model,a.corpus_root)
    else:anyio.run(run,a.output,model,a.corpus_root,a.assisted)
