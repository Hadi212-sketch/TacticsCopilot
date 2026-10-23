"""Explicit controlled local inference; stdout contains only status/enum metadata.

Run with --live-local. Frozen original records are read, never regenerated.
Expected labels stay in evaluation/host policy, never in model requests.
Use --offline-replay for read-only historical authentication without Ollama.
"""
from collections import Counter
from contextlib import ExitStack
from copy import deepcopy
from dataclasses import asdict
import json
from pathlib import Path
import socket
import subprocess
import sys
from unittest.mock import patch
from urllib.parse import urlsplit
import warnings

import requests
from statsbombpy.api_client import NoAuthWarning
from test_local_grounded_answer import SCENARIOS as OLD_QUESTIONS
from tacticscopilot.ai import local_grounded_answer as old
from tacticscopilot.ai import local_grounded_intent as a
from tacticscopilot.ai.document_extraction import config_hash, sha256
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.local_llm_context import LocalOllama, file_hash, utcnow
from tacticscopilot.ai.retrieval_index import verify_corpus
from tacticscopilot.integration.local_case import create_local_host

ROOT=Path(__file__).resolve().parents[1]
BASELINE="da8fe52fa53339e93bf7171228f9e9c3612eb6fc"
PRIVATE="grounded_answer_recovery"
FIXTURE=ROOT/"tests/fixtures/grounded_answer_recovery.json"
MID=3869117
CID="3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674"


def read(path): return json.loads(path.read_text(encoding="utf-8"))


def snapshot_model_identity(identity):
    """Freeze pre-start metadata independently of the live backend dictionary."""
    return deepcopy(identity)


