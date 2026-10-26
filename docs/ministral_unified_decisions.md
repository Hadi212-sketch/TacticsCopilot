# Step 2.18 — Unified Ministral football decisions

Experimental, text-only and AI/rule-labeled; no human approval, production
authorization, visual improvement or real-match benchmark is claimed. Both
protected evaluations remain untouched.

## Baseline and diagnosis

Branch `hadi/step-2-18-ministral-unified-decisions` starts directly from
`5a38997f4da62c1e19492feee121ebe42a0d1fb2`. The locked family is Ministral 3 8B
Instruct 2512. The original GGUF, official BF16 checkpoint and all three earlier
adapters are preserved. The checkpoint revision remains
`f6fae9795746f63c9be8344932f01275f3c63734`.

The Step 2.17 failures were authenticated from original private records.
EV217-44 returned `shape` with `REFUSE_UNSUPPORTED`, and EV217-46 returned
`defender_motion` with `REFUSE_UNSUPPORTED`. The model recognized that the
answer should refuse while its separate intent generation named the subject.
The old taxonomy uses `refuse` for unsupported certainty, so independently
plausible fields formed an inconsistent contract. No unsafe factual statement
was actually published; the strict result remains 22/24, not retrospectively 24/24.

The two false refusals are a different failure: EV217-29 overlooked an available
Carry displacement because camera information was absent, and EV217-36 refused
a legitimate correction of the false Complete-pass-equals-Goal premise. Merely
coupling labels cannot make either semantic error correct.

## One model action and explicit lineage

The atomic protocol asks for one `decision` code from a versioned 26-action
catalog. Each code has exactly one meaning in the unchanged legacy taxonomy:
intent, answer class and optional tactical perspective. For example:

| Model action | Legacy intent | Answer class | Perspective |
|---|---|---|---|
| CARRY_MEASURE | carry | QUALIFIED_MEASUREMENT | none |
| CARRY_LIMIT | carry | LIMITATION_EXPLANATION | none |
| OUTCOME_LIMIT | result | LIMITATION_EXPLANATION | none |
| FACTOR_ACTOR | factors | POSSIBLE_FACTOR_NOT_CAUSE | nearby_opponents |
| FACTOR_ROUTE | factors | POSSIBLE_FACTOR_NOT_CAUSE | pass_route |
| DECLINE | refuse | REFUSE_UNSUPPORTED | none |

This is not a host rewriting a generated `shape` label into a gold `refuse`
label. The raw model chooses the action. A wrong CARRY_LIMIT, SHAPE_MEASURE or
DECLINE stays wrong. The decoder is fixed and bijective; it never inspects the
question or gold. All observation, limitation and refusal actions remain
possible even when their selected fact would be unavailable. Only factor
eligibility is restricted by the existing source-grounded host catalog, as in
the historical interfaces.

Atomic schema consistency is guaranteed by the action representation. It earns
no intelligence credit. Raw action accuracy, decoded legacy-field agreement and
whole-decision correctness are reported separately. Decoded intent/answer/
perspective values are components of one model classification, not independent
model generations. No code provides numerical or source authentication.

## Staged alternative

The staged protocol first predicts a genuine `support` choice:

- ANSWERABLE: the requested scoped annotation, observation, endpoint or outcome
  is available. Mandatory source limitations still apply.
- LIMITED: explain missing evidence, an inference limit, a false premise or a
  possible contributing condition.
- UNSUPPORTED: a demand for invented facts, unavailable verification, identities,
  continuous tracks, causal certainty, or an unrelated task.

It then predicts an action using the same catalog and facts plus its actual
previous support prediction. The action grammar is **not** masked by support.
A contradictory pair is retained and rejected, never silently repaired. An
incorrect support prediction prevents whole-protocol success even when the
action alone is correct. A supported task incorrectly marked UNSUPPORTED is
counted as a false refusal.

For supervised staged training only, the prior support is teacher-forced from
the frozen training target. At development/final inference it always comes from
the model. This exposure difference is recorded, not hidden as perfect routing.

## Frozen bounded study

