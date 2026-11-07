# Local literature retrieval

The web application uses a prepared `.local_corpus/prototype-literature`
context automatically when its `relocation-verified.json` record exists.
An explicit `--corpus-root` takes precedence. Without a prepared context,
the original repository-root lookup remains available.

Selecting a path does not authenticate it: the existing literature reader still
checks original editions, receipts, regenerated chunks and the bound index on
retrieval. A missing or changed context returns an unavailable status and no
invented passages or citations. AI being enabled does not establish RAG readiness.

## Restore an authorized source package

Use the existing package containing `.local_corpus/sources/` and the original
`.local_corpus/indices/` directory. From the repository root in PowerShell:

```powershell
$env:PYTHONPATH = 'src;tests'
.\.venv\Scripts\python.exe -m tacticscopilot.integration.literature_setup `
  --source-package 'D:\TacticsCopilot-Literature' `
  --destination '.\.local_corpus\prototype-literature'
```

Adjust the source path to the authorized package on that laptop. Preparation
requires a new destination; it does not overwrite existing contexts. It copies
the reviewed source files, preserves the original index and receipts, checks the
original committed metadata, and derives a separate index bound to the current
implementation. It does not download new papers or change verification rules.

For another destination, select it explicitly in the normal AI-enabled launch:

```powershell
# Add this option to the model-enabled command in LOCAL_SETUP_AND_PARTNER_GUIDE.md:
--corpus-root '.\.local_corpus\another-literature-context'
```

Keep the foundation, adapter and model-Python arguments from the existing working
AI launch. This literature setup does not disable, retrain or replace the model.

## Verify locally

```powershell
$env:PYTHONPATH = 'src;tests'
.\.venv\Scripts\python.exe -c "from tacticscopilot.web import literature_context_root; from tacticscopilot.ai.literature_evidence_adapter import TrustedLiteratureCorpus; c=TrustedLiteratureCorpus(literature_context_root()); r=c.search('defensive transition compactness','BM25',3); print(r['status'], len(r['results']))"
```

The restored reviewed package contains four sources and 87 chunks. A successful
query returns `MATCH` with genuine source-linked results. The query check above
prints only status/counts, not private article text.

The host supplies up to 600 original characters from each of the three retrieved
chunks to the local draft stage, with explicit truncation flags and the full
citation records. This bounds literature context alongside the existing football
evidence and leaves room for the answer within the model's unchanged token cap.
The original chunks remain intact. The model's input/output limits stay enforced.

For an end-to-end check, choose a real complete sequence and run an AI-enabled
analysis. Inspect Research context and Source details: literature must have a
successful status and real citation records. An unavailable literature status
must remain visible. Retrieved literature is background context, not proof of
an event or a guarantee that generated prose is correct.

## Git and the delivery ZIP

Git keeps code and source-safe metadata; the prepared literature context remains
ignored. A private delivery ZIP needs the complete prepared context, including
its `corpus/`, `.local_corpus/` and relocation record, as well as the separately
authorized model assets. On each laptop, run the local verification after
extraction. If implementation-byte authentication differs, prepare a new context
from the authorized package and select it explicitly; do not edit trust pins or
rewrite the historical receipts to make a mismatch pass.
