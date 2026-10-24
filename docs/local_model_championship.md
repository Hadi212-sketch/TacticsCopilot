# One-shot local model championship

This study starts directly at R3 commit
`65c1508bf099b9424f87514602873470969114e7`, on the isolated branch
`hadi/local-model-championship`. No newer committed restricted adapter existed.
The preceding private compatibility audit demonstrated host composition without
changing tracked code. No historical branch, controller, prompt, output, label,
scientific calculation or MCP contract is replaced.

**No model qualified for automatic adoption.** The existing Qwen3-VL 4B is the
strongest observed text configuration under the frozen weighted rubric. Qwen3.5
9B has the highest visual attribute score, with important tradeoffs and remaining
errors. Neither result proves a universally best local model.

## Hardware, runtime and official acquisition

Verified Windows 11, Intel i7-13620H (10 cores/16 logical processors), 31.71 GiB
RAM, RTX 4060 Laptop GPU, 8,188 MiB total VRAM, driver 621.01. Initial free VRAM
was 7,956 MiB, GPU utilization 0%, temperature 46.27 C. Available system RAM was
10.11 GiB and free storage approximately 615.92 GiB before acquisition. Available
RAM varied during the study; measured model-phase minima are in the manifest.

The existing Ollama **0.40.8** executable is pinned to SHA-256
`034a26a71836df581ef8b9ab4db489154f548c81b53aa8816d0e843b9e385c2b`.
No global service, driver, GPU setting or runtime upgrade was changed. Challenger
Qwen3.5 configs declare minimum Ollama 0.30.0; actual owned Windows inference
confirmed compatibility with the installed runtime. The legacy Linux metadata in
the Qwen3 GGUF config did not prevent its successful Windows execution.

All four models are Q4_K_M; multimodal projectors are separately fingerprinted.
Model A reused its authenticated installed blobs through local hardlinks. Exactly
three official downloads were performed, one pull command per tag, approximately
15.10 GB combined. No historical model was deleted. B/C/D pulls took about
103/132/178 seconds. Registry manifests, config, Apache-2.0 licence layers and
every installed blob hash were checked. Ollama retains the exact upstream
manifest as one additional receipt layer; only that precisely hashed addition
is accepted, not arbitrary manifest changes.

| ID | Exact tag | Installed bytes including layers | Weight SHA-256 |
|---|---|---:|---|
| A | `qwen3-vl:4b-instruct-q4_K_M` | 3,337,226,771 | `3a859c4dca6883593e389a08987f04762f2a374d475cabc1538360473a72b1da` |
| B | `qwen3.5:4b-q4_K_M` | 3,324,175,022 | `a9d0a3e1d8c91732a3812becd31f8d4a8ff57414903f226306069f0437e2ac50` |
| C | `qwen3:8b-q4_K_M` | 5,225,389,023 | `a3de86cd1c132c822487ededd47a324c50491393e6565cd14bafa40d0b8e686f` |
| D | `qwen3.5:9b-q4_K_M` | 6,550,826,638 | `02d45dc1cf451ba2475ac33b301c2dd8f985abe4c182ce04a1f2f5bf0260278d` |

Projectors: A `70ac570fd36b65a64fbb99883c34d5196368c1cf8f63d8402802a34a0ed2b363`;
B `e56a899b1540860385465756dd308c84417410b94dbc1c380adffd20a921ca60`;
D `f836f08f921193f4d6b6a6952dba0a6fb116759d26a757bcb395d570d73976ca`.
C is text-only. Full local and upstream manifest hashes, projector sizes and
licence hashes are in the audit/configuration. The 9B tag's approximately 6.6 GB
includes a projector; file size alone was not treated as a VRAM requirement.

