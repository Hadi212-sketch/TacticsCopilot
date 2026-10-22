# Step 2.7: claim-level evidence validation foundation

Verified 22 October 2026 on `Hadi212-sketch/TacticsCopilot`, branch
`hadi/ai-evaluation`, starting at approved commit
`1b91e2ca542a1a4a22b1a3c7ad6eca7eaf0260d6`. Fetch and fast-forward-only pull
confirmed that baseline and a clean working tree. CONTRIBUTING, README, the
three-page proposal, Steps 2.1–2.6 implementations/tests/docs/audits and the
existing retrieval/provenance contracts were reviewed. Hamzzah's final handoff,
observed-evidence, metrics, storyboard and five-tool contracts were inspected
through `origin/hamzzah/data-mcp`, without copying or integrating implementation.

This is a pure Python validation foundation. It authenticates references against
explicit caller-trusted bindings and checks typed numeric agreement and scope.
It does not authenticate source reality independently, compute geometry, prove
natural-language entailment, generate answers or expose an MCP/network service.

## Trust boundary and entry points

`evidence_contracts.py` provides closed evidence contracts, canonical hashing,
reference construction and `EvidenceRegistry(records, trusted_fingerprints)`.
`claim_validation.py` provides `validate_claim(claim, evidence_registry)`.
Neither module reads files, acquires sources, searches, calls a model or invokes
another tool. The registry contains immutable serialized snapshots; callers and
returned copies cannot modify its stored values.

**Trusted pins must come from an independently trusted local adapter/catalog,
never from an answer model or an untrusted proposed evidence record.** The
constructor checks each content ID against the separately supplied pin map,
rejects duplicates/unpinned records and validates inter-record source links.
`make_evidence` only builds an untrusted record; successful schema validation,
an origin label and a self-hash do not establish authenticity. A caller that
supplies fabricated records and pins fabricates the trust root. This component
does not solve that upstream authentication problem.

For actual literature, that trusted caller must first execute the existing
`verify_corpus` gate and project its exact verified metadata. That gate validates
original bytes, normalized text, exact chunk slices, configurations and exclusion
ledger. The metadata-only claim validator cannot independently recheck text
membership without the original content. It binds the gate's supplied hashes,
offsets, locators and identity instead. Real football adapters are not available
on Hadi's branch and are not implemented here; all football validation tests and
smoke objects are explicitly invented `SYNTHETIC_TEST` evidence.

## Closed evidence schema

Version: `tacticscopilot-evidence-v1`. Each record has exactly:
`schema_version`, `category`, `evidence_id`, `origin`, `payload`, `warnings`,
`limitations`, `external_ai_transmission`.

The evidence ID is `CATEGORY:sha256(canonical_record_without_evidence_id)`.
Canonical serialization is sorted-key compact UTF-8 JSON, Unicode preserved,
with nonfinite numbers and unsupported Python types forbidden. Identical JSON
values reproduce IDs; int/float JSON representations remain distinguishable.
No signature or source-authenticity claim is implied by this hash.

Allowed origins are SYNTHETIC_TEST; AUTHENTICATED_LOCAL_ADAPTER for football;
and VERIFIED_LOCAL_CORPUS for literature. Synthetic and nonsynthetic evidence
cannot share a registry. Nonsynthetic football must use the documented StatsBomb
revision `4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`. Nonsynthetic literature is
restricted to the four approved source IDs, with trusted pins still required.

