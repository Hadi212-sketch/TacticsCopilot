# Expanded Match Catalogue and 3D Data Feasibility

## Purpose and boundary

This note records the wider match browser and the tracking-data investigation. The approved proposal names 2022 World Cup data, so the extra competitions are a clearly labeled **exploration/demo extension**. They do not replace or enlarge the approved World Cup knockout benchmark, change its labels, or imply that any sequence passed human review. Keep the World Cup as the project's primary evidence source in the final report and presentation.

The scan used StatsBomb Open Data revision `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`. It required at least one unchanged semantic-selector candidate whose actual T0, T1, and T2 event UUIDs each had an associated 360 frame, plus at least one source-recorded goal, card, or penalty. A flattened row or substitute frame did not count. All displayed source match IDs and stage/competition metadata come from the pinned match records.

## Match coverage

| Competition and season | Matches scanned | Matches with a complete sequence and a key moment | Complete event triplets in the source scan |
|---|---:|---:|---:|
| FIFA World Cup 2022, knockout | 13 | 13 | 31 |
| FIFA World Cup 2022, group stage | 48 | 39 | 101 |
| La Liga 2020/21 | 35 | 32 | Included in external total |
| Bundesliga 2023/24 | 34 | 30 | Included in external total |
| Ligue 1 2021/22 | 26 | 24 | Included in external total |
| Ligue 1 2022/23 | 32 | 29 | Included in external total |
| External competitions total | 127 | 115 | 361 |
| **Combined browser catalogue** | **—** | **167 matches** | **493 triplets across all included scopes** |

The World Cup group-stage scan examined all 48 matches: 171,208 event records and 149,386 360 frame records. It found 101 complete event triplets in 39 matches and no retrieval failures. The external-season scan examined all 127 matches and completed with retries and no remaining retrieval failures. Premier League and Champions League seasons inspected in the pinned source did not provide 360 coverage for this use, so they are not included.

The catalogue contains 13 knockout and 39 group-stage World Cup matches, plus 115 matches from the listed leagues. It exceeds the requested 60-match browsing target without lowering the three-frame requirement. The remaining World Cup matches are not silently repaired or given substitute images. The 167 count is a catalogue-size result, **not** 167 independently valid benchmark cases.

Match inclusion is intentionally narrow and may be biased: the open seasons with 360 coverage are limited and the qualified matches are concentrated around a small number of repeatedly represented clubs. Use the wider list for demonstration and classroom exploration, not league-wide comparisons or balanced evaluation.

## App behavior

The browser presents one combined match list. Every listed match has both at least one complete three-snapshot sequence and at least one key match moment. The selected match's sequences and key moments appear in the same view; users no longer have to switch between a moments-only match list and a sequence-only match list. Search includes competition and season.

Only complete event-associated frames are offered for sequence playback. A key-moment preview is one event-associated snapshot when the source has one; it is not match footage or a reconstructed goal replay. Moment timestamps are StatsBomb event clocks, not broadcast-video synchronization.

The official benchmark selector, strict spatial screening, the 29 non-pilot case baseline, and pending independent labels remain unchanged. Expanded non-knockout and non-World-Cup candidates carry demo scope and must not be described as benchmark-approved.

## 3D/tracking dataset feasibility

### StatsBomb 360

StatsBomb Open Data stores 360 data only for selected matches and the records are event-associated freeze frames, not continuous tracking. It supports truthful fixed-pitch snapshots and a user-controlled transition between them. A decorative 3D pitch could place observed markers on the ground plane, but it would add no measured depth or intermediate movement. The app must not present that as a 3D replay.

### SoccerNet-GAR

The current SoccerNet-GAR dataset card describes all 64 World Cup 2022 matches and synchronized event-centered video/tracking windows. It contains **2D player pitch positions and 3D ball coordinates**, not 3D player skeletons. Its `tracking-full` representation describes 144 native-rate frame slots for an action window and preserves missing-frame flags rather than interpolating them. This could support a real-time 2D player animation on an interactive 3D-styled pitch, with a height-aware ball, if access is approved and the source data covers the selected incident.

The dataset is access-gated and requires review and acceptance of SoccerNet's NDA. Do not download, store or render it until the team has reviewed and accepted the exact terms. SoccerNet action/sample identities are not StatsBomb event UUIDs. A join would need a verified match crosswalk, period/clock alignment and coordinate transformation checks; matching only a team name or approximate minute is not enough.

### WorldPose

WorldPose is the strongest candidate for genuine 3D body-pose visualization: its authors describe more than 80 sequences and about 2.5 million 3D poses, with camera parameters, from World Cup footage. Access requires a request. ETH Zurich's terms restrict use to non-commercial academic research and prohibit redistribution; FIFA-owned footage has an additional agreement. The sequences are not the full 64-match event feed, so coverage of our selected moments must be checked after access, not assumed.

### Recommendation

For the World Cup analysis, keep the authentic StatsBomb snapshot viewer and its honest slow transition. A separate optional tracking demonstration is now implemented below. It does not replace StatsBomb, join to a selected match, or change the benchmark.

## Implemented separate 3D pose demonstration

