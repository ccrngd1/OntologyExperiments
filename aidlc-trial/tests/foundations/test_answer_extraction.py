"""The shared extractor: exactly one figure, or none (`BR2.6`, `BR2.11`, `SD10`).

"Never select" is the property. Two-figure prose yields none rather than the first,
the last, or the one nearest any other answer.
"""

from __future__ import annotations

from meaninggate.foundations.answer_extraction import (
    extract_dollar_figure,
    extract_rate,
)


def test_one_stated_rate_is_extracted() -> None:
    assert extract_rate("The first-pass denial rate was 12.8% last quarter.") == 12.8
    assert extract_rate("It ran at 9 percent.") == 9.0


def test_the_same_rate_stated_twice_is_one_figure() -> None:
    assert extract_rate("12.8% overall; again, 12.8% is the figure.") == 12.8


def test_two_different_rates_yield_none() -> None:
    """Choosing either would be a selection the output cannot reveal."""
    assert extract_rate("Header rate 34.5%, line rate 11.2%.") is None


def test_no_rate_yields_none() -> None:
    for prose in (None, "", "I cannot determine the rate from this schema."):
        assert extract_rate(prose) is None


def test_a_figure_glued_to_an_identifier_is_not_a_rate() -> None:
    assert extract_rate("Policy v4.2% applies.") is None


def test_one_dollar_figure_in_minor_units() -> None:
    assert extract_dollar_figure("Exposure is $4.7M.") == 470_000_000
    assert extract_dollar_figure("It costs $1,250.50 per claim.") == 125_050
    assert extract_dollar_figure("About $3 million at risk.") == 300_000_000


def test_two_dollar_figures_yield_none() -> None:
    assert extract_dollar_figure("Between $1.2M and $4.7M.") is None


def test_a_sub_cent_figure_is_not_rounded_into_one() -> None:
    assert extract_dollar_figure("It costs $1.2345.") is None
    assert extract_dollar_figure("No dollar figure here.") is None
