"""SIX DEFINITIONS: one function for all three commands that print it (`BR9`).

Because the full run, the model-free run and the dedicated command all render the
section through this one function, `AC1.2.3`'s identical rates are identical by
construction. Every rate is U6's presentation of a U5 record; the spread, its band and
"within" or "outside" are U8's. Nothing here computes a rate, a ratio or a band
membership, and nothing here is specific to a run: no timestamp, path or identifier
(`BR9.6`).
"""

from __future__ import annotations

from meaninggate.runner.composer.text import checked, section, wrap_text
from meaninggate.runner.composer.views import DefinitionRow, SixDefinitionsValues

INTRODUCTION = "Six defensible denial-rate definitions over identical rows, no model."
_LABEL_WIDTH = 47
_RATE_WIDTH = 5
_COLUMN_HEADER = (
    f"  #  {'Definition'.ljust(_LABEL_WIDTH)}{'Rate':>{_RATE_WIDTH}}{'Denominator':>13}"
)
GOVERNED_MARK = "GOVERNED"


def _row_lines(number: int, row: DefinitionRow) -> tuple[str, ...]:
    """Two lines: the identifier and version, then the grain from the definition.

    The rate and the denominator sit on the first line when the identifier fits its
    column with at least one space to spare and the rate fits its five columns, and on
    the second otherwise, so an identifier is never shortened and never touches its
    rate (a 47-character identifier would otherwise run into a five-character rate).
    """
    label = (
        f"{GOVERNED_MARK + ' ' if row.governed else ''}{row.identifier} v{row.version}"
    )
    figures = f"{row.rate:>{_RATE_WIDTH}}{row.denominator:>13}"
    grain = f"{row.grain} grain"
    if len(label) < _LABEL_WIDTH and len(row.rate) <= _RATE_WIDTH:
        return (
            checked(f"  {number}  {label.ljust(_LABEL_WIDTH)}{figures}"),
            checked(f"       {grain}"),
        )
    return (
        checked(f"  {number}  {label}"),
        checked(f"       {grain.ljust(_LABEL_WIDTH - 2)}{figures}"),
    )


def six_definitions_body(values: SixDefinitionsValues) -> tuple[str, ...]:
    lines = [*wrap_text(INTRODUCTION), "", _COLUMN_HEADER]
    for number, row in enumerate(values.rows, start=1):
        lines.extend(_row_lines(number, row))
    lines.append("")
    for shared in values.shared_denominator_lines:
        lines.extend(wrap_text(shared, indent=2))
    lines.extend(
        wrap_text(
            f"Spread: {values.lowest_rate} to {values.highest_rate} = ratio "
            f"{values.ratio_text}x, {values.position} the expected band "
            f"{values.band_low}x to {values.band_high}x.",
            indent=2,
        )
    )
    lines.extend(
        wrap_text(
            f"Deterministic: the suite asserts reruns are byte-identical at seed "
            f"{values.seed}.",
            indent=2,
        )
    )
    return tuple(lines)


def render_six_definitions_section(
    values: SixDefinitionsValues, *, colour: bool
) -> tuple[str, ...]:
    return section("SIX DEFINITIONS", six_definitions_body(values), colour=colour)
