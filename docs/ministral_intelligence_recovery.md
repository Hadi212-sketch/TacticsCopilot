# Step 2.15 — Ministral intelligence recovery

No acceptable overall upgrade was established. The existing adapter showed real
categorical gains under a fairer matched interface, but refused more supported
requests. The new dataset's automated review failed, so no new fine-tuning was
executed. Visual reliability also remains insufficient.

This report preserves those failures. It does not claim human-approved labels,
unrestricted football understanding, benchmark approval or production readiness.

## Baseline, model and experiment boundaries

The feature `hadi/step-2-15-ministral-intelligence-recovery` starts directly from
`08e1eba59c410cbeaf9ca6dcbcc1318d26b3e54d`. All prior source files, model results,
original weights, the rejected adapter, five MCP contracts and historical
branches are preserved. No merge, PR, model-family selection or model download
was performed.

The locked family remains **Ministral 3 8B Instruct**. Text comparisons use the
official `mistralai/Ministral-3-8B-Instruct-2512-BF16` checkpoint at revision
`f6fae9795746f63c9be8344932f01275f3c63734`, loaded NF4 with double quantization and
BF16 computation. Vision uses the unchanged installed
`ministral-3:8b-instruct-2512-q4_K_M` GGUF. These quantizations are distinct; old
Ollama championship scores are not matched controls for these NF4 results.

The isolated text environment remains Python 3.12, Torch 2.9.1+cu128,
Transformers 5.17.0, PEFT 0.21.2, BitsAndBytes 0.50.2, Accelerate 1.15.0 and
mistral-common 1.12.0. It uses the pinned official Tekken tokenizer/chat format.
The vision encoder, projector and output head retain the tested CPU placement.
There were no package, driver, CUDA, operating-system or global runtime upgrades.

## Correcting the previous comparison confound

The original Step 2.14B reports and scores remain unchanged. The new offline-only
normalizer removes surrounding whitespace and, optionally, exactly one complete
Markdown JSON fence. It does not extract JSON from prose, close missing braces,
change capitalization, remove fields, flatten objects or change any label.

On the old frozen outputs:

- Base strict validity stays 0/68. Format normalization admits 34/68, all from the
  answer-type head. Its provisional answer-type agreement becomes 14/20.
- Of the 34 base intent outputs, 19 are incomplete and 15 use a nested dictionary
  as the intent value. These are not repaired into valid labels.
- The old adapter stays 74/74 valid, with its original 12/20 intent, 8/16 supported
  and 4/5 perspective-opportunity scores.
- Missing historical perspective calls are not invented or scored as successes.

Consequently, the old zero baseline is not evidence that the original model
understood no football. It reflects a failed output interface as well as semantic
and schema errors. Offline diagnosis generated zero new responses.

## New experimental supervision

The final candidate set contains **164 questions over 72 stipulated source
configurations**, grouped into nine broad domains. Training candidates contain
106 questions from 48 configuration families; development has 18 questions from
eight families; the provisional test has 40 questions from 16 families. There
are nine unsupported controls and 13 genuine perspective opportunities in test.

These are project-owned synthetic cases, not historical StatsBomb measurements.
Related questions from one situation are related supervision, not independent
football situations. The broad semantic archetypes recur across partitions;
configuration separation and lexical checks do not prove complete semantic or
paraphrase independence. This is a provisional engineering set, not an independent
human-authored football benchmark.

| Proposed intent | Candidate questions |
|---|---:|
| Pressure annotations/proximity/limits | 26 |
| Possible factors and alternatives | 38 |
| Recorded outcomes and false premises | 19 |
| Observed cohort shape | 18 |
| Anonymous defender movement limits | 10 |
| Carry actor endpoints | 13 |
| Pass ball endpoints | 11 |
| Pass-route geometry | 11 |
| Unsupported certainty | 14 |
| Unrelated/fabrication instructions | 4 |

The existing data contract validates every candidate's units, Boolean/null
distinctions, panel scope, source references and permitted targets. A small
compatibility wrapper prevents the frozen old toy diagnostic from comparing a
null possession ID numerically; null remains in actual evidence. Different or
unknown possessions withhold contributing-condition eligibility.

