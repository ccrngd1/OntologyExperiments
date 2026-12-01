"""Shared AST, import-graph and fixture helpers for U4's tests.

Several of this unit's checks are STRUCTURAL — "the gate's closure excludes the
traversal", "no broad `except` wraps the validation call", "no clock is read anywhere".
Those are properties of the source text, so they are checked by parsing it. A runtime
check would only cover the paths a test happened to exercise, and the property has to
hold on every path.

Others are CROSS-PROCESS — "importing the package loads no submodule", "the edge
sequence is identical in a fresh interpreter". Those cannot be checked in-process: the
lazy-import property is about what `sys.modules` holds after a bare import, and a test
that already imported the submodules cannot observe it.

THE FIXTURE BUILDERS BELOW EXIST TO MAKE A CHECK ABLE TO FAIL. Three of the five are
deliberately broken shapes files, and one is a module containing a planted `except
Exception`. A check whose value lies in detecting a defect is unproven until something
actually carries that defect.
"""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
UNIT_ROOT = REPO_ROOT / "meaninggate" / "ontology"

# The claim count every gate test uses. Small ON PURPOSE (`NFR9.2`, `AC3.3.4`): the
# four-shape gate costs 8.83 s at 1,200 claims and roughly 148 s at the default 20,000,
# and VC-4 needs four gate runs. A slow suite gets trimmed, which is the wrong thing to
# give way.
SMALL_WORLD_CLAIMS = 300
GATE_WORLD_CEILING = 1200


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
    """True for a bare `TYPE_CHECKING` test or any attribute named `TYPE_CHECKING`.

    Matching on the ATTRIBUTE NAME ignores the expression it hangs off, so
    `typing.TYPE_CHECKING` and an aliased `t.TYPE_CHECKING` both resolve. The trade-off
    runs the other way and is accepted: an unrelated attribute that merely happens to be
    called `TYPE_CHECKING` would also match. No such attribute exists in this package,
    and the runtime `sys.modules` check is the backstop that would catch an import which
    actually executed.
    """
    if not isinstance(node, ast.If):
        return False
    test = node.test
    if isinstance(test, ast.Name) and test.id == "TYPE_CHECKING":
        return True
    return isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING"


def runtime_nodes(tree: ast.Module) -> list[ast.AST]:
    """Every node EXCEPT those inside an `if TYPE_CHECKING:` body.

    A type-only import has no runtime effect: `TYPE_CHECKING` is False at run time, so
    the import never executes and the module never enters `sys.modules`. The import
    boundaries are about what the gate actually REACHES, so counting a type-only import
    would reject a correct implementation — and `__init__.py` here has a large
    `TYPE_CHECKING` block precisely so the lazy surface can be typed.

    The `else` branch of such a guard IS walked, because it does run.
    """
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
    """Every `meaninggate.*` module this file imports AT RUNTIME.

    Function-local imports are included: `gate.py` imports `foundations`' renderer
    inside a method, and a regex over the top of the file would miss exactly that.
    """
    names: set[str] = set()
    tree = parse(path)
    own = module_name_for(path)
    for node in runtime_nodes(tree):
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
    """Every `meaninggate.*` module transitively reachable from `roots`.

    Transitive, because a one-level check is trivially defeated: `gate.py` importing a
    helper that imports the traversal would satisfy a direct check while breaking the
    property.
    """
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

    A fresh process is the point for the lazy-import and determinism checks:
    `sys.modules` and the global random state both reset.
    """
    completed = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        env={"PYTHONPATH": str(REPO_ROOT), "PATH": "/usr/bin:/bin"},
        timeout=600,
        check=False,
    )
    if completed.returncode != 0:
        raise AssertionError(
            f"subprocess failed ({completed.returncode})\n"
            f"--- stdout ---\n{completed.stdout}\n--- stderr ---\n{completed.stderr}"
        )
    return completed.stdout.strip()


# --- Deliberately broken fixtures -------------------------------------------
# Each exists so a check that detects a defect has something carrying it.

MALFORMED_TURTLE_SHAPES = """
@prefix sh: <http://www.w3.org/ns/shacl#> .
this is not turtle at all ][;
"""

INVALID_SHACL_SHAPES = """
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix mg: <https://meaninggate.example/ontology#> .
mg:invalid_min_count a sh:NodeShape ;
    sh:targetClass mg:ClaimLineClass ;
    sh:property [ sh:path mg:anything ; sh:minCount "not-an-integer" ] .
"""

_TRIPLE = '"""'
INVALID_SELECT_SHAPES = (
    "\n@prefix sh: <http://www.w3.org/ns/shacl#> .\n"
    "@prefix mg: <https://meaninggate.example/ontology#> .\n"
    "mg:broken_select a sh:NodeShape ;\n"
    "    sh:targetClass mg:ClaimLineClass ;\n"
    '    sh:sparql [ sh:message "x" ; sh:select '
    + _TRIPLE
    + "SELECT $this WHERE { this is not valid sparql ][ }"
    + _TRIPLE
    + " ] .\n"
)

# A shape authored the ORDINARY way, with a top-level sh:property. Its violation is
# reported against an inner BLANK NODE, which is the property NFR16.1 forbids - so this
# fixture is what proves the check for it can fail.
BLANK_NODE_SHAPE = """
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix mg: <https://meaninggate.example/ontology#> .
mg:blank_sourced_shape a sh:NodeShape ;
    sh:targetClass mg:ClaimLineClass ;
    sh:property [ sh:path mg:adjustmentReasonCode ; sh:minCount 1 ] .
"""

# Source text carrying a planted broad handler and a planted clock read, for the two AST
# scans' controls. Never imported - only parsed.
PLANTED_BROAD_EXCEPT = """
def validate(graph):
    try:
        return run(graph)
    except Exception as error:
        return None
"""

PLANTED_CLOCK_READ = """
from datetime import datetime

def mint(record_identifier):
    return f"{record_identifier}-{datetime.now().isoformat()}"
"""
