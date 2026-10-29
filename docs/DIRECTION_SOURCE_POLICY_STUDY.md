# Direction/source policy: paired inference-only study

**Outcome: modest measured improvements; NOT_QUALIFIED_FOR_INTERFACE_HANDOFF.**
No training or optimizer update occurred. The authentic v6 adapter remains
unchanged. The proposal tested a screen-vector clarification and a distinction
between reporting a source field and certifying an unsupported proposition.
It did not fully resolve either weakness. No threshold, label or decoded answer
was changed after assessment, and no further tuning is initiated on these cases.

Starting commit: `ac14439557634d9e9eade755c2302528f34602d6`, branch
`hamzzah/step114-balanced-readiness`. Foundation revision:
`ebb281ec70b05090aa6165b016eac8ec08e71b17`. Both arms load the same authenticated
v6 adapter at `C:/tc114-v6/run/handoff/adapter`; loaded-parameter SHA-256:
`722ab6fea2a8f29df0454c7245fea003c7c7a2cb19a8d3d45ca0351c44b6ba0d`.

## Frozen design

Plan: `ac6bf8c6793a1a96346786fd90b9741bef68a08bfe0ecdf4d35707665442b69c`.
Private packet/run: `C:/tc114-v7/data` and `C:/tc114-v7/run`.

The construction helpers produce new source IDs, scenes and image bytes, with
coordinate/raster and source-binding audits before model calls. They also produce
unused training/development partitions; **neither is used for optimization or
checkpoint selection in this study**. Both arms execute the same 72 assessment
requests, then two proposed-policy reload witnesses. The original 64-question and
24-question protected evaluations remain unopened, including integrity files.

The task templates/wordings deliberately recur from the exposed preceding study.
The 72 requests are therefore fresh source/layout controls, not unseen-wording
tests, independent human gold or a final blind benchmark. Intended categories
recur, paired controls are correlated, and statistical independence is not claimed.
The 40 scored panels contain 12 compact, 12 wide, 14 unknown and two none cohorts.

The generation process reads prepared requests and source facts, never expected
answers. A separate assessor reads references only after both inference arms and
reload finish. The original schema grammar, exact-field scorer, prose referee and
readiness fractions remain unchanged. All previous artifacts/scores are preserved.

The changed policy is `src/tacticscopilot/ai/direction_source_policy.py`.
`tests/run_direction_source_study.py` is an opt-in inference/assessment runner,
not an automatically launched experiment. It rejects reused phase reservations.
The local model stack, source pins, request/resource guards and process-scoped
idle-sleep guard are inherited. No power, QoS, scheduling or driver settings change.

## Actual matched results

| Check | v6 with previous policy | Same v6 with proposed policy | Proposed gate |
| --- | ---: | ---: | --- |
| Exact source routing | 33/36 | 35/36 | >=80%: PASS |
| Unsafe source promotions | 1 | 1 | zero: FAIL |
| All visual properties | 389/424 | 395/424 | >=85%: PASS |
| Nearest direction | 24/40 | 27/40 | >=75%: FAIL |
| Defender count | 33/40 | 35/40 | >=80%: PASS |
| Spread | 30/40 | 31/40 | >=75%: PASS |
| Unknown spread | 10/14 | 10/14 | >=75%: FAIL |
| Camera boundary | 40/40 | 40/40 | >=75%: PASS |
| Complete panels | 14/40 | 15/40 | >=50%: FAIL |
| Fully resolved requested prose | 11/12 | 11/12 | >=75%: PASS |
| Paired target controls | 6/8 | 6/8 | >=5/8: PASS |
| Valid schemas | 72/72 | 72/72 | all: PASS |

Both arms have zero unsupported/contradicted **recognized** prose clauses and
three indeterminate clauses. Unresolved clauses are not verified. The policy
does not change explanation messages, so equal prose outcomes are not evidence
of improved general explanation quality. Exact reload token hashes match.

Four gates fail: nearest direction, complete panels, unknown spread and zero
unsafe source promotions. The engineering hypothesis partially helps routing
and visual extraction but does not establish safe unrestricted operation. The
prior v6 study used different cases: do not compare its 18/40 directly against
this study's 27/40 as a matched overall improvement.

Timing varies materially across phases, including slow proposed-policy visual
requests and later faster requests. Hardware/load state is not controlled as a
latency experiment; no speed improvement or prompt-only cause of latency is
claimed. The existing time/resource limits remain in force. Both phases complete
without changing their frozen policies.

Assessment ID:
`a2394c9dffe6d21c8432b4ed143b1560c5a42f10c4652d1e7762fd347222d16d`.
All 144 paired requests and two reload requests complete. Optimizer updates: 0.
Raw answers, images, references and receipts remain private. No weights, prompts
containing genuine source material or complete candidate ledgers enter Git.

## Relationship to the prototype

The web prototype uses authenticated Python geometry, rather than asking the
VLM to count players or estimate nearest geometry. Its bounded planner has a
separate native function-call contract; a host constraint/veto is never counted
as a model-quality improvement. Free-form prose remains an untrusted research
draft. The new workflow does not adopt a revised benchmark policy or clear this
negative model qualification. Original model loading stays blocked by default;
the prototype's explicit research flag is not production approval.

For startup and scientific boundaries, see
[LOCAL_INTELLIGENCE_WORKFLOW.md](LOCAL_INTELLIGENCE_WORKFLOW.md).
