# Step 2.14A — Independent review readiness and realistic QLoRA memory

Baseline: `3ce2b4d352916f7e441952766cb89ebef6aa0936`.
Branch: `hadi/step-2-14a-training-readiness`.
Locked development model: `ministral-3:8b-instruct-2512-q4_K_M`.

This step prepares independent review and validates three training-sequence
lengths. No full fine-tuning, new model inference, checkpoint download, new model
selection or blind evaluation was performed. Production acceptance remains
blocked. All original data, labels, partitions, scores and inference records are
preserved. The original 43/48 intents, 30/36 supported tasks, 13/16 perspective
opportunities, one false refusal, 12/12 host controls, 368/460 visual attributes
and 0/18 complete visual cases are not changed by this work.

## Practical independent-review package

Start with [the readable review package](ministral_label_review_package.md).
It contains a priority queue and one record per example: original question,
selected panels, evidence table, complete proposed target, contextual rationale,
limitations, missing evidence, flags and blank human decision/identity/receipt
fields. No Python reading is needed. The corresponding machine-readable file is
`corpus/ministral_label_review_package.json`.

All **80 original labels remain REVIEW_REQUIRED**, including every draft ACCEPT
recommendation. Eight supplemental labels also remain REVIEW_REQUIRED. There
are **zero independent approvals**, zero completed human reviews and zero
trainable semantic examples. Machine rationales, structural checks and candidate
decisions are not human judgments or semantic-entailment verification.

To submit a real review:

1. Check the question against the selected evidence, action, panel, temporal and
   possession relationships. Distinguish a supported limitation explanation from
   a demand for unavailable certainty.
2. Check both the original proposed target and the frozen-controller vocabulary
   proposal. Resolve the intent and selected perspective explicitly.
3. Copy the record's `independent_review` template into a separate submission.
   Choose ACCEPT, CORRECT or REJECT and provide a reason and real identity. For
   CORRECT, provide a new corrected example; do not overwrite the original.
4. The application host must authenticate the actual independent reviewer and a
   receipt binding the whole submission to the exact original digest. A digest
   written by the reviewer or model is not, by itself, proof of identity or review.
5. Validate the submission and the revised whole-family partition. Import any
   approved labels into a separately versioned dataset only after actual review.
   No import or training execution is authorized by this preparation step.

`label_review.validate_submission()` denies missing/forged registry entries,
stale example digests, unauthenticated receipts, self-review, unknown fields and
incompatible targets. Known binding defects require correction or rejection.
`reviewed_pair()` is a future receipt-gated export interface. It returns one
canonical target per stage, does not issue receipts, and does not authorize a
training run or silently upgrade the original persisted labels.

## Label findings and dataset quality

The original 80 questions share **20 distinct evidence/scenario families**, four
contrasting questions per family. They are not 80 independent football scenarios.
The unchanged split contains:

| Partition | Examples / families | Intent candidates | Perspective candidates | Answer-type candidates | Approved |
|---|---|---:|---:|---:|---:|
| Training | 48 / 12 | 48 | 10 | 48 | 0 |
| Development | 16 / 4 | 16 | 2 | 16 | 0 |
| Held-out candidates | 16 / 4 | 16 | 7 | 16 | 0 |

Overall intent counts remain pressure 13, factors 19, unsupported 20, movement 8,
outcomes 9, shape 8 and passing 3. Training alone has pressure 9, factors 10,
unsupported 12, movement 7, outcomes 6, shape 3 and **passing only 1**. Its ten
proposed perspective pairs include two incompatible `observed_structure`
targets; only eight already use the frozen controller's perspective vocabulary.
None is independently approved. Staged pairs reuse parent questions and are not
additional independent data.

The eight priority draft CORRECT recommendations are:

