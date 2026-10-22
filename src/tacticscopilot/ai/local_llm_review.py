"""Frozen-record diagnosis and private, human-entered review persistence.

No inference, network, source export or automatic semantic grading. Public
summaries contain only identifiers, counts, fingerprints and fixed status codes.
Source-bearing packet construction is confined to LocalCorpusStore.
"""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import re

from .document_extraction import config_hash, sha256
from .document_ingestion import LocalCorpusStore
from .local_llm_context import check_output, file_hash, validate_record
from .local_llm_pilot import REVIEW_POLICY_VERSION, review_template, validate_review
from .retrieval_index import RetrievalError, _read_json, verify_corpus

VERSION = "frozen-pilot-diagnostics-v1"
FROZEN_AUDIT_SHA256 = "29c460a1de724a777b71fbdae0695452350cb5a0a586fd6b56f1cf98286c5aa2"
PATTERNS = {"NUMERIC_CHARACTER": r"\d", "HTTP_URL": r"https?://", "WWW_URL": r"www\.",
            "DOI_SUBSTRING": r"doi", "BRACKETED_TEXT": r"\[[^]]*\]",
            "PAGE_OR_ATTRIBUTION_WORDING": r"\b(page|pages|et al|according to)\b"}


def _json(raw):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError()
            value[key] = item
        return value
    return json.loads(raw, object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))


def diagnose_record(record, chunk):
    """Disaggregate existing guards without altering their outcome or seeing truth.

    Pattern membership is mechanical. No excerpt or matched token is returned.
    A quote can fail length/type/count requirements without failing membership.
    """
    validate_record(record, chunk)
    response = record["raw_response"]
    raw = response["message"]["content"] if response else None
    raw_size_valid = isinstance(raw, str) and len(raw) <= 4096
    parsed, parsed_ok = None, False
    try:
        parsed = _json(raw)
        parsed_ok = True
    except (ValueError, TypeError):
        pass
    structure = (isinstance(parsed, dict) and set(parsed) == {"input_id", "context", "support_quotes"}
                 and isinstance(parsed.get("context"), str) and isinstance(parsed.get("support_quotes"), list))
    text = parsed.get("context") if isinstance(parsed, dict) else None
    quotes = parsed.get("support_quotes") if isinstance(parsed, dict) else None
    is_text, is_list = isinstance(text, str), isinstance(quotes, list)
    flags = {"CONTEXT_NOT_STRING": not is_text,
        "CONTEXT_BELOW_40_CHARS": is_text and len(text) < 40,
        "CONTEXT_ABOVE_500_CHARS": is_text and len(text) > 500,
        "CONTEXT_ABOVE_85_WORDS": is_text and len(text.split()) > 85,
        "CONTEXT_SURROUNDING_WHITESPACE": is_text and text != text.strip(),
        "CONTEXT_CONTROL_CHARACTERS": is_text and any(ord(c) < 32 for c in text),
        "CONTEXT_NON_ASCII_CHARACTERS": is_text and any(ord(c) > 126 for c in text),
        "QUOTE_ARRAY_OR_COUNT": not is_list or not 1 <= len(quotes) <= 2,
        "QUOTE_NON_STRING": is_list and any(not isinstance(q, str) for q in quotes),
        "QUOTE_LENGTH_OUT_OF_RANGE": is_list and any(isinstance(q, str) and not 16 <= len(q) <= 140 for q in quotes),
        "QUOTE_NOT_MEMBER_OF_CHUNK": is_list and any(isinstance(q, str) and q not in chunk["text"] for q in quotes)}
    pattern_flags = {key: bool(is_text and re.search(pattern, text, re.I)) for key, pattern in PATTERNS.items()}
    _, errors = check_output(raw, chunk, record["input_id"]) if response else (None, ["LOCAL_INFERENCE_UNAVAILABLE"])
    if errors != record["validation_errors"]:
        raise RetrievalError("FROZEN_DIAGNOSTIC_GUARD_MISMATCH")
    # Match original combined predicates exactly, including overlapping causes.
    if response:
        combined_context = any(value for key, value in flags.items() if key.startswith("CONTEXT_"))
        combined_quotes = any(value for key, value in flags.items() if key.startswith("QUOTE_"))
        if raw_size_valid and structure and parsed.get("input_id") == record["input_id"]:
            expected = {"CONTEXT_LENGTH_OR_CHARACTERS": combined_context,
                        "SUPPORT_QUOTE_NOT_EXACT_SOURCE_SPAN": combined_quotes,
                        "CITATION_LOCATOR_OR_NUMERIC_ASSERTION": any(pattern_flags.values())}
            if any((key in errors) != trigger for key, trigger in expected.items()):
                raise RetrievalError("DIAGNOSTIC_PREDICATE_DIVERGED_FROM_FROZEN_GUARD")
    return {"version": VERSION, "record_id": record["record_id"], "source_id": chunk["source_id"],
        "chunk_id": chunk["chunk_id"], "original_chunk_sha256": chunk["text_sha256"],
        "output_sha256": record["output_sha256"], "context_sha256": sha256(text.encode()) if is_text else None,
        "json_parse_valid": parsed_ok, "output_structure_valid": structure,
        "raw_response_within_guard_size": raw_size_valid, "output_available": response is not None,
        "input_id_matches": isinstance(parsed, dict) and parsed.get("input_id") == record["input_id"],
        "context_characters": len(text) if is_text else None, "context_words": len(text.split()) if is_text else None,
        "context_non_ascii_count": sum(ord(c) > 126 for c in text) if is_text else None,
        "context_control_character_count": sum(ord(c) < 32 for c in text) if is_text else None,
        "support_quote_count": len(quotes) if is_list else None, "flags": flags, "pattern_flags": pattern_flags,
        "original_outcome": record["outcome"], "guard_codes": errors,
        "overlapping_guard_reasons": len(errors) > 1,
        "failed_mechanically_before_scientific_judgment": record["outcome"] == "REJECTED",
        "semantic_contradiction_assessment": "NOT_EVALUATED", "human_context_faithfulness": "NOT_EVALUATED",
        "scientific_status": "REVIEW_REQUIRED", "external_ai_transmission": "NOT_AUTHORIZED"}


