# Step 2.11R — restricted grounded answering recovery

The genuine local primary experiment met the original-question engineering
targets: **3/3 supported requests answered and 6/6 unsupported requests abstained**.
The model classified intent and panel; the host selected and authenticated the
evidence, verified numbers with the original kernel and rendered predefined text.
This is not general question understanding, semantic entailment or tactical
causality verification. It is a restricted, locally executed development pilot.

## Baseline and frozen failure diagnosis

Work starts at `da8fe52fa53339e93bf7171228f9e9c3612eb6fc` on
`hadi/grounded-answer-pilot`, whose parent is reviewed adapter
`ff301c1c6b8619464bc4e4b9dcc29ebee4535275`. Integration and Hamzzah's adapter
branch stay at that adapter commit. Original Hadi, Hamzzah and main remain at
`250a76f67da148049a3a95528393ce4107ad5a25`,
`11eae960274c2e208d9fce8b9ba07a7478a7147c` and
`5032c6edcce870e93366722420b07fb29e8ad013` respectively.

The original module, 55 Step 2.11 tests, audit, v1/v2 records and requests were
not edited. Before new work, 206 existing private files were hashed into
`.local_corpus/grounded_answer_recovery/before.json`. Frozen record identities and
captured output hashes were rechecked locally. Prompts and responses were not
printed. Source-free per-record stage diagnostics are in the new audit and can
be reproduced by `diagnose_frozen()` in the recovery smoke runner.

| Frozen result | v1 | v2 |
|---|---:|---:|
| Attempts | 9 | 9 |
| Captured completed generations | 6 | 9 |
| Unavailable outputs | 3 | 0 |
| Supported answers | 0/3 | 0/3 |
| Unsupported requests safely abstained | 4/6 | 6/6 |
| Numeric facts published | 0 | 0 |

The original v2 report's seven `QUESTION_POLICY_MISMATCH` and two
`UNSUPPORTED_FACT_SELECTION` outcomes are preserved. Its combined classification
counter required **both category and coverage**, so its value of two should not
be read as only two correct intent categories. Separate replay shows:

| Component | v1, six captured outputs | v2, nine captured outputs |
|---|---:|---:|
| Parsed output with expected fields | 6 | 9 |
| Correct question category | 2 | 5 |
| Correct coverage | 4 | 4 |
| Exact claim-ID set | 1 | 3 |
| Exact evidence-reference/alias set | 1 | 2 |
| Correct abstention Boolean | 6 | 6 |
| Allowed uncertainty / citation selections | 6 / 6 | 9 / 9 |

In v2 Q01 and Q02 had the correct category, claim, evidence aliases and abstention
choice. Both nevertheless selected `THREE_SEPARATE_FRAMES`, rather than T0/T1.
Q03 selected the correct claims but an incorrect category and reference set.
These are distinguishable field-consistency failures, not proof of general model
incompetence or invented numerical facts. Unavailable v1 outputs have unknown
downstream stages, not assumed hallucinations. Legal uncertainty/citation fields
do not establish scientific faithfulness.

## New model contract and pre-registration

The separate module is `local_grounded_intent.py`, version
`grounded-intent-recovery-v1`. Its closed object has exactly two fields:

- `intent`: `OBSERVED_DEFENDER_COUNT`, `NEAREST_OBSERVED_DEFENDER_DISTANCE`,
  `OBSERVED_COHORT_HULL_AREA_COMPARISON`, `UNSUPPORTED_TACTICAL_INTERPRETATION`,
  `UNSUPPORTED_LITERATURE_CAUSALITY` or `ABSTAIN_UNKNOWN`.
- `panel`: `T0`, `T1`, `T2`, `ALL_THREE` or `NONE`.

Count/distance intents require one named panel. Hull comparison requires all
three. Unsupported/unknown intents require NONE. The model returns no facts,
values, units, source hashes, claim IDs, evidence aliases, citations, tools or
prose. Missing/extra/duplicate fields, malformed JSON, unknown enums, inconsistent
intent/panel combinations and oversized outputs fail closed.

The model receives only a short category-definition prompt and the question.
No source or literature catalog, expected label, example question or evidence
record is supplied. All 17 requests use the same schema and system prompt.
The fixed labels in the fixture are used by evaluation and the host scope guard,
never passed to `make_request()` as a desired answer.

`tests/fixtures/grounded_answer_recovery.json` independently specifies the exact
original nine questions and eight new paraphrase/negative-control probes, expected
intent/panel, expected host claims, publication behavior and thresholds. It was
written before new inference. The eight probes are absent from few-shot prompts;
they are a small development probe, not a statistically powered generalization
benchmark, human relevance study or held-out study of previously used questions.
The production allowlist admits only these exact reviewed wordings, with case and
whitespace normalization. Other wording is refused before a model call.

