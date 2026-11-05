# TacticsCopilot — proposal and course completion checklist

Reviewed against the supplied three-page approved proposal and the course assignment
provided by Hamzzah. This is an engineering status report, not a lecturer’s grade or
an assertion that the scientific study is finished. Read alongside
[the report draft](GENAI_PROJECT_REPORT_DRAFT.md), [website QA](WEBSITE_USER_QA.md)
and [Hadi’s handoff](HADI_AI_PROJECT_HANDOFF.md).

Legend: **[x] delivered**, **[~] partially delivered / limited**, **[ ] pending**.
A tested implementation and an independently demonstrated research result are
different completion criteria.

## 1. Course assignment

| Status | Requirement | What exists / what remains |
| --- | --- | --- |
| [x] | Concrete generative-AI application | A local football-analysis workspace combines authentic historical events, camera-limited snapshots, verified measurements, local research retrieval and actual local generation. |
| [x] | Working prototype or simulation | The web prototype runs on loopback, discovers supported matches, selects real sequences, previews snapshots, computes facts and runs explicitly enabled local research AI. It is a prototype, not a production release. |
| [x] | Combine several advanced techniques | Transformer/VLM inference, authorized LoRA research, MCP tools, retrieval, bounded action/observation orchestration and typed evidence checking are implemented for distinct purposes. Diffusion is an example in the assignment, not an obligatory component. |
| [x] | Dataset / data pipeline | Pinned StatsBomb 2022 World Cup data, match-scoped event/frame UUID joins, source authentication, observed-only views and missing-data behavior are documented and tested. |
| [x] | Technical design and motivation | Layer responsibilities and their trust boundaries are documented; geometry supplies numbers, generative prose supplies a reviewable explanation. |
| [~] | Evaluation, quantitative and/or qualitative | Substantial quantitative software, source-binding and exposed synthetic model studies exist, including negative outcomes. The proposal’s independent human judgments and scored A/B/C evaluation are still pending. |
| [~] | Reproducibility | Commands, pinned packages, model/source identities, receipts and test results are available. Another laptop also needs authorized offline model and literature artifacts; Git alone is insufficient. |
| [~] | About three-page report | A technical draft exists. Edit it to the final length, replace pending outcomes only with genuine results, and reconcile all deviations before submission. This checklist/handoff is supporting documentation, not the three-page submission. |
| [~] | Substantial work by both students | Git history and separate data/AI contracts document contributions. Both students must jointly review integration and be able to explain the entire system. No automated check establishes shared understanding. |
| [ ] | Joint defense, presentation and final submission | Rehearse the full architecture/theory, prepare the timed demo and submit the prototype/report through LEHO. These actions have not been performed by this coding session. |

The assignment allows quantitative **or** qualitative evaluation; nevertheless,
the approved proposal makes the matched A/B/C study and independent reference
judgments specific research commitments. To change those commitments, document
and agree the revised scope with the pair/lecturer. Do not call software test
counts the completed answer-quality evaluation. The course dates supplied were
17 November 2026 for the intermediary defense and 6 December 2026 for prototype
and report submission; confirm administrative arrangements yourselves.

## 2. Approved proposal, feature by feature

