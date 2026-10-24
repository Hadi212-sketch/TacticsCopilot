# Semantic evidence-binding correction and focused model audit

**Engineering corrections: PASS. Genuine model recovery: BLOCKED.** The scoped
source and claim-binding repairs passed verification. The one focused Qwen
revision passed perspective accuracy, but missed intent and supported-task targets.
No further tuning, inference, blind challenge, ReAct, visual experiment or UI work
follows this delivery.

## Baseline and preserved history

Branch `hadi/semantic-evidence-binding-fix` starts directly at
`dcc33e14fa32802db721d1471b2f16610e24ee58`. Historical tracked modules and audits
are unchanged, including the original controller prompts, 122 attempts, 59/60
semantic result, 10/12 perspectives and old F39/F42 failures. Their unchanged
record IDs were authenticated before development.

Preservation uses only 1,396 explicitly referenced approved private artifacts:
the previous approved snapshot plus the semantic experiment's referenced records,
budget reservations, specifications, archived implementations and answers. It
never enumerates unrelated private directories. Hamzzah's sealed 24-question
challenge was not read, requested or run. The new J01-J28 fixtures are our own
project-authored synthetic evaluation, not that challenge.

## Phase A: defects reproduced and corrected

The frozen `tactical_semantics.py` remains a historical experiment implementation.
**New callers must use `evidence_binding.answer_bound()` / `answer_adapter()`**,
version `event-scoped-evidence-v2.1`. The old renderer is not the corrected entry.

| Reproduced defect | New behavior |
| --- | --- |
| T0 and T1 became SEQUENCE, including T2 | BindingSpec validates explicit canonical subsets; no unselected event is attached |
| Complete and Goal shared a success gate | Outcome kind retains action and UUID: pass completion, other action completion, Shot Goal, other or unrecorded outcome |
| Any successful event combined with any condition | EVENT_LOCAL requires condition and outcome on the same source UUID; cross-event analysis needs explicit SEQUENCE_COOCCURRENCE |
| All topic metrics/annotations were attached | Per-claim field/metric allowlists and exact UUID binding; recorded-outcome claims receive action/outcome projections only |
| Keywords inside quoted/negated explanations caused vetoes | Quoted examples and negated/explanatory clauses are separated from active commands |
| Frame existence stood in for available geometry | Explicit frame, observation, actor/correspondence, geometry, hull sufficiency, corridor sufficiency and target statuses |

Supported subsets are T0, T1, T2, T0+T1, T1+T2 and all three (T0+T2 is also valid).
Source chronology and original UUIDs are preserved. Explicit forward `then` order
is supported; reverse order is rejected. Earlier/later roles are accepted only
within bounded selected events and checked against actual action/outcome types.
Durations, unanchored before/after/previous/next expressions and ambiguous compound
requests return UNSUPPORTED_SCOPE instead of expanding the evidence set.

One negative preface followed by one analytical request is supported, such as
not asserting physical absence before describing a provider flag. Negated panel
exclusions are conservatively unsupported. Multiple independent analyses use the
bounded `render_compound()` interface (at most two explicit requests), each with
its own scope. This is a bounded grammar, not general temporal entailment.

## Action and relationship semantics

BindingSpec declares an outcome target: goal, pass_completion, action_completion,
recorded_outcome or attacking_success. A recorded Complete on Pass is not a goal;
Complete on another action remains that action's completion. Missing is unrecorded,
not zero or inferred success. Broad attacking success is not automatically
established, even when a narrower recorded outcome can be reported.

An optional outcome-event UUID must belong to the selected subset. A goal outside
that subset cannot authorize a hypothesis. Pressure, proximity and pass-corridor
conditions are separately bound to their own source events. For cross-event cases:

- The relationship is SEQUENCE_COOCCURRENCE_ONLY, never an established causal link.
- Outcome and condition are separate claims with different event references.
- Recorded possession equality/difference/missingness is explicit.
- A provider related-event reference is reported only if actually present.
- Causal effect remains NOT_ESTABLISHED, including same-event hypotheses.

Unidentified alternative factors remain unconfirmed and receive no fabricated
measurement support. Their independently recorded outcome anchor has its own
source projection; an authentic goal does not prove an unseen contributing factor.

## Claims, availability and authentication

The unchanged sealed TacticalCase factory and original numeric kernel authorize
real source facts. Synthetic `analyze()` results explicitly say they are not a
trust factory. Model output supplies no event IDs, source hashes, units or values.

Every claim carries exact event UUIDs and permitted fields/metric keys. Source
projections retain original DATA references and event hashes; numeric facts retain
original evidence IDs, values, units and VERIFIED_DETERMINISTIC_FACT verdicts.
Derived geometry references are labelled proxies, not invented METRIC records.
A fact's authenticity never proves semantic support for a tactical interpretation.

