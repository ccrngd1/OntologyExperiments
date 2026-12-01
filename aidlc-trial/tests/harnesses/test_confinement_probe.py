"""Checks 2-9: the host boundary - confinement of model-authored SQL (`B2`, `SD2`).

Checks 3-7 carry repair N3. Every connection here is REAL: an empty warehouse file
in a temporary directory, opened through `open_confined_connection` or through the
driver in one deliberately wrong shape per mechanism. A proxy connection is exactly
what the probe exists to detect, so none is used.
"""

from __future__ import annotations

import ast
import re
import subprocess
import sys
from pathlib import Path

import duckdb
import pytest

from meaninggate.harnesses.ungoverned import (
    CONFINEMENT_PROBE_QUERY,
    UnconfinedConnectionRefused,
    UngovernedQueryHarness,
)
from tests.harnesses._support import (
    PLANTED_FSTRING_QUERY_TOOL,
    PLANTED_GOVERNED_SQL_CALL,
    PLANTED_NON_LITERAL_PROBE,
    PLANTED_RUNTIME_DUCKDB_CONNECT,
    REPO_ROOT,
    UNIT_ROOT,
    FakeClock,
    ScriptedTransport,
    confined_connection,
    dotted,
    empty_warehouse_file,
    enclosing_function_map,
    header,
    open_store,
    parse,
    parse_source,
    record_lines,
    runtime_nodes,
    scripted_client,
    text_response,
    unit_module_paths,
)

HARNESS_MODULES = (UNIT_ROOT / "ungoverned.py", UNIT_ROOT / "governed.py")


def _harness(connection, transport: ScriptedTransport, store, iterations: int = 1):
    return UngovernedQueryHarness(
        connection=connection,
        model_client=scripted_client(transport),
        store=store,
        header=header(),
        clock=FakeClock(),
        iteration_count=iterations,
    )


# --- check 2 -----------------------------------------------------------------------


def _collect(*arguments: str) -> list[str]:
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
        env={
            "PATH": "/usr/bin:/bin",
            "PYTHONPATH": str(REPO_ROOT),
            "PYTHONDONTWRITEBYTECODE": "1",
        },
        timeout=300,
        check=False,
    )
    return [line for line in completed.stdout.splitlines() if "::" in line]


PLANTED_MARKED_CONFINEMENT_COPY = """
import pytest


@pytest.mark.live_model
def test_planted_copy_of_a_confinement_guard(tmp_path):
    from meaninggate.synthetic_data.warehouse import ClaimWarehouse

    with pytest.raises(Exception):
        ClaimWarehouse(tmp_path / "absent.duckdb").open_confined_connection()
"""


def test_confinement_guard_is_in_the_default_selection(tmp_path: Path) -> None:
    collected = _collect("tests/synthetic_data/test_confinement.py")
    assert len(collected) >= 13, collected

    planted = tmp_path / "test_planted_confinement.py"
    planted.write_text(PLANTED_MARKED_CONFINEMENT_COPY)
    project = ["-c", str(REPO_ROOT / "pyproject.toml"), "--rootdir", str(REPO_ROOT)]
    # With the PROJECT's addopts applied, the marked copy is excluded...
    assert _collect(*project, str(planted)) == []
    # ...and it is excluded because of the marker, not because it was never found.
    assert len(_collect(*project, "-m", "live_model", str(planted))) == 1


# --- checks 3-6 (N3) ---------------------------------------------------------------


def test_probe_accepts_a_confined_connection(tmp_path: Path) -> None:
    connection = confined_connection(empty_warehouse_file(tmp_path))
    try:
        harness = _harness(connection, ScriptedTransport([]), open_store(tmp_path))
        assert harness.tool_descriptors
    finally:
        connection.close()


def _refused(connection, tmp_path: Path) -> None:
    try:
        with pytest.raises(UnconfinedConnectionRefused):
            _harness(connection, ScriptedTransport([]), open_store(tmp_path))
    finally:
        connection.close()


CONFINED_SETTINGS = ("read_only", False, True)


def _one_setting_off(connection, expected: tuple[object, ...]) -> None:
    """Each control differs from the confined shape in EXACTLY ONE setting.

    Review B1: the earlier controls were all left UNLOCKED as well, so the lock
    setting alone decided checks 4, 5 and 6, and a probe that ignored
    `access_mode` or `enable_external_access` passed all three.
    """
    observed = tuple(connection.execute(CONFINEMENT_PROBE_QUERY).fetchone())
    assert observed == expected
    differing = [i for i in range(3) if observed[i] != CONFINED_SETTINGS[i]]
    assert len(differing) == 1, (observed, differing)


