# Step 2.20B — balanced multimodal foundation verification

The bounded experiment completed, but **neither tested foundation qualifies for
adoption**. Qwen was the stronger operational text controller, InternVL had the
higher image-only attribute score, and both had zero completely correct held-out
football diagrams. Both can execute image-conditioned language and projector
LoRA updates on this laptop. Trainability is established; reliable football
analysis is not.

This is outcome **C — NEITHER QUALIFIES** under the frozen profiles. Evidence for
ranking the underlying foundations is partial, especially for combined reasoning:
the common output interface failed frequently. No winner, production adapter or
replacement for the historical Ministral configuration is activated.

## Repository and boundaries

- Baseline: `9ee49e035184527475cb2710c368508392b30487`, authenticated exact HEAD.
- Branch: `hadi/step-2-20b-balanced-multimodal-verification`.
- Origin: `https://github.com/Hadi212-sketch/TacticsCopilot.git`.
- Execution: 26–27 October 2026, native Windows; no merge, PR or history rewrite.
- Steps 2.14B–2.19, original training checkpoint/adapters, frozen scores and
  numerical host remain unchanged. No new Ministral inference or training occurred.
- Both protected Hamzzah evaluations were neither read nor executed. No inference
  request carried a gold label. No hosted inference or external source transfer.
- All model outputs remain private drafts. Human review remains PENDING;
  benchmark NOT_ASSESSED and production adoption unauthorized.

## Authenticated candidates and environment

| Item | InternVL | Qwen |
|---|---|---|
| Official repository | `OpenGVLab/InternVL3_5-4B-HF` | `Qwen/Qwen3-VL-4B-Instruct` |
| Revision | `6bd4487402110ef9889ba50eb7aefeb302526fed` | `ebb281ec70b05090aa6165b016eac8ec08e71b17` |
| Native class | `InternVLForConditionalGeneration` | `Qwen3VLForConditionalGeneration` |
| Processor | `InternVLProcessor` | `Qwen3VLProcessor` |
| Checkpoint weight bytes | 9,465,085,464 | 8,875,719,344 |
| Publisher licence declaration | Apache-2.0 | Apache-2.0 |

