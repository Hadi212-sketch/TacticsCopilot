# Panel-local benchmark protocol and candidate pool

**Status: Hamzzah reports that he and Hadi agreed to this policy and 17-case
candidate pool on 3 November 2026. The cases are not independently
human-labeled or frozen for evaluation.**

This document records the pair's choice to use the already measured
`PANEL_LOCAL_SENSITIVITY_v0.1` result as the starting set. It does not change the
semantic selector, spatial thresholds, pilot exclusions, source records, or the
original strict v0.1 results.

## Agreed policy

Use three genuine, ordered event-associated snapshots, and assess each panel on
its own evidence. Keep every existing per-panel requirement: valid frame and
actor association, usable unmodified polygon, actor and orientation checks,
pitch-valid camera observations, required visible-defender count, local-window
coverage, and nondegenerate observed geometry. Keep all source-anomaly reviews
and hard failures. A candidate with any unresolved review or hard failure stays
out of this initial pool.

Do not require a common camera region, the same visible defenders, comparable
defender counts, or a shared-region hull across panels. Describe what each
snapshot shows separately. Do not claim that the same players moved, that a
whole defence expanded or compressed, or that a continuous tactical change was
observed. Missing intermediate 360 frames remain missing and must be disclosed.

This policy tests event-grounded descriptions of separate snapshots. It narrows
the proposal's stronger question about how spatial structure evolves across the
transition. The pair has agreed to this narrower policy. Lecturer approval or
confirmation remains a course decision if required.

## Agreed 17-case candidate pool

These are the 17 candidates classified `PL_PASS` in the audited fixed 29-case
sensitivity analysis. The three event indices identify the ordered T0/T1/T2
references. The pair has selected them as the agreed machine-eligible pool;
each student must still independently review eligibility and annotate evidence.

| Match | Candidate ID | T0/T1/T2 event indices | Audited panel-local result |
|---|---|---:|---|
| Netherlands–United States (3869117) | `3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674` | 636/640/641 | PL_PASS |
| England–Senegal (3869118) | `3869118:2:20a80e62-4d69-46e0-af45-15bca24ec1db` | 2158/2161/2164 | PL_PASS |
| England–Senegal (3869118) | `3869118:2:61d2cd3f-9f19-410b-854c-3973a8aeecd3` | 2264/2277/2285 | PL_PASS |
| Argentina–Australia (3869151) | `3869151:2:bd7f08b5-4766-41cd-addd-8f68cfede375` | 3443/3446/3452 | PL_PASS |
| Argentina–Australia (3869151) | `3869151:2:61474458-ee7a-4b2f-ac41-8485a9f7f625` | 3968/3977/3978 | PL_PASS |
| Morocco–Spain (3869220) | `3869220:1:9dca92cd-ef2c-4df9-84db-9735dc721711` | 1872/1876/1879 | PL_PASS |
| Brazil–South Korea (3869253) | `3869253:1:35af0cf6-5ff3-4074-9ea2-9e183f473bbb` | 1864/1867/1870 | PL_PASS |
| Brazil–South Korea (3869253) | `3869253:1:bb82f61f-edb1-4956-8436-a0f181c0fda8` | 1948/1955/1957 | PL_PASS |
| Portugal–Switzerland (3869254) | `3869254:1:72706484-640c-4978-87bb-04e7d1311326` | 178/180/183 | PL_PASS |
| Portugal–Switzerland (3869254) | `3869254:1:e0b70474-063a-4a70-98af-1d67f7733aa4` | 881/894/903 | PL_PASS |
| Netherlands–Argentina (3869321) | `3869321:1:f607d048-24f4-4251-894e-cebdbd092d70` | 212/216/217 | PL_PASS |
| Netherlands–Argentina (3869321) | `3869321:2:ca217b7c-8d74-4292-8bbc-f24fa559d7b9` | 2283/2288/2295 | PL_PASS |
| Morocco–Portugal (3869486) | `3869486:2:989bc6dc-decb-4f31-996a-572eb9ad80bd` | 2037/2041/2046 | PL_PASS |
| France–Morocco (3869552) | `3869552:1:f82be48d-f92a-4206-818e-d62389b7d45d` | 1343/1347/1348 | PL_PASS |
| Argentina–France (3869685) | `3869685:1:c6286bd5-028c-4630-982e-741e07ea10b7` | 330/331/336 | PL_PASS |
| Argentina–France (3869685) | `3869685:2:9e2d32d8-49ae-4286-8b36-9c45519de62c` | 2641/2647/2656 | PL_PASS |
| Argentina–France (3869685) | `3869685:4:1d83faaa-e707-4bef-9f88-e131da4595ec` | 4339/4349/4355 | PL_PASS |

