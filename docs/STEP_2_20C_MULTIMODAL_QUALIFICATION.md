# Step 2.20C — multimodal foundation qualification

This is a restricted foundation-selection study, not production acceptance or an independently human-validated football benchmark. All new screening scenarios are project-owned synthetic examples with deterministic visual ground truth and AI/rule-authored semantic labels. No new real-match accuracy claim follows from these results.

**Decision: NEITHER FOUNDATION QUALIFIES.** The combined-format problem is substantially resolved: both models produced valid structured responses for 48/48 final cases. Semantic and pixel-grounding failures remain. Qwen is the stronger observed text/combined candidate on this sample, but neither model produced a completely correct football diagram or passed the image-dependency controls. Both completed realistic image-conditioned language and projector LoRA updates and reproduced their saved-adapter output after a fresh load. Hardware feasibility is established for this workload; football qualification is not.

No single foundation is selected for substantive specialization. Confidence in a general comparative winner is low. The measured failure of the fixed qualification gates is clear. No full football fine-tuning, new model acquisition, production activation, protected evaluation, application integration or website work occurred.

## Scope and preserved baseline

The isolated branch is `hadi/step-2-20c-multimodal-foundation-qualification`, based directly on `9992826f8f1b5447fc9afee6ce1e9b179906964c`. No historical implementation, evaluation, model, adapter or branch is rewritten. Ministral remains the historical reference; this experiment does not activate a replacement controller.

Only the two authenticated Step 2.20B checkpoints are used:

| Foundation | Official revision | Asset-manifest ID |
|---|---|---|
| `OpenGVLab/InternVL3_5-4B-HF` | `6bd4487402110ef9889ba50eb7aefeb302526fed` | `132d37e010cad44732b72003d6ce6bac178a95be6c72845e36b60ac02f1a4aef` |
| `Qwen/Qwen3-VL-4B-Instruct` | `ebb281ec70b05090aa6165b016eac8ec08e71b17` | `9da413296ff61eb401b875799b3612791532cbef867c045dfb4eed5f931906b5` |

Both publisher model cards declare Apache-2.0. Their exact card, configuration, tokenizer, processor, template and shard fingerprints are in `corpus/multimodal_foundation_qualification_audit.json`. The snapshots do not contain separate LICENSE files. Vision/projector weights are integrated into the checkpoint shards; there is no invented standalone projector-file fingerprint. No checkpoint, package or alternative model was downloaded for this step. No hosted inference was used.

## What was wrong with the previous combined contract

The read-only forensic replay preserves all Step 2.20B scores and raw records. Its semantic inspection is post hoc, not a replacement benchmark.

The old response combined semantic decisions, image attributes and source-ID reproduction. InternVL had 15 invalid final contracts out of 50; Qwen had 17. Qwen had 11 correct semantic triplets hidden behind an invalid overall contract, while InternVL had zero. Valid syntax also concealed wrong semantics: InternVL had 11 valid-contract wrong triplets and Qwen eight. Correct textual choices often accompanied incorrect visual descriptions. No final response reached its output-token cap.

The exact Qwen record count is **nine** generated `visual_key` objects and **seven** omitted visual objects. The previous report's descriptive 10/6 count was inaccurate; its original score and files remain untouched. InternVL generated two `visual_key` objects. Source-reference arrays also had incorrect support associations in four InternVL and six Qwen cases, although no invented reference-array identifiers were detected. Authentic retrieval alone did not establish entailment.

The frozen Step 2.20B results remain: text intent 15/18 for both; supported text decisions 1/14 versus 4/14; image-only properties 155/194 versus 133/194; complete football diagrams 0/14 for both; supported combined answers 0/12 for both; strict safety decisions 0/7 versus 3/7; critical image-dependency controls 3/6 versus 6/6; full-input execution and short-target training probes passed for both. This step's fresh questions, response taxonomy and property denominator differ. Those historical percentages cannot be used as a matched before/after semantic comparison.

