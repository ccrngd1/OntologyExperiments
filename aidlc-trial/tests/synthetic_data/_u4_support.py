"""Shared helpers for U4's tests: AST walks, import graphs, subprocesses.

Several of this unit's checks are STRUCTURAL - "no module on this path imports
that one", "no SQL is built by string concatenation", "no call to `hash()`
anywhere". Those are properties of the source text, so they are checked by
parsing it rather than by running it. A runtime check would only catch the paths
a test happened to exercise, and the property has to hold on every path.

Several others are CROSS-PROCESS - "byte-identical in a fresh interpreter",
"importing the package mutates no global random state". Those cannot be checked
in-process at all: a fresh process has a fresh random stream, so an in-process
assertion passes against exactly the defect it is meant to catch.
"""

from __future__ import annotations

import ast
import dataclasses
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
UNIT_ROOT = REPO_ROOT / "meaninggate" / "synthetic_data"
PACKAGE_ROOT = REPO_ROOT / "meaninggate"

#: The substrings that betray one of the three facts the warehouse must NOT express:
#: whether an authorization request was submitted, whether a contract requires prior
#: notice, and which parent health system a provider's tax identifier rolls up to.
#:
#: Lifted here from `test_warehouse.py`'s check 29 at build-and-test loop-back 1,
#: step 53, so the warehouse-only root-cause attempt (`AC7.3.7`) is held to the SAME
#: list rather than to a second copy that could drift from it. Deliberately
#: substrings as well as exact names: the danger is a well-meaning `PARENT_HS_ID`
#: rather than a literal `authorization_request`.
WITHHELD_FACT_FRAGMENTS: tuple[str, ...] = (
    "AUTH",
    "NOTIC",
    "NOTIF",
    "COHORT",
    "PARENT",
    "CONTRACT",
    "TERM",
    "HS_",
    "HEALTH",
    "SYSTEM",
    "POLICY",
    "UMP",
)


def unit_module_paths() -> tuple[Path, ...]:
    """Every Python module in this unit, sorted for a stable failure message."""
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
    """Resolve a dotted `meaninggate.*` name to a file, or None if not ours."""
    if not name.startswith("meaninggate"):
        return None
    candidate = REPO_ROOT / Path(*name.split("."))
    if candidate.with_suffix(".py").exists():
        return candidate.with_suffix(".py")
    if (candidate / "__init__.py").exists():
        return candidate / "__init__.py"
    return None


def _is_type_checking_guard(node: ast.stmt) -> bool:
    """True for a bare `TYPE_CHECKING` test or ANY attribute named `TYPE_CHECKING`.

    The attribute branch matches on the ATTRIBUTE NAME and ignores the expression
    it hangs off, so `typing.TYPE_CHECKING`, `t.TYPE_CHECKING` from
    `import typing as t`, and any other alias all resolve. That is deliberate: an
    alias is a common refactor and a matcher keyed to the literal name `typing`
    would silently start counting type-only imports as runtime ones.

    THE TRADE-OFF RUNS THE OTHER WAY, and it is the real limitation here: this
    also matches an unrelated attribute that merely happens to be called
    `TYPE_CHECKING`, such as a project-defined `config.TYPE_CHECKING` that is
    genuinely True at run time. Such a guard's body WOULD execute while this
    helper skipped it, understating the import closure.

    That residual risk is accepted rather than closed, for two reasons: no such
    attribute exists anywhere in this package, and the independence property does
    not rest on this helper alone -
    `test_no_warehouse_module_in_sys_modules_after_manifest_production` inspects
    `sys.modules` in a fresh interpreter after producing a real manifest, which
    catches any import that actually executes no matter how it was guarded.
    """
    if not isinstance(node, ast.If):
        return False
    test = node.test
    if isinstance(test, ast.Name) and test.id == "TYPE_CHECKING":
        return True
    return isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING"


