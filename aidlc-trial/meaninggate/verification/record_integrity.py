"""Run-record integrity, for the full-run record and the scoring record (`SD12`).

U2's store owns the format and reads it fail-closed; this unit never parses `C6`
itself (`BR5.1`). But U2's reader does not match an iteration's run identifier with
its header, nor the completion's declared count with the iterations present, so a
record holding an abandoned run followed by a re-run reads as one complete run (U7's
characterisation test E41). `record_integrity_findings` is the check that closes
that gap, and it is used for both records (`BR5.2`, `BR5.3`). This unit does not
change U2's reader (`BR5.5`).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from meaninggate.foundations.run_record import completed_run_invariant_errors
from meaninggate.verification.report import Finding, skipped

if TYPE_CHECKING:  # pragma: no cover - typing only
    from meaninggate.foundations.run_record import ReadRunRecord

MODEL_FREE_RECORD_REASON = (
    "no model access; no run record is written for a model-free run"
)


def record_integrity_findings(read: ReadRunRecord) -> tuple[str, ...]:
    """One line per violation: ownership, completion, and U2's invariants quoted."""
    header = read.header
    problems: list[str] = []
    foreign = [
        item
        for item in read.iterations
        if item.run_record_identifier != header.run_record_identifier
    ]
    if foreign:
        problems.append(
            f"{len(foreign)} iterations belong to another run than "
            f"{header.run_record_identifier}"
        )
    mismatched = [
        item
        for item in read.iterations
        if item.model_identifier != header.model_identifier
        or item.temperature != header.temperature
    ]
    if mismatched:
        problems.append(
            f"{len(mismatched)} iterations differ from the header's model or "
            "temperature"
        )
    completion = read.completion
    if completion is None:
        problems.append("the run did not end normally: no completion record")
        return tuple(problems)
    if completion.run_record_identifier != header.run_record_identifier:
        problems.append(
            f"the completion belongs to {completion.run_record_identifier}, not "
            f"{header.run_record_identifier}"
        )
    if completion.iteration_count != len(read.iterations):
        problems.append(
            f"{completion.iteration_count} declared, {len(read.iterations)} present"
        )
    problems.extend(completed_run_invariant_errors(read))
    return tuple(problems)


def run_record_finding(read: ReadRunRecord | None) -> Finding:
    """`ungoverned_run_record_well_formed_and_complete`; SKIPPED on model-free."""
    if read is None:
        return skipped(MODEL_FREE_RECORD_REASON)
    problems = record_integrity_findings(read)
    header = read.header
    distinct = len({item.provider_request_identifier for item in read.iterations})
    details = [
        f"run record {header.run_record_identifier} (U2 store) checked for ownership, "
        "completion and U2's completed-run invariants",
        f"{len(read.iterations)} iterations; {distinct} distinct provider request "
        "identifiers",
        *(f"violation: {problem}" for problem in problems),
    ]
    return Finding(
        expected="every line owned by the header's run, complete, invariants hold",
        observed=f"{len(problems)} violations",
        details=tuple(details),
        differences=problems,
    )
