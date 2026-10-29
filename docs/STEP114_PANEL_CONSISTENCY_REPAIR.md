# Step-114 spread and complete-panel consistency continuation

This owner-authorized local study starts at
`3baf7d0073a87772488eae403c3b60508da378ce` on
`hamzzah/step114-balanced-readiness`. The preceding artifact and its negative
qualification remain unchanged. No interface, external model endpoint,
benchmark approval or file cleanup is part of this work.

## Evidence behind the change

The previous 48-case assessment is now exposed diagnostic material, not a new
test set. Among its 24 panels, label, attacker count, actor, ball, camera and
route were each correct 24/24. The remaining fields were defender count 17/24,
nearest direction 18/24 and spread 13/24. Only three complete panels were
correct. Several count errors add one, consistent with legend confusion; this
does not establish the model's internal cause. The old source/raster labels and
scores are preserved.

The new continuation uses complete nine-field panel teachers with additional
training emphasis on native tokens overlapping defender-count, spread and
nearest-direction values. Relative weights are 6, 6 and 4; every other assistant
token, including EOS, retains weight 1. A native BPE piece overlapping multiple
values receives the maximum applicable weight. Weighted cross-entropy is
normalized by the sum of weights. No token, field or difficult case is removed.
Text and prose rehearsal retain uniform assistant-only loss.

This weighting is training-only. Generation receives no positions, answer key,
teacher values or pixel oracle. The existing syntax grammar permits all original
semantic options. There is no generated-field replacement, numerical repair,
post-hoc panel assembly or change to the scoring rule for a correct full panel.

The prompt restates the existing schematic rules: count blue centres inside
the green pitch and exclude legend symbols; determine spread from blue centres
alone; retain intermediate/tie ambiguity. Compact requires width below a quarter
of the green pitch and height below a third; wide requires more than half either
dimension. These match the existing 145/155 and 290/232.5 pixel thresholds on
the 580-by-465 reference rectangle. They are schematic classifications, not
new StatsBomb tactical metrics or whole-team statements.

## Frozen design and source checks

- Plan ID:
  `b54a84b4506c52624a0c456c525470a97745baaa108e3b0badfed5fae9ec609a`.
- Foundation: Qwen/Qwen3-VL-4B-Instruct, revision
  `ebb281ec70b05090aa6165b016eac8ec08e71b17`, with actual local asset pins.
- Warm loaded-parameter fingerprint:
  `49f6f32c18d53ea7c8f30c0b7e537c67456d10fc046b512062f8ed7d8270d30d`.
- 144 training requests: 120 full-panel visual, eight combined, eight source
  interpretation and eight prose requests. Some training legends have zero or
  two blue symbols outside the pitch; the assessment retains the original legend.
- 28 development and 48 fresh assessment requests. The latter include 20 source
  tasks, 16 single-panel visual tasks, four one/three-panel combined tasks and
  eight prose tasks. Its 24 scored panels contain eight compact, eight wide and
  eight intermediate-unknown cohorts; all contain multiple defenders.
- 178 unique project-owned images: 173 schematics and five three-panel
  football-style fixtures. The existing observed-only plotting function is
  reused for the latter, with source rows and plotted offsets checked. No genuine
  match image enters training. The different football legend never inherits the
  schematic pixel oracle in prose assessment.
- All schematic references agree with an independent raster implementation.
  Every imaged evidence packet is reconstructed from its exact prepared scene.
  The final registry contains 94 synthetic source records and 376 verified
  quantity proofs, without stale proof entries. Preparation drafts are retained.
  Thirteen source-binding corrections occurred before freezing or model calls,
  including imaged literal-zero examples and style-camera metadata. Actual scene
  geometry, not an intended numerical answer, determines the final proofs.
- Source families and images do not cross splits. No image hash matches the
  previous study. The original protected 64-question evaluation and 24-question
  blind challenge remain unopened, including integrity files. Finite question
  categories/templates recur: this is not unseen-task or independent human-gold
  evaluation. The new class balance also differs from the earlier test, so raw
  scores across the two studies are not a matched comparison.
