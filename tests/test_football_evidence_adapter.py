"""Independently specified synthetic football only; no real records or network."""
from copy import deepcopy
from dataclasses import FrozenInstanceError, asdict, replace
from hashlib import sha256
import ast
import json
from pathlib import Path
import shutil
import subprocess

import pytest

import test_mcp_tools as fixtures
from tacticscopilot import mcp_tools, storyboard
from tacticscopilot.ai import evidence_contracts as c
from tacticscopilot.ai.claim_validation import validate_claim
from tacticscopilot.integration import football_evidence_adapter as a
from tacticscopilot.integration.local_case import LocalCaseHost
from tacticscopilot.ai.literature_evidence_adapter import TrustedLiteratureCorpus
from test_local_joint_integration import corpus_base

CID = "10:1:00000000-0000-4000-8000-000000000002"
UID = CID.split(":")[2]


@pytest.fixture
def setup(monkeypatch):
    fixtures.block_network(monkeypatch)
    for name in ("urllib.request.urlopen", "tacticscopilot.ai.document_ingestion.download",
                 "tacticscopilot.ai.local_llm_context.LocalOllama.__init__",
                 "tacticscopilot.ai.local_llm_context.LocalOllama.generate"):
        monkeypatch.setattr(name, lambda *a,**k: pytest.fail("Network/article/model forbidden"))
    source = fixtures.fixture_source()
    for event, frame, x in zip(source[1][1:], source[2], (50,65,105)):
        event["location"] = [x,40]
        # Distances: 5, 6, sqrt(52). Triangle legs 3 and 4 -> area 6.
        # Two keepers are observed; last row is outside camera AND pitch.
        frame["freeze_frame"] = [
            dict(location=[x,40],actor=True,teammate=True,keeper=False),
            dict(location=[x+3,44],actor=False,teammate=False,keeper=False),
            dict(location=[x+6,40],actor=False,teammate=False,keeper=False),
            dict(location=[x+6,44],actor=False,teammate=False,keeper=False),
            dict(location=[30,30],actor=False,teammate=True,keeper=True),
            dict(location=[110,40],actor=False,teammate=False,keeper=True),
            dict(location=[130.123456,90.654321],actor=False,teammate=False,keeper=False)]
    fixtures.install_source(monkeypatch,source)
    # Explicit test origin. The production public interface has no origin/pin
    # override and does not claim this invented gate is authentic real football.
    monkeypatch.setattr(a,"_ORIGIN","SYNTHETIC_TEST")
    service = mcp_tools.FootballTools()
    return a.TrustedFootballArtifacts(service), service, source


def build(setup, **kwargs):
    args = {"event_uuids":(UID,)} | kwargs
    if "candidate_id" in kwargs: args.pop("event_uuids",None)
    return a.build_authenticated_football_registry(setup[0],10,**args)


def claim(bundle, key="nearest_observed_defender_distance", value=5):
    record = next(r for r in bundle.records() if r["category"] == "METRIC" and r["payload"]["metric_key"] == key)
    p = record["payload"]
    kind = next(k for k,v in a.METRIC_CLAIMS.items() if v == key)
    return {"schema_version":a.CLAIM_VERSION,"claim_id":"known-number","kind":kind,"scope":a.SCOPES[kind],
            "target":deepcopy(p["source"]),"references":[p["data_ref"],c.evidence_reference(record)],
            "unit":p["unit"],"value":value}


def test_independent_count_distance_triangle_and_source_join(setup):
    bundle = build(setup)
    data = next(r for r in bundle.records() if r["category"] == "DATA")["payload"]
    assert data["source"]["event_uuid"] == UID and data["source"]["index"] == 2
    assert data["observed_source_rows"] == [0,1,2,3,4,5]
    assert data["defending_outfield_rows"] == [1,2,3] and data["actor_source_row"] == 0
    for key, value in (("observed_defending_outfield_count",3),
                       ("nearest_observed_defender_distance",5), ("observed_defending_cohort_hull_area",6)):
        result = a.validate_authenticated_football_claim(claim(bundle,key,value),bundle)
        assert result["status"] == "VERIFIED_DETERMINISTIC_FACT"
        assert result["supported_deterministic_value"]["value"] == value
        assert "SYNTHETIC_TEST_EVIDENCE" in result["warnings"]


