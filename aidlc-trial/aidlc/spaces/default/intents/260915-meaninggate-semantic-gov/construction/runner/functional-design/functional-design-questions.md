# Functional Design Questions — unit `runner`

Most of this unit is already fixed. The refined mockups fix the rendering. `C1` fixes the command-line
surface and the exit register, and `C15` (amended 2026-09-28) fixes what the verifier hands over. The
earlier units' owed tables, review findings and contract amendments fix thirty-five obligations, each
honoured by a rule in `rules.md`. The built code of U1–U8 at `1b68411` fixes every call U9 makes.

Eleven points were open. I found each one by executing or reading the built code, not by reading
prose. The human answered all eleven on 2026-09-28, and added `Q12`. Every rule that depends on one of
them cites its decision as "Decided Q<n> (2026-09-28)" in `rules.md`.

**Measured at this stage, under `/tmp/u9fd/`, Python 3.12.13, cache-free:**

- The default 20,000-claim world at seed 7 took 0.9 s to generate. Loading the warehouse took 83.8 s,
  84.6 s and 85.2 s in three runs. Materialising the graph took 2.4 s and computing the six definitions
  0.7 s. `verify_model_free` end to end took 12.1 s: 5 `PASS`, 6 `SKIPPED`, `failed_count` 0, thesis
  `not_evaluated`. The model-free path took 100.0 s in total.
- U4's gate on the default world took 142.8 s and was `Conformant`.
- A batched, parameter-bound load, 1,000 rows per statement, took 53.4 s.
- Seeds 1, 3 and 7 bind the governed cohort and policy. Seeds 2, 5, 11 and 42 do not. The result is the
  same at 300 and at 20,000 claims.
- DuckDB refuses a confined read-only connection while a writable one is open on the same file in the
  same process, and it refuses the reverse too.

---

## Q1 — What is the default seed for the full run, the model-free run and the six-rate command?

**Why the record cannot settle this.** Harnesses review finding `F2` left this "awaiting the human".
The mockup's seed 42 binds no governed policy, so a canonical governed run on it fails by design.

- **A. Seed 7 (recommended).** It binds cohort `NC0002` and policy `UMP0002` at every measured size.
  U8's tests already use it as `GOVERNED_SEED`, and its default world was measured above. `--seed`
  overrides it. A seed that binds no governed term is refused before any model call.
- B. Seed 3. It binds too, and U6's live check `L1` uses it.
- C. No default. `--seed` is required, as it is for the scoring command. The one-command path then
  needs an argument.
- X. Other (please specify)

[Answer]: A. Default seed 7.

---

## Q2 — Which commands exist, and which one is "the model-free command"?

**Why the record cannot settle this.** `C1` says `model_free` is "the six-rate divergence only". But
`[Q5]`, `mockups.md` § 8.5, U8's built `verify_model_free` and U8's NFR decision `Q1` all presuppose a
model-free run that verifies. `AC1.2.1` also requires a dedicated six-rate command that runs nothing
else. Packaging corrections register item 2 carried this to U9.

- **A. Four commands (recommended).** These are:
  - `python -m meaninggate`, the full run;
  - `python -m meaninggate --model-free`, all seven sections verified without a model;
  - `python -m meaninggate.six_definitions`, section 7 and the trailer only;
  - `python -m meaninggate --score-refusal-evaluation --seed N --claim-count N`, the opt-in scoring run.

  The README's first run instruction, and the no-credentials error block, name the model-free run,
  because it is the path that shows the thesis *proven* (`FR10.2`). `C1` is amended by its owner.
- B. `C1` as written, with three commands and `model_free` meaning the six-rate command only.
  `verify_model_free` is then reachable from tests alone, and U8's owed end-to-end test has no command
  to test.
- X. Other (please specify)

[Answer]: A. Four commands; amend `C1`.

---

## Q3 — `AC1.2.4` bounds the dedicated six-rate command at 60 s, and it measures about 89 s

