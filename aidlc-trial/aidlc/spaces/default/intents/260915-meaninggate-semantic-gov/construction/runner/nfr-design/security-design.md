# Security and Quality Design — unit `runner`

This unit is kind `library`. It is the front door: the only code a person outside the team runs. Its one
non-functional risk is **the honesty of what reaches that person**. That honesty fails in four ways:

- a clean clone that does not run as documented;
- a failure that is hidden, retried away, or replaced by something that looks like an answer;
- a figure presented as measured that was not measured;
- output that says more than the checks proved.

Each design item below answers one or more of the 53 `NFR` sub-requirements in
`security-requirements.md`, which were counted mechanically. Each item names the check that proves it,
and how that proof could itself be wrong. The four service-shaped design documents are not produced
(`produces_kinds`).

U9 computes no statistic, holds no SQL, reads no file itself, writes no JSON file, and holds no cache.
Everything it prints is a value another unit returned, or project-authored text. Its only writes are:

- the claims it makes before any work: a run directory, an empty scoring record, and a warehouse file;
- the removal of the warehouse file it claimed.

Every other file is written by that file's owner.

**No question needed a human at this stage.** Every point below falls within an answer already given:
functional-design `Q1`–`Q12`, NFR-requirements `Q1`–`Q4`, or a frozen requirement. Five design choices
had real alternatives, and each is recorded in the item that makes it: `SD1` steps 5 and 11, `SD2`'s
start order, `SD4`'s ninth refusal kind, and `SD7`'s two scoring callbacks. So `nfr-design-questions.md` is not
written.

## Findings carried forward from frozen artifacts

| Finding | Where it is honoured |
|---|---|
| NFR-requirements review-01 **R-3**: `model_setting_invalid` and `scoring_results_exist` are missing from the Owed table | `SD4` puts both in the refusal catalogue, owned by `meaninggate/runner/refusals.py`. That catalogue now has nine kinds (`logical-components.md`). The addition is U9's own, to `entities.md`'s `PreflightRefusal`. It is listed under "Owed to other units" below with U9's functional design as its owner |
| NFR-requirements review-01 **R-1**: the `AC1.2.4` measurement protocol | `SD12`: three external-clock runs; the maximum is recorded; code generation stops and asks the human if the maximum is over 60.0 s |
| NFR-requirements review-01 **R-2**: the stale Sources line in `tech-stack-decisions.md` | That file is frozen. As `## Sources` below records, `Q1`–`Q4` were decided on 2026-09-29 |
| Functional-design review-01 **R-1**: the call in W4 step 7 has no progress callback | `SD2` (scoring pipeline, step S7) and `SD7`: the scoring command passes U9's callback to U7's `score_evaluation_set` as `progress_callback=` (`NFR15.2`) |
| Functional-design review-01 **R-2**: cross-unit citations flagged as orphans | This stage's `traceability.json` cites only this unit's `NFRx.y` IDs, so it raises no orphan of its own. The finding stands for the gate, as recorded |

## Design items

| Item | Pattern | Answers |
|---|---|---|
| `SD1` | `BR16.2`'s changes in a fixed order. Each is made at one site, has a failing-first test, and is followed by the importers' suites run green | `NFR5.1`, `NFR10.1`, `NFR11.2`, `NFR13.4`, `NFR14.2`, `NFR15.2` (the U7 half) |
| `SD2` | The composition pipeline per command. Values flow one way, the exit status has one source per reason, and every `C15` field has a mapped line | `NFR1.1`, `NFR2.1`, `NFR2.2`, `NFR3.1`, `NFR3.2`, `NFR4.1`, `NFR4.3`, `NFR4.4`, `NFR5.2`, `NFR7.1`, `NFR7.2` |
| `SD3` | One stream: a parser that raises instead of exiting, and one stdout writer | `NFR14.1` |
| `SD4` | The preflight: anchored settings validation, a credential check that constructs no client, and a nine-kind refusal catalogue | `NFR8.2`, `NFR9.3`, `NFR9.4`, `NFR9.5` |
| `SD5` | Files: claim before work, check before claim, never overwrite, and the warehouse owned for the invocation's lifetime | `NFR4.5`, `NFR9.9`, `NFR12.1` |
| `SD6` | Live-run failure paths: typed stops, fail-closed model errors, visible retries, and credential tests with instance metadata disabled | `NFR3.3`, `NFR6.2`, `NFR6.3`, `NFR8.3`, `NFR12.3` |
| `SD7` | Progress: one reporter, flush before work, callbacks from U6 and U7, and the long silences stated | `NFR15.1`, `NFR15.2`, `NFR15.3`, `NFR15.4` |
| `SD8` | Untrusted text and portability: one neutraliser, ASCII, 80 columns, colour only on tokens and rules | `NFR12.4`, `NFR14.2`, `NFR14.3` |
| `SD9` | Structural confinement: AST scans over `meaninggate/runner/**`, each with a planted control | `NFR6.1`, `NFR6.4`, `NFR11.1`, `NFR13.3` |
| `SD10` | Persisted-file integrity: the float scan, the sentinel scan, and every file named | `NFR1.3`, `NFR4.2`, `NFR12.2` |
| `SD11` | Test-run independence and cost: guarded children, one shared default world, check 61's deselection, and the pseudo-terminal at 300 claims | `NFR1.2`, `NFR8.1`, `NFR8.4`, `NFR9.8`, `NFR13.1`, `NFR13.2` |
| `SD12` | Clone-and-run and measured figures: `D9` run on two interpreters, `D8` timing, and README figures written from measurement | `NFR9.1`, `NFR9.2`, `NFR9.6`, `NFR9.7`, `NFR10.2` |

## `SD1` — `BR16.2`'s cross-unit changes, in order

**The protocol for every step** (decided `Q12`):

1. Write the step's failing-first test and run it. It must fail, for the reason stated.
2. Make the change at its one site.
3. Run the changed unit's tests and every importer's tests, as the last column says. They must be green.
4. Only then does the next step start.

Every child uses `-B` and `-p no:cacheprovider`. No runner module exists until step 12 is green.

**The order** follows the brief: U8, U6, U7, U2, U3, U1. Within a unit, the steps are the order below.
The Owed table says U1's pins are "made first". That is read in `BR16.2`'s sense: before any runner
module. It is not read as before the other changes. Dependencies fix three orderings:

- U7's step needs U6's event type from step 5;
- U8's module-count literals move in step 5, because step 5 adds a module;
- U1 is independent of the rest, and last.

