"""Checks R39-R42: typed stops, fail-closed model errors, visible retries (`SD6`)."""

from __future__ import annotations

from pathlib import Path

import pytest

from meaninggate.foundations.run_record import RunRecordStore
from meaninggate.runner.stops import typed_stage_errors
from tests.runner._support import (
    MODEL_IDENTIFIER,
    CountingTransport,
    ModelClientFactory,
    StubVerifier,
    build_small_world,
    planted_report,
    run_in_process,
    stubbed_dependencies,
)

PROVIDER_TEXT = "PROVIDER-TEXT-SENTINEL"


@pytest.fixture(scope="module")
def small(tmp_path_factory):
    return build_small_world(tmp_path_factory.mktemp("small-world"))


def _instance(error_class: type[BaseException]) -> BaseException:
    """One instance of a typed error, built the way its unit raises it."""
    name = error_class.__name__
    if name == "GateStopped":
        return error_class("planted", validation_error=False)  # type: ignore[call-arg]
    if name == "GovernedRunFailed":
        from meaninggate.foundations.run_record import ModelErrorClass

        return error_class("planted", ModelErrorClass.OTHER)  # type: ignore[call-arg]
    if name == "GovernedAnswerRejected":
        return error_class(5, "planted", "planted prose")  # type: ignore[call-arg]
    if name == "ScoringRefused":
        return error_class("R", "planted")  # type: ignore[call-arg]
    if name == "EvaluationSetInvalid":
        return error_class("W1", "planted")  # type: ignore[call-arg]
    return error_class("planted")


@pytest.mark.parametrize(
    "error_class", typed_stage_errors(), ids=lambda cls: cls.__name__
)
def test_a_typed_stage_error_stops_the_run(error_class, small, tmp_path: Path) -> None:
    """R39 (`NFR3.3`, `BR2.9`): parametrised over `typed_stage_errors()` itself.

    Each is raised by a stub stage: the verifier is called 0 times, there is no
    completion line, the error block and the trailer print, and the exit is 1. A
    class added to `BR2.9` is covered with no edit here. Control: a stub stage that
    raises nothing reaches the verifier exactly once.
    """
    error = _instance(error_class)
    verifier = StubVerifier(planted_report())

    class Raising:
        def __init__(self, arguments):
            self._arguments = arguments

        def run(self):
            raise error

        def capability_line(self):  # pragma: no cover - never reached
            raise AssertionError

    captured = run_in_process(
        [],
        stubbed_dependencies(
            small,
            tmp_path,
            ungoverned_harness=lambda **arguments: Raising(arguments),
            verify_full_run=verifier,
        ),
    )
    assert captured.status == 1
    assert verifier.requests == []
    assert "ERROR: " in captured.stdout
    assert "RESULT: the demo could not complete" in captured.stdout
    record = next((tmp_path / "meaninggate-output" / "runs").glob("*/run-record.jsonl"))
    assert RunRecordStore(record).read().completion is None
    control = tmp_path / "control"
    control.mkdir()
    reached = StubVerifier(planted_report())
    run_in_process([], stubbed_dependencies(small, control, verify_full_run=reached))
    assert len(reached.requests) == 1


@pytest.mark.parametrize("error_name", ["ModelAccessDenied", "ModelNotEnabled"])
def test_access_denied_and_model_not_enabled_fail_closed_and_fast(
    error_name: str, small, tmp_path: Path
) -> None:
    """R40 (`NFR6.3`, `NFR12.3`): one call, no sleep, the model and region, no text.

    The real governed harness meets a stub transport that raises on the first call,
    carrying provider text. Control: a successful stub completes.
    """
    from meaninggate.foundations import model_client

    failure = getattr(model_client, error_name)(PROVIDER_TEXT)
    factory = ModelClientFactory(CountingTransport(steps=[failure]))
    from meaninggate.runner.dependencies import RunnerDependencies

    captured = run_in_process(
        [],
        stubbed_dependencies(
            small,
            tmp_path,
            model_client=factory,
            governed_harness=RunnerDependencies().governed_harness,
        ),
    )
    assert captured.status == 1
    assert factory.transport.invocations == 1
    assert factory.sleeps == []
    assert MODEL_IDENTIFIER in captured.stdout and "us-east-1" in captured.stdout
    assert PROVIDER_TEXT not in captured.stdout + captured.stderr
    for path in (tmp_path / "meaninggate-output").rglob("*"):
        if path.is_file():
            assert PROVIDER_TEXT not in path.read_text(encoding="utf-8"), path
    record = next((tmp_path / "meaninggate-output" / "runs").glob("*/run-record.jsonl"))
    assert RunRecordStore(record).read().completion is None
    control = tmp_path / "control"
    control.mkdir()
    assert run_in_process([], stubbed_dependencies(small, control)).status == 0


def _answers(count: int, throttle_at: int = 0, throttles: int = 0) -> list:
    """Scripted ungoverned steps: one answer per iteration, throttled where asked."""
    from meaninggate.foundations.model_client import ModelThrottled

    steps: list = []
    for ordinal in range(1, count + 1):
        if ordinal == throttle_at:
            steps.extend(ModelThrottled("slow") for _ in range(throttles))
            if throttles >= 3:
                continue
        steps.append(
            {
                "provider_request_identifier": f"p-{ordinal}",
                "text": f"The rate is 2{ordinal % 10}.0%.",
                "token_usage": 5,
            }
        )
    return steps


