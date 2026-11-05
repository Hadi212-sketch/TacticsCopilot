# TacticsCopilot — full handoff for Hadi and his AI

This source-safe handoff describes a **supervised local research prototype**,
not a qualified model or a completed benchmark. No genuine image, raw event/frame
array, model answer, player-coordinate dump, annotation gold or secret is included.
The accompanying delivery message identifies the final commit containing this
document; do not confuse its parent with delivered HEAD.

## Message to Hadi’s AI

Continue from **`hamzzah/step114-balanced-readiness`** in
`Hadi212-sketch/TacticsCopilot`. Read CONTRIBUTING.md, this document and the linked
contracts before acting. Reproduce the appropriate local workflow before proposing
new development. This handoff does not authorize another training campaign,
merging, deletion, opening protected evaluation gold or changing scientific rules.
Coordinate the next task with the human owners. Keep all generated explanations
review-required and preserve the distinction between software integration and
model/scientific qualification.

## 1. What changed since the original Step-114 handoff

The received adapter was authenticated and tested rather than assumed ready.
Its initial exposed controls had valid schemas but only **5/8** text-routing
triplets, **6/8** safety triplets, **1/6** complete visual requests and **0/5**
complete supplied diagrams. Later owner-authorized, bounded LoRA studies
investigated prose, nearest direction, spread, complete-panel consistency and
source routing. Actual checkpoints, negative findings and paired results remain
recorded. No historical failure was replaced by a later favorable result.

The retained v6 ambiguity/routing continuation improved routing **30/36→32/36**,
unknown spread **6/14→10/14** and resolved requested prose **7/12→11/12** in its
own matched study. Nearest direction regressed **20/40→18/40**; qualification
still failed. A later **inference-only** policy study used the same v6 weights in
two 72-request arms plus two reload witnesses. Within that study, routing was
**33/36→35/36**, nearest direction **24/40→27/40**, complete panels
**14/40→15/40**, unknown spread **10/14→10/14**, with one unsafe promotion
remaining. Four fixed gates failed. Different studies use different case mixes:
do not combine them into a supposed blind longitudinal improvement.

The model remains **`NOT_QUALIFIED_FOR_INTERFACE_HANDOFF`**. Recent UI and policy
work performs no optimizer updates and does not create new model weights.

The earlier autonomous tool-selection loop sometimes stopped early. Its failures
remain in the receipts. The current web path instead retrieves required trusted
facts first, then uses the actual local model for bounded intent routing and
drafting. This makes the prototype usable without claiming that unrestricted
planning or visual understanding is solved. Python supplies numerical geometry;
the VLM does not estimate the displayed numbers.

| Commit | Delivered work |
| --- | --- |
| `025c4d1` | Original authentic Step-114 local diagnostics. |
| `69ebdb9` | Bounded readiness research and audit. |
| `3baf7d0` | Panel reasoning/prose continuation and qualification. |
| `3f32136` | Joint-panel continuation and fresh results. |
| `ac14439` | Ambiguity/routing continuation; current v6 weights. |
| `b7a7512` | Local evidence workspace and gated evaluation workflow. |
| `0b76089` | Evidence-first product path and repaired workspace UX. |
| `5f22cfd` | Plain-language snapshots, pressure/units explanations and slideshow. |
| This document’s commit | User-flow QA, recorded match moments, corrected match clocks, configurable playback, requirements comparison and handoff. |

Detailed historical evidence: [initial diagnostics](STEP114_LOCAL_DIAGNOSTICS.md),
[readiness](STEP114_READINESS_RESEARCH.md),
[panel reasoning](STEP114_PANEL_REASONING_REPAIR.md),
[panel consistency](STEP114_PANEL_CONSISTENCY_REPAIR.md),
[ambiguity/routing](STEP114_AMBIGUITY_ROUTING_REPAIR.md),
[direction/source study](DIRECTION_SOURCE_POLICY_STUDY.md),
[workspace repair](WORKSPACE_REPAIR_AUDIT.md), and
[latest website QA](WEBSITE_USER_QA.md).

