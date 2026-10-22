# TacticsCopilot - Step 1.1 data feasibility audit

Audit date: 19 October 2026 (Europe/Brussels). Research for Hamzzah Kattan.

**Verdict: PARTIAL.** The proposed competition has downloadable, joinable event and 360 data, and time-separated three-snapshot sequences exist. Approximately 30 valid defensive transitions are **not established**. Missing frames, actor/orientation anomalies and benchmark selection rules need review. This is a completed feasibility audit, not application implementation.

Data source: **StatsBomb Open Data**. Counts and sequence summaries are derived analysis, not StatsBomb's tactical conclusions.

![StatsBomb logo](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/img/SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png)

## 1. Scope, sources and versions

The supplied three-page `TacticsCopilot-Proposal-HamzzahKattan.pdf` was read fully and visually inspected. It is authoritative: event-associated 360, visible anonymous players, T0-T2 storyboard, approximately 40-50 candidates leading to approximately 30 knockout-stage defensive transitions, independent human annotations, and no raw-data redistribution. `flowrefreance.txt` was read as changeable reference context. Neither source was added to Git.

No continuous tracking, inferred player identities/body orientation, invented movement, complete-player visibility or causal conclusions are supported. No application, MCP server, RAG, geometry component or UI was created.

### Exact official sources consulted

The `statsbomb` GitHub URLs currently redirect to official `hudl` repositories. Legacy owner links below resolve; revisions are pinned for reproducibility.

