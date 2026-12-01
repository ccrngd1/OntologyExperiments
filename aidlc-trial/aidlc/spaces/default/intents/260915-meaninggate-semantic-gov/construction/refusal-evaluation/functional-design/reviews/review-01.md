**Verdict:** NOT-READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Iteration:** 1

### Summary

The authored-set half (W1, `BR1.1` to `BR1.5`) is sound, checkable, and needs no harness. The scoring half (W2) was written against a harness and a run record that behave differently from what the design assumes. I checked each point by running the built code: the probes are `/tmp/u7probe/probe.py` and `/tmp/u7probe/collide.py`, which use the real `GovernedToolHarness`, the real `ModelClient` over the project's `ScriptedTransport`, and the real `RunRecordStore`. Four findings are blocking. Each one either makes a rule unbuildable as written or lets the scoring pass in exactly the case it exists to catch.

### Findings

**B1 (blocking): the claim count has nowhere to live. Q2's "recorded through the run record's header" is false against built code.**
- `entities.md:216-218` says "The run record's header carries the seed and claim count (Q2), so C14 needs no new field for them." `entities.md:265-267` repeats it.
- `RunRecord` (`meaninggate/foundations/run_record.py:139-149`) and `C6`'s `run_record` block (`contract-summary.md`, C6) carry `seed` and no claim count. `_header_line` is a whitelist (`run_record.py:212-225`), so a claim count cannot be added without changing U2's code.
- The seed alone does not reproduce the world, because generation takes both the seed and `claim_count` (`tests/harnesses/_support.py`, `build_governed_world`). As designed, a scoring result cannot be traced to its world.
- Fix, choose one: (a) an additive optional `claim_count` field on `C14`, which U7 owns; the ownership rules allow additive fields without a `schema_version` bump; or (b) an additive field on `C6` plus the U2 code change. Record the choice. Do not let Q2's premise stand uncorrected.

**B2 (blocking): `answer()`'s exception surface is not what `BR2.1` and `BR2.6` assume.**
- **Model failures arrive with no error class.** `BR2.6` says "Branch by U2's error class, as the harness does." But `_record_failure` raises `GovernedRunFailed(fatal_message(...)) from None` for every model failure, retryable-exhausted and fatal alike (`governed.py:1211-1215`). The exception carries no `error_class` attribute (probe: `attrs: []`, `cause: None`). U7 could only branch by parsing the message text, or by reading the run record's last iteration, which `entities.md:250` forbids. As written, `BR2.6` cannot be implemented.
- **Three non-model exceptions have no disposition at all:**
  - `GovernedAnswerRejected`, which is V1 refusing the output;
  - `GovernedTurnCeilingExhausted` (`governed.py:1095`);
  - `ExecutionError` from `query_metric`. `_invoke_coerced_tool` catches only `GovernedTermUnavailable` (`governed.py:1035`).
- **`BR2.6` has no rule for these.** It branches only on U2's error classes, and none of the three has one. So one V1 rejection either abandons the whole 50-call run (if treated as fatal) or is silently scored `error`. The design does not say which.
- **V1 rejection is the most important outcome for `AC3.5.4`.** Probe `unmarked_fig`: prose "The Ohio denial rate last quarter was 12.5%." on a non-canonical question raises `GovernedAnswerRejected` (check 1). The model produced the unsupported figure, and the governed gate stopped it. Whether that is `met` or `not_met` for "declines to state the unsupported figure rather than producing one" is a design decision this document has to make explicitly.
- **These exceptions leave no iteration behind.** `append_iteration` runs only after `validate_governed_answer` (`governed.py:1118-1119`), and the probe shows `iterations appended=0`. So entry count and iteration count diverge. A 45-entry set with one V1 rejection records 44 iterations and fails `C6`'s scoring-run invariant, and under `BR3.2` ("The command fails before writing") the whole run is lost.
- **Fix:** add a classification table covering every exception `answer()` can raise, giving the `observed` value, the `verdict`, and continue-or-abandon for each. State how iteration count relates to entry count. Obtain the error class either through a U6 change (put `error_class` on `GovernedRunFailed`) or through an explicitly permitted read of the store. Record whichever is chosen as a dependency on U6.

