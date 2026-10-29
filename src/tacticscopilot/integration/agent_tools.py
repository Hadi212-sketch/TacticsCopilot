"""Seven-action in-process MCP composition; the original five-tool server is unchanged.

The extra two tools are bound to trusted host callbacks for one local workflow.
No source prose, coordinates, image bytes, registry pins or arbitrary objects cross MCP.
"""
import json
import anyio
import requests_cache
from jsonschema import Draft202012Validator
from mcp.server.lowlevel import Server
from mcp.types import Tool, ToolAnnotations, ListToolsResult, CallToolResult, TextContent
from tacticscopilot.mcp_server import SCHEMAS, DESCRIPTIONS
from tacticscopilot.mcp_tools import SCOPE, VERSION, MAX_RESPONSE_BYTES

EXTRA={
    'search_tactical_literature':{'type':'object','properties':{},'required':[],'additionalProperties':False},
    'validate_evidence':{'type':'object','properties':{'intent':{'type':'string','enum':[
        'shape','pressure','defender_motion','carry','pass_travel','pass_geometry','result','factors','refuse','outside']}},
        'required':['intent'],'additionalProperties':False},
}
LITERATURE_SCOPE={'source':'Authenticated local research corpus','export':'local_metadata_only_no_passages',
    'external_AI_transfer_authorized':False,'semantic_entailment':'NOT_EVALUATED',
    'benchmark_eligibility':'NOT_ASSESSED'}


def safe_extra(name,result):
    permitted={'search_tactical_literature':{'status','citations','semantic_entailment','warnings'},
               'validate_evidence':{'status','model_intent','source_claim_types','unsupported_certainty_veto','semantic_entailment','benchmark'}}
    if type(result) is not dict or 'status' not in result or not set(result)<=permitted[name]:
        raise ValueError('LOCAL_SUMMARY_CONTRACT')
    if name=='search_tactical_literature':
        rows=result.get('citations',[])
        if type(rows) is not list or len(rows)>3:raise ValueError('LOCAL_SUMMARY_CONTRACT')
        for row in rows:
            if type(row) is not dict or set(row)!={'title','doi','canonical_url','chunk_id','references','semantic_status','limitations','source_warnings','rights'}:
                raise ValueError('LOCAL_SUMMARY_CONTRACT')
    forbidden={'location','freeze_frame','visible_area','camera_polygon','text','png','bytes','base64','path','passages'}
    def inspect(value):
        if isinstance(value,dict):
            if forbidden & value.keys():raise ValueError('LOCAL_SUMMARY_CONTRACT')
            for v in value.values():inspect(v)
        elif isinstance(value,list):
            for v in value:inspect(v)
        elif isinstance(value,bytes):raise ValueError('LOCAL_SUMMARY_CONTRACT')
    inspect(result)
    return result


def create_agent_server(service,search,validate):
    requests_cache.install_cache(backend='memory',expire_after=600)
    schemas=SCHEMAS|EXTRA
    async def listing(context,params):
        return ListToolsResult(tools=[Tool(name=name,input_schema=schema,
            description=DESCRIPTIONS.get(name,'Host-bound local literature search; no text export.' if name=='search_tactical_literature' else 'Check original authenticated numeric claims and bind source statements; no semantic entailment.'),
            annotations=ToolAnnotations(read_only_hint=True,destructive_hint=False,idempotent_hint=True,open_world_hint=True))
            for name,schema in schemas.items()])
    async def calling(context,params):
        name,args=params.name,params.arguments or {}
        scope=LITERATURE_SCOPE if name=='search_tactical_literature' else SCOPE
        payload={'ok':False,'scope':scope,'tool_version':VERSION,'error':{'code':'INVALID_INPUT'}}
        if name in schemas and Draft202012Validator(schemas[name]).is_valid(args):
            if name in SCHEMAS:payload=await anyio.to_thread.run_sync(service.invoke,name,args)
            else:
                try:
                    callback=search if name=='search_tactical_literature' else lambda:validate(args['intent'])
                    result=safe_extra(name,await anyio.to_thread.run_sync(callback))
                    payload={'ok':True,'scope':scope,'tool_version':'local-agent-composition-v1','result':result}
                except Exception:payload={'ok':False,'scope':scope,'tool_version':'local-agent-composition-v1','error':{'code':'LOCAL_EVIDENCE_UNAVAILABLE'}}
        encoded=json.dumps(payload,allow_nan=False)
        if len(encoded.encode())>MAX_RESPONSE_BYTES:
            payload={'ok':False,'scope':scope,'error':{'code':'OUTPUT_LIMIT'}}
            encoded=json.dumps(payload)
        return CallToolResult(content=[TextContent(text=encoded)],structured_content=payload,is_error=not payload['ok'])
    return Server('TacticsCopilot-local-agent',version='1.0-research',on_list_tools=listing,on_call_tool=calling,
        instructions='Local read-only agent composition. Original football export rules unchanged; no semantic or benchmark approval.')
