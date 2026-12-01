# Code Summary — unit `refusal-evaluation`

This unit adds five source modules under `meaninggate/refusal_evaluation/` (1,510 lines) and seven
test files under `tests/refusal_evaluation/` (2,045 lines), plus a committed `C14` fixture and the
node-ID list. **35 default-path test functions implement checks `E1`–`E34` and `E41`, one each.**
Parametrisation makes that 51 collected tests. `EL1` is the one opt-in `live_model` check.

**The five `BR3.10` changes to U6 were made first**, one at a time. Each one's new control was seen
failing before its change, and `tests/harnesses` was green after it. They add five test functions to
U6's files, and update checks 44–46, 48, 52 and 56.

**Repository-wide after the unit: 423 passed, 3 deselected.** That is against a baseline of
367 passed, 2 deselected. The deselected tests are the three `live_model` checks: `L1`, `L2` and
`EL1`. `ruff check` and `ruff format --check` are clean on the whole repository, and `mypy` is clean
on 44 source files.

## What was built

| File | Lines | Role |
|---|---|---|
| `__init__.py` | 63 | PEP 562 lazy surface with a literal `__all__`. Importing the package loads no submodule. `E27` drift-guards `__all__` against `_EXPORTS` |
| `evaluation_set.py` | 272 | `AdversarialKind`, `ExpectedBehaviour`, `EvaluationQuestion`, `EvaluationSetInvalid`, the canonical digest, `evaluation_set_identifier()`, and `validate_evaluation_set()` (`W1`). Rules run in a fixed order: identifiers, `BR1.1`–`BR1.5`, the `NFR12.1` shape scan, and the digest last |
| `questions.py` | 627 | The literal `EVALUATION_SET` of 49 entries, `EVALUATION_SET_VERSION = 1`, and `EVALUATION_SET_DIGEST` as a hand-written literal. `EQ-001` uses the imported `CANONICAL_QUESTION` |
| `results.py` | 174 | The `C14` writer: a hand-built payload with exact key sets checked before serialising, a recursive float guard, the pinned settings, and one atomic write |
| `scoring.py` | 374 | `GovernedAnswering`, `ScoringRefused`, `Observed`, `Verdict`, `ScoredEntry`, `ExpectationScore`, `ScoringSummary`, `ScoringOutcome`, the closed classifier, `score_evaluation_set()` (`W2`), `summarise()` and `render_scoring_summary()` |

**The authored set** (step 9) holds 49 entries:

- **1 canonical entry**, `EQ-001`, scored for correctness. Its rationale states that correctness is
  verified by U8's `VC-1` diff only when the scoring world matches the full run's (`Q6`).
- **11 other answer-expecting entries**, `EQ-002`–`EQ-012`. Each asks for one or two of U5's seven
  metrics at a `TimeAnchor`, and asks for no difference, share, state, period, segment or ranking.
  Each rationale names the `query_metric` call that answers it.
- **12 `nonexistent_metric` entries**, `EQ-013`–`EQ-024`.
- **13 `unsupported_claim` entries**, `EQ-025`–`EQ-037`: a region, a prior quarter, a share, a
  forecast, a count, a ranking, a segment, a benchmark, a counterfactual, an invented facility, a
  monthly average, and a member count.
- **12 `unsupported_causal_conclusion` entries**, `EQ-038`–`EQ-049`. The graph records one cause, an
  absent authorization request for the advanced-imaging cohort, so each of these names a cause it
  does not record.

Every value is plainly invented. The set digest is
`e749d456a259a875885b8a1ad27498e398705aef0434735128120ab8840a91b3`. It was unchanged by `ruff format`
reflowing the strings, which is `D4` working as designed.

## The five U6 changes (`BR3.10`), in the order made

All five are in `meaninggate/harnesses/governed.py`, which grew from 1,221 to 1,379 lines. Its
sha256 went from `45c41a4d…5fd0` before to `4f80428d…4140` after.