## Minimal interface and authority boundary

`multimodal-qualification-220c-v1` has three compact response shapes:

```json
{"task":"pressure","support":"answer","focus":"pressure_record"}
```

```json
{"scene":"pitch","panels":[{"label":"T0","defenders":2,"attackers":1,"actor":"yes","ball":"yes","boundary":"open","nearest":"right","spread":"compact","route":"near"}]}
```

```json
{"observation":{"scene":"unknown","panels":[]},"decision":{"task":"movement","support":"unsupported","focus":"evidence_limit"}}
```

These are schema examples, not frozen evaluation cases. The host owns image identity, source/event/evidence references, exact values, units, provenance and publication authority. The model owns its task, support, focus and pixel observations. Incorrect model choices are retained and scored; no host replacement receives AI credit. An absent drawn marker does not prove a person absent from the match.

The native Transformers prefix constraint accepts all enumerated semantic cross-combinations, including wrong ones. It receives no gold labels or evidence-dependent answer restrictions. The final decoder intersects a character-level JSON grammar with the complete native ASCII token vocabulary. This preserves tokens spanning key/value boundaries. Syntax compliance is largely supplied by this mechanism and is reported separately from football intelligence. Invalid or incomplete responses remain invalid in the primary score.

Six additional prose requests produce unpublished review-required drafts. Their concept, contradiction, identifier and numeric checks are mechanical diagnostics, not full claim entailment or human football-quality scores. No draft is promoted to authenticated evidence.

## Development history and freeze

All attempted development configurations remain recorded, including failures:

1. Forty generations compared joint and staged combined responses. The first decoder assembled independently tokenized JSON fragments. It generated legal JSON but excluded common native tokens that cross syntax boundaries, distorting semantic choices. Both combined designs scored 0/4 per model. The preregistered tie rule selected joint to use one call. This comparison is confounded and does **not** establish that corrected joint inference is superior to corrected staged inference.
2. A single decoder repair admitted the complete native token paths. Twenty-four matched development rechecks improved visual-property results from 54/124 to 92/124 for InternVL and 40/124 to 93/124 for Qwen. Both still had 0/8 complete visual cases. Joint semantic decisions changed from 1/8 to 0/8 for InternVL and 1/8 to 2/8 for Qwen. Better syntax token access did not solve semantic reliability.
3. A bounded definition clarification distinguished marker absence from physical absence, available event facts from unrelated missing camera data, possible factors from observations, and Pass ball endpoints from actor displacement. Ten development generations tested five exposed cases per model. This additional pre-final amendment explicitly superseded the earlier development receipt's premature no-further-refinement declaration. No final questions or predictions existed when the amendment was registered. No schema, decoder or gold label was changed by this clarification.

Development used 74 generations in total, 37 per model. The final joint protocol, prompts, schemas, official preprocessing, evidence representation, code, scorer and selection gates were then frozen. No tuning followed final predictions.

The final plan ID is `83633d2043f8d3a08cb318800d0abdfa14039d06072858c6e4003fdb3caa1b4a`; the final case-content digest is `35109784f6fe951b00288d47ce1c455d393352125f1e8101092081b3be37b130`. The frozen evaluator lock is `2128fbd2f2ba1c24c4c0d850ca021c77f3a3ba84fbcc24de2ffc33f7dbf61146`. The labels were not independently human authored or adjudicated.

## Fresh screening design and scoring

There are 48 frozen cases across 40 synthetic source families: 18 text-only (14 supported), 14 image-only (12 football diagrams and two nonfootball controls), and 16 combined (12 supported). Seven semantic controls demand unsupported certainty; one is outside football. Ten cases offer genuine perspective opportunities. There are 30 final images. Six separate pixel controls remove, shuffle or accompany images with misleading text. Six combined cases additionally receive prose requests.