## 2. Architecture and ownership boundaries

| Component | Responsibility |
| --- | --- |
| `data/` | Original source retrieval, supported metadata and match-scoped event/frame UUID joins. |
| `selection.py`, `spatial.py` | Audited semantic selection and original strict spatial screen, unchanged by UI work. |
| `evidence_view.py` | On-pitch, polygon-covered anonymous observations; excluded row references and warnings. |
| `metrics.py` | Exact observed defender count, nearest observed defender distance, observed defending-cohort hull area. |
| `storyboard.py` | Unchanged canonical source-bound three-panel renderer for evidence and the local VLM. |
| `presentation.py` | Large readable browser-only images using the same observed points/polygons; separate presentation digests. |
| `mcp_tools.py`, `mcp_server.py` | Original five bounded football tools; unchanged names, schemas and export restrictions. |
| `integration/football_evidence_adapter.py` | Trusted local DATA/METRIC/VISUAL artifacts, fingerprints and registry construction. Canonical-record hashes are not mislabeled HTTP-byte hashes. |
| `ai/evidence_contracts.py` and claim validation | Immutable typed evidence, trust pins and strict arithmetic verification; not general semantic entailment. |
| `integration/agent_tools.py` | Integration with Hadi’s literature/evidence actions. |
| `integration/workflow.py` | Experimental autonomous `run()` and browser’s evidence-first `run_assisted()`, with genuine SDK traces. |
| `integration/prototype_model.py` | Owned network-denied local worker, pinned model/adapter, actual intent routing and draft generation. |
| `integration/literature_setup.py` | Authorized offline corpus relocation into a separately authenticated ignored context; original receipts retained. |
| `integration/benchmark.py`, `tests/run_final_abc.py` | Independent forms, agreement/adjudication/freeze gates and prospective matched evaluation. |
| `match_browser.py`, `web.py`, `web_assets/` | Loopback website, safe incident metadata, match clocks, questions, activity, numbers, sources and snapshot playback. |

`MatchBrowser.local_match_moments()` is a separate bounded host-only projection beside the exact original provider; the original `mcp_tools.py` remains byte-identical. It is **not a sixth
MCP tool**. It does not add transitions, alter thresholds or approve benchmarks.
No new geometric metric, coordinate correction or model service was added.

```mermaid
flowchart TD
    U[Local browser: match, sequence, question] --> H[Trusted Python host]
    H --> S[Real MCP SDK actions: bounded summaries]
    S --> D[Pinned football data and observed-only evidence]
    D --> M[Python metrics and typed numeric verification]
    H --> L[Authenticated local literature retrieval]
    H --> R[Canonical local storyboard]
    M --> W[Local model: intent and untrusted draft]
    L --> W
    R -->|C only: local image| W
    M --> U
    W --> U
    H --> P[Readable browser snapshots and provenance]
    P --> U
```

Required evidence collection is host orchestration. The model-selected intent
and draft are genuine model operations; neither the diagram nor a completed
trace establishes generally reliable autonomous reasoning. Images do not cross
MCP or a hosted-model boundary.

## 3. The real model and private artifacts

Git contains safe code/tests/audit metadata. It **does not include** foundation
weights, adapter weights, literature passages or private run caches. The original
Downloads Step114 handoff is not automatically the latest continuation.

