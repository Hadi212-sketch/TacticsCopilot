# Step 2.8: authenticated local literature evidence

22 October 2026. Repository `Hadi212-sketch/TacticsCopilot`, assigned branch
`hadi/ai-evaluation`, approved starting commit
`f675de78b11f7f79395d6b765014c559a8ab516a`. Fetch/fast-forward-only pull confirmed
that baseline and a clean working tree. CONTRIBUTING, the original three-page
proposal, prior AI contracts and historical audits were reviewed. Hamzzah's
handoff, MCP and metric contracts were inspected through his remote Git branch;
no implementation was integrated.

This is a working **local literature adapter**, not an answering system, semantic
entailment engine or registered MCP tool. It authenticates original citation
metadata against the cached corpus before constructing the Step 2.7 registry.

## JATS compatibility correction

The old `evidence_contracts.locator` accepted section chains ending in a section,
paragraph or title, but rejected the genuine locator
`article/body/sec[2]/list[1]/list-item[2]/p[1]`. The actual `jats-body-v1` extractor
recurses through `sec`, `list` and `list-item` containers, emits paragraph
locators, and emits only `title[1]` immediately under a section. Sibling indices
count elements of the same tag in their original parent, including excluded
elements; they are not renumbered after extraction.

The corrected syntax has exactly the `article/body/` prefix, zero or more
indexed `sec/list/list-item` containers, and an indexed `sec` or `p` terminal,
or `sec[n]/title[1]`. Indices use positive canonical ASCII decimal integers.
Containers may nest as the existing walker supports; this is not general XPath
support. Unknown tags, paragraph ancestors, terminal lists, root/list titles,
title indices other than one, zero/leading-zero/negative/non-ASCII indices,
wildcards, attributes and traversal are rejected. Original element IDs and paths
are preserved. Physical/printed page fields remain null; no page mapping exists.

Syntax cannot establish that an element exists. The corpus gate independently
re-extracts the XML and reconstructs exact chunk locators; registry resolution
also requires literal membership in that original chunk. Both checks remain.
All **87 chunks / 182 locator occurrences**, including the one nested-list
occurrence, passed the corrected contract **before adapter construction**.
No extracted document, chunk, extractor or chunker was modified.

## Trusted evidence and pins

`literature_evidence_adapter.py` provides:

- `TrustedLiteratureCorpus(repository_root)`: a host-configured handle tied to
  one authenticated corpus binding and the existing audited baseline index.
- `evidence(chunk_id)`: a copied metadata-only original LITERATURE record.
- `registry_for(references)`: a registry containing only explicitly cited known
  original IDs and pins reconstructed from authenticated corpus inputs.
- `search_tactical_literature_local(...)`: citation-safe local search.
- `validate_local_literature_claim(claim, trusted_corpus)`: authentication followed
  by the unchanged Step 2.7 kernel verdict.

The root is trusted application configuration, never a model-supplied path.
There is no parameter for accepting proposed records, pins, arbitrary URLs or
replacement hashes. `verify_corpus` runs before construction and every operation.
It checks actual original bytes/receipt/licence/edition, manifest/source snapshot,
re-extracted normalized text, exact Unicode slices, regenerated chunks,
configuration fingerprints and the complete exclusion ledger. A changed binding
fails closed. Extra historical derivatives are preserved and never selected.

The adapter projects the gate's original chunks into closed Step 2.7 evidence
records. Pins are canonical SHA-256 values recomputed from those authenticated
projections, independently of any AI claim, search hit or caller-proposed record.
`EvidenceRegistry` then validates each record against that authority. This is
local file/implementation trust, not a publisher signature or protection against
an attacker who can replace the trusted repository, code and audits together.

Each record retains verified title, ordered authors, year, DOI, canonical URL,
edition, original/normalized/chunk-text hashes, original chunk ID, half-open
Unicode offsets, actual XML locators, manifest/source-snapshot/extractor/chunker/
exclusion fingerprints, per-source mathematical omission count, rights and
scientific warnings. Its content kind is always `ORIGINAL_CHUNK`, derivation
`ORIGINAL_REVIEW_REQUIRED`, with no derived-record hash. The closed kernel rights
projection retains CC_BY_4_0 / CONDITIONAL / NOT_AUTHORIZED. Full reviewed rights,
licence evidence and other source qualifications remain in the authenticated
source snapshot; search additionally returns project-authored rights/limitations
metadata. Source prose and generated context are absent from evidence records.