| Step | Unit | The one site | Change | Failing-first test, and why it fails before | Suites green after |
|---|---|---|---|---|---|
| 1 | U8 | `verification/reference_shape.py`, exported through `verification/__init__.py` | Adds `SpreadReading` and `read_spread(records)`, built only from the existing `_spread`, `_two_places`, `spread_differences` and the pinned band. It carries the ratio text, the two band edges, `position` (`"within"` or `"outside"`), and the lowest and highest `MetricName`. Also exports `read_evaluation_results`, `EvaluationResults` and `FIXTURE_IDENTIFIER_PREFIX` | `test_shape.py::test_the_spread_reading_is_exported_and_agrees_with_the_shape_row`: planted records inside and outside the band give a `position` equal to the shape row's own detail word, and the same ratio text. Fails with `ImportError` | `tests/verification/` |
| 2 | U8 | `evaluation_results.results_finding` | Two detail lines, "answer-expecting: m met, n not met, of k" and the refuse-expecting line. They are tallied from `expected_behaviour` and `verdict`, and appended **only when `problems` is empty**. So a `FAIL` row carries nothing from the file (`BR8.6`) | `test_results.py`: a planted valid file with known splits shows both lines with the right counts. Flipping one verdict moves them. A `fixture-` file, which is `FAIL`, shows neither line. Fails because the lines are absent | `tests/verification/` |
| 3 | U8 | `distribution.py`: `DistributionObservation` and `observe_distribution` | `C15` amendment 5: four fields and their three invariants in `__post_init__`. The dollar figures come through U2's `extract_dollar_figure` only. Error classes are counted in `ModelErrorClass` declaration order, as `"unclassified"` when there is no class, and only when the count is above zero | `test_distribution.py`: each invariant breach is refused at construction. A planted record whose answered iterations state `$2.1M`, `$3.4M` and nothing gives a count of 2 and the minor-unit bounds. The class counts sum to `error_outcome_count`. Fails with `TypeError`, an unexpected keyword | `tests/verification/` |
| 4 | U6 | `harnesses/transport.py`, exported through `harnesses/__init__.py` | `resolve_credential_source(region) -> CredentialSource`. It imports boto3 inside the function and calls `boto3.session.Session(region_name=...).get_credentials()`. It constructs no client and calls no model. `CredentialSource` carries `method` (botocore's, for example `env`) or `unresolvable_because`. A `BotoCoreError`, such as `ProfileNotFound`, becomes `unresolvable_because` naming the class only. The `except` names `BotoCoreError`, and nothing broader | `test_transport.py`, in a child built by `SD6`'s environment: unresolvable, with no `connect` recorded. Sentinel keys give `env`, with no `connect` recorded. A missing `AWS_PROFILE` names `ProfileNotFound`. Fails with `ImportError` | `tests/harnesses/` (check 61 included), `tests/refusal_evaluation/`, `tests/verification/` |
| 5 | U6 | new `harnesses/progress.py`, plus one `_report_iteration` helper in each harness | Adds `IterationProgress` and `IterationProgressCallback`. The progress module imports only `foundations.run_record`. Both constructors gain `progress_callback: IterationProgressCallback \| None = None`. "Started" is emitted right after the iteration's one clock call and before its first `invoke`. "Finished" is emitted right after each `append_iteration`, before any raise: three sites in `governed.py` and two in `ungoverned.py`. **U8's `V12` literal (`44 + 14`) and `V20` literal (`58`) each become 59 in this change** | `test_measurement.py` and `test_governed_surface.py`, with a stub transport that records the events seen at call time: each iteration's started event precedes its first invocation. A throttled-once iteration finishes with `retry_attempts` 1. A fatal error on iteration 3 is reported before `UngovernedRunAbandoned` propagates. A `V1` rejection is reported before `GovernedAnswerRejected`. With no callback there are no events. Fails with `TypeError` | `tests/harnesses/`, `tests/refusal_evaluation/`, `tests/verification/` |
| 6 | U6 | `tests/harnesses/test_determinism.py` | A module literal, `CHECK_61_DESELECTED`, holds `CHECK_61`, `CHECK_62` and `tests/runner/test_default_world.py`. Each becomes a `--deselect` in the child's arguments (decided `Q10`) | A static test that the literal holds the U9 path. Fails before. **Measured:** pytest 9.1.1 returns 0 for a `--deselect` of an absent path, so this lands before the module exists | `tests/harnesses/` |
| 7 | U7 | `refusal_evaluation/scoring.score_evaluation_set` | Adds `progress_callback: IterationProgressCallback \| None = None`. It emits started before each `_pose` and finished after it, with `ordinal` equal to the question number and `total` equal to `len(EVALUATION_SET)` (49, measured). A refused or answered question finishes as `ANSWERED`, rendered "done". An error finishes as `ERROR` with `error_class` None | `test_scoring.py`, with a stub `GovernedAnswering`: exactly 49 started and 49 finished events, in order, each started before that question's `answer` call. Without the callback there are none. Fails with `TypeError` | `tests/refusal_evaluation/`, `tests/verification/` |
| 8 | U2 | `output_vocabulary.neutralise` | A character at or above 128 becomes `\uXXXX`, or `\UXXXXXXXX` above U+FFFF (decided `Q2`). This also neutralises the C1 controls, including U+009B, the 8-bit CSI | `test_output_vocabulary.py`: `render_untrusted("23.1% — ok ≈ 3×")` gives `23.1% \u2014 ok \u2248 3\u00d7`, and U+009B gives `\u009b`. Its control is `assert_ascii("é")`, which still raises. Fails with `ValueError` | the whole default selection, because every unit imports `foundations` |
| 9 | U2 | `output_vocabulary.resolve_terminal_capability` | Adds `progress_mode: str \| None = None`, with the values `"inline"`, `"append"` and None for auto. `TERM=dumb` makes auto append (`C1` amendment 3) | Four cases: a terminal with `TERM=dumb` appends; a pipe with `inline` rewrites; `NO_COLOR` on a terminal turns colour off and still rewrites; a pipe with auto appends. Fails with `TypeError` | the whole default selection |
| 10 | U2 | `render_comparison_table`, then `render_histogram`, then `render_summary_statistics`: three sub-steps, each with its own test | These become the fixed layouts of `mockups.md` § 5 and § 6 (decided `Q5`): a ruled grid with columns of 18, 24 and 24, ungoverned first, and cells wrapped, never truncated; a bar field of 20 with a count on every row and the errors and no-rate rows always present; and the four-line block of `BR6.4`. **Measured: only U2's own tests call these three.** U2's existing renderer tests are updated in the same sub-step | Exact expected lines from the mockup fixtures, every line at most 80 characters, and a long cell whose every word survives. The built truncation (`[:value_width]`) fails the last | `tests/foundations/` |
| 11 | U3 | `synthetic_data/warehouse.ClaimWarehouse.load`, and U3's check 32 in the same change | The batched load in the snippet below. **Check 32 is amended**: a `Name` passed as SQL is permitted only as the `for` target over `_INSERT_STATEMENTS`. An AST assertion, like `_assert_confinement_settings_are_literal`, requires both statements to be module-level and built only from `TABLE_NAME`, `_ROW_VALUES`, string constants and `LOAD_BATCH_ROWS`. The tail assertion `"VALUES ({placeholders})"` becomes `"VALUES {_ROW_VALUES}"` | `test_warehouse.py::test_the_load_uses_two_fixed_statements_and_loads_what_one_row_statements_load`. It asserts `_INSERT_STATEMENTS == (_BATCH_INSERT, _ROW_INSERT)` and a placeholder count of `LOAD_BATCH_ROWS * 17`. A world of more than 1,000 rows, and not a multiple of 1,000, gives an `ORDER BY ALL` digest equal to that of the same rows loaded by `executemany(_ROW_INSERT, rows)` into a scratch file. That is an independent route. Fails with `AttributeError` | every suite except `tests/foundations/`: U4, U5, U6, U7 and U8 all build warehouses |
| 12 | U1 | `requirements.txt`, and `tests/test_packaging.py` | Adds `importlib_metadata==9.0.1` and `zipp==4.1.0`. The header says "twenty-two transitive" and that the lock is regenerated on 3.11 and on 3.12 (decided `Q1`). `installed_set_differences` and `test_installed_distributions_equal_the_pins` are added, with a planted control | Run first in the clean-clone 3.11.15 venv, before the pins: it fails naming `importlib-metadata==9.0.1` and `zipp==4.1.0` (measured with the function below). With the pins added, the 3.12 venv fails naming both as "not installed" until `pip install -r requirements.txt` is re-run. After that, both interpreters are green | `tests/test_packaging.py` on both interpreters, then the whole default selection on 3.12.13 |

**The U3 statements.** Measured on a prototype at `/tmp/u9nd/`:

- U8's `sql_sites` still finds 5 construction sites and 4 execution sites in `warehouse.py`, so `V26`'s
  count literal is unchanged.
- `fixed_text_violations` is empty.
- At seed 7 the table holds 39,903 rows. It loads in **53.0 s**, against 84.5 s for today's load, and the
  `ORDER BY ALL` digest is identical.
- Check 32, as built, fails the prototype with `line 269: SQL built by Name`, which is why step 11
  amends it.

```python
LOAD_BATCH_ROWS = 1_000
_ROW_VALUES = "(" + ", ".join("?" for _ in _DDL_COLUMNS) + ")"
_ROW_INSERT = f"INSERT INTO {TABLE_NAME} VALUES {_ROW_VALUES}"
_BATCH_INSERT = _ROW_INSERT + (", " + _ROW_VALUES) * (LOAD_BATCH_ROWS - 1)
_INSERT_STATEMENTS: tuple[str, ...] = (_BATCH_INSERT, _ROW_INSERT)
# inside load(), after rows = flatten(world); slicing, never itertools.batched:
full = len(rows) - len(rows) % LOAD_BATCH_ROWS
parameter_sets = {
    _BATCH_INSERT: [[v for r in rows[s : s + LOAD_BATCH_ROWS] for v in r]
                    for s in range(0, full, LOAD_BATCH_ROWS)],
    _ROW_INSERT: [list(r) for r in rows[full:]],
}
for statement in _INSERT_STATEMENTS:  # a for target over a module tuple: fixed text
    if parameter_sets[statement]:
        connection.executemany(statement, parameter_sets[statement])
```

**The U6 event type.** It lives in U6, not in U9, because U6 and U7 construct it and cannot import the
runner. Its attributes are `entities.md`'s `IterationProgressEvent`, field for field. That entity stays
declared by U9, and U9 does not define a second type for it. `presented_rate` is formatted by U6, as
`f"{extracted_rate:.1f}%"`, when the event is built. So U9 formats no figure from an answer.

```python
@dataclass(frozen=True, slots=True)
class IterationProgress:
    harness_kind: HarnessKind
    ordinal: int
    total: int
    boundary_kind: str  # "started" | "finished"
    outcome_kind: OutcomeKind | None
    error_class: ModelErrorClass | None
    retry_attempts: int | None
    presented_rate: str | None


IterationProgressCallback = Callable[[IterationProgress], None]
```

**The U1 comparison**, executed at this stage against the probe venv on 3.12.13: `[]` for the 27 pins.
The planted control, which adds the two 3.11 extras, is named exactly. After both are pinned, the result
is `[]` again.

```python
def canonical(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()  # PEP 503


def installed_set_differences(
    pins: Iterable[tuple[str, str]], installed: Iterable[tuple[str, str]]
) -> list[str]:
    wanted = {(canonical(n), v) for n, v in pins}
    have = {(canonical(n), v) for n, v in installed if canonical(n) not in IGNORED}
    return [f"unpinned {n}=={v}" for n, v in sorted(have - wanted)] + [
        f"not installed {n}=={v}" for n, v in sorted(wanted - have)
    ]
```

**Check.**

- Each step's failing-first test was seen failing before its change and passing after.
- The suites in the last column are recorded green.
- After step 12, the whole default selection passes on 3.12.13.
- `mypy --python-version 3.11` over `meaninggate/` is green, with the planted `itertools.batched`
  as its control (`NFR10.1`).

**How the proof could fail.**

- A test written after its change could never have been seen failing. The protocol makes the failing
  run a recorded step.
- Batching the changes would hide which one broke a suite, which is what `Q12` forbids.
- Editing `V26`'s count literal to fit the new load would turn the loader-role check into a
  description of the code. The prototype was chosen so that the literal stands as it is.
- A U3 content test that compared the new load with itself would be a tautology. The one-row
  `executemany` into a scratch file is the independent route.
- In step 2, a count line on a `FAIL` row would let U9's verbatim detail rendering show content from an
  unverified file. The "only when `problems` is empty" rule, and its `fixture-` control, close that.

## `SD2` — The composition pipeline per command

**Values flow one way.** The command modules call the other units, and `display_values.py` turns what
they return into the composer's value objects:

- U6's `present()` for every figure;
- a health-system name looked up in the world's records;
- the rows found by `check_identifier`.

The composer (`composer/`) receives only those values and U2's vocabulary. It never sees a harness, the
verifier, the semantic layer or the ontology (`BR2.11`). U9 re-derives nothing.

- A figure is printed as another unit presented it.
- A token is `render_token(row.state)`.
- A `C15` float, meaning a range bound, the median or the spread, is printed with `str()`. That is the
  shortest round-trip text of U8's own value, and it is never rounded by U9. For example, U8's exact
  `18.3` prints as `18.3`, not `18.299999999999997`.

**The start order is shared by all four commands.** A refusal must write nothing (`NFR9.5`), so every
check that needs no write runs before any claim, and every claim runs before any work. This reorders
two workflow steps, and both reorderings are recorded:

- W1 step 4 binds the terms **before** the manifest is written, because a seed that binds nothing is a
  refusal;
- W4 generates and binds **before** the scoring record is claimed, for the same reason.

The run directory's existence is checked early, which writes nothing. It is then claimed atomically,
with `mkdir(exist_ok=False)`, after binding.

### The full run, `python -m meaninggate` (S1)

| # | Step | Calls (owner) | Writes | Failure, and its exit reason |
|---|---|---|---|---|
| P1 | Parse | `command_line.parse_invocation` (`SD3`) | — | `invalid_arguments`, `could_not_start`: usage and trailer, no header |
| P2 | Resolve output once | U2 `resolve_terminal_capability(force_colour, progress_mode)` | — | — |
| P3 | Identify | `clock.utc_now` gives `run-<UTC basic>-s<seed>`, and `OutputLayout` fixes the paths | — | — |
| P4 | Read the settings as raw strings | `model_settings.read_raw` from the environment | — | — |
| P5 | Print and flush RUN | seed; `CANONICAL_QUESTION` verbatim; 6 stages; `GOVERNED_RUN_COUNT + UNGOVERNED_ITERATION_COUNT`, itemised; the measured range (`SD12`); model, temperature and region through `render_untrusted` | stdout | — |
| P6 | Validate the settings | `model_settings.validate` (`SD4`) | — | `model_identifier_not_configured`, `model_setting_invalid`: `could_not_start` |
| P7 | Check credentials | U6 `resolve_credential_source` | — | `credentials_not_found`: `could_not_start` |
| P8 | Check the run directory exists | `Path.exists` | — | `run_directory_exists`: `could_not_start` |
| S1 | `[1/6]` generate and bind | U3 `generate(GenerationRequest(seed, None))`; U6 `bind_governed_terms`; the cohort and policy identifiers | — | `GovernedTermUnavailable` gives `seed_binds_no_governed_term`, `could_not_start` |
| S1' | Claim the run directory, then write the manifest | `mkdir(parents=True, exist_ok=False)`; U3 `write(manifest, manifest_path)` | run directory and manifest | `FileExistsError` gives `run_directory_exists`. `ManifestError` gives `could_not_complete` |
| S2 | `[2/6]` claim and load | `output_layout.claimed_warehouse` (`SD5`) opens a `finally`; U3 `ClaimWarehouse(path).load(world)` | warehouse, which is ignored | `warehouse_file_exists`: `could_not_start`. `WarehouseError`: `could_not_complete` |
| S3 | `[3/6]` materialise and gate | U4 `materialise(world)`; U4 `SemanticValidationGate(report_progress=False).validate(graph)`, never wrapped | — | `NonConformant`, with its shapes named, or `ValidationError`, stated as a validation error: `could_not_complete` |
| S4 | Open the run | one `ModelInvocationConfiguration`; U6 `build_model_client`, called once; U2 `RunRecordStore(record_path).open_run(header)` | run record, line 0 | `RunRecordError`: `could_not_complete` |
| S4' | `[4/6]` governed | a governed connection in `try`/`finally`; U5 `MetricQueryExecutor(..., report_progress=False)`; U4 traversal; U6 `GovernedToolHarness(..., report_progress=False, progress_callback=reporter.governed_iteration).run()` gives 3 answers | record iterations, written by U6 | the typed errors of `BR2.9`: `could_not_complete` (`SD6`) |
| S5 | `[5/6]` ungoverned | a confined connection in `try`/`finally`; U6 `UngovernedQueryHarness(..., progress_callback=reporter.ungoverned_iteration).run()` | record iterations | `UngovernedRunAbandoned` and the others: `could_not_complete` |
| S5' | Close the run | `store.close_run(RunCompletion(..., iteration_count=len(outcome.iterations) + len(answers)))`, counted from return values | record completion | `RunRecordError`: `could_not_complete` |
| S6 | `[6/6]` verify | a fresh connection, executor and traversal; `VerificationRequest` (below); U8 `verify_full_run(request, report_progress=False)`; then the report shape (`BR8.4`), the `FAIL` tally (`BR8.3`) and the class sum (`BR6.5`) | — | a typed error, or `VerificationReportRefused`: `could_not_complete` |
| S6' | Display values | the same executor computes `first_pass_line_denial_rate` 4.2, `dollars_at_risk` and the six `DENIAL_RATE_METRICS`; the traversal gives the absence finding; U8 `read_spread(six)`; U8 `read_evaluation_results(root path)`, only when the results row is `PASS` and its identifier does not start with `FIXTURE_IDENTIFIER_PREFIX` | — | a typed error: `could_not_complete` |
| C | Compose | CONTRAST, UNGOVERNED, GOVERNED, VERIFICATION and SIX DEFINITIONS | stdout | — |
| X | Decide, then the trailer | `exit_decision.decide` (below); the trailer; `finally` removes the warehouse and its `.wal` | — | — |

The `VerificationRequest` holds exactly these (`BR2.10`, `NFR3.1`):

- `FULL_RUN`;
- `layout.manifest_path`;
- `GenerationRequest(seed, None)`;
- `GovernedClaimPathHandles(executor, traversal, cohort_identifier, policy_identifier)`, with both
  identifiers from `bind_governed_terms`;
- `layout.run_record_path`;
- the three `GovernedAnswer` objects, as returned and in order;
- `gate_fixture_seed=seed`;
- `layout.scoring_results_path` and `layout.scoring_record_path`.

No field is a literal.

### The model-free run, `python -m meaninggate --model-free`

It is the full run with these differences:

- P4, P6 and P7 do not run. No `MEANINGGATE_*` variable is read, and no credential is resolved
  (`NFR8.2`).
- P5 states 0 model calls and prints no model line.
- S4, S5 and S5' do not happen.
- `[4/6]` reads "Governed claim path (no model)", and computes S6's display values early.
- `[5/6]` prints one line: "not run (no model access)".
- S6 calls `verify_model_free`, with `run_record_path=None` and no answers.

The shape check requires `distribution is None` and `thesis_outcome` `not_evaluated`. The model-free
command never imports `harnesses.transport` or `boto3`, which `SD11`'s guard asserts.

### The six-rate command, `python -m meaninggate.six_definitions`

1. P1, parsing `--seed`, `--color` and `--progress`.
2. P2.
3. P3, for the warehouse name only.
4. U3 `generate`. There is no binding and no manifest write, because naming a file would break
   `BR9.6`.
5. `claimed_warehouse` and `load`.
6. U4 `materialise`, with no gate.
7. A fresh governed connection, and U5's six records.
8. U8 `read_spread(six)`.
9. Compose SIX DEFINITIONS, then the trailer.
10. The `finally` removal.

There is no RUN, no PROGRESS, no heading other than SIX DEFINITIONS, and no file under the output root.
The command imports nothing from `harnesses.transport`, `ontology.gate` or `verification.verifier`. That
import discipline is the one lever on the 60 s margin that changes no requirement (`SD12`).

### The scoring command, `python -m meaninggate --score-refusal-evaluation --seed N --claim-count N` (S2)

| # | Step | Failure, and its exit reason |
|---|---|---|
| P1–P7 | As in the full run. The question is `evaluation_set_identifier()`, and the plan is 4 stages and `len(EVALUATION_SET)` calls | as in the full run |
| P8 | `scoring_results_path.exists()`, then `scoring_record_path.exists()`. Nothing is written | `scoring_results_exist`, `scoring_record_exists`: `could_not_start` |
| S1 | `[1/4]` U3 `generate(GenerationRequest(seed, claim_count))`, then bind | `seed_binds_no_governed_term` |
| S1' | Claim the record with `open(path, "x")`, then re-check the results (`D3`'s order, after the claim) | `scoring_record_exists`, `scoring_results_exist` |
| S2 | `[2/4]` `claimed_warehouse`, `load`, `materialise`. There is no gate (`BR4.2`) | `warehouse_file_exists`; `WarehouseError` |
| S3 | `[3/4]` the configuration; `build_model_client`, once; `RunRecordStore(record_path).open_run(SCORING_RUN header)`; a governed connection; `GovernedToolHarness(..., report_progress=False, progress_callback=reporter.scoring_harness_iteration)` | `RunRecordError` |
| S7 | `[4/4]` `score_evaluation_set(harness=..., store=..., header=..., seed=..., claim_count=..., clock=..., results_path=..., report_progress=False, progress_callback=reporter.scoring_question)` | `ScoringRefused`, `EvaluationSetInvalid`, a fatal `GovernedRunFailed`: `could_not_complete` |
| C | REFUSAL EVALUATION: `render_scoring_summary(outcome.summary)` verbatim; the results path and run identifier; the refusal-token limit; the canonical-correctness note | — |
| X | `scoring_complete` gives 0, whatever the scores (`BR11.6`) | — |

