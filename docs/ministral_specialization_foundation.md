# Step 2.13 — Ministral specialization foundation

This step starts directly from `97d083e6b053050de075f5ca6daefb849c8a98c4` on
`hadi/step-2-13-ministral-specialization`. It prepares specialization and tests
training mechanics. It does not train a football specialist or authorize Step
2.14 execution. No Ollama generations, model comparisons or benchmark reruns
were performed.

## Locked model and historical results

The development selection remains `ministral-3:8b-instruct-2512-q4_K_M`.
Its GGUF weight SHA-256 is
`3ea32f882c990baebcfe6ab5cda2e3167d54ab16d7937c0b9aa3db11aba01574`;
installed manifest SHA-256 is
`7b4d1edb7627cfc6184399c32e7427c8c20312bad408b562be03c61a91a5e05e`.
The frozen release remains
`271dea63f371f1da62da75cd67163397390703e4b4275f4e11005c1ef9126b58`.
Ollama 0.40.8 and its original executable/model storage were not modified.

Historical scores are unchanged: 43/48 intents, 30/36 supported tasks,
13/16 perspective opportunities, one false refusal, 12/12 host controls,
368/460 visual properties and 0/18 complete visual cases. These are exposed
development evidence. Qwen remains a historical comparison. Neither semantic
nor visual production acceptance has been established.

## Evidence bottleneck and correction

The four actual frozen explanation requests contained repeated source IDs,
hashes, validation envelopes and identical limitations for each numeric fact.
Reading those records locally showed `prompt_eval_count=2051` for each Ministral
draft with a 4096-token configured context. Exact tokenization of the complete
saved requests using the pinned official `MistralCommonBackend` gives:

| Request | Original input | Compact input | Original catalog references retained |
|---|---:|---:|---:|
| X01 | 8398 | 2211 | 12 |
| X02 | 8395 | 2214 | 12 |
| X03 | 8390 | 2208 | 12 |
| X04 | 5732 | 1797 | 8 |

These counts include the system instruction and final JSON schema. All compact
requests fit 4096 with 512 output tokens and a 128-token margin. Input reduction
is approximately 69–74%. The official tokenizer is exact for the pinned training
assets; it is not instrumentation of Ollama's GGUF tokenizer. Nevertheless, the
complete original input exceeds the entire configured context, while the frozen
runtime reports only 2051 processed input tokens. Context loss is established;
which exact source facts the old runtime retained is not reconstructed.

`compact_evidence.build_packet()` accepts only the existing sealed
`AuthenticatedCase`. Arbitrary dictionaries, model-provided hashes and copied
summaries do not grant authority. The unchanged provider checks pinned source
arrays; `safe_summary()` reruns the original numerical claim kernel. Exact
ordered user-selected panel subsets are mandatory.

The model-facing view carries event aliases, actions, literal recorded outcomes,
TRUE/FALSE/NOT_RECORDED pressure annotations, possession IDs, resolved selected
event relationships, availability states and missing reasons, exact measurements
and units, original metric definitions, explicit geometric-proxy flags and
limitations. Numeric-verifier warning/limitation codes are retained once rather
than dropped with the repeated validation envelopes. It does not expose player
arrays, coordinates, source polygons, images, article passages or system paths.

The sealed host sidecar retains original UUIDs, evidence IDs, claim IDs, numeric
validation results, source hashes, source revisions, screening provenance and
all selected original metric records. `E*`, `M*`, and optional `L*` references
resolve only inside that sidecar. `reauthenticate()` reconstructs the packet
against its original case; mutation, substitution or unknown aliases fail.
Task-specific projections keep irrelevant measurements host-side. They do not
place a gold intent or selected perspective in the model input.

Optional literature references require an actual `TrustedLiteratureCorpus`
handle and explicitly selected original chunk IDs. The corpus gate reauthenticates
them; the sidecar retains exact locators, rights, bibliographic identity and
fingerprints. Model inputs contain citation metadata only. Citation presence is
`TRACEABLE_SEMANTIC_REVIEW_REQUIRED`, never semantic proof. The 80 omitted
mathematical paragraphs remain explicit in verified corpus metadata.