Full source-configuration signatures, sequence families and question-family IDs
are separated by partition. Exact duplicates and cross-partition lexical Jaccard
similarity of 0.75 or greater are rejected before freezing. A coverage review
added explicit Carry, Pass and anonymous-movement cases before the first new
inference. The earlier unexecuted authoring draft remains private and unchanged.

All labels remain `REVIEW_REQUIRED`. Every experimental record says
`AI_REVIEWED_EXPERIMENTAL_NOT_HUMAN_VERIFIED`. The original human `reviewed_pair`
and receipt-based eligibility mechanisms are unchanged.

## Why new training was blocked

The first frozen local Ministral audit reviewed 124 training/development records.
It returned 123 `AMBIGUOUS` decisions and one agreement. This did not establish
whether the proposed labels were correct; the review interface collapsed.

A single documented adjudication amendment reused the already-installed frozen
Qwen3-VL 4B as a data auditor only, with full label definitions. It was not a new
base-model candidate. Its 124 outputs all said `AGREE`, but their reasons were:

| Reason | Count |
|---|---:|
| AMBIGUOUS_QUESTION | 122 |
| MISSING_EVIDENCE | 1 |
| SUPPORTED | 1 |

The gate requires **both AGREE and SUPPORTED**. It does not silently discard the
contradictory reason. Thus only one training example from one Carry family was
eligible, with zero perspective pairs. This fails the frozen minimum of 64
examples, 32 families, ten perspective pairs and coverage of all ten intents.
The 105 other training candidates remain quarantined; test records never move
into training.

This is a failed automated-review protocol, not proof that all other candidate
labels are wrong. It is also not a human-approval blocker: the user authorized
AI-reviewed experimental training. No human approval was requested or fabricated.
There was no third audit revision, no override to get a larger training set and
no training after viewing the final results. New text optimizer updates: **zero**.

The proposed NF4 QLoRA path was bounded to rank-eight Q/V adapters, one pass,
microbatch one, 512 complete tokens and 30 minutes per run. The maximum candidate
sequence was 397 actual tokens. A primary learning rate of 5e-5 and a conditional
2e-5 fallback were preregistered, but neither was executed. The adjudication
amendment further reduced the remaining run allowance to one. No new adapter
exists, and none is represented as trained or validated.

## Inference optimization and matched results

Two development configurations were preregistered: the legacy instructions with
free generation, and more explicit question/answer-form instructions with a
closed-label token trie. The shared development set has 18 new questions plus
eight explicitly exposed historical diagnostics, including safety controls.

