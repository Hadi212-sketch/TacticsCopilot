# Hamzzah final data/MCP handoff - Step 1.13

**Owner: Hamzzah Kattan. Recipient: Hadi Hleihel. Verified 21 October 2026.**
Repository: `Hadi212-sketch/TacticsCopilot`, branch `hamzzah/data-mcp`.
Reviewed implementation baseline: `b11e7472dd502a1d4e105ad510e6024619a179c8`.
This final planned Hamzzah step adds documentation only. The local data/tools
are ready for independent handoff review; the complete AI application and final
benchmark are not claimed complete. No integration or new development phase is
performed or implied here.

## 1. What Hadi receives

| Delivered module | Responsibility | Detailed contract |
| --- | --- | --- |
| [data](../src/tacticscopilot/data/__init__.py) | Supported World Cup metadata, nested events/360 frames and validated match-scoped UUID joins. Missing frames remain missing. | [Step 1.2](data_interface.md) |
| [selection.py](../src/tacticscopilot/selection.py) | Deterministic provisional semantic discovery, chronology, deduplication and rejection/review ledger. No benchmark acceptance. | [Step 1.4](semantic_discovery.md) |
| [spatial.py](../src/tacticscopilot/spatial.py) | Original strict structural, actor, visibility and comparability screening. | [Step 1.6](spatial_screening.md) |
| [evidence_view.py](../src/tacticscopilot/evidence_view.py) | Immutable single-panel observations: on pitch AND inside/on the original camera polygon; exclusion references and source warnings retained. | [Step 1.9](observed_evidence_view.md) |
| [metrics.py](../src/tacticscopilot/metrics.py) | Observed defending-outfield count, nearest observed defender distance and observed defending-cohort hull area, with unavailable reasons. | [Step 1.10](panel_local_metrics.md) |
| [storyboard.py](../src/tacticscopilot/storyboard.py) | Exact T0/T1/T2 EvidenceViews and matching metrics rendered locally to in-memory PNG plus provenance. | [Step 1.11](storyboard_renderer.md) |
| [mcp_tools.py](../src/tacticscopilot/mcp_tools.py), [mcp_server.py](../src/tacticscopilot/mcp_server.py) | Read-only orchestration and exactly five bounded stdio tools; existing football functions are reused unchanged. | [Step 1.12](local_mcp_tools.md) |

The [corrected v0.1 protocol](transition_selection_protocol.md) remains the
provisional scientific reference. The [panel-local sensitivity analysis](spatial_methodology_review.md)
and [source-anomaly review](spatial_anomaly_review.md) are research, not replacement
benchmark rules. The proposal's illustrative second-goal explanation is not a
verified causal finding. The supplied three-page proposal was reread in full;
its unchanged SHA-256 is
`82a11fdafeb8af9aadbcf00e962d17bd337feab9711ae74ad6106621a18e4923`.

## 2. Setup and local execution

Use the repository root, **not its parent Project folder**. Commands below are
PowerShell. On another machine substitute that machine's checkout location.

```powershell
Set-Location -LiteralPath 'C:\2026-2027\Generative AI\Project\TacticsCopilot'
py -3.14 --version
# Only on a new checkout without .venv; tested Python is 3.14.3:
if (-not (Test-Path -LiteralPath '.venv')) {
    py -3.14 -m venv .venv
}
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m tacticscopilot.mcp_server
```

Keep an existing verified .venv; no dependency installation was needed for this
handoff. Calling the explicit venv executable avoids activation-policy problems.
The final command waits for an MCP client over stdin/stdout; a quiet terminal is
normal. It is not a web address. Stop a manually started session with Ctrl+C.
A subprocess client starts its own server, so it needs no separately running one.
Do not type ad-hoc messages into the protocol stream or add stdout debug prints.

| Tested component | Version |
| --- | --- |
| Python | 3.14.3 |
| Direct dependencies, unchanged [requirements.txt](../requirements.txt) | statsbombpy 1.22.0; Shapely 2.1.2; Matplotlib 3.11.2; pytest 9.1.1; official mcp SDK 2.3.0 |
| Relevant installed dependencies | mcp-types 2.3.0; anyio 4.15.1; jsonschema 4.26.0; pydantic 2.14.1; NumPy 2.5.4; requests 2.34.2; requests-cache 1.3.3 |

Direct dependencies are pinned; transitive versions above record this tested
environment, not a complete lockfile. A fresh installation resolving different
transitive versions must pass the same checks before use. No global package
upgrade, API credential, model key or external host registration is required.

