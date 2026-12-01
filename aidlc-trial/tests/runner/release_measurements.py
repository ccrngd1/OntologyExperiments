"""Release measurements, run by hand at code generation (`CG7`, `CG8`, `D9`, `D8`).

NOT COLLECTED: its name does not match `test_*.py`, and it defines no test. No timing
assertion enters the suite, because a timing test fails on a slower machine that is
working correctly. It is run with the interpreter under test, for example a clean
clone's own venv:

    PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B \\
        tests/runner/release_measurements.py \\
        six-rate --scratch /tmp/u9cg/timing

Each child is timed by an EXTERNAL clock, `time.monotonic()`, read immediately
before the child starts and immediately after it exits. Every child goes through
`_guard.py`: `-B`, a scratch working directory, never the repository root, and a
guarded environment for the commands a stranger runs first. The two test commands
run under the caller's own environment, because the suite's own children build
theirs, and U2's and U6's tests construct real clients over stub transports.

Modes print one JSON object each:

- `six-rate`: `CG7`, three consecutive six-rate runs, each figure and the maximum;
- `model-free-parts`: `CG8`, one model-free run with every stdout line timestamped
  as it arrives, so each stage's duration is the gap between two flushed start lines;
- `default-suite`: `CG8` and `CG6` step 5, the default test command, with
  `--durations=0`;
- `order-independence`: `CG4` and `CG8`, `tests/order_independence.py`;
- `clean-clone`: `D9` steps 3 and 4 in the calling venv.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

if __package__ in (None, ""):  # run as a script: make `tests` importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tests.runner._guard import (  # noqa: E402 - after the path setup above
    REPO_ROOT,
    guarded_environment,
    pytest_argv,
    python_argv,
    read_report,
    run_child,
    start_child,
)

RUNS = 3


def _plain_environment() -> dict[str, str]:
    environment = dict(os.environ)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment["PYTHONPATH"] = str(REPO_ROOT)
    return environment


def six_rate(scratch: Path) -> dict[str, object]:
    """`CG7` steps 2-4: three CONSECUTIVE runs, timed outside the process."""
    figures = []
    for number in range(1, RUNS + 1):
        work = scratch / f"six-rate-{number}"
        work.mkdir(parents=True)
        environment = guarded_environment(scratch / f"guard-{number}")
        started = time.monotonic()
        completed = run_child(
            python_argv("-m", "meaninggate.six_definitions"),
            cwd=work,
            environment=environment,
            timeout=600,
        )
        elapsed = time.monotonic() - started
        figures.append(
            {
                "seconds": round(elapsed, 2),
                "exit": completed.returncode,
                "stderr_empty": completed.stderr == b"",
                "guard_report_empty": read_report(environment).is_empty,
            }
        )
    maximum = max(f["seconds"] for f in figures)  # type: ignore[type-var]
    return {
        "interpreter": sys.version.split()[0],
        "runs": figures,
        "maximum_seconds": maximum,
        "within_60_seconds": maximum <= 60.0,
    }


def model_free_parts(scratch: Path) -> dict[str, object]:
    """`CG8`: every stdout line timestamped on arrival; stage starts give durations."""
    work = scratch / "model-free"
    work.mkdir(parents=True)
    environment = guarded_environment(scratch / "guard-model-free")
    started = time.monotonic()
    child = start_child(
        python_argv("-m", "meaninggate", "--model-free"),
        cwd=work,
        environment=environment,
    )
    assert child.stdout is not None
    first_seen: dict[int, float] = {}
    text = ""
    while True:
        chunk = os.read(child.stdout.fileno(), 65536)
        if not chunk:
            break
        now = time.monotonic() - started
        text += chunk.decode("ascii", "replace")
        # A stage's start line is flushed BEFORE its work: its first arrival is
        # when the stage began.
        for stage in range(1, 7):
            if stage not in first_seen and f"[{stage}/6] " in text:
                first_seen[stage] = now
    child.wait(timeout=60)
    total = time.monotonic() - started
    stages = sorted(first_seen)
    parts = {
        f"[{stage}/6]": round(
            (first_seen[stages[n + 1]] if n + 1 < len(stages) else total)
            - first_seen[stage],
            2,
        )
        for n, stage in enumerate(stages)
    }
    return {
        "interpreter": sys.version.split()[0],
        "exit": child.returncode,
        "total_seconds": round(total, 2),
        "stage_start_seconds": {f"[{k}/6]": round(v, 2) for k, v in first_seen.items()},
        "stage_seconds": parts,
        "guard_report_empty": read_report(environment).is_empty,
    }


def default_suite(scratch: Path) -> dict[str, object]:
    """`CG6` step 5 and `CG8`: the default test command, from a scratch directory."""
    scratch.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    completed = run_child(
        pytest_argv(
            scratch / "basetemp",
            "-c",
            str(REPO_ROOT / "pyproject.toml"),
            "--rootdir",
            str(REPO_ROOT),
            "--durations=0",
            str(REPO_ROOT / "tests"),
        ),
        cwd=scratch,
        environment=_plain_environment(),
        timeout=7200,
    )
    elapsed = time.monotonic() - started
    tail = completed.stdout.decode("ascii", "replace").splitlines()[-400:]
    return {
        "interpreter": sys.version.split()[0],
        "exit": completed.returncode,
        "wall_seconds": round(elapsed, 2),
        "summary": [line for line in tail if " passed" in line or " failed" in line][
            -1:
        ],
        "slowest": [line for line in tail if "s call " in line][:25],
    }


def order_independence(scratch: Path) -> dict[str, object]:
    """`CG4` and `CG8`: both recorded seeds of the order-independence command."""
    scratch.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    completed = run_child(
        python_argv(str(REPO_ROOT / "tests" / "order_independence.py")),
        cwd=scratch,
        environment=_plain_environment(),
        timeout=14400,
    )
    return {
        "interpreter": sys.version.split()[0],
        "exit": completed.returncode,
        "wall_seconds": round(time.monotonic() - started, 2),
        "output": completed.stdout.decode("ascii", "replace").splitlines()[-30:],
    }


def clean_clone(scratch: Path) -> dict[str, object]:
    """`D9` steps 3 and 4, in the calling venv: the first two commands, the pins."""
    results: dict[str, object] = {"interpreter": sys.version.split()[0]}
    for name, argv in (
        ("model_free", python_argv("-m", "meaninggate", "--model-free")),
        ("six_definitions", python_argv("-m", "meaninggate.six_definitions")),
    ):
        work = scratch / name
        work.mkdir(parents=True)
        environment = guarded_environment(scratch / f"guard-{name}")
        started = time.monotonic()
        completed = run_child(argv, cwd=work, environment=environment, timeout=1200)
        stdout = completed.stdout.decode("ascii", "replace")
        results[name] = {
            "exit": completed.returncode,
            "seconds": round(time.monotonic() - started, 2),
            "headings": [
                text_line[4:].split(" -")[0]
                for text_line in stdout.splitlines()
                if text_line.startswith("--- ")
            ],
            "stderr_empty": completed.stderr == b"",
            "guard_report_empty": read_report(environment).is_empty,
        }
    packaging = run_child(
        pytest_argv(
            scratch / "basetemp",
            "-c",
            str(REPO_ROOT / "pyproject.toml"),
            "--rootdir",
            str(REPO_ROOT),
            str(REPO_ROOT / "tests" / "test_packaging.py")
            + "::test_installed_distributions_equal_the_pins",
        ),
        cwd=scratch,
        environment=_plain_environment(),
    )
    results["installed_set_check_exit"] = packaging.returncode
    return results


MODES = {
    "six-rate": six_rate,
    "model-free-parts": model_free_parts,
    "default-suite": default_suite,
    "order-independence": order_independence,
    "clean-clone": clean_clone,
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("mode", choices=sorted(MODES))
    parser.add_argument("--scratch", type=Path, required=True)
    arguments = parser.parse_args()
    scratch = arguments.scratch.resolve()
    if scratch == REPO_ROOT or REPO_ROOT in scratch.parents:
        parser.error("the scratch directory must lie outside the repository")
    scratch.mkdir(parents=True, exist_ok=True)
    print(json.dumps(MODES[arguments.mode](scratch), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