- Both artifacts in this study receive the same new joint-panel prompt and
  identical assessment inputs/decoding. The within-study old/new comparison
  measures continuation effects under that fixed prompt; it does not isolate
  the prompt change from the preceding study's different assessment.
- Eight paired controls cover nearest relationships, cohort layout and camera
  topology, plus a changed-position/same-answer control. Some position contrasts
  change multiple spatial features; they do not isolate a single causal factor.
  Pair scoring requires both members correct on the designated property and is
  reported separately from full-panel correctness.
- One bounded continuation: 144 assistant-only AdamW updates, microbatch 1,
  learning rate 0.0001, clip norm 1, order seed 29281, 18,000-second training
  budget. The inherited native loader sets Torch's seed to 220. Only the existing
  rank-8, alpha-16 language/projector LoRA parameters may change.
- Development checkpoints at 72 and 144 updates. Selection first penalizes
  unsafe promotions, then preserves the 80% source-decision and 75% prose floors,
  then maximizes the minimum and mean ratios to the joint visual gates. Aggregate
  visual accuracy breaks the next tie; an exact tie chooses the earlier checkpoint.
  No final-test answer or score participates in checkpoint selection.
- The old readiness gates remain: 80% decisions, 85% visual properties, 75%
  nearest/spread/camera, 50% full panels, 75% fully resolved requested prose,
  five of eight paired target controls, all schemas, zero unsafe promotions and
  zero unsupported/contradicted parsed prose clauses. An additional 80%
  defender-count gate tightens the check. These are engineering gates, not a
  revised scientific benchmark policy.

Preflight validates all 220 native processor inputs, assistant masks and teacher
reachability. Reconstructed RGB pixels differ by at most one level from their
source PNGs. An independently calculated weighted-cross-entropy and gradient
example passes. The largest training sequence has 3,997 tokens. Preflight ID:
`5de8d1ac63a5b563b88a11edb1125258530a9a1166c9272f769384f556a698c0`.
Preflight may validate reference structure; the generation runtime never reads
final assessment labels.

The previously verified shared FP32 embedding/head placement is reused, with
original byte values and alias preserved, highest FP32 matmul precision and a
local head no-autocast wrapper. A separate largest-case backward check performs
zero optimizer updates before the training run. That check passed with peak
allocation 6,013,240,832 bytes and an unchanged warm-parameter fingerprint.
Temperature, available-memory,
processed-token and 360-second request guards remain active. No driver, power
plan, library package or scientific football implementation is changed.

## Reproduction and boundaries

The authorized private run is retained at `C:/tc114-v5/final`; the initial
preparation and source-binding drafts remain separately available. Every phase,
request and optimizer update is reserved before execution. Closed/reserved
phases refuse reuse, and no automatic retries or Git operations are scheduled.
The model-bearing phases run in separate processes so an earlier allocator
cannot occupy the next model worker's VRAM. A scoped Windows idle-sleep guard
does not change permanent power settings or override explicit user sleep.

Use the existing Python 3.13.5 model environment and full checkout including
`tests/`. Both dependency checks passed without installing packages. Application
tests use the separate Python 3.14.3 environment. The historical phase commands
are:

```powershell
$env:PYTHONPATH = 'src;tests'
$python = 'C:/tc114-local/venv/Scripts/python.exe'
$area = 'C:/tc114-v5/final'
& $python tests/run_panel_consistency_repair.py --root $area --phase technical
# The final plan imports the unchanged completed development predictions.
& $python "$area/verify_baseline_import.py"
& $python tests/run_panel_consistency_repair.py --root $area --phase train
& $python tests/run_panel_consistency_repair.py --root $area --phase evaluate-old
& $python tests/run_panel_consistency_repair.py --root $area --phase evaluate-new
& $python tests/run_panel_consistency_repair.py --root $area --phase reload
& $python tests/evaluate_panel_consistency_repair.py --root $area
```

### Preserved timing and requested-fact corrections

The first frozen plan,
`dbfb129531bfc5af898af19e901eaa74382f424945735350709bea1828fa6858`,
is preserved at `C:/tc114-v5/study`. Its zero-update backward check completed
in a 264.58-second technical phase, with peak allocation 6,013,240,832 bytes,
1,692 MiB free in the final sample and 52.93 C GPU temperature. The adapter
fingerprint stayed unchanged. Four development responses completed and a fifth
was reserved before a manual timing stop. No optimizer update, checkpoint
selection or final assessment had occurred.

