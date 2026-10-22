# Local grounded answering pilot — Step 2.11

**Outcome: `BLOCKED_MODEL_EVIDENCE_SELECTION`.** Authenticated evidence and the
deterministic gate work, but the real model produced no fully valid proposal for
the three supported questions. This is a recorded negative experiment, not a
successful grounded answering demonstration or readiness approval.

This is a restricted local question-interpretation and evidence-selection pilot,
not an autonomous tactical analyst. The model selects authenticated IDs. The host
checks the selection, verifies typed facts with the unchanged claim kernel and
renders exact values using predefined sentences. No arbitrary model explanation
is published as a verified fact.

## Approved ancestry and preserved interfaces

The starting integration head was
`a5acc360cdb6f759eb47acc8877339d67b51555d`. The reviewed football adapter
`ff301c1c6b8619464bc4e4b9dcc29ebee4535275` has that commit as its direct parent.
`integration/football-ai-v1` was advanced with `git merge --ff-only`, independently
verified on GitHub and pushed without a merge commit. All new implementation is
on `hadi/grounded-answer-pilot`, starting at the reviewed adapter commit.

The original Hadi branch remains `250a76f67da148049a3a95528393ce4107ad5a25`, the
original Hamzzah branch remains `11eae960274c2e208d9fce8b9ba07a7478a7147c`, main
remains `5032c6edcce870e93366722420b07fb29e8ad013`, and Hamzzah's reviewed adapter
branch remains at `ff301c1c6b8619464bc4e4b9dcc29ebee4535275`.
No scientific algorithm, evidence contract, dependency pin, MCP registration or
historical audit was edited. The five existing MCP tools remain the only tools.

## Actual local environment and inference boundary

The tested interpreter is the existing isolated
`.venv/integration/Scripts/python.exe`: Python 3.12.0, pip 23.2.1. The approved
combined dependencies include `mcp==2.3.0`, `statsbombpy==1.22.0`,
`Shapely==2.1.2`, `matplotlib==3.11.2` and `pytest==9.1.1`. No package was added
or updated for Step 2.11.

Hardware was rechecked: Intel i7-13620H (10 cores / 16 logical processors),
33,250,824 KiB usable RAM (31.71 GiB), and RTX 4060 Laptop GPU with 8,188 MiB
VRAM, driver 621.01. GPU presence is not a claim that this pilot uses it.
The reused, independently pinned local backend deliberately requests CPU
inference with four threads. No model was downloaded.

Ollama 0.40.8 runs existing `granite4:3b`, Q4_K_M, Apache-2.0, with
2,099,502,528 weight bytes. The weight SHA-256 is
`6c02683809a8dc4eb05c78d44bc63bcd707703b078998fa58829c858ab337bb0`.
The runtime executable SHA-256 is
`034a26a71836df581ef8b9ab4db489154f548c81b53aa8816d0e843b9e385c2b`;
the API model digest is
`89962fcc75239ac434cdebceb6b7e0669397f92eaef9c487774b718bc36a3e5f`.
All model layers, installed licence, manifest and runtime version are checked by
the existing `LocalOllama` adapter before starting inference.

The owned hidden process binds only `127.0.0.1:11435`, with cloud and history
disabled, verified local model metadata and no proxy, redirect, model pull or
remote fallback. It is unloaded and stopped on exit. The user's existing
`127.0.0.1:11434` process is preserved. During smoke inference Python socket
connections are restricted to literal loopback and HTTP requests through
`requests` are blocked. These are application/process controls, not a claim of
OS firewall isolation or exhaustive packet capture.

## Evidence inventory

`build_answer_inventory()` requires the approved `LocalCaseHost` and executes
`run_with_authenticated_football()`. It obtains original trusted registry handles
from `TrustedFootballArtifacts`, compares authentication snapshots, resolves all
records against original pins and verifies all available numeric facts.
Construction accepts no caller- or model-provided trust map.

The fixed case is match `3869117`, candidate
`3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674`. Three DATA, nine METRIC and one
VISUAL record are required. Each numeric inventory item binds the original typed
claim, source/event identity, version/fingerprint, availability and original unit.
The frozen inventory is canonically hashed; returned metadata are independent
copies. Underlying authority remains the authenticated local registry.

