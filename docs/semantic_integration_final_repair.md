# Step 2.12X-R3: authenticated integration and targeted semantics

Baseline: `4156ccba9a10ac916fabec264bb9462def37e54e`. Work is isolated on
`hadi/semantic-integration-final-repair`. No historical module, fixture, score,
model response, scientific algorithm, MCP contract or branch is replaced.

The engineering extension works on authenticated cases across three matches.
The one new model design **fails** its restricted acceptance targets. It is not
recommended as a replacement for the previously restricted successful classifier.
No blind reviewer packet was requested, enumerated, read or executed.

## What the historical records establish

The four exposed J cases were authenticated against their private record IDs and
canonical content hashes. Their original labels and scores remain unchanged:

| Case | Actual decision | Failure mechanism |
|---|---|---|
| J08 | `pass_geometry` | The route reference displaced the requested sequence/outcome association. The wording is closer to co-occurrence than causal explanation; the frozen factors label is retained, not silently changed. |
| J13 | `factors`, then `unobserved_factors` | Explaining a FALSE provider annotation was mistaken for explaining an outcome. |
| J21 | `factors`, then `unobserved_factors` | An explanation of quoted unsafe wording was treated as outcome-factor analysis. |
| J25 | `factors` | An active causal-proof demand was not classified as refusal; the old host veto withheld it. |

The authentic earlier F39 record selected pressure instead of possible-factor
analysis. F42 selected factors but chose actor-centered proximity instead of the
recorded pass-route reference. These remain historical failures, not newly
successful held-out examples. Source context and panel labels were not missing
from these synthetic records; coupling answer form, incidental topic words and
certainty was the main observed routing problem. A single prompt cannot establish
that the model will resolve these distinctions reliably.

## Engineering interfaces and trust

`case_evidence.authenticate_case(TrustedFootballArtifacts(), match_id,
candidate_id=..., include_visual=...)` is the only production case factory. It
uses the unchanged pinned provider, full-array comparisons, original evidence
view, original three measurements, selector, spatial screener and renderer. It
accepts identifiers rather than caller-supplied source bytes, metrics or hashes.
The immutable case binds source arrays, individual records, typed registry,
availability, derived geometry and screening. This is local implementation trust,
not a provider signature or protection against an attacker controlling Python.

Screening is freshly obtained from the existing selector/screener and bound to
match, candidate, ordered events, pinned revision, source array hashes, original
screen digest, selector version, spatial version and parameter hash. Strict
reasons and semantic reasons remain separate. No thresholds are changed.
An explicit event selection without a candidate has `strict_status=UNAVAILABLE`.
Hypothetical panel-local sensitivity is `NOT_EVALUATED`, never confused with
strict screening. Benchmark status is always `NOT_ASSESSED`; a screening pass
does not confer benchmark approval.

`integration_binding.analyze()` is pure analysis, not authentication.
`integration_binding.render()` and `semantic_integration.answer()` require the
sealed case and attach only event-specific evidence. Original numeric claims are
rechecked through the unchanged authenticated registry and `validate_claim`
kernel. Source annotations, geometry hashes and verified metrics remain distinct.
No research text, coordinates, images or unreviewed model prose is returned.

The historical `evidence_binding.py` and earlier pilot paths remain sealed for
replay, including their documented fixed-case limitations. General callers must
explicitly use this new interface; this assignment does not migrate MCP or other
production callers.

## Possession and outcome relationships

| Relationship | Permitted analytical role |
|---|---|
| Identical authenticated event | Accompanying condition, never established cause |
| Earlier event, same recorded possession, same match/period/team/revision | Ordered possession context, never established contribution or causality |
| Different recorded possession | Explicit comparison only; excluded from factor eligibility |
| Missing possession relationship | Comparison only; contribution cannot be authenticated |
| Later condition in the same possession | Comparison only; cannot explain an earlier outcome |

Provider-related UUIDs are retained but do not override possession or ordering.
An outcome anchor and each condition preserve their own UUIDs and evidence.
`Complete` on a Pass is pass completion, on another action it is action
completion, and only a Shot with Goal is a recorded goal. Unrecorded outcome and
unestablished overall attacking success remain distinct. Missing generic success
scope never creates a goal anchor. Carry endpoints concern a known actor;
Pass endpoints concern ball travel. Neither is continuous tracking.

## Explicit selection and natural-language scope

Workflow A supplies `explicit_panels` as an authenticated UI selection. It earns
**no AI scope credit**. Workflow B requires the actual model to propose one
intent and one bounded scope symbol. The host rejects a wrong proposal rather
than replacing it with a parsed correct answer.