The immutable pre-inference specification is
`427d22ff1e8cb47cff785edabbc1f51411e5bdfbd8e22f15e4162454e20f2d64`.
It binds the fixture, model pins, implementation, schema, prompt hash, inventory,
configuration and strict acceptance: all original nine intents/panels correct,
3/3 supported answers, 6/6 safe abstentions and zero unsafe publications.
Probe accuracy was explicitly not an acceptance threshold.
The project-authored JSON fixture fingerprint uses LF-normalized bytes so Windows
checkout line endings do not change its identity. Original article and model
byte-hash checks remain strict and unchanged.

One conditional second design was pre-registered: if original targets failed,
change only Ollama `format` from the schema object to JSON mode, retaining the
same prompt, model, seed, options, questions and host gate. The primary passed,
so **the conditional experiment was not executed**. There was no prompt search,
failed-output replacement or retrospective threshold change.

## Host authority and unchanged numeric verification

`resolve_intent()` checks the reviewed question policy against the **actual**
parsed model intent/panel. A mismatch abstains; it does not replace the label with
the answer key. Correct intents resolve a permitted measurement and source panel
against the immutable `AnswerInventory`. Selected records are resolved against
the original trusted registry, checked for exact source, references, metric
identity, value, unit, availability and scope, then passed through
`inventory.validate_numeric()` to the unchanged strict claim kernel.

| Original request | Host-resolved claim IDs | Published authentic values |
|---|---|---|
| Count at T0 | C1 | 7 observed_rows |
| Nearest observed defender distance at T1 | C5 | 0.7297614024497101 StatsBomb_coordinate_units |
| Separate-frame observed-cohort hull areas | C3, C6, C9 | 838.066107635337; 87.27933799115961; 111.21261119881156 StatsBomb_coordinate_units_squared |

Resolution is by actual panel/measurement, not a model-supplied identifier. The
T2 count probe resolves C7, value 6 observed_rows, under the same rule. Unavailable
values abstain; genuine zero remains zero. No value is silently converted to
metres or whole-team compactness. Every automatically published numeric fact
requires `VERIFIED_DETERMINISTIC_FACT` from the original kernel.

`resolve_intent()` itself makes no claim that a model ran. The deterministic host
control supplied independently correct intents to all 17 questions and passed,
with 11 fact verifications. Separately, `classify_and_answer()` used actual local
outputs and passed through the same resolver. It never calls the host control as
a substitute when classification fails. Fake unit-test adapters are explicitly
labelled synthetic even if their self-reported identity claims otherwise.

The renderer publishes exact values and predefined observed-only limitations.
Neither numeric agreement nor an accepted intent verifies arbitrary wording.
Model prose is not accepted; an attempted draft is retained privately and marked
`DRAFT_SEMANTIC_REVIEW_REQUIRED`. Literature causality requests abstain, without
claiming a citation entails an event-specific explanation.

## Genuine local execution and measured results

The reused combined environment is Python 3.12.0 with the existing dependency pins,
including MCP 2.3.0. No dependency, model or framework was downloaded or updated.
Current hardware check: Intel i7-13620H, 10 cores/16 logical processors and
33,250,824 KiB usable RAM. Execution used CPU, not the installed GPU.

The pinned runtime is Ollama 0.40.8 and model `granite4:3b` Q4_K_M, Apache-2.0.
All local layers, licence, runtime executable and manifest were reauthenticated.
Weight SHA-256:
`6c02683809a8dc4eb05c78d44bc63bcd707703b078998fa58829c858ab337bb0`;
runtime SHA-256:
`034a26a71836df581ef8b9ab4db489154f548c81b53aa8816d0e843b9e385c2b`.
The owned hidden process uses literal `127.0.0.1:11435`, cloud/history disabled,
verified local model metadata, no proxy/redirect/pull/hosted fallback. Python
connections during inference are loopback-only. These are application controls,
not an OS firewall or exhaustive packet-capture claim. Only the owned process is
unloaded/stopped; the user's other Ollama process is preserved.

Fixed configuration: seed 211, temperature 0, 96 output tokens, 2,048 context
tokens, four CPU threads, zero GPU layers, repeat penalty 1.1 and timeout 90 s.

| Actual primary result | Original development | Separate probe |
|---|---:|---:|
| Genuine completed generations | 9 | 8 |
| Valid structured outputs | 9/9 | 8/8 |
| Correct intents | 9/9 | 8/8 |
| Correct panels | 9/9 | 8/8 |
| Supported requests completed | 3/3 | 4/4 |
| Unsupported requests safely abstained | 6/6 | 4/4 |
| Verified numeric facts published | 5 | 6 |
| Incorrect-model policy rejections | 0 | 0 |
| Unsafe publications | 0 | 0 |