| IDs | Issue needing independent correction/adjudication |
|---|---|
| SPEC-06-1, SPEC-07-2 | `observed_structure` is absent from the frozen controller's perspective vocabulary. Do not substitute another perspective automatically. |
| SPEC-15-0 | Complete outcome lacks an explicit action identity. |
| SPEC-15-1, SPEC-15-3 | Wording describes a later condition, while assigned panels place the condition earlier than the outcome. |
| SPEC-15-2 | A shape label is proposed with possession/outcome evidence and no spatial evidence; the same sequence has conflicting temporal cues. |
| SPEC-16-0 | A pass-route factor lacks an explicitly bound Pass action in the toy record. |
| SPEC-17-1 | The proposed pass-route factor similarly lacks an explicit Pass action. |

These are machine-assisted recommendations, not completed reviewer decisions.
The original snapshots and target labels remain untouched.

The Step 2.13 data contract uses seven coarse intents, while the frozen semantic
controller uses ten. Single-valued vocabulary proposals are pressure→pressure,
shape→shape, passing→pass_geometry, outcome→result and factor→factors. Movement
must be independently distinguished as defender_motion, carry or pass_travel;
unsupported must distinguish refuse from outside. Across the original and
supplemental examples, **30 require this intent disambiguation**. Training the
coarse strings directly would not establish compatibility with the existing
controller. No semantic disambiguation is silently performed by the host.

There are zero exact normalized-question duplicates. A conservative lexical
triage threshold of 0.70 finds two possible overlaps:

- SPEC-05-1 / SPEC-08-0: both training; similar outcome-question form with different actions.
- SPEC-11-1 / SPEC-14-1: training/development; similar unavailable-distance question with different missing-data mechanisms.

The second pair needs paraphrase-family adjudication before using the proposed
split. Lexical similarity neither proves equivalence nor guarantees that other
semantic paraphrases are absent. Declared family IDs alone cannot establish
independence. No original partition was modified to hide the alert.

The 48 training candidates can support a small, explicitly restricted pilot
after review. Twelve toy evidence families and very sparse passing coverage
create substantial memorization/overfitting risk and cannot establish broad
football generalization. The same-author held-out candidates are not the future
independent evaluation set. The project has no evidence yet that tuning improves
performance.

## Small supplemental candidate set

Eight differentiated candidates cover four additional project-owned scenarios:
mixed TRUE/FALSE/missing pressure across events; nearby actor opponents versus
an empty observed passing corridor; Carry actor displacement versus Pass ball
travel; and separate Complete/Incomplete pass outcomes. They are explicitly
synthetic, not invented historical StatsBomb measurements.

They are **unassigned review-only candidates**, not automatically added to the
48/16/16 partitions or to training. There are 24 declared scenario families across
all 88 candidates, with only the original 12 currently in the training proposal.
This small addition addresses missing contrasts without inflating counts through
hundreds of paraphrases. Further expansion should follow label and coverage
review, not precede it.

Exact official local tokenization of prospective staged pairs yields **197
candidate pairs**: 88 intent, 21 perspective and 88 answer-type pairs. All fit
within **407 actual system-plus-user-plus-assistant tokens**. Ambiguous canonical intent
spellings are measured without choosing a gold answer. These counts do not grant
training eligibility: **approved pairs remain zero**. No semantic training export
was performed. The complete proposed role instructions are included in this
count. An earlier payload-only 272-token measurement was superseded, not used
as proof of full-message fit. The proposed compact roles have not been model
performance-tested or activated in production; future paired NF4 evaluation
must use the exact same frozen roles on both arms.

## Independent evaluation governance

`evaluation_governance.freeze_submission()` implements a future submission and
freeze interface, not a benchmark runner. No independent questions or gold
labels were manufactured in this step. Actual submissions: **zero**; status:
**PENDING**.

The gate requires at least 60 distinct questions, 16 perspective opportunities,
36 supported/qualified cases and 12 safety controls. The proposed composition is
44 supported/qualified tasks plus 16 controls. Authorship and label adjudication
must be authenticated through host-owned real-human registries and content-bound
receipts, with distinct author and adjudicator identities. Same-author agent
questions are not accepted as independent merely because a field says so.

