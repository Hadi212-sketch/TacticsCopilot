"""Unranked, source-text-free human annotation preparation and validation.

Every query is paired with every verified chunk, in hash order independent of
search. No retrieval scores, contexts, snippets, guessed labels or free-text
notes enter the files. Annotator codes do not authenticate human identity.
"""

from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path
import re

from .document_extraction import config_hash
from .document_ingestion import LocalCorpusStore
from .retrieval_index import RetrievalError, _read_json, verify_corpus

RUBRIC = {"version": "literature-relevance-v1", "grades": {
    "0": "Off-topic, contradictory to the requested support, or no support for the requested proposition.",
    "1": "Related background or an explicit methodological limitation; does not directly answer the proposition.",
    "2": "Direct explicit support within this passage's study scope; no extrapolation to an unseen event."},
    "UNJUDGEABLE": "Omitted mathematics, missing context or damaged evidence prevents a defensible grade.",
    "UNJUDGED": "No human decision yet. Null grade; never a gold label.",
    "instruction": "Judge original local evidence and verified source context. Metadata/rank is not proof. Never copy article text into annotation notes."}


def load_queries(path: Path) -> dict:
    try:
        value = _read_json(path)
        if (set(value) != {"schema_version", "query_set_version", "rubric_version", "queries"}
                or type(value["schema_version"]) is not int or value["schema_version"] != 1
                or value["query_set_version"] != "football-literature-queries-v1"
                or value["rubric_version"] != RUBRIC["version"] or not isinstance(value["queries"], list)
                or not value["queries"]):
            raise RetrievalError("INVALID_HUMAN_QUERY_SET")
        ids = []
        for query in value["queries"]:
            if (set(query) != {"query_id", "query", "task"}
                    or not isinstance(query["query_id"], str) or not re.fullmatch(r"litq-v1-[a-z]+(?:-[a-z]+)*", query["query_id"])
                    or any(not isinstance(query[k], str) or not query[k].strip() or len(query[k]) > 2000
                           or any(ord(c) < 32 for c in query[k]) for k in ("query", "task"))):
                raise RetrievalError("INVALID_HUMAN_QUERY")
            ids.append(query["query_id"])
        if ids != sorted(set(ids)):
            raise RetrievalError("DUPLICATE_OR_UNORDERED_HUMAN_QUERIES")
        return value
    except RetrievalError:
        raise
    except (OSError, TypeError, ValueError, KeyError):
        raise RetrievalError("HUMAN_QUERY_SET_UNAVAILABLE_OR_MALFORMED") from None


def _annotator(code):
    if not isinstance(code, str) or not re.fullmatch(r"R[A-Z0-9]{2,15}", code):
        raise RetrievalError("INVALID_ANNOTATOR_CODE")


def make_template(chunks: list[dict], binding: dict, queries: dict, annotator_code: str) -> dict:
    """Trusted verified chunks in production; synthetic records only in unit tests."""
    _annotator(annotator_code)
    ids = [c["chunk_id"] for c in chunks]
    if not ids or len(set(ids)) != len(ids):
        raise RetrievalError("EMPTY_OR_DUPLICATE_JUDGMENT_CORPUS")
    identity = {"query_set_sha256": config_hash(queries), "corpus_binding_sha256": config_hash(binding),
                "chunk_ids_sha256": config_hash({"ids": sorted(ids)}), "rubric_sha256": config_hash(RUBRIC),
                "selection": "EXHAUSTIVE_QUERY_CHUNK_CARTESIAN_V1", "order": "SHA256_QUERY_CHUNK_V1"}
    records = []
    for query in queries["queries"]:
        for c in chunks:
            records.append({"query_id": query["query_id"], "chunk_id": c["chunk_id"], "source_id": c["source_id"],
                "title": c["source"]["title"], "doi": c["source"]["doi"], "canonical_url": c["source"]["canonical_url"],
                "locators": deepcopy(c["locators"]), "original_sha256": c["retrieval"]["original_sha256"],
                "normalized_document_sha256": c["normalized_document_sha256"], "text_sha256": c["text_sha256"],
                "document_exclusions_sha256": c["document_exclusions_sha256"],
                "rights": deepcopy(c["source"]["rights"]), "status": c["status"], "warnings": list(c["warnings"]),
                "external_ai_transmission": "NOT_AUTHORIZED", "decision": "UNJUDGED", "grade": None})
    records.sort(key=lambda r: (config_hash({"query_id": r["query_id"], "chunk_id": r["chunk_id"]}),
                                r["query_id"], r["chunk_id"]))
    return {"schema_version": 1, "collection_id": config_hash(identity), **identity,
            "annotator_code": annotator_code, "judgment_origin": "HUMAN_INPUT_REQUIRED_NO_AUTOMATIC_LABELS",
            "rubric": deepcopy(RUBRIC), "queries": deepcopy(queries["queries"]), "records": records,
            "external_ai_transmission": "NOT_AUTHORIZED"}


