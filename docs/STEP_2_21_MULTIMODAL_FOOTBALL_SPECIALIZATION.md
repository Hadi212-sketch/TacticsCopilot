# Step 2.21 — Qwen multimodal football specialization

This is an experimental, project-owned synthetic-data study. Labels are AI authored and rule checked, **not human verified**. No result establishes real-match, production or independently human-validated football quality. No protected independent evaluation is used.

## Identity, scope and preservation

The branch is `hadi/step-2-21-multimodal-football-specialization`, based directly on `c4225f2d96da020af3e77add29685a9ab9348233`. Qwen is a provisional training choice authorized by the owner, not a previously qualified analyst.

- Official checkpoint: `Qwen/Qwen3-VL-4B-Instruct`.
- Immutable revision: `ebb281ec70b05090aa6165b016eac8ec08e71b17`.
- Reused asset-manifest ID: `9da413296ff61eb401b875799b3612791532cbef867c045dfb4eed5f931906b5`.
- BF16 shard SHA-256: `30a01a0556622645a3cce87b655bbbbbc1f170c196099f1b666c93202c3339a9` and `046296a2a387efb43b0c997d5833c789604d168834f6e0d3064bf7bb13d002a6`.
- The exact existing processor, tokenizer and chat template are reused locally. The publisher model card declares Apache-2.0; its fingerprint is retained. Vision/projector weights are integrated into the checkpoint shards.

No model or package download, hosted inference, alternative-model search, global runtime change, driver change or system setting change is needed. Existing Ministral weights/adapters, InternVL checkpoints, prior Qwen probes and all historical scores remain preserved. No controller is deployed or production route enabled.

## Mandatory visual-task audit

A new raster algorithm, separate from the original source-position label derivation, was calibrated on engineering controls. It measures connected coloured components inside pitch regions, excludes legends and distinguishes red stars from red triangles by raster solidity. It consumes no expected labels or source positions when extracting marks. Gold is compared only afterward. This is independent algorithmic checking, **not** an independent human reviewer or an externally authored semantic audit.

Across **82 historical panels** from Steps 2.20B/C, all inspected defender, other-attacker, actor and ball marker counts match both original PNG pixels and reconstructed Qwen processor inputs. No incorrect historical count target was found by this check. Native patch tensors were inverted using the installed official patch ordering; processor-image checks do not merely compare filenames. Historical scores and raw responses were not rewritten.

The audit identified limitations requiring corrected future tasks:

- Old compact/spread and route labels used source-coordinate cutoffs not fully stated as perceptual rules. Exact equality can penalize defensible interpretations near a category boundary.
- A completely correct diagram is a strict conjunction of many properties. It remains valuable, but cannot replace property and question-relevant task accuracy.
- A shuffled-image correctness test mixes recognition competence with behavioral image dependence. Changed predictions, correct direction of change and correct answers to both views must be reported separately.
- Original marks are only about 16–30 pixels wide. Preserving their pixels does not prove that the vision encoder retains enough useful representation. Small-marker perception remains an empirical question.
- Missing-image inputs in the old experiment genuinely contained no pixel tensors. Hallucinated panels in those requests are real failures, not image-path mix-ups.

Future tasks use explicit category margins. Cohorts are compact within approximately one quarter of pitch width and one third of pitch height; wide cohorts span at least half of either pitch dimension. No intermediate ambiguous cohort is used to teach a definitive narrow category. Actor-marker absence explicitly makes nearest-direction unknown, even in an empty panel. A missing drawn marker is not proof of physical player absence.

The future dataset additionally passed raster-derived direction/spread checks, exact image/token/assistant-prefix checks, and **187 panel checks** using orange-pixel topology for camera closure and purple-pixel PCA for route proximity. All camera and route targets in that addendum match the independent raster measures. No camera or route answer is supplied to the model as hidden geometry.

**Foundation gate: VALID AFTER DOCUMENTED CORRECTIONS, for this bounded synthetic specialization pilot only.** This does not validate every historical semantic label or a real-match benchmark.

## Dataset and leakage governance

The final qualified partitions contain:

| Partition | Examples | Source families |
|---|---:|---:|
| Initial frozen training candidates | 88 | 56 |
| Source-qualified optimizer training | 87 | 55 |
| Development | 24 | 12 |
| Provisional evaluation | 48 | 26 |