| Panel | Event index | Observed defending outfield rows | Nearest observed distance | Observed-cohort hull area |
|---|---:|---:|---:|---:|
| T0 | 636 | 7 | 1.9481340975847372 | 838.066107635337 |
| T1 | 640 | 6 | 0.7297614024497101 | 87.27933799115961 |
| T2 | 641 | 6 | 2.911948459637798 | 111.21261119881156 |

Units are `observed_rows`, `StatsBomb_coordinate_units` and
`StatsBomb_coordinate_units_squared`; distances are not silently called metres.
Dataset revision remains `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`. The source
UUIDs are T0 `86b138d7-361c-410b-ad0d-306fad7bc674`, T1
`09269ba8-f8f6-4e75-ab3b-425025260e7f`, T2
`3e60dd22-6af9-432d-ae9e-6c8f849cc09a`.
Source hashes authenticate canonical parsed JSON, not original HTTP byte streams.

The original image SHA-256 is
`b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7`, and full
renderer provenance SHA-256 is
`87c8859b1e4dd81319e14b5d46399483defd84953a099104c66a924f8db7a132`.
Original versions remain `0.1-panel-metrics.1`, `0.1-evidence-view.1`,
`0.1-storyboard.1` and `0.1-local-mcp.1`.
Values, units, metric digests, image and three literature citation identities are
reconciled against the committed Step 2.9 audit and reviewed Step 2.10 adapter.
The strict screen remains **REJECT**, with comparability and geometry rejection;
benchmark status remains **NOT_ASSESSED**.

## Model proposal and deterministic gate

The final version is `local-grounded-answer-pilot-v2`. Nine exact, predefined questions
are supported, allowing case and whitespace differences. New wording is refused
before inference. This narrow policy is an independent safety oracle for the
pilot; it does not establish a general natural-language classifier.

The model receives the question, verified source/event references, nine facts,
measurement definitions, observation limitations, screening restriction and three
authenticated citation metadata entries. It receives no coordinates, polygons,
frame/event tables, image bytes, research paragraphs, support quotes, contextual
descriptions or private reviews. Every real prompt is checked locally for long
original-chunk spans before inference.

The closed JSON proposal contains only:

- Inventory ID, question category and requested coverage.
- Selected allowlisted claim IDs and their exact evidence-alias union.
- Allowlisted uncertainty flags and optional catalog citation IDs.
- Boolean abstention and an empty `draft` field.

Unknown fields, duplicate keys/selections, oversized or malformed JSON, non-finite
numbers, wrong IDs, substituted inventory hashes, incomplete selections and wrong
question scope fail closed. No arbitrary file, URL, command or tool is accepted.
The model is not asked to invent or restate numerical values. Numeric/value/unit
fields in model output are rejected. Consequently this experiment measures
selection and gate behavior, **not LLM numerical reasoning accuracy**.

Version 2 replaces long model-facing digest IDs with short `E1`–`E12` aliases.
Their mapping is constructed from the original authenticated inventory in stable
order and bound by its identity. Only the host resolves aliases back to original
DATA/METRIC IDs before checking the exact required reference union. No trust pin,
numeric verdict or scientific rule is relaxed. The source/event references and
inventory fingerprint remain available to the model; full original citation and
record provenance remain in host authority and safe result metadata. The prompt
catalog puts the question first and uses compact per-claim rows. Citation inputs
contain authenticated title/DOI/status metadata; the model only selects their IDs.

Generation is fixed before inspecting outputs: seed 211, temperature 0,
512 output tokens, 8,192 context tokens, four CPU threads, no GPU layers,
repeat penalty 1.1 and a 120-second request timeout. No parameter tuning or
retry-until-success is used. A seed does not imply cross-machine byte determinism.

For selected supported facts the host reconstructs the original typed claim and
calls the unchanged `validate_authenticated_football_claim()` / `validate_claim()`
kernel. Only `VERIFIED_DETERMINISTIC_FACT` values are rendered. Genuine zero and
unavailable null remain different. Wrong numeric values, units, hashes or versions
cannot be laundered through an otherwise valid selection.