**Why the record cannot settle this.** On the default world the warehouse load alone is about 84 s. The
command needs the warehouse, because `FR4.1` requires the six rates to come through the semantic
layer. `AC1.2.3` wants the same world as the full run.

- **A. Amend `AC1.2.4`'s time bound to the measured figure (recommended).** The amendment is owed to
  User Stories: it would read "within 120 seconds on the documented environment". Its no-model and
  24-line parts are unchanged, and the command keeps the default world.
- B. U3 switches to the batched, parameter-bound load (measured 53.4 s, about 58 s for the whole
  command). That leaves 2 s of headroom on the measuring machine, and U8's fixed-text loader role has to
  be checked against the new statement text.
- C. Run the command on a 4,000-claim world, which takes about 17 s. Its rates then differ from the full
  run's (`AC1.2.3`), and its printed band is uncalibrated at that size.
- X. Other (please specify)

[Answer]: B. U3 switches to the batched, parameter-bound load; `AC1.2.4` is not amended.

---

## Q4 — Does a run pass its own world through the validation gate first?

**Why the record cannot settle this.** `FR5` calls the gate "a build gate", and the mockup renders
stage 3 as "Validating ontology ... 0 violations". But no criterion says which world is gated. U8's
rows gate four small fixture worlds only, and gating the default world costs 142.8 s.

- **A. Yes, in the full run and the model-free run (recommended).** Stage 3 gates the run's own world.
  A non-conformant outcome or a validation error is fatal before any model call. The dedicated six-rate
  command skips it, because it "runs nothing else". The model-free run then takes about 245 s.
- B. No. The progress block drops to five stages, and the gate's behaviour is evidenced only by U8's
  four fixture rows.
- X. Other (please specify)

[Answer]: A. The full and model-free runs gate their own world.

---

## Q5 — U2's built renderers do not match the fixed mockups

**Why the record cannot settle this.** Several U2 functions render a different layout from the one the
mockups fix:

- `render_comparison_table` has no ruled grid, puts `GOVERNED` first, and truncates cell text.
- `render_histogram` scales its bar to the width and has no `|` or errors row.
- `render_summary_statistics` has no spread and no "N of M".
- `resolve_terminal_capability` ignores `TERM=dumb` for progress and has no progress override.

`BR3.8` gives U2 the primitives and U9 the section meaning, but not this case.

- **A. Amend U2's renderers and terminal resolution in place (recommended).** The fixed layouts become
  U2's one implementation, with U2's tests updated in the same change. A recorded cross-unit change,
  like U6's and U8's precedents, it also adds `--progress auto|inline|append` to `C1`.
- B. U9's composer builds the fixed layouts from U2's primitives: `render_token`, `render_untrusted`,
  `wrap`, `assert_ascii`, `render_undefined`. U2's divergent renderers are left in place, unused.
- X. Other (please specify)

[Answer]: A. Amend U2's renderers in place, and add `--progress` to `C1`.

---

## Q6 — How does per-iteration progress reach stdout?

**Why the record cannot settle this.** `NFR15` requires progress per ungoverned iteration. The mockups
put all progress on stdout, in one stream. But each harness's `run()` is one call covering many model
calls, and its own progress line writes to **stderr**. So does U7's `score_evaluation_set`.

- **A. An optional progress callback on both harnesses and on U7's scoring function (recommended).**
  Each receives an event per iteration start and end, and U9's reporter renders the event on stdout.
  Their own stderr lines stay off. The change is additive, and every existing call is unchanged.
- B. Turn their stderr lines on. U9 prints stage boundaries only. A pasted stdout transcript then has
  no per-iteration record.
- X. Other (please specify)

[Answer]: A. An optional progress callback on both harnesses and on U7's scoring.

---

## Q7 — `C15` does not carry four things the mockups render for the ungoverned side

**Why the record cannot settle this.** The comparison table's ungoverned dollar range, root cause and
accountable party, and the error-class breakdown under the histogram, have no field in `C15`. U9
computing them from `C6` or `C16` is forbidden.