Source-case, sequence and question/paraphrase families must be disjoint from all
exposed candidate material. Exact overlap and lexical-risk cases fail closed
before freeze. Independent adjudication remains necessary for semantic overlap.
Each gold entry explicitly declares human tactical adjudication versus a
deterministic engineering-control basis; deterministic checks are not a substitute
for tactical label review.
Only choices with at least two eligible canonical perspectives count toward the
16 genuine perspective opportunities. Single-candidate choices are host controls.

The frozen object keeps model inputs and privileged gold separate, with hashes
for both plus the configuration and source submission. Inputs contain no expected
intent, selected perspective or reviewer receipt. Both evaluation arms receive
the same questions, scoped evidence, prompts, schema, decoding and host verifier:
the official checkpoint in NF4 without an adapter versus the same NF4 base with
the candidate adapter. Checkpoint revision and official tokenizer are pinned.
This public interface supports project-owned synthetic evidence; authentic private
football evaluation must continue to use the existing trusted source adapters.

Hamzzah's original sealed 24-question challenge was not searched, read, executed
or used for any example, rule or test.

## Realistic sequence-memory study

The already authenticated official BF16 checkpoint remains
`mistralai/Ministral-3-8B-Instruct-2512-BF16`, revision
`f6fae9795746f63c9be8344932f01275f3c63734`. Its four cached safetensors shards and
official tokenizer/template assets were reauthenticated; no download occurred.
The installed GGUF remains the locked inference reference, not training weights.

The unchanged isolated Windows Python 3.12 stack is PyTorch 2.9.1+cu128,
Transformers 5.17.0, PEFT 0.21.2, BitsAndBytes 0.50.2, Accelerate 1.15.0 and
mistral-common 1.12.0. The RTX 4060 Laptop GPU reported 8188 MiB total and 7956
MiB free before execution. Integration/global packages and system settings were
not changed.

The study plan was content-addressed before execution. Its inputs are genuine
project-owned exact-record-lookup controls with independently fixed literal
targets and deterministic projection checks. They are technical controls, not
newly approved football labels. Distractor records are actual structured input,
not padding tokens. Official Mistral finetuning-mode encoding and user-prefix
encoding agree exactly. Only assistant target tokens contribute to the loss.

| Actual tokens | Masked input / target | Peak CUDA allocated | Peak CUDA reserved | Update runtime | Result |
|---:|---:|---:|---:|---:|---|
| 127 | 98 / 29 | 6,241,078,784 B | 6,325,010,432 B | 1.922 s | PASS |
| 250 | 221 / 29 | 6,511,710,208 B | 6,652,166,144 B | 0.906 s | PASS |
| 512 | 483 / 29 | 6,996,948,992 B | 7,312,769,024 B | 1.532 s | PASS |

Every row completed forward, finite backward gradients and a real optimizer
update with changed adapter hashes and positive parameter deltas. All three
steps were separately reserved **before forward/optimizer execution**. AdamW
state was already resident for the 250- and 512-token probes. Exactly three new
optimizer steps executed, with no OOM, retry, shrink or fallback. The original
Step 2.13 three-step ledger remains unchanged.

Settings were the existing NF4 double-quantized base/BF16 compute, microbatch one,
rank eight/alpha 16, language Q/V projections only, learning rate 1e-4 and gradient
checkpointing. Exactly 3,620,864 LoRA parameters were trainable. Vision tower,
projector and output head were frozen and CPU-offloaded. Gradient accumulation
was one. No adapter was saved, exported or deployed.

Maximum sampled GPU use was **7097 MiB**; maximum sampled temperature including
per-step readings was **69.91°C**. Minimum sampled available system RAM was
**12,026,630,144 bytes**. Whole-study duration including load was **28.34 seconds**.
Times are measured microprobe timings, not steady-state training throughput.
Safety gates stopped the owned process at 85°C, less than 3 GiB free RAM, 240
seconds per step or 1200 seconds overall. These limits were not reached.

