# TacticsCopilot: local evidence-grounded football analysis

**Hamzzah Kattan and Hadi Hleihel - HOWEST Generative AI Systems**

This is a concise technical report draft, not a claim that independent benchmark
annotation, final evaluation or model qualification has been completed. Exact
execution results and artifact identifiers belong in the accompanying prototype
audit. The practical startup and review procedures are in
[LOCAL_INTELLIGENCE_WORKFLOW.md](LOCAL_INTELLIGENCE_WORKFLOW.md).

## Problem, data and scope

Football event statistics describe actions and outcomes but do not by themselves
explain their spatial context. TacticsCopilot combines event-associated player
observations, deterministic measurements, a local language/vision model and
research literature to help inspect historical defensive-transition candidates.
The intended contribution is an inspectable evidence workflow rather than an
unrestricted football chatbot or an automatic causal explanation of failure.

The football source is StatsBomb Open Data, 2022 World Cup, competition 43 and
season 106, pinned at revision
`4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`. Original event and frame records
are joined using match-scoped event UUIDs. StatsBomb 360 observations are
event-associated freeze frames, not continuous tracking. Player flags are
actor-relative, and anonymous observations cannot establish persistent identities.
Only on-pitch observations covered by the original camera polygon enter the
observed-only evidence view. Excluded rows remain auditable and are not treated
as absent football players.

The earlier full audit found 44 semantic candidates, 31 with all three selected
frames and 29 complete non-pilot cases across 15 title-elimination matches.
Strict spatial screening leaves four machine passes, 24 rejects and one review.
These are established prior measurements, not newly approved benchmark labels.
The hypothetical panel-local alternatives and the conditional 22-case research
pathway remain separate from the official provisional protocol. We cannot claim
the proposal's approximately 30 valid reference cases under the unchanged gates.

All football data and visualizations are attributed to StatsBomb. Raw match
records, coordinates and source-bearing images are excluded from Git and external
AI transmission. Research literature is processed locally under the previously
reviewed source-specific rights. No restriction is removed because a local tool
can technically access the material.

## Architecture and technical choices

```mermaid
flowchart LR
    Q[Question and selected case] --> H[Trusted local host]
    H --> A[Bounded local agent]
    A --> T[Seven in-process MCP actions]
    T --> E[Authenticated event and 360 evidence]
    E --> M[Deterministic metrics]
    E --> S[Observed-only storyboard]
    T --> R[Authenticated local literature retrieval]
    M --> V[Typed claim verification]
    R --> D[Local explanation draft]
    S --> D
    V --> U[Browser evidence dossier]
    D --> P[Separate personal-review-required draft]
    P --> U
```

The data interface, selector, spatial screener, EvidenceView, metric functions,
renderer and strict claim kernel retain their audited implementations. Count,
nearest camera-observed defender distance and observed-cohort convex-hull area
come from Python/Shapely. Values keep source-coordinate units or squared units;
they are not automatically metres, whole-team compactness or physical pressure.
Missing/degenerate evidence produces explicit unavailability. Nothing is rotated,
interpolated or repaired to make a story more convincing.

The browser host composes the original five football MCP tools with local
literature search and evidence validation. The original five-tool stdio server
and its schemas remain unchanged. The default product retrieves required source facts deterministically, then
uses an actual model-selected analytical intent and a separate generated
explanation following tool observations. The earlier fully model-selected
action loop remains experimental. A host dependency graph, step budget
and source-bound function-call grammar constrain available operations. The model
can choose a permitted next action or abstain; it cannot execute arbitrary code,
choose private paths or supply replacement trust pins. Tool descriptions are
host-authored operational summaries, not purported private reasoning. Completing
a step with only one permissible non-abstaining action is not proof of broad
tool-selection intelligence.

The local foundation is Qwen3-VL-4B-Instruct at its pinned revision. Earlier
owner-authorized LoRA continuation experiments trained only 3,424,256 existing
adapter parameters while preserving the foundation and vision encoder. These
experiments are an explicitly documented extension to the proposal's original
no-fine-tuning plan; they are not required to explain the system's architecture.
The current direction/source-policy comparison is inference-only, with no new
optimizer updates. Model execution uses a dedicated local process with networking
denied. The application/source host remains separate. No hosted inference API is
used.

RAG uses four authenticated research sources and 87 original chunks. Source
editions, extraction/chunking receipts and actual index bindings are checked.
The supplied cache exposed cross-laptop LF/CRLF and implementation-byte binding
differences. A separate ignored local context preserves the original package and
index, uses exact committed metadata, and derives a newly identified local index
with the unchanged retrieval algorithm. BM25 is used for the prototype: a small,
reproducible lexical corpus does not require an embedding service. This is not
presented as a dense neural vector store. Authenticated passages enter only the
local worker; MCP returns citation metadata. Authenticity does not establish
relevance or semantic entailment.

