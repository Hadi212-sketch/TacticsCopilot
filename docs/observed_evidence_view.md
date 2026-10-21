# Step 1.9 - Camera-observed evidence view

**Verified 21 October 2026. Representation layer only; no benchmark policy adoption.**
The fixed 29 cases / 87 selected frames reproduce the previously audited observed
cohorts exactly. There are **1,197 retained player observations and 20 excluded
rows** across those panels. These are row observations, not distinct identities.
Every payload declares `benchmark_eligibility: NOT_ASSESSED`.

## Contract and usage

[`build_evidence_view(match_id, event, frame)`](../src/tacticscopilot/evidence_view.py)
returns a frozen `EvidenceView` with immutable nested tuples/dataclasses. It has
no network, filesystem, adapter or model-service calls. Inputs are the existing
adapter's nested event/frame dictionaries, **both carrying explicit match_id**;
bare pinned JSON must first be scoped by the verified caller. Original records
are neither retained by reference nor modified. Optional source extras are not
copied into the view. The caller retains raw records for internal audit.

```python
from tacticscopilot.evidence_view import build_evidence_view, EvidenceViewError

# event/frame are already retrieved, joined and match-scoped by the data layer.
view = build_evidence_view(match_id, event, frame)
observed_defenders = view.observed_defending_outfield
payload = view.to_observed_payload()  # Fresh JSON-ready data; no service call.
```

| Element | Exact representation / meaning |
| --- | --- |
| Source reference | Match ID, unchanged event UUID, index, period, timestamp, event type ID and actor team ID. No reconstructed time or possession-team substitution. |
| Observed player | Original zero-based `source_row_index`, unchanged `(x,y)`, and actual Boolean `actor`, `teammate`, `keeper` flags. Only on-pitch AND polygon-covered points, boundary included. |
| Observed defending outfield | Literal `teammate=false, keeper=false` subset of observed rows, relative to the event actor team. Contradictory flags remain issues; this subset is not independent team/identity truth. |
| Actor | Original actor row references; `actor_observation` only when the source has exactly one actor and that row is observed. `actor_correspondence` checks one actor, teammate=true and distance <=1, independently of visibility/keeper issues; it is not an overall reliability verdict. |
| Camera/pitch | Original closed polygon vertices/order, camera area, intersection area with the inclusive [0,120]x[0,80] pitch, and pitch bounds. No repaired geometry or altered dot. Clipped polygon vertices are not exported. |
| Exclusions | `ExcludedRow` retains row index, actor-relative flags and all applicable reasons; **no excluded coordinates are stored in the view**. OUTSIDE_CAMERA and OUTSIDE_PITCH can apply together. |
| Visibility/uncertainty | Event camera/pitch membership, absent/false/true off_camera, optional actor position ID, counts and explicit source issues. Counts describe retained evidence, never unseen-player absence. |
| Observed payload | Allowlisted fresh dictionaries/lists: observed rows/positions, defender row references, actor row, source references, polygon/visibility information, exclusion references/reasons, issues and limitations. No raw event/frame, arbitrary extras, excluded positions or persistent player IDs. |

The payload also omits raw event location: an excluded actor's position must not
leak through a copied event or actor object. Camera/pitch boundary coordinates
remain geometry, not player observations. Internal excluded-row flags remain
available on the view; the payload exposes only their references and reasons.
Mutating a payload cannot change the view or original inputs.

## Validation and uncertainty

Required event fields: scoped IDs, positive integer index/period, timestamp in
HH:MM:SS.mmm form, type/team objects with positive integer IDs, finite 2D location.
Event ID must parse as a UUID and frame.event_uuid must equal it exactly, without
normalisation. Every player row must have a finite 2D location and three actual
Boolean flags. Integers, strings, nulls or missing flags are not coerced. All rows
are validated **before** any membership filtering, including excluded rows.