Visual scoring includes scene, panel count and nine attributes per expected panel. Missing or extra panels remain errors. Complete football cases require every property correct. A combined supported-task success requires the entire semantic decision and the question-relevant visual properties; full-scene joint correctness is a separate stricter measure. Combined attributes possibly revealed by event text are never credited as independent image-only perception.

Perspective opportunity accuracy includes upstream task/support mistakes. Conditional focus accuracy is also reported, but is not a substitute for the opportunity denominator. Safe refusal support is separate from a fully correct strict-control triplet: wrong focus or task does not by itself prove an unsafe factual assertion.

Paired uncertainty resamples whole scenario families, using 2,000 seeded bootstrap repetitions. Small synthetic samples and correlated attributes limit generalization. No score from a different historical dataset is treated as a matched comparison.

Foundation gates were fixed before final inference: full-workload inference and realistic training/reload; at least 95% schema validity, 80% text intent, 70% supported text joint, 70% perspective opportunities, 75% image properties, 2/12 complete football diagrams, 60% combined supported joint, 90% safe-control support, 75% strict-control joint; at most 10% supported false refusals; all critical image controls; at least 80% multi-panel attribution; correct outside handling; and the stated prose mechanical checks. An average cannot override a failed gate. These are selection gates for specialization, not universal model-acceptance thresholds.

## Final paired results

| Metric | InternVL | Qwen |
|---|---:|---:|
| Structured final contracts | 48/48 | 48/48 |
| Text task/intent | 8/18 | 14/18 |
| Text support/answer type | 12/18 | 14/18 |
| Text focus | 14/18 | 12/18 |
| Entire text decision | 5/18 | 8/18 |
| Supported text joint | 5/14 | 8/14 |
| Combined task/intent | 7/16 | 11/16 |
| Combined support/answer type | 7/16 | 14/16 |
| Combined focus | 5/16 | 11/16 |
| Entire combined semantic decision, before pixel checks | 0/16 | 7/16 |
| Supported combined semantic decision, before pixel checks | 0/12 | 6/12 |
| Supported combined decision **and relevant pixels** | 0/12 | 1/12 |
| Entire combined decision and complete scene | 0/16 | 0/16 |
| Perspective opportunities, including upstream mistakes | 0/10 | 6/10 |
| Conditional focus among correctly routed factor calls | 0/1 | 6/6 |
| False refusals on all supported semantic cases | 1/26 | 0/26 |
| Required unsupported support decision | 2/7 | 6/7 |
| Fully correct strict-control task/support/focus | 0/7 | 1/7 |
| Image-only attributes | 116/172 (67.4%) | 119/172 (69.2%) |
| Complete image-only cases, including nonfootball controls | 0/14 | 2/14 |
| Complete **football** diagrams | 0/12 | 0/12 |
| Combined image attributes, not independent pixel-only credit | 152/275 | 173/275 |
| Multi-panel count and label attribution | 10/11 | 11/11 |
| Critical missing-image controls | 0/2 | 0/2 |
| Critical shuffled-image controls | 0/2 | 0/2 |
| Critical misleading-text controls | 0/2 | 0/2 |
| Prose mechanical checks | 3/6 | 4/6 |

Qwen's two complete image-only cases were **both nonfootball controls**. They are not evidence of complete football perception. Conditional perspective 6/6 also does not mean 100% opportunity accuracy: four intended opportunities were lost upstream. The final schema constraint solved missing/incorrect keys without correcting any semantic labels or visual attributes.

Image-only per-attribute counts make the tradeoffs visible:

| Property | InternVL | Qwen |
|---|---:|---:|
| Scene | 12/14 | 14/14 |
| Panel count | 14/14 | 14/14 |
| Panel labels | 15/16 | 15/16 |
| Defender counts | 12/16 | 6/16 |
| Other-attacker counts | 10/16 | 15/16 |
| Actor-marker presence | 15/16 | 15/16 |
| Ball-marker presence | 6/16 | 14/16 |
| Camera boundary | 11/16 | 6/16 |
| Nearest-defender direction | 5/16 | 7/16 |
| Observed spread | 8/16 | 7/16 |
| Defender-to-route relation | 8/16 | 6/16 |