- **A. U8 amends `C15` additively (recommended).** The additions are a dollar-figure range and the count
  of runs stating one, and a per-class error count. The root-cause and accountable-party cells read "one
  statement per run, not summarised - see UNGOVERNED", which needs no field.
- B. Render only what `C15` carries. The dollar cell and the error breakdown point to the run record
  instead of summarising it.
- X. Other (please specify)

[Answer]: A. U8 amends `C15` additively.

---

## Q8 — What does the evaluation subsection inside `VERIFICATION` show when a scored set is present?

**Why the record cannot settle this.** Story map `A2` leaves the layout to this stage. `C14` has no
reason field, so the split summary with gate catches exists only in the scoring command's own output.
U8's `C14` reader is also not exported.

- **A. U8 exports its reader and adds per-expectation met / not-met counts to its row (recommended).**
  U9 adds the canonical entry's correctness line (`Q6` of refusal-evaluation) and the refusal-token
  limit (`Q8` there). Gate catches are shown only by the scoring command, and the subsection says so.
- B. U8's row as it is, plus U9's two lines. Per-expectation counts appear only in the scoring
  command's output.
- X. Other (please specify)

[Answer]: A. U8 exports its reader and the per-expectation counts.

---

## Q9 — The exit status of a model-free run, and of a run that stops part-way

**Why the record cannot settle this.** `mockups.md` § 12 gives a model-free run `0` and flags that for
ratification, and nobody ratified it. A fatal error after start-up — a `V1` rejection, access denied on
the first call, or a gate error under `Q4` — is neither "a check FAIL" nor "could not start" in `C1`.

- **A. A model-free run with no `FAIL` exits `0`, and any fatal error exits `1` (recommended).** A
  model-free thesis is `not_evaluated`, never `not_demonstrated`. A fatal error mid-run gets its own
  trailer: "the demo could not complete".
- B. A model-free run exits `2`. A script is then told the thesis failed when it was never tested.
- X. Other (please specify)

[Answer]: A. Model-free with no `FAIL` exits `0`; a fatal error exits `1`.

---

## Q10 — Where does the owed 20,000-claim model-free test run?

**Why the record cannot settle this.** U8's NFR decision `Q1` put it in U9's default tests. Measured, it
costs about 100 s, or about 245 s under `Q4` A. U6's check 61 reruns the whole default selection in a
child, which doubles that. The README's "about 11 minutes" predates it.

- **A. One module-scoped default-world fixture shared by all of U9's default-world assertions
  (recommended).** It is deselected from check 61's child by node ID, which is a recorded edit to U6's
  test. The test runs its command under its own socket and model-client guard (`AC1.1.5`), so the child
  would add no proof. The README states the measured total.
- B. Keep it inside check 61's child as well. That adds roughly 490 s per default pass under `Q4` A.
- C. Put it behind an opt-in marker. This contradicts U8's `Q1`.
- X. Other (please specify)

[Answer]: A. One shared module fixture, deselected from check 61's child.

---

## Q11 — Where does the model identifier come from?

**Why the record cannot settle this.** No artifact chooses a model. U2 gives U9 the configuration
surface. U6's live checks require `MEANINGGATE_MODEL_IDENTIFIER`, with the region defaulting to
`us-east-1` and the temperature to `0.7`.

- **A. The same environment variables, with the model identifier required (recommended).** An unset
  identifier is part of "no model access configured", so the run fails at start-up and the error block
  names the variable. A hard-coded model would fix a cost and access choice nobody made.
- B. Ship a default model identifier, which the human names here. The variable then only overrides it.
- X. Other (please specify)

[Answer]: A. The environment variables, with the model identifier required.

---

## Follow-up raised at the question gate

## Q12 — Are the cross-unit changes in `rules.md` `BR16.2` approved, and in what order are they made?

**Why the record cannot settle this.** Each change edits another unit's reviewed code. The earlier
precedents (U6, U7, U8) each had the human approve such a change before it was made.

