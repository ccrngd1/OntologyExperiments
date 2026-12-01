"""Checks R65, R70-R72, and the default-world half of R67 and R68 (`SD11`).

THIS MODULE HOLDS EVERY CHECK THAT NEEDS THE DEFAULT 20,000-CLAIM WORLD, AND
NOTHING ELSE. Its fixture runs `python -m meaninggate --model-free` once, under the
guard, at seed 7, in its own directory. U6's check 61 deselects the whole module by
path (`CHECK_61_DESELECTED`), so it runs once per default pass: its own guard already
proves what that child would re-prove. No register control sits behind this fixture.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

import pytest

from tests.runner._guard import (
    GuardReport,
    guarded_environment,
    python_argv,
    read_report,
    run_child,
)
from tests.runner._support import assert_portable_capture

HEADINGS = (
    "RUN",
    "PROGRESS",
    "CONTRAST",
    "UNGOVERNED",
    "GOVERNED",
    "VERIFICATION",
    "SIX DEFINITIONS",
)
SHAPE_ROW = "six definitions keep the reference shape"
ISO_TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z|\d{8}T\d{6}Z")
RUN_SPECIFIC = re.compile(
    r"run-\d{8}T\d{6}Z-s\d+|meaninggate-output|meaninggate-warehouse"
)
ONE_SCREEN = (24, 80)


@dataclass(frozen=True)
class DefaultWorldRun:
    status: int
    stdout: str
    directory: Path
    report: GuardReport


@pytest.fixture(scope="module")
def default_world(tmp_path_factory) -> DefaultWorldRun:
    """The model-free command on the default world, once, guarded, cache-free."""
    directory = tmp_path_factory.mktemp("default-world")
    work = directory / "work"
    work.mkdir()
    environment = guarded_environment(directory / "guard")
    completed = run_child(
        python_argv("-m", "meaninggate", "--model-free"),
        cwd=work,
        environment=environment,
        timeout=1200,
    )
    stdout = assert_portable_capture(completed.stdout, completed.stderr)
    return DefaultWorldRun(completed.returncode, stdout, work, read_report(environment))


def six_definitions_block(stdout: str) -> str:
    start = stdout.index("--- SIX DEFINITIONS ")
    end = stdout.find("\nRESULT: ", start)
    return stdout[start:end].rstrip("\n")


def run_specific_lines(text: str) -> list[str]:
    """Lines naming a timestamp, a run identifier or an output path (`BR9.6`)."""
    return [
        line
        for line in text.splitlines()
        if ISO_TIMESTAMP.search(line) or RUN_SPECIFIC.search(line)
    ]


#: A rate that touches the text before it, as `v1.022.1%` did when a 47-character
#: identifier filled its column (`BR9.3`: an identifier never touches its rate).
#: Judged per whitespace-delimited token, so a well-formed `26.2%` never matches
#: inside itself: every token holding a `%` must be exactly one rate.
WHOLE_RATE = re.compile(r"\d{1,3}\.\d%")


def rows_touching_their_rate(block: str) -> list[str]:
    return [
        line
        for line in block.splitlines()
        if any(
            "%" in token and not WHOLE_RATE.fullmatch(token.rstrip(".,"))
            for token in line.split()
        )
    ]


def test_the_model_free_command_end_to_end_on_the_default_world(default_world) -> None:
    """R70 (`BR15.1`, `NFR8.1`): exit 0, seven headings, the shape row evaluated.

    The guard's report is empty: no connect, no client, no `boto3.client`. U8's
    shape row is evaluated here because this is the size its band was calibrated at;
    at 300 claims the same row is `SKIPPED`, naming 20,000 (U8's `V51`). R73 is the
    guard's control.
    """
    assert default_world.status == 0, default_world.stdout[-3000:]
    headings = [
        line[4:].rsplit(" -", 1)[0].strip()
        for line in default_world.stdout.splitlines()
        if line.startswith("--- ")
    ]
    assert tuple(headings) == HEADINGS
    (row,) = [text for text in default_world.stdout.splitlines() if SHAPE_ROW in text]
    assert row.split()[0] in {"PASS", "FAIL"}, row
    assert default_world.report.is_empty, default_world.report


def test_the_runs_manifest_is_the_generators_own_bytes(
    default_world, tmp_path: Path
) -> None:
    """R71 (`NFR1.1`): the run's manifest equals U3's own `serialize()`, byte for byte.

    The oracle is a fresh `generate` in a SEPARATE `-B` interpreter, so this is two
    processes and not one expression compared with itself. Control: seed 8's
    manifest differs.
    """
    (manifest,) = sorted(default_world.directory.rglob("ground-truth-manifest.json"))
    script = (
        "import sys\n"
        "from meaninggate.synthetic_data.generator import SyntheticWorldGenerator\n"
        "from meaninggate.synthetic_data.manifest import serialize\n"
        "from meaninggate.synthetic_data.records import GenerationRequest\n"
        "_, manifest = SyntheticWorldGenerator().generate("
        "GenerationRequest(int(sys.argv[1]), None))\n"
        "sys.stdout.write(serialize(manifest))\n"
    )
    environment = guarded_environment(tmp_path)
    oracle = run_child(
        python_argv("-c", script, "7"), cwd=tmp_path, environment=environment
    )
    assert oracle.returncode == 0, oracle.stderr
    assert manifest.read_bytes() == oracle.stdout
    other = run_child(
        python_argv("-c", script, "8"), cwd=tmp_path, environment=environment
    )
    assert other.stdout != oracle.stdout


@pytest.fixture(scope="module")
def six_rate_run(tmp_path_factory) -> tuple[int, str, GuardReport, Path]:
    directory = tmp_path_factory.mktemp("six-rate")
    work = directory / "work"
    work.mkdir()
    environment = guarded_environment(directory / "guard")
    completed = run_child(
        python_argv("-m", "meaninggate.six_definitions"),
        cwd=work,
        environment=environment,
        timeout=600,
    )
    stdout = assert_portable_capture(completed.stdout, completed.stderr)
    return completed.returncode, stdout, read_report(environment), work


def test_the_six_rate_command_prints_nothing_run_specific_and_fits_one_screen(
    default_world, six_rate_run
) -> None:
    """R72 (`NFR1.2`, `BR9.6`, `NFR9.6`): one block, byte for byte, on one screen.

    The dedicated command's SIX DEFINITIONS block equals the model-free run's, from
    two fresh interpreters and two commands. Nothing in its output is specific to
    the run, and it fits 24 lines of 80 columns. No identifier touches its rate
    (`BR9.3`). Controls: a planted line carrying `run-20260928T000000Z-s7` is flagged
    by the same scan, and so is a planted row whose rate touches its identifier.
    """
    status, stdout, _, work = six_rate_run
    assert status == 0, stdout
    assert six_definitions_block(stdout) == six_definitions_block(default_world.stdout)
    assert run_specific_lines(stdout) == []
    assert rows_touching_their_rate(six_definitions_block(stdout)) == []
    planted = "  2  header_grain_with_duplicates_and_reversals v1.022.1%          289"
    assert rows_touching_their_rate(planted) == [planted]
    lines = stdout.rstrip("\n").splitlines()
    assert len(lines) <= ONE_SCREEN[0]
    assert all(len(line) <= ONE_SCREEN[1] for line in lines)
    assert run_specific_lines("Spread line\nrun-20260928T000000Z-s7 was here\n") == [
        "run-20260928T000000Z-s7 was here"
    ]
    assert not (work / "meaninggate-output").exists()


def test_the_model_free_paths_never_import_the_transport(
    default_world, six_rate_run, tmp_path: Path
) -> None:
    """R65 (`NFR8.2`, `SD4`): the guard's exit report, after both commands.

    After the model-free run and the six-rate run, `boto3` and the transport were
    never imported; after the six-rate run, neither were the gate nor the verifier.
    Control: a scratch child that imports the transport reports it present.
    """
    after_model_free = default_world.report.modules
    assert after_model_free["boto3"] is False
    assert after_model_free["meaninggate.harnesses.transport"] is False
    after_six = six_rate_run[2].modules
    assert after_six == {name: False for name in after_six}
    assert set(after_six) >= {
        "boto3",
        "meaninggate.harnesses.transport",
        "meaninggate.ontology.gate",
        "meaninggate.verification.verifier",
    }
    environment = guarded_environment(tmp_path)
    run_child(
        python_argv("-c", "import meaninggate.harnesses.transport"),
        cwd=tmp_path,
        environment=environment,
    )
    assert read_report(environment).modules["meaninggate.harnesses.transport"] is True


def test_the_default_worlds_files_hold_no_float_and_are_all_named(
    default_world,
) -> None:
    """R67 and R68, the default-world half (`NFR1.3`, `NFR4.2`, `D6`).

    Every file under the output root after the fixture's run parses with a float
    hook that raises, and every one is named on stdout. The planted controls are
    `test_persisted_files.py`'s, which run the same two functions.
    """
    from tests.runner.test_persisted_files import files_not_named, json_float_files

    root = default_world.directory / "meaninggate-output"
    assert root.is_dir()
    assert json_float_files(root) == []
    assert files_not_named(root, default_world.stdout) == []
    assert json.loads("{}") == {}
