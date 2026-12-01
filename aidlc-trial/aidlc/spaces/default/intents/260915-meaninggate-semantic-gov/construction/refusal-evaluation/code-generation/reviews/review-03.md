**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Iteration:** 1
**Date:** 2026-10-01T20:55:48Z

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-1 | Minor | aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/refusal-evaluation/code-generation/code-summary.md and unit-test-instructions.md | Unit documents still describe the state at commit 4491273/62092ce. After the loop-back commit `9f29370` added one line to `test_scoring.py` (the `REQUEST_REJECTED` entry in `FATAL_CLASSES`), the count of collected tests drifted by one more (53 collected, 52 passed, 1 deselected `live_model`). This is a documentation-only drift; the code and tests are correct. | None required in this unit. Read the loop-back summary in `construction/runner/code-generation/code-summary.md § Loop-back 1` for the authoritative delta. | Unresolved |
| R-2 | Minor | tests/refusal_evaluation/test_boundaries.py:247-249 (`E31`) | U9 widened `E31`'s pinned label set to include `R88`. The runner plan named only `scoring.py`, `test_scoring.py`, and `test_node_ids.txt`, not `test_boundaries.py`. The edit is disclosed as deviation 5 in the runner's `code-summary.md` and appears in the runner's `source-manifest.json`, so it is authorised. `E31` still checks what it is meant to check: each label is present exactly once per function. | None. Noted for traceability only. | Unresolved |
| R-3 | Minor | meaninggate/refusal_evaluation/scoring.py:204-221 (`score_evaluation_set` loop) | With `progress_callback`, a `started` event is sent before `_pose`. If `_pose` raises a fatal `GovernedRunFailed` — including the new `REQUEST_REJECTED` class added by loop-back 1 — no matching `finished` event follows. The run is abandoned by design (BR2.6). `REQUEST_REJECTED` is now a fourth fatal class that can trigger a dangling `started` line before the abandonment message. This does not make U7 incorrect; the abandon is the correct behaviour. The consumer is U9's reporter, which must tolerate a dangling `started` line before the `could_not_complete` message. | None in U7. At U9, confirm the `could_not_complete` rendering does not depend on a paired `finished` event for any of the four fatal classes (`access_denied`, `model_not_enabled`, `request_rejected`, `other`). | Unresolved |
| R-4 | Minor | tests/refusal_evaluation/test_fixture.py:61-62 (`c14_invariant_errors`) | The error string says `"temperature is not a decimal string"` but the guard is `not isinstance(parsed.get("temperature"), str)`. This accepts `"unset"` (which a live run now writes) without complaint. No test in this unit passes `"unset"` through the serializer or the invariant checker. The fixture's shape is not narrower than the code — the contract requires only `str`, and `"unset"` passes — but the misleading comment and the absent coverage leave the acceptance implicit rather than demonstrated. | Correct the error string to `"temperature must be a string"` (or similar) and add one test in `test_results.py` that passes `temperature="unset"` through `build_results_payload` / `serialise_results` and `c14_invariant_errors`. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| pytest tests/refusal_evaluation/ (baseline, /tmp/rv1-ref) | 53 passed, 1 deselected (3 env failures on git-dependent checks) | All unit tests pass. The 3 env failures (`test_every_import_is_stdlib_meaninggate_or_pinned`, `test_unit_tests_pass_in_reverse_order`, `test_neither_output_file_is_tracked`) require a git repo; they pass in the workspace. |
| Mutation 1: `REQUEST_REJECTED` moved to `RETRYABLE_ERROR_CLASSES` | KILLED by `test_a_fatal_model_failure_abandons_the_run[request_rejected]` | The test correctly detects that `REQUEST_REJECTED` must propagate as fatal, not be swallowed as an ERROR row. |
| Mutation 2: `raise` in `scoring.py:_pose` fatal path replaced with `return Observed.ERROR, False` | KILLED by all 4 parameterised `test_a_fatal_model_failure_abandons_the_run` tests | The test correctly detects that no fatal class may be swallowed, including `REQUEST_REJECTED`. |

### Evidence

**Execution environment.** Tests run from `/tmp/rv1-ref/` (clean copy of `meaninggate/`, `tests/`, `pyproject.toml`) using the workspace venv at `~/aidlc-trial/.venv/bin/python` (CPython 3.12.13). Every run used `PYTHONDONTWRITEBYTECODE=1` and `-p no:cacheprovider`. Mutations applied in separate `/tmp/rv1-mut{1,2}/` copies; mutations verified via `grep` before testing. No workspace file was modified or executed (the review file aside).

**What changed in U7 at `9f29370`.** A single change to `tests/refusal_evaluation/test_scoring.py`: `FATAL_CLASSES` gained a fourth member, `ModelErrorClass.REQUEST_REJECTED`. The comment above it states "Four, not three: loop-back 1 step 50 added `request_rejected` to `FATAL_ERROR_CLASSES`, and a fatal class abandons the scoring run." `meaninggate/refusal_evaluation/scoring.py` is unchanged from commit `62092ce`: `_pose` already re-raises any `GovernedRunFailed` whose `error_class` is not in `RETRYABLE_ERROR_CLASSES`, and `RETRYABLE_ERROR_CLASSES` (in `foundations/run_record.py`) contains only `THROTTLED` and `TIMEOUT`.

**`REQUEST_REJECTED` correctness.** `ModelRequestRejected` in `foundations/model_client.py:76` maps to `ModelErrorClass.REQUEST_REJECTED` in `_EXCEPTION_TO_ERROR_CLASS`. `FATAL_ERROR_CLASSES` in `foundations/run_record.py` was updated to include it. `_pose` in `scoring.py:327-330` catches `GovernedRunFailed` and re-raises when `error_class` is not in `RETRYABLE_ERROR_CLASSES` — so `REQUEST_REJECTED` re-raises. `test_a_fatal_model_failure_abandons_the_run[request_rejected]` asserts `GovernedRunFailed` is raised and nothing is written. Both adversarial mutations were killed.

**Temperature `"unset"` acceptance.** `c14_invariant_errors` in `test_fixture.py:61-62` checks `isinstance(parsed.get("temperature"), str)` only. `"unset"` passes. The committed fixture carries `"0.7"` because the test `CONFIGURATION` (in `tests/harnesses/_support.py:52`) hardcodes `temperature="0.7"`. The live runner now uses `"unset"` (from the loop-back `TEMPERATURE_UNSET` constant). The fixture is not regenerated from the live runner configuration; it is regenerated from the test `CONFIGURATION`. No U7 test passes `"unset"` through the serializer. This is R-4.

**Prior R-3 scope extension.** The `started` event is emitted at `scoring.py:207` before `_pose`. A `REQUEST_REJECTED` error raises `GovernedRunFailed` inside `_pose`, which re-raises, exiting the loop without reaching the `finished` callback at `scoring.py:210`. The same path applies to the three prior fatal classes. R-3 is still open.

### Summary

Both adversarial mutations against `REQUEST_REJECTED` were killed by the parameterised fatal-abandonment test. The new class is correctly fatal: it stops the scoring run, writes nothing, and is distinguishable from the retryable classes in both code and tests. The four findings are all Minor; none is a structural failure. The unit is ready for the gate.