## Prototype, verification and evaluation

The local web prototype provides supported-match search, genuine candidate
selection, questions, independent panel metrics, source references, warnings,
local storyboard preview and an actual tool trace. Default condition A needs no
model. B/C require explicit research-mode startup because the adapter remains
unqualified for general interface handoff. Source facts and verified numerical
records are separated from untrusted generated prose. Human interpretation is
not silently promoted to verified evidence.

Verification combines the existing regression suite, focused synthetic tests,
real SDK client sessions, HTTP origin/token checks, immutable source/reference
checks, genuine source smokes and separately recorded model assessments. Synthetic
controls have independently specified numerical/token expectations; they are not
real benchmark events or student annotations. The Netherlands-USA pilot retains
indices 636/640/641, all nine historical values and its strict REJECT status.
Successful local rendering does not change benchmark eligibility. Source-bearing
images and raw model descriptions are not inspected in hosted prompts.

The new inference-only matched study compared the same authenticated v6 weights
on 72 source/layout controls per arm. Routing improved from 33/36 to 35/36,
nearest direction from 24/40 to 27/40, defender counts from 33/40 to 35/40 and
complete panels from 14/40 to 15/40. Unknown spread stayed 10/14 and one unsafe
source promotion remained. Four unchanged readiness gates failed. These are
exposed-template engineering controls, not independent human gold or a blind
football benchmark. The model remains unqualified; no new weights were trained.
The earlier autonomous workflow pilot abstained before completing validation.
A subsequent evidence-first product path completed all three conditions on the
same exposed case, including actual local model routing and generation. This
establishes an integrated engineering demonstration, not general autonomous
planning or faithful visual interpretation. The new controller supplies verified
geometry instead of relying on the VLM to estimate it. See
[DIRECTION_SOURCE_POLICY_STUDY.md](DIRECTION_SOURCE_POLICY_STUDY.md) and
[INTELLIGENCE_PROTOTYPE_AUDIT.md](INTELLIGENCE_PROTOTYPE_AUDIT.md) and
[WORKSPACE_REPAIR_AUDIT.md](WORKSPACE_REPAIR_AUDIT.md) for historical failures
and current execution evidence.

Latest website QA retained those historical successes but also recorded two
image-assisted draft failures. Text-only pressure explanations completed; a broad
actions question exposed a routing weakness. All nine historical numeric values
and source references remained intact. The UI now publishes verified facts before
draft completion and preserves explicit failures. These findings do not qualify
the visual model or establish semantic correctness; see
[WEBSITE_USER_QA.md](WEBSITE_USER_QA.md).

Final evaluation is designed as A: deterministic events/geometry; B: the same
facts plus local RAG/text generation; C: the same B inputs plus the genuine
storyboard. The controlled explanation harness authenticates common evidence
once and gives B/C identical text and system instructions, changing only the
attached image. Autonomous tool retrieval is evaluated separately. Latency,
numeric agreement, source binding, retrieval/citation behavior and output status
are recorded without inventing human scores.

Both students must independently inspect and annotate the proposed cases before
seeing model answers. The existing eligibility and mechanism codebook is retained.
Unweighted Cohen's kappa is computed before adjudication; undefined results remain
undefined. A later pair-approved manifest freezes cases, questions, references
and model/prompt/corpus/host fingerprints. Human support, relevance, clarity and
usefulness scores remain blank until actual blinded review. No final labels,
kappa results, Recall@k or A/B/C advantage have been fabricated.

## Course requirements, teamwork and remaining limits

The implementation combines transformer-based generation, multimodal input,
LoRA research, a bounded agent, MCP, RAG and deterministic verification for
different purposes. The working browser connects these components rather than
relying on a single model response. Reproduction commands, exact versions,
artifact hashes, failures and source restrictions are retained. Diffusion is not
needed for this application; the assignment lists techniques as examples, not
as a requirement to implement every technique.

Hamzzah's foundation is data/geometry/MCP engineering; Hadi's foundation is
literature, AI/evidence contracts and evaluation research. The new work composes
their existing contributions. Both students still need to rehearse and defend
the whole pipeline, including retrieval mathematics, transformer/LoRA choices,
agent constraints, claim verification and statistical limitations.

The software prototype and reproducibility work address substantial course
requirements. **Final scientific completion is still pending:** actual independent
labels, agreement/adjudication, an agreed defensible sample size and the scored
A/B/C study. The small strict pool and unresolved visual/model weaknesses must
be disclosed, not hidden by relaxing thresholds or calling synthetic labels
human truth. Whether the visual model adds useful information remains an empirical
question. The final submission must replace pending scientific outcomes only with
results the students actually obtain.