The page now has a standalone **SkillCorner body-pose sample** viewer. It uses the small published sample for Brisbane Roar v Perth Glory, phase 406: 309 recorded pose frames over about 12.3 seconds, with 143,637 joint observations. The exact sample file is intentionally kept in ignored local storage, not Git. Its adapter checks the pinned SHA-256, compressed and expanded size limits, frame and joint counts, field types, and chronological ordering before the browser can receive it. Provider player IDs are converted to clip-local anonymous track labels.

The canvas displays the supplied 29-joint poses and recorded x/y positions. Users can load, play, pause, seek, rotate, zoom, and reset. It does not synthesize missing poses or interpolate a movement path in the browser. The source itself aligns 25-fps pose rows with x/y positions interpolated from a 10-fps stream; the display therefore reports the source cadence and does not describe every x/y row as a separately detected measurement. The source notes that z is relative to each player's centroid rather than absolute height above the pitch, and that 2D tracking and pose inference can be slightly misaligned. Color indicates the provider's predicted per-joint error threshold used for display, not verified ground-truth accuracy. See the [SkillCorner body-pose schema and sample notes](https://raw.githubusercontent.com/SkillCorner/opendata/master/data/bodypose/README.md) and [official open-data repository](https://github.com/SkillCorner/opendata).

This small sample is a working 3D pose visualization, but **it is not World Cup footage, not one of the selected StatsBomb sequences, and not evidence about the event currently selected in the app**. It should be presented as a separate technology demonstration. The source sample can be placed at `.local_corpus/skillcorner_bodypose/sample_1925299_phase406.jsonl.gz`; the adapter accepts only the checked sample fingerprint. Do not commit it.

For a future World Cup-aligned moving pitch visualization, SoccerNet-GAR is the more direct possibility: its dataset card describes all 64 World Cup matches and synchronized event windows with 2D player tracking and 3D ball positions. Its content is access-gated under a SoccerNet NDA, includes copyrighted broadcast video, and its event IDs are not StatsBomb UUIDs. Even with access, event/time alignment must be validated before any join. [SoccerNet-GAR dataset card](https://huggingface.co/datasets/OpenSportsLab/SoccerNet-GAR), [SoccerNet access process](https://www.soccer-net.org/data).

WorldPose provides actual 3D player poses from World Cup footage, but it is request-only; the project page says FIFA-owned footage has a separate agreement. Coverage of our selected TacticsCopilot moments cannot be assumed before access is approved and sequence IDs/clocks are matched. [WorldPose project and access page](https://eth-ait.github.io/WorldPoseDataset/).

The realistic next step is to ask for access to SoccerNet-GAR tracking and WorldPose, then inspect their permitted sample metadata and coverage. Until dataset terms, moment alignment, coordinate transforms, and redistribution/transmission rules are cleared, do not use those sources in the app. SkillCorner remains a separately labeled demonstration, not a fallback source for a World Cup moment.

## Everyday football questions

The answer layer is a deterministic host-rendered response from the already authenticated panel records and metrics. It is published as soon as the source facts are ready, before the optional model explanation finishes. It covers common questions about visible opposing outfield counts, total observed markers, goalkeeper markers, the recorded pressure annotation, nearest camera-observed opposing outfield distance, and the recorded actions in the three panels. An “around the player” count is clearly labeled as all visible markers because the question does not specify a radius. A question about whether a moment was “critical” is marked unsupported because the dataset has no criticality score.

These answers are not model-generated. The local model may add a separate draft, but it cannot override the verified facts. Unsupported requests (for example, the nearest player anywhere on the pitch, why a goal happened, or whether pressure was absent) must remain qualified or unanswered. The benchmark remains `NOT_ASSESSED`.

When the visual explanation mode receives a genuine three-panel storyboard, the trusted host now loads the local PNG, validates it, resizes it to a bounded 1280-pixel maximum side, and passes decoded image pixels to the local model processor. It does not pass a Windows filename as if that were an image. If image processing fails, the application must keep the verified text facts and say the snapshots were not visually inspected; it must not imply vision succeeded. This behavior is tested with synthetic local images. A real model vision success is recorded separately from the text-only answer and requires a real local inference with the vision encoder exercised.

## Reproduction and sources

- Expanded match IDs and source revision: `src/tacticscopilot/browse_catalogue.py`.
- Expanded source adapter, unchanged-selector scope wrapper, and audited ID list: `src/tacticscopilot/demo_data.py`, `src/tacticscopilot/demo_selection.py`, and `src/tacticscopilot/browse_catalogue.py`. The existing StatsBomb parser, selector thresholds, and five MCP tools remain unchanged.
- Match-browser/UI integration: `src/tacticscopilot/web.py` and `src/tacticscopilot/web_assets/`.
- Tests: `tests/test_assisted_workspace.py`, `tests/test_match_browser.py`, and `tests/test_intelligence_workflow.py`.
- [StatsBomb Open Data README and attribution guidance](https://github.com/hudl/open-data/blob/master/README.md).
- [WorldPose dataset and access instructions](https://eth-ait.github.io/WorldPoseDataset/) and [WorldPose terms of use](https://worldpose.ait.ethz.ch/).
- [SoccerNet-GAR dataset card, modalities and access gate](https://huggingface.co/datasets/OpenSportsLab/SoccerNet-GAR) and [SoccerNet access guidance](https://www.soccer-net.org/data).