def _ungoverned_run(small, directory: Path, steps: list):
    """The REAL ungoverned harness over a stub transport, and its captured run."""
    from meaninggate.runner.dependencies import RunnerDependencies

    directory.mkdir(parents=True, exist_ok=True)
    factory = ModelClientFactory(CountingTransport(steps=steps))
    captured = run_in_process(
        [],
        stubbed_dependencies(
            small,
            directory,
            model_client=factory,
            ungoverned_harness=RunnerDependencies().ungoverned_harness,
        ),
    )
    record = next(
        (directory / "meaninggate-output" / "runs").glob("*/run-record.jsonl")
    )
    return captured, RunRecordStore(record).read(), factory


def test_a_throttle_is_visible_and_bounded(small, tmp_path: Path) -> None:
    """R41 (`NFR6.2`, `BR3.3`): a retry is shown and counted, never an iteration.

    Iteration 5 throttled once: "retry 1", its `retry_attempts` 1, a header of 23,
    and 20 iterations. Throttled three times: "error: throttled" with "retry 2",
    still 20 iterations, and one error outcome. Control: with no throttle, no
    "retry" appears anywhere.
    """
    once, record, _ = _ungoverned_run(small, tmp_path / "once", _answers(20, 5, 1))
    assert "run 5 of 20" in once.stdout and "retry 1" in once.stdout
    assert "23 model calls" in once.stdout
    ungoverned = [i for i in record.iterations if i.harness_kind.value == "ungoverned"]
    assert len(ungoverned) == 20
    assert [i.retry_attempts for i in ungoverned][4] == 1
    thrice, record, _ = _ungoverned_run(small, tmp_path / "thrice", _answers(20, 5, 3))
    line = next(
        text_line
        for text_line in thrice.stdout.splitlines()
        if "run 5 of 20" in text_line
    )
    assert "error: throttled, retry 2" in line
    ungoverned = [i for i in record.iterations if i.harness_kind.value == "ungoverned"]
    assert len(ungoverned) == 20
    assert [i.outcome_kind.value for i in ungoverned].count("error") == 1
    none, _, _ = _ungoverned_run(small, tmp_path / "none", _answers(20))
    assert "retry" not in none.stdout


def test_the_last_resort_handler_never_continues(small, tmp_path: Path) -> None:
    """R42 (`NFR3.3`, `BR10.2`, `BR10.5`): an unlisted error stops the run.

    A stub stage raises an unlisted `RuntimeError`: the traceback through
    `render_untrusted`, an error block and the trailer, exit 1, and the next stage's
    stub called 0 times. A `GovernedAnswerRejected` shows its check, detail and
    prose under `BR10.5`'s label, and none of it reaches the record. Control: a stub
    stage that returns normally reaches the next stage.
    """
    from meaninggate.harnesses.governed import GovernedAnswerRejected
    from tests.runner._support import (
        Counter,
        StubGovernedHarness,
        StubUngovernedHarness,
    )

    next_stage = Counter(lambda **arguments: StubUngovernedHarness(arguments))

    class Unlisted:
        def __init__(self, arguments):
            pass

        def run(self):
            raise RuntimeError("PLANTED-UNLISTED \x1b[2J")

    (tmp_path / "unlisted").mkdir()
    captured = run_in_process(
        [],
        stubbed_dependencies(
            small,
            tmp_path / "unlisted",
            governed_harness=lambda **a: Unlisted(a),
            ungoverned_harness=next_stage,
        ),
    )
    assert captured.status == 1
    assert (
        "Traceback" in captured.stdout
        and "PLANTED-UNLISTED \\x1b[2J" in captured.stdout
    )
    assert "RESULT: the demo could not complete" in captured.stdout
    assert next_stage.calls == 0

    (tmp_path / "rejected").mkdir()
    rejection = GovernedAnswerRejected(5, "PLANTED-DETAIL", "PLANTED-REJECTED-PROSE")
    rejected = run_in_process(
        [],
        stubbed_dependencies(
            small,
            tmp_path / "rejected",
            governed_harness=lambda **a: StubGovernedHarness(a, raises=rejection),
        ),
    )
    assert rejected.status == 1
    diagnosis = rejected.stdout.split("Rejected governed prose, not recorded")[1]
    assert "PLANTED-REJECTED-PROSE" in diagnosis
    assert "output check 5" in rejected.stdout and "PLANTED-DETAIL" in rejected.stdout
    for path in (tmp_path / "rejected" / "meaninggate-output").rglob("*"):
        if path.is_file():
            assert "PLANTED-REJECTED-PROSE" not in path.read_text(encoding="utf-8")
    (tmp_path / "control").mkdir()
    reached = Counter(lambda **arguments: StubUngovernedHarness(arguments))
    run_in_process(
        [],
        stubbed_dependencies(small, tmp_path / "control", ungoverned_harness=reached),
    )
    assert reached.calls == 1
