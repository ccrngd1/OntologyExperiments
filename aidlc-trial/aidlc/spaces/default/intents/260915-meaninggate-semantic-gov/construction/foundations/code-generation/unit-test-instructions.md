# Unit Test Instructions — unit `foundations`

The twenty-four checks of `../infrastructure-design/cicd-pipeline.md`, written as instructions an
implementer follows. Grouped by the file each lives in.

**Command:** `.venv/bin/python -m pytest tests/foundations -q`
**Credentials required: none. Spend: zero. Network: none.** Any instruction below that appears to need a
live call is satisfied by an injected double or by offline client construction — never by a real request.

**Every assertion must be able to fail.** Where a check's value lies in failing when something is wrong,
these instructions pair it with a negative control. Four are marked **NEGATIVE CONTROL**; do not delete
them as redundant.

---

## `tests/foundations/test_isolation.py`

Import-graph assertions over the package tree. These are cheap, fast, and the ones most likely to be
quietly broken by a later edit.

1. **`test_no_database_driver_is_reachable`** (check 2, `NFR12.8`) — walk `Import` and `ImportFrom` from
   the full syntax tree of every module under `meaninggate/foundations/`, close transitively over the
   `meaninggate.*` namespace, and assert no path reaches `duckdb` or any DB-API driver. Collect from the
   AST rather than by regex, so a function-local import is caught.
2. **`test_no_other_meaninggate_unit_is_imported`** (check 3) — same walk; assert the only
   `meaninggate.*` modules reached are inside `meaninggate.foundations`. This is what keeps the unit at
   the bottom of the dependency graph.
3. **`test_output_vocabulary_imports_neither_sibling`** (check 4, `BR3.8`) — assert
   `output_vocabulary` reaches neither `run_record` nor `model_client`. It renders values handed to it.
4. **`test_no_third_party_package_in_a_rendering_module`** (check 5, `NFR14.4`) — assert every import in
   `output_vocabulary.py` resolves to the standard library. This is what makes "the only escapes in the
   output are ours" assertable.

---

## `tests/foundations/test_run_record.py`

5. **`test_iteration_line_key_set_is_exactly_the_closed_set`** (check 7, `NFR12.2`) — build an iteration
   line from a fully populated outcome; assert its key set **equals** the expected set. Use equality, not
   containment: a superset must fail.
6. **`test_extra_attribute_on_the_source_produces_no_extra_key`** (check 8, `NFR12.2`) —
   **NEGATIVE CONTROL for 5.** Construct an outcome-shaped object carrying an extra attribute named
   `secret_token`; assert the produced line has no such key and no value equal to it. If this test can be
   made to pass by a serializer that dumps `__dict__`, the whitelist is not doing its job.
7. **`test_no_json_float_is_written`** (check 9, `NFR12.6`) — write a record containing a temperature and
   counts; re-read the raw text and assert no token parses as a JSON float. Temperature must appear as a
   quoted decimal string.
8. **`test_duplicate_provider_request_identifier_is_refused`** (check 13, `NFR6.2`, `AC2.2.2`) — append
   one iteration, then attempt a second carrying the same `provider_request_identifier`; assert it raises
   and that the file still holds exactly one iteration.
9. **`test_distinct_provider_request_identifiers_are_accepted`** (check 14) —
   **NEGATIVE CONTROL for 8.** Two distinct identifiers both append successfully. Without this, test 8
   would pass against a store that refuses every second append.
10. **`test_read_fails_loudly_on_each_malformed_shape`** (check 16, `NFR12.7`) — **four separate test
    functions, not one parametrised blob sharing a fixture**: absent file; truncated final line;
    unparseable line; `schema_version` mismatch. Each asserts a fatal error naming the file and its
    cause, and that no broad `except` swallowed it. Asserting them together would pass even if three of
    the four went undetected — the same reasoning the three-violation-shapes rule encodes.
11. **`test_a_completed_run_carries_a_completion_record_and_a_crashed_one_does_not`** (`BR1.7`) — close
    one run and assert the terminal record is present with its `iteration_count`; leave a second run
    unclosed and assert the file is **well-formed and incomplete**, not malformed. The absence is a
    signal, and a reader must be able to distinguish it from corruption.
12. **`test_command_name_selects_the_completed_run_invariants`** (`BR1.9`) — a completed `scoring_run`
    with 45 governed iterations satisfies its invariant set; the same file asserted against `full_run`'s
    invariants fails. This is why `command_name` is on the header.
13. **`test_model_and_temperature_are_uniform_across_iterations`** (`BR1.13`, `TC-5`) — an iteration whose
    model differs from the header's is rejected.

Tests 11–13 cover `BR1.x` rules the twenty-four-check list did not enumerate; they are added here because
the rules are load-bearing and were otherwise untested.

---

## `tests/foundations/test_model_client.py`

14. **`test_importing_every_module_reads_no_credential_and_builds_no_client`** (check 6, `NFR8.1`,
    `AC9.3.2`) — run in a **subprocess** with the credential chain poisoned (an environment naming a
    non-existent profile and a bogus config path). Assert the import succeeds, exits zero, and that no
    client was constructed. A subprocess is required: an in-process import cannot prove the absence of a
    side effect that a previous test may already have triggered.
15. **`test_resolved_total_max_attempts_is_exactly_one`** (check 12, `NFR6.1`) — assert on
    `client.meta.config.retries["total_max_attempts"]` of the **constructed** client, not on the requested
    config. The two differ: `max_attempts=0` resolves to `total_max_attempts=1`. Asserting the request
    would pass against the wrong value.
