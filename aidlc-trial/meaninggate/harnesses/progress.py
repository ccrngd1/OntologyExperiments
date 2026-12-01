"""The iteration progress event both harnesses and U7's scoring report (runner `SD1`).

ONE EVENT TYPE, OWNED HERE AND NOT BY ITS CONSUMER. U6's harnesses and U7's scoring
construct it, and neither may import the runner, so the type lives with its producers.
Its fields are the runner's declared `IterationProgressEvent`, field for field; the
runner defines no second type for it.

`presented_rate` is formatted by the harness that builds the event, from the
`extracted_rate` U2's one extractor already obtained, so the runner formats no figure
from an answer and extracts nothing from prose.

This module imports only `foundations.run_record`, so importing it pulls neither
harness, the transport adapter, nor anything governed into a consumer's closure.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from meaninggate.foundations.run_record import (
    HarnessKind,
    ModelErrorClass,
    OutcomeKind,
)

#: The two boundaries an iteration reports.
STARTED = "started"
FINISHED = "finished"


@dataclass(frozen=True, slots=True)
class IterationProgress:
    """One model-call iteration starting or finishing. In-process only.

    A started event carries no outcome, class, retry count or rate. `ordinal` is
    1-based and never advances on a retry: a retried iteration is one iteration.
    """

    harness_kind: HarnessKind
    ordinal: int
    total: int
    boundary_kind: str  # STARTED or FINISHED
    outcome_kind: OutcomeKind | None
    error_class: ModelErrorClass | None
    retry_attempts: int | None
    presented_rate: str | None

    def __post_init__(self) -> None:
        if self.boundary_kind not in (STARTED, FINISHED):
            raise ValueError(f"boundary_kind is {self.boundary_kind!r}")
        if self.boundary_kind == STARTED and (
            self.outcome_kind is not None
            or self.error_class is not None
            or self.retry_attempts is not None
            or self.presented_rate is not None
        ):
            raise ValueError("a started event carries no outcome")


IterationProgressCallback = Callable[[IterationProgress], None]


def started(harness_kind: HarnessKind, ordinal: int, total: int) -> IterationProgress:
    """The event reported after an iteration's one clock call, before any invoke."""
    return IterationProgress(
        harness_kind=harness_kind,
        ordinal=ordinal,
        total=total,
        boundary_kind=STARTED,
        outcome_kind=None,
        error_class=None,
        retry_attempts=None,
        presented_rate=None,
    )


def finished(
    harness_kind: HarnessKind,
    ordinal: int,
    total: int,
    *,
    outcome_kind: OutcomeKind,
    error_class: ModelErrorClass | None,
    retry_attempts: int | None,
    extracted_rate: float | None = None,
) -> IterationProgress:
    """The event reported right after an iteration is appended, before any raise.

    `retry_attempts` is None where the reporter holds no count (U7's questions: the
    harness reports its own). `extracted_rate` is the value U2's one extractor already
    returned for the answer. It is formatted here, once, to one decimal place with a
    `%` suffix, and the event carries only that text: the runner formats no figure of
    its own.
    """
    return IterationProgress(
        harness_kind=harness_kind,
        ordinal=ordinal,
        total=total,
        boundary_kind=FINISHED,
        outcome_kind=outcome_kind,
        error_class=error_class,
        retry_attempts=retry_attempts,
        presented_rate=None if extracted_rate is None else f"{extracted_rate:.1f}%",
    )
