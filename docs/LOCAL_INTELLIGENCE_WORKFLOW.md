# TacticsCopilot local intelligence prototype

This is a local research prototype for Hamzzah and Hadi. It connects the existing
authenticated football pipeline to a bounded model/action/observation loop and a
browser workspace. It is **not a qualified model release, an approved benchmark,
or a completed scientific A/B/C evaluation**. The original v6 adapter's negative
qualification remains intact. Exact quantities come from Python, never the VLM.

## Start with the working deterministic prototype

Run from the repository on the tested Windows laptop:

```powershell
Set-Location -LiteralPath 'C:\2026-2027\Generative AI\Project\TacticsCopilot'
$env:PYTHONPATH = 'src;tests'
.\.venv\Scripts\python.exe -m tacticscopilot.web --port 8765
```

Open `http://127.0.0.1:8765/` in your own local browser. The application listens
only on IPv4 loopback. Do not change it to a public/LAN address or put it behind
a public tunnel. No CDN, remote font, analytics, external model or image-upload
route is used. MCP remains in-process/stdio, without a public MCP port.

1. The expanded demo catalogue loads 167 pinned-source matches: 52 World Cup
   matches and 115 supplementary La Liga, Bundesliga and Ligue 1 matches. Each
   listed match has at least one sequence with all three event-linked frames and
   at least one recorded key moment. This browsing catalogue is not the benchmark;
   the original World Cup research scope and results remain unchanged. Search
   either team, both teams (for example **Argentina France**) or a stage. **USA**
   is an explicit UI search alias for **United States**; source identities stay unchanged.
2. Click **Try an example: Netherlands-USA** for the authentic 636/640/641 case,
   or choose a match and sequence yourself. Missing-frame sequences are explicitly
   marked and cannot produce invented replacement panels.
3. Enter a question or click **Defenders in view**, **Under pressure?** or
   **What happened?**. The question remains editable during retrieval.
4. Choose **Verified facts - no AI**, **AI explanation + supporting research**, or
   **AI explanation + research + pitch views**. Only configured modes are shown. Text AI is initially selected; image-assisted
   AI remains an explicit research choice. Verified facts are published before
   the draft finishes, and a failed model request is not automatically retried.
5. Click **Analyze sequence**. Live tool progress and elapsed time show what is
   happening. First AI use loads the pinned local weights and takes longer.
6. Read the plain-language AI draft separately from the verified numbers.
   **Start**, **Middle** and **End** switch the selected moment and its numbers.
   **Explore the snapshots** renders large browser images without inference.
   **Play snapshots** steps through the real images at a selectable two-, three- or five-second pace; it
   does not animate player movement or represent match-video speed. Research
   context and exact source details have separate tabs.

Display values are rounded to two decimal places; Source details retain exact
values/units. Distances and areas remain source units/squared units, not metres.
Times say First half, Second half or Extra time in full and now use the original
`minute`/`second` match clock. For example, second-half `47:43` is shown instead
of the period-local `02:43`. Original timestamps remain unchanged for analysis.
Match moments separately lists recorded goals, cards and penalties; ordinary
fouls are not promoted as key moments, and shootouts are separate from match goals.
An event preview is one associated snapshot when available, not a replay. Rounded
published goal minutes are explicitly derived display labels, not video synchronization. Database event indices stay
in Source details, not the sequence selector. See [WEBSITE_USER_QA.md](WEBSITE_USER_QA.md).
The unit help explains the 120-by-80 pitch drawing. Pitch-map distance is not
metres, and visible-group area is not whole-team compactness. The original
research image remains in technical details; readable browser images do not
replace the image authenticated by the claim kernel or sent to the local VLM.
See [READABLE_SNAPSHOT_WORKSPACE.md](READABLE_SNAPSHOT_WORKSPACE.md).

The Netherlands-USA example remains strict REJECT and benchmark NOT_ASSESSED;
its available arithmetic is still valid to inspect. Full-team or tracking claims
are not licensed by that arithmetic.

One local job runs at a time. The server retains the most recent 20 results in
memory and evicts only older completed in-memory results. There is no permanent
20-job lockout, and no saved model, training, source or cache files are deleted.
A stale browser session token is refreshed once; origin restrictions remain.

## Current product path and limits

