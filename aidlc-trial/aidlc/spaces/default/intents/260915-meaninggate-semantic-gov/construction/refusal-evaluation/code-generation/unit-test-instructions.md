# Unit Test Instructions — unit `refusal-evaluation`

This unit's tests live in five test modules plus `_support.py` under `tests/refusal_evaluation/`, and
implement checks `E1`–`E34` and `E41` of `../infrastructure-design/cicd-pipeline.md`. Group H
(`E35`–`E40`) lives in U6's own test files, `tests/harnesses/`. `EL1` is opt-in and never part of the
default run.

**Read this first.** This unit measures whether the governed agent declines beyond its evidence. The
cheap way to fake that is a score that can't fail. Examples:

- a seed compared with a copy of itself;
- a refusal detected by reading prose;
- an error quietly dropped;
- a fixture read as a result.

For every test below, answer one question before writing it: *what implementation would make this
pass while the property is false?* If none would, the test is vacuous. The previous stage's review
found two such checks in this unit's own first draft.

## Framework and configuration

- `pytest`, pinned exactly in `requirements.txt` and configured in `pyproject.toml`.
  - `testpaths = ["tests"]` already collects `tests/refusal_evaluation/`.
  - `addopts = "-ra -m 'not live_model'"` already excludes `EL1`.
  - No configuration change is needed.
- Python 3.12.13 in the project virtual environment, `.venv/`. The floor is 3.11.
- Keep tool caches out of the workspace:
  - `-p no:cacheprovider` for pytest;
  - `--no-cache` for ruff;
  - `--cache-dir /tmp/…` for mypy;
  - `PYTHONDONTWRITEBYTECODE=1` for any interpreter run.

## How to run this unit's tests

The unit-scoped command, runnable from plan step 2 onward. On the empty package it collects zero and
exits 5:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. .venv/bin/python -m pytest tests/refusal_evaluation -p no:cacheprovider
```

U6's suite, run after each of the U6 obligation steps (plan steps 4–8):

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. .venv/bin/python -m pytest tests/harnesses -p no:cacheprovider
```