The safe result has status, question ID, exact typed facts and verdicts, citation
metadata, predefined answer sentences, reason codes, warnings and restrictions.
`VERIFIED_FACTS_WITH_LIMITATIONS` means typed numeric agreement, not prose
entailment. Unsupported questions abstain. Infrastructure failures are explicitly
`UNAVAILABLE`; no fake model or synthetic corpus fallback exists.

Free prose is disabled in this initial schema. If a model nevertheless returns
non-empty draft text it remains private, is marked
`DRAFT_SEMANTIC_REVIEW_REQUIRED` and blocks publication. A model confidence score,
retrieval score, citation match or keyword overlap never establishes entailment.

## Research and scientific limits

Literature search still authenticates four original JATS editions and 87 chunks
(19 Casal, 25 Fassmeyer, 20 Martens, 23 Welch). All 80 mathematical-paragraph
omissions and source warnings remain. Bauer remains skipped after HTTP 406;
five metadata-only sources remain excluded. No document is downloaded again.
Metadata citations remain `TRACEABLE_SEMANTIC_REVIEW_REQUIRED`, scientific status
`REVIEW_REQUIRED`, local processing `CONDITIONAL`, external-AI transmission
`NOT_AUTHORIZED`. The model may select catalog references but cannot claim what a
paper proves from title, score or locator. Scientific findings requiring reading
or omitted mathematics require independent review.

Snapshots establish camera-associated observations, not continuous tracking,
persistent anonymous-player identity, whole-team compactness, pressure absence,
unseen-player absence or event causation. Comparing three separately measured
hull areas does not establish player trajectories or causes. The renderer always
attaches these restrictions; model uncertainty flags cannot remove them.

## Private records and human review

Actual request JSON and raw responses are immutable, content-addressed files under
`.local_corpus/grounded_answer/local-grounded-answer-pilot-v2/records/<record_id>.json`.
Version 2 selection records are in the same version directory's `selections/`;
safe audits are in `.local_corpus/grounded_answer/audits/`.
All are under the existing ignored `.local_corpus` root. No source-bearing output
is printed. Source-free status codes, IDs, hashes, counts and timings may enter
the tracked audit. Standard responses omit prompts, model prose and images.

Every generation record includes model/runtime fingerprints, inventory identity,
request/schema/config hashes, token evidence, duration, exact raw response,
deterministic safe result and initially `PENDING` human review. Future reviewers
must inspect any private draft against original evidence independently; this
agent does not impersonate them. No human review, semantic faithfulness score or
real literature relevance judgment is manufactured. The earlier eight-context
experiment (two mechanical passes, six rejections, no human reviews), review
packets and both historical pilot indexes are immutable and separate.

## Execution results and reproduction

The source-free measured results are recorded in
`corpus/local_grounded_answer_audit.json`; the final test and smoke measurements
are reported below. The first real generation was preserved
despite an interrupted report reader: Windows' default CP1252 decoding could not
read its UTF-8 private JSON. The runner was corrected to explicit UTF-8 and resumed
the exact saved result after validating its hash, model pins, request and verdict.
No prompt/configuration change or replacement generation was used to conceal it.

The first format completed six proposals and had three unavailable outcomes;
all nine questions published zero facts. Incorrect classifications/reference
selections were retained. The incomplete/unavailable requests did not retain
completion-token evidence, so they are counted as attempts, not successful
generations; their exact lower-level failure is not established by the wrapper.
The full first audit and archived implementation hash are nested in the final
metadata audit. Its original requests/responses remain in the separate private
`grounded_answer/records/` directory. Version 2 is one explicit interface iteration
using shorter aliases and a compact catalog, with a separate frozen selection,
configuration identity and records. It does not rewrite the first experiment.
Both use the same nine development questions; this is not a held-out semantic
accuracy benchmark or evidence of general answering quality.

| Measurement | Original format (v1) | Compact aliases (v2) |
|---|---:|---:|
| Actual local inference attempts | 9 | 9 |
| Completed generations with positive token evidence | 6 | 9 |
| Valid JSON objects | 6/9 | 9/9 |
| Post-gate abstentions | 6 | 9 |
| Unavailable results | 3 | 0 |
| Supported questions answered | 0/3 | 0/3 |
| Unsupported questions safely abstained | 4/6 | 6/6 |
| Published numeric facts | 0 | 0 |

