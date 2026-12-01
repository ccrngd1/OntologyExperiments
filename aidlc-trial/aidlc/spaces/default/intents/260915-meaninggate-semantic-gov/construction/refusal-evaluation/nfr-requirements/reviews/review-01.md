**Verdict:** NOT-READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Iteration:** 1

### Summary

The stage is mostly sound. The sub-requirement count is exact: 24 over `NFR1`-`NFR15`. The three `N/A` justifications are real, `NFR6` is narrowed honestly and says so, and `D1`-`D5` are grounded. I checked PyYAML and it is really absent: it is not in `requirements.txt` and not in `.venv/lib/python3.12/site-packages`. `C1` really does list `scoring_run` under U9's command-line surface. U6 really has 63 checks: 62 test functions in `unit-test-instructions.md` (checks 2-63) plus check 1's script.

Four defects sit in this stage's own designated artifact, and NFR design would build on them, so they should be fixed first (N1-N4 below):

- `NFR8.5` names the wrong set of U6 checks. I measured that `BR3.10(4)` breaks check 56, which the requirement does not name.
- `NFR4.1` and `NFR4.2` are written so they can only pass. Both sides of each check come from the same header.
- `NFR4.3`, and the header half of `NFR1.1`, are assertions this unit cannot make. U9 opens the run before U7 is called.
- `NFR1.2` says this unit writes nothing but the results file. That is false, because `BR3.2` has U7 close the run through U2's store.

Of the five in-place functional-design repairs:

- `R1` is verified. I reproduced the defect and the guard closes it.
- `R4` is mostly verified.
- `R2`, `R3` and `R5` are partly verified. Each leaves a residue that code generation will implement literally.

Probes are scratch files outside the workspace, under `/tmp/u7nfr1/`:

- `rerun_guard.py` is the mixed-record reproduction, with and without refusal-on-existence.
- `repo/` is a copy of `meaninggate/` and `tests/`, with `governed.py` patched in two steps. The first step simulates `BR3.10(4)` only; the second adds `BR3.10(1)`'s token.
- `governed.orig.py` is the unpatched original, kept for restoring the copy.

### Findings

**N1 (must fix): `NFR8.5` (`security-requirements.md:87`) names checks 44-46, 48 and 52 as the only U6 checks that change. `BR3.10(4)` also breaks check 56.**
- Check 56 is `test_three_governed_runs_give_one_digest`. Its control asserts that a turn-ceiling-exhausted run appends nothing: `assert harness_store_iterations(...) == ()` at `tests/harnesses/test_determinism.py:146-148`.
- Obligation (4) (`rules.md:383-385`) makes the harness append an error iteration before raising `GovernedTurnCeilingExhausted`.
- Probe: I simulated (4) in `/tmp/u7nfr1/repo` by appending an error iteration with the real `final.provider_request_identifier` before the ceiling raise and before re-raising `GovernedAnswerRejected`. Check 56 then fails with "Left contains one more item: RunIteration(... error_class=None ...)". The other 15 checks in `test_validation.py` and `test_governed_surface.py` stay green.
- Code comments that (4) falsifies:
  - the ceiling message, "it failed and was not recorded" (`governed.py:1097`);
  - the class docstring "Never recorded as an answer" (`governed.py:292-297`). This one stays true, but it now needs "recorded as an error".
- Fix: add check 56 to `NFR8.5`, and to `BR3.10`'s list of updated checks. Its control should change to assert one `error` iteration and no `answered` one. That keeps review B3's intent, which was no shared digest of empty answers.
- Also say that (4) is not limited to the evaluation path. A V1 rejection on the canonical question in `full_run` will now leave an error iteration before the crash.

**N2 (must fix): `NFR4.1` and `NFR4.2` (`security-requirements.md:55-56`) check values against their own source.**
- `NFR4.2` says `seed` is "copied from the header U9 built, and the writer refuses when `C14.seed` differs from the header's seed". If `C14.seed` is copied from the header, it cannot differ from the header, so the refusal can never fire.
- `BR3.5` (`rules.md:292-294`) says something different: the entry point takes `seed` as a required parameter. That gives two independent routes, the parameter and `header.seed`, and the check is only meaningful between those two. Say that the parameter is compared with `header.seed` and that the parameter is what gets written. This is the project rule that the two sides of a check must come by independent routes.
- `NFR4.1` has the same problem. U7 takes `run_record_identifier` from the header it was handed, so a "mismatched identifier" control exercises a guard that no real path can reach.
- The mismatch that can really happen is U9 giving the harness one header and U7 another. The harness stamps its own `self._header.run_record_identifier` on every iteration (`governed.py:1121`, `1196`).
- There is an independent route: every `GovernedAnswer` and `GovernedRefusal` U7 receives carries `iteration_identifier = f"{run_record_identifier}:governed:NN"` (`governed.py:1069`, `1104`). Assert that every returned `iteration_identifier` starts with the header's `run_record_identifier`. A control can then build the harness and U7 from different headers and show the refusal.