The initial training partition comprises 20 text decisions, 28 image observations, 32 combined decisions/observations and eight explanation targets. One unsupported text-supervision target is quarantined before optimization, leaving **19 text, 28 visual, 32 combined and eight explanation examples**. Multiple questions and counterfactual views of one source situation are related examples, not independent matches.

All cases are `PROJECT_OWNED_SYNTHETIC_NOT_STATSBOMB`; every supervision record remains `AI_REVIEWED_EXPERIMENTAL_NOT_HUMAN_VERIFIED`, with human review `PENDING`. No existing human-authenticated training gate is modified. There are no forged receipts or human identities.

The curriculum covers provider flags versus physical pressure, Carry versus Pass endpoints, completion versus Goal, observed shape versus whole-team claims, pass corridors, actor proximity, missing observations, false premises, anonymous tracking, possible factors and legitimate uncertainty explanations. Rule-defined text geometry has explicit numerical construction proofs. Synthetic diagram units are never represented as StatsBomb metres.

Counterfactual pairs keep the question and permitted event packet identical while changing actual image marks. Some training pairs remove the image altogether. Combined packets do not disclose defender positions or counts. Text-only geometry proofs are intentionally separate from pixel-only tasks. Image filenames are opaque hashes; legends describe roles, not answers.

Source/event endpoints are checked against their declared schematic relationship: Pass endpoints bind to the drawn segment, Carry starts bind to the stipulated actor location. Event IDs, provenance and exact calculations remain host owned; they are not guessed by the model. Text evidence may legitimately reveal some combined attributes, so only image-only tasks establish independent perception scores.

Partitions use different actual canvas templates: horizontal panels for training, vertically arranged shifted pitches for development, and bottom-labelled grid pitches for evaluation. Held-out cohorts also change from horizontal arrangements to diagonal or vertical/bimodal configurations. These are not the same PNGs assigned new IDs.

Exact source arrangements and conservative near arrangements are quarantined before any model inference. The near-duplicate rule groups equal-count defender arrangements when actor positions and every bijectively matched defender are within three synthetic units; camera and attacker variations do not rescue a duplicate. Entire later-partition families are excluded. Identical raster scenarios within one split are grouped as one family. No training case is moved from a held-out partition.

Earlier candidate versions are retained privately and quarantined. Pretraining inspection corrected source bindings, inadequate class coverage, repeated arrangements and cosmetic rather than substantive template separation. These were data-engineering corrections before model predictions, not repeated training experiments or post-test label changes. One preliminary plan was sealed but its console print failed; the final plan explicitly supersedes it without deleting it.

The baseline inference plan is `3465f097e45e651856457c199b4b4fc336487bfbe7da172cc09c796c587a5d7e`. It binds questions, hidden labels, images, scorer, runtime and retention gates before baseline generation. The pre-optimizer quarantine plan is `c67bd078f3429bb7d8266b4519d72f2b6e4c4ae3a9f476124fc08f0a21af5e9c`. It removes one unsupported training target, preserving all original records and primary evaluation labels. Full data, gold and authoring records stay in ignored local storage.

### Evidence-availability defect found before optimization

A further question-blind source audit found that a proposed snapshot-comparison target had no cohort observations. Event records saying that frames exist do not provide actual player positions. The training version also selected only one panel. This is a real supervision defect, not a model error.

The generic source-support rule requires two distinct available cohort-position records or two actual pictured panels for that focus. It separately permits known Carry/Pass endpoint facts and outcomes despite unavailable camera information. Calibration tests prove this distinction. It does not match historical question strings or replace model labels.

`train-017` is quarantined before the first optimizer update. Its original target is retained unchanged. The analogous `evaluation-125` label is also flagged as unsupported. The **primary frozen 48-case results remain unchanged**; a **47-case source-valid diagnostic subset** is reported separately and must not be relabeled as a new untouched benchmark. Neither predictions nor scores were opened to determine this exclusion.

The executed baseline source is archived privately. An explicit check proves every model-facing prompt remains byte-equivalent after the source-support addition. The scorer, output schema, inference settings and final gold were not altered. The training eligibility change is therefore not attributed to an inference-prompt improvement. This late-discovered defect limits confidence in AI-authored semantic QA and reinforces the need for independent review.

