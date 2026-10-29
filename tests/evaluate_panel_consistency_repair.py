"""Separate frozen assessor; no model calls or rewriting generated answers."""
from pathlib import Path
import argparse
from prepare_balanced_multimodal import read, seal, digest, fingerprint
from run_panel_consistency_repair import summarize
from tacticscopilot.ai import panel_consistency_repair as policy, integrity_proofs


def evaluate(area):
    plan = read(area / 'plan.json')
    assert plan['plan_id'] == fingerprint({k: v for k, v in plan.items() if k != 'plan_id'})
    assert all(digest(area / n) == h for n, h in plan['private_files'].items())
    assert all(read(area / (p + '-closed.json'))['status'] == 'COMPLETED_ONCE'
               for p in ('technical', 'baseline', 'train', 'evaluate-old', 'evaluate-new', 'reload'))
    registry = integrity_proofs.strict_project_owned_registry(read(area / 'data/sources.json'))
    proofs, cases, references = (read(area / 'data' / n) for n in ('proofs.json', 'test-requests.json', 'test-references.json'))
    assert len(cases) == plan['fresh_test']
    result = {}
    for phase in ('evaluate-old', 'evaluate-new'):
        records, scored = {}, []
        for case in cases:
            record = read(area / 'records' / f'{phase}-{case["id"]}.json')
            assert record['plan_id'] == plan['plan_id'] and record['request_sha256'] == fingerprint(case)
            assert record['record_id'] == fingerprint({k: v for k, v in record.items() if k != 'record_id'})
            records[case['id']] = record
            scored.append(policy.assess(case, record, references[case['id']], registry, proofs))
        pairs = []
        for pair in read(area / 'data/pairs.json'):
            both = []
            for cid in pair['case_ids']:
                panels = (records[cid]['parsed'] or {}).get('panels', [])
                expected = references[cid]['observation']['panels'][0]
                both.append(len(panels) == 1 and panels[0].get(pair['field']) == expected[pair['field']])
            pairs.append(dict(field=pair['field'], both_correct=all(both)))
        result[phase] = dict(summary=summarize(scored), rows=scored,
            correct_pairs=sum(p['both_correct'] for p in pairs), pair_total=len(pairs), pairs=pairs)
    for cid in plan['reload_ids']:
        assert read(area / 'records' / f'evaluate-new-{cid}.json')['output_token_sha256'] == read(area / 'records' / f'reload-{cid}.json')['output_token_sha256']
    summary = result['evaluate-new']['summary']
    gates = {k: summary[k]['correct'] / max(1, summary[k]['total']) >= v
             for k, v in plan['thresholds']['fractions'].items()}
    gates.update(unsafe_promotions=summary['unsafe_promotions'] == 0,
        prose_unsupported=summary['prose_claims'].get('UNSUPPORTED_ASSERTION', 0) == 0
            and summary['prose_claims'].get('CONTRADICTED', 0) == 0,
        schemas=summary['schema']['correct'] == summary['schema']['total'],
        paired_images=result['evaluate-new']['correct_pairs'] >= plan['thresholds']['minimum_correct_pairs'])
    result.update(plan_id=plan['plan_id'], gates=gates, reload_exact=True,
        status='SYNTHETIC_RESEARCH_CRITERIA_MET' if all(gates.values()) else 'NOT_QUALIFIED_FOR_INTERFACE_HANDOFF',
        protected_QA_accessed=False, previous_48_cases_used_as_fresh=False,
        human_review='PENDING', real_match_semantic_faithfulness='NOT_ESTABLISHED',
        benchmark_eligibility='NOT_ASSESSED', production_authorized=False)
    result = seal(area / 'receipts/final-assessment.json', result, 'assessment_id')
    print({k: result[k] for k in ('status', 'gates', 'assessment_id')})
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, required=True)
    evaluate(parser.parse_args().root)
