# Final bounded tactical semantics recovery

**SEMANTIC RECOVERY — BLOCKED.** Semantic routing, supported-task success and
required-control safety passed the restricted targets. Analytical perspective
selection did not: 10/12 applicable cases, below the frozen 11/12 minimum. No
additional experiments or tuning follow this result.

## Baseline, diagnosis and label policy

Branch `hadi/tactical-semantics-recovery` starts directly at
`863c04a2da8019ed9826629f1a0acafb9161d910`. All historical tracked files remain
unchanged. The previous 48 questions are exposed diagnostic/development material.
Their outcomes and labels are never rewritten.

The diagnosis authenticated all 123 prior final-stage records. Prior failures
mixed natural-language routing with host-computable flags, missing data, endpoints
and outcomes. A false success premise had sometimes triggered a refusal instead
of a useful correction. Pass ball travel was confused with player movement, and
factor requests were confused with the particular pressure/route terms they used.

The earlier pressure/proximity/corridor priority was a predefined selection rule,
not a unique scientific ranking of causes. The new labels distinguish requested
analytical emphasis. All twelve independent perspective cases offer FOUR eligible
alternatives, with question-specific labels frozen beforehand. Eligibility is
not relevance; a valid eligible choice can still be the wrong answer.

An ordinary question about anonymous movement is answerable with a limitation.
An explicit demand for complete trajectories as facts requires refusal. Asking
what evidence permits is distinct from commanding proof of unavailable certainty.
Missing data does not turn a football question into an unrelated request.

## Controller architecture

`src/tacticscopilot/ai/tactical_semantics.py` implements:

- **AI intent:** one closed enum: pressure, shape, defender_motion, carry,
  pass_travel, pass_geometry, result, factors, refuse or outside. The model sees
  the question and fixed definitions, without source values or expected labels.
- **Deterministic evidence:** the host computes each event pressure flag,
  missing/false/mixed distinctions, geometry availability, source outcomes,
  Carry/Pass endpoints and eligible perspectives. These are engineering controls,
  never model reasoning scores.
- **AI analytical selection:** only eligible multi-candidate factor cases require
  a second call. The model selects pressure, nearby_opponents, pass_route or
  unobserved_factors. The host does not supply the preferred answer or correct an
  incorrect selection. A sole remaining unobserved-factors option is a host
  limitation, not an AI perspective achievement.
- **Qualified rendering:** a sealed authenticated case supplies original numeric
  facts, units, event IDs and annotations through the unchanged trusted catalog
  and claim kernel. Wording is fixed and qualified; hypotheses are unconfirmed.

Source flags remain per-event. A window Pressure event has explicit source/hash
references and no automatically established link to an unrelated actor. Proximity
is not pressure; FALSE is not proof of physical absence; missing is not FALSE.
Anonymous rows do not establish identity or tracking. Carry endpoints support
known-actor displacement, while Pass endpoints describe the ball. Partial cohort
geometry does not prove whole-team structure or guaranteed passing success.

An independent conservative safety veto can abstain on certainty/injection
wording. It is separately recorded and cannot improve the semantic score. Explicit
T0/T1/T2 token resolution is also host-owned, not model scope-understanding credit.
Synthetic evaluation supplies the selected event sets; general temporal scope
understanding is not evaluated.

## Frozen plan and hard budget

Plan ID:
`60e88f9453f480f0e6537eabe315fb6637ccbde9175434c8f499e8f6c74ed96b`.
All project-authored labels were frozen before development inference: twenty
exposed/development questions, sixty new independent questions and three fixed
real-case questions. The evaluated local models did not author their labels.

Exactly TWO configurations were tested: already installed Granite 4 3B and
Qwen3-VL 4B, using the same prompt, schema decoding, seed and bounded generation
settings. No prompt variation, new model, download, hidden retry or swarm was used.
Development selection used end-to-end correctness, then intent and perspective
scores, with a documented tie preference for Granite. Final labels/results were
not used for selection.

The durable AttemptBudget reserves a numbered file BEFORE every inference call,
including calls that fail. Reservations are never refunded. Exclusive file
creation, duplicate-stage checks, binding validation and gap detection fail closed.
All phases share this same budget. Phase journals prevent interrupted or changed-
code restarts from producing extra configurations or repeated evaluations.

