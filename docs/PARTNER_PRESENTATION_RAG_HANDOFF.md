# Hamzzah: presentation and restored RAG handoff

## Source version

Use branch `hadi/presentation-rag-delivery` in the existing **private** repository.
It builds on `edd768e0a4e7c45ed78f3e97cc2546dbd57dd807`, Hamzzah's balanced-readiness
checkout. No merge into `main` is part of this handoff. Pulling another branch
does not select this version.

With a clean working tree, fetch the branch explicitly. This also works for an
existing single-branch clone:

```powershell
git status --short --branch
git remote set-branches --add origin hadi/presentation-rag-delivery
git fetch origin refs/heads/hadi/presentation-rag-delivery:refs/remotes/origin/hadi/presentation-rag-delivery
git switch --track origin/hadi/presentation-rag-delivery
git rev-parse HEAD
```

Do not switch over unreviewed local changes. Preserve them first; do not reset or
force-pull. If this local branch already exists, use `git switch
hadi/presentation-rag-delivery` followed by `git pull --ff-only origin
hadi/presentation-rag-delivery`. Compare `git rev-parse HEAD` with Hadi's shared
handoff commit before running. The `set-branches` step adds this branch to a
single-branch clone's fetch configuration; it preserves the old branch mapping.

## Included in Git

- Current HTML, CSS and JavaScript, including the looping interactive board,
  centered Guardiola cutout, current neutral backdrop, light/dark themes,
  Match Desk layout, question suggestions and metric-chart refinements.
- The embedded football display manifest: all 167 published score bindings,
  four competition identities, 59 club crests, 32 flags and all 587 player-photo
  mappings. Photos and context variants are embedded; no separate portrait
  directory is needed to display this version.
- RAG startup selection and bounded original literature excerpts, corresponding
  regressions, setup documentation and the installed project design guidance.

The 29 ordinary profile photos have credited sources but unconfirmed
redistribution permission. The owner authorized this private collaborator
handoff for localhost use; it is not a public asset release. Preserve the
per-image credits and limited-use metadata. See [asset coverage and
rights](FOOTBALL_DISPLAY_ASSETS.md).

## Additional private transfer

Git deliberately excludes the following. A pull alone cannot restore them:

1. **Authenticated literature:** the complete prepared
   `.local_corpus/prototype-literature/` context, including `corpus/`, nested
   `.local_corpus/sources/`, both historical/current indices, original receipts
   and `relocation-verified.json`. The current package contains four sources
   and 87 chunks. Do not copy just the marker or the search index.
2. **Exact model assets, if missing or different on the receiving laptop:** the
   pinned Qwen3-VL-4B-Instruct foundation and the existing v6 LoRA adapter, with
   their configuration/tokenizer files and manifests. An existing verified
   matching copy can be reused; weights need not be transferred twice.
3. **Portable setup details:** dependency/version records, checksums and a
   launcher whose paths are adjusted to Hamzzah's laptop. Recreate Python
   environments; do not copy Hadi's virtual environment. The current tested
   model environment uses Python 3.13.5, Torch 2.9.1+cu128, Transformers 5.17.0
   and PEFT 0.21.2. Hardware compatibility needs checking on the receiving laptop.

The source metadata already records provenance and terms. Keep original paper
licences/attributions and model notices with the private package. Exclude
credentials, unrelated files, in-memory jobs and historical private model
outputs. The public StatsBomb source is retrieved when needed; the app still
needs internet for uncached football data. A fully offline data package is a
separate requirement, not supplied by this Git push.

## Start with AI and RAG

Follow [local setup](LOCAL_SETUP_AND_PARTNER_GUIDE.md) for dependencies and the
normal `--enable-research-model` command. Supply the verified model Python,
foundation, adapter and corpus paths. The prepared corpus is selected
automatically at its default location; an explicit `--corpus-root` overrides it.

Run the status/count verification in [RAG setup](RAG_LOCAL_SETUP.md). Expected:
`MATCH 3`. The marker alone grants no trust. If source/index authentication
differs on the receiving runtime, prepare a fresh context from the authorized
source package and select it explicitly. Do not edit trust pins or historical
receipts. Keep AI enabled in the launcher; the facts-only command is optional
troubleshooting, not the intended full handoff.

After startup, select a genuine complete sequence and run a Mode B question
requesting research context. Check that the completed result has real citation
records and a local AI draft. A failure or text-only fallback must remain
visible; do not relabel it as successful visual interpretation.

## Verification and limits

The RAG restoration was verified on Hadi's laptop using an actual browser Mode B
analysis of Netherlands–USA (3869117), sequence indices 636/640/641. It returned
`AVAILABLE_WITH_LIMITATIONS`, three authenticated chunk citations from two
papers, and a real local draft. The nine verified football claims were unchanged.
The draft used 5,785 input tokens and 31 output tokens within the unchanged cap.

The pre-push regression run passed 125 Python tests plus 30 subtests and eight
frontend-language tests; both changed JavaScript files passed syntax checks.
These verify startup precedence, fail-closed authentication, retrieval and
excerpt/citation preservation. Existing browser receipts cover the
current sidebar, portraits, themes and board. Ignored evidence is not included in
Git; the private transfer can include selected receipts without article text or
private outputs where unnecessary.

This handoff does not claim completion of the final scientific evaluation or
report. It does not guarantee identical model wording or runtime on another GPU.
The final evaluation/results and truthful report remain separate delivery work.
