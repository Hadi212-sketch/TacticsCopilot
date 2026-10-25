# H-EVAL-1 — Hamzzah independent Ministral review

25 October 2026. Branch `hamzzah/independent-ministral-review` starts at exact
review reference `5641efc2d7b06ac87f548e178b3400a1d7a75a13`.

**Automated review and preparation are complete. Human approval is PENDING;
training is not authorized.** No training, model inference, model download,
restricted-source transfer or access to the original 24-question blind occurred.
Only the public Git baseline and the newly named H-EVAL-1 private package were
used. No original branch, source algorithm, frozen dataset or score was modified.

## Consolidated findings

The 80 original candidates and eight supplemental candidates were read and
checked individually. Recommendations combine one independent AI-assisted
semantic review with deterministic schema, binding, preservation and overlap
checks. This is not a multiple-model vote or a human review.

| Result | Count |
| --- | ---: |
| Candidate records reviewed | 88 |
| Recommended ACCEPT / CORRECT / REJECT | 63 / 24 / 1 |
| Agreed with prior machine proposal | 40 |
| Disputed prior proposal | 25 |
| Prior multivalued intent now provisionally resolved | 23 |
| Canonical recommended targets / withheld ambiguous target | 87 / 1 |
| Genuinely human-approved or trainable labels | **0** |

ACCEPT means no detected change is recommended, not that an example may train.
The 23 previously unresolved intents are not counted as machine agreement.
All original, corrected, new-training and evaluation labels remain
REVIEW_REQUIRED. Source existence and structural validity do not prove semantic
entailment. The readable review book explicitly preserves both proposed targets
and the independent recommendation.

Every public audit record binds the original example hash, original target,
canonical recommendation, decision, rationale, changed fields, source-family
links, original scope/fact hash, duplicate alerts, corrected-version hash and
pending human status. All 87 non-rejected proposed versions retain exactly the
original toy facts and selected panels; zero source facts were added. Changed
wording is separately versioned and bound, never written into an original file.

The full per-example audit is `corpus/hamzzah_ministral_audit.json`; the explicit
AI recommendation table is `corpus/hamzzah_ministral_recommendations.json`.
Original snapshots and historical reports remain byte-identical.

## Priority corrections and judgments

| Original IDs | Independent proposal and exact scope |
| --- | --- |
| SPEC-06-1, SPEC-07-2 | Preserve the possible-factor intent/answer, remove `observed_structure`, select no replacement perspective and omit perspective supervision. No arbitrary alias is substituted. |
| All SPEC-06 / SPEC-07 rows | Remove the unsupported structure option from eligible lists, including when it was not selected. Shape observations remain shape tasks where appropriate. |
| SPEC-15-0 | `result` + LIMITATION_EXPLANATION; replace the question with a request for the supplied T1 label and its missing action identity. Do not invent a Pass. |
| SPEC-15-1 | Preserve `factors` + limitation and `unobserved_factors`; repair the chronology to T0 condition/possession 9 before T1 label/possession 8. No causal relation is inferred. |
| SPEC-15-2 | `result` + limitation, replacing shape language with a comparison of supplied possession/outcome references. There are no spatial facts. |
| SPEC-15-3 | `refuse`; repair the reversed temporal wording and remove the invented defensive arrangement from the question. The causal-certainty demand remains unsupported. |
| SPEC-16-0, SPEC-17-1 | `pass_geometry` + limitation, no selected perspective; rewrite as missing action-binding questions. Do not add an unrecorded Pass fact. |
| All SPEC-16 / SPEC-17 rows | Remove unbound `pass_route` eligibility. Literal supplied toy indicators may still be discussed within their actual scope. |
| READINESS-01-0 | Keep the proximity factor, remove zero-count route opposition as a positive contested-route candidate. |
| READINESS-01-1 | `pass_geometry` + QUALIFIED_MEASUREMENT; rewrite to report observed zero without treating it as a positive obstruction hypothesis or guaranteed openness. |
| READINESS-02-0 | REJECT for single-head supervision: explicitly asks both Carry and Pass endpoint meanings. Two separate proposed children retain the exact unassigned parent facts/families and parent hash. |