def _frozen(root):
    """Trusted internal return contains source text; never serialize to stdout."""
    root = Path(root).resolve()
    store = LocalCorpusStore(root)
    path = root/"corpus/local_llm_context_pilot_audit.json"
    # Git canonical text identity; Windows checkout may use CRLF for JSON.
    # Actual local byte preservation is checked separately against before.json.
    if sha256(path.read_bytes().replace(b"\r\n", b"\n")) != FROZEN_AUDIT_SHA256:
        raise RetrievalError("FROZEN_STEP25_AUDIT_CHANGED")
    audit = _read_json(path)
    chunks, binding = verify_corpus(root)
    if (len(chunks) != 87 or config_hash(binding) != audit["source_binding_sha256"]
            or audit["outcome_counts"] != {"GENERATED_REVIEW_REQUIRED": 2, "REJECTED": 6}
            or audit["genuine_synthetic_generations"] != 6 or audit["genuine_real_generations"] != 8
            or audit["human_reviews_completed"] != 0 or audit["unavailable_count"] != 0):
        raise RetrievalError("FROZEN_PILOT_BASELINE_MISMATCH")
    selection = audit["selection"]
    if config_hash({k: v for k, v in selection.items() if k != "selection_id"}) != selection["selection_id"]:
        raise RetrievalError("FROZEN_SELECTION_FINGERPRINT_MISMATCH")
    selected, records = [], []
    by_id = {c["chunk_id"]: c for c in chunks}
    if len(selection["selected"]) != 8 or len(audit["records"]) != 8:
        raise RetrievalError("FROZEN_SAMPLE_COUNT_MISMATCH")
    for item, old in zip(selection["selected"], audit["records"]):
        c = by_id[item["chunk_id"]]
        r = _read_json(store.path(f"llm_pilot/records/{old['record_id']}.json"))
        validate_record(r, c)
        if (r["record_id"] != old["record_id"] or r["outcome"] != old["outcome"]
                or r["output_sha256"] != old["output_sha256"] or r["evidence"]["chunk_id"] != item["chunk_id"]
                or item["source_id"] != c["source_id"] or item["text_sha256"] != c["text_sha256"]
                or item["locators"] != c["locators"] or r["human_review"] != "PENDING"):
            raise RetrievalError("FROZEN_RECORD_OR_SOURCE_SUBSTITUTION")
        selected.append(c); records.append(r)
    if Counter(r["outcome"] for r in records) != audit["outcome_counts"]:
        raise RetrievalError("FROZEN_GENERATION_OUTCOMES_CHANGED")
    return store, audit, selected, records


