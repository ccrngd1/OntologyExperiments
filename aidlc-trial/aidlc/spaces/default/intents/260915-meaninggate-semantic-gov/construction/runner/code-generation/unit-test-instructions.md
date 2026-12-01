# Unit Test Instructions — unit `runner`

This unit's tests live in fifteen test modules under `tests/runner/`. Fourteen are default-path modules
and hold checks `R1`–`R81`. The fifteenth, `test_live.py`, holds `RL1` and `RL2`, which are opt-in and
never part of the default run. Group L (`R82`–`R96`) changes other units' test files, and those tests
live there. Changed checks keep their own unit's numbers: U3's check 32, U6's check 61, U8's `V12`,
`V20`, `V21`, `V22`, `V71` and `V82`, and U7's `E31`.

**Read this first.** This unit is the front door, and its failure mode is output that says more than the
checks proved. Examples:

- a test that merges stdout and stderr, and credits stderr text to stdout;
- a guard that raises on `connect` without recording it, so botocore's swallowed attempt looks like "no
  credentials";
- a pseudo-terminal test that patches `isatty` in-process;
- a line count taken on the terminal path, which counts rewrites;
- a failing-first test written after its change, which was never seen failing;
- a tally cross-check presented as proof, when it cannot fail against U8's built report.

For every test below, answer one question before writing it: *what implementation would make this pass
while the property is false?* If none would, the test is vacuous. `cicd-pipeline.md` names the negative
control for each check, and the test must carry it, fed through the same function as the real subject.

## Framework and configuration

- `pytest` 9.1.1, pinned exactly in `requirements.txt` and configured in `pyproject.toml`.
  - `testpaths = ["tests"]` already collects `tests/runner/`.
  - `python_files = ["test_*.py"]` keeps `_support.py`, `_guard.py`, `_scan.py` and
    `release_measurements.py` uncollected.
  - `addopts = "-ra -m 'not live_model'"` already excludes `RL1` and `RL2`.
  - No marker and no configuration change is needed. `pyproject.toml` is unchanged.
- Python 3.12.13 in the project virtual environment, `.venv/`. The floor is 3.11, and 3.11.15 is used only
  from `/tmp/u9cg/uv-python`, fetched with `uv python install --no-bin`.
- Keep every cache out of the workspace. `.ruff_cache`, `.mypy_cache` and `.pytest_cache` are **not**
  gitignored, and `meaninggate-output/` is deliberately not ignored either.
  - `-p no:cacheprovider` for pytest, and `--basetemp` under `tmp_path` for every pytest child;
  - `--no-cache` for ruff;
  - `--cache-dir /tmp/u9cg/mypy-cache` for mypy;
  - `-B` and `PYTHONDONTWRITEBYTECODE=1` for every interpreter run;
  - every child's `cwd` is a `tmp_path` value, never the repository root (`R76`).

## How to run this unit's tests

The unit-scoped command, runnable from plan step 17. On the empty directory it collects zero and exits 5:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider -rA tests/runner/
```

**`SD1`'s twelve steps (plan steps 3–14).** Each failing-first test runs alone first, by node ID, then its
green-after suites:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider -rA <node id>
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider tests/verification/
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider tests/harnesses/ tests/refusal_evaluation/ tests/verification/
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider tests/foundations/
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider --ignore=tests/foundations
```

| Step | Green after |
|---|---|
| 1–3 (U8) | `tests/verification/` |
| 4, 5 (U6) | `tests/harnesses/` (check 61 included), `tests/refusal_evaluation/`, `tests/verification/` |
| 6 (U6) | `tests/harnesses/` |
| 7 (U7) | `tests/refusal_evaluation/`, `tests/verification/` |
| 8, 9 (U2) | the whole default selection |
| 10 (U2) | `tests/foundations/`, once per sub-step |
| 11 (U3) | every suite except `tests/foundations/` |
| 12 (U1) | `tests/test_packaging.py` on both interpreters, then the whole default selection on 3.12.13 |

`SD1` step 12's failing-first run is on the pre-pins 3.11.15 venv, from the workspace:

