"""Unchanged exact-field assessment with separately pinned research policy."""
import argparse
import importlib.util
from pathlib import Path
from prepare_balanced_multimodal import ROOT
from tacticscopilot.ai import ambiguity_routing_repair as policy
from run_ambiguity_routing_repair import summarize


def evaluate(area):
    spec = importlib.util.spec_from_file_location('owned_ambiguity_assessor', ROOT / 'tests/evaluate_panel_consistency_repair.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.policy = policy
    module.summarize = summarize
    return module.evaluate(area)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, required=True)
    evaluate(parser.parse_args().root)
