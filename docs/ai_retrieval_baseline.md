# Local literature retrieval baseline - Step 2.3

Verified 21 October 2026 on `Hadi212-sketch/TacticsCopilot`, branch
`hadi/ai-evaluation`, starting from approved Step 2.2 commit
`ba232578ba8af3026f061b73f33daf99c3b18c71`. Fetch and fast-forward-only pull
found no subsequent advancement; the starting working tree was clean. README,
CONTRIBUTING, the Step 2.1/2.2 manifest, code, tests, documentation and machine
audit were inspected. Hamzzah's handoff, MCP and metric contracts were read from
`origin/hamzzah/data-mcp` without integration. Baseline remote `main` is
`5032c6edcce870e93366722420b07fb29e8ad013`; Hamzzah is
`11eae960274c2e208d9fce8b9ba07a7478a7147c`.

This implements local passage ranking and synthetic retrieval evaluation. It
does not generate answers, contextual descriptions or semantic embeddings.

## Exact corpus, rights and reconciliation

The existing [Step 2.2 audit](../corpus/local_ingestion_audit.json) selects four
specific publisher-deposited published JATS editions from the local cache.
No acquisition or licence broadening occurred in this step. Actual article-meta
licence/identity is rechecked against the cached original XML, not inferred from
the publisher name or an HTTP address. Step 2.2's article-specific CC BY 4.0,
attribution/change-notice and third-party exclusion review still governs this
restricted local prose use. Original notices remain locally with each receipt.

| Source | Original SHA-256 | Normalized SHA-256 | Chunks | Omitted research paragraphs |
| --- | --- | --- | ---: | ---: |
| Casal | `66b87cfda70d0a6f943d47d2be910222c85df0205ece64a18e171663ec5162ce` | `08040ac09c1bcf748eb325d948d25214be950225a695cf8c74de25ce81a095c6` | 19 | 3 |
| Fassmeyer | `49603caca2cf7eea4b0e34362b2bf9ba2af0e1f40b219589c5304d5473086aa1` | `b436bf974ea12045af26d64c2483f54b5ba9778ee256a2a0a40d5aa708ab8e63` | 25 | 31 |
| Martens | `19937c6c231241bb40bddbce346daa6e2f4e8b713e3b3f24c7b12dc4f14ad25d` | `a98d434088b3a6c528dd2aac1c4f5dce9cb1d7fd5524296c05cfba33ceaf68bf` | 20 | 29 |
| Welch | `3fc5fcfb4ebcde1db1db66450eea78fd5ca555f75a4138618e2655ded6472253` | `e4647f1c53e6ab3715946f2803ea7a3c07e98c6b8cd4f532db4fdd739125a345` | 23 | 17 |

All **87 chunks**, **92,674 retained characters**, **128 paragraphs**, **61
sections**, original/normalized hashes and chunk-ID-list hashes reconcile with
that audit. All four remain **REVIEW_REQUIRED**. The **80 omitted mathematical
paragraphs**, plus omitted equations, tables, figures and references, materially
limit contextual interpretation. They are not searchable and were not repaired.
No independent human scientific review of the remaining prose is claimed.

Bauer remains the recorded **HTTP_406** skip; it is not retried, substituted or
indexed. The two NC/ND sources, two restricted sources and StatsBomb article
with UNKNOWN reuse rights remain metadata-only. Their full texts are never
opened by the loader. No original or derived source file changed during smoke
verification, including earlier local development derivatives.

`CONDITIONAL` remains conditional; it is not an unrestricted grant. Every source
and result retains **NOT_AUTHORIZED** for external-AI transmission. No source
document, passage, vocabulary, lexical vector, snippet or index may be sent to
an external AI provider. There were no network calls or model downloads.

## Integrity gate and index schema

`retrieval_index.verify_corpus(root)` loads the validated manifest and the exact
four audit-selected derived directories. It checks the approved acquisition
version/review, actual raw byte hash, source snapshot, manifest and route/policy
fingerprints, timestamp, MIME, DOI/title/ordered authors/year, article edition
and article-specific licence through the existing cache validator. Cache misses
are errors; `allow_network=False` is unconditional in this adapter.

The current reviewed extractor regenerates each complete document from its
verified original. Canonical JSON equality checks every block, actual section
hierarchy/element locator, normalization/configuration, rights, warning and
complete exclusion ledger. The exact normalized UTF-8 file must agree too.
The original default chunker then regenerates the entire ordered chunk list;
canonical equality verifies all text slices, Unicode offsets, IDs, hashes,
configuration, locators, citation metadata and inherited uncertainty. Unexpected,
missing, duplicated, malformed, quarantined or mixed-version chunks fail closed.
Nothing is silently deleted to improve scores.

