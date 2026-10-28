# Hamzzah Step 2.24 handoff: offline repair and model-transfer checklist

28 October 2026. Repository: `Hadi212-sketch/TacticsCopilot`.

**Offline engineering checks are separate from model testing. No model was
loaded, inferred, trained or downloaded in this review.** Hadi's private
Step-114 artifact and diagnostic inputs have not been transferred. Model
testing is BLOCKED on their authorized availability, not on a demonstrated
model failure. The user requested a precise handoff checklist while they are
unavailable.

## Agreed scope and authenticated source

The user's revised scope is: test Hadi's latest actual saved model, repair
reproducible code/harness defects, deliver the findings/fixes, then remove the
temporary local assets created for this step. Retraining, new adapters, prompt
tuning, protected evaluation access and automatic integration are excluded.

The clean existing checkout was reused. Origin was verified as
`https://github.com/Hadi212-sketch/TacticsCopilot.git`. The fetched source branch
`hadi/step-2-24-multimodal-integrity-recovery` matched the supplied exact HEAD
`c2543a158df4a9de3a9d8f8da94cafcd42413d95`. The new branch is
`hamzzah/step-2-24-laptop-continuation`, directly based on that commit. No Hadi,
integration, main or original Hamzzah branch is edited or merged.

Steps 2.21–2.24 and their manifests establish the following **historical** facts:
Step-114 was saved in Step 2.22; Steps 2.23 and completed 2.24 produced no new
adapter. The interrupted WIP commit contains code, not a new trained model.
Step-114 is an unqualified research candidate. Its earlier safety, explanation,
position-only and source-overlap limitations remain unchanged. No historical
score becomes a new laptop result.

## What this laptop actually has

| Item | Observed locally |
| --- | --- |
| OS / CPU | Windows 11 Pro, 64-bit / Intel Core i9-13900H, 14 cores, 20 logical processors |
| GPU / driver | NVIDIA RTX 4060 Laptop GPU / 621.01 |
| VRAM | 8,188 MiB total; 7,956 MiB free at the explicit resource preflight |
| RAM | 66,805,624 KiB usable; 46,392,782,848 bytes available at that preflight |
| GPU state at preflight | 40.85 C; 0% utilization |
| Free C: storage | 578,473,631,744 bytes at inventory |
| Existing test Python | 3.14.3, `.venv/Scripts/python.exe` |
| Existing test dependencies | pytest 9.1.1; Shapely 2.1.2; Pillow 13.0.0; Matplotlib 3.11.2; statsbombpy 1.22.0; MCP 2.3.0 |
| Model runtime packages in that environment | torch, transformers, peft, bitsandbytes and accelerate NOT_INSTALLED |

The actual existing resource helper passed its 6,144 MiB free-VRAM, 8 GiB
available-RAM and below-83 C admission checks. This is **not** a model-load,
native-processor or inference-memory feasibility result. No CUDA toolkit or
PyTorch compatibility result is inferred from the NVIDIA driver.

Only the exact expected dependency paths below were checked for existence;
no broad private-directory or model-cache search was performed:

- `.local_corpus/balanced_recovery/adapters/step-114`: absent.
- `.local_corpus/football_specialization/adapters/step-087`: absent.
- `.local_corpus/balanced_multimodal/models/qwen`: absent.
- `.local_corpus/integrity_continuation_224/data-v5`: absent.
- `.local_corpus/integrity_recovery`: absent.
- `.venv/ministral-specialization/Scripts/python.exe`: absent.
- `.venv/integration/Scripts/python.exe`: absent.

Absence at those paths does not prove that assets cannot exist elsewhere.
The user confirmed they have not been transferred. Neither protected evaluation
directory was enumerated, inspected, hashed or used.

## Minimum handoff checklist for Hadi

This is the smallest package for **inference-only Step-114 diagnostics**. An
entire historical training archive and the proposed 108-example training set
are not prerequisites for this narrower request.

1. **Confirm the actual latest adapter.** Supply its model/revision, selected
   update, originating commit and genuine save/reload receipt. If it is still
   Step-114, provide the three files below through an explicitly authorized
   offline/local arrangement. If it is newer, supply its authentic provenance
   and hashes rather than silently reusing Step-114's identity.
2. **Provide the matching official foundation and processor.** Reuse a verified
   local copy, or separately acquire the exact pinned public revision later.
   Include the shard index, model/generation configuration, tokenizer assets,
   native processor configuration and actual chat template. A GGUF/Ollama
   conversion or a differently named checkpoint is not an equivalent adapter
   runtime. File hashes are already specified in
   `corpus/balanced_multimodal_foundation_manifest.json`, `models.qwen`.