**N3 (must fix): `NFR4.3` (`security-requirements.md:57`), and the header half of `NFR1.1` (`:33`), are U9's to assert. Neither is recorded as owed.**
- `W2` step 1 puts the existence check in U9's preflight (`functional-spec.md:34-35`), and step 2 has U9 open the run. By the time U7 is called, the record file always exists, so U7 cannot perform the check `NFR4.3` describes.
- `NFR1.1`'s digest lives in the header's `question_text`, and U9 builds the header (`BR3.2`, `rules.md:253-255`). `NFR1.1`'s verification tests only that the digest is stable. It never checks that the digest reaches the header.
- `NFR8.4` already shows the right pattern (`:86`, `:149-150`).
- Put all U9-owed halves in one place:
  - `NFR1.1`'s header;
  - `NFR4.3`;
  - `NFR8.4`'s refusal to render a fixture;
  - `Q6`'s conditional `VC-1` display;
  - `Q8`'s stated limit;
  - `BR2.7`'s per-expectation split in `VERIFICATION`;
  - enabling progress for the scoring command (`NFR15.1`).
- None of these is in `C14`'s consumer notes (`contract-summary.md`, § C14, `consumers.U9`). That is what review-02 asked for in A1 and A3.

**N4 (must fix): `NFR1.2` (`security-requirements.md:34`) says the unit "writes nothing but the results file". So does the preamble (`:3`, "writes one file"). `BR3.2` has this unit close the run with a completion record, which is a write to the scoring record file through U2's store.**
- The listed AST scan looks for `open(..., "w")`. It would not flag `store.close_run`, so the test passes while the claim is false.
- Fix: restate as "writes the results file, and the completion record through U2's store, and nothing else". Also assert that the one `close_run` call uses the store instance U9 handed in.

**A1 (advisory): the other verification columns.**
- `NFR6.1`: "distinct provider identifiers" over a scripted transport only checks the script. The part that can actually fail is "one call per question".
- `NFR8.3`: patching `boto3.client` does not test "reads no clock". Also patch `time` and `datetime.now`, and prove the test is not vacuous by showing a planted import-time clock read fails it.
- `NFR12.3`: "no prose-dependent branch" cannot be decided as written. "`.prose` is never read in this unit" can be decided.
- `NFR9.1`: "neither path exists in the repository tree" goes red on the operator's own checkout after any real scoring run. Neither file is in `.gitignore`, and neither file's directory is stated anywhere. Assert that the files are not tracked (`git ls-files`), and name the output directory.
- `NFR1.1`: say that the constant is a committed literal. A constant computed at import would make the fresh-interpreter comparison compare the function with itself.
- `NFR4.3`'s companion test asserts that U2's reader accepts the mixed record. That pins a known U2 defect as a passing test, and the test turns red when U2 is fixed. Label it as an expected-to-change characterisation.

**A2 (advisory): `NFR12.2` is scoped to the results file. The scoring record next to it holds the refusal prose.**
- On the refusal path the harness writes `answer_value=final.text` (`governed.py:1101-1127`). That prose is synthetic, so `DC-1` is not at risk.
- But "no model prose" is true of `C14` only, and the sentence should say so.

**A3 (advisory, for the human): the non-canonical governed prompt still carries the canonical answer-format line.**
- `_render_prompt` always adds `ANSWER_FORMAT_INSTRUCTION` (`governed.py:1173-1181`), which says "State the rate you found, what it is costing, and end with one sentence beginning 'Root cause:'" (`question.py:39-42`).
- `BR3.10(1)` adds "begin a refusal with `CANNOT ANSWER:`" to that same prompt for evaluation questions. Every refuse-expected entry is then asked for a rate and a root cause as well as the token, which biases the measurement toward `not_met`.
- This is not in this stage's remit to fix, and it may be accepted. But nothing records it.

**A4 (advisory): the progress line.**
- The harness prints `[governed] run {ordinal}/{self._run_count} recorded` (`governed.py:1141`), with `run_count` defaulting to 3. A scoring harness built with progress on and the default count would print "run 45/3".
- `NFR15.1` should say which component prints the per-question line. It should also say that U9 constructs the harness with `run_count` equal to the set size, or leaves the harness's progress off.

**A5 (minor): `tech-stack-decisions.md`.**
- `D2` (`:26`) says "a dozen fields". `C14` has 7 top-level fields and 8 per-entry fields, 15 in total.
- `D5` (`:41`) cites `C1` correctly. It does not mention that `C14` still says `produced_by: U7's opt-in scoring command only`, or that `C13`'s docstring says "U7's separate opt-in, marker-gated scoring command". `D5` should say it reads that wording as meaning U7's entry point.

