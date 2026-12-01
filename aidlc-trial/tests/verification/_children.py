"""The one child-interpreter helper for this unit's suite (`D8`, `SD13`). Not collected.

Every Python child this unit starts - except the reference pin's own `-I -B` run
(`D4`) - goes through here, so three properties hold in one place:

- **The environment is inherited.** A child gets `os.environ`, with the repository
  root prepended to `PYTHONPATH`. When check 61 runs this suite with its socket guard
  installed through `PYTHONPATH`, the guard therefore stays armed in this unit's
  grandchildren (`NFR8.1`). A child environment built from nothing would disarm it
  silently. The cost, stated in `D8`: a developer's ambient variables reach the
  child; `V23` and `V24` assert that no client is ever constructed, so they are
  never read.
- **No bytecode.** Every child runs with `-B` (`NFR13.7`).
- **No cache.** A pytest child also gets `-p no:cacheprovider` and a `--basetemp`
  under the caller's `tmp_path`, so it writes nothing into the working tree.
"""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_TIMEOUT_SECONDS = 120


def child_environment(
    extra_pythonpath: Sequence[Path] = (),
    overrides: dict[str, str] | None = None,
) -> dict[str, str]:
    """`os.environ`, with `extra_pythonpath` and the root prepended to `PYTHONPATH`."""
    environment = dict(os.environ)
    entries = [str(path) for path in extra_pythonpath] + [str(REPO_ROOT)]
    existing = environment.get("PYTHONPATH")
    if existing:
        entries.append(existing)
    environment["PYTHONPATH"] = os.pathsep.join(entries)
    if overrides:
        environment.update(overrides)
    return environment


def python_argv(*arguments: str) -> list[str]:
    """A Python child's argument list: the project interpreter, always with `-B`."""
    return [sys.executable, "-B", *arguments]


def pytest_argv(basetemp: Path, *arguments: str) -> list[str]:
    """A pytest child's argument list: `-B`, no cache provider, `--basetemp`."""
    return [
        sys.executable,
        "-B",
        "-m",
        "pytest",
        "-p",
        "no:cacheprovider",
        "--basetemp",
        str(basetemp),
        *arguments,
    ]


def run_child(
    argv: list[str],
    *,
    cwd: Path = REPO_ROOT,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    extra_pythonpath: Sequence[Path] = (),
    overrides: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run one child built by `python_argv` or `pytest_argv`, capturing text."""
    _refuse_unless_built_here(argv)
    return subprocess.run(
        argv,
        cwd=cwd,
        env=child_environment(extra_pythonpath, overrides),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def start_child(
    argv: list[str],
    *,
    cwd: Path = REPO_ROOT,
    extra_pythonpath: Sequence[Path] = (),
    overrides: dict[str, str] | None = None,
) -> subprocess.Popen[str]:
    """Start one child without waiting, so several can run concurrently (`V41`)."""
    _refuse_unless_built_here(argv)
    return subprocess.Popen(
        argv,
        cwd=cwd,
        env=child_environment(extra_pythonpath, overrides),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def _refuse_unless_built_here(argv: list[str]) -> None:
    """Every child is the project interpreter with `-B`; pytest children cache-free."""
    if argv[:2] != [sys.executable, "-B"]:
        raise ValueError(f"child not built by this helper: {argv[:3]}")
    if argv[2:4] == ["-m", "pytest"] and (
        "no:cacheprovider" not in argv or "--basetemp" not in argv
    ):
        raise ValueError("a pytest child needs -p no:cacheprovider and --basetemp")