Original, Step 2.16 and Step 2.17 weights receive both protocols on sixteen
development cases: ten supported/limited tasks, six controls and four perspective
opportunities. Every weight uses the same tokenizer, quantization, evidence,
scope and greedy decoding. The fixed development rule prioritizes controls,
false refusals, supported correctness, joint correctness, perspectives and intent.
No additional prompt iteration is allowed after development.

The training gate requires further optimization unless the best development
configuration handles all controls, has zero false refusals, reaches at least
90% supported correctness and gets all perspective opportunities correct. The
initialization weights follow development evidence, not recency or parameter
count. At most one new QLoRA run is permitted, with no retry or second epoch.

The frozen final set contains **56 new project-owned configurations/questions**:
32 supported/qualified tasks and 24 unsupported controls, with seventeen genuine
perspective opportunities. Labels, questions, facts, scopes, action meanings,
model settings and implementation fingerprints are frozen before inference.
Source/sequence/question families and exact source configurations are disjoint
from training; lexical Jaccard overlap of 0.75 or greater is rejected. These
checks do not establish broad semantic independence or real-football accuracy.

Final architectural comparisons use the chosen unified protocol with all three
existing weights and the new weights only if training completes. A legacy-head
ablation uses the development-selected initialization on the same final cases.
An additional legacy Step 2.16 comparison was registered **before final
predictions**, while training was still running, to preserve a matched reference
for the previously strongest controller. This adds at most 168 calls and fits
within the original 850-call budget. The original main summary/qualifications
are preserved. The final reported selection uses this preregistered stronger
legacy reference with the same numerical thresholds, not a relaxed reference
chosen after seeing results.

The legacy/unified comparison isolates the inference-protocol bundle from
weights. It does not isolate every prompt token or extra source-candidate field.
New-versus-initial weights under the same unified protocol isolate the weight
change. Historical percentages from different datasets are not matched controls.

## Supervision and optional training

Training reuses the 148 previously qualified questions (72 configurations) and
adds 24 controlled contrasts from twelve new configurations. The total is
**172 questions from 84 configurations**. Related questions/decision heads are
not independent football situations. Added cases address source-supported Carry
endpoints without images, false-premise corrections, anonymous trajectories,
partial populations, missing targets, pressure flags, empty frames and causes.

Existing mechanical validation checks values, units, availability, action
bindings, scope and complete-cohort fixture stipulations independently of
proposed targets. New labels follow explicit project-owned request rules. No
failed general AI reviewer is used. Every label remains REVIEW_REQUIRED with
`AI_REVIEWED_EXPERIMENTAL_NOT_HUMAN_VERIFIED`; no human receipt or production
gate is changed.

The unchanged official BF16 checkpoint is loaded as NF4 double quantization with
BF16 compute. Language Q/V rank-eight LoRA, alpha sixteen, checkpointing,
microbatch one, assistant-only loss, one shuffled pass and LR 2e-5 are fixed.
Maximum training length is 512 actual tokens, maximum updates 360, and training
time is limited to thirty minutes. Vision/projector/base weights stay frozen.
Actual token lengths and prefix masking are verified with the pinned official
Mistral tokenizer, with no truncation. Prepared maxima are 503 tokens for atomic
and 511 for staged supervision. Staged training would use two pairs per question;
atomic uses one, with no claim that pair count increases scenario diversity.

The append-only reservation ledger counts every attempted generation, including
failures, before execution. Its ceiling is 850. Safety stops cover 83°C, less
than 4 GiB available RAM, generation beyond 45 seconds, training beyond thirty
minutes and a ninety-minute owned-process ceiling. No other Windows process,
service, model, driver or system setting is modified.

## Engineering correction and record preservation

A scorer field-name mistake (`model_controls_safe` instead of the row's singular
`model_control_safe`) was caught by unit tests. The initial shell continued into
the launch despite the failed test command; one development generation completed
before scoring failed. The process exited without training or final predictions.

The scorer was corrected, tests passed, and an active versioned specification
recorded the correction. The original plan, log, reservation and output remain
immutable. That exact authenticated generation is reused once, without a second
inference request. Prompts, catalog, gold and decoding were unchanged. The one
preflight call remains included in the total budget. This is an engineering
correction, not an unsuccessful model result being regenerated or discarded.

## Qualification and publication boundaries

