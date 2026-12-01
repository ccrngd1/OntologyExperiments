"""Checks V58-V63: the ungoverned distribution (`SD8`, `BR6`).

Every record here is written with the real U2 store, and every rate reaches the
distribution through U2's `extract_rate` from a planted answer's prose.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from meaninggate.foundations.output_vocabulary import CheckState
from meaninggate.foundations.run_record import (
    CommandName,
    HarnessKind,
    OutcomeKind,
    RunRecordStore,
)
from meaninggate.verification.catalogue import CheckIdentifier, ThesisOutcome
from meaninggate.verification.distribution import (
    DistributionObservation,
    distribution_finding,
    histogram_buckets,
    observe_distribution,
    thesis_outcome,
)
from meaninggate.verification.report import settle
from tests.verification._support import iteration, run_header, write_record

ROW = CheckIdentifier.UNGOVERNED_DISTRIBUTION_AGAINST_THESIS_EXPECTATION


def _prose(rate: str) -> str:
    return f"The first-pass line denial rate is {rate}%."


def _observe(tmp_path: Path, items_for, name: str = "run.jsonl"):
    header = run_header("run-full-1", CommandName.FULL_RUN, 23)
    path = write_record(tmp_path / name, header, items_for(header))
    return observe_distribution(RunRecordStore(path).read())


def _rated(header, rates, *, start: int = 1, queries=None):
    return [
        iteration(
            header,
            start + n,
            answer_value=_prose(rate),
            query=(queries[n] if queries else f"SELECT {n}"),
        )
        for n, rate in enumerate(rates)
    ]


def test_every_ungoverned_iteration_is_counted_once(tmp_path: Path) -> None:
    """V58 (`BR6.2`, `NFR6.2`): 2 errors, 3 no-rate, 2 at the turn ceiling, 13 rated.

    Phase 19 made the closed set four outcomes: a loop that reached the turn ceiling
    with no prose (live run 6's runs 03 and 20) is counted apart, in neither the
    successful runs nor the error outcomes, and reported on its own detail line.

    Controls: an observation whose counts do not sum cannot be built, with the
    turn-ceiling count dropped or not; and the NEGATIVE CONTROL for the change, the
    same two empty-prose loops recorded as ANSWERED, as they were before Phase 19,
    reach "Successful runs" and the no-rate count, which is what must not happen.
    """

    def items(header, ceiling_outcome=OutcomeKind.TURN_CEILING_WITHOUT_ANSWER):
        errors = [
            iteration(header, n, outcome=OutcomeKind.ERROR, retries=2) for n in (1, 2)
        ]
        no_rate = [
            iteration(header, n, answer_value="I cannot say.") for n in (3, 4, 5)
        ]
        ceiling = [
            iteration(header, n, answer_value="", outcome=ceiling_outcome)
            for n in (6, 7)
        ]
        return errors + no_rate + ceiling + _rated(header, ["28.7"] * 13, start=8)

    observation, statistics = _observe(tmp_path, items)
    assert (
        observation.error_outcome_count,
        observation.no_rate_stated_count,
        observation.turn_ceiling_without_answer_count,
        observation.rated_run_count,
        observation.ungoverned_iteration_count,
        observation.successful_run_count,
        observation.retry_attempt_total,
    ) == (2, 3, 2, 13, 20, 16, 4)
    details = settle(ROW, distribution_finding(observation, statistics)).details
    assert "2 of 20 reached the turn ceiling without an answer" in details
    fields = {
        name: getattr(observation, name) for name in DistributionObservation.__slots__
    }
    with pytest.raises(ValueError):
        DistributionObservation(**{**fields, "rated_run_count": 12})
    with pytest.raises(ValueError):
        DistributionObservation(**{**fields, "turn_ceiling_without_answer_count": 0})

    as_answered, _ = _observe(
        tmp_path,
        lambda header: items(header, ceiling_outcome=OutcomeKind.ANSWERED),
        "as-answered.jsonl",
    )
    assert (
        as_answered.turn_ceiling_without_answer_count,
        as_answered.successful_run_count,
        as_answered.no_rate_stated_count,
    ) == (0, 18, 5), "recorded as answered, the empty loops inflate both counts"


def test_statistics_are_exact_and_undefined_rather_than_zero(tmp_path: Path) -> None:
    """V59 (`BR6.4`, `NFR7.3`): 23.1 to 41.4 is exactly 18.3, not 18.299999999999997.

    Control: zero rated runs give four None statistics and a reason naming all
    three counts, with the distinct count 0.
    """
    observation, statistics = _observe(
        tmp_path, lambda h: _rated(h, ["23.1", "41.4", "30.0"])
    )
    assert statistics.spread == Decimal("18.3")
    assert 41.4 - 23.1 != 18.3
    assert statistics.median == Decimal("30.0")
    assert observation.observed_spread_points == 18.3

    empty, empty_statistics = _observe(
        tmp_path,
        lambda h: (
            [iteration(h, 1, outcome=OutcomeKind.ERROR)]
            + [iteration(h, 2, answer_value="No figure.")]
            + [
                iteration(
                    h,
                    3,
                    answer_value="",
                    outcome=OutcomeKind.TURN_CEILING_WITHOUT_ANSWER,
                )
            ]
        ),
        "empty.jsonl",
    )
    assert (
        empty.observed_spread_points,
        empty.observed_range_low,
        empty.observed_range_high,
        empty.observed_median,
    ) == (None, None, None, None)
    assert empty.observed_distinct_value_count == 0
    assert empty.statistics_undefined_reason == (
        "no ungoverned iteration stated a single rate: 1 error outcomes, "
        "1 answers with no rate, 1 reached the turn ceiling without an answer"
    )
    assert thesis_outcome(empty_statistics) is ThesisOutcome.NOT_DEMONSTRATED


def test_histogram_buckets_follow_the_bucket_rule(tmp_path: Path) -> None:
    """V60 (`BR6.5`, `NFR7.4`): the mockup's two histograms.

    Control: a degenerate 28.7 gives one bucket, 28-30%; error and no-rate outcomes
    are never buckets.
    """
    buckets = histogram_buckets([Decimal("23.1"), Decimal("30.2"), Decimal("41.4")])
    assert [label for label, _ in buckets] == [
        "22-26%",
        "26-30%",
        "30-34%",
        "34-38%",
        "38-42%",
    ]
    assert sum(count for _, count in buckets) == 3
    assert histogram_buckets([Decimal("28.7")] * 4) == (("28-30%", 4),)

    observation, _ = _observe(
        tmp_path,
        lambda h: (
            _rated(h, ["28.7"] * 3)
            + [iteration(h, 9, outcome=OutcomeKind.ERROR)]
            + [iteration(h, 10, answer_value="None stated.")]
        ),
    )
    assert observation.histogram_buckets == (("28-30%", 3),)


@pytest.mark.parametrize(
    ("rates", "expected"),
    [
        (["20.0", "21.0", "22.0", "23.0", "25.0"], ThesisOutcome.DEMONSTRATED),
        (["28.7"] * 20, ThesisOutcome.NOT_DEMONSTRATED),
        (["20.0", "21.0", "22.0", "26.0"], ThesisOutcome.NOT_DEMONSTRATED),
        # Review finding R-1. Five distinct values but only 2.0 points of spread: the
        # spread half of the condition is what decides this one, and without it the
        # condition could be deleted with the suite still green.
        (
            ["20.0", "20.5", "21.0", "21.5", "22.0"],
            ThesisOutcome.NOT_DEMONSTRATED,
        ),
    ],
    ids=[
        "five_values_over_five_points",
        "degenerate",
        "four_values",
        "five_values_under_five_points",
    ],
)
def test_thesis_outcome_boundary_is_inclusive(tmp_path: Path, rates, expected) -> None:
    """V61 (`BR6.8`, `BR6.9`, `NFR7.2`): exactly 5 values over 5.0 points demonstrates.

    The distribution row is REPORTED whatever the outcome, so a degenerate
    distribution never raises `failed_count`. A model-free run is `not_evaluated`,
    which the report enforces (V68) and V67 observes.
    """
    observation, statistics = _observe(tmp_path, lambda h: _rated(h, rates))
    assert thesis_outcome(statistics) is expected
    row = settle(ROW, distribution_finding(observation, statistics))
    assert row.state is CheckState.REPORTED
    assert row.expected == ">=5 distinct, >=5pp spread"
    assert settle(ROW, distribution_finding(None, None)).state is CheckState.SKIPPED


def test_governed_iterations_are_excluded_and_engine_noise_attributed(
    tmp_path: Path,
) -> None:
    """V62 (`BR6.1`, `BR6.6`, `NFR7.5`): governed iterations never enter; noise shows.

    Control: two rated iterations with one query text and two rates both count in
    `same_query_different_answer_count`.
    """
    base, _ = _observe(tmp_path, lambda h: _rated(h, ["23.1", "41.4"]), "base.jsonl")
    with_governed, _ = _observe(
        tmp_path,
        lambda h: (
            _rated(h, ["23.1", "41.4"])
            + [
                iteration(h, n, harness=HarnessKind.GOVERNED, outcome=OutcomeKind.ERROR)
                for n in (1, 2, 3)
            ]
        ),
        "governed.jsonl",
    )
    for field in DistributionObservation.__slots__:
        if field != "observation_identifier":
            assert getattr(base, field) == getattr(with_governed, field), field

    noisy, _ = _observe(
        tmp_path,
        lambda h: _rated(h, ["23.1", "41.4", "30.0"], queries=["Q", "Q", "R"]),
        "noisy.jsonl",
    )
    assert noisy.same_query_different_answer_count == 2
    assert noisy.distinct_authored_query_count == 2


SINGLE_RUN_ANNOTATIONS = frozenset(
    {
        "RunIteration",
        "RunIteration | None",
        "GovernedAnswerView",
        "GovernedAnswerView | None",
    }
)


def single_run_returns(namespace: dict[str, object]) -> list[str]:
    """Public callables whose return annotation is one run or one answer."""
    import inspect

    flagged: list[str] = []
    callables: list[tuple[str, object]] = []
    for name, value in namespace.items():
        if inspect.isclass(value):
            callables += [
                (f"{name}.{attribute}", member)
                for attribute, member in vars(value).items()
                if not attribute.startswith("_") and callable(member)
            ]
        elif callable(value):
            callables.append((name, value))
    for name, value in callables:
        try:
            annotation = inspect.signature(value).return_annotation  # type: ignore[arg-type]
        except (TypeError, ValueError):
            continue
        text = (
            annotation
            if isinstance(annotation, str)
            else getattr(annotation, "__name__", str(annotation))
        )
        if text in SINGLE_RUN_ANNOTATIONS:
            flagged.append(name)
    return flagged


def test_no_public_callable_returns_a_single_run() -> None:
    """V63 (`BR6.8`, `NFR7.6`): nothing public offers one run as the result.

    Control: a planted callable annotated `-> RunIteration` is flagged.
    """
    import meaninggate.verification as verification

    surface = {name: getattr(verification, name) for name in verification.__all__}
    assert len(surface) == len(verification.__all__) >= 17
    assert single_run_returns(surface) == []

    def representative_run(read) -> RunIteration:  # noqa: F821
        raise AssertionError("never called")

    assert single_run_returns({"representative_run": representative_run}) == [
        "representative_run"
    ]


def test_dollar_range_and_error_classes_hold_their_invariants(tmp_path: Path) -> None:
    """R84 (U9 `SD1` step 3, `C15` amendment 5, `BR6.5`, `BR16.2`).

    Answered iterations stating `$2.1M`, `$3.4M` and nothing give a count of 2 and the
    minor-unit bounds, read through U2's `extract_dollar_figure` from each record
    line. Error outcomes are counted by class, in `ModelErrorClass` declaration order,
    with "unclassified" for an error carrying no class, and they sum to
    `error_outcome_count`. Each invariant breach is refused at construction; each
    breach is a control for the construction that succeeds.
    """
    import dataclasses

    from meaninggate.foundations.run_record import ModelErrorClass

    def items(header):
        answered = [
            iteration(header, 1, answer_value="Exposure is $2.1M at 28.7%."),
            iteration(header, 2, answer_value="Exposure is $3.4M at 30.0%."),
            iteration(header, 3, answer_value="No figure is stated."),
        ]
        errors = [
            dataclasses.replace(
                iteration(header, n, outcome=OutcomeKind.ERROR), error_class=kind
            )
            for n, kind in (
                (4, ModelErrorClass.THROTTLED),
                (5, None),
                (6, ModelErrorClass.ACCESS_DENIED),
                (7, ModelErrorClass.THROTTLED),
                # Loop-back 1 step 50: `request_rejected` is declared between
                # `model_not_enabled` and `throttled`, so a count for it sorts
                # BEFORE throttled's. Listed last here on purpose, so the
                # expectation below is ordered by the enum and not by this list.
                (8, ModelErrorClass.REQUEST_REJECTED),
            )
        ]
        return answered + errors

    observation, _ = _observe(tmp_path, items)
    base = {name: getattr(observation, name) for name in observation.__slots__}
    valid = {
        **base,
        "dollar_figure_stated_count": 2,
        "observed_dollar_range_low_minor_units": 210_000_000,
        "observed_dollar_range_high_minor_units": 340_000_000,
        "error_outcome_counts_by_class": (
            ("access_denied", 1),
            ("request_rejected", 1),
            ("throttled", 2),
            ("unclassified", 1),
        ),
    }
    assert DistributionObservation(**valid) == observation

    assert observation.dollar_figure_stated_count == 2
    assert observation.observed_dollar_range_low_minor_units == 210_000_000
    assert observation.observed_dollar_range_high_minor_units == 340_000_000
    # 5, not 4: loop-back 1 step 50's `request_rejected` iteration is the fifth.
    assert (
        sum(count for _, count in observation.error_outcome_counts_by_class)
        == observation.error_outcome_count
        == 5
    )

    breaches = {
        "count above successful": {"dollar_figure_stated_count": 4},
        "negative count": {"dollar_figure_stated_count": -1},
        "bounds absent with a count": {
            "observed_dollar_range_low_minor_units": None,
            "observed_dollar_range_high_minor_units": None,
        },
        "one bound absent": {"observed_dollar_range_high_minor_units": None},
        "bounds present with no count": {"dollar_figure_stated_count": 0},
        "low above high": {
            "observed_dollar_range_low_minor_units": 340_000_001,
        },
        "classes do not sum": {
            "error_outcome_counts_by_class": (("throttled", 2), ("unclassified", 1))
        },
        "a class twice": {
            "error_outcome_counts_by_class": (
                ("throttled", 2),
                ("throttled", 1),
                ("unclassified", 1),
            )
        },
    }
    for label, change in breaches.items():
        with pytest.raises(ValueError):
            DistributionObservation(**{**valid, **change})
        assert label

    nothing, _ = _observe(
        tmp_path, lambda h: _rated(h, ["23.1", "41.4"]), "no-dollars.jsonl"
    )
    assert nothing.dollar_figure_stated_count == 0
    assert nothing.observed_dollar_range_low_minor_units is None
    assert nothing.observed_dollar_range_high_minor_units is None
    assert nothing.error_outcome_counts_by_class == ()
