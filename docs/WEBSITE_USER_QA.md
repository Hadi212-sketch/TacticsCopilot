# TacticsCopilot — website user-flow QA and delivery audit

Branch: `hamzzah/step114-balanced-readiness`. Starting commit:
`5f22cfd9d465885dab5173c51c3c9c8b05af4cce`. No weights, scientific thresholds,
human labels or benchmark decisions are changed. This document records software
checks separately from model-quality findings. See the
[requirements comparison](PROJECT_COMPLETION_CHECKLIST.md) and
[full Hadi/AI handoff](HADI_AI_PROJECT_HANDOFF.md).

## 1. Timing and important incidents

The old selector showed only defensive-transition candidates, not every important
incident. It also displayed period-local timestamps. Genuine Netherlands–USA
source index 1864 has timestamp `00:02:43.564`, period 2, `minute=47`, `second=43`:
the browser now shows **47:43 match clock**, keeping the original timestamp
untouched for chronological calculations. Browser images use the same recorded
match clock; the canonical evidence renderer stays unchanged.

The separate **Match moments** catalogue lists source-recorded shot goals,
penalty awards/attempts, fouls committed and shootout attempts. It is not a new
selector, substitute storyboard or benchmark expansion. Goal/shot classification
requires consistent original ID/name pairs; malformed relevant optional flags
are diagnosed rather than treated as true. The committed pure projector contains
no raw source arrays or player coordinates.

| Genuine source check | Netherlands–USA, 3869117 | Argentina–France, 3869685 |
| --- | ---: | ---: |
| Source events inspected | 3,582 | 4,407 |
| Catalogue records | 20 | 62 |
| Match goals, excluding shootout | 4 | 6 |
| Foul Committed records | 16 | 48 |
| Penalty-related records | 0 | 6 |
| Shootout attempts | 0 | 8 |
| Existing semantic candidates | 3 | 8 |
| New catalogue classification diagnostics | 0 | 0 |

Categories overlap: a penalty goal is both goal and penalty; a penalty award is
also a foul. The final’s six penalty-related records are **three awards plus
three attempts**, not six distinct penalties. Foul Won is not counted again.
Only Own Goal Against is catalogued from paired own-goal annotations, with the
team explicitly described as conceding. Shootout goals do not inflate match goals.
An advantage annotation does not establish a stoppage.

An additional pinned **event-only** check covered Argentina–Australia
(`3869151`, 4,150 events): both Own Goal Against (20) and Own Goal For (25)
annotations exist, and the catalogue reports 3 goals without double-counting the
own goal. No 360/frame-availability claim is made from that supplemental check.

For timing comparison, 09:31 can be reported as 10′, and first-half 45:36 as
45+1′. These are explicitly derived rounded labels, not new source values.
Shootout clocks remain elapsed shootout timestamps. Missing/invalid match-clock
fields remain explicit; no 45-minute arithmetic is silently guessed. Broadcast
video alignment is not promised. Some incidents lack eligible 360 observations;
the timeline reports availability without treating it as spatial validity.

Sources: [pinned Netherlands–USA events](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/events/3869117.json),
[pinned final events](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/events/3869685.json),
[official event/file specification](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/doc/StatsBomb%20Open%20Data%20Specification%20v1.1.pdf),
and the original [source audit](data_feasibility.md). Actual pinned records take
precedence where an edition’s enum mapping differs.

## 2. User-experience repairs and interaction

- Clear separation of Match moments and defensive-transition sequences; questions
  explicitly concern the selected sequence, not every incident in the fixture.
- Exact Final search, team aliases, empty-search recovery and sample-case selection.
- Recorded match clocks in selectors, captions and readable browser snapshots.
- Larger control/help fonts, readable source-unit explanations and plain-language
  pressure/action labels; exact original wording and numbers remain in the audit.
- The tall desktop control card is scrollable within the viewport, keeping its
  question and action buttons reachable beside long results. Mobile retains the
  normal single-column page flow.
- Whole-snapshot fades, direct Start/Middle/End controls, Previous/Next and selectable
  2/3/5-second slideshow pace. No interpolated dots, trajectories, video or movement
  arrows. Reduced-motion preferences remain supported.
- Preview is retained when switching to facts/text analysis of the same case.
  Preview does not silently replace an existing answer’s original question.
- Keyboard tabs expose the selected panel and use one active tab stop.
- Errors and busy-server responses say the operation did not finish, rather than
  displaying a successful completion heading.
- Verified facts are published while AI drafting is still running. A dead local
  worker can reload on a **new explicit request**; failed answers are not retried
  automatically or replaced with invented success.
- Text AI is the initial configured AI mode. Image-assisted C stays available as
  an explicit research option. The actual model-selected focus is visible so that
  a wrong routing choice is not silently hidden.

Browser checks exercised match search, exact Final search, the genuine example,
missing-frame blocking, goal/penalty/shootout filters, source details, snapshot
preview, playback through End, keyboard tabs, empty search, clear/reset, a busy
server response and narrow-screen layout. Genuine source images and model prose
were not captured into hosted prompts. Image dimensions/digests, selected state
and provenance were checked locally; this is not personal human visual annotation.

## 3. Fresh local AI/source checks and limitations

The genuine case remains 636/640/641, strict **REJECT**, benchmark
**NOT_ASSESSED**. Every completed factual result retained all nine historical
values/units/statuses and `VERIFIED_DETERMINISTIC_FACT` for available typed claims.
Canonical PNG identity stayed
`b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7`.
The three browser images were source-matched, 1500×1200, with verified separate
digests; no excluded observation was added to their plotting contract.

