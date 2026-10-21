# AI literature corpus and provenance foundation - Step 2.1

Verified on **21 October 2026**. Status: metadata and offline validation only.

## Repository and primary-document baseline

- Repository: `Hadi212-sketch/TacticsCopilot`; origin:
  https://github.com/Hadi212-sketch/TacticsCopilot.git.
- Assigned branch: `hadi/ai-evaluation`; verified starting local and remote SHA:
  `5032c6edcce870e93366722420b07fb29e8ad013`. Clean before work;
  fetch and `git pull --ff-only origin hadi/ai-evaluation` completed.
- Remote `main` baseline: `5032c6edcce870e93366722420b07fb29e8ad013`.
  Remote `hamzzah/data-mcp` baseline:
  `11eae960274c2e208d9fce8b9ba07a7478a7147c`.
- README and CONTRIBUTING read. Hamzzah's complete final handoff,
  `docs/local_mcp_tools.md` and `docs/panel_local_metrics.md` were inspected
  using `git show origin/hamzzah/data-mcp:<path>`, without integrating code.
  Handoff implementation baseline is `b11e7472dd502a1d4e105ad510e6024619a179c8`;
  its final documentation commit is the remote baseline above.
- The original three-page proposal was available in the parent workspace and
  reread using the PDF skill. SHA-256:
  `82a11fdafeb8af9aadbcf00e962d17bd337feab9711ae74ad6106621a18e4923`.
  Its illustrative Argentina-France explanation is not a verified result.
- This checkout had no Python environment or dependency files. Created an
  ignored local `.venv` using installed Python **3.12.0**. Runtime and tests
  use only the standard library. No dependency file or package initialization
  file was needed. Hamzzah's Python 3.14.3 environment was not copied or claimed
  as locally tested.

## Research objective and selection

Find real literature that contextualizes defensive transitions and spatial
observations without converting an incomplete camera cohort into a complete
defensive team. Priorities were transition/counterattack definitions, defensive
organization, subgroup geometry, numerical relationships, model-dependent
pressure, and uncertainty in tactical interpretation.

Live searches covered publisher sites, PubMed/PMC, institutional repositories
and official StatsBomb publications. Candidate discovery used transition,
counterpressing, rest-defense, compactness and tracking-methodology searches.
Selection favors original peer-reviewed empirical/methodological research,
an inspected full-text route, identifiable authors/DOI and explicit access/rights
evidence. An official provider explanation is retained separately for the data
observation boundary. This is a focused initial corpus, not a systematic review
or exhaustive search. Search ranking and journal branding are not quality scores.

**Inventory: ten distinct sources: nine original journal studies and one
official technical/product article. Full text was accessible for all ten
(nine academic sources).** Browser inspection covered bibliographic headers,
methods/results or methodological passages, and rights statements where
available. This was source research, not corpus ingestion: no full-text files,
extract collections, downloaded PDFs or document cache were added to Git.
Readable text layers/structured bodies support a provisional technical
feasibility assessment; reliable extraction has not been implemented or measured.

Crossref's live `/works/<DOI>` response corroborated eight journal records,
including online/issue dates. The Welch DOI request returned HTTP 429; its
publisher's citation and licence link supplied the verification instead.
Crossref metadata is corroboration, not proof of permission. Publisher/deposited
article evidence takes priority over truncated registry names. Some MDPI/PMC,
Frontiers and Taylor & Francis requests were rate limited, challenged or timed
out. The manifest records actually inspected publisher PDFs, archive XML or
institutional full-text routes rather than calling those errors successful
publisher-HTML access.

## Complete source inventory

Exact titles, complete author lists, years, venues, DOI/canonical URLs, verified
full-text URLs, evidence locators and outstanding limitations are also stored in
[`literature_manifest.json`](../corpus/literature_manifest.json). Source IDs
are stable identifiers; do not rename them when a URL changes or an issue is
assigned. First-online and issue years remain distinct; editions are not extra
independent sources.

### `bauer2021-counterpressing`

