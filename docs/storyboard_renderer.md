# Step 1.11 - Local three-panel storyboard renderer

**21 October 2026. Visualization only; benchmark eligibility NOT_ASSESSED.**
Baseline commit `73b007b8b222bd48a6304439d6520d7182d5ce75`, branch
`hamzzah/data-mcp`. The approved three-page proposal was reread (unchanged SHA-256
`82a11fdafeb8af9aadbcf00e962d17bd337feab9711ae74ad6106621a18e4923`),
with complete [Step 1.8](spatial_anomaly_review.md),
[1.9](observed_evidence_view.md), [1.10](panel_local_metrics.md) and their contracts.
The proposal's visible anonymous players, Python-supplied numbers, attribution
and no-causal-claim restrictions apply. No revised benchmark policy is adopted.

## Contract and use

[`render_storyboard(views, metric_results, context=...)`](../src/tacticscopilot/storyboard.py)
returns `StoryboardResult(png: bytes, provenance: dict, warnings: tuple)`.
It accepts exactly three supplied EvidenceViews and their three Step 1.10 metric
records, in T0/T1/T2 order. No retrieval, endpoint selection or replacement occurs.

```python
from tacticscopilot.storyboard import render_storyboard, SequenceContext

# views and metrics are already verified, ordered and match-scoped.
context = SequenceContext(candidate_id, dataset_revision, strict_status,
                          hypothetical_panel_local_status, tuple(prior_reason_codes))
result = render_storyboard(views, metrics, context=context)
# result.png stays local in memory; no file or service is invoked.
```

Require one match, one period, the same actor-team ID/raw orientation context,
three distinct UUIDs, and strictly increasing source indices and timestamps.
Metrics must exactly match canonical JSON recomputation, including version,
source references, raw values, units, checks and warnings. Invalid EvidenceViews,
missing panels, actor correspondence/observation failures and possible orientation
contradictions raise `StoryboardInputError`; no misleading partial PNG is returned.
Unavailable metrics on otherwise sound views are explicitly displayed with their
reason codes. Source placement warnings remain visible and never become passes.

SequenceContext carries caller-supplied prior screening statuses and **all** prior
reason codes, including missing-intermediate warnings. Its candidate ID must match
the supplied T0 reference. Context is displayed as prior results, not recalculated
or human-approved eligibility. When omitted, screening/continuity context is
visibly `NOT_SUPPLIED`. The renderer cannot authenticate a caller's provenance,
establish transition semantics, or know omitted intermediate events from three
snapshots alone; the verified selector/source pipeline remains responsible.

## Coordinates and visual evidence

- Agg renders exactly **2160 x 1200 pixels** (18 x 10 inches, 120 dpi), without
  pyplot, a GUI or external rendering services. Bundled DejaVu fonts and default
  styles are isolated with rc_context; TeX is disabled.
- All panels use x=0..120 left-to-right and y=80..0 on the screen axes:
  **source y=0 is at the top and y=80 at the bottom**. Source x/y values are never
  modified. Equal axis scaling is used, in StatsBomb units, not physical metres.
- Pitch markings are schematic coordinate references. The actual unmodified
  camera polygon is pale with a dashed green boundary; unobserved space is grey.
  Axes naturally crop off-pitch portions of the drawing; raw polygon vertices
  remain unchanged. This display clipping does not repair source geometry.
- Player dots come **exclusively from EvidenceView.observed_players**. Blue means
  actor-team, orange means opponent, squares mean source keeper flags, and a gold
  ring marks the actor. A keeper actor retains both square and ring. Source row
  references are internal audit offsets, never visible persistent player labels.
- Each panel shows T-label, original event index/time/full UUID, observed defender
  count, nearest observed defender distance and observed cohort hull area with
  units. Display values are rounded to three decimals; full values and definitions
  remain in copied metric provenance. UNAVAILABLE remains text, never zero.
- Each panel credits **StatsBomb Open Data**. Excluded-row counts, source issues,
  unavailable metrics and prior sequence statuses/reasons are visible. Generic
  warnings always state separate anonymous snapshots, incomplete visibility,
  unverified source flags and NOT_ASSESSED benchmark status.

No excluded positions, player links, arrows, paths, velocities, predictions,
interpolation, hull graphics or whole-team formation/compactness labels are drawn.
A numerical hull area is not depicted as a continuously observed region. No
pressure absence, empty lane, defensive failure, shared-cohort reorganisation or
causal interpretation follows. Later model services are not implemented.

Provenance preserves renderer/library versions, orientation/canvas settings,
ordered source references, observed/excluded row references, view/camera/metric
hashes, full metric results/issues/limitations and a PNG hash. No excluded
coordinates exist in this layer. Returned dictionaries do not alias inputs.
PNG bytes repeat exactly in the tested environment; cross-platform/font/library
bit equality is not guaranteed. Excessively long captions outside the canvas
fail explicitly instead of silently truncating evidence.
Separate panels do not establish statistically independent video captures; 360
does not supply an independent capture timestamp.

## Verification and real-data results