The first data call needs access to official StatsBomb Open Data. Metadata is
cached; four recently loaded matches retain validated records and discovery.
The server uses an in-memory HTTP cache and exposes no HTTP port or persistent
application database. See Step 1.12 for the upstream empty temporary-cache import
side effect and unchanged adapter timeout behaviour. Run one server per process.

## 3. Actual MCP request and response contracts

The current server uses the SDK's **low-level Server**, not a decorator-based
MCPServer instance. Installed SDK 2.3.0 constructors and Client methods were
checked again during this handoff. [Step 1.12](local_mcp_tools.md) records the
official SDK references and full limits. All extra arguments are rejected.

Every success has `ok=true`, `tool_version`, `scope`, and `result`. The scope
contains source attribution, required dataset revision, limitations,
`external_AI_transfer_authorized=false` and `benchmark_eligibility=NOT_ASSESSED`.
Errors have `ok=false` and `error={code,message}` instead of result. On the SDK
CallToolResult, check **both** `is_error` and `structured_content["ok"]`.
TextContent repeats the structured JSON; do not treat the two copies as separate
evidence. Source exception text and raw source records are not returned.

| Tool and actual arguments | Successful result fields | Common errors and limits |
| --- | --- | --- |
| `find_match`: `query=""`, optional `match_id`, `limit=10`, `offset=0` | `matches`, `total`, `offset`, `next_offset`. Each match has exact match ID/date, competition/season/stage references and home/away team IDs/names. | INVALID_INPUT, UNKNOWN_MATCH, SOURCE_UNAVAILABLE, SOURCE_INTEGRITY. Case-insensitive team-name substring search, no fuzzy replacement. Omit match_id for no exact-ID filter; explicit null is not in the MCP schema. A query with no hits is an empty success. |
| `find_transition_events(match_id, limit=10, offset=0)` | `candidates`, pagination, `match_id`, `selector_version`, `discovery_summary`. Each candidate has `candidate_id`, `semantic_status`, `reasons`, T0/T1/T2 `panels`, selected-frame availability and NOT_ASSESSED spatial/benchmark fields. | INVALID_INPUT, UNKNOWN_MATCH, SOURCE_UNAVAILABLE, SOURCE_INTEGRITY. Lists only actual SEMANTIC_CANDIDATE rows; summary retains aggregate rejected/review/suppressed counts. A group/third-place match cannot become an eligible transition through this tool. Frame existence is not adequate visibility. |
| `get_360_frame(match_id, event_uuid)` | `source`, `view_version`, observed-player/defender counts, actor row/correspondence, exclusion counts/references/reasons, `source_issues`, `source_review_required`, `coordinates_exported=false`. | EVENT_NOT_FOUND, FRAME_MISSING, SOURCE_INTEGRITY, plus input/match/access errors. This is a minimal observation summary despite its name: no raw frame, player coordinates or camera polygon is exported. |
| `compute_tactical_metrics(match_id, event_uuid)` | Exact existing `metric_version`, `evidence_view_version`, `source`, `metrics`, issue codes/instances, `uncertainty`, `limitations`, null `interpretation` and NOT_ASSESSED benchmark field. | Same source/lookup errors as get_360_frame. Individual metric records can be UNAVAILABLE with null value and reasons even when the tool itself succeeds. Preserve their definitions, units, checks and required source rows. |
| `render_tactical_storyboard(match_id, candidate_id)` | `rendered_locally=true`, `image_exported=false`, `image_dimensions=[2160,1200]`, `png_sha256`, renderer version, `ordered_panels`, derived `prior_strict_screen`, `hypothetical_panel_local_policy=NOT_APPLIED`, `warnings`. | CANDIDATE_NOT_FOUND, FRAME_MISSING, STORYBOARD_INPUT_UNAVAILABLE, plus input/match/source errors. Candidate ID must come from discovery. No arbitrary triplet or caller-supplied eligibility label is accepted. No PNG bytes, base64, image block or file path is returned. |

Both lists allow 1..20 rows per page. Follow `next_offset` until null, rather than
assuming the first page is complete. Match offsets are 0..64; candidate offsets
0..10,000; query length <=80. Match IDs are positive integers <=99,999,999 and
must be supported. UUIDs are canonical lowercase 36-character strings scoped to
the given match. Candidate IDs are exact `match_id:period:T0_UUID` source keys.
An envelope exceeding 65,536 UTF-8 bytes fails with OUTPUT_LIMIT. No source,
event, frame or candidate substitution occurs after an error.

