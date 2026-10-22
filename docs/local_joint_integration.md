# Step 2.9: local football and literature evidence slice

22 October 2026. This is a local evidence-oriented integration prototype.
It produces scoped observations, existing numerical measurements, a local render
digest and authenticated literature citations. It produces no tactical answer.

## Branches, ancestry and preservation

Verified approved remote heads before work:

- Hadi: `250a76f67da148049a3a95528393ce4107ad5a25`.
- Hamzzah: `11eae960274c2e208d9fce8b9ba07a7478a7147c`.
- Common ancestor/main: `5032c6edcce870e93366722420b07fb29e8ad013`.

`integration/football-ai-v1` starts from Hadi. Controlled `--no-ff --no-commit`
merge inspection found 40 additions and one README modification, no deletions
or conflicts. Every incoming staged blob matched Hamzzah exactly; the other
54 Hadi files were unchanged. All 725 collected existing tests passed before
finalizing the merge. Merge commit
`b05f4de31d6d3d5416bbca357c359a76153b24ab` has exactly the two approved heads as
parents. New integration code is a separate subsequent commit. Neither approved
personal branch nor main is modified, and no PR is created.

CONTRIBUTING, both final subsystem documents and the existing data, metrics,
storyboard, MCP and authenticated literature contracts were reviewed. All incoming
files were inventoried and checked against their approved Git blobs. Existing
scientific algorithms, test fixtures, data revisions, audits, literature records,
indexes, pilot outputs and review templates retain their original contents.

## One compatible runtime

The available project interpreter is Python **3.12.0**; Python 3.14.3 and
Hamzzah's original environment are absent on this machine. The exact dependency
pins resolve and run under Python 3.12 using Windows wheels. A new isolated venv
is nested under the already ignored `.venv/integration/`, preserving Hadi's
original `.venv` packages. No global installation, Python upgrade or dependency
pin change was needed. `requirements.txt` remains byte-identical to Hamzzah's.

| Package | Actual tested version |
| --- | --- |
| mcp / mcp-types | 2.3.0 / 2.3.0 |
| statsbombpy / Shapely / Matplotlib | 1.22.0 / 2.1.2 / 3.11.2 |
| pytest / NumPy | 9.1.1 / 2.5.4 |
| requests / requests-cache | 2.34.2 / 1.3.3 |
| anyio / pydantic / jsonschema | 4.15.1 / 2.14.1 / 4.26.0 |
| httpx2 | 2.16.0 |

AI modules remain standard-library-only. All AI and eight football runtime
modules imported successfully together. The unchanged official SDK low-level
Server and Client tests exercise exactly five registrations, schema validation,
in-process calls, subprocess stdio workflows and the production entry point.
No AI service, model, hosted API, extra MCP registration or HTTP server is started.

## Host interface and safe envelope

`src/tacticscopilot/integration/local_case.py` exposes
`create_local_host(repository_root)` and `LocalCaseHost.run(match_id,
candidate_id, literature_query, mode="BM25", top_k=3,
scope="LOCAL_EVIDENCE_ONLY")`. Host dependencies are the existing FootballTools
and TrustedLiteratureCorpus, not caller-supplied source records or trust pins.
No package initialization or shared dependency changes are necessary.

The factory explicitly uses an in-memory HTTP cache. The unchanged statsbombpy
import can create its upstream empty temporary SQLite cache; source retrieval
in this workflow uses the memory backend, not a persisted source-bearing cache.
Run one configured host per process. Cached football entries remain subject to
the original four-match LRU. The host does not access private football cache
records or PNG bytes, recompute geometry, rediscover transitions itself or build
a literature index.

The workflow verifies the exact match, follows candidate pagination, and resolves
the explicitly supplied discovered candidate. It keeps its original T0/T1/T2
UUIDs, indices, periods, timestamps and frame availability. It delegates three
frame calls, three metric calls and rendering to the existing orchestration.
Shared source fields and actor-team identity must agree; view sources legitimately
have event_type_id while metric sources have a frame_reference. They are not
misrepresented as identical schemas. Chronology, distinct UUIDs, versions, scope,
metric definitions/units/statuses and the renderer's exact full-metric digests
are checked without changing upstream calculations.

Independent literature search delegates to the Step 2.8 adapter. Every returned
original chunk is reauthenticated, citation metadata/references are checked, and
the existing literature claim validator is called with a fixed traceability
request. This is not generated scientific prose. An authentic citation returns
TRACEABLE_SEMANTIC_REVIEW_REQUIRED; relevance and entailment are not established.

Version `local-joint-evidence-v1` returns compact JSON-compatible fields:

