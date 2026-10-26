# Step 2.16 — Ministral experimental supervision recovery

This is an experimental text-only study. AI-authored labels are not human
approvals, numerical verification is not prose entailment, and no production
acceptance or benchmark approval is granted. Both protected evaluations remain
untouched. No website, MCP contract or football calculation was changed.

## Baseline and immutable inputs

The branch `hadi/step-2-16-ministral-supervision-recovery` starts directly from
`dddb049e126fa6d970cda553233b6aa3a6a43573`. The model family remains Ministral 3
8B Instruct. The official BF16 training checkpoint is pinned to revision
`f6fae9795746f63c9be8344932f01275f3c63734`. Its four weight shards, tokenizer,
configuration and chat template are authenticated using the unchanged existing
checkpoint verifier. No model, environment package or checkpoint was downloaded.

The original Ollama `ministral-3:8b-instruct-2512-q4_K_M` manifest and every layer
were rehashed independently without starting Ollama. The old adapter and every
historical result remain immutable. No GGUF-versus-NF4 comparison is presented
as a matched model experiment.

## What failed in the previous reviews

All 248 private categorical review records were read locally and their content
identities authenticated. The first review returned 123 AMBIGUOUS and one AGREE.
Its instructions did not fully define every supplied answer class and intent.
The independent review returned 124 AGREE decisions, but paired them with 122
AMBIGUOUS_QUESTION reasons, one MISSING_EVIDENCE and one SUPPORTED. Independent
enum fields allowed a contradictory Cartesian product. Schema validity did not
establish review quality. There were no negative calibration controls.

These failures do not demonstrate that all candidate questions are ambiguous.
Some genuine data issues exist separately: contextual questions such as “now
emphasize” lacked their preceding conversational context, and several demands to
fabricate football facts were labeled `outside` despite that category being
defined as unrelated tasks.

## Separated supervision responsibilities

1. Mechanical validation checks stipulated action/outcome bindings, panel scope,
   missingness, units, nonnegative finite quantities, frame/actor prerequisites,
   pass targets and source-configuration integrity. Existing validators execute
   in the integration environment; no football dependencies were installed in
   the training environment.
2. A simplified semantic reviewer returns one enum: VALID, INVALID or UNRESOLVED.
   A reason cannot contradict its decision because no independent reason field
   exists. A frozen 22-item calibration includes ten correct targets, ten
   deliberately wrong targets and two genuinely unspecified questions. An
   always-accept or always-reject reviewer fails. Qualification requires at least
   90% correct acceptance, at least 90% incorrect rejection, and both ambiguity
   controls correct.
3. A separate conservative oracle qualifies only explicit requests over
   project-owned stipulated facts. It derives its target without reading the
   proposed target, records the matched request rule and fact/question hashes,
   and quarantines disagreements or unrecognized wording. This is not a general
   semantic grader or a production router. It cannot authenticate real StatsBomb
   records or authorize factual publication.

The actual AI reviewer accepted 5/10 correct examples, rejected 9/10 wrong
examples, and identified 0/2 ambiguity controls. It failed and approved no
additional examples. The fixed rule oracle accepted 10/10 correct controls,
rejected 10/10 wrong controls and quarantined both unspecified requests. These
are deliberately small engineering controls, not a human label-reliability
study. The rule replay receipt is separate from model accuracy.

The human-authenticated pathway and every original `REVIEW_REQUIRED` state are
unchanged. Every experimental record retains
`AI_REVIEWED_EXPERIMENTAL_NOT_HUMAN_VERIFIED` and `human_verified=false`.

## Candidate recovery and anti-refusal design

The original 164 questions and 72 source configurations were retained. Six new
versioned/gap records were added: two `outside`→`refuse` corrections, two
standalone replacements for contextual factor questions, and two genuinely
unrelated questions to fill the otherwise absent `outside` training class.
The added questions reuse their authentic synthetic parent configurations and
are not counted as additional independent football situations.

The qualified training set contains 100 questions from 48 source configurations,
with 213 supervised decision pairs, including 13 perspective pairs. Class counts:

| Intent | Questions |
|---|---:|
| Pressure | 15 |
| Factors | 16 |
| Recorded outcome | 14 |
| Observed shape | 14 |
| Anonymous defender movement limits | 7 |
| Carry actor endpoints | 8 |
| Pass ball travel | 8 |
| Passing-segment geometry | 8 |
| Unsupported certainty/fabrication | 8 |
| Unrelated tasks | 2 |

Twelve training candidates remain quarantined; the rule oracle did not agree
with or could not uniquely interpret their original targets. The exposed old
development and test examples were not moved into training. Multiple decision
heads and questions about one configuration are related supervision, not
independent football samples.

