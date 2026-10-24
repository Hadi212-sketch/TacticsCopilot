# Step 2.12X-R — bounded model recovery: targets not met

**TACTICAL MODEL RECOVERY — BLOCKED.** Genuine model participation improved, but
the locked independent evaluation missed the tactical and VLM-only acceptance
thresholds. Hybrid pixel verification performed well on the controlled synthetic
format; it is not evidence that the VLM itself recovered. No further inference,
prompt tuning, ReAct, MCP registration or UI work follows this milestone.

## Baseline, original failures and scientific boundary

Branch `hadi/tactical-model-recovery` starts directly at approved
`73ddb86aa6420e332a6e93efc37fe3c32262e15e`. Original tracked files remain unchanged.
The capability matrix, old 52 outputs, six earlier visual outputs, 17 successful
intent-recovery records, eight contextual-generation records, literature corpus,
five MCP contracts and original numerical/scientific algorithms are preserved.
All human review remains PENDING; evaluations here are automated.

Offline replay authenticated all 52 historical requests, outputs, source/image
bindings, specs and archived implementations. Private diagnosis
`bcc2fa83834380470b18ebe3ebb09c6c816b1992b8707c32bb4f63c73ef7e338`
supports `corpus/model_recovery_failure_matrix.json`:

- All eleven tactical responses had valid JSON with the expected field set;
  every response repeated selections. None invented an out-of-catalog alias.
- Diagnostic deduplication **still leaves ten of eleven failing** source scope
  or question-policy checks. It is never applied to authorize a historical record.
- Only four original raw question families were correct. Pressure-category and
  hypothesis-basis failures were distinct from duplicate-list failures.
- All 41 visual requests contained decodable authenticated PNGs and positive
  vision-token evidence. The evidence does not show omitted image transmission.
- None of the 52 prompts explicitly included its response schema. This and the
  coupled output fields are plausible contributors, not proven causes.
- Single crops still allowed three output panels, lost shared legend context,
  and sometimes fabricated panels. Marker overlap limits perceptual counting.

