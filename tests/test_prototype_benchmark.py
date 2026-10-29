from copy import deepcopy
import pytest
from tacticscopilot.integration import benchmark as b
from tacticscopilot.integration.workflow import WorkflowError


def test_exact_original_pool_and_blank_independent_forms():
    inv=b.historical_inventory()
    assert len(inv['cases'])==29 and inv['machine_eligible']==4 and not inv['target_30_met']
    for name in ('Hamzzah Kattan','Hadi Hleihel'):
        form=b.review_template(inv,name)
        assert not form['completed'] and not form['independent_personal_inspection']
        assert all(r['eligibility']=='UNJUDGED' and r['mechanism'] is None for r in form['cases'])
        assert b.validate_review(form,inv)==form


def test_pending_humans_block_final_evaluation():
    inv=b.historical_inventory()
    with pytest.raises(WorkflowError,match='INDEPENDENT_REVIEWS_PENDING'):
        b.agreement(inv,b.review_template(inv,'A Student'),b.review_template(inv,'B Student'))
    with pytest.raises(WorkflowError,match='FINAL_BENCHMARK_NOT_FROZEN'):b.check_frozen(inv,{})


def test_hard_failure_cannot_be_promoted():
    inv=b.historical_inventory();f=b.review_template(inv,'Test reviewer')
    r=next(r for r in f['cases'] if next(c['strict'] for c in inv['cases'] if c['candidate_id']==r['candidate_id'])=='REJECT')
    r.update(eligibility='ELIGIBLE',mechanism='UNCERTAIN',justification='Synthetic test only',reviewed_at='2026-10-29')
    with pytest.raises(WorkflowError,match='STRICT_FAILURE_CANNOT_BE_PROMOTED'):b.validate_review(f,inv)


def test_independent_known_kappa_not_implementation_identity():
    # Matrix [[2,1],[1,2]] -> p_o=2/3, p_e=1/2, kappa=1/3.
    result=b.kappa(['A','A','A','B','B','B'],['A','A','B','A','B','B'],('A','B'))
    assert result['n']==6 and result['kappa']==pytest.approx(1/3)
    assert result['matrix']=={'A':{'A':2,'B':1},'B':{'A':1,'B':2}}


@pytest.mark.parametrize('left,right,reason',[([],[],'NO_PAIRED_LABELS'),(['A'],['A'],'EXPECTED_AGREEMENT_ONE')])
def test_undefined_kappa(left,right,reason):
    result=b.kappa(left,right,('A','B'))
    assert result['kappa'] is None and result['reason']==reason


def test_unjudged_not_recoded_as_uncertain():
    with pytest.raises(WorkflowError):b.kappa(['UNJUDGED'],['UNCERTAIN'],b.MECHANISMS)


def test_preparation_is_append_only_and_no_labels(tmp_path):
    path=tmp_path/'review'
    assert b.prepare(path)['human_labels_created']==0
    with pytest.raises(FileExistsError):b.prepare(path)


def test_human_rubric_cannot_be_generated_from_unreviewed_records():
    rows=[dict(review_id='one',reviewer='Synthetic test only',personally_reviewed=False,scores=dict.fromkeys(b.RUBRIC,None))]
    with pytest.raises(WorkflowError,match='PERSONAL_RUBRIC_REVIEW_PENDING'):b.summarize_human_ratings(rows,['one'])
    rows[0].update(personally_reviewed=True,scores=dict.fromkeys(b.RUBRIC,4))
    result=b.summarize_human_ratings(rows,['one'])
    assert result['means']==dict.fromkeys(b.RUBRIC,4) and not result['automated_judge']
    rows[0]['scores']['support']=True
    with pytest.raises(WorkflowError,match='INVALID_HUMAN_RUBRIC_SCORE'):b.summarize_human_ratings(rows,['one'])


def test_blind_review_masks_only_actual_synthetic_outputs_and_keeps_scores_blank(tmp_path):
    import json
    originals=[]
    for arm in 'ABC':
        row=dict(candidate_id='SYNTHETIC-TEST',condition=arm,result=dict(status='SYNTHETIC',
            numeric_claims=[],draft=None if arm=='A' else {'draft':'Synthetic test response.'}))
        path=tmp_path/('000-'+arm+'.json');path.write_text(json.dumps(row),encoding='utf8');originals.append(path.read_bytes())
    (tmp_path/'summary.json').write_text(json.dumps(dict(evaluation_scope='MATCHED_EXPLANATION_ABLATION',arms=list('ABC'))))
    result=b.prepare_blind_review(tmp_path,'TestReviewerOne')
    assert result['human_scores_created']==0 and result['records']==3
    review=json.loads((tmp_path/'ratings.TestReviewerOne.json').read_text())
    assert all('condition' not in r and not r['personally_reviewed'] and set(r['scores'].values())=={None} for r in review)
    assert b.prepare_blind_review(tmp_path,'TestReviewerTwo')['records']==3
    assert originals==[(tmp_path/('000-'+arm+'.json')).read_bytes() for arm in 'ABC']