A failure after S1' leaves the record with no completion. That is S2's `ABANDONED` state, which later
runs refuse to overwrite.

### Where each exit status comes from

| Status | Reason | Its one source |
|---|---|---|
| 1 | `could_not_start` | a raised `StartRefused` carrying a `PreflightRefusal` (`SD4`), whose kind is one of nine |
| 1 | `could_not_complete` | an exception in `stops.typed_stage_errors()`; `VerificationReportRefused`; `KeyboardInterrupt`; `BrokenPipeError` on stdout; or the one last-resort handler (`SD6`) |
| 1 | `check_failed` | `report.failed_count > 0`, after the tally agreed |
| 1 | `spread_outside_band` | `SpreadReading.position == "outside"`, from U8, on the six-rate command only |
| 2 | `thesis_not_demonstrated` | `report.thesis_outcome is NOT_DEMONSTRATED` and `failed_count == 0` |
| 0 | `all_good`, `model_free_complete`, `six_definitions_complete`, `scoring_complete` | otherwise, by command |

`decide` checks them in that order. So 1 outranks 2, and 2 outranks 0 (`BR10.1`). U9 computes no
threshold and reads no boolean.

### Which `C15` field feeds which line

| `C15` field | Output line | Rule |
|---|---|---|
| `checks[i]`, found by `check_identifier` | Each VERIFICATION row: `render_token(state)`, `name`, the details at indent 14, and `expected`/`observed` on `FAIL` and `REPORTED` | `BR8.1`, `BR8.2` |
| claim-set row (full), or claim-path row (model-free) | CONTRAST governed "reproducible" cell: "yes - " plus observed, "no - see VERIFICATION", or "not checked - " plus the reason | `BR5.5`, `NFR2.2` |
| answer-versus-manifest row (full), or claim-path-versus-manifest row (model-free) | CONTRAST governed "verifiable" cell, the same way; GOVERNED inline verdict line 1 | `BR5.5`, `BR7.5` |
| claim-set row; prose-identity row | GOVERNED inline lines 2 and 3, the latter "Observation, no verdict:" | `BR7.5` |
| results row's state | Evaluation subsection: SKIPPED gives the absent line; PASS gives the canonical line and the limit; FAIL gives nothing from the file | `BR8.6`–`BR8.9` |
| `failed_count` | the closing count's F; exit 1 | `BR8.3`, `BR10.1` |
| `thesis_outcome` | exit 2, and whether the exit-2 note prints | `BR8.5`, `BR10.1` |
| `distribution is None` | the shape check against the command | `BR8.4` |
| `observed_range_low`, `observed_range_high`, `rated_run_count`, `ungoverned_iteration_count` | CONTRAST ungoverned rate cell "<low>-<high>% (<rated> rated of <N> runs)"; the summary's range line | `BR5.3`, `BR6.4` |
| `statistics_undefined_reason` | "undefined: <reason>" in the rate cell; "statistics undefined: <reason>" in the summary | `BR5.3`, `BR6.4` |
| `dollar_figure_stated_count`, `observed_dollar_range_low_minor_units`, `observed_dollar_range_high_minor_units` | CONTRAST ungoverned dollar cell. Each bound is U6's `present(MoneyFigure(...))`. A count of 0 gives "no run stated a dollar figure" | `BR5.3` |
| `observed_distinct_value_count` | CONTRAST ungoverned "reproducible" cell; "Distinct answers D of R" | `BR5.5`, `BR6.4` |
| `successful_run_count` | "Successful runs S of N; statistics computed over R." | `BR6.4` |
| `observed_median`, `observed_spread_points` | the summary's median and spread lines | `BR6.4` |
| `histogram_buckets` | histogram rows, drawn by U2's amended renderer | `BR6.3` |
| `error_outcome_count`, `no_rate_stated_count` | the histogram's errors row and no-rate row, always printed | `BR6.3` |
| `error_outcome_counts_by_class` | the error-breakdown line, whose sum is cross-checked | `BR6.5` |
| `distinct_provider_request_identifier_count`, `retry_attempt_total` | the record-pointer counts, beside `ungoverned_iteration_count` | `BR6.6` |
| `expected_distinct_value_count`, `expected_spread_points` | the exit-2 note's two numbers | `BR8.5`, `NFR7.1` |
| `distinct_authored_query_count`, `same_query_different_answer_count`, `observation_identifier` | no line of U9's own. The first two reach the reader through the distribution row's details, as U8's text | `BR6.7` |

