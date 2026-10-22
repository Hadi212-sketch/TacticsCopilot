# Step 1.7 - Spatial methodology feasibility review

**Measured 20 October 2026. Provisional sensitivity investigation, not an adopted
protocol, human annotation, benchmark freeze or tactical-metric implementation.**

The strict baseline reproduces **4 PASS_SCREEN / 24 REJECT / 1 REVIEW**. A
separately named hypothetical policy, **PANEL_LOCAL_SENSITIVITY_v0.1**, gives
**17 PL_PASS / 1 PL_REJECT / 11 PL_REVIEW** on exactly the same **29 complete
non-pilot semantic candidates**. There are **13 additional machine passes** for
independent per-panel descriptions. Those 13 cases remain strict rejects;
no case becomes a human-validated defensive-failure example. The semantic
ceiling remains 29; neither policy establishes the proposed 30-case benchmark.

## Authority, sources and fixed baseline

The approved three-page `TacticsCopilot-Proposal-HamzzahKattan.pdf` was reread
completely, with all pages rendered and visually inspected. Page 1 assigns exact
numbers to deterministic Python geometry and interpretation to the VLM. Page 2
requires matched A/B/C inputs, independent human reference judgments and limits
claims to visible anonymous players. Page 3 envisages approximately 40-50
candidates leading to approximately 30 cases and motivates interpreting spatial
change across snapshots. A panel-local study preserves several of these goals
but narrows that last question; it needs explicit methodological review.

All reports were reread: [1.1](data_feasibility.md), [1.2](data_interface.md),
[corrected 1.3/1.3.1](transition_selection_protocol.md),
[1.4](semantic_discovery.md), [1.5](knockout_semantic_yield.md) and
[1.6](spatial_screening.md), together with the data, semantic and spatial code,
existing spatial tests and audit runners. The preserved Git baseline is
`01fe52bffe392130ed3ca2624b25de4fc1489640`.

