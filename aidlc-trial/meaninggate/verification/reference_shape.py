"""The six-rate shape row, in exact rational arithmetic (`SD11`, `BR4.1`-`BR4.4`).

The shape check is SUBORDINATE to the exact diff against the ground-truth manifest.
It compares the generated world's rates with the reference world's committed figures,
and the two worlds are deliberately different, so it is a sanity check of shape and
never a correctness oracle (team Testing Posture, `ADR-017`). It is evaluated only at
the world size its band was calibrated for, and is `SKIPPED` otherwise.

Every comparison is a `Fraction`. A rate is `Fraction(100 * numerator, denominator)`
and a figure is `Fraction(Decimal(figure))`, read from `PINNED_REFERENCE_OUTPUT`'s
decimal strings only (`BR8.3`). No float is compared at a boundary (`D5`).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Decimal
from fractions import Fraction
from typing import TYPE_CHECKING

from meaninggate.verification.reference_output import PINNED_REFERENCE_OUTPUT
from meaninggate.verification.report import Finding, skipped

if TYPE_CHECKING:  # pragma: no cover - typing only
    from meaninggate.semantic_layer.result import MetricResultRecord
    from meaninggate.semantic_layer.terms import MetricName

#: The world size the band was calibrated at: U3's default claim count. A drift guard
#: compares it with `GeneratorParameters().claim_count` (`V51`).
CALIBRATED_CLAIM_COUNT = 20_000
BAND_POINTS = Fraction(1)
_TWO_PLACES = Decimal("0.01")


def _exact_rate(record: MetricResultRecord) -> Fraction | None:
    if record.numerator is None or not record.denominator:
        return None
    return Fraction(100 * record.numerator, record.denominator)


def _two_places(value: Fraction) -> str:
    exact = Decimal(value.numerator) / Decimal(value.denominator)
    return str(exact.quantize(_TWO_PLACES, rounding=ROUND_HALF_EVEN))


def _rates_by_name(
    records: Sequence[MetricResultRecord],
) -> dict[str, Fraction | None]:
    return {record.metric_name.value: _exact_rate(record) for record in records}


def rate_band_differences(records: Sequence[MetricResultRecord]) -> list[str]:
    """One `rate <name>` per rate outside plus or minus one point, or undefined."""
    rates = _rates_by_name(records)
    return [
        f"rate {name}"
        for name, figure in PINNED_REFERENCE_OUTPUT.committed_rates
        if (rate := rates.get(name)) is None
        or abs(rate - Fraction(Decimal(figure))) > BAND_POINTS
    ]


def ordering_differences(records: Sequence[MetricResultRecord]) -> list[str]:
    """`["ordering"]` unless the rates strictly descend in the pinned order."""
    rates = _rates_by_name(records)
    ordered = [rates.get(name) for name in PINNED_REFERENCE_OUTPUT.descending_ordering]
    if any(rate is None for rate in ordered):
        return ["ordering"]  # an undefined rate never sorts as zero
    defined = [rate for rate in ordered if rate is not None]
    descending = all(
        high > low for high, low in zip(defined, defined[1:], strict=False)
    )
    return [] if descending else ["ordering"]


def _spread(records: Sequence[MetricResultRecord]) -> Fraction | None:
    rates = list(_rates_by_name(records).values())
    if any(rate is None for rate in rates):
        return None
    defined = [rate for rate in rates if rate is not None]
    lowest = min(defined)
    return None if lowest == 0 else max(defined) / lowest


def spread_differences(records: Sequence[MetricResultRecord]) -> list[str]:
    """`["spread"]` unless highest over lowest lies inside the band, inclusive."""
    spread = _spread(records)
    low, high = (
        Fraction(Decimal(edge)) for edge in PINNED_REFERENCE_OUTPUT.spread_ratio_band
    )
    return [] if spread is not None and low <= spread <= high else ["spread"]


@dataclass(frozen=True, slots=True)
class SpreadReading:
    """The spread as the shape row reads it, for U9's spread line (U9 `SD1` step 1).

    Exported so U9 prints the ratio, the band and its position without computing a
    maximum, a minimum, a quotient or a band membership of its own (U9 `BR9.4`).
    Every field comes from `_spread`, `_two_places`, `spread_differences` and the
    pinned band, which are the functions the shape row itself uses, so the two
    cannot say different things.
    """

    ratio_text: str  # two places, half-even, as the shape row prints it; "undefined"
    band_low: str  # the pinned band's decimal strings, never re-formatted
    band_high: str
    position: str  # "within" or "outside", the shape row's own detail word
    lowest: MetricName | None  # None when any rate is undefined
    highest: MetricName | None


def read_spread(records: Sequence[MetricResultRecord]) -> SpreadReading:
    """The spread reading over the six records, in the shape row's own terms."""
    spread = _spread(records)
    low, high = PINNED_REFERENCE_OUTPUT.spread_ratio_band
    position = "outside" if spread_differences(records) else "within"
    lowest: MetricName | None = None
    highest: MetricName | None = None
    if spread is not None:
        rated = [(_exact_rate(record), record.metric_name) for record in records]
        lowest = min(rated, key=lambda pair: pair[0] or 0)[1]
        highest = max(rated, key=lambda pair: pair[0] or 0)[1]
    return SpreadReading(
        ratio_text="undefined" if spread is None else _two_places(spread),
        band_low=low,
        band_high=high,
        position=position,
        lowest=lowest,
        highest=highest,
    )


def shape_finding(
    records: Sequence[MetricResultRecord], *, world_claim_count: int
) -> Finding:
    """The shape row: one detail line per sub-result, each judged on its own."""
    if world_claim_count != CALIBRATED_CLAIM_COUNT:
        return skipped(
            f"the band is calibrated at {CALIBRATED_CLAIM_COUNT:,} claims and this "
            f"world has {world_claim_count:,}; at other sizes it measures sampling "
            "noise, and the exact diff against the manifest still runs"
        )
    rates = _rates_by_name(records)
    band_failures = set(rate_band_differences(records))
    details = [
        "six governed definitions (U5 records) vs pinned reference figures "
        "(reference_output.py), plus or minus 1 point each"
    ]
    for name, figure in PINNED_REFERENCE_OUTPUT.committed_rates:
        rate = rates.get(name)
        shown = "undefined" if rate is None else f"{_two_places(rate)}%"
        verdict = "outside" if f"rate {name}" in band_failures else "within"
        details.append(f"{name}: {shown} {verdict} 1 point of {figure}%")
    ordering = ordering_differences(records)
    details.append(
        "ordering strictly descending"
        if not ordering
        else "ordering not strictly descending in the pinned order"
    )
    spread = _spread(records)
    low, high = PINNED_REFERENCE_OUTPUT.spread_ratio_band
    spread_failure = spread_differences(records)
    shown_spread = "undefined" if spread is None else f"{_two_places(spread)}x"
    details.append(
        f"spread {shown_spread} {'outside' if spread_failure else 'within'} "
        f"[{low}, {high}]"
    )
    differences = tuple(sorted(band_failures, key=details_order)) + tuple(
        ordering + spread_failure
    )
    return Finding(
        expected="each rate within 1 point; strictly descending; spread in band",
        observed=(
            f"{6 - len(band_failures)} of 6 rates within 1 point; "
            f"ordering {'failed' if ordering else 'held'}; spread {shown_spread}"
        ),
        details=tuple(details),
        differences=differences,
    )


def details_order(difference: str) -> int:
    names = [name for name, _ in PINNED_REFERENCE_OUTPUT.committed_rates]
    return names.index(difference.removeprefix("rate "))
