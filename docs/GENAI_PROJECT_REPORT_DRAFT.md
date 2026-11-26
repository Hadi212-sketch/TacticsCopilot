# Evidence-grounded football analysis

**TacticsCopilot technical report**

**Hamzzah Kattan & Hadi Hleihel**\
Howest University of Applied Sciences | Creative Technologies & Artificial Intelligence\
Generative AI Systems, 2026–2027 | Final submission 6 December 2026

### Problem and scope

Event logs record actions and results, but give limited spatial context. TacticsCopilot lets a user inspect a defensive transition or ask about a whole match. The browser shows the linked match evidence, deterministic measurements and, when enabled, a reviewable local model explanation.

### Five-stage pipeline

| Stage | Implementation and evidence boundary |
| --- | --- |
| **1. StatsBomb Open Data** | The catalogue contains 52 audited FIFA World Cup Qatar 2022 fixtures. Match-scoped event UUIDs join event logs to StatsBomb 360 freeze frames from a pinned revision. |
| **2. Python and Shapely** | The host computes visible-defender counts, nearest-defender distance and convex-hull area. Supported pass views add observed lane clearances. Measurements retain pitch-map units or squared units. |
| **3. MCP validation** | Five inspectable local football tools expose match search, transition discovery, a frame summary, metrics and storyboard provenance. The host adds separate literature and evidence-checking tools. |
| **4. Authenticated BM25 RAG** | The trust-pinned local index contains 87 chunks from four peer-reviewed sports-science papers. Source editions, receipts and index bindings are authenticated. Excerpts are capped at 600 characters. |
| **5. Local multimodal VLM** | A dedicated worker runs Qwen3-VL-4B-Instruct with the pinned v6 LoRA adapter. It drafts from bounded source evidence. The host checks typed claims and supplies all reported geometry values. |

### Evidence and interpretation

The browser separates verified facts from generated prose and shows source references and availability warnings. The host excludes player rows outside the observed area. The 360 snapshots contain anonymous non-actor rows, so comparisons use separate observed cohorts and support descriptive, non-causal interpretation.

> Data and 360 visualizations are attributed to StatsBomb Open Data, competition 43 and season 106. [Pinned source revision](https://github.com/statsbomb/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb)

<!-- pagebreak -->

## Engineering changes and live smoke

### Full-match scope and match browsing

Sequence selection is optional. Full-match questions can locate events in regulation, extra time and stoppage time. The locator keeps the event's source period separate from the displayed match clock. Nearby recorded events are labeled when the requested second has no exact match. The browser renders available source snapshots, labels source and scope, and explains the five-stage technical pipeline.

The World Cup catalogue covers 52 of 64 fixtures on its offline-audited allowlist. The browser fetches pinned event and frame records when required. The local API returned 39 group matches, seven round-of-16 matches, four quarter-finals, one semi-final and the final. Key Match Moments groups eight categories and recognizes all three StatsBomb representations of offside. For Argentina-France, the live API returned 134 unique events. Category counts were 48 fouls, 51 free kicks, eight offsides, 11 corners, six penalties, six goals, eight cards and eight shootout attempts. One event can have multiple categories.

### Mode C and broadcast media

The interim Mode C repair compacted both the structured evidence and the visual input. The earlier failing request used about 6,340 tokens against a 6,144-token ceiling. The compact prompt retains the three observed panels, and the host routes broad sequence overviews to recorded actions. The current worker uses a stricter 5,600-token gate. The live draft budgets reproduced 1,103 tokens for the sequence and 1,306 for the full-match extra-time question, including the 32-token generation allowance. The prior sequence worker run took about 39.4 s (39.28 s in the generation receipt).

A local recording can supply an exact broadcast frame or short clip through ffmpeg. Period-specific kickoff offsets translate source timestamps to recording times. The browser can also open a configured HTTPS embed. Recordings, generated clips and local calibration remain in the ignored media folder. The live final returned a graceful unavailable status, while synthetic tests exercised extraction, byte-range playback and the embed dialog.

### Loopback results with the pinned model

| Case | Verified result |
| --- | --- |
| **Final, 46:20, Mode A** | No event at the exact second. Nearby second-half events, nine checked measurements and three valid PNGs. No model call. |
| **Final, 46:20, Mode B** | Same verified facts and three PNGs. Authenticated retrieval matched and the model completed in 7.95 s after startup, with 1,105 input tokens and a 1,329-token budget. |
| **Cameroon-Serbia, sequence 2, Mode C** | Broad routing selected the recorded-action overview. Three paragraphs referenced Start, Middle and End and cited [Casal et al.](https://doi.org/10.3390/sports4040054). The worker took 21.33 s. |
| **Final extra time (C)** | Periods 3 and 4 yielded 12 shots and two goals, with three valid PNGs and an accepted [Martens et al. citation](https://doi.org/10.3389/fspor.2021.676179). The worker took 11.37 s. |

<!-- pagebreak -->

## Evaluation, limits and contributions

### A/B/C ablation

| Mode | Inputs and role |
| --- | --- |
| **A. Verified facts** | Deterministic events and measured geometry, with source-linked snapshots when available. This is the baseline for factual agreement. |
| **B. Text and RAG** | The same checked evidence with authenticated research context goes to the local model as text. |
| **C. Multimodal** | A genuine storyboard accompanies the checked evidence. The deployed C prompt uses a compact, structured synthesis. |

The controlled study keeps the evidence, text and model configuration matched for B and C, varying the image alone. The deployed modes help exercise the system but also use different prompt construction. This smoke test checks integration, retrieval, provenance, rendering, routing and model completion. It provides no blinded accuracy score or estimate of added value from the image.

Historical discovery produced 44 semantic candidates across 15 knockout matches. Of these, 31 had all three snapshots and 29 were complete non-pilot candidates. The original strict geometry screen gave four passes, 24 rejects and one review. Under the separately documented panel-local policy, 17 passed, one was rejected and 11 require review. Independent student labels, agreement, adjudication and scored A/B/C comparisons remain pending.

### Limits and reproduction

StatsBomb 360 samples camera-visible positions at individual events. It cannot establish whole-team movement, persistent non-actor identities, real-world distances or causality. Retrieval authentication establishes that a research passage came from the reviewed corpus. Relevance and support for a particular interpretation still require review. A separate sequence prompt using “after losing possession” hit the temporal-scope guard and retained verified facts.

The source package requires separately authorized model and literature assets for B/C. For broadcast frames and clips, supply a permitted local recording and calibrate each period. Embedded media depends on the provider allowing iframe playback.

The World Cup Match Stats hub computes deterministic event totals and impact scores. Interactive Starting XIs and a role-tailored Player Inspector share ratings and map recorded actions. Comparative full-match queries filter event counts by player, team and period.

### Team contributions

Hamzzah led the StatsBomb data pipeline, selection and geometry, and the local football MCP tools. Hadi led literature ingestion and BM25, local model integration, evidence contracts and evaluation tooling. Both are responsible for the integrated evaluation, interpretation and report.

> The source includes the local setup, authenticated RAG setup and broadcast calibration guides. [StatsBomb Open Data attribution](https://github.com/hudl/open-data)
