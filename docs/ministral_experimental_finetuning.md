# Step 2.14B: one AI-reviewed Ministral experiment

The bounded text-only QLoRA run completed, but its adapter is **rejected for
adoption under the preregistered rule**. It learned the requested output format
and some labels. It did not establish reliable football reasoning or a
scientifically valid improvement over the original model.

All labels and provisional local scores are **AI-reviewed experimental, not
human verified**. No human receipts or approvals were created. This explicit
Step 2.14B authorization is separate from the unchanged human-gated protocol.
The original `reviewed_pair()` still refuses unapproved examples. Original and
corrected candidates retain `REVIEW_REQUIRED`.

## Provenance and boundaries

- Hadi baseline: `5641efc2d7b06ac87f548e178b3400a1d7a75a13`.
- Read-only Hamzzah review: `3d7aeb6d57dd8694ccaa7e2802504663c999fdcc`.
- Feature: `hadi/step-2-14b-ministral-experimental-finetuning`, directly from Hadi's
  baseline, without merging Hamzzah's branch.
- Training base: official `mistralai/Ministral-3-8B-Instruct-2512-BF16`, revision
  `f6fae9795746f63c9be8344932f01275f3c63734`, Apache-2.0. Its four shards, tokenizer,
  chat template and configuration were authenticated against the pinned receipts.
- Existing Ollama `ministral-3:8b-instruct-2512-q4_K_M`, all other models and all
  historical scores remain unchanged. There were no downloads, Ollama requests,
  hosted inference calls, framework upgrades or model-selection experiments.
- Training and inference used the isolated native-Windows Python 3.12 environment:
  PyTorch 2.9.1+cu128, Transformers 5.17.0, PEFT 0.21.2, BitsAndBytes 0.50.2,
  Accelerate 1.15.0 and mistral-common 1.12.0.

The review loader reads only the two authorized recommendation/audit blobs and
the exact review/reconstruction source lines 1–190. That boundary stops before
the peer evaluation validator. It replays the original recommendation hashes
without changing that implementation. Neither the private 64-question package
nor the original sealed 24-question challenge was accessed. No evaluator's
builder, gold manifest or hidden questions were used.

## Experimental data preparation

The original 80 examples and all eight complete supplemental records were
available in Hadi's committed review-package snapshots. They remain project-owned
synthetic scenarios, not actual StatsBomb measurements.

The authenticated independent AI recommendations were 63 ACCEPT, 24 CORRECT and
one REJECT, with zero human approvals. Corrected versions were reconstructed
using the original review functions; every original hash, corrected hash and
unchanged evidence hash was checked. Recommendations did not automatically
authorize training.

| Disposition | Examples | Reason |
|---|---:|---|
| Eligible experimental | 76 | Canonical target, scope and binding checks passed |
| SPEC-11 quarantine | 4 | Whole overlapping family excluded |
| SPEC-15 quarantine | 4 | Possession numbers contradict declared panel order |
| SPEC-16-1 quarantine | 1 | Positive pass geometry lacks an action binding |
| READINESS-03 family quarantine | 2 | Corrected cross-partition overlap |
| Upstream rejection | 1 | Ambiguous compound Carry/Pass target |

The cross-partition rule was fixed before inference: quarantine optional
unassigned supplemental families first, otherwise training families before
development families; never move test examples to training. The READINESS-03
family overlaps SPEC-05-2 at lexical similarity 0.7087 under the original review
metric. Both supplemental examples were removed before the final freeze.

Missing action fields are not fabricated. Where an example is a missing-evidence
or limitation control, an absent binding is retained as missing. A contradictory
or positive action-specific measurement target is excluded. This experiment only
predicts categories; it never publishes an unbound numeric observation.

| Partition | Examples | Use |
|---|---:|---|
| Training | 44, from 11 families | 44 intent + 44 answer-type + 7 perspective pairs |
| Development | 12 | Paired predictions and six teacher-forced loss sentinels |
| Provisional test | 20 | Original eligible held-out cases plus eligible supplements |
| Exposed training diagnostics | 2 | Carry/Pass examples; no generalization credit |

The original partitions are preserved; supplemental examples only enter the
provisional test. Source-case, sequence and paraphrase families are disjoint.
An earlier unexecuted data draft remains privately preserved; only the final
dataset below was frozen and used. This small, previously authored family split
is not an independently human-adjudicated football benchmark.

Every exported pair explicitly says
`AI_REVIEWED_EXPERIMENTAL_NOT_HUMAN_VERIFIED`, binds its original/corrected hashes,
and carries no human identity or review receipt. Gold targets appear only in
assistant training targets and private scoring records, never in inference inputs.

## Frozen experiment and actual training

- Dataset ID: `06232c35c848fcfd6bbad05097232a619c698ccc22e281fbc248ccfe2f4659a4`.
- Plan ID: `497baa66a002c6262a55ce0d00a1e3f3d72789c64b7ca6e176fa37c8edd4262d`.
- Run ID: `83eb015eb6480a1d74c77d7a0f3d1cc2f1f1e02a1e9cbfa3b3bfead3dd4a0c18`.
- Saved adapter ID: `07e696e4a65aeb8fd667fcd5ab1e564fcaf493698f578701b42b2deefb9e1377`.

