"""Checks R43-R46: progress, flushed before its work, one line per event (`SD7`).

Every exact line count runs on the piped path: a count taken on a terminal would
count rewrites.
"""

from __future__ import annotations

import os
import re
import select
import time
from pathlib import Path

import pytest

from tests.runner._guard import guarded_environment, python_argv, start_child
from tests.runner._support import (
    CountingTransport,
    ModelClientFactory,
    build_small_world,
    run_in_process,
    stubbed_dependencies,
)

READ_TIMEOUT_SECONDS = 10.0
SCORING = ["--score-refusal-evaluation", "--seed", "7", "--claim-count", "300"]


@pytest.fixture(scope="module")
def small(tmp_path_factory):
    return build_small_world(tmp_path_factory.mktemp("small-world"))


def read_until(stream, marker: bytes, timeout: float) -> bytes:
    """Bytes from `stream` until `marker` appears, or until `timeout` passes."""
    seen = b""
    deadline = time.monotonic() + timeout
    descriptor = stream.fileno()
    while marker not in seen:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        ready, _, _ = select.select([descriptor], [], [], remaining)
        if not ready:
            break
        chunk = os.read(descriptor, 65536)
        if not chunk:
            break
        seen += chunk
    return seen


BLOCKING_LOAD_CHILD = """
import sys
from pathlib import Path

from meaninggate.runner.dependencies import RunnerDependencies
from meaninggate.runner.entry import run_command
from meaninggate.runner import output_stream
from meaninggate.synthetic_data.warehouse import ClaimWarehouse, WarehouseError

fifo = Path(sys.argv[1])
if sys.argv[2] == "unflushed":
    original = output_stream.OutputStream.write
    output_stream.OutputStream.write = (
        lambda self, text, *, flush=False: original(self, text, flush=False)
    )


class BlockingWarehouse(ClaimWarehouse):
    def load(self, world):
        with fifo.open("r", encoding="ascii") as gate:
            gate.read()
        raise WarehouseError("planted stop after the test read the line")


sys.exit(
    run_command(
        ["--model-free"],
        dependencies=RunnerDependencies(warehouse=BlockingWarehouse),
        claim_count_for_tests=300,
    )
)
"""


def _blocked_start(
    tmp_path: Path, mode: str, timeout: float
) -> tuple[bytes, bytes, int]:
    tmp_path.mkdir(parents=True, exist_ok=True)
    fifo = tmp_path / "gate"
    os.mkfifo(fifo)
    child = start_child(
        python_argv("-c", BLOCKING_LOAD_CHILD, str(fifo), mode),
        cwd=tmp_path,
        environment=guarded_environment(tmp_path / "guard"),
    )
    assert child.stdout is not None and child.stderr is not None
    seen = read_until(child.stdout, b"[2/6] Building warehouse", timeout)
    with fifo.open("w", encoding="ascii") as gate:
        gate.write("go")
    rest, stderr = child.communicate(timeout=120)
    return seen, stderr, child.returncode


def test_a_stage_start_is_flushed_before_its_work(tmp_path: Path) -> None:
    """R43 (`NFR15.1`, `BR4.1`): `[2/6]`'s start line is readable while its work waits.

    A stub load blocks on a pipe until the test has read the line, with a 10 s read
    timeout. Stderr is empty. Control: a reporter that writes without flushing makes
    the same read time out, so an unflushed line fails the check.
    """
    seen, stderr, status = _blocked_start(
        tmp_path / "flushed", "flushed", READ_TIMEOUT_SECONDS
    )
    assert b"[2/6] Building warehouse" in seen
    assert stderr == b""
    assert status == 1
    seen, _, _ = _blocked_start(tmp_path / "unflushed", "unflushed", 3.0)
    assert b"[2/6] Building warehouse" not in seen


BLOCKING_CALL_CHILD = """
import sys
from pathlib import Path

from meaninggate.foundations.model_client import ModelAccessDenied, ModelClient
from meaninggate.runner.dependencies import RunnerDependencies
from meaninggate.runner.entry import run_command
from tests.runner._support import (
    ConformantGate,
    StubGovernedHarness,
    resolvable,
)

fifo = Path(sys.argv[1])


class Blocking:
    calls = 0

    def invoke(self, prompt, *, tools):
        Blocking.calls += 1
        if Blocking.calls == 1:
            with fifo.open("r", encoding="ascii") as gate:
                gate.read()
        if Blocking.calls == 3:
            raise ModelAccessDenied("planted")
        return {"provider_request_identifier": f"p-{Blocking.calls}",
                "text": "The rate is 12.8%.", "token_usage": 1}


dependencies = RunnerDependencies(
    gate=ConformantGate,
    governed_harness=lambda **a: StubGovernedHarness(a),
    credential_check=resolvable,
    model_client=lambda c: ModelClient(
        c, transport_factory=Blocking, sleep=lambda s: None
    ),
    environment={"MEANINGGATE_MODEL_IDENTIFIER": "planted.model-v1"},
)
sys.exit(run_command([], dependencies=dependencies, claim_count_for_tests=300))
"""