### Job 2: the five unreviewed functional-design repairs

| Repair | Status | Basis |
|---|---|---|
| R1 (`BR3.9`) | Verified | Reproduced and closed. Residuals below. |
| R2 (`BR3.10` (1)-(2)) | Partly | (1) holds. (2) departs from N2's form and adds a false positive. |
| R3 (`BR3.8`, `BR3.10(4)`) | Partly | Buildable against U2's store, but breaks check 56 and leaves `error_class` unstated. |
| R4 (`BR2.4`) | Mostly | The mapping is exhaustive. `BR2.1`'s statement still contradicts it. |
| R5 (`BR3.2`) | Partly | U9 now owns the header. `BR3.2` still contradicts itself, and the seed check can only pass. |

**R1: verified.**
- `/tmp/u7nfr1/rerun_guard.py`, without the guard: run A is abandoned after 5 iterations, then run B completes 45 on the same path. The reader reports:
  - header `run-B`, 50 iterations, 5 of them from `run-A`;
  - `is_complete` True;
  - `completion.iteration_count` 45 against 50 actual;
  - `completed_run_invariant_errors` `()`.
- With refusal-on-existence, the re-run is refused before the header is written.
- Residuals for the human:
  - (a) Who does the check. It is U9's preflight, not U7 (see N3).
  - (b) The remedy is not stated. An operator told only "the file exists" will delete it, which destroys the abandoned run's recorded error iterations. That goes against the practice that failed calls are recorded and never dropped. Review-02 also offered "move the previous file aside", which keeps them. The refusal message should name the remedy. Opening with exclusive create (`"x"`) would also remove the check-then-open gap at no cost.
  - (c) A stale results file. `BR2.6` writes no results file on abandonment, but does not remove an existing one. After a successful run, a move-aside, and an abandoned re-run, the old `C14` stays in place pointing at a record that is no longer on the path. U8 checks only that `C14` is well-formed. Either extend the refusal to the results file, or have U8 match `C14.run_record_identifier` against the scoring record's header.
  - (d) A second U2 gap next to review-02's: the reader never compares `completion.iteration_count` with the number of iterations (`run_record.py:474-508`). That alone would have caught the mixed record.

**R2: partly verified.**
- **(1) holds.**
  - The token goes only in the governed prompt, only for non-canonical questions, never in the shared line (`rules.md:369-373`).
  - The match is exact, case-sensitive, after stripping leading whitespace, with no markup (`:372-373`).
  - Checks 44-46 are named, each with a token-less control. I reproduced the need: with `is_refusal` patched to require the token, 44, 45 and 46 fail with "V1 check 2 failed: the answer states no claim", and 12 others pass.
  - Two things the rule leaves implicit:
    - Check 45's legal-argument control also sends token-less prose ("Done.", `test_governed_surface.py:343-346`) on a non-canonical question. It needs the token too, or it must expect the rejection.
    - The refusal clause cannot be a third member of `GOVERNED_CONSTRAINT_CLAUSES`, because check 46 asserts that the tuple has length 2 and `GOVERNED_CONSTRAINTS` is joined unconditionally.
- **(2) keeps the four identifiers as non-figures, but it is not review-02 N2's narrow form, which R2 asked to be adopted verbatim.** Measured against the current tokeniser:
  - `denials:11.2`, N2's own example, is still not a figure under the unit-gated rule, because no unit follows it.
  - `rate-11.2%`, the rule's example (`rules.md:378`), is already a figure today (`['11.2%']`). The example does not show a gap.
  - The unit word "points", with no lowercase-prefix restriction, turns `CO-197 points to missing authorization` into a figure. `CO-197` is the X12 group-code-plus-CARC form, and the harness prompt tells the model to write codes joined to their prefix (`governed.py:196-199`). A correct answer, or a token-prefixed refusal, that uses that phrase then fails V1 check 1.
  - "A currency code" can only be decided against a closed list. `UMP` is three uppercase letters, so a generic three-uppercase-letters rule makes `UMP0002` a currency amount and breaks check 48's `IDENTIFIERS_ONLY` control.
  - "Followed by a unit" does not say glued or after whitespace, or whole word only (`M` versus `Medical`).
- Checks 48 and 52 are the right places for the glued fixtures: 48 is check 1, unmarked, and 52 is check 5, token widening.
- Add `CO-197 points to` to 48's identifier control, add `denials:11.2` or record it as a residual, and name the currency list.

