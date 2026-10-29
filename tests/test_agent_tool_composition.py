import anyio
import pytest
from mcp import Client
from tacticscopilot.integration.agent_tools import create_agent_server
from tacticscopilot.mcp_server import create_server,SCHEMAS
from tacticscopilot.mcp_tools import FootballTools,TOOL_NAMES
from test_mcp_tools import block_network
from tacticscopilot.integration.agent_tools import safe_extra


def test_original_five_and_composed_seven_keep_identical_schemas(monkeypatch):
    block_network(monkeypatch)
    async def check():
        async with Client(create_server(FootballTools())) as old:
            originals=(await old.list_tools()).tools
        async with Client(create_agent_server(FootballTools(),lambda:{'status':'UNAVAILABLE_AUTHENTICATED_CORPUS'},lambda x:{'status':'SYNTHETIC_TEST_ONLY'})) as client:
            tools=(await client.list_tools()).tools
            assert tuple(t.name for t in tools)==TOOL_NAMES+('search_tactical_literature','validate_evidence')
            assert [(t.name,t.input_schema) for t in tools[:5]]==[(t.name,t.input_schema) for t in originals]
            result=await client.call_tool('search_tactical_literature',{})
            assert result.structured_content['result']['status']=='UNAVAILABLE_AUTHENTICATED_CORPUS'
            assert result.structured_content['scope']['source']=='Authenticated local research corpus'
            invalid=await client.call_tool('search_tactical_literature',{'url':'https://unapproved.invalid'})
            assert invalid.structured_content['ok'] is False
    anyio.run(check)


def test_validator_error_does_not_export_exception_paths(monkeypatch):
    block_network(monkeypatch)
    def fail(intent):raise ValueError('private path and secret must not escape')
    async def check():
        async with Client(create_agent_server(FootballTools(),lambda:{},fail)) as client:
            result=await client.call_tool('validate_evidence',{'intent':'shape'})
            assert result.is_error
            assert 'secret' not in str(result.structured_content)
            assert result.structured_content['error']['code']=='LOCAL_EVIDENCE_UNAVAILABLE'
    anyio.run(check)


@pytest.mark.parametrize('key',['location','png','text','passages','path','raw_frame'])
def test_extra_tools_cannot_export_content(key):
    with pytest.raises(ValueError):safe_extra('search_tactical_literature',{'status':'MATCH',key:[1,2]})