def test_an_iteration_line_is_written_before_its_first_model_call(
    small, tmp_path: Path
) -> None:
    """R44 (`NFR15.3`, `BR4.3`): "run k of 20" is readable while its call waits.

    A stub transport blocks until the test has read "run 1 of 20". A fatal stub on
    iteration 3 shows "error: access_denied" for run 3, and then `ERROR:`. Control:
    the same stub without the callback shows no "run 3 of 20" before `ERROR:`.
    """
    fifo = tmp_path / "gate"
    os.mkfifo(fifo)
    child = start_child(
        python_argv("-c", BLOCKING_CALL_CHILD, str(fifo)),
        cwd=tmp_path,
        environment=guarded_environment(tmp_path / "guard", allow_model_client=True),
    )
    assert child.stdout is not None
    seen = read_until(child.stdout, b"Ungoverned harness, run 1 of 20", 60.0)
    if b"Ungoverned harness, run 1 of 20" not in seen:
        # Opening the gate for writing would block forever with no reader.
        child.kill()
        child.communicate(timeout=30)
        pytest.fail(f"the child never reached run 1: {seen[-2000:]!r}")
    with fifo.open("w", encoding="ascii") as gate:
        gate.write("go")
    rest, stderr = child.communicate(timeout=120)
    assert b"Ungoverned harness, run 1 of 20" in seen
    assert stderr == b""
    text = (seen + rest).decode("ascii")
    line = next(
        text_line for text_line in text.splitlines() if "run 3 of 20" in text_line
    )
    assert "error: access_denied" in line
    assert text.index("run 3 of 20") < text.index("ERROR: ")

    from meaninggate.foundations.model_client import ModelAccessDenied
    from meaninggate.runner.dependencies import RunnerDependencies

    real = RunnerDependencies().ungoverned_harness

    def without_callback(**arguments):
        arguments.pop("progress_callback")
        return real(**arguments)

    factory = ModelClientFactory(
        CountingTransport(
            steps=[
                {"provider_request_identifier": "a", "text": "12.8%", "token_usage": 1},
                {"provider_request_identifier": "b", "text": "12.8%", "token_usage": 1},
                ModelAccessDenied("planted"),
            ]
        )
    )
    (tmp_path / "control").mkdir()
    control = run_in_process(
        [],
        stubbed_dependencies(
            small,
            tmp_path / "control",
            model_client=factory,
            ungoverned_harness=without_callback,
        ),
    )
    assert "run 3 of 20" not in control.stdout.split("ERROR: ")[0]


def question_lines(stdout: str) -> list[str]:
    return [line for line in stdout.splitlines() if "Scoring, question " in line]


def test_the_scoring_run_prints_one_line_per_question(small, tmp_path: Path) -> None:
    """R45 (`NFR15.2`, `BR11.4`): exactly one line per question, then its outcome.

    Stderr is empty and no "run k of 3" line appears; a throttled harness event
    annotates the open line with "retry n". Control: the same scoring path driven
    without the callback, as a test-only call, gives 0 lines, which is what W4
    step 7 as written would have produced.
    """
    from meaninggate.foundations.run_record import HarnessKind, OutcomeKind
    from meaninggate.harnesses.progress import finished
    from meaninggate.refusal_evaluation.questions import EVALUATION_SET
    from tests.runner.test_output_files import StubAnswerer

    class Annotating(StubAnswerer):
        def answer(self, question: str):
            outcome = super().answer(question)
            if self._count == 5 and self._callback is not None:
                self._callback(
                    finished(
                        HarnessKind.GOVERNED,
                        self._count,
                        3,
                        outcome_kind=OutcomeKind.ANSWERED,
                        error_class=None,
                        retry_attempts=2,
                    )
                )
            return outcome

    (tmp_path / "with").mkdir()
    captured = run_in_process(
        SCORING,
        stubbed_dependencies(
            small, tmp_path / "with", governed_harness=lambda **a: Annotating(a)
        ),
    )
    total = len(EVALUATION_SET)
    lines = question_lines(captured.stdout)
    assert len(lines) == total
    for number, line in enumerate(lines, start=1):
        assert line.startswith(f"[4/4] Scoring, question {number} of {total}"), line
        assert line.rstrip().endswith(("done", "retry 2")), line
    assert lines[4].endswith("done, retry 2")
    # The harness's own total (3) never reaches a line: U7's per-question total does.
    assert re.search(r"\bof 3\b", captured.stdout) is None
    assert captured.stderr == ""

    from meaninggate.runner.dependencies import RunnerDependencies

    real = RunnerDependencies().score_evaluation_set

    def without_callback(**arguments):
        arguments.pop("progress_callback")
        return real(**arguments)

    (tmp_path / "without").mkdir()
    silent = run_in_process(
        SCORING,
        stubbed_dependencies(
            small,
            tmp_path / "without",
            governed_harness=lambda **a: StubAnswerer(a),
            score_evaluation_set=without_callback,
        ),
    )
    assert question_lines(silent.stdout) == []


