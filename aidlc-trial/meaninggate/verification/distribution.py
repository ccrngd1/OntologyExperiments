"""The ungoverned distribution, computed here and handed to U9 (`SD8`, `W3`, `BR6`).

A MEASUREMENT, never an assertion. The distribution row is `REPORTED` and the thesis
outcome is separate from pass and fail, so a well-behaved ungoverned agent is an
honest negative result rather than a red build (team Testing Posture, `VC-5`).

Only ungoverned iterations are selected (`BR6.1`). Each is exactly one of four
outcomes - an error, an answer with one rate extracted by U2's `extract_rate`, an
answer with no single rate, or a loop that reached the turn ceiling without an answer
- and none is dropped (`BR6.2`, `BR6.3`). Statistics are exact decimals over rated runs
only, and with no rated runs they are undefined, with a reason, never zero (`BR6.4`).
The expectation is `NFR7`'s, as two literals (`BR6.7`).

THE FOURTH OUTCOME IS COUNTED APART (Phase 19, after live run 6). Runs 03 and 20 reached
the turn ceiling with no prose and were counted as successful runs that stated no
rate, so "Successful runs 20 of 20" overstated what was answered. They are now
`OutcomeKind.TURN_CEILING_WITHOUT_ANSWER`, counted in their own field, reported in their
own detail line, and in neither the successful runs nor the error outcomes.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal
from typing import TYPE_CHECKING

from meaninggate.foundations.answer_extraction import (
    extract_dollar_figure,
    extract_rate,
)
from meaninggate.foundations.run_record import (
    HarnessKind,
    ModelErrorClass,
    OutcomeKind,
)
from meaninggate.verification.catalogue import ThesisOutcome
from meaninggate.verification.report import Finding, skipped

if TYPE_CHECKING:  # pragma: no cover - typing only
    from meaninggate.foundations.run_record import ReadRunRecord, RunIteration

EXPECTED_DISTINCT_VALUE_COUNT = 5
EXPECTED_SPREAD_POINTS = Decimal("5.0")
HISTOGRAM_BUCKET_COUNT = 5
#: The class name for an error iteration that carries no `ModelErrorClass`.
UNCLASSIFIED_ERROR = "unclassified"
MODEL_FREE_DISTRIBUTION_REASON = (
    "no model access; no runs were made, so nothing was observed against the "
    "expectation"
)


@dataclass(frozen=True, slots=True)
class DistributionObservation:
    """`C15`'s `DistributionObservation`, as amended. In-process only."""

    observation_identifier: str
    expected_distinct_value_count: int
    expected_spread_points: float
    ungoverned_iteration_count: int
    observed_distinct_value_count: int
    observed_spread_points: float | None
    observed_range_low: float | None
    observed_range_high: float | None
    observed_median: float | None
    statistics_undefined_reason: str | None
    successful_run_count: int
    no_rate_stated_count: int
    rated_run_count: int
    error_outcome_count: int
    # Phase 19: loops that reached the turn ceiling with no prose. Neither successful
    # runs nor error outcomes, and reported on a line of their own.
    turn_ceiling_without_answer_count: int
    distinct_authored_query_count: int
    same_query_different_answer_count: int
    distinct_provider_request_identifier_count: int
    retry_attempt_total: int
    histogram_buckets: tuple[tuple[str, int], ...]
    # `C15` amendment 5 (U9 `SD1` step 3): U9 renders the ungoverned dollar range and
    # the error breakdown from these, and computes neither from `C6` itself.
    dollar_figure_stated_count: int
    observed_dollar_range_low_minor_units: int | None
    observed_dollar_range_high_minor_units: int | None
    error_outcome_counts_by_class: tuple[tuple[str, int], ...]

    def __post_init__(self) -> None:
        """`C15`'s count invariants, amendment 5's three, and undefined-when-empty."""
        if self.turn_ceiling_without_answer_count < 0:
            raise ValueError("the turn-ceiling count cannot be negative")
        if (
            self.successful_run_count
            + self.error_outcome_count
            + self.turn_ceiling_without_answer_count
            != self.ungoverned_iteration_count
        ):
            raise ValueError(
                "successful, error and turn-ceiling runs must equal every iteration"
            )
        if (
            self.rated_run_count + self.no_rate_stated_count
            != self.successful_run_count
        ):
            raise ValueError("rated plus no-rate runs must equal the successful runs")
        if sum(count for _, count in self.histogram_buckets) != self.rated_run_count:
            raise ValueError("the histogram buckets must sum to the rated runs")
        statistics = (
            self.observed_spread_points,
            self.observed_range_low,
            self.observed_range_high,
            self.observed_median,
        )
        empty = self.rated_run_count == 0
        if empty != (self.statistics_undefined_reason is not None) or empty != all(
            value is None for value in statistics
        ):
            raise ValueError(
                "statistics are undefined, with a reason, exactly when no run is rated"
            )
        if not 0 <= self.dollar_figure_stated_count <= self.successful_run_count:
            raise ValueError(
                "the dollar-figure count lies between zero and the successful runs"
            )
        low = self.observed_dollar_range_low_minor_units
        high = self.observed_dollar_range_high_minor_units
        if (self.dollar_figure_stated_count == 0) != (low is None and high is None):
            raise ValueError(
                "both dollar bounds are None exactly when no run states a figure"
            )
        if (low is None) != (high is None) or (
            low is not None and high is not None and low > high
        ):
            raise ValueError("the dollar range needs both bounds, low at most high")
        classes = [name for name, _ in self.error_outcome_counts_by_class]
        if len(set(classes)) != len(classes) or (
            sum(count for _, count in self.error_outcome_counts_by_class)
            != self.error_outcome_count
        ):
            raise ValueError(
                "the error classes appear once each and sum to the error outcomes"
            )