def diagnose_frozen(root):
    _, audit, chunks, records = _frozen(root)
    rows = [diagnose_record(r, c) for r, c in zip(records, chunks)]
    return {"version": VERSION, "selection_id": audit["selection"]["selection_id"], "records": rows,
            "record_count": len(rows), "outcome_counts": dict(Counter(r["outcome"] for r in records)),
            "guard_frequencies": dict(Counter(code for row in rows for code in row["guard_codes"])),
            "detail_frequencies": {key: sum(row["flags"][key] for row in rows) for key in rows[0]["flags"]},
            "pattern_frequencies": {key: sum(row["pattern_flags"][key] for row in rows) for key in PATTERNS},
            "overlapping_rejection_records": sum(row["overlapping_guard_reasons"] for row in rows),
            "human_context_faithfulness": "NOT_EVALUATED", "human_reviews_created": 0,
            "generation_guard_changes": 0, "inference_calls": 0, "network_calls": 0}


def prepare_packet(root, annotator="HR01"):
    store, audit, chunks, records = _frozen(root)
    template = review_template(audit["selection"], records, annotator)
    validate_review(template, audit["selection"], records)
    folder = f"llm_review_integrity/{audit['selection']['selection_id']}"
    entries = []
    for r, c in zip(records, chunks):
        entries.append({"source": deepcopy(c["source"]), "source_id": c["source_id"], "chunk_id": c["chunk_id"],
            "generation_record_id": r["record_id"], "output_sha256": r["output_sha256"],
            "source_edition": c["identity"]["edition"], "source_retrieval": deepcopy(c["retrieval"]),
            "locators": deepcopy(c["locators"]), "original_retained_chunk": c["text"],
            "generated_output": deepcopy(r["output"]), "diagnostics": diagnose_record(r, c),
            "warnings": list(r["warnings"]), "scientific_status": "REVIEW_REQUIRED",
            "external_ai_transmission": "NOT_AUTHORIZED", "blank_human_review": deepcopy(template["records"][len(entries)])})
    packet = {"version": "private-frozen-pilot-packet-v1", "selection_id": audit["selection"]["selection_id"],
              "review_policy_version": REVIEW_POLICY_VERSION, "instructions": template["instruction"],
              "rubric": template["rubric"], "entries": entries}
    packet_path = folder+"/packets/"+config_hash(packet)+".json"
    template_path = folder+"/"+annotator+".template.json"
    store.write_json(packet_path, packet)
    store.write_json(template_path, template)
    return {"packet_relative_path": packet_path, "packet_sha256": file_hash(store.path(packet_path)),
            "template_relative_path": template_path, "template_sha256": file_hash(store.path(template_path)),
            "records": len(entries), "human_decisions_filled": 0, "human_context_faithfulness": "NOT_EVALUATED"}