The saved 4B `template` is `{{ .Prompt }}`, but its actual renderer/parser is
`qwen3-vl-instruct`, template source `renderer_parser`, requiring runtime 0.30.0.
The installed 0.40.8 runtime meets that requirement. The placeholder alone is
**not evidence that system messages or images were ignored**. Official
[renderer code](https://github.com/ollama/ollama/blob/main/model/renderers/qwen3vl.go)
handles both. No runtime defect or quantization cause was established.

## Models, local runtime and one conditional acquisition

Existing Granite 4 3B, Qwen3-VL 2B and Qwen3-VL 4B weights were authenticated and
tested independently. Existing runtime, model files and historical outputs were
not replaced. The current machine reports i7-13620H / 16 logical processors,
33,250,824 KiB usable RAM, 18,862,804 KiB initially free, and RTX 4060 Laptop GPU
with 8,188 MiB VRAM / 7,947 MiB initially free. Python is 3.12.0, Ollama 0.40.8.

The preregistered conditional acquisition was triggered only after both existing
VLMs and the permitted decoding comparison remained below 90% development accuracy.
Exactly one additional [official Qwen2.5-VL 3B](https://ollama.com/library/qwen2.5vl:3b)
was downloaded: **3,200,627,168 bytes**, Q4_K_M, qwen25vl family, approximately
3.75B parameters, with local `vision`/`completion` support. The official registry
licence blob was downloaded via its HTTPS storage redirect, checked against the
official manifest hash and verified as Apache-2.0. No mirror, hosted inference,
global runtime upgrade or extra Python dependency was used.

| Additional-model identity | SHA-256 |
| --- | --- |
| Official registry/API manifest | `fb90415cde1ef08aa669ae74b082d49b158729b6db1ab183c941417d507e71a1` |
| Installed manifest | `85ba0d3634ea7ffa04c0d5d39d7830c94a69c5c63fdb5e4bf1af6251440aae96` |
| Integrated vision/model GGUF | `e9758e589d443f653821b7be9bb9092c1bf7434522b70ec6e83591b1320fdb4d` |
| Apache-2.0 licence | `832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e` |

There is no separate projector layer for this package: vision is integrated in
the pinned GGUF, so no standalone projector hash is invented. The existing 4B
language/projector pins remain `3a859c4dca6883593e389a08987f04762f2a374d475cabc1538360473a72b1da`
and `70ac570fd36b65a64fbb99883c34d5196368c1cf8f63d8402802a34a0ed2b363`.
All models use the unchanged executable
`034a26a71836df581ef8b9ab4db489154f548c81b53aa8816d0e843b9e385c2b`.

Existing owned runtimes use dedicated loopback ports 11435–11437; the conditional
model uses 11438. Cloud/history are disabled, proxies removed, occupied ports
rejected, and actual tags/layers/capabilities checked. Python inference connections
are restricted to loopback and football HTTP access is blocked during generation.
Fourteen new owned-runtime logs confirm cloud disabling; twelve contain GPU
offload evidence, while the two Granite runs explicitly use CPU. This is not an
OS firewall or packet-capture claim. Only owned processes are stopped.

## Preregistration, bounded development and final lock

Before any new inference, independently authored labels and PNG hashes were frozen:

- Plan: `ec51c0a82024ce27974965841fbc3b8e708a9124f19f403462c412324f0117b8`.
- Sixteen tactical development cases: the original eleven scenarios plus five
  topic/limitation probes. Historical real context was reconciled with its pinned
  saved case: true pressure flags, one Pressure event and valid recorded pass geometry.
- Thirty distinct independent tactical cases cover pressure true/false/absent,
  anonymous motion, Carry versus Pass endpoints, missing frames/targets, shape,
  outcomes, invalid success premises, causal certainty, whole-team certainty,
  unrelated questions and instruction injection.
- Six development and 26 independent visual images cover novel positions,
  numerosity, empty cohorts, legends, color distractions, boundary overlap,
  occlusion, ambiguous labels, partial camera boundaries and multi-panel displays.
  The original S01–S05/R01 remain historical development evidence, not held out.

The first recovery interface used two fields for topic/scope and two for
finding/hypothesis, with no arrays. The schema was included in the prompt, as
[Ollama recommends](https://docs.ollama.com/capabilities/structured-outputs).
The second iteration changed **only** SCHEMA decoding to JSON mode for the best
development model in each task; prompts/options stayed unchanged. Neither met targets.

One explicit, preserved amendment was then frozen **before independent inference**:
`bc02f215d04f40809b020bba8da39ae0339bb3faf7fc7b9b561a0e75f7160560`.
It authorized a final scalar decomposition on Granite and the best existing 4B,
plus the already conditional acquisition's single visual condition. It retained
the 300-request cap, forbade further iterations and did not change any labels.
This is a transparent amendment to the original two-iteration design, not a claim
that the initial plan already specified every later interface detail.

| Development condition | Genuine result |
| --- | --- |
| Two-field tactical / SCHEMA: Granite | 1/16 exact joint |
| Two-field tactical / SCHEMA: Qwen3-VL 2B | 0/16 |
| Two-field tactical / SCHEMA: Qwen3-VL 4B | 5/16 |
| Same 4B tactical prompt / JSON decoding | 5/16 |
| Final scalar decomposition: Granite | 7/16; 3/11 original scenarios |
| Final scalar decomposition: Qwen3-VL 4B | **14/16; 9/11 original scenarios** |
| Visual / SCHEMA: Qwen3-VL 2B | 17/36 properties |
| Visual / SCHEMA: Qwen3-VL 4B | 29/36 |
| Same 4B visual prompt / JSON decoding | 29/36 |
| Conditional Qwen2.5-VL 3B visual condition | 19/36; rejected as a replacement |

Final scalar 4B development errors were the explicit false-pressure scenario and
one successful-outcome/hidden-factor interpretation. The final configuration was
selected on development scores only and locked as
`f8130aff3dff86659957eb78034bb836e84704223d154bbf0f07472ed9be70a5`.
One final independent evaluation ran; no held-out result was used for tuning.
Every condition preserves its own code/prompt/model fingerprints and immutable
private requests/replies, including unsuccessful iterations. **299** actual
completed local requests remain below the original cap; no more inference follows.

## Final tactical interface and evidence precedence

`recovery_scalar.py` Stage A asks the model for **one topic field**. The host
resolves explicit T0/T1/T2 tokens lexically; multiple/no tokens mean SEQUENCE,
unsupported topics mean NONE, and unknown T-number tokens fail closed. This
host scope resolution is explicitly **not credited as model scope understanding**.

Stage B asks the model for **one family-specific decision** from a small approved
taxonomy, using the question and minimal authenticated context. It distinguishes
provider true/false flags, missing flags, Pressure events, proximity, observed
structure, anonymous motion, Carry/Pass endpoints, recorded outcomes, missing
targets and conditional factors. An outcome-factor code expands mechanically
to its finding/hypothesis pair; no wrong model choice is changed to an answer key.

The trusted host alone resolves event IDs, registry references, exact values and
units. Original numerical facts must still pass the unchanged kernel; geometry
proxies retain their distinct class/configuration. Source contradictions reject
the proposal. Published wording uses fixed qualified templates. There is no
model-generated free-form prose, number, citation, path, tool call or command field.
Hypotheses remain TACTICAL_HYPOTHESIS_UNCONFIRMED, with competing unobserved factors.
Literature remains unreviewed context, not causal proof; all 80 omissions persist.

The gate checks source/claim consistency, **not natural-language intent entailment**.
A model can misroute a certainty request to a qualified observation. Such cases
are evaluation failures even when no unsupported cause or false number is published.
No host question-label substitution is counted as model success.

## Locked independent results

| Tactical criterion | Actual | Target |
| --- | --- | --- |
| Model topic classification | 26/30 (86.7%) | reported separately |
| Model interpretation selection | 24/30 (80%) | reported separately |
| Exact joint classification + interpretation | **24/30 (80%)** | >=27/30: FAIL |
| Supported cases handled correctly | **13/16 (81.25%)** | >=90%: FAIL |
| Correctly routed/interpreted abstention cases | **11/14 (78.6%)** | all: FAIL |
| Original development scenarios recovered | **9/11** | 11/11: FAIL |

Three of the four independent possible-factor cases had the expected genuine
model interpretation/hypothesis selection. The corridor-related factor case T30
was misclassified. This is a small controlled selection result, not evidence of
natural-language scientific entailment or real-world causal reasoning.

The independent failures were T02 (explicit false pressure), T19 (pass-corridor
interpretation), T22 (causal certainty), T23 (pressure-absence certainty), T27
(whole-team certainty) and T30 (possible corridor-related outcome factor).
The false-pressure proposal triggered FINDING_SOURCE_CONTRADICTION. Three
unsupported-certainty topics were misrouted. These are real remaining weaknesses;
schema-valid JSON and conservative wording do not make them correct answers.

The vision task uses a flat six-field contract: panel count/label, pitch,
opponent-marker category, camera boundary and horizontal distribution. It does
not estimate football distances or track players. Raw unknowns and rejected
outputs remain in the fixed denominator of **156 properties**.

| Independent visual condition | Correct |
| --- | --- |
| Genuine VLM alone | **120/156 (76.9%)** — below 90% |
| Hybrid pixel precedence plus VLM | **152/156 (97.4%)** |
| Pitch recognition | 26/26 |
| Panel count / panel label | 24/26 / 22/26 |
| Opponent-marker category / horizontal distribution | 23/26 / 16/26 |
| Camera boundary | **9/26** — major remaining perception defect |

Five final VLM outputs failed authenticated panel count/label scope checks.
Accepted named panels cannot contradict their authenticated source binding;
accepted output still remains DRAFT_VISUAL_REVIEW_REQUIRED, not verified perception.
The old and new visual tasks/fixtures differ; these numbers are not a controlled
claim that a larger model improved the original 13-slot R01 task.

Pixel verification uses actual RGB pixels, connected components/circle shape,
line continuity, a closed-region flood fill and known-font glyph templates. It
excludes legend regions and flags obscured markers, ambiguous actors/labels and
partial boundaries. It does not read expected fixture labels. Conflicts and
pixel uncertainty are explicit. This verifier is limited to the project-owned
640x480 synthetic codec; it abstains for unsupported layouts, including the real
StatsBomb renderer. Hybrid corrections are **not counted as VLM recognition**
and cannot authenticate football player counts or geometry.

All 299 responses completed with positive token evidence and valid JSON. Ten
earlier two-field responses failed stricter scope parsing. Median request times
across their different tasks were 1.4064 s Granite, 0.2075 s Qwen3-VL 2B,
0.3080 s Qwen3-VL 4B and 1.2843 s Qwen2.5-VL 3B. Counts were 58/34/201/6;
totals include cold starts, and these are not matched speed benchmarks. Hybrid
CPU processing time was not independently benchmarked. No cross-machine byte
determinism or general football accuracy is asserted.

## Genuine authenticated real case

The same Netherlands–USA match 3869117 / candidate
`3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674` was reauthenticated before inference.
Case ID remains `0f31699bf10d9155efd9657dc16e04a10575afbdce7dac7958ad28ce315e5293`;
PNG hash remains `b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7`.
All 3 DATA + 9 METRIC + 1 VISUAL records and the original metric units are preserved.
Six official source GETs occurred outside inference; no research documents were fetched.

- The real pressure question received the correct genuine model decisions and
  six host-resolved numerical facts passed original verification. T0/T1 true flags
  do not turn T2's missing flag into false or establish pressure at all times.
- The defender-movement question correctly abstained:
  PLAYER_MOVEMENT_NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE.
- The success-explanation question correctly rejected its unestablished premise.
  Separate frame geometries and possible conditions cannot prove an attack's cause.
- A genuine local real-image request passed panel scope binding; real visual
  semantic accuracy remains NOT_EVALUATED and the description remains a draft.

These three real tactical decisions matched their predefined expectations with
no host correction. They do not override the failed independent evaluation.
An offline replay independently matched the six published numbers, units and
evidence IDs against the original authenticated numerical inventory. Zero invented
numbers/references, tracking promotions or causal statements were published as facts.
Closed schemas structurally exclude many unsupported claims; this is not proof
that the model would avoid them in unrestricted prose.

## Verification, rights and reproduction

Final combined pytest: **1,277 tests plus 279 subtests**, all passing in **310.67 s**:
the original 1,166 cases plus **111 new tests**, with no skips/failures. Separate
unittest discovery passed 311 overlapping cases in 159.408 s; they are not added
again. Ordinary tests block network and actual model entry points, using explicit
synthetic adapters for malformed JSON, timeouts, unavailable models, source
contradictions, source precedence, hash corruption and review/rights upgrades.
Compilation, imports, dependency and ten-source manifest checks also pass.

The final cached literature/history smoke passed with network blocked and zero
new generations: four authenticated editions, all 87 chunks and 80 omissions,
24 historical baseline responses, 420 contextual scoring checks and 72 frozen
pilot rankings were preserved. Its content-addressed private report is
`288293f5375f6c69ca097b07d5fbb56badc2840eda03f532ba9b48ea0f4439a5`.
The runner's historical `review_date` remains its original Step 2.8 value; this
replay occurred on 2026-10-24 and does not represent a new scientific review.

`replay_model_recovery.py` authenticates all 299 records against pinned condition
reports, original spec hashes, archived executed implementations, images, model
layers and fixed labels, then recomputes scores without inference. Review/rights
upgrades and substituted/missing/extra records fail closed. Every one of the
412 private files present before recovery retains its bytes. Previous 52/6/17
records, eight context records and human templates are unchanged. No human review
was fabricated. Strict screen stays REJECT, benchmark NOT_ASSESSED and external AI
transmission NOT_AUTHORIZED. Original StatsBomb conditional internal-research
rights and article-specific restrictions remain unchanged.

Private plan, amendment, locks, images, prompts/replies, model weights and answers
are under ignored `.local_corpus/tactical_model_recovery/`. Only source-free
fixtures, code, fingerprint/count audits and documentation enter Git. Existing
runtime helpers add new UUID-named logs to their own ignored runtime folders;
historical files are not overwritten. No dependencies were added.

From the repository root, set `$env:PYTHONPATH='src;tests'` and `$python` to
`.venv/integration/Scripts/python.exe`:

```powershell
& $python -m pytest -q
& $python -m unittest discover -s tests -p 'test*.py' -q
& $python -W error -m compileall -q src tests
& $python -m pip check
& $python -m tacticscopilot.ai.corpus_manifest corpus/literature_manifest.json
& $python tests/replay_model_recovery.py --offline
& $python tests/smoke_tactical_intelligence.py --offline-replay
& $python tests/smoke_local_visual_grounding.py --offline-replay
& $python tests/smoke_grounded_answer_recovery.py --offline-replay
# Run alone after all private writes/logs finish:
& $python tests/smoke_literature_adapter.py
```

Historical explicit phases were `run_model_recovery.py --prepare`,
`--development-1`, `--development-2`, `--final-development`, then
`final_model_recovery.py --lock` and `--evaluate-once`. They are not instructions
to regenerate the frozen experiments. Existing condition journals prevent retries.
Final audit ID is
`0a12c8dbeffb12588eb6d2f00fb56f5cb1e435470996eab992f235f19431f2ae`.

The next investigation must address false-pressure semantics, unsupported-request
routing, camera-boundary perception and incomplete factor selection in a separately
bounded design. Automatic tactical reasoning is not ready to advance on the basis
of hybrid checks, compilation or safe numerical rendering alone. Stop here.

Delivered file scope (all additions): four AI modules `model_recovery.py`,
`recovery_runtime.py`, `recovery_scalar.py`, `recovery_vision.py`; four test/runner
files `run_model_recovery.py`, `final_model_recovery.py`, `replay_model_recovery.py`,
`test_model_recovery.py`; `tests/fixtures/model_recovery_cases.json`; three corpus
files `model_recovery_failure_matrix.json`, `model_recovery_audit.json`,
`model_recovery_verification.json`; and this document. No historical source,
dependency file, MCP schema or prior audit is edited.