def test_probe_refuses_a_read_only_only_connection(tmp_path: Path) -> None:
    """Read-only and LOCKED, but external access still ON: the HOST is exposed."""
    path = empty_warehouse_file(tmp_path)
    connection = duckdb.connect(str(path), read_only=True)
    connection.execute("SET lock_configuration = true")
    _one_setting_off(connection, ("read_only", True, True))
    connection.execute("SELECT * FROM glob('/*')").fetchall()  # it DOES reach the host
    _refused(connection, tmp_path)


def test_probe_refuses_a_read_write_external_access_off_connection(
    tmp_path: Path,
) -> None:
    """External access off and LOCKED, but read-write: the shape that still writes.

    It refuses `glob`, so a glob-only probe would accept it, and it still accepts
    `CREATE TABLE` after the lock - measured by the review.
    """
    path = empty_warehouse_file(tmp_path)
    connection = duckdb.connect(str(path))
    connection.execute("SET enable_external_access = false")
    connection.execute("SET lock_configuration = true")
    _one_setting_off(connection, ("automatic", False, True))
    with pytest.raises(duckdb.PermissionException):
        connection.execute("SELECT * FROM glob('/etc/*')").fetchall()
    connection.execute("CREATE TABLE still_writable (x INTEGER)")  # it IS writable
    _refused(connection, tmp_path)


def test_probe_refuses_an_unlocked_connection(tmp_path: Path) -> None:
    """Read-only and external access off, but the configuration left UNLOCKED."""
    path = empty_warehouse_file(tmp_path)
    connection = duckdb.connect(str(path), read_only=True)
    connection.execute("SET enable_external_access = false")
    _one_setting_off(connection, ("read_only", False, False))
    _refused(connection, tmp_path)


# --- check 7 (N3) ------------------------------------------------------------------


def test_probe_failure_records_nothing_and_calls_no_model(tmp_path: Path) -> None:
    from meaninggate.foundations.run_record import RunRecordStore

    path = empty_warehouse_file(tmp_path)
    bad = duckdb.connect(str(path), read_only=True)
    spy = ScriptedTransport([text_response("p-1", "12.8%")])
    empty_store = RunRecordStore(tmp_path / "refused.jsonl")
    try:
        with pytest.raises(UnconfinedConnectionRefused):
            _harness(bad, spy, empty_store)
    finally:
        bad.close()
    assert spy.calls == 0
    assert record_lines(empty_store) == []

    # Control: the same spies are non-zero with a good connection and one run.
    good = confined_connection(path)
    store = open_store(tmp_path / "good")
    control = ScriptedTransport([text_response("p-2", "12.8%")])
    try:
        _harness(good, control, store).run()
    finally:
        good.close()
    assert control.calls == 1
    assert len(record_lines(store)) == 2  # the header and one iteration


# --- check 8 -----------------------------------------------------------------------

FORBIDDEN_CONNECT_CALLS = frozenset(
    {"connect", "open_confined_connection", "open_governed_connection"}
)


def connection_violations(tree: ast.AST) -> list[str]:
    """Runtime driver imports and connection-opening calls."""
    found: list[str] = []
    for node in runtime_nodes(tree):
        if isinstance(node, ast.Import):
            found += [
                f"import {a.name}"
                for a in node.names
                if a.name.split(".")[0] == "duckdb"
            ]
        elif isinstance(node, ast.ImportFrom) and (node.module or "").startswith(
            "duckdb"
        ):
            found += [f"from {node.module} import"]
        elif isinstance(node, ast.Call):
            name = (
                node.func.attr
                if isinstance(node.func, ast.Attribute)
                else (node.func.id if isinstance(node.func, ast.Name) else None)
            )
            if name in FORBIDDEN_CONNECT_CALLS:
                found += [f"{name}() at line {node.lineno}"]
    return found


def test_no_harness_module_imports_the_driver_or_opens_a_connection() -> None:
    for path in HARNESS_MODULES:
        assert path.exists(), f"{path.name} is missing, so the scan would be vacuous"
        tree = parse(path)
        assert len(runtime_nodes(tree)) > 100
        assert connection_violations(tree) == [], path.name
    planted = connection_violations(parse_source(PLANTED_RUNTIME_DUCKDB_CONNECT))
    assert sorted(planted) == ["connect() at line 5", "import duckdb"]


# --- check 9 -----------------------------------------------------------------------

#: A method issues a query when its first parameter is SQL text or a source.
_QUERY_PARAMETERS = frozenset({"query", "path_or_buffer", "table_name", "view_name"})