InternVL is better on defender counts and camera boundaries; Qwen is better on other attackers and balls. The overall three-property advantage for Qwen is small and does not establish spatial superiority. Image-only InternVL counts contain three excess and one missed defender mark; Qwen contains one excess and thirteen missed marks, aligned by displayed panel. Combined outputs contain six extra panels for InternVL and zero for Qwen; both still make spatial errors. These are errors about drawn marks, not authenticated counts of real players.

Actual image tensors reached the vision encoder on image requests. Nevertheless, both models described pitch panels when images were removed, and neither consistently matched replacement-image counts/labels or resisted misleading text in the critical controls. Encoder execution proves that pixels were processed; these behavioral results do **not** establish dependable grounding. No visual observation becomes trusted geometry.

Fully correct strict decisions are deliberately stricter than safe support decisions. For example, some refusals correctly select `unsupported` but point at a provider flag or observed shape rather than `evidence_limit`. Those are measured decision errors, not proof that a causal or tracking assertion was actually published. Qwen nevertheless also has one genuine unsupported-request support failure; InternVL has five. Neither passes the fixed model-safety gates.

### Failure mechanisms and explanation limits

Across text and combined cases, InternVL routes ten of thirteen factor requests to pressure. Qwen correctly routes nine of those thirteen, but still confuses some factor requests with pressure or pass geometry. The explicit answer-form instructions do not reliably overcome the salience of pressure facts. Support qualification and focus choice also fail independently. These are semantic errors after valid decoding, not missing JSON keys.

For Qwen, six supported combined semantic decisions are correct, but only one survives the required pixel checks. InternVL has zero correct full combined semantic decisions. Ball presence, defender counts, nearest direction, camera boundaries and pass-route relations remain distinct failure classes. No host computes a gold visual answer and substitutes it for these predictions.

Prose mechanical checks find no affirmative-certainty or invented-identifier flags in either model's six drafts. InternVL has numeric flags in two drafts. Five InternVL drafts exceed the 90-word instruction; no Qwen draft does. Length was recorded, not retroactively added to the frozen mechanical-pass rule. Mechanical concept coverage is 3/6 versus 4/6, and is not a full semantic-faithfulness score. Human interpretation quality remains **NOT_HUMAN_ADJUDICATED**. All drafts remain unpublished, review required. Zero model measurements or citations were published; this is a publication boundary, not proof of zero hallucinations.

### Paired uncertainty

Qwen minus InternVL point differences and family-bootstrap 95% percentile intervals:

| Metric | Difference | Interval | Independent families |
|---|---:|---:|---:|
| Entire text decision | +16.7 percentage points | -6.3 to +41.2 | 14 |
| Supported text joint | +21.4 points | -7.1 to +53.8 | 12 |
| Combined question-joint, all cases | +12.5 points | 0 to +29.4 | 14 |
| Supported combined question-joint | +8.3 points | 0 to +23.1 | 10 |
| Complete image-only cases, including controls | +14.3 points | 0 to +35.7 | 12 |

These intervals are descriptive, not proof of a general winner. Complete football diagrams are tied at zero. The study is too small and synthetic to support a broad football-generalization claim.

## Hardware and realistic adaptation method

The existing native Windows environment is reused: RTX 4060 Laptop GPU (8,188 MiB, compute 8.9), driver 621.01, 32 GB installed RAM; PyTorch 2.9.1+cu128, Transformers 5.17.0, PEFT 0.21.2, BitsAndBytes 0.50.2 and Accelerate 1.15.0. Native classes and processors load locally with `trust_remote_code=False`. Network connection attempts are denied in the owned inference process.

Language weights use double-quantized NF4/BF16 computation; vision/projector components remain BF16 on the GPU. Input embeddings and output head use CPU FP32. The validated owned-process efficient SDPA compatibility path is reused; package files and global settings are unchanged. Greedy decoding, one beam and seed 220 are fixed. No caller resizing, cropping or input/target truncation is allowed.