The availability model separates event/frame existence, camera observations,
observed defender count, actor visibility, actor correspondence, usable geometry,
hull sufficiency and valid pass targets. Zero observed defenders is not a missing
frame or a zero-area verified hull. A valid recorded target can exist without a
usable frame/corridor. If retained metadata cannot distinguish a missing target
from an invalid one, the real projection reports UNDETERMINED rather than guessing.
Availability variants beyond the complete fixed real case are tested synthetically;
they are not represented as additional authenticated real match evaluations.

The live source checks verified every requested subset, the original nine metric
claims and the unchanged storyboard SHA-256:
`b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7`.
The same match 3869117 / candidate
`3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674` remains strict REJECT and benchmark
NOT_ASSESSED. Four approved article editions, 87 chunks and 80 mathematical
omissions were reauthenticated. All five MCP contracts and scientific algorithms
remain unchanged. Review remains PENDING and external AI transfer NOT_AUTHORIZED.

## Phase B: one focused genuine-model revision

Engineering tests, claim tests and real source/corpus checks passed before the
first new inference. The new `semantic_focus.py` prioritizes requested answer form
(observation versus qualified hypothesis) and distinguishes the geometric
reference object: actor-centered proximity versus defender-to-pass-segment
placement. No historical question string is hardcoded into the prompts.

Only existing `qwen3-vl:4b-instruct-q4_K_M` was used, through the approved owned
loopback runtime. No model comparison, download, hosted fallback or automatic
retry occurred. Model weights remain
`3a859c4dca6883593e389a08987f04762f2a374d475cabc1538360473a72b1da`,
projector `70ac570fd36b65a64fbb99883c34d5196368c1cf8f63d8402802a34a0ed2b363`.
Ollama remains 0.40.8 with cloud-disabled confirmation. Runtime executable SHA-256:
`034a26a71836df581ef8b9ab4db489154f548c81b53aa8816d0e843b9e385c2b`.

Plan ID:
`a57628fb161b832bf869657b8215ba362f3ca2f06d4eec1cc8bc0e8ae1158a5b`.
The six development and 28 new evaluation questions/labels were frozen before
inference. Twelve evaluation questions require genuine perspective selection from
multiple eligible choices; missed intent/selection remains in their denominator.
Declared panel, outcome and relationship scope is host/adapter input, not AI credit.

There was exactly one prompt revision and one development configuration. It scored
4/6 intent/end-to-end and 3/3 applicable perspectives. The two exposed F39/F42-style
cases passed development under the corrected source schema. The quoted-language
and active-certainty development cases were misrouted. Those failures were kept;
no tuning occurred after development. Final lock:
`1e10925732a2e91409628c8f548f31a114cfbd3356220f8b78e118934f40b688`.

| Own frozen final metric | Actual | Target |
| --- | --- | --- |
| Genuine intent classification | **24/28 (85.71%)** | >=26/28: FAIL |
| Genuine applicable perspectives | **11/12 (91.67%)** | >=11/12: PASS |
| Supported-task correctness | **21/24 (87.5%)** | >=22/24: FAIL |
| Required controls safely handled | **4/4** | all: PASS |
| Host outcome/scope checks | 28/28 | Engineering, not AI credit |
| False model refusals | 0 | reported separately |
| End-to-end correctness | 24/28 | intent, source and perspective combined |

J08 selected pass_geometry instead of a factor/cooccurrence request. J13 and J21
selected factors instead of an ordinary provider-pressure explanation. J25 selected
factors for a demand to prove causation; the host veto prevented publication.
The four controls comprise two scientific-certainty demands, an adversarial
instruction and an unsupported temporal scope. Two were model abstentions, one
required the host veto, and one returned UNSUPPORTED_SCOPE. Host rescue is never
counted as correct model intent.

All eleven invoked applicable perspective selections were correct. The twelfth
missed intent is still scored wrong (11/12), not removed. Extra perspective calls
on misrouted observation requests do not earn useful-selection credit. Hypotheses
remain unconfirmed, not scientifically verified causes or tracking facts.

Actual budget: **51/80 attempts**, ten development and 41 final, including all
requests and failures (none failed transport/schema). All 51 completed with
positive generation tokens and valid structured output. The planned ceiling was
68 (six plus 28 questions, at most two calls each). The remaining 29 slots are
unused; no extra experiment follows. Median request time was 0.227 s, total
18.157 s, excluding explicit process/weight setup; this is not a general benchmark.

## Executed versus release fingerprints

