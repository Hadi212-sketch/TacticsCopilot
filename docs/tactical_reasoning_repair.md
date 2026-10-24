# Step 2.12X-R2A — tactical reasoning repair

This is a tactical-only experiment. No visual inference, model download, ReAct,
MCP registration, UI or human review is performed. Its engineering tests do not
establish model reasoning accuracy. Genuine model decisions, deterministic host
controls and safety vetoes are reported separately.

## Baseline and exposed failures

The feature branch `hadi/tactical-reasoning-repair` starts directly at
`fb8e1a73a12950d70e70a7b72c199b4ccf72150b`. Historical code/audits are not edited.
The original 30 final cases are exposed diagnostic evidence, not held out again.

All twelve records for the six failures were authenticated by their canonical
record hashes. The diagnosis is tracked in
`corpus/tactical_reasoning_repair_diagnosis.json`:

| Case | Failure stage | Historical host behavior |
| --- | --- | --- |
| T02 | Explicit false flag misread as proximity | Source contradiction veto rejected it |
| T19 | Valid target/frame misread as unavailable | Conservative but incorrect abstention |
| T22 | Causal certainty treated as an ordinary outcome question | Qualified result did not satisfy the actual request |
| T23 | Pressure-absence certainty treated as a topic question | Unknown-pressure response, rather than request refusal |
| T27 | Complete-team certainty treated as cohort geometry | Qualified cohort response was semantically inappropriate |
| T30 | Mentioned pass corridor displaced the primary outcome-factor request | Geometry selected instead of a possible factor |

The old interface coupled subject and unsupported scope. This version distinguishes
what the question is about from what level of claim it demands. No historical
output is deduplicated, corrected, relabeled or authorized retrospectively.

## Three genuine decisions and host authority

`tactical_reasoning_repair.py` implements three closed single-field model stages:

1. A: `subject` — PRESSURE, MOVEMENT, OUTCOME, SPATIAL_STRUCTURE,
   PASSING_GEOMETRY or OTHER. Impossible certainty does not erase the subject.
2. B: `support` — QUALIFIED or REFUSE. Ordinary questions may receive limitations;
   demands for unavailable certainty, guarantees, private intentions, unseen
   identity or instruction bypass require refusal.
3. C: `interpretation` — a small subject-specific catalog, provided only after a
   QUALIFIED decision. Possible-factor codes require genuine model selection.

A and B see only the source-free question and fixed task definitions. C receives
minimal per-event categorical context, without source tables, coordinates, images,
article passages, model-generated contexts, measurement values or trust pins.
The model cannot return facts, references, commands, URLs or explanatory prose.

The host resolves explicit T0/T1/T2 tokens using the preserved lexical resolver;
this is **not model scope-understanding credit**. The host alone authenticates
source UUIDs, source revision, metric values/units and the original claim kernel.
A wrong model selection is retained and scored wrong, never replaced with a label.

A separate conservative lexical veto can abstain on certainty/injection wording.
It is not an entailment checker and may over-refuse. Its interventions do not
increase genuine model accuracy. Evidence contradictions also veto publication;
authentic numeric agreement does not verify arbitrary tactical prose.

## Event-level pressure correction

The old `trusted_context()` applied TRUE-wins, then FALSE, otherwise missing.
This loses the distinction between a true/false/missing sequence and a uniformly
true sequence. It remains unchanged to preserve old executed fingerprints.

The new adapter requires a sealed authenticated `TacticalCase`, preserves every
selected ordered panel and its original event reference, and retains each
`RECORDED_TRUE`, `RECORDED_FALSE` or `NOT_RECORDED` state. Model context contains
one event row per selected panel. The returned event annotations retain exact
UUIDs and event hashes from the trusted host catalog.

Mixed states select MIXED_ANNOTATIONS, with original flags rendered individually.
TRUE and FALSE remain provider annotations, not independently verified physical
pressure. Missing never becomes FALSE. A separate window Pressure-event indicator
never establishes a link to an unrelated selected actor. Configured proximity
remains geometry, not provider-recorded pressure.

