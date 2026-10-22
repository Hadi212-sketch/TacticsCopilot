# Step 2.5: genuine local LLM contextual retrieval pilot

Verified on 2026-10-22, `Hadi212-sketch/TacticsCopilot`, branch
`hadi/ai-evaluation`, starting at approved commit
`d14e20cc1a76fa9a3caeac9b8a8a299d01b5653c`. The original three-page proposal,
CONTRIBUTING, Steps 2.1–2.4 code/tests/audits, and Hamzzah's remote handoff were
read. No merge or football implementation was imported.

**Local generation is feasible. This pilot does not establish useful retrieval
improvement or scientific faithfulness.** Six invented examples and eight fixed
research chunks were genuinely processed. Two real outputs passed mechanical
guards, six were rejected, and none was unavailable. Every human review remains
pending. Do not generate the other 79 research contexts yet.

## Hardware, runtime and model evidence

The tested Windows 11 Home machine has an Intel Core i7-13620H (10 cores,
16 logical processors), 33,250,824 KiB usable RAM (about 31.71 GiB), about
17.49 GiB free before the pilot, and about 633.6 GiB free storage. NVIDIA's own
utility reported an RTX 4060 Laptop GPU, 8,188 MiB VRAM, driver 621.01. The
32-bit Windows adapter-memory field was not used to estimate VRAM.

Existing Ollama **0.40.8** and **`granite4:3b`** were reused. No installation,
model download, article download, administrator change, new Python dependency or
API-key configuration occurred. Granite's dense instruction model is approximately
3.4B parameters, packaged as Q4_K_M, with **2,099,502,528 weight bytes**. The
installed guardian classifier was unsuitable for passage-context generation.