def persist_review(store, selection, records, value, *, human_confirmation=False, request_override_candidates=False):
    """Only explicitly entered, attested human reviews; never edit generation data.

    Attestation is not identity authentication. Override candidates remain blocked
    and never alter outcomes, successful-generation counts, source status or index.
    """
    if human_confirmation is not True or type(request_override_candidates) is not bool:
        raise RetrievalError("EXPLICIT_HUMAN_REVIEW_ATTESTATION_REQUIRED")
    validate_review(value, selection, records)
    candidates = []
    if request_override_candidates:
        for row in value["records"]:
            if (row["generation_outcome"] == "REJECTED" and row["decision"] == "REVISE"
                    and set(row["criteria"].values()) == {"PASS"}):
                candidates.append({"generation_record_id": row["generation_record_id"], "chunk_id": row["chunk_id"],
                    "output_sha256": row["output_sha256"], "status": "OVERRIDE_CANDIDATE_NOT_ACCEPTED",
                    "reason": "HUMAN_SUSPECTS_MECHANICAL_FALSE_POSITIVE", "generation_outcome": "REJECTED"})
        if not candidates:
            raise RetrievalError("NO_ELIGIBLE_EXPLICIT_OVERRIDE_CANDIDATE")
    payload = {"review_policy_version": REVIEW_POLICY_VERSION, "review": deepcopy(value),
        "human_attestation": True, "human_identity_authenticated": False,
        "completed_decisions": sum(row["decision"] != "PENDING" for row in value["records"]),
        "scientific_status": "REVIEW_REQUIRED", "production_promotion": "NOT_AUTHORIZED"}
    review_id = config_hash(payload)
    folder = f"llm_review_integrity/{selection['selection_id']}/submissions"
    relative = f"{folder}/{value['annotator']}/{review_id}.json"
    store.write_json(relative, {**payload, "review_id": review_id})
    if candidates:
        store.write_json(f"{folder}/override_candidates/{review_id}.json", {
            "review_id": review_id, "candidates": candidates, "automatic_override": False,
            "production_promotion": "NOT_AUTHORIZED", "scientific_status": "REVIEW_REQUIRED"})
    return {"review_id": review_id, "relative_path": relative, "completed_decisions": payload["completed_decisions"],
            "override_candidates": len(candidates), "automatic_promotions": 0}


def submit_review(root, draft_relative_path, *, human_confirmation=False, request_override_candidates=False):
    store, audit, _, records = _frozen(root)
    folder = f"llm_review_integrity/{audit['selection']['selection_id']}/drafts/"
    if not isinstance(draft_relative_path, str) or not re.fullmatch(re.escape(folder)+r"[A-Z][A-Z0-9]{1,15}\.json", draft_relative_path):
        raise RetrievalError("ONLY_PRIVATE_REVIEW_DRAFT_PATH_ALLOWED")
    value = _read_json(store.path(draft_relative_path))
    if draft_relative_path != folder+value.get("annotator", "")+".json":
        raise RetrievalError("DRAFT_ANNOTATOR_MISMATCH")
    return persist_review(store, audit["selection"], records, value, human_confirmation=human_confirmation,
                          request_override_candidates=request_override_candidates)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Offline frozen-pilot diagnosis and private human review. No inference.")
    parser.add_argument("operation", choices=("diagnose", "prepare", "submit"))
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--annotator", default="HR01")
    parser.add_argument("--draft")
    parser.add_argument("--attest-human-review", action="store_true")
    parser.add_argument("--override-candidates", action="store_true")
    args = parser.parse_args()
    try:
        if args.operation == "diagnose":
            result = diagnose_frozen(args.root)
        elif args.operation == "prepare":
            result = prepare_packet(args.root, args.annotator)
        else:
            result = submit_review(args.root, args.draft, human_confirmation=args.attest_human_review,
                                   request_override_candidates=args.override_candidates)
        print(json.dumps(result, sort_keys=True))
    except (RetrievalError, KeyError, ValueError, TypeError, OSError):
        # Do not echo malformed inputs, source-bearing values or exception bodies.
        print(json.dumps({"status": "FAILED", "reason": "FROZEN_PILOT_REVIEW_OPERATION_REJECTED"}))
        raise SystemExit(1) from None