The ignored artifact `.local_corpus/indices/<index_id>/index.json` contains:

- Schema/implementation version and exact tokenizer/configuration.
- Manifest and Step 2.2 audit byte fingerprints; exact source/edition set.
- Original/normalized/receipt/exclusion/chunker/extractor fingerprints and a
  hash of every complete ordered chunk record, including all chunk IDs.
- SHA-256 fingerprints of the retrieval and underlying validation source files.
- Sorted term postings, term/document frequencies, lengths, mean length,
  TF-IDF IDFs and normalized sparse vectors keyed by exact chunk IDs.
- `index_id`: SHA-256 of the entire canonical payload before adding that ID.

No build/search timestamps or timings enter the index ID; the original
acquisition timestamp remains part of its provenance binding. Every search, load and trusted
text access reruns the corpus gate and reconstructs the expected index payload.
Canonical equality with the stored index detects changed statistics or provenance.
Existing handles fail closed on drift. Rebuilding an unchanged corpus/configuration
produces the same ID/bytes; a changed retrieval configuration gets another immutable
directory. Changed source/manifest/extraction provenance needs its own review and
matching approved audit before it can build. There is no automatic cache refresh.
Older derived directories are preserved and ignored, rather than mixed in.

Hashes detect divergence from this trusted Git/audit/cache chain; they cannot
authenticate an adversary who replaces every trust anchor. Revalidating XML is
mechanical provenance verification, not an independent scientific judgment.

## Ranking definitions

`unicode-word-v1` applies Unicode NFC, then casefold, then regex `[^\W_]+`.
It retains Unicode letter/digit runs, splits underscores/hyphens/punctuation,
and splits decimal punctuation into separate terms. Unicode database version
15.0.0 is fingerprinted. There is **no stopword removal, stemming, synonym
expansion or neural representation**. Query term frequency is binary in every
mode; repeated query terms do not increase weight. Out-of-vocabulary terms are
discarded, including when normalizing the query vector.

For N chunks, df(t) chunks containing term t, document length dl and mean avgdl:

```text
BM25_IDF(t) = ln(1 + (N - df(t) + 0.5) / (df(t) + 0.5))
BM25(q,d) = sum over unique in-vocabulary query terms:
  IDF(t) * tf(t,d)*(k1+1) / (tf(t,d) + k1*(1-b+b*dl/avgdl))
defaults: k1=1.2, b=0.75

TFIDF_IDF(t) = ln((N+1)/(df(t)+1)) + 1
document weight = raw term count * TFIDF_IDF(t)
query weight = binary term presence * TFIDF_IDF(t)
score = dot product of L2-normalized sparse document/query vectors
mode label: TFIDF_LEXICAL_VECTOR

HYBRID(q,d) = sum over the two positive component rankings:
  1 / (60 + component_rank(d))
```

RRF uses both complete positive-score rankings before top-k truncation; missing
components contribute zero. No fusion-depth cutoff or query-specific tuning.
Scores sort descending, with exact chunk ID ascending for ties. Statistics
remain global under a source filter; component ranks/fusion are recomputed among
the eligible filtered candidates. Empty documents/vectors and absent terms score
zero. Only positive-score matches are returned. Zero scores never pad a result.

The three supported modes are **BM25**, **TFIDF_LEXICAL_VECTOR**, **HYBRID**.
No reranker was implemented; `HYBRID_RERANKED` is explicitly rejected. Parameters
were fixed before evaluation and were not tuned on synthetic or real answers.
`LexicalEngine` exposes pure mathematics for invented test documents; it grants
no corpus approval. Real searches must use the provenance-gated adapter.

## Search and citation boundary

```python
from tacticscopilot.ai.retrieval_index import build_index, search_literature
index = build_index(repository_root)  # cached inputs only; creates ignored index
result = search_literature("defensive organization", "HYBRID", 5, index=index)
# Optional filter: source_ids=["casal2016-defensive-performance"]
```

`top_k` must be an integer from 1 to 100 (not Boolean). Query must be text of at
most 2,000 code points without non-whitespace control characters. Source filters
must name unique eligible indexed sources. Invalid requests raise content-free
`RetrievalError`; failed provenance returns structured `UNAVAILABLE`. Empty/OOV
queries return structured `NO_MATCH`, not fabricated supporting evidence.

Standard responses contain rank/score/component scores and ranks, exact source/
chunk ID, bibliographic title/subtitle/authors/year/DOI/canonical URL, actual
edition/URL, source-grounded XML element locators and section key, half-open
Unicode offsets, original/normalized/text/manifest/source/config/exclusion
hashes, complete manifest rights, source limitations/extraction warnings,
claim-scope flags, inherited warnings and REVIEW_REQUIRED status.