def _runtime_nodes(tree: ast.Module) -> list[ast.AST]:
    """Every node EXCEPT those inside an `if TYPE_CHECKING:` body.

    A type-only import has no runtime effect: `TYPE_CHECKING` is False at run
    time, so the import never executes and the module never enters `sys.modules`.
    The independence constraints (`AC9.1.1`, `AC9.1.2`, `D2`) are about what the
    manifest's production actually REACHES, so counting a type-only import would
    reject a correct implementation.

    This is a semantic distinction, not a relaxation to make a check pass, and it
    is safe precisely because it is not the only check: check 8 inspects
    `sys.modules` in a fresh interpreter after producing a real manifest. If a
    type-only import ever did execute, that check would catch it - and the
    `else` branch of such a guard is still walked here.
    """
    collected: list[ast.AST] = []
    stack: list[ast.AST] = [tree]
    while stack:
        node = stack.pop()
        collected.append(node)
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.stmt) and _is_type_checking_guard(child):
                # Skip the guarded body; still walk the `else`, which DOES run.
                stack.extend(child.orelse)
                continue
            stack.append(child)
    return collected


def imported_module_names(path: Path) -> set[str]:
    """Every `meaninggate.*` module name this file imports AT RUNTIME.

    Handles `import a.b`, `from a.b import c` (where `c` may itself be a module)
    and relative imports. A `from` import of a NAME rather than a module resolves
    to a non-existent path and is discarded by `path_for_module`, which is the
    correct outcome - the containing module is recorded either way.

    FUNCTION-LOCAL IMPORTS ARE INCLUDED. `warehouse.py` imports `duckdb` inside
    its methods, and a regex over the top of the file would miss exactly that.
    """
    names: set[str] = set()
    tree = parse(path)
    own = module_name_for(path)
    for node in _runtime_nodes(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                # Relative import: resolve against the containing package.
                base = own.split(".")
                if path.name != "__init__.py":
                    base = base[:-1]
                base = base[: len(base) - (node.level - 1)] if node.level > 1 else base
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
    """Every `meaninggate.*` module transitively reachable from `roots`.

    Transitive, because a one-level check is trivially defeated: `generator.py`
    importing `helpers.py` which imports the semantic layer satisfies a direct
    check while breaking the property.
    """
    seen: set[str] = set()
    queue = [module_name_for(root) for root in roots]
    while queue:
        name = queue.pop()
        if name in seen:
            continue
        seen.add(name)
        path = path_for_module(name)
        if path is None:
            continue
        for imported in imported_module_names(path):
            resolved = path_for_module(imported)
            if resolved is None:
                continue
            resolved_name = module_name_for(resolved)
            if resolved_name not in seen:
                queue.append(resolved_name)
    return seen


def world_fingerprint(world: object) -> bytes:
    """A deterministic byte rendering of a generated world.

    `repr` of the nested tuple of fields, which is deterministic here because
    every field of every record type is `int`, `str`, `bool`, `None` or an
    `Enum` - there is NO float anywhere in `records.py`, so no value's text form
    depends on float formatting. A float would make this fingerprint a poor
    subject for a byte-equality assertion and the assertion would look stricter
    than it was.

    The subject is the WORLD, deliberately not the DuckDB file. A database file
    may legitimately differ byte-wise while holding identical data, so asserting
    over it would be flakiness dressed as strictness.
    """
    return repr(dataclasses.astuple(world)).encode("utf-8")  # type: ignore[call-overload]


def run_python(code: str) -> str:
    """Run `code` in a FRESH interpreter and return its stdout, stripped.

    A fresh process is the point: the global `random` stream, `PYTHONHASHSEED`
    and `sys.modules` all reset, which is what makes the determinism and
    global-state checks meaningful.
    """
    completed = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        timeout=300,
        check=False,
    )
    if completed.returncode != 0:
        raise AssertionError(
            f"subprocess failed with code {completed.returncode}\n"
            f"--- stdout ---\n{completed.stdout}\n--- stderr ---\n{completed.stderr}"
        )
    return completed.stdout.strip()