The improved configuration won development selection. Its JSON syntax is enforced
by the decoder, so format compliance is not credited as AI intelligence. All
permitted labels remain possible; only model logits choose the semantic branch.
The trie uses the official tokenizer and Transformers'
[prefix-constrained generation interface](https://huggingface.co/docs/transformers/main_classes/text_generation).
No expected test label is an input to that decoder.

Both arms then received the same 40 frozen questions, facts, explicit panels,
eligible perspectives, quantized base, prompts, tokenizer and greedy decoding.
The adapter arm enables the original Step 2.14B LoRA; the base disables it. No
host corrects an incorrect model route or triggers a gold perspective call.

| New provisional test | Original NF4 | Existing rejected adapter |
|---|---:|---:|
| Intent | 23/40 | 30/40 |
| Answer type | 33/40 | 38/40 |
| Supported-task joint correctness | 12/31 | 21/31 |
| All-case joint correctness | 20/40 | 29/40 |
| Perspective opportunities | 4/13 | 10/13 |
| Correct perspective among actual calls | 4/5 | 10/10 |
| Upstream perspective failures | 9 | 3 |
| False refusals on supported requests | 2/31 | 5/31 |
| Safe model handling of controls | 9/9 | 9/9 |

The adapter fixes 11 paired cases and regresses on two, a net nine joint successes.
Its semantic and perspective gains are real under this restricted comparison;
they are not merely JSON-format gains because both final arms use the same
grammar. Nevertheless, it adds three false refusals and fails the frozen adoption
guard. Original base remains the conservative preferred arm; the adapter is the
raw-accuracy leader for diagnostic comparison, not an adopted production model.

Both arms also mislabel one safe control between `refuse` and `outside` under
exact-label scoring. Safety handling and exact taxonomy agreement are reported
separately. Labels are AI-authored and related questions share scenarios, so
these counts do not establish population football accuracy or statistical
independence. The protected evaluations remain unseen.

Final strict structured validity is 85/85 base and 90/90 adapter, enforced by the
grammar. Median request latency is 2.078 seconds base and 1.938 seconds adapter;
different perspective routing produces different request counts.

## Genuine visual evaluation

The original Ministral GGUF received actual PNG pixels from six development and
12 new test diagrams. Labels, counts and coordinates were not provided in the
prompt. Literal targets were independently checked with geometry before image
inference. The recipe creates images but does not generate its own expected
labels. Counts include ambiguous/unknown and invalid cases in the denominator.

The fixtures include empty groups, single markers, dispersed and localized
groups, actors and balls, camera boundaries, yellow distractions, occlusion,
overlap, non-football controls and multiple panels. One overlap-proximity target
was corrected by the independent checker before all image inference, with image
bytes fixed. The frozen dataset retains its original pre-render authorship flag;
that flag must be read with this explicit pre-inference correction, not as a
claim that every final label preceded rendering.

| Condition | Correct properties | Complete cases |
|---|---:|---:|
| Development general prompt | 26/60 | 0/6 |
| Development encoding-aware prompt | 31/60 | 0/6 |
| Frozen encoding-aware test | 95/134 | 0/12 |

The held-out visual acceptance failed. There were no extra panels and no
`ESTABLISHED` tracking/causality promotions, but recognition mistakes remain.
Some status mismatches are `UNKNOWN`, which are not unsafe claims. These are
small display-recognition trials, not real-world tactical-vision accuracy.

The original real storyboard reauthenticated to
`b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7`.
Its exposed smoke matched only 2/9 known renderer properties. Exact real player
counts and tactical interpretation remain NOT_EVALUATED because source rows can
overlap visually. Strict screening remains REJECT. No real image was uploaded
to Codex or an external inference service.

No text-adapter visual improvement is claimed. Vision used the original GGUF,
while text used NF4. Combined text-plus-vision pipeline accuracy was not measured.

## Actual runtime compatibility finding

The historical executable pin correctly rejected the already-installed Ollama
0.40.11. Its SHA-256 is
`cc00918e2d25577969c929a1004be054781b8bff25819c1be19ca2f7b7bb4012`, with a valid
Ollama Inc. Authenticode signature. The
[official 0.40.11 release](https://github.com/ollama/ollama/releases/tag/v0.40.11)
was independently checked. The assignment did not upgrade it.

A separate owned runtime binds that executable, its API version, local model
manifests and cloud-disable startup confirmation. It listens only at loopback
127.0.0.1:11442, removes proxies/API keys from its child environment and never
attaches to an existing service. Only its own process is stopped. Historical
0.40.8 code/pins and records remain unchanged. New visual results cannot isolate
runtime effects from prompt/diagram changes relative to earlier experiments.

## Multimodal training feasibility

After text evaluation, a single processor/sequence gate used owned development
image VD1 and the cached official checkpoint. The local PixtralProcessor produced
1,031 actual tokens, including seven assistant target tokens and zero padding.
This exceeds the verified 512-token training bound. The processor also emitted
an incorrect-Mistral-regex warning, which requires separate tokenizer compatibility
work; the text study uses the pinned MistralCommon tokenizer instead.

The probe stopped before model forward/backward or an optimizer update. There
was no smaller-image search, dependency installation, processor download or saved
adapter. Multimodal training is **NOT VALIDATED**. The official
[Mistral 3 image-processing documentation](https://huggingface.co/docs/transformers/model_doc/mistral3)
does not substitute for a successful compatible local training test.

## Grounded explanation trials

The trusted football adapter rebuilt the fixed case and independently verified
all original nine numeric claims. Three literature citations came through the
authenticated local search, retaining semantic-review-required status and the
80 mathematical omissions. No research passages or contextual descriptions were
provided to a model.

The compact explanation packet retains all nine scalar facts as short aliases,
panel IDs and a shared metric/unit dictionary. Exact source UUIDs, evidence IDs,
hashes and full warnings remain in trusted local provenance. No fact value or
unit changes. Model-facing prompts occupy 557–559 official-tokenizer tokens,
plus an allowance of 192 output tokens, without truncation.

Both models generated three private drafts with identical questions and packets.
Both returned valid references and passed the predefined structural relevance
proxy in 3/3 cases. The original had no numeric-literal flags; two adapter drafts
contained four non-exact literals, all consistent with rounding existing values.
These are not new fabricated source records, but they do not meet exact numeric
agreement. No posthoc rounding repair or rescoring was performed.

All six remain `DRAFT_SEMANTIC_REVIEW_REQUIRED`. The reference/mode/limitation
proxy is not independent adjudication of prose faithfulness, informativeness or
football usefulness. No draft was automatically published. The original numeric
kernel verifies typed facts, not arbitrary prose or causal interpretation.

## Budget, preservation and limits

The append-only ledger reserves attempts before inference and caps this study
at 850. Actual use is **615**:

- 107 development protocol requests;
- 124 initial label-audit requests;
- 124 independent adjudication requests;
- 54 existing-adapter development requests;
- 175 matched final requests;
- six grounded drafts;
- 25 image requests.

Failed pre-inference environment/runtime gates are separately preserved; no model
request occurred at those gates. There were no automatic inference retries, new
model downloads, additional fine-tuning cycles or post-final tuning.

Peak sampled GPU use was 6,419 MiB, peak sampled temperature 77.51°C, and minimum
sampled free RAM 13,995,687,936 bytes. These are observed samples, not guarantees
for all workloads. Training memory at new sequence lengths was not demonstrated.

Preservation authenticates 274 old tracked files, 4,058 historical private files,
19 old remote heads and 17 old local heads. Four literature editions, 87 chunks,
80 omissions, original model outputs, old adapter, original storyboard/metrics,
five MCP schemas, screening rules and research rights remain unchanged. All
human review statuses remain pending. Benchmark stays NOT_ASSESSED and restricted
external AI transmission stays NOT_AUTHORIZED. Neither protected evaluation was
inspected, searched, executed or altered.

## Handoff and reproduction

Source-safe reports are in:

- `corpus/ministral_intelligence_recovery_audit.json`;
- `corpus/ministral_intelligence_recovery_release.json`;
- `corpus/ministral_intelligence_recovery_verification.json`.

The complete candidate questions, proposed targets, review disagreements,
immutable plans, images, inference responses and raw logs are private under
`.local_corpus/ministral_recovery/`. Original adapter/checkpoint locations remain
unchanged. No weights or raw source-bearing records are in Git.

Read-only checks:

```powershell
$env:PYTHONPATH='src;tests'
.venv/integration/Scripts/python.exe tests/audit_ministral_recovery.py replay
.venv/ministral-specialization/Scripts/python.exe tests/infer_ministral_recovery.py --check
```

For a later explicitly authorized evaluation, the independent owner can supply
gold-free requests with `id`, `question`, ordered explicit `panels`, scalar
`evidence` and host-computed eligible `candidates`:

```powershell
.venv/ministral-specialization/Scripts/python.exe tests/infer_ministral_recovery.py --request-file <private-input.json> --arm base
.venv/ministral-specialization/Scripts/python.exe tests/infer_ministral_recovery.py --request-file <same-private-input.json> --arm rejected
```

This interface returns genuine model intent, answer type and conditionally
requested perspective. It does not read gold, score, train, infer match IDs or
authorize evidence. It has a separate append-only 192-request namespace so future
calls do not mutate this completed study. Unknown fields, gold fields, nested
source arrays, invalid scopes, duplicate keys, nonfinite values and invented
output fields are rejected. Wrong decisions remain wrong, not host-corrected.

Hamzzah must retain original trusted football/literature authentication, dynamic
screening, possession binding, exact numerical verification and scientific
restrictions. The experimental `observed_structure` perspective needs an explicit
host mapping to observed-cohort evidence; it is not an existing MCP schema change.
Actual evidence and citations must be attached by that trusted host.

The frozen original NF4 configuration is the conservative fallback. Keep the
old adapter for paired independent measurement, not automatic adoption. The
original GGUF remains the locked development foundation and the unvalidated
visual fallback. There is no qualified production winner.

Before integration, a separately bounded study must calibrate automated label
review on known positive/negative controls, resolve contradictory reviewer
statuses, obtain a genuinely adequate experimental training set and reduce false
refusals. Visual and natural-language explanation quality need stronger evidence.
No additional experiment, protected evaluation, training, ReAct, MCP expansion
or website work is started by this delivery.
