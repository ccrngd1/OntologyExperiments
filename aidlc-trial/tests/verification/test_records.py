"""Checks V52-V53: the run record's integrity (`SD12`, `BR5.2`-`BR5.5`).

Every record here is written with the REAL U2 store under `tmp_path`, so the subject
under test is this unit's check over what U2's reader returns. If U2's reader is ever
fixed, U7's E41 inverts, and these controls still hold.
"""

from __future__ import annotations

from pathlib import Path

from meaninggate.foundations.output_vocabulary import CheckState
from meaninggate.foundations.run_record import (
    CommandName,
    HarnessKind,
    RunCompletion,
    RunRecordStore,
    completed_run_invariant_errors,
)
from meaninggate.verification.catalogue import CheckIdentifier
from meaninggate.verification.record_integrity import (
    record_integrity_findings,
    run_record_finding,
)
from meaninggate.verification.report import settle
from tests.verification._support import (
    full_run_iterations,
    iteration,
    run_header,
    write_record,
)

ROW = CheckIdentifier.UNGOVERNED_RUN_RECORD_WELL_FORMED_AND_COMPLETE


def _governed(header, count: int):
    return [
        iteration(header, n, harness=HarnessKind.GOVERNED, query=None)
        for n in range(1, count + 1)
    ]


def test_line_ownership_and_completion_on_the_e41_shape(tmp_path: Path) -> None:
    """V52 (`BR5.2`, `BR5.3`, `BR5.5`): U7's E41 record, rebuilt, fails on both counts.

    Five abandoned iterations, then a 45-iteration re-run onto the same file. Control:
    a single well-formed complete record passes.
    """
    path = tmp_path / "refusal-evaluation-run-record.jsonl"
    abandoned = run_header("run-scoring-abandoned", CommandName.SCORING_RUN, 45)
    write_record(path, abandoned, _governed(abandoned, 5), complete=False)
    rerun = run_header("run-scoring-rerun", CommandName.SCORING_RUN, 45)
    store = RunRecordStore(path)
    store.open_run(rerun)
    for item in _governed(rerun, 45):
        store.append_iteration(item, rerun)
    store.close_run(RunCompletion(rerun.run_record_identifier, "2026-09-28T01:00Z", 45))

    read = RunRecordStore(path).read()
    assert completed_run_invariant_errors(read) == (), "U2 sees nothing (E41)"
    problems = record_integrity_findings(read)
    assert "5 iterations belong to another run than run-scoring-rerun" in problems
    assert "45 declared, 50 present" in problems

    incomplete_path = tmp_path / "incomplete.jsonl"
    header = run_header("run-crashed", CommandName.FULL_RUN, 23)
    write_record(incomplete_path, header, full_run_iterations(header), complete=False)
    crashed = record_integrity_findings(RunRecordStore(incomplete_path).read())
    assert crashed == ("the run did not end normally: no completion record",)

    good_path = tmp_path / "good.jsonl"
    good = run_header("run-good", CommandName.FULL_RUN, 23)
    write_record(good_path, good, full_run_iterations(good))
    row = settle(ROW, run_record_finding(RunRecordStore(good_path).read()))
    assert row.state is CheckState.PASS
    failing = settle(ROW, run_record_finding(read))
    assert failing.state is CheckState.FAIL
    assert settle(ROW, run_record_finding(None)).state is CheckState.SKIPPED


def test_run_record_invariants_are_quoted_as_details(tmp_path: Path) -> None:
    """V53 (`BR5.4`, `NFR6.1`): U2's own messages, verbatim, on the row.

    One record with 19 ungoverned iterations; one with 22 iterations against 23
    expected. Control: 23 iterations with 20 ungoverned passes.
    """
    cases = {
        "nineteen": full_run_iterations(
            run_header("run-19", CommandName.FULL_RUN, 23), ungoverned=19, governed=4
        ),
        "twenty_two": full_run_iterations(
            run_header("run-22", CommandName.FULL_RUN, 23), ungoverned=20, governed=2
        ),
    }
    for label, items in cases.items():
        identifier = items[0].run_record_identifier
        header = run_header(identifier, CommandName.FULL_RUN, 23)
        path = write_record(tmp_path / f"{label}.jsonl", header, items)
        read = RunRecordStore(path).read()
        u2 = completed_run_invariant_errors(read)
        assert len(u2) == 1
        row = settle(ROW, run_record_finding(read))
        assert row.state is CheckState.FAIL
        assert f"violation: {u2[0]}" in row.details

    header = run_header("run-23", CommandName.FULL_RUN, 23)
    path = write_record(tmp_path / "control.jsonl", header, full_run_iterations(header))
    assert settle(ROW, run_record_finding(RunRecordStore(path).read())).state is (
        CheckState.PASS
    )
