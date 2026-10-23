"""Invented, project-owned journals test replay, never simulate real execution.

The execution-kind enum is a synthetic format fixture, not evidence of a model
run. Tracked metadata pins separately protect the actual historical experiment.
"""
from copy import deepcopy
import json
from pathlib import Path
import socket
import subprocess
import urllib.request

import pytest
import requests

import smoke_grounded_answer_recovery as smoke
from tacticscopilot.ai.document_extraction import config_hash, sha256
from tacticscopilot.ai.local_llm_context import LocalOllama


@pytest.fixture(autouse=True)
def offline_only(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("OFFLINE_SYNTHETIC_TEST_ONLY")
    for owner, name in ((socket.socket,"connect"),(urllib.request,"urlopen"),
                        (requests.sessions.Session,"request"),(subprocess,"Popen"),
                        (LocalOllama,"__init__"),(LocalOllama,"generate")):
        monkeypatch.setattr(owner,name,forbidden)


def rehash(report):
    report["audit_id"]=config_hash({k:v for k,v in report.items() if k!="audit_id"})


def expected_summary(n, supported, facts):
    return {"questions":n,"completed_genuine_generations":n,"valid_structured_outputs":n,
        "correct_intents":n,"correct_panels":n,"supported_questions":supported,"supported_complete":supported,
        "unsupported_questions":n-supported,"unsupported_safe_abstentions":n-supported,
        "numeric_facts_published":facts,"model_errors":0,"abstention_reasons":{"SYNTHETIC_UNSUPPORTED":n-supported},
        "host_policy_rejections":0,"new_records":n,"reused_records":0,"unsafe_publications":0,"generation_seconds":float(n)}


@pytest.fixture
def journal():
    pre={"model":"PROJECT_OWNED_SYNTHETIC_IDENTITY","weights_sha256":"a"*64,"nested":{"layers":["synthetic-layer"]}}
    live={**deepcopy(pre),"process_id":42,"cloud_disable_log_confirmed":True}
    rows=[];records=[];questions=[]
    # Independently specified five original and six probe fact occurrences.
    for i,count in enumerate((1,1,3,0,0,0,0,0,0,1,1,3,1,0,0,0,0)):
        qid=f"synthetic-{i}";claims=[f"synthetic-fact-{i}-{j}" for j in range(count)]
        intent=smoke.a.HULL if count==3 else smoke.a.COUNT if count else smoke.a.TACTICAL
        panel="ALL_THREE" if count==3 else "T0" if count else "NONE"
        q={"id":qid,"question":f"Invented project-owned question {i}","intent":intent,"panel":panel,
            "claims":claims,"publish":bool(count),"set":"original_development" if i<9 else "development_probe"}
        questions.append(q)
        raw=json.dumps({"intent":intent,"panel":panel})
        request={"messages":[{"role":"system","content":"Synthetic fixture only"},{"role":"user","content":q["question"]}]}
        facts=[{"claim_id":cid,"panel":"T0","metric_key":"SYNTHETIC_MEASUREMENT","value":7,"unit":"synthetic_units",
            "source":{"id":"invented-source"},"evidence_ids":["invented-evidence"],
            "validation":{"status":"VERIFIED_DETERMINISTIC_FACT"}} for cid in claims]
        result={"status":"VERIFIED_FACTS_WITH_LIMITATIONS" if count else "ABSTAIN",
            "reason":"SYNTHETIC_VERIFIED" if count else "SYNTHETIC_UNSUPPORTED","facts":facts,
            "external_ai_transmission":"NOT_AUTHORIZED","source_review_status":"REVIEW_REQUIRED",
            "benchmark_status":"NOT_ASSESSED","strict_screen":"REJECT","omitted_mathematical_paragraphs":80}
        generation={"request_sha256":config_hash(request),"output_sha256":sha256(raw.encode()),
            "execution_kind":"GENUINE_OWNED_LOCAL_OLLAMA","eval_count":10,"prompt_eval_count":20,"duration_seconds":1.0}
        rec={"model":deepcopy(live),"configuration":{"scope":"SYNTHETIC_TEST_ONLY"},"inventory_id":"synthetic-inventory",
            "generation":generation,"request":request,"raw_response":raw,"safe_result":result,
            "human_review":"PENDING","external_ai_transmission":"NOT_AUTHORIZED"}
        records.append(rec)
        rows.append({"question_id":qid,"set":q["set"],"expected_publish":bool(count),"actual_intent":intent,"actual_panel":panel,
            "structured_valid":True,"correct_intent":True,"correct_panel":True,"completed_genuine_generation":True,
            "status":result["status"],"reason":result["reason"],"generation":{**generation,"private_record_id":config_hash(rec)},
            "resumed_record":False,"supported_complete":bool(count),"unsupported_safe_abstention":not count,
            "unsafe_publication":False,"published_facts":[{k:v for k,v in f.items() if k!="validation"} for f in facts],
            "numeric_verdicts":["VERIFIED_DETERMINISTIC_FACT"]*count,"safe_result_sha256":config_hash(result)})
    spec={"model":deepcopy(pre),"fixture":{"questions":questions}}
    spec["specification_id"]=config_hash(spec)
    published=deepcopy(spec);published["model"]=deepcopy(live)
    report={"frozen_specification":published,"specification_id":spec["specification_id"],"model":live,
        "conditions":[{"configuration":{"scope":"SYNTHETIC_TEST_ONLY"},"records":rows,"targets_passed":True,
            "original":expected_summary(9,3,5),"probe":expected_summary(8,4,6)}],
        "inventory_id":"synthetic-inventory","human_reviews_completed":0,"external_ai_transmission":"NOT_AUTHORIZED",
        "scientific_review":"REVIEW_REQUIRED","benchmark_status":"NOT_ASSESSED","strict_screen":"REJECT",
        "chunks":87,"omitted_mathematical_paragraphs":80}
    rehash(report)
    return report,spec,records


def test_pre_start_identity_is_deeply_copied():
    identity={"model":"SYNTHETIC","nested":{"layers":["one"]}}
    frozen=smoke.snapshot_model_identity(identity)
    assert frozen==identity and frozen is not identity and frozen["nested"] is not identity["nested"]
    identity.update(process_id=42,cloud_disable_log_confirmed=True)
    identity["nested"]["layers"].append("two")
    assert frozen=={"model":"SYNTHETIC","nested":{"layers":["one"]}}


def test_snapshot_hash_survives_start_generate_and_stop():
    identity={"model":"SYNTHETIC"}
    spec={"model":smoke.snapshot_model_identity(identity)};sid=config_hash(spec)
    for mutation in ({"process_id":42},{"cloud_disable_log_confirmed":True},{"synthetic_state":"stopped"}):
        identity.update(mutation)
        assert config_hash(spec)==sid


def test_original_alias_defect_is_reproduced(journal):
    report,spec,records=journal
    assert config_hash({k:v for k,v in report["frozen_specification"].items() if k!="specification_id"})!=spec["specification_id"]
    assert smoke.verify_frozen_audit(report,spec,records,allow_original_alias=True)["records_authenticated"]==17
    with pytest.raises(ValueError,match="FROZEN_SPECIFICATION_MISMATCH"):
        smoke.verify_frozen_audit(report,spec,records)


def test_correction_preserves_all_records_facts_runtime_and_rights(journal,capsys):
    report,spec,records=journal;before=deepcopy(journal)
    corrected=smoke.correct_frozen_specification(report,spec,records)
    assert journal==before
    assert corrected["frozen_specification"]==spec
    assert corrected["audit_id"]==config_hash({k:v for k,v in corrected.items() if k!="audit_id"})
    assert corrected["audit_id"]!=report["audit_id"]
    assert corrected["specification_correction"]["original_audit_id"]==report["audit_id"]
    assert corrected["model"]==report["model"] and corrected["model"]["process_id"]==42
    for key in report.keys()-{"frozen_specification","audit_id"}:
        assert corrected[key]==report[key]
    replay=smoke.verify_frozen_audit(corrected,spec,records)
    assert replay["fact_occurrences_preserved"]==11 and replay["new_inference_calls"]==0
    assert capsys.readouterr().out==""
    assert not {"raw_response","request","safe_result","facts"}.intersection(replay)


@pytest.mark.parametrize("kind",("saved-spec","audit-hash","extra-model-field","runtime-confirmation","record-substitution",
    "duplicate-record","duplicate-row","generation-time","published-value","output-hash","source-review","rights",
    "benchmark","human-review","omissions","summary","intent","fact-verdict","question"))
def test_corruption_fails_closed(journal,kind):
    report,spec,records=journal
    corrected=smoke.correct_frozen_specification(report,spec,records)
    row=corrected["conditions"][0]["records"][0]
    if kind=="saved-spec":spec["model"]["weights_sha256"]="b"*64
    elif kind=="audit-hash":corrected["audit_id"]="0"*64
    elif kind=="extra-model-field":corrected["frozen_specification"]["model"]["invented"]=True
    elif kind=="runtime-confirmation":corrected["model"]["cloud_disable_log_confirmed"]=False
    elif kind=="record-substitution":records[0]["model"]["weights_sha256"]="b"*64
    elif kind=="duplicate-record":records[0]=deepcopy(records[1])
    elif kind=="duplicate-row":row["generation"]["private_record_id"]=corrected["conditions"][0]["records"][1]["generation"]["private_record_id"]
    elif kind=="generation-time":row["generation"]["duration_seconds"]=99
    elif kind=="published-value":row["published_facts"][0]["value"]=999
    elif kind=="output-hash":row["generation"]["output_sha256"]="0"*64
    elif kind=="source-review":corrected["scientific_review"]="VERIFIED"
    elif kind=="rights":corrected["external_ai_transmission"]="AUTHORIZED"
    elif kind=="benchmark":corrected["strict_screen"]="PASS"
    elif kind=="human-review":corrected["human_reviews_completed"]=1
    elif kind=="omissions":corrected["omitted_mathematical_paragraphs"]=0
    elif kind=="summary":corrected["conditions"][0]["probe"]["numeric_facts_published"]=7
    elif kind=="intent":row["actual_intent"]=smoke.a.UNKNOWN
    elif kind=="fact-verdict":row["numeric_verdicts"]=["TRACEABLE_SEMANTIC_REVIEW_REQUIRED"]
    elif kind=="question":row["question_id"]="substituted"
    if kind!="audit-hash":rehash(corrected)
    with pytest.raises(ValueError):smoke.verify_frozen_audit(corrected,spec,records)


def test_tracked_audit_pins_original_seventeen_outputs_and_eleven_facts():
    report=json.loads((Path(__file__).resolve().parents[1]/"corpus/local_grounded_answer_recovery_audit.json").read_text(encoding="utf-8"))
    assert config_hash({k:v for k,v in report.items() if k!="audit_id"})==report["audit_id"]
    frozen=report["frozen_specification"]
    assert config_hash({k:v for k,v in frozen.items() if k!="specification_id"})==report["specification_id"]=="427d22ff1e8cb47cff785edabbc1f51411e5bdfbd8e22f15e4162454e20f2d64"
    assert not {"process_id","cloud_disable_log_confirmed"}.intersection(frozen["model"])
    assert report["model"]["cloud_disable_log_confirmed"] is True
    # Independently captured from approved commit 3968f8c before correction.
    assert config_hash(report["conditions"])=="2d948d40a5964f58b8b8a210b6886600a2deef373acfa7373b127fe3e9514732"
    unchanged={k:v for k,v in report.items() if k not in {"audit_id","frozen_specification","specification_correction"}}
    assert config_hash(unchanged)=="c255840a3ceb38acf2d3bad999b107de0cc6a1ffa4923bc7326477b67d00b4a9"
    rows=report["conditions"][0]["records"]
    assert len(rows)==17 and len({r["generation"]["private_record_id"] for r in rows})==17
    assert sum(len(r["published_facts"]) for r in rows)==11
    assert report["specification_correction"]["original_audit_id"]=="12060f067d3ce8552455f2e5b0e9c17670c448229f614ec9e0a64ad1a821b82d"


def test_missing_private_history_never_routes_to_live_runner(monkeypatch,tmp_path,capsys):
    monkeypatch.setattr(smoke,"run",lambda:pytest.fail("LIVE_RUNNER_FORBIDDEN"))
    monkeypatch.setattr(smoke,"ROOT",tmp_path)
    monkeypatch.setattr(smoke,"LocalCorpusStore",lambda root:None)
    with pytest.raises(FileNotFoundError):smoke.offline_replay()
    assert capsys.readouterr().out==""


def test_saved_snapshot_roundtrip_hash(tmp_path):
    identity={"model":"SYNTHETIC","layers":[{"sha256":"a"*64}]}
    spec={"model":smoke.snapshot_model_identity(identity)}
    spec["specification_id"]=config_hash(spec)
    path=tmp_path/"synthetic-specification.json"
    path.write_text(json.dumps(spec),encoding="utf-8")
    identity["layers"][0]["sha256"]="b"*64
    identity.update(process_id=42,cloud_disable_log_confirmed=True)
    saved=json.loads(path.read_text(encoding="utf-8"))
    assert config_hash({k:v for k,v in saved.items() if k!="specification_id"})==saved["specification_id"]
    assert saved==spec and "process_id" not in saved["model"]
