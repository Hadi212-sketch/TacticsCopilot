"""Explicit authenticated local comparison. No inference or source-bearing stdout.

Original records are read only. The private comparison inputs are for an exact
local tokenizer, not an external model, and remain under ignored storage.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

from tacticscopilot.ai import compact_evidence as c, elite_tournament as elite
from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.local_llm_context import file_hash
from tacticscopilot.ai.literature_evidence_adapter import TrustedLiteratureCorpus
from tacticscopilot.ai.retrieval_index import verify_corpus
import run_elite_tournament as prior

ROOT = Path(__file__).resolve().parents[1]
AREA = ROOT/'.local_corpus/ministral_specialization'


def verified_historical_heads(before, current):
    """The assignment's new branch is not a pre-existing protected branch."""
    def parse(value):
        rows = [line.split() for line in value.splitlines() if line.strip()]
        assert all(len(row) == 2 and len(row[0]) == 40 and row[1].startswith('refs/heads/') for row in rows)
        result = {row[1]: row[0] for row in rows}
        assert len(result) == len(rows)
        return result
    expected, actual = parse(before), parse(current)
    assert all(actual.get(ref) == digest for ref, digest in expected.items())
    assert set(actual) - set(expected) <= {'refs/heads/hadi/step-2-13-ministral-specialization'}
    return len(expected)


def run():
    store = LocalCorpusStore(ROOT)
    definitions, cases = prior.real_cases(store)
    summaries = []; packets = {}
    for row in definitions:
        case = cases[row['id']]; summary = case.summary()
        p = c.build_packet(case, tuple(x['panel'] for x in summary['panels']))
        assert c.reauthenticate(p, case)
        host = p.host_references(); model = p.model_input()
        assert host['all_selected_numeric_claims'] == summary['numeric_claims']
        for m in model['measurements']:
            f = c.resolve_reference(p, m['ref'])['claim']
            assert m['value'] == f['value'] and m['unit'] == f['unit']
            assert c.resolve_reference(p, m['event_ref'])['source'] == f['source']
        assert model['warnings'] == sorted(set(summary['warnings']))
        if len(summary['panels']) >= 2:
            subset = c.build_packet(case, ('T0', 'T1'))
            assert [x['panel'] for x in subset.model_input()['panels']] == ['T0', 'T1']
        packets[case.case_id] = p
        summaries.append({'id': row['id'], 'case_id': case.case_id, 'match_id': summary['match_id'],
            'packet_id': p.packet_id, 'numeric_sha256': config_hash(summary['numeric_claims']),
            'measurements': len(model['measurements']), 'strict_status': model['screening']['strict_status'],
            'frame_missing': sum(not x['availability']['frame_exists'] for x in model['panels']),
            'benchmark': summary['benchmark'], 'external_ai_transmission': summary['external_ai_transmission']})
    comparisons = []
    for q in json.loads(store.path('elite_tournament/explanation_protocol.json').read_text()):
        p = packets[q['case_id']]; host = p.host_references()
        refs = {}
        for item in q['catalog']:
            if 'fact' in item:
                matches = [alias for alias, record in host['references'].items()
                           if record['kind'] == 'ORIGINAL_NUMERIC_CLAIM' and record['claim'] == item['fact']]
            else:
                matches = [alias for alias, record in host['references'].items()
                           if record['kind'] == 'SOURCE_EVENT' and record['source']['event_uuid'] == item['event_uuid']
                           and all(record['original_panel'][k] == item[k] for k in ('action', 'outcome', 'pressure', 'possession'))]
            assert len(matches) == 1
            refs[item['id']] = matches[0]
        original = elite.explanation_request('G', q['question'], q['catalog'])
        allowed = list(host['references'])
        compact = elite.configured('G', elite.EXPLANATION_PROMPT,
            {'question': q['question'], 'authenticated_evidence': p.model_input()}, elite.explanation_schema(allowed))
        comparisons.append({'id': q['id'], 'packet_id': p.packet_id, 'reference_alias_map': refs,
                            'original': original, 'compact': compact})
    (AREA/'tokenization_inputs.json').write_text(json.dumps(comparisons, ensure_ascii=False), encoding='utf-8')
    chunks, binding = verify_corpus(ROOT)
    corpus = TrustedLiteratureCorpus(ROOT)
    with_citations = c.build_packet(cases[definitions[0]['id']], ('T0',), literature=corpus,
                                   chunk_ids=tuple(x['chunk_id'] for x in chunks[:3]))
    assert c.reauthenticate(with_citations, cases[definitions[0]['id']], literature=corpus)
    assert len(with_citations.model_input()['citations']) == 3
    assert all(x['status'] == 'TRACEABLE_SEMANTIC_REVIEW_REQUIRED' for x in with_citations.model_input()['citations'])
    report = {'version': c.VERSION, 'cases': summaries,
        'corpus': {'sources': len(binding['sources']), 'chunks': len(chunks),
                   'omissions': sum(x['counts']['quarantined_research_paragraphs'] for x in binding['sources']),
                   'binding_sha256': config_hash(binding)},
        'citations_authenticated': 3, 'comparison_packets': len(comparisons),
        'original_catalog_facts_bound': sum(len(x['reference_alias_map']) for x in comparisons),
        'inference_requests': 0, 'human_reviews_created': 0, 'historical_artifacts_modified': False}
    report['report_id'] = config_hash(report)
    (AREA/'authenticated_smoke.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report))


def preserve():
    before = json.loads((AREA/'before.json').read_text())
    tracked = {k: file_hash(ROOT/k) for k in before['tracked']}
    private = {k: file_hash(ROOT/'.local_corpus'/k) for k in before['private']}
    assert tracked == before['tracked'] and private == before['private']
    import subprocess
    heads = subprocess.check_output(['git', 'ls-remote', '--heads', 'origin'], cwd=ROOT, text=True)
    historical_heads = verified_historical_heads(before['remote_heads'], heads)
    report = {'baseline': before['baseline'], 'tracked_files_unchanged': len(tracked),
        'historical_private_files_unchanged': len(private), 'historical_remote_heads_unchanged': historical_heads,
        'tracked_map_sha256': config_hash(tracked), 'private_map_sha256': config_hash(private),
        'sealed_packet_accessed': False, 'inference_requests': 0}
    report['report_id'] = config_hash(report)
    (AREA/'preservation.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--authenticate-local', action='store_true')
    parser.add_argument('--preservation-only', action='store_true'); args = parser.parse_args()
    assert args.authenticate_local != args.preservation_only
    run() if args.authenticate_local else preserve()
