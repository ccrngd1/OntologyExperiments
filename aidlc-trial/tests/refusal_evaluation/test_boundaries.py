"""Checks E27-E32: the default path and the import boundary (`SD6`).

Every check that is about what happens AT IMPORT runs in a fresh interpreter,
because the one running the tests has already imported everything. E31 and E32
each start one child and deselect both by node ID, so neither can recurse.
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from pathlib import Path

from tests.refusal_evaluation._support import (
    NODE_IDS_PATH,
    PLANTED_IMPORT_TIME_CLOCK,
    PLANTED_UNPINNED_IMPORT,
    REPO_ROOT,
    UNIT_ROOT,
    parse_source,
    parsed_unit_modules,
    unit_test_paths,
)

THIS_FILE = "tests/refusal_evaluation/test_boundaries.py"
E31 = f"{THIS_FILE}::test_unit_checks_are_in_the_default_selection"
E32 = f"{THIS_FILE}::test_unit_tests_pass_in_reverse_order"
LIVE_NODE = (
    "tests/refusal_evaluation/test_live.py::test_live_scoring_run_is_well_formed"
)

UNIT_MODULES = (
    "meaninggate.refusal_evaluation",
    "meaninggate.refusal_evaluation.evaluation_set",
    "meaninggate.refusal_evaluation.questions",
    "meaninggate.refusal_evaluation.results",
    "meaninggate.refusal_evaluation.scoring",
)


def _child_environment(tmp_path: Path, *extra_paths: Path) -> dict[str, str]:
    """Built from nothing, so no variable of the developer's shell reaches it."""
    return {
        "PATH": "/usr/bin:/bin",
        "HOME": str(tmp_path),
        "PYTHONPATH": ":".join(str(p) for p in (*extra_paths, REPO_ROOT)),
        "PYTHONDONTWRITEBYTECODE": "1",
    }


def _python(tmp_path: Path, program: str, *arguments: str, extra=()):
    return subprocess.run(
        [sys.executable, "-c", program, *arguments],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        env=_child_environment(tmp_path, *extra),
        timeout=300,
        check=False,
    )


# --- E27 -------------------------------------------------------------------------

_LOADED_PROGRAM = """
import importlib, json, sys
for name in sys.argv[1:]:
    importlib.import_module(name)
print(json.dumps(sorted(sys.modules)))
"""


def test_import_never_loads_the_ungoverned_harness_or_adapter(tmp_path) -> None:
    completed = _python(tmp_path, _LOADED_PROGRAM, *UNIT_MODULES)
    assert completed.returncode == 0, completed.stderr
    loaded = set(json.loads(completed.stdout))
    assert "meaninggate.harnesses.ungoverned" not in loaded
    assert "meaninggate.harnesses.transport" not in loaded
    assert not {m for m in loaded if m == "boto3" or m.startswith("boto3.")}
    # Non-vacuity: the governed harness IS loaded, so the walk saw real imports.
    assert "meaninggate.harnesses.governed" in loaded
    assert set(UNIT_MODULES) <= loaded

    # The package surface is lazy: importing it alone loads no submodule, and its
    # literal __all__ equals the export mapping (the U6 drift guard, here).
    package = _python(tmp_path, _LOADED_PROGRAM, "meaninggate.refusal_evaluation")
    assert package.returncode == 0, package.stderr
    assert not {
        m
        for m in json.loads(package.stdout)
        if m.startswith("meaninggate.refusal_evaluation.")
    }
    import meaninggate.refusal_evaluation as surface

    assert sorted(surface.__all__) == sorted(surface._EXPORTS)
    for name in surface.__all__:
        assert getattr(surface, name) is not None, name


# --- E28 -------------------------------------------------------------------------

#: Pre-imports every dependency FIRST, so only the unit's own module-level code runs
#: under the guards; then refuses a model client, a clock read and a store.
_GUARDED_IMPORT_PROGRAM = """
import datetime, importlib, sys, time
import boto3
import meaninggate.foundations.run_record as run_record
import meaninggate.harnesses.governed
import meaninggate.harnesses.question
import meaninggate.ontology.traversal
import meaninggate.semantic_layer.executor

def _refuse(*args, **kwargs):
    raise RuntimeError("IMPORT-TIME-GUARD: nothing may be built or read at import")

class _GuardedDateTime(datetime.datetime):
    now = classmethod(_refuse)
    utcnow = classmethod(_refuse)
    today = classmethod(_refuse)

boto3.client = _refuse
time.time = _refuse
time.time_ns = _refuse
datetime.datetime = _GuardedDateTime
run_record.RunRecordStore.__init__ = _refuse
for name in sys.argv[1:]:
    importlib.import_module(name)
print("clean")
"""


