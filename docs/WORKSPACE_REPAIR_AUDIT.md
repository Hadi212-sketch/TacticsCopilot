# Workspace usability and evidence-first AI repair

Starting commit: `b7a751234c461e8994c64f10c3cc503e75bc9a83`.
Branch: `hamzzah/step114-balanced-readiness`.

**Current scope: a local research prototype with a functioning evidence-first
AI workflow. This is not general model qualification or a completed benchmark.**
Historical autonomous-planner failures and v7 model-readiness scores remain
preserved. No weights were trained, source thresholds changed or human labels
created during this repair.

## Usability problems and corrections

The previous search accepted a literal team-name substring, so typing
`Netherlands USA` produced no fixture. Matches were not initially populated;
inactive AI modes looked like broken controls. Loading/reselection could leave
stale results, previews were synchronous, and the 20-result session limit
eventually prevented further operations.

The revised page:

- Automatically loads the 15 eligible knockout fixtures using authenticated
  metadata. Both-team search and the explicit USA/United States search alias
  filter that actual menu; match IDs are never changed or substituted.
- Provides a one-click, explicitly named Netherlands-USA example, genuine
  sequence choices, plain instructions and editable question suggestions.
- Marks incomplete sequences and explains why analysis/preview is unavailable.
  Empty questions also have an explicit prompt rather than an unexplained button.
- Shows only configured answer modes. The local server in this session was
  explicitly started with the research model enabled; startup without that
  flag still uses verified facts only.
- Shows incremental actual tool progress, elapsed time and first-load feedback.
  The question remains editable; source selection is locked during its job so
  a response cannot silently switch to another sequence.
- Separates AI drafts from verified values. Display rounding does not alter
  exact values, units or source references in Source details.
- Labels period-local timestamps with 1H/2H/ET1/ET2, rather than suggesting the
  second half's source timestamp is an absolute match-clock time.
- Clears old results on source changes, ignores stale discovery responses and
  refreshes a stale local session token once without weakening origin checks.
- Queues previews through the same single-job boundary, exposes local full-size
  storyboard links, and makes authenticated research citation links usable.
- Retains only the latest 20 completed results in memory without permanently
  locking the session. This removes no saved source/model/training/cache file.
- Moves project evaluation administration into a collapsed section and provides
  keyboard-accessible tabs, visible focus states and a responsive layout.

## AI execution: what actually changed

The earlier fully model-selected action loop remains available as `run()` for
its original experiment. It is not silently relabeled as successful. Its only
functional addition is a bounded progress callback.

The default web path is `run_assisted()`:

1. The trusted host retrieves the required selected observations and exact
   metrics using the unchanged football/MCP/authentication pipeline.
2. The real local model selects one bounded analytical intent through a native
   JSON enum. Abstention, invalid outputs and unsupported requests remain
   possible; these are not repaired into successful model decisions.
3. Actual SDK literature/validation operations execute, and C also renders the
   authentic selected storyboard. Reauthentication must match the first source
   snapshot's record and authentication fingerprints.
4. The local model receives the actual resulting evidence and produces a
   separate draft. C receives the genuine local image; B does not.

Mandatory retrieval is explicitly **host orchestration**, not credited to the
model as autonomous planning. The trace records this distinction. A failed AI
stage retains already verified facts and reports AI unavailability instead of
discarding the dossier or fabricating an answer.

Geometry is not delegated to visual guessing: counts, nearest-observed distances
and cohort areas remain deterministic original measurements. This is a product
reliability measure, **not evidence that the weights' general visual reasoning
improved**. The original four failed readiness gates and negative qualification
remain unchanged. Generated prose and pixel interpretations are still untrusted;
no general semantic-entailment or human-review certification is claimed.

## Actual local checks

The genuine Netherlands-USA case retains match `3869117`, indices 636/640/641,
the original three UUIDs, strict REJECT and benchmark NOT_ASSESSED.