@dataclass(frozen=True, slots=True)
class ExactStatistics:
    """The decimals the floats are set from, kept for formatting (`NFR14.2`)."""

    distinct: int
    low: Decimal | None
    high: Decimal | None
    median: Decimal | None
    spread: Decimal | None


def exact_statistics(rates: Sequence[Decimal]) -> ExactStatistics:
    if not rates:
        return ExactStatistics(0, None, None, None, None)
    ordered = sorted(rates)
    middle = len(ordered) // 2
    median = (
        ordered[middle]
        if len(ordered) % 2
        else (ordered[middle - 1] + ordered[middle]) / 2
    )
    return ExactStatistics(
        len(set(ordered)), ordered[0], ordered[-1], median, ordered[-1] - ordered[0]
    )


def _even_floor(value: Decimal) -> int:
    whole = int(value.to_integral_value(rounding=ROUND_FLOOR))
    return whole - (whole % 2)


def histogram_buckets(rates: Sequence[Decimal]) -> tuple[tuple[str, int], ...]:
    """`BR6.5`: five even-edged buckets over the range, or one when degenerate."""
    if not rates:
        return ()
    low, high = min(rates), max(rates)
    lower = _even_floor(low)
    if low == high:
        return ((f"{lower}-{lower + 2}%", len(rates)),)
    span = (high - lower) / HISTOGRAM_BUCKET_COUNT
    width = max(2, _even_ceiling(span))
    counts = [0] * HISTOGRAM_BUCKET_COUNT
    for rate in rates:
        index = min(int((rate - lower) // width), HISTOGRAM_BUCKET_COUNT - 1)
        counts[index] += 1
    return tuple(
        (f"{lower + width * index}-{lower + width * (index + 1)}%", count)
        for index, count in enumerate(counts)
    )


def _even_ceiling(value: Decimal) -> int:
    whole = int(value.to_integral_value(rounding=ROUND_CEILING))
    return whole + (whole % 2)


def _rated(iterations: Sequence[RunIteration]) -> list[tuple[RunIteration, Decimal]]:
    rated = []
    for item in iterations:
        rate = extract_rate(item.answer_value)
        if rate is not None:
            rated.append((item, Decimal(repr(rate))))
    return rated


def _stated_dollar_figures(answered: Sequence[RunIteration]) -> list[int]:
    """Each answered iteration's one dollar figure, in minor units, through U2 only."""
    figures = []
    for item in answered:
        figure = extract_dollar_figure(item.answer_value)
        if figure is not None:
            figures.append(figure)
    return figures


def error_counts_by_class(
    errors: Sequence[RunIteration],
) -> tuple[tuple[str, int], ...]:
    """Counts in `ModelErrorClass` declaration order, then unclassified; above zero."""
    names = [
        UNCLASSIFIED_ERROR if item.error_class is None else item.error_class.value
        for item in errors
    ]
    order = [error_class.value for error_class in ModelErrorClass]
    order.append(UNCLASSIFIED_ERROR)
    return tuple((name, names.count(name)) for name in order if names.count(name))


def _optional_float(value: Decimal | None) -> float | None:
    return None if value is None else float(value)


def observe_distribution(
    read: ReadRunRecord,
) -> tuple[DistributionObservation, ExactStatistics]:
    """`W3` over one full-run record. Returns the observation and its decimals."""
    ungoverned = [
        i for i in read.iterations if i.harness_kind is HarnessKind.UNGOVERNED
    ]
    errors = [i for i in ungoverned if i.outcome_kind is OutcomeKind.ERROR]
    answered = [i for i in ungoverned if i.outcome_kind is OutcomeKind.ANSWERED]
    unanswered_at_ceiling = [
        i
        for i in ungoverned
        if i.outcome_kind is OutcomeKind.TURN_CEILING_WITHOUT_ANSWER
    ]
    rated = _rated(answered)
    rates = [rate for _, rate in rated]
    dollars = _stated_dollar_figures(answered)
    statistics = exact_statistics(rates)
    reason = None
    if not rated:
        reason = (
            "no ungoverned iteration stated a single rate: "
            f"{len(errors)} error outcomes, {len(answered)} answers with no rate, "
            f"{len(unanswered_at_ceiling)} reached the turn ceiling without an answer"
        )
    by_query: dict[str, set[Decimal]] = defaultdict(set)
    rated_by_query: dict[str, int] = defaultdict(int)
    for item, rate in rated:
        if item.authored_query_text is not None:
            by_query[item.authored_query_text].add(rate)
            rated_by_query[item.authored_query_text] += 1
    observation = DistributionObservation(
        observation_identifier=f"distribution:{read.header.run_record_identifier}",
        expected_distinct_value_count=EXPECTED_DISTINCT_VALUE_COUNT,
        expected_spread_points=float(EXPECTED_SPREAD_POINTS),
        ungoverned_iteration_count=len(ungoverned),
        observed_distinct_value_count=statistics.distinct,
        observed_spread_points=_optional_float(statistics.spread),
        observed_range_low=_optional_float(statistics.low),
        observed_range_high=_optional_float(statistics.high),
        observed_median=_optional_float(statistics.median),
        statistics_undefined_reason=reason,
        successful_run_count=len(answered),
        no_rate_stated_count=len(answered) - len(rated),
        rated_run_count=len(rated),
        error_outcome_count=len(errors),
        turn_ceiling_without_answer_count=len(unanswered_at_ceiling),
        distinct_authored_query_count=len(
            {
                i.authored_query_text
                for i in answered
                if i.authored_query_text is not None
            }
        ),
        same_query_different_answer_count=sum(
            rated_by_query[query]
            for query, values in by_query.items()
            if len(values) > 1
        ),
        distinct_provider_request_identifier_count=len(
            {i.provider_request_identifier for i in ungoverned}
        ),
        retry_attempt_total=sum(i.retry_attempts for i in ungoverned),
        histogram_buckets=histogram_buckets(rates),
        dollar_figure_stated_count=len(dollars),
        observed_dollar_range_low_minor_units=min(dollars) if dollars else None,
        observed_dollar_range_high_minor_units=max(dollars) if dollars else None,
        error_outcome_counts_by_class=error_counts_by_class(errors),
    )
    return observation, statistics


def thesis_outcome(statistics: ExactStatistics) -> ThesisOutcome:
    """`BR6.9`, decided apart from every row. Inclusive at both thresholds."""
    if (
        statistics.spread is not None
        and statistics.distinct >= EXPECTED_DISTINCT_VALUE_COUNT
        and statistics.spread >= EXPECTED_SPREAD_POINTS
    ):
        return ThesisOutcome.DEMONSTRATED
    return ThesisOutcome.NOT_DEMONSTRATED


def distribution_finding(
    observation: DistributionObservation | None, statistics: ExactStatistics | None
) -> Finding:
    """The `REPORTED` distribution row, or `SKIPPED` on a model-free run (`BR6.8`)."""
    if observation is None or statistics is None:
        return skipped(MODEL_FREE_DISTRIBUTION_REASON)
    if statistics.spread is None:
        observed = f"undefined: {observation.statistics_undefined_reason}"
    else:
        observed = (
            f"{statistics.distinct} distinct, {statistics.spread}pp spread, "
            f"range {statistics.low}% to {statistics.high}%, "
            f"median {statistics.median}%"
        )
    return Finding(
        expected=(
            f">={EXPECTED_DISTINCT_VALUE_COUNT} distinct, "
            f">={EXPECTED_SPREAD_POINTS.normalize()}pp spread"
        ),
        observed=observed,
        details=(
            f"statistics computed over {observation.rated_run_count} of "
            f"{observation.ungoverned_iteration_count} ungoverned iterations",
            f"{observation.error_outcome_count} error outcomes, "
            f"{observation.no_rate_stated_count} answers with no rate, "
            f"{observation.retry_attempt_total} retries",
            f"{observation.turn_ceiling_without_answer_count} of "
            f"{observation.ungoverned_iteration_count} reached the turn ceiling "
            "without an answer",
            f"{observation.distinct_authored_query_count} distinct authored queries; "
            f"{observation.same_query_different_answer_count} rated iterations share a "
            "query with a different answer",
        ),
    )
