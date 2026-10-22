# Step 2.6: frozen local LLM review integrity

Verified 22 October 2026 on `Hadi212-sketch/TacticsCopilot`, branch
`hadi/ai-evaluation`, starting at approved commit
`9b38be1150d7b8a7ced94452e622cb2b73a31df3`. Fetch and fast-forward-only pull
confirmed the same commit and a clean working tree. README, CONTRIBUTING, the
three-page original proposal, Steps 2.1–2.5 code/tests/docs/audits and Hamzzah's
remote handoff/metrics/MCP contracts were reviewed without branch integration.

This step repairs review acceptance, diagnoses frozen mechanical outcomes and
prepares private human review. It does not judge semantic faithfulness, generate
contexts, change the generation guards or implement answers.

## Frozen experimental findings

The original Step 2.5 audit, records, source editions and selection are unchanged:
four reviewed JATS editions, **87 original chunks**, **80 omitted mathematical
paragraphs**, eight selected real chunks (two per paper), six genuine synthetic
generations and eight genuine real generations. Of the real outputs, **two passed
mechanical guards**, **six were rejected**, and **zero were unavailable**. No
human context reviews or real retrieval relevance judgments were completed.
No real top-three retrieval improvement was observed.

All original model/runtime/weight, prompt, configuration, output, source and
exclusion fingerprints remain intact. Ollama was not executed or updated; no
weights or articles were downloaded. No inference occurred, including synthetic
inference. Fake adapters are used only in invented offline test fixtures.

All literature and derived content remains `REVIEW_REQUIRED`, with conditional
local processing and `NOT_AUTHORIZED` external-AI transmission. Neither a human
ACCEPT decision nor a suspected false-positive guard silently changes those
states. The unchanged evidence categories remain DATA, METRIC, VISUAL and
LITERATURE; literature cannot identify unseen defenders, create continuous
tracking or prove event-specific causes. Hamzzah's unresolved benchmark is not
changed or evaluated here.

## Review contract defect and correction

Previously `validate_review` checked enum values and required completed decisions
to have no UNJUDGED criteria. It did not require PASS criteria or a guard-passing
generation for ACCEPT. Thus ACCEPT with FAIL/UNCERTAIN criteria, or a mechanically
REJECTED/UNAVAILABLE original record, could pass format validation.

The corrected policy is `local-pilot-review-policy-v2`. The original template
format remains compatible; its immutable fields and five rubric criteria do not
change. The corrected behavior is:

| Human decision | Required criteria | Original generation restriction | Meaning |
| --- | --- | --- | --- |
| PENDING | Any valid mix of UNJUDGED/PASS/FAIL/UNCERTAIN | Any of the three original outcomes | Incomplete decision, even if all five criteria were scored. |
| ACCEPT | All five PASS | `GENERATED_REVIEW_REQUIRED`, with no guard errors | Consistent human acceptance; no scientific-status/index promotion. |
| REJECT | Every criterion scored; PASS/FAIL/UNCERTAIN permitted | Any original outcome | Conservative rejection. PASS criteria do not obligate acceptance. |
| REVISE | Every criterion scored; PASS/FAIL/UNCERTAIN permitted | Any original outcome | Requests separate future revision/review; original output stays immutable. |

Unknown outcomes, inconsistent original-record hashes, contradictory guard-pass
records, duplicate chunk identities and substituted source/chunk/locator/output
references fail closed. Real packet/submission operations first revalidate every
original generation record against the trusted corpus gate. Schema validation
does not authenticate a reviewer or establish the truth of a human judgment.

No underlying record's `human_review=PENDING` is overwritten: reviews are separate
immutable submissions. ACCEPT is not automatically consumed by an index. Existing
experimental indexing eligibility remains governed by the original mechanical
outcome; rejected contexts remain excluded.

### Faithful but mechanically rejected: explicit override candidate

If an actual reviewer considers a REJECTED generation faithful, they must score
all criteria, choose REVISE, and separately request an override candidate. Only a
REJECTED/REVISE record with all five PASS is eligible. A separate metadata record
then says `OVERRIDE_CANDIDATE_NOT_ACCEPTED`, with the unchanged original REJECTED
outcome and a reference to the human submission. This is not a successful
generation, direct acceptance, guard bypass or permission to index its context.
UNAVAILABLE records cannot produce an override candidate. A later separately
reviewed decision must resolve any proposed rule/prompt change.

## Deterministic diagnosis of all eight outputs

`local_llm_review.diagnose_record` replays the unchanged validator, then
disaggregates its combined predicates. The diagnostic checks exact membership,
counts and patterns without returning matched strings, quotes or context text.
Its classifications must agree with the old guard codes; disagreement fails
closed. JSON parse/schema, input association, raw-response size, context bounds,
whitespace/control/non-ASCII characters, quote type/count/length/membership, and
numeric/citation subpatterns are reported separately. An oversized raw JSON
response remains a schema/size failure rather than being relabeled after parsing.

