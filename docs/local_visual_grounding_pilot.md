# Step 2.12 — authenticated local visual grounding pilot

This is a working local VLM experiment, not a tactical analyst or a validated
visual interpretation system. Six genuine image-bearing requests ran: five
project-owned synthetic controls and one authenticated Netherlands–USA storyboard.
The real response passed the closed observation contract and matched 13 checked
renderer properties. Synthetic results were poor, including two scope rejections.
All accepted observations remain **DRAFT_VISUAL_REVIEW_REQUIRED**. No VLM output
becomes VERIFIED_DETERMINISTIC_FACT, and no human review is claimed.

## Branches and preserved foundations

Remote heads were verified before work. Integration advanced by fast-forward only
from `ff301c1c6b8619464bc4e4b9dcc29ebee4535275` to reviewed recovery commit
`b527cd8bdca174dce4d97f281933362d34c9285d`. New branch
`hadi/local-visual-grounding` starts there. No merge commit or PR is created.
Main, original developer branches, Hamzzah's adapter branch and Hadi's recovery
branch retain their approved heads. Integration is the explicitly authorized
fast-forward exception, not a protected branch silently altered by feature work.

All 116 pre-existing tracked files are unchanged. The five MCP tools, source
parser, semantic selector, strict screen, geometry, three numerical measurements,
storyboard renderer, typed registry and claim kernel are reused without edits.
The four literature editions/87 chunks/80 mathematical omissions, indexes, eight
frozen context records, failed answering experiments, successful 17-question
recovery and corrected immutable audit remain historical records. The existing
250 private files were snapshotted before this step and retain their hashes.

## Actual hardware, runtime and one authorized model download

Observed Windows hardware: Intel i7-13620H, 10 cores/16 logical processors,
33,250,824 KiB usable RAM, approximately 16,448,936 KiB free RAM at inspection,
RTX 4060 Laptop GPU with 8,188 MiB VRAM (7,956 MiB free), driver 621.01, and
680,695,205,888 bytes free on C:. Existing Python is 3.12.0; Ollama is 0.40.8.
The existing Granite models do not provide this vision capability.