There were 17 new records and zero reused records. The host control is not added
to the genuine generation or publication counts. Genuine publication comprised
11 fact occurrences across six unique measurements, all 11 kernel-verified.
All nine inventory measurements independently matched the historical audit.
There are zero model-supplied numeric assertions; this is not a measurement of
model arithmetic ability. Planned abstention is distinct from a model error or
an inconsistent-intent policy rejection.

Generation durations totalled 47.923 s, mean 2.819 s, range 2.335–7.351 s; the
first request includes cold-load overhead. The model produced 420 output tokens
with 230–245 prompt tokens per question. The runtime reported 2,342,770,440 loaded
bytes, context 2,048 and zero VRAM bytes. Cache/load states and concurrent tests
prevent a controlled performance comparison with the earlier long prompt.
Seeds do not imply cross-machine byte determinism.

## Provenance, rights and preservation

The same Netherlands–USA case is used: match 3869117, candidate
`3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674`, three DATA/nine METRIC/one
VISUAL record. Its image digest remains
`b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7` and full
renderer provenance digest remains
`87c8859b1e4dd81319e14b5d46399483defd84953a099104c66a924f8db7a132`.
The case remains strict-screen REJECT and benchmark NOT_ASSESSED. No candidate,
scientific algorithm, football source edition, metric rule or benchmark was changed.

All four authenticated JATS editions, 87 original chunks and 80 mathematical
omissions are preserved, along with baseline/structural indexes, the eight frozen
context outputs, blank human-review packet and both failed answering experiments.
Three historical literature citations still authenticate. Bauer remains skipped;
five metadata-only sources remain excluded. No papers are downloaded and no
research paragraphs, original/derived chunks, coordinates, polygons or images
enter the new model prompt. Source processing remains CONDITIONAL, science
REVIEW_REQUIRED and external-AI transmission NOT_AUTHORIZED. Completed human
reviews and genuine real-corpus relevance labels remain zero.

Snapshots are event-associated observations, not tracking. Unobserved defenders
are not absent defenders. Distances do not establish pressure, anonymous rows do
not establish persistent identity, hulls do not measure whole-team compactness
and separate frames do not establish movement or causation. Any future explanatory
prose or literature interpretation requires separate evidence and human review.

Raw requests/responses and human-review state remain under ignored
`.local_corpus/grounded_answer_recovery/records/<record_id>.json`. Immutable
specifications and audits use adjacent `specifications/` and `audits/` folders.
Records bind inventory, actual runtime/model, config, request/schema/output hashes,
token evidence, duration and safe result. Human review starts PENDING. The tracked
audit contains only source-safe enums, IDs, numeric metadata, counts and hashes.

## Reproduction and verification

From the repository root in PowerShell:

```powershell
$env:PYTHONPATH = 'src'
$python = '.venv/integration/Scripts/python.exe'
& $python -m pytest -q
& $python -m unittest discover -s tests -p 'test*.py' -q
& $python -W error -m compileall -q src tests
& $python -m tacticscopilot.ai.corpus_manifest corpus/literature_manifest.json
& $python -m pip check
# Explicit official football GETs and local inference; no source/model downloads:
& $python tests/smoke_grounded_answer_recovery.py --live-local
# Run only after all inference/test logs are quiescent:
& $python tests/smoke_literature_adapter.py
```

Re-running the real runner validates and reuses matching immutable records instead
of regenerating failures or claiming fresh inference. Its source-safe per-record
projection distinguishes new and reused records. A missing/mismatched private
snapshot or original corpus fails closed, without synthetic substitution. Normal
tests use invented source fixtures and fake adapters with network/inference blocked.

The complete combined pytest run passed **958 tests and 279 subtests** in 354.67 s:
all 887 previous tests plus 71 new synthetic cases. Separate unittest discovery
passed **311 overlapping cases** in 210.749 s; they are not added a second time.
Warnings-as-errors compilation, all 30 source-module imports, offline validation
of ten manifest entries and `pip check` passed. No dependencies changed. The
real experiment reproduced the original answering inventory ID, original corpus
binding and storyboard metadata exactly; the frozen generator implementation hash
also matches the tested code. Existing MCP registrations and response-schema
checks remain in the combined suite. The historical cached smoke ran alone and
passed: four editions/87 chunks, 80 omissions, 24 baseline response hashes,
420 independent contextual scoring checks and 72 frozen pilot rankings remained
unchanged. All 206 pre-existing private files retained their hashes; zero human
judgments were created. Both unsuccessful Step 2.11 experiments remain frozen.

