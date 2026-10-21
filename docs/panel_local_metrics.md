# Step 1.10 - Evidence-grounded panel-local metrics

**21 October 2026. Numerical evidence only; no revised benchmark policy adopted.**
Baseline: `b1fdb2a3e4543bfa035153f318a05a2a8e701425`, `hamzzah/data-mcp`.
All prior tracked files, scientific results, pilot exclusions and protocols remain
unchanged. Step 1.8's 22 potentially usable cases remain a research recommendation.

## Authority and scope

The approved three-page proposal was reread in full and visually inspected,
SHA-256 `82a11fdafeb8af9aadbcf00e962d17bd337feab9711ae74ad6106621a18e4923`.
It assigns exact numerical geometry to Python, limits analysis to visible
anonymous players and requires independent numerical checks and matched A/B/C
evaluation. Complete [Step 1.6](spatial_screening.md),
[1.7](spatial_methodology_review.md), [1.8](spatial_anomaly_review.md) and
[1.9](observed_evidence_view.md) were read, together with EvidenceView.

Source: **StatsBomb Open Data**, revision
`4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`:
[event records](https://github.com/statsbomb/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/events),
[360 frames](https://github.com/statsbomb/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/three-sixty),
[360 specification](https://github.com/statsbomb/open-data/blob/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/doc/Open%20Data%20360%20Frames%20v1.0.0%20%281%29.pdf).
Frame reference is `(match_id, event_uuid)` in `three-sixty`; no independent
capture timestamp or persistent player identity is invented.

## Exact definitions and output contract

[`compute_panel_metrics(view)`](../src/tacticscopilot/metrics.py) accepts only the
existing EvidenceView as its position/flag source. Let D be its on-pitch,
camera-covered rows with teammate=false and keeper=false, relative to the event
actor's team. Let a be its sole corresponding camera-observed actor.

| Metric key | Definition | Unit | Additional requirements |
| --- | --- | --- | --- |
| observed_defending_outfield_count | Number of row observations in D, including separate rows at equal positions. | observed_rows | Consistent evidence and reliable actor-relative cohort context. A genuine empty retained set gives 0, never a claim of zero defenders on the field. |
| nearest_observed_defender_distance | min over d in D of sqrt((a.x-d.x)^2+(a.y-d.y)^2). | StatsBomb_coordinate_units | Observed corresponding actor and at least one observed opposing outfield row. Uses the actor dot, not an event/pass-end substitute. |
| observed_defending_cohort_hull_area | Shapely area of the convex hull of distinct D positions. | StatsBomb_coordinate_units_squared | >=3 distinct non-collinear points and area >1e-6. Reuses the existing structural degeneracy guard without changing any protocol threshold. |

Shapely's [convex hull](https://shapely.readthedocs.io/en/2.1.2/reference/shapely.convex_hull.html)
provides the minimum convex enclosure. No hull vertices or player coordinates
are returned. Duplicate positions retain distinct **row** observations for the
count; distance/hull do not invent distinct identities, and duplicate-position
uncertainty is explicit. Calculations use full floating-point values without
rounding, rotations, point clipping, interpolation or geometric repair.

The JSON-ready result has metric/evidence versions, a shared source reference
(match, UUID, index, period, original timestamp and actor team), and three named
records. Each has its exact definition, unit, `AVAILABLE` or `UNAVAILABLE`, raw
numeric value or null, explanatory unavailable reasons, required source row
references, observation counts/checks and limitations. Original EvidenceView
issue instances (including row references) and sorted issue codes are retained.
Top-level uncertainty declares observed-only arithmetic and source review needs;
`interpretation` is null and `benchmark_eligibility` is always `NOT_ASSESSED`.
No complete raw event, frame, excluded position or model/API call is included.

## Input quality and unavailable values

Use views built by Step 1.9. Additional defensive checks reject malformed or
internally inconsistent dataclasses: source metadata, finite typed observations,
Boolean flags, camera validity/area, on-pitch polygon membership, ordered unique
source row partitions, exclusion/issue consistency, actor references and keeper
contradictions. Invalid input returns three `UNAVAILABLE` values with
`INVALID_EVIDENCE_VIEW`; source fields that cannot be validated are null. Rows are
never silently dropped to make a metric available. A view cannot authenticate
its own provenance or reconstruct raw information deliberately omitted by Step
1.9; callers retain the verified adapter/join/source audit responsibilities.

All three metrics conservatively require reliable actor-relative source context.
Actor count/location/teammate mismatch, excluded actor, possible orientation,
keeper contradictions, event off-camera/bounds flags or any unknown unresolved
source code block arithmetic with `UNRESOLVED_SOURCE_CONTEXT`. Missing required
actor context also fails closed. These are metric input guards, not new selector
criteria, labels or benchmark-policy gates.

OUTSIDE_CAMERA and OUTSIDE_PITCH alone allow literal retained-cohort arithmetic,
because those excluded positions are not inputs. **Neither warning is resolved**:
the original issues remain and source_review_required stays true. In particular,
arithmetic availability does not recover the six unresolved bounds cases or
adopt Step 1.8's proposed source-handling policy. An available number on a rejected
case does not waive its local-coverage failure or any other eligibility gate.

For otherwise valid context, count may be 0; distance is unavailable when D is
empty; hull is unavailable with too few distinct points, collinearity, area <=1e-6
or a failed geometry operation. Unavailable values remain null, never fabricated
zeros. Exact coincidence can legitimately give distance 0; it carries no pressure
interpretation. Numeric availability and scientific interpretation are separate.

## Scientific limitations

These are three independent single-frame source-coordinate quantities. The count
is not the whole defensive team. A defender outside camera may be closer to the
actor. A convex hull describes the retained point set; it is not whole-team
compactness, width, a complete formation, or proof of visible empty space inside
the hull. With a concave camera polygon it can bridge unobserved areas.

No pressure absence, open lane, defensive failure, causal inference, tracking,
speed, identity matching, movement arrows or cross-panel shape change is computed
or licensed by these values. Three snapshots do not establish the same player
cohort over time. Source flags/calibration are not independently verified by
mathematical agreement. Future questions still require their own reviewed
coverage and evidence contracts. No benchmark sampling, human annotation,
storyboard, MCP, RAG, VLM, agent or UI is implemented.

## Reproduction

Use the unchanged isolated environment: Python 3.14.3, Shapely 2.1.2 / GEOS
3.13.1, statsbombpy 1.22.0, pytest 9.1.1, NumPy 2.5.4, requests 2.34.2.
No installation or dependency-file change was required.

```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe -u tests/smoke_metrics.py
```

Offline: **355 tests passed = 306 unchanged existing + 49 new synthetic tests**;
dependency check passed. Known 3-4-5 distance, right-triangle and fractional
rectangle areas supply independent expected answers. Other tests cover exclusions,
duplicates, empty/collinear/near-degenerate sets, actor uncertainty, unknown issues,
malformed/inconsistent views/flags, deterministic JSON and unchanged inputs.
Requests/socket connections are blocked in the new unit tests.

The online runner first executes the **unchanged Step 1.9 smoke check**, including
all 15 match baselines, 29 non-pilot case identities, 87 frames and source equality.
It then independently extracts observations from pinned raw records using ray
casting with boundary inclusion, recomputes distances with squared differences
and square root, and computes hull area using a monotone chain plus shoelace sum
without Shapely. Thus numerical checks do not call the production metric to
generate reference values. Comparison tolerance is rel_tol=1e-12 / abs_tol=1e-9
for floating-point agreement, not a selection threshold or coordinate correction.

## Measured pinned-source results

**Online smoke: PASS.** All 15 eligible knockout matches were accounted for,
including matches with no complete non-pilot triplets. The unchanged selector,
strict screener and Step 1.9 reproduction retained 59,869 events / 51,413 frames,
44 semantic / 31 complete / 29 complete non-pilot candidates. Strict results stay
**4 PASS_SCREEN / 24 REJECT / 1 REVIEW**, and the Step 1.7 hypothetical policy stays
**17 PL_PASS / 1 PL_REJECT / 11 PL_REVIEW**.

All **87 selected panels** reproduce Step 1.9's defender counts, **1,197 observed
rows / 20 excluded rows**. All **261 metric values** (87 per metric) are numerically
available and independently checked. No value is substituted for a missing
observation. This includes arithmetic on cases still rejected/reviewed by the
unchanged eligibility policies: availability is not benchmark recovery.

Representative checks below were fixed by evidence category before seeing metric
values. These are individual panels, not four human-validated cases. Displayed
values alone are rounded to nine decimals; the runner compares full values.
All other 83 panels receive the same independent checks.

| Evidence category / match / panel / index | Frame UUID | Count | Nearest observed distance | Observed hull area | Unresolved source codes |
| --- | --- | ---: | ---: | ---: | --- |
| Strict PASS / 3869254 / T0 / 178 | 72706484-640c-4978-87bb-04e7d1311326 | 9 | 3.695024002 | 1182.322825259 | None detected |
| Hypothetical PL_PASS, strict REJECT / 3869117 / T0 / 636 | 86b138d7-361c-410b-ad0d-306fad7bc674 | 7 | 1.948134098 | 838.066107635 | None detected |
| Japan-Croatia anomaly / 3869219 / T1 / 1912 | 7e5355fa-dfd2-40ae-a133-58ea4c6ee193 | 8 | 6.733609397 | 1036.149375345 | OUTSIDE_CAMERA |
| Unresolved pitch anomaly / 3869117 / T0 / 1864 | 029b16e6-47cd-4793-842b-c2790a2a509a | 6 | 1.063984334 | 310.706762241 | OUTSIDE_CAMERA, OUTSIDE_PITCH |

All original EvidenceView issues remain: outside-camera flags in **15 panels**
and pitch-bound flags in **7 panels**, overlapping. Step 1.8's same 11 review
cases retain the five conditional and six unresolved research dispositions; the
England-France local-coverage hard failure remains excluded. No case is promoted.
In Japan-Croatia T1, excluded opponent row 15 remains outside the metric's input
row references despite being inside the event-local window. The 6.733609397 value
cannot establish the nearest defender on the entire field or pressure absence.
For the pitch-anomaly example, raw row 9 is unused but its two warnings remain
unresolved. The six bounds cases still require source adjudication.

View/raw/source fingerprints and prior diagnostics remain unchanged after
calculation; repeated execution produces identical JSON-ready values. The exact
Step 1.8/1.9 cohort summary hash remains
`467b54c8d2e59e8dda42cff83b763b2496a110cdb8cb4f4d76cf6b56d4b95075`.
Canonical SHA-256 of the 87 ordered candidate/panel/metric results is
`e67bb8264878f0b157501bc894efa7813b6aef231538a592f25e23200d67a222`.
Small last-bit differences between Shapely and shoelace arithmetic fall within
the stated comparison tolerance; no exact bit-equality claim across independent
floating-point algorithms or future library versions is made.

## File scope and remaining uncertainty

Only the metric module, synthetic tests, reproducible smoke runner and this
report are added. Existing EvidenceView, selector, spatial screener, protocols,
tests, reports, dependency versions and pilot exclusions remain unchanged. No raw
datasets, full source-bearing ledgers, player-coordinate dumps, secrets, images,
weights or temporary caches are committed. The runner emits derived summaries
and four numerical checks only; local logs remain outside Git.

The implementation verifies the mathematics of these narrowly defined inputs.
It does not validate camera calibration, provider flags, human tactical labels,
the hypothetical benchmark methodology or the final sample size. Future
interpretation/coverage contracts and both students' independent annotations
remain separate work. [StatsBomb licensing/attribution limitations](data_feasibility.md)
continue to apply; no source frames are transferred to an external AI service.
Stop for independent Step 1.10 audit before any renderer or model integration.

![StatsBomb logo](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/img/SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png)
