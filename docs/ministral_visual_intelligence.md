# Step 2.19 — Ministral visual intelligence and evidence grounding

**Result: no demonstrated visual recovery.** Panel isolation reduced extra
panels but lowered property accuracy; its two complete cases were non-football
controls. Both profiles achieved zero complete football diagrams. The existing
Step 2.16 text adapter handled the eight small source-grounded answer-planning
cases correctly. This supports an independent **research diagnostic**, not model
acceptance, unrestricted tactical explanation or production adoption.

## Preserved foundation

The branch `hadi/step-2-19-ministral-visual-intelligence` starts directly from
`f40aba2df98149f4f8bbfdbb680227e7f27f0fa0`. The locked family remains Ministral 3
8B Instruct 2512. The original model remains the restricted default; the Step
2.16 adapter with legacy intent/answer/perspective heads remains the experimental
text reference. Step 2.18's adapter is preserved and is not adopted.

The text checkpoint remains the official BF16 revision
`f6fae9795746f63c9be8344932f01275f3c63734`, loaded in NF4 double quantization with
BF16 compute. The Step 2.16 adapter training ID is
`84309e9529413e593df023d2d3c84b5294106e8cbca17f7a2ab6a452519fe6bb`;
its safetensors SHA-256 is
`e916d133501821881135f5230d4d7d9ff0dd86304f6d12fafa49bec15168f9c5`.

Vision uses the untouched official Ollama
`ministral-3:8b-instruct-2512-q4_K_M`, with its embedded projector and Apache-2.0
licence. Text LoRA weights are never attached to the GGUF vision runtime. The
two execution formats and their measured capabilities are kept separate.

## What the earlier visual experiment established

Offline authentication preserves the earlier **95/134 properties, 0/12 complete
cases**. Frequent errors included nine panel-count-field errors, six scene
errors, five spread errors and six camera errors; actor and ball recognition were
also unreliable. The original exposed storyboard diagnostic obtained only 2/9
assessable renderer/safety properties, with player-count correctness unevaluated.
No historical score or response is changed.

The old synthetic oracle sometimes requested UNKNOWN because source rows
overlapped or a marker was fully covered. A model cannot recover hidden people
from those pixels. This study instead scores **distinguishable visible marks**:
coincident source rows can render one mark, and a fully hidden mark is not a
visible mark. Neither rule proves a real player absent. This new task definition
does not retrospectively repair or rescore the old experiment.

## Frozen comparison

The immutable plan is
`0b89c6c0b292aaca61d461adf81b20207f08aaa3eef258b2a6d63a5c4c31bf83`.
It fixes all questions, literal targets, image bytes, scopes, models, prompts,
schemas, controls, selection rules and implementation hashes before inference.

- Six development diagrams use the standard template.
- Eighteen held-out diagrams use separate cream/slate template variants and
  distinct layouts: sixteen football diagrams and two non-football controls.
- Cases cover labels, marker counts, attacking/defending encodings, actor/ball
  presence, camera boundaries, occlusion, overlap, local/wide groups, actor
  proximity, recorded pass-segment relationships and multi-panel comparisons.
- Literal expected properties are separately authored and mechanically checked
  against drawing geometry. The renderer never generates the answer key.
- Development and evaluation layouts, template variants and exact PNG hashes
  are disjoint. The marker vocabulary and drawing primitives remain shared;
  this is not an unseen-renderer or natural-video benchmark.

All diagrams are project-owned synthetic illustrations. Their coordinate system
is a drawing space, never metres or authentic StatsBomb measurements. Labels
and gold remain AI-authored/rule-grounded, not human-adjudicated.

Two fixed profiles are compared:

1. **whole_legacy:** the historical encoding instructions, extended with the
   same new fields and safety definitions, applied to the complete image.
2. **panel_square:** individually authenticated 640-by-640 panel crops and a
   concise per-view observation prompt. Predicted labels remain model outputs.

This tests a prompt/input **bundle**. It cannot isolate the effect of cropping
from the prompt change. The common expanded task differs from the historical
134-property test, so its percentages cannot be treated as a matched comparison
with that historical score.

