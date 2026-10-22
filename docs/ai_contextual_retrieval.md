# Structural contextual retrieval foundation - Step 2.4

22 October 2026. Repository `Hadi212-sketch/TacticsCopilot`, owned branch
`hadi/ai-evaluation`. Starting local/upstream/remote commit:
`e9a83cde05a009a6c9359ecee35009dea665e791`. Fetch and fast-forward-only pull
confirmed that approved baseline; the initial working tree was clean. The
complete tracked Step 2.1-2.3 foundation was read and compared with its committed
bytes, including manifest, code, tests, documentation and machine audits.
Hamzzah's final handoff was read from `origin/hamzzah/data-mcp` without integration.
No pre-existing tracked file was modified. Remote main remains
`5032c6edcce870e93366722420b07fb29e8ad013`; Hamzzah remains
`11eae960274c2e208d9fce8b9ba07a7478a7147c`.

This is **STRUCTURAL_CONTEXT_V1**, a working deterministic local metadata
enrichment, six-condition retrieval comparison and human-judgment preparation.
It is **not LLM-generated Contextual Retrieval**, semantic embedding generation,
an answer generator or an independently validated tactical interpretation system.

## Preserved corpus and Step 2.3 baseline

The unchanged Step 2.3 `verify_corpus` gate passed before any enrichment. Only
the exact four reviewed publisher-deposited JATS editions were read:

| Source | Original chunks | Derived context records | Searchable representations |
| --- | ---: | ---: | ---: |
| Casal | 19 | 19 | 19 |
| Fassmeyer | 25 | 25 | 25 |
| Martens | 20 | 20 | 20 |
| Welch | 23 | 23 | 23 |
| Total | 87 | 87 | 87 |

Original bytes, normalized text, chunk text/IDs, half-open Unicode offsets,
source DOI/version, XML locators and all omission/rights fingerprints remain
unchanged. The 80 mathematically complex research paragraphs omitted in Step 2.2
remain omitted. Tables, figures, mathematical expressions and references were
not restored. Bauer's recorded HTTP 406 remains unresolved and was not retried.
The five rights-ineligible sources remain metadata-only and unopened as full text.
No document was acquired or substituted.

The original Step 2.3 index remains:
`368a2e60cf147571960562022113021f5d225a9d12f313e0ca54dc7cf450720d`.
Its artifact bytes and implementation are unchanged. The existing Step 2.3
smoke was executed again. All **24 historical complete metadata responses**
(eight queries x three modes) match their approved response hashes exactly,
not just the first source ID. New baseline wrappers add only condition/version
metadata; removing those fields yields the original response unchanged.

An initial inventory fingerprinted 66 existing ignored artifacts. The contextual
smoke additionally fingerprints every artifact present at its start; all prior
files, including old development derivatives and index variants, remain byte
identical. Only new immutable paths are written. Runtime Python bytecode remains
under the existing ignore rules.

## Exact structural-context algorithm

`contextual_enrichment.construct_context` operates only after the real corpus
gate. It copies five fields literally, in fixed order:

1. `source.title`: the exact verified manifest document title.
2. `source_id`: the original source identifier.
3. `section_path`: the complete actual section hierarchy from verified extraction.
4. `source.relevance`: reviewed project-authored subject/methodological scope.
5. `source.limitations`: reviewed project-authored limitations.

Each field has an explicit label distinguishing project-reviewed scope from
author findings. Lists are rendered as UTF-8 JSON arrays, preserving order and
wording. An empty hierarchy stays `[]`; no Introduction/Methods/Discussion title
or page number is guessed. A fixed evidence-boundary statement says the context
is literature context, not event proof, that omitted material is not reconstructed,
and that independent scientific review remains necessary.

There is no paraphrasing, body-text summarization, outcome extraction, invented
method, causal interpretation, model inference or numeric repair. A context does
not assert that the associated passage independently proves everything mentioned
in its document-wide scope. If metadata is missing/malformed or the complete
context exceeds the configured limit, construction fails for review rather than
truncating a limitation or inventing a substitute.

Default configuration is version `STRUCTURAL_CONTEXT_V1`, representation
`context-prepend-two-lf-v1`, maximum 2,400 Unicode code points. Actual contexts
are **827-926 characters**. All 522 assertion spans (six per record, including
the fixed boundary) passed local comparison against input field values/policy
and SHA-256 fingerprints. Actual section headings and complete contexts never
appear in the tracked audit, standard responses or this documentation.

