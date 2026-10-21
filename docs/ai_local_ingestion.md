# Local literature ingestion and chunking - Step 2.2

Verified **21 October 2026** on `Hadi212-sketch/TacticsCopilot`, branch
`hadi/ai-evaluation`, starting from approved commit
`48b99e93cfceaa386481880bcc73bab58c8a95b8`. Fetch and fast-forward-only
pull completed; the starting working tree was clean. README, CONTRIBUTING,
the complete Step 2.1 documentation/manifest/validator/tests and Hamzzah's remote
handoff, MCP and panel-metric contracts were reviewed. No branch integration.
Remote baseline main: `5032c6edcce870e93366722420b07fb29e8ad013`;
Hamzzah: `11eae960274c2e208d9fce8b9ba07a7478a7147c`.

## Scope, rights and actual source decisions

This implements controlled local acquisition, conservative JATS prose extraction,
deterministic character chunking and independent mechanical smoke checks. It is
not a production RAG corpus or a claim that scientific extraction is complete.

Only the five approved CC BY candidates can enter acquisition. The Step 2.1
manifest and its `CONDITIONAL` processing and `NOT_AUTHORIZED` external-AI
states remain unchanged. Ingestion additionally checks actual document DOI,
title, ordered authors, publication year, published research-article type,
reviewed article-version and article-specific CC BY 4.0 licence references.
Editor groups are excluded from the author comparison. Names/titles compare
after NFC, case and punctuation normalization; no authors or titles are guessed.

For four sources the chosen edition is publisher-deposited **published JATS in
the PMC archive**, delivered through the authoritative Europe PMC REST API.
This archive representation is not claimed byte-identical to the publisher PDF.
The API routes were explicitly reviewed in this step; the original manifest's
PDF/HTML URLs are preserved. No automatic mirror discovery occurs.

