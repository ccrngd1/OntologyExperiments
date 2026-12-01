## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-09-24T13:38:08Z
**Iteration:** 1

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Minor | `aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/foundations/code-generation/traceability.json` > NFR14.2 target field; `tests/foundations/test_output_vocabulary.py` > `test_neutralisation_runs_before_the_ascii_assertion` | The test is labeled "NEGATIVE CONTROL" that "proves the ordering with an ESC-only fixture" and the traceability marks NFR14.2 OK on that basis. Mutation testing (order swapped to `neutralise(assert_ascii(text))` in a /tmp scratch copy) shows the test PASSES with the wrong order. The reason: `neutralise` processes ordinals < 32 or == 127 (all < 128); `assert_ascii` rejects ordinals >= 128. These ranges are disjoint, so the two orderings produce identical output for every possible input. ESC (ordinal 27) passes `assert_ascii` in both orderings and is neutralised by `neutralise` in both orderings. The test proves neutralise EXISTS and runs (removing it would fail the test — the raw `\x1b` would remain in the output), but cannot prove the specific order. The traceability overclaims. The implementation IS correctly ordered. | Update the traceability entry for NFR14.2 to accurately state what the test proves: that `neutralise` is called (not that it is called before `assert_ascii`). To prove ordering in a strict sense, either document that the ordinal ranges are disjoint (making the order provably equivalent), or add a test where `neutralise` would produce non-ASCII output that `assert_ascii` must catch — but no such input exists with the current implementations. Updating the traceability description is the minimum fix. | New |
| R-02 | Minor | `tests/foundations/test_model_client.py` > `test_a_failed_call_is_recorded_as_an_error_outcome`; `meaninggate/foundations/model_client.py` > `invoke_and_record` | The test verifies that a failed call produces an error iteration (outcome_kind, error_class, answer_value, retry_attempts all asserted). It does NOT assert the `provider_request_identifier` value — specifically that it follows the `error:{iteration_identifier}` scheme. The scheme is load-bearing for the duplicate-identifier guard (BR1.3): if two calls use the same `iteration_identifier` and both fail, both produce `error:it-1`, and the second is refused by `append_iteration`. No test covers this. | Add an assertion in the existing test that `iterations[0].provider_request_identifier == "error:it-1"` (or the relevant iteration_identifier). Optionally add a second test verifying that two failed calls with the same `iteration_identifier` raise `DuplicateProviderRequestIdentifier` rather than silently misbehaving. | New |
| R-03 | Minor | `aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/foundations/code-generation/traceability.json` > BR1.11 target; `tests/foundations/test_run_record.py` | BR1.11 requires `authored_query_text` to be recorded per ungoverned iteration. The traceability states OK: "set for ungoverned iterations; carried through the serializer and the reader." The `_iteration` helper does set the field, the serializer includes it in `ITERATION_LINE_KEYS`, and the reader calls `payload.get("authored_query_text")`. However, no test asserts the round-tripped value — none reads back an appended iteration and checks that `iterations[0].authored_query_text` equals the value that was written. | Add a single assertion to an existing test (e.g., `test_error_outcomes_are_distinguishable_from_successes` or a new test) that round-trips `authored_query_text` through write and read and asserts the recovered value. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `pytest -q` | 63 passed in 0.28s | All 54 unit tests plus 9 pre-existing tests pass clean |
| `ruff check meaninggate/ tests/` | All checks passed! | No lint violations |
| `ruff format --check meaninggate/ tests/` | 11 files already formatted | Formatting is clean |
| `mypy` | Success: no issues found in 5 source files | Full type-check pass; scoped boto3/botocore override is the only suppression |
| `python six-denial-rates.py \| sha256sum` | `096eb20d63602fb9afe416947cd953906ab2313a237b26192231164d71783ee7` | Frozen reference digest matches exactly; reference file is untouched |
| Mutation: whitelist serializer (`_iteration_line` → expose extra keys via dir()) | Test FAILED (1 failed) from /tmp/mg_test directory | `test_extra_attribute_on_the_source_produces_no_extra_key` correctly detects the mutation |
| Mutation: ordering swap (`neutralise(assert_ascii(text))`) | Test PASSED (1 passed) from /tmp/mg_ov_test directory | `test_neutralisation_runs_before_the_ascii_assertion` does NOT detect the reversed order — see R-01 |

### Empirically confirmed: tests that go red under real defects

- `test_extra_attribute_on_the_source_produces_no_extra_key`: confirmed FAILS when `_iteration_line` exposes extra attributes (mutation tested in /tmp/mg_test with `/tmp/mg_test/meaninggate/foundations/run_record.py` mutated to use `dir(iteration)` to dump additional keys)
- All 4 read-failure tests confirmed by code inspection: each raises a distinct typed exception class that pytest.raises checks
- `test_assert_ascii_rejects_a_non_ascii_character`: confirmed by code inspection (calls `assert_ascii` with a box-drawing character, ordinal > 128)
- `test_no_canned_answer_path_exists`: confirmed by code inspection (fatal error path never returns a response; pytest.raises catches the raise)

### Summary

The foundations unit is mechanically sound: 63 tests pass, all tooling is clean, and the frozen reference digest is untouched. BR1.5 (the previously unimplemented error-recording contract) is now covered with an implementation and a test that goes red on the relevant defect. The three findings are Minor: one traceability overclaim about what a test proves (the ordering test passes even with swapped order, though the current implementation is correct), one gap in a test for the `error:<id>` identifier scheme, and one missing round-trip assertion for `authored_query_text`. None blocks a developer from implementing the next layer from this unit's public surface.