The source audit found 17 panel-local passes, one hard reject, and 11 reviews
among the fixed 29 complete non-pilot candidates. The 17 are a machine-eligible
pool, not 17 verified defensive failures or objective ground truth labels. Four
passing cases retain missing-intermediate-frame warnings;
those gaps must remain visible in each case record. The 11 reviewed cases and
the hard reject are excluded from this starting pool unless a consistent,
documented review resolves them before annotation. No pilots are restored.

## Annotation and evaluation steps

1. Use this agreed policy and its version for both annotation forms. Any later
   change requires a new version before labels are compared.
2. Each student independently labels eligibility and supported observed
   characteristics, then chooses one mechanism or `UNCERTAIN`. Use the
   panel-local definitions below; do not view model answers while annotating.
3. Preserve both original forms. Calculate agreement on the paired labels before
   discussion, then record a separate adjudicated label. Unresolved eligibility
   stays out of the frozen set. These human judgments are reference opinions,
   not objective truth.
4. Freeze the approved cases, questions, labels, model/retrieval configuration,
   and scoring rubric together. Run A, B, and C on the same frozen inputs. Keep
   failed, unavailable, and abstaining answers in the results.

### Panel-local mechanism labels

| Label | Use it when |
|---|---|
| `PRESSURE_LIMITED` | Direct recorded or visible evidence supports limited pressure in the observed context. A missing pressure tag by itself never supports this label. |
| `CENTRAL_GAP` | A visible separation among observed defenders in the progression snapshot is relevant to the event. Do not describe full-team shape. |
| `WIDE_CHANNEL_EXPOSED` | The visible cohort leaves an apparent opening around it in a panel. This does not establish that off-camera defenders are absent. |
| `OTHER_OR_MULTIPLE` | Another evidence-supported interpretation fits, or multiple interpretations fit without one clear primary label. |
| `NO_CLEAR_FAILURE` | Evidence is adequate, but no supported defensive failure pattern is apparent. |
| `UNCERTAIN` | The available evidence does not support a confident mechanism. |

For a spatial label, cite the individual panel that supports it. Comparing
separate panel descriptions does not establish that the defence changed shape.

If all 17 remain eligible after human review, that is the maximum size of this
initial benchmark. It is below the proposal's approximate target of 30. Do not
represent the target as met; discuss the smaller sample and narrowed claim with
the lecturer. The previously discussed 22-case pathway is not used here because
it depends on revising and resolving source-anomaly reviews.

## Implementation status

The existing benchmark module still hard-codes `STRICT_V0_1_UNCHANGED` and
refuses to promote strict rejects during review or freeze. Therefore the pair's
methodology decision is recorded here, but the current freeze command cannot
create a valid frozen manifest for these 17 panel-local cases. Update the
benchmark workflow to carry an explicit `PANEL_LOCAL_V0_1` policy and
independently recompute/verify its per-panel gates before using it for the
official A/B/C run. Keep the original strict policy and its results intact. Do
not hand-edit a strict manifest or bypass its guard.

## Evidence source

Candidate statuses, identifiers, indices, exclusions, and limitations are copied
from the measured `PANEL_LOCAL_SENSITIVITY_v0.1` inventory in
[`spatial_methodology_review.md`](spatial_methodology_review.md). No new
selector run, source-data modification, human annotation, or benchmark freeze is
claimed here.
