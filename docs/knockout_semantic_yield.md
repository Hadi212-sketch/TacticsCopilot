# Step 1.5 - Full knockout-stage semantic yield audit

Owner: Hamzzah Kattan. Measured 20 October 2026 on `hamzzah/data-mcp`.

**Result: 29 distinct non-pilot semantic candidates have all three selected
frames. This is fewer than 30, before any spatial eligibility or human review.**
The measurement checks passed; the unchanged protocol does not currently supply
30 complete, non-pilot cases. No benchmark cases are validated by this audit.

Data source: **StatsBomb Open Data**. Attribution and restrictions from
[Step 1.1](data_feasibility.md) continue to apply. No raw datasets, source-bearing
ledgers, frames or player coordinates are committed or transferred to AI services.

![StatsBomb logo](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/img/SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png)

## Unchanged baseline, sources and counting units

This audit uses the [v0.1 protocol](transition_selection_protocol.md) and
[Step 1.4 selector/contract](semantic_discovery.md) at verified commit
`cd5543067fb314b608b7a473d4472a2819b18bc8`, selector `0.1-semantic.1`.
Neither the selector nor the data interface, enums, parameters or source records
were modified. The methodology remains provisional; no sampling or benchmark
freeze occurred.

Pinned StatsBomb revision: `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`.
Sources: the official [competition 43 / season 106 match inventory](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/matches/43/106.json),
[events directory](https://github.com/statsbomb/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/events)
and [360 directory](https://github.com/statsbomb/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/three-sixty).
For each match below the exact source paths are `data/events/<match_id>.json`
and `data/three-sixty/<match_id>.json` at that revision.

The runner compares the complete current 64-match inventory with pinned JSON,
then selects eight Round-of-16, four quarter-final, two semifinal and one final
match by verified stage IDs/names. Group matches and playoff 3869684 are excluded.
Event/frame counts include every retrieved period, including source shootout
records; candidate discovery remains restricted to periods 1-4.

Every adapter record is compared with pinned raw JSON in source order, allowing
only its added match_id. Raw duplicate UUIDs, duplicate frames and orphan frame
joins are checked independently. Discovery input fingerprints are unchanged
after execution. Frame availability is actual, match-scoped membership of each
selected T0/T1/T2 event UUID in the retrieved frame UUID set. There is no player-row
counting, endpoint substitution, interpolation or spatial eligibility test.

- **Confirmed anchors** count trigger ledger records, including multiple loss /
  explicit-gain proposals for the same gain.
- **Unique gains** count `(match_id, period, gain_uuid)` among confirmed records;
  **confirmed possessions** count `(match_id, B, P_B)` among those records.
- **Semantic candidates** are only final SEMANTIC_CANDIDATE records after the
  existing possession and overlap dispositions. Their candidate IDs and gaining
  possessions are both unique. Rejected/review/suppressed triplet records are
  not added back merely because they have available frames.
- **Complete** means three selected frame UUIDs exist; **missing** means at least
  one does not. Complete records do not prove camera coverage, actor consistency,
  genuine independent captures, defensive failure or benchmark eligibility.

## Per-match inventory

Anchors are trigger-level; candidate/complete/missing columns are candidate-level,
before pilot exclusions. Notes show overlapping REVIEW_ANCHOR / REVIEW_CONTINUITY /
REVIEW_SOURCE counts as A/C/S. R16 = Round of 16; QF = quarter-final; SF = semifinal.

| Match ID and teams | Stage | Events | Frames | Anchors | Candidates | Complete | Missing | Important findings |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 3869117 Netherlands - United States | R16 | 3582 | 3174 | 112 | 3 | 2 | 1 | A/C/S 498/95/17 |
| 3869118 England - Senegal | R16 | 3505 | 3102 | 96 | 3 | 3 | 0 | A/C/S 413/77/21 |
| 3869151 Argentina - Australia | R16 | 4150 | 3482 | 108 | 5 | 5 | 0 | A/C/S 443/74/28 |
| 3869152 France - Poland | R16 | 3618 | 3059 | 90 | 2 | 0 | 2 | A/C/S 402/79/23 |
| 3869219 Japan - Croatia | R16 | 4559 | 4089 | 100 | 2 | 1 | 1 | A/C/S 660/119/26 |
| 3869220 Morocco - Spain | R16 | 4750 | 4342 | 125 | 1 | 1 | 0 | A/C/S 470/67/35 |
| 3869253 Brazil - South Korea | R16 | 4046 | 3471 | 129 | 2 | 2 | 0 | A/C/S 415/76/36 |
| 3869254 Portugal - Switzerland | R16 | 3422 | 2930 | 67 | 4 | 3 | 1 | A/C/S 378/58/22 |
| 3869321 Netherlands - Argentina | QF | 4708 | 3888 | 96 | 2 | 2 | 0 | A/C/S 595/102/33 |
| 3869354 England - France | QF | 3239 | 2749 | 80 | 2 | 2 | 0 | A/C/S 406/67/15 |
| 3869420 Croatia - Brazil | QF | 5145 | 4511 | 133 | 2 | 1 | 1 | A/C/S 515/84/41 |
| 3869486 Morocco - Portugal | QF | 3381 | 2880 | 75 | 1 | 1 | 0 | A/C/S 429/73/29 |
| 3869519 Argentina - Croatia | SF | 3806 | 3127 | 111 | 3 | 0 | 3 | A/C/S 410/76/28 |
| 3869552 France - Morocco | SF | 3551 | 2926 | 73 | 4 | 3 | 1 | A/C/S 424/98/40 |
| 3869685 Argentina - France | Final | 4407 | 3683 | 127 | 8 | 5 | 3 | A/C/S 611/135/36; 2 clock regressions; 2 complete pilots |
| **Total: 15 matches** | | **59869** | **51413** | **1522** | **44** | **31** | **13** | Reasons overlap; units differ. |

## Reconciled yield and the 30-case target

| Unit / stage | Measured count |
| --- | ---: |
| Trigger ledger records | 10105 |
| Confirmed anchor records | 1522 |
| Unique confirmed gains | 1056 |
| Distinct confirmed gaining possessions | 654 |
| Chronological triplet records, including duplicates/review cases | 106 |
| Distinct semantic candidates / candidate possessions | 44 |
| Candidates with three selected frames | 31 |
| Candidates missing at least one selected frame | 13 |
| Pilot semantic candidates excluded | 2 |
| Complete pilot candidates excluded | 2 |
| Remaining non-pilot semantic candidates | 42 |
| Remaining non-pilot complete candidates | 29 |
| Retrieved events without a 360 record | 8456 |

Thus **44 = 31 complete + 13 missing** before pilot exclusions, and
**42 = 29 complete + 13 missing** afterward. The remaining complete pool is one
below 30. Spatial filtering and independent human review can reduce it further.
A shortfall is a measurement result, not a failed smoke assertion; thresholds
and scope were not changed to manufacture sufficient yield.

Among all 44 candidates, missing-panel counts are T0=2, T1=4, T2=8; these total 14
because one candidate is missing more than one selected frame. Missing frame
records remain missing; neither a later anchor nor another triplet is promoted.

## Identifiable prior pilot footprint

The runner's fixed PILOTS references were declared before the inventory ran,
using previously inspected cases in Steps 1.1-1.4 and the proposal illustration.
Each seed UUID/possession/team is verified against actual source records. The
entire implicated possession and its connected overlap cluster are excluded
for this measurement, with transitive closure across any additional linked
possessions. This is exclusion accounting, not a benchmark sampler or freeze.

| Match | Source possession context | Prior inspected case | Effect on final semantic pool |
| --- | --- | --- | --- |
| 3869685 | Argentina (779), P_B=27 | Transition anchored at interception 593; seed recovery 594 | Exclude 1 complete candidate. |
| 3869685 | Argentina (779), P_B=52 | Proposal's second-goal illustration, source goal 1178 | Exclude 1 complete candidate. |
| 3869519 | Argentina (779), P_B=119 | Supplied 2865/2868/2869 sequence | Already fails the chronological triplet gate; no final candidate to remove. |
| 3869519 | Argentina (779), possession 26 | Suspect receipt 663 | No final semantic candidate to remove. |
| 3869519 | Croatia (785), possession 27 | Adjacent recovery 664 in the same orientation diagnostic | Conservatively exclude this implicated context too; no final candidate to remove. |
| 3869684 | Croatia-Morocco missing-middle example | Playoff 2634/2637/2638 | Already outside the eligible match scope. |

The paired receipt/recovery diagnostic does not establish which event is a
confirmed transition. Excluding both identifiable contexts avoids resolving that
uncertainty by assumption and has no effect on the measured 29-case complete pool.
No additional gaining possession was added by overlap closure in this run.
Other undocumented historical pilot exposure cannot be certified absent; further
identified exclusions could only reduce this pool.

The two removed complete candidate IDs are:

- `3869685:1:717e162e-f4ac-4fcc-8b83-68203056a327`
- `3869685:1:9afa860b-47cd-4be3-84cc-9f0846027721`

## Rejection, review and source findings

Final trigger statuses are **3,282 REJECT, 6,717 REVIEW, 62 SUPPRESSED and
44 SEMANTIC_CANDIDATE**, summing to 10,105. The following reason counts overlap;
DUPLICATE_POSSESSION and OVERLAPPING_SEQUENCE are dispositions, not proof that
a football action was invalid. REVIEW_SOURCE is not a count of proven corrupt
frames or timestamp errors; semantic source ambiguity and off-camera evidence
can also cause that flag. No actor/visibility diagnostic was added here.

| Reason | Trigger records |
| --- | ---: |
| DUPLICATE_POSSESSION | 868 |
| OVERLAPPING_SEQUENCE | 73 |
| REJECT_NO_GAIN | 1036 |
| REJECT_NO_PROGRESS | 541 |
| REJECT_NO_TERMINAL | 1312 |
| REJECT_NO_TRIPLET | 32 |
| REJECT_RESTART | 822 |
| REJECT_SCOPE | 80 |
| REVIEW_ANCHOR | 7069 |
| REVIEW_CONTINUITY | 1280 |
| REVIEW_SOURCE | 430 |

The largest attrition causes are unsupported/ambiguous anchors, absence of a
qualifying terminal and continuity questions. A possession-number change alone
is not confirmed control, and intended/incomplete receipts do not count as
observed control. A dangerous attack is not labelled a defensive failure.

Exactly two backwards timestamp edges were found, both in final 3869685:

| Period | Source indices | Source timestamps |
| --- | --- | --- |
| 2 | 3437 -> 3438 | 00:53:35.867 -> 00:00:00.275 |
| 3 | 3974 -> 3975 | 00:16:02.515 -> 00:00:00.620 |

No other match had a backwards timestamp edge. The existing selector's source
barriers remain unchanged; no timestamp was repaired or records re-sorted.
**Retrieval failures, pinned-input discrepancies and runtime errors: zero.**
No material implementation defect was encountered. Underlying 360 actor,
orientation and visibility limitations from Step 1.1 remain unresolved.

## Regression comparison and reproducibility

Both previously audited matches reproduce their complete summarize_discovery
results, including every status and reason count, plus event/frame counts.
Their unique confirmed gains/possessions also agree with Step 1.4.

| Measurement | Final 3869685 | Semifinal 3869519 |
| --- | ---: | ---: |
| Confirmed trigger anchors | 127 | 111 |
| Unique gains / confirmed possessions | 84 / 56 | 79 / 46 |
| Chronological triplet records, before dispositions | 18 | 5 |
| Final semantic candidates | 8 | 3 |
| Complete frames among final semantic candidates | 5 | 0 |

Step 1.4's final-match availability diagnostic counted 10 fully framed triplet
**records**, including duplicates; the five above are distinct final semantic
candidates. Those are different counting units, not a changed selector result.

Run from the repository in its existing isolated environment:

```powershell
.venv\Scripts\python.exe -m pytest -q
$env:PYTHONPATH = 'src'
.venv\Scripts\python.exe -u tests/smoke_knockout_semantics.py
```

Offline suite: **152 passed**. Full-knockout smoke: **PASS, 15/15**, including
source equality, input preservation, UUID joins, unique candidate/possession
checks, both Step 1.4 baselines and reconciliation of all totals. A raw retrieval
or mandatory assertion failure prints the failing match and exits unsuccessfully;
it never becomes a fabricated zero-count success.

Python 3.14.3; statsbombpy 1.22.0; pytest 9.1.1; requests 2.34.2;
requests-cache 1.3.3; pandas 3.0.6; numpy 2.5.4. Dependencies unchanged.
The adapter reads moving master; every run must still match the pinned inputs.
The runner prints derived candidate references/availability and canonical-JSON
SHA-256 input fingerprints, never full source-bearing ledgers. Output is not a
frozen benchmark manifest. Raw source information stays in memory.

Verified unchanged source-code SHA-256 values (LF-normalized bytes):

- data_interface: `efa5cf851eb67f3b02548223e8540394faccbdcd28fa9b98c1607f19097d85ca`
- selector: `c68d33184f7d9ac2132f36f568c04fcc2d54f68e9e5f3d32ccfe1fb6f0579f74`

Input fingerprints below hash canonical JSON (sorted keys, compact separators,
UTF-8 non-ASCII), following Step 1.4. They do not hash upstream whitespace bytes.

| Match ID | Event SHA-256 | 360 SHA-256 |
| --- | --- | --- |
| 3869117 | `2362f3ae43e7d2d0433560815924c62ece4641ea0463e6d5b539bfbc513423ba` | `f698f2cb73fdadeb213b82d89c0e83ec7bad313b0644baaf5c77f17806228157` |
| 3869118 | `6020eb13ce95b3f66ced6ef634aeb035f78ff2348c80b246d3f394f455bf7f11` | `60e3367355462c2fff4bc3254790c2d0b2f6123a207745a5e11cda182e20c199` |
| 3869151 | `9e08c715356ee25b1ac729725878cad3c36f4a64736fbe2f598c52e0a748395d` | `57cd32504b53e7dc65bc25dbff9da4459b28e30c2d774e628797bde8915c03e5` |
| 3869152 | `50f55bca078cbd439cba0105be47b12bc28c3009140cefce2381bdb2fcce5f49` | `09c3e507a12aafc3e0cfbfe753fb5cf9c87650aeeee1ed0ae9fc48e08e54b458` |
| 3869219 | `5273d7db9f909e45f601234064c2e42cccef8ac98c6da674ae2d617c5b1cbd57` | `34ce355e152758e33b96c51f656c78cc6c77200015128275d2eb9d7db4f3b09b` |
| 3869220 | `a5f1693c861ca4cd019564372f918017128d15d904b5147f3d9c9c14a5913e6f` | `1ab1d345cbb571cec83353b0531f296146f7326cc4fae306974e2409f6321a03` |
| 3869253 | `8e579cd433dd51185e56ea1dcccd0f813cba9eb27ec6c191a4e8c7e64ca40f6c` | `35e3ba3592e0a4e7d7c42dfb95e89e4ccbf14d122711b91ef6aaa8c9b820b027` |
| 3869254 | `0a1260d5d5da21ad85fdfb19d1b7dcf5c17edb8825e3f7243a124bd84df0564a` | `49c24630f95990e43e07528badf2fc55a31417a1c519bc4ced13a0c1af771a4a` |
| 3869321 | `ba3135a0d8f6015c777bcdbcf875ba2ccd46cd284ea0e305ebe4fe8ee75236d0` | `c8b98c9a37e5b149bfe01348af84f50b92234d444db8a75050b60631bebebb8c` |
| 3869354 | `9093b15357834524f16e44cfb37ec90a632e93dce087e53a8a8cac027f392229` | `442e4cad45c26460844b130abb1f870b757e2f85ad636ce4d4c82d5feb706ee0` |
| 3869420 | `6fe73560edd90236130fe75f523ae67a39f1ea9fa4dad60646b5a015cf8a46af` | `bf6621108404f6cff9848b0e732b6e934112098bc2884dc957b19946ce76cef2` |
| 3869486 | `cf10c03385a400ccee3dc9e91d9c81a209c2a263b5e9528cd669324e6ee52c24` | `de8d34cb25b13bcc47ce5fa683f320c0c827cd61429a2f93f2bc21b0d83597d9` |
| 3869519 | `2e59286698a9a163fb839ccee4b471b04246e961acaac2a01c949cf0c2d42d34` | `a1a1c2ddbeac356f85c9df853f30edd02e7714bedef42ea92f57d80c647f3e40` |
| 3869552 | `e42beaa91a6ab905589e645dc262431e22394e136a386fa017b3ccd1b0a06272` | `60e6bc0ff7a2602ce53083d1fba6759f66275154599bc35f4f8080030ad77617` |
| 3869685 | `a6a23e8560e3d3079c1f229b453187e53546d6b7fd9ec3b17ecfce0d925178d0` | `adcadd7cda06cc76481b771ade27016ab2163233775098870ef191fc5f4c2a77` |

Only the new measurement runner and this report are added. No selector fixes,
spatial filtering, Shapely/polygon work, tactical metrics, candidate substitutions,
MCP, AI components, UI, human labels or sampling were implemented. Review this
measured shortfall independently before changing scope or thresholds.
