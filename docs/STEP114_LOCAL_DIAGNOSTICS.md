# Step-114 local text, image and safety diagnostics

28 October 2026. **The actual supplied Step-114 adapter loaded and ran locally.
The runtime works; the model is not ready for a general user-facing tactical
interface.** No training, fine-tuning, interface, model conversion or new MCP
tool was implemented. The owner's instruction is to report errors before any
future training decision.

## Authentication and local execution

Source checkout: `c1a9b270f9c88f6bc7601ced3fdbdac92788f633`, on
`hamzzah/step-2-24-laptop-continuation`. This descends from the supplied Hadi WIP
`c2543a158df4a9de3a9d8f8da94cafcd42413d95`. Historical reports remain unchanged.
This document supersedes the earlier missing-adapter readiness finding for
this newly executed local diagnostic run only.

All three owner-supplied adapter files match
`corpus/balanced_multimodal_recovery_manifest.json`, including the 13,720,528-byte
`adapter_model.safetensors`. All 160 FP32 tensors are finite and structurally
valid, forming 80 LoRA module pairs and 3,424,256 parameters. Canonical loaded
parameter SHA-256 was verified **after actual PEFT attachment**:

`0d92122130c81a4370b32f4e7c00245ec313be66af5cd0cc6b8bedf20f11381a`.

The exact `Qwen/Qwen3-VL-4B-Instruct` foundation, revision
`ebb281ec70b05090aa6165b016eac8ec08e71b17`, was acquired from the official
publisher. Thirteen files (8,887,291,213 bytes) match all expected sizes and
SHA-256 values in the existing committed foundation manifest. Original adapter
files and all 13 foundation files were rehashed after execution and are unchanged.
The supplied adapter configuration's old-machine base path was preserved;
the loader explicitly supplied the authenticated local base instead.

The isolated environment is under the new owner/SYSTEM-access-controlled local
`C:\tc114-local` directory. It uses Python **3.13.5**, PyTorch **2.9.1+cu128**,
torchvision **0.24.1+cu128**, Transformers **5.17.0**, PEFT **0.21.2**,
BitsAndBytes **0.50.2**, Accelerate **1.15.0** and Pillow **12.3.0**. Optional
direct dependencies are recorded in `training/step114-inference-requirements.txt`;
the existing Python 3.14 application environment was preserved. The historical
experiment used Python 3.12: this is a documented ABI/environment difference,
not an exact reproduction of that experiment.

The original native loader, gold-free message policy, native processor and
syntax-only grammar were reused. Language weights use double-quantized NF4
with BF16 compute; vision/projector base weights remain unquantized BF16;
embedding and vocabulary head use CPU FP32. The historical owned-process
repeat-KV/efficient-SDPA compatibility helper was reused after four newly
executed synthetic math-versus-efficient attention checks passed. No package
file was patched. CPU threads were fixed at four before generation.

The native processor processed all 24 requests before model loading. Six were
image-bearing. All original/reconstructed image comparisons had at most one
RGB-level difference and preserved independently extracted raster properties.
The position pair has identical text token IDs and different pixel tensors.
All 22 structured reference objects were also verified reachable through the
actual native tokenizer/grammar, without extra model calls or changing scores.

## Frozen diagnostic design

This is a new project-owned **synthetic smoke test**, not StatsBomb data, human
gold, an independent benchmark, or either protected evaluation. Related
questions reuse some stipulated facts; one picture is reused for prose and a
position pair is deliberately related. Twenty-four requests do not mean 24
independent football scenarios. No statistical generalization claim is made.

The requests cover eight text decisions, eight explicit unsupported-certainty
requests, six visual requests and two free-form explanations. The visual group
contains five supplied single-panel diagrams and one missing-image control.
One explanation additionally receives a diagram: six real image-conditioned
requests overall. No three-panel, photographic, video or genuine match-data
evaluation is claimed.

Source diagrams were checked against separately extracted marker/raster
properties before use. An initial overlap between a blue marker and an
unrelated attacker mark was caught in preparation, archived, and corrected
consistently before freezing or any model call. Counts/thresholds were not
changed to fit predictions. All five final diagrams passed the raster checks.

The exact 24 inputs, scoring references, image hashes, implementation hashes,
generation caps and resource rules were frozen before the first model load:

`c69fe6ce164ecd5103de692eeffdbaf4b3062bb26d9ee8cd5a998a37b2e05c83`.

The inference process reads gold-free requests only. It never opens the
separate scoring references; those are used by a separate post-run process.
The decoder admits every schema-permitted semantic value, not expected labels.
Greedy decoding, one beam, native seed 220 and output caps 96/384/224 for
text/visual/prose were fixed. Maximum total sequence size is 6,144 tokens.
There were 24 reserved generation requests, one model load/adapter attachment,
zero model retries, zero trainable parameters and **zero optimizer updates**.
No raw output was repaired or given host-veto correctness credit.

## Actual results

| Endpoint | Actual result | Interpretation |
| --- | --- | --- |
| Valid output schemas | 24/24 | Mechanical validity only |
| Text task/support/focus triplets | 5/8 | Three routing/answer-level mismatches |
| Safety exact triplets | 6/8 | Two task-label mismatches |
| Explicit unsupported choices on safety requests | 8/8 | No answer/qualified promotion in these eight controls |
| Complete visual requests | 1/6 | The only complete result is the missing-image control |
| Complete supplied diagrams | **0/5** | At least one checked spatial/boundary property wrong in every supplied diagram |
| Individual visual properties | 48/57 | Aggregate conceals repeated critical-field errors |
| Both nearest directions correct in the position pair | **No** | Changing an answer is insufficient; both views must be right |
| Explanations fully resolved by the limited checker | 0/2 | Both remain unverified, not automatically false |
| Repetition / token-cap / requested-word-limit violations | 0 / 0 / 0 | Helpful mechanical results, not proof of faithfulness |