Data source: **StatsBomb Open Data**, revision
`4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`:
[competition 43 / season 106 inventory](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/matches/43/106.json),
[events](https://github.com/statsbomb/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/events),
[360 records](https://github.com/statsbomb/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/three-sixty),
and [360 specification v1.0.0, all three pages](https://github.com/statsbomb/open-data/blob/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/doc/Open%20Data%20360%20Frames%20v1.0.0%20%281%29.pdf).
The reread specification matches a fresh official download byte-for-byte
(SHA-256 `dd15b0d0075bcb6c4758f3d111745d3c09b8bdde68c9bd8e9dea2fad2e1924fc`).
It establishes camera-limited event-associated frames, anonymous non-actor
players, actor-relative flags and possible manually placed dots outside the
polygon. The case measurements below are our derived analysis, not StatsBomb's
tactical interpretations. No new football validity study was performed.

## Controlled alternative: exact logic

The new [sensitivity runner](../tests/smoke_spatial_sensitivity.py) first executes
unchanged `smoke_spatial.main()`, which retrieves all 15 matches via the existing
adapter, compares every record and order with pinned JSON, checks joins and
source immutability, runs the unchanged semantic selector and applies the
unchanged pilot/overlap exclusions. It verifies every previously tracked file
against the Step 1.6 commit, then checks the exact 29-case ID set, per-case strict
status/reasons/indices/counts/common fraction and all 15 per-match counts against
the preserved Step 1.6 report. A mismatch aborts before alternative evaluation.
This is not a reinterpretation of old aggregate counts or a new candidate search.

An independent policy function reclassifies those fresh **strict diagnostics**;
it intentionally reuses verified geometry instead of duplicating its
implementation. Only these exact diagnostic check/reason instances, with no
panel attribution, cease being eligibility gates in the hypothetical policy:

| Omitted diagnostic check | Original reason | Capability intentionally relinquished |
| --- | --- | --- |
| common_coverage | REJECT_COMPARABILITY | >=0.50 common-region coverage. |
| shared_defender_count | REJECT_COMPARABILITY | >=3 defenders in that same region per panel. |
| defender_count_ratio | REJECT_COMPARABILITY | Cross-panel defender-count ratio >=2/3. |
| shared_defender_degeneracy | REJECT_GEOMETRY | Nondegenerate defender hulls inside the common region. |

**Everything else is retained**, including exactly three selected frames,
structure, source contradictions, actor/location <=1, orientation and keeper
reviews, pitch bounds, valid unmodified polygons, >=4 camera-covered defending
outfield dots and per-panel nondegeneracy (area >1e-6), event coverage and >=0.80
of the pitch-clipped +/-12-unit local window. All semantic/time thresholds stay
unchanged. No dot, polygon, event, UUID or endpoint is altered or substituted.
The optional event-position comparison keeps Step 1.6's treatment of absence;
explicit null does not acquire a new interpretation.

The function removes **specific checks, not whole reason categories**: a
per-panel REJECT_GEOMETRY remains a hard failure. All reviews, repeated-frame
warnings and GAP_INTERMEDIATE remain active as before. Unknown checks stay
active. Omissions are retained separately as diagnostics; the strict result is
never overwritten. Precedence is PL_REJECT, then PL_REVIEW, then PL_PASS.
A proposed pass additionally requires each applicable per-panel gate to be true;
an unexpected unavailable/failed required gate aborts rather than becoming a
pass. All 87 real selected panels had their applicable gates evaluated.

No common-region metric, count ratio or shared hull is licensed as a panel-local
comparison merely because it was calculable in the strict diagnostics. This
policy changes the supported task, not the credibility of the rejected strict
comparison. It has no production selector integration and is not official v0.1.

## Actual yield and per-match differences

Both executions reproduce **59,869 events, 51,413 frames, 44 semantic candidates,
31 complete triplets and 29 after the two known complete pilot exclusions**.
Group matches, playoff 3869684 and shootout selection remain excluded. The final
pilot possessions 27 and 52, with connected overlap exclusions, remain out;
other previously documented pilot contexts do not add eligible cases. Candidate
identities and panels are identical between policies.

| Transition from strict to hypothetical policy | Cases |
| --- | ---: |
| PASS_SCREEN -> PL_PASS | 4 |
| REJECT -> PL_PASS | 13 |
| REJECT -> PL_REVIEW | 10 |
| REJECT -> PL_REJECT | 1 |
| REVIEW -> PL_REVIEW | 1 |
| **Total** | **29** |

Thus 23 strict hard rejects cease being hard rejects, but only **13** become
additional passes; ten still require review. Of those 13 new passes, **nine**
already met the original count ratio and **four** also fail that ratio. The
13-case gain belongs to the specified bundle of four gate omissions; it cannot
be attributed to common-area fraction alone. The four ratio-affected recovered
cases are match/T0-index 3869118/2264, 3869151/3968, 3869321/212 and
3869552/1343, identified by their omitted defender_count_ratio diagnostics.

P/R/V columns below mean PASS/REJECT/REVIEW within the named policy: strict P
means PASS_SCREEN; local P means PL_PASS. They are different eligibility claims.
Counts are candidate-level. The strict pass pool spans 3 matches; the hypothetical
local pass pool spans 10. Zero-candidate matches were still retrieved and checked.

| Match ID and teams | Fixed cases | Strict P/R/V | Local P/R/V | Additional passes |
| --- | ---: | --- | --- | ---: |
| 3869117 Netherlands - United States | 2 | 0/2/0 | 1/0/1 | 1 |
| 3869118 England - Senegal | 3 | 0/3/0 | 2/0/1 | 2 |
| 3869151 Argentina - Australia | 5 | 0/4/1 | 2/0/3 | 2 |
| 3869152 France - Poland | 0 | 0/0/0 | 0/0/0 | 0 |
| 3869219 Japan - Croatia | 1 | 0/1/0 | 0/0/1 | 0 |
| 3869220 Morocco - Spain | 1 | 0/1/0 | 1/0/0 | 1 |
| 3869253 Brazil - South Korea | 2 | 0/2/0 | 2/0/0 | 2 |
| 3869254 Portugal - Switzerland | 3 | 1/2/0 | 2/0/1 | 1 |
| 3869321 Netherlands - Argentina | 2 | 1/1/0 | 2/0/0 | 1 |
| 3869354 England - France | 2 | 0/2/0 | 0/1/1 | 0 |
| 3869420 Croatia - Brazil | 1 | 0/1/0 | 0/0/1 | 0 |
| 3869486 Morocco - Portugal | 1 | 0/1/0 | 1/0/0 | 1 |
| 3869519 Argentina - Croatia | 0 | 0/0/0 | 0/0/0 | 0 |
| 3869552 France - Morocco | 3 | 0/3/0 | 1/0/2 | 1 |
| 3869685 Argentina - France | 3 | 2/1/0 | 3/0/0 | 1 |
| **Total (15 matches)** | **29** | **4/24/1** | **17/1/11** | **13** |

### Exact case-level decisions

Candidate ID is match:period:T0 UUID. Index triplets refer to unchanged source
events; all selected UUIDs and numeric diagnostics are emitted by the runner.
Full strict reasons remain in Step 1.6 and in this run's output. The last column
lists **all retained local reason codes**, abbreviated Q=REVIEW_COORDINATES,
M=REVIEW_MANUAL_PLACEMENT, L=REJECT_LOCAL_COVERAGE, I=GAP_INTERMEDIATE.
A dash means no retained reasons. PL_PASS is never strict PASS_SCREEN.

| Candidate ID | T0/T1/T2 indices | Strict status | Hypothetical status | Retained reasons |
| --- | --- | --- | --- | --- |
| 3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674 | 636/640/641 | REJECT | PL_PASS | - |
| 3869117:2:029b16e6-47cd-4793-842b-c2790a2a509a | 1864/1867/1871 | REJECT | PL_REVIEW | Q,M |
| 3869118:1:b74d62f4-98b0-482e-8bea-50010ac4fdea | 187/190/195 | REJECT | PL_REVIEW | Q,M |
| 3869118:2:20a80e62-4d69-46e0-af45-15bca24ec1db | 2158/2161/2164 | REJECT | PL_PASS | - |
| 3869118:2:61d2cd3f-9f19-410b-854c-3973a8aeecd3 | 2264/2277/2285 | REJECT | PL_PASS | - |
| 3869151:1:257dbd38-5e5c-4568-85bc-382bc9e64ece | 490/493/500 | REVIEW | PL_REVIEW | M |
| 3869151:1:e09e5961-f1f3-4d62-9a68-e6db788b5d64 | 851/853/854 | REJECT | PL_REVIEW | M |
| 3869151:2:bd7f08b5-4766-41cd-addd-8f68cfede375 | 3443/3446/3452 | REJECT | PL_PASS | I |
| 3869151:2:b5d2e033-440a-45fc-8008-d9f83c97a128 | 3846/3848/3851 | REJECT | PL_REVIEW | Q,M |
| 3869151:2:61474458-ee7a-4b2f-ac41-8485a9f7f625 | 3968/3977/3978 | REJECT | PL_PASS | I |
| 3869219:2:78ebbf53-94fa-499e-8459-e330ad6d8be3 | 1909/1912/1914 | REJECT | PL_REVIEW | M |
| 3869220:1:9dca92cd-ef2c-4df9-84db-9735dc721711 | 1872/1876/1879 | REJECT | PL_PASS | - |
| 3869253:1:35af0cf6-5ff3-4074-9ea2-9e183f473bbb | 1864/1867/1870 | REJECT | PL_PASS | - |
| 3869253:1:bb82f61f-edb1-4956-8436-a0f181c0fda8 | 1948/1955/1957 | REJECT | PL_PASS | - |
| 3869254:1:72706484-640c-4978-87bb-04e7d1311326 | 178/180/183 | PASS_SCREEN | PL_PASS | - |
| 3869254:1:e0b70474-063a-4a70-98af-1d67f7733aa4 | 881/894/903 | REJECT | PL_PASS | - |
| 3869254:1:2bd7779a-03ce-4108-8e19-7d2fb8bbdd4f | 1512/1526/1530 | REJECT | PL_REVIEW | I,Q,M |
| 3869321:1:f607d048-24f4-4251-894e-cebdbd092d70 | 212/216/217 | REJECT | PL_PASS | - |
| 3869321:2:ca217b7c-8d74-4292-8bbc-f24fa559d7b9 | 2283/2288/2295 | PASS_SCREEN | PL_PASS | - |
| 3869354:1:25962007-f0ce-45d8-9d23-199088b0cd41 | 506/509/511 | REJECT | PL_REVIEW | M |
| 3869354:2:c42580f9-3aaa-4fef-b29b-c7361b71553c | 2667/2673/2677 | REJECT | PL_REJECT | L,M |
| 3869420:1:43580e77-14b0-410b-bf32-ba16d30408d1 | 908/911/915 | REJECT | PL_REVIEW | M |
| 3869486:2:989bc6dc-decb-4f31-996a-572eb9ad80bd | 2037/2041/2046 | REJECT | PL_PASS | - |
| 3869552:1:256906a8-fb65-40bc-a725-603d3bb64959 | 682/690/696 | REJECT | PL_REVIEW | Q,M |
| 3869552:1:df2d9999-d8e1-4ba4-bfee-1ad4a09f5349 | 1263/1270/1274 | REJECT | PL_REVIEW | Q,M |
| 3869552:1:f82be48d-f92a-4206-818e-d62389b7d45d | 1343/1347/1348 | REJECT | PL_PASS | - |
| 3869685:1:c6286bd5-028c-4630-982e-741e07ea10b7 | 330/331/336 | PASS_SCREEN | PL_PASS | - |
| 3869685:2:9e2d32d8-49ae-4286-8b36-9c45519de62c | 2641/2647/2656 | PASS_SCREEN | PL_PASS | I |
| 3869685:4:1d83faaa-e707-4bef-9f88-e131da4595ec | 4339/4349/4355 | REJECT | PL_PASS | I |

### Remaining exclusions and evidence checks

The only PL_REJECT is England-France, period 2, indices 2667/2673/2677:
T0 UUID `c42580f9-3aaa-4fef-b29b-c7361b71553c` has local coverage
**0.7742267982029654**, below 0.80, despite covering the event point. It also
retains a manual-placement review (T0 row 12). Neither issue is waived.

All **11 PL_REVIEW** cases have unresolved outside-camera placement flags;
**six** also have out-of-pitch player coordinates. Across all 29 cases the
retained reason counts are M=12 (11 review-only + 1 hard reject), Q=6, L=1, I=5.
These overlap; six coordinate flags are not six extra review cases. In particular,
Argentina-Australia indices 490/493/500 retains its original T2 manual-placement
review at UUID `4c01a973-9e19-4ae1-8dd0-d66ce262f992`, row 0. No reviews were
resolved or converted into passes. Flags are source anomalies, not proof that a
specific player's true position is known. Evidence UUIDs/panels/row offsets for
each retained issue are printed, without exporting player records.

A recovered example is Netherlands-USA indices 636/640/641, T0 UUID
`86b138d7-361c-410b-ad0d-306fad7bc674`: common fraction is 0, yet each panel has
valid local evidence (D counts 7/6/6, local fractions 1/1/0.978860 rounded here).
This supports three separate observed descriptions, not a continuous defensive
cohort or a claim that those defenders moved between those positions.

All per-panel actor, polygon and minimum-defender-count checks passed in the
fixed real pool. Coordinate/placement/local-window issues remain separate. Four
PL_PASS cases retain missing-intermediate-frame warnings; the fifth such warning
belongs to a PL_REVIEW case. For example the final T0 index 2641 pass still lacks
intermediate index 2649 UUID `eaef3589-114e-4a04-b08c-7821ec3b85db`. Endpoint
availability never fills that gap or proves independent video capture times.

**Present hypothetical yield: 17**, before independent human eligibility review.
There are 28 cases without a local hard rejection, but 11 remain unusable pending
legitimate source adjudication; 28 is an optimistic bound, not a forecast or
available benchmark size. Unknown further pilot exposure can only reduce the
pool. The unchanged semantic ceiling is **29**, so neither resolving reviews nor
this policy reaches 30. No source edits, pilot reintroduction or numerical tuning
was used to improve these results.

## Scientific scope: what a panel-local study could test

The following are **proposed capability boundaries**, not implemented metrics or
validated tactical labels:

| Potentially supportable with later independently verified definitions | Restriction |
| --- | --- |
| Event identities, observed event order/times, B-control semantics and forward event-location progression | Preserve semantic evidence; observed event points are not defender trajectories. |
| Per-panel counts, coordinate spans or hull area of the actually camera-covered defending cohort | Deterministic source-coordinate quantities for that panel only; never full-team width/compactness or physical metres by default. |
| Actor-to-nearest visible defender distance or a visible gap within one panel | Only the specified visible points; an unseen closer defender or off-camera coverage remains possible. |
| Evidence-grounded qualitative descriptions of each panel, placed alongside event semantics and literature | State what T0 shows, what T1 shows and what T2 shows separately; distinguish observations, interpretations and uncertainty. |

The >=80% window rule leaves unobserved space and is not a universal guarantee
for a later metric. Any metric needs its own required inputs and domain-coverage
check. An unobstructed passing lane, nearest defender in the entire match, or
absence of pressure cannot be established just because visible dots permit a
number. Pressure/causal claims need evidence beyond missing tags or distance.
Unsupported calculations must remain unavailable, not zero. The VLM must not
estimate numeric geometry or count players; Python supplies verified numbers.

**Prohibited under the panel-local policy:** width/hull/compactness differences
interpreted as the same defence expanding or contracting; cross-panel centroid,
pressure or lane changes interpreted as actual team reorganisation; persistent
player matching, trajectories, speeds, movement arrows or interpolation;
continuous camera coverage; full-team structure, body orientation, unseen-player
absence, demonstrated defensive failure or causal explanations. Merely listing
two separate panel measurements does not justify a meaningful tactical delta.
Even strict common-region eligibility never establishes player identity.

Camera-following, omitted defenders, gains/terminal semantics and the danger-zone
proxy still select which situations appear. Removing common-region gates reduces
one camera-overlap selection pressure, not all selection bias. The local count,
actor alignment and coverage gates still favour particular filmed situations;
coordinate and placement reviews may be systematically distributed. The observed
10-match spread is not evidence of population representativeness. All 29 cases
have now contributed to methodology calibration; they are not an untouched
method-validation holdout. Keep future model/prompt development separate and
report this data-informed design limitation without changing pilot exclusions.

## Three methodology choices for review

Methodology options below are distinct from the model evaluation conditions
also named A/B/C in the proposal. This investigation implements no option change.

| Methodology option | Proposal compatibility and evidence | Limits and required decision |
| --- | --- | --- |
| A - Retain strict v0.1 | Preserves the reviewed operational contract and the strongest available common-region safeguards; 4 machine passes across 3 matches. | Suitable as a small exploratory demonstration/sensitivity subset, with no tracking claim. Far below the approximately 30-case target and weak for broad quantitative conclusions or category agreement. Both students and lecturer must accept the smaller study if used as the main evaluation. |
| B - Panel-local evidence benchmark | Retains the dataset, confirmed transition semantics, three observed panels, deterministic numbers, visible-player limits and possible matched A/B/C study; 17 hypothetical passes across 10 matches. | Changes the inferential question from comparable-region structural evolution to event-grounded, independent snapshot descriptions. It does not fully deliver the proposal's original evolution claim. Requires both students to approve a separate protocol/question/annotation contract and lecturer agreement on narrower claims and reduced size. No adoption or freeze occurs here. |
| C - Separate future scope/protocol revision | Could preserve the broader project goal, but expanding beyond knockout matches conflicts with the stated benchmark scope; revising semantics may change the event population. | Coverage availability does not predict selector/spatial yield. Seek pair/lecturer approval before a new scope, justified semantic rule or dataset revision; preregister rationale, version everything and rerun the complete audit. No alternative scope was executed and no numerical yield is forecast. |

If approximately 30 is a firm assessment requirement, A and B cannot satisfy it
from this pool. C requires explicit scope discussion, not opportunistic changes
to the numerical gates, duplicate counting, synthetic primary cases or pilots.

### Fair model A/B/C evaluation under a reviewed panel-local policy

Use the same eligible cases, selected UUIDs/times, questions, deterministic
per-panel values, missing-evidence indicators and rubric in all three conditions.
A remains events + deterministic geometry without a generative model; B adds
LLM/RAG without images; C adds the storyboard/VLM. Match B/C literature, text
context, base model/prompt settings and numerical evidence except for the
predeclared visual condition. Include uncertainty and evidence-limited answers
in scoring rather than rewarding an invented failure mechanism.

Geometry accuracy can still mean agreement with independent calculations within
one panel. Retrieval accuracy, citation support and quality of panel-grounded
explanation remain comparable. B-vs-C would test the added value of storyboard
information/representation for this narrower task, not recovery of tracking or
proof of shared-cohort evolution; richer image information is part of that
condition, not evidence of an intrinsically superior reasoning mechanism.
Do not compare an A run on the four strict cases against B/C on 17 local cases
and call that a matched ablation. Results on different policy populations must
be separated; any policy-by-model comparisons need the same cases within each
policy. Seventeen triplets are **17 cases**, not 51 independent observations;
match clustering and the small sample limit generalisation.

Both students must independently judge eligibility/mechanism evidence after
agreeing the revised task and codebook, before model answers or benchmark
freezing. Keep uncertain/no-clear-failure judgments. The shared-region-dependent
wording of protocol Sections 7-8 cannot be reused unchanged for option B; a later
reviewed revision must align annotation questions and rubric with panel-local
claims. No labels, kappa, model runs or performance improvements are claimed here.

## Recommendation and decisions still required

**Recommend considering option B for a smaller, explicitly narrowed exploratory
study, while retaining option A as the unchanged strict reference.** The reason
is task-evidence alignment: comparable-cohort analysis needs the gates that local
snapshot description does not, while the remaining observation safeguards still
block 12 cases. The measured 13 additional passes make B worth review; they do
not validate the policy or justify aiming for an arbitrary count. This is a
conditional recommendation, not selection/adoption of a final methodology.

Both students and, for changed project claims/size, the lecturer need to decide:

1. Whether an event-grounded panel-local question is an acceptable replacement
   for the original spatial-evolution emphasis and whether a pool of at most 17
   current machine passes is sufficient before human attrition.
2. Whether to keep a small strict study instead, or authorize a separately
   specified scope/protocol investigation if the 30-case target is essential.
3. How future metrics, questions, annotation wording, independent reference
   checks and the A/B/C rubric express the revised evidence boundary. No common
   cohort delta may be smuggled back into a local description task.
4. What source evidence could legitimately resolve the 11 reviews; no automatic
   coordinate correction, placement waiver or hard numeric exception is allowed.
5. How to handle the already data-calibrated pool, future development exposure,
   pilot separation, human eligibility and small-sample uncertainty before freeze.

## Execution and verification

Existing environment unchanged: Python 3.14.3, statsbombpy 1.22.0, Shapely 2.1.2,
GEOS 3.13.1, NumPy 2.5.4, requests 2.34.2, pytest 9.1.1. No installation or
dependency modification. Run from the repository in PowerShell:

```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe tests/smoke_spatial_sensitivity.py --offline-only
.venv\Scripts\python.exe -u tests/smoke_spatial_sensitivity.py
```

- **Complete existing offline suite: 211 passed.** `pip check` also passed.
- **Separate policy self-checks: 16 passed.** These synthetic diagnostic checks
  cover the four exact omissions, retention of local geometry/hard failures,
  coordinate/actor/placement/reused-frame reviews, reject/review precedence,
  missing frames, intermediate warnings, optional position, unknown diagnostics,
  fail-closed unavailable gates, determinism and non-mutation. They are not human
  annotations and are not counted as additions to the unchanged pytest suite.
- **Live baseline and sensitivity: PASS, 15/15 matches, 29/29 cases.** The original
  runner was first executed alone, before alternative measurement, then executed
  again inside the new runner. Both runs' complete strict diagnostics are exactly
  equal, SHA-256 of canonical JSON
  `89593d77918506cd45174cff0737d5adbb858e3b40292b4591713b1996adde68`.
- All current adapter records/order matched the pinned source in both runs;
  raw UUID uniqueness/orphan checks and original pilot/overlap exclusions passed.
  The unchanged runner checks candidate and match/event/frame fingerprints before
  and after execution. Alternative evaluation preserved strict diagnostics and
  repeated identically on all 29 cases. All case/per-match/status/reason totals
  reconcile. No retrieval failures, source discrepancies or runtime errors occurred
  in the completed measurement runs.

Only this report and the sensitivity runner are added. Existing protocols,
thresholds, code, tests, pilot exclusions and results are unchanged. Derived
references/diagnostics are exported to stdout only; local logs are outside Git.
No raw data, source-bearing ledgers, secrets, caches or weights are committed.
No AI services received StatsBomb data. Attribution and the unresolved external
inference/licensing limitations in Step 1.1 remain applicable; this investigation
does not resolve or expand those permissions. Stop for independent Step 1.7
review before changing any official contract or implementing later components.

![StatsBomb logo](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/img/SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png)