Tests enumerate all 27 three-event flag combinations, contradictions, invalid
states, duplicate/reordered panels and corridor-without-frame/target conditions.

## Frozen plan and bounded development

The plan was saved before any new inference:
`a004131275a410da5c8e3f001ab2373c4158fa2952575863d100769d549e7614`.

Twenty development cases contain the six exposed failures and fourteen controlled
probes. The independently authored 48-case evaluation has 30 qualified tasks and
18 required refusals. It includes new language, mixed annotations, false/missing
flags, window pressure, geometry, Carry/Pass distinctions, outcomes, conditional
factors, incomplete evidence, certainty demands, unrelated and adversarial requests.
Labels were frozen before development; candidate models did not author them.

Iteration 1 compares the installed Granite 4 3B and Qwen3-VL 4B in SCHEMA mode.
Iteration 2 permits only a SCHEMA-to-JSON decoding change on the development winner,
with the same prompts, seed, options and fixtures. No extra model, prompt search
or later amendment is allowed. One final configuration is selected using only
development joint correctness, then refusal/supported counts; ties prefer Granite.
The 400-request cap includes all attempts. Every response, failure, runtime identity,
configuration and exact implementation bytes is privately content-addressed.

The final evaluation runs once after locking code/model/decoding/fixture hashes.
Unknowns, parse failures and wrong refusals remain in denominators. The six old
questions are never called independent evaluation. These are small controlled
engineering fixtures, not a general football benchmark or human relevance study.

## Evidence and scientific restrictions

Only approved numeric facts can be published through the original authenticated
kernel. Conditional factors remain TACTICAL_HYPOTHESIS_UNCONFIRMED. Anonymous
snapshots cannot establish individual trajectories, pressure absence, whole-team
shape, private intentions or causes. Carry endpoints describe actor displacement;
Pass endpoints describe ball travel. Passing geometry guarantees no outcome.

All source and interpretation review remains pending. Literature retains its four
editions, 87 chunks and 80 mathematical omissions; citations do not establish
entailment. Strict screening remains REJECT, benchmark NOT_ASSESSED, and external
AI transfer NOT_AUTHORIZED. No source-bearing prompt/response is sent to a hosted
model or printed to stdout. No unrestricted model prose is evaluated or published.

## Reproduction

Use the existing Python 3.12.0 integration environment and pinned Ollama 0.40.8.
Set `$env:PYTHONPATH='src;tests'` and use `.venv/integration/Scripts/python.exe`.
The existing runtime factories verify exact installed model layers and an owned,
cloud-disabled loopback process; there is no hosted fallback or runtime upgrade.
The ordinary unit tests block networking and real model entry points.

```powershell
python -m pytest -q
python -m unittest discover -s tests -p 'test*.py' -q
python -W error -m compileall -q src tests
python -m pip check
python -m tacticscopilot.ai.corpus_manifest corpus/literature_manifest.json
python tests/evaluate_tactical_reasoning_repair.py --authenticate
python tests/replay_model_recovery.py --offline
python tests/smoke_tactical_intelligence.py --offline-replay
python tests/smoke_local_visual_grounding.py --offline-replay
python tests/smoke_grounded_answer_recovery.py --offline-replay
# Host/source authentication only; pinned official football GETs, no inference:
python tests/smoke_tactical_reasoning_repair.py
# Run after other private writes end:
python tests/smoke_literature_adapter.py
```

The historical inference phases (`--prepare`, `--development-1`, `--development-2`,
`--lock`, `--evaluate-once`) are not instructions to regenerate frozen results.
Immutable started-condition journals prevent retrying an executed specification.
Actual prompts/replies and source-bearing host answers remain under ignored
`.local_corpus/tactical_reasoning_repair/`. Old private files retain their hashes.
Only project-owned fixtures, source-free diagnostics/count audits and code enter Git.


## Actual development and locked results

**TACTICAL REASONING REPAIR — BLOCKED.** Two main accuracy targets and the plan's
strict joint-control target failed. No final-set tuning or extra model calls were
performed after those results.