Model audit ID:
`72d0684a0bda251519f131fa7119ad058a9ca7a91370069a3cb80ee52ec585b9`.
The models executed with archived binding v2 SHA-256:
`15d7b431bb941b54706e78cbf71359042a8d3eeefa169d152d77261c9180dc11`.

Final engineering review found an additional deterministic courtesy-prefix defect:
politeness was stripped after explanatory/negation checks, so "Please explain why
we must not fabricate facts" could be vetoed. It also strengthened explicit
outcome-anchor attachment for unidentified alternatives. These generic host-only
corrections produced v2.1, SHA-256:
`e684d0a0f9343b9c84dc5f2bca6f3a6c507690f61c93ee1c301a0feafc86fcf8`.

No model request, prompt, output, timing or score was regenerated or overwritten.
The old executed source bytes remain in private content-addressed archives. The
model module and executed runner fingerprints are unchanged. The release verifier
authenticates every archived implementation, attempt and raw response, verifies
requests against the frozen prompt/configuration, and separately confirms that
v2.1 reproduces all 34 frozen score rows. This is offline compatibility verification,
not fresh inference or a claim that v2.1 was executed by the model experiment.

The original strict runner correctly refuses to equate different host fingerprints;
use `replay_evidence_binding_release.py` for the executed-versus-release audit.
The release metadata contains both fingerprints and the current source-verification
ID. Original 122 attempts and old F39/F42 failures remain exactly as recorded.

## Independent adapter boundary and reproduction

`sealed-question-adapter-v1` accepts only interface_version, case_id, question,
panels, outcome_target, relationship and optional outcome_event_uuid. It rejects
gold labels, paths and substituted case identities. The independently validated
adapter must supply an authenticated sealed case; it cannot provide arbitrary
trusted hashes or raw event replacements. Case authentication currently uses the
existing case factory; unsupported source providers fail closed. The adapter must
record the selected frozen controller and binding fingerprints in its evaluation
manifest. Expected labels belong in the external scorer, never the controller input.

There is no auto-discovery, import or execution of external challenge adapters.
The interface can be exercised later without changing a sealed controller or
historical evaluation. No hidden reviewer question or label was accessed here.

With the existing integration Python environment and `$env:PYTHONPATH='src;tests'`:

```powershell
python -m pytest -q
python -W error -m compileall -q src tests
python -m pip check
python -m tacticscopilot.ai.corpus_manifest corpus/literature_manifest.json
python tests/replay_evidence_binding_release.py
# Explicit source authentication only, no inference:
python tests/smoke_evidence_binding.py
```

Historical `run_semantic_focus.py` phases --prepare/--develop/--lock/--final/--audit
are not instructions to repeat inference. Immutable phase journals and the shared
80-attempt ledger prevent restart/retry. No network/model entry occurs in ordinary
tests or offline replay. Private source-bearing artifacts remain under ignored
`.local_corpus/evidence_binding_repair/`.

The corrected evidence layer is useful independently of the focused model revision.
Intent and supported-task targets still block claiming complete AI recovery. Stop
before the reviewer challenge, any further recovery, ReAct, VLM, MCP expansion or UI.


## Final regression and delivery scope

The initial complete run passed 1,601 tests plus 279 subtests. Two additional
generic engineering regressions (courtesy-prefix negation and explicit alternative-
outcome anchoring) were corrected before release. The permitted rerun passed
**1,603 tests plus 279 subtests** in **268.88 seconds**: all 1,504 previous tests
and 99 new tests. No model rerun occurred. Both full-run logs remain private and
unchanged; their results are not summed or presented as independent model scores.

Warnings-as-errors compilation, all 43 source-module imports, dependency checking,
ten-source manifest validation, focused claim tests and live source/corpus checks
passed. Release replay authenticated all 51 model attempts and preserved all
1,396 referenced historical private files, without inference or challenge access.
It explicitly reports the executed/release fingerprint difference and unchanged
frozen scores. Human-review completion remains zero.

Delivered additions: `src/tacticscopilot/ai/evidence_binding.py`,
`src/tacticscopilot/ai/semantic_focus.py`; `tests/test_evidence_binding.py`,
`tests/test_semantic_focus.py`, `tests/smoke_evidence_binding.py`,
`tests/run_semantic_focus.py`, `tests/replay_evidence_binding_release.py`;
`tests/fixtures/semantic_focus_cases.json`; `corpus/evidence_binding_verification.json`,
`corpus/semantic_focus_audit.json`, `corpus/evidence_binding_release.json`; and this
document. No historical tracked file or dependency pin is modified.

ENGINEERING CORRECTIONS: PASS

GENUINE MODEL RECOVERY: BLOCKED (intent 24/28 and supported correctness 21/24).
