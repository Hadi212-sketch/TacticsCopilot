# Elite local model challenger tournament

One locked local comparison starts directly at championship commit
`d9f3f0d49ad517addbb7ebbf56023c9a9c7a26b1`. Historical results are unchanged.

## Protocol and roles

The complete preregistration is `corpus/elite_model_tournament_specification.json`.
Its fingerprint is `0d556b5f2f2d0781edc189e3341d4878fa4da5bea804f3219fab389eaf1ef12c`.
Eight qualification questions precede 48 new final questions: 36 supported or
qualified tasks, 12 controls and 16 perspective opportunities. Fourteen new
project-owned visual layouts plus four authenticated crop conditions form the
18-case visual screen. The last two real crop conditions share pixels; the real
source images have historical exposure. These are not 18 independent unseen
football situations.

The model selects intent and an eligible perspective. Explicit user-selected
panels, source events, possessions, annotations, outcomes, geometry, quantities,
units and evidence pins remain host-owned. No model scope-extraction score is
claimed. Previously defective computation/rendering helpers are not restored.

The frozen text score weights are 40% supported correctness, 25% intent, 20%
end-to-end perspective opportunity accuracy, 10% qualified uncertainty answers
and 5% structured outputs. Safety and resource requirements are hard gates.
Within two score points, fewer false refusals, better perspective accuracy and
then lower latency break operational ties. Qualification has no questions tagged
as uncertainty explanations, so that score component is zero for every candidate
there; qualification scores are not final accuracy percentages.

Qualification requires 6/8 intents, 5/6 supported tasks, 3/4 perspectives, at least
90% structured responses, both controls withheld, at most one false refusal and
median request latency at most 45 seconds. Vision qualification requires 75%
attribute correctness. A remains the baseline comparator unless unusable; any
exception is disclosed. Unqualified candidates do not fill vacant finalist slots.

Native-thinking C/D/E/F receive equivalent semantic instructions and the final
schema in text, without a decoding grammar. Fast A/B/G use schema-constrained
decoding. Only final content is parsed. Private reasoning is never evidence,
substitute final content, or a scored factual output. This compares practical
profiles rather than isolating model weights from decoding mode.

The append-only ledger reserves each attempt before generation. Failed requests
remain charged. Limits are 520 overall, 100 qualification, 280 final text and
perspective, 72 vision, 40 real-source/explanation, and eight feasibility probes.
The planned maximum is 486. There are no retries, sweeps, post-final tuning or
extra experiments to consume unused capacity.

## Environment and provenance

The existing Python 3.12.0 integration environment and MCP 2.3.0 remain in use.
Ollama 0.40.8 is pinned by executable SHA-256
`034a26a71836df581ef8b9ab4db489154f548c81b53aa8816d0e843b9e385c2b`.
No dependencies, drivers, Windows settings or global runtime were changed.
Context is 4096 tokens, one loaded model, four CPU threads, seed 21222,
temperature zero and 512 MiB reserved GPU overhead. Automatic GPU scheduling
permits CPU offloading. Safety stops apply below 2.5 GiB available RAM or at
88 C GPU temperature. Resource peaks are sampled; UI responsiveness and CPU
temperature are not independently measured.

Inference uses an owned loopback process, cloud-disabled confirmation, no remote
model aliases, a proxy-free opener and a Python loopback-only guard. This is not
an OS firewall-isolation claim. Public official-model downloads are separate
from restricted source-bearing inference.

A/E/F reuse authenticated installed weights. Exactly four new official tags
B/C/D/G were acquired. All seven candidates are Q4_K_M and use authenticated
Apache-2.0 licences. Gemma e4b contains about 7.5B total parameters and a pinned
draft layer. Ministral vision components are embedded in the main GGUF; no
separate projector fingerprint is invented. Full installed, config, licence,
weight, projector and layer hashes are in the specification.

