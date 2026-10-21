"""Synthetic local MCP protocol/stdio tests; no source downloads or model calls."""

from copy import deepcopy
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from unittest.mock import patch

import anyio
from mcp import Client, StdioServerParameters
from jsonschema import Draft202012Validator
import pytest
import requests_cache

from tacticscopilot import mcp_tools as tools
from tacticscopilot.mcp_server import create_server, SCHEMAS
from test_selection import sequence, match


def fixture_source():
    metadata = match() | {"match_date": "2022-12-18"}
    matches = [metadata | {"match_id": i} for i in range(10, 74)]
    events = sequence()
    for e in events:
        e["id"] = f"00000000-0000-4000-8000-{e['index']:012d}"
    frames = []
    for e in events[1:]:
        rows = [{"actor": True, "teammate": True, "keeper": False, "location": e["location"][:]}]
        rows += [{"actor": False, "teammate": False, "keeper": False, "location": p}
                 for p in ([85, 25], [95, 25], [85, 55], [95, 55], [121.987654, 84.123456])]
        frames.append({"match_id": 10, "event_uuid": e["id"], "freeze_frame": rows,
                       "visible_area": [0, 0, 120, 0, 120, 80, 0, 80, 0, 0]})
    return matches, events, frames


def install_source(monkeypatch, source):
    matches, events, frames = source
    monkeypatch.setattr(tools.data, "list_supported_matches", lambda: deepcopy(matches))
    monkeypatch.setattr(tools.data, "get_events", lambda mid: deepcopy(events))
    monkeypatch.setattr(tools.data, "get_frames", lambda mid: deepcopy(frames))
    def pinned(path):
        if path == "matches/43/106.json": return deepcopy(matches)
        records = events if path.startswith("events/") else frames
        return [{k: deepcopy(v) for k, v in r.items() if k != "match_id"} for r in records]
    monkeypatch.setattr(tools, "_pinned_raw", pinned)


def block_network(monkeypatch):
    # Windows asyncio creates its private wake-up socketpair using loopback.
    # Permit only that synchronous stdlib construction, never application I/O.
    original_pair, connect, bind = socket.socketpair, socket.socket.connect, socket.socket.bind
    def pair(*a, **k):
        with patch.object(socket.socket, "connect", connect), patch.object(socket.socket, "bind", bind):
            return original_pair(*a, **k)
    monkeypatch.setattr(socket, "socketpair", pair)
    def blocked(*a, **k): raise AssertionError("Offline test attempted networking")
    monkeypatch.setattr("requests.sessions.Session.request", blocked)
    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket.socket, "bind", blocked)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    block_network(monkeypatch)


@pytest.fixture
def setup(monkeypatch):
    source = fixture_source(); install_source(monkeypatch, source)
    return tools.FootballTools(), source


def run_client(server, action):
    async def run():
        async with Client(server, read_timeout_seconds=120) as client:
            return await action(client)
    return anyio.run(run)


def safe_result(response):
    assert all(b.type == "text" for b in response.content)
    result = response.structured_content
    assert json.loads(response.content[0].text) == result
    assert response.is_error is (not result["ok"])
    assert result["scope"]["benchmark_eligibility"] == "NOT_ASSESSED"
    assert result["scope"]["external_AI_transfer_authorized"] is False
    assert len(json.dumps(result).encode()) <= tools.MAX_RESPONSE_BYTES
    encoded = json.dumps(result)
    for forbidden in ("121.987654", "84.123456", '"freeze_frame"', '"visible_area"',
                      '"location"', '"png"', '"base64"', '"observed_players"'):
        assert forbidden not in encoded
    return result


def test_registration_and_schemas():
    async def action(client):
        listed = await client.list_tools()
        assert {t.name for t in listed.tools} == set(tools.TOOL_NAMES)
        for t in listed.tools:
            assert t.input_schema == SCHEMAS[t.name]
            Draft202012Validator.check_schema(t.input_schema)
            assert t.annotations.read_only_hint and not t.annotations.destructive_hint
            assert not t.input_schema["additionalProperties"]
    run_client(create_server(), action)
    assert type(requests_cache.get_cache()) is requests_cache.backends.BaseCache