They contain **no passage text, snippets, article-derived section headings,
original XML, licence-body extracts, term vocabulary or vectors**. Manifest
bibliographic/rights/limitation notes are project-authored metadata, not article
passages. Locators identify real XML elements; all page indices/labels remain
null. Standard metadata serialization does not authorize transmitting content.

The separately named `index.resolve_local_text(chunk_id)` is trusted local
Python access only. It rechecks the entire corpus/index and exact span contract
before returning the original normalized chunk text. It is not registered with
MCP, a model SDK, web server or external service. No model-facing text export is
implemented. Citation IDs retain the Step 2.1/2.2 contract:

```text
source_id:normalized_document_sha256:start-end:chunker_config_sha256
```

Future claim citations should reference `LITERATURE:source_id#chunk_id` and a
verified original locator/DOI. Retrieved rank is not evidence of entailment.
Overlapping chunks are not independent studies or independent corroboration.

## Synthetic evaluation and real smoke

`retrieval_evaluation.ranking_metrics` implements binary Precision@k (denominator
k even for short output), Recall@k (all positively judged chunks), reciprocal
rank across the full returned ranking, and graded nDCG@k with gain `2^grade-1`
and discount `log2(rank+1)`. Macro mean reciprocal rank is MRR. Zero-relevance
queries contribute zero to all four metrics, including recall/nDCG, and remain
in the macro denominator. Empty rankings score zero; duplicate ranked IDs,
negative/non-integer judgments and invalid k are rejected. Query coverage and
no-match behavior are reported separately, with actual elapsed query timings.

The tracked [synthetic fixture](../tests/fixtures/synthetic_retrieval.json)
contains eight wholly invented short documents and eight predeclared queries:
counterpressing, spatial positioning, defensive organization, pressure, partial
visibility, continuous-tracking limitations, an unsupported event-cause question
and unrelated astronomy. Graded relevance was written before execution from the
invented example meanings. Six queries have relevant documents; two have none.
The same fixture/labels are used unchanged across all modes. These are closed
synthetic labels, not human judgments on academic articles.

| Mode | Precision@3 | Recall@3 | MRR | nDCG@3 | Coverage | No match | Zero-gold false matches |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BM25 | 0.333333 | 0.687500 | 0.750000 | 0.723772 | 7/8 | 1 | 1 |
| TFIDF_LEXICAL_VECTOR | 0.333333 | 0.687500 | 0.750000 | 0.723772 | 7/8 | 1 | 1 |
| HYBRID | 0.333333 | 0.687500 | 0.750000 | 0.723772 | 7/8 | 1 | 1 |

Identical aggregate scores on this tiny fixture do not demonstrate method
equivalence or a hybrid improvement. The unsupported-cause control retrieves
related vocabulary despite having no relevant answer. Lexical matching is not
an answerability or causal-validity detector. The astronomy control has no match.
Missing one related positive for defensive organization illustrates incomplete
lexical recall. We retained these failures rather than changing labels/parameters.

`tests/smoke_retrieval.py` runs eight fixed researcher-written questions on all
three real-corpus modes, including the same unsupported-observation categories.
It builds/reloads/rebuilds the index, repeats every query, validates citation/
rights metadata, and separately tokenizes/counts terms to recompute ranking
arithmetic. All **210 component-score comparisons** passed at 1e-12 tolerance;
BM25/TF-IDF top-five order and hybrid fusion values also agree independently.
Every source file hash before/after matched. Network/download entry points are
blocked for the entire smoke run. No passage or vocabulary is printed.

All three modes return matches for seven of eight queries, no match for
astronomy, and cover all four sources across their top-five outputs. Every
repeated complete metadata response/ranking is identical. The five ordinary
topic queries provide plausible bibliographic coverage of transitions,
organization, space/control, pressure and collective states. This assessment
uses source topics/identity only; scientific passage relevance and citation
entailment have not been judged. Both unseen-defender and continuous-tracking
controls can match contextual literature and remain explicitly unsuitable for
event-level proof.

The [metadata-only machine audit](../corpus/retrieval_baseline_audit.json) records
full source/config/index hashes, per-query match counts, source diversity,
ranking/response hashes, timings and complete synthetic rankings/metrics.
**Real-corpus retrieval accuracy: NOT_EVALUATED.** There are no human real-corpus
relevance judgments; these queries are a smoke check, not an independent gold
benchmark. They were not generated from retrieved passages.

Measured index ID:
`368a2e60cf147571960562022113021f5d225a9d12f313e0ca54dc7cf450720d`.
Initial validation plus build took **993.949 ms**. Mean query times below include
complete corpus/index revalidation and ranking, in the actual recorded run;
concurrent local test activity and filesystem overhead affect these timings.
Synthetic timing excludes corpus validation and was approximately 0.02-0.03 ms.

