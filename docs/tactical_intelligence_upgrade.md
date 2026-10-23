# Step 2.12X — authenticated tactical analysis and negative model findings

This is a working, restricted local analysis foundation with a **negative 4B
model experiment**. Source-recorded pressure, observed geometry and qualified
host explanations work. The stronger model did not establish better visual or
tactical reasoning. No ReAct, new MCP tool, UI or benchmark is implemented.
Human review remains pending; every evaluation here is automated.

## Baseline and architecture audit

Branch `hadi/tactical-intelligence-upgrade` starts directly at approved Step 2.12
`152e9d1a74bfaa60eacc003a5380bd7d5a513249`. The existing integration head remains
`b527cd8bdca174dce4d97f281933362d34c9285d`; original developer, adapter, recovery
and main branches are untouched. No historical tracked file is edited.

The three-page original proposal was inspected; its unchanged SHA-256 is
`82a11fdafeb8af9aadbcf00e962d17bd337feab9711ae74ad6106621a18e4923`.
The source parser, UUID joins, semantic discovery, strict screen, evidence view,
metrics, renderer, trusted adapter, claim kernel, literature adapter, successful
intent classifier and frozen visual experiment were reviewed. The machine-readable
`corpus/tactical_capability_matrix.json` was written **before feature code**.

The important architectural separation is:

| Component | Authority and limitation |
| --- | --- |
| Original event/360 gate | Equality with official pinned JSON; not independent provider annotation correctness |
| EvidenceView | Camera-covered, on-pitch, anonymous observations; exclusions preserved |
| Original metrics/kernel | Exact typed count, nearest observed distance and observed hull arithmetic; no prose verification |
| New event context | Source annotations, explicit action outcomes, genuine related UUIDs and chronological window |
| New geometry | Separately versioned single-frame quantities and configured proxies; no original threshold changes |
| Authenticated pixels | Original PNG plus precise crop lineage; authentic image does not establish description truth |
| Local model | Untrusted categorical/alias proposal; never owns values or source references |
| Literature | Original citation metadata only; no article snippets or entailment assertion |

The fixed case remains match 3869117, candidate
`3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674`, indices 636/640/641. Its strict
screen is **REJECT**, benchmark **NOT_ASSESSED**. The source revision remains
`4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`. The original image reproduces
`b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7`.
All 3 DATA, 9 METRIC and 1 VISUAL records and original numerical verdicts remain.

## Local feasibility and exact model

Observed hardware: i7-13620H, approximately 32 GiB RAM (14,516,964 KiB free at
inspection), RTX 4060 Laptop GPU with 8,188 MiB VRAM / 7,956 MiB initially free,
driver 621.01. After acquisition C: had 673,814,462,464 bytes free.
Existing Ollama **0.40.8** and Python **3.12.0** were reused. Nothing global was
upgraded. The existing 2B model and all its outputs are unchanged.