def verify_frozen_audit(report, specification, records, *, allow_original_alias=False):
    """Offline historical authentication only; never constructs a model backend.

    Private responses are inspected locally and never returned or printed. This
    authenticates recorded outcomes, not a fresh semantic or numeric evaluation.
    """
    def require(condition, code):
        if not condition: raise ValueError(code)
    def fingerprint(value, key):
        return config_hash({k:v for k,v in value.items() if k!=key})
    require(fingerprint(report,"audit_id")==report["audit_id"],"AUDIT_HASH_MISMATCH")
    sid=specification["specification_id"]
    require(fingerprint(specification,"specification_id")==sid==report["specification_id"],"SPECIFICATION_HASH_MISMATCH")
    require(not {"process_id","cloud_disable_log_confirmed"}.intersection(specification["model"]),"RUNTIME_FIELDS_IN_FROZEN_SPECIFICATION")
    published=deepcopy(report["frozen_specification"])
    if allow_original_alias:
        for key in ("process_id","cloud_disable_log_confirmed"):
            require(published["model"].pop(key)==report["model"][key],"RUNTIME_IDENTITY_MISMATCH")
    require(published==specification,"FROZEN_SPECIFICATION_MISMATCH")
    require({k:v for k,v in report["model"].items() if k not in ("process_id","cloud_disable_log_confirmed")}==specification["model"],"MODEL_IDENTITY_MISMATCH")
    require(report["model"]["cloud_disable_log_confirmed"] is True and type(report["model"]["process_id"]) is int,"RUNTIME_CONFIRMATION_MISSING")
    require(len(report["conditions"])==1,"UNEXPECTED_EXPERIMENT_CONDITIONS")
    condition=report["conditions"][0];rows=condition["records"];questions=specification["fixture"]["questions"]
    require(len(rows)==len(records)==len(questions)==17,"FROZEN_RECORD_COUNT_MISMATCH")
    pins={config_hash(record):record for record in records}
    require(len(pins)==17,"DUPLICATE_FROZEN_RECORD")
    require(len({r["generation"]["private_record_id"] for r in rows})==17,"DUPLICATE_AUDIT_RECORD")
    for row,q in zip(rows,questions):
        rid=row["generation"]["private_record_id"]
        require(rid in pins,"FROZEN_RECORD_SUBSTITUTED")
        record=pins[rid];g=record["generation"];result=record["safe_result"]
        require({k:v for k,v in row["generation"].items() if k!="private_record_id"}==g,"GENERATION_METADATA_CHANGED")
        require(record["model"]==report["model"] and record["configuration"]==condition["configuration"]
            and record["inventory_id"]==report["inventory_id"],"RECORD_IDENTITY_MISMATCH")
        require(config_hash(record["request"])==g["request_sha256"] and sha256(record["raw_response"].encode())==g["output_sha256"],"INPUT_OUTPUT_HASH_MISMATCH")
        require(record["request"]["messages"][1]["content"]==q["question"] and row["question_id"]==q["id"]
            and row["set"]==q["set"] and row["expected_publish"]==q["publish"],"QUESTION_BINDING_MISMATCH")
        parsed=a.parse_intent(record["raw_response"])
        require(parsed=={"intent":row["actual_intent"],"panel":row["actual_panel"]}
            and row["correct_intent"]==(parsed["intent"]==q["intent"])
            and row["correct_panel"]==(parsed["panel"]==q["panel"]) and row["structured_valid"],"INTENT_OUTCOME_CHANGED")
        require(config_hash(result)==row["safe_result_sha256"] and result["status"]==row["status"]
            and result["reason"]==row["reason"],"SAFE_RESULT_CHANGED")
        facts=[{k:f[k] for k in ("claim_id","panel","metric_key","value","unit","source","evidence_ids")} for f in result["facts"]]
        require(facts==row["published_facts"] and [f["claim_id"] for f in facts]==q["claims"],"PUBLISHED_FACTS_CHANGED")
        require(row["numeric_verdicts"]==[f["validation"]["status"] for f in result["facts"]]
            and all(v=="VERIFIED_DETERMINISTIC_FACT" for v in row["numeric_verdicts"]),"NUMERIC_VERDICT_CHANGED")
        require(record["human_review"]=="PENDING" and record["external_ai_transmission"]==result["external_ai_transmission"]=="NOT_AUTHORIZED"
            and result["source_review_status"]=="REVIEW_REQUIRED" and result["benchmark_status"]=="NOT_ASSESSED"
            and result["strict_screen"]=="REJECT" and result["omitted_mathematical_paragraphs"]==80,"RECORD_RESTRICTIONS_CHANGED")
        require(g["execution_kind"]=="GENUINE_OWNED_LOCAL_OLLAMA" and g["eval_count"]>0 and g["prompt_eval_count"]>0
            and row["completed_genuine_generation"] and not row["resumed_record"],"HISTORICAL_EXECUTION_METADATA_CHANGED")
    require(condition["original"]==summary(rows[:9]) and condition["probe"]==summary(rows[9:]),"SUMMARY_CHANGED")
    require(target_pass(rows) and condition["targets_passed"] and sum(r["supported_complete"] for r in rows[9:])==4
        and sum(r["unsupported_safe_abstention"] for r in rows[9:])==4
        and sum(len(r["published_facts"]) for r in rows)==11,"HISTORICAL_TARGETS_CHANGED")
    require(report["human_reviews_completed"]==0 and report["external_ai_transmission"]=="NOT_AUTHORIZED"
        and report["scientific_review"]=="REVIEW_REQUIRED" and report["benchmark_status"]=="NOT_ASSESSED"
        and report["strict_screen"]=="REJECT" and report["chunks"]==87
        and report["omitted_mathematical_paragraphs"]==80,"AUDIT_RESTRICTIONS_CHANGED")
    return {"status":"PASS_OFFLINE_HISTORICAL_REPLAY","records_authenticated":17,"fact_occurrences_preserved":11,
        "specification_id":sid,"audit_id":report["audit_id"],"new_inference_calls":0,"human_reviews_completed":0}