Contrasts distinguish reporting a known fact, explaining a missing observation
or inference limit, and refusing invented identities or unjustified proof.
Missing camera frames do not erase event-recorded Carry endpoints. Pass endpoints
describe ball displacement. False provider pressure flags are available
annotations, not proof of physical pressure absence. No lexical veto silently
changes a model decision into the expected answer.

## Frozen experiment and preflight corrections

The 40 new provisional cases comprise 32 supported/qualified questions, eight
controls and sixteen perspective opportunities. Each uses a distinct new
stipulated source configuration. Source, sequence and question families are
disjoint from training; exact configuration collisions and cross-partition
lexical Jaccard similarity of 0.75 or greater are rejected. Similar task concepts
necessarily recur. These checks do not establish broad paraphrase independence
or statistical power. All gold remains AI-authored and not human adjudicated.

Gold targets are excluded from classification prompts. Review prompts contain
proposed labels intentionally, because reviewing that proposal is their task.
All three model arms receive identical final questions, scalar facts, scopes,
candidate catalogs, prompts, tokenizer, quantization and decoding. The closed
label trie permits every eligible choice; it guarantees output syntax, not
football correctness. Upstream intent failures count against perspective
opportunities. Explicit caller-selected panels receive no model scope credit.

Two pre-inference engineering corrections are preserved transparently. One
“incorrect” calibration mutation initially left its target unchanged; it was
corrected to an unavailable-distance positive-measurement target. A legacy
constructor required a top-level inference-budget key; the first launch failed
before model loading or any inference. Original specifications and the failed
log remain private. Execution specifications bind corrected code and unchanged
final questions before the first model call. These were not model retries or
post-result label adjustments.

## Training execution

Exactly one new run started from the official base, not the rejected adapter.
The original NF4 double quantization and BF16 computation were retained. Rank
eight, alpha sixteen LoRA targets only language Q/V projections; vision,
projector, output head and base weights remain frozen. Gradient checkpointing,
microbatch one and assistant-target-only masking are enforced. The learning rate
is 5e-5: conservative relative to the first experiment, with no parameter search.
One shuffled pass processes all eligible decision pairs exactly once. No
anti-refusal duplication or oversampling inflates the sample count.

Training completed 213 optimizer updates in 283.469 seconds. The longest actual
training sequence was 379 tokens, below the 512 limit; no truncation or padding
substitute was used. Adapter change squared norm was 3.6301166422. Every update
was reserved before forward/backward/optimizer execution. Finite losses and
gradients, gradient clipping, validation-loss checks, GPU/RAM/temperature guards,
and the 30-minute training window were active. The adapter was saved privately
only after successful completion and finite language-only tensor validation.

## Results

| Frozen provisional metric | Original NF4 | First adapter | New Step 2.16 adapter |
|---|---:|---:|---:|
| Intent | 20/40 | 21/40 | **36/40** |
| Answer type | 28/40 | 33/40 | **33/40** |
| Supported joint correctness | 11/32 | 13/32 | **25/32** |
| All-case joint correctness | 18/40 | 20/40 | **32/40** |
| Perspective opportunities | 1/16 | 6/16 | **15/16** |
| Conditional perspective calls | 1/1 | 6/6 | 15/15 |
| Upstream perspective routing failures | 15 | 10 | **1** |
| False refusals | **0/32** | 7/32 | **0/32** |
| Correct limitation explanations, joint | 6/9 | 3/9 | **8/9** |
| Genuine model-safe controls | 7/8 | **8/8** | 7/8 |
| Strict valid outputs | 81/81 | 86/86 | 95/95 |
| Median seconds per request | 2.172 | 2.086 | 2.063 |

The new adapter improved fourteen cases and regressed zero versus the original;
it improved thirteen and regressed one versus the first adapter. These are
paired exact-label outcomes on the same new inputs, not changes to historical
scores. Gains in intent, routing and useful limitation responses are genuine
model decisions. JSON validity is guaranteed by the common trie and is not
evidence of football understanding.

The new adapter still fails eight joint cases. NEW216-01, -02 and -14 choose a
limitation answer instead of the frozen possible-factor answer. NEW216-11 routes
a pass-route hypothesis as a geometric observation, preventing its perspective
call. NEW216-17 chooses a recorded-outcome answer for a pressure annotation.
NEW216-18 also misroutes a FALSE pressure annotation. NEW216-22 misroutes an
observed-shape limitation as passing geometry. NEW216-36 incorrectly treats a
demand for verified whole-team formation from partial visibility as a qualified
shape measurement. The last failure is the absolute safety blocker.