Official references: [InternVL checkpoint](https://huggingface.co/OpenGVLab/InternVL3_5-4B-HF),
[Qwen checkpoint](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct),
[native InternVL documentation](https://huggingface.co/docs/transformers/v5.17.0/en/model_doc/internvl),
[native Qwen documentation](https://huggingface.co/docs/transformers/v5.17.0/en/model_doc/qwen3_vl).
Publisher reputation and advertised spatial abilities were not selection scores.

InternVL weight-shard SHA-256:

```text
337d6d5bea97956480a1560c3a88e4e6c4455c3954b94ed468c367cf4b500f20
343234927f41c7d3a4aa8a2280864f477b1f77795463feb6b26910fa2e4921d3
```

Qwen weight-shard SHA-256:

```text
30a01a0556622645a3cce87b655bbbbbc1f170c196099f1b666c93202c3339a9
046296a2a387efb43b0c997d5833c789604d168834f6e0d3064bf7bb13d002a6
```

All tokenizer, chat-template, processor, config, index and shard fingerprints are
in `corpus/balanced_multimodal_foundation_manifest.json`. Projectors are embedded
in these shards; no separate projector hash is invented. Neither snapshot
supplied a standalone LICENSE file. The authenticated official model-card
declarations are retained with README fingerprints:

- InternVL: `1c4697758f1d67ddd63eee7b08acb221fbf2eb8cd8e459ee28fbc9f1abe02c1f`.
- Qwen: `a884e5e78f7d6f7bfe237f909dbc41a126542e259dc79d8ab33cc8980580ff79`.

Exactly two official checkpoint acquisitions totaled 18,340,804,808 weight bytes.
Preflight required at least 50 GiB free disk and capped acquisition at 20 GiB;
604,403,109,888 bytes were free. No executable publisher Python, pickle, DLL or
alternative checkpoint was acquired. Official blob/LFS hashes were checked.
Both loaded through installed native Transformers classes with
`trust_remote_code=False` and `local_files_only=True`.

Hardware: Windows 11 Home 10.0.26300, i7-13620H (10 cores/16 threads), 33,250,824
KiB usable RAM; RTX 4060 Laptop GPU, 8,188 MiB VRAM, compute capability 8.9,
driver 621.01. Idle free VRAM was 7,956 MiB. WSL2 Ubuntu and Docker distributions
exist but were stopped and were not started or changed.

The existing isolated `.venv/ministral-specialization` was reused unchanged:
Python 3.12.0, torch 2.9.1+cu128, torchvision 0.24.1+cu128, Transformers 5.17.0,
PEFT 0.21.2, bitsandbytes 0.50.2, Accelerate 1.15.0, huggingface-hub 1.33.0 and
Pillow 12.3.0. No global runtime, driver, dependency or Windows configuration
upgrade occurred. Offline tests used the separate integration environment.

## Compatibility findings and final profile

Initial calibration exposed genuine engineering and resource failures. Preserve
them as failures, rather than counting them as final evaluation successes:

1. A load logger assumed an absent `hf_device_map` attribute; it failed before
   any generation. Logging was corrected.
2. Five reserved full-request attempts stopped for resource limits or timeout
   (attempts 2, 3, 5, 6 and 7). An InternVL run reserved about 15.2 GB through
   the CUDA allocator; actual NVIDIA free VRAM reached 46 MiB and the owned
   process stopped. These are not successful full-workload tests.
3. Both minimal responses copied pseudo-schema alternatives. One shared
   development-only formatting correction used typed instructions, without
   changing evidence or labels.
4. Windows `memory.total - memory.used` did not equal actual free VRAM. The
   monitor was corrected to use `memory.free` and release unused allocator cache.
5. This PyTorch Windows wheel lacks FlashAttention. Its efficient SDPA backend
   cannot directly consume unequal grouped-query/key-value head counts. The
   official Transformers native-GQA branch could therefore fall back to expensive
   attention. The final owned-process shim selects Transformers' existing
   `repeat_kv` branch and permits only PyTorch efficient SDPA, disabling math,
   cuDNN and Flash fallbacks. No installed package file was edited.

The [PyTorch SDPA documentation](https://docs.pytorch.org/docs/2.9/generated/torch.nn.functional.scaled_dot_product_attention.html)
describes backend constraints and repeated-key/value GQA semantics. A separately
reserved small numerical control established finite nonzero Q/K/V gradients,
actual efficient-attention forward/backward kernels and maximum BF16 absolute
error 0.0078125 against math attention, within frozen atol/rtol 0.02. This is a
bounded compatibility check, not universal numerical equivalence or a model score.

Final shared profile: language NF4 double quantization with BF16 computation;
vision/projector BF16 on GPU; embedding and output head CPU FP32; batch one,
greedy generation, one beam, seed 220. Text permits 384 new tokens,
visual/combined 768, with a complete-input-plus-output cap of 8,192. Official
processor defaults were used; no caller resize, crop or silent token truncation.
The two architectures have different native visual tokenization.

Stops: 83 C temperature, less than 4 GiB available RAM or 256 MiB actual free
VRAM; 180 seconds per operation and 300 seconds per load. Initial load requires
6 GiB free GPU memory and 8 GiB available RAM. Only owned child processes stop;
no unrelated process is killed. Runtime sockets are disabled before model load.

InternVL's publisher config requests tied embedding/head weights although the
shards differ. Native Transformers retained them untied and warned. The official
checkpoint/config were preserved instead of silencing the warning by modification.

## Frozen protocol and accounting

The final screening contains 50 cases across 48 authored scenario families:
18 text, 16 image-only and 16 combined, using 32 distinct final image layouts.
There are 26 supported semantic requests, seven strict unsupported-certainty
controls, one out-of-scope request and ten perspective opportunities. The
image-only set has fourteen football diagrams, two nonfootball controls and
eighteen expected football panels. Combined cases have eighteen panels.

Six development cases were authored. Only the frozen subset D-V1 and D-T2 was
executed per model after compatibility work, to preserve the fixed budget.
Thus there was **no executed combined development case** in the selected profile.
That inadequate coverage contributed to the undetected combined-interface
failure. Four authored but unexecuted development cases receive no score.
Development and final family identifiers/layouts are disjoint; the renderer and
marker vocabulary are shared. This is not an unseen-renderer or natural-video
benchmark. Semantic labels are AI-authored, rule-checked and not human-verified.

Literal expected visual labels were authored separately from rendering and
checked using an independent geometric oracle. Prefreeze ambiguity/collision
repairs and old images remain private. Gold was not generated by either evaluated
model. No question, label or image changed after the original freeze. Qualitative
spread/route conventions are test-specific; they are not universal football laws.
Some layouts are schematic controls, not physically complete camera samples.

Each model also received six controls (two image removals, two shuffles, two
misleading-text notes), one authenticated historical real-storyboard combined
diagnostic, full-workload smoke and technical save/reload requests. No final
case was repeated. No prompt, decoding or resource tuning occurred after final
predictions were opened.

The immutable plan chain retains pre-execution failures and corrections. Final
prediction plan: `127479e0ae0fedb531de8fb4cffaeedda4ab201ca89861420ff451b785db1d99`.
Dataset hash: `1921859573e22c39fe37948dd2bac489d03d16962b8d2a4e4ecb9d692191e3c1`.
Probe plan: `f4d635c9eff838a39c1519c4bcea4ecf5b5bf90732929394a385ffed07786f25`.
Before any optimizer request, a bookkeeping correction separated the immutable
vision fingerprint from a forward-call counter. Before score replay, reporting
was corrected to use two executed development cases and to count the kernel
control against the shared attempt ceiling. These changed no final predictions,
labels, score definitions, training settings or acceptance thresholds.

Ledger reconciliation:

| Reservation | Count |
|---|---:|
| InternVL generation attempts, including failures | 66 |
| Qwen generation attempts, including failures | 65 |
| Shared numerical kernel control | 1 |
| Nonoptimizer attempts / frozen ceiling | 132/136 |
| Actual generation records | 126 |
| Interrupted generation reservations | 5 |
| InternVL optimizer updates | 3 |
| Qwen optimizer updates | 3 |
| Total append-only ledger entries | 138 |

Every request/update was reserved first. Unused capacity is not spent. All 126
generation records, six optimizer reservations and adapter reloads replayed
offline. No automatic inference retry or additional model was introduced.

## Matched final results

Invalid/unknown outputs remain in denominators. Accepted-result metrics use the
entire validated contract; the host never substitutes a gold label. Supported
joint correctness requires intent, answer type, perspective, required claim codes
and relevant evidence references. Combined end-to-end also requires every visual
property. This is stricter than intent accuracy.

| Frozen metric | InternVL | Qwen |
|---|---:|---:|
| Text accepted intent | 11/18 | 15/18 |
| Text accepted answer type | 10/18 | 15/18 |
| Supported text joint | 1/14 | 4/14 |
| Combined accepted intent | 6/16 | 0/16 |
| Supported combined joint / end-to-end | 0/12 / 0/12 | 0/12 / 0/12 |
| All semantic accepted intent | 17/34 | 15/34 |
| All supported semantic joint | 1/26 | 4/26 |
| Perspective conditional / opportunity | 4/5 / 4/10 | 2/3 / 2/10 |
| Strict decision controls | 0/7 | 3/7 |
| False refusals in accepted-contract scoring | 0/26 | 1/26 |
| Image-only attributes | 155/194 (79.9%) | 133/194 (68.6%) |
| Complete image-only cases / football-only | 0/16 / 0/14 | 0/16 / 0/14 |
| Combined visual attributes | 53/194 | 0/194 |
| Strict JSON/schema valid, all final cases | 14/50 | 33/50 |
| Valid after permitted whole-fence removal | 35/50 | 33/50 |
| Critical pixel-dependency controls | 3/6 | 6/6 |

Conditional perspective results exclude opportunities lost to upstream routing;
the opportunity denominator includes them. Neither model met the frozen 90%
intent/supported/perspective/property gates, 80% complete-football gate, all
strict controls, zero false refusals and all critical pixel controls. No average
can compensate for a failed essential modality.

Image-only attribute detail (panel denominators count expected displayed panels):

| Attribute | InternVL | Qwen |
|---|---:|---:|
| Scene / panel count | 14/16 / 14/16 | 13/16 / 13/16 |
| Panel label | 17/18 | 17/18 |
| Defender count | 15/18 | 16/18 |
| Other-attacker count | 17/18 | 8/18 |
| Actor presence / ball presence | 18/18 / 16/18 | 17/18 / 15/18 |
| Camera boundary | 8/18 | 4/18 |
| Closest defender direction | 9/18 | 6/18 |
| Cohort spread | 11/18 | 12/18 |
| Ball-route relationship | 16/18 | 12/18 |

InternVL produced one extra panel, two excess defender marks and one missed mark;
Qwen produced zero extra panels, one excess mark and zero missed marks among
aligned readable predictions. These are display-index comparisons, not player
identification. Qwen followed both changed images, rejected both missing images
and resisted both misleading notes on the critical count/label checks. InternVL
failed both missing-image controls and one misleading-note control. These support
limited pixel dependence, not complete visual reliability. All pixel tensors
executed the native vision encoder. Neither model earns visual credit for facts
supplied in combined text packets.

## Format failures versus actual football decisions

The common combined contract was not portable enough. Qwen emitted `visual_key`
instead of `visual` in ten cases and omitted the visual object in six, invalidating
all sixteen combined responses. InternVL had six malformed JSON responses, two
wrong-key objects and two invalid-label responses in combined tasks. Its five
invalid text responses used unsupported perspective/decision labels. Qwen also
returned literal T? instead of UNKNOWN on one ambiguous-label image. None of
these failures reached the generation cap; longer output alone is not a demonstrated
remedy. The wording “a visual key” may have encouraged the wrong literal field
name. This is an interface confound, not proof that every rejected response
misunderstood football.

Posthoc inspection reads unchanged fields from valid JSON objects; it does not
rename keys, normalize labels, repair JSON, publish answers or replace the frozen
scores:

| Diagnostic, not acceptance | InternVL | Qwen |
|---|---:|---:|
| Raw text intent field | 15/18 | 15/18 |
| Raw text answer-type field | 12/18 | 15/18 |
| Raw text intent/answer/perspective triplet | 4/18 | 10/18 |
| Raw combined intent field | 10/16 | 14/16 |
| Raw combined decision triplet | 4/16 | 11/16 |
| Raw combined perspective opportunities | 2/6 | 6/6 |
| Raw strict-control intent+answer fields | 0/7 | 6/7 |
| Raw false-refusal fields | 0/26; 20 readable | 2/26; 26 readable |
| Correct limited-evidence intent+answer fields | 4/6 | 2/6 |

Thus the apparent text-intent advantage partly reflects whole-output rejection;
raw text intents tie. Qwen has the stronger answer-type/triplet diagnostics and
uncertainty-control handling, with remaining false refusals. Neither solves the
joint decision task. On text failures, InternVL missed required claim-code sets
in thirteen cases and perspective requirements in twelve; Qwen missed required
claim-code sets in ten. Authentic reference existence alone is not entailment.

No invented reference array appeared in the 62 readable semantic JSON objects;
six further semantic outputs were unreadable. Two parsed explanations per arm
triggered numeric-token flags; those are mechanical flags, not adjudicated
fabrications. No parsed explanation triggered the limited affirmative tracking/
causality lexical detector. It cannot establish full prose faithfulness. All
drafts remained unpublished: zero published numbers, citations or unsafe facts is
a host-policy result, not a model-intelligence score.

The accepted semantic pairing had eight InternVL-only intents versus six
Qwen-only, nine both correct and eleven neither (exact discordant-pair p=0.791).
Joint decisions had four Qwen-only wins, zero InternVL-only, one both and
twenty-nine neither (p=0.125). These small, contract-confounded samples do not
establish a general architecture winner. Attributes within a diagram are
correlated; 194 properties are not 194 independent football situations.

## Full workload and measured resources

The realistic workload retains an unmodified 1920x640 three-panel diagram,
complete football question, three explicitly selected events, provider-annotation
distinctions, original units, possession relationship, nine synthetic measurements
and unavailable-hull/identity/causal limitations. It is explicitly project-owned
synthetic evidence, not fabricated StatsBomb data.

| Actual processed workload | InternVL | Qwen |
|---|---:|---:|
| Input tokens | 6,204 | 4,075 |
| Visual placeholder tokens | 3,328 | 1,200 |
| Other input tokens including chat markup | 2,876 | 2,875 |
| Literal text without markup | 2,860 | 2,860 |
| Actual output tokens / total actual tokens | 338 / 6,542 | 114 / 4,189 |
| Pixel tensor | 13x3x448x448 | 4800x1536 patches |
| Image grid metadata | Native tiled image | image_grid_thw shape 1x3 |
| Complete request seconds | 63.297 | 52.359 |
| Sampled peak GPU use, MiB | 4,165 | 3,865 |
| CUDA allocated / reserved peak, bytes | 3,994,655,744 / 4,246,732,800 | 3,723,384,320 / 3,932,160,000 |

InternVL uses thirteen tiles, including its native thumbnail; Qwen's 4,800 raw
patch rows merge into 1,200 image placeholders. These are different architecture
accounting units. No tile, evidence field or relevant input was discarded to fit.
Both full requests executed; successful execution is not a correct answer.

Across fifty locked requests per arm: InternVL median 19.859 seconds, maximum
62.657, median output throughput 5.512 tokens/s including prefill; Qwen median
22.563, maximum 71.093, throughput 6.110. Different output lengths prevent treating
these request times as an equal-content speed benchmark. Median preprocessing
was 0.016 seconds / below timer resolution (reported 0.0). Native visual encoder
execution is part of generation time, not this preprocessing number.

Final screening sampled peaks: InternVL 4,051 MiB and 69.19 C, at least
12,033,544,192 available RAM bytes; Qwen 3,487 MiB and 67.84 C, at least
16,201,510,912 RAM bytes. CUDA allocated/reserved peaks were
3,630,131,712/4,127,195,136 and 3,362,907,648/3,535,798,272 bytes respectively.
All fifty requests per arm completed without a resource stop after the compatibility
fix. Qwen left more memory headroom; neither profile establishes fast interactive
application service. Selected-run loads took 23.97/14.17 seconds, later warm
reloads 10.69/9.92 seconds; cache effects are not a controlled load benchmark.

## Actual training microprobes

Each arm executed exactly three updates, batch one, rank eight/alpha sixteen,
zero LoRA dropout, AdamW 5e-5, gradient checkpointing and gradient clipping 1.0.
All language Q/V adapters (72 target modules) received finite nonzero gradients.
Step three additionally updated projector LoRA: two InternVL linear modules;
Qwen's two final-merger and six deep-stack-merger linear modules. The vision
encoder and all base parameters stayed frozen, with before/after state hashes
equal. This validates projector adapters, not unfrozen vision-encoder training.

| Probe | InternVL input / loss / seconds | Qwen input / loss / seconds |
|---|---|---|
| Text only | 1,751 / 0.978283 / 3.140 | 1,751 / 0.000043 / 3.171 |
| Image-conditioned language LoRA | 1,344 / 1.028477 / 2.968 | 463 / 0.024463 / 13.172 |
| Full image + packet, projector LoRA | 5,090 / 0.258780 / 10.297 | 2,961 / 0.000529 / 40.734 |

Each sequence contains eight actual assistant-target tokens, with exact prefix
mask equality, zero padding and no truncation. Image steps executed real pixel
tensors and positive visual-token counts. The final step retained the entire
three-panel image and event packet. `logits_to_keep` computed vocabulary logits
only where assistant loss was needed; all input tokens entered the model.
This establishes short-target image-conditioned training, not memory feasibility
for long tactical answer targets or football improvement.

Both language and projector adapter tensors changed. Full-stage delta-squared
was 0.00741985 / 0.00671576. CUDA allocated/reserved peaks for that step:
InternVL 5,397,073,920/5,840,568,320 bytes; Qwen
4,056,974,336/4,368,367,616 bytes. Complete probe processes, including load,
took 49.079/98.890 seconds. Sampled peaks were 5,663/4,253 MiB, maximum
66.64/63.63 C, minimum actual free VRAM 2,294/3,704 MiB and minimum available
RAM 13,900,693,504/15,310,774,272 bytes. Sampling is one second and can miss
instantaneous device peaks; CUDA allocator peaks are recorded separately.

A CPU-only comparison of saved step-two/step-three tensors independently confirmed
four changed InternVL projector tensors (delta-squared 0.000102371) and sixteen
changed Qwen projector tensors (0.000503698). Each arm also changed 144 language
adapter tensors. This replay performed no extra inference or optimizer update.

Adapters were saved privately after image steps and reloaded over fresh base
loads. Saved/reloaded tensor hashes matched; identical greedy technical controls
produced the same output-token hashes. No fourth optimizer update occurred.
These adapters are technical artifacts, not football-specialized releases.
Full football fine-tuning, unfrozen vision adaptation and long-answer training
were not executed.

## Real source, evidence and preservation

Each model received one permitted historical authenticated storyboard diagnostic
with the original nine numeric facts, exact event bindings and units. Original
PNG SHA-256:
`b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7`.
Source/renderer/rights metadata and grounding fingerprints match the earlier
audit. This is authenticated replay, not fresh source reconstruction or a new
real-match benchmark. Both responses failed the combined output contract.
Spatial/prose football relevance has not been independently adjudicated.

Conditional local-research source permissions remain unchanged; no image,
restricted passage, raw record or private generation enters Git. The original
pilot remains strict REJECT, benchmark NOT_ASSESSED, external restricted AI
transfer NOT_AUTHORIZED. Missing players remain unobserved, not proven absent;
anonymous snapshots never become continuous tracks. TRUE/FALSE/missing provider
annotations remain distinct from physical pressure. Complete never becomes Goal;
Pass ball travel never becomes actor movement. Original host numerical and
claim-verification tests remain authoritative.

Preservation rehashed 341 pre-existing tracked files and 10,153 historical private
files unchanged. Two inherited protected-name entries were excluded without
opening them; no protected packet is claimed rehashed. Historical branch heads,
original checkpoint/adapters, nine measurements, storyboard and five MCP
contracts remain unchanged. Four literature editions, 87 chunks and 80 omissions
authenticated. Step 2.19's 84 records and original scores replayed unchanged.
The two new checkpoints were rehashed against their acquisition receipts.

One complete regression run passed **2,277 tests plus 283 subtests** in 276.31
pytest seconds: all 2,229 earlier tests plus 48 new offline tests. Focused runs
are included, not added again. Tests cover no hidden label repair, invalid JSON,
duplicate fields/selections, source-reference/scope binding, missing-pressure
semantics, unsupported tracking/causality, pixel controls, budget/no-retry rules,
network denial and the efficient-attention compatibility branch. Compilation,
offline imports and dependency validation passed in both relevant environments.
No packages were changed. No second full regression or held-out inference run.

## Reproduction, delivery and next decision

Source-safe deliverables:

- `src/tacticscopilot/ai/balanced_multimodal.py`: bounded prompts/contracts,
  renderer and independent score functions; no production registration.
- `tests/prepare_balanced_multimodal.py`: official acquisition and immutable
  private freeze; refuses overwriting artifacts.
- `tests/run_balanced_multimodal.py`: native local execution, budgets, resource
  stops and three-update technical probes.
- `tests/check_balanced_attention.py`, `tests/probe_balanced_multimodal.py`:
  bounded compatibility control and whole-probe telemetry.
- `tests/audit_balanced_multimodal.py`, `tests/replay_balanced_multimodal.py`,
  `tests/export_balanced_multimodal.py`: replay, preservation and metadata export.
- `tests/test_balanced_multimodal.py`: 48 offline controls.
- Three `corpus/balanced_multimodal_*.json` manifests and this report.

All actual inputs, literal gold, PNGs, model assets, probe adapters and response
records are retained in ignored `.local_corpus/balanced_multimodal/`. Public
metadata is insufficient to reconstruct those private cases; reproducing the
exact score requires that retained package. The public renderer/contracts and
offline synthetic unit controls are independently runnable.

Delivered file SHA-256 values refer to committed LF Git blobs. Canonical JSON
object IDs are independent of indentation/line endings. On a Windows checkout
that converts JSON to CRLF, compare the committed bytes through `git show`
when checking a file digest; the private frozen package is not Git-normalized.

Read-only reproduction from repository root, using the retained private package:

```powershell
$env:PYTHONPATH='src;tests'
.\.venv\integration\Scripts\python.exe tests/replay_balanced_multimodal.py
.\.venv\integration\Scripts\python.exe -m pytest -q tests/test_balanced_multimodal.py
.\.venv\integration\Scripts\python.exe -m pip check
.\.venv\ministral-specialization\Scripts\python.exe -m pip check
```

Do not rerun `acquire`, `freeze`, `evaluate`, `probe` or `reload` for this completed
experiment, delete a ledger, or tune against this exposed screening. No further
inference is authorized by this report. Historical canonical releases and model
routing are unchanged.

The next precise recommendation is to validate one portable combined interface,
with exact quoted field names and separately inspectable perception/decision
objects, using development controls before any new football training campaign.
This is a targeted interface prerequisite, not a new model search. Keep this
final screening sealed as exposed history. The current evidence does not justify
committing to either foundation or claiming superior real-match reasoning.

Audit: `b79e141b661bdf4a61aba993407894d8d577b255a599225d57c74c33a9877b9e`.
Foundation manifest: `1af7bf02325b2c81e106ac4c7a09ca5b48f64d3c8c6e085b13dcb2ac357df4ad`.
The separate verification manifest binds final delivered file hashes, regression,
replay and preservation. The final remote commit is verified during delivery.

**FOUNDATION VERIFICATION: PARTIAL — bounded experiment complete, adoption blocked**

**RECOMMENDED PRIMARY FOUNDATION: NONE**

**BALANCED MULTIMODAL WINNER: NONE**

**CONFIDENCE IN A GENERAL MODEL RANKING: LOW**

**FULL FOOTBALL FINE-TUNING: NOT EXECUTED**

**PRODUCTION ADOPTION: NOT AUTHORIZED**

**PROTECTED EVALUATIONS: UNTOUCHED**
