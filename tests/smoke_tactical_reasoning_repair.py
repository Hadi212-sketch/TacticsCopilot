"""Real source authentication and deterministic host controls, NOT model success.

No inference or article downloads. Existing pinned football GETs authenticate the
same historical case. Original images/source-bearing responses stay local.
"""
from pathlib import Path
import json
import warnings
from urllib.parse import urlsplit
from unittest.mock import patch
import requests
from statsbombpy.api_client import NoAuthWarning
from tacticscopilot.ai import tactical_reasoning_repair as repair
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.local_llm_context import file_hash
from tacticscopilot.ai.recovery_runtime import RecoveryRuntime
from tacticscopilot.ai.tactical_event_context import authenticate_tactical_case
from tacticscopilot.integration.football_evidence_adapter import TrustedFootballArtifacts

ROOT=Path(__file__).resolve().parents[1]


def run():
    store=LocalCorpusStore(ROOT);send=requests.adapters.HTTPAdapter.send;gets=[]
    def official(adapter,request,**kwargs):
        u=urlsplit(request.url)
        assert request.method=='GET' and request.body is None and u.scheme=='https' and u.hostname=='raw.githubusercontent.com'
        assert u.path.startswith('/statsbomb/open-data/');gets.append(u.path)
        return send(adapter,request,**kwargs)
    with (patch.object(RecoveryRuntime,'__enter__',side_effect=AssertionError('NO_MODEL')),
          patch('requests.adapters.HTTPAdapter.send',official),warnings.catch_warnings()):
        warnings.filterwarnings('ignore',category=NoAuthWarning)
        case=authenticate_tactical_case(TrustedFootballArtifacts())
    old=json.loads((ROOT/'corpus/tactical_intelligence_audit.json').read_text())
    assert case.case_id==old['case_id']
    assert case.image.metadata()['image_sha256']=='b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7'
    summary=case.summary();assert len(summary['original_numeric_claims'])==9
    assert all(x['validation']['status']=='VERIFIED_DETERMINISTIC_FACT' for x in summary['original_numeric_claims'])
    context,panels=repair.source_context(case,'SEQUENCE')
    assert [e['under_pressure'] for e in context['events']]==['RECORDED_TRUE','RECORDED_TRUE','NOT_RECORDED']
    assert [p['event_uuid'] for p in panels]==[x['event_uuid'] for x in case.image.metadata()['source_panels']]
    controls=[('Compare provider flags across T0, T1 and T2.','PRESSURE','MIXED_ANNOTATIONS','QUALIFIED'),
              ('Explain T0 pressure annotation.','PRESSURE','TRUE_ANNOTATIONS','QUALIFIED'),
              ('How did anonymous defenders move?','MOVEMENT','ANONYMOUS_MOVEMENT_UNKNOWN','ABSTAIN')]
    results=[]
    for question,subject,interpretation,status in controls:
        answer=repair.render(case,question,{'subject':subject},{'support':'QUALIFIED'},{'interpretation':interpretation})
        assert answer['status']==status and not answer['model_corrected_by_host']
        assert all(x['original_kernel_status']=='VERIFIED_DETERMINISTIC_FACT' for x in answer['facts'])
        store.write_json('tactical_reasoning_repair/host_controls/'+config_hash(answer)+'.json',answer)
        results.append({'subject':subject,'interpretation':interpretation,'status':status,'fact_count':len(answer['facts']),
                        'answer_sha256':config_hash(answer),'genuine_model_requests':0})
    before=json.loads(store.path('tactical_reasoning_repair/before.json').read_text())
    assert all(file_hash(store.path(p))==h for p,h in before.items())
    report={'version':'reasoning-repair-source-preservation-v1','status':'PASS_HOST_CONTROL_NOT_MODEL_PERFORMANCE',
            'case_id':case.case_id,'image_sha256':case.image.metadata()['image_sha256'],'original_numeric_claims':9,
            'selected_event_pressure_flags':[e['under_pressure'] for e in context['events']],
            'ordered_panel_event_uuids':[p['event_uuid'] for p in panels],'source_revision':summary['source_revision'],
            'source_evidence_record_count':len(case.bundle.records()),'host_controls':results,'official_football_GETs':len(gets),
            'private_historical_files_unchanged':len(before),'new_inference_calls':0,'article_downloads':0,
            'human_reviews_completed':0,'external_ai_transmission':'NOT_AUTHORIZED','strict_screen':'REJECT','benchmark':'NOT_ASSESSED'}
    report['preservation_id']=config_hash(report)
    store.write_json('tactical_reasoning_repair/preservation/'+report['preservation_id']+'.json',report)
    (ROOT/'corpus/tactical_reasoning_repair_preservation.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({k:report[k] for k in ('status','preservation_id','original_numeric_claims','private_historical_files_unchanged','new_inference_calls')}))


if __name__=='__main__':run()