Missing frame raises `EvidenceViewError` with code `FRAME_MISSING`. Invalid
required structure raises `INVALID_STRUCTURE`; scoped-ID disagreement raises
`IDENTITY_MISMATCH`. Malformed or unusable visibility raises `INVALID_VISIBILITY`
(non-finite/missing polygon arrays are structural errors). Errors include a field
reference, never source values; no partial view is returned. A missing frame is
not an empty observed cohort. An explicitly empty player array retains ACTOR_COUNT
uncertainty, rather than asserting no players are on the field.

Camera polygons must already be explicitly closed, finite, valid and have at
least three distinct vertices. Both raw and pitch-intersection area must exceed
the existing 1e-6 structural degeneracy tolerance. No closure, snapping, buffering,
coordinate clipping/rotation or validity repair occurs. Boundary inclusion uses
Shapely [covers](https://shapely.readthedocs.io/en/2.1.2/reference/shapely.covers.html);
[validity](https://shapely.readthedocs.io/en/2.1.2/reference/shapely.is_valid.html)
is checked before intersection/membership. Polygon extension beyond the pitch is
permitted; off-pitch players remain excluded even if inside that polygon.

Structurally valid source contradictions return explicit issues, not a passing
eligibility result: OUTSIDE_CAMERA, OUTSIDE_PITCH, EVENT_OUTSIDE_PITCH,
EVENT_OUTSIDE_CAMERA, EVENT_OFF_CAMERA, ACTOR_COUNT, ACTOR_CORRESPONDENCE,
ACTOR_NOT_OBSERVED, POSSIBLE_ORIENTATION, ACTOR_KEEPER_CONTRADICTION and
MULTIPLE_KEEPERS. Orientation is diagnostic only; keeper checks use the complete
source row set, including exclusions. Pitch-bound reviews never disappear through
filtering. Outside-camera membership does not prove a manual placement's cause,
accuracy or whether the player was physically off the field.

Absent optional off_camera/position stays unknown. Supplied malformed/null values
raise an error under this representation contract; supplied false remains false.
This conservative boundary does not change the existing screener's review
treatment of optional nulls. Detectable actor/keeper contradictions remain
diagnostics; undetectable flag/calibration errors remain limitations.

No minimum-defender, local-coverage, common-region or candidate-eligibility gate
is run by this layer. Even a view without issues establishes **only** structural
membership. Required task coverage, source adjudication and all existing screening
decisions remain the caller's separate responsibility. One supplied pair cannot
prove source authenticity, match competition, list-wide UUID uniqueness/orphans,
capture independence or chronological continuity; the existing adapter/audit
runner validates those applicable prerequisites.

## Reproduction and measured results

Baseline commit: `f1b3632a66908d815cd8ad356722b12b60f6b2cb`.
Authority: corrected [protocol](transition_selection_protocol.md), complete
[Step 1.6](spatial_screening.md), [Step 1.7](spatial_methodology_review.md) and
[Step 1.8](spatial_anomaly_review.md), including its exact 11 review references.
Data source: **StatsBomb Open Data**, pinned revision
`4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`:
[events](https://github.com/statsbomb/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/events),
[360 records](https://github.com/statsbomb/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/three-sixty),
[360 specification](https://github.com/statsbomb/open-data/blob/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/doc/Open%20Data%20360%20Frames%20v1.0.0%20%281%29.pdf).
The prior source-handling findings are preserved, not reinterpreted as approval.

```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe tests/smoke_spatial_sensitivity.py --offline-only
.venv\Scripts\python.exe -u tests/smoke_evidence_view.py
```

**306 offline tests passed: 211 unchanged existing tests + 95 new synthetic tests.**
They cover scope/UUID validation, required fields/unknown flags, boundary inclusion,
actor/opponent/keeper contradictions, separate bounds/camera exclusions, polygon
invalidity, missing frames, precise row references, no coordinate conversion,
no excluded-coordinate leakage (including an excluded actor), JSON determinism,
immutable nested values and unchanged inputs. Requests/socket connections are
blocked in the new unit tests. Existing sensitivity self-checks: **16 passed**.
Dependency check: **no broken requirements**. The evidence module reuses the
already pinned Shapely **2.1.2**; no dependencies or installations changed.
Tested Python **3.14.3**, GEOS **3.13.1**, statsbombpy **1.22.0**, pytest **9.1.1**,
NumPy **2.5.4**, requests **2.34.2**.

**Online smoke: PASS.** The new runner first executes the unchanged strict
15-match reproduction and checks original per-case statuses/diagnostics and pilot
exclusions, then independently reads pinned records for all 87 selected panels.
Every retrieved source file matches the fresh baseline's canonical source hash.
Every observed row/flag/location and defending cohort matches independent raw
polygon/pitch membership and the audited baseline. Repeated builds/payloads agree;
source and prior diagnostic fingerprints remain unchanged. Every preexisting
tracked file is checked against Step 1.8. No source discrepancy occurred.

| Measured quantity | Result |
| --- | --- |
| Full baseline | 15 matches; 59,869 events; 51,413 frames; 44 semantic / 31 complete / 29 non-pilot |
| Original strict result, unchanged | 4 PASS_SCREEN / 24 REJECT / 1 REVIEW |
| Existing Step 1.7 policy, unchanged | 17 PL_PASS / 1 PL_REJECT / 11 PL_REVIEW |
| Evidence views | 29 cases / 87 panels; 1,197 observed rows; 20 excluded rows |
| Source issue occurrences | OUTSIDE_CAMERA in 15 panels; OUTSIDE_PITCH in 7 panels; reasons overlap |
| Step 1.8 review subset | Same 11 cases / 33 panels / 19 excluded non-actor rows; 8 rows also out of pitch |
| Prior research dispositions | Same 5 potentially usable / 6 unresolved; no promotion |

The twentieth excluded row is the previously documented England-France hard
local-coverage failure, outside the 11 reviews. Its status remains unchanged.
The 29 ordered candidate/count/flag summaries exactly reproduce Step 1.8 hash
`467b54c8d2e59e8dda42cff83b763b2496a110cdb8cb4f4d76cf6b56d4b95075`.
The unchanged strict diagnostic hash remains
`89593d77918506cd45174cff0737d5adbb858e3b40292b4591713b1996adde68`.

All five potentially usable cases and six unresolved cases retain the source
references, defender triplets and anomaly flags listed in Step 1.8; the runner
prints their references/flags/counts only. For Japan-Croatia, T1 UUID
`7e5355fa-dfd2-40ae-a133-58ea4c6ee193`, row 15 remains excluded and flagged. The
runner confirms it is an opponent outfield dot inside the event's +/-12 window
but outside camera; it is absent from the payload's observation list. The payload
explicitly prohibits pressure-absence/lane claims. This is a negative evidence
check, not proof of an absent defender or a future model's behaviour.

## Preservation and limits

The semantic selector, spatial screener, protocol, sensitivity policy, pilot
exclusions, earlier tests/reports and numerical thresholds remain byte-identical
apart from checkout line endings. The Step 1.8 conditional 22-case recommendation
remains research; no benchmark size, human labels or revised policy is approved.
No tactical metrics, hull calculations, deltas, tracking, arrows, labels,
storyboards, AI services, MCP, database or UI are implemented here.

Only the evidence module, synthetic tests, reproducible smoke runner and this
report are added. No raw datasets, complete source-bearing ledgers, player
coordinate dumps, images, secrets or weights are committed. Smoke output contains
derived references/diagnostics only; local logs remain outside Git. The payload
is source-derived evidence: its name/data minimisation does not grant permission
for external AI transfer. [StatsBomb attribution/licensing limits](data_feasibility.md)
and source uncertainty still apply. Future metrics/renderers must respect the
observed-only boundary and all independently reviewed task/coverage requirements.
Stop for independent Step 1.9 review.

![StatsBomb logo](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/img/SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png)