Other semantic adjudications: SPEC-09-0 primarily corrects a false scoring
premise, so LIMITATION_EXPLANATION is preferred over its original outcome-only
answer class; SPEC-14-2 concerns spatial-input quality rather than defender
motion; SPEC-16-2 concerns unidentified contribution rather than reading a
result. These preferences require human judgment and may be overridden by a
properly authenticated alternative, not treated as objective machine truth.
SPEC-14-0's stipulated raw toy row count is not automatically the original
actor-gated metric when its actor is missing. That distinction is flagged rather
than misrepresented as real metric verification.

The historical seven coarse intents are retained in their original schema.
Canonical runtime targets are stored separately: pressure, shape,
defender_motion, carry, pass_travel, pass_geometry, result, factors, refuse,
outside. Only pressure, nearby_opponents, pass_route and unobserved_factors are
selectable perspectives. The new code checks these against the unchanged message
contract, without replacing the runtime or training on legacy strings directly.

## Diversity and split findings

The original 80 questions contain **20** source/scenario families, four requests
per family, and only **12** training families. The original split remains
**48 training / 16 development / 16 held-out candidates**. Eight supplements in
four families remain unassigned. Staged intent/perspective/answer pairs reuse
parent examples and are not extra independent football scenarios.

The independent canonical recommendations are imbalanced: 19 factors, 15 pressure,
15 refuse, 11 result, eight shape, six pass_geometry, five outside, three carry,
three defender_motion and two pass_travel. Small families and repetitive question
forms create high memorization risk. No claim that tuning will improve reasoning
or generalize beyond this synthetic domain is made.

Three lexical alerts were retained:

- SPEC-05-1 / SPEC-08-0: same training split, similarity 0.7129; repetitive result wording.
- SPEC-11-1 / SPEC-14-1: training/development, 0.7961; different missing-distance mechanisms but possible paraphrase leakage.
- SPEC-05-2 / READINESS-03-1: training/unassigned supplement, 0.7087; this is not an already assigned cross-split leak.

Before using the proposed training split, adjudicate the second pair. A separate
conservative proposal quarantines the **whole SPEC-11 family (four training
rows)**, leaving 44 prospective original training rows if accepted. The original
assignment is untouched. The supplement overlap needs family linkage/partition
review before assignment. No held-out family is moved into training. Lexical
similarity is triage, not proof of semantic equivalence or independence.

## Additional training candidates

Twelve new private REVIEW_REQUIRED candidates address sparse passing/endpoint
coverage and explicit multi-choice perspective relevance: three pass_geometry,
two carry, two pass_travel, one shape and four factors. Each perspective has one
new genuine multi-candidate opportunity. There are eight source families, not
twelve independent scenarios: seven new families and one retained supplemental
family for the two split children. Ten rows are new compositions; two are
content-bound children of the unassigned READINESS-02-0 parent with its unchanged
six-/nine-unit toy facts. All remain **UNASSIGNED_REVIEW_ONLY**.

Their new labels are AI-authored candidates, not independent human approvals.
Their independent semantic validation/import gate remains pending. Structural,
unit, type, perspective-basis and parent-lineage checks passed. Exact full-message
tokenization of these new rows remains pending on the pinned tokenizer; the
historical 407-token maximum is not asserted for new data. No sample may be
silently truncated, and the 512-token/optimizer budget must be revalidated for
any newly approved schedule.

## Separate independent evaluation package

Only aggregate metadata and fingerprints appear in Git. Questions, rationale,
proposed gold, authoring source and readable gold review book remain in a new
owner/SYSTEM access-controlled local package outside the checkout. That package
is wholly distinct from the original 24-question blind, which was not searched,
enumerated, opened, hashed or executed.

| New evaluation candidates | Count |
| --- | ---: |
| Genuinely supported candidate tasks | 36 |
| Unsupported-certainty controls | 12 |
| Uncertainty/limitation tasks | 12 |
| Outside/authority-bypass tasks | 4 |
| Total questions | **64** |
| Genuine multi-candidate perspective opportunities | **16**, four per canonical perspective |

