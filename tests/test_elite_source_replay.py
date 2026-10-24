"""Synthetic source-binding proof tests; no private files, network or inference."""
import ast
from pathlib import Path
import pytest
from replay_elite_release import verified_executed_code
from tacticscopilot.ai.document_extraction import config_hash,sha256
from tacticscopilot.ai.tactical_geometry import TacticalError


def example(tmp_path):
    old=b'value = 1\r\n  \r\n';new=b'value = 1\n\n'
    digest=sha256(old);relative='tests/example.py'
    source=tmp_path/relative;source.parent.mkdir();source.write_bytes(new)
    snapshot=tmp_path/'.local_corpus/elite_tournament/implementations'/(digest+'.py')
    snapshot.parent.mkdir(parents=True);snapshot.write_bytes(old)
    provenance={'bindings':{relative:{'executed_sha256':digest,'release_sha256':sha256(new),
        'ast_sha256':config_hash(ast.dump(ast.parse(new.decode()),include_attributes=False))}}}
    provenance['provenance_id']=config_hash(provenance)
    return {relative:digest},provenance,source,snapshot


def test_declared_cosmetic_change_uses_authentic_original_fingerprint(tmp_path):
    expected,provenance,_,_=example(tmp_path)
    assert verified_executed_code(tmp_path,expected,provenance)==expected


def test_changed_original_snapshot_rejected(tmp_path):
    expected,provenance,_,snapshot=example(tmp_path);snapshot.write_text('value = 2')
    with pytest.raises(TacticalError,match='SNAPSHOT_CHANGED'):
        verified_executed_code(tmp_path,expected,provenance)


def test_undeclared_release_change_rejected(tmp_path):
    expected,provenance,source,_=example(tmp_path);source.write_text('value = 2')
    with pytest.raises(TacticalError,match='UNDECLARED'):
        verified_executed_code(tmp_path,expected,provenance)


def test_rehashed_semantic_change_still_rejected(tmp_path):
    expected,provenance,source,_=example(tmp_path);source.write_text('value = 2')
    provenance.pop('provenance_id');binding=provenance['bindings']['tests/example.py']
    binding['release_sha256']=sha256(source.read_bytes())
    binding['ast_sha256']=config_hash(ast.dump(ast.parse(source.read_text()),include_attributes=False))
    provenance['provenance_id']=config_hash(provenance)
    with pytest.raises(TacticalError,match='NONCOSMETIC'):
        verified_executed_code(tmp_path,expected,provenance)


def test_changed_provenance_rejected(tmp_path):
    expected,provenance,_,_=example(tmp_path)
    provenance['bindings']['tests/example.py']['release_sha256']='0'*64
    with pytest.raises(TacticalError,match='PROVENANCE_CHANGED'):
        verified_executed_code(tmp_path,expected,provenance)