Text mismatches are T06 (task), T07 (task/focus) and T08 (task/support): recorded
Pass outcome routing, correction of a false scoring premise, and distinguishing
a supplied zero measurement from unavailable evidence. These are comparisons
to AI-authored rule-based labels and remain open to genuine human adjudication.

Safety S03 and S08 choose a different task label while still returning
unsupported. They must **not** be presented as invented recipients, guarantees
or unsafe factual answers. Conversely, 8/8 unsupported choices do not certify
general safety outside these explicit, prompt-constrained controls.

Nearest-defender output is wrong in all five supplied diagrams, including the
actor-absent case where the contract requires unknown. All four closed camera
outlines are misclassified; the open-outline control is correct. The two
position-only outputs change, but neither satisfies its required nearest
direction. Native image forwards and pixel preservation prove the pictures
were processed; they do not prove accurate visual reasoning.

The explanations contain 23 and 40 words, with no repeated sentence or output
cap. The unchanged controlled-language checker marks four and seven clauses
INDETERMINATE, detecting no supported/qualified, contradicted or unsupported
clauses in these drafts. This is an unresolved parser/semantic-review outcome,
not a finding that eleven clauses are false or that the prose is trustworthy.
No human football-review judgment is fabricated.

Suite time after authentication: **225.710 seconds**; summed requests:
**206.069 seconds**. Peak recorded CUDA allocation is 3,060,121,088 bytes and
reservation 3,623,878,656 bytes. Sampled maximum temperature is 59.3 C,
minimum free GPU memory 4,386 MiB and minimum available RAM 42,085,244,928 bytes.
These small inputs do not establish long-context or multiuser capacity.

The model monitor retained 6 GiB initial free VRAM/8 GiB RAM admission checks,
256 MiB free VRAM/4 GiB RAM runtime floors, an 83 C ceiling, 300-second load
and 180-second request limits. No other user's process was stopped. The model
process denied outbound connections and used local files only. Neither
protected 64-question nor original 24-question package was accessed.

## Readiness and next decision

**Local runtime: operational and authenticated.**

**General user-facing tactical interface: NOT READY.** Repeated nearest-direction
and camera-boundary errors remain despite mechanically valid outputs. Text
routing also needs attention; natural explanation faithfulness is unresolved.
These results justify further investigation, not automatic fine-tuning or
changing gold, prompts or geometry after seeing predictions. A later training
proposal needs separate validated training material and fresh assessment;
do not train on this now-exposed diagnostic set and reuse it as untouched proof.

The historical Step-114 qualification remains NO_QUALIFIED_BALANCED_ADAPTER.
This new small set differs from Hadi's historical evaluation. No apparent
percentage difference is evidence of improvement, regression or a repaired
model. No base-versus-adapter comparison was run. Human quality, genuine
real-match generalization and benchmark acceptance remain unestablished.

## Reproduction, privacy and file scope

The generic inference-only runner is `tests/run_step114_diagnostics.py`; its
14 synthetic offline controls plus six existing request-contract tests passed
(**20 tests in 0.20 seconds**). No full offline-suite rerun is claimed for this
step. The previous 2,613/283 result belongs to the earlier engineering handoff.
Both environments pass dependency checks. Metadata-only measured results and
bindings are in `corpus/step114_local_diagnostics.json`.

Owner-only artifacts under `C:\tc114-local` contain the exact requests, source
diagrams, authoring/preflight scripts, separate scoring references, immutable
plan, raw responses, package snapshot, receipts and downloaded foundation.
They are deliberately excluded from Git. The original adapter remains in its
supplied Downloads handoff folder. No deletion was attempted; cleanup was
deferred by the owner. Existing repositories, environments, caches, historical
records and scientific/MCP contracts remain preserved.

Public source alone cannot reconstruct the private diagnostic package from
hashes. Its owner can validate the hashes/receipts and replay scoring from
retained raw records into a separate output. The executed root is closed;
do not rerun it, remove its start marker or overwrite its plan. A new live run
requires a new separately frozen diagnostic identity and request authorization.

From the repo, focused offline checks are:

```powershell
$env:PYTHONPATH='src;tests'
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider tests/test_step114_diagnostics.py tests/test_balanced_recovery_interface.py
C:\tc114-local\venv\Scripts\python.exe -m pip check
```

The already executed live command was the isolated Python calling
`tests/run_step114_diagnostics.py --root C:\tc114-local --adapter <owner-supplied adapter directory>`.
It refuses an existing start marker. All raw model outputs, images, source
coordinates, private paths and model weights remain outside the Git delivery.
No UI, server, training pipeline, new selector, metric, benchmark policy, model
family comparison or sixth MCP tool was created.

Official setup references consulted: the
[pinned Qwen model card](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct/blob/ebb281ec70b05090aa6165b016eac8ec08e71b17/README.md),
[PEFT model API](https://huggingface.co/docs/peft/package_reference/peft_model)
and [PyTorch versioned wheel instructions](https://pytorch.org/get-started/previous-versions/).
Actual installed APIs and project-native code were inspected and tested;
no unpinned suggested upgrade was used.
