"""The guarded child, built from nothing, and its report (runner `SD6`, `SD11`).

Not collected. EVERY Python child in `tests/runner/` is started through here, so four
properties hold in one place (`R76`):

- the environment is BUILT FROM NOTHING: `PATH=/usr/bin:/bin`, `HOME=<tmp>`, empty
  `AWS_CONFIG_FILE` and `AWS_SHARED_CREDENTIALS_FILE`, `AWS_EC2_METADATA_DISABLED=true`,
  no `AWS_*` credential, `PYTHONDONTWRITEBYTECODE=1`, and `PYTHONPATH=<guard>:<root>`.
  On this host an IAM role resolves credentials through instance metadata, so an
  inherited environment would test the ambient chain, not the code;
- every child runs with `-B`, and a pytest child also with `-p no:cacheprovider` and a
  `--basetemp` under the test's own directory;
- every child's working directory is a directory the test owns, never the repository
  root, so no two tests share an output root;
- the guard RECORDS what it refuses before refusing it: every `connect`, `connect_ex`
  and `create_connection`, every `ModelClient` construction and every `boto3.client`
  call. A child whose client runs over a stub transport opts in to an allowed,
  recorded construction; its connects and `boto3.client` calls stay refused. A
  guard that only raised would be blind here, because botocore swallows a
  refused instance-metadata connect and returns None, which looks exactly like "no
  credentials" (measured). Socket CONSTRUCTION is not recorded: urllib3's IPv6 probe
  constructs one at import and never connects it.

At exit the guard also records whether `boto3`, the transport, the gate and the
verifier were ever imported, which is how `R65` sees a model-free path's imports.
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
REPORT_VARIABLE = "MEANINGGATE_GUARD_REPORT"
WATCHED_MODULES = (
    "boto3",
    "meaninggate.harnesses.transport",
    "meaninggate.ontology.gate",
    "meaninggate.verification.verifier",
)
DEFAULT_TIMEOUT_SECONDS = 300

GUARD_SITECUSTOMIZE = '''
import atexit
import importlib.abc
import importlib.machinery
import json
import os
import socket
import sys

_REPORT = os.environ["MEANINGGATE_GUARD_REPORT"]
_ALLOW_MODEL_CLIENT = "MEANINGGATE_GUARD_ALLOW_MODEL_CLIENT"
_WATCHED = __WATCHED_MODULES__


def _record(line):
    with open(_REPORT, "a", encoding="ascii") as report:
        report.write(line + "\\n")


def _record_then_refuse(self, address):
    _record("connect " + repr(address))
    raise OSError("MEANINGGATE-CONNECT-GUARD")


socket.socket.connect = _record_then_refuse
socket.socket.connect_ex = _record_then_refuse
socket.create_connection = lambda address, *a, **k: _record_then_refuse(None, address)


def _refusing(label):
    def refuse(*args, **kwargs):
        _record(label)
        raise RuntimeError("MEANINGGATE-CONSTRUCTION-GUARD: " + label)

    return refuse


def _recording(label, original):
    def record_then_construct(*args, **kwargs):
        _record(label)
        original(*args, **kwargs)

    return record_then_construct


def _patch(module):
    if module.__name__ == "meaninggate.foundations.model_client":
        if os.environ.get(_ALLOW_MODEL_CLIENT) == "1":
            # Opt-in, for a child whose client runs over a STUB transport: the
            # construction is recorded under its own label and allowed; every connect
            # and every boto3.client call stays refused, so no call can leave.
            module.ModelClient.__init__ = _recording(
                "allowed ModelClient", module.ModelClient.__init__
            )
        else:
            module.ModelClient.__init__ = _refusing("construct ModelClient")
    elif module.__name__ == "boto3":
        module.client = _refusing("call boto3.client")


class _PatchAfterImport(importlib.abc.MetaPathFinder):
    """Patch the two constructors the moment their modules are executed."""

    def find_spec(self, name, path, target=None):
        if name not in ("meaninggate.foundations.model_client", "boto3"):
            return None
        spec = importlib.machinery.PathFinder.find_spec(name, path)
        if spec is None or spec.loader is None:
            return None
        loader = spec.loader
        original = loader.exec_module

        def exec_module(module):
            original(module)
            _patch(module)

        loader.exec_module = exec_module
        return spec


sys.meta_path.insert(0, _PatchAfterImport())


def _modules_at_exit():
    _record("modules " + json.dumps({name: name in sys.modules for name in _WATCHED}))


atexit.register(_modules_at_exit)
'''.replace("__WATCHED_MODULES__", repr(WATCHED_MODULES))


@dataclass(frozen=True, slots=True)
class GuardReport:
    """What the guard recorded in one child."""

    connects: tuple[str, ...]
    constructions: tuple[str, ...]
    modules: dict[str, bool] = field(default_factory=dict)

    @property
    def is_empty(self) -> bool:
        return not self.connects and not self.constructions


def guarded_environment(
    directory: Path,
    *,
    metadata_disabled: bool = True,
    allow_model_client: bool = False,
    **extra: str,
) -> dict[str, str]:
    """`SD6`'s environment, built from nothing, with the recording guard armed.

    `allow_model_client` is for a child whose `ModelClient` runs over a stub
    transport (`R44`): the construction is recorded as "allowed ModelClient" and let
    through, and connects and `boto3.client` stay refused.
    """
    guard = directory / "guard"
    guard.mkdir(parents=True, exist_ok=True)
    (guard / "sitecustomize.py").write_text(GUARD_SITECUSTOMIZE, encoding="ascii")
    empty = directory / "empty-aws-file"
    empty.write_text("", encoding="ascii")
    home = directory / "home"
    home.mkdir(exist_ok=True)
    environment = {
        "PATH": "/usr/bin:/bin",
        "HOME": str(home),
        "AWS_CONFIG_FILE": str(empty),
        "AWS_SHARED_CREDENTIALS_FILE": str(empty),
        "AWS_EC2_METADATA_DISABLED": "true",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONPATH": f"{guard}:{REPO_ROOT}",
        REPORT_VARIABLE: str(directory / "guard-report.txt"),
    }
    if not metadata_disabled:
        del environment["AWS_EC2_METADATA_DISABLED"]
    if allow_model_client:
        environment["MEANINGGATE_GUARD_ALLOW_MODEL_CLIENT"] = "1"
    environment.update(extra)
    return environment


def read_report(environment: dict[str, str]) -> GuardReport:
    path = Path(environment[REPORT_VARIABLE])
    lines = path.read_text(encoding="ascii").splitlines() if path.exists() else []
    modules: dict[str, bool] = {}
    for line in lines:
        if line.startswith("modules "):
            modules = json.loads(line.removeprefix("modules "))
    return GuardReport(
        connects=tuple(line for line in lines if line.startswith("connect ")),
        constructions=tuple(
            line for line in lines if line.startswith(("construct ", "call "))
        ),
        modules=modules,
    )


def python_argv(*arguments: str) -> list[str]:
    """A Python child: the project interpreter, always with `-B`."""
    return [sys.executable, "-B", *arguments]


def pytest_argv(basetemp: Path, *arguments: str) -> list[str]:
    """A pytest child: `-B`, no cache provider, and a `--basetemp` the test owns."""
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


def _refuse_unless_built_here(argv: list[str], cwd: Path) -> None:
    if argv[:2] != [sys.executable, "-B"]:
        raise ValueError(f"a child not built by this module: {argv[:3]}")
    if argv[2:4] == ["-m", "pytest"] and (
        "no:cacheprovider" not in argv or "--basetemp" not in argv
    ):
        raise ValueError("a pytest child needs -p no:cacheprovider and --basetemp")
    if Path(cwd).resolve() == REPO_ROOT:
        raise ValueError("a child never runs in the repository root")


def run_child(
    argv: list[str],
    *,
    cwd: Path,
    environment: dict[str, str],
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> subprocess.CompletedProcess[bytes]:
    """Run one child, capturing stdout and stderr SEPARATELY, as bytes."""
    _refuse_unless_built_here(argv, cwd)
    return subprocess.run(
        argv,
        cwd=cwd,
        env=environment,
        capture_output=True,
        timeout=timeout,
        check=False,
    )


def start_child(
    argv: list[str],
    *,
    cwd: Path,
    environment: dict[str, str],
    stdout: int | None = subprocess.PIPE,
) -> subprocess.Popen[bytes]:
    """Start one child without waiting; stdout and stderr on separate pipes."""
    _refuse_unless_built_here(argv, cwd)
    return subprocess.Popen(
        argv, cwd=cwd, env=environment, stdout=stdout, stderr=subprocess.PIPE
    )


def run_git(repository: Path, *arguments: str) -> subprocess.CompletedProcess[bytes]:
    """`git` in a SCRATCH repository only, with no user or system configuration."""
    if (
        Path(repository).resolve() == REPO_ROOT
        or REPO_ROOT in Path(repository).resolve().parents
    ):
        raise ValueError("git runs only in a scratch repository, never this one")
    return subprocess.run(
        ["git", "--no-optional-locks", *arguments],
        cwd=repository,
        env={
            "PATH": "/usr/bin:/bin",
            "HOME": str(repository),
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_NOSYSTEM": "1",
        },
        capture_output=True,
        check=False,
    )