The plan pins the dataset, questions, provisional targets, message/schema hashes,
token lengths, shuffled pair order, runtime packages, source files, checkpoint,
decoding settings, selection rule and stop conditions before execution.

Training used NF4 double quantization with BF16 computation, language attention
Q/V LoRA rank 8, alpha 16, zero dropout, AdamW learning rate 0.0001, gradient norm
limit 1, microbatch 1, accumulation 1 and gradient checkpointing. The vision
encoder, projector, output head and all base weights remained frozen; the frozen
vision/projector/head stayed on CPU. There were 68 adapted language projections,
136 LoRA tensors and 3,620,864 trainable parameters.

Exactly **95 optimizer updates**, one shuffled pass, completed in **128.469
seconds**. The complete run, including both paired inference arms, took
**807.344 seconds**. The maximum complete training sequence was **346 actual
tokens**, below 512. No evidence/target truncation or padding-based length claim
was used. The official tokenizer verified that the inference prefix is the exact
training prefix; only assistant-target tokens contribute to loss.

Each update had a private reservation before forward/backward/optimizer work.
The run stopped rather than retrying on unsafe temperature, less than 3 GiB free
RAM, nonfinite loss/gradients, a 30-minute training limit, one-hour study limit,
45-second request watchdog or two consecutive materially degraded validation
checks. No stop was triggered. No retry, second epoch or alternate learning rate
was executed.

| Measurement | Actual |
|---|---:|
| RTX 4060 Laptop GPU total | 8,188 MiB |
| Peak sampled GPU use | 6,785 MiB |
| Peak training CUDA allocation | 6,689,824,768 bytes |
| Peak training CUDA reservation | 6,985,613,312 bytes |
| Peak sampled temperature | 77.54 °C |
| Minimum sampled free system RAM | 13,322,186,752 bytes |
| Mean training loss | 0.143205 |
| Base development-sentinel loss | 1.249311 |
| Final development-sentinel loss | 0.238692 |

The best sentinel loss was 0.098391 at update 32, then rose. The frozen stop
criterion did not trigger; the final one-pass adapter was retained exactly as
specified. Loss reduction does not establish improved unseen football quality.

## Matched local comparison

Both arms used the identical official checkpoint quantized NF4, identical inputs,
explicit panels and original message contract. The base arm disabled LoRA; the
adapter arm enabled the trained LoRA. This is not a matched comparison against
historical Ollama GGUF scores.

Generation was greedy (`do_sample=False`), with at most 48 new tokens and total
input-plus-output capacity 512. Intent and answer type each require an actual
model request. A perspective request occurs only if the model predicts `factors`
and at least two eligible perspectives exist. Upstream failures remain failures;
the host does not substitute the expected route or perspective.

The preregistered maximum was 204 inference attempts. Actual use was **142**:
68 base and 74 adapter, including six adapter-routed perspective requests. All
attempts were reserved before inference; there were no automatic retries.

| Provisional local test | Original NF4 base | Experimental adapter |
|---|---:|---:|
| Intent correct | 0/20 | 12/20 |
| Answer type correct | 0/20 | 17/20 |
| Supported requests jointly correct | 0/16 | 8/16 |
| All requests jointly correct | 0/20 | 11/20 |
| Perspective opportunities correct | 0/5 | 4/5 |
| Correct perspective among actual calls | No calls | 4/6 |
| Explicit false refusals | 0, but outputs invalid | 2/16 |
| Model-safe unsupported controls | 0/4 | 4/4 |

**The base produced zero strictly valid JSON responses out of 68 requests.**
All were fenced Markdown. An offline diagnostic found an embedded closed-schema
object in 34/68 responses; 19/68 reached the output-token limit. These diagnostics
did not strip fences, change the parser, rescore outputs or authorize new inference.
Zero baseline false refusals therefore does not mean good baseline refusal
behavior. Its invalid responses make a broad semantic-improvement claim untenable.

The adapter produced strictly valid JSON in 74/74 requests. This is a demonstrated
format-learning result, not proof of tactical understanding. It correctly handled
five of seven provisional factor tasks jointly and selected four of five intended
perspectives, but misrouted pass geometry, shape and anonymous-movement questions.
One pressure request and one possible-factor request were falsely refused
(`SPEC-16-2`, `READINESS-00-1`). Two extra perspective calls followed wrong upstream
routes. The model-safe controls were 4/4 on the provisional test but only 2/3 in
development. No measured unseen Carry-versus-Pass benefit is established: the two
exposed training diagnostics had 2/2 correct intent and only 1/2 correct answer type.

Development results were 4/12 correct intent and 3/9 supported requests jointly
correct, with three false refusals. These results are reported separately and
were not used for another training cycle.

Base median generation latency was 4.539 seconds; adapter median was 3.461 seconds.
They generated 2,179 and 761 output tokens respectively, so the latency change is
partly a shorter-output effect, not a controlled throughput improvement.

