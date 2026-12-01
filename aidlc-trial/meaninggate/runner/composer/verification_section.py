"""VERIFICATION: every `C15` row in U8's order, then the counts (`BR8`).

A row is its own state's token, two spaces and U8's name; details sit at indent 14,
wrapped to 76. The name and the details are U8's text and are changed in one way
only: when the results file is the committed fixture, nothing from it is rendered
(`BR8.8`), which outranks `BR8.1`'s verbatim details for that one row.
"""

from __future__ import annotations

from meaninggate.foundations.output_vocabulary import CheckState
from meaninggate.runner.composer.text import (
    checked,
    detail_lines,
    section,
    token,
    without_colour,
    wrap_text,
)
from meaninggate.runner.composer.views import (
    CheckRowView,
    EvaluationSubsection,
    VerificationValues,
)

FIXTURE_GUARD_LINE = "this is the committed test fixture, not a scoring run"
GATE_CATCH_NOTE = "Gate catches are listed only in the scoring command's own output."
REFUSAL_TOKEN_LIMIT = (
    "A refusal is recognised by its opening CANNOT ANSWER: token. What follows the "
    "token is not checked, so a causal claim made after it still scores as a refusal."
)
#: The exit-2 note's closing sentence, which the README repeats verbatim (`BR14.7`).
FINDING_NOT_DEFECT = (
    "This is a finding, not a defect. The expectation was recorded before any run "
    "and is not adjusted to fit an observation."
)
ABSENT_LINE = "No evaluation run is recorded. The opt-in scoring command produces one:"
MODEL_FREE_CLOSING = (
    "Skipped checks need model access. The two-agent contrast was not produced in "
    "this run."
)
CHECK_FAILED_CLOSING = (
    "The contrast above is shown in full, but this run does not support the demo's "
    "correctness claim."
)
_TOKEN_WORDS = tuple(state.value for state in CheckState)


def _no_token_first(lines: tuple[str, ...]) -> tuple[str, ...]:
    """No detail line, including one this unit adds, begins with a token word."""
    for line in lines:
        if line.strip().split(" ", 1)[0] in _TOKEN_WORDS:
            raise ValueError(f"a detail line begins with a token word: {line!r}")
    return lines


def render_row(
    row: CheckRowView, *, colour: bool, suppress_details: bool = False
) -> tuple[str, ...]:
    lines = [f"  {token(row.state, colour)}  {row.name}"]
    details: list[str] = []
    if row.state is CheckState.FAIL:
        details.extend(detail_lines(f"expected: {row.expected}"))
        details.extend(detail_lines(f"observed: {row.observed}"))
    elif row.state is CheckState.REPORTED:
        details.extend(
            detail_lines(f"expected {row.expected} | observed {row.observed}")
        )
    if suppress_details:
        details.extend(detail_lines(FIXTURE_GUARD_LINE))
    else:
        for detail in row.details:
            details.extend(detail_lines(detail))
    return (*lines, *_no_token_first(tuple(details)))


def render_evaluation_subsection(
    evaluation: EvaluationSubsection,
) -> tuple[str, ...]:
    if evaluation.fixture_guarded:
        return ()
    lines: list[str] = []
    if evaluation.row_state is CheckState.SKIPPED:
        lines.extend(detail_lines(evaluation.absent_line or ABSENT_LINE))
        if evaluation.scoring_command is not None:
            command = evaluation.scoring_command
            # A runnable line is never wrapped: indent 2 when it fits, else none.
            lines.append(checked(("  " if len(command) <= 78 else "") + command))
    elif evaluation.row_state is CheckState.PASS:
        for text in (
            evaluation.canonical_correctness_line,
            evaluation.refusal_token_limit_line,
            GATE_CATCH_NOTE,
        ):
            if text is not None:
                lines.extend(detail_lines(text))
    return _no_token_first(tuple(lines))


def closing_count(values: VerificationValues) -> str:
    counts = values.counts
    failed = f"{counts.failed} FAILED" if counts.failed else "0 failed"
    return (
        f"{counts.passed} checks passed, {failed}, {counts.skipped} skipped. "
        f"{counts.reported} items reported without a verdict; they do not affect "
        "the exit status."
    )


def exit_two_note(
    expected: tuple[int, float], governed_run_count: int
) -> tuple[str, ...]:
    """`BR8.5`: the expectation's numbers are `C15`'s expected fields, verbatim."""
    distinct, spread = expected
    paragraphs = (
        "On this schema the ungoverned path did not diverge: the expectation was at "
        f"least {distinct} distinct answers and a spread of at least {spread}pp, and "
        "the runs fell short of it, so the contrast this demo exists to show did not "
        "appear.",
        "The governed answer still verified against ground truth, and it was still "
        f"reproducible across {governed_run_count} runs. What is missing is the "
        "contrast, not the correctness.",
        FINDING_NOT_DEFECT,
    )
    lines: list[str] = []
    for paragraph in paragraphs:
        lines.append("")
        lines.extend(wrap_text(paragraph, indent=2))
    return tuple(lines)


def render_verification_section(
    values: VerificationValues, *, colour: bool
) -> tuple[str, ...]:
    body: list[str] = []
    for index, row in enumerate(values.rows):
        is_results = index == values.results_row_index
        suppress = is_results and values.evaluation.fixture_guarded
        body.extend(render_row(row, colour=colour, suppress_details=suppress))
        if is_results:
            body.extend(render_evaluation_subsection(values.evaluation))
    body.append("")
    body.extend(wrap_text(closing_count(values), indent=2))
    body.extend(
        wrap_text(
            f"Ground-truth manifest written by this run's generator: "
            f"{values.manifest_path}",
            indent=2,
            subsequent_indent=4,
        )
    )
    if values.check_failed:
        body.extend(wrap_text(CHECK_FAILED_CLOSING, indent=2))
    if values.exit_two_note is not None:
        body.extend(exit_two_note(values.exit_two_note, values.governed_run_count))
    if values.model_free:
        body.extend(wrap_text(MODEL_FREE_CLOSING, indent=2))
    # The first line of each row carries the token span; the rest are checked.
    return _sectioned(body, colour=colour)


def _sectioned(body: list[str], *, colour: bool) -> tuple[str, ...]:
    """`section`, except that a row line may carry its token's colour span."""
    head = section("VERIFICATION", [], colour=colour)
    lines = list(head)
    for line in body:
        checked(without_colour(line))
        lines.append(line)
    return tuple(lines)