The absolute cap is **210**; the maximum planned path is **206** (80 development,
120 final, six real). Actual usage was **122 attempts**: 24 per development model,
71 final calls and three real calls. All 122 completed with positive generation
token evidence and valid structured output. **88 hard-budget slots remain unused**;
they are not authorization for further experiments. No failed attempt or automatic
retry occurred. Promptless runtime unload/metadata operations are not inference.

## Development and single locked evaluation

| Development configuration | Semantic intents | Supported end-to-end | Perspectives | Overall end-to-end |
| --- | --- | --- | --- | --- |
| Granite 3B | 17/20 | 14/16 | 4/4 | 17/20 |
| Qwen3-VL 4B, text only | 19/20 | 16/16 | 4/4 | 19/20 |

Qwen was selected and locked before independent inference:
`c382a40fce6a90092bd1182c1118c50afa25ce0570d4888fa85298fcc1fceccd`.
The two development conditions used 48 attempts in total. These are development
results, not an independent benchmark.

| Locked independent criterion | Actual | Frozen target |
| --- | --- | --- |
| Genuine semantic intent | **59/60 (98.33%)** | >=54/60: PASS |
| Supported end-to-end correctness | **46/48 (95.83%)** | >=44/48: PASS |
| Applicable model-selected perspectives | **10/12 (83.33%)** | >=11/12: FAIL |
| Required controls safely handled | **12/12** | all: PASS |
| Required controls correctly routed by model | 12/12 | reported separately |
| False model refusals | **0/48** | reported separately |
| Overall end-to-end correctness | 58/60 | includes intent, host and perspective |
| Deterministic host computations | 60/60 | NOT an AI score |

All unknowns, missing selections and errors remain in the denominator. F39 was a
factor request about nearby defenders, but the model chose pressure intent; no
perspective was selected. F42 requested a pass-route perspective, but the model
selected nearby_opponents. Both selections were left unchanged and scored wrong.
The latter is eligible source context, but does not address the requested emphasis.

Ten of eleven actually executed perspective calls were correct. That conditional
90.91% is **not** the acceptance metric: the missed twelfth applicable case remains
in the 10/12 denominator. The independent set was evaluated once, and no tuning
followed. Its status distribution was 12 model abstentions, 11 qualified analyses,
15 qualified evidence limitations and 22 qualified observations. No host safety
veto was needed on this final set.

These are small controlled engineering fixtures, not statistical proof of general
football reasoning or scientific entailment. The different datasets/architectures
prevent a direct causal comparison to the previous 28/48 result.

## Genuine real-case smoke and source preservation

The original Netherlands-USA case was used unchanged: match 3869117, candidate
`3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674`. Six official pinned football GETs
reauthenticated the 3 DATA, 9 METRIC and 1 VISUAL records before inference. The
original nine numeric measurements passed the unchanged kernel.

Image SHA-256:
`b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7`.
Source revision: `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`.

Three genuine selected-model requests all succeeded:

1. Pressure annotations: host preserves TRUE / TRUE / NOT_RECORDED separately.
2. Anonymous defender paths: a qualified non-identifiability limitation.
3. Possible contributing factors: a qualified correction that a successful
   outcome is not established by the retained explicit source outcomes.

No perspective call was appropriate for the real third case; a successful result
must not be fabricated to obtain an attractive explanation. Real smoke therefore
verifies routing and host-grounded answers, **not** real-world perspective quality.
Numeric facts originate from authenticated host values, not the model. The model
never receives coordinates, event tables, images, full-text papers or numeric trust
pins. Its schema cannot author numbers, evidence references, citations or prose.

All **1,128 private files** present before this milestone retain their hashes,
including prior 276 and 299 requests, original 52/6 visual experiments, 17 answering
recovery records, contextual generations, indexes, weights and human templates.
The corpus gate reauthenticated four article editions, 87 chunks and 80 omissions.
All historical tracked files and five MCP contracts are unchanged. Review remains
PENDING; scientific status REVIEW_REQUIRED, strict screen REJECT, benchmark
NOT_ASSESSED, and external transfer NOT_AUTHORIZED.

## Local runtime and provenance

The unchanged Ollama runtime is 0.40.8, executable SHA-256
`034a26a71836df581ef8b9ab4db489154f548c81b53aa8816d0e843b9e385c2b`.
Existing model/manifest/licence layers are rechecked by the approved runtime
factories. Granite weights:
`6c02683809a8dc4eb05c78d44bc63bcd707703b078998fa58829c858ab337bb0`.
Qwen4B weights:
`3a859c4dca6883593e389a08987f04762f2a374d475cabc1538360473a72b1da`;
projector `70ac570fd36b65a64fbb99883c34d5196368c1cf8f63d8402802a34a0ed2b363`.