The browser now uses **run_assisted()**, an evidence-first model-routed workflow:
required source retrieval/geometry checks are host orchestration, then the actual
local model chooses the analytical intent. Genuine MCP literature/validation and
optional storyboard calls precede the local draft. An abstained/invalid model
route keeps available source facts visible and never invents model success.

The genuine case completed A/B/C through this new path, preserving all nine
historical values and the renderer digest. Separate HTTP checks completed a
pressure question and refused an unsupported certainty demand. These are local
engineering checks on one exposed case, not general model qualification.

The earlier autonomous **run()** experiment and its failed receipts remain
unchanged as historical evidence. Its early stopping is not relabeled as a model
improvement. The new application avoids asking the VLM to estimate geometric
numbers; Python supplies them. General visual reasoning and free prose still
require personal review. Original v7 readiness failures remain recorded.

Project evaluation administration is in a collapsed section instead of the main
user flow. Personal labels, final benchmark, kappa and official A/B/C scores are
still pending by owner instruction. See [WORKSPACE_REPAIR_AUDIT.md](WORKSPACE_REPAIR_AUDIT.md).

## Explicit local research model mode

The old verified adapter loader still rejects unqualified artifacts by default.
The new prototype has an explicit research-only mode because the owner requested
model/agent experimentation. This does not turn `diagnostic_only=True` into a
qualified deployment or remove the original readiness block.

```powershell
$env:PYTHONPATH = 'src;tests'
.\.venv\Scripts\python.exe -m tacticscopilot.web --port 8765 `
  --enable-research-model `
  --model-python 'C:\tc114-local\venv\Scripts\python.exe' `
  --foundation 'C:\tc114-local\model' `
  --adapter 'C:\tc114-v6\run\handoff\adapter' `
  --corpus-root '.\.local_corpus\prototype-literature' `
  --private-root 'C:\tc114-v7\interactive-private'
```

Use a free GPU; do not run this worker alongside another local model experiment.
Loading is lazy, on the first B/C request. The foundation and actual v6 adapter
files are checked using the existing trusted manifest, exact packages and
loaded-parameter fingerprint. No weights are downloaded. Hadi needs an authorized
local copy of the pinned foundation and adapter; a Git checkout alone is not the
model. The latest private adapter archive and hashes are documented in
[the v6 handoff](STEP114_AMBIGUITY_ROUTING_REPAIR.md).

Tested model stack: Python 3.13.5, Torch 2.9.1+cu128, Transformers 5.17.0,
PEFT 0.21.2, RTX 4060 Laptop 8 GiB. Application tests use Python 3.14.3 and
`requirements.txt` (including MCP 2.3.0). The prototype adds no dependency.
Neither stack's packages are upgraded by startup. Portability to a different
stack or GPU is unproved. Keep the full checkout, including `tests/`, because
the verified research loader currently depends on those native runtime helpers.

The worker is a dedicated subprocess. Its process-wide network denial cannot
affect the separate source-retrieval/MCP host. Host-to-worker requests use local
JSON lines; source-bearing responses, images and logs remain local and private.
New work directories have unique identities. No historical run is overwritten.

## Earlier experimental autonomous loop (not the default web path)

`integration/workflow.py` implements a bounded ReAct-style loop:

1. Present the question, allowed next actions and previous tool observations to
   the local model. Request a short operational purpose, not private reasoning.
2. Parse one model-proposed action. Reject unknown tools, malformed JSON,
   out-of-scope arguments and calls outside the host's dependency/budget rules.
3. Execute that action through the real MCP SDK and append its actual result.
4. Return the observation to the model for its next action.
5. Require the selected observations, metrics and evidence validation before
   finish. Condition C also requires genuine local rendering.
6. Request a separate review-required explanation only after evidence checks.

The host binds exact match/candidate/event IDs, source authority and numerical
facts. It does not supply an answer key, choose a favorable substitute or repair
a model answer. Early dependency steps sometimes have only one non-abstaining
action: their completion is not evidence of intelligent tool choice. Condition A
uses deterministic orchestration and is explicitly labeled as having no model.

The native planner uses a token trie over **all** currently permitted complete
function-call objects, including abstention. The local model selects the action
through actual token generation. This binds arguments to trusted selected IDs and
ensures structured calls without repairing a decoded answer. It is a capability
constraint, not evidence of unrestricted tool-retrieval intelligence. Operational
summaries are fixed host tool descriptions, explicitly labeled as such; they are
not generated private reasoning. Free-form explanation generation is separate.