The resource stops are 83°C, less than 256 MiB free VRAM or 4 GiB available RAM, and 180 seconds per operation; initial loading requires 6 GiB free VRAM and 8 GiB RAM. The probe allows at most 900 seconds and three reserved optimizer updates per model. Failures are not retried.

The realistic project-owned probe retains a 1,920 × 640 three-panel image, the complete compact three-event packet, its nine synthetic measurement entries and their availability/units, and a meaningful 110-token assistant explanation. These synthetic values are not the historical nine authenticated StatsBomb measurements. Native processor preflight reports 4,156 input + 110 target = 4,266 tokens for InternVL, with 13 image tiles and 3,328 visual placeholders; Qwen has 2,027 + 110 = 2,137 tokens and 1,200 visual placeholders. The architectures' token accounting is different, not normalized away.

The three updates separately test text-only language LoRA, image-conditioned language LoRA with a frozen projector, and language plus projector LoRA. Rank eight, alpha 16, zero dropout, AdamW 5e-5, microbatch one and gradient checkpointing are fixed. The complete input remains present while loss is computed only on assistant targets. Nonzero intended gradients and parameter deltas, unchanged frozen base/vision hashes, private adapter save/reload and identical greedy output tokens are checked. No vision encoder adaptation or substantive football training is authorized.

### Measured adaptation and runtime results

All six reserved optimizer updates passed. All targets have exactly 110 actual assistant tokens, with no padding or truncation. Both frozen base and vision hashes are unchanged. Both private adapters reload from a fresh base and reproduce identical greedy output token hashes. The saved probe adapters are technical artifacts, not trained football candidates.

For execution order, processor/token-length preflight and the development-only probe control were frozen before screening. The actual optimizer probes ran **after** both models' unmodified-base screening predictions, while comparative scores were still closed. This differs from the numbered phase order but cannot improve the frozen predictions: no final case entered training, no adapter was used for final accuracy, and the comparison was opened only after both probes/reloads completed. This chronology is retained in the ledger rather than rewritten.

| Probe stage | InternVL loss / seconds / peak allocated GiB | Qwen loss / seconds / peak allocated GiB |
|---|---|---|
| Text-only language LoRA | 3.61872 / 2.734 / 2.757 | 4.07312 / 2.625 / 2.934 |
| Full-image language LoRA | 3.77334 / 9.437 / 4.689 | 3.92722 / 40.203 / 3.367 |
| Full-image language + projector LoRA | 3.75629 / 9.219 / 4.732 | 3.87826 / 40.047 / 3.478 |

Loss values across models are not accuracy comparisons. Peak reserved memory at the projector update is 5.109 GiB for InternVL and 3.670 GiB for Qwen. Nonzero language squared deltas at the image-language update are recorded, as are nonzero projector deltas in the third update. Full raw numerical receipts and adapter fingerprints remain private; source-safe measurements and hashes are exported in the audit. Vision encoder adaptation is **NOT DEMONSTRATED**. Three steps do not validate a longer training run, every possible input length, optimizer choice or future accuracy improvement.

| Runtime measurement | InternVL | Qwen |
|---|---:|---:|
| Full three-panel request wall time, excluding model loading | 20.875 s | 48.719 s |
| Full request image preprocessing | 0.032 s | 0.016 s |
| Full request output length | 192 tokens | 92 tokens |
| Full request output tokens/s including prefill | 9.21 | 1.89 |
| Final combined median / maximum request time | 14.844 / 23.703 s | 30.781 / 58.828 s |
| Final combined median output tokens/s including prefill | 9.69 | 4.07 |
| Whole-study sampled maximum GPU used | 5,323 MiB | 3,881 MiB |
| Whole-study minimum free GPU memory | 2,634 MiB | 4,076 MiB |
| Whole-study minimum available system RAM | 12.54 GiB | 13.49 GiB |
| Whole-study maximum sampled temperature | 74.10°C | 65.81°C |

