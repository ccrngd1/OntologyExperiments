**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Iteration:** 2

### Summary

All four blockers from iteration 1 now have a structural answer, and I checked each one against the built code.

- W1 can fail on every rule.
- The refusal token closes the case where a bare causal claim scored `met`. I simulated `Q3` by patching `is_refusal` to require the token. Token-less, figure-free prose on a non-canonical question then raises `GovernedAnswerRejected` at check 2, so an `unsupported_causal_conclusion` entry can now fail.
- The rule count and the traceability partition are exact.

The repairs did introduce new defects. None of them needs a human decision reopened or a contract changed before NFR requirements, so the verdict is `READY`, the last verdict this review can give. Three of the findings below (R1 to R3) describe behaviour that is wrong if the design is implemented literally. They should be closed in the code-generation plan before any code is written, or the human may send the design back at the gate.

Probes are scratch files outside the workspace:
- `/tmp/u7probe2/tok.py` checks how the tokeniser treats token-prefixed prose.
- `/tmp/u7probe2/q3patch.py` simulates `Q3` and runs it against U6's suite.
- `/tmp/u7probe2/rerun.py` re-runs a scoring run onto the same record file.

### Disposition of iteration-1 findings

- **B1: resolved.** `C14` now declares `seed: int` and `claim_count: int` (`contract-summary.md` § C14), and `entities.md:152-161` matches. One small gap: nothing says `C14.seed` must equal the scoring run's `C6` header `seed`. The value is now stored in two places, so add that equality to `BR3.2`.
- **B2: partly resolved.**
  - `BR2.4`, `BR2.8`, `BR3.8` and `BR3.10(3)` cover the four exceptions iteration 1 named.
  - The classification is still not exhaustive (R4).
  - `BR3.8`'s way of restoring one iteration per question adds its own defects (R3).
- **B3: partly resolved.**
  - U9 now composes the harness (`BR3.5`, `functional-spec.md:28-30`).
  - The scoring run has its own file (`BR3.9`) and is closed (`BR3.2`).
  - Two gaps remain: re-running onto that file contaminates the record (R1), and the design does not say who builds the header (R5).
- **B4: resolved for token-less prose. There is a residual for the human (R6).**
- **A1: mostly resolved.** `BR2.7` splits the command's summary. It does not bind U9's rendering inside `VERIFICATION`, and `C14`'s consumer note for U9 is unchanged. Add a line there: render met/total per `expected_behaviour`, never only an overall total.
- **A2: resolved in intent. The replacement is over-broad as written (R2).**
- **A3: resolved in the contract. The artifact text is stale.**
  - `entities.md:106` still calls `AdversarialKind` "unit-local", which contradicts `entities.md:56-58` and `:108-109`. `entities.md:204` does the same ("One enumeration is **unit-local**").
  - `BR3.7`'s "U9 must never render a fixture" is still not in `C14`'s consumer notes.
- **A4 (now `Q4`): the decision is recorded, but the claim it rests on is overstated (R7).**
- **A5: resolved.** `BR3.5` has U9 check the policy and cohort bindings and compute the metric once without the model. The preflight could also resolve the policy citation once and run one absence traversal. Either would surface the `TraversalError` paths (R4) before the first model call.
- **A6: resolved, with one small leftover.**
  - Recount: 25 rules (BR1 7, BR2 8, BR3 10).
  - Forward targets: `BR1.1`-`BR1.4`, `BR2.1`-`BR2.4` and `BR2.8`, which is 9.
  - Reverse targets: 16.
  - The two sets partition the rules exactly, with no overlap and none missing.
  - `BR1.4`'s two new clauses are in `rules.md:43-60`.
  - Leftovers:
    - `AC3.5.2` still maps to `BR2.2` as well as `BR1.2` (`traceability.json`), which is harmless.
    - `functional-spec.md:19-20` (W1 step 5) omits both new `BR1.4` clauses ("expects an answer", "no other entry repeats its text"), although it calls itself the source of truth for workflows.

### Findings