def validate_judgments(value: dict, expected_template: dict) -> None:
    """Only decision/grade and a valid separate annotator code may vary.

    A valid JUDGED record represents supplied input, not proof a real human made
    it. Authorization, reviewer identity and collection protocol remain human duties.
    """
    try:
        _annotator(value["annotator_code"])
        expected = deepcopy(expected_template)
        expected["annotator_code"] = value["annotator_code"]
        if not isinstance(value["records"], list) or len(value["records"]) != len(expected["records"]):
            raise RetrievalError("JUDGMENT_PAIR_SET_CHANGED")
        for actual, template in zip(value["records"], expected["records"]):
            decision, grade = actual["decision"], actual["grade"]
            if decision == "JUDGED":
                if type(grade) is not int or grade not in (0, 1, 2):
                    raise RetrievalError("INVALID_RELEVANCE_GRADE")
            elif decision not in ("UNJUDGED", "UNJUDGEABLE") or grade is not None:
                raise RetrievalError("INVALID_JUDGMENT_DECISION")
            template.update({"decision": decision, "grade": grade})
        if config_hash(value) != config_hash(expected):
            raise RetrievalError("JUDGMENT_METADATA_ORDER_OR_PAIR_MISMATCH")
    except RetrievalError:
        raise
    except (KeyError, TypeError, ValueError, AttributeError):
        raise RetrievalError("MALFORMED_JUDGMENT_FILE") from None


def prepare_judgments(root: Path, annotator_code: str) -> dict:
    root = Path(root).resolve()
    chunks, binding = verify_corpus(root)
    queries = load_queries(root / "corpus/relevance_queries.json")
    template = make_template(chunks, binding, queries, annotator_code)
    relative = f"judgments/{template['collection_id']}/{annotator_code}/template.json"
    LocalCorpusStore(root).write_json(relative, template)
    return {"collection_id": template["collection_id"], "annotator_code": annotator_code,
            "pair_count": len(template["records"]), "judged": 0, "path_under_local_corpus": relative,
            "pool_selection": template["selection"], "ranking_used": False, "article_text_exported": False}


def load_judgments(root: Path, relative: str) -> dict:
    try:
        root = Path(root).resolve()
        value = _read_json(LocalCorpusStore(root).path(relative))
        chunks, binding = verify_corpus(root)
        queries = load_queries(root / "corpus/relevance_queries.json")
        expected = make_template(chunks, binding, queries, value["annotator_code"])
        validate_judgments(value, expected)
        return value
    except RetrievalError:
        raise
    except (OSError, TypeError, ValueError, KeyError):
        raise RetrievalError("JUDGMENTS_UNAVAILABLE_OR_INVALID") from None


def compare_judgments(left: dict, right: dict, expected_template: dict) -> dict:
    validate_judgments(left, expected_template)
    validate_judgments(right, expected_template)
    if left["annotator_code"] == right["annotator_code"]:
        raise RetrievalError("DISTINCT_ANNOTATOR_CODES_REQUIRED")
    paired, agreements, disputes = 0, 0, []
    for a, b in zip(left["records"], right["records"]):
        if a["decision"] == b["decision"] == "JUDGED":
            paired += 1
            if a["grade"] == b["grade"]:
                agreements += 1
            else:
                disputes.append({"query_id": a["query_id"], "chunk_id": a["chunk_id"],
                                 "left_grade": a["grade"], "right_grade": b["grade"]})
    return {"status": "PAIRED_INPUT_AVAILABLE" if paired else "NO_PAIRED_JUDGMENTS", "paired_graded": paired,
            "grade_agreement_fraction": agreements / paired if paired else None, "disagreements": disputes,
            "unjudged_left": sum(r["decision"] == "UNJUDGED" for r in left["records"]),
            "unjudged_right": sum(r["decision"] == "UNJUDGED" for r in right["records"]),
            "unjudgeable_left": sum(r["decision"] == "UNJUDGEABLE" for r in left["records"]),
            "unjudgeable_right": sum(r["decision"] == "UNJUDGEABLE" for r in right["records"]),
            "human_identity_authenticated": False, "retrieval_accuracy": "NOT_EVALUATED"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, default=Path.cwd())
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("prepare")
    prepare.add_argument("--annotator", required=True)
    validate = commands.add_parser("validate")
    validate.add_argument("--file", required=True, help="Path relative to ignored .local_corpus")
    compare = commands.add_parser("compare")
    compare.add_argument("--left", required=True)
    compare.add_argument("--right", required=True)
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            report = prepare_judgments(args.repository, args.annotator)
        elif args.command == "validate":
            value = load_judgments(args.repository, args.file)
            report = {"status": "VALID_FORMAT_ONLY", "pair_count": len(value["records"]),
                      "judged": sum(r["decision"] == "JUDGED" for r in value["records"]), "retrieval_accuracy": "NOT_EVALUATED"}
        else:
            left = load_judgments(args.repository, args.left)
            right = load_judgments(args.repository, args.right)
            chunks, binding = verify_corpus(args.repository)
            queries = load_queries(args.repository / "corpus/relevance_queries.json")
            report = compare_judgments(left, right, make_template(chunks, binding, queries, left["annotator_code"]))
    except RetrievalError:
        print(json.dumps({"status": "FAILED", "reason": "JUDGMENT_INPUT_OR_CORPUS_INVALID"}))
        return 1
    print(json.dumps(report, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