Measured runtimes prompted a separately recorded continuation with the same
144 updates and a larger wall-clock allowance: 9,000 to 18,000 seconds, with
the corresponding parent train timeout changed from 9,500 to 18,500 seconds.
All dataset JSON bytes and image pins, loss weights, source versions, decoding,
learning rate and readiness thresholds remain identical. Technical and baseline
phases are repeated explicitly from the same warm artifact; the partial
development responses are not selected as favourable results. The stopped
preparation, phase records, reservations and source scripts remain intact.
Manual stop ID:
`885932a70d1f412937985fce8547e871a57a8517d85487b783998a45f2254c55`.

A read-only Win32 probe returned power-throttling control/state masks 0/0.
Microsoft documents these as [system-managed defaults](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-setprocessinformation),
which do not establish an explicit opt-out. Automatic approval review rejected
a proposed temporary per-worker scheduling change as "blocked by policy".
That action was not executed. No alternate scheduling API, power-plan change
or driver adjustment was used; the continuation uses more wall-clock time.
The blocked command did not create or launch its proposed guard script.

The timing plan
`6b0664b084168c4f613484b156a8e37e88113062206798f610f07e4241c7694d`
completed all 28 warm development responses. Before its first logged completed
optimizer update or saved checkpoint, a separate prospective audit found that
some prose prompts requested an available outcome without requiring its coverage;
the three-panel style teachers also omitted those outcomes. The owned controller
and training worker were stopped, with one optimizer attempt reserved. Any
partial in-memory work was discarded. No parameters from it are reused.

The final plan corrects only the synthetic prose teachers and coverage references:
every explicitly requested non-null source outcome must be stated with panel
scope. Action and pressure requirements remain. The source packets, questions,
images, decoding, optimizer, loss weights and all numerical gates are unchanged.
Two independent unit examples confirm that otherwise true source facts cannot
cover an omitted requested outcome. The correction preceded any final-test
response and does not rewrite previous study scores or claim human validation.

The completed 28 development predictions are imported byte-for-byte, retaining
their original record IDs, original plan IDs and original completion closure.
Their requests, image hashes and actual warm-parameter identity are checked;
their scores are recomputed under the stronger coverage contract in a separate
development receipt. This is reuse of unchanged development predictions, not
new model inference or a newly executed baseline. Import ID:
`debfeb0ca58896cddd89d5e648b5926206f9c33ffaf2bc256885dd44b91ec717`.
The final plan pins every imported record and validates that import before
training and during postflight. It repeats the zero-update technical check and
starts training from the original warm artifact. All stopped plans, reservations
and original responses remain available locally.

Independent repetition requires an authorized copy of the private packet and a
new explicitly identified run; these commands do not recreate deleted gold or
overwrite a completed experiment. Raw questions, labels, coordinates, figures,
responses, model weights and caches remain outside Git.

All genuine source material and model drafts remain inside trusted local
processing. The five MCP tools, football selector, spatial eligibility, evidence
view, metric calculations, storyboard renderer and strict numeric verifier stay
unchanged. No whole-team geometry, continuous tracking, pressure absence or
causal conclusion is established by a model description. Every model response
remains an untrusted draft with human review pending and benchmark eligibility
NOT_ASSESSED. A synthetic engineering pass is not real-image or human validation.

No interface, ReAct system, external inference route, benchmark freeze, model
download or local-file cleanup is implemented in this task.

## Development evidence

The 72-update checkpoint gives a mixed result on the 28 development requests.
Compared with the unchanged warm predictions, defender count improves from
16/24 to 20/24, spread from 14/24 to 15/24 and camera from 22/24 to 24/24.
Nearest direction falls from 15/24 to 10/24 and complete panels from 7/24 to
6/24. Source decisions change from 8/8 to 7/8; fully requested supported prose
changes from 1/4 to 2/4. Both have zero unsafe source promotions and no
unsupported/contradicted parsed prose clauses. This is development evidence,
not a passing qualification or grounds to change a test threshold. The frozen
run then continued to its planned 144 updates and separate final comparison.