Each assertion records its origin pointer, input-value SHA-256, half-open span
in the derived context and rendered-value SHA-256. The source metadata snapshot,
original chunk record and actual locators remain bound to the context. Pure
rendering helpers also accept explicitly invented test fields; they confer no
authenticity or rights on arbitrary caller-supplied metadata. Only the gated
real-corpus adapter supplies production contexts.

## Three separate objects and identities

1. **Original evidence:** the existing, immutable Step 2.2 chunk. Citation offsets
   continue to refer to its normalized research document.
2. **Derived context:** a separate local record labelled
   `DERIVED_CONTEXT_NOT_SOURCE_QUOTE`, with its own text, assertions, original
   chunk reference, record fingerprint, source metadata fingerprint, configuration,
   complete rights, inherited warnings and REVIEW_REQUIRED status.
3. **Search representation:** a separate record containing exactly
   `context_text + "\n\n" + original_chunk_text`. Its offset marking the start
   of original evidence is an offset into this representation only, never a new
   source-document citation offset. It also carries rights, warnings and source/
   exclusion fingerprints explicitly.

Canonical hashing uses sorted compact UTF-8 JSON, with nonfinite numbers
forbidden, as in the preceding steps:

```text
enrichment_id = SHA256(canonical {
  original_chunk_id,
  construction_version,
  input_metadata_sha256,
  context_text_sha256,
  configuration_sha256
})
```

The input metadata hash includes all rendered fields, the complete source
snapshot hash, original locators/section key and warnings. A context record also
binds the complete original chunk record. A separate representation ID binds
original chunk ID, enrichment ID, representation version/configuration and exact
combined-text SHA-256. Original evidence IDs are never replaced by either ID.

`.local_corpus/contextual/<context_index_id>/` contains `contexts.json`,
`representations.json` and `index.json`. The index binds the original baseline
index, corpus binding, exact original chunk-ID list, complete context and
representation record-list hashes, configuration, tokenizer, ranking statistics
and both new implementation file hashes. No build/search timing enters its ID.
The underlying original retrieval timestamps remain in the corpus trust chain.

Build/reload/context search regenerates expected contexts and representations
from newly reverified original chunks, recomputes statistics, and compares every
canonical artifact. Changed configuration, context text, identity, section,
rights, omissions or mixed versions fail closed. Different valid configurations
get separate immutable paths. A broken derived index does not disable the
independent original index or baseline conditions.

## Comparable ranking conditions

| Condition | Indexed text | Ranking |
| --- | --- | --- |
| BASELINE_BM25 | Original chunk only | Step 2.3 BM25 |
| BASELINE_TFIDF | Original chunk only | TFIDF_LEXICAL_VECTOR cosine |
| BASELINE_HYBRID | Original chunk only | Reciprocal rank fusion |
| CONTEXT_BM25 | Context, two LF, original chunk | Recomputed BM25 |
| CONTEXT_TFIDF | Context, two LF, original chunk | Recomputed lexical TF-IDF cosine |
| CONTEXT_HYBRID | Context, two LF, original chunk | Fusion of the two contextual rankings |

There are still exactly 87 evidence documents. Contexts do not become additional
pseudo-documents. Prepending uses a single field with ordinary raw term counts:
**no separate weighting, boosts, learned relevance model or parameter tuning**.
Repeated metadata tokens therefore affect term frequency and document length;
title/limitation vocabulary can dominate or introduce unwanted matches.

All conditions use the unchanged Unicode NFC/casefold tokenizer, no stopwords
or stemming, binary query term frequency, OOV-term discarding and exact chunk-ID
tie-breaking. Each index computes its own N, tf, df, lengths/mean length and
normalized sparse vectors. Defaults were fixed before evaluation:

```text
BM25 IDF = ln(1 + (N-df+0.5)/(df+0.5)); k1=1.2; b=0.75
score = sum IDF * tf*(k1+1)/(tf+k1*(1-b+b*dl/avgdl))
TF-IDF IDF = 1 + ln((N+1)/(df+1)); raw document tf; binary query tf
cosine = dot product after L2 normalization
HYBRID = sum 1/(60+rank) over complete positive BM25 and TF-IDF rankings
```

Source filters use global statistics and recompute component ranks within the
selected candidates, matching Step 2.3. Scores/components remain transparent;
invalid conditions fail explicitly. Empty/OOV queries return NO_MATCH and
integrity failures return UNAVAILABLE. None of these lexical methods detects
causal validity or guarantees an answerable question.

```python
from pathlib import Path
from tacticscopilot.ai.contextual_retrieval import build_context_index
index = build_context_index(Path.cwd())
result = index.search_literature("defensive organization", "CONTEXT_HYBRID", 5)
baseline = index.search_literature("defensive organization", "BASELINE_HYBRID", 5)
```