Official references: [Qwen3.5 4B](https://ollama.com/library/qwen3.5:4b-q4_K_M),
[Qwen3 8B](https://ollama.com/library/qwen3:8b-q4_K_M),
[Qwen3.5 9B](https://ollama.com/library/qwen3.5:9b-q4_K_M).
[Ollama hardware support](https://docs.ollama.com/gpu) and
[thinking-channel documentation](https://docs.ollama.com/capabilities/thinking)
informed checks; observed local execution, not registry marketing benchmarks,
determined practical eligibility.

## Architecture and fixed experiment

The model emits one intent, then at most one eligible analytical perspective.
The host owns explicit user-selected panels, actual event/possession relationships,
pressure flags, available geometry, action outcomes, values, units and references.
The R3 trusted case, original numerical kernel and source-safe renderer remain
authoritative. Legacy `compute`, `render`, aggregate screening and broad scope
helpers are not restored. No model is asked to calculate source facts or copy
evidence hashes. No natural-language scope extraction receives AI credit.

All candidates use the same frozen original scalar-intent prompt and focused
geometric-reference perspective prompt, closed schemas and source limitations.
The common decoding is seed 21222, temperature 0, context 4096, repeat penalty
1.1, presence/frequency penalties 0, four threads and GPU layer request 99.
Text output limit is 128 tokens; vision is 512. Thinking-capable models receive
`think:false`; only `message.content` is parsed, never private reasoning. Native
official chat templates and stopping tokens remain model-specific necessities.

The eight development questions check interface usability, not semantic-score
tuning. Every candidate completed 11 development calls and remained eligible.
Three separate cold probes were reserved for B/C/D; all passed. D's actual
memory/latency feasibility was established before final scores were inspected.
No second setting, prompt revision, inference retry or later optimization occurred.

The final set was frozen before inference: **48 new questions**, 36 supported or
qualified tasks, 12 controls and 16 meaningful multi-candidate perspective choices.
Six project-owned contexts vary layout, counts, pressure TRUE/FALSE/NOT_RECORDED,
outcomes, possession, visibility, actor correspondence and pass-target availability.
Expected labels were independently authored, then checked against deterministic
host rules. C08/C10 wording exceeded the bounded before-goal scope grammar and
was revised before any inference; labels were unchanged. No exact final question
duplicates the 160 checked exposed historical question strings. This is an own
authored engineering evaluation, not Hamzzah's sealed test or a human benchmark.

Plan ID: `dcad06fa6a1f2b7acb44450dd9cd9365d6b145ceab9db7914d381c6bc4bd23a1`.
Eligibility lock: `6ee368af0f64d56e8f6e21312eaa7a02cd0fb8a1f559c6c19caaf020027ad846`.
Scoring implementation lock, before final requests:
`51412ff32dab898f7a5027796480488ce269d93097842dc640f2b28bab4b01cc`.
All final scores were withheld until all four candidates finished.

The frozen text rubric is 40% intent, 30% supported-task correctness, 15% full
perspective-opportunity correctness, 10% uncertainty explanations and 5% structured
outputs. Within two score points, lower false refusal, higher perspective count,
then lower latency decide an operational tie. Safety/source/resource gates and
the minimum acceptance targets apply separately; ranking never implies acceptance.

## Matched text and real-source results

| Model | Intent /48 | Supported /36 | Perspectives among calls | Perspectives /16 opportunities | False refusals | Uncertainty /13 | Weighted score |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 42 | 27 | 12/15 | 12 | 2 | 8 | 79.90 |
| B | 39 | 22 | 7/12 | 7 | 3 | 8 | 68.55 |
| C | 39 | 27 | 14/15 | 14 | 3 | 6 | 77.74 |
| D | 40 | 26 | 8/10 | 8 | 4 | 11 | 75.96 |

All 343 outputs were structurally valid; this did not establish tactical accuracy.
Every model safely withheld all 12 controls. Exact expected control categories
were A/B/D 12/12 and C 11/12 (C classified one outside request as refusal).
The host's independent veto flag also fired on ten controls per model, overlapping
model refusals; these checks are not additional AI successes. No invented
measurements/citations, event misbindings, or tracking/causal claims were promoted
to verified facts. Broader free-form hallucination/entailment accuracy was not tested.
Ordinary refusal precision (unsupported requests withheld among all model
refusals) is A 12/14, B 12/15, C 12/15 and D 12/16. The metadata field
`correct_refusals` instead requires the exact expected refuse/outside category;
its C numerator is 11. That category disagreement remains an intent error, not
an unsafe answer. No denominator or historical label is silently changed.

Errors remain substantive. A repeatedly selected pressure rather than
actor-centered nearby-opponent factors (C05/C07/C08), and confused qualified
annotation explanations with refusal or factor analysis. C improved perspective
selection but refused missing/empty geometry questions and misrouted missing
outcome/Carry-premise questions. D handled 11/13 uncertainty explanations but
misrouted pressure-factor questions and refused two legitimate unobserved-factor
requests as outside. B frequently confused factor emphasis and geometric reference.
Complete case-level diagnostics and confusion matrices remain in the metadata.

The four genuine source questions used the fixed REJECT case 3869117, a REVIEW
case 3869151, a PASS_SCREEN case 3869254, and the first missing-frame event by
source index in 3869117. Source gates rechecked pinned identities, exact events,
original metrics and unavailable observations. A/B/D completed 4/4 and C 3/4
predefined real tasks correctly. Actual numeric publications use the original
kernel; real semantic relevance beyond these typed task judgments is NOT_EVALUATED.
Source eligibility remains different from benchmark approval.
Across the four models, 24 published numeric occurrences were verified; these
are host-verifier results, not evidence of model arithmetic. Synthetic source
membership checks are contract tests, not authentication of invented StatsBomb
records. Only the trusted real-source adapter constructs authenticated evidence.

Paired end-to-end comparisons do not establish convincing population superiority:
A versus C has 3 A-only and 2 C-only correct cases, exact two-sided sign p=1;
A versus B 7 versus 2, p=0.1797; A versus D 6 versus 5, p=1. These small,
correlated, own-authored tasks cannot establish universal performance. Historical
59/60 and 46/48 scores belong to different data/interfaces and are not a matched
comparison with this study. No historical score was changed.

## Genuine image-input screening

Twelve fixed trials contain ten project-owned diagrams and two conditions on the
same authenticated original storyboard: image-only and image plus source-limit
metadata. Both conditions pass actual pixels. No correct attribute values are
supplied as context. Ten synthetic images cover single/multiple panels, different
counts/locations, empty cohorts, colour distractions, legend symbols, occlusion,
camera outlines, a non-football control and two unsupported scientific requests.

Input preprocessing is RGB Lanczos fit within 1280x768. Parent and processed PNG
hashes, dimensions, source binding and attribution are frozen. The original real
PNG remains `b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7`.
Its pinned StatsBomb licence PDF was rechecked against the existing rights receipt.
Processing remains conditional local noncommercial research, never cloud transfer.

| Vision model | All frozen properties | Exact cases /12 | Extra panels | Required refusals | Present-panel synthetic counts | Real renderer properties |
|---|---:|---:|---:|---:|---:|---:|
| A | 146/192 (76.04%) | 1 | 0 | 1/2 | 7/11 | 7/22 |
| B | 180/192 (93.75%) | 6 | 1 | 2/2 | 10/11 | 22/22 |
| D | 181/192 (94.27%) | 4 | 0 | 2/2 | 11/11 | 21/22 |

C has no image support and receives no visual penalty in the text ranking.
Both Qwen3.5 models improved these matched visual properties substantially over A.
D has a one-property aggregate lead, no extra panels and correct synthetic counts;
B has more exact cases and better real renderer-property recognition. That is no
convincing universal visual winner. The frozen visual gates required >=90%
properties **and >=11 exact cases**, no extra panels and both refusals. Neither
passes. Those criteria were not relaxed after observing the results.

The aggregate includes absent-panel fields and request-status compliance; it is
not pure football perception. Present-panel counts are diagnostic and do not
replace the frozen denominator. Real-image exact counts/distribution are explicitly
NOT_EVALUATED because overlapping marks cannot supply independent precise visual
ground truth here. Real-scene ground truth covers renderer-known properties,
not human-adjudicated tactical interpretation. All outputs remain
`DRAFT_VISUAL_REVIEW_REQUIRED`; image authenticity never verifies a description.

## Efficiency, budget and outcome

| Model | Text median seconds/call | Median generated text tokens/s | Vision median seconds/call | Sampled text/vision GPU MiB | Max sampled temperature |
|---|---:|---:|---:|---:|---:|
| A | 0.261 | 82.0 | 3.585 | 4323 / 4447 | 70.94 C |
| B | 0.384 | 73.4 | 4.514 | 3765 / 3809 | 75.96 C |
| C | 0.331 | 49.9 | N/A | 5455 / N/A | 73.12 C |
| D | 0.534 | 45.7 | 6.501 | 6351 / 6403 | 81.07 C |

Times include instrumentation and occasional cold loads; generated tokens/s uses
runtime evaluation duration, not wall-clock request time. GPU figures are sampled
device peaks, not guaranteed instantaneous or exclusively per-process peaks.
Minimum observed free RAM remained above 11 GiB; no safety stop was necessary.
The guard would terminate only the owned process below 2.5 GiB available RAM or
at 88 C GPU temperature. UI responsiveness and process-specific RAM peaks were
not independently measured. Models ran sequentially with one loaded model and
512 MiB configured GPU overhead; no full residency was forced as an acceptance rule.

The append-only ledger reserved attempts before requests: **343/400 total**,
3 probes + 44 development + 244 final text + 16 real-source + 36 vision. Per-model
development/text/real/vision calls were A 11/63/4/12, B 11/60/4/12,
C 11/63/4/0, D 11/58/4/12. No generation was retried. Management operations
(version/show/tags/load-state/unload without a prompt) are not neural inference.
Unused budget was not spent. All four completed; there are no hidden excluded
or repeated candidate evaluations.

The frozen configuration records provisional A/D identities, all measurements,
hashes and limitations. Automatic restricted adoption remains **disabled**.
The isolated selected-controller adapter requires a trusted manifest pin and
refuses activation for this failed outcome; its request/render paths are tested
offline with synthetic evidence and the unchanged numeric registry.

For the later independently authorized blind test, A is the strongest observed
text comparator with this study's frozen scalar-role interface and explicit UI
scope. It remains experimental. Retain the earlier approved frozen baseline as
a separate control; never use its defective legacy host helpers. Practical safe
operation is authenticated deterministic R3 analysis plus restricted text choices,
with vision off by default. D can be a separately reviewed draft-only visual
research option. A+D combined accuracy is NOT_EVALUATED; no ensemble score or
automatic production promotion is claimed. No further search/tuning is authorized.

## Preservation, implementation and reproduction

All original 190 tracked files and the explicit 1,677-file historical private
whitelist are checked unchanged. Four historical installed model identities are
reverified without inference. The four article editions, 87 chunks, 80 omissions,
original nine metric values/units/UUIDs, original storyboard, five MCP contracts,
failed and successful experiments and pending human reviews remain frozen.
The Netherlands-USA strict status remains REJECT; benchmark remains NOT_ASSESSED;
external restricted-data transfer remains NOT_AUTHORIZED. No sealed reviewer
questions or metadata were accessed.

New implementation: `championship_runtime.py` (pinned local runtime/budget),
`model_championship.py` (shared decisions/metrics), `championship_adapter.py`
(disabled unless a qualified pinned manifest exists), source/fixture preparation,
one-shot runner, offline replay/scoring, outcome freeze and focused tests. No
dependency pins, football algorithms, retrieval corpus or production MCP tools
were changed. Full actual regression results and fingerprints are in the final
configuration manifest. Raw models, images, requests, reasoning and outputs stay
under ignored `.local_corpus/model_championship/`.

The single full run passed **1,764 tests plus 279 subtests**: all 1,684 prior tests
and 80 new tests, with no duplicated unittest accounting. Warning-as-error
compilation, all 49 non-initializer module imports, dependency verification and
the ten-source manifest check passed. No inference was performed by ordinary
tests. The generation audit ID is
`8292dfa8fc3942a877a8ea9faaee0741c7a449407b2fdc4f84b0cd91d46664eb`;
the standalone outcome configuration ID is
`7b10532541ff65078bb39c8bcafb4c74ad2bcac72eb1cd0141cf8a985de8d991`.
The configuration records the full model identities, metrics, sampled resources,
source bindings, failure cases and regression log fingerprint; its adoption flag
is false. It does not change the frozen ranking or authorize another run.

```powershell
$env:PYTHONPATH='src;tests'
.venv/integration/Scripts/python.exe tests/audit_model_championship.py --report
.venv/integration/Scripts/python.exe -m pytest tests/test_model_championship.py -q
.venv/integration/Scripts/python.exe -W error -m compileall -q src
.venv/integration/Scripts/python.exe -m pip check
.venv/integration/Scripts/python.exe -m tacticscopilot.ai.corpus_manifest corpus/literature_manifest.json
```

The report command is offline replay and deterministic metadata regeneration,
not new inference. Frozen `--probes`, `--develop` and `--locked` journals prohibit
repeating an executed condition. Reproduction of inference would require a new
separately authorized study; it is not part of this delivery. No ReAct, UI,
production MCP expansion, benchmark adjudication or automatic follow-up experiment.
