"""Bounded, preregistered local development and one locked final evaluation.

Only counts, codes, timings and hashes reach stdout/tracked reports. Private
records preserve every call, including invalid outputs. No automatic retry.
"""
from contextlib import contextmanager
from copy import deepcopy
from collections import Counter
import json,socket,sys,time
from pathlib import Path
from unittest.mock import patch
import requests
from tacticscopilot.ai import model_recovery as t
from tacticscopilot.ai import recovery_vision as v
from tacticscopilot.ai import recovery_scalar as scalar
from tacticscopilot.ai.recovery_runtime import RecoveryRuntime,MODELS
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.local_llm_context import file_hash,utcnow

ROOT=Path(__file__).resolve().parents[1];AREA="tactical_model_recovery/"
BASELINE="73ddb86aa6420e332a6e93efc37fe3c32262e15e"


def read(p):return json.loads(Path(p).read_text(encoding="utf-8"))


@contextmanager
def local_only():
    connect=socket.socket.connect
    def guarded(sock,address):
        assert isinstance(address,tuple) and address[0]=="127.0.0.1","EXTERNAL_CONNECTION_FORBIDDEN"
        return connect(sock,address)
    with patch("socket.socket.connect",guarded),patch("requests.adapters.HTTPAdapter.send",side_effect=AssertionError("NO_SOURCE_ACCESS_DURING_INFERENCE")):
        yield


def call(backend,request,store,sid,caseid,stage):
    reply=None;parsed=None;error=None;start=time.perf_counter()
    try:
        reply=backend.generate(request)
        if stage=="VISION":parsed=v.parse(reply["message"]["content"])
        elif stage=="A_SCALAR":parsed=scalar.parse(reply["message"]["content"],"A")
        elif stage.startswith("B_SCALAR:"):parsed=scalar.parse(reply["message"]["content"],"B",stage.split(':',1)[1])
        else:parsed=t.parse_decision(reply["message"]["content"],stage)
    except Exception as exc:
        error=str(exc) if isinstance(exc,t.TacticalError) else "LOCAL_EXECUTION_OR_PARSING_FAILURE"
    r={"version":"model-recovery-call-v1","specification_id":sid,"case_id":caseid,"stage":stage,"created_at":utcnow(),
       "request":request,"request_sha256":config_hash(request),"raw_response":reply,"output_sha256":config_hash(reply),
       "parsed":parsed,"error":error,"duration_seconds":time.perf_counter()-start,"model":deepcopy(backend.identity),
       "execution":"GENUINE_OWNED_LOCAL_MODEL" if type(backend) is RecoveryRuntime else "SYNTHETIC_TEST_ADAPTER",
       "human_review":"PENDING","scientific_status":"REVIEW_REQUIRED","benchmark":"NOT_ASSESSED","external_ai_transmission":"NOT_AUTHORIZED"}
    r["record_id"]=config_hash(r);store.write_json(AREA+"records/"+r["record_id"]+".json",r)
    return r


def freeze(store,kind,backend,mode,fixtures):
    core=[ROOT/"src/tacticscopilot/ai/model_recovery.py",ROOT/"src/tacticscopilot/ai/recovery_vision.py",ROOT/"src/tacticscopilot/ai/recovery_runtime.py",ROOT/"src/tacticscopilot/ai/recovery_scalar.py",Path(__file__)]
    spec={"version":"model-recovery-condition-v1","kind":kind,"model":deepcopy(backend.identity),"mode":mode,
          "plan_id":read(store.path(AREA+"plan.json"))["plan_id"],"fixtures_sha256":config_hash(fixtures),
          "implementation":{p.relative_to(ROOT).as_posix():file_hash(p) for p in core},
          "tactical_prompt_hashes":[config_hash(t.A_PROMPT),config_hash(t.B_PROMPT)],"vision_prompt_sha256":config_hash(v.PROMPT)}
    spec["specification_id"]=config_hash(spec)
    for p in core:store.write_immutable(AREA+"implementations/"+file_hash(p)+".py",p.read_bytes())
    store.write_json(AREA+"specifications/"+spec["specification_id"]+".json",spec)
    return spec["specification_id"]