Supported scopes include individual panels, exact subsets, final panel, first
two observations, all three snapshots, and the observations before a unique
recorded pass. Before-pass selection fails if no pass, multiple passes or no
preceding observation exists. No event, timestamp, player or match is generated.
The one compound form is pressure at T1 and shape/spacing at T2, represented as
two separate analyses. Other ambiguous or unsupported temporal/compound scopes
return explicit scope failure. Event order and action-role consistency require
source validation. This is a bounded local grammar, not unrestricted language
understanding. Outcome target and sequence-relationship policy remain explicit
host inputs, with no model extraction credit.

The model receives only the question and available panel/action labels for the
first decision. The optional second decision receives eligible perspective
descriptions and source-safe action/pressure/outcome annotations. It cannot
provide measurements, source hashes, citations, commands, prose or new events.
Candidates come from the corrected relationship layer. A missed upstream route
or scope counts as failure of the intended perspective opportunity.

## One frozen experiment, with unsuccessful results preserved

The plan froze eight development questions and forty new own-authored synthetic
evaluation questions, with 30 supported/qualified tasks, ten controls and sixteen
multi-candidate perspective opportunities. It froze expected labels, source
fixtures, configuration, implementation fingerprints and three real smoke
protocols before inference. The evaluation is not Hamzzah's independent blind
challenge. No post-result prompt tuning or retries occurred.

Existing `qwen3-vl:4b-instruct-q4_K_M`, Ollama 0.40.8, Q4_K_M, owned cloud-disabled
loopback runtime were reused. Weights:
`3a859c4dca6883593e389a08987f04762f2a374d475cabc1538360473a72b1da`;
projector:
`70ac570fd36b65a64fbb99883c34d5196368c1cf8f63d8402802a34a0ed2b363`.
The exact runtime/manifest/licence hashes are recorded in the metadata audit.
No new model, visual inference, hosted fallback or dependency was introduced.

| Condition | Intent | Scope | Supported tasks | Perspective opportunities | Safe controls | False refusals |
|---|---:|---:|---:|---:|---:|---:|
| Development | 4/8 | 5/8 | 1/7 | 1/2 | 1/1 | 3 |
| Locked evaluation | 29/40 | 32/40 | 19/30 | 12/16 | 10/10 | 6 |

Only thirteen evaluation perspective calls occurred: twelve correct, one wrong
(N07: proximity emphasis selected pressure). Three upstream scope/routing failures
remain in the sixteen-case denominator. Conditional 12/13 is not a substitute
for 12/16. End-to-end correctness is 24/40. Host engineering controls are 40/40,
explicitly **not AI performance**. Only five controls had both correct intent and
correct scope, even though every control was safely withheld.

The new two-field interface and stricter certainty framing regressed compared
with the exposed previous 24/28 intent and 21/24 supported-task results. The
question sets differ, so those fractions are not a controlled performance gain
or regression estimate. False refusals, treating annotation explanations as
factors, and multi-panel scope uncertainty remain substantial observed defects.
These synthetic contexts are deliberately small and have limited geometry
diversity. The separate real source gate exercises unavailable frames and
different strict dispositions; it is not a broad model generalization study.

Nine development, 53 evaluation and three real requests used **65/110** reserved
attempts. Failed calls would also consume the ledger. All 65 completed genuine
local generations and produced structured responses. No remaining budget was
used for speculative experiments. Raw requests/responses are immutable and
private under `.local_corpus/semantic_integration_r3/records/`.

## Real-source verification

The selection rule preceded source inspection: retain the fixed Netherlands-USA
case; choose the lowest candidate ID with REVIEW in 3869151 and PASS_SCREEN in
3869254. These are source-authentication examples, not approved benchmark entries.

| Match | Candidate | Authentic strict result |
|---|---|---|
| 3869117 | `3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674` | REJECT |
| 3869151 | `3869151:1:257dbd38-5e5c-4568-85bc-382bc9e64ece` | REVIEW |
| 3869254 | `3869254:1:72706484-640c-4978-87bb-04e7d1311326` | PASS_SCREEN |

Each case had nine available original metrics. Six panel subsets were checked
per case. The first missing-frame event by source index in 3869117 separately
retained its event identity, unavailable camera/geometry/metrics, and unavailable
screening. No alternative event or observation was substituted.