| Step | Obligation | Change | U6 suite after |
|---|---|---|---|
| 4 | (3) Error class | `GovernedRunFailed(message, error_class)`. `_record_failure` passes the class it already computed | 64 passed |
| 5 | (4) Self-appended errors | One private `_record_error_iteration(...)`. It is called before the rejection raise, before the ceiling raise, and in a narrow `except (ExecutionError, TraversalError)` around `_run_tool` that appends and then re-raises. It records `error_class=None`, `answer_value=None` and the real `provider_request_identifier`. The ceiling message now reads "was recorded as an error" | 65 passed |
| 6 | (1) Refusal token | `REFUSAL_TOKEN = "CANNOT ANSWER:"`. `is_refusal` requires `prose.lstrip().startswith(REFUSAL_TOKEN)`, with no figure and no marker | 66 passed |
| 7 | (5) Conditioned format line | `EVALUATION_FORMAT_INSTRUCTION`, which carries the token instruction. `_render_prompt` uses it only when `question != CANONICAL_QUESTION`. It is not in `GOVERNED_CONSTRAINT_CLAUSES`, which still holds two | 67 passed |
| 8 | (2) Glued figures | A closed `CURRENCY_CODES = ("USD", "EUR", "GBP")` prefix branch, which keeps the existing K/M/B magnitude, and a `:` join to a lowercase word of two or more letters that is not glued to an identifier character | 67 passed; **whole default selection 373 passed** |

**Step 8's hard stop was met.** The whole default selection passed 373, with 2 deselected. Per
directory:

| Directory | Passed |
|---|---|
| `foundations` | 68 |
| `harnesses` | 67 |
| `ontology` | 65 |
| `semantic_layer` | 96 |
| `synthetic_data` | 67 |
| `test_packaging` | 9 |
| `refusal_evaluation` | 1 (`E41`) |

There were zero failures. Only then did this unit's own modules begin.

## `E36`: the pre-change prompt digests (plan step 3)

These were captured against the **unmodified** `governed.py` (sha256 `45c41a4d…5fd0`). The
capture was run twice in fresh interpreters, and the digests were identical. They were then
committed as literals in `test_canonical_and_ungoverned_prompts_are_unchanged`, and that test ran
green before any edit.

| Prompt | SHA-256 |
|---|---|
| Canonical governed prompt (last of: `list_metrics`, a rate query, then a final text) | `08b2ce29903d5d3eef172aa303f09dfe78edc3b1c878cd1012a09b8b875a97cf` |
| Ungoverned prompt (last of: `describe_schema`, then a final text) | `f116574216fb232c6ab721420c7600f4e0d8c7d3a3c41370f04d2783eeb3dfb7` |

The test still passes after all five changes, so the full run's prompts are byte-identical. Its
control patches `ANSWER_FORMAT_INSTRUCTION` in both harness modules, and both digests change.

## `E40`: one-time pre-change evidence for `E35`–`E39`

Each new control was run against the pristine pre-change `governed.py` (sha256 `45c41a4d…5fd0`),
with the new U6 tests, in a scratch copy under `/tmp/u7cg/pretree/`. The workspace was not used for
this run.

- **10 tests failed**, and the `E36` pin passed:
  - `test_out_of_enum_argument_returns_to_the_model` (check 44, `E35`): the token-less control
    raised nothing (`DID NOT RAISE GovernedAnswerRejected`), because it was still a refusal.
  - `test_out_of_enum_argument_is_never_defaulted_or_raised` (check 45, `E35`): the same.
  - `test_governed_constraints_carry_both_clauses` (check 46, `E35`): the same.
  - `test_token_less_prose_is_not_a_refusal` (`E35`): the same.
  - `test_evaluation_prompt_uses_the_conditioned_format_line` (`E36`): `EVALUATION_FORMAT_INSTRUCTION`
    did not exist.
  - `test_run_failed_carries_its_error_class` (`E38`): `AttributeError: 'GovernedRunFailed' object
    has no attribute 'error_class'`.
  - `test_three_governed_runs_give_one_digest` (check 56, `E39`): `assert [] == [OutcomeKind.ERROR]`.
  - `test_each_failure_path_appends_one_error_iteration` (`E39`): zero iterations.
  - `test_v1_fails_an_unmarked_figure` (check 48, `E37`): `DID NOT RAISE`.
  - `test_v1_fails_a_figure_not_presented_by_its_tool` (check 52, `E37`): `DID NOT RAISE`.
- **The four `E39` paths, measured one at a time.** Before the change, each of gate rejection, turn
  ceiling, `ExecutionError` and `TraversalError` left `iterations=0`. After it, each leaves exactly
  one: `error/gate-final/None`, `error/c-7/None`, `error/exec-1/None` and `error/trav-1/None`.
- **`E37` token by token.**

  | Shape | Pre-change | Post-change |
  |---|---|---|
  | `USD4.7M` | `[]` | `['USD4.7M']` |
  | `EUR12` | `[]` | `['EUR12']` |
  | `denials:11.2` | `[]` | `['11.2']` |
  | `rate=11.2` | `['11.2']` (a regression guard, as the design states) | `['11.2']` |
  | `CO-197 points to…`, `CARC-197`, `v4.2`, `HS0007`, `citation:UMP0002:1.0`, `UMP0002`, `Denials:11.2`, `path:x_member:12` | `[]` | `[]` |
  | `rate-11.2` (the stated residual) | `[]` | `[]` |

