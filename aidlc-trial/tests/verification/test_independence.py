"""Checks V76-V82: test-run independence (`SD13`).

These are the checks that keep this unit's own children honest: they inherit the
guard check 61 installs, they leave no cache behind, and the suite does not depend
on the order it runs in.
"""

from __future__ import annotations

import ast
import re
import subprocess
from pathlib import Path

import pytest

from tests.verification._children import (
    REPO_ROOT,
    child_environment,
    pytest_argv,
    python_argv,
    run_child,
)
from tests.verification._static_scan import dotted_name, iter_modules, runtime_tree

# A stand-in for check 61's guard: it replaces `socket.socket` at interpreter start.
PLANTED_SOCKET_GUARD = """
import socket


class PlantedSocketGuard(socket.socket):
    def __init__(self, *args, **kwargs):
        raise OSError("planted socket guard")


socket.socket = PlantedSocketGuard
"""

# The child starts a grandchild the same way this unit's tests do, and prints the
# class name the grandchild sees behind `socket.socket`.
GRANDCHILD_PROBE = """
import subprocess
import sys

grandchild = subprocess.run(
    [sys.executable, "-B", "-c", "import socket; print(socket.socket.__name__)"],
    capture_output=True, text=True, check=True,
)
print(grandchild.stdout.strip())
"""


def _planted_guard(tmp_path: Path) -> Path:
    guard = tmp_path / "planted-guard"
    guard.mkdir()
    (guard / "sitecustomize.py").write_text(PLANTED_SOCKET_GUARD, encoding="ascii")
    return guard


