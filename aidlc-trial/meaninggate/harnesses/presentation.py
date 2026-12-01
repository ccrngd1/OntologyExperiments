"""The one place a governed figure is rendered (`SD4`, `NFR3.1`, `NFR3.2`).

EVERY FIGURE THE GOVERNED PROSE MAY STATE IS A STRING PRODUCED HERE. The governed
harness hands each metric result to the model as a presented string, and `V1` check
5 requires every marked figure in the prose to equal that string exactly. So the
model copies strings; it never formats, rounds or computes, and a figure no tool
presented cannot pass.

ONE RULE PER FIGURE KIND, each fixed from the approved mockup:

    rate    a percentage to one decimal place          "11.2%"
    money   millions of currency units, one decimal    "$4.7M"
    count   an integer (a day count is a count)        "9", "120"
    date    ISO 8601                                   "2026-04-01"

THE ROUNDING MODE IS PINNED: HALF-EVEN, OVER THE EXACT RATIONAL VALUE - the
record's integer numerator over its integer denominator, as a `Fraction` - never
over a float. Float formatting and exact half-even disagree at 1,014 ties across
denominators up to 4,000 (measured at review): 23/80 is exactly 28.75%, which is
"28.8%" here and "28.7%" through a float. Any other unit rendering the same record
through a float would print a different figure, which is why this is the only
rendering site. `round()` over a `Fraction` is exact and rounds half to even.

SCAN `A1` ALLOWLISTS EXACTLY `present`. Rounding at presentation is what `NFR3.2`
requires, so `present` is that requirement's mechanism rather than an exception to
`NFR3.1`'s no-arithmetic rule. Everywhere else in this unit, arithmetic or numeric
formatting on a record-derived value is flagged.

Imported only by `governed.py`. The ungoverned harness presents nothing: its figures
are the model's own words.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass
from fractions import Fraction

from meaninggate.semantic_layer.result import MetricResultRecord
from meaninggate.semantic_layer.terms import ResultKind

#: The functions permitted to round or format a record-derived value (scan `A1`).
#: Read by the scan from THIS module, and asserted to hold exactly one entry.
A1_ALLOWLIST: tuple[str, ...] = ("present",)

#: Minor units per currency unit, and currency units per presented "M".
_MINOR_UNITS_PER_MAJOR = 100
_MAJOR_UNITS_PER_MILLION = 1_000_000


@dataclass(frozen=True, slots=True)
class RateFigure:
    """A ratio's two integer counts. The value is never carried as a float here."""

    numerator: int
    denominator: int


@dataclass(frozen=True, slots=True)
class MoneyFigure:
    amount_minor_units: int


@dataclass(frozen=True, slots=True)
class CountFigure:
    count: int


@dataclass(frozen=True, slots=True)
class DateFigure:
    value: datetime.date


PresentableFigure = RateFigure | MoneyFigure | CountFigure | DateFigure


class PresentationError(Exception):
    """A figure that has no honest rendering. Raised, never rendered as a zero."""


def present(figure: PresentableFigure) -> str:
    """Render one figure by its kind's single rule. The ONLY rounding on the path."""
    if isinstance(figure, RateFigure):
        if figure.denominator <= 0:
            raise PresentationError(
                "a rate over an empty or negative population has no presented "
                "figure; the record's explicit undefined must be stated instead"
            )
        tenths = round(Fraction(figure.numerator * 1000, figure.denominator))
        sign = "-" if tenths < 0 else ""
        return f"{sign}{abs(tenths) // 10}.{abs(tenths) % 10}%"
    if isinstance(figure, MoneyFigure):
        per_tenth_million = _MINOR_UNITS_PER_MAJOR * _MAJOR_UNITS_PER_MILLION // 10
        tenths = round(Fraction(figure.amount_minor_units, per_tenth_million))
        sign = "-" if tenths < 0 else ""
        return f"{sign}${abs(tenths) // 10}.{abs(tenths) % 10}M"
    if isinstance(figure, CountFigure):
        return str(figure.count)
    if isinstance(figure, DateFigure):
        return figure.value.isoformat()
    raise PresentationError(f"no presentation rule for {type(figure).__name__}")


def figure_from_record(
    record: MetricResultRecord,
) -> RateFigure | MoneyFigure | None:
    """The record's figure, carried as integers, or None when it is undefined.

    Builds a figure; performs no arithmetic and no formatting, so it is outside
    scan `A1`'s allowlist deliberately. An undefined record yields None: the
    explicit undefined is never turned into a presentable zero.
    """
    if record.is_undefined:
        return None
    if record.result_kind is ResultKind.RATIO:
        if record.numerator is None or record.denominator is None:
            return None
        return RateFigure(numerator=record.numerator, denominator=record.denominator)
    if record.amount_minor_units is None:
        return None
    return MoneyFigure(amount_minor_units=record.amount_minor_units)