def iteration_lines(stdout: str, harness: str) -> list[str]:
    return [line for line in stdout.splitlines() if f"{harness} harness, run " in line]


def test_append_mode_gives_one_line_per_iteration_and_a_retry_keeps_its_ordinal(
    small, tmp_path: Path
) -> None:
    """R46 (`BR4.3`, `NFR6.2`): 20 ungoverned lines and 3 governed, one line each.

    The iteration throttled once keeps its ordinal. Control: a planted event stream
    that advances the ordinal on a retry gives 21 lines, and the same count fails.
    """
    from meaninggate.foundations.model_client import ModelThrottled
    from meaninggate.runner.dependencies import RunnerDependencies

    steps: list = []
    for n in range(1, 21):
        if n == 5:
            steps.append(ModelThrottled("slow"))
        steps.append(
            {
                "provider_request_identifier": f"p-{n}",
                "text": f"2{n % 10}.0%",
                "token_usage": 1,
            }
        )
    factory = ModelClientFactory(CountingTransport(steps=steps))
    captured = run_in_process(
        [],
        stubbed_dependencies(
            small,
            tmp_path,
            model_client=factory,
            ungoverned_harness=RunnerDependencies().ungoverned_harness,
        ),
    )
    ungoverned = iteration_lines(captured.stdout, "Ungoverned")
    governed = iteration_lines(captured.stdout, "Governed")
    assert len(ungoverned) == 20 and len(governed) == 3
    assert [line.split(" of ")[0].rsplit(" ", 1)[1] for line in ungoverned] == [
        str(n) for n in range(1, 21)
    ]
    assert "retry 1" in ungoverned[4]

    import io

    from meaninggate.foundations.run_record import HarnessKind, OutcomeKind
    from meaninggate.harnesses.progress import finished, started
    from meaninggate.runner.output_stream import OutputStream
    from meaninggate.runner.progress import ProgressReporter

    buffer = io.StringIO()
    reporter = ProgressReporter(
        stream=OutputStream(buffer), stage_total=6, rewrite=False
    )
    ordinal = 0
    for n in range(1, 21):
        ordinal += 1
        reporter.ungoverned_iteration(started(HarnessKind.UNGOVERNED, ordinal, 20))
        if n == 5:  # the planted defect: a retry reported as a new iteration
            reporter.ungoverned_iteration(
                finished(
                    HarnessKind.UNGOVERNED,
                    ordinal,
                    20,
                    outcome_kind=OutcomeKind.ERROR,
                    error_class=None,
                    retry_attempts=1,
                )
            )
            ordinal += 1
            reporter.ungoverned_iteration(started(HarnessKind.UNGOVERNED, ordinal, 20))
        reporter.ungoverned_iteration(
            finished(
                HarnessKind.UNGOVERNED,
                ordinal,
                20,
                outcome_kind=OutcomeKind.ANSWERED,
                error_class=None,
                retry_attempts=0,
            )
        )
    assert len(iteration_lines(buffer.getvalue(), "Ungoverned")) == 21


def test_a_ceiling_loop_without_an_answer_shows_its_own_outcome() -> None:
    """Phase 19: `BR4.3`'s four outcomes gain a fifth, "turn ceiling, no answer".

    A loop that reached the turn ceiling with no prose was recorded as answered and
    shown as "done, no rate stated". Control: the same event as an ANSWERED one with
    no rate, the pre-Phase-19 recording, still shows "done, no rate stated".
    """
    import io

    from meaninggate.foundations.run_record import HarnessKind, OutcomeKind
    from meaninggate.harnesses.progress import finished, started
    from meaninggate.runner.output_stream import OutputStream
    from meaninggate.runner.progress import (
        TURN_CEILING_WITHOUT_ANSWER_OUTCOME,
        ProgressReporter,
    )

    def shown(outcome_kind: OutcomeKind) -> str:
        buffer = io.StringIO()
        reporter = ProgressReporter(
            stream=OutputStream(buffer), stage_total=6, rewrite=False
        )
        reporter.ungoverned_iteration(started(HarnessKind.UNGOVERNED, 3, 20))
        reporter.ungoverned_iteration(
            finished(
                HarnessKind.UNGOVERNED,
                3,
                20,
                outcome_kind=outcome_kind,
                error_class=None,
                retry_attempts=0,
            )
        )
        (line,) = iteration_lines(buffer.getvalue(), "Ungoverned")
        return line

    ceiling = shown(OutcomeKind.TURN_CEILING_WITHOUT_ANSWER)
    assert TURN_CEILING_WITHOUT_ANSWER_OUTCOME == "turn ceiling, no answer"
    assert ceiling.rstrip().endswith(TURN_CEILING_WITHOUT_ANSWER_OUTCOME)
    assert "no rate stated" not in ceiling and "run 3 of 20" in ceiling
    assert shown(OutcomeKind.ANSWERED).rstrip().endswith("done, no rate stated")
