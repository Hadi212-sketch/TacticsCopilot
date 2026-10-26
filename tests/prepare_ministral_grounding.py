"""Authenticate existing real artifacts; export local-only scalar/citation packets.

Official pinned source GETs are permitted. No raw source table, research passage,
coordinate row or image is printed or sent to a hosted inference endpoint.
"""
from copy import deepcopy
from urllib.parse import urlsplit
from unittest.mock import patch
import warnings
import requests
from statsbombpy.api_client import NoAuthWarning
from tacticscopilot.ai import local_visual_grounding as visual
from tacticscopilot.ai.literature_evidence_adapter import TrustedLiteratureCorpus
from tacticscopilot.integration.football_evidence_adapter import TrustedFootballArtifacts
import run_ministral_recovery as r


def prepare():
    original=requests.adapters.HTTPAdapter.send;gets=[]
    def official(adapter,request,**kwargs):
        url=urlsplit(request.url)
        assert request.method=='GET'and url.scheme=='https'and url.hostname=='raw.githubusercontent.com'
        assert url.path.startswith('/statsbomb/open-data/')and request.body is None and not url.query
        gets.append(url.path);return original(adapter,request,**kwargs)
    with patch('requests.adapters.HTTPAdapter.send',official),warnings.catch_warnings():
        warnings.filterwarnings('ignore',category=NoAuthWarning)
        image,bundle=visual.authenticate_storyboard(TrustedFootballArtifacts())
    metadata=image.metadata();assert metadata['image_sha256']=='b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7'
    summary=bundle.safe_summary();assert len(summary['numeric_claims'])==9
    assert all(c['validation']['status']=='VERIFIED_DETERMINISTIC_FACT'for c in summary['numeric_claims'])
    corpus=TrustedLiteratureCorpus(r.ROOT);citations=corpus.search('defensive transitions',top_k=3)
    path=r.AREA/'real_storyboard.png'
    with path.open('xb')as f:f.write(image._png)
    catalog=[]
    for i,c in enumerate(summary['numeric_claims'],1):
        catalog.append({'alias':'N'+str(i),'claim_id':c['claim_id'],'metric':c['metric_key'],
          'value':c['value'],'unit':c['unit'],'source':c['source'],'evidence_ids':c['evidence_ids'],
          'validation':c['validation']})
    result=r.save('real_grounding.json',{'image_metadata':metadata,'numeric_catalog':catalog,
         'authentication':summary['authentication'],'warnings':summary['warnings'],'limitations':summary['limitations'],
         'literature_search':citations,'scientific_status':'REVIEW_REQUIRED','human_review':'PENDING',
         'benchmark':'NOT_ASSESSED','external_ai_transmission':'NOT_AUTHORIZED',
         'source_acquisition_gets':gets,'raw_source_sent_to_model':False,'source_images_exported':False},'grounding_id')
    print(r.json.dumps({'grounding_id':result['grounding_id'],'numeric_claims':9,'image_sha256':metadata['image_sha256'],
        'strict_screen':metadata['strict_screen'],'official_gets':len(gets),'human_review':'PENDING'}))


if __name__=='__main__':prepare()
