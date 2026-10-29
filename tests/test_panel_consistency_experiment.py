"""Known selection examples and source-only execution boundaries."""
import ast
from copy import deepcopy
from pathlib import Path

from run_panel_consistency_repair import quality, summarize
from tacticscopilot.ai import panel_consistency_repair as policy


def summary(**updates):
    rates = dict(decisions=8, prose_fully_resolved=8, spread=8, defender_count=8,
                 nearest=8, camera=8, exact_panels=5, visual_properties=9)
    rates.update(updates)
    return {k: dict(correct=v, total=10) for k, v in rates.items()} | {'unsafe_promotions': 0}


def test_selection_requires_source_retention_and_joint_skill_balance():
    balanced = summary()
    count_regression = summary(defender_count=3, spread=10)
    routing_regression = summary(decisions=3, exact_panels=10)
    unsafe = deepcopy(balanced)
    unsafe['unsafe_promotions'] = 1
    assert quality(balanced) > quality(count_regression)
    assert quality(balanced) > quality(routing_regression)
    assert quality(routing_regression) > quality(unsafe)
    assert quality(balanced)[:3] == (0, True, 1.0)


def test_missing_category_is_not_perfect_and_exact_panels_matter():
    base = summary()
    missing = deepcopy(base)
    missing['spread'] = dict(correct=0, total=0)
    assert quality(missing)[2] == 0
    assert quality(base) > quality(summary(exact_panels=2))


def test_defender_count_has_its_own_denominator():
    row = dict(track='visual', schema=True, decision=None, unsafe_promotion=False,
        properties={'0:defenders': True, '1:defenders': False, '0:spread': False},
        panel_exact=[False, False], prose=None)
    result = summarize([row])
    assert result['defender_count'] == dict(correct=1, total=2)
    assert result['spread'] == dict(correct=0, total=1)
    assert result['exact_panels'] == dict(correct=0, total=2)


def test_explicitly_missing_image_does_not_become_genuine_evidence():
    result = policy.messages(dict(track='visual', question='Report any attached panels.',
                                  packet=None, image_profile=None), [])
    assert 'No image means scene unknown' in result[0]['content']
    assert not any(x.get('type') == 'image' for x in result[1]['content'])


def test_imports_neither_run_models_nor_open_final_labels():
    root = Path(__file__).parent
    for filename in ('run_panel_consistency_repair.py', 'evaluate_panel_consistency_repair.py'):
        source = (root / filename).read_text(encoding='utf8')
        tree = ast.parse(source)
        assert not any(isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) for n in tree.body)
    source = (root / 'run_panel_consistency_repair.py').read_text(encoding='utf8')
    assert 'test-references.json' not in source
    assert 'PHASE_RESERVED_NO_RETRY' in source