Search responses keep original source/chunk IDs, DOI/title, original fingerprints,
XML locators, original offsets, review/rights/uncertainty and component rankings.
Context conditions add only enrichment/representation IDs and hashes, version
and derivation labels. **Neither original passage text nor context text/section
headings/assertions/vectors are exported.** The new citation projection is tested
against Step 2.3 outputs; it is separate to avoid changing that implementation's
fingerprint. Original text remains available only through the already reviewed,
revalidating trusted local Python accessor, not MCP or an external processor.

## Synthetic comparison and actual limits

The original Step 2.3 fixture and labels are unchanged. Because that fixture has
no structural metadata, its contextual conditions use empty context as an
explicit preservation control, rather than inventing paper metadata. All six
conditions reproduce P@3 **0.333333**, R@3 **0.687500**, MRR **0.750000**,
nDCG@3 **0.723772**, coverage **7/8**, one no-match and one zero-gold false match.

The new source-free fixture has six invented documents, structural fields and
eight predeclared queries/labels. It tests an ambiguous duplicated passage,
multiple related football sources, misleading hospital-pressure vocabulary,
partial visibility, omitted equations, unsupported event causes and astronomy.
Labels were written before production output and retained unchanged.

| Condition | P@3 | R@3 | MRR | nDCG@3 | Coverage | Zero-gold false matches |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BASELINE_BM25 | 0.166667 | 0.312500 | 0.312500 | 0.301640 | 4/8 | 1 |
| BASELINE_TFIDF | 0.166667 | 0.312500 | 0.312500 | 0.301640 | 4/8 | 1 |
| BASELINE_HYBRID | 0.166667 | 0.312500 | 0.312500 | 0.301640 | 4/8 | 1 |
| CONTEXT_BM25 | 0.208333 | 0.437500 | 0.500000 | 0.473772 | 7/8 | 3 |
| CONTEXT_TFIDF | 0.208333 | 0.437500 | 0.500000 | 0.473772 | 7/8 | 3 |
| CONTEXT_HYBRID | 0.208333 | 0.437500 | 0.500000 | 0.473772 | 7/8 | 3 |

The contextual compactness query finds the intended invented document where
original text had no query term. Conversely, context makes an omitted-equation
question and an unsupported-cause question match related vocabulary without
providing their requested evidence. The medical calibration distractor also
remains a false match. Increased coverage includes these failures; it is not
equivalent to improved evidence quality. These tiny artificial improvements and
identical aggregate scores within each group prove neither real-world gain nor
equivalence of algorithms. No weights/labels were changed to improve them.

Metrics reuse the audited Step 2.3 definitions: P@k denominator k, R@k over all
positive judgments, full-ranking reciprocal rank, graded nDCG with gain
`2^grade-1`/`log2(rank+1)`. Zero-gold queries contribute zero to every macro
metric and remain in the denominator. Timing/coverage/no-match counts are
reported separately. Unjudged real evidence is never converted to a zero label.

## Actual real-corpus smoke

`tests/smoke_contextual.py` executes the unchanged Step 2.3 smoke, then the same
eight representative queries across all six conditions. It rebuilds/reloads and
repeats every search, checks all 87 source references and context records,
verifies 522 assertion spans locally, and recomputes **420 component scores**
with the separate Step 2.3 arithmetic implementation (tolerance 1e-12).
Component ranks, lexical top-five order and fusion values are also checked.

Every condition returns seven matches/eight queries, one astronomy NO_MATCH,
and four distinct sources across all top-five outputs. Context changes top-five
order/membership for **5 BM25**, **7 TF-IDF**, **6 hybrid** queries; the baseline
conditions change none. These are ranking differences, not relevance gains.
The unseen-defender and continuous-tracking controls still retrieve contextual
literature without event-level proof. Original restrictions remain on all hits.

The [metadata-only audit](../corpus/contextual_retrieval_audit.json) contains
exact index/config/source hashes, original counts, per-query metadata/ranking
hashes, source diversity, elapsed times, synthetic results and blank-review-pool
status. It contains no actual contexts, source passages or section headings.
Repeated rankings/responses/cache identities and every pre-existing ignored
artifact passed verification. Real-corpus accuracy remains **NOT_EVALUATED**:
no human relevance judgments or scientific entailment review were collected.

Recorded context index ID:
`36ec2d6015a58636ed4b2c94095cbb6efe4ab1585ba60ddabc481f81343b88b3`.
Build including validation took **1,074.771 ms**. Actual mean query times include
complete input/artifact revalidation and scoring; local test activity and file
I/O affect them. They are not pure ranking-engine timings.