- `football_source`: pinned revision, source-check method, match/candidate,
  exact source references, observed counts, availability, three literal metrics,
  original units, unavailable reasons and uncertainty.
- `storyboard`: renderer version, genuine ordered source references and supplied
  metric-envelope digests, image digest/dimensions, strict screening result,
  original warnings and local-render/no-image-export flags.
- `literature`: existing index/corpus binding, authenticated original evidence,
  citations/locators/rights and traceability-only verdicts.
- Explicit unavailable information, scientific limits, null interpretation,
  NOT_ASSESSED benchmark and NOT_AUTHORIZED external-AI transmission.

The output is always AVAILABLE_WITH_LIMITATIONS on successful composition.
Missing/corrupt components return UNAVAILABLE with a fixed code/stage and no
partial evidence envelope. It is never labeled fully scientifically verified.
Initial factory setup can instead raise the existing content-free AdapterError
when the corpus/index is absent; it fails before any football retrieval.
Top-k is 1..5, query length <=2000, and serialized output <=128 KiB. Only explicit
baseline lexical modes are supported. The literature query is independent of
football observations; no question rewriting or tactical conclusion is generated.

No raw event/frame tables, player coordinates, camera arrays, PNG/base64 bytes,
research passages, derived contexts, prompts, system paths or exception messages
are exported. Structured source references are not raw football datasets.

## Strict football authentication gap

FootballTools compares its retrieved metadata/events/frames with the original
StatsBomb pin `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`. The combined response
reports that producer's source-identity check, not independent camera calibration.
The supplied storyboard metric digest is checked against the full returned metric
envelope using the producer's serialization. It is not a raw-data/view digest.
The image digest remains producer-reported because PNG bytes/full rendering
provenance are deliberately not exported by the tool.

No strict DATA/METRIC/VISUAL EvidenceRegistry is constructed. Missing authenticated
raw event/frame digests, full view/camera provenance and original PNG/renderer
artifacts are listed explicitly. `football_claim_verdict` is null, and
`football_registry_status` is NOT_CONSTRUCTED_MISSING_AUTHENTICATED_ARTIFACTS.
Summary counts, row references or self-computed placeholder hashes cannot fill
these gaps. A separately approved trusted artifact adapter is required later.

## Real smoke and historical reconciliation

The selection rule was fixed before metrics/render results: use the explicit
non-pilot match **3869117**, and select its earliest frame-complete semantic
candidate by `(period, T0 index, candidate_id)`. No strict-pass filter or successful
model output influenced selection. The immutable local selection receipt is
`.local_corpus/joint_integration/selection_v1.json`.

Actual Netherlands–USA source records: **3,582 events / 3,174 frames**. Selected
candidate `3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674` retains:

| Panel | Index | Event UUID |
| --- | ---: | --- |
| T0 | 636 | `86b138d7-361c-410b-ad0d-306fad7bc674` |
| T1 | 640 | `09269ba8-f8f6-4e75-ab3b-425025260e7f` |
| T2 | 641 | `3e60dd22-6af9-432d-ae9e-6c8f849cc09a` |

All three frames and nine metric values were available. Observed defending counts
are **7 / 6 / 6**; distances and hull areas retain their exact original values and
units in the metadata-only audit. Three authenticated original literature citations
were returned for the separately specified query "defensive transitions".
The strict screen remains **REJECT**, with REJECT_COMPARABILITY and REJECT_GEOMETRY.
It is a functioning local evidence sequence, not an accepted benchmark case.
The storyboard is 2160×1200 with renderer `0.1-storyboard.1`; PNG bytes were neither
saved nor exported. Its digest is recorded in the audit. Repeated full envelopes,
render digests and input source fingerprints agreed in the tested environment.

The real smoke permits only official StatsBomb HTTPS GETs at the cached-session
and actual HTTP transport boundaries; no authorization header/body, external host,
article acquisition or inference is permitted. The first verification hook missed
replacement cached-session methods; a corrected transport-level check reran the
same frozen case. Both local audit versions remain preserved. No scientific
selection, value, warning or result was changed to address that instrumentation.
The corrected run observed **8 cached-session requests / 6 actual transport
GETs**, all for the official StatsBomb repository. The complete first envelope
took **8.875 seconds** including literature reauthentication; timings are not a
performance guarantee. PNG SHA-256 is
`b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7`.

The unchanged approved 15-match inventory reconciles **59,869 events / 51,413
frames / 44 semantic / 31 complete**. The historical 29 non-pilot cases, strict
4 PASS / 24 REJECT / 1 REVIEW and unresolved anomalies remain documented original
results. Those are not new 15-match measurements: only one match was retrieved
for this slice, and the full 201-call smoke was not rerun.