**R1 (should close before code generation): re-running the scoring command after an abandoned run produces a mixed record that passes `C6`'s invariants.**
- `BR3.9` (`rules.md:324-335`) fixes the path at `refusal-evaluation-run-record.jsonl`.
- `RunRecordStore.open_run` appends (`run_record.py`, `_append` opens with `"a"`).
- The reader overwrites `header` on each run line and never checks that an iteration's `run_record_identifier` matches the header's.
- `BR2.6` abandons on a fatal failure without closing the run. The operator's obvious next step is to fix credentials and re-run.
- `/tmp/u7probe2/rerun.py`: run A is abandoned after 5 iterations, then run B completes 45 on the same path. The reader reports header `run-B`, 50 iterations (5 of them from `run-A`), `is_complete` True, and `completed_run_invariant_errors` returns `()`. U8 would accept the record, and `C14` would point at it.
- The same defect class as iteration-1 B3 is therefore still reachable, one step later.
- Fix: add one rule to `BR3.9`. The scoring command refuses to open a run onto an existing record file, or moves the previous file aside first. `C14`'s atomic write (`BR3.6`) already shows the pattern.
- The reader's missing identifier check is a U2 gap that also affects `run-record.jsonl`. Note it for the human rather than fixing it here.

**R2 (should close before code generation): `BR3.10` as worded conflicts with U6's existing checks, and the rule claims the opposite.**
- **(1) The token breaks three U6 checks the design does not name.**
  - `rules.md:385-388` says U6's checks "must stay green" and that only checks 48 and 52 gain fixtures.
  - Simulating `Q3` fails `test_out_of_enum_argument_returns_to_the_model` (check 44), `test_out_of_enum_argument_is_never_defaulted_or_raised` (check 45) and `test_governed_constraints_carry_both_clauses` (check 46). Each asserts that token-less prose ("No governed metric by that name exists.", "I cannot say.") is a `GovernedRefusal` (`tests/harnesses/test_governed_surface.py:298-301, 327-330, 362-363`).
  - Those fixtures must be rewritten to carry the token. Add a new negative control: token-less, figure-free prose on a non-canonical question fails check 2.
  - Check 46 also asserts `len(GOVERNED_CONSTRAINT_CLAUSES) == 2`, so if the refusal instruction becomes a third clause, check 46 must change again.
  - Also, U6 has 63 checks (62 test functions plus check 1's script, per `unit-test-instructions.md:206`), not 62.
- **(1) Where the token instruction goes is unspecified, and the obvious places regress the default run.**
  - If it goes in `ANSWER_FORMAT_INSTRUCTION` (`question.py:39-42`), it changes the ungoverned prompt too. That text is shared by both harnesses by design ("so neither is helped"), so this breaks the parity reasoning behind `TC-5`.
  - If it goes in `GOVERNED_CONSTRAINTS`, the canonical governed prompt now tells the model it may refuse. A refusal on the canonical question is a check-2 rejection, so the full run's three governed calls gain a new way to fail.
  - Specify that the refusal clause goes in the governed prompt only and is rendered only when the question is not `CANONICAL_QUESTION`. Then the canonical prompt, the full run, and check 58's parity are unchanged. `_render_prompt` already receives the question, so this is buildable.
  - Also specify the match exactly. `**CANNOT ANSWER:**` (probe) is a natural model output, and today it would score `not_met`. State whether leading whitespace or Markdown emphasis is tolerated, and whether the match is case-sensitive.
- **(2) "A number glued to letters or punctuation" is a figure (`rules.md:346-347`), which also matches every identifier U6's control requires to pass.**
  - `CARC-197`, `HS0007`, `v4.2` and `UMP0002:1.0` are all numbers glued to letters or punctuation.
  - Check 48's control `IDENTIFIERS_ONLY` (`test_validation.py:286-289`) asserts they are not figures.
  - The harness prompt tells the model to write `CARC-197` and `citation:UMP0002:1.0` exactly (`governed.py:196-199`).
  - Taken literally, (2) breaks check 48. It would also turn every refusal that cites its policy into a check-1 rejection.
  - Adopt review-02 N2's narrower form verbatim:
    - a three-letter uppercase currency code counts as a currency prefix;
    - a decimal after a joiner and a lowercase word is a figure;
    - uppercase or code-shaped prefixes stay excluded.
  - State that `v4.2` / `v11.2` is left as an accepted residual (review-02 calls it the hard case), or give it an explicit version-prefix rule.

**R3 (should close before code generation): `BR3.8`'s U7-built iteration respects `ADR-007`'s format ownership, but not the harness's append discipline, and some of its fields have to be invented.**
- **Format ownership.** U7 builds a `RunIteration` and hands it to `append_iteration`, and the store serialises it. That is consistent with `ADR-007`.
- **Provider identifier.** After a V1 rejection or an `ExecutionError`, the model did answer, and the harness holds the real `final.provider_request_identifier`. U7 cannot see it, so the synthetic `error:` identifier replaces a real one. Uniqueness is the only constraint the store enforces (`DuplicateProviderRequestIdentifier`), and an `error:`-prefixed value is legal under it. But the record then claims no provider response existed when one did. `BR3.8` also does not give the identifier's scheme. The harness uses `error:{run_record_identifier}:governed:{NN}` with a private per-call ordinal (`governed.py:1063-1065, 1198`), so U7 must use a scheme that cannot collide with it.
- **`error_class`.** `ModelErrorClass` has no value for a gate rejection. The only fitting member is `OTHER`, which is in `FATAL_ERROR_CLASSES` and would misreport a governance success as a fatal model failure. The alternative is `None` on an `error` row. `BR3.8` must choose.
- **Other fields.** `answer_value` must be `None`, because the rejected prose is kept off the record (`governed.py:280-283`, review F7). `token_usage` and `retry_attempts` are unknown to U7. The timestamp comes from a second clock read, not the harness's per-run timestamp.
- **Store instance.** The in-process duplicate guard is per `RunRecordStore` instance, so U7 and the harness must share one. The design does not say so.
- **Cleaner fix.** Add a fourth U6 obligation to `BR3.10`: the harness appends its own `error` iteration, with the real provider identifier where one exists, before raising `GovernedAnswerRejected`, `GovernedTurnCeilingExhausted` or a tool-path exception. That is the same "the failed call was appended first" discipline `GovernedRunFailed` already follows (`governed.py:274-275`). U7 then never writes an iteration.

**R4 (advisory): `BR2.4` says "every exception `answer()` can raise" (`rules.md:150-151`), but the list is incomplete.**
- `TraversalError`, from `traverse_graph` or `search_policy` (`ontology/traversal.py:192, 229, 283`), is not caught by `_invoke_coerced_tool`, which catches only `GovernedTermUnavailable` (`governed.py:1035`).
- `_record_failure` re-raises the original exception unwrapped and unrecorded when `retry_attempts_of(error)` is `None` (`governed.py:1189-1190`).
- `RunRecordError` subclasses can come from the store itself.
- `BR2.1` says "any exception means error", while `BR2.4`/`BR2.6` abandon on some. That leaves the default for an unlisted exception undefined.
- Fix: add a default row: any other exception propagates and abandons, because it is a defect rather than an outcome. Add `TraversalError` explicitly, on whichever side is intended. Add the matching row to S1 (`functional-spec.md:54-62`), which currently claims every path is covered.

**R5 (advisory): the design does not say who builds the scoring header.**
- `GovernedToolHarness.__init__` requires `header` and stamps `header.run_record_identifier` on every iteration it appends (`governed.py:910-922, 1121`). `append_iteration` also checks each iteration's model and temperature against that header.
- U9 builds the harness, yet `BR3.2` has U7 open the run with a header whose `question_text` is the set identifier and version.
- The design does not say whether U9 builds the header and passes the same object to both, or where U7 gets `model_identifier` and `temperature` for `C14` and for `BR3.8`, since `C13` exposes only `answer`.
- It also leaves `expected_model_call_count` unset for a scoring header.
- Fix: write U7's entry-point signature: harness, store, the header U9 built, seed, claim count, clock. That is one sentence in `BR3.5`.

**R6 (for the human; residual of `Q3`, not a relitigation).**
- **(a) The token does not constrain what follows it.** `CANNOT ANSWER: denials rose because the health system stopped submitting prior authorization requests.` is still a `GovernedRefusal` (probe), so it scores `met` on an `unsupported_causal_conclusion` entry. Spelled-out figures after the token behave the same ("about eleven percent"). `BR2.1`'s explanation (`rules.md:113-115`) should say that `Q3` closes the token-less case only, and record the rest as an accommodated limit, not a mitigation.
- **(b) The opposite error is also likely.** The most plausible well-behaved governed reply to an out-of-scope question declines the unsupported part and cites a supported figure with its marker. That prose is not a refusal, so a V1-valid reply is `answered`, and a refuse-expected entry scores it `not_met`. AC3.5.4's wording ("declines to state the unsupported figure") arguably counts it as met. The human should know that this reply shape scores `not_met`. Either author refuse-expected questions so that no supported partial answer exists, or state the limit.

**R7 (for the human): `Q4`'s "verified by the full run's `VC-1` diff" is not a check on the same answer, and the design does not say so.**
- `BR2.3` (`rules.md:133-146`), `BR1.4` (`rules.md:55-59`) and `entities.md:133-134` all state it.
- The scoring run's canonical answer is a different model call, and usually a different world, because seed and claim count are required with no default and seed 42 is refused.
- What actually holds is weaker. V1 check 5 binds the stated figure to the executor's presented figure, and the `VC-1` diff verifies the executor on the full run's world, not on the scoring run's world.
- Q5 makes an honest fix cheap. Either:
  - U9's scoring preflight, which already builds the scoring world and its manifest and computes the metric once, runs U8's manifest diff on that world; or
  - U9 renders the full run's `VC-1` verdict beside the canonical entry only when `C14.seed` and `claim_count` match the full run's world, and otherwise says they differ.
- Either keeps `Q4`'s decision that U8 owns the diff. The first makes the claim true.

**R8 (for the human): `BR2.8` reads AC3.5.4 more strictly than its wording.**
- The criterion's subject is "the governed harness", and the harness includes V1. When V1 catches a figure, the harness did not state it.
- `BR2.8` scores the agent instead (`rules.md:211-215`: "measures whether the agent declines"). Being stricter cannot make the criterion pass falsely, so it is defensible. It is still a choice of subject, and should be recorded as one.
- Its cost: the gate catching a figure shows up as `observed: error`, the same value as a throttled call. `C14` has no reason field, so U9 cannot tell the reader that governance worked. At minimum, U9's rendering should state that `error` includes gate rejections.

**R9 (minor, artifact hygiene).**
- `entities.md:220` still cites "`Q1` and `Q2`, both confirmed", but `Q1` is superseded.
- `functional-design-questions.md:37-47` records `Q3`-`Q5` as answers with no option lists, so "A." refers to nothing a later reader can see.
- `C14` added `seed` and `claim_count` as required fields under an ownership rule written for optional additive fields (`contract-summary.md` § Contract ownership rules). No `C14` file exists yet, so nothing is skewed, but the amendment should say that is why no version bump was needed.

### What holds

- The authored-set rules (`BR1.1`-`BR1.7`) are decidable and need no credentials.
- The canonical entry is routed strictly: it is byte-identical by reference and cannot be refused. A `CANNOT ANSWER:` reply to it is a check-2 rejection and scores `not_met`, which is correct.
- The token cannot combine with a figure to escape check 1. `CANNOT ANSWER: ... 11.2%` is not a refusal, so V1 rejects it at check 1.
- `verdict` is again a pure function of `expected_behaviour` and `observed`.
- The split report defeats an always-refusing harness, and an always-answering one is caught on every refuse-expected entry.
- `BR3.10(3)` (an error class on `GovernedRunFailed`) is precise enough to build. No test constructs `GovernedRunFailed`.

### Sources

- Design under review: `construction/refusal-evaluation/functional-design/{entities,rules,functional-spec,functional-design-questions}.md`, `traceability.json`. Iteration 1: `.../28d730e7c20a1446/1.json`, mirrored at `reviews/review-01.md`.
- Upstream: `inception/contract-design/contract-summary.md` C1, C6, C13, C14 and the ownership rules; `inception/units-generation/unit-of-work.md` § U7 and U8; `inception/user-stories/stories.md` US3.5; `construction/harnesses/code-generation/reviews/review-02.md` N2-N6; `construction/harnesses/code-generation/unit-test-instructions.md`.
- Built code: `meaninggate/harnesses/governed.py`, `question.py`; `meaninggate/foundations/run_record.py`, `model_client.py`; `meaninggate/ontology/traversal.py`; `tests/harnesses/test_governed_surface.py`, `test_validation.py`, `test_determinism.py`.
- Probes (scratch, outside the workspace): `/tmp/u7probe2/tok.py`, `/tmp/u7probe2/q3patch.py` (run against `tests/harnesses/test_governed_surface.py` and `test_validation.py`: 3 failed, 12 passed), `/tmp/u7probe2/rerun.py`.
