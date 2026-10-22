"""Offline invented football records and invented JATS prose; no real datasets."""
from copy import deepcopy
import json
from pathlib import Path
import shutil

import pytest

import test_ai_retrieval as literature_fixture
import test_mcp_tools as football_fixture
from tacticscopilot import mcp_tools
from tacticscopilot.ai.literature_evidence_adapter import TrustedLiteratureCorpus
from tacticscopilot.ai.retrieval_index import build_index
from tacticscopilot.integration import local_case

MID = 10
CID = "10:1:00000000-0000-4000-8000-000000000002"
QUERY = "observations"


@pytest.fixture(scope="module")
def corpus_base():
    class Holder: pass
    literature_fixture.CorpusRetrievalTests.setUpClass.__func__(Holder)
    try:
        index = build_index(Holder.base)
        (Holder.base/"corpus/retrieval_baseline_audit.json").write_text(json.dumps({"index_id":index.index_id}))
        yield Holder.base
    finally: Holder.temporary.cleanup()


@pytest.fixture
def setup(tmp_path, monkeypatch, corpus_base):
    football_fixture.block_network(monkeypatch)
    def forbidden(*a, **k): raise AssertionError("Network or model forbidden")
    for name in ("urllib.request.urlopen", "tacticscopilot.ai.document_ingestion.download",
                 "tacticscopilot.ai.local_llm_context.LocalOllama.__init__",
                 "tacticscopilot.ai.local_llm_context.LocalOllama.generate"):
        monkeypatch.setattr(name, forbidden)
    root = tmp_path/"repo"; shutil.copytree(corpus_base, root)
    source = football_fixture.fixture_source(); football_fixture.install_source(monkeypatch, source)
    service = mcp_tools.FootballTools()
    return local_case.LocalCaseHost(service, TrustedLiteratureCorpus(root)), service, source, root


def run(host, **kwargs):
    arguments = dict(match_id=MID, candidate_id=CID, literature_query=QUERY)
    arguments.update(kwargs)
    return host.run(**arguments)


def fail(result, code=None):
    assert result["status"] == "UNAVAILABLE" and result["results"] == []
    assert result["interpretation"] is None and result["benchmark_status"] == "NOT_ASSESSED"
    if code: assert result["error"]["code"] == code


def test_working_slice_exact_synthetic_counts_units_and_identities(setup):
    host, _, _, _ = setup
    result = run(host)
    assert result["status"] == "AVAILABLE_WITH_LIMITATIONS"
    assert result["football_source"]["candidate_id"] == CID
    panels = result["football_source"]["panels"]
    assert [p["source"]["index"] for p in panels] == [2,3,4]
    assert [p["label"] for p in panels] == ["T0","T1","T2"]
    for p in panels:
        assert p["frame_available"] and p["observations"]["observed_player_count"] == 5
        assert p["metrics"]["observed_defending_outfield_count"]["value"] == 4
        assert p["metrics"]["observed_defending_cohort_hull_area"]["value"] == 300
        assert p["metrics"]["observed_defending_cohort_hull_area"]["unit"] == "StatsBomb_coordinate_units_squared"
        assert set(p["source_issue_codes"]) == {"OUTSIDE_CAMERA","OUTSIDE_PITCH"}
    assert result["storyboard"]["rendered_locally"] and not result["storyboard"]["image_exported"]
    assert result["football_claim_verdict"] is None
    assert result["football_registry_status"] == "NOT_CONSTRUCTED_MISSING_AUTHENTICATED_ARTIFACTS"
    for hit in result["literature"]["citations"]:
        assert hit["validation"]["status"] == "TRACEABLE_SEMANTIC_REVIEW_REQUIRED"
        assert hit["evidence"]["payload"]["content_kind"] == "ORIGINAL_CHUNK"
    assert result["external_ai_transmission"] == "NOT_AUTHORIZED"


def test_repeatability_and_no_original_input_mutation(setup):
    host, _, source, _ = setup; before = deepcopy(source)
    assert run(host) == run(host)
    assert source == before


@pytest.mark.parametrize("arguments,code", [
    ({"match_id":True}, "INVALID_INPUT"), ({"match_id":0}, "INVALID_INPUT"),
    ({"candidate_id":"bad"}, "INVALID_INPUT"),
    ({"candidate_id":"11:1:00000000-0000-4000-8000-000000000002"}, "INVALID_INPUT"),
    ({"literature_query":None}, "INVALID_LITERATURE_QUERY"),
    ({"literature_query":""}, "INVALID_LITERATURE_QUERY"),
    ({"literature_query":"x"*2001}, "INVALID_LITERATURE_QUERY"),
    ({"mode":"SEMANTIC"}, "INVALID_INPUT"), ({"top_k":True}, "INVALID_INPUT"),
    ({"top_k":6}, "INVALID_INPUT"), ({"scope":"EVENT_CAUSATION"}, "UNSUPPORTED_SCOPE"),
])
def test_invalid_arguments_fail_before_tool_calls(setup, monkeypatch, arguments, code):
    host, service, _, _ = setup
    def forbidden(*a): raise AssertionError("Arguments must be checked first")
    monkeypatch.setattr(service,"invoke",forbidden)
    fail(run(host,**arguments),code)


def test_unknown_match_and_unknown_candidate(setup):
    host, _, _, _ = setup
    fail(run(host,match_id=9,candidate_id=CID.replace("10:","9:",1)),"UNKNOWN_MATCH")
    fail(run(host,candidate_id="10:1:00000000-0000-4000-8000-000000000099"),"CANDIDATE_NOT_FOUND")