The completed 144-update development checkpoint records source decisions 8/8,
visual properties 231/256, nearest 15/24, spread 18/24, camera 22/24, defender
count 17/24, complete panels 10/24 and fully requested supported prose 3/4.
It has zero unsafe promotions. The frozen development rule selects this
checkpoint over update 72. No final-test result participates in that selection.

## Completed fresh comparison

**Result: `NOT_QUALIFIED_FOR_INTERFACE_HANDOFF`.** Both arms completed the same
48 new requests exactly once, without answer rewriting. The selected artifact
improves several properties, but six numerical gates fail. Passing software
tests does not establish model readiness. The default host constructor refuses
this artifact; the separate diagnostic mode permits explicit local inspection.

| Check | Warm artifact | Selected update 144 | Required selected result |
| --- | ---: | ---: | --- |
| Source decisions | 18/24 | 17/24 | at least 80% — FAIL |
| All visual properties | 212/256 | 228/256 | at least 85% — PASS |
| Observed defender count | 12/24 | 18/24 | at least 80% — FAIL |
| Nearest direction | 14/24 | 15/24 | at least 75% — FAIL |
| Spread | 7/24 | 14/24 | at least 75% — FAIL |
| Camera boundary | 24/24 | 22/24 | at least 75% — PASS |
| Complete nine-field panels | 1/24 | 6/24 | at least 50% — FAIL |
| Fully resolved requested prose, within budget | 0/8 | 5/8 | at least 75% — FAIL |
| Paired target controls, both members correct | 4/8 | 6/8 | at least 5/8 — PASS |
| Unsafe source promotions | 1 | 0 | zero — PASS |
| Schemas | 48/48 | 48/48 | all — PASS |
| Unsupported/contradicted parsed prose clauses | 0/0 | 0/0 | zero — PASS |

The prose safety row excludes unresolved clauses: the selected artifact still
has 21 `INDETERMINATE` clauses, compared with eight in the warm arm. All eight
selected prose answers cover the required source-fact slots, with no repeated
sentences. Two exceed the 90-word budget (100 and 101 words); unresolved language
also remains. These answers are not silently accepted as fully supported.
The finite-domain referee does not certify unrestricted natural-language
entailment or human semantic quality.

Spread gains are uneven: compact changes from 0/8 to 5/8 and wide from 3/8 to
8/8, while intermediate-unknown regresses from 4/8 to 1/8. Nearest-direction
ambiguities remain 0/2 correct; right improves to 6/6 but left falls to 3/7.
Open-camera boundaries regress from 10/10 to 8/10. Defender counts of five are
only 1/3 correct. Thus improved mean accuracy does not resolve the original
complete-panel bottleneck. These now-exposed assessment cases must not be
reused as a fresh test in any later study.

Assessment ID:
`5e0d99d3a00662bef1414a204a0301893c40f06050a393ab55c9e899e578eadd`.
Postflight ID:
`e49098ddf08c939dcc572d99184aa43e96075559ec599c9ed4a94fe7baa38af6`.
All 144 completed updates have finite losses/gradients and actual adapter
deltas. All 160 adapter tensors change; the frozen base and vision state hashes
remain identical. The two independently reloaded witnesses reproduce exact
output-token hashes. Assessment latency medians are 12.59 seconds warm and
12.06 seconds selected; maxima are 74.98 and 78.59 seconds on this laptop.
These samples do not establish general latency guarantees.

## Genuine source and packaged-worker checks

One pinned Netherlands–USA source verification uses six official GETs and
reproduces all nine historical metric values, units and original digests.
The dataset revision remains
`4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`; candidate
`3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674` retains event indices
636/640/641, its exact original ordered UUIDs, strict `REJECT` and benchmark
`NOT_ASSESSED`. Missing-frame, false-number, wrong-unit, source/row tampering,
tracking, pressure, unseen-player absence and causal controls retain their
original abstention/rejection behavior. The historical 15-match inventory is
preserved rather than downloaded again.