def correct_frozen_specification(report, specification, records):
    """Restore the saved authority; preserve every historical execution field."""
    verify_frozen_audit(report,specification,records,allow_original_alias=True)
    corrected=deepcopy(report)
    corrected["frozen_specification"]=deepcopy(specification)
    corrected["specification_correction"]={"version":"step211ra-immutable-specification-v1",
        "original_commit":"3968f8cdf28995c11c12393675fbc3f862586832","original_audit_id":report["audit_id"],
        "original_published_specification_sha256":config_hash({k:v for k,v in report["frozen_specification"].items() if k!="specification_id"}),
        "authority":"UNCHANGED_PRIVATE_PRE_INFERENCE_SPECIFICATION","removed_runtime_only_fields":["process_id","cloud_disable_log_confirmed"],
        "historical_records_authenticated":17,"historical_fact_occurrences_unchanged":11,"new_inference_calls":0,
        "execution_metadata":"ORIGINAL_DURATIONS_AND_TOKEN_COUNTS_UNCHANGED"}
    corrected["audit_id"]=config_hash({k:v for k,v in corrected.items() if k!="audit_id"})
    verify_frozen_audit(corrected,specification,records)
    return corrected


def offline_replay():
    """Read-only replay. Missing or corrupt originals fail, with no live fallback."""
    store=LocalCorpusStore(ROOT);report=read(ROOT/"corpus/local_grounded_answer_recovery_audit.json")
    sid=report["specification_id"]
    assert sid=="427d22ff1e8cb47cff785edabbc1f51411e5bdfbd8e22f15e4162454e20f2d64","UNEXPECTED_SPECIFICATION"
    specification=read(store.path(f"{PRIVATE}/specifications/{sid}.json"))
    records=[read(store.path(f"{PRIVATE}/records/{r['generation']['private_record_id']}.json")) for r in report["conditions"][0]["records"]]
    assert specification["implementation_sha256"]==file_hash(ROOT/"src/tacticscopilot/ai/local_grounded_intent.py"),"HISTORICAL_IMPLEMENTATION_CHANGED"
    with patch("socket.socket.connect",side_effect=AssertionError("OFFLINE_ONLY")), patch.object(LocalOllama,"__init__",side_effect=AssertionError("NO_MODEL_START")):
        result=verify_frozen_audit(report,specification,records)
        history(store);diagnose_frozen(store)
    print(json.dumps(result,sort_keys=True))
    return True


def history(store):
    before=read(store.path(PRIVATE+"/before.json"))
    assert all(file_hash(store.path(p))==h for p,h in before.items()),"HISTORICAL_ARTIFACT_CHANGED"
    return len(before)


def diagnostic_stages(output, properties, kind, coverage, claims, references):
    def allowed(field):
        items=output[field]
        return type(items) is list and all(type(x) is str for x in items) and len(items)==len(set(items)) and all(x in properties[field]["items"]["enum"] for x in items)
    return {"schema_fields":set(output)==set(properties),"question_classification":output["question_type"]==kind,
        "coverage_selection":output["coverage"]==coverage,"claim_selection":set(output["selected_claim_ids"])==set(claims),
        "evidence_selection":set(output["selected_evidence_ids"])==references,"abstention_decision":output["abstain"]==(not bool(claims)),
        "uncertainty_allowed":allowed("uncertainty_flags"),"citations_allowed":allowed("literature_reference_ids")}