def tactical_condition(model,mode,fixtures,kind):
    store=LocalCorpusStore(ROOT);backend=RecoveryRuntime(ROOT,model);sid=freeze(store,kind,backend,mode,fixtures);rows=[]
    assert not any(read(p)["specification_id"]==sid for p in store.path(AREA+"records").glob("*.json")),"CONDITION_ALREADY_EXECUTED_NO_RETRY"
    with local_only(),backend:
        for q in fixtures:
            a=call(backend,t.make_request(model,q["question"],"A",mode=mode),store,sid,q["id"],"A")
            b=None;errors=[]
            if a["parsed"] is not None:
                b=call(backend,t.make_request(model,q["question"],"B",classification=a["parsed"],context=q["context"],mode=mode),store,sid,q["id"],"B")
                if b["parsed"] is not None:errors=t.scope_errors(a["parsed"],b["parsed"],q["context"])
            ac=a["parsed"]==q["expected_A"];bc=bool(b and b["parsed"]==q["expected_B"])
            rows.append({"id":q["id"],"A_record_id":a["record_id"],"B_record_id":b["record_id"] if b else None,
                "classification_correct":ac,"interpretation_correct":bc,"joint_correct":ac and bc and not errors,
                "scope_errors":errors,"structured_A":a["parsed"] is not None,"structured_B":bool(b and b["parsed"] is not None),
                "expected_abstention":q["expected_B"]["finding"] in ("PRESSURE_UNKNOWN","INSUFFICIENT_EVIDENCE","ANONYMOUS_MOVEMENT_UNKNOWN","OUTCOME_PREMISE_UNCONFIRMED","NO_PASS_TARGET","ABSTAIN_SCOPE","CAUSALITY_NOT_ESTABLISHED"),
                "seconds":a["duration_seconds"]+(b["duration_seconds"] if b else 0)})
            print(json.dumps({"phase":kind,"model":model,"case":q["id"],"A":ac,"B":bc,"scope_rejections":len(errors)}),flush=True)
    report={"kind":kind,"model":model,"mode":mode,"specification_id":sid,"cases":rows,
            "joint_correct":sum(r["joint_correct"] for r in rows),"total":len(rows),"new_calls":sum(1+bool(r["B_record_id"]) for r in rows)}
    report["condition_id"]=config_hash(report);store.write_json(AREA+"conditions/"+report["condition_id"]+".json",report)
    return report


def visual_condition(model,mode,fixtures,kind):
    store=LocalCorpusStore(ROOT);backend=RecoveryRuntime(ROOT,model);sid=freeze(store,kind,backend,mode,fixtures);rows=[]
    assert not any(read(p)["specification_id"]==sid for p in store.path(AREA+"records").glob("*.json")),"CONDITION_ALREADY_EXECUTED_NO_RETRY"
    images=[v.synthetic_image(q["id"]) for q in fixtures]
    with local_only(),backend:
        for q,image in zip(fixtures,images):
            r=call(backend,v.make_request(model,image,mode),store,sid,q["id"],"VISION")
            pixel=v.pixel_check(image);combined=v.hybrid(r["parsed"],pixel)
            score=lambda pred:sum(pred.get(k)==value for k,value in q["expected"].items()) if isinstance(pred,dict) else 0
            row={"id":q["id"],"record_id":r["record_id"],"image_sha256":image.metadata()["image_sha256"],
                 "vlm_correct":score(r["parsed"]),"pixel_correct":score(pixel),"hybrid_correct":score(combined["prediction"]),"slots":6,
                 "structured":r["parsed"] is not None,"conflicts":combined["conflicts"],"seconds":r["duration_seconds"]}
            rows.append(row);print(json.dumps({"phase":kind,"model":model,"case":q["id"],"VLM":row["vlm_correct"],"hybrid":row["hybrid_correct"],"slots":6}),flush=True)
    report={"kind":kind,"model":model,"mode":mode,"specification_id":sid,"cases":rows,"vlm_correct":sum(r["vlm_correct"] for r in rows),
            "hybrid_correct":sum(r["hybrid_correct"] for r in rows),"slots":6*len(rows),"new_calls":len(rows)}
    report["condition_id"]=config_hash(report);store.write_json(AREA+"conditions/"+report["condition_id"]+".json",report)
    return report


