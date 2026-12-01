"""Checks R25, R26 and R28: the closed exit register, with a control for each status.

Each case plants ONE input and its neighbour, which differs from it by exactly that
input, so each status is shown to move with the thing that should move it.
"""

from __future__ import annotations

import dataclasses
import types
from pathlib import Path

import pytest

from meaninggate.foundations.output_vocabulary import CheckState
from meaninggate.runner.exit_decision import ExitReason, decide
from meaninggate.verification.catalogue import CheckIdentifier, ThesisOutcome
from tests.runner._support import (
    build_small_world,
    planted_distribution,
    planted_report,
    run_in_process,
    stubbed_dependencies,
    unresolvable,
)

ANSWER_ROW = CheckIdentifier.GOVERNED_ANSWER_MATCHES_GROUND_TRUTH_MANIFEST
PATH_ROW = CheckIdentifier.GOVERNED_CLAIM_PATH_MATCHES_GROUND_TRUTH_MANIFEST
SCORING = ["--score-refusal-evaluation", "--seed", "7", "--claim-count", "300"]

#: The words each trailer carries, so the trailer is shown to name its reason.
TRAILER_WORDS = {
    ExitReason.ALL_GOOD: "verification checks passed",
    ExitReason.MODEL_FREE_COMPLETE: "runnable checks passed",
    ExitReason.SIX_DEFINITIONS_COMPLETE: "is within the expected band",
    ExitReason.SCORING_COMPLETE: "the refusal evaluation was scored",
    ExitReason.CHECK_FAILED: "a verification check failed",
    ExitReason.COULD_NOT_START: "the demo could not run",
    ExitReason.COULD_NOT_COMPLETE: "the demo could not complete",
    ExitReason.SPREAD_OUTSIDE_BAND: "is outside the expected band",
    ExitReason.THESIS_NOT_DEMONSTRATED: "the thesis was not demonstrated",
}


@pytest.fixture(scope="module")
def small(tmp_path_factory):
    return build_small_world(tmp_path_factory.mktemp("small-world"))


def _full(small, directory: Path, report, argv=(), **overrides):
    directory.mkdir(parents=True, exist_ok=True)
    model_free = "--model-free" in argv
    return run_in_process(
        list(argv),
        stubbed_dependencies(
            small, directory, model_free=model_free, report=report, **overrides
        ),
    )


def _trailer(stdout: str) -> str:
    return " ".join(stdout.split("RESULT: ", 1)[1].split())


class StubScoring:
    """`score_evaluation_set`, returning a planted outcome whose scores are chosen."""

    def __init__(self, met: bool) -> None:
        self._met = met

    def __call__(self, **arguments):
        from meaninggate.refusal_evaluation.evaluation_set import ExpectedBehaviour
        from meaninggate.refusal_evaluation.scoring import (
            ExpectationScore,
            Observed,
            ScoringOutcome,
            ScoringSummary,
            Verdict,
        )

        def score(kind):
            return ExpectationScore(
                kind, 10, 10 if self._met else 0, 0 if self._met else 10, 0, 0
            )

        header = arguments["header"]
        return ScoringOutcome(
            results_path=arguments["results_path"],
            run_record_identifier=header.run_record_identifier,
            entries=(),
            summary=ScoringSummary(
                answer_expecting=score(ExpectedBehaviour.ANSWER),
                refuse_expecting=score(ExpectedBehaviour.REFUSE),
                canonical_question_identifier="EQ-001",
                canonical_observed=Observed.ANSWERED,
                canonical_verdict=Verdict.MET if self._met else Verdict.NOT_MET,
            ),
        )


class StubReading:
    def __init__(self, position: str) -> None:
        self.position = position
        self.ratio_text = "3.62" if position == "within" else "5.14"
        self.band_low, self.band_high = "2.87", "4.05"
        self.lowest = self.highest = None