The composed in-process MCP server has seven planned actions:

| Action | Actual behavior |
| --- | --- |
| `find_match` | Existing bounded supported-match lookup. |
| `find_transition_events` | Existing semantic discovery; exact candidate authenticated separately by host. |
| `get_360_frame` | Existing observed-only counts/source-warning summary; no coordinate export. |
| `compute_tactical_metrics` | Existing count, nearest-observed distance and observed-cohort hull area. |
| `render_tactical_storyboard` | Existing renderer; MCP returns metadata/digest, never PNG bytes. |
| `search_tactical_literature` | Host-bound question, original authenticated corpus and existing BM25 retrieval; no source prose through MCP. |
| `validate_evidence` | Host-bound original registry/kernel checks plus existing event-scoped source analysis; no semantic entailment certification. |

The original `python -m tacticscopilot.mcp_server` still exposes exactly its five
unchanged tools/schemas. The separate seven-tool composition is internal to the
prototype and does not modify Hadi's prior code or branches.

## What is verified versus review-required

The dossier preserves exact typed numeric-verification results, evidence IDs,
original event UUIDs, period/timestamps, source revision, source issues and prior
screening. Original metric results are reconciled with the authenticated registry;
identical numbers under a wrong actor/event binding are rejected.

Existing event-scoped analysis distinguishes provider pressure flags, observed
proximity, Carry actor endpoints, Pass ball endpoints, action outcomes and
unavailable identity/causal evidence. Its claim references are attached through
the unchanged trusted case adapter. A host veto of an unsupported certainty
request is recorded independently and receives no model-quality credit.

Free-form model text is displayed in a separate **untrusted draft** section.
It is not part of the verified numerical facts. No general natural-language
entailment verifier or personal visual review has been implemented or fabricated.
A numeric match cannot authenticate every assertion in a paragraph. A source
warning is not cleared because a model can still produce fluent prose.

## Authenticated local RAG and portable cache setup

The committed literature manifest is metadata, not a substitute corpus. Hadi's
authorized offline literature package was supplied during this task. All four
original sources and 87 original chunks authenticate. No article was downloaded
or read into a hosted prompt. A real local BM25 lookup returns three authenticated
citations/passages. This is a retrieval smoke, not independent relevance accuracy.

The receipts pin exact committed LF manifest bytes. The Windows working copy has
CRLF bytes, and the transferred index also binds implementation bytes from the
other checkout. We retain the original package/index and use a separate ignored
context with exact Git metadata plus a newly verified derived index. The retrieval
algorithm, source editions, original receipts, chunks and scientific restrictions
remain unchanged. The new index is not presented as Hadi's original index.

Original index: `368a2e60cf147571960562022113021f5d225a9d12f313e0ca54dc7cf450720d`.
Verified local index: `6c509e4ccbd02f0b93ee746ef34e32d4f3d250b10ff7ad8bdef5c346b7432020`.

The prepared context is `.local_corpus/prototype-literature`. For another
authorized copy, prepare a **new** destination; existing destinations are refused:

```powershell
$env:PYTHONPATH = 'src;tests'
.\.venv\Scripts\python.exe -m tacticscopilot.integration.literature_setup `
  --source-package 'C:\2026-2027\Generative AI\Project\TacticsCopilot-Literature-20261029_145618' `
  --destination '.\.local_corpus\another-literature-context'
```

The existing `TrustedLiteratureCorpus` verifies source editions, extraction/chunking
receipts and the explicitly bound local index before every retrieval. Only authenticated original chunks
may provide bounded passages to the **local** worker. Citation metadata crosses
MCP; passages stay in trusted host/local-worker processing. Local BM25 is the
implemented retrieval mode; no dense embedding store is claimed here.

Without the configured context, authentication fails safely as
`UNAVAILABLE_AUTHENTICATED_CORPUS`. Do not replace this cache with generated
summaries, arbitrary articles or a new index while retaining old provenance.
Do not send passages to external AI.
Citation authenticity does not establish scientific relevance or entailment.

## Benchmark: preparation is complete, human decisions are not

The original audited pool remains 44 semantic candidates, 31 complete and 29
complete non-pilot cases. The unchanged strict screen is 4 PASS / 24 REJECT /
1 REVIEW. The hypothetical panel-local result is 17 PASS / 1 REJECT / 11 REVIEW.
The 22-case conditional research pathway has not become an approved benchmark.