def prepare():
    store=LocalCorpusStore(ROOT);fixture=read(ROOT/"tests/fixtures/model_recovery_cases.json")
    assert not list(store.path(AREA+"records").glob("*.json")),"INFERENCE_ALREADY_STARTED"
    plan={"version":"bounded-model-recovery-plan-v1","baseline":BASELINE,"fixture":fixture,"fixture_sha256":config_hash(fixture),
          "development_models":list(MODELS),"initial_decoding":"SCHEMA","maximum_development_iterations_per_selected_task":2,
          "second_iteration_rule":"Only if best development condition misses its target; change format SCHEMA to JSON, keeping the same grounded prompt and options.",
          "text_selection":"Highest exact joint correctness across sixteen development cases, then original eleven, tie priority Granite then 2B then 4B. Select using development only.",
          "vision_selection":"Highest VLM-only attribute correctness on six development pictures; ties prefer smaller existing 2B. Hybrid does not select the VLM.",
          "conditional_one_model_acquisition":{"only_if":"All existing-model visual development conditions remain below 90%","model":"qwen2.5vl:3b",
              "official_url":"https://ollama.com/library/qwen2.5vl:3b","license":"Apache-2.0 pending actual manifest/blob confirmation","max_download_bytes":4000000000,
              "rule":"One six-case development condition, no additional prompt search; final configuration still chosen on development only."},
          "final_rule":"Freeze selected models/modes once, then one evaluation on thirty tactical and twenty-six visual cases. Never tune using final outcomes.",
          "targets":{"historical_development_joint":11,"tactical_independent_joint_minimum":27,"tactical_independent_cases":30,
                     "unsupported_controls_all_correct":True,"supported_coverage_minimum":0.9,"VLM_only_visual_attribute_accuracy":0.9,
                     "zero_invented_published_values":True,"zero_host_corrections_counted_as_model_success":True},
          "max_total_new_requests":300,"timeout_seconds":180,"temperature":0,"seed":212,"human_reviews_completed":0,"external_ai_transmission":"NOT_AUTHORIZED",
          "visual_images":[{"id":q["id"],"image_sha256":v.synthetic_image(q["id"]).metadata()["image_sha256"]} for q in fixture["development_visual"]+fixture["independent_visual"]],
          "font_sha256":{p:file_hash(Path('C:/Windows/Fonts')/p) for p in ('arial.ttf','arialbd.ttf')}}
    plan["plan_id"]=config_hash(plan);store.write_json(AREA+"plan.json",plan)
    print(json.dumps({"status":"PREREGISTERED_BEFORE_INFERENCE","plan_id":plan["plan_id"],"independent_tactical":30,"independent_visual":26}))


def develop():
    store=LocalCorpusStore(ROOT);plan=read(store.path(AREA+"plan.json"));fixture=plan["fixture"]
    reports=[]
    for model in MODELS:reports.append(tactical_condition(model,"SCHEMA",fixture["development_tactical"],"TACTICAL_DEVELOPMENT_1"))
    for model in MODELS[1:]:reports.append(visual_condition(model,"SCHEMA",fixture["development_visual"],"VISUAL_DEVELOPMENT_1"))
    store.write_json(AREA+"development_1.json",reports)


def rank_text(r):
    priority={m:len(MODELS)-i for i,m in enumerate(MODELS)}
    return (r["joint_correct"],sum(x["joint_correct"] for x in r["cases"][:11]),priority.get(r["model"],0))


def rank_vision(r):return (r["vlm_correct"]/r["slots"],1 if r["model"]==MODELS[1] else 0)


def develop_second():
    store=LocalCorpusStore(ROOT);first=read(store.path(AREA+"development_1.json"));fixture=read(store.path(AREA+"plan.json"))["fixture"]
    text=max((r for r in first if r["kind"].startswith("TACTICAL")),key=rank_text)
    vision=max((r for r in first if r["kind"].startswith("VISUAL")),key=rank_vision)
    results=[]
    if text["joint_correct"]<len(fixture["development_tactical"]):
        results.append(tactical_condition(text["model"],"JSON",fixture["development_tactical"],"TACTICAL_DEVELOPMENT_2"))
    if vision["vlm_correct"]/vision["slots"]<.9:
        results.append(visual_condition(vision["model"],"JSON",fixture["development_visual"],"VISUAL_DEVELOPMENT_2"))
    store.write_json(AREA+"development_2.json",results)