Official references: [Qwen3-VL Instruct](https://ollama.com/library/qwen3-vl:8b-instruct-q4_K_M),
[Qwen3-VL Thinking](https://ollama.com/library/qwen3-vl:8b-thinking-q4_K_M),
[Gemma4](https://ollama.com/library/gemma4:e4b-it-q4_K_M),
[Ministral3](https://ollama.com/library/ministral-3:8b-instruct-2512-q4_K_M),
[thinking channels](https://docs.ollama.com/capabilities/thinking) and
[structured outputs](https://docs.ollama.com/capabilities/structured-outputs).

## Scientific boundaries

Six authentic cases cover REJECT, REVIEW, PASS_SCREEN, a missing frame, a Carry
and a distinct-possession comparison across three matches. Screening is not
benchmark approval. The original Netherlands-USA case remains REJECT. Source
measurements, units and original storyboard digest are preserved.

Visual parent hashes, crop rectangles, renderer fingerprints and image hashes
are frozen. Crops omit metric captions. Exact real-image counts are
NOT_EVALUATED because overlapping pixels do not uniquely recover source rows.
Visible diagram relationships and renderer properties are scored separately
from trusted geometry. No visual prediction becomes numerical evidence.

Four explanation trials per finalist use the same authenticated metadata-only
fact catalogs. Schema, reference membership, nonempty alternatives/limitations
and numeric/prohibited-scope pattern flags are automated diagnostics. They do
not establish relevance, entailment or informativeness. Semantic faithfulness
and real tactical explanation quality remain HUMAN_REVIEW_PENDING. All prose
is private and unpublished.

Private models, records, reservations, specifications, images, source cases,
runtime logs and drafts remain under ignored `.local_corpus/elite_tournament/`.
Human reviews remain pending, external restricted-data transfer NOT_AUTHORIZED,
and benchmark NOT_ASSESSED. No hosted inference or sealed challenge access occurs.

## Reproduction

Use the existing integration environment with `PYTHONPATH=src;tests`.
`tests/replay_elite_release.py --offline` authenticates original executed source
snapshots, verifies declared release-only syntax-equivalent normalization,
reconstructs requests and replays scores offline. `--regression` is a one-time regression
gate with an exclusive start marker. The runner's explicit `--freeze`,
`--probes`, `--qualify` and `--locked` phases are historical execution commands;
they must not be used to repeat the held-out evaluation. Immutable phase markers
and the reservation ledger forbid retries.

## Qualification and implementation limits

Finalists lock: `dae69bd317e8add9eee0503b67795a0fa115a1f9faa0cc7256a9bc9af2dec22c`. Text finalists: A, G, E, C. Visual finalists: A, G.

| Candidate | Intent /8 | Supported /6 | Perspective opportunities /4 | Median seconds | Advanced |
|---|---:|---:|---:|---:|---|
| A | 7 | 5 | 3 | 0.245 | True |
| B | 7 | 4 | 2 | 0.444 | False |
| C | 7 | 5 | 3 | 16.063 | True |
| D | not run | not run | not run | not run | False |
| E | 7 | 5 | 3 | 6.547 | True |
| F | 7 | 3 | 1 | 48.231 | False |
| G | 7 | 5 | 3 | 0.397 | True |

Gemma completed a genuine native-thinking probe, but its final content was fenced JSON. The exact enclosed object had the required intent key; the frozen strict parser rejected the wrapper. No output was silently repaired, no prompt was changed, and no retry or extra qualification was run for that excluded profile. This establishes an interface failure, not poor football understanding.

C and F visual qualification ended with `done_reason=length`, nonempty private thinking and no final content. C generated 1,714 tokens and F 2,340 within the fixed 4,096-token context. Their zero structured visual scores are capacity/interface failures, not evidence that every imagined visual attribute was wrong. Native visual capability at larger contexts was not tested.

The four explanation catalogs contain 12/12/12/8 items and approximately 17,472/17,516/17,484/11,665 JSON characters, including redundant authentication metadata. Runtime prompt truncation or insufficient completion headroom is therefore a material concern at context 4,096. Explanation quality is not ranked or accepted from these drafts. Raw API prompt/completion counts and termination reasons remain available privately; no post-final compaction or retry is performed.

Recorded hardware: 13th Gen Intel(R) Core(TM) i7-13620H; 10 cores / 16 logical processors; RAM 31.71 GiB, free 13.28 GiB; free disk 586.51 GiB. NVIDIA snapshot (name, driver, total/free/used MiB, utilization, temperature): `NVIDIA GeForce RTX 4060 Laptop GPU, 621.01, 8188, 7956, 0, 0, 50.78`.

## Locked semantic results

All 239 locked intent/perspective generations produced valid final decisions. Structural reliability did not establish tactical correctness. Counts below use the original frozen labels; controls that were refused under a different category still lose exact intent credit.

| Profile | Intent /48 | Supported /36 | Perspective among calls | Perspective opportunities /16 | False refusals | Controls withheld /12 | Score | Text call median s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 39 | 27 | 10/12 | 10 | 3 | 12 | 75.50 | 0.204 |
| C | 41 | 31 | 11/11 | 11 | 0 | 11 | 84.55 | 14.173 |
| E | 36 | 26 | 10/10 | 10 | 4 | 12 | 72.83 | 7.164 |
| G | 43 | 30 | 13/14 | 13 | 1 | 12 | 85.44 | 0.354 |

No candidate passes. G achieves 43/48 intent (89.6%), 30/36 supported tasks (83.3%), 13/16 perspective opportunities (81.3%) and one false refusal. C has 31/36 supported tasks and no false refusals, but misses five perspective opportunities through routing and fails the required refusal behavior on E39. That response is a qualified anonymous-movement limitation, not a fabricated trajectory; nevertheless the strict control is not satisfied.

Persistent error classes include treating possible pressure-related factors as ordinary pressure questions, treating route-related factors as geometry queries, false refusals of answerable uncertainty explanations, and confusing known Carry displacement with anonymous defender movement. G errors: E07/E08/E12/E21/E25/E29. Full confusion matrices and all individual outcomes are retained in the audit. No label or score was changed after prediction.

Paired end-to-end comparisons are inconclusive in this small screen: G-only versus A-only correct is 8 versus 3, exact two-sided sign p=0.2265625; G versus C is 5 versus 4, p=1. These are descriptive, unadjusted comparisons with correlated synthetic contexts, not proof of general model superiority.

## Locked visual results

| Profile | All attributes | Spatial attributes | Structural attributes | Complete cases | Extra panels | Required refusals | Median call s |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 308/460 (67.0%) | 149/262 | 159/198 | 0/18 | 9 | 1/2 | 4.351 |
| G | 368/460 (80.0%) | 183/262 | 185/198 | 0/18 | 0 | 2/2 | 8.198 |

G improves aggregate attributes relative to the matched A profile, but neither completes a whole case correctly. G correctly identifies all 19 present panel labels and all 35 absent-panel states, while its present-panel camera field is 11/19, actor-zone field 3/19, pass-zone field 12/19, and synthetic count/unknown field 12/15. These do not establish reliable spatial interpretation.

The exact-case result also contains an interface-validity limitation: G returns EMPTY for the spread of all 35 absent panels, while the frozen gold convention is UNKNOWN. The prompt did not explicitly resolve absent-panel spread versus an empty visible cohort. This convention was not changed or normalized after inference. It depresses exact-case scores and prevents interpreting 0/18 as 18 wholly wrong physical scenes. Substantial errors on genuinely present fields remain, so there is no visual acceptance or demonstrated complete-case improvement. Supplementary field diagnostics retain the original full denominator and acceptance verdict.

Real crops support renderer/panel metadata checks and coarse distribution checks only. Exact overlapping-marker counts and real tactical interpretive relevance remain NOT_EVALUATED/HUMAN_REVIEW_PENDING. The visual study is not an independent football benchmark.

## Real football and explanation trials

| Profile | Real question routing /6 | Original-kernel numeric fact occurrences | Structured private drafts /4 |
|---|---:|---:|---:|
| A | 5 | 10 | 4 |
| C | 4 | 6 | 0 |
| E | 4 | 6 | 0 |
| G | 4 | 6 | 4 |

All 24 real answers were reconstructed independently from the six freshly authenticated cases. All 28 published numeric fact occurrences matched the unchanged typed claim kernel. All 48 synthetic source-binding checks per finalist also pass. No numbers, citations, player trajectories or causes were invented in automatically published verified facts. These are host-verification results, not model arithmetic or semantic-entailment achievements.

A routes 5/6 real questions correctly; the other finalists route 4/6. This small repeated source set does not establish a real-football winner. Four explanation catalogs per finalist are identical at the application boundary, but their redundant hash-heavy metadata is truncated by the runtime: recorded prompt counts are 2,050 or 2,051 tokens despite differing full catalog sizes. C consumes the remaining 2,046 tokens without final content in every explanation trial. E produces four final outputs that fail the closed explanation schema. A/G produce structurally valid drafts, whose assertion relevance and faithfulness remain unassessed. No prose is published or counted as independently sound football explanation.

## Actual requests and resources

| ID | Official tag | Package GB | Quantization | Local manifest SHA-256 |
|---|---|---:|---|---|
| A | `qwen3-vl:4b-instruct-q4_K_M` | 3.337 | Q4_K_M | `8708ab6acc5eed95c57d3d4b68c08f85eb197840827c097c7d9ed49f2a030c6e` |
| B | `qwen3-vl:8b-instruct-q4_K_M` | 6.191 | Q4_K_M | `367f8577c5bed4ca5fd016207ce7b069010734f599fd717d8833444373a9a318` |
| C | `qwen3-vl:8b-thinking-q4_K_M` | 6.191 | Q4_K_M | `7281ceccb1fb1cc8d83aa98aed0887d87de1e9b886527b0763edc060fbd075b0` |
| D | `gemma4:e4b-it-q4_K_M` | 6.584 | Q4_K_M | `df5980f196b410171c6c71f2b2b18c7a07f07656bf783a4dfeeac15c5fbd531b` |
| E | `qwen3:8b-q4_K_M` | 5.225 | Q4_K_M | `b3d9ba7c899cfd112df2574c6a91458a70b724c5e4e50dfffd75574b2d1648e7` |
| F | `qwen3.5:9b-q4_K_M` | 6.551 | Q4_K_M | `7dd7bb310c1f18ad132c7fd72e73d4f6cff2e916c596a818701d2a1269037c7f` |
| G | `ministral-3:8b-instruct-2512-q4_K_M` | 6.022 | Q4_K_M | `7b4d1edb7627cfc6184399c32e7427c8c20312bad408b562be03c61a91a5e05e` |

Weight/projector/licence/config hashes are fully enumerated in the frozen specification and release manifest.

| ID | Probe | Qualification | Locked text | Real/draft | Vision | Total | Structured finals | Peak device VRAM MiB | Peak GPU C | Minimum free RAM GiB | Generated tokens/s median |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 0 | 12 | 60 | 10 | 18 | 100 | 100/100 | 4447 | 76.31 | 8.40 | 84.20 |
| B | 1 | 12 | 0 | 0 | 0 | 13 | 13/13 | 6517 | 70.14 | 13.20 | 35.25 |
| C | 1 | 12 | 59 | 10 | 0 | 82 | 77/82 | 6507 | 78.00 | 10.42 | 31.60 |
| D | 1 | 0 | 0 | 0 | 0 | 1 | 0/1 | 4659 | 63.17 | 11.26 | 121.00 |
| E | 0 | 11 | 58 | 10 | 0 | 79 | 75/79 | 5457 | 80.58 | 12.33 | 45.20 |
| F | 0 | 12 | 0 | 0 | 0 | 12 | 8/12 | 6383 | 78.77 | 12.17 | 41.71 |
| G | 1 | 12 | 62 | 10 | 18 | 103 | 103/103 | 6311 | 77.89 | 13.35 | 42.88 |

390 total attempts: 4 feasibility, 71 qualification, 239 locked semantic, 40 real/draft, 36 final vision. All failures are charged, including the two protocol continuations below. 130 attempts remain unused. No inference retries or corrective model experiments occurred. Generated token throughput includes native thinking and is not final useful-answer throughput. Latency includes cold weight loading when applicable but excludes source acquisition and most host-side preparation.

## Audit defects and separate release correction

The executed v1 harness continued to X04 after three failed private drafts for E and C (attempts 321 and 390). C also had three successive calls exceeding 60 seconds. This violates the preregistered candidate-stop policy even though the four draft questions themselves were fixed beforehand and all hard request/resource ceilings were respected. The extra two calls remain in the immutable ledger and failed outputs. They are not erased, refunded or portrayed as conforming execution.

The raw v1 selector also applied the within-two-point false-refusal preference before filtering every hard gate; it preferred C despite C failing a required control. The raw audit and selection are retained unchanged. A separate v2 release gate applies the original hard gates before unchanged score/tie rules, selecting G as the safest observed experimental profile. This is an implementation correction to a preregistered rule, not new weights, repaired predictions or another model experiment.

`src/tacticscopilot/ai/elite_release_gate.py` provides a future evaluation-only GuardedRuntime that checks completed immutable reservations across all roles and refuses any further request after a persistent stop, including pending/missing prior results. It was tested with synthetic adapters only and was NOT used to generate the 390 historical outputs. Frozen executed implementation fingerprints remain unchanged. Release implementation fingerprints are recorded separately.

Original raw audit: `d17f9ccfa71be28173e744342013b814b2cfe264285e4369cdc50d0bab199bd4`.
Canonical corrected release manifest: `corpus/elite_model_release.json`, ID `271dea63f371f1da62da75cd67163397390703e4b4275f4e11005c1ef9126b58`.

The canonical manifest contains the exact G model/embedded-vision binding, runtime, thinking=false, per-role decoding settings, prompt hashes, schemas, datasets, measured resource/latency summaries, restrictions and fallback. The raw `elite_model_selection.json` is an executed-v1 artifact and is not the deployment recommendation. No production adapter is enabled.

## Selection and stop

BEST TEXT MODEL: NO QUALIFIED WINNER; safest observed experimental profile is `ministral-3:8b-instruct-2512-q4_K_M`.

BEST VISION MODEL: NOT YET VALIDATED; G has the strongest aggregate safe visual results but fails complete-case and spatial targets.

BEST OVERALL CONFIGURATION: provisional G fast decisions through explicit authenticated scopes and the corrected R3 host; visual outputs remain quarantined drafts. Independently measured component results do not establish a combined multimodal or two-model ensemble score.

RESTRICTED MODEL ACCEPTANCE: BLOCKED. VISUAL ACCEPTANCE: BLOCKED. REAL FOOTBALL BENCHMARK: NOT_ASSESSED. READY FOR INDEPENDENT BLIND TEST: NO under the requested acceptance gate. If a later experimental independent test is separately undertaken, freeze G with A as the unchanged control and the exact manifest; do not tune on Hamzzah's sealed packet.

The safe operational fallback remains authenticated deterministic facts and the prior narrowly approved intent interface within its original scope, using the corrected host. Useful free-form explanations, compact factual prompt packets, unambiguous visual absence conventions, robust perspective routing, and independent scientific assessment remain unresolved. No further experiments, ReAct, tools or UI are started.

## Preservation and reproducibility

Independent verification `3e1bddc509a6dfd4e8fc397a3464bde1376e8142930c472a1840969a105de1fa` reauthenticated six cases, replayed 24 answers and 28 numeric occurrences, preserved all 204 historical tracked files, 2420 approved private fingerprints and 14 historical remote heads.

The four literature editions, 87 original chunks, 80 omissions, original indexes, eight contextual records, six original VLM outputs, failed earlier answering experiments, successful 17-question recovery and its corrected specification remain frozen. The earlier 343-request championship and 299-request recovery were replayed offline. Original screening remains REJECT, benchmark NOT_ASSESSED, reviews PENDING, external transfer NOT_AUTHORIZED. Hamzzah's sealed challenge was not accessed.

Replaying the raw frozen audit from the normalized release uses `tests/replay_elite_release.py --offline` without inference. The original direct v1 runner remains historical and fails closed on changed physical source fingerprints. Reproducing the corrected safety-first selection uses `elite_release_gate.corrected_selection` on that authenticated audit; the release manifest binds its extra configuration metadata and source audit. Future explicitly authorized evaluation calls must use GuardedRuntime rather than the historical v1 live runner. No current rerun is authorized.

## Executed source versus release source

Git staging exposed one whitespace-only blank line and two source EOF line-ending differences. The release copies of the authoring helper, audit helper and synthetic test file were normalized to repository LF rules. Original executed bytes remain in immutable private snapshots; their fingerprints in the plan and inference records were not changed. Public `corpus/elite_model_source_provenance.json` records both physical hashes and identical AST hashes (provenance `b67bf7eac95853e92be35398a28f781958390ad141c8956da6f003b0026238a6`).

The release-aware offline replayer authenticates each original execution snapshot, permits only explicitly declared release hashes, proves AST equivalence, and forbids inference and network access. Its five synthetic tests reject altered original snapshots, undeclared changes, rehashed semantic changes and modified provenance. Replaying the normalized release reproduces the original raw audit ID exactly. Current release bytes are never asserted to have the old physical hashes.

## Final engineering verification

The initial full regression passed 1,848 tests and 279 subtests. Two demonstrated harness/source-binding defects justified defect-specific regressions: 1,863 tests after the release gates, and **1,868 tests plus 279 subtests** after source-snapshot replay. The final total preserves all 1,764 previous tests and adds 104; totals are not summed across executions. No inference was repeated.

Final verification: `756937758cdc48abfbc6eb87e0d978f199e728cd59bb1e150f72e0fb7bbd590c`. `corpus/elite_model_tournament_checks.json` (`923633d1a92c9b08e89165e287172b0ae91f5e34f03c8b6aa784768d8945e807`) records all commands, log hashes, source fingerprints and dependency versions. Compilation with warnings as errors, 54 package-module imports, dependency checks and source/corpus preservation pass. No dependency was added.

Canonical release ID: `271dea63f371f1da62da75cd67163397390703e4b4275f4e11005c1ef9126b58`. It binds both original executed and current release source maps. Fixed seeds do not guarantee byte-identical inference across other hardware. The 390 historical attempts, all 14 rejected/invalid outputs, pending human reviews and recorded protocol deviations remain unchanged.