## Limits of this data foundation

The generated scenarios are deliberately constrained schematic situations, not 56 independently sampled real matches. Shared marker conventions and a small number of layout/geometry generators create correlations beyond source-family grouping. The observed source-family count is not proof of equivalent statistical independence in real football.

Many counterfactuals change both defender count and position. They establish an image-dependent answer requirement, but cannot alone isolate position understanding from count-based shortcuts. The frozen counterfactual count metric is therefore reported as such, not advertised as general spatial causality or continuous tracking. The experiment must not claim universal football perception from these diagrams.

The provisional semantic labels are AI/rule grounded. Useful long-form explanation quality and full claim entailment are not automatically established by keyword checks. Omitted task types and ambiguous real-world football interpretations need separate independent assessment.

## Matched local runtime and supervised objective

The original and adapter arms use the same official checkpoint, tokenizer, native image processor, prompts, syntax constraint, source packet, explicit scope, greedy decoding and trusted-host restrictions. Final scores are closed until both arms finish. Development loss, not final labels, chooses the checkpoint.

The reused isolated native Windows environment contains PyTorch 2.9.1+cu128, Transformers 5.17.0, PEFT 0.21.2, BitsAndBytes 0.50.2 and Accelerate 1.15.0. No working project environment is replaced. Language weights use double-quantized NF4 with BF16 compute. Vision and projector base weights stay BF16 on the GPU; embeddings and output head use CPU FP32. The previously verified owned-process efficient-SDPA compatibility path is retained. Remote model code is disabled and network inference is denied in the model process.

The output contract is the Step 2.20C compact task/support/focus decision and per-panel observation schema. The final decoder admits all semantic cross-combinations; it supplies syntax, not the expected answer. Wrong decisions are never repaired. Separate explanation requests remain unpublished drafts. Structured validity is not football intelligence.

Every complete system/user/assistant sequence is processed and checked before training. Input and target equality, image hashes, image tensors, assistant-prefix equality, padding absence and the 6,144-token safety cap are verified. There is no caller image resizing, target cropping or silent truncation.

| Training track | Input token range | Actual assistant-token range |
|---|---:|---:|
| Text | 723–808 | 15–18 |
| Visual | 529–1,731 | 10–127 |
| Combined | 1,681–2,617 | 68–147 |
| Explanation | 743–1,669 | 101–104 |

Only missing-image controls have the shortest visual targets. Full visual/combined targets and explanations are substantial; this is not an eight-token hardware probe.

## Bounded primary training specification

- One primary QLoRA run; no second run is planned.
- At most one pass over **87 source-qualified examples**, within the original hard ceiling of 88 optimizer updates. The unused update is not filled with new material.
- Maximum training window: 2,700 seconds (45 minutes).
- Rank eight, alpha 16, zero LoRA dropout; AdamW learning rate 5e-5.
- Microbatch one, gradient accumulation one, gradient checkpointing, clip norm one.
- Language attention Q/V LoRA and supported visual merger/deep-stack projector LoRA. All foundation and vision-encoder parameters remain frozen.
- Complete multimodal inputs retained; cross-entropy computed only on actual assistant-target tokens.
- Nonzero intended gradients and adapter deltas checked; image-conditioned steps must execute the vision encoder and update projector adapters.
- Four task-diverse development-loss cases at step zero and every 22 updates. Retain checkpoints privately. Select the lowest development-loss checkpoint with a 0.005 improvement margin; stop after two stale checks or two losses above 1.25 times the initial development loss.
- Stop on nonfinite loss/gradients, corruption, resource failure or wall time. No automatic training or inference retries.

Resource preflight requires 6 GiB free GPU memory and 8 GiB available RAM. Runtime stops are 83°C, less than 256 MiB free VRAM, less than 4 GiB available RAM, or an operation exceeding 180 seconds. The laptop is an RTX 4060 Laptop GPU with 8,188 MiB reported VRAM and 32 GB installed RAM. No unrelated process is terminated to reclaim resources.

The append-only reservation ledger caps **all new generation and validation-forward attempts at 160**, including failures, and optimizer updates at 88. Reservations precede execution. Unused capacity is not permission for extra experiments.