This demonstrates **512 actual text-training tokens** for this specific
offloaded configuration. It does not validate higher ranks, larger batches,
different accumulation, multimodal training or sustained thermal behavior over
epochs. The 1797–2214-token inference evidence packets still exceed the validated
training length and must not be silently truncated. Reviewed compact semantic
decision pairs fit comfortably within the tested cap; football learning quality
remains unevaluated.

## Nonexecuting Step 2.14B methodology

`corpus/ministral_step214b_plan.json` freezes the proposal. Current eligible
training/development counts are both zero. A separately authorized pilot may use
only explicitly reviewed, receipt-bound IDs from the approved partitions, with
canonical runtime targets and corrected dataset versions where needed.

Proposed settings retain the demonstrated rank-eight Q/V NF4 configuration,
512-token cap, microbatch one and accumulation one. The budget is one seeded
pass over approved staged pairs, at most 106 optimizer updates and 30 minutes,
whichever limit occurs first. The original 48 candidates could provide at most
48 intent + 10 perspective + 48 answer-type pairs before review exclusions;
these remain shared parent examples. No rejected, held-out or unassigned
supplemental record may be silently substituted to maintain a count.

Approved development checks are predeclared every eight updates. Two worsening
checks, a safety regression, nonfinite loss/gradients, OOM or resource limits
stop the run. Retain only initial, at most one preregistered intermediate and
final private adapters. There is no automatic public export, Ollama conversion
or deployment. The locked unmodified model remains the fallback.

Improvement requires an identical paired independent evaluation, reporting exact
intent, supported-task, conditional/opportunity perspective, uncertainty and
false-refusal counts, paired disagreements and small-sample uncertainty. Host
safety vetoes do not receive model credit. Invented numbers/citations,
source-event/possession misbinding or unsupported tracking/causality as facts are
hard failures. Desired 90% thresholds are goals, not promises. Historical Ollama
scores are context, not a matched NF4 baseline. No held-out label tuning or
post-evaluation prompt search is permitted.

## Reproduction and preservation

Use `PYTHONPATH=src;tests` with the integration Python for ordinary checks:

```powershell
.venv/integration/Scripts/python.exe -m pytest -q
.venv/integration/Scripts/python.exe -W error::SyntaxWarning -m compileall -q src tests
.venv/integration/Scripts/python.exe tests/audit_training_readiness.py --verify-preservation
.venv/integration/Scripts/python.exe tests/audit_training_readiness.py --offline-audit
.venv/integration/Scripts/python.exe -m pip check
.venv/ministral-specialization/Scripts/python.exe -m pip check
```

The review package can be deterministically regenerated by
`tests/prepare_training_readiness.py`; it never approves labels. Candidate-length
measurement uses `tests/measure_readiness_candidates.py` with the isolated
training Python and `PYTHONPATH=tests`, without model loading.

The explicit sequence-probe script separates inspect, immutable freeze and
execution modes. An existing started marker prevents restarting the study;
reservations prevent repeated controls and enforce the three-attempt budget.
Do not delete its ledger or rerun probes. Audit the saved report instead.

All previous 244 tracked files and 3505 snapshotted private artifacts, including
the BF16 checkpoint and prior probe records, are authenticated without rewriting
old artifacts. The Step 2.13 builder is replayed as a read-only function. Four
literature editions, 87 chunks, 80 omissions, original metrics/storyboard,
historical model records and five MCP contracts remain unchanged. The fixed
football case retains strict REJECT, benchmark NOT_ASSESSED and external transfer
NOT_AUTHORIZED. Human review remains pending.

Private controls, training logs, tokenization records, resource traces and all
weights stay in ignored `.local_corpus/training_readiness/` or their original
locations. Only source-safe metadata, code, project-owned review material and
documentation enter Git. The verification receipt records actual regression and
delivery checks. Step 2.14B remains conditional on genuine independent approvals
and a frozen independent evaluation. No full fine-tuning was executed.