The four JATS editions/87 chunks/80 omissions pass the real corpus gate. Original
and structural indexes load with unchanged IDs. Eighteen Step 2.8 search response
fingerprints reproduce in the joint environment. All eight frozen real LLM records
and both pilot-index identities validate; two guard passes/six rejections remain.
Review templates remain pending/UNJUDGED; zero human reviews are invented. All
137 pre-existing local artifact files retain their exact hashes. No article
download, model inference, source-data persistence or image transfer occurs.

## Tests and reproduction

Before merge finalization: `pytest -q` actually executed **725 tests**, with
**279 passing subtests**, in 224.92 seconds. Combined discovery was also explicitly
checked. These are executed counts, not a sum asserted from previous reports.
The focused integration suite then passed **33 new cases** using invented source
adapters and invented JATS prose. Known expectations include four observed
defenders, a 300-square-unit rectangle hull, and true zero versus unavailable
distance. No authentic football observations or article passages are fixtures.

Final combined `pytest -q`: **758 tests passed, 279 subtests passed**, in
354.30 seconds, zero failures/skips. The 33 additions are included in that actual
discovery. No duplicate collection was found. The separate unittest discovery
passed **311 tests** in 237.661 seconds; these are the same AI test methods already
included by pytest, not 311 additional unique tests. All original 414 football
cases, including 31 MCP cases, and all 311 AI cases execute in the combined run.
Compilation with warnings-as-errors, `pip check`, all-module imports and the
ten-source manifest validator passed in the joint environment.

Negative coverage includes unknown match/candidate/event, missing frame,
unavailable metrics, inconsistent versions/revisions, changed candidate/panel
bindings, units/digests, invalid queries/arguments/scopes, missing/corrupt corpus
or index, fabricated citation and provider failures. Failure never substitutes
another source. Output tests exclude raw coordinates, article/context text,
image bytes and sensitive exception strings. All offline application networking
and model entry points are blocked; existing SDK tests permit only the standard
Windows private asyncio wake-up socketpair construction.

From the repository root:

```powershell
# Create only if absent; preserves the existing Hadi environment.
if (-not (Test-Path -LiteralPath '.venv/integration/Scripts/python.exe')) {
    .\.venv\Scripts\python.exe -m venv .venv/integration
}
$jointPython = '.\.venv\integration\Scripts\python.exe'
& $jointPython -m pip install -r requirements.txt
$env:PYTHONPATH='src'
& $jointPython -m pytest -q
& $jointPython -m unittest discover -s tests -p 'test*.py' -q
& $jointPython -W error -m compileall -q src tests
& $jointPython -m pip check
& $jointPython -m tacticscopilot.ai.corpus_manifest corpus/literature_manifest.json
# Explicitly authorized football-source GETs; articles are cache-only:
& $jointPython tests/smoke_local_joint_integration.py --live
```

Local host use without a new service:

```python
from tacticscopilot.integration.local_case import create_local_host
host = create_local_host('.')
case = host.run(3869117,
    '3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674',
    'defensive transitions', top_k=3)
# Inspect metadata locally. Do not automatically forward case to hosted AI.
```

Source-bearing corpus/index/model/review material remains ignored. Only the new
host module, synthetic tests, constrained smoke runner, this document and the
metadata-only `corpus/local_joint_integration_audit.json` are added after merge.

## Remaining work requires separate approval

This composition does not prove natural-language relevance/entailment, give
unreviewed contexts scientific approval, identify anonymous players across
frames, establish unseen-player absence, whole-team compactness, pressure absence
or event causality. Real relevance accuracy and context faithfulness remain
NOT_EVALUATED. The original eight-record experiment and unresolved benchmark
remain unchanged. No new labels or thresholds were adopted.

All literature remains REVIEW_REQUIRED with CONDITIONAL local processing and
NOT_AUTHORIZED external-AI transmission. StatsBomb attribution/transfer limits
remain binding even for numeric summaries and local image digests. Local stdio
or source-safe inspection does not grant hosted-model permission.

Before later MCP registration or local answering: approve authentic football
artifact adapters and host trust configuration; define bounded transport/claim
schemas and failure behavior; collect genuine relevance/support judgments;
resolve independent scientific review and omission bias; and separately review
any model recipient and transmitted evidence. No new server/tool registration,
LLM answering, VLM, ReAct, UI, source adjudication or final benchmark is delivered.
Stop after Step 2.9 for independent review.