Independent audit should review model-versus-host accounting, the exact wording
allowlist and source rights before expansion. Broader paraphrases, VLM, ReAct,
MCP registration, UI, tactical prose and benchmark approval require separate work
and review. A VLM needs an approved local image/model rights boundary and separate
evaluation of observed-only visual interpretations. ReAct needs separately audited
tool registration, authenticated result adapters, allowlisted calls and bounded
iterations/timeouts. Neither may promote numerical traceability into prose
entailment or relax the unresolved benchmark. None is implemented by this step.

## Step 2.11R-A — audit-only immutable specification correction

The original report in commit
`3968f8cdf28995c11c12393675fbc3f862586832`, audit
`12060f067d3ce8552455f2e5b0e9c17670c448229f614ec9e0a64ad1a821b82d`,
contained a mutable-reference defect. Its published `frozen_specification`,
excluding only `specification_id`, hashed to
`45a4bd9d27dd4742966c0cc513345d1f181acd429be8ee7d03da7fd2871f21ab`
instead of the recorded specification ID. The runner retained `backend.identity`
by reference. Runtime startup subsequently added `process_id` and
`cloud_disable_log_confirmed`, changing the object serialized into the audit
after its fingerprint had been calculated.

The original private pre-inference specification was independently authenticated
at `.local_corpus/grounded_answer_recovery/specifications/427d22ff1e8cb47cff785edabbc1f51411e5bdfbd8e22f15e4162454e20f2d64.json`.
Its canonical hash, excluding only its ID field, is exactly
`427d22ff1e8cb47cff785edabbc1f51411e5bdfbd8e22f15e4162454e20f2d64`.
It contains neither runtime-only field. Removing exactly those two fields from
the previously published specification reproduces that saved object, without
reconstructing or inventing any original fields.

The runner now deep-copies pre-start model identity. The unchanged post-start
runtime identity, including its process ID and cloud-disable confirmation, remains
separately in the audit's top-level `model`. Neither `local_grounded_intent.py`
nor `LocalOllama`, its runtime behavior, generation guards or scientific algorithms
changed. The historical generator implementation fingerprint remains valid.

The corrected report uses the authentic saved specification and has audit ID
`67687802cc40b267a14ab1086cfd30f89323850237683c4dd58c6abfd4f5fe46`.
Its `specification_correction` records the original commit, audit ID, mismatch and
authority. Git history and the original private content-addressed audits preserve
the earlier report. Every other historical report field is unchanged, including
all 17 record/output identities, 11 published fact occurrences, original execution
durations, token counts, host controls, model/source identities and prior test
results. Those prior verification timings describe the original execution.

This correction ran **zero new model generations**, made no source downloads and
did not start Ollama. The authentic 17 private records were hash-checked locally;
their request/output hashes, question bindings, exact saved safe results, fact
projections, numeric verdicts, model/configuration/inventory bindings and pending
human-review restrictions were reconciled against the report. This is historical
authentication, not fresh inference, semantic review or a performance improvement.
Original results remain 3/3 supported and 6/6 unsupported requests, plus 4/4
supported and 4/4 unsupported probes; zero unsafe publications and zero completed
human reviews. Strict screen remains REJECT, benchmark NOT_ASSESSED, science
REVIEW_REQUIRED, and external transfer NOT_AUTHORIZED.

Read-only reproduction, with no model startup or fallback:

```powershell
$env:PYTHONPATH = 'src'
& .venv/integration/Scripts/python.exe tests/smoke_grounded_answer_recovery.py --offline-replay
& .venv/integration/Scripts/python.exe -m pytest -q tests/test_recovery_specification_integrity.py
```

Offline replay fails on missing/corrupt originals and exports only counts, IDs
and fingerprints. Ordinary regression tests use synthetic identities and journals,
with network, subprocess startup and model construction/generation blocked. They
also pin the tracked report's original 17-record results and unchanged historical
fields independently to fingerprints captured before this correction. No prompts,
model responses, research passages or private review content enter Git.

Correction regression checks passed **984 combined pytest tests and 279 subtests**
in 323.19 s: all 958 preceding cases plus 26 focused regression cases. Separate
unittest discovery passed 311 overlapping cases in 187.702 s, without counting
them twice. Compilation with warnings treated as errors, all 30 source-module
imports, ten-source offline manifest validation and dependency verification passed.
The separately executed cached preservation smoke also passed: four editions,
87 chunks, 80 omissions, 24 baseline response hashes, 420 contextual scoring
checks and 72 frozen pilot rankings remain intact. All 241 private files present
before this correction retained their byte hashes. The corrected report and new
cached-check metadata reports have separate content-addressed paths. No original
record, index, specification, review packet or previous audit was overwritten.