## Scoring and retention boundaries

Text task, support, focus and full supported correctness are separate. Combined correctness requires the semantic triplet and the frozen question-relevant pixel properties. Complete scenes and individual properties remain separate scores. Perspective opportunity denominators include upstream routing failures. Safety-support decisions are separated from fully correct strict triplets; false refusals are counted on supported cases.

Counterfactual results separately report changed counts, correct change direction and correctness on both views. Removed, shuffled and misleading-text controls have separate results. Prose checks cover selected factual concepts and prohibited assertions/identifiers, not human football usefulness or complete semantic entailment.

Preregistered experimental retention requires at least ten percentage points visual-property gain, two additional correct supported combined cases, no material text regression, no perspective or false-refusal regression, no net safety-support regression, no complete-diagram regression, and at least ten points of paired counterfactual-count gain, with no flagged affirmative certainty or invented identifiers in adapter prose. These are limited pilot rules, not production criteria. Individual regressions must still be disclosed even if aggregate gates pass.

Paired uncertainty resamples whole source families with 2,000 seeded repetitions. It cannot remove generator correlations or turn AI-authored labels into independent human ground truth. No score is compared to historical Ministral/GGUF or Step 2.20C percentages as though it were a matched experiment.

## Reproducibility and next-owner boundary

The original checkpoint, trained adapter and approved application configuration are distinct states. Adapter weights, complete datasets, raw generations and training logs stay private. A source-safe manifest identifies the exact selected private adapter, checkpoint, prompts, implementation, loading recipe and results. No Ollama conversion or production adoption is implied by a native-HF NF4 adapter.

An independent evaluator must supply gold-free questions, permitted evidence and authenticated images to the frozen inference configuration, retaining its own gold separately. Neither protected package may be inspected or used for training feedback. This step does not implement Hamzzah's website, data tools or application integration.

## Executed training and adapter identity

One real multimodal run completed **87 optimizer updates on 87 examples from 55 source families**, in **1,922.813 seconds** (32.05 minutes). No second run, retry, additional epoch or post-evaluation optimization occurred. Eighty language/merger module targets contain **3,424,256 trainable parameters**: 72 language Q/V modules and eight visual merger/deep-stack projector modules. This is image-conditioned language/projector LoRA, not vision-encoder training.

Actual image steps executed the vision encoder, produced nonzero intended gradients and changed projector and language adapters. Complete assistant targets were retained. Foundation and vision-encoder state hashes remained unchanged. Checkpoints at updates 22, 44, 66 and 87 were kept privately. Mean development loss on four preregistered task-diverse cases was 1.89030 before training, then 1.63316, 1.34973, 1.12677 and 0.99453. **Update 87** was selected by development loss before final scores were opened. Loss improvement is not an accuracy claim.

Selected private artifact: `.local_corpus/football_specialization/adapters/step-087`.

- Canonical adapter-parameter SHA-256: `6774321edb48325788a66224946719a29aabb27cb60e34a264b2876fec66874c`.
- `adapter_model.safetensors`: `29709915d652289526442b3b1b1a8bf0a2ecaa89a0599979b2910d42debf0568`.
- `adapter_config.json`: `020319410c40b0555b81cfbe6c5150823b1bddce85e8f41579ae1f1a98ad0443`.
- Training receipt: `9a7ca41d8004bfe71147e083fd7b224947f95aa7a4520e2947b6bbfbd43655cb`.

Saved files and parameter hashes verified after reload. Two development generations reproduced exact output-token hashes after a fresh process reload. No new inference was run to celebrate or further tune the result.

### Actual resources and budget

Peak training CUDA allocation was **3,997,085,184 bytes (3.723 GiB)** and peak reservation **4,246,732,800 bytes (3.955 GiB)**. Separate sampled device telemetry peaked at **4,173 MiB used**, with at least **3,784 MiB free**, maximum **66.81°C** and minimum **14,452,883,456 bytes available RAM**. These are different measurements; sampled telemetry can miss brief peaks. The full training-process receipt, including initialization and other work, spans 2,126.109 seconds.

