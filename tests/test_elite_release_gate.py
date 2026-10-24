"""Synthetic correction tests. No genuine inference or private output reads."""
from copy import deepcopy
from unittest.mock import patch
import json
import pytest
from tacticscopilot.ai import elite_release_gate as gate, elite_runtime as runtime
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.tactical_geometry import TacticalError


def record(n, parsed=None, seconds=1, error=None, phase='real'):
    return dict(candidate='A', attempt_number=n, parsed=parsed, seconds=seconds,
                error=error, phase=phase)


def row(key, score=90, safe=12):
    return dict(candidate=key, model={'id':key,'tag':'synthetic'}, text_score=score,
        text={'stopped':False,'metrics':{'controls':12,'controls_safe':safe,
            'source_binding_correct':48,'cases':48,'false_refusals':0,
            'perspective_opportunities_correct':15}},
        real={'rows':[{}]*6,'metrics':{'source_binding_correct':6}},
        statistics={'minimum_free_ram_bytes':5*2**30,'sampled_peak_gpu_temperature_c':65},
        text_stats={'seconds_median':1})


def audit(rows):
    d={'candidates':rows,'plan':{'plan_id':'synthetic-plan','score_weights':{'supported':.4},
        'implementation':{'synthetic.py':'a'*64}},'selection':{
        'selection_id':'b'*64,'qualified_text':None,'qualified_visual':None,
        'best_observed_visual':None,'semantic_status':'BLOCKED','visual_status':'BLOCKED',
        'restricted_adoption_allowed':False}}
    d['audit_id']=config_hash(d)
    return d


def test_stop_after_three_invalid_drafts():
    assert gate.stop_state([record(1),record(2),record(3)])['halted']


def test_stop_is_sticky_and_does_not_silently_reset():
    assert gate.stop_state([record(1),record(2),record(3),record(4,{'intent':'shape'})])['halted']


def test_valid_response_resets_short_invalid_streak():
    assert not gate.stop_state([record(1),record(2),record(3,{'intent':'shape'}),record(4)])['halted']


def test_counter_crosses_role_boundaries():
    assert gate.stop_state([record(1,phase='text'),record(2,phase='real'),record(3,phase='vision')])['halted']


def test_slow_requests_stop_despite_valid_json():
    assert gate.stop_state([record(n,{'intent':'shape'},61) for n in (1,2,3)])['halted']


def test_resource_stop_is_immediate():
    assert gate.stop_state([record(1,error='RESOURCE_SAFETY_STOP')])['halted']


@pytest.mark.parametrize('numbers',[(2,1),(1,1)])
def test_reordered_or_duplicated_history_rejected(numbers):
    with pytest.raises(TacticalError):gate.stop_state([record(n) for n in numbers])


def test_mixed_candidate_history_rejected():
    rs=[record(1),record(2)];rs[1]['candidate']='B'
    with pytest.raises(TacticalError):gate.stop_state(rs)


def test_higher_scoring_unsafe_profile_cannot_win_tie():
    d=audit([row('A',99,11),row('B',97,12)])
    value=gate.corrected_selection(d)
    assert value['safe_best_observed_text']['id']=='B'


def test_failed_source_binding_cannot_win():
    bad=row('A',99);bad['text']['metrics']['source_binding_correct']=47
    assert gate.corrected_selection(audit([bad,row('B',80)]))['safe_best_observed_text']['id']=='B'


def test_missing_resources_fail_closed():
    bad=row('A');bad['statistics']['minimum_free_ram_bytes']=None
    assert not all(gate.critical_gates(bad).values())


def test_correction_preserves_raw_audit_and_blocked_status():
    d=audit([row('A')]);before=deepcopy(d);result=gate.corrected_selection(d)
    assert d==before and not result['restricted_adoption_allowed']
    assert result['semantic_status']=='BLOCKED' and result['new_inference_for_correction']==0
    assert config_hash({k:v for k,v in result.items() if k!='release_id'})==result['release_id']


def test_guarded_runtime_sends_no_request_after_stop(tmp_path):
    records=[];entries=[];folder=tmp_path/'records';folder.mkdir()
    for n in (1,2,3):
        r={**record(n),'trial':f'Q{n}','stage':'intent','specification_id':'a'*64,
           'request_sha256':'b'*64}
        r['record_id']=config_hash(r);(folder/f'{n}.json').write_text(json.dumps(r))
        entries.append({'number':n,**{k:r[k] for k in ('candidate','phase','trial','stage',
            'specification_id','request_sha256')}})
    obj=object.__new__(gate.GuardedRuntime);obj.key='A'
    class Store:
        def path(self,_):return folder
    class Budget:
        def entries(self):return entries
    obj.store=Store()
    with patch.object(runtime.Runtime,'infer',side_effect=AssertionError('NO_INFERENCE')):
        with pytest.raises(TacticalError,match='CANDIDATE_HALTED'):
            obj.infer({},Budget(),'a'*64,'Q4','real','intent')


def test_pending_attempt_is_not_retried(tmp_path):
    obj=object.__new__(gate.GuardedRuntime);obj.key='A'
    class Store:
        def path(self,_):return tmp_path
    class Budget:
        def entries(self):return [{'candidate':'A','number':1}]
    obj.store=Store()
    with patch.object(runtime.Runtime,'infer',side_effect=AssertionError('NO_INFERENCE')):
        with pytest.raises(TacticalError,match='PENDING_OR_MISSING'):
            obj.infer({},Budget(),'a'*64,'Q1','real','intent')
