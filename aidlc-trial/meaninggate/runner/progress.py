"""PROGRESS: one reporter owns every progress byte, on stdout (`SD7`, `BR4`).

A stage's start is written and flushed BEFORE its work, so the long silences - the
warehouse load and the gate - sit inside an announced line. An iteration's start is
written when U6 or U7 reports it, which is after the iteration's clock call and
before its first model call. The finish completes the line with its outcome.

Two modes, resolved once at start-up (`C1`):

- append: each event completes its own line, so a stage or an iteration is exactly
  one line;
- inline: the finished form rewrites the in-flight line from its start with `\\r`,
  and is then left on screen. Stripping the rewrites gives the append bytes exactly.

The counter is the event's `ordinal`, which never advances on a retry. A retry shows
as "retry n"; no cause is invented, because the record keeps none (`BR4.4`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from meaninggate.foundations.run_record import HarnessKind, OutcomeKind
from meaninggate.harnesses.progress import STARTED
from meaninggate.runner.clock import Clock
from meaninggate.runner.output_stream import OutputStream

if TYPE_CHECKING:  # pragma: no cover - typing only
    from meaninggate.harnesses.progress import IterationProgress

#: The column at which "done" and every outcome begin (mockups § 4).
OUTCOME_COLUMN = 53

#: Stage labels, in domain terms (`BR4.2`, `StageProgressEvent.stage_name`).
STAGE_NAMES = (
    "generating_world",
    "building_warehouse",
    "validating_ontology",
    "governed_harness",
    "ungoverned_harness",
    "verifying_against_ground_truth",
    "scoring_evaluation_set",
)
NOT_RUN_OUTCOME = "not run (no model access)"


@dataclass(frozen=True, slots=True)
class StageProgressEvent:
    """One stage boundary, as it was rendered. In-process only."""

    event_identifier: str
    invocation_identifier: str
    stage_name: str
    boundary_kind: str  # started | finished | not_run
    emitted_at: str
    stage_ordinal: int
    stage_total: int
    summary_text: str | None


@dataclass
class ProgressReporter:
    """The one progress writer. `rewrite` is the resolved inline mode."""

    stream: OutputStream
    stage_total: int
    rewrite: bool
    invocation_identifier: str = ""
    clock: Clock | None = None
    events: list[StageProgressEvent] = field(default_factory=list)
    #: The stage in progress, in words, for a stop's trailer (`BR10.3`).
    current_stage: str = "start-up"
    _open_line: str | None = None
    _scoring_annotation_retries: int = 0
    _scoring_annotation_class: str | None = None

    # --- lines -----------------------------------------------------------------------

    def _start(self, text: str) -> None:
        self.close_open_line()
        self._open_line = text
        self.stream.write(text, flush=True)

    def _finish(self, outcome: str) -> None:
        text = self._open_line or ""
        width = OUTCOME_COLUMN - len(text)
        padding = " " * (width if width > 0 else 1)
        prefix = "\r" + text if self.rewrite else ""
        self.stream.write(f"{prefix}{padding}{outcome}\n", flush=True)
        self._open_line = None

    def close_open_line(self) -> None:
        """Complete any open line before anything else prints (a stop, a block)."""
        if self._open_line is None:
            return
        if self._scoring_annotation_class is not None:
            self._finish(f"error: {self._scoring_annotation_class}")
            return
        self.stream.write("\n", flush=True)
        self._open_line = None

    def _record(self, ordinal: int, name: str, kind: str, summary: str | None) -> None:
        emitted = self.clock() if self.clock is not None else ""
        self.events.append(
            StageProgressEvent(
                event_identifier=f"{self.invocation_identifier}:stage:{len(self.events)}",
                invocation_identifier=self.invocation_identifier,
                stage_name=name,
                boundary_kind=kind,
                emitted_at=emitted,
                stage_ordinal=ordinal,
                stage_total=self.stage_total,
                summary_text=summary,
            )
        )

    # --- stages ----------------------------------------------------------------------

    def enter(self, stage: str) -> None:
        """Name the stage in progress without printing (the six-rate command)."""
        self.current_stage = stage

    def stage_started(self, ordinal: int, name: str, label: str) -> None:
        self._record(ordinal, name, "started", None)
        self.current_stage = f"stage {ordinal}, {label[0].lower()}{label[1:]}"
        self._start(f"[{ordinal}/{self.stage_total}] {label}")

    def stage_finished(self, ordinal: int, name: str, summary: str) -> None:
        self._record(ordinal, name, "finished", summary)
        self._finish(f"done  {summary}" if summary else "done")

    def stage_not_run(self, ordinal: int, name: str, label: str) -> None:
        self._record(ordinal, name, "not_run", NOT_RUN_OUTCOME)
        self._start(f"[{ordinal}/{self.stage_total}] {label}")
        self._finish(NOT_RUN_OUTCOME)

    # --- the four callbacks, each an `IterationProgressCallback` ---------------------

    def governed_iteration(self, event: IterationProgress) -> None:
        self.current_stage = "stage 4, the governed harness"
        self._iteration(event, 4, "Governed harness, run")

    def ungoverned_iteration(self, event: IterationProgress) -> None:
        self.current_stage = "stage 5, the ungoverned harness"
        self._iteration(event, 5, "Ungoverned harness, run")

    def scoring_question(self, event: IterationProgress) -> None:
        self.current_stage = f"stage {self.stage_total}, scoring"
        if event.boundary_kind == STARTED:
            self._scoring_annotation_retries = 0
            self._scoring_annotation_class = None
            self._start(
                f"[{self.stage_total}/{self.stage_total}] Scoring, question "
                f"{event.ordinal} of {event.total}"
            )
            return
        if event.outcome_kind is OutcomeKind.ERROR:
            outcome = (
                f"error: {self._scoring_annotation_class}"
                if self._scoring_annotation_class
                else "error"
            )
        else:
            outcome = "done"
        self._scoring_annotation_class = None
        self._finish(_with_retries(outcome, self._scoring_annotation_retries))

    def scoring_harness_iteration(self, event: IterationProgress) -> None:
        """No line of its own: it annotates the open question line (`SD7`)."""
        if event.boundary_kind == STARTED:
            return
        self._scoring_annotation_retries = event.retry_attempts or 0
        self._scoring_annotation_class = (
            None if event.error_class is None else event.error_class.value
        )

    def _iteration(self, event: IterationProgress, stage: int, label: str) -> None:
        if event.boundary_kind == STARTED:
            self._start(
                f"[{stage}/{self.stage_total}] {label} {event.ordinal} of {event.total}"
            )
            return
        self._finish(_with_retries(_outcome_words(event), event.retry_attempts or 0))


#: Phase 19: the fifth outcome. `BR4.3` lists four; a loop that reached the turn
#: ceiling with no prose was shown as "done, no rate stated", which is what it was
#: recorded as, and is no longer either.
TURN_CEILING_WITHOUT_ANSWER_OUTCOME = "turn ceiling, no answer"


def _outcome_words(event: IterationProgress) -> str:
    """One of `BR4.3`'s four outcomes, or Phase 19's fifth."""
    if event.outcome_kind is OutcomeKind.ERROR:
        if event.error_class is None:
            return "error"
        return f"error: {event.error_class.value}"
    if event.outcome_kind is OutcomeKind.TURN_CEILING_WITHOUT_ANSWER:
        return TURN_CEILING_WITHOUT_ANSWER_OUTCOME
    if event.harness_kind is HarnessKind.UNGOVERNED:
        if event.presented_rate is None:
            return "done, no rate stated"
        return f"done  {event.presented_rate}"
    return "done"


def _with_retries(outcome: str, retries: int) -> str:
    return f"{outcome}, retry {retries}" if retries else outcome