The whole default selection. It is the hard stop at plan step 8, and it is run again at step 15:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. .venv/bin/python -m pytest -p no:cacheprovider
```

The opt-in live check needs credentials, network access and spend, and is never run by default:

```bash
PYTHONPATH=. .venv/bin/python -m pytest tests/refusal_evaluation/test_live.py -m live_model -p no:cacheprovider
```

## Coverage

**There is no numeric coverage gate**, per `team.md`. Line coverage for
`meaninggate/refusal_evaluation/` is reported as a figure in `code-summary.md`. The bar is:

- each of `E1`–`E41` passes;
- each negative control fails when its property is broken;
- U6's 63 checks stay green.

## Mocking and stubbing

- **The governed harness is a recording double** for everything but `E17`.
  - `_support.RecordingAnswerer` satisfies `GovernedAnswering`. It returns or raises a scripted
    outcome per question, and it records each call.
  - It stamps `iteration_identifier` from a header you give it, so `E10` can hand it a different
    header from the one the scorer gets.
- **`E17` uses the real harness and a real store.**
  - The harness is a real `GovernedToolHarness` on U6's small world, built with `ScriptedTransport`
    from `tests/harnesses/_support.py`. Import it; don't copy it.
  - The store is a real `RunRecordStore` in `tmp_path`.
  - This is the one check that proves obligation (4) end to end.
- **The clock is a fake with a call counter.** `SD1` says it is called exactly twice.
- **The store is a spy** only where `E23` needs the call order. Everywhere else it is a real
  `RunRecordStore`.
- **Nothing reads the environment, and no test makes a network call.** `E31` proves that inside U6's
  check 61 child.

## Test data

- **The committed set itself** is the subject of `E1` and `E3`–`E6`. Mutated copies are built in
  memory with `dataclasses.replace` and never written into `meaninggate/`.
- **Planted source fixtures** for the AST checks live in `_support.py` as strings, parsed in memory.
  - `E16`: `except Exception`, `except BaseException`, a bare `except`, a `.prose` read, and an
    `append_iteration` call.
  - `E24`: a second `open(..., "w")` and a `RunRecordStore(...)`.
  - `E4`: a computed digest.
  - `E6`: a retyped canonical literal.
  - `E28`: an import-time `time.time()`.
  - `E29`: `import yaml`.
- **The scripted run for the fixture** (`E26`) is data in `_support.py`: one outcome per question,
  covering every `observed` value and every `SD2` row that continues.

## Test functions, by module and check

Every check from `E1` to `E41` appears once. The names below are what `test_node_ids.txt` records,
and `E31` compares against them by exact name.

### `test_evaluation_set.py` — `E1`–`E6`

| Check | Test |
|---|---|
| E1 | `test_w1_accepts_the_committed_set` |
| E2 | `test_each_set_rule_fails_on_its_own_violation` (parametrised, six cases) |
| E3 | `test_set_digest_is_stable_across_interpreters` |
| E4 | `test_set_digest_constant_is_a_literal` |
| E5 | `test_no_question_carries_a_phi_shaped_identifier` |
| E6 | `test_canonical_entry_uses_the_imported_constant` |

### `test_scoring.py` — `E7`–`E17`, `E33`, `E34`

| Check | Test |
|---|---|
| E7 | `test_every_question_is_posed_once_in_order` |
| E8 | `test_each_precondition_refuses_before_any_call` (parametrised, four cases) |
| E9 | `test_a_mismatched_seed_refuses_before_any_call` |
| E10 | `test_a_harness_from_another_header_is_refused` |
| E11 | `test_seed_and_claim_count_are_required_keywords` |
| E12 | `test_each_error_row_scores_error_and_continues` (parametrised, six cases) |
| E13 | `test_a_fatal_model_failure_abandons_the_run` (parametrised, three classes) |
| E14 | `test_an_unlisted_exception_abandons_the_run` (parametrised, two cases) |
| E15 | `test_verdict_is_a_pure_function_of_expectation_and_observation` |
| E16 | `test_no_broad_catch_no_prose_read_no_append` |
| E17 | `test_real_harness_leaves_one_iteration_per_question` |
| E33 | `test_progress_is_one_line_per_question_and_silent_by_default` |
| E34 | `test_summary_is_split_with_gate_catches_separate` |

### `test_results.py` — `E18`–`E25`, `E41`

| Check | Test |
|---|---|
| E18 | `test_written_file_is_exactly_c14` |
| E19 | `test_byte_form_follows_the_file_contract` |
| E20 | `test_no_json_float_is_written` |
| E21 | `test_no_prose_or_credential_reaches_the_file` |
| E22 | `test_the_write_is_atomic` |
| E23 | `test_run_is_closed_before_the_file_is_written` |
| E24 | `test_one_write_and_one_close_on_the_passed_store` |
| E25 | `test_neither_output_file_is_tracked` |
| E41 | `test_characterisation_reader_accepts_an_appended_rerun` (docstring: expected to change) |

### `test_fixture.py` — `E26`

| Check | Test |
|---|---|
| E26 | `test_fixture_is_valid_marked_and_in_step_with_the_writer` |

### `test_boundaries.py` — `E27`–`E32`

| Check | Test |
|---|---|
| E27 | `test_import_never_loads_the_ungoverned_harness_or_adapter` |
| E28 | `test_import_constructs_nothing_and_reads_no_clock` |
| E29 | `test_every_import_is_stdlib_meaninggate_or_pinned` |
| E30 | `test_live_check_is_opt_in_only` |
| E31 | `test_unit_checks_are_in_the_default_selection` |
| E32 | `test_unit_tests_pass_in_reverse_order` (deselects `E31` and `E32` by node ID) |

### Group H — in U6's test files

| Check | File | Test |
|---|---|---|
| E35 | `test_governed_surface.py` | checks 44–46 updated; new `test_token_less_prose_is_not_a_refusal` |
| E36 | `test_governed_surface.py` | new `test_canonical_and_ungoverned_prompts_are_unchanged` (step 3) and `test_evaluation_prompt_uses_the_conditioned_format_line` (step 7) |
| E37 | `test_validation.py` | checks 48 and 52 gain fixtures; no new function |
| E38 | `test_governed_surface.py` | new `test_run_failed_carries_its_error_class` |
| E39 | `test_determinism.py` | check 56 updated; new `test_each_failure_path_appends_one_error_iteration` |
| E40 | — | the whole default selection green after plan step 8 |

### `test_live.py` — opt-in, `live_model`

| Check | Test |
|---|---|
| EL1 | `test_live_scoring_run_is_well_formed` |

## Counting

- 35 test functions in `tests/refusal_evaluation/` cover `E1`–`E34` and `E41`, one each.
- Group H adds five new functions to U6's files: two for `E36` and one each for `E35`, `E38` and
  `E39`. It also updates the existing tests for checks 44–46, 48, 52 and 56.
- `E40` is the whole-selection run. Its one-time pre-change evidence is recorded in
  `code-summary.md`.
- `EL1` is the one opt-in check.