| Category | Required payload and identity | Important restrictions |
| --- | --- | --- |
| DATA | Dataset revision; match ID; canonical event UUID; event index, period, original timestamp and actor-team ID; event/frame artifact hashes; EvidenceView version; frame availability/reference; view/camera-region hashes; retained anonymous row references, defending-outfield rows and actor correspondence. | The frame reference uses `(match_id, event_uuid)` in `three-sixty`; no separate capture timestamp or invented frame UUID. Unavailable observations have null frame/view/camera references and no retained rows. No coordinates or raw events. |
| METRIC | Exact DATA reference; same source; `0.1-panel-metrics.1` and `0.1-evidence-view.1`; one exact metric key/unit; AVAILABLE or UNAVAILABLE; value or null; explicit unavailable codes; required defender/actor rows; original full-metric artifact digest. | Required rows/source agree with DATA. Available values require reliable actor context. Count agrees with retained defending rows; distance requires a defender; available hull requires at least three rows and area >1e-6. Geometry/distinctness are upstream responsibilities. |
| VISUAL | `0.1-storyboard.1`; image and renderer-provenance digests; exact candidate key; ordered T0/T1/T2 panels, each binding source/DATA reference, metric digest and camera-region digest. | Same match/revision/period/actor team; distinct event UUIDs; increasing original indices/timestamps; real observed-only coverage references. No image bytes, paths, coordinate arrays or motion inference. |
| LITERATURE | Original source ID/title/ordered authors/year/DOI/canonical URL/edition; chunk ID; original, normalized, excerpt, manifest, source-snapshot, extraction/chunking and exclusion hashes; half-open offsets; actual JATS element locators; omission count; rights/status and original-versus-derived kind. | Current JATS locators support original section/title/paragraph paths with null page fields. Source/chunk/configuration IDs must agree. Original chunks require ORIGINAL_REVIEW_REQUIRED. Structural and LLM contexts are explicitly distinct and never accepted as original scientific evidence. |

Every field is closed, including nested source/reference objects. An article
body, generated context, image payload or retrieval score is not an accepted
field. Inputs are bounded: registry <=256 records and 2 MiB; each evidence record
<=32 KiB; claim <=8 KiB and eight distinct references; JSON depth <=12; row lists
<=128 entries. Codes are bounded, sorted and unique. Numeric values are finite
and nonnegative; booleans are not numbers. Match/event/period/time/row formats,
URL/DOI syntax and version constants are checked without network verification.

Source warnings propagate across dependency links. AVAILABLE metrics cannot
ignore blocking source issues; OUTSIDE_CAMERA/OUTSIDE_PITCH warnings alone allow
observed-row arithmetic and remain unresolved. All four categories retain fixed
observed-only or literature limitations and NOT_AUTHORIZED external-AI transfer.
Original literature remains REVIEW_REQUIRED, CC_BY_4_0 with CONDITIONAL local
processing; no permission state is upgraded. The 80 omitted corpus paragraphs
remain explicit in preservation checks and omission warnings, not reconstructed.

## References and claim schema

Version: `tacticscopilot-claim-v1`. Every claim supplies an ID, kind, declared
scope, target and explicit reference set. Each reference has exactly category,
content-addressed evidence ID, expected fingerprint, expected source version and
locator. Literature selects an actual supplied JATS locator; football locators
are null because source identity is structured separately. A fabricated page,
substituted locator/category/fingerprint/version or target identity fails closed.
No alternate evidence is silently retrieved.

| Claim kind | Required explicit evidence | Allowed scope |
| --- | --- | --- |
| OBSERVED_PLAYER_COUNT | DATA | All retained camera-observed rows, including actor/keepers where present; not full-team count. |
| OBSERVED_DEFENDING_OUTFIELD_COUNT | DATA + METRIC | Camera-observed opposing outfield rows relative to the actor team. |
| NEAREST_OBSERVED_DEFENDER_DISTANCE | DATA + METRIC | Actor to nearest retained opposing outfield row, in StatsBomb_coordinate_units. |
| OBSERVED_DEFENDING_COHORT_HULL_AREA | DATA + METRIC | Retained defending cohort, in StatsBomb_coordinate_units_squared. |
| PANEL_OBSERVATION | DATA + VISUAL | One specified original panel, with exact source/UUID binding. |
| LITERATURE_CONTEXT | Original LITERATURE | Document context only; no event-specific proof. |
| UNSUPPORTED_ASSERTION | References may be supplied but cannot establish this kind | Explicit abstention. |