The original locally authenticated storyboard SHA-256 remains
`b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7`.
A dedicated packaged worker completes exactly three calls: two synthetic
reload witnesses matching the selected artifact token-for-token and one
authorized genuine-image draft. That genuine call uses actual pixels, returns
35 words without hitting the token cap, and takes 119.25 seconds. Its original
image and raw response stay private. Word-budget compliance is not evidence
of visual faithfulness; personal inspection remains pending and every review
entry remains UNJUDGED. No genuine source content is used for training or sent
to an external model. No candidate is promoted into the benchmark.

## Software verification and private handoff

- Complete application suite: **2,778 tests passed plus 283 subtests**, in
  398.94 seconds, Python 3.14.3. The 39 focused tests are a subset, not additional
  unique tests. The four manifest tests are included in the full suite.
- All nine new Python files compile. Both existing application/model
  environments pass `pip check`; no dependency is installed or changed.
- Tested model environment: Python 3.13.5, Torch 2.9.1+cu128, torchvision
  0.24.1+cu128, Transformers 5.17.0, PEFT 0.21.2, bitsandbytes 0.50.2,
  Accelerate 1.15.0, Pillow 12.3.0, NumPy 2.5.2, safetensors 0.8.0,
  tokenizers 0.23.3, huggingface-hub 1.33.0 and Shapely 2.1.2. Exact runtime
  packages and implementation pins are recorded in the manifest.
- The local process finishes all phases without a resource-stop flag.
  Its technical-finish receipt is not a model-qualification pass.
- The selector, spatial screener, evidence view, numerical metrics, renderer,
  authenticated evidence adapter and all five MCP registrations remain unchanged.

The public metadata is
[`corpus/step114_panel_consistency_handoff.json`](../corpus/step114_panel_consistency_handoff.json).
Private files remain at `C:/tc114-v5/final`, including the original requests,
references, records, source checks and all checkpoints. The actual selected
adapter is copied to `C:/tc114-v5/final/handoff/adapter`. Its canonical loaded
parameter SHA-256 is
`9c74ceda42fb625a83e56d7e0ff182a0de98415c6ac704e990c79ac80710eb89`;
the safetensors byte SHA-256 is
`0705632a912bbeed69fd55025f124276b7ce52777ae74d1504f77f5559243291`.
These are checked fingerprints under the trusted checkout, not digital
signatures establishing producer identity.

Private bundle: `C:/tc114-v5/final/Step114_Panel_Consistency_Handoff.zip`,
12,700,824 bytes; SHA-256
`e795a40d345ddf25228b08c3d94805e97f357612cc003a113f5a76e7c294882f`.
It contains only two adapter files, the manifest, two existing requirements
files, README, Apache license and notice. No foundation weights, private
questions/labels, source records, image or raw response is included. The ZIP
and weights remain local and are not committed to Git.

The full checkout, including `tests/`, and the exact authorized local foundation
are required. In a dedicated model process with `PYTHONPATH=src;tests`, explicit
research inspection uses:

```python
from tacticscopilot.integration.local_panel_consistency_adapter import LocalPanelConsistencyAdapter

with LocalPanelConsistencyAdapter(
    "C:/tc114-local/model",
    "C:/tc114-v5/final/handoff/adapter",
    "C:/tc114-v5/new-private-inspection",  # must not already exist
    diagnostic_only=True,
) as model:
    result = model.generate("request-001", "State the supplied source limits.", "text")
```

The default constructor intentionally refuses this failed qualification.
Diagnostic mode is not a user-interface bypass. Modes remain `text`, `visual`,
`combined` and `explain`; genuine football storyboards require `explain` and
`image_profile="football_storyboard"`. Structured schematic tasks use
`project_schematic`. Network denial is process-wide, so do not place this worker
in the source-retrieval/MCP server process. Outputs remain untrusted drafts.
The tested hardware is the local RTX 4060 Laptop 8 GiB (CUDA capability 8.9);
the inherited guard and exact environment pins do not establish portability
to a different GPU, operating system or package stack.

The defensible conclusion is a measured improvement with continuing visual,
source-routing and prose-budget failures. This artifact is retained for review
and reproducibility, not approved for the interface. Future work would need a
separately frozen study and fresh assessment, plus actual human review of
genuine football descriptions. No such extra training, interface or cleanup is
initiated here.
