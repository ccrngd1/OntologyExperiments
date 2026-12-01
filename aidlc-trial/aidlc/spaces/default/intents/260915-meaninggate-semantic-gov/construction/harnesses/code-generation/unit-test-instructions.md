# Unit Test Instructions — unit `harnesses`

Eight test modules plus `_support.py` under `tests/harnesses/`, implementing **checks 2–63** of
`../infrastructure-design/cicd-pipeline.md`. Check 1 is the standalone
`../nfr-requirements/confinement-verification.py`, which already exits 0 with 17 checks. `L1` and
`L2` are opt-in observations, never part of the default run.

**Read this first.** This unit's checks exist to catch changes that make the output look *better*
while making the demonstration dishonest: a retry that hides a failure, a rate chosen from several
candidates, a figure the model invented, a connection that is only read-only. For every test below,
answer one question before writing it: *what implementation would make this pass while the property
is false?* If nothing would, the test is vacuous. This project has shipped vacuous checks three times
already, and each was caught only because a negative control failed to fail.

## Framework and configuration

- `pytest`, exactly pinned in `requirements.txt`, configured in `pyproject.toml`. After step 1 of the
  plan, `pyproject.toml` registers the `live_model` marker and excludes it by default through
  `addopts = "-ra -m 'not live_model'"`.
- Python 3.12.13 in the project virtual environment, `.venv/`. The floor is 3.11.
- Tool caches stay out of the workspace: `-p no:cacheprovider` for pytest, `--no-cache` for ruff,
  `--cache-dir /tmp/…` for mypy.

## How to run this unit's tests

The unit-scoped command, runnable from step 2 onward. On the empty package it collects zero and exits
5:

```bash
PYTHONPATH=. .venv/bin/python -m pytest tests/harnesses -p no:cacheprovider
```

One module at a time:

```bash
PYTHONPATH=. .venv/bin/python -m pytest tests/harnesses/test_transport.py -p no:cacheprovider
```

Check 1:

```bash
PYTHONPATH=. .venv/bin/python aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/harnesses/nfr-requirements/confinement-verification.py
```

The opt-in live observations need credentials, network access and spend. They are never run by
default:

```bash
PYTHONPATH=. .venv/bin/python -m pytest tests/harnesses/test_live.py -m live_model -p no:cacheprovider
```

U2's changed tests are run with U2's own command at plan step 3:

```bash
PYTHONPATH=. .venv/bin/python -m pytest tests/foundations -p no:cacheprovider
```

## Coverage

**There is no numeric coverage gate**, per `team.md`. Line coverage for `meaninggate/harnesses/` is
reported as a figure in `code-summary.md`. The bar is that each of checks 1–63 passes and that each
negative control fails when its property is broken.

## Mocking and stubbing

- **The model is scripted, never mocked at a high level.** `_support.ScriptedTransport` implements
  U2's `ModelTransport` protocol and returns a fixed sequence of raw responses: prose, tool calls,
  provider request identifiers and token usage. It is handed to `ModelClient` through
  `transport_factory`, so U2's real retry loop, classification and response mapping all run.
- **The adapter is tested against botocore's `Stubber`** on the adapter's own exposed client, never
  against a hand-written fake boto3.
- **The warehouse is never stubbed.** Tests that construct the ungoverned harness hand it a real
  confined connection from `open_confined_connection` over an empty or small generated warehouse in a
  temporary directory. A proxy connection is forbidden, because it is what the probe exists to
  detect, and there is no probe-bypass flag.
- **The clock is `_support.FakeClock(start, step)`**, with a call counter, injected per harness.
- **Governed backing components are real.** U5's `MetricQueryExecutor` and U4's
  `SemanticGraphTraversal` are used over a small generated world, built once per test module.

## Test data

- A small world, `SMALL_WORLD_CLAIMS = 300` with a fixed seed, built once per module. It follows the
  semantic-layer unit's measured cost model: about 2 ms per warehouse row.