| Status | Proposal commitment | Actual position |
| --- | --- | --- |
| [x] | World Cup event data and event-associated 360 | Original pinned revision `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`; competition 43 / season 106. Source records and joins are authenticated locally. |
| [x] | Match search / supported historical matches | The demo browser exposes 167 pinned-source matches, each audited to have at least one complete three-snapshot sequence and one recorded key moment. It includes all 52 World Cup matches with 360-backed sequences in this revision plus 115 supplementary La Liga, Bundesliga and Ligue 1 matches. The original 15-match research audit and benchmark scope are unchanged; the extra matches are demo material, not benchmark cases. |
| [x] | Defensive-transition discovery | Provisional turnover/control/progression/danger and chronology rules are implemented. Missing and rejected cases remain explicit; thresholds have not been relaxed to raise yield. |
| [x] | Visibility restrictions and anonymous players | EvidenceView includes only on-pitch, polygon-covered observations, keeps source row references and flags excluded observations. Unseen players are not treated as absent. No persistent identity or tracking. |
| [x] | Three genuine T0–T2 views | Canonical research storyboard plus large browser-only Start/Middle/End snapshots. Slideshow motion is UI presentation, not reconstructed movement. Original coordinates, source warnings and renderer binding are preserved. |
| [~] | Deterministic tactical geometry | Three audited metrics are supported: visible defending-outfield count; actor-to-nearest-visible-defender Euclidean distance; observed defending-cohort convex-hull area. They use original coordinate units and squared units. No unqualified whole-team compactness or passing-lane certainty. Wider proposed measures must not be claimed implemented merely because related research geometry helpers exist. |
| [x] | Five Hamzzah MCP tools | Exact original names, schemas and restricted summaries are preserved. Source-bearing objects and images remain internal to the trusted local host. |
| [x] | Literature retrieval and evidence-validation integration | Hadi-owned actions are connected through the existing integration boundary. Four authenticated sources / 87 chunks support actual local BM25 retrieval; citation authenticity is separate from relevance/entailment. |
| [~] | Sports-science RAG vector store | A verified lexical BM25 index is used by this prototype. It is retrieval-augmented generation, but is not represented as the proposed dense/vector store. Document this implementation choice rather than inventing embeddings. |
| [~] | ReAct agent chooses tools according to question | An experimental autonomous bounded loop exists with recorded early abstentions. The usable web path is evidence-first host orchestration plus real model intent routing and drafting. It is not a demonstrated generally reliable autonomous planner. Tool traces distinguish host actions from model selections. |
| [~] | VLM independently reads spatial patterns | Genuine local image-conditioned inference runs, with source-bound input. Exposed visual controls still show nearest-direction, uncertain-spread and complete-panel weaknesses. Image authenticity does not establish faithful interpretation or useful visual contribution. |
| [~] | Every tactical claim grounded before dossier | Typed numeric claims are checked against authenticated evidence. Generated prose remains an untrusted draft with limitations. A valid citation, schema or arithmetic record does not verify all semantic assertions in free text. |
| [x] | Web demonstration, trace, facts, storyboards and citations | These are integrated. Plain-language labels, explicit pressure semantics, match clocks and selectable playback pace address usability. Accessibility and hostile-origin checks are present. Production/user-study validation remains outside this local demo. |
| [~] | Approximately 40–50 shortlisted, approximately 30 valid transitions | Historical discovery yielded 44 semantic candidates, 31 with all three frames and 29 complete non-pilot cases. Under the pair-agreed panel-local policy, 17 are machine-eligible before human review. This remains below the proposal's approximate target of 30. |
| [ ] | Both students independently annotate mechanisms | The pair has agreed to the panel-local policy and its 17 machine-eligible candidate pool (see [panel-local benchmark](panel_local_benchmark.md)). The private review pack still has no completed independent labels. Do not create them with an AI. |
| [~] | Agreement / adjudication / frozen benchmark | The methodology choice is recorded, but the current benchmark module still enforces strict v0.1. Panel-local support must be implemented and verified before freezing; independent labels, Cohen’s kappa, pair adjudication and the final manifest remain pending. |
| [ ] | Matched A/B/C answer-quality results | Harnesses and exposed engineering pilots exist; official blinded human scores and a demonstrated benefit of C over B do not. |
| [~] | Four evaluation layers | Software retrieval and numeric agreement have engineering evidence. Dataset-level retrieval accuracy, RAG Recall@k and end-to-end human 0–10 ratings require defined reference sets and actual evaluation. Authentic citations alone are not Recall@k. |
| [x] | No causal claims / no full tracking | The trust boundary forbids causal certainty, invisible-player absence and continuous tracking. Untrusted model text still needs review; zero detected violations in narrow tests is not a universal guarantee. |
| [~] | No fine-tuning planned | Later owner-authorized LoRA research expanded the original plan. Preserve its actual provenance and failures and describe it as a documented scope change. The current UI/wording/match-clock work performs no training. |

## 3. Research bottleneck and honest choices

The original strict screen is **4 PASS / 24 REJECT / 1 REVIEW** on 29 non-pilot
cases. Hamzzah reports that the pair chose the panel-local policy; its audited
result is **17 PASS / 1 REJECT / 11 REVIEW**. The agreed starting pool is the 17
panel-local passes, pending independent student eligibility review and
annotation. It remains below the proposal's approximate target of 30. The
separate **22-case conditional pathway** still depends on resolving source
reviews and is not part of the agreed pool. Neither UI playback nor extra
arithmetic changes these results.

The pair has chosen the panel-local methodology with narrower claims. Do not
silently restore pilots, add match moments to the benchmark, relax thresholds or
call 3 panels 3 independent examples. Discuss the smaller sample and narrower
claim with the lecturer where appropriate.

## 4. What to improve before claiming scientific completion

1. Implement and verify the panel-local policy in the benchmark workflow without
   weakening per-panel gates or changing the original strict path. Then personally
   label independently, before examining model answers; retain
   uncertainty and genuine disagreements. Calculate agreement before adjudication.
2. Prepare the paired adjudication and freeze cases, questions, references and
   configuration together after agreement checks. Keep evaluation gold separate from
   development and the unopened protected QA sets.
3. Run the prospective A/B/C harness with identical B/C text, retrieval and source
   facts; only C receives the real image. Score support, relevance, clarity and
   usefulness blindly and report failures/abstentions, not only favorable answers.
4. Evaluate retrieval relevance against actual reference judgments. Do not infer
   general performance from four papers or one exposed football case.
5. Keep generated visual descriptions optional/review-required until evidence
   supports broader deployment. Prefer the existing authenticated geometry for
   numbers and source annotations for actions/pressure.
6. Finish the concise course report and rehearse both students’ explanation of
   transformers/LoRA, MCP, retrieval, agent control, trust pins, evidence limits
   and the experimental comparison.

The prototype is usable for a supervised demonstration now. It is not yet a
scientifically completed or unrestricted production football-analysis product.