Only three metric names exist: `observed_defending_outfield_count` (observed_rows),
`nearest_observed_defender_distance` (StatsBomb_coordinate_units), and
`observed_defending_cohort_hull_area` (StatsBomb_coordinate_units_squared).
Use the full [definitions and input-quality rules](panel_local_metrics.md).
Do not rename these as team compactness, nearest defender anywhere, or pressure.

## 4. First local SDK client and future agent boundary

From the same repository root with PYTHONPATH set, this Python example launches
the production stdio entry point and lists its five tools without downloading
match data. It was executed successfully during Step 1.13. Run it using the
venv Python interpreter; no LLM or host application is involved.

```python
import anyio
from pathlib import Path
from mcp import Client, StdioServerParameters

root = Path.cwd().resolve()
params = StdioServerParameters(
    command=str(root / '.venv' / 'Scripts' / 'python.exe'),
    args=['-m', 'tacticscopilot.mcp_server'],
    cwd=str(root),
    env={'PYTHONPATH': str(root / 'src')},
)

async def main():
    async with Client(params, read_timeout_seconds=300) as client:
        listed = await client.list_tools()
        print([tool.name for tool in listed.tools])

anyio.run(main)
```

For an authorized local data call inside that async context, the verified SDK
syntax is `response = await client.call_tool("find_transition_events", {"match_id": 3869254})`.
Read `response.structured_content`, check error/ok first, then use returned IDs:
find_match -> find_transition_events -> get_360_frame/compute_tactical_metrics
for each exact selected UUID -> render_tactical_storyboard for that candidate ID.
Keep match, UUID, period/index/time, source issue and metric-version references
with every result. Do not rebuild football calculations in an agent adapter.

**Hadi's future work, not implemented here:** sports-science RAG and
search_tactical_literature; ReAct tool routing; validate_evidence; VLM prompts
and structured interpretation; the matched A/B/C evaluation harness. The two
Hadi-owned tools have no implemented schema or placeholder in this server.
After separate contract review, an agent host can connect to this five-tool
server and a separate Hadi-owned server, routing each advertised tool to its
owner. That leaves this verified server unchanged. A future combined server
would instead need explicit changes to the low-level tool listing, dispatcher,
schemas and integration tests; create_server() has no `.tool()` registration API.
Neither integration option has been performed or selected here.

Hadi must define literature provenance/reuse rights and evidence-verifier
contracts separately. The verifier should retain DATA/METRIC/VISUAL/LITERATURE
references, uncertainty and unavailable evidence, not convert a machine screen
into a human judgment. Its outputs will need their own verification. Joint
benchmark annotation/evaluation/reporting remains both students' responsibility.

## 5. Visual/export boundary before any external model

The Python renderer returns `StoryboardResult.png` **locally in memory**; MCP
deliberately returns only its digest/dimensions and restricted provenance. The
digest is not an image or permission to retrieve one. Do not reconstruct images
from private caches or export player coordinates to bypass this contract.
The same restriction applies to automatic forwarding of numerical tool summaries:
local stdio and read-only annotations do not authorize an external AI recipient.

Before an external VLM/agent path is implemented, both students must review the
applicable StatsBomb agreement, third-party transfer/redistribution conditions,
attribution/logo requirements and any required provider clarification/permission.
They must also document the intended recipient, actual transmitted evidence,
retention/logging, and a revised explicit export contract with tests. Review any
public storyboard distribution separately. See [Step 1.1 licensing findings](data_feasibility.md)
and [Step 1.11 boundaries](storyboard_renderer.md); no new legal interpretation or
permission is claimed by this handoff. Until then keep model/image transmission
disabled. No tool contract or export restriction changed in Step 1.13.

## 6. Scientific limits and six unresolved cases

An observed row is on the reference pitch AND covered by the original camera
polygon. An excluded or unseen player is not absent from the football field.
Anonymous row indices identify source rows in one frame, not players over time.
Teammate/opponent flags are relative to the event actor's team, not automatically
possession_team. Coordinates remain the 120 x 80 StatsBomb system, not metres;
source orientations are not silently corrected. The renderer displays y=0 at
the top and y=80 at the bottom without altering coordinates.

Panel-local counts, distances and hull area describe the retained observations.
They do not establish whole-team shape, pressure absence, open lanes, trajectories,
cross-panel cohort equivalence or defensive failure/causality. A missing frame
is not an empty cohort; UNAVAILABLE is not zero. Three frames remain three
observations of **one** sequence, not three independent benchmark examples.

The original strict policy remains **4 PASS_SCREEN / 24 REJECT / 1 REVIEW**.
The separate hypothetical panel-local comparison remains **17 / 1 / 11**.
Step 1.8's five potentially usable recommendations imply a conditional **22**,
not 22 approved benchmark cases. The semantic ceiling is still **29 complete
non-pilot sequences**, before any final eligibility/human decisions; 30 valid
benchmark examples have not been established. The hard local-coverage failure
and documented pilot exclusions are preserved. No threshold was tuned for yield.