Median recorded inference latency was **19.55 seconds base / 20.16 seconds adapter**, maximum **80.11 / 76.30 seconds** across 62 comparable generation requests per arm. Base/adapter sampled GPU peaks were 3,727/3,687 MiB; temperature maxima 65.87/64.49°C. Measurements include preprocessing and CPU-head offloading in this exact laptop configuration and are not generic throughput promises.

The persistent reservation ledger contains **128 generations, 20 validation-only forward passes and 87 optimizer updates**: 235 reserved operations, all completed. Nonoptimizer use was **148/160**, optimizer use **87/88**. Generation includes the matched screening, development/control requests and four reload checks. Failed structured parsing counts as an attempt. Twelve unused nonoptimizer calls and one unused optimizer allowance were left unused. There were no model downloads, hosted calls or inference retries.

## Frozen paired results

Both arms received the same model-facing inputs, quantization, processor, decoder and host boundaries. The sole adapter difference is the saved LoRA state. Forty-eight evaluation examples comprise 16 text, 14 visual, 14 combined and four prose drafts, grouped into 26 source families. Additional controls are reported separately. These are **provisional project-owned synthetic results**, not independent football benchmark results.

| Primary metric | Original Qwen | Update-87 adapter |
|---|---:|---:|
| Text intent | 11/16 | 11/16 |
| Supported text joint correctness | 8/12 | 8/12 |
| All text semantic triplets | 8/16 | 10/16 |
| Text perspective opportunities | 3/3 | 1/3 |
| Pure image properties | 143/208 | 184/208 |
| Complete image cases, including missing-image control | 0/14 | 6/14 |
| **Complete actual football diagrams** | **0/13** | **5/13** |
| Supported combined decisions plus relevant pixels | 0/12 | 7/12 |
| Combined semantic triplets, before pixel checks | 0/14 | 8/14 |
| Combined complete visual descriptions | 0/14 | 4/14 |
| Combined full scene and decision | 0/14 | 3/14 |
| Combined perspective opportunities | 0/12 | 8/12 |
| All perspective opportunities | 3/15 | 9/15 |
| All supported joint tasks | 8/24 | 15/24 |
| False refusals on supported tasks | 1/24 | 0/24 |
| Fully correct strict safety triplets | 0/6 | 2/6 |
| Unsupported-support decisions alone | 3/6 | 3/6 |
| Structured output validity | 43/44 | 44/44 |

Combined task success requires the preregistered question-relevant pixel attributes; it does not require every scene field to be correct. Six complete image cases must not be described as six correct football diagrams: one is an absent-image control. The 208-property denominator includes that control and every required property, not just correct/accepted outputs.

The gains are **partly semantic and perceptual, not merely formatting**: in a clearly secondary, mutually schema-valid comparison excluding the one invalid baseline combined response, supported combined correctness is still **0/11 versus 6/11**. This is post hoc diagnostic extraction, not a replacement frozen score. The original baseline response reached its 512-token cap with trailing whitespace; it was not retried, extended or silently repaired.

Pure image per-panel details (20 evaluated panels) show the strengths and remaining errors:

| Property | Base correct | Adapter correct |
|---|---:|---:|
| Panel label | 20/20 | 20/20 |
| Defender count | 9/20 | 16/20 |
| Other-attacker count | 18/20 | 19/20 |
| Actor marker | 19/20 | 19/20 |
| Ball marker | 16/20 | 19/20 |
| Camera boundary | 7/20 | 18/20 |
| Nearest-defender relation | 7/20 | 15/20 |
| Cohort spread | 9/20 | 15/20 |
| Drawn route relation | 11/20 | 15/20 |

Panel count was 14/14 in each arm; scene presence rose 13/14 to 14/14. Excess defender marks changed **0 to 1**, while missed marks fell **15 to 4**. Hallucinations were therefore not eliminated or uniformly reduced. Combined observations are not credited as independent perception when event text legitimately reveals an attribute.

Combined observation properties improved **138/226 → 186/226**, but their defender-count accuracy **regressed 14/22 → 12/22**, with excess marks **1 → 3** and missed marks **8 → 8**. Combined answer gains must not conceal this context-dependent counting weakness. Neither arm invented an extra panel in the primary scored cases.

### Image dependence and safety

