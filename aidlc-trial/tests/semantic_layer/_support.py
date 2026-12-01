"""Shared helpers for U5's tests.

WHY THE STRUCTURAL CHECKS ARE AST SCANS. "No SQL outside the compiler", "no bare `str`
parameter", "the seams appear in no production file" are properties of the SOURCE, so
they are checked by parsing it. A runtime check would only cover the paths a test
happened to exercise, and the property has to hold on every path.

EVERY IMPORT-CLOSURE WALK CARRIES A NON-VACUITY ASSERTION. A walk that resolves nothing
passes every exclusion trivially, which is how a boundary assertion becomes decoration.
`synthetic-data` hit exactly that and had to retrofit the fix; `ontology` inherited it;
this unit inherits it again rather than rediscovering it.

WORLD SIZE IS A MEASURED CHOICE, NOT A GUESS. Loading the warehouse costs ~2 ms per row:
1.18 s at 300 claims, 7.98 s at 2,000, and 79.02 s at the production 20,000.
Materialising the graph is cheap by comparison - 2.44 s at 20,000 - which is the reverse
of what this unit's design originally assumed. So: a small world everywhere, and the
warehouse loaded ONCE per session.
"""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
UNIT_ROOT = REPO_ROOT / "meaninggate" / "semantic_layer"

#: Measured: 581 rows, 1.18 s to load. Large enough that every definition has a
#: non-empty population, small enough that a per-module fixture is affordable.
SMALL_WORLD_CLAIMS = 300
#: The production world, used ONCE for the exact diff and the reference band.
PRODUCTION_WORLD_CLAIMS = 20000
PRODUCTION_SEED = 3


def unit_module_paths() -> tuple[Path, ...]:
    return tuple(sorted(UNIT_ROOT.glob("*.py")))


def parse(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def module_name_for(path: Path) -> str:
    relative = path.relative_to(REPO_ROOT).with_suffix("")
    parts = list(relative.parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def path_for_module(name: str) -> Path | None:
    if not name.startswith("meaninggate"):
        return None
    candidate = REPO_ROOT / Path(*name.split("."))
    if candidate.with_suffix(".py").exists():
        return candidate.with_suffix(".py")
    if (candidate / "__init__.py").exists():
        return candidate / "__init__.py"
    return None


def _is_type_checking_guard(node: ast.stmt) -> bool:
    """True for a bare `TYPE_CHECKING` test or any attribute of that name.

    Matching on the attribute NAME resolves both `typing.TYPE_CHECKING` and an aliased
    `t.TYPE_CHECKING`. A type-only import never executes, so counting one would reject a
    correct implementation.
    """
    if not isinstance(node, ast.If):
        return False
    test = node.test
    if isinstance(test, ast.Name) and test.id == "TYPE_CHECKING":
        return True
    return isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING"


def runtime_nodes(tree: ast.Module) -> list[ast.AST]:
    """Every node except those inside an `if TYPE_CHECKING:` body. The `else` IS "
    "walked."""
    collected: list[ast.AST] = []
    stack: list[ast.AST] = [tree]
    while stack:
        node = stack.pop()
        collected.append(node)
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.stmt) and _is_type_checking_guard(child):
                stack.extend(child.orelse)
                continue
            stack.append(child)
    return collected


def imported_module_names(path: Path) -> set[str]:
    """Every `meaninggate.*` module this file imports AT RUNTIME, function-locals "
    "included."""
    names: set[str] = set()
    own = module_name_for(path)
    for node in runtime_nodes(parse(path)):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = own.split(".")
                if path.name != "__init__.py":
                    base = base[:-1]
                prefix = ".".join(base)
                module = f"{prefix}.{node.module}" if node.module else prefix
            else:
                module = node.module or ""
            if module:
                names.add(module)
                for alias in node.names:
                    names.add(f"{module}.{alias.name}")
    return {name for name in names if name.startswith("meaninggate")}


def import_closure(*roots: Path) -> set[str]:
    """Every `meaninggate.*` module transitively reachable. Transitive because one
    level is
    trivially defeated by a helper that imports the forbidden thing."""
    seen: set[str] = set()
    queue = [module_name_for(root) for root in roots]
    while queue:
        name = queue.pop()
        if name in seen:
            continue
        seen.add(name)
        resolved = path_for_module(name)
        if resolved is None:
            continue
        for imported in imported_module_names(resolved):
            target = path_for_module(imported)
            if target is None:
                continue
            target_name = module_name_for(target)
            if target_name not in seen:
                queue.append(target_name)
    return seen


def run_python(code: str) -> str:
    """Run `code` in a FRESH interpreter from the repo root; return stdout.

    A fresh process is the point for the determinism checks: `sys.modules` and any
    process-global state both reset, and comparing an expression against itself inside
    one process is a tautology however important the property.
    """
    completed = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        env={"PYTHONPATH": str(REPO_ROOT), "PATH": "/usr/bin:/bin"},
        timeout=900,
        check=False,
    )
    if completed.returncode != 0:
        raise AssertionError(
            f"subprocess failed ({completed.returncode})\n"
            f"--- stdout ---\n{completed.stdout}\n--- stderr ---\n{completed.stderr}"
        )
    return completed.stdout.strip()


