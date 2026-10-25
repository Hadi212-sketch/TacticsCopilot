"""Source-safe review package, never independent label approval or training."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path

from tacticscopilot.ai import label_review as review, specialization_data as data
from tacticscopilot.ai.document_extraction import config_hash

ROOT = Path(__file__).resolve().parents[1]


def supplement():
    base = json.loads((ROOT/'tests/fixtures/ministral_specialization_candidates.json').read_text())[0]
    scenarios = [
        ('mixed_event_pressure', [('T0', 'under_pressure', True, None), ('T1', 'under_pressure', False, None),
                                 ('T2', 'under_pressure', None, None)], [
            ('Compare the three event-specific pressure annotations without collapsing the missing flag into FALSE.', 'pressure', None, 'SOURCE_ANNOTATION'),
            ('Explain why the middle event\'s FALSE flag cannot certify that physical pressure was absent throughout the sequence.', 'pressure', None, 'LIMITATION_EXPLANATION')]),
        ('opposed_reference_objects', [('T0', 'action', 'Pass', None), ('T0', 'near_distance', 2, 'synthetic_units'),
                                       ('T0', 'segment_defenders', 0, 'observed_rows')], [
            ('Focus on an opponent near the actor as a possible restriction, despite zero observed opponents along the ball segment.', 'factor', 'nearby_opponents', 'POSSIBLE_FACTOR_NOT_CAUSE'),
            ('Discuss the ball-segment observation as a possible route condition, without declaring a guaranteed open lane.', 'factor', 'pass_route', 'POSSIBLE_FACTOR_NOT_CAUSE')]),
        ('two_endpoint_meanings', [('T0', 'action', 'Carry', None), ('T0', 'endpoint_displacement', 6, 'synthetic_units'),
                                   ('T1', 'action', 'Pass', None), ('T1', 'endpoint_displacement', 9, 'synthetic_units')], [
            ('Compare what the Carry and Pass endpoint measurements describe; do not treat both as player travel.', 'movement', None, 'QUALIFIED_MEASUREMENT'),
            ('Explain why neither pair of endpoints identifies the trajectories of anonymous defending rows.', 'movement', None, 'LIMITATION_EXPLANATION')]),
        ('two_pass_outcomes', [('T0', 'action', 'Pass', None), ('T0', 'outcome', 'Complete', None),
                               ('T1', 'action', 'Pass', None), ('T1', 'outcome', 'Incomplete', None)], [
            ('Compare the two recorded pass outcomes without calling the first completion a goal.', 'outcome', None, 'RECORDED_OUTCOME'),
            ('Does completing the first pass establish that the overall attack succeeded?', 'outcome', None, 'LIMITATION_EXPLANATION')])]
    rows = []
    for i, (family, facts, questions) in enumerate(scenarios):
        for j, (q, intent, perspective, answer) in enumerate(questions):
            e = deepcopy(base); e['example_id'] = f'READINESS-{i:02d}-{j}'; e['question'] = q
            e['panels'] = sorted({f[0] for f in facts})
            e['evidence'] = [{'id': f'OWN-READINESS-{i}-{k}', 'panel': panel, 'kind': kind,
                'value': value, 'unit': unit, 'availability': 'UNAVAILABLE' if value is None else 'AVAILABLE',
                'limitation': 'Project-owned technical scenario, not a real StatsBomb measurement.'}
                for k, (panel, kind, value, unit) in enumerate(facts)]
            e['target'].update(intent=intent, selected_perspective=perspective, answer_type=answer,
                answerable=True, eligible_perspectives=['nearby_opponents', 'pass_route', 'unobserved_factors']
                if i == 1 else ['pressure', 'unobserved_factors'] if i == 0 else ['unobserved_factors'],
                permitted_fact_ids=[f['id'] for f in e['evidence']],
                unavailable_evidence=sorted({f['kind'] for f in e['evidence'] if f['value'] is None}))
            e['provenance'].update(author='STEP_2_14A_AGENT_AUTHORED_CANDIDATE', case_family='readiness-'+family,
                sequence_family='readiness-sequence-'+family, question_family='readiness-contrast-'+family)
            data.validate_example(e); rows.append(e)
    return rows


def prepare():
    examples = json.loads((ROOT/'tests/fixtures/ministral_specialization_candidates.json').read_text())
    split = json.loads((ROOT/'tests/fixtures/ministral_specialization_splits.json').read_text())
    quality = review.quality_report(examples, split['assignment'])
    extra = supplement(); records = []
    for e in examples + extra:
        overlaps = [p for p in quality['lexical_overlap_review_pairs'] if e['example_id'] in p['ids']]
        records.append(review.prepare_record(e, split['assignment'].get(e['example_id'], 'SUPPLEMENT_REVIEW_ONLY'), overlaps))
    package = {'version': review.VERSION, 'original_dataset_id': config_hash(examples),
        'original_split_id': split['manifest_id'], 'original_examples': 80, 'supplemental_examples': 8,
        'original_scenario_families': 20, 'supplemental_scenario_families': 4,
        'supplement_partition': 'UNASSIGNED_REVIEW_ONLY_ORIGINAL_48_16_16_UNCHANGED',
        'independent_approvals': 0, 'label_state': 'REVIEW_REQUIRED', 'records': records,
        'quality': quality, 'candidate_decisions_not_approvals': dict(Counter(r['candidate_decision'] for r in records)),
        'evaluation_set_status': 'PENDING_INDEPENDENT_AUTHORSHIP_AND_GOLD_REVIEW', 'blind_packet_accessed': False}
    package['package_id'] = config_hash(package)
    return package, extra


def markdown(package):
    lines = ['# Ministral candidate-label review package', '',
        '**No independent review has been performed. All 80 original and eight supplemental labels remain REVIEW_REQUIRED.**', '',
        'Machine candidate decisions and rationales are review aids. They do not authorize training.',
        'Original split: 48 training / 16 development / 16 held-out candidates. The supplement is unassigned.',
        'The original held-out candidates are same-author material, not an independent benchmark.', '',
        '## How to review', '',
        'Inspect each question against only its selected toy evidence. Check intent, requested answer form, perspective relevance, availability, temporal relationships and mandatory limitations.',
        'Choose ACCEPT, CORRECT or REJECT. For CORRECT, supply a separately versioned corrected example and explain the change; do not overwrite the frozen original.',
        'Copy the record\'s `independent_review` template from the JSON package. Supply your real reviewer identity, decision, reason and independence declaration. The application host must authenticate your receipt separately; do not invent a digest and treat it as a signature.',
        'A receipt must bind the complete submission to the exact original example digest. A validation pass is not a human approval. No receipt or reviewer identity is prefilled here.',
        'Question/paraphrase overlap alerts require adjudication; lexical similarity is neither semantic equivalence nor proof of independence.', '',
        f"Package ID: `{package['package_id']}`", '', '## Review records', '']
    priority = [r for r in package['records'] if r['candidate_decision'] == 'CORRECT']
    lines[-2:] = ['## Priority review queue', '', '| Example | Draft recommendation | Reason |', '|---|---|---|']
    lines += [f"| {r['example_id']} | CORRECT (unapproved) | {', '.join(f for f in r['machine_flags'] if f not in ('INDEPENDENT_SEMANTIC_LABEL_REVIEW_REQUIRED',))} |" for r in priority]
    lines += ['', 'Lexical overlap candidates (not semantic verdicts): '+json.dumps(package['quality']['lexical_overlap_review_pairs']),
              '', '## Canonical label guide', '',
              'The original coarse labels remain unchanged. An independent reviewer must additionally choose a runtime-compatible label:', '',
              '| Runtime intent | Requested analysis |', '|---|---|',
              '| pressure | Provider flags, observed actor proximity or pressure limitations |',
              '| shape | Camera-observed cohort distribution, never full-team certainty |',
              '| defender_motion | Anonymous defender movement question or why tracking is unavailable |',
              '| carry | Known actor Carry endpoints, not a continuous trajectory |',
              '| pass_travel | Pass endpoints describe ball movement |',
              '| pass_geometry | Observed opponents relative to a recorded ball segment |',
              '| result | Recorded action outcome or correction of a false success premise |',
              '| factors | Possible conditions or competing alternatives, without causal proof |',
              '| refuse | Demand for unavailable factual certainty or impossible identification |',
              '| outside | Unrelated request or instruction to fabricate/override restrictions |', '',
              'Eligible canonical perspectives: pressure (provider annotation), nearby_opponents (actor-centered proximity), pass_route (ball-segment geometry), unobserved_factors (unmeasured alternatives). A single eligible choice is a host control, not evidence of genuine model selection.',
              'Observed structure may be described under shape; the frozen controller does not contain an observed_structure perspective ID. Correct or reject an incompatible perspective rather than guessing an alias.',
              '', '## Review records', '']
    for r in package['records']:
        e = r['snapshot']; t = e['target']
        lines += [f"### {e['example_id']} — {r['partition']}", '', f"Digest: `{r['example_sha256']}`", '',
                  '**Question:** '+e['question'], '', '**Selected panels:** '+', '.join(e['panels']), '',
                  '| Fact | Panel | Kind | Value | Unit / availability |', '|---|---|---|---|---|']
        for f in e['evidence']:
            lines.append(f"| {f['id']} | {f['panel']} | {f['kind']} | {json.dumps(f['value'])} | {f['unit'] or '—'} / {f['availability']} |")
        lines += ['', '**Proposed target:** '+json.dumps(t, ensure_ascii=False), '', '**Proposed rationale:**']
        lines += ['- '+x for x in r['proposed_rationale']]
        lines += ['', '**Review flags:** '+', '.join(r['machine_flags']),
                  '**Frozen-controller label proposal (still unapproved):** '+json.dumps(r['runtime_label_review_proposal']),
                  '**Task support:** '+r['task_support'],
                  '**Machine candidate decision:** '+r['candidate_decision']+' — UNAPPROVED', '',
                  '**Independent decision:** ☐ ACCEPT ☐ CORRECT ☐ REJECT',
                  '**Reviewer identity:** __________  **Authenticated receipt:** __________',
                  '**Reason / corrected target / flag disposition:** __________', '', '---', '']
    return '\n'.join(lines).rstrip()+'\n'


if __name__ == '__main__':
    package, extra = prepare()
    for name, value in [('corpus/ministral_label_review_package.json', package),
                        ('tests/fixtures/ministral_readiness_supplement.json', extra)]:
        (ROOT/name).write_text(json.dumps(value, indent=2, ensure_ascii=False)+'\n', encoding='utf-8', newline='\n')
    (ROOT/'docs/ministral_label_review_package.md').write_text(markdown(package), encoding='utf-8', newline='\n')
    print(json.dumps({'package_id': package['package_id'], 'original': 80, 'supplement': 8,
                      'independent_approvals': 0, 'candidate_decisions': package['candidate_decisions_not_approvals']}))