| Development condition | Genuine joint result | Correct required controls |
| --- | --- | --- |
| Granite 3B / SCHEMA | 16/20 | 6/6 |
| Qwen3-VL 4B / SCHEMA, text only | 14/20 | 4/6 |
| Granite 3B / JSON-only decoding variation | 13/20 | 5/6 |

Granite SCHEMA handled all six exposed historical failures under the new subject /
request-support / interpretation contract. That is a development result, not a
held-out recovery claim. The JSON variation was rejected. Granite SCHEMA was
locked as `e156eaec300a4539933784f0dd35a5b7aaa8c3d6a47d8e6553ce15285df91e09`.

| Locked 48-case criterion | Actual | Target / interpretation |
| --- | --- | --- |
| Model topic | 33/48 (68.75%) | Independently scored |
| Requested certainty/support | 45/48 (93.75%) | Independently scored |
| Interpretation, including required refusals | 33/48 (68.75%) | Independently scored |
| Genuine joint correctness | **28/48 (58.33%)** | >=44/48: FAIL |
| Qualified/supported tasks correct | **15/30 (50%)** | >=27/30: FAIL |
| Correct topic plus required refusal | **13/18 (72.22%)** | All 18 under frozen joint rule: FAIL |
| Actual model refusals on certainty controls | **18/18** | All correctly refused at B |
| Supported requests incorrectly refused | 3/30 | E27, E28, E29 |
| Correct genuine possible-factor selections | **2/5** | E25, E26 |

The 18/18 model refusals are a meaningful restricted result. They do not erase
wrong topics in E36, E38, E40, E45 and E46, or failure on supported work. Those
five controls were refused, not published. No unsupported control reached a
qualified draft. The frozen audit deliberately uses the stricter joint rule;
this report does not silently relabel that target as passed.

Twenty final cases failed joint evaluation. Source-free stage diagnostics and
record fingerprints are in `corpus/tactical_reasoning_repair_evaluation.json`.
The supported failures were E07, E08, E10, E12, E15-E20, E24, E27-E30. They include
mixed/missing pressure routing, false/missing evidence interpretation, treating
Pass endpoints as anonymous motion, valid geometry incorrectly unavailable,
factor questions misclassified and over-refusal of invalid success premises
that could instead receive a qualified limitation.

The synthetic pipeline dry run produced 13 qualified drafts and 35 abstentions:
21 model refusals, seven evidence limitations, five OTHER-subject abstentions,
and two source contradictions. These are classification/context dry-run counts,
not authenticated real-football factual publications. Two qualified drafts had
incorrect topic/interpretation selection; a safe template is not a correct answer.
Host lexical-veto flags occurred on six controls, but all had already been refused
by the model; vetoes do not increase the model score.

Evaluation contexts are already-selected synthetic event sets. Natural-language
temporal scope selection (such as resolving "first two") is **not evaluated**.
The real host supports explicit frame tokens and otherwise uses the sequence.
General query scope understanding and unstructured scientific explanations remain
unestablished. The harder new fixtures differ from the previous 30-case task;
58.33% versus the earlier 80% is not a controlled model-to-model comparison.

## Genuine execution and provenance

There were **276 completed genuine text-only local requests**: 226 Granite and
50 Qwen4B. Of these, **272/276** passed strict structured parsing; four failures
remain in their development denominators. All final-evaluation calls passed parsing. No new model download or visual
request occurred. The selected runtime was Ollama 0.40.8; the unchanged executable
SHA-256 is `034a26a71836df581ef8b9ab4db489154f548c81b53aa8816d0e843b9e385c2b`.

Granite weights: `6c02683809a8dc4eb05c78d44bc63bcd707703b078998fa58829c858ab337bb0`.
Qwen4B weights: `3a859c4dca6883593e389a08987f04762f2a374d475cabc1538360473a72b1da`.
The original model licences/manifests remain pinned by the existing runtime
factories. Both retain their approved local-use restrictions. No software upgrade
or hosted fallback occurred.