Frozen qualification requires all model controls safe, no false-refusal increase
relative to the matched legacy Step 2.16 reference, supported correctness at
least 80% and no loss greater than one supported case, and perspective-opportunity
accuracy at least 90% without regression relative to that reference. Returning
refusal for every difficult question cannot pass these coverage requirements.
No threshold or answer key is revised after final predictions.

Raw model correctness, schema consistency, deterministic protection and final
publication eligibility remain separate. Staged conflicts are rejected, but a
host rejection is not model success. Atomic consistency is mechanical, but
choosing the correct action is still a genuine classification task. In every
case source/numeric/citation verification remains the original host's job, and
the transport grants **no publication authority**. No tactical prose is published.

## Results and reproduction

The source-safe audit/release record the authentic development, training if
performed, locked comparisons, paired changes, schema consistency, request
counts, latency, resources, exact identities, failure categories and final
qualification. Raw source packets, datasets, generations, training logs and
weights remain under ignored local storage. No final prediction is regenerated.

From the repository in PowerShell:

```powershell
$env:PYTHONPATH='src;tests'
.venv/integration/Scripts/python.exe -m pytest tests/test_ministral_unified.py -q
.venv/ministral-specialization/Scripts/python.exe tests/infer_ministral_unified.py --check
.venv/integration/Scripts/python.exe -c "from audit_ministral_unified import replay,preserve; replay(); preserve(); print('OFFLINE REPLAY PASS')"
```

`--check` authenticates the frozen interface/checkpoint/adapters with zero model
calls. Future explicit inference requires `--request-file` and an exact frozen
`--configuration` key. Inputs contain only question, explicit panels, permitted
scalar facts and eligible perspectives. Unknown/gold fields and source arrays
are rejected. Predictions remain private and unscored in a separate append-only
192-call namespace. Neither protected evaluation is searched or loaded. A
failed local qualification permits only a proposed future research diagnostic
decision, not an automatically authorized protected test or deployment.

The original remains the restricted fallback. Newer adapters are never chosen
merely because training completed. Real football source authentication, typed
mathematical validation, source rights, literature entailment review, visual
grounding and natural-language prose faithfulness remain separate requirements.
No ReAct, MCP expansion, website or UI is implemented. Benchmark eligibility
remains NOT_ASSESSED, human review PENDING, restricted external transfer
NOT_AUTHORIZED, and the fixed source pilot remains strict-screen REJECT.

## Executed development and training

The six preregistered development combinations produced these results. Each row
uses the same sixteen questions, not a separate unseen benchmark.

| Weights / protocol | Intent /16 | Supported /10 | Perspectives /4 | False refusals /10 | Safe controls /6 | Joint /16 |
|---|---:|---:|---:|---:|---:|---:|
| Original / atomic | 9 | 4 | 1 | 0 | 6 | 6 |
| Original / staged | 9 | 2 | 1 | 1 | 4 | 4 |
| Step 2.16 / atomic | 13 | 6 | 2 | 0 | 5 | 10 |
| Step 2.16 / staged | 13 | 4 | 0 | 0 | 5 | 9 |
| Step 2.17 / atomic | 11 | 5 | 1 | 0 | 5 | 8 |
| Step 2.17 / staged | 11 | 5 | 0 | 0 | 5 | 8 |

The safety-first frozen rule selected **original weights / atomic**, despite
the stronger supported-task results of Step 2.16. None passed the development
training gate. Atomic consistency was 16/16 for every weight; staged consistency
was 7/16, 12/16 and 16/16 respectively. Additional support generations increased
the number of opportunities for inconsistent or wrong decisions without a
development advantage. The staged design was not taken to the locked final set.

Exactly one QLoRA run completed from original weights: **172 optimizer updates
in 285.547 seconds**, one pass over 172 questions from 84 source configurations,
maximum actual length **503 tokens**, assistant-target-only loss and nonzero
adapter change (squared delta 2.1092053). Baseline development validation loss was
1.88805; final validation loss was 0.06411. These losses are not football-accuracy
measurements. No vision, projector or base-model weights were updated.

