# Unit Test Instructions — unit `verification`

This unit's tests live in fourteen test modules under `tests/verification/`. Checks `V1`–`V83` are
there, one test function each, and `VL1` is in `test_live.py`. Group Q (`V84`–`V91`) changes U3's
and U1's own test files, and those checks keep their units' numbers. `VL1` is opt-in and is never
part of the default run.

**Read this first.** This unit is the project's self-verification suite. Its failure mode is a check
that stays green while proving nothing. Examples:

- one path compared with itself;
- a gate that cannot fail;
- a scan that walks only part of the tree;
- a pin that history cannot show preceding the change;
- a control that passes by skipping.

For every test below, answer one question before writing it: *what implementation would make this
pass while the property is false?* If none would, the test is vacuous. `cicd-pipeline.md` names the
negative control for each check, and the test must carry it.

## Framework and configuration

- `pytest` 9.1.1, pinned exactly in `requirements.txt` and configured in `pyproject.toml`.
  - `testpaths = ["tests"]` already collects `tests/verification/`.
  - `python_files = ["test_*.py"]` keeps `_static_scan.py`, `_git.py`, `_children.py`, `_support.py`,
    `negative_control_register.py` and `tests/order_independence.py` uncollected.
  - `addopts = "-ra -m 'not live_model'"` already excludes `VL1`.
  - No marker and no configuration change is needed. The one `pyproject.toml` edit is the removal of
    the four reference exclusions at plan step 14.
- `tests/conftest.py` (plan step 29) registers `--shuffle-seed`. Without the option it does nothing,
  so the default selection and check 61 are unaffected.
- Python 3.12.13 in the project virtual environment, `.venv/`. The floor is 3.11.
- Keep every cache out of the workspace. `.ruff_cache`, `.mypy_cache` and `.pytest_cache` are **not**
  gitignored.
  - `-p no:cacheprovider` for pytest, and `--basetemp` under `tmp_path` for pytest children;
  - `--no-cache` for ruff, and `RUFF_NO_CACHE=true` for full runs until U1's ruff guard is deleted at
    plan step 14;
  - `--cache-dir /tmp/u8cg-mypy-cache` for mypy;
  - `-B` and `PYTHONDONTWRITEBYTECODE=1` for any interpreter run.

## How to run this unit's tests

The unit-scoped command, runnable from plan step 3 onward. On the empty package it collects zero and
exits 5:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider -rA tests/verification/
```

**The commit-1 stop point (plan step 8)**, exactly as `cicd-pipeline.md` lists it, with mypy's cache
moved out of the tree:

```bash
.venv/bin/python -B -m pytest -p no:cacheprovider -rA tests/verification/
RUFF_NO_CACHE=true .venv/bin/python -B -m pytest -p no:cacheprovider
.venv/bin/ruff check --no-cache .
.venv/bin/ruff format --no-cache --check .
.venv/bin/mypy --cache-dir /tmp/u8cg-mypy-cache
git --no-optional-locks ls-files -s six-denial-rates.py
git hash-object six-denial-rates.py
```

The first command must show `V7` as `SKIPPED` with the reason "the pin commit is not yet in history,
and the file is pristine", and nothing else skipped.

**After the human's commit 1, before any commit-2 edit (plan step 11):**

```bash
.venv/bin/python -B -m pytest -p no:cacheprovider -rA tests/verification/test_reference_pin.py
git --no-optional-locks rev-list --reverse HEAD -- tests/verification/test_reference_pin.py
git rev-parse HEAD
git ls-tree HEAD -- six-denial-rates.py
```

`V7` must now be `PASSED`. The `rev-list` output must be exactly one commit, equal to `HEAD`.

U3's suite, after the U3 change (plan step 17), and U1's, after plan step 14:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider tests/synthetic_data
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider tests/test_packaging.py
```

The whole default selection. It is the hard stop at plan step 17, and it is run again at step 34:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider
```

The budget pair (plan step 35). U8's share is `T1 − T2`, compared with **120 s**:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider --durations=0
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider --durations=0 --ignore=tests/verification
```