def test_all_five_tools_real_delegation_and_determinism(setup, monkeypatch):
    service, source = setup; before = deepcopy(source)
    spies = {}
    for module, name in ((tools.selection, "discover_semantic_candidates"),
                         (tools.spatial, "screen_spatial_candidate"),
                         (tools, "build_evidence_view"), (tools, "compute_panel_metrics"),
                         (tools.storyboard, "render_storyboard")):
        original = getattr(module, name); calls = []; spies[name] = calls
        def wrap(*a, _original=original, _calls=calls, **k):
            _calls.append((a, k)); return _original(*a, **k)
        monkeypatch.setattr(module, name, wrap)
    async def action(client):
        async def call(name, args):
            result = safe_result(await client.call_tool(name, args)); assert result["ok"]
            return result["result"]
        found = await call("find_match", {"match_id": 10})
        assert found["matches"][0]["match_id"] == 10
        candidates = await call("find_transition_events", {"match_id": 10})
        c = candidates["candidates"][0]
        assert c["semantic_status"] == "SEMANTIC_CANDIDATE" and c["all_selected_frames_available"]
        uid = c["panels"]["T1"]["event_uuid"]
        view = await call("get_360_frame", {"match_id": 10, "event_uuid": uid})
        assert view["excluded_count"] == 1 and view["actor_observed_row"] == 0
        assert {i["code"] for i in view["source_issues"]} == {"OUTSIDE_CAMERA", "OUTSIDE_PITCH"}
        metrics = await call("compute_tactical_metrics", {"match_id": 10, "event_uuid": uid})
        assert metrics["source"]["event_uuid"] == uid and metrics["uncertainty"]["source_review_required"]
        assert metrics["metrics"]["observed_defending_outfield_count"]["value"] == 4
        rendered = await call("render_tactical_storyboard", {"match_id": 10, "candidate_id": c["candidate_id"]})
        again = await call("render_tactical_storyboard", {"match_id": 10, "candidate_id": c["candidate_id"]})
        assert rendered == again and rendered["image_dimensions"] == [2160, 1200]
        assert rendered["hypothetical_panel_local_policy"] == "NOT_APPLIED"
        assert rendered["ordered_panels"][1]["source"]["event_uuid"] == uid
        assert "T1:OUTSIDE_PITCH" in rendered["warnings"]
        # Cache reuse, and summaries may not mutate private records.
        candidates["candidates"].clear()
        assert (await call("find_transition_events", {"match_id": 10}))["total"] == 1
    run_client(create_server(service), action)
    assert source == before and len(spies["discover_semantic_candidates"]) == 1
    assert all(spies.values())
    contexts = [k["context"] for _, k in spies["render_storyboard"]]
    assert all(c.panel_local_status == "NOT_SUPPLIED" for c in contexts)
    image = spies["render_storyboard"][0]
    assert image[0][0][1].event_uuid.endswith("000000000003")


@pytest.mark.parametrize("name,args", [
    ("find_match", {"limit": 0}), ("find_match", {"limit": 21}),
    ("find_match", {"offset": -1}), ("find_match", {"query": "x" * 81}),
    ("find_match", {"match_id": True}), ("find_match", {"match_id": "10"}),
    ("find_match", {"match_id": 0}), ("find_match", {"unexpected": "secret-value"}),
    ("find_transition_events", {}), ("find_transition_events", {"match_id": 10, "offset": 10001}),
    ("get_360_frame", {"match_id": 10, "event_uuid": "not-uuid"}),
    ("render_tactical_storyboard", {"match_id": 10, "candidate_id": "bad"}),
    ("render_tactical_storyboard", {"match_id": 10, "candidate_id": "10:1:" + "a"*36, "strict_status": "PASS_SCREEN"}),
    ("search_tactical_literature", {}), ("validate_evidence", {}),
])
def test_invalid_inputs_are_structured_without_echo(setup, name, args):
    async def action(c):
        result = safe_result(await c.call_tool(name, args))
        assert result["error"]["code"] == "INVALID_INPUT"
        assert "secret-value" not in json.dumps(result)
    run_client(create_server(setup[0]), action)