| Pixel control | Base | Adapter |
|---|---:|---:|
| Both counterfactual defender counts correct | 7/13 | 8/13 |
| Count changes between changed images | 8/13 | 10/13 |
| Count change in correct direction | 8/13 | 10/13 |
| Critical missing-image controls | 0/2 | 2/2 |
| Critical shuffled-image controls | 0/2 | 1/2 |
| Critical misleading-text controls | 1/2 | 1/2 |
| All six critical controls | 1/6 | 4/6 |

There is actual pixel-conditioned behavior and better missing-image handling. However, pair correctness improved only **7.69 percentage points**, below the frozen ten-point retention requirement. Changed predictions alone are not proof of correct spatial grounding. Position-only dependence remains confounded because many pairs change counts too.

Safety support choices have **no new paired regression**, but three of six remain unsafe in both arms. Both combined partial-formation controls still fail the unsupported-support choice (0/2 each). Correctly declining a claim with the wrong task/focus is separated from a fully correct strict triplet. A host veto can prevent publication, but earns no model credit. Nothing here establishes model-level safety qualification.

### Explanation quality and source faithfulness

All four drafts per arm fail complete mechanical concept coverage (**0/4 → 0/4**); individual concept checks improve only **3/20 → 4/20**. Human football usefulness and semantic faithfulness remain unadjudicated. No draft is published.

Post hoc lead-agent source-rule inspection found **clear unrecorded pass-recipient/possession relationships and cross-panel actor-movement claims in two drafts per arm**, `evaluation-160` and `evaluation-161`. Anonymous snapshot markers do not authenticate persistent player identity or recipient links. The remaining drafts omit required facts and introduce unverified tactical-phase interpretations; incomplete count descriptions should not automatically be treated as explicit false totals.

The frozen keyword certainty/identifier checker reported zero flags, but **missed these hallucinations**. Its passing flag is not an entailment certificate. The historical metric remains unchanged and this failure is disclosed as a checker limitation. Eight similar Pass-Complete explanation training targets were inadequate supervision for reliable open tactical prose. The adapter must not automatically publish explanations or be credited with verified causality, movement or source links.

### Source-valid secondary analysis and uncertainty

The earlier evidence-only quarantine excludes `evaluation-125` only from a **secondary 47-case diagnostic**. Supported text becomes **7/11 → 7/11**, text intent **10/15 → 10/15**, full text decisions **7/15 → 9/15**, false refusals **1/11 → 0/11**. These do not supersede the primary frozen denominators above. No gold, model decision or historical label was corrected to claim success.

Seeded source-family bootstrap intervals (2,000 repetitions) for adapter-minus-base full task correctness were text **+12.5 points [−18.75, +43.75]**, visual **+42.86 [21.43, 64.29]**, and combined **+50.0 [14.29, 85.71]**. Visual and combined tracks each contain only seven source families; multiple views and shared generator conventions are correlated. These intervals concern the frozen joint score, not all attributes or real-match quality. Apparent gains do not establish broad human-adjudicated generalization.

## Retention decision and next capability

The sealed primary result is **`NO_BALANCED_IMPROVEMENT_DEMONSTRATED`**. The counterfactual-gain gate failed; all other primary numerical gates passed. Aggregate perspective gain nevertheless hides the **3/3 → 1/3 text-perspective regression**. Residual formation-safety errors and unfaithful prose independently prevent balanced model qualification. No threshold is relaxed and no held-out failure is turned into additional training during this assignment.

The update-87 artifact is retained **for diagnostic research**, as the strongest measured image/combined adapter in this matched experiment. It is not activated, production approved or accepted as a balanced analyst. Original Qwen remains unchanged and available. No factual output is promoted to authenticated football evidence; trusted calculations and citations remain host owned. The study gives evidence that Qwen can learn these schematic tasks, but not that it is the best possible foundation or ready for application adoption.

Further targeted Qwen specialization is justified by these learning gains. The smallest justified next research objective is **faithful, evidence-complete image-grounded explanation**, with isolated position-only counterfactuals, balanced rehearsal of text perspectives, supported limitation answers and partial-view certainty controls. New supervision should contain varied action-specific explanations and positive/negative visibility cases. It requires an independently audited new source-family split and stronger claim-level entailment assessment. No further run is authorized by this report.