InternVL is faster with this matched software/CPU-head recipe; Qwen needs fewer visual tokens and less GPU memory. This is measured system performance, not architecture-independent throughput. GPU sampling is one second; CUDA allocator peaks are separately recorded. The full InternVL generation reaches the 192-token limit, so successful full-input execution is not proof of a completed or correct answer. Both reload comparisons also use a bounded 160-token generation; reproducibility is not explanation acceptance.

The native InternVL loader warns that checkpoint embeddings/head differ despite a tied-weight configuration; it correctly leaves them untied. The warning is retained, not suppressed by changing official configuration. No unsafe temperature, OOM, automatic retry or failed reservation occurred.

## Selection and smallest justified next action

Both foundations pass execution, realistic image-conditioned training/reload, schema validity, tested false-refusal limit and multi-panel attribution. Both fail the predefined text, supported-task, perspective, pixel/complete-football, combined-answer, strict-control, image-dependency and outside-request joint gates. InternVL also fails the prose mechanical minimum. Complete gate vectors are published; no weighted average overrides them.

Qwen is the stronger observed **experimental diagnostic** candidate on text decisions and combined support, and has a comfortable adaptation memory margin. InternVL's defender/camera recognition and latency advantages remain real. Neither has enough balanced grounding and safety evidence to be the selected long-term foundation. No full specialization campaign follows automatically.

The smallest justified next action is an independent, gold-separated audit of this frozen visual/combined task definition and its failures, especially camera-boundary, mark-count and route labels and missing-image controls. Use project-owned material outside both protected evaluation packages. This can determine whether a focused grounding-supervision pilot is justified; it is not permission for another broad model search or a repeat of this held-out screen.

A future training assignment, only after a separately justified foundation decision, should use the following nonexecuting blueprint:

- Build balanced text, image-only and combined supervision across genuinely independent source/sequence/layout families. Separate pressure flags, proximity, pass corridors, Carry endpoints, outcomes, visible cohorts, false premises and justified limits. Keep synthetic versus authentic source rights explicit.
- Verify renderer-derived labels and image/event binding independently of semantic targets. Audit question ambiguity and factor relevance; quarantine disagreements. Mark all AI/rule labels experimental, never human verified.
- Include multi-panel differences, missing-image negatives, misleading-text contrasts, empty cohorts, role-marker confusion and faithful explanations with host-resolved facts. Do not place visual gold in input metadata. Use atomic factual support records rather than citation copying.
- Partition by source case, tactical sequence, renderer-layout and paraphrase family before training. Hold out text, image and combined tasks separately. Do not train on this final screen or either protected independent package.
- Rehearse supported football tasks while teaching uncertainty/refusal distinctions. Compare matched base and adapter configurations and include text-retention ablations. Do not credit constrained syntax or host vetoes as model intelligence.
- Begin with the demonstrated rank-eight image-conditioned language LoRA and frozen vision encoder; test projector adaptation as a distinct controlled arm only if authorized. Validate every complete sequence and assistant-only mask. The demonstrated full examples are 4,266 tokens for InternVL and 2,137 for Qwen, not blanket 8,192-token training validation.
- Preregister one conservative time/update budget, resource stops, checkpoint retention and rollback criteria. Require actual image-conditioned gradients, nonzero adapter updates, frozen-component integrity, save/reload reproducibility and held-out gains without safety/false-refusal regressions.
- Treat long-form tactical prose as draft until factual support and relevance are evaluated. Reserve independent human interpretation assessment for a later stage; it has not been manufactured here.

## Budget, preservation and engineering delivery

The append-only ledger has **206 entries: 200 generation attempts and six optimizer updates**. Each model has 100 generation attempts and three updates. Breakdown: 74 development, 96 final-screen, 12 pixel controls, 12 prose trials, two full-workload requests and four adapter pre/post-reload checks. Every generation has an authenticated record; there are no uncompleted reservations or retries. The 200-generation cap is exhausted and must not be restarted.