```bash
PYTHONDONTWRITEBYTECODE=1 /tmp/u9cg/pre311/.venv/bin/python -B -m pytest -p no:cacheprovider -rA \
  tests/test_packaging.py::test_installed_distributions_equal_the_pins
```

**The whole default selection**, the hard stop at plan step 16, and again at steps 29 and 35:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider
.venv/bin/ruff check --no-cache .
.venv/bin/ruff format --no-cache --check .
.venv/bin/mypy --cache-dir /tmp/u9cg/mypy-cache
.venv/bin/mypy --python-version 3.11 --cache-dir /tmp/u9cg/mypy-cache meaninggate/   # CG2
```

**`CG4`**, at plan step 30. A reverse-order run of `tests/runner/test_*.py` in a fresh `-B` interpreter,
with the files listed in reverse, then the order command, about 35 minutes:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider <tests/runner/test_*.py, reversed>
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B tests/order_independence.py
```

**The clean clone (`CG6`) and the budget (`CG3`)**, after the human's commit. Each runs from the clone as
its working directory:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider --durations=0
```

**`CG7` and `CG8`**, never collected:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B tests/runner/release_measurements.py
```

**The opt-in live checks** need model access, the three `MEANINGGATE_*` settings, AWS credentials and
spend. They are never run by default, and never at this stage:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest tests/runner/test_live.py -m live_model -p no:cacheprovider
```

**Phase 5, loop-back 1 (plan steps 47–59).** Each step's failing-first test runs alone first, by node ID,
using the same command shape as `SD1`'s. Then come its green-after suites:

| Step | Green after |
|---|---|
| 48 (U2) | `tests/foundations/` |
| 49 (U6) | `tests/harnesses/`, `tests/foundations/` |
| 50 (U2, U6, U7, U8) | `tests/foundations/`, `tests/harnesses/`, `tests/refusal_evaluation/`, `tests/verification/` |
| 51 (U9) | `tests/runner/` |
| 52 (U9) | `tests/runner/`, `tests/verification/` |
| 53 (U6, U9) | `tests/harnesses/`, `tests/runner/`, `tests/verification/`, `tests/ontology/` |
| 54, 55 | `tests/runner/`, and `tests/synthetic_data/` if step 55 adds a test |
| 56 | `tests/runner/test_readme.py` |
| 57 | the whole default selection, `ruff`, `mypy` on both versions, as above |

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider tests/foundations/ tests/harnesses/ tests/refusal_evaluation/ tests/verification/
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider tests/runner/ tests/ontology/
```

**The live re-run after the human's commit** belongs to Build and Test, not to this stage. It runs from
a clean clone under `/tmp`, so the run's output files never enter the workspace. It needs AWS credentials
and spend, and the two refusal-evaluation scoring nodes stay out:

```bash
MEANINGGATE_MODEL_IDENTIFIER=global.anthropic.claude-opus-5-5 MEANINGGATE_MODEL_REGION=us-east-1 \
MEANINGGATE_MODEL_TEMPERATURE=unset .venv/bin/python -B -m meaninggate
MEANINGGATE_MODEL_IDENTIFIER=global.anthropic.claude-opus-5-5 MEANINGGATE_MODEL_REGION=us-east-1 \
MEANINGGATE_MODEL_TEMPERATURE=unset PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest \
  -p no:cacheprovider -m live_model -k "not scoring_run"
```

## Coverage

**There is no numeric coverage gate**, per `team.md`. Line coverage for `meaninggate/runner/` is reported
as a figure in `code-summary.md`. `coverage` is not pinned, so the figure comes from a standard-library
`sys.monitoring` script under `/tmp/u9cg/`, outside the workspace. The bar is:

- each of `R1`–`R96` passes, and each `SD1` failing-first test was seen failing for its stated reason;
- each negative control fails when its property is broken, and the one-time failing run is recorded;
- every earlier unit stays green (`R96`).

## Mocking and stubbing

- **No model, no credentials, no network in the default selection.** Every default-path test except
  `test_default_world.py` runs again inside check 61's child, with sockets refused.