**Other inputs.**

- U5's records reach the CONTRAST governed rate and dollar cells, and the six rows, through
  `figure_from_record` and `present`. An undefined record gives `render_undefined()`, and `present()` is
  never called on it (`BR5.7`, `NFR5.2`).
- U4's `AbsenceFinding` gives the root-cause cell and the accountable party's identifier. The name is
  looked up in `world.health_systems` (`BR5.4`).
- U6's answer 1, **by position**, gives GOVERNED's prose and reference block. All four fields of every
  entry print, then the policy note (`BR7.2`, `BR7.3`, `NFR2.1`, `NFR4.1`).
- U6's `UngovernedRunOutcome` gives the one run shown: the lowest ordinal whose `outcome_kind` is
  `ANSWERED`, chosen without reading its text (`BR6.2`, `NFR7.2`).
- The canonical-correctness line compares `EvaluationResults.seed` and `.claim_count` with this run's.
  It shows the answer-versus-manifest row's token only on a full run at an equal world (`BR8.7`,
  `NFR3.2`).
- `NFR4.4`'s fixture guard is checked on the identifier U8's reader returns, and it is independent of
  the row's state.

**Check.**

- `NFR2.1`: three sentinel answers from a stub harness. Each request element `is` the stub's object, in
  order, and GOVERNED shows only answer 1's sentinel.
- `NFR2.2`, `NFR5.1`, `NFR7.1` and `BR15.3`: planted reports, in each direction, for every exit
  reason. Each has its control.
- `NFR3.2`: four planted cases.
- `NFR4.1`: twelve sentinel values across three entries. The dropped-field control fails.
- `NFR4.3`: the stub verifier reads the record when it is called, and the planted extra line leaves
  `iteration_count` at 23.
- `NFR4.4`: U7's committed fixture, copied to the output root, renders no `fixture-` string. A `run-`
  control renders its counts.
- The `str()` rule: a planted observation holding U8's exact `18.3` renders `18.3`.

**How the proof could fail.**

- `BR8.3`'s tally cross-check **cannot fail against U8's built report**, because U8 defines
  `failed_count` as that tally. Its value is as a drift guard. Its control is a planted report view
  that disagrees, and it is recorded as a guard, not as independent evidence.
- A composer that took a harness object would let a later edit compute from it. The composer's import
  scan (`SD9`) makes that a failing test rather than a review comment.
- A pipeline that bound the terms after writing the manifest would leave a manifest behind on a seed
  refusal. `NFR9.5`'s listing test catches it.

## `SD3` — One stream

- **The parser (`D1`).** `StdoutArgumentParser` overrides `error` and `exit`, and raises
  `ArgumentsRefused` in place of both. `entry.py` catches it and prints the usage and the message through
  `render_untrusted`, so `é` shows as `\u00e9` (`SD8`). It then prints the trailer and exits 1.
  - `--help` prints to stdout and exits 0. Its text holds the three statuses, "1 outranks 2", and the
    80-column assumption (`BR1.8`).
  - `--seed` and `--claim-count` are ASCII-digit integers, and `--claim-count` must be positive.
  - Two commands combined is an argument error.
  - **Measured at this stage, executed:** the subclass turns `--seed é` into
    `"argument --seed: invalid int value: 'é'"`, and `--nope` into `'unrecognized arguments: --nope'`.
    Both are raised, and nothing is written to either stream.

  ```python
  class StdoutArgumentParser(argparse.ArgumentParser):
      def error(self, message: str) -> NoReturn:
          raise ArgumentsRefused(message)

      def exit(self, status: int = 0, message: str | None = None) -> NoReturn:
          if status != 0 or message:
              raise ArgumentsRefused(message or f"argument parsing ended with {status}")
          raise SystemExit(0)  # --help only: its text already went to stdout
  ```

- **One writer.** `output_stream.OutputStream` is the only object in the runner that writes to
  `sys.stdout`. It writes a line after `assert_ascii`, and flushes when told to. Nothing in the runner
  writes to `sys.stderr`.
- **A closed stdout** raises `BrokenPipeError`, for example `python -m meaninggate | head`. The stream
  then points `sys.stdout` at `os.devnull`, so interpreter shutdown writes no "Exception ignored" line to
  stderr. The run stops as `could_not_complete`, and exits 1. This is the Python documentation's recipe.

**Check (`NFR14.1`).** Both streams are captured, separately, for:

- the model-free fixture;
- a stubbed full run;
- the six-rate command;
- `--help`;
- `--seed é`, `--color x`, and two commands combined;
- a child whose stdout is closed after the first line.

Each has empty stderr and ASCII stdout. Each exits 1, except `--help`, which exits 0. The control is a
stock `argparse` in a scratch child, which writes to stderr and exits 2.

**How the proof could fail.** A test that merged the two streams would credit stderr text to stdout. A
parser that printed and then raised would pass the exit check and fail the one-stream rule. The
separate captures catch both.

## `SD4` — The preflight and the refusal catalogue

**The catalogue.** `refusals.py` owns `RefusalKind` and `PreflightRefusal`. It also owns the message
builders, which produce the cause, the remedy lines and, for the credential kinds, the model-free
command as a runnable line (`FR9.8`). There are nine kinds:

| Kind | Raised at | Names |
|---|---|---|
| `invalid_arguments` | P1 | the usage |
| `model_identifier_not_configured` | P6 | `MEANINGGATE_MODEL_IDENTIFIER`, and `python -m meaninggate --model-free` |
| `model_setting_invalid` | P6 | the variable, with its value only through `render_untrusted`. **Added by `NFR9.4`; review R-3** |
| `credentials_not_found` | P7 | the AWS variables to set, U6's `unresolvable_because` class name when there is one, and the model-free command |
| `run_directory_exists` | P8 or S1' | the directory, with "move it aside, never delete it" |
| `scoring_results_exist` | P8 or S1' | the file, with the same remedy as `scoring_record_exists`. **Added by `NFR4.5`; review R-3** |
| `scoring_record_exists` | P8 or S1' | the file, that it holds an earlier run's iterations, and "move it aside" |
| `seed_binds_no_governed_term` | S1 | the seed, U6's reason, and that seed 7 binds |
| `warehouse_file_exists` | S2 | the claimed path. **Added here**: `NFR9.9` requires the refusal but names no kind. The remedy is that another invocation may be using the file, and that it is under the ignored `meaninggate-warehouse/` |

Every kind exits 1 as `could_not_start`.

