# Step 1.12 - Read-only local MCP football tools

**21 October 2026. Local integration only; benchmark eligibility NOT_ASSESSED.**
Baseline: `4b5cf9b92270695fb21deeb22cc5b9a4103c21fb`, `hamzzah/data-mcp`.
The approved three-page proposal was reread (SHA-256
`82a11fdafeb8af9aadbcf00e962d17bd337feab9711ae74ad6106621a18e4923`),
with CONTRIBUTING, the corrected protocol and complete
[Steps 1.9](observed_evidence_view.md), [1.10](panel_local_metrics.md) and
[1.11](storyboard_renderer.md). No prior football code, thresholds, tests,
protocols, pilot exclusions or scientific decisions changed.

## Startup and SDK

```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m tacticscopilot.mcp_server
```

This explicitly starts stdio; stdout is reserved for MCP protocol messages.
Importing the module neither constructs a server nor makes network calls.
`create_server()` is a local factory for SDK Client testing. There is no HTTP
application/port, database service, model, sampling, prompt or image endpoint.
No host installation or external MCP registration is performed.

Official Python SDK **mcp==2.3.0**, installed only in the project .venv, with
mcp-types 2.3.0; tested Python 3.14.3. Current documentation and actual installed
signatures were inspected: [SDK](https://github.com/modelcontextprotocol/python-sdk),
[low-level Server](https://py.sdk.modelcontextprotocol.io/advanced/low-level-server/),
[Client](https://py.sdk.modelcontextprotocol.io/client/),
[tool/error contracts](https://py.sdk.modelcontextprotocol.io/servers/handling-errors/).
The documented low-level constructor callbacks allow exact schemas and uniform
structured tool errors. JSON Schema 2020-12 validation is explicitly applied;
unknown arguments/tool names are rejected before delegation.

New direct pin: `mcp==2.3.0`. Relevant tested SDK dependencies: anyio 4.15.1,
jsonschema 4.26.0, pydantic 2.14.1, pydantic-core 2.50.1. HTTP support packages
installed transitively by the SDK are unused by this stdio server. Existing
statsbombpy 1.22.0, Shapely 2.1.2 and Matplotlib 3.11.2 remain unchanged.
`pip check` passed. No CLI extras or system-wide installation were needed.

## Five exact tool contracts

All returns use `{ok, tool_version, scope, result}` or `{ok:false, tool_version,
scope, error:{code,message}}`. MCP also sets `is_error`; the same JSON is returned
as TextContent and structured_content. Every envelope carries StatsBomb
attribution, the required pinned revision, observed-only limitations, external
AI transfer unauthorized and benchmark eligibility NOT_ASSESSED. A failed
request's scope states the source requirement, not successful source verification.

| Tool | Arguments | Restricted return |
| --- | --- | --- |
| find_match | query="", optional match_id, limit=10, offset=0 | Team-name substring filter and/or exact match ID; source match date, competition/season/stage IDs and names, team IDs/names; pagination. No fuzzy substitution. |
| find_transition_events | match_id, limit=10, offset=0 | Genuine SEMANTIC_CANDIDATE rows after existing deduplication: stable ID, exact T0/T1/T2 UUID/index/period/time, semantic reasons, actual selected-frame availability. Existing summary counts include rejection/review/suppression reasons without exporting the ledger. Spatial status NOT_ASSESSED. |
| get_360_frame | match_id, event_uuid | EvidenceView version/source, observed-player/defender counts, actor row/correspondence, exclusion counts/references/reasons and original issues. No player or polygon coordinates, full flags array, raw record or image. |
| compute_tactical_metrics | match_id, event_uuid | Exact unchanged compute_panel_metrics result: three observed-only quantities, definitions/units/values or unavailable reasons, counts/checks, required row/frame references, source issues and uncertainty. No interpretation or coordinates. |
| render_tactical_storyboard | match_id, candidate_id | Local rendering confirmation, [width,height], SHA-256, renderer version, ordered source/row/exclusion references, metric digests, derived prior strict status/reasons and warnings. No PNG/base64, raw provenance dump, path, image content block or persistent artifact. |

Match IDs must be positive integers <=99,999,999 and present in the verified
64-match competition 43 / season 106 inventory. Query length <=80; limits 1..20;
offsets 0..64 for matches and 0..10,000 for candidates. UUIDs require canonical
lowercase UUID form. Candidate IDs are exact `match:period:T0_UUID` keys from
the existing selector, not arbitrary supplied triplets. Caller-supplied
screening labels are not accepted. Out-of-scope stages remain excluded by the
unchanged selector, although their supported metadata/individual frames can be
queried. No attempt is made to recover a case by selecting different endpoints.

Each JSON envelope is capped at **65,536 UTF-8 bytes**; oversize results fail
with OUTPUT_LIMIT. Text and structured copies repeat that bounded envelope on
the wire. Errors include INVALID_INPUT, UNKNOWN_MATCH, EVENT_NOT_FOUND,
CANDIDATE_NOT_FOUND, FRAME_MISSING, SOURCE_UNAVAILABLE, SOURCE_INTEGRITY,
STORYBOARD_INPUT_UNAVAILABLE and OUTPUT_LIMIT. Source exceptions/values and
tracebacks are not echoed. Malformed transport-level MCP messages remain SDK
protocol errors; structurally valid tool calls receive the stated envelope.

## Delegation, pin verification and export boundary

`FootballTools` orchestrates the unchanged data adapter, UUID join, selector,
EvidenceView, metrics, spatial screener and renderer. It retains full records
internally, never in MCP results. Adapter metadata/events/frames must equal the
official files at revision `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`, adding only
the adapter's match_id on event/frame rows. Mismatch fails closed instead of
silently consuming moving-master data. Only internally constructed official
StatsBomb GET URLs are used; no client-provided URL/path is accepted.

Metadata is lazy and cached once; a locked four-match LRU caches validated
records and discovery. Repeated calls on resident matches reuse discovery;
evicted matches are verified again. An individual request loads at most one
match. The factory replaces statsbombpy's inherited temporary SQLite HTTP-cache
default with a **memory backend**, expiry 600 seconds, before retrieval. The
upstream import may create its original empty temporary cache; this server
writes no source-bearing database. No persistent application store is added.
The explicit factory changes that process's requests-cache configuration, so run
one server per process. Default first use requires official-source connectivity;
the existing adapter's HTTP timeout behaviour is unchanged.

Rendering resolves only a genuine semantic candidate's selected UUIDs and builds
the three views/metrics. Prior context comes from screen_spatial_candidate plus
all semantic/strict reason codes. The hypothetical panel-local policy is
**NOT_APPLIED**; the renderer's corresponding context is NOT_SUPPLIED. A strict
REJECT/REVIEW may be rendered as uncertain evidence without becoming eligible.
PNG bytes remain within Python memory and are discarded after summarisation.
Standalone audited Python EvidenceView/metrics/renderer functions remain
available for separately authorized local integrations.

Local stdio does not authorize an external AI client to forward even numerical
summaries. This milestone uses controlled local SDK clients only. There are no
LLM/VLM calls, data uploads, trajectories, identity inference, tactical causal
labels, benchmark freezing or human labels. [StatsBomb terms](data_feasibility.md)
and unresolved external-image transmission permissions still apply.
Hadi's future search_tactical_literature and validate_evidence integration must
have separately reviewed contracts and implementation; neither is registered or
stubbed here.

## Reproduction and measured verification

```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe -u tests/smoke_mcp.py
```

**414 offline tests passed: 383 unchanged existing + 31 new cases.** Coverage
includes exact registration/schemas, actual SDK Client calls, five workflows
through a real subprocess stdio session, production entry-point startup,
bounded output/pagination/cache reuse, strict inputs, two valid match scopes,
missing data, pinned mismatch, malformed flags, warning/unavailable propagation,
actual algorithm delegation, derived context, deterministic rendering, input
immutability and response exclusion of images/raw records/coordinates/extras.
Requests, application socket connections and binding are blocked. Windows
asyncio's synchronous stdlib private wake-up socketpair construction alone is
allowed; it is not an HTTP service or external network connection.

**Pinned-data smoke PASS:** genuine official source, 201 successful MCP calls
plus one expected FRAME_MISSING error, through an SDK in-process protocol Client.
The full source comparison runs once per loaded match, with repeated panel calls
using the same resident cache. All 15 per-match Step 1.5 counts and both Step 1.4
pilot-match summaries reproduce. Baseline files are checked against Step 1.11,
allowing only the explicit added MCP dependency line. Older outer runners' blanket
requirements guards are not bypassed; this runner uses the unchanged verified
functions and reconciles their exact scientific hashes directly.

| Preserved measurement | Actual result |
| --- | --- |
| Title-elimination scope | 15 matches; 59,869 events; 51,413 frames |
| Semantic pool / complete / complete non-pilot | 44 / 31 / 29; identical candidate identities and pilot exclusions |
| Strict PASS_SCREEN / REJECT / REVIEW | 4 / 24 / 1 |
| Existing hypothetical comparison only | 17 PL_PASS / 1 PL_REJECT / 11 PL_REVIEW; not used by MCP rendering |
| Evidence / metrics | 87 panels; 1,197 observed / 20 excluded rows; 261 unchanged values |
| Original issues | OUTSIDE_CAMERA in 15 panels; OUTSIDE_PITCH in 7; overlapping |
| Local renders | Four sequences, each twice; 2160 x 1200 PNGs decoded in memory |

The strict diagnostic, cohort and metric hashes remain respectively
`89593d77918506cd45174cff0737d5adbb858e3b40292b4591713b1996adde68`,
`467b54c8d2e59e8dda42cff83b763b2496a110cdb8cb4f4d76cf6b56d4b95075`,
`e67bb8264878f0b157501bc894efa7813b6aef231538a592f25e23200d67a222`.
All metric values also agree with independent pinned-raw ray-casting,
Euclidean-distance and monotone-chain/shoelace calculations (relative tolerance
1e-12, absolute 1e-9), not only the same production function.

| Representative sequence | T0/T1/T2 indices | Exact T0 UUID | Preserved evidence |
| --- | --- | --- | --- |
| Strict PASS, Portugal-Switzerland 3869254 | 178/180/183 | 72706484-640c-4978-87bb-04e7d1311326 | PASS_SCREEN; no detected placement issue |
| Hypothetical local PASS, Netherlands-USA 3869117 | 636/640/641 | 86b138d7-361c-410b-ad0d-306fad7bc674 | Strict REJECT; comparability/geometry reasons visible |
| Japan-Croatia 3869219 | 1909/1912/1914 | 78ebbf53-94fa-499e-8459-e330ad6d8be3 | T1 row 15 remains excluded; OUTSIDE_CAMERA visible; no pressure-absence claim |
| Unresolved bounds case, Netherlands-USA 3869117 | 1864/1867/1871 | 029b16e6-47cd-4793-842b-c2790a2a509a | T0 row 9 excluded; OUTSIDE_CAMERA and OUTSIDE_PITCH remain unresolved |

Actual Agg artists, source UUIDs, observed positions, camera vertices, exclusion
absence, captions, metric references and derived screening context are checked
before the image leaves the renderer. Repeated bytes/provenance agree in the
tested environment. Digests differ from Step 1.11 examples because MCP explicitly
leaves hypothetical-policy context unspecified; no source dot or renderer changed.
Source/discovery fingerprints remain unchanged after every match. No real image
was displayed, persisted, transmitted through MCP or committed.

Scope: two small integration modules, focused tests, this smoke runner, this
report and the SDK dependency line. No raw datasets, source-bearing ledgers,
generated images, caches, credentials or weights are included. Source calibration,
six unresolved bounds cases, the conditional 22-case research recommendation,
benchmark methodology and later external-model permissions remain unresolved.
No Step 1.12 implementation blocker was found. Stop for independent review.

![StatsBomb logo](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/img/SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png)
