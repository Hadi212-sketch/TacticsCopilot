"""Offline historical replay across explicitly declared cosmetic source changes.

The returned map authenticates original executed snapshots. It never claims
that current release bytes have the same hash and cannot start inference.
"""
import ast
from pathlib import Path
import re
import sys
from unittest.mock import patch
from tacticscopilot.ai.document_extraction import config_hash
from tacticscopilot.ai.local_llm_context import file_hash
from tacticscopilot.ai.tactical_geometry import require
import run_elite_tournament as run
import audit_elite_tournament as audit


def verified_executed_code(root, expected, provenance):
    root=Path(root).resolve()
    require(config_hash({k:v for k,v in provenance.items() if k!='provenance_id'})
            == provenance['provenance_id'], 'SOURCE_PROVENANCE_CHANGED')
    for relative, digest in expected.items():
        require(re.fullmatch('[0-9a-f]{64}',digest) is not None, 'INVALID_EXECUTED_DIGEST')
        current=(root/relative).resolve()
        require(current.is_relative_to(root) and current.suffix=='.py', 'INVALID_SOURCE_PATH')
        original=root/'.local_corpus/elite_tournament/implementations'/(digest+'.py')
        require(file_hash(original)==digest, 'EXECUTED_SNAPSHOT_CHANGED')
        actual=file_hash(current)
        if actual==digest:
            continue
        binding=provenance['bindings'].get(relative)
        require(binding is not None and binding['executed_sha256']==digest and
                binding['release_sha256']==actual, 'UNDECLARED_RELEASE_SOURCE_CHANGE')
        old_tree=ast.dump(ast.parse(original.read_text(encoding='utf-8-sig')),include_attributes=False)
        new_tree=ast.dump(ast.parse(current.read_text(encoding='utf-8-sig')),include_attributes=False)
        require(old_tree==new_tree and config_hash(new_tree)==binding['ast_sha256'],
                'NONCOSMETIC_SOURCE_CHANGE')
    return dict(expected)


def replay():
    root=run.ROOT
    plan=run.read(root/'.local_corpus/elite_tournament/plan.json')
    provenance=run.read(root/'corpus/elite_model_source_provenance.json')
    def executed():
        return verified_executed_code(root,plan['implementation'],provenance)
    executed()
    with patch.object(run,'code',side_effect=executed), \
         patch.object(run.rt.Runtime,'__enter__',side_effect=AssertionError('NO_INFERENCE')), \
         patch('socket.socket.connect',side_effect=AssertionError('OFFLINE_REPLAY')):
        audit.report()


if __name__=='__main__':
    require(sys.argv[1:]==['--offline'], 'OFFLINE_REPLAY_FLAG_REQUIRED')
    replay()