**Settings (`D4`).** `read_raw` takes the three variables as strings. `validate` then applies
`re.fullmatch` to each. The temperature stays the string given, and the only float ever made from it is
U6's, on the wire. The region defaults to `us-east-1`, and the temperature to `"0.7"`.

```python
MODEL_IDENTIFIER_PATTERN = re.compile(r"[\x21-\x7e]+")  # printable ASCII, no whitespace
MODEL_REGION_PATTERN = re.compile(r"[a-z]{2}(-[a-z]+)+-[0-9]+")
MODEL_TEMPERATURE_PATTERN = re.compile(r"[0-9]+(\.[0-9]+)?")


def setting_is_valid(pattern: re.Pattern[str], value: str) -> bool:
    return pattern.fullmatch(value) is not None  # fullmatch: no anchor to forget
```

**Executed at this stage.** These are refused: `nan`, `1e-1`, `-0.1`, `" 0.7"`, `abc`, `inf`, `"0.7 "`,
`""` and `+1`. The controls `0.7`, `0` and `1.0` are accepted. The region `us east 1` is refused, and
`us-east-1`, `eu-central-2` and `us-gov-west-1` pass. An identifier holding ESC, three spaces, `a b` or
`é` is refused.

- An **unset, empty or whitespace-only identifier** is `model_identifier_not_configured`.
- A **set but malformed** identifier is `model_setting_invalid`.
- The credential check runs only after the settings are valid, so its region is a validated one.

**The credential check** is U6's `resolve_credential_source` (`SD1` step 4). The runner reaches it only
through `RunnerDependencies.credential_check`, whose default imports it lazily. So the model-free
command and the six-rate command never import the transport.

**Nothing is written by a refusal (`NFR9.5`).** Every check before S1' reads only. `SD2`'s order puts
every write after every check that can refuse without one.

**Check.**

- `NFR9.3`: under `SD6`'s environment, with the identifier unset, three spaces, and set with no
  credentials. Each exits 1 and names the variable, or the AWS variables, and the model-free command.
  A counting stub shows 0 generator calls and 0 transport invocations. The control is a stubbed full
  run with both configured, which passes the preflight.
- `NFR9.4`: the planted values above, each exiting before stage 1 and naming its variable. The ESC
  identifier renders as `\x1b`.
- `NFR8.2`: the model-free and six-rate commands, with `MEANINGGATE_MODEL_TEMPERATURE=nan`, exit 0. The
  control is a stubbed full run with the same variable, which refuses.
- `NFR9.5`: each refusal, and each argument error, in an empty temporary directory whose listing is
  identical before and after. The control is a stubbed model-free run, which creates the output root.

**How the proof could fail.**

- A pattern used with `re.match` would accept `0.7 trailing`. `fullmatch` is the only call, and the
  `"0.7 "` case is its control.
- A check that ran the credential chain before validating the region would ask botocore about an
  unvalidated region.
- A listing check run in the repository root would see earlier runs' directories. It runs in an empty
  `tmp_path`.

## `SD5` — Files: claim before work, check before claim, never overwrite

- **The layout** (`BR12.1`). Output lives under `meaninggate-output/`:
  - `runs/<id>/ground-truth-manifest.json`;
  - `runs/<id>/run-record.jsonl`, for a full run only;
  - `refusal-evaluation-results.json` and `refusal-evaluation-run-record.jsonl`, at the root.

  The warehouse is `meaninggate-warehouse/<id>.duckdb`. `<id>` is `run-<UTC basic>-s<seed>`.
- **The claims (`D3`).**
  - The run directory: `mkdir(parents=True, exist_ok=False)`.
  - The scoring record: `open(path, "x")`, closed at once. U2's store then appends to it.
  - The warehouse: `open(path, "x")`. U3's unlink-if-exists therefore only ever removes this
    invocation's own empty claim.

  Each `FileExistsError` becomes its refusal kind. Nothing checks and then opens, apart from the
  read-only pre-checks, which exist so that a refusal writes nothing. The atomic claim still decides.
- **The results file (`NFR4.5`).** It is checked at P8, before any write, and again after the record
  claim, in `D3`'s order.
  - The second check can trip only if a results file appeared without a record claim, which no U9
    scoring run can produce.
  - If it does trip, the empty record this invocation claimed stays in place, and the refusal names
    it. U9 deletes nothing under the output root (`BR12.5`).
  - U7's writer, which uses `os.replace`, is never reached with an existing results file.
- **The warehouse's lifetime (`NFR9.9`).** `claimed_warehouse(path)` is a context manager:

  ```python
  @contextmanager
  def claimed_warehouse(path: Path) -> Iterator[Path]:
      """Claim `path` with "x"; remove it and its .wal on every exit path."""
      path.parent.mkdir(parents=True, exist_ok=True)
      try:
          path.open("x").close()
      except FileExistsError:
          raise StartRefused(warehouse_file_exists(path)) from None
      try:
          yield path
      finally:
          for leftover in (path, path.with_name(path.name + ".wal")):
              leftover.unlink(missing_ok=True)
  ```

  The `finally` also runs on a typed stop and on `KeyboardInterrupt`. SIGTERM and SIGKILL are not
  intercepted. They can leave a file under the ignored directory, which is accommodated, not mitigated.
- **Git visibility (`NFR12.1`).** U9 adds no ignore rule.

**Check.**

- `NFR4.5`: three controls, each with a counting stub transport showing 0 invocations, and the existing
  bytes and mtime unchanged:
  - an existing scoring record;
  - an existing results file with no record, where the listing also shows that no record was created;
  - an existing run directory.

  A fourth case, with neither file present, proceeds and creates both.
- `NFR9.9`: a stub stage raising a typed error, and another raising `KeyboardInterrupt`, leave neither
  the file nor its `.wal`. A pre-existing file at the claimed path is refused with its bytes unchanged.
  A normal small run leaves nothing for its identifier.
- `NFR12.1` (`D7`): the output paths are visible in a scratch repository, and the warehouse and `.wal`
  are ignored. The warehouse result is the control. The test skips, naming `git`, when git is absent.

**How the proof could fail.**

- A test that pre-created the claimed file with the same identifier as the run would prove nothing,
  unless the identifier is fixed. The test injects the clock, so the identifier is known.
- A `KeyboardInterrupt` test run in-process would kill pytest. It runs in a child, which sends
  `SIGINT` to itself from a stub stage.

## `SD6` — Live-run failure paths, and the credential tests

**Typed stops (`NFR3.3`, `BR2.9`).** `stops.typed_stage_errors()` returns the one tuple of `BR2.9`'s
classes. The command modules catch it as `except typed_stage_errors() as error:`. The expression is
evaluated only when an exception reaches that handler, so the six-rate path imports no harness to build
the tuple.

- `error_block_for(error, stage)` gives the cause and the stage.
- For `GovernedAnswerRejected`, it adds the check and its detail, and the prose through
  `render_untrusted`, under `BR10.5`'s label.
- For a model failure, the cause is U2's `fatal_message` from the exception, which names the model and
  the region. Provider text never enters it (`NFR12.3`).

After a typed stop:

- no completion is appended;
- the verifier is not called;
- the ErrorBlock and then the trailer print;
- the exit is 1.

**The one broad handler (`BR10.2`)** is in `entry.py`. It catches an exception that has already
propagated, and prints the traceback through `render_untrusted`, then an ErrorBlock and the trailer. It
exits 1, and it never continues the run. `KeyboardInterrupt` and `BrokenPipeError` are named classes,
caught beside it.

**Model failures, as built and measured at NFR requirements.**

- `ModelAccessDenied` and `ModelNotEnabled` make one invocation, no sleep, and `retry_attempts` 0.
- U6 appends the error iteration and raises. Because of `SD1` step 5, the finished event reaches the
  reporter first, so "error: access_denied" prints before the ErrorBlock (`NFR15.3`).
- `ModelThrottled` is retried by U2, up to `MAX_ATTEMPTS` (3), with sleeps of 0.5 s and 1.0 s.
- On the ungoverned side, an exhausted throttle is an error outcome of class `throttled`, and the run
  continues. On the governed side, U6 treats every model error as fatal, so the run stops.

**Credential tests (`NFR8.3`).** Unit tests stub `RunnerDependencies.credential_check`. Every test of
the real check, and every guarded child, runs under one environment. It is built from nothing, as check
61's is:

- `PATH=/usr/bin:/bin`;
- `HOME=<tmp>`;
- `AWS_CONFIG_FILE` and `AWS_SHARED_CREDENTIALS_FILE` pointing at an empty file;
- **`AWS_EC2_METADATA_DISABLED=true`**;
- no `AWS_*` credential;
- `PYTHONDONTWRITEBYTECODE=1`;
- `PYTHONPATH=<guard>:<root>`.

**Measured at this stage, reproducing the NFR-stage claim:**