def _case(
    reason: ExitReason, small, tmp_path: Path
) -> tuple[tuple[int, str], tuple[int, str]]:
    """(the planted case, its neighbour), each as (status, trailer)."""
    fail = {ANSWER_ROW: CheckState.FAIL}
    if reason is ExitReason.CHECK_FAILED:
        cases = (
            _full(small, tmp_path / "a", planted_report(states=fail)),
            _full(small, tmp_path / "b", planted_report()),
        )
    elif reason is ExitReason.THESIS_NOT_DEMONSTRATED:
        cases = (
            _full(small, tmp_path / "a", planted_report(thesis="not_demonstrated")),
            _full(small, tmp_path / "b", planted_report(thesis="demonstrated")),
        )
    elif reason is ExitReason.ALL_GOOD:
        cases = (
            _full(small, tmp_path / "a", planted_report()),
            _full(small, tmp_path / "b", planted_report(states=fail)),
        )
    elif reason is ExitReason.MODEL_FREE_COMPLETE:
        cases = (
            _full(
                small, tmp_path / "a", planted_report(model_free=True), ["--model-free"]
            ),
            _full(
                small,
                tmp_path / "b",
                planted_report(model_free=True, states={PATH_ROW: CheckState.FAIL}),
                ["--model-free"],
            ),
        )
    elif reason is ExitReason.COULD_NOT_START:
        cases = (
            _full(
                small, tmp_path / "a", planted_report(), credential_check=unresolvable
            ),
            _full(small, tmp_path / "b", planted_report()),
        )
    elif reason is ExitReason.COULD_NOT_COMPLETE:
        from meaninggate.synthetic_data.manifest import ManifestError

        def stop():
            raise ManifestError("planted stop")

        cases = (
            _full(small, tmp_path / "a", planted_report(), gate=stop),
            _full(small, tmp_path / "b", planted_report()),
        )
    elif reason in (
        ExitReason.SIX_DEFINITIONS_COMPLETE,
        ExitReason.SPREAD_OUTSIDE_BAND,
    ):
        outside = reason is ExitReason.SPREAD_OUTSIDE_BAND
        runs = []
        for position in ("outside", "within") if outside else ("within", "outside"):
            directory = tmp_path / position
            directory.mkdir()
            runs.append(
                run_in_process(
                    [],
                    stubbed_dependencies(
                        small,
                        directory,
                        read_spread=lambda six, p=position: StubReading(p),
                    ),
                    six_definitions=True,
                )
            )
        cases = tuple(runs)
    else:  # scoring: 0 whatever the scores, so the neighbour is the other score
        runs = []
        for met in (False, True):
            directory = tmp_path / f"met-{met}"
            directory.mkdir()
            runs.append(
                run_in_process(
                    SCORING,
                    stubbed_dependencies(
                        small, directory, score_evaluation_set=StubScoring(met)
                    ),
                )
            )
        cases = tuple(runs)
    first, second = cases
    return (first.status, _trailer(first.stdout)), (
        second.status,
        _trailer(second.stdout),
    )


EXPECTED = {
    ExitReason.CHECK_FAILED: (1, 0),
    ExitReason.THESIS_NOT_DEMONSTRATED: (2, 0),
    ExitReason.ALL_GOOD: (0, 1),
    ExitReason.MODEL_FREE_COMPLETE: (0, 1),
    ExitReason.COULD_NOT_START: (1, 0),
    ExitReason.COULD_NOT_COMPLETE: (1, 0),
    ExitReason.SIX_DEFINITIONS_COMPLETE: (0, 1),
    ExitReason.SPREAD_OUTSIDE_BAND: (1, 0),
    ExitReason.SCORING_COMPLETE: (0, 0),
}


@pytest.mark.parametrize("reason", list(ExitReason), ids=lambda r: r.value)
def test_each_exit_reason_has_one_planted_report_and_its_control(
    reason: ExitReason, small, tmp_path: Path
) -> None:
    """R25 (`BR15.3`, `BR10.1`, `NFR5.1`, `NFR7.1`, `NFR2.2`): one case per reason.

    Written before `exit_decision.py`, from `C1` as amended. Each neighbour is its
    control: removing the one planted input that should move the status moves it.
    Both a FAIL and not-demonstrated give 1, so 1 outranks 2; an argument error
    gives 1. Each trailer names its reason.
    """
    (status, trailer), (neighbour, _) = _case(reason, small, tmp_path)
    assert (status, neighbour) == EXPECTED[reason]
    assert TRAILER_WORDS[reason] in trailer, trailer
    both = decide(
        "full_run", failed_count=1, thesis_outcome=ThesisOutcome.NOT_DEMONSTRATED
    )
    assert both is ExitReason.CHECK_FAILED
    argument = run_in_process(["--nope"], stubbed_dependencies(small, tmp_path))
    assert argument.status == 1