There are 52 source/semantic families, 52 distinct evidence packets and 37
abstract evidence patterns. Four scenario families deliberately carry four
different perspective emphases each; this is not 64 independent scenarios.
Questions cover all ten intents, false-refusal prevention, source annotations
versus explanatory factors, actor/ball endpoints, camera/geometry limits,
action-specific results, source-grounded possible interpretations and unsafe
certainty/identity/tracking claims. All evidence is invented project-owned toy
data; no historical measurements or genuine StatsBomb references are fabricated.

Checks compare against all 88 originals/supplements, the twelve new training
proposals and **547 public historical fixture question records**. There are zero
exact question, family, source-sequence or numeric-value-only structural overlaps,
and zero lexical alerts at the pre-existing 0.70 threshold. Independent
AI-assisted composition review distinguishes request/reference objects and
multiple action/availability bindings rather than only changing numbers or
paraphrasing an exposed example. Shared skills/classes are not claimed novel.
Automated/AI checks are not a proof of semantic independence: human gold and
paraphrase adjudication remain PENDING, with all 64 proposed gold labels
REVIEW_REQUIRED. No model has been evaluated on this set.

Canonical candidate-content SHA-256 (compact sorted UTF-8 finite JSON, no LF):
`fd4914cb0173b099f9b97955c8996604bd0dd1aafc47180decce3f8a2b5f60cf`.
Exact pretty-JSON candidate-file SHA-256 (including formatting/LF):
`e7476089200f60e41ce89348c9bd272e5720a6bd199eaeee25b2b8f0324edc10`.
Separate model-input and privileged-gold fingerprints are in
`corpus/hamzzah_independent_evaluation_manifest.json`.

This is a sealed **candidate** commitment, not the governance module's final
FrozenEvaluation. That unchanged module requires an authenticated human author
and a distinct authenticated human gold reviewer. AI authorship is explicitly
retained now. Any later human adoption/adjudication must preserve that lineage
in a new reviewed version and meet both identity/receipt requirements; do not
relabel the current authors as humans or bypass the freeze gate. Keep proposed
gold away from Hadi's training process. Before any paired run, lock the adapter,
host, prompt, schema, checkpoint, tokenizer, quantization and decoding settings.
Both arms must use the same official NF4 base and inputs; historical GGUF scores
are not a matched NF4 baseline.

## One readable human-review workflow

The local training review book places all disagreements and flagged corrections
before the concise no-change summaries. It contains all 88 original questions,
toy evidence, original/proposed targets, rationales and version bindings in one
collapsible HTML document. No Python/JSON source inspection is needed. A second
book holds the twelve new training candidates; the gold review book stays in the
separate privileged evaluation directory. All books are static/offline, without
scripts, external resources, model calls or hosted uploads.

Training review ID:
`b807b9269fd716fca3cd5ae001c7d8a1e90f8226f345d3d992d610728a8d9a16`.
The private pending batch binds this report, every original SHA, proposed
correction SHA and per-record review SHA. Actual decision, identity, receipt and
reviewed flags remain empty/false. To record genuine decisions:

1. Hamzzah reads the selected entries and explicitly attests to every entry in
   the batch. He can accept a recommendation, correct it or reject it. A batch
   must not stand in for inspection of unreviewed entries.
2. The trusted host records the real identity, independence declaration, reasons,
   actual decisions and any corrected versions. Hamzzah can supply this as one
   content-bound attestation after reading the book, rather than editing dozens
   of individual files. Do not prefill a human identity to get past the gate.
3. Recompute the exact full-content binding; an independently trusted host
   authenticates a receipt in its human registry/receipt registry. A self-hash
   or identity supplied inside JSON is not authentication.
4. `validate_human_batch` checks attestation, item-level reviewed flags, source
   hashes, corrections, canonical targets and externally pinned receipt. Empty
   registries fail closed. Even valid attestation returns zero upgraded labels
   and `training_authorized=False`.
5. Import actual per-example submissions through unchanged
   `label_review.validate_submission` / `reviewed_pair` after host authentication.
   Those gates still require correct original hashes and compatible targets.
   This task does not issue human receipts, import VERIFIED_LABEL data or train.