Prepare private forms with a **new** directory:

```powershell
$env:PYTHONPATH = 'src;tests'
.\.venv\Scripts\python.exe -m tacticscopilot.integration.benchmark `
  --prepare-authenticated 'C:\tc114-v7\another-authenticated-review'
```

The source-authenticated forms are under `C:\tc114-v7\authenticated-review-v2`.
They bind actual T0/T1/T2 UUIDs, source identities and warnings for all 29 cases.
The live source audit reproduced 87 panels, 261 verified metric values, 1,197
observed rows and 20 exclusions, with strict 4/24/1 unchanged. Thirteen matches
contain these candidates; the earlier 15-match scope includes zero-candidate
matches. No new claim of downloading all 15 is made. Every decision is UNJUDGED.

The earlier `C:\tc114-v7\independent-review` forms are retained historical-only
preparation. They cannot be frozen as an authenticated benchmark. Do not mix forms
from different inventory hashes or overwrite a partially completed review.

Hamzzah and Hadi must personally inspect and label independently, without seeing
each other's forms or model answers. Use the existing Section 8 codebook in
[the protocol](transition_selection_protocol.md): three eligibility categories,
five observed characteristics, six nominal mechanism labels, source references
and a short justification. Reviewed entries must cite selected panel/event UUIDs
in `source_references`. Missing submissions are not `UNCERTAIN` labels. Write
questions independently of the eventual mechanism labels; never leak a reference
label into a prompt merely to force a correct answer.

The module provides validation, unweighted Cohen's kappa, separate adjudication
and a caller-trusted pair-approval freeze. Kappa is computed before discussion;
mechanism agreement is conditional on both students independently calling a case
eligible. N=0 or expected agreement=1 yields undefined, not a fabricated 1.0.
Declarations are trusted operator inputs, not cryptographic identity authentication.

Strict failures cannot be promoted by an annotation form. Under the unchanged
protocol at most four cases are machine-eligible, before human rejection. A final
30-case benchmark cannot be claimed. Any dataset/methodology scope change needs
an explicit, separately documented joint decision before final evaluation.

After both actual forms are complete, calculate agreement **before** discussion:

```powershell
.\.venv\Scripts\python.exe -m tacticscopilot.integration.benchmark `
  --agreement 'C:\tc114-v7\authenticated-review-v2'
```

This command currently refuses the blank forms; that is the expected result.

## A/B/C execution and scoring

`benchmark.run_abc()` requires a hash-bound, pair-approved manifest and frozen
model/prompt/corpus/host fingerprints. It refuses an unfrozen or changed setup.
It authenticates common facts and retrieval once, uses identical questions/text
context/system instructions in B/C, and attaches the real image only in C.
It rotates A/B/C generation order by case and retains failed arms. Every arm's
output stays in the new private output directory. It rechecks loaded model/prompt
identity, host hashes and corpus binding. An unavailable corpus prevents an
official A/B/C run. Shared preparation time and generation time remain separate.

- **A:** events and deterministic geometry; no generative model or retrieval.
- **B:** same numerical evidence, local retrieval and the local text model;
  no image is passed to the model.
- **C:** same evidence/model/retrieval plus the actual selected storyboard.

These are implemented evaluation conditions, not completed benchmark scores.
The controlled harness evaluates explanations with frozen evidence; it is not
autonomous tool-retrieval accuracy. The web agent's action selection is tested
separately, because comparing two independently planned tool traces would not
isolate the image's contribution. No benefit from the VLM is assumed.

The source-safe experiment records status, latency, exact numeric verification,
tool trace and image provenance. Human support/relevance/clarity/usefulness scores
remain null until actual blinded review. Retrieval Recall@k also needs independent
relevance judgments; citation validity is not Recall@k. Do not sum synthetic
engineering tests into the real benchmark sample size or reuse exposed model
assessment questions as blind final evaluation.

Prepare prospective configuration pins without loading the model:

```powershell
.\.venv\Scripts\python.exe -m tacticscopilot.integration.benchmark `
  --write-configuration 'C:\tc114-v7\prospective-evaluation-config.json' `
  --corpus-root '.\.local_corpus\prototype-literature'
```