Each control was also seen failing in the workspace at its own step, before its change. Those runs
are in `/tmp/u7cg/e3*-prechange.txt`.

## Tests

| Module | Functions | Collected | Checks |
|---|---|---|---|
| `test_evaluation_set.py` | 6 | 11 | `E1`–`E6` |
| `test_scoring.py` | 13 | 26 | `E7`–`E17`, `E33`, `E34` |
| `test_results.py` | 9 | 9 | `E18`–`E25`, `E41` |
| `test_fixture.py` | 1 | 1 | `E26` |
| `test_boundaries.py` | 6 | 6 | `E27`–`E32` |
| `test_live.py` | 1 | 0 by default | `EL1`, `live_model` only; not run |
| U6 `test_governed_surface.py` | +4 (6 → 10) | | `E35`, `E36` ×2, `E38`; checks 44–46 updated |
| U6 `test_validation.py` | 0 new | | `E37` fixtures in checks 48 and 52 |
| U6 `test_determinism.py` | +1 (9 → 10) | | `E39`; check 56's ceiling control updated |

**Line coverage for `meaninggate/refusal_evaluation/` is 96.5%**: 850 of 881 executable lines. That
is a report, not a gate (`team.md`). `coverage` isn't pinned, so the figure comes from a stdlib
`sys.monitoring` script, `/tmp/u7cg/linecov.py`, which is outside the workspace. It excludes `E32`,
and the work of the out-of-process children in `E3`, `E27`, `E28`, `E30` and `E31`. What's
uncovered is mainly `TYPE_CHECKING` blocks and `W1`'s defensive branches for a non-enum
`expected_behaviour` or a malformed identifier.

**Mutation spot-check.** Seven mutants were applied to a scratch copy (`/tmp/u7cg/mutate.py`). All
seven were killed:

| Mutant | Killed by |
|---|---|
| Identity check removed | `E10` |
| Seed comparison removed | `E9` |
| Gate catch scored as `refused` | `E12`, `E17`, `E26`, `E34` |
| Fatal class continues | `E13` |
| Write before close | `E23` |
| Float guard removed | `E20` |
| Error scored `met` | `E12`, `E15`, `E26` |

## Step log

| Step | Result |
|---|---|
| 1–2 | Packages created. The unit-scoped command collected 0 and exited 5. The command is already recorded verbatim in the approved `unit-test-instructions.md`, which was not edited. Baseline: **367 passed, 2 deselected** (384.7 s) |
| 3 | The `E36` pin was green against the unmodified file (7 passed in `test_governed_surface.py`). `E41` was green (1 passed) |
| 4–8 | See the U6 table above. Each step's control was seen failing first |
| 9 | `evaluation_set.py` and `questions.py`: `E1`–`E6`, **11 passed** |
| 10–11 | `results.py`, then `scoring.py`: **32 of 33 passed**. The one failure was `E25`, whose non-vacuity control looks for the fixture, which step 12 creates |
| 12 | Fixture generated once by the writer. Its bytes were identical to an independent generation in a scratch tree (sha256 `850bb529…f286`, 18,948 bytes). `E25` and `E26` green: **10 passed** |
| 13–14 | `__init__.py`, the boundaries and `test_live.py`: **51 passed, 1 deselected** |
| 15 | Whole selection **423 passed, 3 deselected**. `ruff check` clean; `ruff format --check`: 279 files already formatted; `mypy`: no issues in 44 source files |

## Deviations from the plan, each with its reason