- **`RunnerDependencies` stubs** replace the generator, the warehouse factory, the gate, the harness
  factories, the verifier functions, the scoring function, the credential check, the model-client factory,
  the clock, the environment mapping and the stream. `R39`'s parametrised stops need no world at all.
- **Stub transports**: counting (`R15`, `R16`, `R17`), throttling once and three times (`R41`, `R46`),
  fatal with `PROVIDER-TEXT-SENTINEL` (`R40`), and blocking until the test has read a line (`R43`,
  `R44`).
- **Stub harnesses** return three answers with distinct sentinel prose (`R21`), twenty-three iterations
  (`R23`), and answers with twelve distinct reference-entry sentinels (`R31`).
- **A stub verifier** records the request (`R22`), and reads the record with U2's store when it is called
  (`R23`).
- **The injected clock** fixes the invocation identifier `run-<UTC basic>-s<seed>`, so a pre-created file
  is known to sit at the claimed path (`R15`–`R17`).
- **Planted reports** give every exit reason and its neighbour (`R25`), the shape, tally and class-sum
  refusals (`R26`), reordered rows (`R27`), expected values 7 and 9.5 (`R28`), and four world pairs
  (`R29`).
- **Planted files**: U7's committed `tests/refusal_evaluation/fixtures/refusal-evaluation-results.json`,
  copied to the output root (`R30`); a planted `run-` file (`R30`'s control); a planted `0.7` (`R67`); a
  planted extra file (`R68`); planted sentinel credentials (`R69`).
- **Guarded children** (`R10`, `R11`, `R13`, `R51`, `R63`, `R70`–`R73`) run under `_guard.py`'s
  environment, built from nothing, with `AWS_EC2_METADATA_DISABLED=true`. The guard **records** every
  `connect`, `connect_ex` and `create_connection`, `ModelClient.__init__` and `boto3.client` before it
  raises. It records `connect` and not socket construction, because urllib3's IPv6 probe constructs a
  socket at import.
- **The real credential check** is only ever tested under that guard (`R10`, `R11`). A test on the
  ambient chain would resolve this host's IAM role through instance metadata.
- **The pseudo-terminal** (`R51`, `R52`) is a real `pty.openpty()` pair, with stdout on the replica side
  and stderr on a pipe. `isatty` is never patched.
- **Planted source text** for every scan goes through `_scan.py`, built on U8's `_static_scan.py`, and is
  planted three times: at module level, in a function body, and in an `if TYPE_CHECKING: ... else:`
  branch. Nothing is ever written into `meaninggate/`.
- **Planted README copies** (`R77`–`R81`): today's README, and copies with one clause broken.
- **Scratch repositories** (`R19`) hold a byte copy of `.gitignore`, with `GIT_CONFIG_GLOBAL=/dev/null` and
  `GIT_CONFIG_NOSYSTEM=1`. Nothing runs a git write verb against the real repository.

## Test data

- **The default 20,000-claim world at seed 7 appears only in `test_default_world.py`**, in one
  module-scoped fixture run as a child, and in `R72`'s one six-rate child. Check 61's child deselects the
  module.
- **Stubbed full runs share one module-scoped 300-claim world**, built by U3's generator.
- **`R51`'s two children run the model-free command at 300 claims**, through `run_command`'s keyword-only
  `claim_count_for_tests`, which no parser option reaches.
- **Seed 7 binds** cohort `NC0002` and policy `UMP0002`. Seeds 2, 5, 11 and 42 bind nothing, and `R24`
  uses one of them for `seed_binds_no_governed_term`. `R22` compares seed 7 with seed 11 through stubbed
  binding.
- **Invented identifiers only**, and sentinel credentials are assembled at run time from parts, so no
  source file carries a credential-shaped literal.
- **`R59`'s literals are taken at test time** from `bind_governed_terms` on a seed-7 world, never typed in.

## Test functions, by module and check

Every check from `R1` to `R81` appears once in `tests/runner/`, plus one function for the default-world
half of `R67` and `R68`. The names below are the node names the code summary records.

### `test_command_line.py` — `R1`–`R6`

| Check | Test |
|---|---|
| R1 | `test_help_goes_to_stdout_and_states_the_exit_register` |
| R2 | `test_every_argument_error_goes_to_stdout_and_exits_one` (parametrized: six argument errors) |
| R3 | `test_a_stock_parser_fails_the_stream_predicate` |
| R4 | `test_the_parser_raises_and_prints_nothing` |
| R5 | `test_a_closed_stdout_stops_the_run_cleanly` |
| R6 | `test_no_option_reaches_the_claim_count` |

### `test_preflight.py` — `R7`–`R14`

| Check | Test |
|---|---|
| R7 | `test_settings_patterns_are_matched_in_full` |
| R8 | `test_a_missing_or_malformed_identifier_refuses_before_stage_one` |
| R9 | `test_no_resolvable_credential_refuses_before_stage_one` |
| R10 | `test_the_real_credential_check_resolves_nothing_under_the_guard` |
| R11 | `test_instance_metadata_is_what_keeps_the_guard_report_empty` |
| R12 | `test_model_free_commands_read_no_meaninggate_setting` |
| R13 | `test_a_pre_claim_refusal_writes_nothing` (parametrized: every `R2` argument error and seven refusal kinds) |
| R14 | `test_the_refusal_catalogue_is_closed_at_nine_kinds` |

### `test_output_files.py` — `R15`–`R20`

| Check | Test |
|---|---|
| R15 | `test_nothing_under_the_output_root_is_overwritten` (parametrized: three refusals and the proceeding case) |
| R16 | `test_a_results_file_appearing_after_the_record_claim_is_refused` |
| R17 | `test_warehouse_file_exists_fires_after_the_claims_and_leaves_them_exact` |
| R18 | `test_the_warehouse_never_outlives_its_invocation` |
| R19 | `test_output_stays_visible_to_git_and_the_warehouse_stays_ignored` |
| R20 | `test_the_only_deletion_is_the_claimed_warehouse` |

### `test_sequencing.py` — `R21`–`R24`, `R38`

| Check | Test |
|---|---|
| R21 | `test_the_three_governed_answers_reach_the_request_unmodified_and_in_order` |
| R22 | `test_the_verification_request_holds_the_runs_own_values` (parametrized: seeds 7 and 11) |
| R23 | `test_the_completion_is_appended_before_verification_from_return_values` |
| R24 | `test_binding_happens_before_any_write` |
| R38 | `test_without_model_access_there_is_no_fallback` |

### `test_exit_register.py` — `R25`, `R26`, `R28`

| Check | Test |
|---|---|
| R25 | `test_each_exit_reason_has_one_planted_report_and_its_control` (parametrized: one case per reason) |
| R26 | `test_report_shape_and_class_sum_refusals_and_the_failed_count_drift_guard`. Its docstring states that the `BR8.3` row is a drift guard, not independent evidence |
| R28 | `test_the_exit_two_note_states_the_reports_expectation` |

### `test_composition.py` — `R27`, `R29`–`R36`, `R47`–`R50`

| Check | Test |
|---|---|
| R27 | `test_verdict_cells_come_from_rows_found_by_check_identifier` |
| R29 | `test_the_canonical_correctness_line_needs_matching_worlds` (parametrized: four cases) |
| R30 | `test_a_fixture_identifier_is_never_rendered` |
| R31 | `test_the_reference_block_prints_every_field` |
| R32 | `test_an_undefined_record_renders_in_words` |
| R33 | `test_the_one_ungoverned_run_shown_is_chosen_by_position` |
| R34 | `test_figures_print_as_presented` |
| R35 | `test_every_verification_report_field_has_its_line` |
| R36 | `test_the_header_call_count_is_read_from_the_harnesses` |
| R47 | `test_control_characters_never_reach_the_terminal` |
| R48 | `test_non_ascii_model_prose_is_rendered_not_fatal` |
| R49 | `test_colour_is_on_tokens_and_rules_only` |
| R50 | `test_the_portability_predicate_flags_width_and_non_ascii`. The predicate itself, `assert_portable_capture`, lives in `_support.py` and is applied to every capture in the suite |

### `test_scoring.py` — `R37`

| Check | Test |
|---|---|
| R37 | `test_the_scoring_header_describes_the_evaluation_set` |

### `test_failure_paths.py` — `R39`–`R42`

| Check | Test |
|---|---|
| R39 | `test_a_typed_stage_error_stops_the_run` (parametrized over `stops.typed_stage_errors()` itself) |
| R40 | `test_access_denied_and_model_not_enabled_fail_closed_and_fast` (parametrized: the two classes) |
| R41 | `test_a_throttle_is_visible_and_bounded` |
| R42 | `test_the_last_resort_handler_never_continues` |

### `test_progress.py` — `R43`–`R46`

| Check | Test |
|---|---|
| R43 | `test_a_stage_start_is_flushed_before_its_work` |
| R44 | `test_an_iteration_line_is_written_before_its_first_model_call` |
| R45 | `test_the_scoring_run_prints_one_line_per_question` |
| R46 | `test_append_mode_gives_one_line_per_iteration_and_a_retry_keeps_its_ordinal` |

### `test_terminal_path.py` — `R51`, `R52`

| Check | Test |
|---|---|
| R51 | `test_the_terminal_and_piped_paths_agree_at_three_hundred_claims` |
| R52 | `test_with_colour_off_no_sgr_byte_appears` (parametrized: pipe, `NO_COLOR`, `TERM=dumb`, `--color never`) |

### `test_structure.py` — `R53`–`R64`, `R66`, `R73`–`R76`

| Check | Test |
|---|---|
| R53 | `test_the_runner_reads_no_file` |
| R54 | `test_the_runner_holds_no_sql_and_imports_no_driver` |
| R55 | `test_one_client_constructor` |
| R56 | `test_exactly_one_broad_handler_in_entry` |
| R57 | `test_the_runner_computes_no_statistic` |
| R58 | `test_no_count_literal_in_a_count_role` |
| R59 | `test_no_bound_governed_term_literal` |
| R60 | `test_the_composer_imports_only_the_vocabulary_and_itself` |
| R61 | `test_one_neutraliser` |
| R62 | `test_every_runner_import_has_a_known_origin` |
| R63 | `test_importing_the_entry_points_has_no_side_effect` |
| R64 | `test_the_entry_modules_hold_only_their_call` |
| R66 | `test_the_lazy_public_surfaces` |
| R73 | `test_the_guard_records_what_it_refuses` |
| R74 | `test_check_61s_child_deselects_exactly_the_default_world_module` |
| R75 | `test_no_runner_test_makes_an_unmarked_live_call` |
| R76 | `test_every_child_is_cache_free_and_isolated_by_directory` |

### `test_default_world.py` — `R65`, `R70`–`R72`, and half of `R67` and `R68`

The module fixture runs `python -B -m meaninggate --model-free` once, under the guard, at seed 7, in its own
`tmp_path`. Check 61's child deselects the whole module.

| Check | Test |
|---|---|
| R65 | `test_the_model_free_paths_never_import_the_transport` |
| R70 | `test_the_model_free_command_end_to_end_on_the_default_world` |
| R71 | `test_the_runs_manifest_is_the_generators_own_bytes` |
| R72 | `test_the_six_rate_command_prints_nothing_run_specific_and_fits_one_screen` |
| R67, R68 | `test_the_default_worlds_files_hold_no_float_and_are_all_named` |

### `test_persisted_files.py` — `R67`–`R69`

| Check | Test |
|---|---|
| R67 | `test_no_persisted_json_float` |
| R68 | `test_every_written_file_is_named_on_stdout` |
| R69 | `test_no_credential_or_environment_value_leaks` |

### `test_readme.py` — `R77`–`R81`

| Check | Test |
|---|---|
| R77 | `test_the_install_line_admits_the_floor` |
| R78 | `test_no_figure_predating_the_runner_tests_survives` |
| R79 | `test_the_header_range_is_stated_from_its_literal` |
| R80 | `test_the_long_silences_are_stated_from_the_constants` |
| R81 | `test_the_readmes_other_clauses` (parametrized: one case per clause of `BR14.1`–`BR14.7`) |

### `test_live.py` — opt-in, `live_model`

| Check | Test |
|---|---|
| RL1 | `test_live_full_run_states_twenty_three_calls_and_completes_its_record` |
| RL2 | `test_live_scoring_run_prints_one_line_per_question_and_writes_no_float` |

### Group L — in other units' test files

| Check | File | Test |
|---|---|---|
| R82 | `tests/verification/test_shape.py` | new `test_the_spread_reading_is_exported_and_agrees_with_the_shape_row`, with its node-ID line and register entry |
| R83 | `tests/verification/test_results.py` | new `test_per_expectation_counts_appear_on_a_clean_row_only`, with its node-ID line and register entry |
| R84 | `tests/verification/test_distribution.py` | new `test_dollar_range_and_error_classes_hold_their_invariants`, with its node-ID line and register entry |
| R85 | `tests/harnesses/test_transport.py` | new `test_credential_source_resolves_without_a_client_or_a_connect` |
| R86 | `tests/harnesses/test_measurement.py`, `test_governed_surface.py` | new `test_ungoverned_progress_events_precede_their_calls` and `test_governed_progress_events_precede_their_calls`; `V12` and `V20` in `tests/verification/test_structure.py` become 59, with `V12`'s comment |
| R87 | `tests/harnesses/test_determinism.py` | new `test_check_61_deselects_the_runner_default_world_module`; check 61's child takes its `--deselect` arguments from `CHECK_61_DESELECTED` |
| R88 | `tests/refusal_evaluation/test_scoring.py` | new `test_scoring_reports_each_question_before_it_is_posed`, with its `E31` node-ID line |
| R89 | `tests/foundations/test_output_vocabulary.py` | new `test_render_untrusted_writes_non_ascii_as_escapes` |
| R90 | `tests/foundations/test_output_vocabulary.py` | `test_terminal_capability_resolves_four_contexts`, extended with four cases |
| R91 | `tests/foundations/test_output_vocabulary.py` | new `test_comparison_table_is_a_ruled_grid_that_wraps_never_truncates`, `test_histogram_has_a_fixed_bar_field_and_always_shows_errors_and_no_rate` and `test_summary_statistics_is_the_four_line_block`; U2's existing renderer tests updated in the same sub-steps |
| R92 | `tests/synthetic_data/test_warehouse.py` | new `test_the_load_uses_two_fixed_statements_and_loads_what_one_row_statements_load`; check 32, `test_the_load_path_binds_every_value`, amended |
| R93 | `tests/test_packaging.py` | new `test_installed_distributions_equal_the_pins` |
| R94 | `tests/verification/test_structure.py` | `V12` and `V20` to the measured count (92 as planned), `V21` to 10 roots, `V22` re-measured |
| R95 | `tests/verification/negative_control_register.py`, `test_negative_control_register.py` | an entry per new exception class; `V71`'s 47 to the measured count |
| R96 | — | the whole default selection green, after `SD1` step 12 and again with the runner |

## Counting

- **82 test functions in fourteen default-path modules of `tests/runner/`**: `R1`–`R81`, one each, plus
  one for the default-world half of `R67` and `R68`. By module: 6, 8, 6, 5, 3, 13, 1, 4, 4, 2, 17, 5, 3
  and 5, which sums to 82. The fifteenth module, `test_live.py`, holds `RL1` and `RL2`. That makes 84
  functions under `tests/runner/`.
- **Group L adds 14 functions to other units' files**: one each for `R82`–`R85`, `R87`–`R89`, `R92` and
  `R93`, two for `R86` and three for `R91`. `R90` extends an existing function. Check 32 and U2's existing
  renderer tests are amended.
- **Node-ID lines:** three in `tests/verification/test_node_ids.txt` (`R82`–`R84`) and one in
  `tests/refusal_evaluation/test_node_ids.txt` (`R88`).
- **Register entries:** three suite entries at `SD1` steps 1–3, and at least three exception-class
  entries with the runner, for `ArgumentsRefused`, `StartRefused` and `VerificationReportRefused`, plus any
  other class the tree holds.
- **`R96` is a whole-suite run.** Its one-time evidence, and every failing-first run, is recorded in
  `code-summary.md`.
- **`RL1` and `RL2` are the only opt-in checks.**