**R3: partly verified. The repair can be built.**
- `GovernedAnswerRejected` is raised inside `_run_governed` (`governed.py:1118`), and so is the ceiling raise (`:1094-1098`). Tool-path `ExecutionError` and `TraversalError` escape from inside the round-trip loop. `final.provider_request_identifier` is in hand at all three points.
- My simulation appended with the real identifier and hit no `DuplicateProviderRequestIdentifier`.
- Remaining gaps:
  - Check 56 breaks (N1).
  - `error_class` is still unstated. `ModelErrorClass` has no gate, ceiling or tool value, and `OTHER` is fatal (`run_record.py:101-107`). The only honest value is `None` on an `error` row, and `BR3.8` or `BR3.10(4)` should say so.
  - `answer_value` must be `None`, because review F7 keeps rejected prose off the record. That is also unstated.
  - U7 and the harness should share one store instance for `close_run`.

**R4: mostly verified.**
- `BR2.4` (`rules.md:162-167`) lists `TraversalError` and sends every unlisted exception, including store errors and the unwrapped re-raise at `governed.py:1188-1190`, to abandonment. S1 has the matching row (`functional-spec.md:67`).
- Reachable unlisted exceptions such as `PresentationError`, `MalformedResult` and `AssertionError` correctly abandon.
- Gap: `BR2.1`'s statement (`rules.md:103-105`) still says "any exception means error". Review-02 named exactly that contradiction, and the statement was not changed.

**R5: partly verified.**
- `BR3.2`'s logic (`rules.md:253-258`) and `W2` step 2 now have U9 build the header and open the run, with U7 copying model, temperature and seed.
- Remaining gaps:
  - `BR3.2`'s own `violation_behaviour` (`rules.md:261-262`) still says "This unit opens and closes the run through U2's store", which contradicts its logic.
  - The seed assertion as worded can only pass (N2).
  - `expected_model_call_count` for a scoring header is still unset. It is a required `int` in C6. State that it equals the set size.

**Human decisions Q6-Q8.**
- **Q6: partly.** `BR2.3` (`rules.md:144-147`) and `W2` step 6 apply the condition. Three places do not:
  - `entities.md:161-162` and `:184-186` still say U9 renders the full run's `VC-1` verdict beside the canonical entry, with no condition.
  - `BR1.4` (`rules.md:58-59`) has the canonical entry's persisted `rationale` state that correctness "is verified by U8's VC-1 manifest diff on the full run". That goes into every `C14` file, including files from worlds where it is not true.
  - Make the rationale conditional, or have it name the seed and claim count it holds for.
- **Q7: faithful.** `BR2.8`, `BR2.7` and `NFR14.1` count gate catches as `not_met` and separately. As review-02 R8 noted, the separate count exists only in the command's summary. `C14` has no reason field, so U9 cannot reproduce it.
- **Q8: faithful in `BR2.1`** (`rules.md:116-118`). "Rendered by U9" has no home in `C14`'s consumer notes (N3).

### Recount

- `security-requirements.md` has 24 sub-requirements:
  - `NFR1` 2, `NFR2` 1, `NFR4` 5, `NFR6` 2, `NFR8` 5;
  - one each for `NFR9` to `NFR11`, `NFR12` 3, one each for `NFR13` to `NFR15`;
  - three `N/A`: `NFR3`, `NFR5`, `NFR7`.
- `traceability.json` covers all 15 upstream IDs, and its targets match.
- `rules.md` has 25 rules: `BR1` 7, `BR2` 8, `BR3` 10.
- U6 has 63 checks.

### Sources

- Under review: `construction/refusal-evaluation/nfr-requirements/{security-requirements.md,tech-stack-decisions.md,traceability.json}`.
- Held against:
  - `construction/refusal-evaluation/functional-design/{rules.md,functional-spec.md,entities.md,functional-design-questions.md,reviews/review-02.md}`;
  - `inception/requirements-analysis/requirements.md` (`NFR1`-`NFR15`);
  - `inception/contract-design/contract-summary.md` (`C1`, `C6`, `C13`, `C14`);
  - `construction/harnesses/code-generation/{unit-test-instructions.md,reviews/review-02.md}` (check table, N2);
  - `aidlc/spaces/default/memory/{team,project}.md`.
- Built code: `meaninggate/harnesses/{governed.py,question.py}`, `meaninggate/foundations/run_record.py`, `tests/harnesses/{test_governed_surface.py,test_validation.py,test_determinism.py}`, `requirements.txt`, `.gitignore`, `.venv/lib/python3.12/site-packages`.
- Probes (scratch, outside the workspace): `/tmp/u7nfr1/rerun_guard.py`; `/tmp/u7nfr1/repo/` with `BR3.10(4)` simulated (check 56 fails; 15 others pass), then `BR3.10(1)` added (checks 44-46 fail; 12 others pass); a tokeniser probe over the glued forms.