`fit_context()` refuses oversized inputs without truncating evidence. Its count
callback must be supplied by trusted local host code, with allowance for the
complete prompt wrapper. No source-transfer permission is created by compaction.

## Candidate-data foundation and leakage controls

`specialization_data` defines closed, bounded fields for questions, panels,
project-owned typed facts, targets, availability, mandatory limitations, label
state and provenance. Pressure booleans cannot be numeric zero; unavailable
measurements cannot be genuine zero. Unknown facts, units, substituted references,
duplicate examples and family leakage fail validation.

The 80 newly authored candidates span 20 distinct toy scenario families with
contrasting requests. They are not authentic StatsBomb measurements or model
generations. Counts by intent are pressure 13, factor 19, unsupported 20,
passing 3, movement 8, outcome 9 and shape 8. All 80 are `REVIEW_REQUIRED`;
**zero are independently verified or eligible for training**, and zero are
recorded as `REJECTED_INVALID`. Structural validation does not approve semantic
labels. No human reviews were created.

The draft partition contains 48 training, 16 development and 16 held-out
candidates. Whole source-case, sequence and question/paraphrase families cannot
cross partitions; normalized duplicates are also blocked. Historical exposed
material is prohibited from held-out placement. These are same-author,
unscored partition candidates, not an independent benchmark or the sealed QA set.
Independent label approval and the future evaluation freeze remain required.

Training export is denied unless the example is `VERIFIED_LABEL` **and** a
separately trusted receipt registry pins its full content and target. Examples
cannot approve themselves. Export separates gold output from input and supports
one compact target at a time: intent, eligible-perspective selection or answer
type. It does not restore large model-authored fact/reference arrays.

The separate visual protocol contains 12 project-owned diagram candidates:
different counts/distributions, actor markers, a visibility polygon, empty
cohorts, occlusion, ambiguous labels and a non-football control. Rendering recipes
and proposed ground truth stay separate from model inputs. Pixels are generated
locally into ignored storage. All 12 labels remain `REVIEW_REQUIRED`; no visual
training or VLM evaluation occurred. EMPTY, ABSENT and UNKNOWN have distinct
proposed meanings and require independent review before training.

## Official checkpoint and framework compatibility