Only after actual independent labeling, agreement calculation and joint
adjudication, the students supply a separate adjudication JSON containing
`inventory_sha256`, sorted `approved_by`, `methodology=STRICT_V0_1_UNCHANGED`,
and selected `cases` with `candidate_id`, `mechanism` and `question`. Do not
manufacture those approvals or silently promote rejected cases.

```powershell
.\.venv\Scripts\python.exe -m tacticscopilot.integration.benchmark `
  --freeze 'C:\tc114-v7\authenticated-review-v2' `
  --adjudication 'C:\tc114-v7\actual-pair-adjudication.json' `
  --configuration 'C:\tc114-v7\prospective-evaluation-config.json' `
  --output 'C:\tc114-v7\frozen-human-benchmark.json'

.\.venv\Scripts\python.exe tests/run_final_abc.py `
  --manifest 'C:\tc114-v7\frozen-human-benchmark.json' `
  --configuration 'C:\tc114-v7\prospective-evaluation-config.json' `
  --output 'C:\tc114-v7\new-approved-abc-run' `
  --model-python 'C:\tc114-local\venv\Scripts\python.exe' `
  --foundation 'C:\tc114-local\model' `
  --adapter 'C:\tc114-v6\run\handoff\adapter' `
  --corpus-root '.\.local_corpus\prototype-literature'
```

The adjudication and frozen-manifest filenames above are future operator-supplied
inputs, not files claiming that approval already occurred. The runner refuses
absent, unfrozen or changed inputs before loading the model. After an actual run,
`prepare_blind_review()` masks condition labels in private rating forms and leaves
every score null. The separate condition map must be withheld during scoring;
style can still reveal a condition. `summarize_human_ratings()` refuses unreviewed
or missing scores. Neither function acts as an automated football judge.

## Verification and troubleshooting

```powershell
$env:PYTHONPATH = 'src;tests'
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
.\.venv\Scripts\python.exe -m pip check
C:\tc114-local\venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe tests/smoke_intelligence_workflow.py --live `
  --output 'C:\tc114-v7\new-source-smoke' `
  --corpus-root '.\.local_corpus\prototype-literature'
```

Live calls require official StatsBomb source access. No fabricated fallback is
used. Use `--assisted` to test the current product path; omit it only to reproduce
the earlier autonomous experiment. The smoke runner's explicit `--research-model` flag additionally needs
`--model-python`, `--foundation`, and `--adapter`; it performs local A/B/C pilot
operations, not an approved benchmark evaluation. Never start it during another
GPU experiment. Do not rerun a completed private output directory.

For an explicitly separate, one-case B/C **generation diagnostic**, add
`--research-model --matched-draft-pilot` and the three model-path arguments to
the smoke command, using a new output directory. This bypasses the autonomous
planner by design and must never be described as a successful agent or an
official A/B/C evaluation. Both drafts receive the same authenticated text/RAG;
only C receives the authentic image. Output faithfulness still needs human
review. Failed planner runs are retained separately, never replaced by this
probe's results.

Common issues:

- **No matches:** try either team, both teams or the USA search alias. Only the 15 supported title-elimination fixtures are listed.
- **Missing frame:** choose another candidate explicitly; the host never substitutes.
- **Local origin/token error:** reload the browser after restarting the server.
- **B/C disabled:** model research mode was not explicitly enabled.
- **Model package/pin/GPU error:** use the tested environment and a free GPU;
  do not weaken pins or change model identity silently.
- **Invalid model action/step budget:** inspect the private receipt; no automatic
  favorable retry, fabricated trace or successful fallback is recorded.
- **RAG unavailable:** configure the verified context or use the offline relocation
  command; retain old receipts and index rather than weakening their checks.
- **Benchmark not frozen:** complete actual independent review and joint adjudication.

All prior weights, checkpoints, private questions, raw outputs and caches remain.
No cleanup is performed. No PR, merge, public deployment or external image/source
transmission is part of this work. Both students should rehearse the complete
pipeline, verifier limitations and evaluation design together for the defense.

SDK integration follows the official [Python MCP client](https://py.sdk.modelcontextprotocol.io/client/)
and its [in-process transport](https://py.sdk.modelcontextprotocol.io/client/transports/).
The bounded loop follows the action/observation principle of
[ReAct](https://react-lm.github.io/); dependency enforcement and verified arithmetic
are host behavior, not evidence of model reasoning quality.