16. **`test_two_throttles_then_success_yields_one_iteration_with_two_retries`** (check 11, `NFR6.1`,
    `AC2.2.5`) — inject a transport double that raises the throttling exception twice then returns a
    response. Assert **one** iteration is recorded with `retry_attempts == 2`. The double is injected from
    the test; no production fallback branch exists and none is added.
17. **`test_fatal_message_names_the_model_and_region_and_nothing_else`** (check 10, `NFR12.3`) — for each
    fatal class, construct the underlying exception with a sentinel such as `AKIAEXAMPLESENTINEL` in its
    string form. Assert the produced message contains the model identifier and the region and **does not
    contain the sentinel**.
18. **`test_access_denied_and_model_not_enabled_do_not_retry`** (`BR2.1`) — inject each fatal class and
    assert exactly one transport call was made.
19. **`test_a_response_without_a_provider_request_identifier_is_an_error`** (check 15, `NFR6.3`) — assert
    it raises rather than recording an iteration with a locally minted substitute.
20. **`test_no_canned_answer_path_exists`** (`BR2.3`, `FR7.7`) — inject a transport that always raises a
    fatal class; assert the call raises and that **no** answer value is returned or recorded. There must
    be no branch that yields a substitute.

---

## `tests/foundations/test_output_vocabulary.py`

21. **`test_control_characters_are_neutralised_in_the_ungoverned_answer`** (check 17, `NFR14.2`) — a
    fixture containing `\x1b[2J`, `\x1b[31m`, a bare `\r` and `\x07`. Assert the rendered output contains
    no byte below 0x20 other than the terminating newline, and that the escapes appear as visible inert
    text (per `D3`'s resolution: render inert, do not strip).
22. **`test_control_characters_are_neutralised_in_the_authored_query_text`** (check 17, `NFR14.3`) —
    **a separate function**, same assertions, the SQL field as subject.
23. **`test_control_characters_are_neutralised_in_provider_error_text`** (check 17, `NFR14.3`) — the third
    source. Retained as a regression guard even though `D2` currently prevents provider error text from
    reaching a message; do not delete it as redundant.
24. **`test_neutralisation_runs_before_the_ascii_assertion`** (check 18) — **NEGATIVE CONTROL for
    21–23.** A fixture whose *only* offence is `ESC` (ordinal 27, therefore below 128) must still be
    neutralised. If the ASCII assertion ran first this fixture would pass untouched, which is precisely
    the `BR3.3` gap this unit exists to close.
25. **`test_every_output_character_ordinal_is_below_128`** (check 19, `NFR14.1`, `AC4.1.5`) — byte scan
    over rendered output from every renderer.
26. **`test_terminal_capability_resolves_four_contexts_from_three_inputs`** (check 20, `BR3.5`) —
    parametrise over `isatty` x `NO_COLOR` x `TERM`: not-a-terminal gives no colour and appending
    progress; `NO_COLOR` gives no colour but keeps in-place progress when attached; `TERM=dumb` gives no
    colour; otherwise colour with in-place progress. Assert **both** resolved behaviours each time, not
    just the colour flag.
27. **`test_both_output_paths_behave`** (check 21, `NFR15.1`) — exercise attached and piped. The piped
    path asserts progress lines append; the attached path asserts they update in place. Testing one
    proves nothing about the other.
28. **`test_four_tokens_render_as_fixed_width_words`** (check 22, `BR3.1`) — each `CheckState` renders its
    literal word padded to exactly 8 characters, left-aligned, never a symbol.
29. **`test_check_state_is_not_derived_from_a_boolean`** (check 23, `BR3.2`) — assert all four states are
    constructible and mutually distinct, and that no constructor accepts a `bool`. `REPORTED` and
    `SKIPPED` must not be expressible as "not passed".
30. **`test_stripping_colour_leaves_every_meaning_in_words`** (check 24, `BR3.4`) — render with colour
    forced off and assert the output still carries every token and label present with colour on. Compare
    the two renderings' text content.
31. **`test_a_degenerate_single_bucket_histogram_renders`** (`BR3.7`) — every observation in one bucket
    renders without collapsing or misaligning, and the summary line still reports the distinct count.
    This is the shape an honest negative result produces, so it is the case that most needs to work.
32. **`test_an_undefined_value_renders_as_words`** (`BR3.6`, `AC2.1.5`) — never a blank, a dash, a zero or
    a symbol.

---

## What these instructions must never do

| Never | Why |
|---|---|
| Make a live model call | `NFR8.3`, `LC-2`: the everyday run needs no credentials and no spend. |
| Reach the network at all | Offline client construction is all checks 6 and 12 need. |
| Assert against the committed `run-record.jsonl` | It is retained evidence (`NFR12.4`); tests use a temporary path. |
| Lower or disable a target to make a step pass | The stage's Critical Rules forbid it; surface the gap instead. See the plan's `A1` on the coverage-floor conflict. |
| Combine the four read-failure shapes, or the three neutralisation sources, into one fixture | A combined fixture passes even when most of what it claims to cover is undetected. |

## Coverage

Line coverage for this unit **will be measured and reported as a number**. Whether it gates is unresolved
— the resolved Testing Contract carries an 80% floor from the `mvp` scope default while the affirmed team
posture records no numeric floor with stated reasoning. That conflict is the plan's open question `A1` and
is the human's to settle. None of the thirty-two instructions above was chosen to reach a percentage; they
come from the requirements and the rules.
