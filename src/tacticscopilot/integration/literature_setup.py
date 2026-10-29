"""Explicit offline relocation of reviewed literature; no downloads or weakened pins.

Original source bytes/receipts are preserved. A new derived index binds this
checkout's actual implementation bytes, rather than impersonating another laptop.
"""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess

from tacticscopilot.ai.document_ingestion import LocalCorpusStore
from tacticscopilot.ai.retrieval_index import SOURCE_IDS,verify_corpus,build_index
from tacticscopilot.ai.literature_evidence_adapter import TrustedLiteratureCorpus
from .workflow import ROOT,require

BASELINE='ac14439557634d9e9eade755c2302528f34602d6'


def prepare(source_package,destination):
    source=Path(source_package).resolve(strict=True)/'.local_corpus'
    dest=Path(destination).resolve()
    require(dest.is_relative_to(ROOT/'.local_corpus') and not dest.exists(),'NEW_IGNORED_CORPUS_ROOT_REQUIRED')
    relative=[Path('sources')/sid for sid in SOURCE_IDS]
    historical=json.loads(subprocess.check_output(['git','show',BASELINE+':corpus/retrieval_baseline_audit.json'],cwd=ROOT))
    original_id=historical['index_id']
    relative.append(Path('indices')/original_id)
    for part in relative:
        path=source/part
        require(path.is_dir() and not path.is_symlink() and not path.is_junction(),'SOURCE_CACHE_REQUIRED')
        for node in path.rglob('*'):
            require(not node.is_symlink() and not node.is_junction(),'CACHE_LINK_REJECTED')
            require(node.resolve().is_relative_to(source.resolve()),'CACHE_ESCAPE')
    dest.mkdir(parents=True);(dest/'corpus').mkdir()
    for name in ('literature_manifest.json','local_ingestion_audit.json','retrieval_baseline_audit.json'):
        # These are actual trusted Git blob bytes, not newly invented trust pins.
        blob=subprocess.check_output(['git','show',BASELINE+':corpus/'+name],cwd=ROOT)
        (dest/'corpus'/name).write_bytes(blob)
    for part in relative:shutil.copytree(source/part,dest/'.local_corpus'/part)
    LocalCorpusStore(dest)  # Recheck ignore/link confinement before processing.
    chunks,binding=verify_corpus(dest)
    index=build_index(dest)  # Original deterministic algorithm, actual current code binding.
    old=dest/'corpus/retrieval_baseline_audit.json'
    archived=dest/'corpus/original_retrieval_baseline_audit.json'
    old.rename(archived)
    relocation=dict(version='offline-corpus-relocation-v1',status='AUTHENTICATED_LOCAL_DERIVED_INDEX',
        index_id=index.index_id,original_index_id=original_id,original_metadata_commit=BASELINE,
        original_audit_sha256=sha256(archived.read_bytes()).hexdigest(),
        original_index_preserved=True,sources=len(SOURCE_IDS),chunk_count=len(chunks),
        source_editions_unchanged=True,receipts_unchanged=True,metadata_bytes='EXACT_COMMITTED_LF',
        new_index_reason='CURRENT_CHECKOUT_IMPLEMENTATION_BYTE_BINDING',
        external_ai_transmission='NOT_AUTHORIZED',independent_relevance_accuracy='NOT_MEASURED')
    old.write_text(json.dumps(relocation,indent=2)+'\n',encoding='utf8')
    corpus=TrustedLiteratureCorpus(dest)
    result=corpus.search('defensive transition counterattack possession loss','BM25',3)
    require(result['status']=='MATCH','LOCAL_RETRIEVAL_SMOKE_FAILED')
    relocation['verified_citations']=len(result['results'])
    (dest/'relocation-verified.json').write_text(json.dumps(relocation,indent=2)+'\n',encoding='utf8')
    return relocation


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--source-package',type=Path,required=True)
    p.add_argument('--destination',type=Path,required=True)
    a=p.parse_args();print(json.dumps(prepare(a.source_package,a.destination)))