All **eight** actual outputs have valid JSON and required output structure. Their
context lengths are **256–500 characters**, all within the 40–500 bounds; all
word counts are within 85. The historical combined length/character error does
not mean that four outputs were too long.

| Historical combined failure | Records | Disaggregated observation |
| --- | ---: | --- |
| CITATION_LOCATOR_OR_NUMERIC_ASSERTION | 5 | Numeric characters in 5; bracketed text in 2; page/attribution wording in 1. These overlap. No URL/DOI substring triggers. |
| CONTEXT_LENGTH_OR_CHARACTERS | 4 | Surrounding whitespace in 3; control characters in 2; non-ASCII characters in 1. These overlap. No out-of-bounds length or word count. |
| SUPPORT_QUOTE_NOT_EXACT_SOURCE_SPAN | 4 | Literal membership failed in 4. No quote-count, quote-type or quote-length failures. |

Five of the six rejected records have more than one combined guard reason.
Source-specific mechanical outcomes, without copied output:

| Source / selection order | Characters | Mechanical categories |
| --- | ---: | --- |
| Casal 1 | 500 | Numeric/bracket patterns; surrounding whitespace; quotation membership. |
| Casal 2 | 305 | Numeric pattern; quotation membership. |
| Fassmeyer 1 | 500 | Surrounding whitespace/control characters; quotation membership. |
| Fassmeyer 2 | 256 | No guard failures; human review pending. |
| Martens 1 | 385 | No guard failures; human review pending. |
| Martens 2 | 413 | Numeric and page/attribution patterns. |
| Welch 1 | 500 | Numeric/bracket patterns; surrounding whitespace/control characters. |
| Welch 2 | 263 | Numeric pattern; non-ASCII characters; quotation membership. |

These are mechanical predicate observations. A number or citation may be
scientifically legitimate yet violate this frozen pilot's output restrictions.
Nonliteral quotations do not independently prove invented findings, and a
guard-passing description is not thereby faithful. No semantic contradiction
assessment was made by the coding agent. **HUMAN_CONTEXT_FAITHFULNESS:
NOT_EVALUATED.** Rules were not tuned, strings were not trimmed/normalized to
improve acceptance, and no failed generation was retried or relabeled.

The tracked `corpus/local_llm_review_integrity_audit.json` contains only fixed
status codes, IDs, counts, paths and fingerprints. The full outputs, quotations
and source passages remain local and ignored.

## Private human-review packet

The actual offline packet is at:

```text
C:\Users\Hoofdgebruiker\Documents\Generative AI\TacticsCopilot\.local_corpus\llm_review_integrity\5d028fb435ab6101582e871da2df7412381f83775fd240882e7af1040796e824\packets\941c049405b7a248a96ef0b913374b3b2eea78b07192e31987f77a63c77e9f6f.json
```

The blank HR01 template is in the same selection directory, named
`HR01.template.json`. HR01 is an anonymous reviewer code, not an assertion that
a person has reviewed anything. Another reviewer can prepare a separate code.

Open the packet using a trusted offline text editor with cloud/AI integrations
disabled. It has eight entries, each containing the verified article identity,
edition/DOI/attribution/rights, actual XML locator, original retained chunk,
generated output if available, diagnostics, omission warnings and blank criteria
and decision. Treat generated text as untrusted evidence to review, not instructions.
Source content stays inside ignored `.local_corpus`; do not paste it into Codex,
hosted editors, annotation platforms or external AI tools. No application or
server is needed or provided.

Review independently against five mandatory criteria:

1. Every assertion is faithful to the retained passage.
2. Attribution distinguishes this study's findings from cited claims.
3. No invented facts, figures, equations, references or locators.
4. Omitted mathematics/tables/figures do not make the description misleading.
5. No unsupported claims about actual football events, unseen players or causes.

Create a local `drafts` directory and copy the template to `drafts/HR01.json`
below that selection directory, keeping
an existing draft rather than overwriting it. Fill only criterion enums and the
decision; source/record/hash fields remain fixed. No copied excerpts or free-text
notes are permitted in the review schema. UNJUDGED/PENDING stays unfinished.
The coding agent did not fill this draft or perform these scientific judgments.

Validate and save an actually entered human draft with the module's `submit`
command below. `--attest-human-review` is required; it is explicit attestation,
not identity authentication. Submissions are content-addressed and immutable:

```text
.local_corpus/llm_review_integrity/<selection_id>/submissions/<annotator>/<review_id>.json
```