| Fresh workflow | Actual result |
| --- | --- |
| A, recorded-actions question | Completed; 9 numerical checks, 0 model calls, approximately 18.70 s. |
| B, same question | Returned an untrusted draft; 9 numerical checks, 2 completed model calls, approximately 97.28 s including initial loading. Partial facts were available at approximately 62.38 s. |
| Unsupported unseen-defender guarantee, B | Explicit veto/refusal; no draft, 9 checks retained, 1 completed route call, approximately 36.83 s. |
| C, same recorded-actions question | `EVIDENCE_READY_AI_UNAVAILABLE` / `AI_STAGE_UNAVAILABLE`; 9 checks and 3 browser images retained. Partial facts were available at approximately 12.67 s; the request ended at approximately 412.69 s after the bounded draft failed to complete. |
| Earlier C pressure question in this session | Also failed to finish the image-assisted draft, retaining 9 facts, original references and canonical image. The failure is preserved separately. |
| New explicit B pressure request after C failure | Reloaded the closed worker, selected `pressure`, returned a draft and retained 9 verified facts; approximately 44.73 s. No automatic retry of the failed C answer occurred. |
| Corrected browser B pressure flow | Real draft displayed, pressure focus visible, technical source codes absent from the readable draft; 9 exact DOM values independently matched historical records. Partial facts appeared before prose. The observed UI elapsed time was approximately 131 s on a cold run. |

B and C selected `carry` for the broad actions question. That is not proof of
correct analytical intent and is retained as a routing limitation, not relabeled
as semantic success. The initial pressure-specific C route selected `pressure`,
but its draft still did not complete. No human faithfulness scores are created.
The C timeouts are not fixed by raising a budget, changing the image, tuning a
benchmark threshold or pretending an explanation was returned. The UI now retains
facts and exposes the failure; C and broader visual reasoning remain experimental.

These are exposed engineering checks, not an official matched A/B/C evaluation or
generalized model qualification. Runtime/load varies and was not controlled as a
latency experiment. Previous successful image-assisted pilots remain historical
evidence; these new failures remain evidence too. The original v7 readiness
failures, six unresolved anomaly cases and pending student judgments are unchanged.

## 4. Verification and scope

The original five MCP registrations, schemas, scientific source modules and
canonical renderer remain unchanged. A first implementation added a method to
FootballTools; the preservation tests rejected that file change. The addition was
removed completely. A live test then exposed that the trusted DATA adapter
requires the exact original provider class, so the final `MatchBrowser` is a
composition wrapper sharing that unchanged provider, not a subclass. A dedicated
regression now exercises the browser catalogue followed by authenticated numerical
verification on the exact same provider. The
original `mcp_tools.py` is byte-identical. An intermediate progress-payload change
was similarly replaced with a separate optional evidence callback, preserving
the existing progress contract. Failed verification logs remain private.

Final verification completed on 30 October 2026:

| Check | Actual outcome |
| --- | --- |
| Complete Python suite, final composition/lazy-catalogue build | **2,913 passed; 283 subtests passed**, 845.01 s. Unittest cases already discovered by pytest are not counted a second time. |
| New focused incident/clock/host tests | **22 passed**, including catalogue plus exact-provider authentication in one workflow. |
| Focused final host/UI regression set | **41 passed**, including the existing metadata-only injected-service contract. |
| Node wording/time/focus tests | **8 passed**, separately from Python. |
| JavaScript syntax and Python compile/import checks | Passed. |
| Application and model dependency checks | Both `pip check` runs found no broken requirements; no package was installed/upgraded. |
| Exact browser numerical comparison | All 9 values, units and availability states matched the historical source records. |
| Snapshot preview | All 3 display-image digests and UUID references matched; canonical PNG unchanged; 0 model calls for preview. |
| Playback and mode changes | Replay returned to Start and ended at End; End showed 6 / 2.91 / 111.21 as rounded display values. Switching to A retained the same preview and hid the old AI draft. |
| Populated narrow-screen layout | At 390-pixel width, no horizontal page overflow, including the metric comparison and loaded snapshot. |
| Protected source and model boundaries | No hosted inference or image upload; no personal human judgments created; original five MCP tools and scientific files preserved. |

The final host keeps the original provider type and initializes the optional
catalogue lazily, so metadata-only integrations still work without constructing
an incompatible provider. The first composition attempt initialized it too early
for an existing injected-service test; this was corrected before the final full
pass. Earlier failed/interrupted runs are retained, not counted as final passes.

The full historical 15-match yield audit was not downloaded and rerun for this
UI task. Its scientific baselines are retained unchanged, and their original
code/file-preservation checks pass. This session checked all 15 fixture metadata
entries and real source records from the two matches above; it does not claim
fresh spatial validation of every candidate or new human benchmark evidence.
The supplemental Argentina–Australia check validates the own-goal classification
branch only, without rerunning its geometry or model analysis.

Git SHA, exact remote contents, branch preservation and cleanliness are verified
after committing; use the accompanying delivery message and private verification
receipt for the final self-referential commit identity.

No new direct dependency, raw dataset, generated match PNG, complete source-bearing
ledger, model output, training artifact or secret is included in Git. No model
training, external AI call, benchmark promotion, PR, merge or cleanup is performed.
The original private 64-question evaluation and 24-question blind QA remain unopened.

Private receipts: `C:\tc114-v7\match-explorer-qa`. Reproduction commands and local
artifact requirements are in the [handoff](HADI_AI_PROJECT_HANDOFF.md).