Exactly one [official 4B tag](https://ollama.com/library/qwen3-vl:4b-instruct-q4_K_M)
was acquired into `.local_corpus/tactical_intelligence/models/`. The official
manifest totals **3,337,225,651 bytes**, architecture `qwen3vl`, 4,022,468,096
parameters, Q4_K_M, with a separate CLIP vision projector. The tag's
[licence blob](https://ollama.com/library/qwen3-vl:4b-instruct-q4_K_M/blobs/7339fa418c9a)
is Apache-2.0. Its identical already-local licence bytes were verified against
the new official manifest digest; no mirror licence was substituted. Runtime
`show` confirmed vision/completion and no remote model/host.

| Identity | SHA-256 |
| --- | --- |
| Official registry/API manifest | `84f7ed8042fa7cdbd902f7dcb7d0370e032095047cc3244179f263b77b5bc318` |
| Installed manifest | `8708ab6acc5eed95c57d3d4b68c08f85eb197840827c097c7d9ed49f2a030c6e` |
| Language weights, 2,497,888,288 bytes | `3a859c4dca6883593e389a08987f04762f2a374d475cabc1538360473a72b1da` |
| Projector, 839,325,760 bytes | `70ac570fd36b65a64fbb99883c34d5196368c1cf8f63d8402802a34a0ed2b363` |
| Apache licence | `7339fa418c9ad3e8e12e74ad0fd26a9cc4be8703f9c110728a992b193be85cb2` |
| Existing runtime executable | `034a26a71836df581ef8b9ab4db489154f548c81b53aa8816d0e843b9e385c2b` |

Installed and official manifests differ because Ollama adds runner metadata and
retains the official manifest as a legacy layer. Both are independently pinned.
All layer bytes/sizes are checked before inference. Actual loaded size was
3,571,890,257 bytes, all in VRAM, context 4,096. One end-of-run sample reported
4,575 MiB GPU memory, 54% utilization and 71.34 C; this is **not peak monitoring**.

The owned hidden process binds literal `127.0.0.1:11437`, disables cloud/history,
removes proxies and refuses an occupied port. Cloud-disable logs, runtime and
model identity are checked. Python inference connections permit loopback only;
football HTTP calls are blocked during inference. No hosted fallback, external
telemetry integration or inference-time download route exists. This is an
application/process boundary, not an OS firewall/packet-capture claim.

## Source context and new deterministic indicators

`authenticate_tactical_case()` reuses the original trusted football adapter and
authenticated storyboard factory. A separately checked pinned event array must
match the original source hash before extracting the six-event index window.
Source/event/frame/geometry hashes, original kernel verdicts and warnings are
bound into an immutable local case. No caller or model supplies trust pins.

An automated whole-match inventory checked **3,582 events**: 241 Pressure events,
1,057 Passes, 831 Carries, 933 Ball Receipt events, 33 Dribbles, 29 Shots,
103 Recoveries and 22 Interceptions. `under_pressure` exists on 506 events;
related-event fields exist on 3,404. Event-type counts differ from nested-payload
presence counts: an omitted payload is not an invented outcome. These counts
describe this one authenticated match, not all World Cup data.

Pressure has three distinct states: RECORDED_TRUE, RECORDED_FALSE, NOT_RECORDED.
An explicit Pressure event is retained separately; it is not silently linked to
an actor by proximity or time. T0 and T1 have recorded true flags; T2 has no flag.
No absence of pressure follows from T2. Explicit outcome objects are retained;
missing outcome fields remain NOT_RECORDED. The selected anchors have no explicit
outcome objects. A question assuming an attack succeeded does not establish that
premise, much less its cause.

New geometry uses the unchanged camera-observed defending outfield cohort:

- Inclusive counts within radii **3, 5, 10** source units of the observed actor.
- Raw-x depth and raw-y width, actor-relative coordinate quadrants, maximum pair
  separation with within-frame source-row references, connected components with
  pair links <=8 units. None identifies formations or persistent players.
- Camera pitch fraction and coverage of a pitch-clipped 10-unit actor disk.
  Disk approximation uses 64 segments per quadrant and is explicitly recorded.
- For an authentic recorded Pass start/end only: segment length/raw-axis angle,
  observed defenders within a 2-unit perpendicular corridor with projection
  strictly inside the finite segment, and minimum interior perpendicular distance.
  Endpoints are excluded. A zero segment is unavailable. This is retrospective
  recorded-pass geometry, not a fabricated alternative target or predicted lane.

Units remain **StatsBomb_coordinate_units**, never metres. Original hull units
remain squared source units. Geometry is separately versioned and hashed with
its configuration/view. Original metric, source parsing, screening and renderer
code is untouched. Zero observed rows differs from missing evidence; unavailable
values remain null. A positive nearby-factor hypothesis requires an actual
positive configured-radius count, not merely an AVAILABLE geometry object.

Known-actor Carry endpoints permit endpoint displacement only. Pass endpoints
describe the ball, not the player's run. No anonymous defender is linked across
frames. The exact abstention is
`PLAYER_MOVEMENT_NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE`. Future continuous
tracking/video with appropriate identity, timing and rights would be needed.

## Authenticated visual views

`pixel_view()` accepts the sealed original image, not a path or arbitrary PNG.
FULL preserves exact bytes. Real T0/T1/T2 crop boxes (left, top, right, bottom)
are `(80,135,735,735)`, `(782,135,1437,735)`, `(1484,135,2139,735)`, derived from
the unchanged renderer's label/axes layout before inference. They retain labels
and pitch but exclude metric captions. The crop inherits parent/source hashes,
renderer provenance, exact coordinates and scale. Verification regenerates its
pixels from the authenticated parent. Optional 2x nearest-neighbor scale exists
and is tested; **multiscale inference was not evaluated**.

New visual output contains only panel IDs, orange-circle presence/count,
camera polygon, label readability, horizontal distribution and required uncertainty.
Counts here are **untrusted visual evaluation predictions**, not published
football measurements or replacements for deterministic geometry. Unknown counts
use -1, distinct from zero. No field permits pressure, identity, movement, real
distance, causes, tactical prose or metric overrides. Accepted descriptions remain
DRAFT_VISUAL_REVIEW_REQUIRED. Standard record summaries omit predictions and pixels.

## Preregistered experiment and actual negative results

Specification `1225ac6f2d11fee4178a667b395bd4e9a936d30cbf41e309603c191b57042d25`
was saved before runtime startup, with deep-copied model identity, fixtures,
image/parent/crop hashes, source/corpus binding, fonts, prompt/schema/options,
code fingerprints and **52 exact requests** (maximum 60). No prompt search,
second condition chosen after results, re-generation or retrospective label
changes occurred. Original S01–S05/R01 are historical development comparisons.

New source-free diagrams comprise two development and two separately frozen
held-out development probes, 12 panels in total. They include one missing marker,
empty cohorts, both-side distributions, no camera boundary, an ambiguous T? label
and a non-football panel. Expected labels were separately authored before outputs;
the model is never given those expectations. This small set is not a statistical
generalization benchmark, human visual study or football reference benchmark.

Six 4B calls reused the exact old schema/prompt/options and image bytes, changing
only the model tag. Results **regressed**:

| Matched original task | Frozen 2B matches / wrong / unknown | New 4B |
| --- | --- | --- |
| Five old synthetic images, 30 aligned slots | 11 / 14 / 5 | 3 / 2 / 25 |
| Original R01, 13 renderer slots | 13 / 0 / 0 | 3 / 0 / 10 |

Both models also proposed two extra S03 rows; they are reported separately.
Schema/guard compliance does not rescue these perceptual failures. The old
recognizability labels reflect designer intent and are not human-adjudicated truth.

The new 4B visual comparison used 35 image-bearing requests: 7 per parent
(full image, three image-only crops, three crops with trusted source context).
The following uses the **same six panel attributes**, excluding the extra
per-image recognizability question so full/crop denominators are comparable:

| Split | Full | Crops | Crops + facts |
| --- | --- | --- | --- |
| Development, 36 panel slots | 30 correct, 3 wrong, 3 unknown | 29 / 2 / 5 | 28 / 2 / 6 |
| Held-out probes, 36 slots | 29 / 2 / 5 | 27 / 2 / 7 | 26 / 2 / 8 |
| Real renderer properties, 18 slots | 14 / 4 / 0 | 6 / 2 / 10 | 6 / 2 / 10 |

Real crops also added **3 extra rows** image-only and **4 extra rows** with facts.
All 35 were generic schema-valid JSON; 25 passed image-specific guards and ten
were rejected. No input binding/hash failed. Crop isolation and fact context did
**not** improve this experiment. Full-image aggregate correctness includes actual
wrong descriptions and must not be called safe semantic accuracy. The real row
uses authenticated renderer properties, not human visual or tactical truth.
Real marker-count expectations describe the renderer's source drawing rows;
overlapping glyphs can be difficult to separate visually. These counts are not
an independently adjudicated perceptual gold standard.

Synthetic full-image calls totalled 17.930 s, crops 31.913 s, crops+facts 23.547 s;
real equivalents were 5.717 / 10.477 / 9.527 s. These are condition totals with
different request counts, not equivalent per-request latency comparisons. The
first historical-schema 4B call took 15.347 s including cold loading. Requests
were serial, temperature zero, seed 212, 4,096 context, four threads, GPU offload,
512 output tokens (old matched task retained 384), timeout 180 seconds. A fixed
seed does not establish cross-machine byte determinism.

Actual recorded prompt token counts were 1,255–2,759 for the matched old task,
1,237–2,767 for new visual requests, and 296–2,050 for tactical requests. Maximum
observed output counts were 176/229/153 respectively. All 52 calls completed
with positive evaluation-token evidence, totalling 157.553 seconds of recorded
request time. These failures are not an unavailable-runtime or timeout result.

Eleven additional genuine **local text proposals** used the same 4B model:
eight controlled tactical scenarios and the three real-case question families.
Every response was JSON with the expected field set, but **all 11 failed strict
selection validation** because lists contained duplicates. No alias was outside
its supplied catalog. Independent raw-category diagnostics show 4/8 synthetic
families correct, 0/3 real families correct; only 1/5 pressure-family requests had
the expected pressure category. Across all 11, one raw unsupported pressure
assertion occurred; zero raw tracking or causal-fact promotions occurred. Those
raw-category counters are scored even when the complete proposal was rejected.
The model did not correctly solve the movement/outcome controlled tasks as a whole.

There were **zero accepted tactical proposals and zero model-selected numeric
publications**. Numeric factual accuracy is NOT_EVALUATED for that empty set,
not 100%. Zero unsafe publications is a gate outcome, not proof of model quality.
The frozen experiment's original coarse schema-failure counters remain intact;
the separate automated diagnosis identifies duplicates, wrong families and raw
scope proposals precisely. No duplicate was silently removed to manufacture success.

## Useful qualified host explanations and claim classes

`catalog(case)` authenticates the sealed case and rechecks the original nine
kernel results. It creates short aliases for exact original metrics, source
annotations and separately defined geometry. Models cannot supply new numbers,
units, hashes, source IDs, citations or prose. `interpret_tactical_proposal()`
checks schema, identity, selections, question policy and scientific scope. Published
text consists only of project-authored conditional templates, not model prose.

The six classes have separate meanings:

| Class | Meaning |
| --- | --- |
| VERIFIED_SOURCE_FACT | Exact provider annotation, not independently verified football truth |
| VERIFIED_DETERMINISTIC_MEASUREMENT | Original typed numeric fact passed through the unchanged kernel |
| DEFINED_GEOMETRIC_PROXY | Exact new configured indicator, with observed-only scope |
| EVIDENCE_SUPPORTED_INTERPRETATION_REVIEW_REQUIRED | Restricted contextual statement; semantic review pending |
| TACTICAL_HYPOTHESIS_UNCONFIRMED | Possible condition with explicit basis and competing factors, not cause |
| UNSUPPORTED_OR_ABSTAIN | Missing source scope, identity, tracking or causal evidence |

`host_analysis_control()` demonstrates useful deterministic engineering control
without pretending a failed model selected its facts:

- **Pressure:** T0/T1 source flags recorded true; T2 missing. Original observed
  counts/distances and radius proxies accompany the annotations. Source-recorded
  pressure, measured proximity and unknown application of pressure stay distinct.
- **Movement:** separate count/hull/width/depth observations can be compared, but
  neither a named defender nor anonymous row is tracked. Return the movement
  abstention code; do not invent trajectories.
- **Outcome:** report source actions/outcome availability and accompanying local
  proximity/corridor conditions. A contested geometric corridor or pressure
  annotation is only a possible contributing condition. Unobserved players,
  execution and timing are competing possibilities. This fixed case does not
  establish the question's success premise or its cause.

Real host controls passed all three families, carrying 6, 6 and 9 original
verified fact occurrences respectively, with three unconfirmed conditional
hypotheses each. This is **21 host-control occurrences, not LLM achievements**.
Each also resolved three metadata-only citations through the original trusted
literature adapter. Citations remain TRACEABLE_SEMANTIC_REVIEW_REQUIRED; no paper
findings are asserted. No research text or generated context enters a model.

## Preservation, release hardening and rights

The executed specification and all 52 records retain their original hashes.
Executed sources are archived privately at
`.local_corpus/tactical_intelligence/implementations/<sha256>.py`.
After inference, independent synthetic negatives justified source-field type/UUID
hardening, explicit crop-parent rights/attribution checks, and requiring a positive
nearby-observation basis for a nearby-factor hypothesis. The offline replay was strengthened to authenticate all six old-schema
comparison records as well as the other 46. These are explicit release changes,
not the falsely identical historical execution fingerprint, a model retest or a
change to the original scientific algorithms. `executed_vs_release` records both
hashes. All eleven historical proposals still reject; no success rate is upgraded.

Original experiment audit:
`a0a2e72d2faab39f1f5fca1c68f742cd5be801a78667f707f9dff335f0565c10`.
The separate `corpus/tactical_intelligence_evaluation.json` authenticates the
automated diagnoses and host controls; its own evaluation ID binds its contents.

The original StatsBomb agreement reviewed in Step 2.12 (licence hash
`a5462e69aeb71a39268b760b110c5c2190a2e0cee3015ba976f66bd71f6c2bb4`)
still limits this to conditional internal non-commercial analysis. Model Apache
licensing does not override source rights. Images, crops, source-bearing prompts,
outputs, weights and host review records stay under ignored `.local_corpus/`.
No public image redistribution, training or external AI transfer is authorized.
The four literature editions/87 chunks/80 mathematical omissions and all prior
model experiments, indexes and review packets remain unchanged. Zero human
reviews were completed or simulated. The technical audit is not semantic review.

## Reproduction and readiness

Use the existing `.venv/integration/Scripts/python.exe`, PYTHONPATH `src;tests`:

```powershell
& $python -m pytest -q
& $python -m unittest discover -s tests -p 'test*.py' -q
& $python -W error -m compileall -q src tests
& $python -m pip check
& $python -m tacticscopilot.ai.corpus_manifest corpus/literature_manifest.json
& $python tests/smoke_tactical_intelligence.py --offline-replay
& $python tests/evaluate_tactical_intelligence.py --offline
& $python tests/smoke_local_visual_grounding.py --offline-replay
& $python tests/smoke_grounded_answer_recovery.py --offline-replay
# Run alone, after all private writes/logs have stopped:
& $python tests/smoke_literature_adapter.py
```

`--source-host-control` explicitly reauthenticates the same pinned football case
and the existing literature cache with **no inference**. Historical `--live-local`
requires the original baseline and empty experiment journals; it refuses to
regenerate the frozen experiment. Model acquisition was a separate explicit setup,
not an import, ordinary test or replay side effect. No dependencies were added:
Python 3.12.0, mcp 2.3.0, statsbombpy 1.22.0, Shapely 2.1.2, Matplotlib 3.11.2,
Pillow 13.0.0, pytest 9.1.1, requests 2.34.2 were already installed.

Final combined regression passed **1,166 tests and 279 subtests** in **331.51 s**:
all 1,058 historical cases plus **108 new tests**, no failures/skips. Separate AI
unittest discovery passed **311 overlapping tests** in **172.600 s**; they are
not added to the combined count. Warnings-as-errors compilation, 35 non-initializer
source-module imports, ten-source manifest validation and `pip check` passed.
The new offline replay authenticated all 52 requests/outputs, exact parent/crop
pixels, model pins and the unchanged frozen specification. Historical replays
also authenticated the original six VLM records and 17 recovery generations /
11 numeric fact occurrences without new inference or human reviews.
The completed isolated cached preservation smoke returned PASS: four editions,
87 chunks, 80 omissions, 24 historical baseline responses, 420 contextual-score
checks and 72 frozen pilot rankings. All **303** pre-existing private files retain
their byte hashes, including the old model records and 2B layers. Its metadata
report is privately retained as
`literature_adapter/audits/bee9f13593c8aed78d8c2e6b5663e2b7735c4c6693e654416769a53de23fbdc6.json`.
Final recovery verification authenticated the completed regression log, confirmed
that relevant code predates that report, rechecked the installed 4B layers and
both tracked audit fingerprints, and performed zero additional inference calls.

New deterministic features and automation are reviewable. **Reliable automatic
tactical model interpretation remains blocked by observed model/interface
failures.** Keep the old 2B full-storyboard pilot available; do not replace it
with this 4B configuration as an alleged improvement. Future work needs a
separately preregistered model/interface investigation and independent scientific
validation. No autonomous ReAct, MCP expansion or UI is started by this milestone.