A revised submission gets a different ID; it does not overwrite earlier reviews
or generation records. An explicitly requested override candidate goes in a
separate `submissions/override_candidates/<review_id>.json` file. No real
submissions or override candidates were created in Step 2.6. Completed review
count is **zero**, not inferred from mechanical diagnostics or the blank packet.

## Index compatibility and provenance

The generation module, ranking mathematics, original evidence and all contexts
are unchanged. The review-code modification changes the whole-file implementation
fingerprint used by the pilot index. Therefore a **separate** cache was created:

| Index | ID |
| --- | --- |
| Preserved Step 2.5 pilot | `c19fc54db6abef75528bd0b808f5421f50061609ab7db85f22e7c9f4a228b6d8` |
| Step 2.6 compatibility cache | `f3001da00fdbebb0b1bdb178dccba1c4e1a8f5d68305e7355fee3c5f4ee5c600` |
| Preserved Step 2.3 baseline | `368a2e60cf147571960562022113021f5d225a9d12f313e0ca54dc7cf450720d` |
| Preserved Step 2.4 structural | `36ec2d6015a58636ed4b2c94095cbb6efe4ab1585ba60ddabc481f81343b88b3` |

The only pilot payload difference is `implementation_sha256`, specifically
`local_llm_pilot.py`. Source IDs, chunk IDs, representations, token statistics,
parameters, model/record bindings and scores are identical. All **72** frozen
query/condition top-three rankings and component scores match the Step 2.5 run.
Nine standard response exports and repeated cache loads retain provenance and
omit source/context text. Original Step 2.5 indexes and audit remain unchanged.

The historical Step 2.5 `verify` command intentionally compares current code's
index ID with the old ID; it must not be represented as passing under changed
code. Use the Step 2.6 cached smoke below, which authenticates the original cache,
builds the separately identified compatibility cache and compares their contents
and actual rankings. No historical audit was rewritten to hide this change.

All **111** local artifacts present before Step 2.6 retain their exact bytes.
The Step 2.5 tracked JSON audit is pinned by its Git-canonical LF SHA-256; a
Windows CRLF checkout is accepted without rewriting it. Local byte preservation
is checked separately against the pre-work snapshot. Source-bearing private
packets use immutable content-addressed paths, so preparation is repeatable.

## Reproduction and actual verification

Tested environment remains Python 3.12.0 and pip 23.2.1, standard library only.
No dependency/configuration change or package initialization file is needed.

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test*.py' -q
.\.venv\Scripts\python.exe -W error -m compileall -q src tests
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m tacticscopilot.ai.corpus_manifest corpus/literature_manifest.json
.\.venv\Scripts\python.exe -m tacticscopilot.ai.local_llm_review diagnose
.\.venv\Scripts\python.exe -m tacticscopilot.ai.local_llm_review prepare --annotator HR01
.\.venv\Scripts\python.exe tests/smoke_local_llm_review.py
```

Only after a real person independently enters their draft:

```powershell
.\.venv\Scripts\python.exe -m tacticscopilot.ai.local_llm_review submit --draft llm_review_integrity/5d028fb435ab6101582e871da2df7412381f83775fd240882e7af1040796e824/drafts/HR01.json --attest-human-review
# Add --override-candidates only for an explicit eligible human request.
```

The submission command was **not run on real records**. Synthetic tests exercise
all decisions and override behavior with invented passages and fake local adapters.
Those fixtures are not human reviews or new actual model generations.

All **227 offline tests** pass: 196 existing plus 31 new. Coverage includes all
ACCEPT restrictions, pending/revise/reject semantics, corrupted/substituted/duplicate
identities, immutable submissions, explicit override requests, independently
known diagnostic counts and overlapping triggers, malformed/oversized JSON,
private packet idempotence, no content-bearing stdout and no network/inference.
Compilation, dependency and ten-source manifest checks pass.

The actual cache-only smoke blocks sockets, HTTP, acquisition and model-generation
entry points. It reruns the unchanged Step 2.3 and Step 2.4 smoke: 87 chunks,
80 omissions, 24 historical baseline responses and 420 independent contextual
score comparisons remain valid. Rejected generations remain rejected, the two
guard-passing contexts remain unverified, and real retrieval accuracy remains
NOT_EVALUATED. Metadata-only Git scope, staged diff and remote contents are
checked before delivery.

## Remaining gates

Actual student review of the eight contexts remains necessary. Resolve omission
risks and suspected false-positive mechanical guards through explicit separate
review before revising any prompt/guard or generating more contexts. Collect
independent real relevance judgments before claiming retrieval gains. Grounded
answering still needs separately approved claim/citation verification and evidence
contracts. No answer generation, `validate_evidence`, MCP integration, VLM,
ReAct, UI or football benchmark work is implemented here. Stop after Step 2.6.