@pytest.mark.parametrize("name,args,expected", [
    ("find_match", {"match_id": 9}, "UNKNOWN_MATCH"),
    ("get_360_frame", {"match_id": 10, "event_uuid": "00000000-0000-4000-8000-000000000099"}, "EVENT_NOT_FOUND"),
    ("get_360_frame", {"match_id": 10, "event_uuid": "00000000-0000-4000-8000-000000000001"}, "FRAME_MISSING"),
    ("render_tactical_storyboard", {"match_id": 10, "candidate_id": "10:1:00000000-0000-4000-8000-000000000099"}, "CANDIDATE_NOT_FOUND"),
    ("render_tactical_storyboard", {"match_id": 10, "candidate_id": "11:1:00000000-0000-4000-8000-000000000002"}, "INVALID_INPUT"),
])
def test_missing_or_scoped_evidence_errors(setup, name, args, expected):
    async def action(c):
        assert safe_result(await c.call_tool(name, args))["error"]["code"] == expected
    run_client(create_server(setup[0]), action)


def test_source_mismatch_malformed_flags_and_retrieval_errors(setup, monkeypatch):
    service, source = setup
    uid = source[1][1]["id"]
    source[2][0]["freeze_frame"][0]["actor"] = None
    result = service.invoke("get_360_frame", {"match_id": 10, "event_uuid": uid})
    assert result["error"]["code"] == "SOURCE_INTEGRITY"
    assert "freeze_frame" not in json.dumps(result)
    monkeypatch.setattr(tools.data, "list_supported_matches", lambda: [])
    assert tools.FootballTools().invoke("find_match", {})["error"]["code"] == "SOURCE_INTEGRITY"
    def fail(): raise tools.data.DataAccessError("secret-value")
    monkeypatch.setattr(tools.data, "list_supported_matches", fail)
    result = tools.FootballTools().invoke("find_match", {})
    assert result["error"]["code"] == "SOURCE_UNAVAILABLE" and "secret-value" not in json.dumps(result)


def test_bounds_pagination_cache_eviction_and_output_guard(setup, monkeypatch):
    service, _ = setup
    page = service.invoke("find_match", {"limit": 20})["result"]
    assert len(page["matches"]) == 20 and page["total"] == 64 and page["next_offset"] == 20
    assert service.invoke("find_match", {"query": "nonsense"})["result"]["total"] == 0
    # One actual load evicts the least recently used of four resident entries.
    for i in range(4): service._cache[i] = {}
    service.invoke("find_transition_events", {"match_id": 10})
    assert list(service._cache) == [1, 2, 3, 10]
    monkeypatch.setattr(tools, "MAX_RESPONSE_BYTES", 20)
    assert service.invoke("find_match", {})["error"]["code"] == "OUTPUT_LIMIT"
    assert service.invoke("_metadata", {})["error"]["code"] == "INVALID_INPUT"


def test_metric_unavailability_and_actor_warning_propagate(setup):
    service, source = setup
    source[2][0]["freeze_frame"] = source[2][0]["freeze_frame"][:1]
    uid = source[1][1]["id"]
    result = service.invoke("compute_tactical_metrics", {"match_id": 10, "event_uuid": uid})["result"]
    assert result["metrics"]["nearest_observed_defender_distance"]["status"] == "UNAVAILABLE"
    assert result["metrics"]["nearest_observed_defender_distance"]["unavailable_reasons"][0]["code"] == "NO_OBSERVED_DEFENDERS"
    source[2][0]["freeze_frame"][0]["teammate"] = False
    service = tools.FootballTools()
    result = service.invoke("compute_tactical_metrics", {"match_id": 10, "event_uuid": uid})["result"]
    assert "ACTOR_CORRESPONDENCE" in result["source_issue_codes"]
    assert all(m["status"] == "UNAVAILABLE" for m in result["metrics"].values())


def test_pinned_mismatch_never_uses_changed_live_source(setup, monkeypatch):
    service, source = setup
    real = tools.data.get_events
    def changed(mid):
        events = real(mid); events[0]["location"][0] += 1; return events
    monkeypatch.setattr(tools.data, "get_events", changed)
    result = service.invoke("find_transition_events", {"match_id": 10})
    assert result["error"]["code"] == "SOURCE_INTEGRITY" and not service._cache


def test_wrong_match_and_missing_storyboard_panel_never_substitute(setup):
    service, source = setup
    uid = source[1][1]["id"]
    assert service.invoke("get_360_frame", {"match_id": 11, "event_uuid": uid})["error"]["code"] == "SOURCE_INTEGRITY"
    source[2].pop(1)
    candidate = f"10:1:{uid}"
    assert tools.FootballTools().invoke("render_tactical_storyboard", {
        "match_id": 10, "candidate_id": candidate})["error"]["code"] == "FRAME_MISSING"