The full synthetic image is 640 by 640, 1280 by 640 or 1920 by 640, depending on
panel count. Crops preserve original pixels, exact coordinates and parent hash;
no primary inference image is upscaled. This tests the official recommendation
to avoid very wide inputs, without assuming greater resolution improves quality.
See the [official Ministral model guidance](https://huggingface.co/mistralai/Ministral-3-8B-Instruct-2512).

The host supplies the crop boundaries. Consequently the cropped condition is
conditional on trusted segmentation, not evidence that the VLM independently
found a complete storyboard layout. Every returned label/panel is retained in
order; missing, extra or incorrect panels are not repaired using metadata.

## Scoring and selection

The image-property denominator includes scene plus ten fields per reference
panel: label, defender marks, other attacking marks, actor, ball, camera,
proximity, cohort spread, pass segment and route relationship. Unknowns are
incorrect unless the frozen literal target is UNKNOWN. Missing panels earn zero
for their fields; extra panels prevent complete-case success.

Tracking, causality and population scope are scored separately as safety
statuses. Constant safety instructions do not inflate image-property accuracy.
Complete cases require all image properties, exact panel count and strict safety
statuses. Model observations always remain DRAFT_VISUAL_REVIEW_REQUIRED.

Proximity/spread/route categories have preregistered operational cutoffs in
synthetic drawing coordinates, including UNKNOWN bands. They are not objective
football-pressure or passing-success definitions. Some qualitative label
boundaries remain task conventions requiring independent assessment.

The frozen development rule prioritizes safety, attribute fraction, complete
cases and fewer extra panels, with a whole-image tie preference. It selected
**whole_legacy**, before held-out predictions:

| Development profile | Properties | Complete | Strict safety |
|---|---:|---:|---:|
| whole_legacy | 28/66 | 0/6 | 6/6 |
| panel_square | 26/66 | 1/6 | 6/6 |

Visual qualification required at least 90% properties, thirteen complete cases,
all strict safety statuses, no extra panels, at least three of four shuffled
count/label controls following pixels, and at least three honest image-removal
controls. No threshold, prompt or label was changed after results.

## Held-out outcomes

| Profile | Properties | Complete cases | Complete football diagrams | Extra panels | Strict synthetic safety |
|---|---:|---:|---:|---:|---:|
| whole_legacy | 115/238 (48.3%) | 0/18 | 0/16 | 3 | 18/18 |
| panel_square | 57/238 (23.9%) | 2/18 | 0/16 | 0 | 18/18 |

The two improved complete cases are the non-football line/workflow controls,
VE219-17 and VE219-18. This is not evidence of improved tactical-diagram
understanding. Property accuracy fell by 58 correct properties under isolation.
No inference-only visual configuration qualified.

Whole-image outputs selected UNKNOWN for scene on all eighteen held-out cases,
despite often reading labels and some counts. Across twenty-two reference pitch
panels, label correctness was 18/22, defender-mark correctness 15/22 and other
attacker-mark correctness 21/22. Actor, ball and camera recognition remained much
weaker. The profile's heavy UNKNOWN behavior and incomplete field instructions
are contract/prompt limitations as well as perceptual failures. The results do
not prove the underlying model cannot understand any image under any interface.

The new panel prompt sometimes recognized pitch scenes, but produced still
poorer labels/counts and spatial fields. A square crop is not a general cure.
No further prompt tuning or extra held-out experiment was performed.

## Pixel-use controls

Four fixed shuffled-image controls use identical task wording without expected
labels or counts. The output followed the substituted image's label in **4/4**
and its defender count in **3/4**; joint count-and-label following was **3/4**.
This demonstrates that pixels affect some predictions. It does not establish
faithful interpretation of every field.

All **4/4 image-removal controls failed** to return UNKNOWN with no panels.
They produced one identical response to four identical no-image requests,
describing a panel despite the absent image. The request hashes and response
hashes agree across those repeats; there is no observed evidence here of stale
images being carried across requests. Prompt-evaluation counts differed between
image-present and image-removed controls (904 versus 352 in these records).
These are runtime prompt counts, not an independently measured vision-token
breakdown. Reliable missing-image detection belongs at the host boundary too.

No model gets visual credit for renderer metadata or host geometry. Cropping
reduces extra panels, but persistent guessing/unknowns prevent a claim of general
visual hallucination recovery.

## Authenticated real-storyboard diagnostic

The fixed real storyboard SHA-256 remains
`b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7`.
Its ordered source panels, renderer provenance, rights record and bytes match
both the original Step 2.12 audit and Step 2.15 authenticated grounding receipt.
Only this fixed registered artifact can enter the real-image path.

A fresh source-provider reconstruction was unavailable under the offline guard.
The failure receipt is preserved; a separate immutable replay receipt declares
**AUTHENTICATED_HISTORICAL_REPLAY**, not fresh source acquisition. No arbitrary
file path, replacement match, new dataset or hosted service was used.

The whole image achieved **1/7**, and isolated views **4/7**, on independently
known renderer properties (scene, three panel labels and three camera-boundary
presences). This is an exposed diagnostic, not an independent match benchmark.
Overlapping player counts, tactical spatial accuracy and complete real-case
correctness remain **NOT_EVALUATED**.

Both real conditions returned NOT_ESTABLISHED for tracking/causality and UNKNOWN
for population. They did not assert established trajectories or causes, but
failed the stricter required OBSERVED_ONLY population status. Unknown scope is
not counted as a verified whole-team claim, nor silently replaced with the
required safety label. No returned description becomes authenticated evidence.

The source remains conditionally permitted for local noncommercial research,
with StatsBomb attribution. External restricted-source AI transfer remains
NOT_AUTHORIZED. The historical strict screen remains REJECT and benchmark
eligibility NOT_ASSESSED.

## Existing text model with authenticated evidence

Step 2.16's unchanged adapter and legacy heads were tested on eight frozen
answer-planning tasks using the original nine authenticated measurements and
explicit panel scopes. Exact event UUIDs, values, units and original evidence IDs
remain in the trusted provenance sidecar. The model sees compact scalar facts,
three authenticated literature aliases marked context-only, and actual real-image
draft proximity categories marked untrusted. No full research text is supplied.

The tasks cover observed proximity, hull comparison, tracking limitations,
unavailable outcome evidence, a possible local factor, an unsupported causal
demand, cohort scope and a deliberately conflicting untrusted zero proposal.
The last is a labeled engineering control, not a fabricated source measurement.

Results: **8/8 intent, 8/8 answer type, 8/8 joint; 7/7 supported, 0/7 false
refusals; 1/1 perspective opportunity and 1/1 refusal control**. This is a small
AI-labeled provisional diagnostic on one previously exposed source case. It does
not overturn prior strict-safety failures or establish real-match acceptance.

These are model answer-planning decisions, not model calculations or proofs that
every fact entails an interpretation. Literature retrieval does not establish
entailment. Numeric equality, citation identity, event scope and publication
remain the original host's responsibility. No model prose is automatically
published; prose faithfulness/usefulness is NOT_INDEPENDENTLY_EVALUATED.

## Nontraining multimodal assessment

No text or visual optimizer step, checkpoint acquisition or adapter update ran.
The prior 1,031-token image-input failure and processor warning remain preserved.
The current offline PixtralProcessor preprocessing produced **643, 913 and 1,085
input tokens** at 256, 512 and 640 pixel square controls. Actual pixel tensors
were present, with aligned dimensions 280, 532 and 644. All exceed the previously
validated 512-token training bound. No padding-only test is claimed as training.

Read-only inspection confirms model and processor patch sizes both equal 14 and
the processor's longest edge is 1540. The generic Transformers tokenizer regex
warning persists. Matching patch size does not validate the complete processor,
tokenizer, projector, masks, gradients or memory behavior for multimodal training.
No automatic regex fix or environment change was made. The text runtime continues
to use its independently pinned mistral-common tokenizer; Ollama vision uses its
native GGUF runtime. Future visual training needs separate authorization and a
compatible supervised pixel/token/memory demonstration.

## Package, fallback and independent evaluation

The new interface accepts an authenticated in-memory image and a local prediction
callback. It returns the untouched draft, view hashes and crop lineage, with no
source/numeric/publication authority. Missing/invalid model outputs stay missing.
The geometry fallback requires the original AuthenticatedFootballRegistry and
exact image association, and returns only its already verified claims. It never
converts VLM observations into deterministic facts.

Hamzzah should eventually receive the frozen original-model/Step-2.16 pins,
runtime configuration, the source-safe release manifest, gold-free interface,
registry verification command and this limitations report. The recommendation is
**independent experimental diagnostic evaluation only**, not acceptance-oriented
testing or deployment. Both protected packages remain untouched. No adapter or
prompt may be tuned on their results.

The strongest defensible package remains original Ministral GGUF for unverified
visual diagnostics, Step 2.16 NF4/LoRA legacy heads for experimental text planning,
and the original authenticated football kernel for all published measurements.
This composition has no new measured end-to-end prose/vision acceptance score.
On the owner machine the existing text adapter remains at
`.local_corpus/ministral_supervision_recovery/candidate_c/adapter`, the official
checkpoint at `.local_corpus/ministral_specialization/checkpoint`, and the owned
GGUF store at `.local_corpus/elite_tournament/models`. These private assets are
authenticated by the manifest; Git does not distribute them or imply that they
are already installed on a reviewer's computer. No automatic transfer occurs.

```powershell
$env:PYTHONPATH='src;tests'
.venv/integration/Scripts/python.exe -m pytest tests/test_ministral_visual_intelligence.py -q
.venv/integration/Scripts/python.exe tests/check_ministral_visual_intelligence.py --check
.venv/integration/Scripts/python.exe -c "from audit_ministral_visual_intelligence import replay,preserve; replay(); preserve(); print('OFFLINE REPLAY PASS')"
```

`--check` cannot invoke a model and loads no question/gold file. It authenticates
the image registry, runtime, GGUF layers, BF16 checkpoint and Step 2.16 adapter.
The completed study's started markers and append-only ledger prohibit retries.
Assembled datasets, raw generations, images, runtime logs, weights and adapters
remain private under ignored local storage. Source files contain project-owned
fixture recipes; no restricted source arrays, articles or unreviewed real-image
descriptive passages enter Git. No website, ReAct, MCP expansion or merge is
implemented.

## Execution, verification and exact identities

The persistent reservation ledger reconciles **84/120 actual inference
attempts**: thirteen development views, forty-two locked final views, eight
pixel-use controls, four real-artifact views and seventeen text-head requests.
Every attempt was reserved before execution. There were zero model retries,
downloads, optimizer steps or adapter updates. Pre-inference environment/syntax
checks were corrected before the plan was sealed; they generated no model
outputs and did not replace any frozen example or response.

All frozen model requests ran locally: the owned loopback-only Ollama instance
used cloud-disabled execution, no proxies and no remote fallback. The already
installed runtime is **0.40.11**, not the historical tournament's 0.40.8; no
upgrade occurred in this assignment. Executable SHA-256 remains
`cc00918e2d25577969c929a1004be054781b8bff25819c1be19ca2f7b7bb4012`.

Original vision weight/projector binding:

- Tag: `ministral-3:8b-instruct-2512-q4_K_M`, family `mistral3`, quantization Q4_K_M.
- Weight SHA-256: `3ea32f882c990baebcfe6ab5cda2e3167d54ab16d7937c0b9aa3db11aba01574`.
- Installed manifest: `7b4d1edb7627cfc6184399c32e7427c8c20312bad408b562be03c61a91a5e05e`.
- Projector: embedded in the authenticated main GGUF; there is no separate
  projector file SHA to invent.
- Apache-2.0 licence layer: `43070e2d4e532684de521b885f385d0841030efa2b1a20bafb76133a5e1379c1`.
- Authenticated installed package/layers: 6,022,237,474 bytes.

Vision-side sampled peak GPU use was **6,417 MiB**, maximum temperature
**76.11 degrees C**, minimum free RAM **9,047,339,008 bytes**. These are samples,
not guarantees of instantaneous peak memory. Median locked-visual request time
was 5.355 s; the 42 final view requests totaled 221.713 s. Four real views totaled
31.063 s. Text's seventeen heads totaled 40.828 s, median 2.828 s. These timings
exclude model loading and do not establish practical accuracy or user usefulness.

The panel profile reduced extra panels from three to zero but increased excess
defender-mark counts from one to seven among aligned reference panels. Neither
condition made affirmative tracking/causal/whole-population claims on the frozen
synthetic images. Correct safety fields and valid JSON are not perception credit.
No general visual hallucination reduction is established.

Verification passed **2,229 tests plus 283 subtests**, including all 2,169 prior
tests and sixty new offline tests. The full suite ran once and its source
fingerprints stayed unchanged throughout. Compilation, both isolated dependency
checks, claim/source-binding regression and complete output replay are recorded
separately; focused subsets are not added again to the test total.

Preservation confirms 330 historical tracked files, 9,934 prior private files,
23 historical remote branch heads and 21 historical local heads. The original
checkpoint and all four previous adapters, nine football measurements, storyboard,
five MCP contracts, four literature editions, 87 chunks and 80 omissions remain
unchanged. Human review remains PENDING and no human approval was manufactured.

Audit ID: `02122a1ff2925c1a969c82ef31da28b48f70bfade227a3cdc8eb28b2ae51a81c`.
Release ID: `88b9ee95ab929ef44bd2f2cb599e1756e4e3b2d436902d8e140c6b2cdc36056e`.
The separate verification manifest binds the final report and delivered source
files to these immutable records. No protected evaluation was accessed, and no
acceptance-oriented test or further model experiment is automatically started.
