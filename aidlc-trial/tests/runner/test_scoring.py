"""Check R37: the scoring command's header describes the evaluation set (`BR3.5`)."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest

from meaninggate.foundations.run_record import CommandName, RunRecordStore
from tests.runner._support import (
    build_small_world,
    run_in_process,
    stubbed_dependencies,
)

SCORING = ["--score-refusal-evaluation", "--seed", "7", "--claim-count", "300"]


@pytest.fixture(scope="module")
def small(tmp_path_factory):
    return build_small_world(tmp_path_factory.mktemp("small-world"))


def header_problems(header, identifier: str, count: int) -> list[str]:
    """`R37`'s comparison of a scoring header against U7's own functions."""
    problems = []
    if header.question_text != identifier:
        problems.append("question_text is not evaluation_set_identifier()")
    if header.expected_model_call_count != count:
        problems.append(f"expected_model_call_count is not {count}")
    if header.command_name is not CommandName.SCORING_RUN:
        problems.append("command_name is not scoring_run")
    return problems


def test_the_scoring_header_describes_the_evaluation_set(small, tmp_path: Path) -> None:
    """R37 (`BR15.5`, `BR3.5`): the question is the set's identifier, count its size.

    Both are compared with U7's functions, `evaluation_set_identifier()` and
    `len(EVALUATION_SET)` (49, measured), never with a typed literal. Control: a
    planted header with one question fewer is refused by the same comparison.
    """
    from meaninggate.refusal_evaluation.evaluation_set import evaluation_set_identifier
    from meaninggate.refusal_evaluation.questions import EVALUATION_SET
    from tests.runner.test_output_files import StubAnswerer

    captured = run_in_process(
        SCORING,
        stubbed_dependencies(
            small, tmp_path, governed_harness=lambda **a: StubAnswerer(a)
        ),
    )
    assert captured.status == 0, captured.stdout[-2000:]
    record = RunRecordStore(
        tmp_path / "meaninggate-output" / "refusal-evaluation-run-record.jsonl"
    ).read()
    identifier, count = evaluation_set_identifier(), len(EVALUATION_SET)
    assert count == 49
    assert header_problems(record.header, identifier, count) == []
    assert f"{count} model calls" in captured.stdout
    fewer = dataclasses.replace(record.header, expected_model_call_count=count - 1)
    assert header_problems(fewer, identifier, count) == [
        f"expected_model_call_count is not {count}"
    ]


def test_the_scoring_header_shows_the_temperature_that_was_configured(
    small, tmp_path: Path
) -> None:
    """Build-and-Test review R-1: the scoring command's own header line.

    Loop-back 1 step 51 changed this command's temperature display, and the mutation
    "always show DEFAULT_TEMPERATURE here" survived the whole suite: the full run's
    header was asserted, this command's was not. A header that shows a temperature
    nobody configured is the same class of defect as the misreported rejection that
    caused the loop-back, so it gets its own assertion on this path.
    """
    from tests.runner._support import configured_environment
    from tests.runner.test_output_files import StubAnswerer

    captured = run_in_process(
        SCORING,
        stubbed_dependencies(
            small,
            tmp_path,
            governed_harness=lambda **a: StubAnswerer(a),
            environment=configured_environment(
                MEANINGGATE_MODEL_TEMPERATURE="unset",
            ),
        ),
    )
    assert captured.status == 0, captured.stdout[-2000:]
    assert "Temperature: unset" in captured.stdout
    # NEGATIVE CONTROL: the default must not appear when it was not configured.
    assert "Temperature: 0.7" not in captured.stdout
