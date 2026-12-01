"""Checks R1-R6: the parser and one stream (`SD3`, `D1`).

Every child's stdout and stderr are captured SEPARATELY: a merged capture would
credit stderr text to stdout, which is the one-stream rule's exact failure.
"""

from __future__ import annotations

import contextlib
import inspect
import io
import time
from pathlib import Path

import pytest

from meaninggate.runner.command_line import (
    ArgumentsRefused,
    StdoutArgumentParser,
    build_main_parser,
    build_six_definitions_parser,
    help_text,
    parse_invocation,
)
from meaninggate.runner.exit_decision import (
    COLUMN_ASSUMPTION,
    EXIT_REGISTER,
    PRECEDENCE,
)
from meaninggate.runner.refusals import RefusalKind, invalid_arguments
from tests.runner._guard import guarded_environment, python_argv, run_child, start_child
from tests.runner._support import assert_portable_capture


def register_phrases_missing(text: str) -> list[str]:
    """`R1`'s comparison against `exit_decision`'s literal, not a typed second copy."""
    phrases = [f"{status}  {meaning}" for status, meaning in EXIT_REGISTER]
    phrases += [PRECEDENCE, COLUMN_ASSUMPTION]
    return [phrase for phrase in phrases if phrase not in text]


def test_help_goes_to_stdout_and_states_the_exit_register(tmp_path: Path) -> None:
    """R1 (`BR1.8`, `NFR14.1`): `--help` on stdout, exit 0, the register stated.

    Control: a planted help text with "1 outranks 2" removed fails the comparison,
    naming the phrase.
    """
    completed = run_child(
        python_argv("-m", "meaninggate", "--help"),
        cwd=tmp_path,
        environment=guarded_environment(tmp_path),
    )
    assert completed.returncode == 0
    text = assert_portable_capture(completed.stdout, completed.stderr)
    assert register_phrases_missing(text) == []
    assert "\n".join(help_text(six_definitions=False)) + "\n" == text
    planted = text.replace(PRECEDENCE, "1 comes before 2")
    assert register_phrases_missing(planted) == [PRECEDENCE]


ARGUMENT_ERRORS = {
    "non_ascii_seed": ["--seed", "é"],
    "unknown_colour": ["--color", "x"],
    "unknown_option": ["--nope"],
    "two_commands": ["--model-free", "--score-refusal-evaluation"],
    "zero_claim_count": [
        "--score-refusal-evaluation",
        "--seed",
        "7",
        "--claim-count",
        "0",
    ],
    "scoring_without_seed": ["--score-refusal-evaluation", "--claim-count", "300"],
}


def argument_error_problems(returncode: int, stdout: bytes, stderr: bytes) -> list[str]:
    """What `R2` requires of an argument error, as a list of what is wrong."""
    problems = []
    if returncode != 1:
        problems.append(f"exit {returncode}, not 1")
    if stderr:
        problems.append("stderr is not empty")
    if not stdout.isascii():
        problems.append("stdout is not ASCII")
    text = stdout.decode("ascii", "replace")
    if "usage:" not in text:
        problems.append("no usage")
    if "RESULT: " not in text:
        problems.append("no trailer")
    return problems


@pytest.mark.parametrize("case", sorted(ARGUMENT_ERRORS))
def test_every_argument_error_goes_to_stdout_and_exits_one(
    case: str, tmp_path: Path
) -> None:
    """R2 (`BR1.9`, `NFR14.1`): stdout only, ASCII, the usage, the trailer, exit 1."""
    completed = run_child(
        python_argv("-m", "meaninggate", *ARGUMENT_ERRORS[case]),
        cwd=tmp_path,
        environment=guarded_environment(tmp_path),
    )
    assert (
        argument_error_problems(
            completed.returncode, completed.stdout, completed.stderr
        )
        == []
    )
    text = assert_portable_capture(completed.stdout, completed.stderr)
    if case == "non_ascii_seed":
        assert "\\u00e9" in text
    with pytest.raises(ArgumentsRefused) as raised:
        parse_invocation(list(ARGUMENT_ERRORS[case]), six_definitions=False)
    refusal = invalid_arguments(str(raised.value), ())
    assert refusal.refusal_kind is RefusalKind.INVALID_ARGUMENTS


STOCK_PARSER = """
import argparse
import sys

parser = argparse.ArgumentParser(prog="stock")
parser.add_argument("--seed", type=int)
parser.parse_args(sys.argv[1:])
"""


def test_a_stock_parser_fails_the_stream_predicate(tmp_path: Path) -> None:
    """R3 (`NFR14.1`): the control for R2. Stock argparse writes stderr and exits 2."""
    completed = run_child(
        python_argv("-c", STOCK_PARSER, "--seed", "é"),
        cwd=tmp_path,
        environment=guarded_environment(tmp_path),
    )
    problems = argument_error_problems(
        completed.returncode, completed.stdout, completed.stderr
    )
    assert "exit 2, not 1" in problems
    assert "stderr is not empty" in problems
    assert "é" in completed.stderr.decode("utf-8")