Numeric claims have typed `value`/`unit` fields and **no prose field**. Thus an
arbitrary generated sentence cannot inherit VERIFIED_DETERMINISTIC_FACT merely
by attaching the right number. Numeric agreement uses exact Python numeric
equality, with no rounding, tolerance, unit conversion or geometry recomputation.
Counts require integers. A real zero is distinct from null, missing and
UNAVAILABLE. The three metric names/units are the actual Step 1.10 definitions.

Non-numeric claims carry a bounded statement which is never exported or marked
verified. Explicit unsupported scopes include whole-team measurements, nearest
actual defender, pressure/absence, continuous tracking, persistent anonymous-player
identity, unobserved-player absence, passing-lane certainty, event causation and
cross-panel trajectories. Type/scope restrictions enforce these structural
limits; the program does not classify natural-language wording using keywords.

A model could misdeclare causal prose as a one-panel description. That prose
still cannot receive verified-fact status: at most the reference is traceable,
with semantic review required. Detecting mislabeled natural-language assertions
remains an independent semantic-review responsibility.

## Status semantics and abstention

| Status | Meaning |
| --- | --- |
| VERIFIED_DETERMINISTIC_FACT | Exact agreement of a prose-free typed numeric claim with caller-trusted scoped values/rows, correct unit and explicit source links. Not an independent source/geometry/scientific-verification claim. |
| TRACEABLE_SEMANTIC_REVIEW_REQUIRED | Original literature citation or one-panel reference is traceable. Wording, relevance, pixel interpretation and scientific entailment are NOT_EVALUATED. |
| INSUFFICIENT_EVIDENCE | Explicit references/categories are absent, or the required observation/metric is unavailable. No zero or replacement evidence is invented. |
| CONTRADICTORY_EVIDENCE | Numeric disagreement or incompatible supplied snapshot, availability, literature or image bindings. No favorable record is chosen. |
| INVALID_PROVENANCE | Malformed claim/registry/reference contract or substituted category/hash/version/source/locator/metric link. Registry construction errors are fixed-code ContractError exceptions. |
| UNSUPPORTED_EVIDENCE_SCOPE | Unsupported declared assertion/scope, incompatible evidence category, mismatched unit without conversion, or derived context offered as research evidence. |

Validation checks shape/reference integrity, scope, required explicit evidence,
identity/availability and finally numeric agreement or semantic-review status.
Missing references are never interpreted as evidence of absence. A structurally
unsupported kind can abstain even with an empty registry. Standard responses
contain claim ID/status, evidence IDs, supported typed numeric value when justified,
warning/limitation codes, reasons/abstention and explicit unverified-wording/source
review/transfer fields. They contain no proposed prose, article passages,
generated descriptions, image data or lexical vectors.

A valid citation to an irrelevant football passage still returns TRACEABLE, not
VERIFIED. BM25/TF-IDF/RRF scores and terminology overlap are neither inputs to
this contract nor evidence of entailment. Both mechanically guard-passing pilot
contexts remain unreviewed; all six rejected contexts stay excluded. Structural
metadata context is also not an original article quote. No existing human review
or original generation record is changed.

## Required future adapters for the five football tools

These are compatibility requirements, not integrated code or new MCP schemas.
All adapters must check `{ok, tool_version, scope, result}`, pinned source revision,
exact request/result identity, warnings and original error/availability states.
Failed calls must never synthesize a replacement successful evidence record.