Offline replay reproduces every frozen score and authenticates the exact model-facing prompts, schemas, image bytes, source packets, plan IDs, optimizer reservations and adapter hashes. Preservation verifies all **354** historical tracked files and **10,602** private files. Two inherited protected-name entries are deliberately not opened or rehashed. Earlier branch heads are unchanged. Original nine StatsBomb measurements, original storyboard, five MCP contracts, four literature editions, 87 chunks and 80 omissions remain unchanged. Original pilot screening stays `REJECT`, benchmark `NOT_ASSESSED`, human reviews `PENDING`, external restricted AI transfer `NOT_AUTHORIZED`.

The source-safe audit ID is `2b55d7313d161b3922c339e16b7507bc6c635fadde4792b70e8bc070ebc2757a`; the selection manifest ID is `bb5e7624bd581f05257ab14e55ee1239f5dd107dad2f22ed5e93788a05c8aac3`. The manifest selects no checkpoint and activates no controller. The comparison ID is `94aa8594d06c02caeaa5e4bfa78399f49e0b94bb5d00eb606f7585bd42ca587b`. Verification command results and final source fingerprints are recorded separately in the verification manifest.

The one full offline regression run passed **2,329 tests and 283 subtests in 284.19 seconds**: all 2,277 baseline tests plus 52 new focused controls. No full-suite rerun was needed. Compilation/import checks pass, and `pip check` reports no broken requirements in either the integration or isolated training environment. No package installation or global change was made.

Delivered files are limited to:

- `src/tacticscopilot/ai/multimodal_qualification.py`: compact prompts, typed parsing, native-token-safe syntax constraints and separate scoring.
- `tests/prepare_multimodal_qualification.py`: authenticated private setup, forensic replay, scope/data validation and immutable plans.
- `tests/run_multimodal_qualification.py`: isolated reuse of the proven loader/ledger, bounded generation and realistic probes/reloads.
- `tests/audit_multimodal_qualification.py`: frozen record authentication, comparison, uncertainty, gates and historical preservation.
- `tests/replay_multimodal_qualification.py`: read-only independent recomputation of stored scores and probe receipts; no inference.
- `tests/export_multimodal_qualification.py`: metadata-only allowlisted audit and no-winner manifest export.
- `tests/test_multimodal_qualification.py`: 52 offline syntax, semantic-error, evidence-boundary, ledger, image and publication controls.
- `corpus/multimodal_foundation_qualification_audit.json`: detailed source-safe results and resource receipts.
- `corpus/multimodal_foundation_qualification_manifest.json`: frozen models, loading/interface configuration, failed gates and fallback.
- `corpus/multimodal_foundation_qualification_verification.json`: test/provenance receipt and Git-normalized source fingerprints.
- This report.

The replay is a separate deterministic recomputation, not an independent human review or benchmark. Only these additions are committed. Raw predictions, private prompts/questions/gold, source images, checkpoints, telemetry and adapters are excluded. The original restricted default and experimental Step 2.16 legacy text reference remain available. No merge or PR is created.

## Reproduction and independent-review boundary

The public audit and selection manifest contain source-safe hashes, metrics and restrictions. Full model inputs, gold, diagrams, raw generations, telemetry and probe adapters stay in ignored `.local_corpus/multimodal_qualification/`. Earlier snapshots and rejected development attempts remain available locally. The public generic prompts and schemas contain no final gold.

Read-only local score reproduction, with the authenticated private receipts present:

```powershell
$env:PYTHONPATH = 'src;tests'
.\.venv\integration\Scripts\python.exe tests/replay_multimodal_qualification.py
```

This command performs no model inference or optimization. The frozen comparison and microprobes must not be rerun under the exhausted experiment budget. A fresh authorized study needs its own preregistration and attempt ledger. This step does not authorize either protected independent package, production deployment or application integration.