## Corpus scope and exclusions

| Cached original source | Chunks | Omitted mathematical paragraphs |
| --- | ---: | ---: |
| `casal2016-defensive-performance` | 19 | 3 |
| `fassmeyer2021-situation-labeling` | 25 | 31 |
| `martens2021-space-control` | 20 | 29 |
| `welch2021-collective-states` | 23 | 17 |
| Total | 87 | 80 |

The original Step 2.2 editions and article-specific CC BY processing review are
unchanged. Bauer remains skipped with HTTP 406, without retry. Eusebio 2026 and
Forcher 2023 remain NC/ND metadata-only; both Forcher 2024 records remain restricted
metadata-only; the StatsBomb viewer article remains metadata-only with UNKNOWN
reuse. Structural contexts and all eight frozen LLM contexts are excluded from
original research evidence. Historical pilot results remain two mechanically
guard-passing, six rejected, zero unavailable; all human reviews remain pending.

## Search and claim contracts

The default search mode is BM25; TFIDF_LEXICAL_VECTOR and HYBRID delegate exactly
to the original Step 2.3 index and ranking mathematics. Unsupported modes fail
explicitly. Step 2.4 structural ranking remains separately available through its
existing interface; it is deliberately not an adapter mode in this milestone.
The adapter does not create an index, add pseudo-documents or alter statistics.

Search reauthenticates before ranking and again afterward. Every ranked chunk
must resolve to the original authenticated catalog. Citation fields returned by
the index are compared with that catalog, never accepted as authority. Responses
contain rank/score/components, original identities, bibliography, locators,
fingerprints, rights, warnings and ready-to-use exact evidence references.
Context/source text, quotations, headings, vectors, prompts and image data are
not returned. No query text is echoed. Empty/OOV queries yield NO_MATCH. Invalid
input or missing/corrupt corpus/index raises a content-free error; no alternative
paper, cached edition or partial-success citation is substituted.

A literature claim uses the original `tacticscopilot-claim-v1` closed schema:
kind LITERATURE_CONTEXT, scope LITERATURE_CONTEXT_ONLY, explicit source/chunk
target, bounded proposed statement, and explicit evidence references selecting
actual locators. Search does not populate a claim statement. The integration
resolves only those explicit original IDs and invokes `validate_claim` unchanged.

An authentic irrelevant citation is TRACEABLE_SEMANTIC_REVIEW_REQUIRED, never a
verified scientific fact. Fabricated pages, substituted locators/fingerprints,
wrong editions or wrong target identities are INVALID_PROVENANCE. A genuinely
missing reference is INSUFFICIENT_EVIDENCE. Malformed claims follow the unchanged
kernel's invalid-provenance result; non-literature requests are outside this API.
The validator does not retrieve alternative evidence or infer wording support
from BM25, TF-IDF, reciprocal rank or terminology overlap.

No new source-text accessor was necessary. The pre-existing baseline
`resolve_local_text` remains restricted trusted-local Python and revalidates the
corpus/index; it is not exposed through this adapter, MCP or an external model.
Metadata-safe serialization does not authorize forwarding source-derived content
to an external AI. All source/chunk processing remains local and NOT_AUTHORIZED
for external-AI transmission.

## Verification and reproducibility

The metadata-only audit is `corpus/authenticated_literature_adapter_audit.json`.
It records source hashes, catalog/pin fingerprints, fixed queries by ID,
per-mode match counts/diversity/timings, exact-reference checks and negative
controls. No original text, generated context, human label or prompt is included.
The six fixed project-authored queries cover transitions, labeling, space,
collective states, unsupported unseen-player/tracking assertions and an OOV
negative control. They are smoke checks, not independent relevance judgments.

Every original locator resolves against the authenticated registry. Five real
citation integrations cover all four sources plus the nested-list chunk;
20 controlled page/hash/chunk/missing-citation negatives have independently
specified outcomes. Each of the 18 query/mode combinations repeats with identical
safe responses and matches the unchanged baseline ranking/scores/components.
Unsupported-tracking questions may retrieve lexical matches: their evidence
still requires semantic review. No retrieval accuracy is inferred from this.