| Source ID | Reviewed route and rights decision | Actual outcome |
| --- | --- | --- |
| `bauer2021-counterpressing` | [Publisher article](https://link.springer.com/article/10.1007/s10618-021-00763-7), article-specific Rights and permissions: CC BY 4.0, third-party exceptions. | GET returned **HTTP 406**. No original or chunks stored. No alternate host, browser-cookie workaround or mirror used. HTML/PDF extraction is not implemented; a future accessible HTML response would still require a separately reviewed extractor. |
| `casal2016-defensive-performance` | [PMC5968892 JATS](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5968892/fullTextXML). Actual `article-meta/permissions/license` links CC BY 4.0; DOI/title/authors/year verified. | Processed locally; prose only, REVIEW_REQUIRED. |
| `fassmeyer2021-situation-labeling` | [PMC8595941 JATS](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8595941/fullTextXML). Actual article copyright/licence and textmining licence reference identify CC BY 4.0; published article-version 1. | Processed locally; prose only, REVIEW_REQUIRED. |
| `martens2021-space-control` | [PMC8322620 JATS](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8322620/fullTextXML). Actual article copyright/licence and textmining licence reference identify CC BY 4.0; published article-version 1. | Processed locally; prose only, REVIEW_REQUIRED. |
| `welch2021-collective-states` | [PMC8143424 JATS](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8143424/fullTextXML). Actual article permissions link CC BY 4.0; DOI/title/authors/year verified. | Processed locally; prose only, REVIEW_REQUIRED. |

This is **four working sources out of five candidates, one explicit access
failure**. All four provide substantial genuine research prose for a later
restricted local retrieval prototype; numerical/mathematical completeness and
independent scientific interpretation remain unresolved.

The [Europe PMC copyright policy](https://dev.europepmc.org/Copyright) distinguishes
free access from reuse and directs automated downloads to its approved REST/OAI/
SOAP/bulk services. We used the REST API for four specific reviewed records,
not site scraping or a bulk collection. [API documentation](https://europepmc.org/RestfulWebService)
and [help](https://europepmc.org/help) identify open-access full-text XML.
[PLOS's TDM policy](https://plos.org/text-and-data-mining/) specifically supports
mining and makes its XML available through PMC. Publisher/deposited licence
notices, rather than a general website licence, govern each article. The
[Frontiers terms](https://www.frontiersin.org/legal/terms-and-conditions) also
require compliance with the relevant content licence; article-specific JATS
notices were inspected because some publisher pages were intermittently slow.

CC BY conditions include attribution, retaining licence/copyright notices and
identifying transformations. Full bibliographic metadata, the original notice,
licence text/URL and transformations stay with every local document/chunk.
No separately licensed `attrib`/permissions elements were found in the inspected
article bodies. Figures, tables, captions, formulae, footnotes, supplementary
material and any separately attributed/licensed or unsupported inline material
are excluded regardless; no images, supplements or linked datasets are fetched.
An unknown actual licence or unexpected edition fails closed before storage.

These five sources remain **metadata-only, unprocessed and unrequested**:

- `eusebio2026-offensive-transitions` and `forcher2023-rest-defense` (NC/ND).
- `forcher2024-compact-organization` and `forcher2024-defensive-pressure` (restricted).
- `statsbomb2021-freeze-frame-viewer` (UNKNOWN reuse rights).

The receipt's `APPROVED_CC_BY_PROSE_ONLY` records this execution-specific local
processing review. It does not change the manifest licence state, authorize an
external recipient or waive third-party rights. All external-AI transmission
remains `NOT_AUTHORIZED`. No embedding, transcription, OCR, LLM, VLM or cloud
document-processing service was used. Only approved HTTPS GETs retrieve source
documents; there are no content uploads.

## Implemented functions and acquisition controls

- `document_ingestion.py`: `reviewed_source`, `validate_url`, `download`,
  `LocalCorpusStore` and `acquire`.
- `document_extraction.py`: `inspect_article`, `normalize`, `extract_document`
  and `validate_document`.
- `document_chunking.py`: `ChunkConfig`, `chunk_document`, `validate_chunks`.
- `local_corpus.py`: `process_source`, `run_corpus` and the metadata-only CLI.

`acquire` loads the validated manifest and accepts a source ID, not a URL.
Only exact reviewed routes on `www.ebi.ac.uk` or `link.springer.com` are valid.
All redirects are currently unapproved and rejected before following a Location,
even to another path on an allowed host. Credentials, HTTP, arbitrary ports,
query additions, fragments, mirror URLs and user-supplied policies are rejected.
No cookies, authentication or environment proxy is used by the downloader.

Defaults are **10 MiB**, **25 seconds per blocking operation** and **60 seconds
elapsed budget**. The elapsed deadline is checked between reads; a final blocking
read can take up to its operation timeout beyond that budget. It is not a hard
wall-clock process timeout. Status must be 200, media type XML for a JATS route,
UTF-8 when a charset is declared, and uncompressed identity transfer. Empty,
oversized, partial, length-mismatched, failed and unexpected-media responses
are rejected without saving article bytes or echoing server bodies.

Original SHA-256, actual UTC retrieval timestamp, byte count, resolved URL/media,
source/manifest/policy fingerprints, acquisition version and actual identity/
rights findings are recorded in an immutable receipt. A source's first successful
reviewed acquisition is pinned. Subsequent runs recheck receipt, byte hash,
metadata, licence and policy before cache reuse, without a network request.
Corruption, orphan originals, missing provenance or manifest/policy drift block
reuse and replacement. There is no automatic refresh: a new edition requires a
new explicit review. The existing version and its provenance are never overwritten.

## Extraction, normalization and locators

The only implemented format is **JATS/XML**. HTML, PDF, OCR and malformed XML
are explicitly rejected. No PDF dependency is necessary. UTF-8 is decoded
strictly; entity declarations and unreviewed manuscript/version types are rejected.
The parser does not fetch an external DTD or any linked asset.

Extraction starts at the actual `article/body`, not front matter, abstract,
navigation, recommendations or the bibliography. Actual section titles, nested
hierarchy, body paragraphs and list-item paragraphs retain document order.
Exact XML element paths such as `article/body/sec[1]/p[1]` and original element
IDs provide locators. Page indices and printed page labels are always null:
these XML routes supply no verified page mapping. No page numbers are generated.

Normalization `nfc-whitespace-v1` applies Unicode NFC and collapses existing
whitespace within each element, then joins retained blocks with exactly two LF
characters. No spelling changes, stemming, dehyphenation, numeric conversion or
model enrichment occurs. Decimal punctuation, signs and scientific terminology
are retained. Raw-element text hashes, normalized block hashes and exact spans
record the transformation; this is not a raw-byte offset map.

Formulae, subscript/superscript and unsupported inline markup quarantine an
entire affected paragraph instead of flattening its mathematics into misleading
prose. Tables, figures/captions, footnotes and excluded sections have local
exclusion records. References are not body evidence. Non-research end sections
are excluded by reviewed exact names. Duplicate retained paragraphs are counted
and flagged for review, not silently deduplicated. Every unknown body element
is excluded explicitly.
An unrepresentable section heading quarantines its whole section, so its child
paragraphs cannot inherit a misleading scientific locator.

A mechanical minimum of 500 normalized characters and three retained paragraphs
rejects empty or irrelevant extraction. It is not a scientific sufficiency score.

Citation-bearing paragraphs retain their original citation markers and are
labelled `CITATION_BEARING_AUTHOR_TEXT`; other paragraphs are
`AUTHOR_TEXT_UNCLASSIFIED`. Neither label asserts original findings. Claims
from cited work are not attributed to the current authors automatically. Table/
figure references retain a warning that the referenced evidence was omitted.

Every document/chunk remains **REVIEW_REQUIRED**. Mathematical omissions and
selection effects mean this is a conservative prose subset, not faithful complete
scientific extraction. The exact extractor version is `jats-body-v1`; its config
hash covers normalization, permitted inline elements, omitted elements/sections
and the exclusion-record schema. Full original and normalized hashes are distinct.

## Deterministic chunk contract

`section-paragraph-v1` defaults to **1800 Unicode code points**, with at most
**200 characters overlap**. It packs paragraph ends within one actual section.
Headings accompany their first passage where feasible; heading-only sections
produce no chunks. Complete trailing paragraphs overlap only if they fit the
budget. Oversized paragraphs split at whitespace, or a hard code-point boundary
for unbroken text, and carry `PARTIAL_PARAGRAPH_CHARACTER_SPLIT`. Overlap can be
zero where a whole-paragraph boundary is preferable. Documents never mix.

```text
chunk_id = source_id:normalized_document_sha256:start-end:chunker_config_sha256
```

`[start,end)` addresses the exact normalized string in Unicode code points,
not bytes/tokens or pages. Every chunk must equal that exact slice and have its
actual UTF-8 text SHA-256. Configuration hashes use sorted, compact UTF-8 JSON
with non-finite values forbidden. Repeated identical inputs/configuration yield
identical records and IDs.

Each chunk retains the complete verified manifest source snapshot, rights and
uncertainty, immutable retrieval receipt/identity, original/manifest hashes,
extractor and normalization versions/config hashes, normalized hash, chunker
configuration/hash, boundaries, source-grounded section and element locators,
text/hash, claim-scope flags, warnings and local-only permission state. A hash
of the complete exclusion ledger binds omissions to the chunk record. It cannot
upgrade source rights or confidence. Locators refer back to raw XML, not an
invented heading, paragraph number or generated citation. The pure transform
functions expect the validated source/receipt supplied by the acquisition path;
hashes alone do not authenticate an arbitrary user-created document.

## Actual real-source results and quality measurements

The non-content-bearing [machine audit](../corpus/local_ingestion_audit.json)
contains full original/normalized/chunk-list hashes, retrieval timestamps, exact
routes/media, counts, exclusion reasons and source-specific warnings. No article
or chunk text is in that audit.

| Source | Retained chars | Paragraphs | Sections | Chunks | Quarantined research paragraphs | Independent XML spans checked | Numeric tokens compared |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Casal | 19,336 | 33 | 12 | 19 | 3 | 45 | 123 |
| Fassmeyer | 27,198 | 40 | 20 | 25 | 31 | 60 | 85 |
| Martens | 20,516 | 31 | 15 | 20 | 29 | 46 | 102 |
| Welch | 25,624 | 24 | 14 | 23 | 17 | 38 | 105 |
| Total | 92,674 | 128 | 61 | 87 | 80 | 189 | 415 |

All four were retrieved as `application/xml`, with actual published-article
identity and CC BY notices checked. Original hashes are byte fingerprints, not
claims about equality with PDFs or future server representations. None of the
retained prose paragraphs is an exact duplicate. Excluded reference-entry counts
are respectively 38, 50, 30 and 61. The raw body paragraph counts including
non-prose/end sections are 44, 84, 75 and 50; those are not a directly comparable
scientific completeness denominator. Math-heavy Fassmeyer/Martens omissions are
material limitations, even where the remaining prose is well formed.

`tests/smoke_local_corpus.py` independently reads the raw XML by each recorded
XPath and compares every retained block with a separately expressed NFC/
whitespace normalization. It checks original/normalized/block hashes, exact
section hierarchy, numeric-token preservation, 74 occurrences of selected
scientific terms, chunk IDs/slices/hashes, rights inheritance and coverage of
every non-whitespace retained body character. All **189 spans**, **415 numeric
tokens**, and **87 chunk contracts** passed. There were no selected navigation/
reference nodes or invented page locators. This demonstrates mechanical fidelity
of retained prose, not absence of omission bias or scientific entailment.

A second complete processing run over all four successful sources used verified
cached originals with socket/DNS/HTTP entry points blocked. Normalized hashes,
chunk-ID-list hashes, derived records and metadata matched (apart from the
expected first-download/cache-hit distinction). Raw bytes/receipts were unchanged.
Bauer was not retried during the second cached pass. An all-five cache-only
request reports its cache miss explicitly; an authorized download attempt reports
the observed HTTP 406. This is an honest partial acquisition outcome.

No human annotation or independent semantic review of all retained prose was
performed. No retrieval accuracy, citation entailment, query usefulness or RAG
quality was measured. A reviewer must check whether contextual paragraphs still
provide sufficient support when equations/tables and associated paragraphs are
absent. Quarantined material cannot be treated as retrieved verified body evidence.

## Local storage and Git protection

```text
.local_corpus/                         # ignored at repository root
  sources/<source_id>/
    receipt.json                      # original retrieval/rights/identity, immutable
    originals/<original_sha256>.xml    # downloaded bytes, immutable
    derived/<configuration_fingerprint>/
      document.json                   # normalized text, spans, exclusion ledger
      normalized.txt
      chunks.json
  audits/<audit_sha256>.json           # non-content smoke receipts
```

All application content writes go through `LocalCorpusStore`. It verifies Git
exclusion and absence of tracked `.local_corpus` files before writing, confines
paths to that directory and rejects traversal, symbolic links and junctions.
Immutable writes refuse different bytes at an existing path. Configuration-based
derived directories preserve earlier processing versions; development-era local
derivatives are not the final reviewed corpus. The machine audit identifies the
final directory fingerprints. A missing or corrupt cache is not silently repaired.

Only `/.local_corpus/` was added to `.gitignore`; source code, fixtures, reports
and evaluation results remain trackable. Downloaded originals, normalized text,
chunks and source-bearing caches remain exclusively under that ignored root.
No StatsBomb records, match images, coordinates, weights or credentials were used.

## Reproduction and offline tests

Tested environment: Windows PowerShell, existing project `.venv`, Python **3.12.0**,
standard library only; Git **2.51.0.windows.1**. No new dependency or initialization
file was needed. Existing Step 2.1 files/dependencies are preserved.

From the repository root:

```powershell
$env:PYTHONPATH = 'src'
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test*.py' -q
.\.venv\Scripts\python.exe -W error -m compileall -q src tests
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m tacticscopilot.ai.corpus_manifest corpus/literature_manifest.json

# Explicit authorized acquisition on cache misses; metadata-only stdout:
.\.venv\Scripts\python.exe -m tacticscopilot.ai.local_corpus --download

# Focused configuration example, cache only by default:
.\.venv\Scripts\python.exe -m tacticscopilot.ai.local_corpus --source casal2016-defensive-performance --chunk-chars 1800 --overlap-chars 200 --max-bytes 10485760 --timeout 25 --total-timeout 60

# Separate real-source smoke, including a second cache-only/network-blocked pass:
.\.venv\Scripts\python.exe tests/smoke_local_corpus.py --download
# Without --download, existing cached sources are verified with no acquisition.
git check-ignore -- .local_corpus/sources/protection-check
git diff --cached --check
```

The all-five pipeline CLI returns **2** for explicit skips (including HTTP 406),
**0** only when all requested sources process, and **1** for top-level setup/
manifest/configuration failures. The smoke reports `PASS_WITH_EXPLICIT_SKIPS`
when its independent checks pass for successfully acquired sources; this is not
an all-five success claim. Assertions fail the smoke on contract mismatches.

**90 offline tests passed: 41 preserved Step 2.1 tests + 49 new tests.** They use
synthetic documents with known headings, numeric values, Unicode positions and
independent hash/ID expectations. Coverage includes rights/route/redirect/MIME/
size/time/status guards, partial transfers, explicit network authorization,
cache immutability/corruption/provenance, encoding/XML/entity/version errors,
unsupported HTML/PDF, empty extraction, nested sections, math/figure/reference
quarantine, citation context, hard-token splitting, overlap/coverage, exact
spans, source separation, repeatability, warning/rights inheritance, ignored
storage, metadata-only summaries and fresh imports with network entry points
blocked. All tests block application socket/DNS/HTTP calls; synthetic HTTP
responses replace only the approved transfer boundary. The complete local suite,
syntax checks and `pip check` pass. Hamzzah's separate 414 tests were not run.

## Step 2.3 interface and remaining limits

After independent review, a later local retrieval/index adapter can consume the
final `chunks.json` records and corresponding normalized document/receipt. It
must verify the manifest/source/byte/config fingerprints, exact spans, locators,
usage restrictions and review status before use. It must keep citations bound
to actual passages and preserve omitted-evidence warnings. No index or retrieval
algorithm is implemented here, and the local file layout is not an index service.

Four provenance-checked prose subsets are available for that next design step.
Bauer remains unavailable; HTML/PDF extraction and mathematical completeness
would require separately reviewed work. All sources still need independent
scientific/citation-support review before production use; external-AI transmission
is not approved. The five noneligible sources remain blocked.

Literature cannot establish unseen-player absence, anonymous player trajectories,
causes of a defensive failure or whole-team compactness from camera-limited
cohorts. Current observed counts, nearest observed distance and observed-cohort
hull area retain their original definitions/coordinate units. Literature on
continuous tracking is context about its own methods, not a claim that our
freeze frames provide tracking. The 4 strict passes, 17 hypothetical passes,
conditional 22-case pathway and human benchmark methodology remain unresolved.
No new selection rule, labels, A/B/C evaluation or Cohen's kappa work occurred.

Stopped at Step 2.2: no embeddings, BM25, hybrid retrieval, reranking, contextual
enrichment, answers, search/verification tools, VLM/ReAct, MCP integration or UI.
