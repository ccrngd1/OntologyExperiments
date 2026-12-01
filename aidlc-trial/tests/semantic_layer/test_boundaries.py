"""Boundaries: cicd checks 54-68, 80.

FOUR SCANS, TWO OF THEM EASILY CONFUSED. An earlier draft of this unit's design
conflated the SQL-construction scan with the cursor-execute scan and contradicted
itself: it claimed the allowlist held `compiler.py` while also claiming `executor.py`
was the only module with the driver. Both cannot be true. They are two different
properties with two different allowlists:

  * SQL CONSTRUCTION lives in `compiler.py` and nowhere else here.
  * CURSOR EXECUTE and the DRIVER IMPORT live in `executor.py` and nowhere else here.

The split is what makes both halves checkable: the compiler provably cannot execute what
it builds, and the executor provably cannot alter what it runs.

`AC9.2.2` names "the semantic compiler" as the permitted location, read at UNIT
granularity - the criterion predates any module decomposition, and `components.md`
requires the executor to be the only governed component that talks to the warehouse.

EVERY CLOSURE WALK CARRIES ITS NON-VACUITY ASSERTION. A walk that resolves nothing
passes every exclusion trivially.
"""

from __future__ import annotations

import ast
import typing

from meaninggate.semantic_layer.compiler import CompilerFaults, MetricQueryCompiler
from meaninggate.semantic_layer.executor import MetricQueryExecutor
from tests.semantic_layer._support import (
    PLANTED_BOTO3_IMPORT,
    PLANTED_EXECUTE_CALL,
    PLANTED_SQL_CONSTRUCTION,
    PLANTED_STR_PARAMETER,
    REPO_ROOT,
    UNIT_ROOT,
    import_closure,
    parse,
    unit_module_paths,
)

#: Model SDKs, credential paths and network stacks. None may be importable here
#: (`NFR8.1`).
FORBIDDEN_PACKAGES = frozenset(
    {"boto3", "botocore", "socket", "urllib", "requests", "http", "httpx", "ftplib"}
)

#: The one module permitted to construct SQL within this unit.
SQL_CONSTRUCTION_ALLOWLIST = frozenset({"compiler.py"})
#: The one module permitted to hold cursor-execute call sites and the driver import.
EXECUTE_ALLOWLIST = frozenset({"executor.py"})

MODULE_COUNT_FLOOR = 8


def _scanned() -> tuple[tuple[str, ast.Module], ...]:
    """Every module in the unit with its tree, plus the non-vacuity floor."""
    scanned = tuple((path.name, parse(path)) for path in unit_module_paths())
    assert len(scanned) >= MODULE_COUNT_FLOOR, (
        f"the module walk resolved only {[name for name, _ in scanned]}; every scan in "
        f"this "
        "file would pass vacuously"
    )
    return scanned


def _imported_roots(tree: ast.Module) -> set[str]:
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    return roots


# --- The type boundary, checks 54-56 ----------------------------------------


def test_no_governed_parameter_resolves_to_a_bare_str() -> None:
    """Check 54, `AC9.2.3`, `AC8.2.1`, `BR4.2`. THE HIGHEST-LEVERAGE CHECK HERE.

    It mechanises the governance claim that is otherwise a code-review assertion: the
    model cannot author SQL because there is no parameter it could put SQL into.
    Resolved with `get_type_hints` rather than read from the source, because a string
    annotation resolves to a type only at runtime.
    """
    offenders: list[str] = []
    governed = [
        MetricQueryExecutor.compute,
        MetricQueryCompiler.compile,
    ]
    for function in governed:
        hints = typing.get_type_hints(function)
        for name, annotation in hints.items():
            if name == "return":
                continue
            if annotation is str:
                offenders.append(f"{function.__qualname__}({name}: str)")
    assert not offenders, (
        f"governed parameters annotated as a bare str: {offenders}. Every parameter "
        f"must be an "
        "enumeration, a NewType identifier, a date, or a composite of those."
    )


def test_a_planted_str_parameter_is_detected() -> None:
    """Check 55. NEGATIVE CONTROL for check 54.

    Without it, check 54 passes against a resolution that finds no annotations at all -
    which is
    exactly what would happen if `get_type_hints` were pointed at the wrong object.
    """
    namespace: dict[str, object] = {}
    exec(compile(PLANTED_STR_PARAMETER, "<planted>", "exec"), namespace)
    planted = namespace["compute_metric"]
    hints = typing.get_type_hints(planted)  # type: ignore[arg-type]
    bare = [name for name, annotation in hints.items() if annotation is str]
    assert bare, "the resolution failed to detect a planted bare-str parameter"