| Condition | Mean query ms | Changed top-five queries | Source diversity across all queries |
| --- | ---: | ---: | ---: |
| BASELINE_BM25 | 467.730 | 0/8 | 4 |
| BASELINE_TFIDF | 449.277 | 0/8 | 4 |
| BASELINE_HYBRID | 448.148 | 0/8 | 4 |
| CONTEXT_BM25 | 666.533 | 5/8 | 4 |
| CONTEXT_TFIDF | 703.681 | 7/8 | 4 |
| CONTEXT_HYBRID | 672.968 | 6/8 | 4 |

Positive candidate counts before top-five truncation change, identically for
the three respective ranking families: transitions **40 -> 56**, organization
**28 -> 47**, space **38 -> 40**, pressure **13 -> 27**, collective states
**25 -> 44**, unseen-defender control **73 -> 73**, tracking control **86 -> 87**,
astronomy **0 -> 0**. Fassmeyer now appears among transition top-five results;
collective-state top-five results concentrate entirely on Welch. These are
bibliographic coverage changes, not verified passage relevance. Context also
broadens the already unsupported tracking-control matches. No semantic
rejection or automatic answerability decision is claimed.

## Human relevance-judgment preparation

`corpus/relevance_queries.json` defines eight versioned, project-authored research
queries and task boundaries. Their IDs are fixed independently of ranking output.
`relevance_judgments.py` prepares **all 8 x 87 = 696 query/chunk pairs** for each
reviewer, so candidate selection cannot favor either ranking condition. Pair
order is SHA-256 of query/chunk IDs, independent of scores, source text, context
and input ordering. No ranking function is invoked during preparation.

Two empty prospective slots, `R01` and `R02`, were prepared and validated locally.
They are not identities of actual reviewers. All 696 records per slot remain
`UNJUDGED`/null; comparison reports NO_PAIRED_JUDGMENTS with null agreement, not
fabricated perfect agreement or retrieval accuracy. Codes do not authenticate
humans. The team must authorize real reviewers and keep the code/identity mapping
locally before actual annotation; no person was impersonated.

The fixed rubric is:

- **0:** no requested support/off-topic/contradictory support.
- **1:** related background or an explicit limitation, without a direct answer.
- **2:** direct explicit support within the passage's actual study scope.
- **UNJUDGEABLE / null:** omissions or missing context prevent a defensible grade.
- **UNJUDGED / null:** no decision yet; never a gold label.

Each pair includes source ID/title/DOI/canonical URL, genuine XML locators,
original/normalized/chunk/exclusion hashes, rights and warnings. No body text,
context descriptions, section-title strings, ranks, scores, predicted labels or
free-text notes are included. Reviewers inspect the original permitted local
XML/normalized document and exact chunk span using the Step 2.2 audit/locator and
trusted local accessor, outside the Codex conversation or external AI tools.
Assess original evidence and needed local neighboring context, not generated
metadata as a substitute for reading. An omitted equation is not recoverable
from a descriptive context. Never paste source passages into annotations.

Only `decision`/`grade` may be edited. Metadata, corpus/query/rubric bindings,
pair set/order and IDs are locked by validation. Invalid/Boolean grades,
duplicates, unknown pairs, missing records, extra notes or changed provenance
fail. Templates are immutable; humans work in a separate local judgments file.
Comparison accepts distinct reviewer codes from the same validated collection,
reports paired-grade counts, disagreement references and simple agreement over
paired numeric grades only. UNJUDGEABLE/UNJUDGED counts remain explicit. It does
not adjudicate disagreements, compute football benchmark kappa, authenticate
reviewers or claim real retrieval accuracy automatically.

Before labeling, reviewers should avoid ranking reports/condition identities and
annotate independently, then freeze files and disclose any prior exposure.
The files themselves are rank-free; the program cannot guarantee that a human
has not looked at a separate audit. Independence requires that human protocol.
Do not select only high-ranked pairs, silently drop unjudgeable evidence or
treat incomplete labels as exhaustive negative judgments in later evaluation.

Example local commands (from the repository root):

```powershell
$env:PYTHONPATH='src'
$reviewInfo = .\.venv\Scripts\python.exe -m tacticscopilot.ai.relevance_judgments prepare --annotator R01 | ConvertFrom-Json
$reviewBase = "judgments/" + $reviewInfo.collection_id + "/R01/"
$templatePath = Join-Path '.local_corpus' ($reviewBase + 'template.json')
$judgmentPath = Join-Path '.local_corpus' ($reviewBase + 'judgments.json')
if (Test-Path -LiteralPath $judgmentPath) { throw 'Preserve existing human judgments' }
Copy-Item -LiteralPath $templatePath -Destination $judgmentPath
# Authorized reviewer edits only decision/grade locally; no article-text notes.
.\.venv\Scripts\python.exe -m tacticscopilot.ai.relevance_judgments validate --file ($reviewBase + 'judgments.json')
# Repeat independently for R02; then compare using both relative local paths:
# python -m tacticscopilot.ai.relevance_judgments compare --left <R01 judgments path> --right <R02 judgments path>
```