| Existing tool | Required adapter work before trusted registry insertion |
| --- | --- |
| find_match | Validate the supported inventory and exact match identity. Match metadata alone cannot create event/frame/metric evidence. |
| find_transition_events | Preserve actual candidate ID and selected T0/T1/T2 UUID/index/period/time and frame availability. It supplies candidate/source context, not geometry or benchmark acceptance. Join exact selected frames through the approved adapter. |
| get_360_frame | Map the audited EvidenceView version, source, anonymous retained/defending/actor rows, availability and original source issues. Required event/frame/view/camera digests must come from authenticated local artifacts; do not fabricate hashes for fields absent from the summary. |
| compute_tactical_metrics | Map each exact named record, full unrounded value/unit/status, unavailable reason codes, required rows and versions. Join the exact DATA evidence, preserve checks/warnings, and bind the original complete metric envelope digest. The original producer's serialization/digest is separate from this projection's content ID. |
| render_tactical_storyboard | Preserve ordered sources, renderer version, candidate, image digest and metric digests. A separately authorized local artifact accessor must verify image bytes and full renderer/camera provenance privately where the summary lacks them. No PNG is returned through this validator. |

The current MCP storyboard response deliberately contains no image. A digest
alone does not establish visual meaning or authenticate unavailable image bytes.
Likewise, metadata counts alone cannot manufacture missing source-view hashes.
These adapter/artifact access gaps are explicit; no actual football evidence was
claimed accessible or processed on Hadi's branch. Hamzzah's separate 414-test
suite was not executed here.

The future literature adapter must use the unchanged corpus gate and exact
verified manifest identity, offsets, locators, rights and exclusions before
granting pins. It must reject generated/structural text as original evidence.
The eventual `validate_evidence` MCP wrapper can call this pure kernel only after
trusted host-side registry construction; an LLM must not choose its own trust
anchors. Registration, source adapters and tool transport remain separate work.

## Tests, cached smoke and reproduction

Python 3.12.0, standard library only, no dependencies or package initialization
files added. All **279 offline tests** pass: 227 preserved existing plus 52 new.
Synthetic fixtures use invented UUIDs, a `.invalid` research URL and explicitly
fictional bibliography; they are not real football events or academic references.

Tests use independently specified values/counts/statuses, including three
defending rows versus four total observations, supplied distance five/hull twelve,
genuine zero, unavailable values, wrong units/values/versions/UUIDs, nonfinite
inputs, scope overstatements, literal versus derived research references,
irrelevant citations, fake pages, hash/config/locator substitution, contradictory
bindings, immutable registries, deterministic serialization and no text/image
exports. Network and process execution are blocked in the new unit tests.

The new cached smoke executes 13 fixed invented scenarios and reruns the unchanged
Step 2.6 cached smoke, which includes Steps 2.3/2.4. Four sources/87 chunks,
80 omissions, both retrieval indexes, both historical pilot index identities,
all frozen outputs, 72 pilot rankings/scores, 24 historical baseline responses
and 420 independent contextual score checks remain intact. All **125** local
artifacts present before Step 2.7 retain exact bytes. There are no new generations,
downloads, football-data runs or human judgments. Real retrieval accuracy and
human context faithfulness remain NOT_EVALUATED.

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test*.py' -q
.\.venv\Scripts\python.exe -W error -m compileall -q src tests
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m tacticscopilot.ai.corpus_manifest corpus/literature_manifest.json
.\.venv\Scripts\python.exe tests/smoke_claim_evidence.py
```

The metadata-only audit is `corpus/claim_evidence_validation_audit.json`.
Local snapshots/smoke audits remain under ignored `.local_corpus/claim_evidence/`.
Only the two new modules, focused tests, smoke runner, this document and the
metadata audit are committed. Previous implementation, outputs, audits, review
templates and dependency files are unchanged.

## Next review gate

This is ready for independent foundation audit, not production answer validation.
Before a local answer generator is connected: approve authenticated adapters and
host-side trust management, complete independent context/scientific review,
define claim extraction and prose-to-typed-claim checking, and evaluate semantic
support/citations independently. The unresolved football benchmark and source
adjudication remain separate. No generator, VLM, ReAct, MCP registration, branch
integration, UI or final benchmark was implemented. Stop after Step 2.7.