| Artifact | Location on Hamzzah’s laptop / verified identity |
| --- | --- |
| Foundation | `C:\tc114-local\model`; Qwen/Qwen3-VL-4B-Instruct, revision `ebb281ec70b05090aa6165b016eac8ec08e71b17`. |
| Model Python | `C:\tc114-local\venv\Scripts\python.exe`. |
| Current adapter | `C:\tc114-v6\run\handoff\adapter`. |
| Adapter handoff archive | `C:\tc114-v6\run\Step114_Ambiguity_Routing_Handoff.zip`; SHA-256 `57a8fe85b42a6f953b4d6b3269114773117e8d273bd0f6c0b909a6aca639d423`. |
| Loaded parameter identity | `722ab6fea2a8f29df0454c7245fea003c7c7a2cb19a8d3d45ca0351c44b6ba0d`. |
| Working literature context | Repository-local `.local_corpus/prototype-literature`; 4 sources / 87 chunks. |
| Original authorized literature package | `C:\2026-2027\Generative AI\Project\TacticsCopilot-Literature-20261029_145618`. |
| Prepared independent review forms | `C:\tc114-v7\authenticated-review-v2`; not completed labels. |
| Latest private QA receipts | `C:\tc114-v7\match-explorer-qa`; source images and raw answers stay private. |

Tested application stack: Python **3.14.3**, statsbombpy **1.22.0**, Shapely
**2.1.2**, Matplotlib **3.11.2**, MCP SDK **2.3.0**, pytest **9.1.1**.
Separate model stack: Python **3.13.5**, Torch **2.9.1+cu128**, Transformers
**5.17.0**, PEFT **0.21.2**, RTX 4060 Laptop GPU / 8 GiB. Node **24.13.1** runs
the small frontend tests; the web runtime itself is Python. No dependency was
added by the latest UI QA. The browser now publishes verified facts before the
slow draft stage and can reload a closed worker on a new explicit request; it
does not automatically retry a failed model answer.

Another laptop needs an explicitly authorized offline artifact handoff, the tested
environment and verified manifests/file/parameter fingerprints. Do not weaken pins
or substitute another adapter. Other hardware/package stacks are unqualified.
Keep the full repository, including `tests/`, because the existing research loader
uses native runtime helpers there.

The working BM25 index is
`6c509e4ccbd02f0b93ee746ef34e32d4f3d250b10ff7ad8bdef5c346b7432020`.
It was derived in a new ignored context after cross-laptop line-ending and
implementation-byte mismatches were diagnosed. The algorithm, original package,
source receipts and old index were preserved. Follow
[the setup instructions](LOCAL_INTELLIGENCE_WORKFLOW.md); do not edit a receipt to
make a mismatch pass. This is BM25 retrieval, not an embedding/vector-store claim.

## 4. Exact startup and user flow

For a separate review copy on Hadi’s computer, use a **new, absent directory**;
do not switch or overwrite an existing checkout containing his work:

```powershell
git clone --single-branch --branch hamzzah/step114-balanced-readiness `
  https://github.com/Hadi212-sketch/TacticsCopilot.git `
  'C:\TacticsCopilot-Hamzzah-Review'
Set-Location -LiteralPath 'C:\TacticsCopilot-Hamzzah-Review'
git status --short --branch
git log -1 --format='%H %s'
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Authenticate to the private repository through the normal GitHub mechanism,
without putting tokens in commands/reports. Verify the delivered SHA. The clone
does not create a qualified model environment: separately obtain the authorized
offline artifacts and recreate the tested model stack from
`corpus/step114_ambiguity_routing_handoff.json` and
`corpus/balanced_multimodal_foundation_manifest.json`. Adapt only local paths in
the startup command below. Do not copy a virtual environment between machines
or relax version/asset pins to make it load.

PowerShell, from the repository on the tested laptop:

```powershell
Set-Location -LiteralPath 'C:\2026-2027\Generative AI\Project\TacticsCopilot'
$env:PYTHONPATH = 'src;tests'
# For a new application environment only:
# .\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m tacticscopilot.web --port 8765 `
  --enable-research-model `
  --model-python 'C:\tc114-local\venv\Scripts\python.exe' `
  --foundation 'C:\tc114-local\model' `
  --adapter 'C:\tc114-v6\run\handoff\adapter' `
  --corpus-root '.\.local_corpus\prototype-literature' `
  --private-root 'C:\tc114-v7\hadi-supervised-demo'
```