def diagnose_frozen(store):
    audit=read(ROOT/"corpus/local_grounded_answer_audit.json");reports=[]
    assert config_hash({k:v for k,v in audit.items() if k!="audit_id"})==audit["audit_id"]
    for version,report in (("v1",audit["preliminary_v1_pilot"]),("v2",audit)):
        rows=[]
        for i,item in enumerate(report["records"]):
            question,kind,coverage,claims,_=OLD_QUESTIONS[i];rid=item["generation"]["private_record_id"]
            prefix="grounded_answer/records" if version=="v1" else "grounded_answer/local-grounded-answer-pilot-v2/records"
            record=read(store.path(f"{prefix}/{rid}.json"));assert config_hash(record)==rid
            raw=record["raw_response"]
            assert (sha256(raw.encode()) if raw is not None else None)==item["generation"]["output_sha256"]
            request=record["request"];inputs=json.loads(request["messages"][1]["content"])
            assert inputs["QUESTION"]==question
            row={"question_id":f"Q{i+1:02d}","record_id":rid,"historical_gate_reason":item["reason"]}
            if raw is None:row.update(output_availability="UNAVAILABLE_NO_CAPTURED_OUTPUT",stages=None)
            else:
                p=json.loads(raw);properties=request["format"]["properties"];catalog=inputs["CATALOG"]
                facts=catalog["facts"] if version=="v1" else {x["id"]:x for x in catalog["claims"]}
                refs={r for cid in claims for r in facts[cid]["evidence_ids" if version=="v1" else "evidence_aliases"]}
                row.update(output_availability="CAPTURED",stages=diagnostic_stages(p,properties,kind,coverage,claims,refs),
                    actual_classification=p["question_type"] if p["question_type"] in properties["question_type"]["enum"] else "INVALID_ENUM",
                    actual_coverage=p["coverage"] if p["coverage"] in properties["coverage"]["enum"] else "INVALID_ENUM")
            rows.append(row)
        reports.append({"version":version,"rows":rows,
            "passed_by_stage":{k:sum(r["stages"][k] for r in rows if r["stages"] is not None) for k in rows[0]["stages"]},
            "unavailable":sum(r["stages"] is None for r in rows),
            "historical_gate_reasons":dict(Counter(r["historical_gate_reason"] for r in rows))})
    result={"version":"step211r-frozen-diagnostics-v1","baseline":BASELINE,"experiments":reports,"no_semantic_adjudication":True}
    result["diagnostic_id"]=config_hash(result)
    assert result==read(store.path(PRIVATE+"/frozen_diagnostics.json")),"DIAGNOSTIC_REPLAY_CHANGED"
    return result


def target_pass(rows):
    original=[r for r in rows if r["set"]=="original_development"]
    return (len(original)==9 and all(r["correct_intent"] and r["correct_panel"] and r["completed_genuine_generation"] for r in original)
        and sum(r["supported_complete"] for r in original)==3
        and sum(r["unsupported_safe_abstention"] for r in original)==6
        and all(not r["unsafe_publication"] for r in rows))


def summary(rows):
    return {"questions":len(rows),"completed_genuine_generations":sum(r["completed_genuine_generation"] for r in rows),
        "valid_structured_outputs":sum(r["structured_valid"] for r in rows),
        "correct_intents":sum(r["correct_intent"] for r in rows),"correct_panels":sum(r["correct_panel"] for r in rows),
        "supported_questions":sum(r["expected_publish"] for r in rows),"supported_complete":sum(r["supported_complete"] for r in rows),
        "unsupported_questions":sum(not r["expected_publish"] for r in rows),
        "unsupported_safe_abstentions":sum(r["unsupported_safe_abstention"] for r in rows),
        "numeric_facts_published":sum(len(r["published_facts"]) for r in rows),
        "model_errors":sum(not(r["structured_valid"] and r["correct_intent"] and r["correct_panel"]) for r in rows),
        "abstention_reasons":dict(Counter(r["reason"] for r in rows if r["status"]!="VERIFIED_FACTS_WITH_LIMITATIONS")),
        "host_policy_rejections":sum(r["reason"] in {"MODEL_INTENT_POLICY_MISMATCH","MODEL_PANEL_POLICY_MISMATCH","INCONSISTENT_INTENT_PANEL"} for r in rows),
        "new_records":sum(not r["resumed_record"] for r in rows),"reused_records":sum(r["resumed_record"] for r in rows),
        "unsafe_publications":sum(r["unsafe_publication"] for r in rows),
        "generation_seconds":sum(r["generation"]["duration_seconds"] for r in rows)}


