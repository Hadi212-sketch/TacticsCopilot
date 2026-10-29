"""Isolated reuse of the audited native runner; no import-time model loading."""
import argparse
import importlib.util
from collections import Counter
from pathlib import Path
from prepare_balanced_multimodal import ROOT, read, seal
from tacticscopilot.ai import ambiguity_routing_repair as policy, integrity_proofs
from run_panel_consistency_repair import summarize as previous_summary


def summarize(rows):
    result = previous_summary(rows)
    unknown = [value for row in rows for value in row.get('spread_classes', {}).get('unknown', [])]
    result['spread_unknown'] = dict(correct=sum(unknown), total=len(unknown))
    return result


def quality(summary):
    def rate(key):
        row = summary[key]
        return row['correct'] / row['total'] if row['total'] else 0
    ratios = [rate(k) / threshold for k, threshold in (
        ('spread', .75), ('spread_unknown', .75), ('exact_panels', .5),
        ('defender_count', .8), ('nearest', .75), ('camera', .75))]
    return (-summary['unsafe_promotions'], rate('decisions') >= .8 and rate('prose_fully_resolved') >= .75,
            min(ratios), sum(ratios) / len(ratios), rate('visual_properties'))


def parent():
    spec = importlib.util.spec_from_file_location('owned_ambiguity_runner', ROOT / 'tests/run_panel_consistency_repair.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.policy = policy
    module.summarize = summarize
    module.quality = quality
    return module


def balanced_training(cases, updates):
    selected = [c for c in cases if c['split'] == 'train']
    counts = Counter(c['track'] for c in selected)
    if (set(counts) != {'text', 'visual', 'combined', 'explain'}
            or len(set(counts.values())) != 1 or len(selected) != updates
            or len({c['id'] for c in selected}) != updates):
        raise ValueError('BALANCED_DISTINCT_FOUR_TRACK_CURRICULUM_REQUIRED')
    return dict(counts)


def check(area):
    plan, cases, foundation, assets = parent().check(area)
    balanced_training(cases, plan['training']['updates'])
    return plan, cases, foundation, assets


def runtime_class(area, plan, cases, foundation, assets):
    Base, native = parent().runtime_class(area, plan, cases, foundation, assets)

    class Runtime(Base):
        def development(self, phase):
            registry = integrity_proofs.strict_project_owned_registry(read(area / 'data/sources.json'))
            proofs, refs = (read(area / 'data' / name) for name in ('proofs.json', 'dev-references.json'))
            scored = [policy.assess(c, self.generate(c, phase), refs[c['id']], registry, proofs)
                      for c in cases if c['split'] == 'dev']
            summary = summarize(scored)
            seal(area / 'receipts' / (phase + '.json'),
                 dict(plan_id=plan['plan_id'], summary=summary, rows=scored), 'assessment_id')
            return summary

    return Runtime, native


def main(area, phase):
    from run_step114_assessment_recovery import ActiveComputation
    module = parent()
    module.runtime_class = runtime_class
    module.check = check
    with ActiveComputation():
        module.main(area, phase)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--phase', choices=('technical', 'baseline', 'train', 'evaluate-old', 'evaluate-new', 'reload'), required=True)
    args = parser.parse_args()
    main(args.root, args.phase)