- A. Approve all of them. They are made first at U9's code generation, one at a time, each with its own
  failing test first, and the other units' suites must be green after each. The list is:
  - U8: the exports, and the `C15` fields;
  - U6: the credential-check export, the progress callback, and check 61 deselecting U9's default-world
    module;
  - U7: the progress callback;
  - U2: the renderers and the terminal resolution;
  - U3: the batched load.
- B. Approve some, and list which.
- X. Other (please specify)

[Answer]: A. Approve all, made first, one at a time, each with its failing test and green suites after.

## Sources

- `<record>/inception/units-generation/unit-of-work.md` § U9; `unit-of-work-story-map.md`
  (U9's primaries `US2.1`, `US3.4`, `US4.1`, its spans, and its intra-unit order).
- `<record>/inception/user-stories/stories.md` — `AC1.1.*`, `AC1.2.1`–`AC1.2.4`, `AC2.1.*`, `AC2.2.*`,
  `AC3.4.*`, `AC3.6.*`, `AC4.1.*`, `AC4.2.*`, `AC4.3.1`.
- `<record>/inception/requirements-analysis/requirements.md` — `FR4.1`, `FR5`, `FR9.*`, `FR10.2`,
  `NFR15`, `LC-2`.
- `<record>/inception/refined-mockups/mockups.md` § 3–§ 12, `interaction-spec.md` § OutputContext,
  § ComparisonTable, § Histogram, § SummaryStatisticsLine, § ProgressReporter.
- `<record>/inception/contract-design/contract-summary.md` — `C1`, `C6`, `C14`, `C15` (amended
  2026-09-28), `C16`.
- `<record>/construction/harnesses/code-generation/reviews/review-01.md` `F2`, `code-summary.md`.
- `<record>/construction/refusal-evaluation/functional-design/functional-design-questions.md` `Q6`, `Q8`.
- `<record>/construction/verification/nfr-requirements/nfr-requirements-questions.md` `Q1`;
  `security-design.md` `SD14`; `code-generation/code-summary.md`.
- `<record>/construction/packaging/nfr-requirements/corrections-register.md` items 2, 3 and 6.
- **Built source read:** `meaninggate/foundations/output_vocabulary.py`, `run_record.py`,
  `model_client.py`; `meaninggate/harnesses/governed.py`, `ungoverned.py`, `governed_terms.py`,
  `presentation.py`, `question.py`, `__init__.py`; `meaninggate/synthetic_data/warehouse.py`;
  `meaninggate/verification/verifier.py`, `request.py`, `reference_shape.py`, `evaluation_results.py`,
  `catalogue.py`, `distribution.py`; `meaninggate/refusal_evaluation/scoring.py`; `tests/harnesses/test_live.py`,
  `test_determinism.py`; `pyproject.toml`; `README.md`; `.gitignore`.
- **Executed under `/tmp/u9fd/`:** the default-world model-free path at seed 7, three times; the gate on
  the default world; a batched load; a seven-seed binding survey at two sizes; the dual-connection probe.

## Assumptions & Open Questions

- All twelve questions are answered (2026-09-28). Each took option A except `Q3`, which took option B.
  The rules that depend on them cite their decision as "Decided Q<n> (2026-09-28)".
- **`Q3` option B leaves a thin margin.** The dedicated command's measured parts sum to about 58 s
  against `AC1.2.4`'s 60 s, on one machine. A slower machine may miss the bound. That is recorded as a
  risk in `rules.md` `BR9.7`, not claimed away.
- **Measured on one machine.** Every duration above comes from one Linux host. The README states them
  as that machine's figures, not as bounds.
- **Not asked, because a binding rule settles them.** U9 prints no statistic it computes. It holds no
  SQL. It keeps no replay cache (harnesses `Q1`). It never presents one ungoverned run as the result.
  Those rules fix the shape of `Q7` and `Q8` without being open themselves.