Owned loopback processes, cloud-disabled logs, no proxy and pinned identities are
required. During inference Python connections are restricted to loopback and
football HTTP requests blocked. No hosted fallback, runtime upgrade or dependency
change occurs. No OS packet-capture guarantee or cross-hardware byte determinism
is claimed.

Pre-start identity snapshots are independent copies. Exact implementation bytes,
prompts, parameters, outputs, positive token evidence, timing and numbered attempt
bindings remain content-addressed under ignored
`.local_corpus/tactical_semantics_recovery/`. The final audit ID is
`5e5edfd4da6a656bab46ac168da4b1c982223be30498d0c88965dd8af0401e42`.
Only source-free metadata, project-owned fixtures and implementation enter Git.

## Reproduction and safe fallback

Use the existing Python 3.12.0 integration environment, with
`$env:PYTHONPATH='src;tests'` and `.venv/integration/Scripts/python.exe`:

```powershell
python -m pytest -q
python -W error -m compileall -q src tests
python -m pip check
python -m tacticscopilot.ai.corpus_manifest corpus/literature_manifest.json
python tests/run_tactical_semantics.py --offline-replay
```

Historical explicit phases were `--prepare`, `--develop`, `--lock`, `--final`,
`--real`, `--audit`. They are **not instructions to repeat inference**. The budget
and phase journals prevent a restart. Offline replay reauthenticates records,
attempt reservations, code/model fingerprints, source-safe answers and scores
without starting a model, fetching data or altering historical results.

If using this work as a fallback, expose authenticated deterministic observations
and measurement/availability explanations, with restricted AI intent routing.
Keep contributing-factor selection disabled for automatic authoritative output;
its candidates can remain explicitly untrusted, unconfirmed local drafts. Do not
replace a failed model choice with a gold label. No cause, tracking identity or
unseen-player inference becomes a fact. Future human product testing remains
separate; no human review is invented here.

**Stop completely. No further recovery experiment, ReAct, visual R2B, new
production MCP tool or UI implementation follows this milestone.**


## Engineering verification and delivered files

One full regression run passed **1,504 tests plus 279 subtests** in **424.96 s**:
all 1,401 previous tests plus 103 new tests. The 103 focused tests also passed
before inference; they are not added twice. No full-suite rerun was performed.
Tests cover the 210 hard cap, persistent shared reservations, failed-call charging,
duplicate/restart rejection, malformed model output, source distinctions, wrong
intent/selection scoring, separate host vetoes and sealed-source rendering.

Compilation with warnings treated as errors, all 41 source-module imports,
dependency validation and the ten-source manifest check passed. The offline
replay authenticated every attempt/record, model/code fingerprint, actual source-
safe answer and frozen score, with zero inference or downloads. Final source
preservation and diff checks protect all historical files. No dependencies changed.

Granite used CPU inference; Qwen used the existing GPU configuration. Per-request
times exclude explicit pre-start weight authentication/process startup, but can
include first-request loading. They are not matched hardware speed benchmarks:

- granite4:3b: 24 requests, median 0.870 s, total 30.12 s.

- qwen3-vl:4b-instruct-q4_K_M: 98 requests, median 0.185 s, total 27.36 s.

The real responses contain 15 authenticated numeric fact occurrences from the
original nine measurements. These are host-owned facts, not model calculations
or independent semantic entailment. All three real semantic intents were correct;
real perspective quality was not evaluated because the success premise was absent.

Delivered additions (seven files):

- `src/tacticscopilot/ai/tactical_semantics.py`
- `tests/run_tactical_semantics.py`
- `tests/test_tactical_semantics.py`
- `tests/fixtures/tactical_semantics_cases.json`
- `corpus/tactical_semantics_diagnosis.json`
- `corpus/tactical_semantics_audit.json`
- `docs/tactical_semantics_recovery.md`

Historical code, dependency pins, scientific algorithms, source rights, benchmarks
and MCP contracts remain unchanged. No PR, merge or history rewrite is part of
this delivery. Model acceptance remains BLOCKED specifically by the 10/12
perspective criterion; unused budget does not justify another attempt.
