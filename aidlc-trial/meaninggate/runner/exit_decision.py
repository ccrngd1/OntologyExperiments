"""The closed exit register, its one decision, and the trailer's words (`BR10`).

Statuses are 0, 1 and 2 and nothing else. `decide` checks the reasons in one order:
could not start, could not complete, a failed check, the spread outside its band,
the thesis not demonstrated, and otherwise the command's own "complete". So 1
outranks 2, and 2 outranks 0 (`BR10.1`). The runner computes no threshold and reads
no boolean: `failed_count` and `thesis_outcome` are `C15`'s, and the band position is
U8's.

`EXIT_REGISTER` is the one literal that `--help`, the README and their tests quote,
so the three cannot drift apart (`BR1.8`, `BR14.6`).
"""

from __future__ import annotations

import textwrap
from dataclasses import dataclass
from enum import IntEnum, StrEnum

from meaninggate.verification.catalogue import ThesisOutcome


class ExitStatus(IntEnum):
    ALL_GOOD = 0
    BROKEN = 1
    THESIS_NOT_DEMONSTRATED = 2


class ExitReason(StrEnum):
    ALL_GOOD = "all_good"
    MODEL_FREE_COMPLETE = "model_free_complete"
    SIX_DEFINITIONS_COMPLETE = "six_definitions_complete"
    SCORING_COMPLETE = "scoring_complete"
    CHECK_FAILED = "check_failed"
    COULD_NOT_START = "could_not_start"
    COULD_NOT_COMPLETE = "could_not_complete"
    SPREAD_OUTSIDE_BAND = "spread_outside_band"
    THESIS_NOT_DEMONSTRATED = "thesis_not_demonstrated"


STATUS_OF: dict[ExitReason, ExitStatus] = {
    ExitReason.ALL_GOOD: ExitStatus.ALL_GOOD,
    ExitReason.MODEL_FREE_COMPLETE: ExitStatus.ALL_GOOD,
    ExitReason.SIX_DEFINITIONS_COMPLETE: ExitStatus.ALL_GOOD,
    ExitReason.SCORING_COMPLETE: ExitStatus.ALL_GOOD,
    ExitReason.CHECK_FAILED: ExitStatus.BROKEN,
    ExitReason.COULD_NOT_START: ExitStatus.BROKEN,
    ExitReason.COULD_NOT_COMPLETE: ExitStatus.BROKEN,
    ExitReason.SPREAD_OUTSIDE_BAND: ExitStatus.BROKEN,
    ExitReason.THESIS_NOT_DEMONSTRATED: ExitStatus.THESIS_NOT_DEMONSTRATED,
}

#: The register, as `--help` and the README state it (`BR1.8`, `BR14.6`).
EXIT_REGISTER: tuple[tuple[int, str], ...] = (
    (ExitStatus.ALL_GOOD, "all good"),
    (
        ExitStatus.BROKEN,
        "the demo is broken or could not run, or the run could not complete",
    ),
    (ExitStatus.THESIS_NOT_DEMONSTRATED, "the thesis was not demonstrated"),
)
PRECEDENCE = "1 outranks 2"
PRECEDENCE_SENTENCE = (
    "When more than one applies, 1 outranks 2, and 2 outranks 0: broken outranks "
    "not demonstrated."
)
COLUMN_ASSUMPTION = "The output assumes a terminal 80 columns wide."

#: The commands that decide their own "complete" reason.
_COMPLETE_BY_COMMAND: dict[str, ExitReason] = {
    "full_run": ExitReason.ALL_GOOD,
    "model_free": ExitReason.MODEL_FREE_COMPLETE,
    "six_definitions": ExitReason.SIX_DEFINITIONS_COMPLETE,
    "scoring_run": ExitReason.SCORING_COMPLETE,
}
#: U8's `SpreadReading.position` word for a spread outside its band.
OUTSIDE_BAND = "outside"


def decide(
    command: str,
    *,
    could_not_start: bool = False,
    could_not_complete: bool = False,
    failed_count: int | None = None,
    thesis_outcome: str | None = None,
    spread_position: str | None = None,
) -> ExitReason:
    """The one decision, in precedence order. Each input has one source (`SD2`).

    `thesis_outcome` and `spread_position` are the string values of `C15`'s
    `ThesisOutcome` and U8's `SpreadReading.position`.
    """
    if could_not_start:
        return ExitReason.COULD_NOT_START
    if could_not_complete:
        return ExitReason.COULD_NOT_COMPLETE
    if failed_count:
        return ExitReason.CHECK_FAILED
    if spread_position == OUTSIDE_BAND:
        return ExitReason.SPREAD_OUTSIDE_BAND
    if thesis_outcome == ThesisOutcome.NOT_DEMONSTRATED:
        return ExitReason.THESIS_NOT_DEMONSTRATED
    return _COMPLETE_BY_COMMAND[command]


@dataclass(frozen=True, slots=True)
class Outcome:
    """What a command decided, and the trailer's sentence for it."""

    reason: ExitReason
    sentence: str


def status_of(reason: ExitReason) -> int:
    return int(STATUS_OF[reason])


def help_lines() -> tuple[str, ...]:
    """The exit register as `--help` prints it."""
    return (
        "Exit statuses:",
        *(f"  {status}  {meaning}" for status, meaning in EXIT_REGISTER),
        *textwrap.wrap(PRECEDENCE_SENTENCE, width=79),  # within the 80 columns
        COLUMN_ASSUMPTION,
    )


# --- the trailer's words (`BR10.3`, mockups § 10) ------------------------------------


def all_good_words(passed: int) -> str:
    return (
        f"all {passed} verification checks passed; the governed answer verified "
        "against ground truth and the two agents diverged as expected."
    )


def check_failed_words() -> str:
    return (
        "a verification check failed - the demo is broken; the contrast above is "
        "shown in full but this run does not support the correctness claim."
    )


def thesis_not_demonstrated_words() -> str:
    return (
        "no divergence appeared - the thesis was not demonstrated; every "
        "verification check passed and the governed answer still verified against "
        "ground truth."
    )


def model_free_complete_words(passed: int, skipped: int) -> str:
    return (
        f"all {passed} runnable checks passed; {skipped} checks were skipped for "
        "lack of model access, so the two-agent contrast was not produced in this run."
    )


def model_free_check_failed_words() -> str:
    return (
        "a verification check failed - the demo is broken; this model-free run "
        "does not support the correctness claim."
    )


def six_definitions_words(ratio_text: str, *, within: bool) -> str:
    if within:
        return (
            f"six definitions computed over identical rows; spread ratio "
            f"{ratio_text}x is within the expected band. No model was used."
        )
    return (
        "six definitions computed, but the spread ratio is outside the expected "
        f"band: {ratio_text}x. No model was used."
    )


def scoring_complete_words() -> str:
    return (
        "the refusal evaluation was scored and its results written; the scores are "
        "a measurement, not a verdict on the run."
    )


def could_not_start_words(cause: str) -> str:
    return f"the demo could not run - {cause}."


def could_not_complete_words(stage: str) -> str:
    return (
        f"the demo could not complete - {stage} stopped with an error; see the "
        "message above."
    )