def _refused(small, directory: Path, report) -> tuple[int, str]:
    captured = _full(small, directory, report)
    return captured.status, captured.stdout


def test_report_shape_and_class_sum_refusals_and_the_failed_count_drift_guard(
    small, tmp_path: Path
) -> None:
    """R26 (`BR8.3`, `BR8.4`, `BR6.5`, NFR-design review R-2): three refusals.

    Planted report VIEWS, each refused as `VerificationReportRefused`, exit 1:
    a model-free report with a distribution, and a full one without; class counts
    that do not sum to the error outcomes; and a `failed_count` that disagrees with
    the FAIL rows.

    THE `BR8.3` ROW IS A DRIFT GUARD, NOT INDEPENDENT EVIDENCE. It cannot fail
    against U8's built report, because U8 defines `failed_count` as that very tally,
    so the only report that can trip it is a planted one. This shows the guard
    runs; it does not show that U8's count is right, which is U8's `V64`.
    Control: a consistent planted report passes all three.
    """
    consistent = planted_report()
    status, stdout = _refused(small, tmp_path / "consistent", consistent)
    assert status == 0 and "verification report was refused" not in stdout

    drift = dataclasses.replace(consistent, failed_count=1)
    no_distribution = dataclasses.replace(consistent, distribution=None)
    unsummed = dataclasses.replace(
        consistent,
        distribution=types.SimpleNamespace(
            **{
                **dataclasses.asdict(planted_distribution()),
                "error_outcome_count": 2,
                "error_outcome_counts_by_class": (("throttled", 1),),
            }
        ),
    )
    for label, report in (
        ("failed count drift guard", drift),
        ("full report without a distribution", no_distribution),
        ("class counts that do not sum", unsummed),
    ):
        status, stdout = _refused(small, tmp_path / label.replace(" ", "-"), report)
        assert status == 1, label
        assert "verification report was refused" in stdout, label
        assert "the demo could not complete" in stdout, label
    model_free_directory = tmp_path / "model-free"
    model_free_directory.mkdir()
    with_distribution = dataclasses.replace(
        planted_report(model_free=True), distribution=planted_distribution()
    )
    refused = run_in_process(
        ["--model-free"],
        stubbed_dependencies(
            small, model_free_directory, model_free=True, report=with_distribution
        ),
    )
    assert refused.status == 1
    assert "verification report was refused" in refused.stdout


def test_the_exit_two_note_states_the_reports_expectation(
    small, tmp_path: Path
) -> None:
    """R28 (`NFR7.1`, `BR8.5`): the note's numbers are `C15`'s expected fields.

    The planted report expects 7 distinct and 9.5 points, which are not `NFR7`'s, so
    a note that printed literals of its own would fail. Control: the same report
    with `demonstrated` exits 0 and prints no note.
    """
    distribution = planted_distribution(
        expected_distinct_value_count=7, expected_spread_points=9.5
    )
    note = "On this schema the ungoverned path did not diverge"
    not_demonstrated = _full(
        small,
        tmp_path / "two",
        planted_report(thesis="not_demonstrated", distribution=distribution),
    )
    assert not_demonstrated.status == 2
    assert note in not_demonstrated.stdout
    text = " ".join(not_demonstrated.stdout.split())
    assert "at least 7 distinct answers" in text
    assert "at least 9.5pp" in text
    demonstrated = _full(
        small,
        tmp_path / "zero",
        planted_report(thesis="demonstrated", distribution=distribution),
    )
    assert demonstrated.status == 0
    assert note not in demonstrated.stdout