Actual smoke: **PASS**, with 96 returned citation-reference checks and all four
sources appearing across top-three results. In the query order above, all modes
have positive candidate counts **32 / 15 / 25 / 17 / 10 / 0**. The unsupported
tracking control therefore returns matches, never proof; the OOV control returns
NO_MATCH. Mean query seconds including repeated corpus/index authentication were
**2.578 BM25 / 2.169 TF-IDF / 2.167 hybrid** in this run. Concurrent test activity
and filesystem overhead affect timings. These are not retrieval-quality scores.

The unchanged corpus binding is
`0fa1d4448337d0d475c08b3c90b3e73e4417559b39faa63b9c8179fe0d4224eb`.
The new metadata evidence catalog fingerprint is
`f3a1958ca84e6dcbd2ff2de78fdef568e6c9e2e9cd2339c426037931382aac0c`;
its authenticated pin-map fingerprint is
`fce5ba2be56ecbee58b06a76addc27cdd773f092201f926ea243dd709ca87875`.
Neither is a new lexical index identity or scientific verification certificate.

All **311 offline tests passed** in 195.620 seconds: 279 preserved existing tests
plus 32 new synthetic cases. Compilation with warnings-as-errors, dependency
verification and the ten-source offline manifest validator passed.
Invented JATS bodies exercise the real gate in isolated test repositories with
independently known spans and metadata. Tests cover the locator regression,
pin authority, original/derived separation, immutable returned records, mixed
editions, corrupt originals, changed offsets/hashes/DOI/source snapshots/rights,
fabricated locators, irrelevant claims, missing sources, unchanged ranking,
source filters, no-match and source-free stdout/responses. Network, download and
model-inference entry points are blocked. No real paper text is a test fixture.

Cached smoke reruns the relevant Step 2.7/2.6/2.4/2.3 checks. It preserves all
131 pre-existing local artifacts byte-for-byte, including both retrieval indexes,
both pilot indexes, frozen records and private review packets. Twenty-four
historical baseline responses, 420 independent contextual score comparisons and
72 frozen pilot ranking/score rows remain unchanged. Previous tracked audits
retain their original implementation fingerprints; the locator file has a new
fingerprint recorded in this step's audit. No retrieval-index identity changes.

Tested Windows PowerShell, Python 3.12.0, pip 23.2.1, Git 2.51.0.windows.1.
Standard library only; no dependency, package initialization or ignore changes.
All originals, indexes, packet files and smoke snapshots remain under ignored
`.local_corpus`. This adapter writes no content or cache files.

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test*.py' -q
.\.venv\Scripts\python.exe -W error -m compileall -q src tests
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m tacticscopilot.ai.corpus_manifest corpus/literature_manifest.json
.\.venv\Scripts\python.exe tests/smoke_literature_adapter.py
git diff --cached --check
```

Example host-side Python use, metadata only:

```python
from tacticscopilot.ai.literature_evidence_adapter import (
    TrustedLiteratureCorpus, search_tactical_literature_local,
    validate_local_literature_claim,
)
corpus = TrustedLiteratureCorpus(".")  # trusted repository root
citations = search_tactical_literature_local(
    "defensive transitions", mode="BM25", top_k=5, trusted_corpus=corpus)
# A separately supplied properly typed literature claim may cite references
# from citations. Its wording is never automatically supported by search.
# verdict = validate_local_literature_claim(claim, corpus)
```

## Remaining review and integration requirements

Real-corpus relevance accuracy, citation entailment and human context faithfulness
remain NOT_EVALUATED. The corpus is an incomplete four-paper prose subset; missing
equations/tables/figures and 80 omitted paragraphs limit interpretation. No source
or context becomes VERIFIED. DATA/METRIC/VISUAL/LITERATURE remain separate.
Literature cannot establish absent unseen defenders, anonymous identity, continuous
movement, whole-team compactness, pressure absence or causes of a World Cup event.
No benchmark thresholds, labels or the unresolved 22-case pathway changed.

Before MCP registration, separately review host-only trust-root configuration,
bounded schemas, safe errors/serialization and tool transport. The model must
never supply pins, paths, arbitrary evidence records or citation hashes as trust
authority. Before local answering, define claim extraction and prose checking,
collect genuine relevance/support judgments, address omitted-evidence bias and
retain qualification/abstention for semantically unverified claims. Independent
human review of the frozen pilot remains outstanding. No generator, new inference,
football adapter, MCP registration, VLM/ReAct, UI or branch integration was added.
Stop after Step 2.8 for independent review.
