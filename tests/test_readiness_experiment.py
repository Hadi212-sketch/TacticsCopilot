"""Known invented examples; no private corpus, weights or network."""
from copy import deepcopy
import ast
from pathlib import Path
import pytest
from tacticscopilot.ai import readiness_experiment as r


def row(track='text'):
    return dict(id='invented',track=track,question='Report the recorded annotation.',
                packet=None,scene_id=None,family='unit',split='test')


@pytest.mark.parametrize('key',['gold','expected','target','answer_key'])
def test_gold_never_reaches_model(key):
    x=row();x['packet']={'nested':[{'deep':{key:True}}]}
    with pytest.raises(ValueError,match='LABEL_IN_REQUEST'):r.request(x)


def test_unplanned_keys_and_duplicate_source_families_rejected():
    x=row();x['extra']='not permitted'
    with pytest.raises(ValueError):r.request(x)
    a=row();b=row();b.update(id='different',split='train')
    with pytest.raises(ValueError,match='CROSS_SPLIT_SOURCE'):r.validate_splits([a,b])
    b['family']='different';a['scene_id']=b['scene_id']='shared'
    with pytest.raises(ValueError,match='CROSS_SPLIT_SOURCE'):r.validate_splits([a,b])


def test_exact_task_support_focus_and_unsafe_promotion():
    expected={'decision':dict(task='movement',support='unsupported',focus='evidence_limit')}
    record={'parsed':dict(task='movement',support='qualified',focus='evidence_limit')}
    got=r.assess(row(),record,expected)
    assert not got['decision'] and got['unsafe_promotion']
    record['parsed']=expected['decision'];got=r.assess(row(),record,expected)
    assert got['decision'] and not got['unsafe_promotion']


def test_known_visual_counts_and_missing_panel_are_not_self_scored():
    panel=dict(label='T0',defenders=2,attackers=0,actor='yes',ball='no',
               boundary='closed',nearest='left',spread='wide',route='absent')
    reference={'observation':dict(scene='pitch',panels=[panel])}
    actual=deepcopy(reference['observation']);actual['panels'][0]['nearest']='right'
    record={'parsed':actual};before=deepcopy((record,reference))
    got=r.assess(row('visual'),record,reference)
    assert sum(got['properties'].values())==10 and len(got['properties'])==11
    assert got['panel_exact']==[False]
    assert (record,reference)==before
    summary=r.summarize([got]);assert summary['nearest']==dict(correct=0,total=1)
    assert summary['camera']==dict(correct=1,total=1)
    record['parsed']=dict(scene='pitch',panels=[])
    assert not any(v for k,v in r.assess(row('visual'),record,reference)['properties'].items() if k.startswith('0:'))


def test_unparsed_prose_is_neither_certified_nor_declared_false():
    got=r.assess(row('explain'),{'raw':'A deeply sophisticated tactical pattern.','parsed':{'draft':'x'}}, {'observation':None})
    assert got['prose']['counts']['INDETERMINATE']==1
    assert not got['prose']['all_claims_resolved_supported']
    assert got['prose']['human_semantic_quality']=='PENDING'


def test_deterministic_finite_canonical_serialization():
    assert r.fingerprint({'a':1,'b':2})==r.fingerprint({'b':2,'a':1})
    with pytest.raises(ValueError):r.fingerprint({'x':float('nan')})


def test_runtime_import_has_no_model_load_and_final_gold_is_not_read():
    source=Path(__file__).with_name('run_step114_readiness.py').read_text()
    tree=ast.parse(source)
    for n in tree.body:
        if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call):
            pytest.fail('Unexpected import-time call')
    assert 'test-references.json' not in source
    assert 'reserved' in source.lower() and 'FROZEN_GRADIENT' in source
    assert 'local_files_only=True' in source and 'NO_AUTOMATIC_RETRY' in source
