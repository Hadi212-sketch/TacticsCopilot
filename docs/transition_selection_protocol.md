# Step 1.3 - Defensive-transition selection protocol

**Version 0.1, proposed for joint review, 20 October 2026. Not frozen or human-approved.**
This is a specification, not an executed selector, an annotation dataset or a
claim of benchmark sufficiency. Approximately 40-50 shortlisted candidates and
approximately 30 accepted benchmark cases remain targets. No selector, geometry,
storyboard or AI component is implemented by this step.

## 1. Authority and evidence boundaries

The supplied three-page `TacticsCopilot-Proposal-HamzzahKattan.pdf` was read in
full: loss, opponent progression, then dangerous-zone entry or shot, with observed
360 snapshots; knockout-stage cases; independent student judgments and A/B/C
evaluation. The following were also read completely:

- [Step 1.1 feasibility report](data_feasibility.md), including its four examples.
- [Step 1.2 interface contract](data_interface.md), the
  [implemented interface](../src/tacticscopilot/data/__init__.py),
  [offline tests](../tests/test_data.py) and [smoke check](../tests/smoke_data.py).
- Official [Events specification v4.0.0](https://github.com/statsbomb/open-data/blob/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/doc/Open%20Data%20Events%20v4.0.0.pdf),
  all 32 pages: ordering/possessions pp. 3-8, outcomes pp. 9-20, pitch p. 23.
- Official [360 specification v1.0.0](https://github.com/statsbomb/open-data/blob/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/doc/Open%20Data%20360%20Frames%20v1.0.0%20%281%29.pdf),
  all three pages: UUID join, actor-relative flags/orientation and camera limits.
- [Cohen's kappa definition and nominal-label options](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html).

**Source-established facts:** competition 43 / season 106 is the 2022 World Cup;
`event.id = frame.event_uuid` within a match; timestamps reset by period; related
events can share a timestamp; possession labels include opposition actions and
can change on restarts. Frames contain anonymous player positions, not tracking.
`teammate` is relative to the event actor's team, not `possession_team`. Player
locations may lie outside `visible_area`; actor/keeper flags can be problematic.
The pitch reference is x=0..120, y=0..80, not automatically metres.

**Confirmed limitations:** missing intermediate frames and actor/location
anomalies exist (Step 1.1); Step 1.2 preserves them. Its nested dictionary/list
interface retains source ordering and optional frames, but upstream dictionaries
may collapse duplicate event IDs and its data URL follows moving `master`.
The earlier 85 complete / 68 actor-screen-passing triplets are exploratory counts
under a different protocol, not eligibility results under this document.

**Proposed methodology:** every rule and numerical cutoff below, including
scope exclusions and sampling policy, requires pair review before implementation
is treated as the benchmark contract. These are operational definitions, not
validated football laws. No human annotation or selector run occurred here.

Data source: **StatsBomb Open Data**. Attribution and restrictions in Step 1.1
continue to apply; this specification exports no raw data and authorizes no
external-model transfer.

![StatsBomb logo](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/img/SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png)

## 2. Scope, chronology and proposed parameters

Primary scope: the 15 title-elimination matches (Round of 16 through Final),
periods 1-4. Exclude group matches, the third-place playoff, shootouts and direct
set-piece attacks. The playoff exclusion is a proposed resolution of Step 1.1's
open question, not a statement that its data are unavailable.

Preserve the original arrays. Use `index` for event order and parse `timestamp`
as integer milliseconds within its `period`; never sort by UUID or reconstruct
elapsed time from `minute`. Equal-time events are ordered by index but are not
separate time observations. Missing IDs or malformed required structure mean
`REJECT_STRUCTURE`. Usable records with conflicting index/time chronology mean
`REVIEW_SOURCE`; do not reorder the source to conceal the conflict.
Every lookback, confirmation, label-lag and panel query stays within one period.

| Parameter | Proposed value, inclusive unless stated | Purpose, not empirical validation |
| --- | --- | --- |
| Previous losing-team control lookback | 5 s before the gain anchor | Avoid linking an unrelated earlier attack. |
| Gain-to-next gaining-team control | 0-3 s; later event index required | Corroborate a regain rather than a deflection. |
| Gain-to-new possession-team label | 0-5 s | Permit bounded label lag, not arbitrary possession stitching. |
| Loss-action fallback to gain | 0-3 s | Bound linkage when no explicit regain action exists. |
| Gain-to-terminal horizon | 15 s | A short transition window; not the StatsBomb counterattack definition. |
| Forward progress by terminal | x(T2)-x(T0) >=10 coordinate units | Net territory gained, not pass length or metres. |
| Adjacent panel time gaps | 1-8 s each | Avoid simultaneous paired events and excessively sparse panels. |
| Actor/event location tolerance | Euclidean separation <=1 coordinate unit | Reuse Step 1.1 as a proposed diagnostic tolerance, not a correction. |
| Local visibility window | +/-12 units on each axis around event location, clipped to pitch | Restrict claims to an observed neighbourhood. |
| Local window coverage | >=0.80 in every panel | Require most of that neighbourhood to be visible. |
| Visible defending outfield players | >=4 in every panel | Permit limited spatial descriptions without full-team claims. |
| Common-coverage fraction | >=0.50 of the smallest panel visible area | Avoid comparisons of largely disjoint camera regions. |
| Comparable defender count | minimum/maximum panel counts >=2/3; >=3 in shared region per panel | Restrict comparisons to similarly sampled spatial cohorts. |
| Degeneracy tolerance | area <=0.000001 square coordinate units is degenerate | Numerical guard, not a physical tactical threshold. |

All pitch/danger boundaries include their edges; time/coordinate triggers are
compared without rounding or snapping. The small area tolerance applies only to
degeneracy. These conservative defaults may reduce the pool substantially.
Review coverage and rejection distributions before freezing them; never tune
them against later model answers or claim the target count is guaranteed.

## 3. Observable gain anchor and chain boundaries

Let A be the team losing control, B its opponent, and g the proposed gain event
performed by B. Store a preceding A-control reference and loss-action reference
when available. The anchor represents an **observed gain**, not a measured exact
instant of loss: the loss can lie between the last A action and g.

A **control observation** is a located action by the relevant actor team:

- A Pass (`type.id=30`) with a valid `pass` object and absent `pass.outcome`,
  excluding restart pass types. In this schema absence denotes completion;
  explicit null/unknown outcome is not assumed completed.
- A Carry (`43`) with valid `location` and `carry.end_location`.
- A Ball Receipt* (`42`) only when its outcome is absent and a related, completed
  same-team Pass corroborates it. Require a `related_events` link in either
  direction, non-decreasing time, and matching `pass.recipient.id` /
  receipt `player.id`. Missing/contradictory linkage or identities means review.
  The location of an intended or incomplete receipt is not evidence of control.
- An Open Play Shot (`16`, `shot.type.id=87`) is a terminal control observation,
  not an intermediate panel or independent proof of a turnover.

For previous-A control and post-g confirmation, use the first three types only.
The next B control is the earliest qualifying later-index action within 3 s,
without an intervening confirmed A control or stoppage. At least one completed
B action is therefore required even for an explicitly successful gain.

| Gain/loss evidence | Proposed anchor treatment |
| --- | --- |
| B Interception (`10`) | Anchor at that action for `interception.outcome.id` 4 (Won) or 16 (Success In Play), plus B-control confirmation. Generic Success (15), absent or conflicting outcomes require review; lost/out outcomes cannot establish this anchor. |
| B Ball Recovery (`2`) | Anchor if `ball_recovery.recovery_failure` is not true and `ball_recovery.offensive` is not true, plus confirmation. These optional true-only flags may be absent; malformed/null flags require review. Offensive recovery concerns a teammate's loss and does not itself establish A's loss. |
| B Duel (`4`) / 50-50 (`33`) | Duel must be `duel.type.id=11` (Tackle), outcome 4 or 16. For raw `50_50.outcome.id`, allow only 4 (Won) or 3 (Success To Team), plus B-control confirmation. Outcomes 1 (Lost) and 2 (Success To Opposition) are non-winning; missing, unrecognized or contradictory ID/name values require review and cannot silently qualify. Aerial Lost, generic/unknown success and unresolved contested touches cannot automatically anchor a gain. |
| B one-touch gain Pass | `pass.type.id=64` (Interception) or 66 (Recovery), completed as above, plus next B control. These are observable touches, not inferred gains from labels. |
| A incomplete Pass, Miscontrol, Dispossessed, incomplete Dribble or incomplete Receipt | These indicate a potential loss, not B control. Only as a fallback, anchor at the first confirmed B-control observation within 3 s: retain both loss and gain references. A incomplete pass is outcome 9, incomplete dribble/receipt outcome 9; intended recipient coordinates never become the anchor. |
| Ordinary possession-number/team change without the above linkage | `REVIEW_ANCHOR`: do not declare a confirmed loss. Same-team possession-number changes are not candidate turnovers. |

The pinned World Cup Open Data uses the actual 50/50 IDs above, verified in
[final events](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/events/3869685.json)
and [semifinal events](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/events/3869519.json);
the previously cited Events v4.0.0 specification uses different 50/50 identifiers
(108 Won, 147 Success To Team), which must not be used for this pinned dataset.
This source-mapping correction to the unapproved v0.1 draft
does not change the mandatory gain-confirmation or continuity requirements.

In every route, require the latest qualifying A control within 5 s before g,
with smaller index (equal timestamp permitted). If B was already demonstrably
in control between that A action and g, require `REVIEW_ANCHOR` for the earlier
gain rather than declaring g a new loss. Missing evidence means review, not a
guessed A team. Validate IDs against the two match teams;
use numeric type/outcome IDs, checking supplied names for contradictory meaning.

Corroborate g with the first contiguous possession block labelled B beginning
at or after g within 5 s, or containing g if its label is already B. Call its ID
P_B. g may still carry A's possession label, as in the documented final.
Label-confirmation delay is zero when g is already labelled B; otherwise measure
it to the start of P_B.
Apart from the block containing g, no additional block may intervene before P_B;
otherwise review. When multiple anchors refer to P_B, keep the earliest qualifying
g by time then index, with UUID as a final stable tie-break. Do not choose a later
gain because its frame looks better. Keep all suppressed anchor references.

The chain ends at the earliest of 15 s after g, a confirmed A regain, period end,
ball-out event, injury/referee stoppage, restart, non-advantage foul or the next
possession-ID change after P_B starts (even if the next block is also B).
Ignore opposition Pressure/Duel events as control unless their successful gain
is corroborated; their actor team does not change the chain by itself.

Pass restart types 61/62/63/65/67 (Corner/Free Kick/Goal Kick/Kick Off/Throw-in),
pass outcomes 74/75/76 (Injury Clearance/Out/Pass Offside), `out=true`, Offside,
Half End, Injury Stoppage and Referee Ball-Drop identify boundaries. A non-advantage
foul stops the chain; an explicitly advantage-marked foul can continue only if
the event record supports continued B control and no restart occurs. Use
`foul_committed.advantage` / `foul_won.advantage` on related foul pairs: an explicit
true with no explicit false permits the continuation test; no true means a stop.
True/false conflicts or null flags require `REVIEW_CONTINUITY`. Before g, the same boundary
checks apply from the referenced A control. New P_B should have `play_pattern.id`
1 (Regular Play) or 6 (From Counter); other/missing values require continuity
review, not automatic recoding. A's earlier set-piece pattern alone is not a
restart at g. `From Counter` and `counterpress` are supporting tags, never anchors.
Keeper gains and other unlisted regain routes remain review cases in v0.1.
Loss-route field references are `pass.outcome`, `dribble.outcome` and
`ball_receipt.outcome`; Miscontrol and Dispossessed are type IDs 38 and 3.

## 4. Progression, danger and observed T0-T2 selection

Use a **derived B-attacking view**, B attacking toward x=120. A B-actor event's
coordinates are unchanged. An A-actor event is mapped to (120-x,80-y) only for
cross-team event-location comparison; if a frame were compared, all player
positions and its polygon would need that same documented mapping. Keep raw
records unchanged and retain the view-transform flag. This known-team mapping
is not permission to rotate a suspect actor/frame until it appears correct.
Unknown cross-team orientation context means `REVIEW_SOURCE`; a panel missing
its required team ID fails structural screening. Primary panels all have B actors,
so no opposite-team frame transformation is needed for them.

Use g as the first spatial point, then actual B **control-event start locations**,
not unconfirmed pass destinations. Require terminal x minus g's x >=10. A carry
end or pass end alone supplies neither an observation time nor a synthetic frame.

Danger zone Z is the opponent penalty-area rectangle: **102<=x<=120 and
18<=y<=62** in the B view. Entry requires consecutive qualified B control points
outside then inside Z, allowing g as the outside point, with no intervening
boundary. This establishes an entry interval, not an exact boundary-crossing
time or path. A regain already
inside Z is not an entry; a later exit/re-entry or qualifying shot is necessary.
An Open Play Shot by B qualifies irrespective of outcome, xG or whether a goal
was scored. Penalties and direct free-kick/corner/kickoff shots are excluded.
Missing shot type means review; a dangerous attack is not a defensive-failure
label. The rectangle is a reproducible location proxy, not a complete threat model.

Select endpoints by event semantics **before checking whether their frames are
available**:

1. **T0=g**, without shifting to the possession boundary or borrowing a related
   event's frame. Require g's own valid event location.
2. **T2** is the earliest B entry observation or Open Play Shot after g that meets
   the net-progress condition, within the chain/horizon; ties use smaller index.
   A terminating action's own `out`/shot outcome occurs after its start and does
   not invalidate that action, but ends subsequent searching. Never cross a
   prior stoppage to reach T2. No qualifying terminal means `REJECT_NO_TERMINAL`.
3. **T1** is a non-shot B control observation strictly between T0/T2 with x>x(T0),
   each adjacent time gap in [1,8] s. Choose closest in time to their midpoint,
   then smaller index. It depicts observed progression, not a trajectory. None
   means `REJECT_NO_TRIPLET`; do not choose a later T2 to manufacture a panel.
4. Require increasing indices, distinct UUIDs, same period and genuinely distinct
   event times. Then check each selected frame. Do not retry different endpoints
   or later gains after frame/visibility failure. Preserve the rejected choice.

For any pair of selected frames with exactly equal player-position/flag
multisets and equal polygons up to cyclic starting vertex/reversed winding,
flag `REVIEW_REUSED_FRAME` (no numerical rounding). This warns about reused
observations rather than proving duplication; 360 has no independent capture
timestamp. Even otherwise, describe time-separated event-associated snapshots,
not video-verified independent captures or continuous tracking.

Record every intervening located B action and its frame availability. A missing
intermediate frame does not by itself invalidate three sound endpoints, but
adds `GAP_INTERMEDIATE`, prohibits claims about that unobserved structure, and
never permits interpolation. Selected gaps above 8 s fail the triplet rule.
Ambiguous control or chronology inside the chain requires review even when all
three endpoints exist. Missing selected frames mean `REJECT_FRAME_MISSING`.

## 5. Snapshot and visible-cohort eligibility

Apply all checks to all three selected snapshots; preserve the underlying
records. These eligibility requirements are stricter than Step 1.2's storage
contract and are proposed for a later selector, not changes to that adapter.
Core required panel fields are scoped IDs, index/period/timestamp, type/team IDs,
finite event/player locations and Boolean player flags. Conditional semantic
absence (for example, an uncorroborated recipient) follows section 3's review
rules; unavailable polygons follow the visibility rule. Do not repair invalid
polygons by snapping, forcing closure or similar changes.
If the interface cannot retrieve/validate a match, log the source error and stop
that match's screening; never turn retrieval failure into an empty-frame success.

| Check | Deterministic proposed disposition |
| --- | --- |
| Match/UUID integrity and structure | Missing/duplicate IDs, duplicate frames, orphan joins, non-finite coordinates, malformed required objects/Boolean flags: `REJECT_STRUCTURE`. Suspected raw duplicate events hidden upstream: review source integrity before using the match. |
| Actor correspondence | Exactly one actor, `teammate=true`, event team B, and actor/location distance <=1: pass this check. Any failed correspondence condition means `REVIEW_ACTOR`. If 180-degree rotation would satisfy the tolerance, also `REVIEW_ORIENTATION`; never automatically repair it. |
| Other source contradictions | `off_camera=true` on g, any selected panel or required control/terminal evidence; conflicting team/outcome/flag information: `REVIEW_SOURCE`. Explicit null is not automatically the same as an absent true-only flag. |
| Visible polygon | Require non-empty, finite closed polygon, >=3 distinct vertices, no self-intersection, and both polygon and pitch-intersection areas above the degeneracy tolerance. Otherwise `REJECT_VISIBILITY`. Missing/null/empty area is unavailable, not full-pitch visibility. |
| Bounds and placements | Event locations/player positions must be on the reference pitch; out-of-range positions require `REVIEW_COORDINATES`, without clipping them. Camera polygons may extend off pitch; intersect a derived coverage view with the pitch. Manually placed players outside their polygon remain in raw data, with `REVIEW_MANUAL_PLACEMENT`; they do not count as camera-observed defenders. |
| Defending cohort | D_i comprises `teammate=false`, `keeper=false` players covered by that panel's polygon. Require >=4 and >=3 distinct non-collinear positions. Too few: `REJECT_DEFENDER_COVERAGE`; degenerate positions: `REJECT_GEOMETRY`. No inferred unseen defenders. |
| Keeper ambiguity | More than one marked keeper on either team, or an actor's keeper flag disagreeing with its supplied event position (position ID 1 is goalkeeper): `REVIEW_KEEPER`. Missing position is not inferred. Undetectable keeper/team miscoding remains a limitation, not proof of correct flags. |
| Local coverage | Polygon must cover the event location and >=80% of its clipped +/-12-by-12-unit window. Otherwise `REJECT_LOCAL_COVERAGE`; a manually placed actor outside the polygon cannot substitute for coverage. |
| Comparability | Let V_i be polygon intersected with pitch; C=V_0 intersect V_1 intersect V_2. Require area(C)/min area(V_i)>=0.50, min count(D_i)/max count(D_i)>=2/3, and >=3 D_i players covered by C in each panel. Otherwise `REJECT_COMPARABILITY`. |

For spatial comparison use only D_i positions covered by **the same region C**,
with boundary points included. Require their hull area >0.000001 in every panel;
otherwise `REJECT_GEOMETRY`. This specifies future guards, not a geometry engine
implemented here. Unsupported target/lane inputs must produce metric-unavailable
metadata later, never zeros or invented target players. Missing optional pressure
tags are not grounds to invent pressure or its absence.

C supplies a common **spatial sampling region**, not matched individuals. Counts
and hulls can change because different anonymous players are visible. No identity
matching, full-team compactness, body orientation, individual recovery speeds or
motion arrows follow from this protocol. Shared-region/local coverage gates may
favour slower, centrally filmed attacks; quantify that selection bias and review
the thresholds before freezing rather than claiming population representativeness.

## 6. Decisions, rejection audit trail and overlap control

Statuses are `PASS_SCREEN`, `REJECT`, `REVIEW`. Any rejection takes precedence
over review; otherwise any unresolved review flag prevents PASS_SCREEN. Record
**all** applicable reasons, including `GAP_INTERMEDIATE` as a non-blocking warning.
Evaluate a gate only when its inputs are valid; otherwise record `NOT_EVALUATED`
and the blocking reason, never a fabricated zero, divide-by-zero or pass.
PASS_SCREEN only means conformance to proposed machine checks; independent human
eligibility remains necessary. A reviewer cannot waive a hard numeric gate for
one attractive case: change/version the policy and rerun the whole pool first.
Resolve review flags only through cited source evidence or a versioned policy
change; unresolved flags remain outside the primary benchmark.

Reason groups are exhaustive with respect to this draft's rules:

- `REJECT_SCOPE`, `REJECT_RESTART` or `REJECT_NO_GAIN`: out-of-scope match/period,
  confirmed restart, or evidence positively showing no A-to-B gain.
- `REVIEW_ANCHOR`, `REVIEW_CONTINUITY`, `REVIEW_SOURCE`: evidence is ambiguous,
  absent or contradictory; lack of evidence is not confirmed no-gain.
- `REJECT_NO_PROGRESS`: no B point gains 10 units within the chain;
  `REJECT_NO_TERMINAL`: no entry/shot meeting section 4; `REJECT_NO_TRIPLET`:
  ordering, distinctness or time-gap failure. If no progress, also record lack of
  a qualifying terminal when applicable.
- `REJECT_STRUCTURE`, `REJECT_FRAME_MISSING`, `REJECT_VISIBILITY`,
  `REJECT_DEFENDER_COVERAGE`, `REJECT_LOCAL_COVERAGE`, `REJECT_COMPARABILITY`,
  `REJECT_GEOMETRY`: the explicit structural/observation gates above.
- `REVIEW_ACTOR`, `REVIEW_ORIENTATION`, `REVIEW_COORDINATES`,
  `REVIEW_MANUAL_PLACEMENT`, `REVIEW_KEEPER`, `REVIEW_REUSED_FRAME`: unresolved
  spatial source issues; no automatic correction or later-panel substitution.
- `DUPLICATE_POSSESSION`, `OVERLAPPING_SEQUENCE`, `PILOT_EXCLUDED`, `NOT_SHORTLISTED`:
  sampling dispositions, not assertions that the football event is invalid.

Keep one proposed sequence per `(match_id, B, P_B)`, using the earliest confirmed
anchor even if its frames fail. A later event in that possession is not a new
independent example. For sequences with semantic T0/T2 endpoints, form overlap
clusters before frame/visibility screening, even if a member later fails it.
Cluster across the two sides if any T0-T2 time intervals in one match/period
overlap (including endpoints), or share an event UUID; use transitive connected
components. Keep the earliest anchor in each cluster,
tie-breaking by index then UUID, independently of outcome or model quality.
Keep all excluded members and the representative/cluster references.

The future metadata record must retain: protocol version/status and parameter
values; dataset commit plus per-input SHA-256; Python/package/selector versions;
candidate ID `(match_id, period, g.id)`; A/B/P_B; old possession references;
loss/control/gain/confirmation UUIDs; ordered T0/T1/T2 UUID/index/time triples
(nulls if unavailable); terminal type; progression value; raw-view/derived-view
orientation; per-panel flags/counts, polygon-validity and coverage diagnostics; gap-event
references; all gate results/reasons; overlap cluster and sampling rank. Store
derived diagnostics and source references rather than publishing raw frames.
Preserve failed anchors with null unresolvable references for auditability.
If no gain UUID can be established, use ledger `record_id=match_id:period:trigger_uuid`
for the triggering action/boundary, with null candidate_id; it cannot be shortlisted.

## 7. Shortlist, benchmark freeze and bias safeguards

After a data-only calibration review, both students must sign off the parameter
version **before** formal annotation or A/B/C outputs. Do not use the four known
examples to claim parameter validation; identify any inspected pilot cases, keep
them out of the primary benchmark, and retain pilot exclusions in the ledger.
Exclude their entire gaining possession and connected overlap cluster, including
the four inspected examples, rather than just an individual panel UUID.

Proposed reproducible shortlist: use PASS_SCREEN, non-pilot, de-overlapped cases.
Within each eligible match, order by ascending SHA-256 of the UTF-8 string
`TacticsCopilot-v0.1|2022|candidate_id`, where candidate_id is
`match_id:period:gain_uuid` with decimal IDs and the unchanged UUID. Enumerate
matches by ascending match_id and take one case per match per round, until
**45** cases or exhaustion. Record within-match ranks, global round-robin order
and the fixed salt (candidate-ID tie-break if hashes coincide). This balances
matches without selecting on goals, failure categories, AI outputs or annotation
agreement. Log the entire pool, per-stage attrition and match/coverage/gain-type
distributions, including excluded/review cases. Do not fill a shortage by
loosening rules secretly, duplicating possessions or labelling weak cases valid.

Both students independently annotate that same ordered shortlist. After agreement
calculation and separately recorded adjudication, retain eligible cases with the
same preassigned ranks; take the first **30**, or all if fewer. Do not discard
eligible `UNCERTAIN` mechanisms or `NO_CLEAR_FAILURE` cases to improve scores.
Extra eligible cases remain a documented reserve. Report a shortfall honestly;
a revised scope requires pair/teacher discussion, not manufactured success.

Freeze candidate/event manifests, parameter/data hashes, questions, annotation
codebook/reference labels and exclusions before evaluation. A/B/C use identical
cases, event references, geometric inputs, questions and rubric. A uses events
and deterministic geometry only; B adds LLM/RAG; C adds storyboard/VLM evidence.
Match B/C literature context, base prompts and numerical evidence, apart from
the predeclared visual condition. An error discovered after
freeze produces a logged amendment applied to every condition and affected rerun,
not selective removal of a difficult case. Separate development/pilot cases and
avoid sharing possessions or overlap clusters across development/evaluation.

## 8. Minimal independent human annotation contract

Provide identical source evidence and the codebook to Hamzzah and Hadi. Each
labels independently without seeing the other's labels or model outputs. No
independent student labelling was performed or supplied in this step.

| Field | Required domain / meaning |
| --- | --- |
| Identity | `candidate_id`, `protocol_version`, `evidence_manifest_hash`, `annotator_id`, annotation time/version. Manifest supplies match/period, A/B/P_B and all event/panel references. |
| Eligibility | One of `ELIGIBLE`, `INELIGIBLE`, `UNRESOLVED`; reasons from section 6 and supporting UUIDs. A hard-gate failure cannot be labelled eligible; unclear control or unreliable evidence is UNRESOLVED. |
| Observed characteristics | For `regain_supported`, `forward_progression_observed`, `terminal_supported`, `visible_pressure_observed`, `visible_spatial_gap_observed`, choose `YES`, `NO`, `INSUFFICIENT` individually. Cite event/panel references; absence of a pressure event alone is INSUFFICIENT, not NO. These are observations within coverage, not causal labels. |
| Mechanism | One nominal primary label from the codebook below for ELIGIBLE cases; otherwise null (not an omitted answer). |
| Justification | Optional short text; required evidence references when asserting a mechanism or disputing eligibility. No causal or unseen-player claims. |

Proposed mechanism labels, describing visible structure plausibly associated with
the conceded entry/shot, not demonstrated causes:

| Label | Inclusion boundary |
| --- | --- |
| `PRESSURE_LIMITED` | Evidence supports limited visible pressure on the carrier in the covered region; cannot rely on a missing pressure tag or unseen space. |
| `CENTRAL_GAP` | A visible separation between observed defending players is relevant to the progression through y=18..62 in the B view; not whole-team width/compactness. |
| `WIDE_CHANNEL_EXPOSED` | A visible route around the observed cohort through y<18 or y>62 in the B view is relevant; do not infer absent off-camera coverage. |
| `OTHER_OR_MULTIPLE` | Another supported visible interpretation, or multiple supported categories with no defensible primary one; explain briefly. |
| `NO_CLEAR_FAILURE` | Adequate evidence, but no supported structural failure interpretation despite an entry/shot; not proof of perfect defence. |
| `UNCERTAIN` | Eligibility may be sound but evidence cannot resolve a mechanism. This is a valid categorical answer, not missing data. |

Choose a primary mechanism only if evidence distinguishes it; otherwise use
OTHER_OR_MULTIPLE or UNCERTAIN. Spatial comparisons must refer to the shared
region C; pressure claims remain limited to actually visible local evidence.
Agree operational examples of the categories on separate pilots before freezing
the codebook; do not invent metre-based gap
or pressure thresholds here. Disagreements and uncertain answers remain visible.

Compute **unweighted Cohen's kappa** on paired, independently completed labels,
aligned by candidate ID/version, before discussion. For eligibility use all three
eligibility labels on the full common shortlist. For mechanisms use the six
labels above on the subset independently called ELIGIBLE by **both** annotators;
report its size and conditional nature. Retain UNCERTAIN and NO_CLEAR_FAILURE;
never treat null/ineligible cases as mechanism agreement. Unsubmitted forms are
missing, not UNCERTAIN; report them and do not fabricate a pair.

For confusion counts n_ij over N paired cases, p_o=sum diagonal/N,
p_e=sum_i(row_i/N * column_i/N), kappa=(p_o-p_e)/(1-p_e).
If N=0 or p_e=1, report undefined with the reason, not kappa=1. Report N, raw
agreement, full confusion matrix and each annotator's label frequencies; small
samples and skewed prevalence limit interpretation. Do not impose a post-hoc
kappa cutoff or merge categories after viewing disagreements to improve it.
Afterward, store a separate adjudicated eligibility/reference label and short
reason; preserve original forms. Unresolved eligibility stays outside the frozen
benchmark. Reference judgments remain human interpretations, not objective truth.

## 9. Conceptual checks against the four documented cases

These are reasoning checks using only Steps 1.1-1.2, **not executed selector
results**. Counts and valid joins do not establish local/shared coverage.

| Existing evidence | Application of this proposed contract |
| --- | --- |
| Argentina - France, match 3869685, possession 27: supplied 594/596/597 panels at 16:10.569 / 16:11.814 / 16:13.455; 6/7/7 visible opponents | Given times pass the [1,8] s gap rule, and reported receipt x=110.2 minus recovery x=87.8 meets the 10-unit progression proposal. Opponent counts alone do not establish covered outfield-defender counts. The earlier Argentina interception, index 593 at 16:08.427 under France possession 26, must be considered as g, not silently replaced by 594. `REVIEW_ANCHOR`: prior A control, detailed gain/confirmation fields, the chosen earlier frame and coverage/common cohorts are not established by the reports. No definitive candidate acceptance or new triplet is claimed. |
| Argentina - Croatia, match 3869519, possession 119: supplied 2865/2868/2869 panels; missing 2866/2867 observations | The supplied T0-T1 gap is 9.930 s, so that triplet is `REJECT_NO_TRIPLET`. The preceding Croatia receipt at the same time may be only intended: an ordinary Argentina pass alone does not prove a gain. Anchor/control fields and any alternative midpoint panel remain unresolved. Missing intermediate frames must remain explicit; the full proposed candidate disposition cannot be decided from this report alone. |
| Croatia - Morocco, match 3869684, possession 119: 2634/2637/2638, missing frame for progression pass 2637 | `REJECT_SCOPE` under the proposed playoff exclusion. Even if that policy changes, the supplied triplet has a missing selected frame (`REJECT_FRAME_MISSING`) and an 8.089 s first gap (`REJECT_NO_TRIPLET`). Step 1.1 found no replacement under its own exploratory rules; that does not establish what this new midpoint/anchor rule would select. No invented middle frame or new executed rejection count. |
| Argentina - Croatia, index 663, UUID `e0fa9a26-b5d0-44f3-8437-a1957df501e0`: receipt location (102.0,28.9), joined actor near (5.9,48.8), matching adjacent Croatia recovery | UUID matching passes but actor consistency fails: `REVIEW_ACTOR`; do not auto-rotate, relabel or borrow the recovery frame. Whether a rotation explains this particular discrepancy is not established in the reports; `REVIEW_ORIENTATION` requires its diagnostic, not assumption. Receipt success/control is also unresolved. This snapshot cannot enter an automatically passing triplet. |

## 10. Pair-review decisions and verification boundary

Before implementation is approved as a benchmark contract, both students must
review: playoff exclusion and unlisted keeper gains; fallback loss/control
linkages; 3/5/15 s windows and 1-8 s panel gaps; 10-unit net progress and penalty
area proxy; actor tolerance; defender/local/common-coverage gates; midpoint and
no-retry policy; pilot exclusions, 45-case match-balanced sampling; and the six
mechanism labels. All have explicit proposed defaults here, so none requires an
implementer to guess. Their effect on real-case yield is **unknown** until a
later audited implementation and selection run. No parameter is approved merely
because it reuses a value from Step 1.1.

Acceptance review for this specification checks: gain evidence versus label lag;
actor versus possession-team orientation; confirmed control versus intended
receipt; event times versus synthetic end frames; hard gates versus review
flags; anonymous spatial cohorts versus identities; one possession/overlap unit;
model-independent sampling and frozen A/B/C inputs; and pre-adjudication nominal
agreement. The four examples above expose exclusions and unresolved evidence,
not a claim that the benchmark targets have been met.

Only this document is created in Step 1.3. Existing code, tests, dependencies and
earlier reports remain unchanged. No selector or geometry execution is claimed.
The deliverable is a complete proposal for joint/independent review; implementation
and empirical calibration belong to a separately authorized task.