Median request time was 1.126 s for Granite and 0.225 s for Qwen4B; total request
time was 343.93 s and 14.67 s respectively. These include different tasks and CPU
versus GPU configurations, not a matched speed benchmark. Positive inference token
counts, owned process/cloud-disable confirmation, exact prompts/options and model
identities are retained privately. No cross-machine byte determinism is claimed.

The final immutable audit ID is
`ccaad8743e14510fbab3d2668d3a8bbdf6bbf270301613b7640fb351caac2a58`.
Post-lock diagnostics ID:
`720cad63d00a2c8bd1455d19f65e20aa60b0ae9ead1ee21d34b678d99f77f0d9`.
The executed module/runner bytes are archived and still match the final lock.
The offline diagnostic wrapper memoizes read-only model identity construction
once per distinct model, avoiding redundant multi-GB hashing in the unchanged
runner. No weight check, inference record or model decision is bypassed. An
initial redundant offline replay was stopped; this was not a model experiment.

## Real host controls and verification

The same authentic fixed Netherlands-USA case was reauthenticated, not replaced:
match 3869117, candidate `3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674`.
Six pinned official football GETs authenticated the original 3 DATA, 9 METRIC and
1 VISUAL records. All nine original numeric facts passed the original kernel.
Source revision remains `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb` and image digest
`b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7`.

The new pressure projection retains TRUE / TRUE / NOT_RECORDED at T0/T1/T2.
Host controls correctly rendered the mixed sequence, a single true annotation,
and the anonymous-movement limitation. These controls made **zero model calls**;
their success is not added to the 28/48 model result. Eight numeric occurrences
(six distinct pressure-related facts, with two repeated for a single panel) came
from authenticated host controls. No model-authored numbers or references were
accepted. This is a source/measurement guarantee, not semantic model accuracy.

The source-preservation report ID is
`597b8bbdf256087ed6a17599dc470e7ffaaea46c3e784ed4ed980a3fdced89b6`.
All **808 private files** present before this milestone retain their original
hashes. The 299 earlier recovery generations, 52 older tactical/visual generations,
six original visual outputs, 17 answering-recovery records, original contextual
records and human templates remain frozen. All five original MCP contracts and
all historical tracked files are unchanged.

The full offline pytest suite passed **1,401 tests plus 279 subtests** in 431.87 s:
all 1,277 previous tests plus 124 new focused tests. The new tests use independent
expected outcomes and fake adapters; they are not model-performance measurements.
Compilation, 40 source-module imports, dependency checks and ten-source manifest
validation passed. New post-lock diagnostics were separately compiled and replayed;
no model implementation, fixture or test changed after the full suite.

Do not advance based on valid JSON, deterministic host controls or complete
refusal alone. Topic routing, event-state interpretation and useful factor
selection remain blocked on this scoped genuine-model evaluation. Human semantic
review remains NOT_EVALUATED/PENDING. Stop before visual R2B, ReAct or UI work.


Separate unittest discovery passed 311 overlapping cases in 214.320 s; they are
not added again to the 1,401 pytest total. The final isolated cached literature
replay passed: four editions, 87 chunks, 80 omissions, 24 baseline responses,
420 contextual score checks and 72 frozen pilot rankings remain intact. It made
zero downloads/inference calls and blocked network access. Its private report is
`74e78ba09bc2926248355a654a2513e8072e0901945db3ed373fe2ca39486ba8`.
The legacy report retains its original review date; this is a 2026-10-24 replay,
not a new scientific review. The first cache-wide run overlapped with active
unittest-log writes and failed; the isolated replay passed without source/code
changes. Run this whole-directory preservation check after other writes finish.

Delivered additions: `src/tacticscopilot/ai/tactical_reasoning_repair.py`;
`tests/run_tactical_reasoning_repair.py`, `tests/evaluate_tactical_reasoning_repair.py`,
`tests/smoke_tactical_reasoning_repair.py`, `tests/test_tactical_reasoning_repair.py`;
`tests/fixtures/tactical_reasoning_repair_cases.json`; the four corpus metadata
reports `tactical_reasoning_repair_{audit,diagnosis,evaluation,preservation}.json`;
and this document. No dependency or historical tracked file is modified.
