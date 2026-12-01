"""Checks V48-V50: the six-rate shape row, in exact arithmetic (`SD11`).

Written before `reference_shape.py`, against `PINNED_REFERENCE_OUTPUT`'s figures,
because the six measured reference rates already existed.

Each sub-result is asserted on its own. One arithmetic fact shapes two controls:
at plus or minus one point, no two adjacent pinned rates' bands overlap (the
smallest gap is 2.5 points), and the spread band's edges are exactly the extremes
the rate bands allow (24.7 / 8.6 = 2.872, 26.7 / 6.6 = 4.045). So a swapped pair,
or a spread outside its band, cannot be planted with every rate inside its band.
The controls below therefore show SEPARATENESS directly: the ordering and the spread
are each judged by their own sub-result, and a case that breaks one leaves the
others' verdicts as their own inputs dictate.
"""

from __future__ import annotations

from dataclasses import replace

from meaninggate.foundations.output_vocabulary import CheckState
from meaninggate.verification.catalogue import CheckIdentifier
from meaninggate.verification.reference_output import PINNED_REFERENCE_OUTPUT
from meaninggate.verification.reference_shape import (
    CALIBRATED_CLAIM_COUNT,
    ordering_differences,
    rate_band_differences,
    shape_finding,
    spread_differences,
)
from meaninggate.verification.report import settle
from tests.verification._support import (
    SIX_DEFINITION_NAMES,
    planted_ratio_record,
    records_at_rates,
)

PINNED = (257, 228, 203, 158, 128, 76)  # tenths of a percentage point


def _row(records):
    return settle(
        CheckIdentifier.SIX_DEFINITIONS_KEEP_REFERENCE_SHAPE,
        shape_finding(records, world_claim_count=CALIBRATED_CLAIM_COUNT),
    )


def test_each_rate_is_within_one_point_exactly() -> None:
    """V48 (`BR4.1`, `NFR5.1`): the boundary is inclusive, and exact.

    Records exactly 1 point away pass; 1 point plus 1/1000 away fail, compared as
    `Fraction`. Control: a 2-point shift fails only its own sub-result.
    """
    assert [n for n, _ in PINNED_REFERENCE_OUTPUT.committed_rates] == list(
        SIX_DEFINITION_NAMES
    )
    pinned = records_at_rates(PINNED)
    assert _row(pinned).state is CheckState.PASS

    one_point = (planted_ratio_record(SIX_DEFINITION_NAMES[0], 26_700, 100_000),)
    assert rate_band_differences(one_point + pinned[1:]) == []
    beyond = (planted_ratio_record(SIX_DEFINITION_NAMES[0], 26_701, 100_000),)
    assert rate_band_differences(beyond + pinned[1:]) == [
        f"rate {SIX_DEFINITION_NAMES[0]}"
    ]

    shifted = records_at_rates((277,) + PINNED[1:])
    finding = shape_finding(shifted, world_claim_count=CALIBRATED_CLAIM_COUNT)
    assert finding.differences == (f"rate {SIX_DEFINITION_NAMES[0]}",)


def test_ordering_is_strictly_descending_separately() -> None:
    """V49 (`BR4.2`, `NFR5.2`): the ordering is its own sub-result.

    Control: a swapped adjacent pair fails the ordering, and a nearby unswapped pair
    leaves it green. An undefined rate fails the ordering and never sorts as zero.
    """
    swapped = records_at_rates((257, 203, 228, 158, 128, 76))
    assert ordering_differences(swapped) == ["ordering"]
    unswapped = records_at_rates((257, 229, 202, 158, 128, 76))
    assert ordering_differences(unswapped) == []

    undefined_last = records_at_rates(PINNED)[:5] + (
        planted_ratio_record(SIX_DEFINITION_NAMES[5], 0, 0),
    )
    assert ordering_differences(undefined_last) == ["ordering"]
    finding = shape_finding(undefined_last, world_claim_count=CALIBRATED_CLAIM_COUNT)
    assert any("undefined" in line for line in finding.details)


def test_spread_lies_in_its_band() -> None:
    """V50 (`BR4.3`, `NFR5.3`): the spread, exact, printed at two places half-even.

    Control: a spread outside the band fails the spread sub-result while the
    ordering sub-result is unaffected.
    """
    row = _row(records_at_rates(PINNED))
    assert "spread 3.38x within [2.87, 4.05]" in row.details

    wide = records_at_rates((257, 228, 203, 158, 128, 50))
    assert spread_differences(wide) == ["spread"]
    assert ordering_differences(wide) == []
    wide_finding = shape_finding(wide, world_claim_count=CALIBRATED_CLAIM_COUNT)
    assert "spread" in wide_finding.differences
    assert any(line.startswith("spread 5.14x outside") for line in wide_finding.details)

    off_size = shape_finding(records_at_rates(PINNED), world_claim_count=300)
    assert off_size.could_not_run_reason is not None
    assert "20,000" in off_size.could_not_run_reason
    assert replace(off_size, could_not_run_reason=None).differences == ()


def test_the_spread_reading_is_exported_and_agrees_with_the_shape_row() -> None:
    """R82 (U9 `SD1` step 1, `BR16.2`, `NFR5.1`): the spread, read through one export.

    U9 prints the spread line from `read_spread`, so the reading must say exactly what
    the shape row says. Planted records inside and outside the band give a `position`
    equal to the shape row's own detail word, and the same ratio text; the
    outside-band records are the control for the within-band ones. The lowest and
    highest definitions are named by `MetricName`, so U9 computes no minimum. The
    `C14` reader travels through the same lazy surface.
    """
    from meaninggate import verification
    from meaninggate.verification import (
        FIXTURE_IDENTIFIER_PREFIX,
        EvaluationResults,
        SpreadReading,
        read_evaluation_results,
        read_spread,
    )
    from meaninggate.verification import evaluation_results as reader_module

    assert read_evaluation_results is reader_module.read_evaluation_results
    assert EvaluationResults is reader_module.EvaluationResults
    assert FIXTURE_IDENTIFIER_PREFIX == "fixture-"
    assert {"SpreadReading", "read_spread", "read_evaluation_results"} <= set(
        verification.__all__
    )

    low, high = PINNED_REFERENCE_OUTPUT.spread_ratio_band
    within = records_at_rates(PINNED)
    outside = records_at_rates((257, 228, 203, 158, 128, 50))
    for records, word in ((within, "within"), (outside, "outside")):
        reading = read_spread(records)
        assert isinstance(reading, SpreadReading)
        assert reading.position == word
        assert (reading.band_low, reading.band_high) == (low, high)
        spread_lines = [d for d in _row(records).details if d.startswith("spread ")]
        assert spread_lines == [
            f"spread {reading.ratio_text}x {reading.position} [{low}, {high}]"
        ]
        assert reading.highest is not None and reading.lowest is not None
        assert reading.highest.value == SIX_DEFINITION_NAMES[0]
        assert reading.lowest.value == SIX_DEFINITION_NAMES[5]
    assert read_spread(within).ratio_text == "3.38"
    assert read_spread(outside).ratio_text == "5.14"

    undefined = records_at_rates(PINNED)[:5] + (
        planted_ratio_record(SIX_DEFINITION_NAMES[5], 0, 0),
    )
    reading = read_spread(undefined)
    assert (reading.ratio_text, reading.position) == ("undefined", "outside")
    assert (reading.lowest, reading.highest) == (None, None)