- **Planted fixtures** for every scan-based check live in `_support.py` as source strings, parsed in
  memory and never written into `meaninggate/`. They are: a module with a runtime `duckdb.connect`, a
  governed `.sql(` call, an f-string wrapping the model's argument, a non-literal probe argument, a
  `print` in an adapter, a module-level client construction, an unpinned import, a local
  percentage regex, a branch on an extracted rate, a spread assertion, a `representative_answer()`
  accessor, a second coercion site, a re-rounding outside `present`, a `time.time()` call, and a
  recorded-response read.
- Scripted conversations are data in `_support.py`: a three-round-trip loop, a hedging answer, a
  two-figure answer, a failing-query loop, a throttle-then-timeout failure, and a fatal access
  denial.

## Test functions, by module and check

Every check from 2 to 63 appears exactly once. The **N/C** column marks the tests that are another
check's negative control.

### `test_confinement_probe.py` — checks 2–9

| Check | Test | N/C |
|---|---|---|
| 2 | `test_confinement_guard_is_in_the_default_selection` | plants a marked copy, collected with `-c pyproject.toml` |
| 3 | `test_probe_accepts_a_confined_connection` | |
| 4 | `test_probe_refuses_a_read_only_only_connection` | → 3 |
| 5 | `test_probe_refuses_a_read_write_external_access_off_connection` | → 3 |
| 6 | `test_probe_refuses_an_unlocked_connection` | → 3 |
| 7 | `test_probe_failure_records_nothing_and_calls_no_model` | |
| 8 | `test_no_harness_module_imports_the_driver_or_opens_a_connection` | planted `duckdb.connect` |
| 9 | `test_model_sql_runs_at_exactly_one_site_verbatim` | planted `.sql(`, f-string, non-literal probe argument |

### `test_transport.py` — checks 10–17

| Check | Test | N/C |
|---|---|---|
| 10 | `test_wire_model_and_temperature_equal_the_client_configuration` | |
| 11 | `test_an_adapter_built_from_another_configuration_is_detected` | → 10 |
| 12 | `test_adapter_client_makes_exactly_one_attempt` | default client and `max_attempts: 1` client |
| 13 | `test_every_provider_failure_is_translated` | untranslated throttle and `ReadTimeoutError` classify as `OTHER` |
| 14 | `test_no_provider_text_survives_in_the_traceback` | translation without `from None` leaks |
| 15 | `test_adapter_logs_and_prints_nothing` | planted `print` |
| 16 | `test_importing_the_unit_constructs_no_client` | planted module-level client |
| 17 | `test_unit_adds_no_third_party_dependency` | planted unpinned import |

### `test_measurement.py` — checks 18–28

| Check | Test | N/C |
|---|---|---|
| 18 | `test_a_multi_round_trip_loop_records_one_iteration` | |
| 19 | `test_recording_per_round_trip_fails_the_completion_check` | → 18 |
| 20 | `test_a_successful_loop_records_zero_retries` | a throttled loop records 1 |
| 21 | `test_a_full_scripted_run_passes_the_completed_run_invariants` | repeated identifier refused |
| 22 | `test_error_iteration_carries_the_real_retry_count` | wrapper type classifies as `OTHER` |
| 23 | `test_a_retryable_failure_continues_the_run` | |
| 24 | `test_a_fatal_failure_abandons_the_run` | → 23 |
| 25 | `test_each_iteration_takes_one_clock_reading` | constant timestamp and per-round-trip clock both fail |
| 26 | `test_a_failed_iteration_keeps_its_pre_loop_timestamp` | a second clock call fails the count |
| 27 | `test_no_clock_uuid_hash_random_or_environment_read` | planted `time.time()` |
| 28 | `test_provider_identifier_is_read_from_the_response` | missing identifier raises |

### `test_ungoverned_surface.py` — checks 29–40