The order-independence command (plan step 36). It is never collected, and it takes about 20 minutes:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B tests/order_independence.py
```

The opt-in live check needs credentials, network access and spend, and it is never run by default:

```bash
PYTHONPATH=. .venv/bin/python -B -m pytest tests/verification/test_live.py -m live_model -p no:cacheprovider
```

## Coverage

**There is no numeric coverage gate**, per `team.md`. Line coverage for `meaninggate/verification/`
is reported as a figure in `code-summary.md`. `coverage` is not pinned, so the figure comes from a
standard-library `sys.monitoring` script under `/tmp/u8cg/`, outside the workspace. The bar is:

- each of `V1`–`V91` passes;
- each negative control fails when its property is broken, and the one-time failing run is recorded;
- every earlier unit stays green (`V91`).

## Mocking and stubbing

- **No model, no credentials, no network.** Every default-path test runs again inside check 61's
  child, with sockets refused. `V67` also refuses sockets and patches client construction to raise.
- **Stub gates** (`V47`, `V68`, `V83`'s off case) return a scripted `outcome_kind` per world. A spy
  gate records the `report_progress` it receives.
- **Stub and wrapped executors:**
  - a counting wrapper around the real `compute` (`V40`);
  - a stub that returns rows in a different order on each call (`V40`'s control);
  - a stub that returns an undefined `C11` record (`V38`).
- **`V35` uses a real executor** over a small world, with a registry holding one mutated exclusion in
  `first_pass_line_denial_rate`. Its first assertion is that the mutation changes a numerator or
  denominator.
- **Planted records**, built in `_support.py`:
  - `C11` records (`V33`, `V34`, `V48`–`V50`, `V70`);
  - `C16` answers read through `request.py`'s protocols (`V39`, `V43`, `V45`, `V68`);
  - `C6` records written with the **real U2 store** in `tmp_path` (`V52`–`V54`, `V57`–`V62`).
- **Scratch repositories** (`V8`, `V9`) are built by `_git.py` under `tmp_path`, with
  `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1` and a fixed throwaway identity. Nothing runs
  a git write verb against the real repository.
- **Scratch pytest trees** (`V75`, `V78`, `V80`) hold tiny planted tests under `tmp_path`. `V78` uses
  a byte copy of the real `tests/conftest.py`.
- **Fresh interpreters** (`V6`, `V21`–`V24`, `V41`, `V42`, `V76`, `V79`, `V80`) start through
  `_children.py`, with the inherited environment and `-B`. The one exception is the pin (`V1`, `V2`),
  which runs `[sys.executable, "-I", "-B", path]` directly. At commit 1, `V6`'s child is also started
  directly, because `_children.py` does not exist yet. It moves to the helper at plan step 16.
- **Planted source text** for every scan is parsed in memory, through the same `_static_scan.py`
  function as the real tree. Nothing is ever written into `meaninggate/`.

## Test data

- **Small worlds only**, at 300 claims, built by U3's generator and injector. No test builds the
  default 20,000-claim world. Seeds 3, 7 and 42 are used for `V31`, and the gate worlds use
  `gate_fixture_seed`.
- **The `E41` record** (`V52`): five abandoned iterations, then a 45-iteration re-run onto the same
  file.
- **U7's committed fixture**, read in place at `tests/refusal_evaluation/fixtures/`, for `V54`'s
  passing case.
- **Invented identifiers only** (`NFR12.1`), and `V81` scans for NPI, SSN and member-identifier
  shapes. `V69`'s credential-shaped string is assembled at run time from parts, so no source file
  carries an `AKIA` literal.
- **Copies, never the file.** `V2`'s perturbed spike and `V10`'s two uncommented controls are copies in
  `tmp_path`.

## Test functions, by module and check

Every check from `V1` to `V83` appears once in `tests/verification/`. The names below are what
`test_node_ids.txt` records, and `V82` compares against them by exact name. A register entry names a
parametrized control by its bracketed ID.

### `test_reference_pin.py` — `V1`–`V11`

`V1`–`V9` are in commit 1. `V10` and `V11` are added in Phase 2.

| Check | Test |
|---|---|
| V1 | `test_reference_stdout_digest_equals_the_pin` |
| V2 | `test_a_perturbed_copy_changes_the_digest` |
| V3 | `test_exactly_one_reference_path_exists` (parametrized: real tree, both present, neither present) |
| V4 | `test_pinned_constants_are_proved_from_stdout` |
| V5 | `test_pinned_constants_agree_with_synthetic_data_by_name` |
| V6 | `test_nothing_imports_the_reference_script` |
| V7 | `test_pin_commit_is_an_ancestor_of_every_modification` |
| V8 | `test_ancestry_check_branches_in_scratch_repositories` (parametrized, eight cases) |
| V9 | `test_ancestry_check_never_writes_to_the_repository` |
| V10 | `test_load_bearing_draw_carries_its_comment` |
| V11 | `test_reference_is_linted_and_type_checked_again` |

### `test_structure.py` — `V12`–`V28`

| Check | Test |
|---|---|
| V12 | `test_scanner_walks_the_whole_runtime_tree` |
| V13 | `test_no_global_randomness_uuid_or_clock` |
| V14 | `test_oracle_is_read_never_produced` |
| V15 | `test_no_broad_exception_handler` |
| V16 | `test_no_file_write` |
| V17 | `test_prose_is_read_only_through_extract_rate` |
| V18 | `test_thesis_expectation_is_literal` |
| V19 | `test_row_state_is_settled_at_one_site` |
| V20 | `test_no_module_reaches_the_ungoverned_harness_statically` |
| V21 | `test_no_module_reaches_the_ungoverned_harness_at_runtime` |
| V22 | `test_verification_modules_reach_no_harness_client_driver_or_clock` |
| V23 | `test_importing_every_module_keeps_random_state_and_constructs_no_client` |
| V24 | `test_importing_verification_constructs_nothing_and_reads_no_clock` |
| V25 | `test_every_import_resolves_to_a_known_origin` |
| V26 | `test_sql_sites_lie_only_in_their_roles` |
| V27 | `test_warehouse_executes_only_fixed_text` |
| V28 | `test_a_single_string_constant_is_not_a_construction_site` |

### `test_manifest_identity.py` — `V29`–`V32`

| Check | Test |
|---|---|
| V29 | `test_root_cause_relation_literal_equals_the_ontology_member` |
| V30 | `test_synthetic_data_does_not_import_the_ontology` |
| V31 | `test_identity_fields_agree_with_the_traversal_at_three_seeds` (parametrized: seeds 3, 7, 42) |
| V32 | `test_manifest_carries_fourteen_fields_and_the_generated_claim_count` |

### `test_correctness.py` — `V33`–`V39`

| Check | Test |
|---|---|
| V33 | `test_answer_fields_are_compared_exactly_both_ways` (parametrized; the register names `[integer_differs]`) |
| V34 | `test_six_definitions_are_matched_by_name` |
| V35 | `test_correctness_rows_fail_through_a_mutated_executor` |
| V36 | `test_a_manifest_read_failure_is_fatal_and_never_a_row` (parametrized: five U3 error classes) |
| V37 | `test_every_manifest_field_is_accounted_for` |
| V38 | `test_an_empty_population_is_fail_never_zero` |
| V39 | `test_every_claim_is_bound_to_a_verified_provenance` |

### `test_identity.py` — `V40`–`V45`

| Check | Test |
|---|---|
| V40 | `test_three_evaluations_are_three_executions` |
| V41 | `test_two_fresh_interpreters_print_identical_signatures` |
| V42 | `test_a_different_seed_prints_a_different_signature` |
| V43 | `test_signature_is_a_provenance_multiset` |
| V44 | `test_prose_identity_is_reported_from_the_digest_only` |
| V45 | `test_every_claim_carries_four_part_provenance` |

### `test_gate.py` — `V47`

| Check | Test |
|---|---|
| V47 | `test_each_gate_row_can_fail_with_a_stub_gate` (parametrized: `always_conformant`, `wrong_shape`, `rejects_clean`, `validation_error`, `raises`) |

### `test_shape.py` — `V48`–`V50`

| Check | Test |
|---|---|
| V48 | `test_each_rate_is_within_one_point_exactly` |
| V49 | `test_ordering_is_strictly_descending_separately` |
| V50 | `test_spread_lies_in_its_band` |

### `test_records.py` — `V52`, `V53`

| Check | Test |
|---|---|
| V52 | `test_line_ownership_and_completion_on_the_e41_shape` |
| V53 | `test_run_record_invariants_are_quoted_as_details` |

### `test_results.py` — `V54`–`V57`

| Check | Test |
|---|---|
| V54 | `test_results_file_is_traced_to_its_scoring_run` |
| V55 | `test_results_reader_refuses_each_structural_defect` |
| V56 | `test_reader_field_lists_agree_with_refusal_evaluation` |
| V57 | `test_scoring_record_agrees_with_the_results_file` |

### `test_distribution.py` — `V58`–`V63`

| Check | Test |
|---|---|
| V58 | `test_every_ungoverned_iteration_is_counted_once` |
| V59 | `test_statistics_are_exact_and_undefined_rather_than_zero` |
| V60 | `test_histogram_buckets_follow_the_bucket_rule` |
| V61 | `test_thesis_outcome_boundary_is_inclusive` |
| V62 | `test_governed_iterations_are_excluded_and_engine_noise_attributed` |
| V63 | `test_no_public_callable_returns_a_single_run` |

### `test_report.py` — `V46`, `V51`, `V64`–`V70`, `V83`

The module fixture runs `verify_model_free` once on a 300-claim world, with `report_progress=True`
under redirected streams. `V46`, `V51`, `V67` and `V83` read it.

| Check | Test |
|---|---|
| V46 | `test_real_gate_rejects_each_shape_alone_and_accepts_clean_data` |
| V51 | `test_shape_row_applies_only_at_the_calibrated_size` |
| V64 | `test_failed_count_counts_fail_only` |
| V65 | `test_malformed_rows_are_refused_at_construction` |
| V66 | `test_each_row_accepts_only_its_allowed_states` |
| V67 | `test_model_free_verification_on_a_small_world` |
| V68 | `test_full_run_assembly_and_report_invariants` |
| V69 | `test_no_prose_or_credential_reaches_a_row` |
| V70 | `test_figures_are_formatted_in_the_report` |
| V83 | `test_progress_goes_to_stderr_and_is_off_by_default` |

### `test_negative_control_register.py` — `V71`–`V75`

| Check | Test |
|---|---|
| V71 | `test_register_is_complete_over_its_universe` |
| V72 | `test_loader_refuses_before_any_child_starts` |
| V73 | `test_spawning_list_is_exact` |
| V74 | `test_every_registered_control_passes_in_one_child` (a member of `SUITE_SPAWNING_NODE_IDS`) |
| V75 | `test_register_child_judgement_can_fail` |

### `test_independence.py` — `V76`–`V82`

| Check | Test |
|---|---|
| V76 | `test_child_helper_keeps_the_socket_guard_armed` |
| V77 | `test_every_child_is_cache_free` |
| V78 | `test_shuffle_hook_reorders_reproducibly_without_reseeding` |
| V79 | `test_unit_tests_pass_in_reverse_order` (a member of `SUITE_SPAWNING_NODE_IDS`; deselects `V74` and `V79` by node ID) |
| V80 | `test_order_command_is_uncollected_and_names_its_failing_seed` |
| V81 | `test_no_fixture_string_is_phi_shaped` |
| V82 | `test_default_selection_holds_exactly_this_units_checks` |

### `test_live.py` — opt-in, `live_model`

| Check | Test |
|---|---|
| VL1 | `test_live_governed_answers_agree_and_their_record_is_complete` |

### Group Q — in U3's and U1's test files

| Check | File | Test |
|---|---|---|
| V84 | `tests/synthetic_data/test_manifest.py` | check 13, `test_a_zero_denominator_yields_null_with_a_reason`, updated with the two keyword arguments |
| V85 | `tests/synthetic_data/test_manifest.py` | new `test_accountable_party_is_the_omitted_health_system` |
| V86 | `tests/synthetic_data/test_manifest.py` | new `test_manifest_identifier_is_deterministic_and_distinct` |
| V87 | `tests/synthetic_data/test_manifest.py` | new `test_read_requires_each_identity_field` (parametrized, three fields) |
| V88 | `tests/synthetic_data/test_manifest.py` | new `test_the_resolved_claim_count_is_recorded` |
| V89 | — | all of `tests/synthetic_data/` green. Checks 15, 16 and 17 unchanged, and 17 now observes 14 |
| V90 | `tests/test_packaging.py` | `test_reference_implementation_is_excluded_from_tooling` and `test_force_exclude_actually_refuses_an_explicit_path` deleted; `test_gitignore_does_not_hide_the_evidence` re-keyed, with an existence assertion |
| V91 | — | the whole default selection green after commit-2 content |

## Counting

- **83 test functions** in thirteen default-path modules of `tests/verification/` cover `V1`–`V83`,
  one each. The fourteenth module, `test_live.py`, holds `VL1`. That makes 84 functions under
  `tests/verification/`.
- **Commit 1 holds 9 of them**, `V1`–`V9`, all in `test_reference_pin.py`.
- **Plus zero to eight register controls.** One is added for each of the eight untested exception
  classes that plan step 31 classifies as a gate. Each also goes into `test_node_ids.txt`.
- **Group Q adds four functions to U3's file**, `V85`–`V88`. It updates check 13 (`V84`) and U1's
  evidence test, and deletes U1's two guard tests.
- **`V89` and `V91` are whole-suite runs.** Their one-time evidence is recorded in `code-summary.md`.
- **`VL1` is the one opt-in check.**