def test_child_helper_keeps_the_socket_guard_armed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """V76 (`NFR8.1`): the guard armed in a child stays armed in its grandchild.

    Control: a variant of the helper that builds its environment from nothing
    reports the real class, so the guard would be silently disarmed.
    """
    guard = _planted_guard(tmp_path)
    monkeypatch.setenv("PYTHONPATH", str(guard))

    inherited = run_child(python_argv("-c", GRANDCHILD_PROBE), cwd=tmp_path)
    assert inherited.returncode == 0, inherited.stderr
    assert inherited.stdout.strip() == "PlantedSocketGuard"
    assert str(guard) in child_environment()["PYTHONPATH"]

    # The control variant: a helper that builds the child's environment from
    # nothing, as check 61 does for its own child, loses the guard the parent had.
    from_nothing = subprocess.run(
        python_argv("-c", GRANDCHILD_PROBE),
        cwd=tmp_path,
        env={"PATH": "/usr/bin:/bin", "PYTHONPATH": str(REPO_ROOT)},
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert from_nothing.returncode == 0, from_nothing.stderr
    assert from_nothing.stdout.strip() == "socket"


CONFTEST = REPO_ROOT / "tests" / "conftest.py"
ORDER_COMMAND = REPO_ROOT / "tests" / "order_independence.py"

PLANTED_STATE_MODULE = """
import random

IMPORT_TIME_STATE = random.getstate()


def test_global_random_state_is_untouched():
    assert random.getstate() == IMPORT_TIME_STATE
"""


def _scratch_tree(tmp_path: Path, conftest_bytes: bytes) -> Path:
    root = tmp_path / "scratch-tree"
    root.mkdir()
    (root / "conftest.py").write_bytes(conftest_bytes)
    for module in ("alpha", "beta", "gamma"):
        tests = "".join(f"def test_{module}_{n}():\n    pass\n\n\n" for n in range(3))
        (root / f"test_{module}.py").write_text(tests, encoding="ascii")
    return root


def _collected(root: Path, tmp_path: Path, *options: str) -> list[str]:
    completed = run_child(
        pytest_argv(tmp_path / "basetemp", "--collect-only", "-q", *options),
        cwd=root,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    return [line for line in completed.stdout.splitlines() if "::" in line]


def test_shuffle_hook_reorders_reproducibly_without_reseeding(tmp_path: Path) -> None:
    """V78 (`NFR13.2`, `BR9.5`): the hook reorders, reproducibly, and never reseeds.

    A BYTE COPY of the real `tests/conftest.py` over three planted modules. Control:
    a planted test asserting the global random state is untouched passes under the
    real hook and fails under a copy that reseeds the global generator per item.
    """
    real = CONFTEST.read_bytes()
    root = _scratch_tree(tmp_path, real)
    file_order = _collected(root, tmp_path)
    first = _collected(root, tmp_path, "--shuffle-seed", "1729")
    again = _collected(root, tmp_path, "--shuffle-seed", "1729")
    other = _collected(root, tmp_path, "--shuffle-seed", "90210")
    assert first == again
    assert first != file_order and other != first
    assert sorted(first) == sorted(file_order) == sorted(other)
    modules = [node.split("::")[0] for node in first]
    assert modules == sorted(modules, key=modules.index), "modules stay contiguous"
    assert len(file_order) == 9

    (root / "test_state.py").write_text(PLANTED_STATE_MODULE, encoding="ascii")
    passing = run_child(
        pytest_argv(tmp_path / "basetemp", "-q", "--shuffle-seed", "1729"), cwd=root
    )
    assert passing.returncode == 0, passing.stdout
    reseeding = real + (b"\n\ndef pytest_runtest_setup(item):\n    random.seed(0)\n")
    (root / "conftest.py").write_bytes(reseeding)
    failing = run_child(
        pytest_argv(tmp_path / "basetemp", "-q", "--shuffle-seed", "1729"), cwd=root
    )
    assert failing.returncode != 0
    assert "test_global_random_state_is_untouched" in failing.stdout


ORDER_DEPENDENT_MODULE = """
SEEN = []


def test_a_first():
    SEEN.append("a")


def test_b_needs_a():
    assert SEEN == ["a"]
"""


def test_order_command_is_uncollected_and_names_its_failing_seed(
    tmp_path: Path,
) -> None:
    """V80 (`NFR13.3`, `BR9.5`): outside the default selection; names its seed.

    Control: the same scratch tree without the order-dependent test exits 0.
    """
    from tests.order_independence import SHUFFLE_SEEDS

    collected = run_child(
        pytest_argv(tmp_path / "basetemp", "--collect-only", "-q"), timeout=300
    )
    assert collected.returncode == 0, collected.stderr
    assert "order_independence" not in collected.stdout
    assert "tests/verification/test_reference_pin.py::" in collected.stdout
    assert len(SHUFFLE_SEEDS) == 2 and len(set(SHUFFLE_SEEDS)) == 2

    root = tmp_path / "order-tree"
    root.mkdir()
    (root / "conftest.py").write_bytes(CONFTEST.read_bytes())
    (root / "test_order.py").write_text(ORDER_DEPENDENT_MODULE, encoding="ascii")
    failing = run_child(
        python_argv(str(ORDER_COMMAND), "--root", str(root)), timeout=300
    )
    assert failing.returncode != 0
    printed = [line for line in failing.stdout.splitlines() if "shuffle seed" in line]
    assert printed[: len(SHUFFLE_SEEDS)] == [
        f"shuffle seed: {s}" for s in SHUFFLE_SEEDS
    ]
    assert any(line.startswith("FAILED under shuffle seed: ") for line in printed)

    (root / "test_order.py").write_text(
        "def test_alone():\n    pass\n", encoding="ascii"
    )
    passing = run_child(
        python_argv(str(ORDER_COMMAND), "--root", str(root)), timeout=300
    )
    assert passing.returncode == 0, passing.stdout


# --- V77: every child is cache-free ---------------------------------------------------

CHILD_STARTERS = frozenset({"run_child", "start_child"})
ARGV_BUILDERS = frozenset({"python_argv", "pytest_argv", "register_child_argv"})
NAME_ARGV_ALLOWED = frozenset(
    {"tests/verification/_children.py", "tests/verification/_git.py"}
)


def _constants(node: ast.AST) -> list[str]:
    return [
        inner.value
        for inner in ast.walk(node)
        if isinstance(inner, ast.Constant) and isinstance(inner.value, str)
    ]


def uncached_children(source: str, relative_path: str) -> list[str]:
    """Child argument lists that could leave a cache, or that name `ruff`."""
    found: list[str] = []
    for node in runtime_tree(source).nodes:
        if not isinstance(node, ast.Call):
            continue
        callee = dotted_name(node.func)
        if not (callee.startswith("subprocess.") or callee in CHILD_STARTERS):
            continue
        argv = node.args[0] if node.args else None
        if argv is None:
            continue
        if isinstance(argv, ast.Call) and dotted_name(argv.func) in ARGV_BUILDERS:
            continue
        if isinstance(argv, ast.List):
            constants = _constants(argv)
            first = dotted_name(argv.elts[0]) if argv.elts else ""
            if first == "sys.executable" and "-B" not in constants:
                found.append(f"{relative_path}:{node.lineno}: Python child without -B")
            if "pytest" in constants and not {
                "no:cacheprovider",
                "--basetemp",
            } <= set(constants):
                found.append(
                    f"{relative_path}:{node.lineno}: pytest child with a cache"
                )
            if any("ruff" in constant for constant in constants):
                found.append(f"{relative_path}:{node.lineno}: a ruff child")
            continue
        if relative_path not in NAME_ARGV_ALLOWED:
            found.append(f"{relative_path}:{node.lineno}: argv not built by the helper")
    return found


def test_every_child_is_cache_free() -> None:
    """V77 (`NFR13.7`, `NFR10.2`): every child is `-B`; pytest children cache-free.

    The reference pin's list is `-I -B`. There is no ruff child. Controls: a planted
    argument list without `-B` is flagged, and so is a pytest child without
    `-p no:cacheprovider`.
    """
    modules = iter_modules(REPO_ROOT, top="tests/verification")
    assert len(modules) >= 20
    for module in modules:
        assert uncached_children(module.source, module.relative_path) == []
    children = next(m for m in modules if m.relative_path.endswith("_children.py"))
    builders = {
        node.name: _constants(node)
        for node in ast.parse(children.source).body
        if isinstance(node, ast.FunctionDef) and node.name in ARGV_BUILDERS
    }
    assert "-B" in builders["python_argv"]
    assert {"-B", "no:cacheprovider", "--basetemp"} <= set(builders["pytest_argv"])

    planted_python = (
        "import subprocess, sys\nsubprocess.run([sys.executable, '-c', 'x'])\n"
    )
    assert uncached_children(planted_python, "tests/verification/planted.py")
    planted_pytest = (
        "import subprocess, sys\n"
        "subprocess.run([sys.executable, '-B', '-m', 'pytest', '-q'])\n"
    )
    assert uncached_children(planted_pytest, "tests/verification/planted.py") == [
        "tests/verification/planted.py:2: pytest child with a cache"
    ]


# --- V79: this unit's tests pass in reverse order -------------------------------------

REGISTER_CHILD_ID = (
    "tests/verification/test_negative_control_register.py::"
    "test_every_registered_control_passes_in_one_child"
)
REVERSE_ORDER_ID = "tests/verification/test_independence.py::" + (
    "test_unit_tests_pass_in_reverse_order"
)


def reverse_order_run(files: list[str], deselect: list[str], tmp: Path, cwd: Path):
    arguments = [part for node in deselect for part in ("--deselect", node)]
    return run_child(
        pytest_argv(tmp / "basetemp", "-q", *reversed(files), *arguments),
        cwd=cwd,
        timeout=600,
    )


ORDER_STATE = "SEEN = []\n"
FIRST_FILE = (
    "import order_state\n\n\ndef test_first():\n    order_state.SEEN.append(1)\n"
)
SECOND_FILE = (
    "import order_state\n\n\ndef test_second():\n    assert order_state.SEEN == [1]\n"
)


def test_unit_tests_pass_in_reverse_order(tmp_path: Path) -> None:
    """V79 (`NFR13.1`): a fresh interpreter runs this unit's files in reverse order.

    A member of `SUITE_SPAWNING_NODE_IDS`; it deselects V74 and itself. Control,
    inline: the same function over a scratch tree whose second file depends on the
    first fails in reverse.
    """
    scratch = tmp_path / "order-dependent"
    scratch.mkdir()
    (scratch / "order_state.py").write_text(ORDER_STATE, encoding="ascii")
    (scratch / "test_a_first.py").write_text(FIRST_FILE, encoding="ascii")
    (scratch / "test_b_second.py").write_text(SECOND_FILE, encoding="ascii")
    forward = run_child(
        pytest_argv(tmp_path / "forward", "-q", "test_a_first.py", "test_b_second.py"),
        cwd=scratch,
        extra_pythonpath=(scratch,),
    )
    assert forward.returncode == 0, forward.stdout
    backward = reverse_order_run(
        ["test_a_first.py", "test_b_second.py"], [], tmp_path / "backward", scratch
    )
    assert backward.returncode != 0

    files = sorted(
        path.relative_to(REPO_ROOT).as_posix()
        for path in (REPO_ROOT / "tests" / "verification").glob("test_*.py")
    )
    completed = reverse_order_run(
        files, [REGISTER_CHILD_ID, REVERSE_ORDER_ID], tmp_path, REPO_ROOT
    )
    assert completed.returncode == 0, (
        completed.stdout[-4000:] + completed.stderr[-2000:]
    )
    summary = completed.stdout.strip().splitlines()[-1]
    # Three: V74 and V79 by node ID, and VL1 by the default `-m 'not live_model'`.
    assert "3 deselected" in summary and "failed" not in summary
    print(f"reverse-order child: {summary}")


# --- V81: no fixture string is PHI-shaped --------------------------------------------

PHI_SHAPES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("national provider identifier", re.compile(r"(?<!\d)\d{10}(?!\d)")),
    ("social security number", re.compile(r"(?<!\d)\d{3}-\d{2}-\d{4}(?!\d)")),
    ("member identifier", re.compile(r"(?<![A-Za-z0-9])[A-Z]{1,3}\d{8,}(?!\d)")),
)


def phi_shaped_strings(source: str) -> list[str]:
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            found += [label for label, shape in PHI_SHAPES if shape.search(node.value)]
    return found


def test_no_fixture_string_is_phi_shaped() -> None:
    """V81 (`NFR12.1`): no string literal in this suite looks like real PHI.

    Control: each planted shape is flagged. The planted values are assembled at run
    time, so no source file here carries one.
    """
    for module in iter_modules(REPO_ROOT, top="tests/verification"):
        assert phi_shaped_strings(module.source) == [], module.relative_path
    digits = "0" * 10
    for label, text in (
        ("national provider identifier", digits),
        ("social security number", "-".join(("000", "00", "0000"))),
        ("member identifier", "ZZ" + "0" * 8),
    ):
        assert phi_shaped_strings(repr(f"planted {text}")) == [label], label


# --- V82: the default selection holds exactly this unit's checks ---------------------

NODE_IDS_FILE = REPO_ROOT / "tests" / "verification" / "test_node_ids.txt"
LIVE_CHECK = "VL1"


def _committed_node_ids() -> dict[str, str]:
    committed = {}
    for line in NODE_IDS_FILE.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            check, node = line.split(maxsplit=1)
            committed[check] = node
    return committed


def _collected_functions(tmp_path: Path, *options: str) -> set[str]:
    completed = run_child(
        pytest_argv(
            tmp_path / "basetemp",
            "--collect-only",
            "-q",
            *options,
            "tests/verification",
        ),
        timeout=300,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    return {
        line.split("[", 1)[0] for line in completed.stdout.splitlines() if "::" in line
    }


def test_default_selection_holds_exactly_this_units_checks(tmp_path: Path) -> None:
    """V82 (`NFR8.2`, `NFR2.5`, `NFR10.1`): exact names, and `VL1` only when asked.

    Control: the two collections differ, which proves the marker expression applied.
    """
    committed = _committed_node_ids()
    assert [f"V{n}" for n in range(1, 84)] == [
        c for c in committed if c.startswith("V") and c != LIVE_CHECK
    ][:83]
    default = _collected_functions(tmp_path)
    expected = {node for check, node in committed.items() if check != LIVE_CHECK}
    assert default == expected
    live = _collected_functions(tmp_path, "-m", "live_model")
    assert live == {committed[LIVE_CHECK]}
    assert live != default
