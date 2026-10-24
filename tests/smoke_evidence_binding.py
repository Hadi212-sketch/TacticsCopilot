"""Phase A source checks. No model inference, hidden adapters or labels."""
from pathlib import Path
import json,warnings
from urllib.parse import urlsplit
from unittest.mock import patch
import requests
from statsbombpy.api_client import NoAuthWarning
from tacticscopilot.ai import evidence_binding as b
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.local_llm_context import file_hash
from tacticscopilot.ai.recovery_runtime import RecoveryRuntime
from tacticscopilot.ai.retrieval_index import verify_corpus
from tacticscopilot.ai.tactical_event_context import authenticate_tactical_case
from tacticscopilot.integration.football_evidence_adapter import TrustedFootballArtifacts

ROOT=Path(__file__).resolve().parents[1];AREA='evidence_binding_repair/'


def run():
    store=LocalCorpusStore(ROOT);send=requests.adapters.HTTPAdapter.send;gets=[]
    def official(adapter,request,**kwargs):
        u=urlsplit(request.url)
        assert request.method=='GET' and request.body is None and u.scheme=='https' and u.hostname=='raw.githubusercontent.com' and u.path.startswith('/statsbomb/open-data/')
        gets.append(u.path);return send(adapter,request,**kwargs)
    with patch.object(RecoveryRuntime,'__enter__',side_effect=AssertionError('PHASE_A_NO_MODEL')),patch('requests.adapters.HTTPAdapter.send',official),warnings.catch_warnings():
        warnings.filterwarnings('ignore',category=NoAuthWarning);case=authenticate_tactical_case(TrustedFootballArtifacts())
    assert case.case_id=='0f31699bf10d9155efd9657dc16e04a10575afbdce7dac7958ad28ce315e5293'
    image=case.image.metadata()['image_sha256'];assert image=='b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7'
    summary=case.summary();checks=[]
    for panels in [('T0',),('T1',),('T2',),('T0','T1'),('T1','T2'),b.PANELS]:
        spec=b.BindingSpec(panels,'recorded_outcome');q='Compare observed cohort geometry at '+' and '.join(panels)+'.'
        result=b.render_bound(case,q,'shape',spec)
        expected=[p['event_uuid'] for p in summary['panels'] if p['panel'] in panels]
        assert result['analysis']['event_uuids']==expected
        facts=[x for row in result['claim_evidence'] for x in row['evidence'] if x['class']=='VERIFIED_DETERMINISTIC_MEASUREMENT']
        assert len(facts)==2*len(panels) and all(x['source']['event_uuid'] in expected and x['original_kernel_status']=='VERIFIED_DETERMINISTIC_FACT' for x in facts)
        store.write_json(AREA+'host_answers/'+config_hash(result)+'.json',result)
        checks.append({'panels':list(panels),'event_uuids':expected,'numeric_occurrences':len(facts),'answer_sha256':config_hash(result)})
    result=b.render_bound(case,'Report recorded outcomes at T0 and T1.','result',b.BindingSpec(('T0','T1'),'recorded_outcome'))
    assert all(x['class']=='SOURCE_RECORD_PROJECTION' and set(x['fields'])=={'action','outcome'} for row in result['claim_evidence'] for x in row['evidence'])
    for c in summary['original_numeric_claims']:assert c['validation']['status']=='VERIFIED_DETERMINISTIC_FACT'
    chunks,binding=verify_corpus(ROOT);assert len(chunks)==87 and len(binding['sources'])==4
    assert sum(x['counts']['quarantined_research_paragraphs'] for x in binding['sources'])==80
    before=json.loads(store.path(AREA+'before.json').read_text(encoding='utf-8'));assert all(file_hash(store.path(p))==h for p,h in before.items())
    report={'version':'evidence-binding-phase-a-v1','status':'PASS_ENGINEERING_SOURCE_CHECKS','case_id':case.case_id,'image_sha256':image,
            'original_numeric_claims':9,'subset_checks':checks,'claim_mapping':'RESULT_ANNOTATIONS_ONLY; SHAPE_COUNT_AND_HULL_PER_EVENT',
            'source_chunk_counts':{x['source_id']:x['counts']['chunks'] for x in binding['sources']},'omissions':80,
            'known_private_files_preserved':len(before),'official_football_GETs':len(gets),'new_inference_calls':0,
            'hidden_challenge_accessed':False,'module_sha256':file_hash(ROOT/'src/tacticscopilot/ai/evidence_binding.py'),
            'human_reviews_completed':0,'strict_screen':'REJECT','benchmark':'NOT_ASSESSED','external_ai_transmission':'NOT_AUTHORIZED'}
    report['verification_id']=config_hash(report);store.write_json(AREA+'phase_a_source/'+report['verification_id']+'.json',report)
    (ROOT/'corpus/evidence_binding_verification.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({k:report[k] for k in ('status','verification_id','original_numeric_claims','known_private_files_preserved','new_inference_calls')}))


if __name__=='__main__':run()
