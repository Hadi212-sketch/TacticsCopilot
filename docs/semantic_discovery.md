# Step 1.4 - Provisional semantic defensive-transition discovery

Owner: Hamzzah Kattan. Selector version: `0.1-semantic.1`. Verified 20 October 2026.
The independently audited Step 1.3.1 correction is incorporated. The v0.1
methodology is authorized for provisional implementation and testing, **not**
jointly validated, benchmark-frozen or sufficient to establish defensive failure.
No accepted benchmark count or claim of 30 valid cases follows from this step.

Data source: **StatsBomb Open Data**. The attribution and restrictions documented
in [Step 1.1](data_feasibility.md) apply. No raw datasets or frame exports are
committed or sent to external AI services.

![StatsBomb logo](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/img/SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png)

## Contract and reproducibility

Authority: [corrected v0.1 protocol](transition_selection_protocol.md), Sections
2-4 and semantic audit/deduplication rules in Section 6; existing
[data interface](data_interface.md). Protocol correction commit:
`ee355bf05530aab3760083216d503572f1f414cb`.

`tacticscopilot.selection` exposes:

- `gain_evidence(event)`: explicit gain evidence classified as SUPPORTED,
  NON_WINNING or REVIEW; never confirmation of a transition by itself.
- `discover_semantic_candidates(match, events)`: pure, offline discovery over
  nested metadata/events returned by `tacticscopilot.data`. Returns version,
  exact semantic parameters and a complete trigger ledger.
- `summarize_discovery(result)`: derived stage/status/reason counts.

The ledger includes every explicit gain route (including negative outcomes),
recognized loss action, opponent possession-label change and unlisted keeper
action. One record per triggering event; fallback and explicit evidence can
therefore propose the same gain independently. Candidate IDs remain
`match_id:period:gain_uuid`; trigger record IDs remain
`match_id:period:trigger_uuid`. No established gain means null candidate ID.
Malformed core records use a match/input-position diagnostic ID.
Metadata, times, UUIDs, team/possession identities and original coordinates are
retained in deep-copied evidence fields, including rejected/review triggers.
`observations` retains intervening located B actions. Input arrays are unchanged.
Callers must keep these source-bearing in-memory ledgers out of public exports;
the smoke script prints derived summaries and references only.

All proposed numerical defaults are unchanged: 5 s previous-A control, 3 s next
B control, 5 s possession-label lag, 3 s fallback, 15 s horizon, 10 coordinate
units net progress, adjacent panel gaps 1-8 s, and danger rectangle
102<=x<=120 / 18<=y<=62. Bounds are inclusive. Scope is competition 43 / season
106, the 15 title-elimination matches, periods 1-4. No group/playoff/shootout
selection is performed. Equal times can corroborate control but cannot form
distinct panels.

Source index order is preserved. A backwards timestamp creates an uncrossable
source boundary with REVIEW_SOURCE on affected searches; it does not invalidate
an unrelated earlier sequence. Invalid core records or non-increasing indices /
period order prevent match-level confirmation rather than silently dropping or
sorting observations. A retrieval exception from the existing adapter propagates;
it must never be replaced by an empty successful download.

Complete passes/carries and linked complete receipts establish control. A receipt
requires a related completed same-team pass, matching recipient/player IDs,
earlier pass index and non-decreasing time; the link can be in either direction.
Unknown/null outcomes remain ambiguous. Actor team establishes A/B; possession
labels corroborate the bounded contiguous block and cannot substitute for it.
Stops, restarts, fouls/advantage pairs, opposition control and possession-block
changes bound the chain. Explicit advantage also requires subsequent continued
control within the same chain/horizon; no additional post-foul time cutoff is
introduced. Contradictory/null advantage flags remain review cases.

Progression and entry use only B-actor event **start** locations; no pass/carry
destination is fabricated into a time observation. All compared points already
use B's attacking view, so no A coordinates, frames or polygons are transformed.
T0 is the gain; T2 is the earliest qualifying entry/open-play shot; T1 is the
positive-progress control nearest the midpoint with valid gaps, then smaller
index. No later terminal or frame is substituted to rescue an unsuitable T1.
An action's own out flag does not erase its observed start; it ends subsequent
searching. Shot outcomes do not determine open-play shot eligibility.

Earliest confirmed anchor per `(match_id, B, P_B)` is retained independently of
terminal/frame quality. All duplicates retain their references and reasons.
Inclusive time-interval/shared-reference overlap clusters are transitive within
a match/period and retain the earliest anchor, including failed triplet choices.
No benchmark sampling, pilot exclusions or freezing is performed here.

`gates` distinguish true, false and NOT_EVALUATED; spatial is always
NOT_EVALUATED. Missing/ambiguous inputs cannot become a fabricated failed numeric
measurement. Status precedence is REJECT, REVIEW, SUPPRESSED, then
**SEMANTIC_CANDIDATE**. This last status is deliberately not PASS_SCREEN or human
eligibility. DUPLICATE_POSSESSION / OVERLAPPING_SEQUENCE are dispositions, not
football failure labels. All applicable evaluated reasons remain in the ledger.