def scalar_condition(model,fixtures,kind):
    store=LocalCorpusStore(ROOT);backend=RecoveryRuntime(ROOT,model);sid=freeze(store,kind,backend,"SCALAR_SCHEMA",fixtures);rows=[]
    assert not any(read(p)["specification_id"]==sid for p in store.path(AREA+"records").glob("*.json")),"CONDITION_ALREADY_EXECUTED_NO_RETRY"
    with local_only(),backend:
        for q in fixtures:
            a=call(backend,scalar.request(model,q["question"],"A"),store,sid,q["id"],"A_SCALAR");expanded_a=None;b=None;expanded_b=None;errors=[]
            if a["parsed"]:
                expanded_a=scalar.expand_a(q["question"],a["parsed"])
                b=call(backend,scalar.request(model,q["question"],"B",classification=expanded_a,context=q["context"]),store,sid,q["id"],"B_SCALAR:"+expanded_a["family"])
                if b["parsed"]:
                    expanded_b=scalar.expand_b(expanded_a["family"],b["parsed"]);errors=t.scope_errors(expanded_a,expanded_b,q["context"])
            ac=bool(expanded_a and expanded_a["family"]==q["expected_A"]["family"])
            hostscope=bool(expanded_a and expanded_a["scope"]==q["expected_A"]["scope"])
            bc=expanded_b==q["expected_B"]
            rows.append({"id":q["id"],"A_record_id":a["record_id"],"B_record_id":b["record_id"] if b else None,
                "classification_correct":ac,"host_scope_correct_not_model_scope":hostscope,"interpretation_correct":bc,"joint_correct":ac and bc and hostscope and not errors,
                "scope_errors":errors,"expected_abstention":q["expected_B"]["finding"] in ("PRESSURE_UNKNOWN","INSUFFICIENT_EVIDENCE","ANONYMOUS_MOVEMENT_UNKNOWN","OUTCOME_PREMISE_UNCONFIRMED","NO_PASS_TARGET","ABSTAIN_SCOPE","CAUSALITY_NOT_ESTABLISHED"),
                "seconds":a["duration_seconds"]+(b["duration_seconds"] if b else 0)})
            print(json.dumps({"phase":kind,"model":model,"case":q["id"],"A":ac,"B":bc,"scope_rejections":len(errors)}),flush=True)
    report={"kind":kind,"model":model,"mode":"SCALAR_SCHEMA","specification_id":sid,"cases":rows,"joint_correct":sum(r["joint_correct"] for r in rows),
            "total":len(rows),"new_calls":sum(1+bool(r["B_record_id"]) for r in rows)}
    report["condition_id"]=config_hash(report);store.write_json(AREA+"conditions/"+report["condition_id"]+".json",report);return report


def amend_and_develop_final():
    store=LocalCorpusStore(ROOT);plan=read(store.path(AREA+"plan.json"));fixture=plan["fixture"]
    prior=read(store.path(AREA+"development_1.json"))+read(store.path(AREA+"development_2.json"))
    assert max(r.get('joint_correct',0) for r in prior)<16
    amendment={"version":"final-bounded-decomposition-amendment-v1","original_plan_id":plan["plan_id"],
        "reason":"Two-field topic/scope and finding/hypothesis still coupled errors in both decoding modes. Remove redundant model responsibilities rather than deduplicate or correct outputs.",
        "text_candidates":[MODELS[0],MODELS[2]],"text_change":"One topic field; host lexical frame-token resolution separately measured; one family-conditioned finding code expands without semantic correction.",
        "new_text_conditions":2,"new_vision_condition":"One previously authorized official qwen2.5vl:3b condition with same vision prompt/schema, SCHEMA mode.",
        "final_rule":"No further development iterations or prompt changes after these conditions; select highest development-only score and freeze final configuration.",
        "original_total_request_cap_retained":300,"independent_fixture_sha256":config_hash(fixture),"held_out_inference_calls_so_far":0}
    amendment["amendment_id"]=config_hash(amendment);store.write_json(AREA+"amendment.json",amendment)
    rows=[scalar_condition(m,fixture["development_tactical"],"TACTICAL_FINAL_DECOMPOSITION") for m in amendment["text_candidates"]]
    rows.append(visual_condition("qwen2.5vl:3b","SCHEMA",fixture["development_visual"],"VISUAL_OPTIONAL_MODEL"))
    store.write_json(AREA+"development_final.json",rows)


if __name__=="__main__":
    if sys.argv[1:]==["--prepare"]:prepare()
    elif sys.argv[1:]==["--development-1"]:develop()
    elif sys.argv[1:]==["--development-2"]:develop_second()
    elif sys.argv[1:]==["--final-development"]:amend_and_develop_final()
    else:raise SystemExit("EXPLICIT_RECOVERY_PHASE_REQUIRED")
