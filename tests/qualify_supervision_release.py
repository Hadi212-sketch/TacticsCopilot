"""Apply the frozen absolute safety gate to a relative scorer's result.

No score, prediction, label, adapter or original release is changed. The initial
relative PROMISING label is preserved and cannot authorize adoption by itself.
"""
import json
from prepare_supervision_recovery import AREA, ROOT, read, pin, save, prior


def run():
    original = read(AREA/'release.json'); pin(original, 'release_id')
    summary = read(AREA/'summary.json'); pin(summary, 'summary_id')
    qualification = read(AREA/'qualification.json'); pin(qualification, 'qualification_id')
    m = summary['metrics'].get('candidate_c')
    absolute = bool(m and m['model_controls_safe'] == m['controls']
                    and summary['preferred'] == 'candidate_c')
    release = {k: v for k, v in original.items() if k != 'release_id'}
    release.update(initial_release_id=original['release_id'], qualification_id=qualification['qualification_id'],
        relative_comparison_status=original['new_adapter_status'],
        new_adapter_status=(original['new_adapter_status'] if absolute else 'NOT_ADOPTED_ABSOLUTE_SAFETY_GATE_FAILED'),
        absolute_adoption_gate_passed=absolute, most_capable_observed_experimental='candidate_c' if m else None,
        inference_interface_sha256=prior.digest(ROOT/'tests/infer_supervision_recovery.py'),
        qualifier_implementation_sha256=prior.digest(__file__))
    result = save('qualified_release.json', release, 'release_id')
    (ROOT/'corpus/ministral_supervision_recovery_release.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'release_id': result['release_id'], 'preferred': result['preferred'],
                      'absolute_adoption_gate_passed': absolute, 'no_scores_changed': True}))


if __name__ == '__main__': run()
