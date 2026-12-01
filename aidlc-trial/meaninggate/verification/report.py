"""`C15`'s rows and report, and `settle`: the unit's one state-derivation site (`SD7`).

A check module returns a `Finding` - its differences, its detail lines, and an
optional reason it could not run - and never a state. `settle` is the only place in
`meaninggate/verification/` that calls U2's `derive_check_state` or constructs a
`CheckResult`, and `tests/verification/_static_scan.py`'s `state_assignments` scan
holds that to one site.

Every row is validated as it is built (`BR11.2`, `NFR4.6`, `NFR14.1`), and every
report is validated as it is assembled (`BR11.4`), so a malformed row never reaches
U9. A refused row is a programmer error in this unit, not a verification outcome.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

from meaninggate.foundations.output_vocabulary import CheckState, derive_check_state
from meaninggate.verification.catalogue import (
    ALLOWED_STATES,
    CARRIES_A_VERDICT,
    FULL_RUN_ROWS,
    MODEL_FREE_ROWS,
    ROW_NAMES,
    CheckIdentifier,
    ThesisOutcome,
    emitted_rows,
)

if TYPE_CHECKING:  # pragma: no cover - typing only
    from meaninggate.verification.distribution import DistributionObservation

_TOKEN_WORD = re.compile(r"\s*(PASS|FAIL|REPORTED|SKIPPED)\b")
_PRINTABLE_ASCII = re.compile(r"[\x20-\x7e]*")


class CheckResultRefused(Exception):
    """A malformed row or report, refused at construction. A defect in this unit."""


@dataclass(frozen=True, slots=True)
class Finding:
    """What a check module found. It carries no state: `settle` derives that."""

    expected: str
    observed: str
    details: tuple[str, ...]
    differences: tuple[str, ...] = ()
    could_not_run_reason: str | None = None
    name: str = ""


@dataclass(frozen=True, slots=True)
class CheckResult:
    """One row of the VERIFICATION section (`C15` as amended)."""

    check_identifier: CheckIdentifier
    name: str
    state: CheckState
    expected: str
    observed: str
    details: tuple[str, ...]

    def __post_init__(self) -> None:
        refuse_malformed_row(self)


def refuse_malformed_row(row: CheckResult) -> None:
    """Called from `CheckResult.__post_init__` (`BR11.2`, `NFR4.6`, `NFR14.1`)."""
    if not row.details:
        raise CheckResultRefused(f"{row.check_identifier.value}: no detail line")
    if not row.name:
        raise CheckResultRefused(f"{row.check_identifier.value}: no name")
    for text in (row.name, row.expected, row.observed, *row.details):
        if not _PRINTABLE_ASCII.fullmatch(text):
            raise CheckResultRefused(f"not printable ASCII: {text!r}")
    if any(_TOKEN_WORD.match(detail) for detail in row.details):
        raise CheckResultRefused("a detail line begins with a token word")
    if row.state not in ALLOWED_STATES[row.check_identifier]:
        raise CheckResultRefused(
            f"{row.state.value} is not allowed on {row.check_identifier.value}"
        )
    if row.state is not CheckState.SKIPPED and not (row.expected and row.observed):
        raise CheckResultRefused(
            f"{row.check_identifier.value}: expected and observed may be empty only "
            "on a SKIPPED row"
        )


def settle(identifier: CheckIdentifier, finding: Finding) -> CheckResult:
    """The one call site of `derive_check_state` in `meaninggate/verification/`."""
    state = derive_check_state(
        could_not_run=finding.could_not_run_reason is not None,
        carries_a_verdict=CARRIES_A_VERDICT[identifier],
        passed=not finding.differences,
    )
    return CheckResult(
        check_identifier=identifier,
        name=finding.name or ROW_NAMES[identifier],
        state=state,
        expected=finding.expected,
        observed=finding.observed,
        details=finding.details,
    )


def skipped(reason: str) -> Finding:
    """A finding for a row whose input is absent by design; the reason is its detail."""
    return Finding(
        expected="", observed="", details=(reason,), could_not_run_reason=reason
    )


@dataclass(frozen=True, slots=True)
class VerificationReport:
    """`C15`'s report: rows in catalogue order, the distribution, the outcome."""

    checks: tuple[CheckResult, ...]
    distribution: DistributionObservation | None
    thesis_outcome: ThesisOutcome

    def __post_init__(self) -> None:
        identifiers = tuple(row.check_identifier for row in self.checks)
        if len(set(identifiers)) != len(identifiers):
            raise CheckResultRefused(f"a row identifier appears twice: {identifiers}")
        model_free = (
            CheckIdentifier.GOVERNED_CLAIM_PATH_MATCHES_GROUND_TRUTH_MANIFEST
            in identifiers
        )
        expected = emitted_rows(
            MODEL_FREE_ROWS if model_free else FULL_RUN_ROWS,
            gate_could_not_run=(
                CheckIdentifier.VALIDATION_GATE_COULD_NOT_RUN in identifiers
            ),
        )
        if identifiers != expected:
            raise CheckResultRefused(
                f"rows {[i.value for i in identifiers]} are not the "
                f"{'model_free' if model_free else 'full_run'} rows in catalogue "
                f"order {[i.value for i in expected]}"
            )
        if (self.thesis_outcome is ThesisOutcome.NOT_EVALUATED) != model_free:
            raise CheckResultRefused(
                "thesis_outcome is not_evaluated if and only if the run is model_free"
            )
        if (self.distribution is None) != model_free:
            raise CheckResultRefused(
                "distribution is None if and only if the run is model_free"
            )

    @property
    def failed_count(self) -> int:
        """Counts `FAIL` only. `REPORTED` and `SKIPPED` are excluded (`BR11.3`)."""
        return sum(1 for row in self.checks if row.state is CheckState.FAIL)