def test_the_governed_surface_exposes_exactly_two_operations() -> None:
    """Check 56, `BR4.1`, `AC8.2.1`. A third, more general operation is where free "
    "text appears."""
    public = [
        name
        for name in dir(MetricQueryExecutor)
        if not name.startswith("_") and callable(getattr(MetricQueryExecutor, name))
    ]
    assert public == ["compute"], (
        f"the executor exposes {public}; the governed surface is compute plus the "
        f"registry's "
        "descriptor listing, and nothing more general"
    )
    from meaninggate.semantic_layer.registry import MetricDefinitionRegistry

    listing = [
        name
        for name in dir(MetricDefinitionRegistry)
        if not name.startswith("_")
        and callable(getattr(MetricDefinitionRegistry, name))
        and name.startswith("list_")
    ]
    assert listing == ["list_descriptors"]


# --- Import boundaries, checks 57-58, 63 ------------------------------------


def test_the_registry_reaches_no_query_construction() -> None:
    """Check 57, `NFR3.4`, `D1`, `BR1.8`.

    The registry has the highest change rate in the package. Query construction inside a
    frequently edited module is where an interpolation eventually appears.
    """
    closure = import_closure(UNIT_ROOT / "registry.py", UNIT_ROOT / "definitions.py")
    forbidden = sorted(
        name
        for name in closure
        if name.endswith((".compiler", ".predicates", ".executor"))
    )
    assert not forbidden, (
        f"the registry or the definitions transitively import {forbidden}; query "
        f"construction "
        "must stay out of the highest-change-rate modules"
    )


def test_the_closure_walk_resolves_a_known_present_import() -> None:
    """Check 58. NEGATIVE CONTROL for checks 57 and 63 — the IMPORT-CLOSURE checks only.

    Checks 59 and 61 are AST allowlist scans, a different mechanism, controlled by their
    own checks 60 and 62. An earlier draft of the design claimed this one check
    controlled all four, which would have left the AST scans unproven while looking
    covered.
    """
    closure = import_closure(UNIT_ROOT / "registry.py")
    assert "meaninggate.semantic_layer.definitions" in closure, (
        f"the walk resolved nothing useful from registry.py: {sorted(closure)}. If "
        f"this fails, "
        "checks 57 and 63 are decoration."
    )
    assert len(closure) > 2


def test_no_module_reaches_the_ungoverned_harness() -> None:
    """Check 63, `AC9.2.1`, `BR4.5`. Transitive, because one level is trivially "
    "defeated."""
    closure = import_closure(*unit_module_paths())
    offenders = sorted(name for name in closure if "harness" in name)
    assert not offenders, f"this unit transitively reaches {offenders}"


# --- SQL construction, checks 59-60 -----------------------------------------


def _docstrings(tree: ast.Module) -> set[int]:
    """The `id()` of every docstring node.

    DOCSTRINGS ARE EXCLUDED FROM THE SQL SCAN, and check 64 is what forced that. A first
    draft of this scan flagged `ontology/gate.py` because its module docstring contains
    the words "SELECT" and "FROM" in ordinary prose - precisely the false positive
    `AC9.2.2` warns a keyword scan produces, and on exactly the module the constraint
    exists to protect. Documentation is not query construction.
    """
    marked: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(
            node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
        ):
            body = getattr(node, "body", [])
            if (
                body
                and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)
            ):
                marked.add(id(body[0].value))
    return marked


def _constructs_sql(tree: ast.Module) -> bool:
    """True when a module builds a string that is a SQL statement.

    Requires a SELECT and a FROM in the SAME string, excludes docstrings, and requires
    the SELECT to be at the start of the string or after an opening parenthesis or
    newline - so a sentence mentioning both words in prose is not a query. `AC9.2.2`
    warns that a bare keyword scan flags SPARQL; a prose-tolerant one flags
    documentation.
    """
    skip = _docstrings(tree)

    def is_statement(text: str) -> bool:
        upper = text.upper()
        if "SELECT " not in upper or "FROM " not in upper:
            return False
        index = upper.index("SELECT ")
        prefix = text[:index].strip()
        return prefix == "" or prefix.endswith(("(", "\n", ",", "="))

    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and id(node) not in skip
            and is_statement(node.value)
        ):
            return True
        if isinstance(node, ast.JoinedStr):
            text = "".join(
                value.value
                for value in node.values
                if isinstance(value, ast.Constant) and isinstance(value.value, str)
            )
            if is_statement(text):
                return True
    return False