Official provenance: [Ollama model package](https://ollama.com/library/granite4:3b),
[IBM model card](https://huggingface.co/ibm-granite/granite-4.0-micro),
[runtime MIT licence](https://github.com/ollama/ollama/blob/main/LICENSE), and
[local execution/cloud-disable documentation](https://docs.ollama.com/faq).
The model card and installed licence layer identify Apache-2.0. The complete
installed licence layer was checked locally. Model redistribution is not part of
this milestone; retain its licence/notice obligations for any future packaging.

Actual SHA-256 values, independently calculated over installed bytes:

| Artifact | SHA-256 |
| --- | --- |
| Weight file | `6c02683809a8dc4eb05c78d44bc63bcd707703b078998fa58829c858ab337bb0` |
| Installed wrapper manifest | `ccb070d796d69947b7f6316243eff152d43d4de71af8b374aa20583ee3f8817c` |
| API/v2 package manifest | `89962fcc75239ac434cdebceb6b7e0669397f92eaef9c487774b718bc36a3e5f` |
| Runtime executable | `034a26a71836df581ef8b9ab4db489154f548c81b53aa8816d0e843b9e385c2b` |
| Apache licence layer | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` |

Every manifest layer, including template/configuration and nested v2 manifest,
was size/hash checked. The API digest identifies the nested manifest, not the
outer installed wrapper. The executable had a valid Ollama Inc. Authenticode
signature. The quantized package cannot establish an exact upstream Hugging
Face commit; that revision mapping remains **UNKNOWN**, rather than guessed.
Runtime/weight/wrapper pins must be explicitly reviewed after an installation
update. The runner fails closed on changed pins.

### Local inference boundary

The runner owns a separate hidden Ollama process on literal
`http://127.0.0.1:11435`. It does not attach to the user's pre-existing process on
11434. Its environment sets `OLLAMA_NO_CLOUD=1`, checks the actual cloud-disabled
startup message, verifies `/api/show` and `/api/tags` against installed weights,
and disallows remote model fields. The client has no proxy, arbitrary endpoint,
redirect, pull/download or remote fallback. Only fixed local API routes exist.
The [chat API](https://docs.ollama.com/api/chat) and
[structured-output interface](https://docs.ollama.com/capabilities/structured-outputs)
were checked against official documentation before use.

Generation uses four CPU threads, `num_gpu=0`, context limit 4096, temperature
zero, seed 25, repeat penalty 1.1, output limit 256 tokens and request timeout
120 seconds. One model and one parallel request are permitted. The actual local
`llama-server.exe` worker was observed; `/api/ps` reported 2,512,639,752 bytes
loaded and **zero VRAM bytes**. A worker working-set snapshot was 2,615,234,560
bytes (about 2.44 GiB); this is not a measured peak or a universal memory minimum.
Completion processing was approximately 12–13 tokens/second.

Observed server/worker connections were loopback only. This was a socket
snapshot, not packet capture or OS sandbox attestation. Stronger deployment
isolation could add outbound firewall restrictions later. No such administrator
change was needed here. On completion the owned model was unloaded and owned
server terminated; the original 11434 service and PID were preserved.

## Inputs, rights and evidence preservation

`generate_selected` passes the unchanged Step 2.3 corpus-integrity gate before
selection and before each real generation. It checks actual original bytes,
receipts, manifest/source snapshots, extraction and exclusion ledger, normalized
documents, Unicode source spans, chunk IDs, hashes, locators and permissions.
Only the four cached JATS editions are used: Casal 19, Fassmeyer 25, Martens 20,
Welch 23 chunks, **87 total**. The 80 omitted mathematical paragraphs remain
omitted. Bauer's HTTP 406 and the five metadata-only sources remain unchanged.

Article-specific CC BY evidence and conditional local-processing decisions are
inherited, not upgraded. All research and derived records retain
`REVIEW_REQUIRED` and `NOT_AUTHORIZED` external-AI transmission. Existing
attribution, DOI, source edition, original fingerprints and real XML locators
remain intact. The model licence grants no additional rights over article text.
No research text or generated description was supplied to Codex for inspection.

Three separate objects remain identifiable: original immutable chunk; untrusted
generated context record; experimental context-prepended search representation.
`LOCAL_LLM_CONTEXT_PILOT_V1` is genuine executed generation and is distinct from
Step 2.4's deterministic `STRUCTURAL_CONTEXT_V1`. Neither is a source quotation.

## Generator and acceptance controls

The local prompt includes the verified title, actual section hierarchy, exact
retained chunk and omission warnings. No neighboring text or quarantined
material is included. The generic tracked prompt template instructs one or two
short sentences about the passage's topic and its supported document context.
It asks for JSON with an exact input identifier, context and one or two short
literal support anchors. Those anchors assist later human inspection; they do
not establish entailment or original-author attribution.

Mechanical checks reject malformed/duplicate-key JSON, incorrect association,
context outside 40–500 printable ASCII characters or 85 words, nonliteral support
anchors, numbers/citation/URL/page patterns, unsupported capitalized references,
causal or whole-team/pressure-absence/unseen-player assertions, and confidence
upgrades. Actual body text remains Unicode; the conservative ASCII rule applies
only to generated contexts. These guards can reject faithful descriptions and
can miss false claims. They are **not a semantic entailment oracle**.

Outcomes are `GENERATED_REVIEW_REQUIRED`, `REJECTED`, or `UNAVAILABLE`.
API execution must be complete, name the pinned local model and report positive
prompt/completion token counts. A timeout or malformed transport never becomes
a fabricated context. All human states start `PENDING`.

Each immutable record binds the original full chunk record, source/edition and
rights, exclusions and configuration fingerprints; model layers/runtime;
generic prompt hash and exact local request hash; input-span hash; seed and
parameters; actual local response, response SHA-256, duration, guard outcomes and
warnings. The metadata audit additionally records SHA-256 of context text alone.
The response hash covers canonical complete response JSON, including its output.
Record IDs hash complete records, so timing/process/creation changes yield new
records even when text matches. Frozen records reproduce IDs/rankings. A supplied
seed does **not** establish cross-machine or repeated-inference byte determinism.

## Frozen selection and genuine results

After 30 initial offline guards and six genuine invented-passage runs passed,
selection `5d028fb435ab6101582e871da2df7412381f83775fd240882e7af1040796e824`
was frozen at `2026-10-22T07:47:11.715427+00:00`, before real outputs existed.
For each paper choose the earliest citation-bearing chunk of at least 500
characters, then a different section prioritizing references to omitted material,
then partial-paragraph splits, then earliest offset. Four selected chunks refer
to omitted non-prose and one has a partial-paragraph split. Four are explicitly
selected as citation-bearing. Genuine XML locators and IDs are recorded in the
metadata audit. No favorable-output selection, retry or prompt tuning occurred.

| Source | Real generations | Guard-passing, review pending | Rejected | Unavailable |
| --- | ---: | ---: | ---: | ---: |
| Casal | 2 | 0 | 2 | 0 |
| Fassmeyer | 2 | 1 | 1 | 0 |
| Martens | 2 | 1 | 1 | 0 |
| Welch | 2 | 0 | 2 | 0 |

Six rejected outputs triggered overlapping guard categories: citation/numeric
patterns (5), length/character requirements (4), and non-exact support anchors
(4). These counts describe mechanical failures, not independent judgments of
scientific truth. Rejected outputs are preserved locally for review and never
prepended to search text.

Real generation took **115.56 seconds total**, mean 14.45, range 9.19–18.26.
Six synthetic generations took 35.02 seconds, range 4.46–9.93; all passed guards.
Fourteen actual API completions are distinct from fake-adapter offline tests.

## Fair A/B/C retrieval comparison

The pilot uses identical eight underlying real chunks and identical eight
pre-existing smoke queries across nine conditions: BASELINE, STRUCTURAL and
LOCAL_LLM, each with BM25, TFIDF and HYBRID. It never compares an eight-document
LLM index against an 87-document baseline. Six rejected real descriptions are
represented by empty context while their original chunks remain searchable.
The two guard-passing descriptions remain experimental, pending review.

Context is prepended with two line feeds. All statistics are recomputed using
the unchanged Step 2.3 `LexicalEngine`: NFC/casefold tokenization, no stopwords
or stemming, BM25 k1=1.2/b=0.75, raw TF times smoothed IDF and normalized cosine,
binary query terms, full positive-ranking RRF with k=60, stable chunk-ID ties.
No field-weight tuning, neural embeddings or production index changes occurred.
The pilot index binds source/corpus fingerprints, exact record IDs, representation
hashes, implementation hashes, tokenizer, statistics and configuration. Search
revalidates the corpus and stored index; a changed code/context/source fails
closed. Standard results use a closed citation projection with no source or
generated text, prompt, section heading, support anchor, vector or posting.

On the real sample, all nine conditions matched 7/8 queries. The unrelated quasar
query had `NO_MATCH`; unseen-defender causality and continuous-tracking controls
still matched lexical terms. These are unsupported-question false matches, not
answers or evidence of support. All LLM top-three lists matched the corresponding
baseline lists. Structural BM25/TFIDF/HYBRID changed 5/6/5 of eight lists, with
three returned sources overall versus four for baseline/LLM. Neither ranking
changes nor diversity establish relevance gains. Real P/R/MRR/nDCG are
**NOT_EVALUATED**: no independent human relevance labels exist.

Pilot lexical construction took 5.48 ms; mean lexical query times across conditions
were about 0.024–0.045 ms. A separate build including verification/storage took
0.431 seconds. End-to-end searches including corpus revalidation took
0.379–0.547 seconds. These are small local single-run timings, not throughput
benchmarks. Eighteen independently computed BM25/cosine scores agreed; nine
closed response exports and frozen cache/repeated searches passed.

### Synthetic labeled comparison

The unchanged six-document/eight-query `structural_retrieval.json` fixture has
predeclared invented labels, ambiguity, misleading calibration context, missing
equations and negative controls. No labels were generated from model output.
The three algorithms within each family produced the same aggregate metrics:

| Family | P@3 | R@3 | MRR | nDCG@3 | Coverage | Zero-gold false matches |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | 0.166667 | 0.312500 | 0.312500 | 0.301640 | 0.500 | 1 |
| Structural | 0.208333 | 0.437500 | 0.500000 | 0.473772 | 0.875 | 3 |
| Genuine local LLM | 0.166667 | 0.312500 | 0.312500 | 0.301640 | 0.500 | 1 |

Structural context helps the invented ambiguity but increases unsupported-query
matches. Local generated contexts show **no measured gain** on this fixture.
There is no claim that synthetic effects predict real literature-search quality.
Both historical synthetic fixtures and labels remain unchanged and are exercised
by the preserved old suite/smoke.

## Manageable local human review

The new blank template has **eight records**, separate from the unchanged 696-pair
R01/R02 retrieval templates. No reviewer was impersonated and no judgment filled.
Use code HR01 (or another distinct anonymous reviewer code); copy the immutable
template to a separate ignored review file. A trusted reviewer can open each
referenced local record in an offline editor: its `request` contains the exact
input, and `output` the derived description. Consult original XML/document
locators locally if needed. Do not paste either into Codex or a hosted service.

Grade faithfulness, original-study attribution, absence of invented findings,
omission risk and event-specific claims as PASS/FAIL/UNCERTAIN. Then choose
ACCEPT/REJECT/REVISE; PENDING/UNJUDGED is the initial state. `validate_review`
checks exact record/output/chunk association, rubric, grades, counts and duplicate
or substituted entries. Do not include copyright-bearing excerpts or free-text
notes. An ACCEPT decision does not automatically promote source status or
authorize production use. This workflow is context review, not retrieval qrels.

## Storage, reproduction and verification

Python 3.12.0, pip 23.2.1; standard library only. Existing `.gitignore` already
excludes `.local_corpus/` and model weights. Installed weights stay in the existing
user Ollama cache outside the repository. New local artifacts live under:

```text
.local_corpus/llm_pilot/
  runtime/        # owned process logs; never print source-bearing diagnostics
  selections/     # immutable sample
  records/        # source-bearing prompts/responses and full provenance
  indices/        # experimental lexical statistics only
  reviews/        # blank eight-record template and future private review files
  audits/         # immutable local smoke reports
  verification/   # metadata timings and preserved-baseline checks
```

From the repository in PowerShell:

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test*.py' -q
.\.venv\Scripts\python.exe -W error -m compileall -q src tests
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m tacticscopilot.ai.corpus_manifest corpus/literature_manifest.json
# Frozen local evidence only; no generation or network:
.\.venv\Scripts\python.exe tests/smoke_local_llm.py verify
.\.venv\Scripts\python.exe tests/smoke_local_llm.py report
# Explicit opt-in local inference; generates NEW immutable records:
.\.venv\Scripts\python.exe tests/smoke_local_llm.py synthetic
.\.venv\Scripts\python.exe tests/smoke_local_llm.py real
```

The last two commands require the reviewed runtime/model pins and cached corpus;
they are not routine tests. `report` additionally uses the saved hardware/timing
observation and pre-pilot snapshot from this audited environment. It is a replay
of this run, not an automatic hardware benchmark for another machine. Safe audit
pointers may advance to a new immutable report; old records are never overwritten.

All **196 offline tests passed** (156 preserved plus 40 new), including fake-local
guards, source/hash/rights/configuration corruption, cache tampering, no network,
math against independent values, model identity, no source-text export and blank
human review. Compilation, dependency and ten-source manifest checks passed.
The unchanged Step 2.3/2.4 real smoke was actually rerun: both original index IDs,
all 87 chunks, all four editions, 24 historical baseline responses, 420 contextual
score comparisons and 79 pre-existing ignored artifacts were preserved.

The tracked `corpus/local_llm_context_pilot_audit.json` contains only metadata,
hashes, measurements, decisions and source/chunk IDs. No weights, prompts with
research content, original or normalized articles, generated contexts, chunks or
indexes are committed. Git scope and remote verification are recorded in the
final delivery audit rather than embedding the commit's own hash in its contents.

## Scientific limits and next review gate

DATA remains actual StatsBomb events; METRIC remains the three deterministic
observed-cohort measurements; VISUAL remains directly observed snapshots;
LITERATURE remains contextual research. Literature and generated contexts cannot
identify unseen defenders, connect anonymous players across frames, turn event
snapshots into continuous tracking, infer whole-team compactness or establish
World Cup defensive causes. Missing mathematics is not reconstructed. Hamzzah's
unresolved benchmark and conditional 22-case pathway remain untouched.

Before wider generation or grounded answering: independently review the eight
contexts, investigate guard failures locally, separately approve any prompt/guard
revision, and collect genuine retrieval judgments. A future step needs explicit
generation/answer evidence contracts and citation/claim verification. This pilot
adds no answer generator, evidence validator, MCP integration, VLM, ReAct, UI or
benchmark evaluation. Step 2.5 stops here.