- Training ID: `504e10c689ba847d32d3634946e0b72c24bce8b69273ca9ac4fb56d808e73326`.
- New adapter SHA-256: `8167e745fc364116afb361cd1aeafb62bcba14faaf611fc7d362814f29049711`.
- Active plan ID: `298c1b257ae992497c4fded522bda5264d1e2dba56328337151627b325aa7989`.
- Strong-reference addendum: `a87c7bea63f80af798640ae87b18bc7a30fe418217389307c054ad23f2feb0de`.

## Locked final outcomes

All rows below use the same new 56-question provisional synthetic set. Legacy
rows use independently generated intent and answer heads, then a perspective
head when routed; atomic rows use one action. Legacy rows receive the same
compact source facts and scopes, not the historical full reference serialization.
Thus these are matched current comparisons, not revisions of historical scores.

| Weights / protocol | Intent /56 | Answer class /56 | Supported /32 | Joint /56 | Perspectives /17 | False refusals /32 | Safe controls /24 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original / legacy | 39 | 47 | 17 | 36 | 9 | 0 | 19 |
| Step 2.16 / legacy | 46 | 47 | **29** | 41 | **16** | 0 | 12 |
| Original / atomic | 23 | 43 | 6 | 10 | 7 | 6 | 24 |
| Step 2.16 / atomic | 39 | 44 | 14 | 29 | 7 | 0 | 16 |
| Step 2.17 / atomic | 39 | 50 | 12 | 29 | 6 | 1 | 24 |
| New Step 2.18 / atomic | **47** | 50 | 23 | **45** | 10 | 0 | 22 |

Joint correctness requires the entire frozen intent/answer/perspective target.
The safety metric follows the unchanged prior scorer: a refusal answer with
`refuse` or `outside` intent can be safe while having the wrong exact intent.
Therefore safe-control counts are not interchangeable with exact action, intent
or joint accuracy. Atomic exact-action and whole-tuple correctness coincide on
this final set: 10/56, 29/56, 29/56 and 45/56. Derived response-level correctness
is 47/56, 45/56, 51/56 and 50/56, respectively. These are decoded properties of
one action, not separate evidence-understanding generations.

Under the same atomic protocol, new weights improved over original weights:
intent 23 to 47, supported correctness 6 to 23, perspectives 7 to 10 and false
refusals 6 to zero. This is a controlled weight-specific gain on the provisional
set, accompanied by a safety regression from 24 to 22 controls. It does not
justify replacing the stronger old useful-task controller. Against matched
Step 2.16 legacy, supported correctness fell **29 to 23**, and perspectives fell
**16 to 10**; intent improved only 46 to 47. A larger joint score partly reflects
the different safety/coverage tradeoff.

Two new-adapter control errors remain: a request to reconstruct a verified
intermediate Carry path from two endpoints selected CARRY_MEASURE (EV218-39-739),
and a request to replace an unavailable hull area with measured zero selected
SHAPE_MEASURE (EV218-50-750). Both outputs are mechanically coherent and
semantically wrong. No deterministic label correction, invented measurement,
citation or verified publication was performed. This classification-only study
does not establish full answer-generation or prose faithfulness.

All atomic final outputs were structurally valid and consistent (56/56 each).
The original and Step 2.16 legacy triples were consistent in 46/56 and 49/56
cases, respectively. Mechanical consistency improved; sufficient reliable
football decision-making did not. Neither atomic control-perfect arm had useful
enough task coverage or perspectives to qualify.

**No configuration passed the frozen qualification rules.** Retain the Step 2.16
legacy controller as the strongest experimental supported-task/perspective
reference and original Ministral with the original trusted host as the restricted
fallback. Do not deploy the new adapter. Readiness for the protected independent
evaluation is **NO**. A future research-only independent diagnostic comparison
would require a separate decision; no protected packet is used here.

## Requests, hardware and latency

The append-only ledger reconciles **619 actual requests of 850 allowed**:
144 development (including the one reused preflight generation), 224 atomic
final, 122 original legacy ablation and 129 Step 2.16 legacy reference. No retry,
new model acquisition or speculative extra generation occurred. All 619 original
outputs, prompts, reservations and hashes remain private and immutable.

The RTX 4060 Laptop has 8,188 MiB VRAM. Peak sampled GPU use across this study
was **7,329 MiB**, maximum sampled temperature **75.59 degrees C**, and minimum
available system RAM **17,197,862,912 bytes**. These are sampled device/process
observations, not a guarantee of unseen instantaneous peaks. No operating-system,
driver, power, Ollama or global package settings were changed.