def test_source_fingerprints_and_camera_view_provenance(setup):
    bundle = build(setup); records = bundle.records(); p = records[0]["payload"]
    source = setup[2]
    raw_events = [{k:v for k,v in r.items() if k != "match_id"} for r in source[1]]
    independently_encoded = json.dumps(raw_events,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
    assert p["events_sha256"] == sha256(independently_encoded).hexdigest()
    polygon = [[0,0],[120,0],[120,80],[0,80],[0,0]]
    assert p["visible_region_sha256"] == sha256(json.dumps(polygon,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    meta = bundle.authentication_metadata()
    assert not meta["raw_http_bytes_retained"] and meta["source_hash_kind"] == "CANONICAL_PINNED_JSON_RECORDS_NOT_HTTP_BYTES"
    assert set(records[0]["warnings"]) == {"OUTSIDE_CAMERA","OUTSIDE_PITCH"}
    assert meta["panels"][0]["metric_contracts"]["nearest_observed_defender_distance"]["definition"].startswith("min over d in D")


def test_full_metric_digest_matches_actual_original_producer(setup, monkeypatch):
    original = a.metrics.compute_panel_metrics; encoded=[]
    def capture(v):
        result=original(v)
        encoded.append(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode())
        return result
    monkeypatch.setattr(a.metrics,"compute_panel_metrics",capture)
    bundle=build(setup)
    expected=sha256(encoded[0]).hexdigest()
    assert {r["payload"]["metric_sha256"] for r in bundle.records() if r["category"] == "METRIC"} == {expected}


@pytest.mark.parametrize("value",[4.999999999999999,5.000000000000001,4,6])
def test_wrong_value_has_no_numeric_tolerance(setup,value):
    bundle=build(setup)
    assert a.validate_authenticated_football_claim(claim(bundle,value=value),bundle)["status"] == "CONTRADICTORY_EVIDENCE"


@pytest.mark.parametrize("field,value,expected",[
    ("unit","metres","UNSUPPORTED_EVIDENCE_SCOPE"),
    ("event_uuid","00000000-0000-4000-8000-000000000099","INVALID_PROVENANCE"),
    ("actor_team_id",99,"INVALID_PROVENANCE"),
    ("dataset_revision","0"*40,"INVALID_PROVENANCE"),
    ("match_id",11,"INVALID_PROVENANCE"),
])
def test_wrong_unit_and_source_identities(setup,field,value,expected):
    bundle=build(setup); proposed=claim(bundle)
    if field=="unit": proposed[field]=value
    else: proposed["target"][field]=value
    assert a.validate_authenticated_football_claim(proposed,bundle)["status"]==expected


@pytest.mark.parametrize("scope",["WHOLE_TEAM","NEAREST_ACTUAL_DEFENDER","PRESSURE_OR_ABSENCE",
    "CONTINUOUS_TRACKING","PERSISTENT_PLAYER_IDENTITY","UNOBSERVED_PLAYER_ABSENCE",
    "PASSING_LANE_CERTAINTY","EVENT_CAUSATION","CROSS_PANEL_TRAJECTORY"])
def test_unsupported_scopes_never_inherit_numeric_agreement(setup,scope):
    bundle=build(setup); proposed=claim(bundle); proposed["scope"]=scope
    assert a.validate_authenticated_football_claim(proposed,bundle)["status"]=="UNSUPPORTED_EVIDENCE_SCOPE"


@pytest.mark.parametrize("field",["fingerprint","source_version","evidence_id"])
def test_substituted_reference_cannot_supply_own_trust(setup,field):
    bundle=build(setup); proposed=claim(bundle)
    proposed["references"][1][field] = "METRIC:"+"0"*64 if field=="evidence_id" else "0"*64
    assert a.validate_authenticated_football_claim(proposed,bundle)["status"] == "INVALID_PROVENANCE"


@pytest.mark.parametrize("tamper",["rows","camera","data_ref","metric_digest","source_revision","actor_team"])
def test_tampered_records_fail_original_trusted_pins(setup,tamper):
    bundle=build(setup); records=bundle.records()
    pins={r["evidence_id"]:r["evidence_id"].split(":")[1] for r in records}
    data=next(r for r in records if r["category"]=="DATA"); metric=next(r for r in records if r["category"]=="METRIC")
    if tamper=="rows": data["payload"]["defending_outfield_rows"]=[2,3]
    if tamper=="camera": data["payload"]["visible_region_sha256"]="0"*64
    if tamper=="data_ref": metric["payload"]["data_ref"]["evidence_id"]="DATA:"+"0"*64
    if tamper=="metric_digest": metric["payload"]["metric_sha256"]="0"*64
    if tamper=="source_revision": data["payload"]["source"]["dataset_revision"]="0"*40
    if tamper=="actor_team": data["payload"]["source"]["actor_team_id"]=999
    with pytest.raises(c.ContractError): c.EvidenceRegistry(records,pins)
    assert a.validate_authenticated_football_claim(claim(bundle),bundle)["status"] == "VERIFIED_DETERMINISTIC_FACT"


def test_missing_frame_is_unavailable_data_not_zero(setup):
    setup[2][2].pop(0)
    bundle=build(setup)
    assert len(bundle.records())==1
    data=bundle.records()[0]
    assert data["payload"]["observation_status"]=="FRAME_MISSING" and data["payload"]["frame_reference"] is None
    proposed={"schema_version":a.CLAIM_VERSION,"claim_id":"missing-frame","kind":"OBSERVED_PLAYER_COUNT",
        "scope":"CAMERA_OBSERVED_ROWS","target":data["payload"]["source"],"references":[c.evidence_reference(data)],
        "value":0,"unit":"observed_rows"}
    assert a.validate_authenticated_football_claim(proposed,bundle)["status"]=="INSUFFICIENT_EVIDENCE"


def test_genuine_zero_and_null_metric_are_separate(setup):
    setup[2][2][0]["freeze_frame"]=setup[2][2][0]["freeze_frame"][:1]
    bundle=build(setup)
    assert a.validate_authenticated_football_claim(claim(bundle,"observed_defending_outfield_count",0),bundle)["status"]=="VERIFIED_DETERMINISTIC_FACT"
    assert a.validate_authenticated_football_claim(claim(bundle,value=0),bundle)["status"]=="INSUFFICIENT_EVIDENCE"
    records=[r for r in bundle.records() if r["category"]=="METRIC"]
    assert sum(r["payload"]["value"] is None for r in records)==2
    assert sum(x["validation"] is None for x in bundle.safe_summary()["numeric_claims"])==2


@pytest.mark.parametrize("change",["missing_actor","orientation","excluded_actor"])
def test_uncertain_actor_context_blocks_arithmetic(setup,change):
    frame=setup[2][2][0]; actor=frame["freeze_frame"][0]
    if change=="missing_actor": actor["actor"]=False
    if change=="orientation": actor["location"]=[70,40]  # reflection of source actor [50,40]
    if change=="excluded_actor": actor["location"]=[130,90]
    bundle=build(setup)
    assert a.validate_authenticated_football_claim(claim(bundle),bundle)["status"]=="INSUFFICIENT_EVIDENCE"
    assert any(w in bundle.records()[0]["warnings"] for w in ("ACTOR_COUNT","POSSIBLE_ORIENTATION","ACTOR_NOT_OBSERVED"))


def test_contradictory_actor_classification_fails_closed_exact_schema(setup):
    setup[2][2][0]["freeze_frame"][0]["teammate"]=False
    with pytest.raises(a.FootballEvidenceError,match="FOOTBALL_EVIDENCE_CONTRACT_INCOMPATIBLE"):
        build(setup)


@pytest.mark.parametrize("change",["raw_source","duplicate_frame","wrong_match","wrong_uuid"])
def test_source_authority_precedes_hashing(setup,monkeypatch,change):
    provider,service,source=setup
    service.invoke("find_transition_events",{"match_id":10})
    if change=="raw_source": source[1][1]["location"][0]+=1  # original cached records must not match changed gate
    if change=="duplicate_frame": service._cache[10]["frames"].append(deepcopy(service._cache[10]["frames"][0]))
    if change=="wrong_match": service._cache[10]["events"][1]["match_id"]=11
    if change=="wrong_uuid": service._cache[10]["frames"][0]["event_uuid"]=source[1][2]["id"]
    with pytest.raises(a.FootballEvidenceError,match="SOURCE_INTEGRITY"): build(setup)


def test_immutable_registry_safe_copies_and_no_source_exports(setup):
    bundle=build(setup); original=bundle.records(); changed=bundle.records()
    changed[0]["payload"]["observed_source_rows"].clear()
    assert bundle.records()==original
    with pytest.raises(FrozenInstanceError): bundle.registry=None
    with pytest.raises(a.FootballEvidenceError): a.AuthenticatedFootballRegistry([], {})
    with pytest.raises(TypeError): a.build_authenticated_football_registry(setup[0],10,event_uuids=(UID,),trusted_fingerprints={})
    encoded=json.dumps(bundle.safe_summary())
    for forbidden in ('"location"','"freeze_frame"','"visible_area"','"camera_polygon"','"png"','"base64"',"130.123456","90.654321"):
        assert forbidden not in encoded
    assert a.validate_authenticated_football_claim(claim(bundle),object())["status"]=="INVALID_PROVENANCE"


def test_host_accessor_not_mcp_and_does_not_mutate_original(setup):
    provider,service,source=setup; before=deepcopy(source)
    artifacts=service.authenticated_local_artifacts(10,event_uuids=(UID,))
    artifacts.events[0]["location"][0]=999
    assert service.authenticated_local_artifacts(10,event_uuids=(UID,)).events[0]["location"]==[50,40]
    assert not service.invoke("authenticated_local_artifacts",{"match_id":10})["ok"]
    assert len(mcp_tools.TOOL_NAMES)==5 and source==before


def test_genuine_local_renderer_and_panel_traceability(setup):
    bundle=build(setup,candidate_id=CID,include_visual=True)
    assert len(bundle.records())==13
    visual=next(r for r in bundle.records() if r["category"]=="VISUAL")
    data=[r for r in bundle.records() if r["category"]=="DATA"]
    assert [p["source"]["index"] for p in visual["payload"]["panels"]]==[2,3,4]
    assert [p["label"] for p in visual["payload"]["panels"]]==["T0","T1","T2"]
    assert visual["payload"]["panels"][0]["camera_polygon_sha256"]==data[0]["payload"]["visible_region_sha256"]
    proposed={"schema_version":a.CLAIM_VERSION,"claim_id":"inspect-pixels","kind":"PANEL_OBSERVATION",
        "scope":"ONE_PANEL_OBSERVATION","target":{"source":data[0]["payload"]["source"],"panel":"T0"},
        "references":[c.evidence_reference(data[0]),c.evidence_reference(visual)],
        "statement":"Pixel interpretation still needs a human review."}
    assert a.validate_authenticated_football_claim(proposed,bundle)["status"]=="TRACEABLE_SEMANTIC_REVIEW_REQUIRED"
    assert bundle.authentication_metadata()["prior_strict_status"]=="REJECT"  # only 3 observed defenders


@pytest.mark.parametrize("change",["image","camera","metric","event","view","version"])
def test_visual_substitution_retains_valid_data_metrics_without_visual(setup,monkeypatch,change):
    original=storyboard.render_storyboard
    def changed(*args,**kwargs):
        image=original(*args,**kwargs); p=deepcopy(image.provenance); png=image.png
        if change=="image": png=png+b"tamper"
        if change=="camera": p["panels"][0]["camera_polygon_sha256"]="0"*64
        if change=="metric": p["panels"][0]["metric_sha256"]="0"*64
        if change=="event": p["panels"][0]["source"]["event_uuid"]="00000000-0000-4000-8000-000000000099"
        if change=="view": p["panels"][0]["view_sha256"]="0"*64
        if change=="version": p["renderer_version"]="unknown"
        return storyboard.StoryboardResult(png,p,image.warnings)
    monkeypatch.setattr(storyboard,"render_storyboard",changed)
    bundle=build(setup,candidate_id=CID,include_visual=True)
    assert bundle.authentication_metadata()["visual"]["status"]=="UNAVAILABLE"
    assert all(r["category"]!="VISUAL" for r in bundle.records())
    assert a.validate_authenticated_football_claim(claim(bundle),bundle)["status"]=="VERIFIED_DETERMINISTIC_FACT"


def test_deterministic_repeated_source_registry_and_safe_metadata(setup):
    first=build(setup); again=build(setup)
    assert first.records()==again.records() and first.safe_summary()==again.safe_summary()


def test_wrong_metric_rows_and_versions_rejected_before_registry(setup,monkeypatch):
    original=a.metrics.compute_panel_metrics
    def wrong(view):
        result=original(view); result["metric_version"]="changed"; return result
    monkeypatch.setattr(a.metrics,"compute_panel_metrics",wrong)
    with pytest.raises(a.FootballEvidenceError,match="METRIC_BINDING_MISMATCH"): build(setup)


def test_explicit_local_host_summary_is_separate_and_failure_is_safe(setup,monkeypatch):
    # This method deliberately needs no corpus or private cache access.
    host=object.__new__(LocalCaseHost); host._football=setup[1]
    result=host.authenticated_football_summary(10,CID,include_visual=False)
    assert len(result["numeric_claims"])==9 and result["benchmark_status"]=="NOT_ASSESSED"
    def fail(*args,**kwargs): raise mcp_tools.ToolFailure("SOURCE_INTEGRITY")
    monkeypatch.setattr(setup[1],"authenticated_local_artifacts",fail)
    result=host.authenticated_football_summary(10,CID)
    assert result["status"]=="UNAVAILABLE" and not result["numeric_claims"]


def test_opt_in_host_keeps_original_response_fields(setup,monkeypatch):
    host=object.__new__(LocalCaseHost); host._football=setup[1]
    original={"status":"AVAILABLE_WITH_LIMITATIONS","football_registry_status":"NOT_CONSTRUCTED_MISSING_AUTHENTICATED_ARTIFACTS",
              "football_claim_verdict":None,"benchmark_status":"NOT_ASSESSED"}
    monkeypatch.setattr(host,"run",lambda *a,**k:deepcopy(original))
    monkeypatch.setattr(host,"authenticated_football_summary",lambda *a,**k:{"status":"UNAVAILABLE","error":{"code":"SOURCE_UNAVAILABLE"},"numeric_claims":[]})
    result=host.run_with_authenticated_football(10,CID,"observations")
    summary=result.pop("authenticated_football_verification")
    assert result==original and summary["status"]=="UNAVAILABLE"


@pytest.mark.parametrize("arguments",[
    {}, {"event_uuids":[]}, {"event_uuids":[UID,UID]}, {"event_uuids":[{}]},
    {"event_uuids":["invalid"]}, {"event_uuids":[UID]*4}, {"candidate_id":"bad"},
    {"candidate_id":"11:1:"+UID}, {"event_uuids":[UID],"candidate_id":CID},
])
def test_invalid_source_identifiers_fail_before_retrieval(setup,monkeypatch,arguments):
    def forbidden(*a): pytest.fail("Invalid identifiers reached source")
    monkeypatch.setattr(setup[1],"_load",forbidden)
    with pytest.raises(a.FootballEvidenceError,match="INVALID_INPUT"):
        setup[0].build(10,**arguments)


def test_mixed_or_reordered_snapshots_rejected(setup):
    uids=[e["id"] for e in setup[2][1][1:]]
    with pytest.raises(a.FootballEvidenceError,match="INCOMPATIBLE_SNAPSHOTS"):
        build(setup,event_uuids=tuple(reversed(uids)))
    setup[2][1][2]["team"]["id"]=7
    with pytest.raises(a.FootballEvidenceError,match="INCOMPATIBLE_SNAPSHOTS"):
        a.build_authenticated_football_registry(a.TrustedFootballArtifacts(),10,event_uuids=tuple(uids))


def test_metric_row_classification_substitution_rejected(setup,monkeypatch):
    original=a.metrics.compute_panel_metrics
    def wrong(view):
        result=original(view)
        result["metrics"]["nearest_observed_defender_distance"]["required_source_rows"]["defenders"]=[1,2,4]
        return result
    monkeypatch.setattr(a.metrics,"compute_panel_metrics",wrong)
    with pytest.raises(a.FootballEvidenceError,match="FOOTBALL_EVIDENCE_CONTRACT_INCOMPATIBLE"): build(setup)


def test_unavailable_source_safe_code_no_fallback(setup,monkeypatch):
    def fail(*a): raise mcp_tools.requests.ConnectionError("private-path-and-secret-sentinel")
    monkeypatch.setattr(mcp_tools,"_pinned_raw",fail)
    with pytest.raises(a.FootballEvidenceError,match="^SOURCE_UNAVAILABLE$"): build(setup)


def test_original_mcp_methods_schemas_and_scientific_files_unchanged():
    baseline="a5acc360cdb6f759eb47acc8877339d67b51555d"
    for p in ("src/tacticscopilot/mcp_server.py","src/tacticscopilot/ai/evidence_contracts.py",
              "src/tacticscopilot/ai/claim_validation.py","src/tacticscopilot/metrics.py",
              "src/tacticscopilot/evidence_view.py","src/tacticscopilot/storyboard.py",
              "src/tacticscopilot/selection.py","src/tacticscopilot/spatial.py"):
        assert Path(p).read_bytes().replace(b"\r\n",b"\n")==subprocess.check_output(["git","show",baseline+":"+p])
    original=ast.parse(subprocess.check_output(["git","show",baseline+":src/tacticscopilot/mcp_tools.py"],text=True))
    current=ast.parse(Path("src/tacticscopilot/mcp_tools.py").read_text())
    def methods(tree):
        return {n.name:ast.dump(n,include_attributes=False) for cls in tree.body if isinstance(cls,ast.ClassDef)
                and cls.name=="FootballTools" for n in cls.body if isinstance(n,ast.FunctionDef)}
    before,after=methods(original),methods(current)
    assert all(after[name]==body for name,body in before.items())
    assert set(after)-set(before)=={"authenticated_local_artifacts"}


def test_real_local_host_composition_synthetic_sources(setup,tmp_path,corpus_base):
    root=tmp_path/"repo"; shutil.copytree(corpus_base,root)
    host=LocalCaseHost(setup[1],TrustedLiteratureCorpus(root))
    original=host.run(10,CID,"observations")
    enhanced=host.run_with_authenticated_football(10,CID,"observations")
    summary=enhanced.pop("authenticated_football_verification")
    assert enhanced==original and original["status"]=="AVAILABLE_WITH_LIMITATIONS"
    assert summary["status"]=="AUTHENTICATED_LOCAL_TYPED_EVIDENCE"
    assert all(row["validation"]["status"]=="VERIFIED_DETERMINISTIC_FACT" for row in summary["numeric_claims"])
    assert all(hit["validation"]["status"]=="TRACEABLE_SEMANTIC_REVIEW_REQUIRED" for hit in original["literature"]["citations"])


def test_invalid_polygon_fail_closed_not_fabricated_data(setup):
    setup[2][2][0]["visible_area"]=[0,0,120,80,120,0,0,80,0,0]
    with pytest.raises(a.FootballEvidenceError,match="EVIDENCE_VIEW_INVALID_VISIBILITY"): build(setup)


def test_missing_middle_preserves_other_panels_without_visual(setup):
    setup[2][2].pop(1)
    bundle=build(setup,candidate_id=CID,include_visual=True)
    assert len([r for r in bundle.records() if r["category"]=="DATA"])==3
    assert len([r for r in bundle.records() if r["category"]=="METRIC"])==6
    assert bundle.authentication_metadata()["visual"]=={"status":"UNAVAILABLE","reason":"SELECTED_FRAME_MISSING"}


@pytest.mark.parametrize("change",["value","unit","uuid"])
def test_opt_in_host_rejects_disagreement_with_original_case(setup,tmp_path,corpus_base,monkeypatch,change):
    root=tmp_path/"repo"; shutil.copytree(corpus_base,root)
    host=LocalCaseHost(setup[1],TrustedLiteratureCorpus(root))
    original=host.run(10,CID,"observations")
    altered=deepcopy(original); panel=altered["football_source"]["panels"][0]
    if change=="value": panel["metrics"]["nearest_observed_defender_distance"]["value"]=6
    if change=="unit": panel["metrics"]["nearest_observed_defender_distance"]["unit"]="metres"
    if change=="uuid": panel["source"]["event_uuid"]="00000000-0000-4000-8000-000000000099"
    monkeypatch.setattr(host,"run",lambda *a,**k:deepcopy(altered))
    result=host.run_with_authenticated_football(10,CID,"observations")
    summary=result.pop("authenticated_football_verification")
    assert result==altered and summary["status"]=="UNAVAILABLE"
    assert summary["error"]["code"]=="AUTHENTICATED_SNAPSHOT_MISMATCH" and not summary["numeric_claims"]


def test_fractional_coordinates_no_rotation_or_unit_conversion(setup):
    for row in setup[2][2][0]["freeze_frame"][:4]:
        row["location"]=[row["location"][0]+.25,row["location"][1]+.5]
    setup[2][1][1]["location"]=[50.25,40.5]
    bundle=build(setup)
    assert a.validate_authenticated_football_claim(claim(bundle,value=5),bundle)["status"]=="VERIFIED_DETERMINISTIC_FACT"
    assert a.validate_authenticated_football_claim(claim(bundle,"observed_defending_cohort_hull_area",6),bundle)["status"]=="VERIFIED_DETERMINISTIC_FACT"


def test_unknown_boolean_flag_is_not_silently_excluded(setup):
    setup[2][2][0]["freeze_frame"][-1]["keeper"]=None
    with pytest.raises(a.FootballEvidenceError,match="SOURCE_INTEGRITY"): build(setup)