def query_issuing_methods() -> frozenset[str]:
    """DERIVED FROM THE DRIVER'S TYPE at test time, never hand-listed."""
    methods = set()
    for name in dir(duckdb.DuckDBPyConnection):
        if name.startswith("_"):
            continue
        doc = getattr(duckdb.DuckDBPyConnection, name).__doc__ or ""
        signature = re.match(r"\w+\((.*?)\)", doc.splitlines()[0] if doc else "")
        if not signature:
            continue
        parameters = [
            p.strip().split(":")[0].strip() for p in signature.group(1).split(",")
        ]
        if len(parameters) > 1 and parameters[1] in _QUERY_PARAMETERS:
            methods.add(name)
    return frozenset(methods)


#: Three sites, not two: build-and-test loop-back 1 step 53 added `AC7.3.7`'s one
#: recorded warehouse-only attempt. It executes a MODULE CONSTANT, so it is held to
#: the probe's rule below - every argument a literal or a constant - and NOT to
#: `run_query`'s verbatim rule, which stays the one site for model-authored SQL.
ALLOWED_QUERY_SITES = frozenset(
    {
        ("ungoverned.py", "run_query"),
        ("ungoverned.py", "_probe_connection"),
        ("ungoverned.py", "run_best_effort_absence_query"),
    }
)


def _module_constants(tree: ast.Module) -> set[str]:
    return {
        target.id
        for node in tree.body
        if isinstance(node, ast.Assign | ast.AnnAssign)
        and isinstance(node.value, ast.Constant)
        for target in (node.targets if isinstance(node, ast.Assign) else [node.target])
        if isinstance(target, ast.Name)
    }


def query_site_violations(
    files: dict[str, ast.Module],
) -> tuple[list[str], set[tuple[str, str]]]:
    methods = query_issuing_methods()
    violations: list[str] = []
    sites: set[tuple[str, str]] = set()
    for filename, tree in files.items():
        owner = enclosing_function_map(tree)
        constants = _module_constants(tree)
        functions = {
            node.name: node
            for node in ast.walk(tree)
            if isinstance(node, ast.FunctionDef)
        }
        for node in ast.walk(tree):
            if not (
                isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            ):
                continue
            if node.func.attr not in methods:
                continue
            site = (filename, owner[node])
            sites.add(site)
            if site not in ALLOWED_QUERY_SITES:
                violations += [
                    f"{filename}:{node.lineno} .{node.func.attr}() outside both sites"
                ]
                continue
            arguments = [*node.args, *(k.value for k in node.keywords)]
            if site[1] == "run_query":
                parameters = {a.arg for a in functions["run_query"].args.args}
                if not (
                    len(arguments) == 1
                    and isinstance(arguments[0], ast.Name)
                    and arguments[0].id in parameters
                ):
                    violations += [
                        f"{filename}:{node.lineno} model SQL not passed verbatim"
                    ]
            else:
                for argument in arguments:
                    if not (
                        isinstance(argument, ast.Constant)
                        or (isinstance(argument, ast.Name) and argument.id in constants)
                    ):
                        violations += [
                            f"{filename}:{node.lineno} probe argument not constant"
                        ]
    return violations, sites


def test_model_sql_runs_at_exactly_one_site_verbatim() -> None:
    methods = query_issuing_methods()
    assert {
        "execute",
        "sql",
        "query",
        "from_query",
        "read_csv",
        "from_csv_auto",
        "from_parquet",
        "table",
        "view",
    } <= methods, methods

    files = {path.name: parse(path) for path in unit_module_paths()}
    assert {"ungoverned.py", "governed.py", "transport.py"} <= set(files)
    violations, sites = query_site_violations(files)
    assert violations == []
    assert sites == ALLOWED_QUERY_SITES, "exactly the query tool and the probe"
    # Each allowlisted site issues exactly one call.
    owner = enclosing_function_map(files["ungoverned.py"])
    calls = [
        owner[node]
        for node in ast.walk(files["ungoverned.py"])
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in methods
    ]
    assert sorted(calls) == [
        "_probe_connection",
        "run_best_effort_absence_query",  # loop-back 1 step 53, `AC7.3.7`
        "run_query",
    ]

    # Negative controls: each planted defect is flagged.
    for planted in (
        PLANTED_GOVERNED_SQL_CALL,
        PLANTED_FSTRING_QUERY_TOOL,
        PLANTED_NON_LITERAL_PROBE,
    ):
        found, _ = query_site_violations(
            {"ungoverned.py": parse_source(planted)}
            if "Ungoverned" in planted
            else {"governed.py": parse_source(planted)}
        )
        assert len(found) == 1, (planted, found)
    assert dotted(ast.parse("a.b.c").body[0].value) == "a.b.c"  # helper sanity