# --- Worlds, warehouses and the independent oracle --------------------------


def build_world(seed: int = 7, claim_count: int = SMALL_WORLD_CLAIMS):
    from meaninggate.synthetic_data.violations import ViolationInjector

    return ViolationInjector().clean_world(seed, claim_count=claim_count)


def load_warehouse(world) -> Any:
    """An in-memory warehouse holding `world`. Expensive - share it, never per test."""
    import duckdb

    from meaninggate.synthetic_data import warehouse

    connection = duckdb.connect(":memory:")
    connection.execute(warehouse.ddl())
    placeholders = ", ".join("?" for _ in range(17))
    connection.executemany(
        f"INSERT INTO {warehouse.TABLE_NAME} VALUES ({placeholders})",
        warehouse.flatten(world),
    )
    return connection


def oracle(world) -> dict[str, tuple[int, int]]:
    """The INDEPENDENT oracle: `synthetic_data.eligibility` over generated RECORDS.

    Independent by construction - it never reads the warehouse or any compiled query.
    That independence is the whole reason an exact diff against it means something. A
    manifest or oracle produced by the path under test would make a zero diff prove that
    code equals itself.
    """
    from meaninggate.synthetic_data import eligibility

    claims = {claim.claim_identifier: claim for claim in world.claims}
    results: dict[str, tuple[int, int]] = {}
    for name in eligibility.DEFINITION_NAMES:
        numerator = denominator = 0
        if eligibility.is_header_grain(name):
            for claim in world.claims:
                membership = eligibility.evaluate(name, claim, None)
                numerator += membership.in_numerator
                denominator += membership.in_denominator
        else:
            for line in world.claim_lines:
                membership = eligibility.evaluate(
                    name, claims[line.claim_identifier], line
                )
                numerator += membership.in_numerator
                denominator += membership.in_denominator
        results[name] = (numerator, denominator)
    return results


# --- Deliberately broken fixtures ------------------------------------------- Each
# exists so a check that detects a defect has something carrying it. Never imported,
# only parsed.

PLANTED_BARE_PREDICATE = "ADJ_TYP_CD NOT IN ('R')"

PLANTED_PYTHON_FILTER = """
def first_pass_lines(lines):
    return [
        line for line in lines
        if line.adjustment_reason_code not in ("18",)
        and line.adjustment_type_code != "R"
    ]
"""

PLANTED_SQL_CONSTRUCTION = """
def build(table):
    return "SELECT COUNT(*) FROM " + table + " WHERE DNL_FLG"
"""

PLANTED_EXECUTE_CALL = """
import duckdb

def run(text):
    connection = duckdb.connect(":memory:")
    return connection.execute(text).fetchone()
"""

PLANTED_STR_PARAMETER = """
def compute_metric(metric: str, *, time_anchor: str) -> None:
    return None
"""

PLANTED_BOTO3_IMPORT = """
import boto3

def client():
    return boto3.client("bedrock-runtime")
"""

PLANTED_CLOCK_READ = """
from datetime import datetime

def mint(identifier):
    return f"{identifier}-{datetime.now().isoformat()}"
"""