| Mode | Mean real query ms | Matches/queries | Distinct sources across top-five outputs |
| --- | ---: | ---: | ---: |
| BM25 | 739.258 | 7/8 | 4 |
| TFIDF_LEXICAL_VECTOR | 620.845 | 7/8 | 4 |
| HYBRID | 555.804 | 7/8 | 4 |

Positive candidate counts (before truncation) are the same for the three modes:
transition **40**, organization **28**, space **38**, pressure **13**, collective
states **25**, unseen-defender control **73**, tracking control **86**, astronomy
**0**. These are lexical matches, not counts of relevant supporting passages.
Casal dominates transition/organization top results; Martens dominates space;
Martens/Welch cover pressure/collective topics. Fassmeyer appears in negative
controls, with no top-five hit for the five ordinary queries. Four-source
diversity across all queries therefore does not demonstrate balanced useful
coverage. The broad negative-control match sets expose the limits of unstemmed,
stopword-free lexical matching; no semantic rejection is claimed.

## Local storage, tests and reproduction

Only `.local_corpus/indices/<index_id>/index.json` and metadata-only ignored audit
files are added locally. Existing originals, receipts, normalized files, chunks
and older derivatives remain untouched. The existing root `.gitignore` already
protects this directory; no ignore/dependency/package-initialization changes
were necessary. `LocalCorpusStore` checks Git exclusion, tracked-file absence,
path containment, symlinks/junctions and immutable writes. Index artifacts contain
article-derived terms, so they remain local even without paragraph strings.

Tested: Windows PowerShell; existing project `.venv`; Python **3.12.0**, Unicode
**15.0.0**, Git **2.51.0.windows.1**. Standard library only. Syntax compilation
with warnings-as-errors, manifest validation and `pip check` passed.

**126 offline tests passed: 90 preserved tests plus 36 new retrieval/evaluation
tests.** Independent hand-worked BM25 length/term calculations, TF-IDF weights/
cosine, disagreeing RRF components/ties and graded metrics are covered. Synthetic
repositories exercise actual receipt/document/chunk/index gates, corruption,
rights/config/version drift, missing/quarantined text, scope/limits, immutable
storage, metadata-only exports and deterministic reuse. Fresh imports and all
tests block socket/DNS/HTTP/download entry points. Hamzzah's separate 414 tests
were not run or claimed as local tests.

From the repository root:

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test*.py' -q
.\.venv\Scripts\python.exe -W error -m compileall -q src tests
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m tacticscopilot.ai.corpus_manifest corpus/literature_manifest.json
.\.venv\Scripts\python.exe tests/smoke_retrieval.py
git check-ignore -- .local_corpus/indices/protection-check
git diff --cached --check
```

The smoke prints metadata only and stores its immutable audit under ignored
local storage. It has no download flag. A missing corpus blocks this step;
separately authorized Step 2.2 acquisition/review is needed before retrying.
Timing fields naturally vary; index identity, statistics, rankings, response
hashes and synthetic non-timing metrics reproduce in this tested environment.
No cross-Python-version floating-point byte-equality guarantee is asserted.

## Scientific boundaries and next reviewed work

DATA evidence remains actual StatsBomb records/event UUIDs; METRIC evidence is
the deterministic observed-outfield count, nearest camera-observed defender
distance and observed-cohort hull area with their original source-coordinate
units; VISUAL evidence is directly shown legitimate observed-only panels;
LITERATURE evidence provides study context and methodological cautions.

These outputs do not measure whole-team compactness, prove universal pressure
or an open passing lane, identify unseen players, reconstruct trajectories,
provide continuous tracking, or establish causes of a defensive failure. A
paper's complete tracking methodology does not create missing observations in
our snapshots. Unsupported claims must be revised, explicitly qualified or
rejected. The 4 strict passes, 17 hypothetical passes and conditional 22-case
pathway remain unresolved research counts, not a human-validated benchmark.

This baseline is ready for independent implementation/provenance review. Before
grounded answers, obtain human relevance and citation-entailment judgments on
the real prose subset, assess omission bias and improve source coverage through
separately approved extraction/rights work. Measure retrieval against frozen
judgments without tuning on final tests. Context-Aware RAG requires a separate
audit of any proposed contextual generator, permitted processing location,
model/rights decisions, original-vs-generated text boundaries, versioned
enrichment records and matched retrieval comparisons. Generated context must
never overwrite original source spans or become a fabricated citation.

Only after those reviews should citation-grounded answer generation be designed
with per-claim support/qualification/rejection and separate evidence types.
External AI remains unauthorized. No contextual generation, embeddings, LLM
answers, `search_tactical_literature`, `validate_evidence`, MCP integration,
VLM/ReAct, UI or football benchmark evaluation was implemented. Stop at Step 2.3.