These six Step 1.8 cases retain unexplained pitch-bound anomalies. Their exact
panel UUIDs/flagged rows are in the [original anomaly tables](spatial_anomaly_review.md).
Excluding questionable points from arithmetic does not resolve their source issue.

| Original reference | Unresolved candidate ID |
| --- | --- |
| R01 | 3869117:2:029b16e6-47cd-4793-842b-c2790a2a509a |
| R02 | 3869118:1:b74d62f4-98b0-482e-8bea-50010ac4fdea |
| R05 | 3869151:2:b5d2e033-440a-45fc-8008-d9f83c97a128 |
| R07 | 3869254:1:2bd7779a-03ce-4108-8e19-7d2fb8bbdd4f |
| R10 | 3869552:1:256906a8-fb65-40bc-a725-603d3bb64959 |
| R11 | 3869552:1:df2d9999-d8e1-4ba4-bfee-1ad4a09f5349 |

Japan-Croatia T1 `7e5355fa-dfd2-40ae-a133-58ea4c6ee193` is a different warning:
excluded opponent row 15 lies inside the event-local window but outside camera.
It must never become a no-defender/no-pressure assertion. Source flags and
camera calibration are not independently authenticated by numerical agreement.
Machine eligibility and human reference judgments are separate; independent
student labels, disagreements/kappa and benchmark freezing have not occurred.
Both students (and the lecturer where scope changes require it) must decide the
benchmark policy, task restrictions, sufficiency/sample size and annotation plan.
Future A/B/C comparisons must use comparable frozen cases and the same numerical
evidence; no selection by eventual model success is justified.

## 7. Reproducibility and actual final verification

Data: **StatsBomb Open Data**, competition **43**, season **106**, pinned revision
`4b73468fc5b0f1950f9f66fada70ad3a4f9327cb` ([official inventory](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/matches/43/106.json)).
The adapter alone follows moving upstream URLs; MCP compares retrieved metadata,
events and frames against this pin and fails closed on mismatch. No raw datasets
are committed. The data scope has 64 match metadata records; semantic auditing
uses 15 title-elimination matches, excluding groups, third place and shootouts.

| Verified implementation milestone | Commit in this branch history |
| --- | --- |
| Data interface, 1.2 | ca7722bb5101aaecb51490e0d43e5dc3c34a078e |
| Corrected 50/50 mapping, 1.3.1 | ee355bf05530aab3760083216d503572f1f414cb |
| Semantic selector, 1.4 | cd5543067fb314b608b7a473d4472a2819b18bc8 |
| Strict spatial screening, 1.6 | 01fe52bffe392130ed3ca2624b25de4fc1489640 |
| EvidenceView, 1.9 | b1fdb2a3e4543bfa035153f318a05a2a8e701425 |
| Metrics, 1.10 | 73b007b8b222bd48a6304439d6520d7182d5ce75 |
| Storyboard, 1.11 | 4b5cf9b92270695fb21deeb22cc5b9a4103c21fb |
| Local MCP, 1.12; final verification baseline | b11e7472dd502a1d4e105ad510e6024619a179c8 |

