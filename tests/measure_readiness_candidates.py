"""Exact candidate token audit, not training export or semantic label approval."""
from collections import Counter
import json
from pathlib import Path

import probe_ministral_qlora as old
from probe_ministral_sequences import encode, tokenizers
from tacticscopilot.ai import training_message_contract as formatting

ROOT = Path(__file__).resolve().parents[1]
AREA = ROOT/'.local_corpus/training_readiness'


def proposed_stage(example, stage):
    inputs = {k: example[k] for k in ('question', 'panels', 'evidence')}
    target = example['target']
    if stage == 'perspective':
        if target['selected_perspective'] is None: return None
        inputs['eligible_perspectives'] = target['eligible_perspectives']
        output = {'perspective': target['selected_perspective']}
    else:
        if stage not in ('intent', 'answer_type'): raise ValueError('UNKNOWN_CANDIDATE_STAGE')
        output = {stage: target[stage]}
    return inputs, output


def run():
    package = json.loads((ROOT/'corpus/ministral_label_review_package.json').read_text())
    assert package['package_id'] == old.hash_object({k: v for k, v in package.items() if k != 'package_id'})
    train, prefix = tokenizers(); rows = []
    for record in package['records']:
        e = record['snapshot']; assert record['example_sha256'] == old.hash_object(e)
        assert e['label_state'] == 'REVIEW_REQUIRED'
        for stage in ('intent', 'perspective', 'answer_type'):
            pair = proposed_stage(e, stage)
            if pair is None: continue
            # Measure all admissible canonical intent spellings without deciding
            # which one a human should approve. No coarse label is auto-promoted.
            targets = [{'intent': x} for x in record['runtime_label_review_proposal']['frozen_intent_options']] if stage == 'intent' else [pair[1]]
            from mistral_common.protocol.instruct.request import ChatCompletionRequest
            encodings = []
            for target in targets:
                # Unsupported vocabulary stays quarantined; count its proposed
                # label text without exporting it as an approved training pair.
                messages = formatting.inference_messages(pair[0], stage) + [
                    {'role': 'assistant', 'content': json.dumps(target, sort_keys=True, separators=(',', ':'))}]
                ids = train.encode_chat_completion(ChatCompletionRequest.from_openai(messages)).tokens
                pre = prefix.encode_chat_completion(ChatCompletionRequest.from_openai(messages[:-1])).tokens
                assert ids[:len(pre)] == pre
                encodings.append((ids, pre))
            ids, pre = max(encodings, key=lambda pair: len(pair[0]))
            rows.append({'example_id': e['example_id'], 'stage': stage, 'partition': record['partition'],
                'total_tokens': len(ids), 'prefix_tokens': len(pre), 'target_tokens': len(ids)-len(pre),
                'minimum_tokens_across_review_options': min(len(pair[0]) for pair in encodings),
                'review_options_measured': len(targets),
                'fits_demonstrated_512_cap': len(ids) <= 512, 'training_eligible': False})
    result = {'version': 'candidate-proposed-pair-token-audit-v1', 'review_package_id': package['package_id'],
              'tokenizer': 'PINNED_MISTRAL_COMMON_FINETUNING_TEMPLATE', 'method': 'EXACT_NOT_ESTIMATED',
              'includes_complete_role_instructions': True, 'prompt_id': formatting.PROMPT_ID,
              'schema_id': formatting.SCHEMA_ID, 'message_contract_status': 'PROPOSED_NOT_MODEL_PERFORMANCE_VALIDATED',
              'candidate_stage_pairs': len(rows), 'approved_stage_pairs': 0,
              'maximum_tokens': max(r['total_tokens'] for r in rows),
              'oversized_stage_pairs': sum(not r['fits_demonstrated_512_cap'] for r in rows),
              'rows': rows, 'optimizer_steps': 0, 'inference_requests': 0, 'training_exported': False}
    result['measurement_id'] = old.hash_object(result)
    (AREA/'candidate_token_measurements.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8', newline='\n')
    print(json.dumps({k: result[k] for k in ('candidate_stage_pairs', 'approved_stage_pairs', 'maximum_tokens', 'oversized_stage_pairs', 'measurement_id')}))


if __name__ == '__main__': run()