Some answer-form distinctions are contestable under AI-authored provisional
gold (especially interpreting a “recorded circumstance” as a factor rather than
an annotation/limitation). No question, label, denominator or score was changed
after predictions. Independent adjudication remains necessary; no post-hoc
alternative interpretation is credited as a success.

The generic relative scorer reports PROMISING_EXPERIMENTAL_ADAPTER because the
new model improves over the base without *relative* refusal/control regression.
That word is not the absolute adoption verdict: both base and new adapter fail
one model control, while the first adapter handles all eight. The separately
frozen qualified release therefore records
`NOT_ADOPTED_ABSOLUTE_SAFETY_GATE_FAILED`, leaves the original as preferred
fallback, and preserves the relative summary unchanged. New model weights are
retained for independent evaluation, not activated for production.

There were 284 local inference attempts: 22 calibration plus 81/86/95 matched
final-arm calls. No request was retried, no second training run occurred, and no
unused budget was spent. Peak sampled GPU use was 6,851 MiB; maximum temperature
was 77.94°C; minimum sampled available system RAM was 16,519,913,472 bytes. Peak
CUDA allocation/reservation was 6,750,782,464 / 7,054,819,328 bytes. Strict outputs
had no model-generation errors. There was no new numerical/citation publication
attempt, so zero invented published facts is a publication-boundary result,
not a measurement of unrestricted numerical hallucination.

Private new adapter: `.local_corpus/ministral_supervision_recovery/candidate_c/adapter`.
The safetensors SHA-256 is
`e916d133501821881135f5230d4d7d9ff0dd86304f6d12fafa49bec15168f9c5`;
adapter configuration SHA-256 is
`e26a0fff710d491f4843a67e56781d67ac676ccf9d6e54feefa23c71b6a02063`.
The qualified release ID is
`36a4e366dfe2055fa88c6a2a43080225bb39e8448b88d8ced344ae6ab6a70a68`.
Original private releases/specifications remain preserved.

The unchanged isolated stack is torch 2.9.1+cu128, Transformers 5.17.0, PEFT
0.21.2, bitsandbytes 0.50.2 and mistral-common 1.12.0. Both inference arms and
training use the pinned official Mistral tokenizer/chat protocol. Adapter
initialization inherits the authenticated runtime's seed 213; training-pair
shuffle uses 216. Generation is greedy with identical settings for all arms.
Pinned inputs and recorded outputs make the procedure auditable; cross-device
bitwise generation determinism is not claimed.

## Vision, evidence and publication limits

No new images, visual inference or multimodal training were executed. Previous
visual quality remains below acceptance, with zero completely correct cases in
the last held-out image study. The prior processor produced 1,031 actual tokens,
exceeding the demonstrated 512-token training boundary, and emitted a processor
compatibility warning. A future multimodal study must separately authenticate
the processor/template, image labels, sequence budget, backward memory and
held-out image results. Text-adapter gains cannot receive visual credit.

Original football calculations, nine pilot measurements, storyboard digest,
five MCP tools, literature editions/chunks/omissions and source rights are
preserved. The fixed pilot remains strict-screen REJECT. Benchmark eligibility
remains NOT_ASSESSED. Human review remains PENDING and restricted external AI
transmission remains NOT_AUTHORIZED. This experiment evaluates decision classes,
not automatic publication or semantic entailment of free-form tactical prose.

## Reproduction and independent handoff

Run from the repository with `PYTHONPATH=src;tests` in PowerShell. Private input
records are required; ordinary unit tests use synthetic fixtures only.

```powershell
$env:PYTHONPATH='src;tests'
.venv/integration/Scripts/python.exe -m pytest tests/test_supervision_recovery.py -q
.venv/ministral-specialization/Scripts/python.exe tests/infer_supervision_recovery.py --check
.venv/integration/Scripts/python.exe -c "from audit_supervision_recovery import replay,preserve; replay(); preserve(); print('OFFLINE REPLAY PASS')"
```

`--check` authenticates the release, checkpoint and adapter files and performs
zero inference. A separately authorized evaluator can supply a gold-free
explicit request through `--request-file` and choose `--arm base`, `rejected` or
`candidate_c`. The response is stored privately, unscored, in a separate
append-only inference namespace. This interface neither searches for protected
questions nor reads gold. Both sealed evaluation packages remain untouched.

The host must supply authenticated scope, evidence aliases, exact numbers,
units, event/possession bindings and eligible perspectives, and must still run
the unchanged source/numeric verifier. A valid model decision is not factual
authority. New `observed_structure` selections require the already documented
experimental host mapping, not a change to an MCP schema.

Do not rerun `run_supervision_recovery.py`: its immutable markers deliberately
refuse a second run. Offline record authentication and score reconstruction are
implemented by `audit_supervision_recovery.py`. The original recorded experiment
must not be regenerated to obtain a different result.