| Environment | `get_credentials()` | `connect` attempts recorded |
|---|---|---|
| no guard, metadata enabled | `iam-role` (this host's role) | not recorded |
| metadata enabled, `connect` recorded and refused | `None` | **2, to `169.254.169.254:80`, both swallowed by botocore** |
| metadata disabled, `connect` recorded and refused | `None` | 0 |
| metadata disabled, sentinel keys | `env` | 0 |
| metadata disabled, `AWS_PROFILE=nosuch` | raises `ProfileNotFound`, a `BotoCoreError` | 0 |

**Two consequences.**

- A guard that only raises is blind here: botocore swallows the refusal and returns `None`, which looks
  exactly like "no credentials". So the guard **records** every `socket.socket.connect`, `connect_ex`
  and `create_connection` to a report file before it raises. The test asserts the report is empty.
- A guard on socket **construction** is tripped at import, by urllib3's IPv6 probe
  (`urllib3/util/connection.py:126`, `socket.socket(AF_INET6)`, never connected). That was measured, and
  it is also swallowed. So U9's guard records `connect`, not construction.

```python
def _record_then_refuse(self: socket.socket, address: object) -> NoReturn:
    with open(os.environ["MEANINGGATE_GUARD_REPORT"], "a", encoding="ascii") as report:
        report.write(f"connect {address!r}\n")
    raise OSError("MEANINGGATE-CONNECT-GUARD")


socket.socket.connect = _record_then_refuse
socket.socket.connect_ex = _record_then_refuse
socket.create_connection = lambda address, *a, **k: _record_then_refuse(None, address)
```

The same `sitecustomize` also patches two functions to record and raise:

- `ModelClient.__init__`;
- `boto3.client`, when boto3 is imported.

An `atexit` hook writes whether `boto3` and `meaninggate.harnesses.transport` are in `sys.modules`.

**Check.**

- `NFR8.3`: under that environment, the real check reports "not resolvable" with no `connect`
  recorded. The control adds sentinel keys and reports `env`, with no `connect` recorded.
- **The disabling control** is a scratch child under the same guard with metadata enabled. It records
  at least one `connect` to `169.254.169.254`. That proves the environment's
  `AWS_EC2_METADATA_DISABLED` is what keeps the report empty, and that swallowing does not blind the
  guard.
- `NFR6.3`: `ModelAccessDenied`, and separately `ModelNotEnabled`, on the first call, each carrying
  `PROVIDER-TEXT-SENTINEL`. Each shows:
  - 1 transport invocation, and no sleep recorded;
  - the model and region on stdout;
  - the sentinel in no stream and no file;
  - exit 1, and no completion line.

  The control is a successful stub, which completes.
- `NFR6.2`: iteration 5 throttled once shows "retry 1", `retry_attempts` 1, a header of 23 and 20
  iterations. Throttled three times, it shows "error: throttled, retry 2", 20 iterations, and one error
  outcome in `C15`. The control is no throttle, which shows no "retry".
- `NFR3.3`: parametrised over every class in `typed_stage_errors()`, each raised by a stub stage. The
  stub verifier is called 0 times, there is no completion line, and the exit is 1.

**How the proof could fail.**

- A credential test on the ambient chain passes on a laptop and fails on this host, where the IAM role
  resolves. The environment built from nothing is the fix.
- A guard that raised without recording would pass the IMDS case for the wrong reason. The
  metadata-enabled control is what shows the recorder sees swallowed attempts.
- A parametrisation typed as a literal list could miss a class added to `BR2.9`. It is taken from
  `typed_stage_errors()` itself.

## `SD7` — Progress

**One reporter.** `progress.ProgressReporter(stream, profile, stage_total)` owns every progress byte.
Each other unit's `report_progress` is `False` (`BR4.5`).

- **A stage start is written and flushed before its work.** The line is `[n/N] <label>`, padded to the
  label column, with no newline and no leader dots.
- The finish appends `done  <summary>\n`. The summary is taken from values the stage returned.
- In append mode, one line is produced per stage. In inline mode, the in-flight part is rewritten with
  `\r`, and the finished form is left on screen.
- **An iteration is the same pattern.** Its started event writes `[5/6] Ungoverned harness, run k of 20`
  and flushes. That happens before the harness's first `invoke`, because U6 emits the event after its
  clock call and before `invoke` (`SD1` step 5).
- The finished event completes the line with one of `BR4.3`'s four outcomes, plus "retry n" when
  `retry_attempts` is above 0.
- The counter is the event's `ordinal`, which never advances on a retry.
- A stop completes any open line with a newline before the ErrorBlock prints.

**Four callbacks, one type.** Each is a bound method matching `IterationProgressCallback`:

| Callback | Passed to | Renders |
|---|---|---|
| `governed_iteration` | the governed harness, full run | "run k of 3", then "done" or "error: <class>" |
| `ungoverned_iteration` | the ungoverned harness | "run k of 20", then "done  23.1%", "done, no rate stated" or "error: <class>" |
| `scoring_question` | U7's `score_evaluation_set` | "[4/4] Scoring, question k of 49", then "done" or "error" |
| `scoring_harness_iteration` | the harness the scoring command builds | **no line of its own.** It keeps the latest finished event's `retry_attempts` and `error_class`, which annotate the open question line ("retry n", or "error: <class>" when U7's event carries no class) |

**The fourth callback is a recorded choice.** `NFR15.2` asks for the callback to go to both U7 and "the
governed harness it builds". `BR11.4` forbids the harness's "run k of 3" line during scoring. A harness
event rendered as a line would say "of 3", and doubled lines would break `NFR15.2`'s "exactly
`len(EVALUATION_SET)` lines". So U7's events own the line, and the harness's events only annotate it.
The annotation is also what names the class of a fatal model error on the open question line, because
U7's own event carries none.

**The long silences are stated, not claimed away (`NFR15.4`).** They are structurally accommodated: each
sits inside an announced line. None is shortened. Measured parts:

- the warehouse load, about 53 s;
- the gate, about 143 s;
- the whole six-rate command, which prints nothing for about 59 s (`AC1.2.4` leaves no room for a
  progress line);
- one iteration, which is bounded by `TURN_CEILING` (8) round trips, each of up to `MAX_ATTEMPTS` (3)
  attempts, each bounded only by botocore's 60 s connect and 60 s read defaults.

The README states all four, and a README test compares the constants by name with U2's `MAX_ATTEMPTS`,
U6's `TURN_CEILING`, and `botocore.config.Config()`'s defaults.

**Check.**

- `NFR15.1`: a stub stage blocks until the test has read `[2/6]`'s start line from the pipe. Stderr is
  empty.
- `NFR15.3`: a stub transport blocks until the test has read "run k of 20". A fatal stub on iteration 3
  shows "error: access_denied" for run 3, then `ERROR:`.
- `NFR15.2`: a scoring run with a stub harness gives exactly 49 per-question lines on stdout and an
  empty stderr. **Its control** drives the same path without the callback, in a test-only call, and gets
  0 lines. That is what W4 step 7 as written would have produced.
- Append mode: every iteration is exactly one line. Inline mode, in `SD11`'s pseudo-terminal test: the
  in-flight line rewrites, and finished lines stay.
- `NFR15.4`: a planted mismatched figure in a copy of the README fails the constants test.

**How the proof could fail.**

- A started line written but not flushed would sit in a buffer, and the blocking test would still see
  it only once the process exits. The test reads while the stub blocks, so an unflushed line fails.
- A count of lines taken on the pseudo-terminal would count rewrites. The exact-count assertions run on
  the piped path.

## `SD8` — Untrusted text and output portability

- **One neutraliser (`BR13.1`, decided `Q2`).** Model prose, ungoverned answers, the environment's model
  identifier, argument values echoed in an error, and a traceback all pass only through
  `render_untrusted`. That function neutralises, then asserts ASCII, then wraps. `assert_ascii` stays
  strict for project-authored text. This is `SD1` step 8. Executed at this stage:

  ```python
  elif ordinal < 0x20 or ordinal == 0x7F:
      out.append(f"\\x{ordinal:02x}")
  elif ordinal > 0xFFFF:
      out.append(f"\\U{ordinal:08x}")
  elif ordinal >= 0x80:
      out.append(f"\\u{ordinal:04x}")
  ```

  `"23.1% — ok ≈ 3× \x1b[2J \u009b 😀"` becomes
  `23.1% \u2014 ok \u2248 3\u00d7 \x1b[2J \u009b \U0001f600`, which is all ASCII. U+009B is the C1 CSI,
  which some terminals honour as an escape introducer. It is now neutralised along with C0.
- **Width (`BR13.2`).** `composer/text.py` wraps content to 76 columns, and detail lines at indent 14.
  A single token longer than the room left may run to 80, and one past 80 is split at 80.
- **Colour (`BR13.4`, `NFR14.3`).** SGR 32, 31, 36 and 2 are applied to the four tokens and the section
  rules only, and reset after every span, only when the profile has colour on.
  - `text.colour_span(kind, text)` is the only function that emits `\x1b[`.
  - Stripping SGR spans and `\r` rewrites from the pseudo-terminal output gives the piped bytes, at the
    same world.

**Check.**

- `NFR12.4`: stub prose carrying ESC `[2J` shows the visible `\x1b`, and no 0x1B byte appears except
  inside `BR13.4`'s spans. The control is a scratch rendering that bypasses `render_untrusted`, which
  the byte scan catches.
- `NFR14.2`: an em dash, `≈` and `×` in GOVERNED, in the shown UNGOVERNED run, and in the `BR10.5`
  diagnostic. The run completes and shows `\u2014`, `\u2248` and `\u00d7`. The control is
  project-authored `é`, which still raises.
- `NFR14.3`: an SGR scan asserts that every span wraps a token or a rule. Its control is a planted
  coloured detail line.

**How the proof could fail.** A byte scan that allowed every SGR would pass a coloured verdict word
inside a detail. The scan allows a span only around the exact token or rule text. A second escaping
routine in U9 would pass every test while splitting the one chokepoint. `SD9`'s scan forbids any call to
`neutralise` or `encode("ascii", ...)` in the runner.

## `SD9` — Structural confinement

One scanner module, `tests/runner/_scan.py`, reuses U8's `tests/verification/_static_scan.py`. It uses
`iter_modules`, `runtime_imports`, `sql_sites`, `broad_handlers`, `file_writes` and the whole-tree
walker with its `TYPE_CHECKING` rule, rather than writing a second walker. Each scan takes source text,
so a planted control goes through the same function as the real tree.