From the repository root with PYTHONPATH set:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -W error -m compileall -q src tests
.\.venv\Scripts\python.exe -u tests/smoke_mcp.py
```

Step 1.13 actually ran the **unchanged complete suite: 414 passed**, including
all 31 MCP cases, real local SDK Client calls, production entry-point startup,
subprocess stdio workflows for all five tools and blocked application networking.
Dependency validation reported no broken requirements; source/test compilation
and imports of all eight runtime modules succeeded. The SDK-client example above
also listed exactly the five registered tools. No dependency reinstall or new
test/smoke script was needed.

The existing pinned-data smoke runner was executed **once** in this step,
successfully: **201 successful tool calls plus one expected FRAME_MISSING error**.
It reconciles every match, source UUID, pilot exclusion and immutable input, and
checks independent raw-observation numerical calculations. Its final line is
`PASS: five MCP tools; 15-match/29-case baselines unchanged; 87 panels/261 independent metrics; local rendering only`.

| Actual preserved result | Measurement |
| --- | --- |
| Eligible knockout matches / events / 360 frames | 15 / 59,869 / 51,413 |
| Semantic / complete / complete non-pilot candidates | 44 / 31 / 29 |
| Strict PASS_SCREEN / REJECT / REVIEW | 4 / 24 / 1 |
| Hypothetical PL_PASS / PL_REJECT / PL_REVIEW | 17 / 1 / 11; comparison only |
| Panels / independently verified metric values | 87 / 261 |
| Observed / excluded player rows | 1,197 / 20; rows, not distinct identities |
| Local storyboards | Four representative sequences, each rendered twice; 2160 x 1200 pixels |
| Source warnings | OUTSIDE_CAMERA in 15 panels, OUTSIDE_PITCH in 7; overlap retained |
| Raw-frame/player-coordinate/PNG transfer through MCP | None; only bounded summaries/provenance/digests |

The strict diagnostic, cohort and metric hashes remain respectively
`89593d77918506cd45174cff0737d5adbb858e3b40292b4591713b1996adde68`,
`467b54c8d2e59e8dda42cff83b763b2496a110cdb8cb4f4d76cf6b56d4b95075`,
`e67bb8264878f0b157501bc894efa7813b6aef231538a592f25e23200d67a222`.
The strict PASS, hypothetical-local PASS, Japan-Croatia and unresolved-bounds
representatives retain their exact references and warnings; see Step 1.12 for
the four case identities. Actual plot artists/exclusions and repeated PNGs are
checked in memory. No real match image is saved, displayed or sent externally.
Rendering repeatability is verified in this environment, not guaranteed byte
equality across different fonts/platforms/library versions.

### Troubleshooting without changing the scientific baseline

| Symptom | First action |
| --- | --- |
| ModuleNotFoundError or wrong Python/SDK API | Check repository root, venv executable, PYTHONPATH and pinned requirements. SDK 2.3.0 uses Client/low-level constructor callbacks shown above; do not paste unverified v1 decorator examples. |
| Quiet terminal after server startup | Normal stdio waiting state. Use an SDK client, not a browser/HTTP URL. |
| SOURCE_UNAVAILABLE | Check connectivity to official source hosts; retry the same request after connectivity recovers. Do not substitute data. First retrieval can be slow; the example client waits up to 300 seconds per read. |
| SOURCE_INTEGRITY or failed scientific hash | Stop and retain the error/reference for independent review. Do not alter the pin, flags, outcomes, thresholds or expected counts to make it pass. |
| EVENT_NOT_FOUND / FRAME_MISSING / CANDIDATE_NOT_FOUND | Check exact match-scoped references returned by discovery; inspect frame availability. A different event is not a replacement. |
| UNAVAILABLE metric or REJECT/REVIEW screen | Read reason codes and limits. A successful tool call or render does not override them. |
| Historical outer smoke runner fails its requirements guard | Use the current smoke_mcp.py from this baseline. Prior outer scripts intentionally check older dependency files; do not patch/bypass their guards. The current runner checks original code and exact scientific hashes with the documented dependency exception. |
| pip check or offline tests fail | Keep the failure for review. Do not upgrade the shared/global environment or rewrite tests to hide it. |

## 8. Git review and later integration

Follow [CONTRIBUTING.md](../CONTRIBUTING.md). Step 1.13 does **not** open a PR,
merge, cherry-pick, switch to Hadi's branch or modify main. At preparation time
both remote main and hadi/ai-evaluation were at
`5032c6edcce870e93366722420b07fb29e8ad013`; that observation does not prove Hadi
has no independent local/unpushed work. Ask him to preserve/check his own working
tree before any later integration. Do not copy this checkout over his files.

These commands are read-only review preparation (fetch updates remote-tracking
references without replacing local working files):

```powershell
git status --short --branch
git fetch origin
git log --oneline origin/main..origin/hamzzah/data-mcp
git diff --stat origin/main...origin/hamzzah/data-mcp
git diff origin/main...origin/hamzzah/data-mcp
git log --left-right --oneline origin/hadi/ai-evaluation...origin/hamzzah/data-mcp
```

After independent handoff review, jointly agree integration order, then use the
repository's reviewed PR process into main with the other student's approval
and passing checks. Hadi can later incorporate reviewed main into his clean
owned branch using the normal merge workflow. Resolve conflicts jointly and
rerun relevant tests; never select one side wholesale, reset away work, force
push or rewrite history. PR creation/merge/cherry-pick requires a later explicit
task, and none is performed now.

This handoff changes only this document; prior tracked files are preserved.
Local verification logs remain outside Git. No raw datasets, coordinate dumps,
match images, tokens, weights or generated caches are included. Hamzzah's planned
individual delivery stops here; remaining project integration, Hadi-owned AI
work and shared scientific decisions are separate reviewed responsibilities.

![StatsBomb logo](https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/img/SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png)
