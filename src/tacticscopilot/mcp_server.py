"""Explicit local stdio entry point: python -m tacticscopilot.mcp_server.

Importing constructs no server and performs no network I/O. No HTTP transport,
sampling/model calls, image content or persistent application store is exposed.
"""

import json

import anyio
import requests_cache
from jsonschema import Draft202012Validator
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server
from mcp.types import CallToolResult, ListToolsResult, TextContent, Tool, ToolAnnotations

from tacticscopilot.mcp_tools import FootballTools, SCOPE, VERSION

MATCH = {"type": "integer", "minimum": 1, "maximum": 99999999}
UUID = {"type": "string", "pattern": "^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"}
LIMIT = {"type": "integer", "minimum": 1, "maximum": 20, "default": 10}


def _schema(properties, required=()):
    return {"type": "object", "properties": properties, "required": list(required),
            "additionalProperties": False}


SCHEMAS = {
    "find_match": _schema({"query": {"type": "string", "maxLength": 80, "default": ""},
        "match_id": MATCH, "limit": LIMIT, "offset": {"type": "integer", "minimum": 0, "maximum": 64}}),
    "find_transition_events": _schema({"match_id": MATCH, "limit": LIMIT,
        "offset": {"type": "integer", "minimum": 0, "maximum": 10000}}, ("match_id",)),
    "get_360_frame": _schema({"match_id": MATCH, "event_uuid": UUID}, ("match_id", "event_uuid")),
    "compute_tactical_metrics": _schema({"match_id": MATCH, "event_uuid": UUID}, ("match_id", "event_uuid")),
    "render_tactical_storyboard": _schema({"match_id": MATCH, "candidate_id": {"type": "string",
        "maxLength": 64, "pattern": "^[0-9]+:[1-4]:[0-9a-f-]{36}$"}}, ("match_id", "candidate_id")),
}
DESCRIPTIONS = {
    "find_match": "Find bounded exact 2022 World Cup metadata; no automatic match substitution.",
    "find_transition_events": "List bounded genuine semantic candidates and selected-frame availability; not benchmark eligibility.",
    "get_360_frame": "Return minimal camera-observed counts, source references and issues; no player coordinates or raw records.",
    "compute_tactical_metrics": "Compute the three existing observed-only panel metrics with definitions, units and uncertainty.",
    "render_tactical_storyboard": "Render a genuine candidate locally; return provenance/digest only, never image bytes. Strict screening context is derived internally.",
}


def create_server(service=None):
    """Factory permits offline injected adapters; creates exactly five tools."""
    # statsbombpy installs a temporary SQLite HTTP cache on import. Replace that
    # inherited runtime default before any retrieval: no source-bearing DB is
    # written by this server. Its own LRU and HTTP cache both remain in memory.
    requests_cache.install_cache(backend="memory", expire_after=600)
    service = service if service is not None else FootballTools()

    async def listing(context, params):
        return ListToolsResult(tools=[Tool(name=name, description=DESCRIPTIONS[name], input_schema=schema,
            annotations=ToolAnnotations(read_only_hint=True, destructive_hint=False,
                                        idempotent_hint=True, open_world_hint=True))
            for name, schema in SCHEMAS.items()])

    async def calling(context, params):
        name, args = params.name, params.arguments if params.arguments is not None else {}
        if name not in SCHEMAS or not Draft202012Validator(SCHEMAS[name]).is_valid(args):
            payload = {"ok": False, "tool_version": VERSION, "scope": SCOPE,
                       "error": {"code": "INVALID_INPUT", "message": "Unknown tool or invalid arguments."}}
        else:
            # Synchronous existing data/plotting functions run off the async loop.
            payload = await anyio.to_thread.run_sync(service.invoke, name, args)
        return CallToolResult(content=[TextContent(text=json.dumps(payload, sort_keys=True, allow_nan=False))],
                              structured_content=payload, is_error=not payload["ok"])

    return Server("TacticsCopilot-local", version=VERSION, on_list_tools=listing, on_call_tool=calling,
        instructions="Local read-only summaries only. No images/raw records, external AI authorization or benchmark approval.")


async def _run():
    server = create_server()
    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())


if __name__ == "__main__":
    anyio.run(_run)