def test_import_constructs_nothing_and_reads_no_clock(tmp_path) -> None:
    completed = _python(tmp_path, _GUARDED_IMPORT_PROGRAM, *UNIT_MODULES)
    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.strip() == "clean"

    # Control: a temporary copy of a unit module with a planted import-time clock
    # read fails the same check, so the guard is armed.
    planted_root = tmp_path / "planted"
    package = planted_root / "planted_refusal_evaluation"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("")
    questions = (UNIT_ROOT / "questions.py").read_text(encoding="utf-8")
    (package / "questions.py").write_text(questions + PLANTED_IMPORT_TIME_CLOCK)
    planted = _python(
        tmp_path,
        _GUARDED_IMPORT_PROGRAM,
        "planted_refusal_evaluation.questions",
        extra=(planted_root,),
    )
    assert planted.returncode != 0
    assert "IMPORT-TIME-GUARD" in planted.stderr


# --- E29 -------------------------------------------------------------------------


def pinned_distributions() -> set[str]:
    names = set()
    for line in (REPO_ROOT / "requirements.txt").read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            names.add(line.split("==", 1)[0].strip().lower().replace("-", "_"))
    return names


def unresolved_imports(tree: ast.AST, allowed: set[str]) -> list[str]:
    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            roots.add(node.module.split(".")[0])
    return sorted(root for root in roots if root.lower() not in allowed)


def test_every_import_is_stdlib_meaninggate_or_pinned() -> None:
    pinned = pinned_distributions()
    assert "pytest" in pinned and "pyyaml" not in pinned, "non-vacuity of the lock"
    allowed = set(sys.stdlib_module_names) | {"meaninggate", "__future__"} | pinned
    seen = 0
    for path, tree in parsed_unit_modules():
        assert unresolved_imports(tree, allowed) == [], path.name
        seen += sum(isinstance(n, ast.Import | ast.ImportFrom) for n in ast.walk(tree))
    assert seen >= 10, "non-vacuity: the scan visited real imports"
    assert unresolved_imports(parse_source(PLANTED_UNPINNED_IMPORT), allowed) == [
        "yaml"
    ]


# --- E30 -------------------------------------------------------------------------


def _collect(tmp_path: Path, *arguments: str) -> list[str]:
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "--collect-only",
            "-q",
            "-p",
            "no:cacheprovider",
            *arguments,
        ],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        env=_child_environment(tmp_path),
        timeout=600,
        check=False,
    )
    assert completed.returncode in (0, 5), completed.stdout[-3000:]
    return [line for line in completed.stdout.splitlines() if "::" in line]


def test_live_check_is_opt_in_only(tmp_path) -> None:
    live_file = "tests/refusal_evaluation/test_live.py"
    default = _collect(tmp_path, live_file)
    opted_in = _collect(tmp_path, live_file, "-m", "live_model")
    assert LIVE_NODE not in default, "the project's addopts deselect it"
    assert opted_in == [LIVE_NODE]
    assert default != opted_in, "the marker expression applied"


# --- E31 -------------------------------------------------------------------------

_PARAMETERS = re.compile(r"\[.*\]$")


def committed_node_ids() -> dict[str, str]:
    """Check number -> node ID, from the committed list, by exact name."""
    mapping: dict[str, str] = {}
    for line in NODE_IDS_PATH.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            check, node = line.split(maxsplit=1)
            assert check not in mapping, f"{check} listed twice"
            mapping[check] = node.strip()
    return mapping


def test_unit_checks_are_in_the_default_selection(tmp_path) -> None:
    mapping = committed_node_ids()
    # R88 is unit runner's SD1 step 7: a test added to this unit's scoring file.
    expected_checks = {f"E{n}" for n in (*range(1, 35), 41)} | {"R88"}
    assert set(mapping) == expected_checks, "E1-E34, E41 and R88, each exactly once"
    assert len(set(mapping.values())) == len(mapping), "one function per check"
    collected = _collect(tmp_path)  # the whole default selection
    ours = {
        _PARAMETERS.sub("", node)
        for node in collected
        if node.startswith("tests/refusal_evaluation/")
    }
    assert ours == set(mapping.values())
    assert LIVE_NODE not in collected
    assert any(n.startswith("tests/harnesses/") for n in collected), "non-vacuity"


# --- E32 -------------------------------------------------------------------------


def test_unit_tests_pass_in_reverse_order(tmp_path) -> None:
    files = [str(p.relative_to(REPO_ROOT)) for p in reversed(unit_test_paths())]
    assert len(files) >= 6
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-p",
            "no:cacheprovider",
            "-q",
            "--deselect",
            E31,
            "--deselect",
            E32,
            *files,
        ],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        env=_child_environment(tmp_path),
        timeout=900,
        check=False,
    )
    assert completed.returncode == 0, completed.stdout[-4000:]
    assert re.search(r"\d+ passed", completed.stdout)
    assert "deselected" in completed.stdout, "E31 and E32 did not run inside it"