def test_sql_construction_exists_only_in_the_compiler() -> None:
    """Check 59, `AC9.2.2`, `BR2.7`."""
    builders = sorted(name for name, tree in _scanned() if _constructs_sql(tree))
    assert set(builders) <= SQL_CONSTRUCTION_ALLOWLIST, (
        f"modules constructing SQL outside the allowlist: "
        f"{sorted(set(builders) - SQL_CONSTRUCTION_ALLOWLIST)}"
    )
    assert builders, (
        "no module was found constructing SQL, so this scan is not reaching the "
        "compiler and "
        "would pass vacuously"
    )


def test_a_planted_sql_construction_is_detected() -> None:
    """Check 60. NEGATIVE CONTROL for check 59."""
    assert _constructs_sql(ast.parse(PLANTED_SQL_CONSTRUCTION)), (
        "the scan failed to detect a planted SQL construction"
    )


# --- Cursor execute and the driver, checks 61-62 ----------------------------


def _execute_sites(tree: ast.Module) -> list[int]:
    return [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in {"execute", "executemany", "executescript"}
    ]


def test_cursor_execute_and_the_driver_exist_only_in_the_executor() -> None:
    """Check 61, `AC9.2.2`, `BR3.1`. A SEPARATE allowlist from check 59.

    The compiler builds text and holds no driver; the executor holds the driver and
    builds no text. Neither can do the other's job, which is the property both scans
    exist to hold.
    """
    offenders: list[str] = []
    driver_holders: list[str] = []
    for name, tree in _scanned():
        sites = _execute_sites(tree)
        if sites and name not in EXECUTE_ALLOWLIST:
            offenders.append(f"{name}:{sites}")
        if "duckdb" in _imported_roots(tree):
            driver_holders.append(name)
    assert not offenders, (
        f"cursor-execute call sites outside the allowlist: {offenders}"
    )
    assert set(driver_holders) <= EXECUTE_ALLOWLIST, (
        f"modules importing the database driver outside the allowlist: {driver_holders}"
    )
    compiler_tree = dict(_scanned())["compiler.py"]
    assert not _execute_sites(compiler_tree), (
        "the compiler holds a cursor-execute call site, so it can execute what it "
        "builds"
    )


def test_a_planted_execute_call_is_detected() -> None:
    """Check 62. NEGATIVE CONTROL for check 61."""
    tree = ast.parse(PLANTED_EXECUTE_CALL)
    assert _execute_sites(tree), "the scan failed to detect a planted execute call"
    assert "duckdb" in _imported_roots(tree)


def test_the_sql_scan_is_never_applied_to_sparql() -> None:
    """Check 64, `AC9.2.2`, `BR2.8`. SELF-PROVING: a hit is the failure.

    Run this unit's SQL-construction scan over the ONTOLOGY unit's SPARQL modules and
    assert zero hits. Scoping the scan to this unit's own files would be vacuous, since
    the ontology modules are where SPARQL lives - and a bare keyword scan would flag
    every one of them, because a SPARQL query contains the literal SELECT too.
    """
    ontology_root = REPO_ROOT / "meaninggate" / "ontology"
    sparql_modules = sorted(ontology_root.glob("*.py"))
    assert sparql_modules, (
        "no ontology modules found, so this check would pass vacuously"
    )
    flagged = [path.name for path in sparql_modules if _constructs_sql(parse(path))]
    assert not flagged, (
        f"the SQL-construction scan flagged the ontology unit's SPARQL modules "
        f"{flagged} - the "
        "very modules the constraint exists to protect"
    )
    traversal = (ontology_root / "traversal.py").read_text(encoding="utf-8")
    assert "SELECT" in traversal, (
        "the ontology traversal carries no SELECT literal, so this check is not "
        "exercising the "
        "case where a keyword scan would produce a false positive"
    )


# --- Model access, checks 65-68 ---------------------------------------------


def test_no_model_sdk_credential_or_network_import() -> None:
    """Check 65, `NFR8.1`, `AC1.1.5`, `BR3.9`.

    The six-rate comparison is the only part of the demo needing no credentials, and it
    runs entirely through this unit.
    """
    offenders: list[str] = []
    for name, tree in _scanned():
        for root in _imported_roots(tree) & FORBIDDEN_PACKAGES:
            offenders.append(f"{name} imports {root}")
    closure = import_closure(*unit_module_paths())
    for module_name in closure:
        if "model_client" in module_name or "bedrock" in module_name:
            offenders.append(f"closure reaches {module_name}")
    assert not offenders, (
        f"model, credential or network access on this unit's path: {offenders}"
    )