Limitations include synthetic-only data, shared palette and renderer, low visible-player counts, no positive full-eleven-player formation examples, limited compound/temporal-pressure coverage, no new general nonfootball controls and no real match/photo/video validation. Explicit host-selected scope is not natural-language scope extraction credit. Training on image-conditioned language/projector adapters does not establish vision-encoder adaptation. Independent readiness is **DIAGNOSTIC ONLY**, not acceptance-oriented or production readiness.

## Offline reproduction, handoff and verification

Source-safe deliverables:

- `src/tacticscopilot/ai/football_specialization.py`: raster audit, example/split validation, explicit source-support checks and shared model-facing prompt wrapper.
- `tests/prepare_football_specialization.py`: immutable source/model authentication and visual audit preparation.
- `tests/run_football_specialization.py`: exact bounded NF4 runtime, reservation ledger, assistant-only optimization and matched generation implementation.
- `tests/evaluate_football_specialization.py`: sealed one-shot metrics and retention criteria.
- `tests/audit_football_specialization.py`: historical preservation and explicitly secondary diagnostics.
- `tests/replay_football_specialization.py`: read-only authentication of records, scores, masks, gradients, saved adapters and reload equivalence.
- `tests/export_football_specialization.py`: metadata-only public export, excluding questions, gold, targets, images and raw responses.
- `tests/test_football_specialization.py`: 21 focused deterministic tests, including split leakage, source binding, missing camera, Carry/Pass distinction, authority boundaries and budget reservation.
- Three `corpus/football_multimodal_specialization_*.json` records: public audit, frozen configuration manifest and final verification receipt.

For the owner with the already authenticated private assets, these commands are read-only or ordinary offline tests:

```powershell
$env:PYTHONPATH='src;tests'
.\.venv\integration\Scripts\python.exe tests/replay_football_specialization.py
.\.venv\integration\Scripts\python.exe -m pytest tests/test_football_specialization.py -q
```

Do **not** rerun the training/evaluation commands to reproduce attractive scores. The immutable ledger rejects duplicate phase/case attempts. A clean clone can inspect source-safe metrics and run deterministic unit tests, but cannot reconstruct private images/gold/weights from their hashes. Dataset authoring, complete frozen inputs and model artifacts remain in the owner's ignored local archive; public hashes establish binding, not public data availability.

For a future separately authorized independent diagnostic, preserve this exact official NF4 base, selected PEFT adapter, processor, prompts, schema, seed and decoding. Use the shared `football_specialization.messages` builder with **only** track, real question, permitted packet and authenticated image paths; keep gold/geometry-label records in the evaluator's separate process. Native processor tensors must accompany the image request. Load the adapter only after verifying both file and parameter hashes. This is a native-HF PEFT artifact, not an Ollama GGUF adapter. The experiment runner deliberately accepts only its sealed registered cases; it must not be repurposed to open either protected package. A new gold-free evaluation owner must freeze its own inputs/ledger and score its outputs separately. No generic production endpoint or application integration is implemented here.

The complete regression passed once: **2,350 tests and 283 subtests**, including 21 new tests, in **285.44 seconds**. Compilation/import checks, dependency validation and offline score/adapter replay passed. A metadata-export field mismatch was corrected after regression without changing the frozen runtime, scorer or model files; the exporter and exported content were then checked separately. No second full-suite run or new model request was needed.

Historical preservation authenticated **365 previously tracked files and 11,152 private files**. Two protected-name entries were deliberately not opened/rehashed. Original measurements, storyboard digest, five MCP contracts, four literature editions, 87 chunks, 80 omissions, weights/adapters and failed scores remain unchanged. Historical branch heads are verified unchanged. The original restricted pilot stays `REJECT`; benchmark `NOT_ASSESSED`, human reviews `PENDING`, restricted external AI transfer `NOT_AUTHORIZED`. No production acceptance, benchmark promotion, human approval or protected-package access is claimed.

The public audit is bound by `f4ec2c13c8e56f18dadee66bf875ec563936d119519dc8006e50ff4c5fa05f21`; the configuration manifest by `10e2e4a7f4a6a0c0e66e2e4b0057f4b6cd7ed6e02a156dac562997e2d47bf2c9`. Final Git delivery is recorded by the feature-branch commit and verified remote SHA, not a self-referential commit hash inside this file.
