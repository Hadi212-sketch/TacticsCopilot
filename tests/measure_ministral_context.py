"""Exact pinned official tokenizer, local files only; no generation or source log."""
import argparse
from collections.abc import Mapping
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AREA = ROOT/'.local_corpus/ministral_specialization'


def count_ids(encoded):
    ids = encoded['input_ids'] if isinstance(encoded, Mapping) else encoded
    if type(ids) is list and ids and type(ids[0]) is list:
        if len(ids) != 1: raise ValueError('SINGLE_CHAT_REQUIRED')
        ids = ids[0]
    if type(ids) is not list or not ids or not all(type(x) is int for x in ids):
        raise ValueError('TOKEN_ID_SEQUENCE_REQUIRED')
    return len(ids)


def run():
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(AREA/'checkpoint', local_files_only=True, trust_remote_code=False)
    rows = []
    for q in json.loads((AREA/'tokenization_inputs.json').read_text(encoding='utf-8')):
        original = tokenizer.apply_chat_template(q['original']['messages'], tokenize=True, add_generation_prompt=True)
        compact = tokenizer.apply_chat_template(q['compact']['messages'], tokenize=True, add_generation_prompt=True)
        reserve = q['compact']['options']['num_predict']
        n_original, n_compact = count_ids(original), count_ids(compact)
        rows.append({'id': q['id'], 'original_tokens': n_original, 'compact_tokens': n_compact,
                     'output_reserve': reserve, 'safety_margin': 128, 'context': 4096,
                     'original_exceeds_budget': n_original+reserve+128 > 4096,
                     'compact_fits_without_truncation': n_compact+reserve+128 <= 4096,
                     'original_fact_refs_preserved': len(q['reference_alias_map'])})
    report = {'version': 'official-ministral-token-count-v1', 'tokenizer_class': type(tokenizer).__name__,
              'checkpoint_revision': 'f6fae9795746f63c9be8344932f01275f3c63734',
              'tekken_sha256': hashlib.sha256((AREA/'checkpoint/tekken.json').read_bytes()).hexdigest(),
              'method': 'EXACT_OFFICIAL_CHAT_TOKENIZER_NOT_OLLAMA_SERVER_INSTRUMENTATION',
              'rows': rows, 'inference_requests': 0, 'historical_outputs_modified': False}
    report['report_id'] = hashlib.sha256(json.dumps(report, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()
    (AREA/'token_counts.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--local-tokenizer-only', action='store_true', required=True)
    parser.parse_args(); run()