def test_a_planted_boto3_import_is_detected() -> None:
    """Check 66. NEGATIVE CONTROL for check 65."""
    roots = _imported_roots(ast.parse(PLANTED_BOTO3_IMPORT))
    assert roots & FORBIDDEN_PACKAGES, (
        "the scan failed to detect a planted boto3 import"
    )


def test_the_metric_path_runs_with_no_credentials(tmp_path) -> None:
    """Check 67, `NFR8.2`, `AC3.2.4`. SELF-PROVING: needing a credential is the failure.

    Run in a fresh interpreter with an environment carrying NO credential variables at
    all, so a
    credential inherited from the developer's shell cannot make this pass.
    """
    import subprocess
    import sys

    code = (
        "from tests.semantic_layer._support import build_world, load_warehouse\n"
        "from meaninggate.ontology.materialise import materialise\n"
        "from meaninggate.semantic_layer.executor import MetricQueryExecutor\n"
        "from meaninggate.semantic_layer import terms\n"
        "w = build_world(7, 120)\n"
        "ex = MetricQueryExecutor(warehouse=load_warehouse(w), graph=materialise(w))\n"
        "r = ex.compute(terms.GOVERNED_METRIC, terms.GOVERNED_METRIC_VERSION)\n"
        "print(r.numerator, r.denominator)\n"
    )
    completed = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        env={
            "PYTHONPATH": str(REPO_ROOT),
            "PATH": "/usr/bin:/bin",
            "HOME": str(tmp_path),
        },
        timeout=600,
        check=False,
    )
    assert completed.returncode == 0, (
        f"the metric path failed with no credentials "
        f"configured:\n{completed.stderr[-800:]}"
    )
    assert completed.stdout.split(), "the metric path produced no result"


def test_the_unit_requires_no_service_or_daemon() -> None:
    """Check 68, `NFR9.1`, `AC7.3.6`. SELF-PROVING.

    The only runtime resource is a warehouse connection the caller supplies and an
    in-memory graph. No module opens a socket, spawns a process, or reads a connection
    string.
    """
    offenders: list[str] = []
    for name, tree in _scanned():
        roots = _imported_roots(tree)
        for forbidden in ("socket", "subprocess", "multiprocessing", "asyncio"):
            if forbidden in roots:
                offenders.append(f"{name} imports {forbidden}")
    assert not offenders, f"service or process machinery in this unit: {offenders}"


# --- The seams, check 80 ----------------------------------------------------


def test_the_test_seams_appear_in_no_non_test_file() -> None:
    """Check 80, `D2`, `NFR5.2`. A PRODUCTION-REACHABLE SEAM COMPILES THE WRONG
    QUERY.

    The six fault flags exist so the mistake controls can prove they fire against
    measured wrong answers. They are test-only constructor arguments. This scan asserts
    that no file under `meaninggate/` other than the one that DECLARES them ever names
    one - so nothing in the shipped package can switch a fault on.
    """
    import dataclasses

    seam_names = {field.name for field in dataclasses.fields(CompilerFaults)}
    assert len(seam_names) == 6, f"expected six seams, found {sorted(seam_names)}"

    offenders: list[str] = []
    for path in sorted((REPO_ROOT / "meaninggate").rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        for seam in seam_names:
            if seam not in text:
                continue
            if path.name == "compiler.py":
                continue  # declares them, and reads them as `self._faults.<name>`
            offenders.append(f"{path.relative_to(REPO_ROOT)} names {seam}")
    assert not offenders, (
        f"test seams referenced in production files: {offenders}. A seam reachable "
        f"from "
        "production code can compile the wrong query."
    )


def test_the_seam_scan_detects_a_planted_reference() -> None:
    """NEGATIVE CONTROL for check 80. Without it the scan passes against a matcher
    that never
    fires, and it currently finds nothing."""
    import dataclasses

    seam_names = {field.name for field in dataclasses.fields(CompilerFaults)}
    planted = "def go():\n    return CompilerFaults(disable_null_safety=True)\n"
    found = [seam for seam in seam_names if seam in planted]
    assert found, "the seam scan failed to detect a planted reference"


def test_the_faults_default_to_correct_behaviour() -> None:
    """Every seam defaults off, so a compiler built with no arguments is correct.

    Without this, a seam could default ON and every other test in this unit would be
    measuring the wrong query while passing.
    """
    import dataclasses

    defaults = CompilerFaults()
    for field in dataclasses.fields(CompilerFaults):
        assert getattr(defaults, field.name) is False, (
            f"seam {field.name} defaults to True; the shipped compiler would build a "
            "known-wrong query"
        )
    assert MetricQueryCompiler()._faults == defaults