| Check | Test | N/C |
|---|---|---|
| 29 | `test_ungoverned_surface_is_exactly_two_tools` | planted third descriptor |
| 30 | `test_ungoverned_closure_reaches_no_governed_module` | non-vacuity: resolves `warehouse` |
| 31 | `test_only_column_names_is_imported_from_the_register` | planted `REGISTER_BY_COLUMN` |
| 32 | `test_harnesses_share_no_import_edge_or_base_class` | non-vacuity: both resolved |
| 33 | `test_an_answer_with_no_rate_is_recorded_answered` | |
| 34 | `test_extraction_takes_one_figure_or_none` | two-figure prose |
| 35 | `test_this_unit_has_no_extractor_of_its_own` | planted local regex |
| 36 | `test_no_branch_on_an_extracted_figure` | planted branch |
| 37 | `test_no_test_asserts_the_distribution_shape` | planted spread assertion; checks 21 and 25 not flagged |
| 38 | `test_no_accessor_returns_a_single_ungoverned_answer` | planted accessor |
| 39 | `test_authored_query_is_recorded_when_it_failed` | no query records null |
| 40 | `test_engine_error_returns_to_the_model` | |

### `test_governed_surface.py` — checks 41–46

| Check | Test | N/C |
|---|---|---|
| 41 | `test_no_governed_tool_parameter_is_str` | planted `str` parameter; non-vacuity: four tools |
| 42 | `test_entry_point_allowlist_holds_exactly_one` | planted second entry |
| 43 | `test_exactly_one_coercion_site` | planted second site and direct call |
| 44 | `test_out_of_enum_argument_returns_to_the_model` | |
| 45 | `test_out_of_enum_argument_is_never_defaulted_or_raised` | → 44 |
| 46 | `test_governed_constraints_carry_both_clauses` | planted text missing a clause |

### `test_validation.py` — checks 47–55

| Check | Test | N/C |
|---|---|---|
| 47 | `test_v1_passes_a_well_formed_answer` | |
| 48 | `test_v1_fails_an_unmarked_figure` | → 47 |
| 49 | `test_v1_fails_a_dangling_marker_and_an_unreferenced_entry` | → 47 |
| 50 | `test_v1_fails_an_entry_missing_a_provenance_part` | → 47 |
| 51 | `test_v1_fails_a_root_cause_without_path_or_citation` | → 47 |
| 52 | `test_v1_fails_a_figure_not_presented_by_its_tool` | → 47 |
| 53 | `test_present_renders_each_kind_half_even_over_the_exact_value` | 23/80 under a float, and the ties under half-up |
| 54 | `test_non_numeric_claim_provenance_and_no_record_case` | the no-record case fails |
| 55 | `test_rounding_happens_only_in_present` | planted re-rounding; `repr` and progress not flagged |

### `test_determinism.py` — checks 56–63

| Check | Test | N/C |
|---|---|---|
| 56 | `test_three_governed_runs_give_one_digest` | planted per-run variation |
| 57 | `test_claim_set_is_totally_ordered` | planted duplicate position |
| 58 | `test_both_harnesses_ask_one_question_naming_no_column` | planted `CLP02_CD` |
| 59 | `test_capability_lines_are_generated_ascii_and_comparable` | a descriptor change changes the line |
| 60 | `test_progress_goes_to_stderr_and_is_silent_by_default` | progress off leaves stderr empty |
| 61 | `test_default_selection_needs_no_credentials_or_network` | a `live_model` test fails on the guard |
| 62 | `test_unit_tests_pass_in_reverse_order_and_read_no_recordings` | planted recorded-response read |
| 63 | `test_neither_harness_imports_the_adapter` | non-vacuity: all three modules resolved |

### `test_live.py` — opt-in, `live_model`

| Observation | Test |
|---|---|
| `L1` | `test_live_distribution_and_governed_answer` |
| `L2` | `test_live_planted_imperative_is_observed_not_asserted` |

## Counting

62 test functions cover checks 2–63, one each. With check 1's script, that makes 63 checks. Checks
61 and 62 each start one child interpreter and deselect both themselves by node ID, so they never
recurse. Check 61 roughly doubles the default command's time, which `cicd-pipeline.md` records.
