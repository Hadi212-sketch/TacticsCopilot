# Step 1.6 - Spatial eligibility screening

**Executed 20 October 2026; provisional protocol v0.1; spatial module 0.1-spatial.1.**

All 15 title-elimination matches reproduced Step 1.5: **59,869 events, 51,413
frames, 44 semantic candidates, 31 complete triplets, 29 complete non-pilot
candidates**. Screening those fixed 29 produced **4 PASS_SCREEN, 24 REJECT and
1 REVIEW**. No thresholds, semantic choices or pilot exclusions were changed.
PASS_SCREEN is machine eligibility, not independent human validation or a
verified defensive-failure label. The protocol remains subject to pair review.

## Contract and implementation

Authority: corrected [protocol Sections 4-6](transition_selection_protocol.md),
[Step 1.4](semantic_discovery.md) and [Step 1.5](knockout_semantic_yield.md).
Baseline commit: `c7300edfb455bbf7b3853618e2523634ea084785`.
The runner asserts byte equality (apart from checkout line endings) with that
commit for the protocol, selector, adapter, Step 1.5 runner and report.

[`screen_spatial_candidate`](../src/tacticscopilot/spatial.py) accepts a Step 1.4
ledger row plus full match-scoped event/frame lists. It does not choose alternate
anchors or panels. It preserves inputs and emits scoped UUID/index/time/team
references, evaluated gates, all issues with check names and evidence, parameters,
and a deterministic status. Invalid prerequisite inputs leave dependent gates
`NOT_EVALUATED` with a blocking reason. Rejection takes precedence over review;
any unresolved review blocks a pass. `GAP_INTERMEDIATE` is a non-blocking warning.

The implemented rules are unchanged:

- Validate scoped unique event/frame IDs, joins, panel source equality, core
  fields, finite locations and actual Boolean actor/teammate/keeper flags.
  Selected missing frames reject; a duplicate is ambiguous, never a replacement.
- Require exactly one actor, `teammate=true`, event team B and distance <=1 source
  coordinate unit. Flag a potentially matching 180-degree rotation; never apply
  it. Inspect `off_camera` on selected and required semantic evidence. Absence of
  this true-only flag differs from explicit null; null is review evidence.
- Require explicitly closed, valid, finite polygons with >=3 distinct vertices,
  raw area >1e-6 and pitch-intersection area >1e-6. No closure, buffering,
  snapping or validity repair. Clip only a derived polygon view to [0,120]x[0,80].
  Out-of-pitch event/player coordinates require review and remain unchanged.
- Exclude outside-camera players from D_i and flag their source row positions.
  D_i is precisely polygon-covered `teammate=false, keeper=false` dots, not the
  full defensive team. Require >=4, >=3 distinct non-collinear positions and
  hull area >1e-6. Hull areas are degeneracy guards only, not tactical metrics.
- Require event coverage and >=0.80 coverage of its pitch-clipped +/-12-unit
  local window, with boundaries included.
- For C=intersection of the three pitch-clipped polygons, require
  area(C)/min area(V_i)>=0.50, min count(D_i)/max count(D_i)>=2/3, >=3 D_i dots
  inside C in each panel, and each shared-region hull area >1e-6.
- Review multiple keepers per side or a sole actor's keeper flag contradicting
  its supplied event position ID (1=goalkeeper). An absent optional position
  stays unevaluated, without inventing a position; explicit null/malformed
  position is reviewed. This optional comparison is available in all 87 real
  panels screened here.
- Detect exact repeated player-position/flag multisets and polygons (cyclic
  start/reversed winding allowed for equality only), producing
  `REVIEW_REUSED_FRAME`. Record every intervening located B action and whether
  its own frame exists; no interpolation or persistent player identity.

All primary panels have B actors; raw coordinates stay in their supplied view.
A suspect frame is never rotated into eligibility. The spatial function relies
on the unchanged semantic selector for gain, continuity, timing and scope, while
also checking selected-panel identity and chronological consistency.

## Data, dependencies and reproduction