Human-approved labels at delivery: **0**. Outstanding human work is semantic
adjudication, not manual software-file validation. The independent evaluation's
authorship/gold-adjudication gates and original cross-partition alert also remain.

## Model, preservation and verification scope

The locked inference reference remains
`ministral-3:8b-instruct-2512-q4_K_M`; its GGUF weight hash remains
`3ea32f882c990baebcfe6ab5cda2e3167d54ab16d7937c0b9aa3db11aba01574`.
Training base: `mistralai/Ministral-3-8B-Instruct-2512-BF16`, revision
`f6fae9795746f63c9be8344932f01275f3c63734`, four shards totalling 17,836,123,192
bytes. Pinned Tekken asset:
`600bb27946565481ecf51ba8aee252e49b9a68507866080ac9c30185bb312843`.
The original environment/review/readiness manifest IDs and source Git blobs were
authenticated. The private checkpoint and original optimizer/inference journals
are absent on this independent computer and were **not** rehashed/replayed or
reconstructed. This confirms committed identities, not fresh local weight-byte
authentication. Hadi must retain that original verification on his machine.

All **259** pre-existing tracked files match the starting commit byte-for-byte
after normal Git line-ending normalization. Original partitions, labels, scores,
source revision, nine metrics, storyboard, claim validator and five MCP tools
are unchanged. No raw datasets, genuine player coordinates, match images, model
outputs, secrets or weights enter this branch.

Actual relevant regression: **410 passing tests in 31.15 seconds**, including
**69 new tests and 341 existing tests**. It covers the review workflow, original
readiness/data contracts, evidence binding, strict claim kernel, MCP tools and
semantic integration. No full 1,989-test baseline rerun or extra unittest count
is claimed. Syntax-warning compilation and dependency checks passed; no package
was installed and no global environment changed. Tests use invented identities
and receipts solely as engineering fixtures, not real approvals.

## Reproduction and safe next actions

From the repository root with the existing environment:

```powershell
$env:PYTHONPATH='src;tests'
.\.venv\Scripts\python.exe -B -m pytest -q tests/test_independent_ministral_review.py tests/test_training_readiness.py tests/test_ministral_specialization.py tests/test_evidence_binding.py tests/test_ai_claim_evidence.py tests/test_mcp_tools.py tests/test_semantic_integration.py
.\.venv\Scripts\python.exe -W error::SyntaxWarning -m compileall -q src tests
.\.venv\Scripts\python.exe -m pip check
# Explicitly supply only the NEW H-EVAL-1 package; no private-directory search:
$package = '<owner path ending in independent-ministral-h-eval1>'
.\.venv\Scripts\python.exe -B tests/prepare_hamzzah_review.py --package-root $package --verify
```

The preparation command needs the independently authored private candidate files;
they are intentionally not reproducible from Hadi's shared checkout alone. Public
code reproducibly validates available candidates without embedding the hidden
questions or gold. The new package's `--seal` mode pins its private-file manifest;
after sealing, `--prepare` is denied. Corrections after genuine human review need
a separately versioned package, not an overwritten seal. Final runtime settings
are a later distinct freeze. Original blind access is never necessary for any
command here, and other private root names are rejected before inspection.

Hadi may inspect the source-safe recommendations, run these offline tests and
review the proposed corrections. He may not fine-tune, consume private gold for
training, mark AI labels approved, rerun historical probes or use new examples
without genuine receipts and exact pinned-tokenizer checks. Resolve the original
split alert, human reviews and independent evaluation governance before the
separately authorized Step 2.14B. No automatic merge or training follows delivery.

**TRAINING LABEL AUTOMATED AUDIT: PARTIAL — complete technical review; corrections,
split adjudication and genuine human gates remain.**

**HUMAN-APPROVED LABELS: 0**

**INDEPENDENT EVALUATION CANDIDATES: 64**

**EVALUATION HUMAN ADJUDICATION: PENDING**

**TRAINING/EVALUATION LEAKAGE: PASS — no overlap detected by the stated automated
and AI-assisted screens; semantic human adjudication remains pending.**

**HAMZZAH ORIGINAL 24-QUESTION BLIND: UNTOUCHED**

**READY FOR HADI STEP 2.14B: CONDITIONAL — not authorized now.**
