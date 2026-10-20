# Step 1.8 - Targeted 360 source-anomaly review

**20 October 2026. Evidence audit and provisional research recommendations only.**
No policy was adopted, no human benchmark annotations were created, and no
original screening status was changed.

**Result for the exact 11 Step 1.7 PL_REVIEW cases:** **5 potentially usable** for
restricted camera-observed panel descriptions under the proposed rule below;
**6 unresolved** because pitch-bound anomalies lack a source explanation;
**0 demonstrably not usable** among these 11 for that restricted task. Across
the fixed 29, this would suggest **22 potentially usable / 6 unresolved / 1
not usable**, conditional on policy approval and later human eligibility review.
The last case is the existing local-coverage hard failure, not a new exclusion.
These are not revised PL_PASS results or accepted benchmark counts.

## 1. Authority, sources and preserved results

Reread the approved three-page proposal (unchanged PDF SHA-256
`82a11fdafeb8af9aadbcf00e962d17bd337feab9711ae74ad6106621a18e4923`),
the [corrected selection protocol](transition_selection_protocol.md),
[Step 1.6 report](spatial_screening.md), [Step 1.7 review](spatial_methodology_review.md)
and the corresponding code/runners. The preserved repository baseline is
`d9b912cb0d8599a4f3457feafc223a2baf752065`, branch `hamzzah/data-mcp`.
The proposal requires visible-player limits, deterministic numerical evidence,
independent student reference judgments and matched A/B/C evaluation; its
spatial-evolution emphasis and approximately 30-case goal remain unresolved by
panel-local alternatives. No target count was used to choose this rule.