```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe -u tests/smoke_storyboard.py
```

**383 offline tests passed: 355 existing + 28 new synthetic cases.** Structural
assertions inspect actual scatter offsets, raw camera patch vertices, equal axes
and inverted y, source role colours, actor/keeper markers, and absence of player
links/excluded rows. Tests also cover malformed identities/order/metrics/context,
missing frames, actor/orientation conflicts, UNAVAILABLE captions, warnings,
PNG/provenance determinism, input immutability, headless operation and blocked
requests/socket networking. The synthetic preview alone was visually inspected;
real match images were neither displayed to an AI service nor persisted.

The smoke runner verifies every prior tracked file byte-for-byte, except the
explicitly authorized **single Matplotlib dependency line**. Earlier outer smoke
runners require an unchanged requirements file and cannot be executed wholesale
after this addition. The new runner therefore calls the unchanged strict runner,
then independently reproduces the existing sensitivity/cohort/metric contracts;
it never patches their code or conceals the dependency exception.

**Online smoke PASS:** all 15 title-elimination matches, 59,869 events, 51,413
frames, 44 semantic / 31 complete / **29 non-pilot candidates**. Strict remains
**4/24/1**, hypothetical panel-local remains **17/1/11** (pass/reject/review).
All 87 panels retain **1,197 observed / 20 excluded rows**. All 261 metric values
agree with independent pinned-raw calculations. Exact cohort hash remains
`467b54c8d2e59e8dda42cff83b763b2496a110cdb8cb4f4d76cf6b56d4b95075`;
the Step 1.10 metric-result hash remains
`e67bb8264878f0b157501bc894efa7813b6aef231538a592f25e23200d67a222`.

| Representative sequence | T0/T1/T2 indices | Observed rows | Excluded rows | Preserved strict / hypothetical result |
| --- | --- | --- | --- | --- |
| Portugal-Switzerland 3869254 | 178/180/183 | 17/19/15 | 0/0/0 | PASS_SCREEN / PL_PASS |
| Netherlands-USA 3869117 | 636/640/641 | 14/11/11 | 0/0/0 | REJECT / PL_PASS |
| Japan-Croatia 3869219 | 1909/1912/1914 | 18/15/13 | 0/1/0 | REJECT / PL_REVIEW |
| Netherlands-USA bounds anomaly 3869117 | 1864/1867/1871 | 14/9/10 | 1/0/0 | REJECT / PL_REVIEW |

Four storyboards / 12 panels were rendered twice each. PNG decoding, exact artist
coordinates/camera vertices, source UUIDs, metric provenance, exclusion absence,
caption separation and required warnings all passed. Japan T1 UUID
`7e5355fa-dfd2-40ae-a133-58ea4c6ee193` excludes opponent row 15 inside the local
window; the T0 bounds case UUID `029b16e6-47cd-4793-842b-c2790a2a509a` excludes
row 9 and retains OUTSIDE_CAMERA plus OUTSIDE_PITCH. No source issue is resolved
by plotting. All views, metrics, raw records and prior diagnostics remain unchanged.
Smoke output contains only derived references/counts/warnings/hashes, no images
or player coordinates; **zero real image files are saved**.

## Dependencies, licensing and scope

One new direct dependency: **Matplotlib 3.11.2**, pinned in requirements.txt and
installed only in the existing .venv. Tested Python 3.14.3, Shapely 2.1.2 / GEOS
3.13.1, NumPy 2.5.4, pytest 9.1.1, statsbombpy 1.22.0; pip check passed.
New transitive versions: Pillow 13.0.0, contourpy 1.4.0, cycler 0.12.1, fonttools
4.67.0, kiwisolver 1.5.1, pyparsing 3.3.3; bundled FreeType 2.14.3.
Prior dependency versions were not changed.

Source: **StatsBomb Open Data**, pinned
`4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`, original
[events](https://github.com/statsbomb/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/events)
and [360 frames](https://github.com/statsbomb/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/three-sixty).
Implementation references: official [Agg canvas example](https://matplotlib.org/stable/gallery/user_interfaces/canvasagg.html)
and [scatter API](https://matplotlib.org/stable/api/_as_gen/matplotlib.axes.Axes.scatter.html).

The component adds source attribution but does not authorize public distribution
or external inference. [Existing licensing limits](data_feasibility.md), including
logo requirements for published analysis and unresolved external-VLM permission,
remain applicable. This task generated local in-memory match images only; no
upload, transmission, publication or Git inclusion occurred. No remote logo is
fetched by the renderer. No raw datasets, source-bearing asset/coordinate dumps,
weights, secrets or generated match images are committed.

Only storyboard.py, its tests, one smoke runner, this report and the dependency
line change. Selectors, prior tests/code, protocols, thresholds, pilot exclusions,
research dispositions and benchmark decisions are unchanged. The conditional
22-case recommendation remains unapproved research. No MCP, RAG, VLM, ReAct,
Streamlit, annotation, benchmark freeze or new tactical inference is implemented.
Stop for independent Step 1.11 review.

![StatsBomb logo](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/img/SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png)