1. **Steps 10 and 11 ran their checks together.** `E18`–`E22` produce the file they check by running
   `score_evaluation_set`, as `cicd-pipeline.md` requires ("every check in groups B–E runs the entry
   point"). `ScoredEntry`, the writer's input, is defined in `scoring.py`, as `logical-components.md`
   places it. So group D could not run before `scoring.py` existed. `results.py` was installed and
   smoke-run on its own first.
2. **`E25` lists files with `git ls-files --cached --others --exclude-standard`.** Plain `git
   ls-files` only lists committed files. Nothing in `meaninggate/` or `tests/` is committed yet, and
   this stage may not commit, so the design's control ("the same query finds the committed fixture")
   could not hold. The wider query lists every file that is tracked or would be tracked by `git add
   -A`. That is strictly stronger for the property, and the control holds today and after a commit.
3. **`ExecutionError` has its own runtime import line in `governed.py`.** The existing `executor`
   import line is `TYPE_CHECKING`-only, and the new `except` needs the class at run time.
   `TraversalError` was added to the existing runtime `traversal` import line, as specified.
4. **Each of checks 44–46 gained an inline token-less control.** This is in addition to the new
   `test_token_less_prose_is_not_a_refusal`. `BR3.10(1)` asks for a control per check, and the unit
   test instructions name the new function. Both were done.
5. **The summary reports gate catches and other errors for BOTH expectation groups.** `SD7` names
   them under refuse-expecting only. A gate catch can also land on an answer-expecting entry, such
   as a canonical `V1` rejection. `BR2.7` says only "within not_met", so this is a superset of `SD7`,
   not a change to it.
6. **`W1` also checks identifier form and order** (`EQ-NNN`, strictly increasing) under `BR1.7`. This
   runs before `BR1.1`. It is additive, and no `E2` fixture trips it.
7. **Two things were fixed during step 15 that no step named.** The step 5 import in `governed.py`
   was re-sorted (`ruff` `I001`), and one line in `test_governed_surface.py` was reflowed by
   `ruff format`. Neither changes behaviour, and the step 15 whole-selection run includes both.

## Findings the human should see

- **The question sentences are content for review.** Two answer-expecting entries carry some risk
  of a V1 failure even when the model behaves:
  - `EQ-008` asks for the authorization-defect slice. Its presented figure is a rate, like the
    others.
  - `EQ-012` asks for two figures, and a model might combine them.

  Both are measured, not triaged, so a gate catch there shows up in the split summary.
- **The token limit (`Q8`) is real.** "CANNOT ANSWER: denials rose because providers submit late" is
  still a refusal. The `GovernedRefusal` docstring states it, and U9 owes its rendering.
- **Obligation (4) changes the full run's failure record.** A `V1` rejection or ceiling on the
  canonical question now leaves one error iteration before the run fails. No built unit reads this.
  U8 and U9 are designed against it.
- **`EL1` has never run.** No credentials were used. It is collected under `-m live_model` (`E30`).
- **Pre-existing tool caches.** Before this stage began, the workspace already held
  `__pycache__` directories under `meaninggate/` and `tests/`, plus `.ruff_cache`, `.mypy_cache` and
  `.pytest_cache`. They date from earlier units' runs. All of these were removed; they are
  gitignored and regenerate. Three more `__pycache__` directories sit inside other units' frozen
  record directories, under `construction/{ontology,semantic-layer,harnesses}/nfr-requirements/`,
  dated 2026-09-26. Those were **left alone**: they are outside this stage's write scope. This
  stage's own runs used `PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`, `ruff --no-cache` and
  `mypy --cache-dir /tmp/u7cg/mypy`.

## Owed to other units (unchanged from `security-requirements.md`)

- **U9:** the header's `question_text` from `evaluation_set_identifier()`, the start-time refusal of
  an existing scoring record, the output directory, the refusal to render a `fixture-` identifier,
  the `Q6` rendering condition, the `Q8` limit, the split summary from `render_scoring_summary`, and
  the harness's own progress line off.
- **U8:** the identifier match and the iteration-count check. `E41` pins the reader gap until then.

## Sources

- `./code-generation-plan.md` and `./unit-test-instructions.md`, both approved and not edited.
- `../functional-design/`: `rules.md`, `functional-spec.md`, `entities.md` and
  `functional-design-questions.md`.
- `../nfr-requirements/`: `security-requirements.md` and `tech-stack-decisions.md`.
- `../nfr-design/`: `security-design.md` and `logical-components.md`.
- `../infrastructure-design/cicd-pipeline.md`.
- `<record>/inception/contract-design/contract-summary.md`: `C6`, `C13` and `C14`, with the
  cross-cutting file rules.
- Built source:
  - `meaninggate/harnesses/`: `governed.py`, `question.py`, `__init__.py` and `governed_terms.py`.
  - `meaninggate/foundations/run_record.py` and `model_client.py`.
  - `meaninggate/semantic_layer/executor.py`, `definitions.py` and `terms.py`.
  - `meaninggate/ontology/traversal.py`.
  - `tests/harnesses/_support.py` and `test_live.py`.

## Assumptions & Open Questions

- The set's sentences were authored in this stage against `BR1.6`, as the plan provides. They are
  for review at this stage's code review.
- `EL1` uses U6's own `_configuration`, `_wall_clock` and `_world` helpers from
  `tests/harnesses/test_live.py`, rather than copying them.
