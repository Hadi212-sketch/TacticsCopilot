"""Synthetic local research prose fixtures only; no actual papers or network."""
import pytest
from test_local_joint_integration import corpus_base
from test_mcp_tools import block_network
from tacticscopilot.integration.workflow import FootballWorkflow
from tacticscopilot.integration.agent_tools import safe_extra
from tacticscopilot.integration.literature_setup import prepare


def test_original_chunks_reach_local_context_but_never_mcp(corpus_base,monkeypatch):
    block_network(monkeypatch)
    workflow=FootballWorkflow(corpus_root=corpus_base)
    result=workflow._literature('observations')
    assert result['status']=='MATCH' and result['citations'] and result['passages']
    assert all(len(p['text'])<=1200 and p['scientific_status']=='REVIEW_REQUIRED' for p in result['passages'])
    summary={k:v for k,v in result.items() if k!='passages'}
    assert safe_extra('search_tactical_literature',summary)==summary
    with pytest.raises(ValueError):safe_extra('search_tactical_literature',result)


def test_unmatched_query_produces_no_invented_citation(corpus_base,monkeypatch):
    block_network(monkeypatch)
    result=FootballWorkflow(corpus_root=corpus_base)._literature('zzzyyynonexistent')
    assert result['status']=='NO_MATCH' and not result['citations'] and not result['passages']


def test_setup_refuses_nonignored_or_existing_destination(tmp_path):
    with pytest.raises(ValueError,match='NEW_IGNORED_CORPUS_ROOT_REQUIRED'):prepare(tmp_path,tmp_path/'elsewhere')