| Scan over `meaninggate/runner/**`, `meaninggate/__main__.py` and `meaninggate/six_definitions.py` | Rule | Flags | Planted control |
|---|---|---|---|
| no file read | `NFR6.4` | `open` in a read mode; `read_text`; `read_bytes`; an attribute call named `read`; `glob`, `iterdir`, `listdir`, `scandir`, `walk`; imports of `pickle`, `shelve`, `marshal`, `dbm`; `functools.cache` and `lru_cache` | `store.read()`, `Path("meaninggate-output/runs").iterdir()` |
| no SQL | `BR2.12` | U8's `sql_sites`, and a runtime `import duckdb` | a planted `c.execute(q)` |
| one client constructor | `BR2.3` | `ModelClient(`, `BedrockConverseTransport(`, any `boto3` name | a planted `ModelClient(cfg)` |
| one broad handler | `NFR3.3` | U8's `broad_handlers`. **Exactly one hit, in `entry.py`** | a planted second handler in a scratch module |
| no computed statistic | `NFR5.1` | `max`, `min`, `sum`, `statistics.*`, or a `/` or `//` applied to `.numerator`, `.denominator`, `.value` or a `C15` statistic field | `max(r.numerator for r in records)` |
| no count literal | `NFR6.1` | integer constants 23, 20 and 3 in a count role: a keyword `expected_model_call_count`, `iteration_count` or `run_count`, or an arithmetic operand | `expected_model_call_count=23` |
| no bound-term literal | `NFR3.1` | a string constant equal to seed 7's bound cohort or policy identifier | `"NC0002"` |
| composer imports | `BR2.11` | any import under `composer/` that is neither `meaninggate.foundations.output_vocabulary` nor `meaninggate.runner.composer.*` | `from meaninggate.harnesses import present` |
| one neutraliser | `SD8` | calls to `neutralise`, `.encode("ascii"`, or `unicodedata` | `text.encode("ascii", "replace")` |
| known origins | `NFR11.1` | an import outside the standard library, `meaninggate`, `pytest`, and a pinned distribution. This also covers `tests/runner/**` | `import requests` |

**The in-process half.**

- `NFR6.1`: patching `UNGOVERNED_ITERATION_COUNT` to 21 makes the header state 24.
- `NFR13.3`: a fresh interpreter, with sockets, `ModelClient` construction and `time.time` patched to
  raise, imports `meaninggate.runner`, `meaninggate.six_definitions` and `meaninggate.__main__`. No file
  appears. The control is a scratch module that calls `main()` at import, which is caught.
- `__main__.py` holds nothing beyond its imports and the `if __name__ == "__main__":` call. That is
  asserted by AST.
- **U8's own literals (`NFR13.4`, `BR15.6`)** are updated in the same change that adds the runner:
  - `V12` and `V20`, by the number of runner modules, measured from disk after step 5's 59;
  - `V22`'s closure literal, if it moves;
  - a register entry for each new exception class: `ArgumentsRefused`, `StartRefused`,
    `VerificationReportRefused`, and any other class the tree holds.

  U8's `V20` then bites in both directions for the first time. Its reverse half, "every importer of the
  ungoverned harness lies in `meaninggate/runner/`", stops being vacuous.

**Check.** Every scan has the control in the table, fed as source text. Each control is repeated inside
a function body, and inside an `if TYPE_CHECKING: ... else:` branch, where it must still be flagged.

**How the proof could fail.**

- A second walker written for U9 could drift from U8's scope rules. Reusing U8's module keeps one
  walker.
- A literal-23 scan that flagged every 23 would flag an unrelated width. It is scoped to count roles,
  and the in-process patch is the scan-independent half.

## `SD10` — Persisted-file integrity

- **No JSON float (`NFR1.3`, `D6`).** U9 hands every writer integers and strings only.
  `ModelAccessSettings.__post_init__` refuses a temperature that is not a `str`. The test scan parses
  every persisted file with a hook that raises. It was executed at this stage: `"0.7"` and `"4.2"`,
  which are strings, pass, and `0.7` and `1e3` are refused.

  ```python
  def refuse_float(text: str) -> float:
      raise PersistedFloat(text)


  def assert_no_json_float(line: str) -> None:
      json.loads(line, parse_float=refuse_float)  # each .jsonl line; each .json whole
  ```

- **Every written file is named (`NFR4.2`, `BR12.3`).** The record pointer names the run record, and a
  line in VERIFICATION names the manifest. The scoring section names both scoring files. U7's
  `.refusal-evaluation-results.json.<pid>.tmp` is renamed by `os.replace` before the command ends, so it
  never persists.
- **No environment value leaks (`NFR12.2`).** The header shows the model identifier, the temperature and
  the region, and nothing else from the environment. No exception message from botocore is printed:
  `SD1` step 4 keeps only the class name.

**Check.**

- `NFR1.3`: the scan runs over every file under the output root after the shared fixture run, and after
  a stubbed full run. Its control is a planted file holding `0.7`.
- `NFR4.2`: every path under the output root appears in stdout. The control is a planted extra file,
  reported as unnamed.
- `NFR12.2`: a stubbed full run, and a preflight refusal, with sentinel `AWS_ACCESS_KEY_ID`,
  `AWS_SECRET_ACCESS_KEY` and `AWS_SESSION_TOKEN`. No sentinel appears in stdout, stderr or any file.
  The scanner's control is a scratch file with one planted.

**How the proof could fail.** A regular-expression float scan would flag the version strings and miss
nothing useful, which is why `D6` rejects it. A "files named" check that listed only the run directory
would miss the scoring files at the root. It walks the whole output root.

## `SD11` — Test-run independence and cost

- **Every Python child uses `-B`, and every pytest child uses `-p no:cacheprovider`.** Each has its own
  `tmp_path` working directory, so no two tests share an output root. `tests/runner/_guard.py` builds
  every guarded child's environment, as in `SD6` (`NFR13.1`, `NFR13.2`).
- **One shared default world (`BR15.1`, decided `Q10`).** It is a module-scoped fixture in
  `tests/runner/test_default_world.py`. It runs `python -B -m meaninggate --model-free` once, under the
  guard, on the default world. That module also holds everything else that needs the default world:
  - `NFR1.1`: the manifest bytes equal U3's `serialize` of a fresh `generate` in a separate interpreter.
    The control is seed 8.
  - `NFR1.2`: `python -B -m meaninggate.six_definitions` runs once, as a subprocess. Its SIX
    DEFINITIONS block equals the fixture's byte for byte. The run-specific scan's control is the planted
    `run-20260928T000000Z-s7`.
  - The `NFR1.3` and `NFR4.2` scans over the fixture's output.
- **Check 61's child deselects that module** (`SD1` step 6). `NFR9.8`'s collection test shows the module
  absent from the child's selection and present in the parent's.
- **U8's register never names a control behind that fixture.** U8's "cheapest control" rule
  (verification `SD6`) applies to U9's new register entries too.
- **The pseudo-terminal path (`D2`, decided `Q3`).** A child is started under `pty.openpty()`, with
  stdout on the replica side and stderr on a pipe. It runs
  `run_command(["--model-free"], claim_count_for_tests=300)` through `python -B -c`. That keyword is on
  `run_command` only, and no parser option reaches it, so `BR1.3` holds. The test strips SGR spans and
  `\r` rewrites, and compares the result with a piped run at 300 claims. `TERM` and `NO_COLOR` are set
  per case.
- **Stubbed runs are cheap.** `RunnerDependencies` holds the seams tests replace: the generator, the
  warehouse factory, the gate, the harness factories, the verifier functions, the scoring function, the
  credential check, the model-client factory, the clock, the environment mapping and the stream. So
  `NFR3.3`'s parametrised stops need no world at all. Stubbed full runs share one module-scoped
  300-claim world.
- **Live calls (`NFR8.4`, `BR15.7`).** Any U9 test that constructs a real client carries `live_model`.

**Check.**