## Rights, export and reproducibility

The actual article-specific CC BY review and third-party exclusions from Step
2.2 remain binding. Source metadata still says local processing CONDITIONAL;
scientific status stays REVIEW_REQUIRED. All derived records/representations and
search hits preserve NOT_AUTHORIZED external-AI transmission, omission hashes
and warnings. No new rights conclusion was inferred from public access.

No article text, chunks, derived contexts, vectors or indexes were sent to any
model, external API, reranker, logging/monitoring service or Codex prompt. Only
metadata-only audits, project-authored queries, invented fixtures, code, tests
and this document enter Git. Existing root `.local_corpus` exclusion protects
context artifacts and annotation files; original ignored artifacts are preserved.
No model installation, API-key setup, local generation, new dependency, package
initialization, ignore-rule change or network document retrieval was needed.

Tested Windows PowerShell, Python **3.12.0**, Unicode **15.0.0**, Git
**2.51.0.windows.1**, existing `.venv`, standard library only. **156 offline tests
passed: all 126 prior tests plus 30 new focused tests.** New tests cover literal
metadata/assertions, contexts/representations and identity separation, independent
BM25/TF-IDF/RRF arithmetic, baseline equality, corrupt/missing/mixed artifacts,
rights/locators/status, source filters, malformed queries, text-free responses,
synthetic comparisons, human schema/grades/pairs, disagreement and unjudgeable
handling, offline imports and ignored storage. Real smoke is separate from
offline unittest discovery. Hamzzah's separate tests were not executed here.

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test*.py' -q
.\.venv\Scripts\python.exe -W error -m compileall -q src tests
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m tacticscopilot.ai.corpus_manifest corpus/literature_manifest.json
.\.venv\Scripts\python.exe tests/smoke_contextual.py
git check-ignore -- .local_corpus/contextual/protection-check .local_corpus/judgments/protection-check
git diff --cached --check
```

The new smoke calls the unchanged existing Step 2.3 runner and blocks all
socket/DNS/HTTP/download entry points throughout. It prints metadata only, and
stores its immutable metadata audit locally. Repeated index/ranking identities
are deterministic in this tested environment; wall-clock timings vary. No
cross-platform floating-point byte identity or production retrieval quality is
claimed. Missing or changed cached inputs block processing rather than download.

## Scientific limits and future local-generator interface

DATA remains actual StatsBomb event/UUID evidence; METRIC remains verified
observed-outfield count, nearest camera-observed defender distance and observed
cohort hull area with their existing definitions and units; VISUAL remains
directly observed legitimate panels; LITERATURE supplies study context only.
Neither structural metadata nor retrieved prose identifies unseen defenders,
links anonymous identities across snapshots, supplies continuous tracking,
proves whole-team compactness/pressure/passing lanes or causes of World Cup goals.
Tracking in a paper's scope does not give TacticsCopilot tracking observations.
Missing mathematics and independent scientific review remain material blockers
to broad claims. Unsupported statements require revision, qualification or
rejection. The unresolved benchmark and conditional 22-case pathway are unchanged.

A future **separately authorized local LLM generator** should consume a verified
original chunk and explicitly permitted neighboring document spans through a
trusted local-only interface, with source/version/rights/exclusion/configuration
fingerprints. Output must be a new typed derived record, never original evidence.
Record actual model/version and weight hash/licence, local runtime version,
prompt/template/config/seed fingerprints, input span hashes, actual output hash,
generation time and a support/review decision for each generated assertion.
Generated claims require checks against inspected original spans; no fabricated
page, equation or unsupported finding may enter accepted context. Nondeterminism
must be measured rather than hidden behind a nominal seed. Logging must not
transmit content, and model/third-party rights need explicit review.

That is a documented future contract, not a generator stub, installation or
execution in this step. If local generation is infeasible or unapproved, this
deterministic implementation remains functional independently. Before contextual
generation or grounded answers, collect and adjudicate genuine relevance and
citation-support judgments, assess missing-content bias and freeze a suitable
literature evaluation protocol. Synthetic scores do not replace those decisions.
No LLM contexts, answer generation, validate_evidence, MCP integration, VLM/ReAct,
UI or football benchmark evaluation was implemented. Stop after Step 2.4.