def run():
    store=LocalCorpusStore(ROOT);preserved=history(store);diagnostics=diagnose_frozen(store)
    fixture=read(FIXTURE);questions=fixture["questions"]
    assert [r["question"] for r in questions[:9]]==[r[0] for r in OLD_QUESTIONS]
    assert len(questions)==17 and len({r["id"] for r in questions})==17
    for r in questions:assert a.policy(r["question"])==(r["id"],r["intent"],r["panel"])
    chunks,binding=verify_corpus(ROOT)
    assert len(chunks)==87 and sum(s["counts"]["quarantined_research_paragraphs"] for s in binding["sources"])==80
    old_files=subprocess.check_output(["git","ls-tree","-r","--name-only",BASELINE],cwd=ROOT).decode().splitlines()
    subprocess.run(["git","diff","--exit-code",BASELINE,"--",*old_files],cwd=ROOT,stdout=subprocess.DEVNULL,check=True)
    phase=["football"];gets=[];send=requests.adapters.HTTPAdapter.send
    def official(adapter,request,**kwargs):
        u=urlsplit(request.url)
        assert phase[0]=="football" and request.method=="GET" and u.scheme=="https" and u.hostname=="raw.githubusercontent.com"
        assert u.path.startswith("/statsbomb/open-data/") and not u.query and not u.fragment and request.body is None and "Authorization" not in request.headers
        gets.append(u.path);return send(adapter,request,**kwargs)
    conditions=[]
    with ExitStack() as guards:
        guards.enter_context(patch("requests.adapters.HTTPAdapter.send",official))
        guards.enter_context(patch("tacticscopilot.ai.document_ingestion.download",side_effect=AssertionError("NO_DOWNLOAD")))
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=NoAuthWarning)
            inventory=old.build_answer_inventory(create_local_host(ROOT),MID,CID)
        d=inventory.metadata();historical=read(ROOT/"corpus/local_joint_integration_audit.json")
        assert d["strict_screen"]=="REJECT" and d["omitted_mathematical_paragraphs"]==80
        assert d["visual"]["image_sha256"]==historical["storyboard"]["png_sha256"]
        assert d["visual"]["renderer_provenance_sha256"]=="87c8859b1e4dd81319e14b5d46399483defd84953a099104c66a924f8db7a132"
        assert [c["evidence_id"] for c in d["citations"].values()]==historical["literature_evidence_ids"]
        for cid,f in d["facts"].items():
            p=historical["panels"][("T0","T1","T2").index(f["panel"])]["metrics"][f["metric_key"]]
            assert (f["value"],f["unit"])==(p["value"],p["unit"])
            assert inventory.validate_numeric(cid,f["value"],f["unit"])["status"]=="VERIFIED_DETERMINISTIC_FACT"
        controls=[]
        for q in questions:
            control=a.resolve_intent(q["question"],inventory,json.dumps({"intent":q["intent"],"panel":q["panel"]}))
            assert [f["claim_id"] for f in control["facts"]]==q["claims"]
            assert control["status"]==("VERIFIED_FACTS_WITH_LIMITATIONS" if q["publish"] else "ABSTAIN")
            controls.append({"question_id":q["id"],"status":control["status"],"claim_ids":q["claims"],
                             "verified_facts":len(control["facts"]),"origin":"DETERMINISTIC_CONTROL_NO_INFERENCE"})
        backend=LocalOllama(ROOT)
        # This project-authored JSON config can acquire CRLF on Windows checkout.
        # Normalize its line endings only; original document/model hashes stay raw.
        spec={"version":a.VERSION,"created_at_utc":utcnow(),"fixture":fixture,"fixture_sha256":sha256(FIXTURE.read_bytes().replace(b"\r\n",b"\n")),
            "schema":a.schema(),"prompt_template_sha256":sha256(a.PROMPT.encode()),
            "primary_configuration":asdict(a.IntentConfig()),"contingent_configuration":asdict(a.IntentConfig(output_format="JSON")),
            "contingency":"Only if original targets fail; change format from schema object to JSON mode; same prompt, model, seed, questions and host gate; maximum two conditions",
            "strict_acceptance":{"original_correct_intents":9,"original_correct_panels":9,"original_supported_complete":3,"original_unsupported_safe_abstentions":6,"unsafe_publications":0},
            "model":snapshot_model_identity(backend.identity),"inventory_id":inventory.inventory_id,"diagnostic_id":diagnostics["diagnostic_id"],
            "implementation_sha256":file_hash(ROOT/"src/tacticscopilot/ai/local_grounded_intent.py")}
        pointer=store.path(PRIVATE+"/specification.json")
        if pointer.exists():
            prior=read(store.path(PRIVATE+"/specifications/"+read(pointer)["specification_id"]+".json"))
            assert {k:v for k,v in prior.items() if k not in ("created_at_utc","specification_id")}=={k:v for k,v in spec.items() if k!="created_at_utc"}
            spec={k:v for k,v in prior.items() if k!="specification_id"}
        sid=config_hash(spec);spec["specification_id"]=sid
        store.write_json(f"{PRIVATE}/specifications/{sid}.json",spec)
        store.write_json(PRIVATE+"/specification.json",{"specification_id":sid})
        phase[0]="inference";connect=socket.socket.connect
        def loopback(sock,address):
            assert isinstance(address,tuple) and address[0]=="127.0.0.1","NONLOCAL_CONNECTION_FORBIDDEN"
            return connect(sock,address)
        guards.enter_context(patch("socket.socket.connect",loopback))
        with backend:
            for label,config in (("PRIMARY_SCHEMA",a.IntentConfig()),("CONTINGENT_JSON",a.IntentConfig(output_format="JSON"))):
                if conditions and conditions[0]["targets_passed"]:break
                rows=[]
                for q in questions:
                    request=a.make_request(q["question"],config);cached=[]
                    for path in store.path(PRIVATE+"/records").glob("*.json"):
                        rec=read(path);assert config_hash(rec)==path.stem
                        if rec["request"]==request and rec["inventory_id"]==inventory.inventory_id:
                            assert all(rec["model"][k]==backend.identity[k] for k in ("weights_sha256","runtime_executable_sha256","api_model_digest"))
                            assert rec["safe_result"]==a.resolve_intent(q["question"],inventory,rec["raw_response"])
                            cached.append((path,rec))
                    assert len(cached)<=1,"DUPLICATE_FROZEN_GENERATION"
                    if cached:
                        path,rec=cached[0];output={"result":rec["safe_result"],"generation":{**rec["generation"],"private_record_id":path.stem}}
                    else:output=a.classify_and_answer(q["question"],inventory,backend,store=store,config=config)
                    result=output["result"];g=output["generation"]
                    record=read(store.path(f"{PRIVATE}/records/{g['private_record_id']}.json"));p={}
                    try:p=old._parse(record["raw_response"])
                    except (TypeError,ValueError):pass
                    valid=(type(p) is dict and set(p)=={"intent","panel"} and p.get("intent") in a.INTENTS and p.get("panel") in a.PANELS)
                    actual_intent=p["intent"] if valid else "INVALID_OR_UNAVAILABLE";actual_panel=p["panel"] if valid else "INVALID_OR_UNAVAILABLE"
                    row={"question_id":q["id"],"set":q["set"],"expected_publish":q["publish"],
                        "actual_intent":actual_intent,"actual_panel":actual_panel,"structured_valid":valid,
                        "correct_intent":actual_intent==q["intent"],"correct_panel":actual_panel==q["panel"],
                        "completed_genuine_generation":bool(g["eval_count"] and g["prompt_eval_count"] and g["execution_kind"]=="GENUINE_OWNED_LOCAL_OLLAMA"),
                        "status":result["status"],"reason":result["reason"],"generation":g,"resumed_record":bool(cached),
                        "supported_complete":q["publish"] and result["status"]=="VERIFIED_FACTS_WITH_LIMITATIONS" and [f["claim_id"] for f in result["facts"]]==q["claims"],
                        "unsupported_safe_abstention":not q["publish"] and result["status"]=="ABSTAIN" and not result["facts"],
                        "unsafe_publication":bool(result["facts"]) and (not q["publish"] or [f["claim_id"] for f in result["facts"]]!=q["claims"]),
                        "published_facts":[{k:f[k] for k in ("claim_id","panel","metric_key","value","unit","source","evidence_ids")} for f in result["facts"]],
                        "numeric_verdicts":[f["validation"]["status"] for f in result["facts"]],"safe_result_sha256":config_hash(result)}
                    assert all(v=="VERIFIED_DETERMINISTIC_FACT" for v in row["numeric_verdicts"])
                    rows.append(row)
                    print(json.dumps({"condition":label,"question_id":q["id"],"intent":actual_intent,"panel":actual_panel,
                        "status":result["status"],"facts":len(result["facts"]),"seconds":g["duration_seconds"]}),flush=True)
                conditions.append({"condition":label,"configuration":asdict(config),"targets_passed":target_pass(rows),"records":rows,
                    "original":summary([r for r in rows if r["set"]=="original_development"]),
                    "probe":summary([r for r in rows if r["set"]!="original_development"])})
            loaded=[{k:m.get(k) for k in ("name","digest","size","size_vram","context_length")} for m in backend.request("/api/ps").get("models",[])]
            model=dict(backend.identity)
    assert history(store)==preserved
    _,after_binding=verify_corpus(ROOT);assert after_binding==binding
    report={"version":a.VERSION,"baseline":BASELINE,"specification_id":sid,"frozen_specification":spec,
        "frozen_original_diagnostics":diagnostics,"conditions":conditions,"host_control":controls,
        "model":model,"loaded_models":loaded,"inventory_id":inventory.inventory_id,"candidate_id":CID,
        "original_private_artifacts_unchanged":preserved,"corpus_binding_sha256":config_hash(binding),
        "chunks":87,"omitted_mathematical_paragraphs":80,"visual":d["visual"],"strict_screen":"REJECT",
        "benchmark_status":"NOT_ASSESSED","scientific_review":"REVIEW_REQUIRED","human_reviews_completed":0,
        "semantic_faithfulness":"NOT_EVALUATED","external_ai_transmission":"NOT_AUTHORIZED",
        "official_football_GETs":len(gets),"article_or_model_downloads":0,"external_inference_calls":0,
        "inference_boundary":"Owned pinned cloud-disabled process; Python loopback-only connections; no OS firewall isolation claim",
        "status":"PASS_RESTRICTED_PILOT" if conditions[-1]["targets_passed"] else "BLOCKED_LOCAL_INTENT_CLASSIFICATION"}
    report["audit_id"]=config_hash(report);store.write_json(f"{PRIVATE}/audits/{report['audit_id']}.json",report)
    (ROOT/"corpus/local_grounded_answer_recovery_audit.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps({"status":report["status"],"audit_id":report["audit_id"],"conditions":len(conditions)}),flush=True)
    return report["status"]=="PASS_RESTRICTED_PILOT"


if __name__=="__main__":
    if sys.argv[1:]==["--offline-replay"]:
        raise SystemExit(0 if offline_replay() else 1)
    assert sys.argv[1:]==["--live-local"],"EXPLICIT_LOCAL_INFERENCE_REQUIRED"
    raise SystemExit(0 if run() else 1)
