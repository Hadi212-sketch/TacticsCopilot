"""Prepare real-case independent review and paired evaluation; never invent labels."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

from tacticscopilot.ai.evidence_contracts import canonical
from tacticscopilot.mcp_tools import REVISION
from .workflow import ROOT, WorkflowError, require

VERSION='paired-football-evaluation-v1'
ELIGIBILITY=('ELIGIBLE','INELIGIBLE','UNRESOLVED')
MECHANISMS=('PRESSURE_LIMITED','CENTRAL_GAP','WIDE_CHANNEL_EXPOSED',
            'OTHER_OR_MULTIPLE','NO_CLEAR_FAILURE','UNCERTAIN')
CHARACTERISTICS=('regain_supported','forward_progression_observed','terminal_supported',
                 'visible_pressure_observed','visible_spatial_gap_observed')
RUBRIC=('support','relevance','clarity','usefulness')


def digest(value): return sha256(canonical(value)).hexdigest()


def historical_inventory(root=ROOT):
    """Metadata references from an unchanged audited report, not new measurements."""
    report=Path(root)/'docs/spatial_methodology_review.md'
    rows=[]
    for line in report.read_text(encoding='utf8').splitlines():
        cells=[x.strip() for x in line.strip('|').split('|')]
        if len(cells)==5 and re.fullmatch(r'386\d{4}:[1-4]:[0-9a-f-]{36}',cells[0]):
            indices=[int(x) for x in cells[1].split('/')]
            require(len(indices)==3 and indices==sorted(set(indices)),'HISTORICAL_INDEX_MISMATCH')
            rows.append(dict(candidate_id=cells[0],match_id=int(cells[0].split(':')[0]),indices=indices,
                strict=cells[2],hypothetical_panel_local=cells[3],benchmark='NOT_ASSESSED'))
    require(len(rows)==29 and len({r['candidate_id'] for r in rows})==29,'HISTORICAL_POOL_MISMATCH')
    require(Counter(r['strict'] for r in rows)=={'PASS_SCREEN':4,'REJECT':24,'REVIEW':1},'STRICT_BASELINE_CHANGED')
    require(Counter(r['hypothetical_panel_local'] for r in rows)=={'PL_PASS':17,'PL_REJECT':1,'PL_REVIEW':11},'PANEL_LOCAL_BASELINE_CHANGED')
    return dict(version=VERSION,source_revision=REVISION,cases=rows,
        report_sha256=sha256(report.read_bytes()).hexdigest(),source='AUDITED_REPORT_NOT_FRESH_RETRIEVAL',
        pilot_exclusions='UNCHANGED_PREVIOUSLY_APPLIED',status='PENDING_INDEPENDENT_HUMAN_REVIEW',
        protocol='STRICT_V0_1_UNCHANGED',machine_eligible=4,target_30_met=False)


def observation_totals(case):
    """DATA holds observed rows; exclusions live in authenticated panel metadata."""
    from tacticscopilot.ai.case_evidence import AuthenticatedCase
    require(type(case) is AuthenticatedCase,'AUTHENTICATED_CASE_REQUIRED')
    records=[r['payload'] for r in case.bundle.records() if r['category']=='DATA']
    panels=case.bundle.authentication_metadata()['panels']
    require([r['source'] for r in records]==[p['source'] for p in panels],'PANEL_METADATA_SOURCE_MISMATCH')
    return dict(panels=len(records),observed_rows=sum(len(r['observed_source_rows']) for r in records),
                excluded_rows=sum(len(p['excluded_source_rows']) for p in panels))


def prepare_authenticated(directory,root=ROOT):
    """Explicit official-source I/O for the fixed pool; metadata only, no labels."""
    import requests_cache
    from tacticscopilot.mcp_tools import FootballTools
    from tacticscopilot.ai.case_evidence import authenticate_case
    from tacticscopilot.integration.football_evidence_adapter import TrustedFootballArtifacts
    area=Path(directory);area.mkdir(parents=True,exist_ok=False)
    requests_cache.install_cache(backend='memory',expire_after=1800)
    inv=historical_inventory(root);service=FootballTools();provider=TrustedFootballArtifacts(service)
    totals=Counter()
    try:
        for i,row in enumerate(inv['cases']):
            case=authenticate_case(provider,row['match_id'],candidate_id=row['candidate_id'],include_visual=False)
            data=case.summary()
            require(data['screening']['strict_status']==row['strict'],'STRICT_BASELINE_CHANGED')
            require([p['source']['index'] for p in data['panels']]==row['indices'],'SELECTED_SOURCE_INDICES_CHANGED')
            row.update(source_panels=[{k:deepcopy_json(p[k]) for k in ('panel','source','event_sha256','geometry_sha256')} for p in data['panels']],
                source_warnings=data['warnings'],records_sha256=data['records_sha256'],
                authentication_sha256=data['authentication_sha256'])
            totals.update(observation_totals(case))
            for claim in data['numeric_claims']:
                require(claim['availability']=='AVAILABLE' and claim['validation']['status']=='VERIFIED_DETERMINISTIC_FACT',
                        'FIXED_POOL_NUMERIC_BASELINE_CHANGED')
                totals['verified_metrics']+=1
            with (area/f'case-{i:02d}-metadata.json').open('x',encoding='utf8') as f:json.dump(row,f,indent=2)
            print(json.dumps(dict(authenticated_cases=i+1,total=29)),flush=True)
        require(dict(totals)=={'panels':87,'observed_rows':1197,'excluded_rows':20,'verified_metrics':261},'OBSERVED_BASELINE_CHANGED')
        inv.update(status='AUTHENTICATED_SOURCE_REVIEW_PENDING',source_checks=dict(totals),
            original_historical_inventory_sha256=digest(historical_inventory(root)),human_labels_created=0)
        for name,value in [('inventory.json',inv),('judgments.hamzzah.json',review_template(inv,'Hamzzah Kattan')),
                           ('judgments.hadi.json',review_template(inv,'Hadi Hleihel'))]:
            with (area/name).open('x',encoding='utf8') as f:json.dump(value,f,indent=2)
        report=dict(status=inv['status'],cases=29,strict=dict(Counter(r['strict'] for r in inv['cases'])),
            source_checks=dict(totals),inventory_sha256=digest(inv),model_calls=0,human_labels_created=0,
            images_or_raw_records_saved=False,source_matches_retrieved=len({r['match_id'] for r in inv['cases']}))
        (area/'source-summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
        return report
    except Exception:
        with (area/'blocked.json').open('x',encoding='utf8') as f:json.dump(dict(status='SOURCE_REVIEW_PACK_BLOCKED',
            completed_cases=len(list(area.glob('case-*-metadata.json'))),no_automatic_retry=True),f)
        raise


def review_template(inventory,reviewer):
    require(type(reviewer) is str and re.fullmatch('[A-Za-z][A-Za-z _-]{1,70}',reviewer),'INVALID_REVIEWER')
    return dict(version=VERSION,reviewer=reviewer,inventory_sha256=digest(inventory),
        independent_personal_inspection=False,completed=False,
        cases=[dict(candidate_id=c['candidate_id'],eligibility='UNJUDGED',mechanism=None,
                    characteristics=dict.fromkeys(CHARACTERISTICS,'UNJUDGED'),justification='',reviewed_at=None,source_references=[])
               for c in inventory['cases']])


def validate_review(form,inventory):
    require(type(form) is dict and form.get('version')==VERSION
            and form.get('inventory_sha256')==digest(inventory),'REVIEW_BINDING_MISMATCH')
    require(type(form.get('reviewer')) is str and bool(form['reviewer'].strip()),'REVIEWER_REQUIRED')
    expected={c['candidate_id']:c for c in inventory['cases']}
    require(type(form.get('cases')) is list and len(form['cases'])==len(expected)
            and {r.get('candidate_id') for r in form['cases']}==set(expected),'REVIEW_CASE_SCOPE')
    for row in form['cases']:
        require(row['eligibility'] in (*ELIGIBILITY,'UNJUDGED'),'INVALID_ELIGIBILITY')
        require(row.get('mechanism') in (*MECHANISMS,None),'INVALID_MECHANISM')
        require((row['eligibility']=='ELIGIBLE')==(row['mechanism'] is not None),'MECHANISM_ELIGIBILITY_MISMATCH')
        require(row['eligibility']!='ELIGIBLE' or expected[row['candidate_id']]['strict']=='PASS_SCREEN','STRICT_FAILURE_CANNOT_BE_PROMOTED')
        require(set(row['characteristics'])==set(CHARACTERISTICS)
                and all(x in ('YES','NO','INSUFFICIENT','UNJUDGED') for x in row['characteristics'].values()),'INVALID_OBSERVATION_LABEL')
        if row['eligibility']!='UNJUDGED':
            require(type(row.get('justification')) is str and 0<len(row['justification'])<=1500
                    and type(row.get('reviewed_at')) is str and bool(row['reviewed_at']),'PERSONAL_REVIEW_RECEIPT_REQUIRED')
            if inventory.get('status')=='AUTHENTICATED_SOURCE_REVIEW_PENDING':
                allowed={(p['panel'],p['source']['event_uuid']) for p in expected[row['candidate_id']]['source_panels']}
                refs=row.get('source_references')
                require(type(refs) is list and bool(refs) and all(type(ref) is dict
                    and set(ref)=={'panel','event_uuid'} and (ref['panel'],ref['event_uuid']) in allowed for ref in refs),
                    'PERSONAL_SOURCE_REFERENCES_REQUIRED')
    if form.get('completed'):
        require(form.get('independent_personal_inspection') is True
                and all(r['eligibility']!='UNJUDGED' and 'UNJUDGED' not in r['characteristics'].values() for r in form['cases']),
                'INCOMPLETE_PERSONAL_REVIEW')
    return form


def kappa(left,right,labels):
    """Unweighted paired nominal kappa; missing labels never become uncertainty."""
    require(len(left)==len(right) and all(x in labels for x in (*left,*right)),'INVALID_KAPPA_PAIRS')
    n=len(left); matrix={a:{b:0 for b in labels} for a in labels}
    for a,b in zip(left,right): matrix[a][b]+=1
    if not n: return dict(n=0,kappa=None,reason='NO_PAIRED_LABELS',matrix=matrix,raw_agreement=None)
    po=sum(a==b for a,b in zip(left,right))/n
    l,r=Counter(left),Counter(right); pe=sum(l[x]*r[x] for x in labels)/(n*n)
    return dict(n=n,kappa=(po-pe)/(1-pe) if pe!=1 else None,
                reason=None if pe!=1 else 'EXPECTED_AGREEMENT_ONE',matrix=matrix,raw_agreement=po,
                left_frequencies=dict(l),right_frequencies=dict(r))


def agreement(inventory,left,right):
    validate_review(left,inventory);validate_review(right,inventory)
    require(left['reviewer']!=right['reviewer'],'DISTINCT_REVIEWERS_REQUIRED')
    require(left.get('completed') is True and right.get('completed') is True,'INDEPENDENT_REVIEWS_PENDING')
    a={r['candidate_id']:r for r in left['cases']}; b={r['candidate_id']:r for r in right['cases']}
    ids=sorted(a)
    jointly=[i for i in ids if a[i]['eligibility']==b[i]['eligibility']=='ELIGIBLE']
    return dict(eligibility=kappa([a[i]['eligibility'] for i in ids],[b[i]['eligibility'] for i in ids],ELIGIBILITY),
        mechanism=kappa([a[i]['mechanism'] for i in jointly],[b[i]['mechanism'] for i in jointly],MECHANISMS),
        mechanism_scope='BOTH_INDEPENDENTLY_ELIGIBLE_ONLY',reference_status='HUMAN_JUDGMENTS_NOT_OBJECTIVE_TRUTH')


def freeze(inventory,left,right,adjudication,configuration):
    """Caller-trusted real human declarations required; no automatic adjudication."""
    stats=agreement(inventory,left,right)
    require(inventory.get('status')=='AUTHENTICATED_SOURCE_REVIEW_PENDING'
            and inventory.get('source_checks')=={'panels':87,'observed_rows':1197,'excluded_rows':20,'verified_metrics':261},
            'AUTHENTICATED_REVIEW_INVENTORY_REQUIRED')
    require(adjudication.get('inventory_sha256')==digest(inventory)
            and adjudication.get('approved_by')==sorted([left['reviewer'],right['reviewer']])
            and adjudication.get('methodology')=='STRICT_V0_1_UNCHANGED','PAIR_APPROVAL_PENDING')
    selected=adjudication.get('cases')
    require(type(selected) is list and bool(selected) and len({c['candidate_id'] for c in selected})==len(selected),'INVALID_FINAL_CASES')
    known={c['candidate_id']:c for c in inventory['cases']}
    frozen_cases=[]
    for case in selected:
        require(set(case)=={'candidate_id','mechanism','question'}
                and case.get('candidate_id') in known and known[case['candidate_id']]['strict']=='PASS_SCREEN'
                and case.get('mechanism') in MECHANISMS and type(case.get('question')) is str
                and 1<=len(case['question'])<=1000,'UNAPPROVED_BENCHMARK_CASE')
        original=known[case['candidate_id']]
        frozen_cases.append({**deepcopy_json(case),**{k:deepcopy_json(original[k])
            for k in ('source_panels','records_sha256','authentication_sha256')}})
    require(type(configuration) is dict and set(configuration)=={'model','prompt','corpus','host'}
            and all(type(x) is str and re.fullmatch('[0-9a-f]{64}',x) for x in configuration.values()),'FROZEN_CONFIGURATION_REQUIRED')
    content=dict(version=VERSION,status='FROZEN_CALLER_TRUSTED_HUMAN_APPROVAL',
        inventory_sha256=digest(inventory),reviews_sha256=[digest(left),digest(right)],
        adjudication_sha256=digest(adjudication),configuration=deepcopy_json(configuration),
        cases=frozen_cases,agreement=stats,reference_type='ADJUDICATED_HUMAN_JUDGMENT',target_30_met=len(selected)>=30)
    content['manifest_sha256']=digest(content)
    return content


def deepcopy_json(value): return json.loads(canonical(value))


def check_frozen(manifest,configuration):
    require(type(manifest) is dict and manifest.get('status')=='FROZEN_CALLER_TRUSTED_HUMAN_APPROVAL'
            and manifest.get('manifest_sha256')==digest({k:v for k,v in manifest.items() if k!='manifest_sha256'}),
            'FINAL_BENCHMARK_NOT_FROZEN')
    require(manifest['configuration']==configuration,'EVALUATION_CONFIGURATION_CHANGED')
    return manifest


def build_evaluation_configuration(corpus_root,model_identity=None):
    """Actual trusted file/index pins; model process later checks loaded identity."""
    from .local_ambiguity_routing_adapter import verified_manifest
    from .prototype_model import model_identity as expected_identity
    from tacticscopilot.ai.literature_evidence_adapter import TrustedLiteratureCorpus
    identity=expected_identity(verified_manifest(diagnostic_only=True))
    if model_identity is not None:require(model_identity==identity,'LOADED_MODEL_OR_PROMPT_CHANGED')
    search=TrustedLiteratureCorpus(corpus_root).search('defensive transition','BM25',1)
    files=['integration/'+name for name in ('workflow.py','prototype_model.py','agent_tools.py','benchmark.py')]
    files += ['selection.py','spatial.py','evidence_view.py','metrics.py','storyboard.py','mcp_tools.py','mcp_server.py','data/__init__.py']
    files += ['ai/'+name for name in ('claim_validation.py','evidence_contracts.py','case_evidence.py','evidence_binding.py',
              'tactical_geometry.py','tactical_event_context.py','literature_evidence_adapter.py','retrieval_index.py')]
    host={name:sha256((ROOT/'src/tacticscopilot'/name).read_bytes()).hexdigest() for name in files}
    return dict(model=identity['model_sha256'],prompt=identity['prompt_sha256'],
        corpus=digest(dict(index_id=search['index_id'],binding=search['corpus_binding_sha256'])),host=digest(host))


async def run_abc(workflow,manifest,configuration,output_root):
    """Matched explanation ablation, not autonomous tool-selection accuracy.

    Authenticate common facts/retrieval once. B and C receive identical text and
    system policy; only C receives the original PNG. No reference labels enter
    model requests. Failed arms remain failed, with no automatic retries.
    """
    import time
    from .workflow import draft_packet,FootballWorkflow
    check_frozen(manifest,configuration)
    require(type(workflow) is FootballWorkflow,'TRUSTED_LOCAL_WORKFLOW_REQUIRED')
    require(workflow.model is not None,'LOCAL_MODEL_REQUIRED_FOR_ABC')
    require(build_evaluation_configuration(workflow.corpus_root,workflow.model.identity)==configuration,
            'RUNTIME_CONFIGURATION_DOES_NOT_MATCH_FROZEN_EVALUATION')
    root=Path(output_root);root.mkdir(parents=True,exist_ok=False)
    rows=[]
    for index,case in enumerate(manifest['cases']):
        cid=case['candidate_id'];mid=int(cid.split(':')[0])
        prepared=time.monotonic()
        source=(await workflow.run(mid,cid,case['question'],'A')).safe()
        require(source['status']=='AVAILABLE_WITH_LIMITATIONS' and source['screening']['strict_status']=='PASS_SCREEN',
                'FROZEN_SOURCE_CASE_UNAVAILABLE_OR_CHANGED')
        require([{k:p[k] for k in ('panel','source','event_sha256','geometry_sha256')} for p in source['panels']]==case['source_panels']
            and source['authentication_reference']=={k:case[k] for k in ('records_sha256','authentication_sha256')},
            'FROZEN_EVIDENCE_REFERENCES_CHANGED')
        literature=workflow._literature(case['question'])
        require(literature['status'] in ('MATCH','NO_MATCH'),'AUTHENTICATED_CORPUS_REQUIRED_FOR_OFFICIAL_ABC')
        image=workflow._image(mid,cid)
        image_path=root/f'{index:03d}-local-storyboard.png'
        with image_path.open('xb') as f:f.write(image)
        data=dict(panels=source['panels'],warnings=source['source_warnings'],screening=source['screening'])
        packet=draft_packet(data,source['numeric_claims'],source['source_analysis'],literature,'B')
        require(packet==draft_packet(data,source['numeric_claims'],source['source_analysis'],literature,'C'),
                'PAIRED_TEXT_CONTEXT_CHANGED')
        prep_seconds=time.monotonic()-prepared
        for condition in ('ABC','BCA','CAB')[index%3]:
            began=time.monotonic()
            result=dict(status='AVAILABLE_WITH_LIMITATIONS',condition=condition,
                        numeric_claims=source['numeric_claims'],panels=source['panels'],
                        shared_preparation_seconds=prep_seconds,shared_packet_sha256=digest(packet),
                        strict_screen=source['screening']['strict_status'],human_review='PENDING',
                        benchmark_reference_type='ADJUDICATED_HUMAN_JUDGMENT',draft=None)
            try:
                if condition!='A' and not source['unsupported_certainty_veto']:
                    result['draft']=workflow.model.request('draft',case['question'],packet,
                                      str(image_path) if condition=='C' else None)
                elif condition!='A':
                    result['host_abstention']=True
                    result['model_success_credit']=False
                result['generation_seconds']=time.monotonic()-began
            except Exception:
                result.update(status='INCOMPLETE',error='LOCAL_DRAFT_UNAVAILABLE')
            row=dict(candidate_id=cid,condition=condition,result=result,human_rubric=dict.fromkeys(RUBRIC,None))
            with (root/f'{index:03d}-{condition}.json').open('x',encoding='utf8') as f:json.dump(row,f,indent=2,allow_nan=False)
            rows.append(dict(candidate_id=cid,condition=condition,status=result['status']))
    return dict(version=VERSION,manifest_sha256=manifest['manifest_sha256'],arms=rows,
        evaluation_scope='MATCHED_EXPLANATION_ABLATION',same_text_and_system_B_C=True,
        tool_retrieval_accuracy='SEPARATE_EVALUATION_REQUIRED',human_scores='PENDING',
        causal_vlm_benefit='NOT_ESTABLISHED')


def summarize_human_ratings(records,expected_ids):
    """Operator-supplied completed rubric judgments only; never a model judge."""
    require(type(records) is list and len(records)==len(expected_ids)
            and {r.get('review_id') for r in records}==set(expected_ids),'RUBRIC_SCOPE_MISMATCH')
    rows=[]
    for r in records:
        require(r.get('personally_reviewed') is True and type(r.get('reviewer')) is str
                and bool(r['reviewer'].strip()),'PERSONAL_RUBRIC_REVIEW_PENDING')
        scores=r.get('scores')
        require(type(scores) is dict and set(scores)==set(RUBRIC)
                and all(type(x) in (int,float) and 0<=x<=10 for x in scores.values()),'INVALID_HUMAN_RUBRIC_SCORE')
        rows.append(scores)
    return dict(n=len(rows),means={k:sum(r[k] for r in rows)/len(rows) if rows else None for k in RUBRIC},
                status='CALLER_SUPPLIED_HUMAN_JUDGMENTS',automated_judge=False)


def prepare_blind_review(output_root,reviewer):
    """Local-only masking of actual completed outputs. All judgments stay blank."""
    import random
    root=Path(output_root)
    summary=json.loads((root/'summary.json').read_text(encoding='utf8'))
    require(summary.get('evaluation_scope')=='MATCHED_EXPLANATION_ABLATION','ACTUAL_ABLATION_OUTPUTS_REQUIRED')
    require(type(reviewer) is str and re.fullmatch('[A-Za-z][A-Za-z_-]{1,60}',reviewer),'INVALID_REVIEWER')
    records=[]
    for path in sorted(root.glob('[0-9][0-9][0-9]-[ABC].json')):
        original=json.loads(path.read_text(encoding='utf8'))
        result=original['result']
        records.append(dict(candidate_id=original['candidate_id'],condition=original['condition'],
            original_file_sha256=sha256(path.read_bytes()).hexdigest(),
            observed_facts=result.get('numeric_claims',[]),draft=(result.get('draft') or {}).get('draft'),
            output_status=result['status']))
    require(len(records)==len(summary['arms']),'MISSING_ABLATION_OUTPUTS')
    random.Random(20261029).shuffle(records)
    mapping=[];review=[]
    for i,r in enumerate(records):
        rid=f'review-{i+1:03d}'
        mapping.append(dict(review_id=rid,**{k:r[k] for k in ('condition','candidate_id','original_file_sha256')}))
        review.append(dict(review_id=rid,candidate_id=r['candidate_id'],observed_facts=r['observed_facts'],
            draft=r['draft'],output_status=r['output_status'],reviewer=reviewer,personally_reviewed=False,
            scores=dict.fromkeys(RUBRIC,None),notes=''))
    mapping_path=root/'blind-condition-map.json'
    if mapping_path.exists():require(json.loads(mapping_path.read_text(encoding='utf8'))==mapping,'BLIND_OUTPUTS_CHANGED')
    else:
        with mapping_path.open('x',encoding='utf8') as f:json.dump(mapping,f,indent=2)
    with (root/('ratings.'+reviewer+'.json')).open('x',encoding='utf8') as f:json.dump(review,f,indent=2)
    return dict(records=len(review),human_scores_created=0,condition_labels_masked=True,
                caveat='Style may reveal a condition; masking does not establish perfect blinding.')


def prepare(directory,root=ROOT):
    area=Path(directory);area.mkdir(parents=True,exist_ok=False)
    inv=historical_inventory(root)
    for name,value in [('inventory.json',inv),('judgments.hamzzah.json',review_template(inv,'Hamzzah Kattan')),
                       ('judgments.hadi.json',review_template(inv,'Hadi Hleihel'))]:
        with (area/name).open('x',encoding='utf8') as f:json.dump(value,f,indent=2)
    return dict(status=inv['status'],cases=29,machine_eligible=4,human_labels_created=0)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    modes=p.add_mutually_exclusive_group(required=True)
    modes.add_argument('--prepare',type=Path);modes.add_argument('--agreement',type=Path);modes.add_argument('--freeze',type=Path)
    modes.add_argument('--prepare-authenticated',type=Path)
    modes.add_argument('--write-configuration',type=Path)
    p.add_argument('--corpus-root',type=Path)
    p.add_argument('--adjudication',type=Path);p.add_argument('--configuration',type=Path);p.add_argument('--output',type=Path)
    a=p.parse_args()
    if a.prepare:print(json.dumps(prepare(a.prepare)))
    elif a.prepare_authenticated:print(json.dumps(prepare_authenticated(a.prepare_authenticated)))
    elif a.write_configuration:
        if not a.corpus_root:p.error('Configuration requires the verified corpus root')
        config=build_evaluation_configuration(a.corpus_root)
        with a.write_configuration.open('x',encoding='utf8') as f:json.dump(config,f,indent=2)
        print(json.dumps(dict(status='PROSPECTIVE_CONFIGURATION_ONLY_NOT_BENCHMARK_APPROVAL',**config)))
    else:
        area=a.agreement or a.freeze
        read=lambda n:json.loads((area/n).read_text(encoding='utf8'))
        inv,left,right=map(read,('inventory.json','judgments.hamzzah.json','judgments.hadi.json'))
        if a.agreement:print(json.dumps(agreement(inv,left,right)))
        else:
            if not all((a.adjudication,a.configuration,a.output)):p.error('Freeze requires adjudication, configuration and a new output file')
            result=freeze(inv,left,right,json.loads(a.adjudication.read_text(encoding='utf8')),
                          json.loads(a.configuration.read_text(encoding='utf8')))
            with a.output.open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
            print(json.dumps(dict(status=result['status'],cases=len(result['cases']),manifest_sha256=result['manifest_sha256'])))