Data source: **StatsBomb Open Data**, pinned revision
`4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`:
[match inventory](https://github.com/statsbomb/open-data/blob/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/matches/43/106.json),
[event files](https://github.com/statsbomb/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/events),
[360 files](https://github.com/statsbomb/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/three-sixty),
[360 specification](https://github.com/statsbomb/open-data/blob/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/doc/Open%20Data%20360%20Frames%20v1.0.0%20%281%29.pdf).
The existing statsbombpy adapter follows moving master. The runner compares every
retrieved record/value and original order with the pinned raw files; only the
adapter's explicit match_id is added. It checks UUID uniqueness and orphan joins
before screening. All comparisons passed; no retrieval failures or runtime
errors occurred in the completed smoke run.

Tested in the existing isolated `.venv`: Python **3.14.3**, statsbombpy **1.22.0**,
Shapely **2.1.2**, bundled GEOS **3.13.1**, NumPy **2.5.4**, requests **2.34.2**,
pytest **9.1.1**. Only Shapely was added and pinned in requirements.txt; no
system-wide installation. `pip check`: no broken requirements.
Official Shapely 2.1.2 documentation checked for
[boundary-inclusive covers](https://shapely.readthedocs.io/en/2.1.2/reference/shapely.covers.html),
[validity](https://shapely.readthedocs.io/en/2.1.2/reference/shapely.is_valid.html)
and [intersection precision](https://shapely.readthedocs.io/en/2.1.2/reference/shapely.intersection.html).
Default double precision is used without a precision grid or threshold rounding.

From the repository, in PowerShell:

```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe -u tests/smoke_spatial.py
```

**Offline: 211 passed** (152 existing + 59 spatial synthetic cases), network
blocked in the new unit tests. Coverage includes valid/invalid polygons, actor
counts/flags/team correspondence, distance and rotation diagnostics, raw point
bounds, outside-camera exclusion, keeper ambiguity, local 0.80 and common 0.50
boundaries, count ratio 2/3, shared counts, degeneracy tolerance, malformed core
fields, missing/duplicate/orphan frames, repeated observations, missing middle
frames, explicit null versus false, precedence, determinism and input immutability.

**Online smoke: PASS.** All 15 baselines and the exact 44/31/29 pool reproduced;
Argentina-France and Argentina-Croatia also reproduced their full Step 1.4
summary dictionaries. All 29 screens were repeated identically. SHA-256
fingerprints of match metadata, events, frames and each candidate were unchanged
before/after selection and screening. Output includes canonical source hashes,
all selected UUIDs, numeric diagnostics, and every issue; no raw source-bearing
ledger or downloaded dataset is written by the runner. Full output was inspected
locally outside the repository; the tables below retain derived results only.

## Per-match measured results

Events/frames count whole source match files; selection uses periods 1-4.
R16=Round of 16, QF=quarter-final, SF=semi-final. Group matches, third-place
playoff and shootouts remain excluded. P/R/V mean PASS_SCREEN/REJECT/REVIEW.
Complete means the three selected UUIDs actually have frames, before spatial
checks. Only the final has pilot removals (2); the Argentina-Croatia semifinal
has no complete semantic triplets to screen. All rows were retrieved and examined.

| Match ID and teams | Stage | Events | Frames | Semantic | Complete | Screened non-pilot | P | R | V |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3869117 Netherlands - United States | R16 | 3582 | 3174 | 3 | 2 | 2 | 0 | 2 | 0 |
| 3869118 England - Senegal | R16 | 3505 | 3102 | 3 | 3 | 3 | 0 | 3 | 0 |
| 3869151 Argentina - Australia | R16 | 4150 | 3482 | 5 | 5 | 5 | 0 | 4 | 1 |
| 3869152 France - Poland | R16 | 3618 | 3059 | 2 | 0 | 0 | 0 | 0 | 0 |
| 3869219 Japan - Croatia | R16 | 4559 | 4089 | 2 | 1 | 1 | 0 | 1 | 0 |
| 3869220 Morocco - Spain | R16 | 4750 | 4342 | 1 | 1 | 1 | 0 | 1 | 0 |
| 3869253 Brazil - South Korea | R16 | 4046 | 3471 | 2 | 2 | 2 | 0 | 2 | 0 |
| 3869254 Portugal - Switzerland | R16 | 3422 | 2930 | 4 | 3 | 3 | 1 | 2 | 0 |
| 3869321 Netherlands - Argentina | QF | 4708 | 3888 | 2 | 2 | 2 | 1 | 1 | 0 |
| 3869354 England - France | QF | 3239 | 2749 | 2 | 2 | 2 | 0 | 2 | 0 |
| 3869420 Croatia - Brazil | QF | 5145 | 4511 | 2 | 1 | 1 | 0 | 1 | 0 |
| 3869486 Morocco - Portugal | QF | 3381 | 2880 | 1 | 1 | 1 | 0 | 1 | 0 |
| 3869519 Argentina - Croatia | SF | 3806 | 3127 | 3 | 0 | 0 | 0 | 0 | 0 |
| 3869552 France - Morocco | SF | 3551 | 2926 | 4 | 3 | 3 | 0 | 3 | 0 |
| 3869685 Argentina - France | Final | 4407 | 3683 | 8 | 5 | 3 | 2 | 1 | 0 |
| **Total (15 matches)** | | **59869** | **51413** | **44** | **31** | **29** | **4** | **24** | **1** |

## Attrition and evidence

Reason counts below are **candidate-level**, counted once per code per candidate;
they overlap and must not be summed as independent exclusions.

| Reason | Candidates | Detailed diagnostic occurrences |
| --- | ---: | --- |
| REJECT_COMPARABILITY | 24 | 24 common-coverage failures, 24 shared-count failures, 6 count-ratio failures. |
| REJECT_GEOMETRY | 24 | 24 shared-region hull degeneracies, all overlapping the comparability failures. |
| REJECT_LOCAL_COVERAGE | 1 | One T0 window fraction 0.7742267982029654 (<0.80), event itself covered. |
| REVIEW_COORDINATES | 6 | 7 panels with out-of-pitch player coordinates; all six candidates already rejected. |
| REVIEW_MANUAL_PLACEMENT | 12 | 15 panels with outside-camera players; 11 candidates rejected, 1 review-only. |
| GAP_INTERMEDIATE | 5 | 5 intermediate UUIDs without frames; 4 rejected candidates and 1 pass. |

All 87 selected frames existed, had valid polygons/required player structure,
exactly one actor matching team B and its location within 1 unit (maximum distance
0.0000034119689629856723), and at least four camera-covered defending outfield
dots. No real actor/orientation, keeper, repeated-frame, structural, missing
selected-frame or polygon-validity flags occurred. These checks passing does not
prove source flags are correctly coded. All required real panel gates were
evaluated; no unavailable value was reported as zero. A genuine empty common
intersection does have area/count zero.

All 24 rejects fail common coverage (fractions 0 to 0.4694156864548353), shared
counts and shared geometry. The shared-geometry failure follows the insufficient
common cohort; it is not evidence that the full observed defensive formation is
collinear. The local failure is England-France T0 index 2667, UUID
`c42580f9-3aaa-4fef-b29b-c7361b71553c`. Review flags remain recorded on rejected
cases but cannot waive their hard failures.

The next table is a derived audit inventory, not raw match/player data.
Candidate ID is match:period:T0-UUID. Index triplets identify the exact source
panels; the runner emits their full UUIDs as well. f=area(C)/min area(V_i);
D=panel defender counts; S=shared-region counts, all in T0/T1/T2 order.
Display fractions are rounded to six decimals **only here**, never in decisions.
Reason abbreviations: C=REJECT_COMPARABILITY, G=REJECT_GEOMETRY,
L=REJECT_LOCAL_COVERAGE, Q=REVIEW_COORDINATES, M=REVIEW_MANUAL_PLACEMENT,
I=GAP_INTERMEDIATE. P/R/V use the status meanings above; '-' means no reasons.

| Candidate ID | Indices T0/T1/T2 | Status | f | D | S | Reasons |
| --- | --- | --- | ---: | --- | --- | --- |
| 3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674 | 636/640/641 | R | 0.000000 | 7/6/6 | 0/0/0 | C,G |
| 3869117:2:029b16e6-47cd-4793-842b-c2790a2a509a | 1864/1867/1871 | R | 0.000000 | 6/5/5 | 0/0/0 | C,G,Q,M |
| 3869118:1:b74d62f4-98b0-482e-8bea-50010ac4fdea | 187/190/195 | R | 0.000000 | 5/5/4 | 0/0/0 | C,G,Q,M |
| 3869118:2:20a80e62-4d69-46e0-af45-15bca24ec1db | 2158/2161/2164 | R | 0.128954 | 9/7/7 | 0/2/2 | C,G |
| 3869118:2:61d2cd3f-9f19-410b-854c-3973a8aeecd3 | 2264/2277/2285 | R | 0.000000 | 10/7/6 | 0/0/0 | C,G |
| 3869151:1:257dbd38-5e5c-4568-85bc-382bc9e64ece | 490/493/500 | V | 0.708883 | 10/10/7 | 8/6/7 | M |
| 3869151:1:e09e5961-f1f3-4d62-9a68-e6db788b5d64 | 851/853/854 | R | 0.469416 | 8/8/7 | 2/4/4 | C,G,M |
| 3869151:2:bd7f08b5-4766-41cd-addd-8f68cfede375 | 3443/3446/3452 | R | 0.164095 | 10/7/8 | 1/1/1 | I,C,G |
| 3869151:2:b5d2e033-440a-45fc-8008-d9f83c97a128 | 3846/3848/3851 | R | 0.000000 | 5/5/5 | 0/0/0 | C,G,Q,M |
| 3869151:2:61474458-ee7a-4b2f-ac41-8485a9f7f625 | 3968/3977/3978 | R | 0.000000 | 8/5/6 | 0/0/0 | I,C,G |
| 3869219:2:78ebbf53-94fa-499e-8459-e330ad6d8be3 | 1909/1912/1914 | R | 0.233740 | 8/8/7 | 2/2/1 | C,G,M |
| 3869220:1:9dca92cd-ef2c-4df9-84db-9735dc721711 | 1872/1876/1879 | R | 0.188927 | 6/8/7 | 0/2/2 | C,G |
| 3869253:1:35af0cf6-5ff3-4074-9ea2-9e183f473bbb | 1864/1867/1870 | R | 0.000000 | 6/7/6 | 0/0/0 | C,G |
| 3869253:1:bb82f61f-edb1-4956-8436-a0f181c0fda8 | 1948/1955/1957 | R | 0.000000 | 4/5/5 | 0/0/0 | C,G |
| 3869254:1:72706484-640c-4978-87bb-04e7d1311326 | 178/180/183 | P | 0.726207 | 9/10/7 | 5/6/5 | - |
| 3869254:1:e0b70474-063a-4a70-98af-1d67f7733aa4 | 881/894/903 | R | 0.000000 | 7/8/6 | 0/0/0 | C,G |
| 3869254:1:2bd7779a-03ce-4108-8e19-7d2fb8bbdd4f | 1512/1526/1530 | R | 0.000000 | 5/6/4 | 0/0/0 | I,C,G,Q,M |
| 3869321:1:f607d048-24f4-4251-894e-cebdbd092d70 | 212/216/217 | R | 0.000000 | 10/6/6 | 0/0/0 | C,G |
| 3869321:2:ca217b7c-8d74-4292-8bbc-f24fa559d7b9 | 2283/2288/2295 | P | 0.949402 | 8/8/9 | 5/8/9 | - |
| 3869354:1:25962007-f0ce-45d8-9d23-199088b0cd41 | 506/509/511 | R | 0.000000 | 9/6/6 | 0/0/0 | C,G,M |
| 3869354:2:c42580f9-3aaa-4fef-b29b-c7361b71553c | 2667/2673/2677 | R | 0.000000 | 5/8/4 | 0/0/0 | C,G,L,M |
| 3869420:1:43580e77-14b0-410b-bf32-ba16d30408d1 | 908/911/915 | R | 0.036607 | 5/7/9 | 0/2/0 | C,G,M |
| 3869486:2:989bc6dc-decb-4f31-996a-572eb9ad80bd | 2037/2041/2046 | R | 0.000000 | 9/8/7 | 0/0/0 | C,G |
| 3869552:1:256906a8-fb65-40bc-a725-603d3bb64959 | 682/690/696 | R | 0.000000 | 8/8/6 | 0/0/0 | C,G,Q,M |
| 3869552:1:df2d9999-d8e1-4ba4-bfee-1ad4a09f5349 | 1263/1270/1274 | R | 0.000000 | 8/6/6 | 0/0/0 | C,G,Q,M |
| 3869552:1:f82be48d-f92a-4206-818e-d62389b7d45d | 1343/1347/1348 | R | 0.000000 | 10/7/4 | 0/0/0 | C,G |
| 3869685:1:c6286bd5-028c-4630-982e-741e07ea10b7 | 330/331/336 | P | 0.771733 | 10/9/9 | 8/9/8 | - |
| 3869685:2:9e2d32d8-49ae-4286-8b36-9c45519de62c | 2641/2647/2656 | P | 0.580804 | 9/10/10 | 7/7/6 | I |
| 3869685:4:1d83faaa-e707-4bef-9f88-e131da4595ec | 4339/4349/4355 | R | 0.000000 | 5/6/4 | 0/0/0 | I,C,G |

### Remaining cases and human adjudication

All four passes require later independent human eligibility review. The sole
review-only candidate is Argentina-Australia, period 1, indices 490/493/500:
T2 player row 0 (zero-based, an anonymous row reference only) lies outside its
camera polygon. It is excluded from observed defenders and retained unchanged;
all numeric eligibility gates still pass (f=0.7088832115780506, defender ratio
0.7, shared counts 8/6/7). This requires cited source adjudication or a versioned
policy change. It remains REVIEW; simply ignoring the issue is not resolution.

Exact selected UUID references for the five non-hard-rejected cases:

| Match / status | T0 UUID | T1 UUID | T2 UUID |
| --- | --- | --- | --- |
| 3869151 / REVIEW | 257dbd38-5e5c-4568-85bc-382bc9e64ece | 83e0321f-db9f-44f6-a6bc-ad9332738e5c | 4c01a973-9e19-4ae1-8dd0-d66ce262f992 |
| 3869254 / PASS_SCREEN | 72706484-640c-4978-87bb-04e7d1311326 | 431d066e-ce0d-4ceb-9eb7-32fa15451684 | da4dd724-c729-4200-935c-84741b3d8d1b |
| 3869321 / PASS_SCREEN | ca217b7c-8d74-4292-8bbc-f24fa559d7b9 | 46f3961f-9983-45b8-83f2-0fa00e888e95 | 3c7f02b1-cba5-4009-bcba-324c063dbfe1 |
| 3869685 / PASS_SCREEN | c6286bd5-028c-4630-982e-741e07ea10b7 | 7f83471e-3415-49c7-b8f2-712efa88a3bd | 9fc64e8a-78ad-4304-b548-9c09c42ea308 |
| 3869685 / PASS_SCREEN | 9e2d32d8-49ae-4286-8b36-9c45519de62c | 4fe42e31-db7d-4940-b785-6825496290f0 | b48b46bf-a2a4-4906-9ae4-94a8ed9a142d |

The second final pass (period 2, T0 index 2641) retains GAP_INTERMEDIATE at
index 2649, UUID `eaef3589-114e-4a04-b08c-7821ec3b85db`. Its selected endpoints
are observed; the missing intermediate structure remains unknown.

## Yield, limits and verification boundaries

**Current machine-eligible yield: 4.** With all 24 hard rejects retained, the
optimistic upper bound is **5** if the single review can be resolved legitimately;
unresolved reviews contribute zero usable cases. Later human screening may
reduce either number. No annotations or independent human eligibility decisions
were generated, and no benchmark was sampled or frozen. A 30-case benchmark is
not achievable from this fixed pool under the current protocol: even before
spatial checks there were only 29 complete non-pilot candidates. This finding is
not permission to change thresholds or substitute later anchors/panels.

Camera coverage and shared-region requirements strongly restrict the observed
pool and may favour slowly progressing/centrally filmed sequences. Results do
not establish population representativeness, full-team visibility, persistent
player identity, continuous motion, defensive failure or objective tactical
labels. Actor correspondence does not independently validate camera calibration
or hidden team/keeper miscoding. Coordinates remain StatsBomb units, not metres.

StatsBomb attribution and [license limitations](data_feasibility.md) continue to
apply. No data were sent to an AI service. No raw datasets, source-bearing
candidate ledgers, caches, secrets or weights are included. Only the new spatial
module, synthetic tests, smoke runner, this report and the Shapely requirement
are task changes. Existing data/semantic logic and all numerical/sampling rules
remain unchanged. No tactical metrics, renderer, MCP, RAG, VLM or UI were built.

The completed checks establish reproducible provisional screening, not pair
approval of the methodology. The next action is independent Step 1.6 review.

![StatsBomb logo](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/img/SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png)