Data source: **StatsBomb Open Data**, pinned revision
`4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`.
Sources are the [match inventory](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/matches/43/106.json),
[events](https://github.com/statsbomb/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/events),
[360 records](https://github.com/statsbomb/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/three-sixty)
and the [360 Frames specification v1.0.0, pp. 1-3](https://github.com/statsbomb/open-data/blob/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/doc/Open%20Data%20360%20Frames%20v1.0.0%20%281%29.pdf).
Exact case file paths are `data/events/<match_id>.json` and
`data/three-sixty/<match_id>.json` at that revision.

**Source-established:** the specification describes camera polygons and allows
players outside them where manually placed; flags are relative to the event
actor's team and non-actors lack persistent identities. It does not provide a
per-row manual-placement provenance/confidence flag or establish a remedy for
the specific out-of-pitch locations here. Outside-polygon rows are therefore
consistent with a documented phenomenon, not individually proven accurate
manual placements. A bounds violation is confirmed relative to our reference
pitch contract; it is not proof of a physically impossible player location or
of corruption of the entire frame.

The unchanged sensitivity runner was rerun over all 15 title-elimination matches:
59,869 events, 51,413 frames, 44 semantic candidates, 31 complete and **29 complete
non-pilot**. Its raw-source equality, pilot/overlap, UUID and immutability checks
passed. Original counts are preserved:

| Existing policy | Pass | Reject | Review |
| --- | ---: | ---: | ---: |
| Strict v0.1 (PASS_SCREEN) | 4 | 24 | 1 |
| Step 1.7 hypothetical panel-local policy (PL statuses) | 17 | 1 | 11 |

## 2. What was inspected

The source inspection covered all **87 selected panels in the fixed 29**, with
particular review of the **33 panels belonging to the 11 PL_REVIEW cases**.
Cached original UTF-8 JSON was accepted only after every event/frame file's
canonical SHA-256 matched the fresh runner's pinned-source fingerprint. Original
arrays, row order, flags, coordinates and polygons were preserved.

For every panel we checked its scoped event/frame UUID, index, period, timestamp
and actor team; required finite fields/Boolean flags; raw polygon closure and
validity; pitch intersection; actor membership/alignment; polygon/pitch membership
of every player; observed defender row set, distinct positions and nondegeneracy;
and event coverage/local-window fraction. Outside-polygon and out-of-pitch row
sets matched the existing diagnostics exactly. No snapping, repair, rotation,
clipping of points, interpolation or panel replacement occurred.

Operational observed set O_i = finite, on-pitch source dots covered by the
original polygon, boundary included. D_i = the `teammate=false, keeper=false`
subset of O_i. This is an evidence subset, not a modification of raw records.
The original camera-covered defender row set was identical to this on-pitch
set in **every one of the 87 panels**: no questionable point contributed to it.
Eligibility hull areas were checked only as the existing degeneracy guard;
no tactical geometry engine or new tactical metric was implemented.

For the 11 reviews:

- **19 flagged rows in 14 panels**, all outside their camera polygon; **8** of
  those rows in **7 panels / 6 candidates** also violate pitch bounds.
- Source flags identify **6 teammate outfield, 11 opponent outfield and 2
  opponent keeper** rows. **None is the actor.** These are flag-derived roles,
  not independently verified identities or team/keeper truth.
- All 33 actors are on pitch and polygon-covered, marked teammate, aligned with
  the event within <=1 unit (maximum observed separation approximately
  0.000003412). Event actor teams are consistent across each triplet.
- D_i counts remain >=4 with >=3 distinct non-collinear positions and hull area
  >1e-6; the smallest review-panel hull area is 60.065839363528525. All local
  fractions remain >=0.80; the smallest is 0.8447720077383674. Flags, polygons,
  keeper checks, selected frames and chronology otherwise pass. The six bounds
  reviews are deliberately not called satisfied coordinate gates.

This establishes structural consistency of the retained evidence, not camera
calibration accuracy, correct hidden flags or video-verified football truth.

## 3. Exact 11-case evidence

R01-R11 are report row references only. Full candidate IDs appear in the outcome
table. All source indices/UUIDs below are unchanged; T0 is the gain UUID in the
candidate ID. Roles below are relative to each panel's event actor/gaining team B.

| Ref / match / period / B | T0 index: UUID | T1 index: UUID | T2 index: UUID |
| --- | --- | --- | --- |
| R01 / 3869117 / 2 / Netherlands | 1864: 029b16e6-47cd-4793-842b-c2790a2a509a | 1867: 321cc34c-66ee-4f80-a217-30fc006f8b54 | 1871: e535437b-9ef4-406e-82b6-68bbe2e94fca |
| R02 / 3869118 / 1 / Senegal | 187: b74d62f4-98b0-482e-8bea-50010ac4fdea | 190: a67dcd82-76bb-418d-8429-b79174aa676e | 195: 38580f63-64f0-4932-aa7d-8c28ccee3c1c |
| R03 / 3869151 / 1 / Argentina | 490: 257dbd38-5e5c-4568-85bc-382bc9e64ece | 493: 83e0321f-db9f-44f6-a6bc-ad9332738e5c | 500: 4c01a973-9e19-4ae1-8dd0-d66ce262f992 |
| R04 / 3869151 / 1 / Argentina | 851: e09e5961-f1f3-4d62-9a68-e6db788b5d64 | 853: 89e3f935-cb7e-4431-9d94-37b232b21d74 | 854: d54b1b84-a611-4104-9e1a-0667b390b787 |
| R05 / 3869151 / 2 / Argentina | 3846: b5d2e033-440a-45fc-8008-d9f83c97a128 | 3848: 6c4443d9-aa3c-43af-ad53-3f5b6eec1dc6 | 3851: c465b487-1701-412a-afa5-edc6af90bfcd |
| R06 / 3869219 / 2 / Japan | 1909: 78ebbf53-94fa-499e-8459-e330ad6d8be3 | 1912: 7e5355fa-dfd2-40ae-a133-58ea4c6ee193 | 1914: 97734f34-6e02-4e86-b03d-c9d858dd8c92 |
| R07 / 3869254 / 1 / Portugal | 1512: 2bd7779a-03ce-4108-8e19-7d2fb8bbdd4f | 1526: 1bd90d4c-1445-4360-a06b-eb804490b4d7 | 1530: 0308626a-680c-4267-806a-f1bb76af61bc |
| R08 / 3869354 / 1 / England | 506: 25962007-f0ce-45d8-9d23-199088b0cd41 | 509: ab637088-d200-4d11-bee1-31539abf3cf0 | 511: db092a2b-6ed4-438f-a943-901067f574f0 |
| R09 / 3869420 / 1 / Brazil | 908: 43580e77-14b0-410b-bf32-ba16d30408d1 | 911: b5a39b06-53e9-432e-ab5c-631253ba1304 | 915: 2ea2c3be-aa86-4180-95c0-4adfede118e2 |
| R10 / 3869552 / 1 / Morocco | 682: 256906a8-fb65-40bc-a725-603d3bb64959 | 690: 911fc2fa-a75b-4cf9-aa54-19c9655e088f | 696: b5eb575d-ef12-4c73-9411-986aaaea338f |
| R11 / 3869552 / 1 / France | 1263: df2d9999-d8e1-4ba4-bfee-1ad4a09f5349 | 1270: dabda56a-a8cb-44cd-917b-89e1f1288e75 | 1274: cb1a19dc-3fbe-4858-9fbf-cd15037eaac3 |

All rows in the next table have `actor=false` and lie **outside the raw camera
polygon**. T/O = source teammate/opponent; all roles are anonymous source flags.
C = on pitch, outside camera only. CP = outside both camera and pitch, with the
violated bound shown. Row offsets are zero-based within that exact source frame,
never player identities. No listed row belongs to D_i.

| Ref | Panel | Flagged row | Source role | Anomaly | Inside event local window? |
| --- | --- | ---: | --- | --- | --- |
| R01 | T0 | 9 | O outfield | CP (y>80) | No |
| R02 | T0 | 6 | T outfield | CP (y>80) | No |
| R02 | T0 | 12 | O outfield | CP (y>80) | No |
| R02 | T1 | 1 | T outfield | CP (y>80) | No |
| R03 | T2 | 0 | T outfield | C | No |
| R04 | T2 | 1 | O outfield | C | No |
| R04 | T2 | 5 | T outfield | C | No |
| R05 | T0 | 1 | T outfield | C | No |
| R05 | T0 | 5 | O outfield | C | No |
| R05 | T0 | 7 | T outfield | CP (y>80) | No |
| R05 | T1 | 2 | O outfield | C | No |
| R06 | T1 | 15 | O outfield | C | Yes |
| R07 | T0 | 0 | O outfield | CP (x<0) | No |
| R07 | T1 | 0 | O outfield | C | No |
| R07 | T1 | 1 | O outfield | C | No |
| R08 | T0 | 7 | O outfield | C | No |
| R09 | T0 | 2 | O outfield | C | No |
| R10 | T2 | 10 | O keeper | CP (x>120) | No |
| R11 | T2 | 10 | O keeper | CP (x>120) | No |

The eight pitch anomalies comprise five y>80, one x<0 and two x>120 rows. Both
out-of-pitch keepers are marked as opponents of the actor; the specification's
known keeper/team-flag caveat is another reason not to infer their true side.
No keeper flag or coordinate is corrected. A dot's exclusion from D_i does not
establish that its bounds anomaly is harmless or explained.

### Task relevance and provisional dispositions

**P** = potentially usable only for the proposed observed-only task under a
reviewed revised policy. **U** = unresolved source-handling evidence; not a
claim that every within-panel description is impossible. No reviewed case
requires a **not usable** recommendation for missing actor/local/defender evidence.
D and minimum local coverage refer to all three panels after restricting the
analysis view to O_i; displayed local fractions are rounded only for readability.

| Ref / candidate ID | D counts T0/T1/T2 | Minimum local fraction | Provisional disposition | Evidence relevance / remaining issue |
| --- | --- | ---: | --- | --- |
| R01 / 3869117:2:029b16e6-47cd-4793-842b-c2790a2a509a | 6/5/5 | 0.973878 | U | Observed D/actor/local inputs unchanged, but the separately recorded bounds anomaly has no source explanation. |
| R02 / 3869118:1:b74d62f4-98b0-482e-8bea-50010ac4fdea | 5/5/4 | 0.972787 | U | Observed D/actor/local inputs unchanged, but the separately recorded bounds anomaly has no source explanation. |
| R03 / 3869151:1:257dbd38-5e5c-4568-85bc-382bc9e64ece | 10/10/7 | 1.000000 | P | On-pitch non-actor(s) outside camera and local window; excluded from all supported measurement/visual inputs. No other review remains. |
| R04 / 3869151:1:e09e5961-f1f3-4d62-9a68-e6db788b5d64 | 8/8/7 | 0.898786 | P | On-pitch non-actor(s) outside camera and local window; excluded from all supported measurement/visual inputs. No other review remains. |
| R05 / 3869151:2:b5d2e033-440a-45fc-8008-d9f83c97a128 | 5/5/5 | 0.906160 | U | Observed D/actor/local inputs unchanged, but the separately recorded bounds anomaly has no source explanation. |
| R06 / 3869219:2:78ebbf53-94fa-499e-8459-e330ad6d8be3 | 8/8/7 | 0.916564 | P | Excluded opponent lies in the local window; observed-cohort description only. No local-pressure absence or nearest-actual-defender claim. |
| R07 / 3869254:1:2bd7779a-03ce-4108-8e19-7d2fb8bbdd4f | 5/6/4 | 0.995825 | U | Observed D/actor/local inputs unchanged, but the separately recorded bounds anomaly has no source explanation. |
| R08 / 3869354:1:25962007-f0ce-45d8-9d23-199088b0cd41 | 9/6/6 | 0.965308 | P | On-pitch non-actor(s) outside camera and local window; excluded from all supported measurement/visual inputs. No other review remains. |
| R09 / 3869420:1:43580e77-14b0-410b-bf32-ba16d30408d1 | 5/7/9 | 0.844772 | P | On-pitch non-actor(s) outside camera and local window; excluded from all supported measurement/visual inputs. No other review remains. |
| R10 / 3869552:1:256906a8-fb65-40bc-a725-603d3bb64959 | 8/8/6 | 0.985341 | U | Observed D/actor/local inputs unchanged, but the separately recorded bounds anomaly has no source explanation. |
| R11 / 3869552:1:df2d9999-d8e1-4ba4-bfee-1ad4a09f5349 | 8/6/6 | 0.982972 | U | Observed D/actor/local inputs unchanged, but the separately recorded bounds anomaly has no source explanation. |

For **R03, R04, R08 and R09**, the flagged points lie outside the event-local
window and do not enter the retained observed defender cohort. For **R06**
(Japan-Croatia), T1 row 15 is an opponent outfield dot **inside the +/-12 local
window but outside the camera polygon**. It occupies an unobserved portion of
that window. It must never support a nearest-defender, open-lane or no-pressure
claim, nor may its removal be narrated as a defender being absent from the field.
R06 is potentially usable only for explicitly observed-cohort descriptions;
questions requiring full local coverage or this player remain unsupported.

All five P cases retain independent actor/event, polygon, defender-count and
nondegeneracy evidence; their 15 panels have at least five observed defending
outfield dots. Removing excluded non-actors from a **derived input view** leaves
the existing D counts/hull guards and local fractions numerically unchanged.
Those calculations depend on D_i or polygon+event, not the excluded points.
This is input-dependence evidence, not proof that every future tactical metric
or explanation is safe. An all-raw-player span, a distance to a listed dot,
attack support involving an excluded teammate, or a lane/pressure assertion
requiring unseen space would depend on questionable information and is prohibited
or unavailable for that question. A nearest **camera-observed** defender distance
would need a later independently verified metric and explicit limited wording.

For **R01, R02, R05, R07, R10 and R11**, eligible camera-observed inputs also
remain intact, but source coordinates violate the reference pitch contract.
The specification supplies no per-row cause, validated uncertainty bound or
correction rule. An out-of-pitch non-actor outside the polygon could reflect an
off-field position, manual estimate or another recording issue; available records
do not distinguish these explanations. The audit does not prove a broader frame
fault, yet cannot establish that the contradiction is safely resolved. Keep all
six U pending provider clarification or independent source evidence. No arbitrary
small-error tolerance, clipping or automatic dismissal is proposed.

## 4. Proposed global source-handling rule (not approved or implemented)

**Draft name: CAMERA_OBSERVED_ONLY_PANEL_LOCAL_v0.1.** Apply this same rule to
every panel/candidate in any later adopted dataset scope, irrespective of match,
score, attractiveness or model output. It is an amendment to a future panel-local
policy, not a relaxation of strict v0.1 or a new interpretation of old results.

1. Validate the full original record first: required structure, finite locations,
   actual Boolean flags, UUID integrity, event/actor correspondence and valid
   unmodified polygon. A malformed point/flag may not be silently dropped to pass.
2. Construct a separate analysis view O_i using only on-pitch dots covered by the
   original camera polygon. Preserve every raw point/flag and the exclusion
   reason, panel UUID and source row offset. Boundary points remain covered;
   no geometry is moved, repaired or rounded.
3. An **on-pitch, out-of-camera non-actor** may be excluded from numerical inputs,
   later visual inputs and spatial narrative claims without disqualifying the
   candidate **for a predeclared task using only O_i**, provided the actor remains
   camera-observed, all required evidence/gates remain satisfied, and no other
   unresolved source contradiction remains. Record the original manual-placement
   flag and a separate task-specific proposed handling decision, not a false
   assertion that the excluded dot was observed or correct.
4. Retain out-of-pitch anomalies as a separate blocking review, even when those
   dots are outside camera and do not enter D_i. Actor, orientation, keeper/team,
   off-camera-event and other contradictions also remain blocking. An unavailable
   required observation means not usable for that task; ambiguous evidence stays
   unresolved. This audit supplies no source basis for removing a bounds review.
5. Keep all applicable numerical gates: actor tolerance <=1, >=4 observed defending
   outfield dots, >=3 distinct non-collinear positions/hull >1e-6, valid polygon
   and pitch-intersection areas >1e-6, covered event and >=0.80 of the clipped
   +/-12 local window. Keep semantics/timing, three selected frames, repeated-frame
   reviews, missing-middle warnings and pilot/overlap rules unchanged. Missing
   inputs never become zero or pass; no alternative panel/gain is tried.
6. Future questions/metrics must declare their required observed domain and
   eligible source inputs. Unsupported or excluded-player-dependent claims return
   insufficient evidence, not absence or fabricated numbers. Do not use shared
   cohorts, tracking, whole-team compactness, player identities or causal language.

The justification for step 3 is the documented possibility of outside-camera
positions combined with demonstrated independence of the restricted calculation
inputs. It does **not** certify each manually placed point, prove calibration or
make step 4 unnecessary. The rule is deliberately narrower than deleting every
manual-placement/coordinate reason. All five P recommendations are conditional
on this task restriction; broader tactical questions can still be unresolved.

### Applying the same draft reasoning to all 29

| Research accounting only | Count |
| --- | ---: |
| Existing Step 1.7 PL_PASS cases, unchanged | 17 |
| Of the 11 PL_REVIEW: potentially usable under the draft task-specific handling | 5 |
| Of the 11 PL_REVIEW: unresolved bounds/source handling | 6 |
| Of the 11 PL_REVIEW: not usable for the restricted task | 0 |
| Existing PL_REJECT, unchanged | 1 |
| Hypothetical potentially usable total, before approval/human review | 22 |

The complete accounting is **29 = 22 potential + 6 unresolved + 1 hard failure**.
The 22 is a conditional increase of five over Step 1.7's 17, not an executed
reclassification by official code. Both original result tables remain unchanged.
No new benchmark entries exist. The same rule leaves England-France T0 index
2667, UUID `c42580f9-3aaa-4fef-b29b-c7361b71553c`, not usable: its local-window
fraction is 0.7742267982029654 (<0.80). Excluding its on-pitch non-actor outside
the camera cannot rescue this polygon/event coverage failure. This negative
control prevents the handling rule from becoming a blanket recovery rule.

The two known complete pilots remain excluded; no missing frame or excluded
possession is restored. Semantic scope still caps the pool at **29**, and even
resolving six reviews would only produce the previously described non-hard-rejected
upper bound of 28 before human attrition. Thirty validated cases remain unproven
and unavailable from the fixed pool under these rules. A triplet is one case,
not three independent benchmark events.

## 5. Reproducible source checks and verification

In the unchanged environment, from the repository in PowerShell:

```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe tests/smoke_spatial_sensitivity.py --offline-only
.venv\Scripts\python.exe -u tests/smoke_spatial_sensitivity.py > "$env:TEMP\tactics_step18_baseline.txt"
```

**211 existing tests passed; 16 existing policy self-checks passed; pip check
passed. Live sensitivity/baseline: PASS, 15/15 matches, 29/29 candidates**, with
all Step 1.6/1.7 counts and exact identities reproduced. The strict diagnostics
again hash to `89593d77918506cd45174cff0737d5adbb858e3b40292b4591713b1996adde68`.
No dependencies, source code or existing tests were changed. Runtime versions:
Python 3.14.3, statsbombpy 1.22.0, Shapely 2.1.2, GEOS 3.13.1, NumPy 2.5.4,
requests 2.34.2, pytest 9.1.1.

For independent reproduction of the row/cohort checks, run the following Python
outside the repository or via stdin with PYTHONPATH=src from its root. It reads
only genuine pinned raw sources through the existing helper, crosschecks the
fresh baseline hashes, and prints derived flags/counts, not player coordinates.
It does not approve policy or annotate humans. All 29 are checked; summaries
of the 11 review cases are printed. Polygon construction is only for these source
checks and the existing nondegeneracy guard, not a new tactical-metric engine.

```python
import json, math, sys, tempfile
from functools import cache
from pathlib import Path
from shapely.geometry import Point, Polygon, MultiPoint, box
sys.path.insert(0, "tests")
from smoke_data import raw
from smoke_knockout_semantics import fingerprint

log = Path(tempfile.gettempdir()) / "tactics_step18_baseline.txt"
rows = [json.loads(s) for s in log.read_text(encoding="utf-8-sig").splitlines()
        if s.startswith("{")]
refs = {r["match"]["match_id"]: r["match"] for r in rows if "match" in r}
cases = [r for r in rows if "panel_local" in r]
assert len(refs) == 15 and len(cases) == 29
@cache
def source(kind, mid, key):
    records = raw(f"{kind}/{mid}.json")
    assert fingerprint(records) == refs[mid]["source_hashes"][f"{kind}/{mid}.json"]
    assert len(records) == len({r[key] for r in records})
    return {r[key]: r for r in records}
def on_pitch(p):
    x, y = p["location"]
    return 0 <= x <= 120 and 0 <= y <= 80
audit_rows = []
for case in cases:
    s = case["strict"]; mid = s["match_id"]; flags = []; counts = []
    for panel, d in s["panels"].items():
        uid = d["event_uuid"]
        e = source("events", mid, "id")[uid]
        f = source("three-sixty", mid, "event_uuid")[uid]
        a = f["visible_area"]; assert a[:2] == a[-2:]
        poly = Polygon(list(zip(a[::2], a[1::2]))); assert poly.is_valid
        assert poly.area > 1e-6 and poly.intersection(box(0,0,120,80)).area > 1e-6
        assert poly.covers(Point(e["location"])) and e["team"]["id"] == d["team_id"]
        x,y = e["location"]
        window = box(x-12,y-12,x+12,y+12).intersection(box(0,0,120,80))
        fraction = poly.intersection(window).area / window.area
        assert math.isclose(fraction, d["local_coverage_fraction"], abs_tol=1e-12)
        if case["panel_local"]["status"] != "PL_REJECT": assert fraction >= 0.80
        ps = f["freeze_frame"]
        covered = {i for i,p in enumerate(ps) if poly.covers(Point(p["location"]))}
        bad = {i for i,p in enumerate(ps) if i not in covered or not on_pitch(p)}
        observed = covered - bad
        actors = [i for i,p in enumerate(ps) if p["actor"]]
        assert len(actors) == 1 and actors[0] in observed and ps[actors[0]]["teammate"]
        assert math.dist(ps[actors[0]]["location"], e["location"]) <= 1
        old_D = {i for i in covered if not ps[i]["teammate"] and not ps[i]["keeper"]}
        new_D = {i for i in observed if not ps[i]["teammate"] and not ps[i]["keeper"]}
        assert old_D == new_D and len(new_D) == d["defender_count"] >= 4
        assert MultiPoint([ps[i]["location"] for i in new_D]).convex_hull.area > 1e-6
        counts.append(len(new_D))
        for i in sorted(bad):
            p = ps[i]
            flags.append((panel, uid, i, p["actor"], p["teammate"], p["keeper"],
                          i not in covered, not on_pitch(p)))
    audit_rows.append([s["candidate_id"], counts, flags])
    if case["panel_local"]["status"] == "PL_REVIEW":
        print(s["candidate_id"], counts, flags)
print("AUDIT_SHA256", fingerprint(audit_rows))
```

The fuller read-only audit also rechecked local fractions against the original
diagnostics and confirmed identical defender row sets/hull guards across all 87
panels. Raw-source fingerprints were unchanged before/after inspection. The
snippet was executed against fresh pinned files; its ordered 29 candidate-ID/
count/flag summaries match the separate hash-checked source inspection:
`467b54c8d2e59e8dda42cff83b763b2496a110cdb8cb4f4d76cf6b56d4b95075`
(canonical JSON SHA-256 from the existing fingerprint helper).
Scratch analysis and derived logs remain outside Git; neither raw source-bearing
ledgers nor coordinate dumps are part of this report.

## 6. Implications and remaining decisions

This is a **proposed evidence-handling amendment**, not proof of a scientifically
validated tactical benchmark. It fits the proposal's visible-player limits and
Python-supplied numbers, but retains Step 1.7's narrower panel-local question
and cannot deliver shared-cohort structural evolution or continuous movement.
Camera membership, source flags and finite coordinates still require scientific
caution; excluded defenders may exist in strategically important unseen space.
Future metrics need independent numerical verification and appropriate coverage.

Both students must review the draft rule and restricted questions before any
formal independent annotations. Research P/U recommendations here are not their
ELIGIBLE/INELIGIBLE labels, failure-mechanism labels or adjudicated reference truth.
Human uncertainty and no-clear-failure outcomes remain legitimate; hard failures
cannot be waived. Changes to claims/sample size require lecturer discussion;
there is no permission to revise semantic scope merely to reach 30.

For any later A/B/C comparison, use the same reviewed cases, source references,
O_i-only measurement inputs and exclusion/coverage metadata in every condition.
Any future image/VLM input must use the same eligible observed evidence, not
reveal withheld dots as extra spatial evidence to C. Keep numeric evidence and
B/C literature context matched, and score unsupported/uncertain answers fairly.
No count, pressure absence, whole-team shape or causal story may rely on excluded
rows or unobserved space. Questions needing unavailable evidence must be marked
unanswerable consistently across conditions. Small sample size, match clustering
and data-informed calibration of this already inspected pool limit inference.

**Outstanding:** joint/lecturer methodology decision; task-specific relevance and
coverage contracts; possible provider/source clarification for six bounds cases;
independent human eligibility and labels; later metric checks; and the external
inference/licensing question documented in [Step 1.1](data_feasibility.md).
No StatsBomb-derived images were rendered or committed, and no source frames
were sent to an external AI service in this audit. Only this document changes;
all prior data, protocols, tests, code and results remain unchanged. Stop for
independent Step 1.8 review before any policy adoption or later implementation.

![StatsBomb logo](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/img/SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png)