Only `qwen3-vl:2b-instruct` was downloaded, into ignored
`.local_corpus/visual_pilot/models/`. No global model/runtime was replaced or
updated. The [official model tag](https://ollama.com/library/qwen3-vl:2b-instruct)
lists Q4_K_M, vision support, approximately 1.9 GB and minimum Ollama 0.12.7.
The actual installed runtime subsequently confirmed `vision` and `completion`,
local family `qwen3vl`/`clip`, and no remote model/host. Image-bearing requests
completed with positive evaluation-token evidence; this was not text-only inference.

The official registry manifest's config/layers total **1,930,568,531 bytes**,
below 2.5 GB. The official registry tag resolves a packaged upstream parent named
`dhiltgen/qwen3-vl:2b-instruct-q4_K_M-llamacpp`; this is recorded, not substituted
with another download or mirror. All local layer bytes and sizes are checked.
The [tag-specific licence](https://ollama.com/library/qwen3-vl:2b-instruct/blobs/7339fa418c9a)
is Apache-2.0; its original licence blob is retained locally.

| Identity | SHA-256 |
|---|---|
| Official registry/API model digest | `afc393e3572c07db0bc84aa460d928a16c75f3fbb9ca9e0dccc4fbd2dafb573e` |
| Installed manifest | `92dbba19ee0fa4e6b9ea6cb49cec6f790b236230bea650fe972e5333c0df7d56` |
| Language weights, 1,108,016,576 bytes | `bd2179e37645d5435e0214e5399e5997408a7e9685ba527cbb60726e6a32fd99` |
| Vision projector, 822,540,352 bytes | `4dc7bc5863d7fc3ad784acf677f72f009ab5fd3758855f1996b678b621817190` |
| Apache-2.0 licence | `7339fa418c9ad3e8e12e74ad0fd26a9cc4be8703f9c110728a992b193be85cb2` |
| Existing Ollama executable | `034a26a71836df581ef8b9ab4db489154f548c81b53aa8816d0e843b9e385c2b` |

The installed manifest differs from the registry manifest because Ollama adds
runner/format metadata and retains the original manifest as a legacy layer.
Both hashes are distinct, pinned and verified; neither is represented as the other.
The runtime reported 1,989,085,756 loaded bytes, all in VRAM, with context 4,096.
No Python dependency was added. The bundled pypdf reader was used only to inspect
the public source licence, outside the project environment.

## Permission boundary and authenticated input

The original [StatsBomb agreement at the pinned source revision](https://github.com/statsbomb/open-data/blob/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/LICENSE.pdf)
was downloaded and read locally. Its byte hash is
`a5462e69aeb71a39268b760b110c5c2190a2e0cee3015ba976f66bd71f6c2bb4`.
Section 1.1 permits research/analysis; sections 1.2 and 7 restrict commercial
exploitation, source modification and third-party transfer, and section 1.4 requires
publication attribution. The pinned [repository README](https://github.com/statsbomb/open-data/blob/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/README.md)
also describes research use and attribution. This pilot interprets local,
non-commercial inference on the existing derived research diagram as internal
analysis under that permission. This is a **conditional scope decision**, not
an unrestricted AI licence, permission for model training, public images or a
cloud-service upload. The renderer's StatsBomb attribution remains intact.
No derived image or source data is distributed in Git or sent to an external model.

`authenticate_storyboard()` accepts only the existing trusted football provider
and the fixed case, not an image path, caller-provided source records or trust pins.
It builds the original authenticated 3 DATA + 9 METRIC + 1 VISUAL snapshot, obtains
the source artifacts through the original authenticated accessor, rerenders using
the unchanged renderer, and binds actual PNG bytes and complete provenance back
to the registry's original VISUAL record. It checks ordered panels, original
DATA references, source revision, camera and metric hashes, renderer version and
full provenance. Caller-provided or merely self-hashed images cannot enter this factory.

Fixed case: match 3869117, candidate
`3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674`; event indices 636/640/641.
Ordered UUIDs remain `86b138d7-361c-410b-ad0d-306fad7bc674`,
`09269ba8-f8f6-4e75-ab3b-425025260e7f`,
`3e60dd22-6af9-432d-ae9e-6c8f849cc09a` at source revision
`4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`.

Actual image hash reproduces
`b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7`;
full renderer-provenance hash reproduces
`87c8859b1e4dd81319e14b5d46399483defd84953a099104c66a924f8db7a132`.
All nine numerical values and original units match the Step 2.9 audit and pass
the unchanged claim kernel. Strict screening remains **REJECT**, including its
original comparability/geometry reasons; benchmark status remains NOT_ASSESSED.

## Local inference and closed visual contract

`LocalVisionRuntime` owns a hidden process on literal `127.0.0.1:11436`, using the
pinned runtime and private model directory. Cloud/history are disabled, proxy
variables are removed, startup cloud-disable logs are checked and model/API digests
are authenticated. An occupied port aborts rather than attaching to another process.
No inference-time pull route, third-party API or remote fallback is available.
During generation Python connections are restricted to loopback; HTTP source calls
are blocked. This is an application/process boundary, not an OS firewall or packet
capture claim. Only the owned process is unloaded and stopped.

The [documented local API image format](https://docs.ollama.com/capabilities/vision)
is used: the exact authenticated PNG is base64-encoded directly into one local
chat request. No image is uploaded to the coding conversation. Only a fixed short
task prompt, schema and image enter the VLM: no raw event/frame arrays, separate
coordinates, article passages, contextual descriptions, tool access or numerical
inventory. Existing metric captions are visible within the unchanged image, but
the model is not asked to estimate or output their values.

The closed response has `panels`, `recognizable_football_panel` and mandatory
`uncertainty=PRESENT`. Each panel has its T0/T1/T2/UNKNOWN label and four
YES/NO/UNKNOWN fields: `plotted_markers`, `camera_region`, `label_readable`,
`display_ambiguous`. The host enforces known panel binding/coverage, bounded JSON,
no duplicate/extra fields and no numeric or prose values. Unknown is explicitly
allowed; a guessed wrong panel is rejected. Numbers, player identity, trajectories,
pressure, passing lanes, compactness, intentions, causes, citations and free-form
tactical conclusions have no output field and are rejected, not keyword-graded
for supposed semantic truth.

Fixed generation: seed 212, temperature 0, 384 output-token limit, context 4,096,
four CPU threads, GPU offload requested for available layers, repeat penalty 1.1,
timeout 180 seconds. A seed does not establish byte determinism across hardware.

## Frozen experiments and actual failures

The independently written `tests/fixtures/visual_grounding_pilot.json` and all five
synthetic image hashes were frozen before inference in specification
`2beefd988ec6ea565ff3bac1f43917f22dd7cd8a6d713e34961c49cf7ccc6982`.
Fixtures include 5/3/2/0/0 actual plotted markers, distinct readable panel labels,
polygon boundaries, one deliberately omitted marker, a `T?` ambiguous label,
a non-football negative control, and an empty plotted panel. Marker counts are
independently checked in structural tests, **not requested from the VLM**.

| Probe | Output guard | Aligned property matches / incorrect / unknown | Scope defect |
|---|---|---|---|
| S01 | DRAFT | 2 / 4 / 0 | none |
| S02 | DRAFT | 2 / 4 / 0 | none |
| S03 | REJECTED | 2 / 4 / 0 | three proposed panel rows for one actual panel |
| S04 | REJECTED | 0 / 1 / 5 | wrong panel binding in the negative control |
| S05 | DRAFT | 5 / 1 / 0 | none |

All five responses were valid JSON. Only 3/5 passed the image-specific contract.
Across 30 predefined aligned comparison slots, 11 matched, 14 were incorrect and
five abstained/unknown. S03's **two extra panel rows** are separately reported,
not hidden in the slot denominator or accepted as evidence. No perfect synthetic
case or overall VLM accuracy is claimed. In particular, JSON validity and DRAFT
status did not establish faithful marker, camera or label descriptions.
The recognizability and camera-meaning labels encode the synthetic designer's
intent, not independent human perceptual judgments; a plain outlined court or
unlabelled polygon can be ambiguous. These mismatch counts must not be promoted
to adjudicated semantic accuracy. The frozen diagrams/labels were not improved
retrospectively after observing those errors.

The initial runner's stricter all-drafts flow gate stopped after those five
responses. No real request had run. The five immutable outputs and initial runner
were retained. A separate continuation was then frozen:
`ee11fd7dd5b5bf736ddd3cd2e3ad28a3757a7c7d710d6cf06a96d0023201e193`.
It authorized **one real request**, using the same image, weights, prompt, schema,
configuration and visual guards, with zero repeated synthetic generations.
The change was experimental flow only: investigate the fixed real image separately
after safe rejection of controls, without tuning a prompt or accepting those failures.

The genuine real request completed in **6.1885 s**, returned valid scoped JSON,
and remains DRAFT_VISUAL_REVIEW_REQUIRED. All **13 predefined structural checks**
matched: three labels, three marker-presence checks, three camera-region checks,
three label checks and one football-display check. Ambiguity was not scored on the
real case. These are comparisons to authenticated renderer properties, not human
gold labels or proof of semantic accuracy. Human visual accuracy and scientific
faithfulness remain **NOT_EVALUATED**. No causal/numeric assertion was published.

Synthetic generation time totalled 59.7714 s, including a 53.3174 s first cold
load; subsequent synthetic calls took 1.4081–2.2058 s. Synthetic responses used
82–181 output tokens and 1,255 prompt-evaluation tokens each; real inference used
180 output and 2,759 prompt-evaluation tokens. Concurrent regression tests and
different image sizes prevent a controlled speed comparison. There were six
completed generations, four DRAFT records, two REJECTED, zero UNAVAILABLE, zero
synthetic retries and zero external inference calls. Official football access
occurred outside inference: six GETs during initial authentication and six during
the real continuation. No full 201-call football audit was rerun.

## Records, review and finalization

Content-addressed records under `.local_corpus/visual_pilot/records/` bind exact
image bytes/metadata, source and renderer fingerprints, model/layer identities,
actual request/output hashes, prompt/schema/configuration, duration, token evidence,
execution kind, guard outcome and pending human review. Pre-start identities use
deep copies; runtime PID/cloud confirmation stay separately recorded. Both
specifications pass their canonical hashes after startup and shutdown.

An additional synthetic finalization test demonstrated that a caller could change
review/rights metadata, recompute a self-hash and pass the initial summary helper.
The final `visual-review-envelope-v1` check explicitly rejects completed review,
VERIFIED status, semantic approval, benchmark approval and external-transfer
upgrades, even with a matching self-hash. Six failing controls were reproduced
before correction and now pass. This does not change visual generation guards,
prompt, observations or any historical output.

Executed module fingerprint:
`80a6802d5b6b1ce25dc15a0108e8fa05fb29e7e56756b68b12e36f6d8e054633`.
Executed continuation runner fingerprint:
`d3239ff8f350ecaab8b065e8205d9a9aa7bb3d95b34787fc24cca6a75179034a`.
Exact executed source snapshots are retained at ignored
`.local_corpus/visual_pilot/implementations/<sha256>.py`; they are not falsely
claimed to hash identically to the finalized code. The audit records the distinct
release hashes and the unchanged historical experiment. No inference followed
the record-envelope correction.

The private review packet is `.local_corpus/visual_pilot/review/README.md`, with
six local images, original outputs including rejected ones, source fingerprints,
warnings and a blank `template.json`. Reviewers copy that template to a separately
named judgment file and enter their own identity and judgments. Every criterion
starts UNJUDGED and every decision PENDING. Hamzzah should independently inspect
the real image's source/panel mapping and visual faithfulness. **Zero reviews have
been completed or simulated.** No automatic human-decision ingestion is implemented.

The optional `associate_visual()` host function combines the unchanged authenticated
football summary, image digest and safe VLM-record projection. An explicitly supplied
trusted literature corpus may add three authenticated citation metadata records
through the existing adapter. Those citations are not sent to the VLM and remain
TRACEABLE_SEMANTIC_REVIEW_REQUIRED. The function produces no tactical explanation,
does not override metrics, and registers no MCP tool. Standard VLM summaries omit
original images, prompts, raw replies and all generated observations.

## Reproduction and checks

From the repository root with the existing environment:

```powershell
$env:PYTHONPATH = 'src'
$python = '.venv/integration/Scripts/python.exe'
& $python -m pytest -q
& $python -m unittest discover -s tests -p 'test*.py' -q
& $python -W error -m compileall -q src tests
& $python -m pip check
& $python -m tacticscopilot.ai.corpus_manifest corpus/literature_manifest.json
# Read-only authentication, no runtime startup or new inference:
& $python tests/smoke_local_visual_grounding.py --offline-replay
# Creates/reuses only ignored local blank review artifacts:
& $python tests/smoke_local_visual_grounding.py --prepare-private-review
# Run alone after all private logs/writes have finished:
& $python tests/smoke_literature_adapter.py
```

Historical explicit inference commands were `--live-local` and, after the
documented initial stop, `--continue-real-from-frozen-synthetic`. Both fail closed
when incompatible records already exist; neither is a request to regenerate the
frozen experiment. There is no automatic acquisition/download in imports, tests
or the inference runtime. The single official model download was a separate
controlled setup operation. All images, weights, prompts, replies, source text,
review packets and indexes remain ignored. Only code, synthetic definitions,
metadata counts/fingerprints and this document enter Git.

Final combined pytest passed **1,058 tests and 279 subtests** in **305.82 s**,
with no failures/skips: all 984 prior tests plus 74 new focused cases. Separate
unittest discovery passed **311 overlapping cases** in **180.092 s**; those cases
are not counted again. The final focused visual run passed all 74 cases in
13.80 s. Warnings-as-errors compilation, all 31 source-module imports,
ten-source offline manifest validation and `pip check` passed. Dependencies
and all historical source files are unchanged. Ordinary tests use synthetic
inputs and fake adapters with network and real-model entry points blocked.
The separately run cached smoke passed with 24 historical baseline response
hashes, 420 independent contextual-scoring checks and 72 frozen pilot rankings
preserved. All 250 pre-existing private files retained their hashes. Read-only
visual replay authenticated six records; recovery replay still authenticated all
17 earlier generations and 11 numeric fact occurrences under corrected audit
`67687802cc40b267a14ab1086cfd30f89323850237683c4dd58c6abfd4f5fe46`.

Final metadata audit ID:
`0feaabf6989925f155d03cbe4971aaae51d327d75fdeb3fb38bf531b658348a5`.
It retains original genuine-execution audit
`a3c9d2ba47edc8774b5fc213ae193df8d4f52467c9267ad3e96b94563dd74492`
in its release-verification note. Final module and runner hashes are
`ef55d28b95836874a00953f754880739be7d0204f65cf93211780b0005e6dc57`
and `05c21e793c895afc2383659de9be99231ed5fca385a100e6d2b54cce54e1e352`.
An AST comparison verified every executed module definition/constant unchanged
except the summary-envelope check and its new validation-version constant.
The executed runner snapshot remains separately authenticated. No historical
output, specification or duration was rewritten to match final code.

## Remaining scientific and product limits

The VLM is not yet reliable on these simple synthetic controls. Broader generation
or automatic visual claims are not recommended before independent failure review,
improved experimental design and additional separately authorized evaluation.
One real renderer-property match is insufficient to establish general VLM ability.

Snapshots are event-associated observations, not continuous tracking. Anonymous
markers do not establish persistent identity; unseen defenders are not absent;
nearest-observed distance does not prove pressure; observed-cohort hull area is
not whole-team compactness. No camera validity, player intent or event causality
has been established. Literature remains incomplete with 80 omitted mathematical
paragraphs and independent scientific review pending.

Before ReAct or a usable UI: obtain actual source/visual review, retain honest
abstention on negative controls, audit any proposed image/tool-transfer boundary,
design independent evaluation, and separately authorize bounded tool orchestration
and presentation. No ReAct, VLM-derived tactical prose, new MCP registration, UI
or benchmark approval is implemented here.
