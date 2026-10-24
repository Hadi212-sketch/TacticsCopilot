"""Explicit official-source checks; no inference and no hidden-file discovery."""
from pathlib import Path
import json,warnings
from unittest.mock import patch
from urllib.parse import urlsplit
import requests
from statsbombpy.api_client import NoAuthWarning
from tacticscopilot import spatial
from tacticscopilot.integration.football_evidence_adapter import TrustedFootballArtifacts
from tacticscopilot.ai import case_evidence as ce, integration_binding as b, evidence_binding as old
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.local_llm_context import file_hash
from tacticscopilot.ai.retrieval_index import verify_corpus
from tacticscopilot.ai.recovery_runtime import RecoveryRuntime

ROOT=Path(__file__).resolve().parents[1]
AREA='semantic_integration_r3/'
FIXED='3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674'
# Rule frozen before inspecting new source results: retain the fixed REJECT;
# choose lowest candidate ID with REVIEW in 3869151 and PASS_SCREEN in 3869254.
SELECTION=((3869117,'REJECT'),(3869151,'REVIEW'),(3869254,'PASS_SCREEN'))


def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))


def choose(provider,mid,status):
    if mid==3869117:return FIXED
    entry=provider._football._load(mid)
    rows=sorted(entry['candidates'].values(),key=lambda c:c['candidate_id'])
    for c in rows:
        result=spatial.screen_spatial_candidate(mid,c,entry['events'],entry['frames'])
        if result['status']==status:return c['candidate_id']
    raise AssertionError('NO_EXISTING_CASE_WITH_REQUESTED_SCREEN_DISPOSITION')


def run():
    store=LocalCorpusStore(ROOT);get_count=[];send=requests.adapters.HTTPAdapter.send
    def official(adapter,request,**kwargs):
        u=urlsplit(request.url)
        assert request.method=='GET' and request.body is None and u.scheme=='https' and u.hostname=='raw.githubusercontent.com' and u.path.startswith('/statsbomb/open-data/')
        get_count.append(u.path);return send(adapter,request,**kwargs)
    provider=TrustedFootballArtifacts();rows=[];private_cases=[]
    with patch.object(RecoveryRuntime,'__enter__',side_effect=AssertionError('SOURCE_GATE_NO_MODEL')),patch('requests.adapters.HTTPAdapter.send',official),warnings.catch_warnings():
        warnings.simplefilter('ignore',NoAuthWarning)
        for mid,status in SELECTION:
            cid=choose(provider,mid,status)
            case=ce.authenticate_case(provider,mid,candidate_id=cid,include_visual=mid==3869117)
            d=case.summary();assert d['screening']['strict_status']==status
            for panels in (('T0',),('T1',),('T2',),('T0','T1'),('T1','T2'),old.PANELS):
                result=b.render(case,old.BindingSpec(panels),'shape')
                allowed={p['source']['event_uuid'] for p in d['panels'] if p['panel'] in panels}
                assert set(result['analysis']['event_uuids'])==allowed
                assert all(e['source']['event_uuid'] in allowed for c in result['claim_evidence'] for e in c['evidence'])
            facts=d['numeric_claims']
            assert all(f['availability']!='AVAILABLE' or f['validation']['status']=='VERIFIED_DETERMINISTIC_FACT' for f in facts)
            if mid==3869117:
                assert d['visual']['image_sha256']=='b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7'
                assert len(facts)==9
                previous=read(ROOT/'corpus/local_grounded_answer_recovery_audit.json')
                # Full original measurement identity is covered by the unchanged
                # trusted source/metric gates and historical snapshot below.
                assert [p['pressure'] for p in d['panels']]==['RECORDED_TRUE','RECORDED_TRUE','NOT_RECORDED']
            private_cases.append(d)
            row={k:d[k] for k in ('case_id',) if k in d};row['case_id']=case.case_id
            row.update(match_id=mid,candidate_id=cid,screening=d['screening'],
                pressure=[p['pressure'] for p in d['panels']],actions=[p['action'] for p in d['panels']],
                outcomes=[old.outcome_kind(p) for p in d['panels']],
                available_metrics=sum(f['availability']=='AVAILABLE' for f in facts),
                numeric_fingerprint=config_hash(facts),image_sha256=d['visual'].get('image_sha256'),
                event_uuids=[p['source']['event_uuid'] for p in d['panels']],
                source_sha256=d['events_sha256'],subsets_checked=6)
            rows.append(row)
        # One genuine missing-frame event, selected by smallest source index in
        # the fixed match, never a substitute candidate or benchmark entry.
        entry=provider._football._load(3869117)
        missing=min((e for e in entry['events'] if e['id'] not in entry['by_frame']),key=lambda e:e['index'])
        incomplete=ce.authenticate_case(provider,3869117,event_uuids=(missing['id'],))
        d=incomplete.summary();assert not d['panels'][0]['availability']['frame_exists']
        assert d['screening']['strict_status']=='UNAVAILABLE' and not d['numeric_claims']
    chunks,corpus=verify_corpus(ROOT)
    assert len(chunks)==87 and len(corpus['sources'])==4
    assert sum(x['counts']['quarantined_research_paragraphs'] for x in corpus['sources'])==80
    before=read(store.path(AREA+'before.json'))
    assert all(file_hash(ROOT/p)==h for p,h in before['tracked'].items())
    assert all(file_hash(store.path(p))==h for p,h in before['private_files'].items())
    report={'version':'r3-engineering-source-gate-v1','status':'PASS','cases':rows,
        'missing_frame_event':{'match_id':3869117,'event_uuid':missing['id'],'availability':d['panels'][0]['availability'],
                               'strict_screen':d['screening']['strict_status']},
        'chunks':87,'sources':4,'omissions':80,'known_historical_files':len(before['private_files']),
        'official_football_gets':len(get_count),'model_calls':0,'hidden_packet_accessed':False,
        'human_review':'PENDING','external_ai_transmission':'NOT_AUTHORIZED','benchmark':'NOT_ASSESSED'}
    report['verification_id']=config_hash(report)
    store.write_json(AREA+'source_verification.json',report)
    for c in private_cases:store.write_json(AREA+'source_cases/'+config_hash(c)+'.json',c)
    print(json.dumps({'status':report['status'],'verification_id':report['verification_id'],
                      'screening':[r['screening']['strict_status'] for r in rows],
                      'chunks':87,'omissions':80,'historical_files':report['known_historical_files']}))


if __name__=='__main__':run()