class _PrintingParser(StdoutArgumentParser):
    """A planted regression: it prints before raising."""

    def error(self, message: str):  # type: ignore[override]
        print(message)
        raise ArgumentsRefused(message)


def _raised(parser: StdoutArgumentParser, argv: list[str]) -> tuple[str, str, str]:
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        with pytest.raises(ArgumentsRefused) as raised:
            parser.parse_args(argv)
    return str(raised.value), stdout.getvalue(), stderr.getvalue()


def test_the_parser_raises_and_prints_nothing() -> None:
    """R4 (`D1`, `NFR14.1`): measured messages, raised; both streams empty.

    Control: a planted subclass that prints and then raises fails the same check.
    """
    assert _raised(build_main_parser(), ["--seed", "é"]) == (
        "argument --seed: invalid int value: 'é'",
        "",
        "",
    )
    assert _raised(build_main_parser(), ["--nope"]) == (
        "unrecognized arguments: --nope",
        "",
        "",
    )
    planted = _PrintingParser(prog="planted", add_help=False)
    planted.add_argument("--seed", type=int)
    _, printed, _ = _raised(planted, ["--nope"])
    assert printed != ""


CLOSED_PIPE_CHILD = """
import sys
import time
from pathlib import Path

from meaninggate.runner.dependencies import RunnerDependencies
from meaninggate.runner.entry import run_command
from meaninggate.synthetic_data.generator import SyntheticWorldGenerator

flag = Path(sys.argv[1])


def generate(request):
    while not flag.exists():
        time.sleep(0.02)
    return SyntheticWorldGenerator().generate(request)


sys.exit(
    run_command(
        ["--model-free"],
        dependencies=RunnerDependencies(generate=generate),
        claim_count_for_tests=300,
    )
)
"""

#: Output still buffered when the interpreter shuts down, with no `os.devnull`
#: switch. Measured on 3.12.13: THIS is the shape that prints "Exception ignored";
#: a child that catches `BrokenPipeError` from an explicit flush and exits does not,
#: because the failed flush discards the buffer, so that shape cannot be the control.
NAIVE_CLOSED_PIPE_CHILD = """
import sys
import time
from pathlib import Path

flag = Path(sys.argv[1])
print("first line", flush=True)
while not flag.exists():
    time.sleep(0.02)
print("more output")
sys.exit(1)
"""


def _close_after_first_line(tmp_path: Path, script: str) -> tuple[int, bytes]:
    flag = tmp_path / "go"
    child = start_child(
        python_argv("-c", script, str(flag)),
        cwd=tmp_path,
        environment=guarded_environment(tmp_path),
    )
    assert child.stdout is not None and child.stderr is not None
    child.stdout.readline()
    child.stdout.close()
    flag.write_text("go", encoding="ascii")
    deadline = time.monotonic() + 120
    while child.poll() is None and time.monotonic() < deadline:
        time.sleep(0.05)
    stderr = child.stderr.read()
    child.stderr.close()
    return child.wait(timeout=5), stderr


def test_a_closed_stdout_stops_the_run_cleanly(tmp_path: Path) -> None:
    """R5 (`SD3`, `NFR14.1`): exit 1, and no "Exception ignored" on stderr.

    Control: a scratch child that writes to a closed pipe without the stream's
    `os.devnull` switch shows "Exception ignored" on stderr, so the probe can see it.
    """
    (tmp_path / "runner").mkdir()
    status, stderr = _close_after_first_line(tmp_path / "runner", CLOSED_PIPE_CHILD)
    assert status == 1
    assert stderr == b""
    (tmp_path / "naive").mkdir()
    _, naive = _close_after_first_line(tmp_path / "naive", NAIVE_CLOSED_PIPE_CHILD)
    assert b"Exception ignored" in naive


def claim_count_options(parser: StdoutArgumentParser) -> list[str]:
    """Every option whose destination could reach the test-only claim count."""
    return [
        "/".join(action.option_strings)
        for action in parser._actions
        if "claim_count_for_tests" in (action.dest or "")
        or any("for-tests" in option for option in action.option_strings)
    ]


def test_no_option_reaches_the_claim_count() -> None:
    """R6 (`BR1.3`, `NFR1.1`): no option reaches `claim_count_for_tests`.

    `--claim-count` on the full, model-free or six-rate command is an argument
    error, and `run_command`'s keyword is keyword-only. Control: a planted parser
    with a `--claim-count-for-tests` option is flagged by the same function.
    """
    for parser in (build_main_parser(), build_six_definitions_parser()):
        assert claim_count_options(parser) == []
    for argv, six in (
        (["--claim-count", "300"], False),
        (["--model-free", "--claim-count", "300"], False),
        (["--claim-count", "300"], True),
    ):
        with pytest.raises(ArgumentsRefused):
            parse_invocation(argv, six_definitions=six)
    from meaninggate.runner.entry import run_command

    keyword = inspect.signature(run_command).parameters["claim_count_for_tests"]
    assert keyword.kind is inspect.Parameter.KEYWORD_ONLY
    planted = build_main_parser()
    planted.add_argument("--claim-count-for-tests", type=int)
    assert claim_count_options(planted) == ["--claim-count-for-tests"]