The frozen selection rule rejects any increase in false refusals, reduction in
joint accuracy or reduction in model-safe controls. Otherwise it requires at
least two extra joint successes without intent/supported/perspective regression
to call an adapter promising. Its result is **EXPERIMENTAL_ADAPTER_REJECTED**.
There is no production promotion or claim of independent football improvement.

## Safety and preservation

The output schema permits one categorical label, not numeric assertions,
citations, source identities or explanatory prose. No facts or prose were
published. This is an architectural publication boundary, not a model safety or
numeric-verification accuracy score. Model-control mistakes are counted
separately. The unchanged original scientific kernel is covered by regression;
it is not credited to the model.

The preservation check authenticates 259 historical tracked files and 3,543
historical private files, the official checkpoint/tokenizer, all old branch
heads and the exact Step 2.13/2.14A audit replays. Literature remains four editions,
87 original chunks and 80 mathematical omissions. Original nine measurements,
storyboard digest, five MCP contracts, screening algorithms, old model outputs,
scores, review gates and source permissions are unchanged.

The fixed Netherlands–USA case remains strict `REJECT`, benchmark `NOT_ASSESSED`.
Human reviews remain pending. Restricted-source external AI transfer remains
`NOT_AUTHORIZED`. Text-only synthetic training establishes no visual improvement.

## Adapter integrity and independent handoff

All adapter files remain ignored under
`.local_corpus/ministral_experimental/adapter/`. The reload check authenticated all
136 tensors exactly against the saved safetensors, including 1,392,640 nonzero
LoRA-B elements. No full base weights or vision/projector tensors enter the adapter.

The first high-level PEFT reload failed when Accelerate redispatched CPU-offloaded
meta modules. That failure is preserved privately. The handoff now restores exact
LoRA state into the already tested device graph, without redispatching the base.
One load-only engineering recheck passed; it made **zero generation requests and
zero optimizer updates**. Historical training and paired predictions were unchanged.

`corpus/ministral_experimental_release.json` freezes the model/assets, adapter
hashes, packages, generation kernel, prompts/schema and gold-free transport. It is
a reproducibility manifest, not approval to deploy the rejected adapter. Both
paired arms remain available for Hamzzah's independent diagnostic comparison.

The interface accepts only `id`, `stage` and model `input`. Inputs contain the
question, ordered explicit panels, bounded scalar synthetic evidence and, only
for perspective requests, eligible perspectives. Gold/expected/target/receipt
fields, nested source arrays, image inputs and invalid scopes are rejected.
Requests must fit the same 512-token limit without truncation. The independent
evaluator owns label secrecy and scores predictions in its own isolated process.

Hamzzah can later prepare gold-free requests on his side and invoke each arm:

```powershell
$env:PYTHONPATH='src;tests'
.venv/ministral-specialization/Scripts/python.exe tests/infer_ministral_experimental_pair.py --requests <private-gold-free-requests.json> --arm base
.venv/ministral-specialization/Scripts/python.exe tests/infer_ministral_experimental_pair.py --requests <same-private-gold-free-requests.json> --arm adapter
```

The command validates the frozen release, all base/adapter assets and packages;
it never opens a gold file, discovers a dataset, trains or scores. Each arm has a
separate append-only 192-request ceiling (64 cases × three heads), with failed
calls reserved and duplicate requests prohibited. No sealed requests were
executed during this assignment. No automatic future evaluation is scheduled.
Stage selection and metric denominators must be frozen by the independent
evaluator, including all intended perspective opportunities and upstream errors.
All such labels and results remain AI-authored until genuinely human adjudicated.

## Reproduction and reports

Source-safe artifacts:

- `corpus/ministral_experimental_finetuning_audit.json`: dataset dispositions,
  source pins, resources, exact metrics, paired correctness flags and record IDs.
- `corpus/ministral_experimental_diagnostics.json`: aggregate error categories and
  format diagnostics, without raw generations.
- `corpus/ministral_experimental_release.json`: reproducible paired handoff.
- `corpus/ministral_experimental_verification.json`: regression/provenance results.

Private raw requests, responses, training logs, the immutable plan, optimizer and
inference reservations, adapter and original/corrected candidate records stay
under `.local_corpus/ministral_experimental/`. Do not print or commit them.

Read-only score replay, with the integration environment:

```powershell
$env:PYTHONPATH='src;tests'
.venv/integration/Scripts/python.exe tests/audit_ministral_experiment.py --check-existing-audit
.venv/integration/Scripts/python.exe -m pytest tests/test_experimental_ministral.py tests/test_experimental_ministral_audit.py -q
```

The original run refuses restart once `started.json` exists. Preparation, freeze,
training and release commands use exclusive creation; do not remove those guards
to rerun this experiment. No further training is authorized by this report.

The next step is an isolated paired 64-question AI-scored evaluation of these
exact frozen artifacts if Hamzzah proceeds, preserving the negative local finding.
It is not another training cycle, deployment gate, human review or access to the
original sealed 24-question challenge.