The last directory is an example new private location, not a claimed prior run.
For deterministic facts/previews only, omit the research flag and model paths.
Open **http://127.0.0.1:8765/**. Use loopback, not a public tunnel/LAN deployment.
Do not start a duplicate server or a concurrent GPU model experiment.

1. Search a team, both teams or a stage; USA is a UI alias. The expanded demo
   catalogue has **167 pinned-source matches**: 52 World Cup matches and 115 from
   La Liga, Bundesliga and Ligue 1. Every listed match has at least one complete
   three-snapshot sequence and one recorded key moment. The 115 extra-league and
   World Cup group-stage cases are demo material; they do not alter the original
   research benchmark.
2. Expand **Match moments** for recorded goals, cards and penalties. Ordinary
   fouls are not promoted as key moments. Shootouts are separate from match goals.
   A moment preview is one event-associated snapshot when available, not a replay.
3. For AI analysis, choose an existing **defensive-transition sequence**, or the
   exact Netherlands–USA example. Incomplete sequences are hidden from the choices;
   no replacement frames are used. A key moment does not automatically qualify as
   a three-snapshot transition sequence.
4. Read the recorded match clock: second-half **47:43**, rather than its half-local
   **02:43**. A goal at 09:31 is often reported as 10′; rounded minute labels are
   explicitly derived and are not broadcast-video synchronization.
5. Ask about the selected sequence. A = verified facts without AI; B = text and
   research; C = the same evidence plus the real image. B/C are research modes; B is the initial AI choice. C remains an explicit image-assisted experiment.
6. Watch genuine tool progress. First AI use loads weights and can take minutes.
   One job runs at a time; questions remain editable during processing.
7. Read the untrusted draft separately from Start/Middle/End facts. A pressure
   annotation is not a guarantee about all defenders; missing/false is not absence.
8. Preview or play the three real snapshots. Previous/Next, direct moment buttons
   and 2/3/5-second pace change whole observed images, not player positions. It is
   a slideshow, not video, tracking or a time-calibrated movement simulation.
9. Inspect Research context and Source details for citations, exact values,
   source references, original AI wording, exclusions and limitations.

Display numbers use two decimals; exact values remain in the audit. Pitch-map
units refer to the 120×80 drawing, not automatically metres. Hull area describes
only the visible defending group. Different panels need not show the same people.

## 5. Results and boundaries that must remain unchanged

- Dataset revision: `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`.
- Historical 15-match pool: **44 semantic / 31 complete / 29 non-pilot**.
- Strict screening: **4 PASS / 24 REJECT / 1 REVIEW**.
- Separate hypothetical panel-local screening: **17 PASS / 1 REJECT / 11 REVIEW**.
- Step 1.8: five potentially usable reviews and six unresolved cases. The
  conditional **22-case pathway is not an approved or frozen benchmark**.
- Authenticated inventory: **87 panels / 261 metric records / 1,197 observed /
  20 excluded rows**. Three panels are not three independent cases.
- Netherlands–USA match `3869117`, candidate
  `3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674`, indices **636/640/641**,
  remains strict **REJECT**, benchmark **NOT_ASSESSED**.
- Canonical image SHA-256 remains
  `b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7`.
  Readable browser images have distinct presentation digests.
- Original five MCP names remain `find_match`, `find_transition_events`,
  `get_360_frame`, `compute_tactical_metrics`, `render_tactical_storyboard`.

Typed arithmetic verification establishes narrow numerical facts. A schema,
authentic citation or genuine image does not establish semantic entailment.
Never infer unseen-defender absence, identities, continuous trajectories,
whole-team compactness, pressure absence, certain lanes or causal mechanisms.

