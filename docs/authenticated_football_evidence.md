# Step 2.10: authenticated local football evidence

22 October 2026. Feature branch `hamzzah/football-evidence-adapter` starts at
approved integration commit `a5acc360cdb6f759eb47acc8877339d67b51555d`.
This is a trusted local artifact adapter, not a new football algorithm,
benchmark decision, model integration or MCP export permission.

## Source authority and trust boundary

`integration/football_evidence_adapter.py` exposes `TrustedFootballArtifacts`,
`build_authenticated_football_registry` and
`validate_authenticated_football_claim`. Configuration comes from local Python
host code. Public inputs are a supported integer match ID and either 1–3
distinct event UUIDs or one genuine candidate ID; visual construction also
requires that candidate ID. Multi-event snapshots require the same match,
period and actor team, with increasing indices and timestamps. No source
records, URLs, origins, evidence versions or replacement trust pins are accepted
from an answer model or tool caller.

The bounded, host-only `FootballTools.authenticated_local_artifacts` accessor
reuses the original source adapter, then compares the entire resident match
metadata, event array and frame array against the official immutable revision:
[`4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`](https://github.com/statsbomb/open-data/tree/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb).
It uses the existing match-scoped event/frame join. Candidate inputs are resolved
again through the unchanged semantic selector; strict context is derived through
the unchanged spatial screener. A modified cache cannot authenticate itself by
supplying a new hash. Selected source records are copied, at most three pairs;
they remain inside trusted local processing. Missing frames remain missing.

Authority here means comparison to official pinned JSON over HTTPS followed by
trusted local implementation. It is not a publisher digital signature, an
independent camera-calibration check or protection against an attacker who can
replace Python code, network trust configuration or private process internals.
The existing HTTP memory cache can reuse a pinned response during its lifetime;
authentication does not claim a fresh publisher contact on every operation.
Construct one configured host/provider per process. Imports do not fetch data.

## Canonical fingerprints

All digests are SHA-256; source equality is established **before** hashing.

| Artifact | Exact hashed representation |
| --- | --- |
| DATA `events_sha256` / `frames_sha256` | Entire pinned match JSON arrays, original order, before adapter-injected `match_id`; UTF-8 JSON with sorted object keys, compact separators, `ensure_ascii=False`, `allow_nan=False`. |
| Selected event/frame fingerprints in sidecar | The corresponding individual canonical source record using the same encoding, excluding injected `match_id`. |
| DATA view / camera fingerprints | Unchanged storyboard producer serializer: sorted compact JSON, default `ensure_ascii=True`, finite numbers; `dataclasses.asdict(view)` and `view.camera_polygon`, respectively. Tuple vertices serialize as JSON arrays. |
| METRIC `metric_sha256` | The **complete original three-metric envelope**, using that same original producer serializer; not a digest of one extracted value. |
| VISUAL image / renderer provenance | Actual locally returned PNG bytes / complete original renderer provenance using its original serializer. |
| Evidence IDs and trusted registry pins | Unchanged Step 2.7 bounded canonical serialization of the closed evidence record without `evidence_id`. |

These source hashes are **verified canonical-record hashes, not raw HTTP-byte
hashes**. The underlying adapter parses JSON and does not retain the exact
original response bytes. Whitespace or equivalent JSON escapes are not preserved.
The safe authentication sidecar states the edition, verification method,
encoding scopes and `raw_http_bytes_retained=False` explicitly.

## Exact typed-contract mapping

The Step 2.7 closed schemas and claim kernel remain byte-identical. Registry
construction uses `make_evidence` only after source authentication and trusted
derivation, then computes its pins internally and creates the original immutable
`EvidenceRegistry`. Schema validity or a self-hash alone never grants authority.
Returned records/metadata are fresh copies of immutable serialized snapshots;
synthetic test evidence cannot be mixed with real evidence.

**DATA:** seven original source fields (revision, match, UUID, index, period,
timestamp, actor team), match-array hashes, view version, actual frame reference,
view/camera hashes, observed source-row indices, defending-outfield indices,
observed actor row and correspondence. Source issues and excluded-row references
remain visible without their coordinates. An actor row classified as a defending
outfielder is incompatible with the closed DATA contract: construction fails
closed rather than repairing the classification.

**METRIC:** the original `compute_panel_metrics` output supplies exactly
`observed_defending_outfield_count`, `nearest_observed_defender_distance` and
`observed_defending_cohort_hull_area`. Each retains its exact value or null,
status, unit, required defender/actor rows, versions, original full-envelope
digest, authenticated DATA reference and source warnings. The closed METRIC
schema has no definition/check/explanation fields; the immutable authentication
sidecar therefore retains the original literal definitions, checks, complete
unavailable explanations, uncertainty and limitations separately.

**VISUAL:** explicit opt-in calls the actual unchanged local renderer with three
authenticated views, original metric envelopes and recomputed strict context.
The adapter checks actual PNG signature/dimensions and recomputes its image hash;
it verifies renderer version, no coordinate transform, candidate identity,
ordered sources, view hashes, full metric contents/digests, camera hashes,
observed/excluded row references, source issues and sequence context against the
trusted inputs. The genuine full provenance is hashed and bound to three DATA
records. PNG bytes stay in memory and are not returned by the adapter. A supplied
digest alone cannot construct this record.

Missing selected frames or incompatible renderer/provenance leave VISUAL
`UNAVAILABLE` with a fixed reason while valid DATA/METRIC records remain usable.
An authentic missing-frame DATA record contains null view/camera/actor references
and empty observed rows; no numeric zero or replacement frame is manufactured.
Unavailable metrics preserve null and reasons. Malformed source/view or
incompatible required schema fields fail with content-free fixed error codes,
not source-bearing exception text or partial verified claims.

## Exact numeric validation and safe host integration

`validate_authenticated_football_claim(claim, bundle)` delegates to unchanged
`validate_claim`. `VERIFIED_DETERMINISTIC_FACT` means exact typed numeric agreement
**under the explicitly caller-trusted authenticated local evidence boundary**.
The wrapper adds authentication scope, not semantic entailment. Even the adjacent
representable float is contradictory. A true observed count of zero can verify;
null or unavailable evidence cannot be interpreted as zero.

`bundle.safe_summary()` contains typed claim IDs, source/evidence IDs, values,
units, definitions/versions, validation statuses, warnings, unavailable reasons
and authentication metadata. It contains no player coordinates, raw events,
frame arrays, camera arrays, PNG/base64 bytes, private paths or tactical answer.
All outputs retain `NOT_ASSESSED` benchmark and `NOT_AUTHORIZED` external-AI
transmission status. Warning propagation does not resolve source anomalies.

`LocalCaseHost.run()` and its original response fields/default behavior remain
unchanged. Two explicit host-only operations are added:

- `authenticated_football_summary(match_id, candidate_id, include_visual=True)`
  returns the separate safe authenticated summary without requiring literature.
- `run_with_authenticated_football(match_id, candidate_id, literature_query,
  mode="BM25", top_k=3, scope="LOCAL_EVIDENCE_ONLY")` runs the original composition
  and adds `authenticated_football_verification` on successful limited output.
  Original source identities, values, units, warnings, strict status and available
  image digest must agree with the authenticated snapshot. A disagreement yields
  an unavailable attached summary with no verified claims. The 128 KiB output
  limit remains enforced.

The original summary-only `football_registry_status`, null
`football_claim_verdict`, gap list and producer-reported storyboard digest label
still describe that unchanged path. The new attached field explicitly describes
the separately authenticated artifacts; callers must inspect it rather than
interpreting the old fields as newly authenticated. A failed authentication
never becomes a successful claim.

All five existing MCP registrations, arguments and response behavior remain
unchanged: `find_match`, `find_transition_events`, `get_360_frame`,
`compute_tactical_metrics`, `render_tactical_storyboard`. The new accessor and
host methods are not registered tools and cannot be invoked through the MCP
allowlist. There is no sixth tool, HTTP server or new dependency.

## Controlled Netherlands–USA verification

The live smoke uses the original Step 2.9 case, match **3869117**, candidate
`3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674`. Actor team remains **941**.
No selection change or strict-pass filter was used.

| Panel | Index / UUID | Observed defenders | Nearest observed distance | Observed cohort hull area |
| --- | --- | ---: | ---: | ---: |
| T0 | 636 / `86b138d7-361c-410b-ad0d-306fad7bc674` | 7 | 1.9481340975847372 | 838.066107635337 |
| T1 | 640 / `09269ba8-f8f6-4e75-ab3b-425025260e7f` | 6 | 0.7297614024497101 | 87.27933799115961 |
| T2 | 641 / `3e60dd22-6af9-432d-ae9e-6c8f849cc09a` | 6 | 2.911948459637798 | 111.21261119881156 |

Units are `observed_rows`, `StatsBomb_coordinate_units` and
`StatsBomb_coordinate_units_squared`. These are literal original measurements,
not metres or full-team measures. All source references, values, units and three
full metric digests match the committed
[`local_joint_integration_audit.json`](../corpus/local_joint_integration_audit.json).
All selected panels have no source issue codes. Prior strict status remains
**REJECT**, with `REJECT_COMPARABILITY` and `REJECT_GEOMETRY`.

Actual construction: **3 DATA + 9 METRIC + 1 VISUAL**; all nine numeric claims
return `VERIFIED_DETERMINISTIC_FACT`. Actual image SHA-256 reproduces
`b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7`.
Verified full renderer-provenance SHA-256 is
`87c8859b1e4dd81319e14b5d46399483defd84953a099104c66a924f8db7a132`.

| Real negative control | Actual result |
| --- | --- |
| Adjacent representable wrong distance | `CONTRADICTORY_EVIDENCE` |
| Wrong unit; whole-team, unseen-player absence, tracking, pressure or causation scope | `UNSUPPORTED_EVIDENCE_SCOPE` |
| Wrong event UUID, revision or actor team | `INVALID_PROVENANCE` |
| Substituted defending rows or camera hash | Rejected against original trusted pins |
| Genuine missing selected frame elsewhere in the same unchanged discovery | Authentic `FRAME_MISSING` DATA; proposed zero observed count returns `INSUFFICIENT_EVIDENCE` |
| Authentic storyboard panel reference requiring pixel interpretation | `TRACEABLE_SEMANTIC_REVIEW_REQUIRED` |

The final live run permits only official StatsBomb HTTPS GETs at the actual
transport boundary: **6 actual GETs**, zero article downloads, model calls,
saved raw records or saved images. The original committed audit and scientific
source files are unchanged. The existing 15-match inventory/201-tool-call audit
was preserved, not unnecessarily rerun. Its historical 44/31/29 semantic counts,
4/24/1 strict outcomes and 17/1/11 hypothetical outcomes remain original results,
not newly measured full-dataset claims.

This machine has no `.local_corpus` cache. The authentic football provider and
visual smoke run independently of it; full opt-in host composition is tested
with synthetic local corpus fixtures. No claim is made that the real literature
cache, eight historical model outputs or their private artifacts were replayed
here. All tracked corpus manifests, indexes, audits and fixtures remain unchanged.

## Offline checks and reproduction

Tested environment: Windows, Python **3.14.3**, official MCP SDK/mcp-types
**2.3.0**, statsbombpy **1.22.0**, Shapely **2.1.2**, Matplotlib **3.11.2**,
pytest **9.1.1**, NumPy **2.5.4**, requests **2.34.2**, requests-cache **1.3.3**.
The Step 2.9 report's Python 3.12 runtime is historical; no environment or
dependency was reinstalled or modified for this task.

The unchanged baseline passed **758 tests and 279 subtests** before changes.
The new focused adapter suite passed **74 tests**. Synthetic expectations are
independent: three observed defenders, nearest distance 5 and a triangle hull
area 6; genuine zero, unavailable metrics, fractional coordinates and exclusions
are tested separately. Source gate fixtures are explicitly synthetic and never
represented as real authenticated football. Tests cover wrong joins, source
revision/cache substitution, rows, camera hashes, DATA references, original
metric/visual digests, unsupported scopes, immutable copies, safe failures,
unchanged MCP/scientific code and real host composition with synthetic corpus.
Offline networking, article acquisition and model entry points are blocked.

Separate AI unittest discovery passed **311 tests** in **279.034 seconds**.
Those same cases are included in pytest; they are not additional unique tests.
Final combined pytest executed **832 tests and 279 subtests**, all passing in
**478.22 seconds**, with no skips or failures. This includes the original 758
and all 74 new cases, including the existing SDK client and stdio tests.
Warnings-as-errors compilation, all **28** module imports, `pip check` and the
ten-source offline manifest validator passed. No dependency pins changed.

Run from the repository root using the existing environment:

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test*.py' -q
.\.venv\Scripts\python.exe -W error -m compileall -q src tests
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m tacticscopilot.ai.corpus_manifest corpus/literature_manifest.json
# Explicit real football-source access; no article/model operations:
.\.venv\Scripts\python.exe tests/smoke_authenticated_football.py --live
```

Trusted Python usage, with no corpus or model requirement:

```python
from tacticscopilot.integration.football_evidence_adapter import (
    TrustedFootballArtifacts, build_authenticated_football_registry,
    validate_authenticated_football_claim,
)
provider = TrustedFootballArtifacts()
bundle = build_authenticated_football_registry(
    provider, 3869117,
    candidate_id='3869117:1:86b138d7-361c-410b-ad0d-306fad7bc674',
    include_visual=True,
)
summary = bundle.safe_summary()  # Inspect locally; no hosted-model permission.
# A host-created typed claim uses exact source/evidence references and scope.
# validate_authenticated_football_claim(claim, bundle) calls the unchanged kernel.
```

## Scientific, rights and integration limitations

Authentication establishes source identity and deterministic arithmetic under
host trust. It does not establish natural-language entailment, independent
camera validity, persistent player identity, unseen-player absence, pressure,
passing-lane certainty, causal failure or continuous tracking. A count describes
retained camera-observed opponent outfield rows; the hull can bridge unobserved
regions and is not whole-team compactness. Actor/orientation uncertainty and
unavailable observations retain their original warnings and failure behavior.
The original metric `source_independently_verified=False` flag is preserved:
pinned-record authentication does not independently verify camera calibration.
No anomaly adjudication, threshold change, pilot restoration or benchmark
promotion occurs. The hypothetical 22-case research pathway remains unapproved.

StatsBomb Open Data attribution and existing terms remain applicable; see
[data feasibility](data_feasibility.md) and
[the official source README](https://github.com/statsbomb/open-data/blob/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/README.md).
No source-bearing artifact or numeric summary is authorized for automatic
external-model forwarding by this adapter. PNGs and raw inputs remain inside
trusted local operations. Literature remains `REVIEW_REQUIRED`; citation
authenticity does not prove relevance or entailment.

Before any separately authorized ReAct/grounded-answering work: independently
review this host authentication boundary, define permitted typed claims and
transport recipients, review source/content rights, obtain genuine semantic
support judgments and preserve abstention/source warnings. No LLM answer, VLM,
ReAct orchestration, model inference, benchmark approval or new external MCP tool
is implemented. Stop after Step 2.10 for independent review.
