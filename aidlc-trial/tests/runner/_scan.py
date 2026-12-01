"""The runner's structural scans (`SD9`), on U8's walker. Not collected.

There is NO second walker: every scan here is built on U8's `_static_scan.py`, so the
runtime-node rule is one rule - docstrings dropped, `if TYPE_CHECKING:` bodies
dropped, their `else` branches kept, function bodies included. Every scan takes
SOURCE TEXT, so a planted control goes through exactly the function the real tree
does, and nothing planted is ever written into `meaninggate/`.

The scope is `meaninggate/runner/**`, `meaninggate/__main__.py` and
`meaninggate/six_definitions.py`.
"""

from __future__ import annotations

import ast
from collections.abc import Iterable
from pathlib import Path

from tests.verification._static_scan import (
    ScannedModule,
    broad_handlers,
    dotted_name,
    iter_modules,
    runtime_imports,
    runtime_tree,
    scanned_module,
    sql_sites,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
RUNNER_PREFIX = "meaninggate.runner"
ENTRY_MODULES = ("meaninggate.__main__", "meaninggate.six_definitions")
COMPOSER_PREFIX = "meaninggate.runner.composer"
VOCABULARY = "meaninggate.foundations.output_vocabulary"

__all__ = [
    "ScannedModule",
    "broad_handlers",
    "runner_modules",
    "scanned_module",
    "sql_sites",
]


def runner_modules(root: Path = REPO_ROOT) -> tuple[ScannedModule, ...]:
    """The scan's scope, read from disk."""
    return tuple(
        module
        for module in iter_modules(root)
        if module.module_name.startswith(RUNNER_PREFIX)
        or module.module_name in ENTRY_MODULES
    )


def _calls(source: str) -> list[ast.Call]:
    return [node for node in runtime_tree(source).nodes if isinstance(node, ast.Call)]


# --- R53: no file read ----------------------------------------------------------------

READING_METHODS = frozenset({"read_text", "read_bytes", "read"})
LISTING_CALLS = frozenset({"glob", "rglob", "iterdir", "listdir", "scandir", "walk"})
READING_MODULES = frozenset({"pickle", "shelve", "marshal", "dbm"})
CACHING_DECORATORS = frozenset(
    {"functools.cache", "functools.lru_cache", "cache", "lru_cache"}
)


def _mode(call: ast.Call, positional: int) -> ast.AST | None:
    for keyword in call.keywords:
        if keyword.arg == "mode":
            return keyword.value
    return call.args[positional] if len(call.args) > positional else None


def _reads(mode: ast.AST | None) -> bool:
    if mode is None:
        return True  # open() with no mode reads
    if isinstance(mode, ast.Constant) and isinstance(mode.value, str):
        return not set(mode.value) & set("wax")
    return True  # a mode that is not a literal cannot be shown not to read


def file_reads(source: str) -> list[tuple[int, str]]:
    """`open` in a read mode, a reading method, a listing, a reading module, a cache."""
    found: list[tuple[int, str]] = []
    walked = runtime_tree(source)
    for node in walked.nodes:
        if isinstance(node, ast.Call):
            name = dotted_name(node.func)
            # A method on a call result (`Path(...).iterdir()`) has no dotted name,
            # so its own attribute is the name the rules below judge.
            last = (
                node.func.attr
                if isinstance(node.func, ast.Attribute)
                else name.rsplit(".", 1)[-1]
            )
            if name in {"open", "io.open", "builtins.open"} and _reads(_mode(node, 1)):
                found.append((node.lineno, "open for reading"))
            elif name == "os.open":
                # os.open(path, flags): integer flags, not a mode string. It reads
                # unless its flags name O_WRONLY (the stream's os.devnull switch).
                flags = node.args[1] if len(node.args) > 1 else None
                named = (
                    {n.attr for n in ast.walk(flags) if isinstance(n, ast.Attribute)}
                    if flags is not None
                    else set()
                )
                if "O_WRONLY" not in named or named & {"O_RDONLY", "O_RDWR"}:
                    found.append((node.lineno, "os.open for reading"))
            elif (
                isinstance(node.func, ast.Attribute)
                and last == "open"
                and _reads(_mode(node, 0))
            ):
                found.append((node.lineno, ".open for reading"))
            elif isinstance(node.func, ast.Attribute) and last in READING_METHODS:
                found.append((node.lineno, f".{last}()"))
            elif last in LISTING_CALLS:
                found.append((node.lineno, f"{last}()"))
        elif isinstance(node, ast.Import | ast.ImportFrom):
            names = (
                [alias.name for alias in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
            )
            if any(n.split(".")[0] in READING_MODULES for n in names):
                found.append((node.lineno, f"import {names}"))
            if isinstance(node, ast.ImportFrom) and node.module == "functools":
                if {a.name for a in node.names} & {"cache", "lru_cache"}:
                    found.append((node.lineno, "functools cache"))
        elif isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            for decorator in node.decorator_list:
                target = (
                    decorator.func if isinstance(decorator, ast.Call) else decorator
                )
                if dotted_name(target) in CACHING_DECORATORS:
                    found.append((node.lineno, "cached function"))
    return found


# --- R54: no SQL and no driver -------------------------------------------------------


def sql_problems(source: str) -> list[str]:
    sites = sql_sites(source)
    return (
        [f"construction at line {n}" for n in sites.construction]
        + [f"execution at line {n}" for n in sites.execution]
        + [f"driver import at line {n}" for n in sites.driver_imports]
    )


# --- R55: one client constructor ---------------------------------------------------

CONSTRUCTORS = frozenset({"ModelClient", "BedrockConverseTransport"})


def client_constructions(source: str) -> list[tuple[int, str]]:
    found = []
    for node in runtime_tree(source).nodes:
        if isinstance(node, ast.Call) and dotted_name(node.func).rsplit(".", 1)[-1] in (
            CONSTRUCTORS
        ):
            found.append((node.lineno, dotted_name(node.func)))
        elif isinstance(node, ast.Name) and node.id == "boto3":
            found.append((node.lineno, "boto3"))
        elif isinstance(node, ast.Import | ast.ImportFrom):
            names = (
                [alias.name for alias in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
            )
            if any(n.split(".")[0] in {"boto3", "botocore"} for n in names):
                found.append((node.lineno, f"import {names}"))
    return found


# --- R57: no computed statistic -------------------------------------------------------

STATISTIC_CALLS = frozenset({"max", "min", "sum"})
RECORD_FIELDS = frozenset(
    {
        "numerator",
        "denominator",
        "value",
        "observed_spread_points",
        "observed_range_low",
        "observed_range_high",
        "observed_median",
        "rated_run_count",
        "successful_run_count",
        "turn_ceiling_without_answer_count",
        "ungoverned_iteration_count",
    }
)


def statistic_computations(source: str) -> list[tuple[int, str]]:
    found = []
    for node in runtime_tree(source).nodes:
        if isinstance(node, ast.Call):
            name = dotted_name(node.func)
            if name in STATISTIC_CALLS or name.split(".")[0] == "statistics":
                found.append((node.lineno, name))
        elif isinstance(node, ast.BinOp) and isinstance(
            node.op, ast.Div | ast.FloorDiv
        ):
            for operand in (node.left, node.right):
                for inner in ast.walk(operand):
                    if isinstance(inner, ast.Attribute) and inner.attr in RECORD_FIELDS:
                        found.append((node.lineno, f"division over .{inner.attr}"))
    return found


# --- R58: no count literal -----------------------------------------------------------

COUNT_LITERALS = frozenset({23, 20, 3})
COUNT_KEYWORDS = frozenset(
    {"expected_model_call_count", "iteration_count", "run_count"}
)


def _is_int(node: ast.AST, values: Iterable[int] | None = None) -> bool:
    return (
        isinstance(node, ast.Constant)
        and type(node.value) is int
        and (values is None or node.value in set(values))
    )


def count_literals(source: str) -> list[tuple[int, str]]:
    found = []
    for node in runtime_tree(source).nodes:
        if isinstance(node, ast.keyword) and node.arg in COUNT_KEYWORDS:
            if _is_int(node.value, COUNT_LITERALS):
                found.append((node.value.lineno, f"{node.arg}={node.value.value}"))  # type: ignore[attr-defined]
        elif isinstance(node, ast.keyword) and node.arg == "claim_count":
            if _is_int(node.value):
                found.append((node.value.lineno, "claim_count= a literal"))
        elif isinstance(node, ast.BinOp):
            for operand in (node.left, node.right):
                if _is_int(operand, COUNT_LITERALS):
                    found.append((node.lineno, f"operand {operand.value}"))  # type: ignore[attr-defined]
    return found


# --- R59: no bound-term literal -------------------------------------------------------


def bound_term_literals(source: str, terms: Iterable[str]) -> list[tuple[int, str]]:
    wanted = set(terms)
    return [
        (node.lineno, node.value)
        for node in runtime_tree(source).nodes
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and node.value in wanted
    ]


# --- R60: the composer's imports ------------------------------------------------------


def composer_import_violations(module: ScannedModule) -> list[str]:
    """Any `meaninggate` import under `composer/` beyond the vocabulary and itself.

    The standard library is allowed; `meaninggate` imports are the boundary
    `BR2.11` draws, and a third-party import would fail `R62` in any case.
    """
    found = []
    for imported in runtime_imports(
        module.source, module.module_name, module.is_package
    ):
        name = imported.module
        if not name.startswith("meaninggate"):
            continue
        if (
            name == VOCABULARY
            or name == COMPOSER_PREFIX
            or name.startswith(COMPOSER_PREFIX + ".")
        ):
            continue
        found.append(name)
    return found


# --- R61: one neutraliser -------------------------------------------------------------


def second_neutralisers(source: str) -> list[tuple[int, str]]:
    found = []
    for node in runtime_tree(source).nodes:
        if isinstance(node, ast.Call):
            name = dotted_name(node.func)
            if name.rsplit(".", 1)[-1] == "neutralise":
                found.append((node.lineno, name))
            if (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "encode"
                and node.args
                and isinstance(node.args[0], ast.Constant)
                and str(node.args[0].value).lower() in {"ascii", "us-ascii"}
            ):
                found.append((node.lineno, ".encode('ascii')"))
            if name.split(".")[0] == "unicodedata":
                found.append((node.lineno, name))
        elif isinstance(node, ast.Import) and any(
            a.name == "unicodedata" for a in node.names
        ):
            found.append((node.lineno, "import unicodedata"))
        elif isinstance(node, ast.ImportFrom) and node.module == "unicodedata":
            found.append((node.lineno, "from unicodedata"))
    return found


# --- R20: the only deletion ----------------------------------------------------------

DELETING = frozenset({"unlink", "rmdir", "os.remove", "os.unlink", "shutil.rmtree"})


def deletions_outside_the_claim(source: str) -> list[tuple[int, str]]:
    """Every deletion call, except on the claimed path inside `claimed_warehouse`."""
    walked = runtime_tree(source)
    found = []
    for node in walked.nodes:
        if not isinstance(node, ast.Call):
            continue
        name = dotted_name(node.func)
        last = name.rsplit(".", 1)[-1]
        if name not in DELETING and last not in {"unlink", "rmdir", "rmtree", "remove"}:
            continue
        function = walked.function_of(node)
        target = node.func.value if isinstance(node.func, ast.Attribute) else None
        if (
            function is not None
            and function.name == "claimed_warehouse"
            and isinstance(target, ast.Name)
            and target.id == "leftover"
        ):
            continue
        found.append((node.lineno, name))
    return found


# --- R64: the entry modules hold only their call -------------------------------------


def entry_module_extras(source: str) -> list[str]:
    """Statements beyond the docstring, imports, and the one guarded call."""
    tree = ast.parse(source)
    extras = []
    body = list(tree.body)
    if (
        body
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
    ):
        body = body[1:]
    calls = 0
    for statement in body:
        if isinstance(statement, ast.Import | ast.ImportFrom):
            continue
        if (
            isinstance(statement, ast.If)
            and ast.unparse(statement.test) == "__name__ == '__main__'"
            and len(statement.body) == 1
            and isinstance(statement.body[0], ast.Raise)
            and ast.unparse(statement.body[0]).startswith("raise SystemExit(")
            and not statement.orelse
        ):
            calls += 1
            continue
        extras.append(ast.unparse(statement).splitlines()[0])
    if calls != 1:
        extras.append(f"{calls} guarded calls, not one")
    return extras


# --- R66: the lazy public surfaces ---------------------------------------------------


def eager_submodule_imports(module: ScannedModule) -> list[str]:
    """Module-level imports of the package's own submodules (a lazy surface: none)."""
    tree = ast.parse(module.source)
    found = []
    for statement in tree.body:
        if isinstance(statement, ast.ImportFrom):
            if statement.level > 0 or (statement.module or "").startswith(
                module.module_name + "."
            ):
                found.append(ast.unparse(statement))
        elif isinstance(statement, ast.Import):
            found.extend(
                alias.name
                for alias in statement.names
                if alias.name.startswith(module.module_name + ".")
            )
    return found


def literal_all_and_exports(module: ScannedModule) -> tuple[list[str], list[str]]:
    """The literal `__all__` and the export mapping's keys, read from the source."""
    tree = ast.parse(module.source)
    exported: list[str] = []
    mapping: list[str] = []
    for statement in tree.body:
        targets = (
            statement.targets
            if isinstance(statement, ast.Assign)
            else [statement.target]
            if isinstance(statement, ast.AnnAssign)
            else []
        )
        names = [t.id for t in targets if isinstance(t, ast.Name)]
        value = getattr(statement, "value", None)
        if "__all__" in names and isinstance(value, ast.List):
            exported = [e.value for e in value.elts if isinstance(e, ast.Constant)]
        if "_EXPORTS" in names and isinstance(value, ast.Dict):
            mapping = [k.value for k in value.keys if isinstance(k, ast.Constant)]
    return exported, mapping
