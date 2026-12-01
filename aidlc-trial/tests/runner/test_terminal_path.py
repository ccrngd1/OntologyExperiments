"""Checks R51 and R52: the terminal path and the piped path (`SD8`, `SD11`, `D2`).

The terminal is a real `pty.openpty()` pair, with the child's stdout on the replica
side and its stderr on a pipe, so `isatty()` is true in the process that makes the
decision. `isatty` is never patched. The replica is put in raw mode, so the pair
passes the child's bytes through untranslated.
"""

from __future__ import annotations

import os
import pty
import threading
import tty
from pathlib import Path

import pytest

from meaninggate.runner.composer.text import without_colour
from tests.runner._guard import guarded_environment, python_argv, start_child
from tests.runner._support import (
    assert_portable_capture,
    build_small_world,
    run_in_process,
    strip_terminal_control,
    stubbed_dependencies,
)

HEADINGS = (
    "RUN",
    "PROGRESS",
    "CONTRAST",
    "UNGOVERNED",
    "GOVERNED",
    "VERIFICATION",
    "SIX DEFINITIONS",
)
MODEL_FREE_AT_300 = """
import sys

from meaninggate.runner.dependencies import RunnerDependencies
from meaninggate.runner.entry import run_command

sys.exit(
    run_command(
        ["--model-free"], dependencies=RunnerDependencies(), claim_count_for_tests=300
    )
)
"""


def headings_in_order(text: str) -> bool:
    found = [
        line[4:].rsplit(" -", 1)[0].strip()
        for line in text.splitlines()
        if line.startswith("--- ")
    ]
    return tuple(found) == HEADINGS


def accessibility_problems(text: str) -> list[str]:
    """`BR13.5`'s three properties, on one path's colourless bytes."""
    problems = []
    if not headings_in_order(text):
        problems.append("section boundaries are not the seven headings, in order")
    for line in text.splitlines():
        if line.strip() in {"PASS", "FAIL", "REPORTED", "SKIPPED"}:
            problems.append(f"a token stands alone, carrying no row: {line!r}")
    if "RESULT: " not in text:
        problems.append("no trailer: the outcome has no words")
    return problems


def _read_all(descriptor: int, into: list[bytes]) -> None:
    while True:
        try:
            chunk = os.read(descriptor, 65536)
        except OSError:  # EIO: the child closed the replica
            return
        if not chunk:
            return
        into.append(chunk)


def test_the_terminal_and_piped_paths_agree_at_three_hundred_claims(
    tmp_path: Path,
) -> None:
    """R51 (`BR15.2`, `BR13.5`, `NFR14.3`, `NFR9.8`, decided `Q3`): both paths, at once.

    Two children start concurrently, one under a pseudo-terminal and one piped, each
    running the model-free command at 300 claims through `run_command`'s test-only
    keyword, under the guard, in its own directory. With colour spans and `\\r`
    rewrites stripped, the terminal bytes equal the piped bytes exactly. On both: the
    seven headings in order, ASCII within 80 columns, and the three accessibility
    properties. Inline mode rewrote the in-flight line, and finished lines stayed.
    Controls: one changed byte fails the comparison; the unstripped terminal bytes
    differ from the piped ones, so the strip is doing work.
    """
    primary, replica = pty.openpty()
    tty.setraw(replica)
    (tmp_path / "terminal").mkdir()
    (tmp_path / "piped").mkdir()
    terminal = start_child(
        python_argv("-c", MODEL_FREE_AT_300),
        cwd=tmp_path / "terminal",
        environment=guarded_environment(tmp_path / "terminal", TERM="xterm"),
        stdout=replica,
    )
    os.close(replica)
    piped = start_child(
        python_argv("-c", MODEL_FREE_AT_300),
        cwd=tmp_path / "piped",
        environment=guarded_environment(tmp_path / "piped", TERM="xterm"),
    )
    chunks: list[bytes] = []
    reader = threading.Thread(target=_read_all, args=(primary, chunks))
    reader.start()
    piped_out, piped_err = piped.communicate(timeout=300)
    terminal_err = terminal.stderr.read() if terminal.stderr else b""
    terminal.wait(timeout=300)
    reader.join(timeout=60)
    os.close(primary)
    assert (terminal.returncode, piped.returncode) == (0, 0)
    assert terminal_err == b"" and piped_err == b""
    raw = b"".join(chunks).decode("ascii")
    piped_text = assert_portable_capture(piped_out, piped_err)
    assert_portable_capture(raw, terminal_err)
    stripped = strip_terminal_control(raw)
    assert stripped == piped_text
    assert "\x1b[" in raw and "\r" in raw, "colour and rewriting were on"
    assert raw != piped_text
    changed = stripped.replace("Seed: 7", "Seed: 8", 1)
    assert changed != piped_text
    for text in (piped_text, stripped):
        assert accessibility_problems(text) == []
    progress = stripped.split("--- PROGRESS ")[1].split("\n--- ")[0]
    assert all(
        "done" in line or "not run" in line
        for line in progress.splitlines()[1:]
        if line
    )


@pytest.fixture(scope="module")
def small(tmp_path_factory):
    return build_small_world(tmp_path_factory.mktemp("small-world"))


@pytest.mark.parametrize("case", ["pipe", "no_color", "term_dumb", "color_never"])
def test_with_colour_off_no_sgr_byte_appears(case: str, small, tmp_path: Path) -> None:
    """R52 (`NFR14.3`, `C1`): four ways colour is off, and none leaves an SGR byte.

    Control: `--color always` on a pipe holds SGR spans.
    """
    from tests.runner._support import RecordingEnvironment

    environment = {"MEANINGGATE_MODEL_IDENTIFIER": "planted.model-v1"}
    argv: list[str] = ["--model-free"]
    terminal = case != "pipe"
    if case == "no_color":
        environment["NO_COLOR"] = "1"
    if case == "term_dumb":
        environment["TERM"] = "dumb"
    if case == "color_never":
        argv.append("--color=never")
    captured = run_in_process(
        argv,
        stubbed_dependencies(
            small,
            tmp_path,
            model_free=True,
            environment=RecordingEnvironment(environment),
        ),
        terminal=terminal,
    )
    assert captured.status == 0
    assert "\x1b[" not in captured.stdout
    (tmp_path / "control").mkdir()
    forced = run_in_process(
        ["--model-free", "--color", "always"],
        stubbed_dependencies(small, tmp_path / "control", model_free=True),
    )
    assert "\x1b[" in forced.stdout
    assert without_colour(forced.stdout) != forced.stdout