- [S1: Open Data README and attribution](https://github.com/statsbomb/open-data/blob/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/README.md).
- [S2: competitions.json](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/competitions.json).
- [S3: competition 43 / season 106 match inventory](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/matches/43/106.json).
- [S4: Events directory](https://github.com/statsbomb/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/events) and [360 directory](https://github.com/statsbomb/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/three-sixty). All 128 actual JSON files for the 64 listed matches were downloaded and inspected. Exact paths are `data/events/<match_id>.json` and `data/three-sixty/<match_id>.json` at this revision.
- [S5: 360 Frames specification v1.0.0, all three pages](https://github.com/statsbomb/open-data/blob/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/doc/Open%20Data%20360%20Frames%20v1.0.0%20%281%29.pdf).
- [S6: Events specification v4.0.0](https://github.com/statsbomb/open-data/blob/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/doc/Open%20Data%20Events%20v4.0.0.pdf), [Matches specification v3.0.0](https://github.com/statsbomb/open-data/blob/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/doc/Open%20Data%20Matches%20v3.0.0.pdf), and [general specification v1.1, Appendix 2, p. 34 pitch diagram](https://github.com/statsbomb/open-data/blob/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/doc/StatsBomb%20Open%20Data%20Specification%20v1.1.pdf). The older diagram supplies coordinate reference only; actual records determine field names.
- [S7: Public Data User Agreement](https://github.com/statsbomb/open-data/blob/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/LICENSE.pdf), all five pages, last updated 8 September 2023.
- [S8: statsbombpy README, including 360 Frames](https://github.com/statsbomb/statsbombpy/blob/a90d179b9e60e6e3ac6844da1c1e3d418f77f502/README.md), [sb.py](https://github.com/statsbomb/statsbombpy/blob/a90d179b9e60e6e3ac6844da1c1e3d418f77f502/statsbombpy/sb.py), [public.py](https://github.com/statsbomb/statsbombpy/blob/a90d179b9e60e6e3ac6844da1c1e3d418f77f502/statsbombpy/public.py) and [setup.py version](https://github.com/statsbomb/statsbombpy/blob/a90d179b9e60e6e3ac6844da1c1e3d418f77f502/setup.py).

Actual audit runtime: Python **3.14.3**, requests **2.32.5**, PyMuPDF **1.27.2.3**, plus Python standard-library JSON/counters/numeric checks. `statsbombpy` was **not installed or executed**; its official source version **1.22.0** at S8 was inspected. Pinned public JSON was fetched directly with requests, without credentials. This verifies the raw contract, not a future statsbombpy runtime. No dependencies were added to the project.

Open Data revision: `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`.

| Source | SHA-256 for independent byte verification |
| --- | --- |
| `data/competitions.json` | `e6cd42f5d8956d6aa30fb917ce8d4c3b3df1879a93f02f8feba820930a6971fa` |
| `data/matches/43/106.json` | `b9d7516dc9919a825f04c204ca85487958c8a2431e84140a48e944934661efc7` |
| `LICENSE.pdf` | `a5462e69aeb71a39268b760b110c5c2190a2e0cee3015ba976f66bd71f6c2bb4` |

## 2. Verified competition and coverage

S2 identifies `competition_id=43`, `season_id=106` as **FIFA World Cup, 2022**, male, international, non-youth. S3 lists 64 distinct matches: 48 Group Stage, eight Round of 16, four Quarter-finals, two Semi-finals, one Final and one 3rd Place Final.

All **64/64** have non-empty event and 360 files: **234,637 events**, **203,882 event-associated 360 records**, actually parsed. All **16/16 post-group matches** have both: **63,429 events**, **54,496 frames**. This includes the playoff; the title-elimination bracket alone has 15 matches, all supported. Playoff eligibility for the benchmark remains undecided.

`E` = events; `F` = distinct event-associated 360 records; `U` = structurally usable frames. U requires a non-empty player list; finite numeric two-coordinate player positions; Boolean actor/teammate/keeper flags; and a finite, closed, even-length visible-area array of at least four coordinate pairs. This tests shape, **not** polygon topology, orientation, flag accuracy or adequate defensive visibility. All F pass this structural check and join existing events. Counts include every source period, including shootouts where present; shootouts are excluded from transition screening.

`S` = provisional possessions with a complete selected triplet; `Q` = those selected triplets passing the additional actor sanity screen in section 5. Neither counts validated benchmark cases.

### Knockout and playoff inventory

| Match ID | Date | Stage | Match (home - away) | E | F | U | S | Q |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 3869117 | 2022-12-03 | Round of 16 | Netherlands - United States | 3,582 | 3,174 | 3,174 | 8 | 6 |
| 3869151 | 2022-12-03 | Round of 16 | Argentina - Australia | 4,150 | 3,482 | 3,482 | 5 | 4 |
| 3869118 | 2022-12-04 | Round of 16 | England - Senegal | 3,505 | 3,102 | 3,102 | 6 | 6 |
| 3869152 | 2022-12-04 | Round of 16 | France - Poland | 3,618 | 3,059 | 3,059 | 3 | 3 |
| 3869219 | 2022-12-05 | Round of 16 | Japan - Croatia | 4,559 | 4,089 | 4,089 | 2 | 2 |
| 3869253 | 2022-12-05 | Round of 16 | Brazil - South Korea | 4,046 | 3,471 | 3,471 | 5 | 3 |
| 3869220 | 2022-12-06 | Round of 16 | Morocco - Spain | 4,750 | 4,342 | 4,342 | 4 | 4 |
| 3869254 | 2022-12-06 | Round of 16 | Portugal - Switzerland | 3,422 | 2,930 | 2,930 | 4 | 3 |
| 3869321 | 2022-12-09 | Quarter-finals | Netherlands - Argentina | 4,708 | 3,888 | 3,888 | 5 | 3 |
| 3869420 | 2022-12-09 | Quarter-finals | Croatia - Brazil | 5,145 | 4,511 | 4,511 | 5 | 4 |
| 3869354 | 2022-12-10 | Quarter-finals | England - France | 3,239 | 2,749 | 2,749 | 9 | 8 |
| 3869486 | 2022-12-10 | Quarter-finals | Morocco - Portugal | 3,381 | 2,880 | 2,880 | 3 | 3 |
| 3869519 | 2022-12-13 | Semi-finals | Argentina - Croatia | 3,806 | 3,127 | 3,127 | 5 | 1 |
| 3869552 | 2022-12-14 | Semi-finals | France - Morocco | 3,551 | 2,926 | 2,926 | 6 | 6 |
| 3869684 | 2022-12-17 | 3rd Place Final | Croatia - Morocco | 3,560 | 3,083 | 3,083 | 5 | 4 |
| 3869685 | 2022-12-18 | Final | Argentina - France | 4,407 | 3,683 | 3,683 | 10 | 8 |

### Group-stage inventory

All rows have event and structurally usable 360 data. F equals U. These matches establish coverage and were excluded from transition screening.

| Match ID | Date | Match (home - away) | E | F = U |
| --- | --- | --- | ---: | ---: |
| 3857286 | 2022-11-20 | Qatar - Ecuador | 3,299 | 3,073 |
| 3857271 | 2022-11-21 | England - Iran | 3,649 | 3,303 |
| 3857282 | 2022-11-21 | United States - Wales | 3,687 | 3,299 |
| 3857285 | 2022-11-21 | Senegal - Netherlands | 3,133 | 2,632 |
| 3857254 | 2022-11-22 | Denmark - Tunisia | 3,680 | 3,161 |
| 3857265 | 2022-11-22 | Mexico - Poland | 3,184 | 2,789 |
| 3857279 | 2022-11-22 | France - Australia | 3,963 | 3,509 |
| 3857300 | 2022-11-22 | Argentina - Saudi Arabia | 3,329 | 2,854 |
| 3857268 | 2022-11-23 | Belgium - Canada | 3,499 | 3,016 |
| 3857277 | 2022-11-23 | Morocco - Croatia | 3,719 | 3,304 |
| 3857284 | 2022-11-23 | Germany - Japan | 3,717 | 3,288 |
| 3857291 | 2022-11-23 | Spain - Costa Rica | 4,351 | 3,807 |
| 3857258 | 2022-11-24 | Brazil - Serbia | 3,656 | 3,079 |
| 3857287 | 2022-11-24 | Uruguay - South Korea | 3,462 | 3,112 |
| 3857290 | 2022-11-24 | Switzerland - Cameroon | 3,601 | 3,254 |
| 3857298 | 2022-11-24 | Portugal - Ghana | 3,738 | 3,270 |
| 3857272 | 2022-11-25 | England - United States | 3,519 | 3,166 |
| 3857273 | 2022-11-25 | Wales - Iran | 3,133 | 2,768 |
| 3857274 | 2022-11-25 | Netherlands - Ecuador | 3,563 | 3,100 |
| 3857301 | 2022-11-25 | Qatar - Senegal | 3,546 | 3,006 |
| 3857266 | 2022-11-26 | France - Denmark | 3,853 | 3,292 |
| 3857288 | 2022-11-26 | Tunisia - Australia | 3,359 | 2,979 |
| 3857289 | 2022-11-26 | Argentina - Mexico | 3,375 | 2,751 |
| 3857297 | 2022-11-26 | Poland - Saudi Arabia | 3,202 | 2,844 |
| 3857263 | 2022-11-27 | Spain - Germany | 3,603 | 3,303 |
| 3857281 | 2022-11-27 | Croatia - Canada | 3,724 | 3,209 |
| 3857283 | 2022-11-27 | Belgium - Morocco | 3,620 | 3,089 |
| 3857295 | 2022-11-27 | Japan - Costa Rica | 3,825 | 3,464 |
| 3857259 | 2022-11-28 | Cameroon - Serbia | 3,270 | 2,889 |
| 3857269 | 2022-11-28 | Brazil - Switzerland | 3,786 | 3,305 |
| 3857270 | 2022-11-28 | Portugal - Uruguay | 3,441 | 2,942 |
| 3857299 | 2022-11-28 | South Korea - Ghana | 3,346 | 2,881 |
| 3857261 | 2022-11-29 | Wales - England | 3,315 | 2,919 |
| 3857267 | 2022-11-29 | Ecuador - Senegal | 2,827 | 2,373 |
| 3857278 | 2022-11-29 | Iran - United States | 3,596 | 3,000 |
| 3857294 | 2022-11-29 | Netherlands - Qatar | 4,311 | 3,912 |
| 3857257 | 2022-11-30 | Australia - Denmark | 3,594 | 3,069 |
| 3857260 | 2022-11-30 | Saudi Arabia - Mexico | 2,912 | 2,404 |
| 3857264 | 2022-11-30 | Poland - Argentina | 4,052 | 3,601 |
| 3857275 | 2022-11-30 | Tunisia - France | 3,564 | 3,148 |
| 3857255 | 2022-12-01 | Japan - Spain | 4,450 | 3,968 |
| 3857276 | 2022-12-01 | Canada - Morocco | 3,388 | 2,873 |
| 3857292 | 2022-12-01 | Costa Rica - Germany | 3,869 | 3,371 |
| 3857296 | 2022-12-01 | Croatia - Belgium | 4,116 | 3,685 |
| 3857256 | 2022-12-02 | Serbia - Switzerland | 3,210 | 2,636 |
| 3857262 | 2022-12-02 | South Korea - Portugal | 3,378 | 2,905 |
| 3857280 | 2022-12-02 | Cameroon - Brazil | 3,299 | 2,727 |
| 3857293 | 2022-12-02 | Ghana - Uruguay | 3,495 | 3,057 |

## 3. Actual structures and confirmed join

Detailed inspections used Argentina - France (`3869685`) and Argentina - Croatia (`3869519`). Exact pinned files: [final events](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/events/3869685.json), [final 360](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/three-sixty/3869685.json), [semifinal events](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/events/3869519.json), [semifinal 360](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/three-sixty/3869519.json).

| Layer | Actual fields and meaning |
| --- | --- |
| Match inventory | `match_id`, `match_date`, `home_team.home_team_id`, `home_team.home_team_name`, corresponding `away_team` fields, `competition_stage.id/name`. Match context comes from inventory/filename: raw events and 360 objects inspected lack `match_id`. |
| Event identity/order | `id` UUID, `index`, `period`, `timestamp`, `minute`, `second`. All 64 files have indices consecutively 1 through E in file order. Use index for order; period plus timestamp for elapsed time. |
| Semantics | `type.id/name`, `team.id/name`, `possession`, `possession_team.id/name`, `play_pattern.id/name`; optional `player`, `position`, `location`, `duration`, `related_events`, `under_pressure`, `counterpress`. Nested type objects include `pass`, `carry`, `interception`, `shot`, `ball_receipt`. |
| 360 record | Exactly `event_uuid`, `visible_area`, `freeze_frame` in both inspected files. No independent frame timestamp or trajectory identifier. |
| Player | Exactly `location: [x,y]`, `teammate`, `actor`, `keeper`; three Boolean flags. `teammate` is relative to the event actor's team per S5, not automatically the possession team. Anonymous non-actor dots have no player IDs/names. |
| Visible area | Flat array `[x1,y1,...,xn,yn,x1,y1]`, reshaped into pairs; camera coverage, not complete pitch observation. S5 allows manually placed players outside this polygon. |

**Confirmed raw join:** within each match, `events.id == three_sixty.event_uuid`, retaining match ID from filename/inventory. Across all 64 pairs: unique event IDs and frame UUIDs within each match, **zero orphan frames**, **zero duplicate frame UUIDs**. This supports an event-to-optional-frame one-to-zero-or-one join. There are **30,755** events without a frame across the competition, including **8,933** in the 16 post-group matches. Administrative events contribute, so these totals are not a missing-tactical-moment rate.

S8 documents `sb.frames(match_id=..., fmt="dataframe")`. The inspected code explodes `freeze_frame` into **one row per player**, renames `event_uuid` to `id`, and the public loader attaches match context. DataFrame rows must not be counted as frames. Group by match/event ID, or explicitly permit the event-to-player one-to-many join. Raw 360 is separate from `shot.freeze_frame`; shot-only data is not a replacement.

### Timing, coordinates and missingness

In both inspected matches `timestamp` resets at every period start. In the final, Half Start events for periods 1-5 occur at indices 3/4, 1752/1753, 3441/3442, 3978/3979 and 4387/4388, each at `00:00:00.000`; `minute` begins at 0, 45, 90, 105 and 120 respectively. Several UUIDs share timestamps; distinct event IDs do not prove time-separated observations. Do not cross periods or include shootouts in transitions.

S5 orients a frame in its linked event's actor-team attacking direction, increasing x. The S6 pitch diagram spans x=0..120 and y=0..80, with (0,0) top left, (60,40) centre, y increasing downwards. These are StatsBomb coordinates, not automatically metres. Coordinate differences and areas must not be presented as physical metres/square metres without justified conversion. Opposite-team events require a common orientation for comparison, applied consistently to players and polygon, after validating correspondence. Never silently repair a suspect frame.

Missing-or-null counts from actual event objects:

| Field | Final (4,407 events) | Semifinal (3,806 events) |
| --- | ---: | ---: |
| `id`, `index`, `period`, `timestamp`, `type`, `team`, `possession`, `possession_team` | 0 each | 0 each |
| `player` | 29 | 15 |
| `location` | 55 | 28 |
| `duration` | 1,114 | 1,020 |
| `related_events` | 223 | 135 |
| `under_pressure` | 3,638 | 3,143 |
| `counterpress` | 4,261 | 3,698 |

Optional Boolean absence is not a universal explicit false observation; use each field's semantics. Missing `pass.outcome` can denote completion under S6. `possession_team` describes the possession team even on opposition actions; `team` describes the actor's team. A new possession may follow a same-team restart: possession-number change alone is not a turnover.

The final's frame player-list range is **1-21**; the semifinal's is **4-21**. All frames in these two files have one actor, non-empty area and required player fields. This proves structural presence, not actor correctness. S5 generally warns about absent actors/visible areas and occasional keeper/team-flag inconsistencies.

## 4. Two real sequence inspections and a counterexample

These are derived evidence summaries, not raw-data exports or accepted benchmark labels. Argentina is team `779`, France `771`, Croatia `785`. T0 below is the first event in the new possession, a **proxy** that may lag actual loss.

### A. Argentina - France, final, possession 27, period 1

Previous possession 26 belongs to France, but index 593 (`717e162e-f4ac-4fcc-8b83-68203056a327`) is already an Argentina interception at 16:08.427. A possession-boundary T0 therefore lags this regain action.

| Panel | Event UUID | Index | Period timestamp | Type | Visible Argentina / France | Polygon vertices, excluding closure |
| --- | --- | ---: | --- | --- | --- | ---: |
| T0 | `edc5ee78-9e1e-48e0-9777-36ea070ae49e` | 594 | 00:16:10.569 | Ball Recovery | 5 / 6 | 6 |
| T1 | `f4878485-5372-42dc-82d1-5ad9778d5d85` | 596 | 00:16:11.814 | Pass | 5 / 7 | 6 |
| T2 | `30c34c7b-ac2a-4ad8-9aa5-ef6b2876a29f` | 597 | 00:16:13.455 | Ball Receipt* | 4 / 7 | 5 |

T1 progresses from (89.3,58.8) to (110.2,56.8), where T2 is located inside the screening zone. All panels have distinct times, structural frames and sole teammate actors agreeing with event locations within the screening tolerance. Span: 2.886 seconds. No event strictly between T0 and T2 lacks a frame. Counts describe changing visible cohorts, not established movement/disappearance. This is not Argentina's second-goal sequence or a verified failure.

### B. Argentina - Croatia, semifinal, possession 119, period 2

Previous index 2864 (`150d552a-3dcd-40d8-bb41-94b4368c1664`) is a Croatia Ball Receipt* at 00:20:10.348, with possession team Croatia. Argentina's next possession begins with a pass at the same timestamp; the turnover semantics need review.

| Panel | Event UUID | Index | Period timestamp | Type | Visible Argentina / Croatia | Polygon vertices, excluding closure |
| --- | --- | ---: | --- | --- | --- | ---: |
| T0 | `5a73190c-6e4f-47fd-a9f2-28e278609ea7` | 2865 | 00:20:10.348 | Pass | 10 / 8 | 5 |
| T1 | `015d7711-0a2b-4573-bf4c-baec765103d2` | 2868 | 00:20:20.278 | Pass | 4 / 7 | 5 |
| T2 | `eaca0918-580f-407d-aaae-c3efd249f68c` | 2869 | 00:20:22.638 | Ball Receipt* | 4 / 7 | 5 |

T1 progresses from (99.5,19.1) to (105.1,59.3), followed by the receipt there. Selected frames pass actor sanity and span 12.290 seconds. However indices **2866** (`86cee835-f8b9-4cf9-80a0-1c2939dc6051`, Ball Receipt*) and **2867** (`94ae6a2c-86f5-460f-8930-9a6046bf8736`, Carry) at 00:20:13.048 have no 360 record. The T0-T1 gap is 9.930 seconds. Three observed panels exist, but intermediate structure is unknown; this may be too sparse for evaluation. Period-relative times here correspond to approximately the 65th match minute.

### Counterexample: a valid join can have unsafe actor/orientation semantics

Semifinal index **663**, UUID `e0fa9a26-b5d0-44f3-8437-a1957df501e0`, is an Argentina Ball Receipt* at 00:13:11.605, location (102.0,28.9). Its joined frame's sole actor is approximately (5.9,48.8), matching the adjacent Croatia Ball Recovery (index 664). Treat this receipt frame as suspect for Argentina-relative interpretation; do not replace its actor or rotate it without evidence.

Diagnostic actor/event Euclidean separation exceeds **1 coordinate unit** for **234** final records and **178** semifinal records among joined events with locations. In these matches **64** and **53** records respectively match within one unit after rotating the actor location 180 degrees about the pitch centre. These are anomaly flags, not proven corruption counts or correction rules. Paired events, orientation or actor semantics may explain them; the cause remains unresolved. Identifier correctness does not establish tactical usability.

## 5. T0-T2 feasibility and provisional candidate screen

### Protocol actually executed

This exploratory audit used all 16 post-group matches. It is not the application's selector or a frozen benchmark definition. Thresholds below are provisional research choices.

1. Keep source/index order; group contiguous events by `possession`. Compare each group with its predecessor.
2. Require different `possession_team.id`, same period 1-4, and a non-negative gap of at most five seconds between the old group's last event and new group's first event. New-group `play_pattern.name` must be `Regular Play` or `From Counter`. Exclude a previous last event marked `out` or typed Foul Committed, Foul Won, Offside or Half End. This coarse live-turnover proxy does not exclude every restart or contested possession.
3. T0 is the new group's first event. Consider actions in the same group/period, within 15 seconds of T0, whose `team.id` equals the new possession team. T1 must be a Pass or Carry, strictly later than T0, with end x minus start x >=5 units.
4. T2 must be strictly later than T1, with a larger index, typed Shot or located at x>=102 and 18<=y<=62 (provisional penalty-area danger-zone proxy). All three timestamps must differ. No success/failure label is inferred.
5. Enumerate T1/T2 combinations in source order. If any combination has all three structurally usable frames, select the first such combination, once per possession (S). Otherwise record the first semantic combination as a missing-frame failure. Never move T0 to hide missing coverage.
6. For each selected complete triplet, additionally require every event to have a location, exactly one actor, actor `teammate=true`, and actor/event Euclidean separation <=1 coordinate unit (Q). Do not retry alternative triplets after this check. This tolerance is only an exploratory sanity screen.

Results: **96 provisional semantic sequences**, including **85 complete selected triplets** and **11** without a fully framed combination. Of the 85, **68** pass actor sanity and **17** fail. Section 2 gives S/Q by match. The title-elimination bracket alone contributes 80 complete triplets and 64 actor-screen passes; the playoff contributes five and four respectively.

These results establish an uncurated supply, **not 68 valid defensive transitions**. No 40-50-case shortlist was frozen; **30 valid cases have not been proven**. Actor agreement cannot verify all anonymous player positions, visibility sufficiency, independent observations, outcomes or turnover semantics. Both students must independently annotate accepted cases and calculate agreement before evaluation, as the proposal requires.

### A missing middle panel prevents the selected storyboard

Croatia - Morocco (`3869684`), period 2, possession 119:

| Role | Index | Period timestamp | UUID | Frame |
| --- | ---: | --- | --- | --- |
| T0 Pass | 2634 | 00:24:08.752 | `631b2d1e-7a2f-4dea-84c0-89bad4c26ab0` | Present |
| T1 progression Pass | 2637 | 00:24:16.841 | `5b67f5b4-bf07-48dd-a663-d812131b0c6f` | Missing |
| T2 Ball Receipt* | 2638 | 00:24:18.027 | `bb2e585b-1475-4010-8798-c2d3d7d1b5cd` | Present |

No alternative fully framed combination exists under this protocol. This cannot supply the selected observed three-panel storyboard. Mark the middle observation unavailable or reject the case; do not interpolate.

### Proposal's illustrative second goal

In final `3869685`, Argentina's second regulation-time goal is index 1178, UUID `ef86f4d9-7acd-4ed0-a5ec-9129079e8fbe`, period 1 at 00:35:22.647. Possession 52 also contains framed passes at index 1166 (00:35:12.890, `9afa860b-47cd-4be3-84cc-9f0846027721`) and 1171 (00:35:15.811, `3bfc095a-7e8d-468c-8edd-6739a72a09d3`). These establish three time-separated event-associated observations through the attack, not a verified turnover anchor or tactical diagnosis. The proposal's illustrative wide French structure and lack of pressure were not validated here.

A defensible storyboard must expose actual period/times, visible polygons, missing intermediate observations and cohort changes. Three UUIDs at one timestamp do not count as three time-separated observations. Reject or report unsupported any sequence with fewer than three appropriate observations or unresolved turnover/orientation/visibility problems. Do not invent players or trajectories.

## 6. Data and licensing limitations

S7 allows research and public sharing of derived analysis subject to conditions. Sections 1.2.1 and 7 restrict providing, reproducing, distributing or modifying underlying data for third parties; 1.2.2 restricts commercial exploitation of data and derived analysis. This is not a generic permissive software license. Section 1.4 requires the StatsBomb logo on published analysis; S1 also requests source attribution. This report credits StatsBomb and embeds its official repository logo. The agreement asks users to register interest; access may be withheld, data are supplied as-is and accuracy/completeness are not warranted (sections 2-3). Future uses must comply with applicable terms.

No raw JSON, raw-data excerpts, downloaded PDFs, weights or secrets are included in Git. Research downloads and scratch scripts remain outside the repository in the Windows temporary directory. Derived counts, identifiers and anomaly summaries allow verification without redistributing datasets. Future retrieval should remain on demand from the official source. Whether sending coordinates or rendered storyboards to an external model service is permitted by the third-party restrictions needs clarification before that inference path is chosen; this audit made no such transfer and obtained no permission.

360 is event-associated broadcast-derived sampling (S5), not tracking. Camera coverage omits unseen players; some players may be manually placed outside the polygon. Visible-cohort geometry cannot be called whole-team compactness; an unseen defender cannot be assumed absent from a lane. Anonymous dots cannot be matched across panels by identity. Actor/keeper flags and related-event orientation require checks. Sparse observations and selecting observable dangerous attacks can bias evaluation. Possession labels may lag the loss; restarts, advantage, duels and failed receipts require explicit adjudication. Structural availability does not establish defensive failure or causation.

## 7. Unresolved questions and verdict

- What precise loss anchor, time horizon, forward-progression definition and dangerous zone will both students agree to? How will failed receipts, duels, advantage and restarts be adjudicated?
- Is the playoff eligible? What minimum time separation, maximum gap, visible-defender count, polygon coverage and cohort comparability make three panels evaluable?
- What explains the actor/location discrepancies? Which paired-event classes can be accepted, and what evidence permits correction instead of rejection?
- Can a reviewed pool of approximately 40-50 non-overlapping candidates yield approximately 30 accepted cases under fixed rules? The provisional screen does not answer this. Retain rejection reasons as research metadata.
- Are the intended external inference transfers and public rendered outputs permitted by the agreement? On-demand downloads alone do not resolve third-party use.
- A future pinned statsbombpy environment needs a smoke test against this raw contract; it was not configured in this research-only step.

**Final feasibility verdict: PARTIAL.** Competition coverage and joins pass; observed three-panel availability is demonstrated. Benchmark sufficiency, semantic/visibility acceptance, suspect-frame handling and external-use licensing remain unresolved. Do not expand scope or claim 30 validated examples. Wait for independent review before beginning another task.

## 8. Verification and reproduction

Assertions passed across all 64 matches: both files parse and are non-empty; unique event IDs and frame UUIDs within each match; no orphan frame keys; consecutive event indices; every counted U meets section 2's structural checks. Inventory totals were re-summed. Example IDs, times, frame availability and flags were checked against actual pinned files. No application tests apply to this documentation-only audit.

Minimal independent inventory reproduction (run outside the repository; responses stay in memory):

```python
import requests

revision = "4b73468fc5b0f1950f9f66fada70ad3a4f9327cb"
base = f"https://raw.githubusercontent.com/statsbomb/open-data/{revision}/"

def read(path):
    response = requests.get(base + path, timeout=120)
    response.raise_for_status()
    return response.json()

matches = read("data/matches/43/106.json")
for match in sorted(matches, key=lambda m: (m["match_date"], m["match_id"])):
    mid = match["match_id"]
    events = read(f"data/events/{mid}.json")
    frames = read(f"data/three-sixty/{mid}.json")
    ids = {e["id"] for e in events}
    uuids = {f["event_uuid"] for f in frames}
    assert len(ids) == len(events) and len(uuids) == len(frames)
    assert uuids <= ids
    assert [e["index"] for e in events] == list(range(1, len(events) + 1))
    print(mid, match["competition_stage"]["name"], len(events), len(frames))
```

Sections 2 and 5 specify structural and screening checks precisely. Scratch analysis is not committed. The only intended project change is this report. Before committing, verify complete report, source links, Markdown, secrets, file scope, unstaged/staged diffs and `git diff --cached --check`. Push only to `hamzzah/data-mcp`, then verify remote SHA, exact file bytes and clean working tree. A PARTIAL research finding does not itself fail audit acceptance.