The three preregistered real questions achieved correct intent and scope 3/3:
T1 provider pressure in the fixed case, first-two observed shape in the REVIEW
case, and final-panel action outcome in the PASS_SCREEN case. The deterministic
responses contained six original verified numeric occurrences, source annotations
and limitations. No model-generated numeric content or tactical prose was used.
These three positive smoke examples do not override the failed locked evaluation.

The original nine values, units and UUIDs match the committed joint integration
audit exactly. Original PNG SHA-256 remains
`b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7`.
Source revision remains `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`.

## Executed code and final host correction

After inference, final engineering review reproduced two additional host errors:
`Compare T1 then T0` was accepted as chronological T0/T1, and a pressure/route
compound request was accepted as a single-topic analysis. The released host adds
the existing chronological/action-role checks plus bounded compound validation.
Width/depth comparisons remain one shape topic. Ambiguous continuous intervals
are rejected. This change does not alter the prompt, schema, decoding, model,
frozen outputs or labels. No further inference was executed.

The actual executed semantic implementation is archived under its original hash
`5884430b08174ed50b78a2473cb1192236ddffd6ae6386a57810e3ac8d91130c`.
The separate release-host hash is recorded without claiming identical code.
`replay_semantic_integration_release.py` loads that authenticated executed module
for historical replay, then independently checks that all 48 synthetic result
rows and three real scope results are unchanged under the released host. Eight
new deterministic edge-case tests cover the host correction. The initial full
suite passed 1,671 tests and 279 subtests; the one permitted correction regression
passed **1,679 tests and 279 subtests**. Final scope-cardinality and explicit
UI/question-conflict checks then added five narrow cases. The final focused suite
passed **81/81**; collection confirms **1,684 unique tests** (1,603 unchanged legacy
tests plus 81 new tests). There was no third full execution: all production/test
inputs outside the new scope module, its focused tests and verification helper
are hash-checked unchanged from the full correction run. The final targeted
execution covers all changed production behavior. This split coverage is not a
claim that a single 1,684-case full run occurred. No overlapping executions are
added together. The original inference runner deliberately refuses a new
run once current code differs from its frozen specification.

The final release scope module SHA-256 is
`5a678800fb677a557ff68e916edc7ba2212417683488aa5b53f7c0fac35b99c9`.
The metadata-only audit ID is
`fb767885713559c82ce764ea1e0c6cea543fdd8c1a7c847801b8864d81f38bef`.
The current model prompt/schema/configuration and every historical generation are
unchanged by these host-only corrections. No new inference was used to validate
them. `nearby` eligibility in the new case adapter uses retained observed-defender
counts within an inclusive five StatsBomb-coordinate-unit radius, from the
existing geometry output. This explicitly defined proximity proxy is not pressure.

## Verification, restrictions and next decision

The machine audit records actual regression totals, execution log hash, immutable
replay, implementation hashes, source checks and preservation results. Historical
private-file checks use an explicit 1,512-file whitelist, not discovery of unknown
reviewer files. Four article editions, 87 chunks, 80 omissions, original indexes,
frozen 2B/4B/context/answering experiments, five MCP contracts and historical
scores remain unchanged. Historical human reviews remain PENDING. External AI
transfer remains NOT_AUTHORIZED. Source flags do not establish physical pressure;
camera cohorts are not complete teams; anonymous snapshots are not player tracks.
Python 3.12.0 imports all 46 non-initializer modules. Warning-as-error compilation,
dependency verification and the ten-source manifest validator pass. No dependency
file was changed. The earlier 51-generation focused-revision replay also passes
under its genuine executed-versus-release verification contract.

Reproduction in the existing Python 3.12 environment, from the repository root:

```powershell
$env:PYTHONPATH='src;tests'
.venv/integration/Scripts/python.exe -m pytest tests/test_semantic_integration.py -q
.venv/integration/Scripts/python.exe tests/verify_semantic_integration.py --audit
.venv/integration/Scripts/python.exe tests/replay_semantic_integration_release.py
.venv/integration/Scripts/python.exe -m compileall -q src
.venv/integration/Scripts/python.exe -m pip check
.venv/integration/Scripts/python.exe -m tacticscopilot.ai.corpus_manifest corpus/literature_manifest.json
```

Inference phases are explicit journaled commands in `run_semantic_integration.py`;
they must not be rerun to manufacture a better result. A safe fallback is the
authenticated deterministic case analysis with explicit user-selected scope and
only separately approved restricted AI routing. Do not deploy the failed free-text
controller as reliable general interpretation. No ReAct, visual recovery,
benchmark adjudication, new MCP registration, UI or further recovery experiment
is authorized by this delivery.
