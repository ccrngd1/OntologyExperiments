"""CONTRAST: six rows through U2's grid, then the restatement (`BR5.1`-`BR5.8`).

Every cell has words: never a blank, a dash, a zero or a symbol. An ungoverned cell
is never one run's value. The verdict cells state the word of a `C15` row, found by
`check_identifier` in the runner; nothing here derives a verdict from a boolean.
"""

from __future__ import annotations

from meaninggate.foundations.output_vocabulary import (
    CheckState,
    render_comparison_table,
)
from meaninggate.runner.composer.text import section, wrap_text
from meaninggate.runner.composer.views import ContrastValues, VerdictCell

INTRODUCTION = (
    "The five-second read. Both answers appear in full below, attributed by name."
)
NOT_RUN = "not run (no model access)"
NOT_SUMMARISED = "one statement per run, not summarised - see UNGOVERNED"
NOT_VERIFIABLE = "not verifiable - no known truth to check against"
ROW_LABELS = (
    "Denial rate",
    "Dollars at risk",
    "Root cause",
    "Accountable party",
    "Reproducible?",
    "Verifiable?",
)


def verdict_words(cell: VerdictCell) -> str:
    """PASS "yes - " observed; FAIL "no - see VERIFICATION"; SKIPPED "not checked"."""
    if cell.state is CheckState.PASS:
        return f"yes - {cell.observed}"
    if cell.state is CheckState.FAIL:
        return "no - see VERIFICATION"
    if cell.state is CheckState.SKIPPED:
        return f"not checked - {cell.skipped_reason}"
    raise ValueError(f"a verdict cell cannot carry {cell.state.value}")


def contrast_cells(values: ContrastValues) -> tuple[tuple[str, str, str], ...]:
    """The six rows as (label, ungoverned, governed)."""
    governed = values.governed
    governed_column = (
        governed.denial_rate,
        governed.dollars_at_risk,
        governed.root_cause,
        governed.accountable_party,
        verdict_words(governed.reproducible),
        verdict_words(governed.verifiable),
    )
    if values.ungoverned is None:
        ungoverned_column: tuple[str, ...] = (NOT_RUN,) * len(ROW_LABELS)
    else:
        cells = values.ungoverned
        ungoverned_column = (
            cells.denial_rate,
            cells.dollars_at_risk,
            NOT_SUMMARISED,
            NOT_SUMMARISED,
            cells.reproducible,
            NOT_VERIFIABLE,
        )
    return tuple(zip(ROW_LABELS, ungoverned_column, governed_column, strict=True))


def restatement(values: ContrastValues) -> str:
    """Every cell again, attributed by harness name, from the same values."""
    rows = contrast_cells(values)
    governed = "; ".join(f"{label.rstrip('?').lower()} {g}" for label, _, g in rows)
    if values.ungoverned is None:
        ungoverned = "the ungoverned harness was not run (no model access)."
    else:
        listed = "; ".join(f"{label.rstrip('?').lower()} {u}" for label, u, _ in rows)
        ungoverned = (
            "with the same model at the same temperature, the ungoverned harness "
            f"returned: {listed}."
        )
    return (
        f"Text fallback, in case the grid does not survive: {ungoverned} "
        f"The governed harness returned: {governed}."
    )


def render_contrast_section(values: ContrastValues, *, colour: bool) -> tuple[str, ...]:
    table = render_comparison_table(contrast_cells(values))
    body = (*wrap_text(INTRODUCTION), "", *table, "", *wrap_text(restatement(values)))
    return section("CONTRAST", body, colour=colour)