| Assisted mode | Actual model calls | Actual SDK tool calls | Exact historical numeric checks | Result |
| --- | ---: | ---: | ---: | --- |
| A: verified facts | 0 | 9 | 9 | AVAILABLE_WITH_LIMITATIONS |
| B: AI and local research | 2 | 11 | 9 | AVAILABLE_WITH_LIMITATIONS |
| C: B plus storyboard | 2 | 12 | 9 | AVAILABLE_WITH_LIMITATIONS |

The image digest still matches:
`b03c152d211aa3cd33b7b943414445a314c4df56bddcd7caac4cb3fc1c811bf7`.
These are engineering executions on an exposed case, not scored final A/B/C
results or a claim of semantic correctness. Timing was not a controlled speed
experiment. Raw answers and images remain private.

Actual HTTP tests additionally confirmed that a pressure-annotation question
routes to `pressure`, returns a draft and retains nine verified values. A demand
to guarantee an unseen-defender absence and prove a cause routes to `refuse`;
the host veto prevents a draft while preserving nine independent numeric facts.
Host safeguards are not credited as model-level safety qualification.

A second actual C execution used the first strict machine-pass case in the
previously authenticated inventory, selected by that fixed order rather than
by model outcome: match `3869254`, indices 178/180/183, candidate
`3869254:1:72706484-640c-4978-87bb-04e7d1311326`. The model routed to `shape`
and returned a draft in two calls. Nine numeric values verified, and source
record/authentication fingerprints matched the prior review inventory. Its
image digest is `cbb83587d15b0eff6ea68d521c65bc6213ae43ae51c7db47819b32054100a56e`.
Strict PASS_SCREEN remains a machine result, with benchmark NOT_ASSESSED and
human review pending. This adds another engineering case, not a human quality
score or a new benchmark entry.


Browser interaction checks reproduced and then resolved the two-team search,
tested the genuine example, question suggestions, an empty question, missing
snapshot feedback, successful A results, source tabs and local preview. Preview
completion and image loading were checked through structural metadata; no real
image pixels or raw genuine model prose entered a hosted prompt. At the checked
desktop viewport the page had no horizontal overflow. The blank workspace was
visually inspected separately from restricted source artifacts.

The added offline synthetic controls cover routed execution, all nine facts,
unchanged inputs, image-only-in-C, progress completion, abstention/invalid-route
retention, unsupported guarantees, source-scoped match menus, rolling result
retention, actionable busy errors, asynchronous previews and UI safeguards.
These test doubles are not model-performance results. The final complete suite passes **2,882 tests plus 283 subtests** in 445.75
seconds. All 10 new tests are included; the 48-test focused run overlaps and is
not added again. Node syntax, Python compilation and both environment dependency
checks also pass. Exact metadata is in `corpus/workspace_repair_audit.json`.

## Evaluation and proposal status

The assignment requires a meaningful evaluation. Independent student judgments,
agreement/adjudication and an A/B/C comparison are part of the project's proposed
evaluation design; they are not prerequisites for clicking app controls. The
owner explicitly postponed the final labels and official scores. Neither is
manufactured here.

The original fixed pool remains 44 semantic / 31 complete / 29 non-pilot, strict
4 PASS / 24 REJECT / 1 REVIEW. A strict machine pass is not human acceptance.
The conditional 22-case research pathway is still unapproved; no 30-case success
claim or threshold relaxation occurs. The students must personally label later
and document any jointly reviewed change to the final evaluation plan.

Use [LOCAL_INTELLIGENCE_WORKFLOW.md](LOCAL_INTELLIGENCE_WORKFLOW.md) for startup.
To reproduce the current genuine workflow, use the existing smoke runner with
`--live --research-model --assisted`, the documented model/corpus paths and a
new private output directory. Do not confuse this with the older autonomous
experiment or the separate generation-only diagnostic.

The repaired prototype is available for **local research testing**. It remains
loopback-only, with source/PNG content outside MCP, no hosted inference, no
new dependencies and no external source-image transfer. Original model assets,
source caches and previous experiment records are retained. Core scientific
modules, screening rules, five original MCP contracts and benchmark decisions
are unchanged.