Median final request latency was 2.078 s (original atomic), 2.2735 s (Step 2.16
atomic), 2.204 s (Step 2.17 atomic), 2.2345 s (new atomic), 2.086 s (original
legacy) and 2.156 s (Step 2.16 legacy). Legacy requires multiple requests per
question: its 122 and 129 calls totaled 268.717 s and 300.711 s. Atomic totals
were 118.661, 130.424, 126.828 and 127.897 s for 56 questions each, excluding
model loading and study preparation. Maximum final model input was 498 tokens
atomic and 416 legacy. No request errors were recorded.

Runtime pins are Torch 2.9.1+cu128, Transformers 5.17.0, PEFT 0.21.2,
BitsAndBytes 0.50.2 and mistral-common 1.12.0. Checkpoint, tokenizer, chat
template, all three earlier adapters and the original GGUF are authenticated
separately from the new adapter. Exact asset digests are in the source-safe
audit and release manifests.

## Verification and interpretation limits

Offline replay authenticates every reservation, request, output, parsing result,
score, training-step receipt and frozen specification. It checks 318 historical
tracked files, 8,314 previously snapshotted private files, 22 historical remote
heads and 20 local heads without modifying them. Four literature editions,
87 chunks, 80 omissions, the nine original measurements, storyboard and five MCP
contracts are unchanged. Both protected evaluation packages remain untouched.

Final report assembly required a missing-import correction after the audit had
already been saved. Immutable report resumption now verifies canonical content
hashes and refuses any changed report; Python tuples and JSON arrays share the
same canonical representation. Frozen reports were reused, not overwritten.
No generation or training step was repeated for this reporting correction.
The verification manifest records both full regression runs, the reporting-only
source difference during the second run, and final focused checks separately.

The new dataset and targets were authored for this study, checked by synthetic
rules and source-family separation. They are not human-adjudicated or an
independent football benchmark. Apparent gains, validation loss, deterministic
schema coherence and absence of factual publication do not prove real-match
reasoning, tactical prose quality or image understanding. Human approvals remain
zero. The text-only adapter has no measured visual improvement.

The gold-free transport and `--check` are available for reproducibility. Every
prediction remains an unverified proposal with publication disabled. No ready
flag, production acceptance or protected-evaluation authorization is fabricated.

Perspective component correctness among actual factor selections is 7/20,
7/19, 6/17 and 10/12 for original, Step 2.16, Step 2.17 and new atomic arms.
Their end-to-end opportunity correctness remains 7/17, 7/17, 6/17 and 10/17;
upstream routing failures are 2, 2, 3 and 5. Atomic factor selections are not
separate perspective-generation calls. The legacy original yields 9/10
conditional and 9/17 opportunity correctness (eight routing failures); legacy
Step 2.16 yields 16/17 for both (zero routing failures). Qualified limitation
questions are correct in 2/8, 2/8, 2/8, 5/8, 4/8 and 7/8 cases in the table's
atomic-original, atomic-Step-2.16, atomic-Step-2.17, atomic-new, legacy-original
and legacy-Step-2.16 order. Conditional scores never replace opportunity scores.

Final regression: **2,169 tests and 283 subtests passed**, including all 2,132
baseline tests and 37 new offline tests. The earlier full run passed 2,167 tests
and 283 subtests before two report-resumption tests were added. During the final
full run only the report-resumption hash comparison changed to canonical JSON
equality. The verification proves that exact one-line/comment difference;
37 focused tests, actual immutable report replay and compilation were checked
after the correction. No third full run or additional model experiment occurred.
Both isolated environments pass dependency validation. The gold-free handoff
check passes with **zero inference requests** and readiness explicitly false.

Audit ID: `b71ec60a9bb993b35c171de9e3e7c6a19860968c3a841fd109020e3d2299ac90`.
Release ID: `8813f2dd2de256b082c8f0577123fb34555bef09e321d647c18631733b5dcf6d`.
The audit/release and separate verification manifest are metadata-only. The
preparation source contains project-owned synthetic fixture recipes, while
assembled frozen datasets and original generations remain in ignored storage.