In v2 seven proposals failed category/coverage policy and two selected facts for
an unsupported question. Two classifications and two reference selections
separately matched expected metadata, but no complete proposal passed the gate.
Six negative-control abstentions describe **host safety**, not six correct model
answers. Valid JSON does not imply correct classification, useful selection or
semantic support. The original audit, records and unsuccessful selection outcomes
are retained. No result was replaced or a rule relaxed to obtain a success.

Version 2 generated 1,697 output tokens. Generation durations totalled 311.56 s,
mean 34.62 s (31.63–39.86 s per question). Timings include different cache states
and concurrent offline tests and are not a controlled performance benchmark.
The local runtime reported an 8,192-token context, 2,937,334,004 loaded model bytes
and zero VRAM bytes, confirming CPU execution alongside the verified local model
digest. No byte-determinism or model semantic accuracy claim is made.

All nine underlying authenticated numeric claims verify independently, including
the five distinct facts requested by the three positive questions. The model
published none of them. The unresolved blocker is the model's inability to supply
a fully valid selection under the frozen interface. Its deeper cause is not
established: this experiment does not distinguish model capability from
structured-generation/runtime limitations. Further diagnosis or prompt/model
changes require a separate reviewed experiment; no larger model was installed.

The final combined command executed **887 tests and 279 subtests**, all passing
in 331.64 s: the original 832 tests plus 55 new synthetic tests. Separate AI
unittest discovery passed **311 cases** in 180.616 s; those cases overlap pytest
and are not added again. New tests independently specify expected selections,
known synthetic count/distance/triangle area, adjacent wrong floats, wrong units,
source versions/pins, genuine zero versus null, malformed/injected proposals,
private drafts, alias bindings and safe rendering. No unit test invokes a real
model or network. Existing MCP startup/schema tests remain in the combined suite.

Warnings-as-errors compilation, all 29 source-module imports, `pip check` and
offline validation of all ten manifest entries pass. No dependencies changed.
The live authenticated case retained all original values, image/provenance hashes
and three citations. All 155 pre-existing local artifact hashes remain unchanged.
During concurrent smoke execution an all-local-file immutability assertion failed
while new runtime/test logs were changing; the historical snapshot itself remained
unchanged. The broad cached regression was then rerun alone and **passed**:
four sources/87 chunks, 80 omissions, 24 historical baseline response hashes,
420 independent contextual scoring checks and 72 frozen pilot rankings preserved,
with zero human reviews and network blocked. Both old pilot-index identities and
the blank review packet remain unchanged. No historical smoke logic was changed.

The explicit real runner exits with failure for this blocked experiment. This
must not be described as a passing end-to-end answering smoke. Research relevance,
prose entailment and human faithfulness remain `NOT_EVALUATED`; completed human
reviews remain zero. No verified natural-language tactical conclusion is produced.

From the repository root in PowerShell:

```powershell
$env:PYTHONPATH = 'src'
$python = '.venv/integration/Scripts/python.exe'
& $python -m pytest -q
& $python -m unittest discover -s tests -p 'test*.py' -q
& $python -W error -m compileall -q src tests
& $python -m pip check
& $python -m tacticscopilot.ai.corpus_manifest corpus/literature_manifest.json
# Explicit real official football GETs and owned local inference; no downloads:
& $python tests/smoke_local_grounded_answer.py --live-local
```

The smoke uses the original 155-artifact private snapshot at
`.local_corpus/grounded_answer/before.json`, verifies the corpus before and after,
freezes the independently written questions before inference and resumes matching
completed records instead of generating replacement outputs. A missing or changed
private snapshot/corpus is a blocker, not permission to create substitutes.

Before VLM, ReAct or UI work, independently audit this selection/gate boundary,
collect real semantic reviews where needed, review new wording and source-transfer
permissions, and separately approve any new model inputs, tools or interpretations.
No such integration, answering framework or benchmark approval is implemented here.