The [official Instruct checkpoint](https://huggingface.co/mistralai/Ministral-3-8B-Instruct-2512)
at revision `5b26027e7b19eeb4b7352e1fed3926375dd2cb4d` is FP8.
The [official BF16 version of the same instruction release](https://huggingface.co/mistralai/Ministral-3-8B-Instruct-2512-BF16)
is published in Mistral's [additional-checkpoint collection](https://huggingface.co/collections/mistralai/ministral-3-additional-checkpoints).
It is Apache-2.0, public and nongated. Only this one training checkpoint was
acquired, pinned to `f6fae9795746f63c9be8344932f01275f3c63734`.
Four authenticated safetensors shards total **17,836,123,192 bytes**. The duplicate
consolidated file, original FP8 weights and alternative base models were not
downloaded. Before acquisition, manifest sizes, disk capacity, exact architecture
and an NF4 CUDA backward kernel were checked.

The model is `Mistral3ForConditionalGeneration`, with a Ministral3 language
backbone, Pixtral vision tower and multimodal projector. Meta-device construction
verified 8,918,026,240 parameters and the actual language/vision module paths.
Official [Transformers support](https://huggingface.co/docs/transformers/model_doc/ministral3)
provides the architecture and `MistralCommonBackend`. Pinned `tekken.json` SHA-256
is `600bb27946565481ecf51ba8aee252e49b9a68507866080ac9c30185bb312843`.
The BF16 and FP8 releases share the exact Tekken asset and chat-template blob;
their other tokenizer metadata is not assumed byte-identical. Every downloaded
metadata asset was checked using its official Git-blob or LFS digest.

The installed Q4_K_M GGUF is an inference artifact, not a directly trainable
QLoRA checkpoint. HF NF4 and Ollama Q4_K_M are different quantizations. Identical
named releases do not establish byte/numerical equivalence between conversions.
Future adapter comparisons must use the same official checkpoint, tokenizer,
quantization and runtime on both sides.

[Unsloth documents Ministral 3 support](https://unsloth.ai/docs/models/tutorials/ministral-3.md)
and [native Windows installation](https://unsloth.ai/docs/get-started/install/windows-installation).
Its current package constraints were inspected, including the Transformers
5.17 ceiling in the inspected 2026.10.8 release. Unsloth was not installed or
execution-validated; the simpler standard Transformers/PEFT/BitsAndBytes path
worked. No Triton/Xformers stack or system changes were necessary.
[BitsAndBytes Windows/NF4 requirements](https://huggingface.co/docs/bitsandbytes/main/en/installation)
and [PEFT quantized-adapter guidance](https://huggingface.co/docs/peft/developer_guides/quantization)
were checked against the actual GPU and successful kernel test.

## Actual isolated training probe

Hardware verification found an RTX 4060 Laptop GPU with 8188 MiB VRAM, compute
capability 8.9, driver 621.01, Intel i7-13620H and approximately 31.7 GiB usable
RAM. Initial free VRAM was 7956 MiB; disk had more than 560 GiB free before
weight acquisition. An existing Ubuntu WSL2 environment had Python 3.14.4 and no
training stack. It was inspected only. Native Windows Python 3.12 was selected
in a separate `.venv/ministral-specialization`; integration packages and global
CUDA, drivers and Ollama were left unchanged.

Executed versions: PyTorch 2.9.1+cu128, torchvision 0.24.1+cu128, Transformers
5.17.0, PEFT 0.21.2, BitsAndBytes 0.50.2, Accelerate 1.15.0 and mistral-common
1.12.0. PyTorch's bundled CUDA 12.8 was used; the installed CUDA 12.1 toolkit
was not replaced. Both environments pass `pip check`. Full package versions,
model/shard hashes and actual hardware are in `corpus/ministral_training_environment.json`.

The preregistered probe used NF4 double quantization/BF16 compute, batch one,
rank eight, alpha 16, language Q/V projections only, gradient checkpointing,
learning rate 1e-4 and a 256-token cap. Vision tower/projector and output head
were frozen and CPU-offloaded. Base parameters stayed frozen without PEFT's
blanket FP32 embedding/head upcast. Exactly 3,620,864 LoRA parameters were
trainable. This custom short loop was execution-tested; a general distributed
Trainer/Accelerate training workflow was not.

Only three previously independently approved Step 2.11R engineering controls
were used, authenticated against commit
`b527cd8bdca174dce4d97f281933362d34c9285d`. These exposed, source-free
intent/panel controls are not new semantic training approvals or held-out tests.
Mistral's official finetuning validation mode encoded completed assistant targets;
prefix masking was checked against its normal user-message encoding. No samples
were truncated. Actual sequences were **34, 38 and 48 tokens**.

Exactly three optimizer reservations and completed updates were recorded.
Losses were 3.8293915, 2.3762581 and 2.7341945; these different short controls do
not establish learning quality. Adapter squared-change sum was 0.11634956.
Peak CUDA allocated memory was 6,129,920,000 bytes and reserved memory
6,190,792,704 bytes; sampled GPU use peaked at 5991 MiB. The maximum sampled
temperature was 51.87°C, minimum free system RAM 9,630,838,784 bytes, and load
plus three updates took 25.02 seconds. No OOM or fallback occurred.

Safety gates required at least 6 GiB free VRAM and 3 GiB free RAM initially;
monitoring stopped the owned probe at 85°C, low RAM or 1200 seconds. One lower
sequence/rank OOM fallback was declared but not used. A decimal-temperature
parsing defect was corrected during pre-execution instrumentation, before a
probe plan, model load or optimizer reservation. It was not a failed training
attempt. After the successful probe, no training was repeated.

No adapter was saved or deployed. Network access was disabled inside the probe.
The result demonstrates forward pass, finite backward gradients and actual
adapter updates. It does **not** demonstrate training at 256/512 actual tokens,
1797–2214 token evidence packets, full epochs, multimodal learning or better answers.
Text-only short-sequence QLoRA is technically GO; full Step 2.14 is conditional
on approved labels and a validated sequence/resource plan. Visual fine-tuning
remains NOT VALIDATED. If longer contexts cannot fit safely, keep this locked
base and investigate shorter task-specific supervised decisions or separately
approved compute; no alternative model or hosted training is activated here.

## Step 2.14 preparation, reproduction and preservation

`corpus/ministral_step214_plan.json` is a nonexecuting proposal. It specifies
assistant-target-only loss, small staged decisions, rank-eight Q/V adapters,
frozen vision, batch one, at most one epoch/200 updates, retention limits and
rollback. Every exported example requires independent content-bound approval.
Exact token limits must reject oversized examples. Base versus adapter must be
evaluated on the same newly frozen independent cases, with false refusals,
supported coverage, conditional and opportunity perspective scores, genuine
model decisions versus host vetoes, factual/source binding and safety gates.
No arbitrary accuracy improvement is promised. The original 43/48 and 30/36
scores remain historical context, not a matched NF4 baseline.

From the repository, set `PYTHONPATH=src;tests` in PowerShell. Ordinary checks:

```powershell
.venv/integration/Scripts/python.exe -m pytest -q
.venv/integration/Scripts/python.exe tests/replay_elite_release.py --offline
.venv/integration/Scripts/python.exe tests/smoke_ministral_specialization.py --preservation-only
.venv/integration/Scripts/python.exe tests/audit_ministral_specialization.py --offline-audit
.venv/integration/Scripts/python.exe -m compileall -q src tests
.venv/integration/Scripts/python.exe -m pip check
.venv/ministral-specialization/Scripts/python.exe -m pip check
```

Explicit source-authentication and tokenizer-only commands, without inference:

```powershell
.venv/integration/Scripts/python.exe tests/smoke_ministral_specialization.py --authenticate-local
.venv/ministral-specialization/Scripts/python.exe tests/measure_ministral_context.py --local-tokenizer-only
```

The isolated environment can be recreated with `py -3.12 -m venv`, the official
[PyTorch CUDA-wheel command](https://pytorch.org/get-started/previous-versions/)
for torch 2.9.1/torchvision 0.24.1/cu128, then
`training/ministral-probe-requirements.txt`. Do not install those packages in the
integration environment. The explicit `tests/probe_ministral_qlora.py
--execute-microprobe` entry point refuses an existing probe plan/result. It must
not be rerun or its ledger deleted to manufacture additional steps; the offline
audit authenticates the saved execution instead.

Authenticated checks covered six original multi-case contexts, dynamic screening
and exact panel subsets; all 44 original catalog references and three literature
citations bound correctly. Four literature editions/87 chunks/80 omissions,
the original numeric/source hashes, indexes, storyboard, five MCP contracts and
historical model outputs are unchanged. The original Netherlands–USA case remains
strict REJECT, benchmark NOT_ASSESSED. Preservation fingerprints cover 226
historical tracked files and 3400 historical private artifacts. The old 390-call
tournament replay reproduces its original audit and negative results offline.

All actual images, tokenizer comparison inputs, training weights and runtime logs
remain in ignored `.local_corpus/ministral_specialization/`. Only metadata and
project-owned fixture definitions enter Git. External restricted-data transfer
remains NOT_AUTHORIZED, scientific review REVIEW_REQUIRED, human review PENDING
and production adoption disabled. Hamzzah's sealed packet was not accessed.
The verification receipt records the actual regression outcome and commands.
The delivery check permits only this assignment's new feature branch in addition
to the original 15 remote heads; changed or missing historical heads still fail.
A focused verification-tool correction added this post-push distinction without
rerunning model inference or the training probe.