3. **Provide a small approved diagnostic packet.** Include explicit source
   lineage, selected event/panel scope, gold-free questions, permitted evidence,
   corresponding source records/proofs and any required project-owned PNGs plus
   renderer/source/image hashes. For visual tests, mark allowed transfer of
   those particular images. Keep any permitted diagnostic answer references
   in a separate scoring-only packet unavailable to generation. Do not send
   the protected 64-question or 24-question packages, frozen final gold, or
   historical raw model responses as convenient substitutes.
4. **Provide the exact loading recipe.** Include environment/package freeze,
   Python ABI, NF4/double-quantization and BF16 settings, CPU FP32 head/embedding
   placement, attention compatibility/equivalence receipt, processor settings,
   prompt/schema/decoder version, token caps, seed and decoding settings.
   Use the genuine inference settings, not the optimizer settings. Hadi's
   historical model environment used Python 3.12 and PyTorch 2.9.1+cu128,
   Transformers 5.17.0, PEFT 0.21.2, BitsAndBytes 0.50.2, Accelerate 1.15.0 and
   Pillow 12.3.0. These were not installed or independently tested here.
5. **Approve an itemized transfer manifest.** For each allowed relative file,
   state bytes, SHA-256, origin, source/edition, permitted local use and transfer
   authorization. Keep it to an allowlist; do not zip the whole private corpus.
   Preserve source-rights restrictions. Transfer private contents offline or
   by another explicitly authorized route, not into this chat, GitHub or an
   external model. Git/source manifests authenticate expected identities;
   hashing an arbitrary replacement alone does not authenticate its origin.
6. **Authorize a separately identified diagnostic run.** Freeze the approved
   inputs, inference settings, small request/time budget and failure accounting
   before the first model request. No optimizer steps, warm-start search or
   retries of closed historical reservations. The existing all-phase campaign
   includes training and must NOT be launched for this inference-only task.

Step-114 identity from the committed Step 2.22 manifest:

| File or identity | Expected SHA-256 |
| --- | --- |
| `adapter_model.safetensors` | `8a88e2e029e7e08a3d9922d1ae20b38c35d0a5fb024f5c15088189980a158b1a` |
| `adapter_config.json` | `c881d0aabbaa8990db44457651d581a7b773eda8857d70556bcbb158859a98aa` |
| adapter `README.md` | `26970b295b127a0193dee22be9465ca2e6d07ac736d0904888ad1fe61cc9bee5` |
| Canonical loaded LoRA parameters | `0d92122130c81a4370b32f4e7c00245ec313be66af5cd0cc6b8bedf20f11381a` |

Foundation: `Qwen/Qwen3-VL-4B-Instruct`, revision
`ebb281ec70b05090aa6165b016eac8ec08e71b17`, historical asset-manifest ID
`9da413296ff61eb401b875799b3612791532cbef867c045dfb4eed5f931906b5`.
The two original shard hashes are
`30a01a0556622645a3cce87b655bbbbbc1f170c196099f1b666c93202c3339a9`
and `046296a2a387efb43b0c997d5833c789604d168834f6e0d3064bf7bb13d002a6`.
These are expected references, **not newly authenticated local weights**.

The file hash and parameter hash are different checks. The existing
`run_balanced_multimodal.adapter_hash` hashes the mapping of loaded parameter
names containing `lora_` to hashes of their contiguous, flattened raw tensor
bytes, serialized using the existing sorted canonical JSON fingerprint.
Do not compare that result to a safetensors file SHA or rename parameters to
force agreement. Verify both after a compatible, offline, nontrainable load.

Step-087 is optional for this latest-model diagnostic task. It is required only
if a separately agreed historical multi-adapter comparison is requested.
Historical private training/screening archives are needed for exact historical
replay, not to pretend a small new diagnostic run reproduces that experiment.

On Hadi's original machine, from the repository root, this read-only command
produces the three-file adapter inventory without loading a model. It is a
proposed owner command, not a command executed against unavailable files here:

```powershell
$adapter = Join-Path (Get-Location) '.local_corpus/balanced_recovery/adapters/step-114'
foreach ($name in @('adapter_model.safetensors', 'adapter_config.json', 'README.md')) {
    $file = Join-Path $adapter $name
    [pscustomobject]@{
        File = $name
        Bytes = (Get-Item -LiteralPath $file).Length
        SHA256 = (Get-FileHash -Algorithm SHA256 -LiteralPath $file).Hash.ToLowerInvariant()
    }
}
```

Send the safe inventory and permission decision first. Keep any authorized
binary transfer separate; do not attach private artifacts to the conversation.

## Reproduced engineering defect and narrow repair

`tests/run_integrity_campaign.py` opened
`phase_receipts/qualify-base.log` without creating `phase_receipts`. A normal
new campaign therefore failed before launching its first child. Directory
setup, log-open and missing-interpreter failures also escaped the failure
receipt path. A pre-existing `closed.json` alone did not block a new start.

Nine independently specified temporary/mocked lifecycle controls reproduced
**eight failures and one pass** against the original code. The repair:

- Creates the log directory before opening any phase log, retaining exclusive
  log creation and preserving existing log bytes.
- Refuses an already closed campaign before creating a start marker.
- Writes a STOPPED_NO_RETRY receipt for ordinary directory/log/interpreter
  startup exceptions, identifying the phase and error class without copying
  private exception text. The consumed start marker is retained.
- Preserves nonzero-child and timeout failure handling. Only the owned mock
  child is terminated/killed in timeout controls.

All nine controls pass after repair. The complete success-path control mocks
all ten subprocess launches; it executes **no model or training process**.
Cases also cover invalid plans, closed runs, duplicate launch prevention,
exclusive logs, directory conflicts, missing interpreters and timeout escalation.
This is harness evidence, not football/model correctness. No thresholds,
semantic selector, official geometry, claims, five MCP tools, frozen plan or
historical receipt was changed. Hadi must include the repaired source hash in
any genuinely new authorized plan; never edit an old frozen plan to match it.

This does not certify the campaign as production-ready or handle every possible
machine/power/interruption/filesystem failure. The old hard-coded interpreter
paths remain; a compatible environment must be explicitly configured before
any future execution. No new inference-only harness is fabricated while its
required inputs are unavailable.

## Verification and limits

The first focused run passed **204 existing integrity/grounding tests**. The
final complete offline suite passed **2,613 tests plus 283 subtests**, with
zero failures, errors or skips, in **515.39 seconds**. This includes the nine
new lifecycle tests; unittest cases are already included in the main count.
All 275 Python source/test files compiled with syntax warnings treated as
errors, and `pip check` found no broken requirements. The other 432 tracked
files from the 433-file starting tree are unchanged after Git line-ending
normalization; only the intended campaign script differs.

The initial long-path full run had 2,575 passes, five failures, 33 errors and
283 passing subtests in 299.94 seconds. Every one of the 38 nonpassing traces
contained Windows path-length evidence. Those 38 tests then passed in 159.20
seconds under the short prefix before the complete successful rerun. No source
assertion was weakened or skipped to address this environment mistake.

The final regression, syntax and dependency results, timestamps,
commands and source fingerprints are recorded in
`corpus/hamzzah_step224_offline_review.json`. Test totals are not added across
reruns or to already included unittest cases. The historical 2,566/283 result
is not substituted for this laptop's actual result.

Reproduction from the repository root, using the existing test environment:

```powershell
$env:PYTHONPATH = 'src;tests'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:HF_DATASETS_OFFLINE = '1'
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider tests/test_integrity_campaign_lifecycle.py
# Full Windows run: reserve a NEW short fixture root; never reuse another run.
$qa = 'C:\tc224-repro'
if (Test-Path -LiteralPath $qa) { throw 'Choose a fresh, short temporary root.' }
New-Item -ItemType Directory -Path (Join-Path $qa 'scratch') | Out-Null
$env:TEMP = Join-Path $qa 'scratch'
$env:TMP = $env:TEMP
$env:TMPDIR = $env:TEMP
$env:MPLCONFIGDIR = Join-Path $qa 'mpl'
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp (Join-Path $qa 'p') --junitxml (Join-Path $qa 'results.xml')
.\.venv\Scripts\python.exe -m pip check
```

Real Step-114 numerical accuracy, visual accuracy, position-only correctness,
combined reasoning, explanation faithfulness, strict model safety, false
refusals and latency are all **NOT_RUN** here. No native processor/raster check
against the missing private package, full historical score replay, actual
adapter load/hash or new human football review is claimed. No 108-case dataset
count is independently established. Protected evaluations remain untouched;
all prior benchmark, rights and unqualified-model decisions remain intact.

## Delivery and cleanup

Only the narrow harness correction, nine synthetic tests, this source-safe
checklist/report and an aggregate verification receipt belong in the commit.
No PR, merge, new adapter, private source archive, response, image, weight,
credential or unapproved environment is delivered. Verify the remote SHA and
all intended remote file contents before cleanup.

All new test logs, JUnit receipts, synthetic temporary fixtures and plot-cache
files are confined to two freshly created, step-specific temporary roots.
The first full run used a long OS-temp prefix and encountered Windows path
length errors in fixture copying. A dedicated short root, `C:\tc224qa`, is used
for the corrected test environment; no Windows/system policy is changed.
After the safe aggregate receipt and code handoff have been independently
verified on GitHub, remove only those exact roots after checking their resolved
paths and contents. No pre-existing environment, shared cache, private corpus,
protected evaluation or repository is a deletion target. The committed code,
checklist and aggregate test evidence remain available in Git. No model files
were downloaded, so none need deletion.

**NEXT ACTION:** Hadi supplies/authorizes the minimal allowlisted Step-114
package above. Authenticate it before installing a separate compatible model
environment or scheduling bounded, inference-only diagnostics. The successful
offline repair does not authorize the existing training campaign.