def test_uuid_lookup_is_scoped_with_two_valid_match_record_sets(setup, monkeypatch):
    service, source = setup
    original_uid = source[1][1]["id"]
    def records(which, mid):
        rows = deepcopy(source[which])
        if mid == 11:
            for r in rows:
                r["match_id"] = 11
                key = "id" if which == 1 else "event_uuid"
                r[key] = "11111111" + r[key][8:]
        return rows
    monkeypatch.setattr(tools.data, "get_events", lambda mid: records(1, mid))
    monkeypatch.setattr(tools.data, "get_frames", lambda mid: records(2, mid))
    def pinned(path):
        if path == "matches/43/106.json": return deepcopy(source[0])
        which = 1 if path.startswith("events/") else 2
        mid = int(path.split("/")[1].split(".")[0])
        return [{k: v for k, v in r.items() if k != "match_id"} for r in records(which, mid)]
    monkeypatch.setattr(tools, "_pinned_raw", pinned)
    assert service.invoke("get_360_frame", {"match_id": 11, "event_uuid": original_uid})["error"]["code"] == "EVENT_NOT_FOUND"
    valid = service.invoke("get_360_frame", {"match_id": 11, "event_uuid": "11111111" + original_uid[8:]})
    assert valid["ok"] and valid["result"]["source"]["match_id"] == 11


def test_arbitrary_raw_extras_are_not_exported(setup):
    service, source = setup
    source[0][0]["private_extra"] = "source-secret-sentinel"
    source[0][0]["competition"]["private_extra"] = "source-secret-sentinel"
    source[0][0]["season"]["private_extra"] = "source-secret-sentinel"
    for record in source[1] + source[2]: record["private_extra"] = "source-secret-sentinel"
    for name, args in (("find_match", {"match_id": 10}),
                       ("find_transition_events", {"match_id": 10}),
                       ("get_360_frame", {"match_id": 10, "event_uuid": source[1][1]["id"]}),
                       ("compute_tactical_metrics", {"match_id": 10, "event_uuid": source[1][1]["id"]})):
        result = service.invoke(name, args)
        assert result["ok"] and "source-secret-sentinel" not in json.dumps(result)


def test_subprocess_stdio_handshake_and_five_workflows():
    params = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).resolve()), "--stdio-fixture"],
                                   env={"PYTHONPATH": os.pathsep.join(("src", "tests"))}, cwd=str(Path.cwd()))
    async def action(c):
        assert {t.name for t in (await c.list_tools()).tools} == set(tools.TOOL_NAMES)
        assert safe_result(await c.call_tool("find_match", {"match_id": 10}))["ok"]
        discovery = safe_result(await c.call_tool("find_transition_events", {"match_id": 10}))["result"]
        candidate = discovery["candidates"][0]; uid = candidate["panels"]["T0"]["event_uuid"]
        for name in ("get_360_frame", "compute_tactical_metrics"):
            assert safe_result(await c.call_tool(name, {"match_id": 10, "event_uuid": uid}))["ok"]
        assert safe_result(await c.call_tool("render_tactical_storyboard", {"match_id": 10,
                            "candidate_id": candidate["candidate_id"]}))["ok"]
    run_client(params, action)


def test_import_and_production_entrypoint_no_network_or_port():
    code = """import socket, requests
def blocked(*a, **k): raise AssertionError('import/startup network')
socket.socket.connect=blocked
socket.socket.bind=blocked
requests.sessions.Session.request=blocked
import tacticscopilot.mcp_server
assert tacticscopilot.mcp_server.create_server()
"""
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    assert not result.stdout
    params = StdioServerParameters(command=sys.executable, args=["-m", "tacticscopilot.mcp_server"],
                                   env={"PYTHONPATH": "src"})
    async def action(c):
        assert len((await c.list_tools()).tools) == 5
    run_client(params, action)


if __name__ == "__main__":
    assert sys.argv[1:] == ["--stdio-fixture"]
    source = fixture_source()
    from pytest import MonkeyPatch
    from tacticscopilot.mcp_server import _run
    with MonkeyPatch.context() as mp:
        install_source(mp, source)
        block_network(mp)
        anyio.run(_run)