**[Data-driven detection of counterpressing in professional football](https://link.springer.com/article/10.1007/s10618-021-00763-7)**

Subtitle: A supervised machine learning task based on synchronized positional and event data with expert-based feature extraction.

Pascal Bauer; Gabriel Anzer. **2021**.
Data Mining and Knowledge Discovery; Springer Nature.
DOI: [10.1007/s10618-021-00763-7](https://doi.org/10.1007/s10618-021-00763-7).

[Verified full text](https://link.springer.com/article/10.1007/s10618-021-00763-7).
Bibliography evidence: [bibliography](https://link.springer.com/article/10.1007/s10618-021-00763-7), [registry](https://api.crossref.org/works/10.1007/s10618-021-00763-7).
Full HTML methods, results, tables, discussion and appendices are readable without a subscription.

Relevance: Primary transition-detection research combining synchronized events, positional data and expert labels. Provides operational-definition context; its counterpressing features are not equivalent to a single nearest camera-observed defender distance.

Rights: **CC_BY_4_0**. Evidence: [rights](https://link.springer.com/article/10.1007/s10618-021-00763-7) - Rights and permissions.
Article-specific notice identifies CC BY 4.0, attribution/change notices and exceptions for third-party material.
Publisher and Crossref agree on both title and subtitle, authors, DOI and 8 July 2021 publication; volume 35, pages 2009-2049.

Limits: Model uses synchronized tracking and expert labels; neither is supplied by anonymous event-associated observations. Published decision rules and results do not authorize a new TacticsCopilot benchmark acceptance rule.

### `casal2016-defensive-performance`

**[Identification of Defensive Performance Factors in the 2010 FIFA World Cup South Africa](https://www.mdpi.com/2075-4663/4/4/54)**

Claudio Alberto Casal; Miguel Ángel Andujar; José Luis Losada; Toni Ardá; Rubén Maneiro. **2016**.
Sports; MDPI.
DOI: [10.3390/sports4040054](https://doi.org/10.3390/sports4040054).

[Verified full text](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5968892/fullTextXML).
Bibliography evidence: [bibliography](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5968892/fullTextXML), [registry](https://api.crossref.org/works/10.3390/sports4040054).
Full article body available from the authoritative Europe PMC archive API. PMC HTML initially readable; later requests returned a browser check. MDPI returned rate limits.

Relevance: Primary World Cup study of defensive-transition outcomes using observational coding and contextual factors. Supports careful transition definitions and association language; does not validate current three-frame measurements.

Rights: **CC_BY_4_0**. Evidence: [rights](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5968892/fullTextXML) - article/front/article-meta/permissions/license.
Publisher-deposited full text identifies MDPI as licensee and links the article to CC BY 4.0; Crossref also records a version-of-record CC BY 4.0 licence.
Publisher article and deposited XML give full author names; Crossref abbreviates some given names. Published 30 November 2016; Sports 4(4), 54. PMC counterpart: https://pmc.ncbi.nlm.nih.gov/articles/PMC5968892/.

Limits: Older World Cup observational sample; associations do not establish a cause for a 2022 event. Archived XML is readable, but table semantics and observation categories still need extraction QA.

### `eusebio2026-offensive-transitions`

**[Offensive transitions in football as a decisive way to obtain goals in Top, Marginal and Emerging leagues](https://www.nature.com/articles/s41598-026-49831-2)**

Pedro Eusebio; Pablo Prieto-González; Rui Marcelino. **2026**.
Scientific Reports; Springer Nature.
DOI: [10.1038/s41598-026-49831-2](https://doi.org/10.1038/s41598-026-49831-2).

[Verified full text](https://www.nature.com/articles/s41598-026-49831-2.pdf).
Bibliography evidence: [bibliography](https://www.nature.com/articles/s41598-026-49831-2), [registry](https://api.crossref.org/works/10.1038/s41598-026-49831-2).
Readable complete publisher PDF with final Scientific Reports 16:18899 footer, not just an abstract or the earlier unedited manuscript.

Relevance: Primary cross-league goal-origin study gives transition context and explicitly discusses limits of mechanistic interpretations. Its goal-based sample cannot estimate risk for every defensive transition or explain a particular failure.

Rights: **CC_BY_NC_ND_4_0**. Evidence: [rights](https://www.nature.com/articles/s41598-026-49831-2.pdf) - Final publisher PDF, page 14: Open Access notice.
Final article identifies CC BY-NC-ND 4.0 and explicitly excludes permission to share adapted material; third-party exceptions remain.
Published online 24 April 2026. Crossref records the final version-of-record licence start on 18 June 2026. Prefer the final PDF over the separately available article-in-press reference PDF.

Limits: Only goal-scoring sequences and one season across nine leagues; not all transitions or a causal experiment. NC/ND restrictions require review before transformed chunks, shared extracts or external-service use.

### `fassmeyer2021-situation-labeling`

**[Toward Automatically Labeling Situations in Soccer](https://www.frontiersin.org/journals/sports-and-active-living/articles/10.3389/fspor.2021.725431/full)**

Dennis Fassmeyer; Gabriel Anzer; Pascal Bauer; Ulf Brefeld. **2021**.
Frontiers in Sports and Active Living; Frontiers Media.
DOI: [10.3389/fspor.2021.725431](https://doi.org/10.3389/fspor.2021.725431).

[Verified full text](https://www.frontiersin.org/journals/sports-and-active-living/articles/10.3389/fspor.2021.725431/pdf).
Bibliography evidence: [bibliography](https://www.frontiersin.org/journals/sports-and-active-living/articles/10.3389/fspor.2021.725431/full), [registry](https://api.crossref.org/works/10.3389/fspor.2021.725431).
Complete publisher PDF is readable. HTML is intermittently slow; PubMed 34805978 independently confirms authors and DOI.

Relevance: Original research on tactical-situation annotation with limited expert labels. Helps separate event semantics, learned patterns and human judgments; it does not supply benchmark labels for TacticsCopilot.

Rights: **CC_BY_4_0**. Evidence: [rights](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8595941/fullTextXML) - Publisher-deposited XML: permissions/license and textmining license_ref; Crossref VOR licence.
Publisher-deposited copyright notice and textmining licence reference explicitly identify CC BY 4.0; Crossref independently records it for the version of record.
Published 3 November 2021, volume 3, article 725431. Publisher PDF, Crossref and PubMed agree on title, author order, year and DOI.

Limits: Learned tactical labels depend on data representation and human annotation; no automatic ground truth is implied. Technical PDF text is readable, but multi-column order and mathematical notation need later QA.

### `forcher2023-rest-defense`

**[The Success Factors of Rest Defense in Soccer – A Mixed-Methods Approach of Expert Interviews, Tracking Data, and Machine Learning](https://www.jssm.org/jssm-22-707.xml-Fulltext)**

Leander Forcher; Leon Forcher; Stefan Altmann; Darko Jekauc; Matthias Kempe. **2023**.
Journal of Sports Science and Medicine; Journal of Sports Science and Medicine.
DOI: [10.52082/jssm.2023.707](https://doi.org/10.52082/jssm.2023.707).

[Verified full text](https://www.jssm.org/jssm-22-707.xml-Fulltext).
Bibliography evidence: [bibliography](https://www.jssm.org/jssm-22-707.xml-Fulltext), [registry](https://api.crossref.org/works/10.52082/jssm.2023.707).
Complete publisher HTML and PMC full text are readable without subscription, including detailed methods and discussion.

Relevance: Direct study of rest defense using expert interviews and Bundesliga tracking/events. Contextualizes protection against counterattacks and numerical relationships; observed defender counts alone are not its rest-defense superiority measure.

Rights: **CC_BY_NC_ND_4_0**. Evidence: [rights](https://www.jssm.org/mobile/mobilelegalnot.php) - Legal Notices: licence heading and Conditions of Use 1-3; Crossref article licence.
Journal policy identifies CC BY-NC-ND 4.0 but also states personal non-commercial copying and permission requirements for reproduction/database treatment. Crossref records the same licence for the accepted manuscript; no broader permission inferred.
Published 1 December 2023; volume 22, pages 707-725. Publisher and Crossref agree on title, author order and DOI. Journal-level policy is recorded separately from article metadata.

Limits: Tracking-based rest-defense cohort is not a camera-defined visible cohort. Journal policy wording and accepted-manuscript licence scope need clarification before automated text processing or transformed redistribution.

### `forcher2024-compact-organization`

**[Is a compact organization important for defensive success in elite soccer? – Analysis based on player tracking data](https://journals.sagepub.com/doi/10.1177/17479541231172695)**

Leander Forcher; Leon Forcher; Stefan Altmann; Darko Jekauc; Matthias Kempe. **2024**.
International Journal of Sports Science & Coaching; SAGE Publications.
DOI: [10.1177/17479541231172695](https://doi.org/10.1177/17479541231172695).
Issue year is used; first online in 2023.

[Verified full text](https://pure.rug.nl/ws/portalfiles/portal/1058208693/forcher-et-al-2023-is-a-compact-organization-important-for-defensive-success-in-elite-soccer-analysis-based-on-player.pdf).
Bibliography evidence: [bibliography](https://journals.sagepub.com/doi/10.1177/17479541231172695), [registry](https://api.crossref.org/works/10.1177/17479541231172695).
Complete 13-page institutional PDF is readable; publisher landing page is restricted access. Full methods and results are present.

Relevance: Direct comparison of whole-team and near-ball subgroup geometry in defensive plays. Especially relevant to avoiding a universal compactness claim from a visible-cohort convex hull; its chosen five-defender subgroup is not our variable camera cohort.

Rights: **RESTRICTED**. Evidence: [rights](https://pure.rug.nl/ws/portalfiles/portal/1058208693/forcher-et-al-2023-is-a-compact-organization-important-for-defensive-success-in-elite-soccer-analysis-based-on-player.pdf) - University of Groningen PDF cover: Copyright; publisher article header; SAGE TDM policy sections 1-4; [tdm-policy](https://journals.sagepub.com/page/policies/text-and-data-mining-license) - Sections 1-4.
Repository cover limits forwarding/reuse beyond personal use unless an open licence applies; publisher labels access restricted. No article-specific CC licence identified. SAGE TDM agreement is conditional, not a universal grant.
Use issue year 2024: volume 19(2), pages 757-768. First online 16 May 2023 and copyright 2023; Crossref and repository distinguish these dates. Filename containing 2023 is not evidence of issue year.

Limits: Not an intervention or a calibration of event-associated freeze frames. Repository access/Taverne language does not itself authorize a shared chunk database or external AI processing.

### `forcher2024-defensive-pressure`

**[The keys of pressing to gain the ball – Characteristics of defensive pressure in elite soccer using tracking data](https://www.tandfonline.com/doi/full/10.1080/24733938.2022.2158213)**

Leander Forcher; Leon Forcher; Stefan Altmann; Darko Jekauc; Matthias Kempe. **2024**.
Science and Medicine in Football; Taylor & Francis.
DOI: [10.1080/24733938.2022.2158213](https://doi.org/10.1080/24733938.2022.2158213).
Issue year is used; first online in 2022.

[Verified full text](https://pure.rug.nl/ws/files/1055451766/The_keys_of_pressing_to_gain_the_ball_Characteristics_of_defensive_pressure_in_elite_soccer_using_tracking_data.pdf).
Bibliography evidence: [bibliography](https://www.tandfonline.com/doi/full/10.1080/24733938.2022.2158213), [registry](https://api.crossref.org/works/10.1080/24733938.2022.2158213).
Complete 11-page version-of-record PDF is readable, with full methods, equations, results and references.

Relevance: Primary study of defensive pressure across individual, group and team scales and time. Demonstrates why pressure is a model-dependent space-time construct, not the current single-frame actor-to-nearest observed defender distance.

Rights: **RESTRICTED**. Evidence: [rights](https://pure.rug.nl/ws/files/1055451766/The_keys_of_pressing_to_gain_the_ball_Characteristics_of_defensive_pressure_in_elite_soccer_using_tracking_data.pdf) - University of Groningen PDF cover: Copyright and publisher terms link.
Institutional cover restricts downloading/forwarding beyond personal use without permission or an open licence. No article-specific open-content licence verified; publisher access requests returned 403.
Issue publication 2024, volume 8(2), pages 161-169; first published online 19 December 2022. Publisher cover, repository and Crossref agree; year in DOI is not the issue year.

Limits: Pressure uses a tracking-based model and temporal sequences; distance alone cannot reproduce it. Extraction feasibility and free reading do not establish text-processing, redistribution or external-model rights.

### `martens2021-space-control`

**[Space and Control in Soccer](https://www.frontiersin.org/journals/sports-and-active-living/articles/10.3389/fspor.2021.676179/full)**

Florian Martens; Uwe Dick; Ulf Brefeld. **2021**.
Frontiers in Sports and Active Living; Frontiers Media.
DOI: [10.3389/fspor.2021.676179](https://doi.org/10.3389/fspor.2021.676179).

[Verified full text](https://www.frontiersin.org/journals/sports-and-active-living/articles/10.3389/fspor.2021.676179/full).
Bibliography evidence: [bibliography](https://www.frontiersin.org/journals/sports-and-active-living/articles/10.3389/fspor.2021.676179/full), [registry](https://api.crossref.org/works/10.3389/fspor.2021.676179).
Full methods, equations, empirical results and references are readable on the publisher page.

Relevance: Original methodological research on movement-based pitch control and space generation. Useful contrast with deterministic point-set geometry: a hull or nearest distance does not establish control of an area or certainty about passing lanes.

Rights: **CC_BY_4_0**. Evidence: [rights](https://www.frontiersin.org/journals/sports-and-active-living/articles/10.3389/fspor.2021.676179/full) - Article Summary: Copyright; linked licence; Crossref version-of-record licence.
Article-specific notice permits attribution-compliant reuse and links a Creative Commons Attribution licence; Crossref specifies CC BY 4.0.
Published 16 July 2021, volume 3, article 676179. Publisher and Crossref agree on title, authors, DOI and year.

Limits: Uses movement models and tracking-derived velocities unavailable in anonymous freeze frames. HTML mathematical symbols, figures and any separate third-party material need independent extraction/rights checks.

### `statsbomb2021-freeze-frame-viewer`

**[Statsbomb 360 Freeze Frame Viewer: A New Release In StatsBomb IQ](https://blogarchive.statsbomb.com/news/statsbomb-360-freeze-frame-viewer-a-new-release-in-statsbomb-iq/)**

Hudl Statsbomb. **2021**.
Statsbomb Blog Archive; Hudl Statsbomb.
No DOI identified/applicable to this provider article.

[Verified full text](https://blogarchive.statsbomb.com/news/statsbomb-360-freeze-frame-viewer-a-new-release-in-statsbomb-iq/).
Bibliography evidence: [bibliography](https://blogarchive.statsbomb.com/news/statsbomb-360-freeze-frame-viewer-a-new-release-in-statsbomb-iq/).
Original StatsBomb news URL redirects to the provider's blog archive, where the full article is readable.

Relevance: First-party explanation that 360 positions concern players visible at event time. Supports the observation boundary; this product article is not peer-reviewed evidence of tactical effectiveness or a validation of World Cup camera calibration.

Rights: **UNKNOWN**. Evidence: [rights](https://blogarchive.statsbomb.com/news/statsbomb-360-freeze-frame-viewer-a-new-release-in-statsbomb-iq/) - Article body and archive footer.
Article is publicly readable; no article-specific open-content or text-processing licence was identified. The football data agreement must not be treated as a licence for this website article.
Corporate author follows current byline. Year 2021 is confirmed; archive displays 13 December whereas the earlier search representation displays 14 December. Exact day is unresolved and not used. DOI not applicable; original URL: https://statsbomb.com/news/statsbomb-360-freeze-frame-viewer-a-new-release-in-statsbomb-iq/.

Limits: Official product explanation, not an empirical peer-reviewed study; does not validate every open-data record. Unknown reuse/processing rights; exact migration-related day discrepancy remains unresolved.

### `welch2021-collective-states`

**[Collective states and their transitions in football](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0251970)**

Mitchell Welch; Timothy M. Schaerf; Aron Murphy. **2021**.
PLOS ONE; Public Library of Science.
DOI: [10.1371/journal.pone.0251970](https://doi.org/10.1371/journal.pone.0251970).

[Verified full text](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0251970).
Bibliography evidence: [bibliography](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0251970).
Complete publisher HTML includes methods, figures, results and references; data cover two games and tracked home-team outfield players.

Relevance: Primary tracking study of collective movement states and team surface area. Supplies a defined convex-hull reference and phase context; its state transitions are not interchangeable with possession-loss defensive-transition labels.

Rights: **CC_BY_4_0**. Evidence: [rights](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0251970) - Article Copyright notice and linked CC BY 4.0 deed.
Article-specific copyright statement permits attributed reuse; its licence link resolves to CC BY 4.0.
Published 24 May 2021; PLOS ONE 16(5), e0251970. Article citation and author list confirm metadata; Crossref API returned 429 for this DOI so that service is not claimed as corroboration.

Limits: Only two games, with the home team's outfield tracking; results are not a universal football law. Velocity, identity-linked time series and a complete tracked cohort cannot be reconstructed from three anonymous visible cohorts.

## Candidates not admitted and version controls

- [Decoding the complexities of transitions in football: a comprehensive narrative
  review](https://link.springer.com/article/10.1007/s12662-024-00951-9)
  was useful for discovering original transition studies. It is a secondary
  narrative review and was not selected for this primary-study inventory.
  Its reuse rights were not fully screened here.
- [Elite-level cooperation and opposition dynamics during defensive
  transitions](https://journals.sagepub.com/doi/10.1177/17479541251353215)
  is a relevant candidate discovered in search. Its full author/version/access
  and rights record was not completed in this step; it is not counted as a
  verified corpus item. No findings are relied on.
- Third-party football documentation, GitHub tactical projects, opinion blogs,
  ResearchGate mirrors and aggregators were not used as bibliographic or
  licensing authority. A search hit or an abstract does not prove full access.
- The Eusebio article-in-press reference PDF was superseded by the inspected
  final 14-page publisher PDF; it is not counted twice. The 2023/2024 compactness
  and 2022/2024 pressure references are online/issue versions of the same
  respective DOI, not separate sources.

## Rights, processing and external AI boundary

Five records have verified **CC BY 4.0** terms: Bauer, Casal, Fassmeyer,
Martens and Welch. They are candidates for separately reviewed local ingestion,
subject to attribution, licence/change notices and third-party exclusions.
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) permits sharing and
adaptation subject to its conditions; other rights may still apply.

Eusebio and rest defense have **CC BY-NC-ND 4.0** evidence. This permits only
condition-compliant non-commercial sharing of unadapted licensed material;
[the licence](https://creativecommons.org/licenses/by-nc-nd/4.0/) does not permit
distributing adapted material. Whether a particular extraction/chunking workflow,
shared database or external recipient is permitted has not been established.
JSSM's legal notice additionally describes personal-use and permission conditions,
and the Crossref licence record specifically names the accepted manuscript.
Do not silently convert those notices into a general ingestion grant.

The two institutional Forcher PDFs are free to read but their covers restrict
reuse beyond personal use without permission or an applicable open licence.
The repository's conditional Taverne wording is not a CC licence.
[SAGE's TDM agreement](https://journals.sagepub.com/page/policies/text-and-data-mining-license)
has legitimate-access, access-method, repository and third-party restrictions;
we have not established applicability to this project. These two papers remain
metadata/reference-only. The StatsBomb website article's reuse permission is
**UNKNOWN**; it too remains metadata/reference-only. Website article copyright,
open-data terms and permissions for derived football images are distinct.

Manifest `redistribution=CONDITIONAL` for NC/ND records refers only to
licence-compliant **unadapted non-commercial copies**, not extracted/chunked
text. `local_text_processing=UNKNOWN` blocks treating them as ingestion-ready.
`CONDITIONAL` on CC BY records records the licence basis, not completion of
the future acquisition/processing review.

**All ten records have `external_ai_transmission=NOT_AUTHORIZED`.** This is the
project's present workflow boundary, not a claim that CC BY universally prohibits
AI. A future review must identify the content, recipient, commercial use,
retention/training/logging terms, attribution preservation, third-party material
and any licence-specific uncertainty. Do not send full texts, chunks or source
figures to an external embedding/LLM/VLM service based merely on accessibility.

Hamzzah's independent data boundary also remains in force:
`external_AI_transfer_authorized=false`, including numerical MCP summaries.
No StatsBomb player rows, coordinates, images or football-tool output were fetched
or forwarded to an external model in Step 2.1. Literature rights cannot override
the football data agreement or authorize reconstruction of restricted images.

## Manifest contract and validator

Schema version 1 is defined in
[`corpus_manifest.py`](../src/tacticscopilot/ai/corpus_manifest.py). It is a
small offline standard-library module with `validate_manifest(value)`,
`load_manifest(path)` and a CLI. Namespace imports work with `PYTHONPATH=src`;
no `__init__.py` or dependency additions are necessary.

Root fields are `schema_version`, `verification_date` and `sources`.
Each record has the bibliography, DOI/null, full-text URL/null, original document
type, relevance/tags, explicit access/rights/extraction states, dated verification,
limitations and identified evidence observations. Evidence carries an ID, kind,
public URL, locator and our own short observation; it contains no source extracts.
Bibliography notes separate online/issue versions, metadata differences and
unknowns. `FEASIBLE` means readable structural/text-layer evidence was inspected,
subject to the recorded QA warnings; it is not a measured extraction guarantee.

The validator rejects missing/wrong-type/extra fields, blank or placeholder
metadata, malformed IDs, duplicate IDs/DOIs, implausible years, inconsistent
online/issue years, malformed dates, URL/DOI syntax, reserved/example/local URLs,
URL credentials and unsupported permission assertions. Source IDs, tags and
evidence IDs must be sorted. Authors retain publication order. Rights evidence
must resolve to RIGHTS entries in the same record; access evidence must resolve
to ACCESS entries; bibliographic evidence is mandatory. Licence names and
canonical licence URLs must agree. Unknown/restricted rights cannot assert
conditional processing/redistribution; NC/ND processing remains unknown pending
review. Verified full text needs a full-text URL, and extraction feasibility
requires verified access.

Explicit `UNKNOWN` access is valid if its URL is null, extraction is not marked
feasible and processing is not asserted. Invalid/unrecognized access strings are
errors. No repair, inference, sorting or mutation is performed. Errors are sorted
and independent of JSON object-key order and wall-clock date. Year plausibility
is bounded by the manifest's verification date. The loader rejects malformed
UTF-8/JSON, duplicate JSON keys and non-finite constants and reports missing files.

**These checks cannot prove that a DOI exists, an author wrote a paper, a web
page remains accessible or a licence claim is true.** They enforce consistency,
not source authenticity. Manual inspection evidence above and in the manifest
supports those separate claims. A syntactically valid invented paper can still
pass; never treat validator PASS as scientific or rights clearance.

## Provisional chunk-evidence and citation contract

Design only; no extraction, chunk store or indexing has been implemented.
A future chunk must retain the following immutable evidence envelope:

| Field group | Required provenance and semantics |
| --- | --- |
| Identity | `record_kind=LITERATURE_CHUNK`, schema version, stable `source_id`, full title/subtitle, ordered authors, publication/online years, venue/publisher, DOI or explicit null, canonical and actually retrieved URLs. |
| Source/version | Version-of-record/accepted-manuscript designation as verified; UTC retrieval timestamp; raw-document SHA-256; media type; resolved source URL; manifest version and manifest SHA-256; last bibliographic/rights verification date and evidence IDs. A hash is computed from actual bytes later, never invented now. |
| Extraction | Extractor name/version/configuration; normalized-document SHA-256; a named normalization specification; source-to-normalized offset map where available; extraction confidence as VERIFIED/REVIEW_REQUIRED/UNUSABLE with warnings. Do not invent a numerical confidence score. |
| Locator | Verifiable section path and paragraph IDs; for PDFs both zero-based physical page index and printed page label if verified. Institutional covers shift page indices. Null and a warning replace unverified page/section claims. |
| Chunk identity | `chunk_id=<source_id>:<normalized-document-sha256>:<start>-<end>:<chunker-config-sha256>`; text SHA-256 and chunker version/configuration. IDs change when source, normalization, boundaries or chunking configuration changes. |
| Text boundaries | Half-open `[start,end)` Unicode-code-point offsets into the specified normalized document, never byte/token/page offsets; start < end and exact text/hash/boundary agreement. Original offsets remain separately typed if available. |
| Usage/limits | Licence identifier, licence/evidence URLs, attribution/copyright/change notices, permitted usage, uncertainty, third-party exclusions, external-transmission decision and review scope. Inherit source restrictions; chunks cannot upgrade rights. |

Keep raw and normalized hashes distinct. Keep references and tables separate from
body propositions; repair hyphenation or OCR only with recorded transformations
and manual checks. A cited author's reference list is not evidence that the cited
paper was read or that its findings support our answer. Do not silently relabel
a passage quoting earlier research as the current paper's original result.

Later citations should bind a claim to `LITERATURE:source_id#chunk_id`, the
exact supporting passage, its verified locator and a human-readable author/year
link to the original canonical source. Page numbers must come from inspected
documents, not chunk numbers. If no reliable locator/text exists, the system may
return source metadata as a reading suggestion, but must not claim retrieved
passage support. Overlapping chunks are one source, not independent corroboration.

## Evidence taxonomy and scientific limits

A later answer/verifier should retain per-claim evidence references and an explicit
support decision (supported, qualified or rejected), preserving unavailable
evidence and contrary context. These are design requirements, not an implemented
verifier or an authorized benchmark acceptance rule.

| Evidence | Reference must retain | Supports and limits |
| --- | --- | --- |
| DATA | StatsBomb revision, match ID, exact event UUID, event index/period/time and original source warnings. | Recorded event facts only; an event label or missing row does not establish unseen player absence or an unobserved movement. |
| METRIC | DATA reference, metric/evidence-view versions, exact key, definition, units, required row references, value or UNAVAILABLE and reasons. | Deterministic numerical results only. LLM/VLM text cannot replace arithmetic, change units or turn null into zero. |
| VISUAL | Legitimate local image SHA-256, renderer version, ordered T0/T1/T2 source UUIDs, panel/row/exclusion provenance and original warnings. | Directly displayed observations under the camera boundary; a digest alone is not a viewable image, an identity track or permission to export it. |
| LITERATURE | Manifest source, version/hash, chunk ID, verified locator, exact scope and rights envelope. | Published definitions, study associations and methodological context; never proof of what an anonymous or unseen defender did in a particular event. |

The existing numerical keys and units remain exactly:

1. `observed_defending_outfield_count`: retained opposing outfield observations,
   in `observed_rows`. A literal zero describes the retained set only.
2. `nearest_observed_defender_distance`: actor to nearest retained camera-observed
   opposing outfield observation, in `StatsBomb_coordinate_units`. A closer
   defender may be outside view. It is not a pressure score.
3. `observed_defending_cohort_hull_area`: convex hull of the retained defending
   cohort, in `StatsBomb_coordinate_units_squared`. It is not complete team
   compactness, and a hull can bridge unobserved areas.

Literature distances in metres and areas in square metres cannot be substituted
for these coordinate-unit outputs or used as thresholds without a separately
reviewed mapping and scientific contract. The current count is not numerical
superiority: it lacks a defined comparable attacking cohort. A near-ball subgroup
selected from complete tracking is not the same set as camera-visible defenders.

Rows are anonymous per-frame observations. Three panels do not establish the
same player cohort, trajectories, speed, body orientation, continuous tracking,
full-pitch coverage, universal pressure or passing-lane certainty. A hull change
may reflect cohort/coverage changes. Unseen means unobserved, not absent.
Source flags/calibration are not authenticated by numerical agreement.

A literature association may contextualize an observed pattern. It cannot prove
that a specific defender moved, that an unseen defender was absent, or that a
spatial feature caused a goal. Unsupported statements must be revised, explicitly
qualified or rejected; citation presence alone does not validate entailment.

The handoff's **4 strict passes**, **17 hypothetical panel-local passes** and
conditional **22-case pathway** remain research/screening counts. No human-validated
benchmark is established. Six pitch-bound anomaly cases remain unresolved.
This step changes no selector, metric, policy, annotation or acceptance threshold.

## Future search_tactical_literature and Step 2.2 plan

The manifest will supply stable source IDs, bibliographic filtering, topic tags
and usage constraints for a later `search_tactical_literature` implementation.
It does not implement/register that tool. Later search results must return
actual passages with the chunk envelope, uncertainty and rights constraints;
metadata-only entries cannot masquerade as retrieved full-text evidence.

After independent Step 2.1 review, Step 2.2 should:

1. Recheck primary URLs, chosen editions and rights. Review local acquisition
   conditions and third-party material. Start with the five CC BY candidates;
   retain the two NC/ND, two restricted and one unknown record as metadata-only
   until their processing scope is resolved. No external AI transfer is approved.
2. Acquire only reviewed documents into ignored local storage; retain actual
   retrieval dates, byte hashes, version and notices. Never commit a downloaded
   collection or treat abstracts as full text. Handle failed/version-changed
   sources explicitly, without silent mirror substitution.
3. Implement local extraction with a reproducible configuration and section/
   physical-page/printed-page provenance. Inspect reading order, equations,
   tables, hyphenation and missing text; quarantine unreliable passages.
4. Produce deterministic chunks and validate every boundary, hash, locator,
   source link and inherited rights record. Use synthetic fixtures plus
   separately permitted verification excerpts under reviewed conditions.
5. Review extraction/chunk quality before later indexing or model integration.
   Record source coverage and known gaps; define future literature queries and
   citation-entailment checks without adopting a football benchmark rule.

No document ingestion, embeddings, vector database, retrieval answering, VLM,
ReAct, MCP integration, UI or benchmark evaluation was performed. Retrieval
accuracy, Recall@k, citation correctness, RAG quality and model usefulness have
**not** been measured.

## Actual offline verification and reproduction

From this repository root in PowerShell:

```powershell
$env:PYTHONPATH = 'src'
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test*.py' -v
.\.venv\Scripts\python.exe -m tacticscopilot.ai.corpus_manifest corpus/literature_manifest.json
.\.venv\Scripts\python.exe -W error -m compileall -q src tests
.\.venv\Scripts\python.exe -m pip check
git diff --check
git diff --cached --check
```

The complete suite on Hadi's branch is the new test module: **41 unittest tests
passed**, with additional synthetic subcases for fields and malformed inputs.
It covers valid records, explicit unknowns, missing/wrong types, IDs/URLs/DOIs,
duplicate IDs/DOIs/JSON keys, rights evidence and consistency, malformed JSON/
UTF-8, source ordering, non-mutation, stable errors, file loading and CLI exits.
Tests patch socket construction, connections, DNS, urllib and HTTP connection
entry points to fail on network access. The guard itself is tested. All
verification loads remain local. Namespace imports and manifest CLI pass;
syntax compilation with warnings-as-errors and `pip check` pass.

There were no previous tests or dependency files on this branch.
**Hamzzah's 414 tests were read about in his handoff, not executed here.**
No whole-project integration or cross-version Python guarantee is implied.

Only four files are added: this document, the metadata manifest, the validator
and its tests. No package initialization/dependency/shared baseline changes.
The final staged/remote audit must verify exact blobs, branch hashes and the
absence of source-bearing downloads, secrets, raw data or generated artifacts.