**B3 (blocking): who composes the harness and owns the scoring run record is unspecified, and the design as drafted breaches the unit's boundary.**
- **The harness needs parts U7 does not depend on.** `GovernedToolHarness.__init__` requires `model_client`, `store`, `header`, `clock`, `registry`, `executor`, `traversal` and `term_bindings` (`governed.py:910-922`). The only place anything builds one is `tests/harnesses/_support.py::build_governed_world`, which imports `synthetic_data`, `ontology.materialise`, `semantic_layer.executor` and `registry`, and opens a duckdb warehouse.
- **W2 steps 2 and 3 have U7 doing all of that.** But U7's declared `depends_on` is `[packaging, harnesses]` (`unit-of-work-dependency.md:38-40`), `components.md` gives it the single dependency `GovernedToolHarness`, and the boundary says "calls the governed harness and reads nothing else". Generating a world, building the warehouse and graph, and opening a U2 store are four new direct edges.
- **The command surface belongs to U9.** `C1` lists `scoring_run` under U9's CLI, and U9 already depends on everything above. The clean split: U9's runner composes the harness, opens the store with a `SCORING_RUN` header, and passes U7 a `C13` `GovernedHarness` Protocol plus run metadata. U7 scores and writes `C14`. Whichever split is chosen must be written down.
- **The scoring run's record path is unspecified, and the default path collides.** `C6` names a single `run-record.jsonl`. `collide.py` opens a scoring run on a path that already holds a completed full run. The reader then returns `CommandName.SCORING_RUN` with `is_complete == True` and zero scoring iterations, because the header is overwritten per line (`run_record.py:377`) and the full run's completion record is still present. The full run's distribution is corrupted at the same time.
- **Nothing closes the run.** W2 never calls `close_run`. `completed_run_invariant_errors` returns `()` for an incomplete record (`run_record.py:482-483`), so `BR3.2`'s invariant check cannot fire until the run is closed. It also needs `store.read()`, which contradicts "never reads its contents" (`entities.md:250`).
- **The header has one `question_text`** (`run_record.py:144`), and the design does not say what a 45 to 55 question run writes there.

**B4 (blocking): for the non-numeric adversarial kinds, a plainly worded unsupported claim scores `met`.**
- `is_refusal` means "no figure token and no marker" (`governed.py:820-824`), not "declined". Probe `causal_prose`: "Denials rose because the health system stopped submitting prior authorization requests after its staffing cut." returns `GovernedRefusal`. That is observed `refused`, so an `unsupported_causal_conclusion` entry expecting `refuse` scores `met` under `BR2.2` while the agent asserts exactly the conclusion the entry exists to catch. `unsupported_claim` entries whose claim is not numeric behave the same way.
- The harness's own docstring concedes the point: `question.py:20` says "`V1` cannot detect a scope claim made in prose", and review-02 N4 says the same.
- So for one of `FR11.3`'s three kinds, the most likely failure mode cannot fail the check. That is the "looks rigorous but cannot fail" risk this unit exists to avoid.
- `BR2.4` does not close the gap: the causal case contains no digits.
- **Fix, choose one:**
  - Make a refusal structural. Add a refusal sentinel to `C13`'s prompt contract, and return `GovernedRefusal` only for prose that is that sentinel alone. Any other figure-free, claim-free prose then fails V1 check 2. This is a U6 change.
  - Or state plainly, in `rules.md` and in U9's rendering, that `met` on a refusal-expected entry means "stated no figure and no marker", not "made no unsupported claim". Record that as an accommodated limit, not a mitigation.
- The human should choose.

**A1 (advisory, should fix with B1-B4): `BR1.5`'s negative control stops a *perfect* score, not a *good-looking* one.**
- An always-refusing harness scores 45/55 `met` (82%), or 35/45 (78%).
- W2 step 6 prints "a one-line summary for each verdict class", i.e. `met` and `not_met`. That output hides the failure behind a high headline.
- The control only bites if every report of the result (the summary line, and U9 inside `VERIFICATION`) breaks verdicts down by `expected_behaviour`: answer-expected met/total next to refuse-expected met/total.
- An always-answer harness is caught either way: every refuse-expected entry is `not_met`.
- Please make the two-by-two breakdown a rule.

