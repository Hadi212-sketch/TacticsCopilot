# Evidence-grounded football analysis

**TacticsCopilot technical report**

**Hamzzah Kattan & Hadi Hleihel**\
Howest University of Applied Sciences | Creative Technologies & Artificial Intelligence\
Generative AI Systems, 2026–2027 | Final submission 6 December 2026

### Problem and scope

Event logs record actions and results, but give limited spatial context. TacticsCopilot lets a user inspect a defensive transition or ask about a whole match. The browser shows the linked match evidence, deterministic measurements and, when enabled, a reviewable local model explanation.

### Five-stage pipeline

Four GenAI technologies work together in stages 3–5.

| Stage | Implementation and evidence boundary |
| --- | --- |
| **1. StatsBomb Open Data** | Match-scoped event UUIDs join event logs to pinned StatsBomb 360 freeze frames across 52 audited Qatar 2022 fixtures. |
| **2. Host geometry** | Python and Shapely compute visible-defender counts, nearest-defender distance, convex-hull area and supported pass-lane clearances in pitch-map units. |
| **3. MCP** | Registered, typed match tools expose event search, transition discovery, frame summaries, metrics and storyboard provenance. 360 evidence covers camera-visible snapshots only. |
| **4. BM25 RAG** | The authenticated local index holds 87 chunks from four peer-reviewed papers, with excerpts capped at 600 characters. Retrieved passages still need relevance review. |
| **5. Multimodal VLM + LoRA fine-tuning** | Qwen3-VL-4B-Instruct reads storyboards and the pinned v6 LoRA adapter guides local drafting. The gains from storyboard input and from the adapter remain unmeasured. |

### Host verifier and verified-facts fallback

Sequence Mode uses registered MCP tools. Full-Match Mode runs the same authenticated match log and BM25 pipeline directly on the host. The host verifier checks typed claims, supplies the geometry values and falls back to verified facts when a draft fails checks. The browser separates checked facts from generated prose and shows sources and availability warnings.

> Data and 360 visualizations use [StatsBomb Open Data](https://github.com/statsbomb/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb), competition 43 and season 106.

<!-- pagebreak -->

## Engineering changes and live smoke

### Full-match scope and match browsing

Full-match 90'/120' Q&A covers regulation, extra time and stoppage time across 52 fixtures, with optional three-moment sequences. The event locator distinguishes the source period from the displayed clock and labels nearby events when no exact match exists. The workspace includes interactive 3D snapshot stacks, the Match Stats Hub, interactive Lineups and the Player Inspector. The lineup audit covers 1,626 player appearances and maps all 826 unique players to their 2022 clubs. Task 16 passed 374 automated tests with live Chromium checks. Task 17 verified the shootout tabs.

### Mode C and broadcast media

The interim Mode C repair compacted both the structured evidence and the visual input. The earlier failing request used about 6,340 tokens against a 6,144-token ceiling. The compact prompt retains the three observed panels, and the host routes broad sequence overviews to recorded actions. The current worker uses a stricter 5,600-token gate. The live draft budgets reproduced 1,103 tokens for the sequence and 1,306 for the full-match extra-time question, including the 32-token generation allowance. The prior sequence worker run took about 39.4 s (39.28 s in the generation receipt).

Local ffmpeg provides frame-accurate seeking, six-second action-lead clip pre-roll, Real-Life Frame stepping and Side-by-Side 360° vs. Broadcast. The calibrated Period 5 shootout keeps broadcast playback and omits the 360° comparison tab. Live extraction passed on calibrated recordings for Argentina–France (3869685) and France–Morocco (3869552). The other 50 fixtures were gated, with video controls hidden and no dead triggers. Recordings and caches stay in gitignored `.local_media/`.

### Loopback results with the pinned model

| Case | Verified result |
| --- | --- |
| **Final, 46:20, Mode A** | No event at the exact second. Nearby second-half events, nine checked measurements and three valid PNGs. No model call. |
| **Final, 46:20, Mode B** | Same verified facts and three PNGs. Authenticated retrieval matched and the model completed in 7.95 s after startup, with 1,105 input tokens and a 1,329-token budget. |
| **Cameroon-Serbia, sequence 2, Mode C** | Broad routing selected the recorded-action overview. Three paragraphs referenced Start, Middle and End and cited [Casal et al.](https://doi.org/10.3390/sports4040054). The worker took 21.33 s. |
| **Final extra time (C)** | Periods 3 and 4 yielded 12 shots and two goals, with three valid PNGs and an accepted [Martens et al. citation](https://doi.org/10.3389/fspor.2021.676179). The worker took 11.37 s. |

<!-- pagebreak -->

## Evaluation, limits and contributions

Modes A, B and C let users inspect verified facts, RAG and multimodal drafts respectively, with formal human scoring outside this submission.

### Model selection and verification

| Matched RTX 4060 Laptop probe | Qwen3-VL-4B-Instruct | InternVL3.5-4B-HF |
| --- | --- | --- |
| Visual placeholders | 1,200 (64% fewer) | 3,328 |
| Peak sampled inference GPU use | 3,881 MiB (27% lower) | 5,323 MiB |
| LoRA peak reserved GPU memory | 3.67 GiB | 5.11 GiB |

Qwen's lower memory use left more headroom for local laptop deployment. The probes used the base models for inference and separate LoRA training runs. The deployed Qwen uses the pinned v6 LoRA adapter. Both 4B models miss fine spatial details, so Shapely geometry and host checks ground every reported metric.

Task 16 passed 374 automated tests, including live Chromium end-to-end checks. Task 17 verified shootout tab behavior. The catalog and player audit covered all 52 fixtures. Page 2 records the live pinned-model loopback results.

### Limits and reproduction

**1. 360° Pitch View.** Freeze frames capture only camera-visible players, with anonymous non-actors. They support descriptive, non-causal analysis of individual moments.

**2. 4B Model & Hardware.** A local 4B VLM on an 8 GB laptop GPU limits complex reasoning and fine spatial reading. Deterministic geometry and host verification provide checked metrics and a verified-facts fallback.

**3. Match Video Storage.** Full-match footage for all 52 fixtures requires gigabytes of storage and cannot be redistributed in the code archive. Recordings and caches stay in `.local_media/`.

**4. Manual Broadcast Sync.** Each recording needs period-by-period kickoff calibration. Only calibrated demo fixtures offer local playback. Unconfigured matches hide the video controls.

### Team contributions

Hamzzah led the StatsBomb data pipeline, selection and geometry, and the local football MCP tools. Hadi led literature ingestion and BM25, local model integration, evidence contracts and evaluation tooling. Both are responsible for the integrated evaluation, interpretation and report.

> The source includes the local setup, authenticated RAG setup and broadcast calibration guides. [StatsBomb Open Data attribution](https://github.com/hudl/open-data)