## Source ID and optional-field audit

Pinned revision: `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`.
Sources: [match inventory](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/matches/43/106.json),
[final events](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/events/3869685.json),
[semifinal events](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/events/3869519.json),
and the corresponding `data/three-sixty/<match_id>.json` files at that revision.
The older [Events v4 specification](https://github.com/statsbomb/open-data/blob/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/doc/Open%20Data%20Events%20v4.0.0.pdf)
does not override the corrected raw 50/50 mapping.

Before coding, the 64 cached official event files were checked against their
pinned Git blob hashes and the relevant actual ID/name pairs were enumerated.
The reproducible two-match smoke independently rechecks every encountered enum
used by the selector and compares every adapter event/frame field with pinned
raw JSON, allowing only the adapter's added match_id. No further material enum
discrepancy was found.

| Field | Verified mapping relevant to selection |
| --- | --- |
| `50_50.outcome` | 1 Lost; 2 Success To Opposition; 3 Success To Team; 4 Won. Only 3/4 potentially succeed, with mandatory next B control. Missing/unknown/contradictory values cannot qualify. |
| `interception.outcome`, tackle `duel.outcome` | 4 Won / 16 Success In Play allowed; 13 Lost In Play, 14 Lost Out, 17 Success Out not allowed. Generic 15 Success is a review branch from the specification, not an observed World Cup outcome in this audit. |
| `duel.type` | 10 Aerial Lost; 11 Tackle. Only Tackle can use the gain route. |
| `pass.type` | 64 Interception / 66 Recovery gain routes; 61 Corner, 62 Free Kick, 63 Goal Kick, 65 Kick Off, 67 Throw-in restarts. Ordinary type is often absent. |
| Loss outcomes | Pass/receipt/dribble 9 Incomplete; dribble 8 Complete. Pass 74 Injury Clearance / 75 Out / 76 Pass Offside boundaries; 77 Unknown remains ambiguous. |
| `shot.type` | 87 Open Play; exclude 88 Penalty, 62 Free Kick, 61 Corner. No Kick Off shot was observed; its exclusion is retained. |
| `play_pattern` | 1 Regular Play / 6 From Counter for new B block; other/missing patterns require review. |
| `competition_stage` | 33 Round of 16, 11 Quarter-finals, 15 Semi-finals, 26 Final; exclude 10 Group Stage and 25 3rd Place Final. |

Across 64 matches, recovery_failure was absent 5,388 times / true 433; offensive
was absent 5,794 / true 27. Foul Committed advantage was absent 1,597 / true 178;
Foul Won advantage absent 1,519 / true 174. No explicit false/null appeared in
those four audited flags; synthetic tests distinguish both from absence.
The entire optional ball_recovery object was absent on 5,362 recoveries; the
entire ball_receipt object was absent on 56,320 complete receipts. The adapter
preserves these absences. Explicit null objects are not treated as empty ones.

## Verification commands and measured results

Run from the repository in the existing isolated environment:

```powershell
.venv\Scripts\python.exe -m pytest -q
$env:PYTHONPATH = 'src'
.venv\Scripts\python.exe tests/smoke_selection.py
```

Python 3.14.3; statsbombpy 1.22.0; pytest 9.1.1; requests 2.34.2;
requests-cache 1.3.3; pandas 3.0.6; numpy 2.5.4. Dependencies unchanged;
`pip check` passes. The adapter still reads moving master, so the smoke aborts
on any mismatch with the pinned source rather than claiming a reproducible
result from changed inputs. It emits canonical-JSON SHA-256 values for each of
the four compared inputs (sorted keys, compact separators, UTF-8 non-ASCII).

Offline: **152 tests passed**, including the existing 51 data-interface tests.
New synthetic tests cover successful/non-winning/missing/unknown/contradictory
50/50 outcomes and required confirmation; regain/control, fallback, label lag,
wrong teams, optional flags, foul pairs, restarts, chronology/same times/periods,
threshold boundaries, progression/entry/shots, missing/unsuitable T1,
deduplication, deterministic results, match scoping and deep source preservation.
Final online smoke results are recorded below; these are provisional discovery
measurements, not accepted defensive-transition or benchmark counts.

| Measurement | Final 3869685 | Semifinal 3869519 |
| --- | ---: | ---: |
| Events | 4407 | 3806 |
| 360 records / joined frames | 3683 | 3127 |
| Events without frames | 724 | 679 |
| Ledger trigger records | 886 | 608 |
| Potential explicit gains (in scope) | 396 | 255 |
| Explicit-gain trigger rows: confirmed / review / rejected | 67 / 226 / 103 | 61 / 137 / 57 |
| Confirmed anchor records (including fallback duplicates) | 127 | 111 |
| Unconfirmed anchors needing review, no hard rejection | 563 | 401 |
| Unique confirmed gain UUIDs | 84 | 79 |
| Distinct confirmed gaining possessions | 56 | 46 |
| Progression gate true | 77 | 68 |
| Terminal gate true | 23 | 8 |
| Chronological T0-T2 triplet gate true | 18 | 5 |
| SEMANTIC_CANDIDATE after dispositions | 8 | 3 |
| REJECT / REVIEW / SUPPRESSED statuses | 300 / 568 / 10 | 198 / 405 / 2 |
| Triplets with all three frames (availability only) | 10 | 0 |
| Triplets with missing intermediate B-action frames | 8 | 3 |

Stage counts are ledger-record counts **before** duplicate/overlap suppression,
unless explicitly labelled otherwise. Multiple triggers can share a gain UUID
and possession; they are not independent examples. Explicit-gain statuses
partition the potential-explicit-gain trigger rows at the anchor stage. An
unsuccessful one-touch pass may instead supply an opponent loss-fallback anchor;
this does not confirm that original pass as a gain. Final statuses
include downstream progression/terminal/triplet decisions. Reason counts overlap.
Availability diagnostics include duplicate triplet records, do not select
endpoints, and apply no actor/visibility test. Final smoke runtime errors: none.

| Rejection / review / disposition reason | Final | Semifinal |
| --- | ---: | ---: |
| DUPLICATE_POSSESSION | 71 | 65 |
| OVERLAPPING_SEQUENCE | 13 | 4 |
| REJECT_NO_GAIN | 103 | 57 |
| REJECT_NO_PROGRESS | 46 | 42 |
| REJECT_NO_TERMINAL | 99 | 99 |
| REJECT_NO_TRIPLET | 5 | 3 |
| REJECT_RESTART | 78 | 39 |
| REJECT_SCOPE | 15 | 0 |
| REVIEW_ANCHOR | 611 | 410 |
| REVIEW_CONTINUITY | 135 | 76 |
| REVIEW_SOURCE | 36 | 28 |

Pinned input fingerprints (canonical JSON SHA-256, emitted by the smoke):

| Input | SHA-256 |
| --- | --- |
| events/3869685.json | `a6a23e8560e3d3079c1f229b453187e53546d6b7fd9ec3b17ecfce0d925178d0` |
| three-sixty/3869685.json | `adcadd7cda06cc76481b771ade27016ab2163233775098870ef191fc5f4c2a77` |
| events/3869519.json | `2e59286698a9a163fb839ccee4b471b04246e961acaac2a01c949cf0c2d42d34` |
| three-sixty/3869519.json | `a1a1c2ddbeac356f85c9df853f30edd02e7714bedef42ea92f57d80c647f3e40` |


## Existing examples and remaining limitations

- Final possession 27: actual interception 593 (outcome 16) follows France's
  incomplete pass/receipt and earlier carry 590. Argentina carry 595 confirms
  B control despite the gain's France possession label. The semantic triplet is
  **593/595/597**, not the old exploratory 594/596/597. Anchor 594 is suppressed
  for the same possession. No actor, orientation or visibility pass is claimed.
- Semifinal possession 119: 2864 is explicitly an incomplete Croatia receipt;
  pass 2865 is typed Interception (64), with later corroborated B control.
  T2=2869, but no eligible T1: 2866/2867 are 9.590 s before T2, and 2868 is
  9.930 s after T0. The sequence is REJECT_NO_TRIPLET. Their actual missing
  frames remain missing; missing frames did not drive endpoint selection.
- Missing-middle counterexample, playoff 3869684: the adapter reverified
  2634/2637/2638 and frame availability present/missing/present. REJECT_SCOPE
  applies before discovery; no replacement middle observation was invented.
- Suspect semifinal receipt 663 is explicitly incomplete and cannot establish
  control. Its loss-fallback trigger requires REVIEW_ANCHOR. The joined source
  frame remains untouched; the reported actor/orientation anomaly is neither
  repaired nor screened by this step.

The final contains backwards timestamps at 3437->3438 (period 2,
53:35.867->00:00.275) and 3974->3975 (period 3, 16:02.515->00:00.620).
Affected searches require REVIEW_SOURCE and cannot cross these boundaries.
No timestamp regression was observed in the semifinal. These are source
limitations handled by the existing chronology rule, not new enum mismatches
or permission to repair timestamps.

360 availability is reported diagnostically only; even three available frames
do not establish visible defenders, comparable coverage, actor alignment or
independent captures. Frame/visibility screening, GAP_INTERMEDIATE eligibility
warnings, geometry, storyboard rendering, final sampling/freezing, human
annotations/agreement, MCP and AI components remain unimplemented. Existing
pilot cases must later be excluded according to the protocol; the counts here
include them for diagnostic review. Threshold effects on all 15 title matches
and a defensible final benchmark remain unknown. No threshold was tuned to
increase counts, and no success/failure mechanism labels were generated.