def test_missing_selected_frame_is_not_empty_cohort(setup):
    host, _, source, _ = setup; source[2].pop(1)
    fail(run(host),"FRAME_MISSING")


def test_unavailable_metric_preserves_null_and_reasons_not_zero(setup):
    host, _, source, _ = setup
    for frame in source[2]: frame["freeze_frame"] = frame["freeze_frame"][:1]
    result = run(host)
    assert result["status"] == "AVAILABLE_WITH_LIMITATIONS"
    for panel in result["football_source"]["panels"]:
        assert panel["metrics"]["observed_defending_outfield_count"]["value"] == 0
        distance = panel["metrics"]["nearest_observed_defender_distance"]
        assert distance["status"] == "UNAVAILABLE" and distance["value"] is None
        assert distance["unavailable_reasons"] == ["NO_OBSERVED_DEFENDERS"]
    assert "T0:nearest_observed_defender_distance" in result["unavailable_information"]


def fault(service, monkeypatch, tool_name, change):
    invoke = service.invoke
    def altered(name, args):
        result = invoke(name,args)
        if name == tool_name and result["ok"]: change(result)
        return result
    monkeypatch.setattr(service,"invoke",altered)


@pytest.mark.parametrize("tool_name,field,value,code", [
    ("find_match","tool_version","wrong","TOOL_VERSION_MISMATCH"),
    ("find_match","scope",{},"SOURCE_SCOPE_MISMATCH"),
])
def test_inconsistent_version_and_revision_fail(setup, monkeypatch, tool_name, field, value, code):
    host, service, _, _ = setup
    fault(service,monkeypatch,tool_name,lambda r:r.update({field:value}))
    fail(run(host),code)


def test_wrong_source_revision_even_with_other_scope_fields(setup, monkeypatch):
    host, service, _, _ = setup
    fault(service,monkeypatch,"find_match",lambda r:r["scope"].update(dataset_revision="0"*40))
    fail(run(host),"SOURCE_SCOPE_MISMATCH")


def test_candidate_binding_to_unsupported_event_never_substitutes(setup, monkeypatch):
    host, service, _, _ = setup
    def change(r): r["result"]["candidates"][0]["panels"]["T1"]["event_uuid"] = "00000000-0000-4000-8000-000000000099"
    fault(service,monkeypatch,"find_transition_events",change)
    fail(run(host),"EVENT_NOT_FOUND")


@pytest.mark.parametrize("tool_name,change", [
    ("get_360_frame",lambda r:r["result"]["source"].update(index=99)),
    ("get_360_frame",lambda r:r["result"].update(view_version="wrong")),
    ("compute_tactical_metrics",lambda r:r["result"].update(metric_version="wrong")),
    ("compute_tactical_metrics",lambda r:r["result"]["metrics"]["nearest_observed_defender_distance"].update(unit="metres")),
    ("render_tactical_storyboard",lambda r:r["result"].update(png_sha256="invented")),
    ("render_tactical_storyboard",lambda r:r["result"]["ordered_panels"][0].update(metric_digest="0"*64)),
    ("render_tactical_storyboard",lambda r:r["result"]["ordered_panels"][0]["source"].update(index=99)),
])
def test_mixed_or_unavailable_original_artifact_summaries_fail_closed(setup, monkeypatch, tool_name, change):
    host, service, _, _ = setup
    fault(service,monkeypatch,tool_name,change)
    fail(run(host),"INCONSISTENT_TOOL_EVIDENCE")


@pytest.mark.parametrize("target", ["source", "corpus", "index"])
def test_provider_corpus_and_index_failures_are_not_partial_success(setup, monkeypatch, target):
    host, _, _, root = setup
    if target == "source":
        def broken(): raise mcp_tools.data.DataAccessError("private-system-path-sentinel")
        monkeypatch.setattr(mcp_tools.data,"list_supported_matches",broken)
    elif target == "corpus":
        p=next((root/".local_corpus/sources").glob("*/originals/*.xml")); p.write_bytes(b"corrupt")
    else:
        p=next((root/".local_corpus/indices").glob("*/index.json")); p.unlink()
    result = run(host); fail(result)
    assert "private-system-path-sentinel" not in json.dumps(result)


def test_fabricated_literature_citation_never_becomes_evidence(setup, monkeypatch):
    host, _, _, _ = setup
    original=local_case.search_tactical_literature_local
    def fabricated(*a,**k):
        result=original(*a,**k); result["results"][0]["doi"]="10.9999/fake"; return result
    monkeypatch.setattr(local_case,"search_tactical_literature_local",fabricated)
    fail(run(host),"FABRICATED_CITATION")


def test_no_match_is_explicit_and_not_a_claim_of_support(setup):
    result=run(setup[0],literature_query="xylophonequasar")
    assert result["literature"]["status"] == "NO_MATCH" and result["literature"]["citations"] == []
    assert "LITERATURE_NO_MATCH" in result["unavailable_information"]


def test_source_safe_serialization_and_silent_stdout(setup, capsys):
    result=run(setup[0]); encoded=json.dumps(result)
    for forbidden in ('"location"','"freeze_frame"','"visible_area"','"observed_players"','"png"','"base64"',
                      '"text":','"context":','"prompt":',"Synthetic paragraph","121.987654","84.123456"):
        assert forbidden not in encoded
    assert not capsys.readouterr().out