- `NFR8.1`: the guard's controls. A scratch child that connects a socket inside a `try`/`except
  OSError: pass` is still recorded. So is one that constructs a `ModelClient`.
- `NFR8.4`: a collection test. Every U9 test that constructs a real client is absent by default and
  present under `-m live_model`.
- `NFR13.1`: a reverse-order run of `tests/runner/` in a fresh interpreter, plus both seeds of
  `tests/order_independence.py`, at code generation.
- `NFR13.2`: a scan of every subprocess argument list in `tests/runner/`. The repository root's listing
  is recorded before and after one default pass, and neither `meaninggate-output/` nor
  `meaninggate-warehouse/` appears.

**How the proof could fail.**

- A default-world test outside that module would be paid twice, once in the parent and once in check
  61's child. The collection test pins the module by node ID.
- A pseudo-terminal test with `isatty` patched in-process never runs `C1`'s resolution in the process
  that makes the decision, which is `D2`'s rejected option.

## `SD12` — Clone-and-run, and measured figures

**`D9`, executed at code generation.** The steps are:

1. `git clone` of the Bolt's committed head into `/tmp/<dir>`. That is a commit, not the working tree:
   an uncommitted module fails the check, and that is its control.
2. `python -m venv .venv` with the interpreter under test.
3. `.venv/bin/pip install -r requirements.txt`, with `PIP_CACHE_DIR` set to a new empty directory.
4. With `PYTHONDONTWRITEBYTECODE=1`, run `python -m meaninggate --model-free`, then
   `python -m meaninggate.six_definitions`.
5. Each must exit 0 and print its headings, and neither may use a model, credentials or the network
   beyond pip's own fetch.
6. The installed-set check (`SD1` step 12) runs in the same venv.

This runs on **3.12.13**, at `~/.local/bin/python3.12`, and on **3.11.15**. 3.11.15 is
fetched with `UV_PYTHON_INSTALL_DIR` under `/tmp`, and the `python3.11` launcher that `uv` places in
`~/.local/bin/` is removed afterwards (measured at NFR requirements).

The code summary records each command line, its exit status, its wall time and the interpreter.
`NFR10.2`'s default selection is run on the 3.11.15 clone as well, and recorded.

**`AC1.2.4`'s protocol (`NFR9.6`, review R-1, decided `Q4` option A).** It is run by
`tests/runner/release_measurements.py`, which pytest does not collect (`D8`):

1. In the 3.12.13 clean-clone venv, with `PYTHONDONTWRITEBYTECODE=1`.
2. Three consecutive runs of `python -m meaninggate.six_definitions`.
3. Each is timed by `time.monotonic()`, before `subprocess.run` starts and after it exits.
4. All three figures, and the maximum, are recorded in the code summary **before the Bolt is marked
   done**.
5. **If the maximum is over 60.0 s, code generation stops and puts the finding to the human before
   closing the Bolt.** It does not shrink the world (`AC1.2.3`), and it does not amend `AC1.2.4`.
6. The same is measured on 3.11.15 and recorded. That figure does not bind.

No timing assertion enters the suite. The suite asserts that the output fits 24 lines of 80 columns.

- The measured margin before U9 was 0.5–1.3 s.
- `SD1` step 11's prototype load measured 53.0 s, in line with that.
- The one lever that changes no requirement is `SD2`'s import discipline on the six-rate path.

**README figures, measured and never copied (`NFR9.7`, `BR14.5`).** After U9's tests land, on the
3.12.13 clean clone, cache-free, the script measures:

- the default test command, `python -m pytest` under `PYTHONDONTWRITEBYTECODE=1` with
  `-p no:cacheprovider`, as the documented form;
- `tests/order_independence.py`, with seeds 1729 and 90210;
- the model-free full path's parts.

Each figure is written into the README rounded, and stated as that machine's, with its interpreter. The
raw seconds go into the code summary.

The header's range, `EXPECTED_DURATION_MINUTES`, is one literal in `runner/demonstration_run.py`. It is
the measured model-free parts plus a per-call allowance, and that allowance is labelled unmeasured in
the README, because the live `L1` has never run. A README test asserts the README states the literal's
figures by name.

**The README install line (`NFR9.2`)** states "Python 3.11 or newer", and gives
`python3 -m venv .venv`. That command works with either interpreter.

**Check.**

- `NFR9.1`: the `D9` record on both interpreters, and the uncommitted-module control.
- `NFR9.2`: the README test. Its control is a planted copy of today's README, which carries
  `python3.12 -m venv .venv` as its only interpreter.
- `NFR9.6`: three figures and a maximum, recorded before the gate.
- `NFR9.7`: the README test fails if 663 s, "about 11 minutes" or 1,315.5 s survive.
- `NFR10.2`: 3.11.15's default selection is recorded green.

**How the proof could fail.**

- A clone of the working tree would carry untracked files and pass for the wrong reason. `git clone`
  of the commit is the discipline.
- A warm pip cache would hide a missing wheel. The dedicated empty cache is the control.
- A single timing run would hide variance. Three runs and the maximum are the rule.

## Owed to other units, carried forward

| Owed by | Assertion or change | Origin |
|---|---|---|
| U8 | `SD1` steps 1–3: `read_spread`, the reader exports, per-expectation counts on a clean row only, and `C15` amendment 5 | `BR16.2`, `Q7`, `Q8` |
| U8 | `V12`, `V20` and `V22`'s literals, and register entries for U9's exception classes, updated with the runner | `BR15.6`, `NFR13.4` |
| U6 | `SD1` steps 4–6: `resolve_credential_source`, `harnesses/progress.py` and both callbacks, and check 61's deselection | `BR16.2`, `Q6`, `Q10` |
| U6 | Botocore's connect and read timeouts stay at 60 s. U9 states the bound (`SD7`) | `NFR15.4` |
| U6 | `L1` opens two connections to one file at once, and DuckDB refuses that. Recorded, not applied | functional-spec |
| U7 | `SD1` step 7: `progress_callback` on `score_evaluation_set` | `BR16.2`, `Q6`, `NFR15.2` |
| U2 | `SD1` steps 8–10: the `\uXXXX` neutraliser, `progress_mode` with `TERM=dumb`, and the three renderers | `BR16.2`, `Q2`, `Q5` |
| U2 | A float guard in `RunRecordStore`. Recommended, not applied. U9 guards its own boundary (`SD10`) | `NFR1.3` |
| U3 | `SD1` step 11: the batched load, and check 32 amended in the same change | `BR16.2`, `Q3` |
| U1 | `SD1` step 12: the two pins, the header, and the installed-set check | `NFR11.2`, `Q1` |
| U1 | Consider mypy's `python_version` at the floor. Until then, `--python-version 3.11` is run explicitly | `NFR10.1` |
| U9's functional design (`entities.md`) | `PreflightRefusal` gains `model_setting_invalid` and `scoring_results_exist` (review R-3), and `warehouse_file_exists` (this stage, for `NFR9.9`). The catalogue has nine kinds, owned by `runner/refusals.py` | `NFR9.4`, `NFR4.5`, `NFR9.9` |
| U9's functional design (`functional-spec.md`) | W1 step 4 binds before the manifest is written. W4 generates and binds before the record claim. W4 step 7 passes `progress_callback`. `NFR9.5` and `NFR15.2` supersede the text where they differ | `SD2`, FD review R-1 |
| User Stories | `AC9.2.2` and `AC3.2.5` wording, carried from `BR16.1`. `AC1.2.4` is not amended | `BR16.1` |

## Sources

- `../nfr-requirements/security-requirements.md`: `NFR1.1`–`NFR15.4`, 53 in all, extracted mechanically,
  plus the Owed table and the measurements of 2026-09-28.
- `../nfr-requirements/tech-stack-decisions.md` (`D1`–`D11`), and `nfr-requirements-questions.md`.
  **`Q1`–`Q4` were decided on 2026-09-29**, each with option A. The frozen tech-stack Sources line that
  calls them open is review-01 R-2's finding, noted here and not edited.
- `../nfr-requirements/reviews/review-01.md` (R-1, R-2, R-3).
- `../functional-design/rules.md` (111 rules, counted); `functional-spec.md` (W1–W7, S1–S2);
  `entities.md`; `functional-design-questions.md` (`Q1`–`Q12`, all decided, none reopened);
  `reviews/review-01.md` (R-1, R-2).
- `<record>/inception/contract-design/contract-summary.md`: `C1` as amended (four changes), `C13`, `C14`,
  `C15` as amended (amendments 1–5), `C16`, and `C17`.
- `<record>/inception/refined-mockups/mockups.md` § 3, § 4, § 9–§ 11, and `interaction-spec.md`
  § ProgressReporter and § Composition.
- `<record>/construction/verification/nfr-design/`: the structure mirrored here, and its scanner.
- `aidlc/spaces/default/memory/team.md` and `project.md`: Testing Posture, Code Style, Deployment,
  Forbidden, Mandated and Corrections.
- **Built source read at `1b68411`**, in a clean clone:
  - `meaninggate/verification/__init__.py`, `reference_shape.py`, `evaluation_results.py`,
    `distribution.py`, `verifier.py`, `request.py`;
  - `meaninggate/harnesses/__init__.py`, `transport.py`, `governed.py`, `ungoverned.py`,
    `governed_terms.py`, `presentation.py`;
  - `meaninggate/refusal_evaluation/scoring.py`, `results.py`, `evaluation_set.py`;
  - `meaninggate/foundations/output_vocabulary.py`, `run_record.py`, `model_client.py`;
  - `meaninggate/synthetic_data/warehouse.py`, `generator.py`, `manifest.py`, `records.py`;
  - `meaninggate/ontology/gate.py`, `meaninggate/semantic_layer/executor.py`;
  - `tests/verification/test_structure.py`, `_static_scan.py`, `negative_control_register.py`;
  - `tests/harnesses/test_determinism.py`, `tests/synthetic_data/test_warehouse.py`,
    `tests/foundations/test_output_vocabulary.py`, `tests/test_packaging.py`;
  - `requirements.txt`, `pyproject.toml`, `.gitignore`, `README.md`.
- **Executed under `/tmp/u9nd/`**, with `PYTHONDONTWRITEBYTECODE=1` and `-B`, in a clean clone and a
  venv on 3.12.13:
  - U8's `sql_sites` and `fixed_text_violations` over today's `warehouse.py`, which gave 5 and 4 and
    `[]`;
  - the same over the batched prototype, which gave 5 and 4 and `[]`;
  - U3's check 32 against the prototype, which failed with `SQL built by Name`;
  - the seed-7 load: 39,903 rows, 53.0 s batched against 84.5 s, with equal digests;
  - the credential chain under five environments;
  - socket recording at construction and at `connect`: urllib3's IPv6 probe, and 2 attempts against 0
    to `169.254.169.254`;
  - `--deselect` of an absent path under pytest 9.1.1, which returned 0;
  - `len(EVALUATION_SET)`, which is 49;
  - every Python snippet in this document, run with `exec` and exercised against the planted values
    stated.

## Assumptions & Open Questions

- **No question is open.** The five recorded choices are these:
  - `SD1` step 5 places the event type in U6;
  - `SD1` step 11 amends U3's check 32 rather than `V26`'s count literal;
  - `SD2` binds before writing and checks before claiming;
  - `SD4` adds a ninth refusal kind;
  - `SD7` gives the scoring harness an annotating callback.

  Each follows from a decided answer or a frozen requirement.
- **`SD1`'s order is U8, U6, U7, U2, U3, U1.** The Owed table's "made first" for U1's pins is read as
  "before any runner module", which is `BR16.2`'s sense.
- **The 60 s margin is one machine's**, and it was measured before U9's composition existed. A maximum
  over 60.0 s is a finding for the human at the code-generation gate.
- **`D9` needs a commit.** The clean-clone check clones the Bolt's committed head. It runs once the
  workflow's Bolt rules have produced that commit, and before the gate.
- **`KeyboardInterrupt` exits 1**, because the register is closed at `{0, 1, 2}`. SIGTERM and SIGKILL
  can leave a warehouse file under the ignored directory. That is accommodated, not mitigated.
- **The warehouse claim leaves one residual race**: two invocations with one identifier, meaning the
  same seed in the same second. The second to claim is refused.
- **The evaluation subsection reads `C14` a second time**, through U8's reader, after verification.
  A scoring run finishing between the two reads could change the file. Scoring runs are serialised by
  the record claim, so this needs a concurrent scoring run beside a full run. It is recorded, and not
  engineered further.
- **`BR8.3`'s cross-check is a drift guard, not independent evidence** (`SD2`).