Genuine source material, images and raw outputs remain local. The model worker
is network-denied; the separate host can retrieve official football sources.
MCP exports bounded summaries without source-bearing image bytes, excluded
coordinates or unrestricted private objects. No hosted LLM/VLM is used. A local
research flag is not permission to transmit sources/images/articles externally.

## 6. Verification and remaining joint work

The executed counts and fresh source/UI/model checks are in
[WEBSITE_USER_QA.md](WEBSITE_USER_QA.md). Reproduction:

```powershell
$env:PYTHONPATH = 'src;tests'
.\.venv\Scripts\python.exe -m pytest -q
node --test tests/frontend_language.test.cjs
node --check src/tacticscopilot/web_assets/app.js
node --check src/tacticscopilot/web_assets/language.js
.\.venv\Scripts\python.exe -m compileall -q src tests
.\.venv\Scripts\python.exe -m pip check
C:\tc114-local\venv\Scripts\python.exe -m pip check
```

Engineering pilots are not official A/B/C scores. The owner deferred the final
benchmark; no completed independent student labels were supplied. An AI must not
complete the prepared forms. Kappa, joint adjudication, methodology agreement,
benchmark freeze and blinded end-to-end scores remain pending. Private visual
reviews also require actual personal inspection where not yet supplied.

The harness supports prospective configuration binding, independent forms,
agreement/adjudication gates, a frozen manifest, identical B/C text/RAG and blind
rating preparation. Follow [its contracts](LOCAL_INTELLIGENCE_WORKFLOW.md).
Do not bypass missing approvals. The protected 64-question evaluation and
24-question blind challenge remain unopened; preserve their independence until
an appropriate model/configuration freeze.

Latest QA also retained two image-assisted draft failures and an overly narrow
`carry` route for a broad recorded-actions question. A subsequent pressure-specific
text request reloaded the closed worker on a new explicit call and returned a
draft with all nine verified facts. Treat the returned prose and routing as
reviewable model behavior, not as a new qualification or hidden successful retry.

The appropriate next work is joint branch review and supervised reproduction,
agreement on a defensible benchmark/sample size, actual independent labeling,
then prospective evaluation including failures and abstentions. Discuss material
proposal deviations with the lecturer. Finish the about-three-page report and
rehearse both students’ explanation of the entire stack. The
[requirements checklist](PROJECT_COMPLETION_CHECKLIST.md) distinguishes completed
software from pending research. No new training or architecture is necessary just
to demonstrate the current prototype; broader model qualification would require a
separately justified controlled study.

## 7. Troubleshooting, integration and retention

| Symptom | Response |
| --- | --- |
| Goal absent from transition selector | Use Match moments; an incident is not automatically a transition candidate. |
| No match | Clear search; try one team. Only supported fixtures are listed. Final means the final, not every stage containing that word. |
| Missing frame | No substitution. Inspect metadata or explicitly choose another existing case. |
| No AI modes | Restart with explicit research flag and the correct verified local paths. |
| Slow first answer | Follow progress; lazy model load takes time. Do not launch a second GPU job. |
| AI abstention/failure | Keep available authenticated facts; inspect the private receipt, not an invented successful trace. |
| Source unavailable | Restore official-source access; no fabricated fallback. |
| RAG unavailable | Use the verified offline context and its bindings, not invented passages. |
| Origin/token failure | Use 127.0.0.1 and reload after a restart. |
| Model pin/qualification failure | Use the recorded stack/artifacts; do not weaken checks or silently qualify the model. |

Fetch and inspect ancestry/diffs before future integration. Preserve local work;
use a separate checkout when needed. This handoff does not authorize a PR, merge,
cherry-pick or overwriting Hadi’s branch. The human owners should review jointly,
resolve conflicts and rerun relevant tests. Never force-push or rewrite history.

**No model, training, handoff, source-cache or evaluation artifacts were deleted.**
Existing checkpoints, original handoffs, outputs, protected QA and caches remain.
Cleanup needs a later explicit scoped decision about what to preserve.
