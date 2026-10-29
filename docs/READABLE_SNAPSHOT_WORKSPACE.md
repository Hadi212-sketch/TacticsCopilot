# Plain-language workspace and snapshot player

Baseline: `0b760893cb78fcf8f2047f385102421dc9df9468`, branch
`hamzzah/step114-balanced-readiness`. This is a presentation/usability change,
not new football measurements, model training or benchmark approval.

## What the user sees

| Earlier wording | User-facing wording and meaning |
| --- | --- |
| `1H 16:57` | **First half, 16:57**: 16 minutes and 57 seconds into the first half. |
| `events 636/640/641` | **Sequence 1**, with actual start/end times and approximate duration. Database indices remain in technical details. |
| `T0 / T1 / T2` | **Start / Middle / End** of this selected sequence. These are three distinct observations, not a continuous recording. |
| `RECORDED_TRUE` pressure | The source marked the player as under pressure. |
| `RECORDED_FALSE` pressure | No such marker was recorded. That does not prove there was physically no pressure. |
| `NOT_RECORDED` pressure | Pressure information is missing; it is not false or zero. |
| `Ball Receipt*` | Receiving the ball. |
| Observed defending cohort | The defending players visible in this particular view. |
| Source-coordinate units | **Pitch-map units** on StatsBomb's 120-by-80 drawing, not metres. |
| Hull area | Area inside a boundary joining the outermost visible opposing outfield players, in squared map units. Not the complete team's formation. |

The selected moment controls its action/pressure summary and three metric cards.
An expandable table retains all three moments. Display rounding uses two decimal
places; exact original values and units stay in Source details. No physical unit
conversion is performed. The explanatory unit help is available beside the data.

## Motion and readable images

The browser adds short entrance/hover transitions, selected-moment feedback and
an explicit **Previous / Next / Play snapshots** viewer. Playback advances real
images every three seconds, stops at End, pauses when the page is hidden, and
stops when the source selection changes. Playback speed is explicitly unrelated
to match time. Reduced-motion styling removes animation/transitions.

No player trajectories, velocities, intermediate dots, interpolated frames,
causal arrows or simulated video are created. No stock footage or new external
media is downloaded. The decorative UI motion is not football evidence.

`presentation.py` creates three browser-only 1500-by-1200 PNGs. It reuses the
original storyboard input validator and exact observed-player plotting function.
Player/polygon coordinates, team-relative colours, keeper markers and actor
rings remain unchanged. Labels/legend are enlarged and technical UUID/metric
blocks move into HTML details. Partial-view information remains visible.

The original `storyboard.py`, metric functions and source handling are untouched.
The canonical three-panel research image is still the one used for original
VISUAL provenance, MCP digest confirmation and local VLM input. The browser
images have separate versioned digests/source references and do not replace
those original artifacts or acquire benchmark/evidence-verification approval.

Image bytes remain in local server memory/browser responses; job JSON and MCP
responses contain no PNG arrays/base64. Each browser panel is checked against
the same match-scoped UUIDs as the selected source case. No excluded player
coordinates enter the renderer. Source warnings and exclusions remain metadata.

## Language boundary

The local draft prompt now requests normal football wording, explains provider
pressure flags and uses Start/Middle/End. The native model can still emit
technical labels. `language.js` provides a deterministic **display-only** alias
layer for those known terms. It never changes numbers, source records, source
identities, trust pins, verdicts or the saved original model response.

The raw original text remains in an explicitly technical details section. The
plain-language view is not claimed as improved raw-model accuracy, decoded-answer
repair, semantic entailment or human review. Generated assertions still require
checking against evidence. Future evaluation must distinguish raw model output
from the predeclared presentation policy; this task creates no official scores.

Explicit references such as **Start snapshot** also map to T0 for the existing
source-scope checker. This does not guess that "start of the match" means this
sequence's first observation. The original question and source references remain
unchanged; the existing scientific scope rules continue to apply.

## Actual verification

Synthetic structural tests independently check known point locations, actor rings,
camera vertices, pitch orientation, missing-frame/input rejection, exclusion of
outside-camera points, immutability, deterministic images and legend/axis-label
separation. The canonical storyboard remains byte-identical before/after this
presentation renderer. Local HTTP tests check bounded image indices and absence
of binary image arrays from job JSON. Node tests independently cover labels,
timestamps/duration, false versus missing pressure and value-preserving wording.

A real Netherlands-USA C request completed with two native model calls and nine
unchanged typed numeric values. The original PNG digest remains
`b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7`.
All three browser image digests, dimensions and UUID/index/period/timestamp
references were checked. The raw draft contained technical labels; the display
alias removed the targeted codes. This is a lexical check, not a judgment that
the paragraph is semantically correct. Raw prose and actual image pixels were
not read into hosted prompts. A project-owned synthetic figure was visually
checked for readability; actual image contents remain for local human review.

The full Python suite passes **2,891 tests plus 283 subtests** in 447.10
seconds. The 9 new Python cases are included, not added again. Five independent
JavaScript wording tests also pass. Node syntax, Python compilation and both
dependency checks pass. Browser interactions verified spelled-out sequence
labels, Start/Middle/End selection, real-image loading, playback reaching End
and stopping, and End-specific counts/unknown pressure text. No horizontal
overflow was observed at the checked 1280-pixel desktop viewport.

Exact metadata is recorded in `corpus/readable_workspace_audit.json`. Reproduction:

```powershell
$env:PYTHONPATH = 'src;tests'
.\.venv\Scripts\python.exe -m pytest -q
node --test tests/frontend_language.test.cjs
node --check src/tacticscopilot/web_assets/app.js
node --check src/tacticscopilot/web_assets/language.js
```

No dependencies or model downloads were added. Original failed readiness gates,
strict screening, pilot exclusions, scientific thresholds and five MCP contracts
remain unchanged. Final personal labels and official A/B/C scores remain pending
as requested. Existing models, training files, caches and historical runs remain
on disk; no cleanup, PR or merge is part of this change.

## Subsequent match-clock clarification

The website user QA supersedes the earlier period-local clock presentation: it
now projects the source `minute`/`second` fields as the match clock, keeping the
original period timestamps untouched for scientific chronology. A separate
Match moments browser lists recorded incidents without changing candidate rules.
See [WEBSITE_USER_QA.md](WEBSITE_USER_QA.md).