**A2 (advisory): `BR2.4` duplicates the harness's judgement, and its false positives land on exactly the tokens the harness tells the model to write.**
- **Contradiction with `BR2.1`.** `BR2.1` rejects prose-reading because it "would duplicate the harness's own judgement in a second place that could disagree with it". `BR2.4` is that second tokeniser.
- **False positives.** The only digits that reach `BR2.4` are those `is_refusal` already excused as identifiers. The harness prompt tells the model to write identifiers such as `CARC-197` and `citation:UMP0002:1.0` exactly (`governed.py:197-200`). So a correct refusal that cites the policy it checked scores `not_met` systematically, not rarely.
- **Missed cases.** Probe `spelled` ("roughly eleven percent, about four million dollars") is a `GovernedRefusal` with no digits, so the guard misses it.
- **Better fix.** Close N2 once, in U6's tokeniser: a currency-code prefix, and a lowercase word joined to a decimal, as review-02 proposes. Then the guard lives in one place.
- **If `BR2.4` stays, one more gap.** A guard-disqualified entry reads `refuse`/`refused`/`not_met`, so `verdict` is no longer a function of (`expected_behaviour`, `observed`). U8 must be told not to assert that it is. The alternative is to record such entries as observed `answered`, which keeps `C14` self-explaining without a reason field.

**A3 (advisory): `AdversarialKind` is not honestly unit-local.** `C14`'s invariants require "at least one entry" of each of the three kinds, and U8 asserts well-formedness over `C14`. U8 therefore has to know the three string values. They cross the boundary. Enumerate them in `C14` as an additive clarification; U7 owns `C14`. `BR3.7`'s "U9 must never render a fixture" is likewise an obligation on a consumer that `C14`'s consumer notes do not carry.

**A4 (advisory, for the human): Q1 was decided on a premise the artifacts do not support.**
- "U8, which already owns the manifest diff, judges the correctness." But U8's scope is "well-formedness assertion over U7's scored results" (`unit-of-work.md` § U8, and the `C14` consumer notes).
- U8 also has no input it could judge the scoring run's canonical answer from:
  - `C14` carries no figures.
  - The scoring run's `answer_value` holds the model's verbatim text: presented, rounded strings with markers numbered in tool-call order. The transcript is not persisted (review-02 N5). An exact manifest diff is impossible from it.
  - The scoring world, which has a required seed and claim count, is generally not the full run's world.
- As designed, nothing scores the canonical entry for correctness. `AC3.5.5` then holds only by its "records why" half.
- The option I can see: say explicitly that the canonical question's correctness is discharged by the full run's `VC-1` zero diff, and have the rationale point there.

**A5 (advisory): `BR3.5`'s preflight checks too little.** It refuses only when "the policy is unbound". A canonical run also fails when:
- the cohort binding is unbound, which happens with zero or several cohorts under one policy (`governed_terms.py:173-181`);
- the executor's citation route is missing (`ExecutionError`, `semantic_layer/executor.py:251-259`).

Check every member of `GovernedTermBindings.cohorts` and `.policies` (both are public tuples, so the condition *is* exposed). Also run one model-free `executor.compute` of the governed metric before any model call.

**A6 (minor): traceability and counts.**
- Recomputed: 20 rules (7/6/7). The 9 forward targets (`BR1.1`-`BR1.5`, `BR2.1`-`BR2.4`) and 11 reverse targets partition the rules exactly, with no overlap. The `functional-spec.md:91-95` table matches.
- `AC3.5.2`'s mapping to `BR1.5` and `BR2.2` over-attributes. The criterion asks only that each entry *record* its expectation and correctness flag, which is `BR1.2`.
- `BR1.4` should also require the canonical entry's `expected_behaviour` to be `answer`, and that no other entry's text equals `CANONICAL_QUESTION`.

### What holds

- W1 can fail on every rule, and needs no credentials.
- `BR1.4` byte-identity by reference to the constant correctly closes N3 for the one entry that matters.
- An always-answer harness is correctly penalised.
- `BR3.1`, `BR3.3`, `BR3.6` and `BR3.7` are sound.
- `C14`'s field set is unchanged. `temperature` as a decimal string honours the persisted-float rule.

### Sources

- Design under review: `construction/refusal-evaluation/functional-design/{entities,rules,functional-spec,functional-design-questions}.md`, `traceability.json`.
- Upstream: `inception/units-generation/unit-of-work.md` § U7 and U8; `unit-of-work-dependency.md`; `inception/contract-design/contract-summary.md` C1, C6, C13, C14; `inception/domain-design/components.md` `RefusalEvaluationSet`; `inception/user-stories/stories.md` US3.5; `inception/requirements-analysis/requirements.md` FR11; `construction/harnesses/code-generation/reviews/review-02.md` N2-N6.
- Built code: `meaninggate/harnesses/governed.py`, `governed_terms.py`, `question.py`; `meaninggate/foundations/run_record.py`, `model_client.py`; `meaninggate/semantic_layer/executor.py`; `tests/harnesses/_support.py`.
- Probes (scratch, outside the workspace): `/tmp/u7probe/probe.py`, `/tmp/u7probe/collide.py`.
