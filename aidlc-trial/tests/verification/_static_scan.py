"""The one shared AST scanner for this unit's structural checks (`SD3`, `D6`).

Not collected: the name does not match `test_*.py`. Every scan takes SOURCE TEXT, so
a planted control goes through exactly the same function as the real tree, and no
planted file is ever written into `meaninggate/`.

What the walker treats as runtime code:

- the whole syntax tree, function-local code included;
- except the BODY of an `if TYPE_CHECKING:` block (its `else` is kept);
- except docstrings, excluded by node identity: the first `Expr` of a `Module`,
  `ClassDef`, `FunctionDef` or `AsyncFunctionDef`, when it is a string constant. A
  second string equal to a docstring's text, in any other position, is scanned.

What the walker enumerates: `iter_modules` lists `meaninggate/**/*.py` from disk. The
two reference paths are excluded by their RECORDED paths, read from
`PINNED_REFERENCE_OUTPUT`, never by a filename pattern, so a third copy under any
other name is walked and flagged. `tests/**` is walked only for `reference_mentions`
(`BR8.2`).

No regular expression is applied to source text anywhere in this module (`D6`).

This module is complete at commit 1. Its only consumer there is `V6`; every other
scan's consumer lands in commit 2 and must not need a different walker from the one
it tests. It imports only the standard library and
`meaninggate.verification.reference_output`.
"""

from __future__ import annotations

import ast
import fnmatch
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from meaninggate.verification.reference_output import (
    PINNED_REFERENCE_OUTPUT,
    PinnedReferenceOutput,
)

# --- enumeration ---------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ScannedModule:
    """One Python source file, as the scans see it."""

    relative_path: str  # POSIX, relative to the repository root
    module_name: str
    is_package: bool
    source: str


def reference_exclusions(
    pinned: PinnedReferenceOutput = PINNED_REFERENCE_OUTPUT,
) -> frozenset[str]:
    """The two recorded reference paths: the only files every walk skips."""
    return frozenset(pinned.reference_paths)


def module_name_for(relative_path: str) -> tuple[str, bool]:
    """(dotted module name, is_package) for a repository-relative `.py` path."""
    parts = list(PurePosixPath(relative_path).with_suffix("").parts)
    is_package = parts[-1] == "__init__"
    if is_package:
        parts.pop()
    return ".".join(parts), is_package


def scanned_module(relative_path: str, source: str) -> ScannedModule:
    """Wrap planted or real source text under a repository-relative path."""
    name, is_package = module_name_for(relative_path)
    return ScannedModule(relative_path, name, is_package, source)


def iter_modules(
    root: Path,
    exclude: Iterable[str] | None = None,
    top: str = "meaninggate",
) -> tuple[ScannedModule, ...]:
    """Every `<top>/**/*.py` under `root`, read from disk, minus exact exclusions.

    `exclude` holds repository-relative POSIX paths and defaults to the two recorded
    reference paths. Matching is by exact recorded path, never by pattern.
    """
    excluded = reference_exclusions() if exclude is None else frozenset(exclude)
    found: list[ScannedModule] = []
    base = root / top
    for path in sorted(base.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        relative = path.relative_to(root).as_posix()
        if relative in excluded:
            continue
        found.append(scanned_module(relative, path.read_text(encoding="utf-8")))
    return tuple(found)


# --- what counts as runtime ----------------------------------------------------------


def is_type_checking_guard(node: ast.AST) -> bool:
    """`if TYPE_CHECKING:` or `if typing.TYPE_CHECKING:`."""
    if not isinstance(node, ast.If):
        return False
    test = node.test
    if isinstance(test, ast.Name):
        return test.id == "TYPE_CHECKING"
    return isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING"


def docstring_nodes(tree: ast.AST) -> set[int]:
    """The `id()` of every docstring `Expr` node: excluded by identity, not text."""
    found: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(
            node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef
        ):
            body = node.body
            if (
                body
                and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)
            ):
                found.add(id(body[0]))
    return found


@dataclass(frozen=True, slots=True)
class RuntimeTree:
    """A parsed module plus its runtime node set and each node's context."""

    tree: ast.Module
    nodes: tuple[ast.AST, ...]
    parents: Mapping[int, ast.AST]
    enclosing_function: Mapping[int, ast.FunctionDef | ast.AsyncFunctionDef | None]

    def parent(self, node: ast.AST) -> ast.AST | None:
        return self.parents.get(id(node))

    def function_of(
        self, node: ast.AST
    ) -> ast.FunctionDef | ast.AsyncFunctionDef | None:
        return self.enclosing_function.get(id(node))


def runtime_tree(source: str) -> RuntimeTree:
    """Parse `source` and keep only runtime nodes, with parent and function links."""
    tree = ast.parse(source)
    docstrings = docstring_nodes(tree)
    nodes: list[ast.AST] = []
    parents: dict[int, ast.AST] = {}
    functions: dict[int, ast.FunctionDef | ast.AsyncFunctionDef | None] = {}

    def visit(
        node: ast.AST, function: ast.FunctionDef | ast.AsyncFunctionDef | None
    ) -> None:
        nodes.append(node)
        functions[id(node)] = function
        inner = (
            node if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) else None
        ) or function
        for child in ast.iter_child_nodes(node):
            if id(child) in docstrings:
                continue
            parents[id(child)] = node
            if is_type_checking_guard(child):
                assert isinstance(child, ast.If)
                # The guard's test and body are typing-only; its `else` is runtime.
                for kept in child.orelse:
                    parents[id(kept)] = node
                    visit(kept, inner)
                continue
            visit(child, inner)

    visit(tree, None)
    return RuntimeTree(tree, tuple(nodes), parents, functions)


def dotted_name(node: ast.AST) -> str:
    """`a.b.c` for a Name/Attribute chain, or `""` for anything else."""
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return ""


# --- runtime_imports and import_closure (BR9.1, BR1.2, NFR11.1) ---------------------


@dataclass(frozen=True, slots=True)
class ImportedName:
    """One runtime import. `module` is absolute; `names` are the `from` names."""

    module: str
    names: tuple[str, ...]
    aliases: tuple[str | None, ...]
    lineno: int
    is_from: bool


def resolve_relative(
    module_name: str, is_package: bool, level: int, module: str | None
) -> str:
    """The absolute module named by a (possibly relative) `from` import."""
    if not level:
        return module or ""
    base = module_name.split(".") if module_name else []
    if not is_package:
        base = base[:-1]
    if level > 1:
        base = base[: len(base) - (level - 1)]
    prefix = ".".join(base)
    if module:
        return f"{prefix}.{module}" if prefix else module
    return prefix


def runtime_imports(
    source: str, module_name: str = "", is_package: bool = False
) -> tuple[ImportedName, ...]:
    """Every `Import` and `ImportFrom` executed at runtime, locals included."""
    found: list[ImportedName] = []
    for node in runtime_tree(source).nodes:
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.append(
                    ImportedName(alias.name, (), (alias.asname,), node.lineno, False)
                )
        elif isinstance(node, ast.ImportFrom):
            resolved = resolve_relative(
                module_name, is_package, node.level, node.module
            )
            found.append(
                ImportedName(
                    resolved,
                    tuple(alias.name for alias in node.names),
                    tuple(alias.asname for alias in node.names),
                    node.lineno,
                    True,
                )
            )
    return tuple(found)


def imported_module_names(
    source: str, module_name: str = "", is_package: bool = False
) -> frozenset[str]:
    """Every module name an import could execute: `m`, and `m.name` for `from`."""
    names: set[str] = set()
    for imported in runtime_imports(source, module_name, is_package):
        if imported.module:
            names.add(imported.module)
        if imported.is_from:
            prefix = f"{imported.module}." if imported.module else ""
            names |= {f"{prefix}{name}" for name in imported.names if name != "*"}
    return frozenset(names)


def parent_packages(name: str) -> list[str]:
    """`a`, `a.b` for `a.b.c`: every package whose `__init__` runs first."""
    parts = name.split(".")
    return [".".join(parts[:index]) for index in range(1, len(parts))]


def import_closure(
    roots: Iterable[str], modules: Mapping[str, ScannedModule]
) -> frozenset[str]:
    """Every module name statically executed by importing each of `roots`.

    `modules` maps dotted names to sources, so a planted module is added to the real
    tree by adding one entry. Parent packages are included, because importing a
    submodule executes each parent `__init__` first. A name that is not in `modules`
    (the standard library, a third-party distribution, or a `from` name that is an
    attribute rather than a submodule) is recorded when it is a module import and
    not expanded.
    """
    seen: set[str] = set()
    queue: list[str] = list(roots)
    while queue:
        name = queue.pop()
        if name in seen:
            continue
        module = modules.get(name)
        if module is None:
            continue
        seen.add(name)
        queue.extend(parent for parent in parent_packages(name) if parent not in seen)
        for imported in runtime_imports(
            module.source, module.module_name, module.is_package
        ):
            targets = [imported.module] if imported.module else []
            if imported.is_from:
                prefix = f"{imported.module}." if imported.module else ""
                targets += [f"{prefix}{n}" for n in imported.names if n != "*"]
            for target in targets:
                if target in modules:
                    queue.append(target)
                elif not imported.is_from or target == imported.module:
                    seen.add(target)
                    seen.update(parent_packages(target))
    return frozenset(seen)


def modules_by_name(modules: Iterable[ScannedModule]) -> dict[str, ScannedModule]:
    return {module.module_name: module for module in modules}


# --- sql_sites and the fixed-text rule (BR9.2, SD5) ---------------------------------

SQL_KEYWORDS: tuple[str, ...] = (
    "SELECT",
    "INSERT",
    "UPDATE",
    "DELETE",
    "CREATE",
    "DROP",
    "ALTER",
    "SET",
    "WITH",
    "FROM",
    "WHERE",
    "PRAGMA",
    "ATTACH",
    "COPY",
)
EXECUTION_ATTRIBUTES: frozenset[str] = frozenset(
    {"execute", "executemany", "sql", "query"}
)
SQL_DRIVER_MODULES: frozenset[str] = frozenset({"duckdb"})
SQL_SCAN_EXCLUDED_GLOBS: tuple[str, ...] = ("meaninggate/ontology/*",)


def words_of(text: str) -> list[str]:
    """Split on every character that cannot be part of an identifier."""
    words: list[str] = []
    current: list[str] = []
    for character in text:
        if character.isalnum() or character == "_":
            current.append(character)
        elif current:
            words.append("".join(current))
            current = []
    if current:
        words.append("".join(current))
    return words


def carries_sql_keyword(fragments: Iterable[str]) -> bool:
    """Whether any literal fragment holds an upper-case SQL keyword as a word."""
    keywords = set(SQL_KEYWORDS)
    return any(word in keywords for text in fragments for word in words_of(text))


def _literal_fragments(node: ast.AST) -> list[str]:
    """The string literal parts of an f-string, or of a `+`/`%` chain."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if isinstance(node, ast.JoinedStr):
        return [
            value.value
            for value in node.values
            if isinstance(value, ast.Constant) and isinstance(value.value, str)
        ]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add | ast.Mod):
        return _literal_fragments(node.left) + _literal_fragments(node.right)
    return []


def _is_string_building(node: ast.AST) -> bool:
    return isinstance(node, ast.JoinedStr) or (
        isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add | ast.Mod)
    )


@dataclass(frozen=True, slots=True)
class SqlSites:
    """Line numbers of each kind of SQL site in one module."""

    construction: tuple[int, ...] = ()
    execution: tuple[int, ...] = ()
    driver_imports: tuple[int, ...] = ()


def sql_scan_excluded(relative_path: str) -> bool:
    """`meaninggate/ontology/**` is excluded by directory glob: it holds SPARQL."""
    return any(
        fnmatch.fnmatchcase(relative_path, glob) for glob in SQL_SCAN_EXCLUDED_GLOBS
    )


def sql_sites(source: str, relative_path: str = "") -> SqlSites:
    """Construction, execution and driver-import sites (`SD5`).

    A single string `Constant` is fixed text, never a construction site, even when
    it holds a keyword (`V28`). Only the outermost node of a `+`/`%` chain counts, so
    one expression is one site.
    """
    if relative_path and sql_scan_excluded(relative_path):
        return SqlSites()
    walked = runtime_tree(source)
    construction: list[int] = []
    execution: list[int] = []
    drivers: list[int] = []
    for node in walked.nodes:
        if _is_string_building(node):
            parent = walked.parent(node)
            nested = (
                isinstance(node, ast.BinOp)
                and isinstance(parent, ast.BinOp)
                and isinstance(parent.op, ast.Add | ast.Mod)
            ) or (isinstance(node, ast.JoinedStr) and isinstance(parent, ast.JoinedStr))
            if not nested and carries_sql_keyword(_literal_fragments(node)):
                construction.append(node.lineno)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in EXECUTION_ATTRIBUTES:
                execution.append(node.lineno)
        elif isinstance(node, ast.Import):
            if any(
                alias.name.split(".")[0] in SQL_DRIVER_MODULES for alias in node.names
            ):
                drivers.append(node.lineno)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and (node.module or "").split(".")[0] in (
                SQL_DRIVER_MODULES
            ):
                drivers.append(node.lineno)
    return SqlSites(tuple(construction), tuple(execution), tuple(drivers))


@dataclass(frozen=True, slots=True)
class FunctionScope:
    """What a name inside one function (or at module level) may be bound to."""

    parameters: frozenset[str]
    local_bindings: Mapping[str, tuple[ast.AST, ...]]
    module_names: frozenset[str]


def module_level_names(tree: ast.Module) -> frozenset[str]:
    """Names bound at module level: assignments, defs, classes and imports."""
    names: set[str] = set()

    def collect(statements: Iterable[ast.stmt]) -> None:
        for statement in statements:
            if isinstance(statement, ast.Assign):
                for target in statement.targets:
                    names.update(_target_names(target))
            elif isinstance(statement, ast.AnnAssign | ast.AugAssign):
                names.update(_target_names(statement.target))
            elif isinstance(
                statement, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef
            ):
                names.add(statement.name)
            elif isinstance(statement, ast.Import):
                for alias in statement.names:
                    names.add(alias.asname or alias.name.split(".")[0])
            elif isinstance(statement, ast.ImportFrom):
                for alias in statement.names:
                    names.add(alias.asname or alias.name)
            elif isinstance(statement, ast.If | ast.Try):
                collect(statement.body)
                collect(statement.orelse)
                if isinstance(statement, ast.Try):
                    collect(statement.finalbody)
                    for handler in statement.handlers:
                        collect(handler.body)

    collect(tree.body)
    return frozenset(names)


def _target_names(target: ast.AST) -> list[str]:
    if isinstance(target, ast.Name):
        return [target.id]
    if isinstance(target, ast.Tuple | ast.List):
        return [name for element in target.elts for name in _target_names(element)]
    if isinstance(target, ast.Starred):
        return _target_names(target.value)
    return []


def function_scope(
    function: ast.FunctionDef | ast.AsyncFunctionDef | None,
    module_names: frozenset[str],
) -> FunctionScope:
    """Parameters and local bindings of `function` (module scope when `None`).

    Local bindings are assignments, `for` targets and comprehension targets, each
    mapped to its value or its loop's iterable. `with ... as`, `except ... as` and
    walrus bindings are deliberately absent, so a name bound only that way is never
    fixed text.
    """
    if function is None:
        return FunctionScope(frozenset(), {}, module_names)
    arguments = function.args
    parameters = {
        argument.arg
        for argument in (arguments.posonlyargs + arguments.args + arguments.kwonlyargs)
    }
    if arguments.vararg:
        parameters.add(arguments.vararg.arg)
    if arguments.kwarg:
        parameters.add(arguments.kwarg.arg)

    bindings: dict[str, list[ast.AST]] = {}

    def bind(target: ast.AST, value: ast.AST) -> None:
        for name in _target_names(target):
            bindings.setdefault(name, []).append(value)

    def visit(node: ast.AST) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
                continue  # a nested scope binds its own names
            if isinstance(child, ast.Assign):
                for target in child.targets:
                    bind(target, child.value)
            elif isinstance(child, ast.AnnAssign) and child.value is not None:
                bind(child.target, child.value)
            elif isinstance(child, ast.AugAssign):
                bind(child.target, child.value)
            elif isinstance(child, ast.For | ast.AsyncFor):
                bind(child.target, child.iter)
            elif isinstance(child, ast.comprehension):
                bind(child.target, child.iter)
            visit(child)

    visit(function)
    return FunctionScope(
        frozenset(parameters),
        {name: tuple(values) for name, values in bindings.items()},
        module_names,
    )


def name_is_fixed_text(
    name: str, scope: FunctionScope, seen: frozenset[str] = frozenset()
) -> bool:
    """One Name inside an execute-family call's first argument (`BR9.2`)."""
    if name in scope.parameters or name in seen:
        return False  # a parameter, or a binding that refers to itself
    if name in scope.local_bindings:  # assignments, for and comprehension targets
        return all(
            is_fixed_text(bound, scope, seen | {name})
            for bound in scope.local_bindings[name]  # a value, or a loop's iterable
        )
    return name in scope.module_names  # module-level assignment, def, class, import


def is_fixed_text(
    node: ast.AST, scope: FunctionScope, seen: frozenset[str] = frozenset()
) -> bool:
    """Whether `node` is built only from module-level literals (`SD5`).

    Permitted: a `Constant`; an f-string or `+` of permitted parts; an attribute of a
    permitted base; a call whose callee and every argument are permitted; a
    generator expression whose element and iterables are permitted; a tuple or list
    of permitted elements; and a Name resolved by `name_is_fixed_text`.
    """
    if isinstance(node, ast.Constant):
        return True
    if isinstance(node, ast.Name):
        return name_is_fixed_text(node.id, scope, seen)
    if isinstance(node, ast.JoinedStr):
        return all(is_fixed_text(value, scope, seen) for value in node.values)
    if isinstance(node, ast.FormattedValue):
        return is_fixed_text(node.value, scope, seen) and (
            node.format_spec is None or is_fixed_text(node.format_spec, scope, seen)
        )
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return is_fixed_text(node.left, scope, seen) and is_fixed_text(
            node.right, scope, seen
        )
    if isinstance(node, ast.Attribute):
        return is_fixed_text(node.value, scope, seen)
    if isinstance(node, ast.Call):
        return (
            is_fixed_text(node.func, scope, seen)
            and all(is_fixed_text(argument, scope, seen) for argument in node.args)
            and all(is_fixed_text(k.value, scope, seen) for k in node.keywords)
        )
    if isinstance(node, ast.Starred):
        return is_fixed_text(node.value, scope, seen)
    if isinstance(node, ast.GeneratorExp | ast.ListComp | ast.SetComp):
        # A comprehension's own targets are bound to its iterables, so they resolve
        # through the scope's local bindings like any other loop target.
        return is_fixed_text(node.elt, scope, seen) and all(
            is_fixed_text(generator.iter, scope, seen)
            and all(is_fixed_text(test, scope, seen) for test in generator.ifs)
            for generator in node.generators
        )
    if isinstance(node, ast.Tuple | ast.List):
        return all(is_fixed_text(element, scope, seen) for element in node.elts)
    return False


def fixed_text_violations(source: str) -> list[int]:
    """Line numbers of execute-family calls whose first argument is not fixed text."""
    walked = runtime_tree(source)
    module_names = module_level_names(walked.tree)
    scopes: dict[int, FunctionScope] = {}
    violations: list[int] = []
    for node in walked.nodes:
        if not (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in EXECUTION_ATTRIBUTES
        ):
            continue
        function = walked.function_of(node)
        key = id(function)
        if key not in scopes:
            scopes[key] = function_scope(function, module_names)
        first = node.args[0] if node.args else None
        if first is None or not is_fixed_text(first, scopes[key]):
            violations.append(node.lineno)
    return violations


# --- broad_handlers (NFR3.4) ---------------------------------------------------------

BROAD_EXCEPTION_NAMES: frozenset[str] = frozenset({"Exception", "BaseException"})


def broad_handlers(source: str) -> list[int]:
    """Bare `except`, or `except` naming `Exception`/`BaseException`, alone or in a
    tuple."""
    found: list[int] = []
    for node in runtime_tree(source).nodes:
        if not isinstance(node, ast.ExceptHandler):
            continue
        if node.type is None:
            found.append(node.lineno)
            continue
        named = node.type.elts if isinstance(node.type, ast.Tuple) else [node.type]
        if any(
            dotted_name(item).split(".")[-1] in BROAD_EXCEPTION_NAMES for item in named
        ):
            found.append(node.lineno)
    return found


# --- nondeterminism_calls (NFR1.1, BR9.3) -------------------------------------------

NONDETERMINISTIC_MODULES: frozenset[str] = frozenset({"random", "uuid", "time"})
OWNED_GENERATOR_CONSTRUCTORS: frozenset[str] = frozenset({"random.Random"})
CLOCK_METHODS: frozenset[str] = frozenset({"now", "today", "utcnow"})
CLOCK_OWNERS: frozenset[str] = frozenset({"datetime", "date"})


def _alias_table(tree: RuntimeTree) -> dict[str, str]:
    """Local name -> the fully qualified name it was imported as."""
    aliases: dict[str, str] = {}
    for node in tree.nodes:
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    aliases[alias.asname] = alias.name
                else:
                    top = alias.name.split(".")[0]
                    aliases[top] = top
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            for alias in node.names:
                aliases[alias.asname or alias.name] = f"{node.module}.{alias.name}"
    return aliases


def qualified_callee(call: ast.Call, aliases: Mapping[str, str]) -> str:
    """The callee's dotted name, with its first component resolved through imports."""
    name = dotted_name(call.func)
    if not name:
        return ""
    head, _, rest = name.partition(".")
    resolved = aliases.get(head, head)
    return f"{resolved}.{rest}" if rest else resolved


def nondeterminism_calls(source: str) -> list[tuple[int, str]]:
    """Calls into the global `random`, `uuid` or `time`, or `datetime.now`/`today`.

    Constructing an owned `random.Random(seed)` is the permitted form and is not
    flagged; every other call on the global module is.
    """
    walked = runtime_tree(source)
    aliases = _alias_table(walked)
    found: list[tuple[int, str]] = []
    for node in walked.nodes:
        if not isinstance(node, ast.Call):
            continue
        callee = qualified_callee(node, aliases)
        if not callee:
            continue
        parts = callee.split(".")
        if callee in OWNED_GENERATOR_CONSTRUCTORS:
            continue
        if parts[0] in NONDETERMINISTIC_MODULES and len(parts) > 1:
            found.append((node.lineno, callee))
        elif parts[-1] in CLOCK_METHODS and any(p in CLOCK_OWNERS for p in parts[:-1]):
            found.append((node.lineno, callee))
    return found


# --- file_writes (NFR9.1) -----------------------------------------------------------

WRITE_MODE_CHARACTERS: frozenset[str] = frozenset("wax+")
WRITING_METHODS: frozenset[str] = frozenset({"write_text", "write_bytes"})
WRITING_FUNCTIONS: frozenset[str] = frozenset({"os.replace", "os.rename"})


def _open_mode(call: ast.Call, positional_index: int) -> ast.AST | None:
    for keyword in call.keywords:
        if keyword.arg == "mode":
            return keyword.value
    if len(call.args) > positional_index:
        return call.args[positional_index]
    return None


def _mode_writes(mode: ast.AST | None) -> bool:
    if mode is None:
        return False
    if isinstance(mode, ast.Constant) and isinstance(mode.value, str):
        return bool(set(mode.value) & WRITE_MODE_CHARACTERS)
    return True  # a mode that is not a literal cannot be shown to be read-only


def file_writes(source: str) -> list[tuple[int, str]]:
    """`open` in a write, append or exclusive mode; `write_text`, `write_bytes`,
    `os.replace`, and any `tempfile` call."""
    walked = runtime_tree(source)
    aliases = _alias_table(walked)
    found: list[tuple[int, str]] = []
    for node in walked.nodes:
        if not isinstance(node, ast.Call):
            continue
        callee = qualified_callee(node, aliases)
        func = node.func
        if callee in {"open", "io.open", "builtins.open"}:
            if _mode_writes(_open_mode(node, 1)):
                found.append((node.lineno, callee))
        elif isinstance(func, ast.Attribute) and func.attr == "open":
            if _mode_writes(_open_mode(node, 0)):
                found.append((node.lineno, callee or ".open"))
        elif isinstance(func, ast.Attribute) and func.attr in WRITING_METHODS:
            found.append((node.lineno, func.attr))
        elif callee in WRITING_FUNCTIONS or callee.split(".")[0] == "tempfile":
            found.append((node.lineno, callee))
    return found


# --- answer_value_reads (NFR6.3, NFR12.3) --------------------------------------------

#: U2's two prose extractors. `extract_dollar_figure` joined `extract_rate` with `C15`
#: amendment 5 (unit runner `SD1` step 3), which requires the dollar figures to come
#: through it ONLY. The rule is unchanged in kind: prose reaches no verification code
#: except as the direct argument of one of U2's extractors.
PROSE_EXTRACTORS: frozenset[str] = frozenset({"extract_rate", "extract_dollar_figure"})
REGULAR_EXPRESSION_MODULE = "re"


def answer_value_reads(source: str) -> list[tuple[int, str]]:
    """Any `.answer_value` not the direct argument of one of U2's two extractors, any
    `.prose` read, and any regular-expression call applied to `answer_value`."""
    walked = runtime_tree(source)
    aliases = _alias_table(walked)
    found: list[tuple[int, str]] = []
    for node in walked.nodes:
        if isinstance(node, ast.Attribute) and node.attr == "prose":
            found.append((node.lineno, "prose read"))
        elif isinstance(node, ast.Attribute) and node.attr == "answer_value":
            parent = walked.parent(node)
            if isinstance(parent, ast.keyword):
                parent = walked.parent(parent)
            direct = (
                isinstance(parent, ast.Call)
                and dotted_name(parent.func).split(".")[-1] in PROSE_EXTRACTORS
                and node is not parent.func
            )
            if not direct:
                found.append((node.lineno, "answer_value outside U2's extractors"))
        elif isinstance(node, ast.Call):
            callee = qualified_callee(node, aliases)
            if callee.split(".")[0] == REGULAR_EXPRESSION_MODULE and any(
                isinstance(inner, ast.Attribute) and inner.attr == "answer_value"
                for argument in [*node.args, *(k.value for k in node.keywords)]
                for inner in ast.walk(argument)
            ):
                found.append((node.lineno, f"{callee} over answer_value"))
    return found


# --- literal_assignment (NFR7.1, BR6.7) ---------------------------------------------

EXPECTATION_NAMES: tuple[str, ...] = (
    "EXPECTED_DISTINCT_VALUE_COUNT",
    "EXPECTED_SPREAD_POINTS",
)
DECIMAL_CALL_PERMITTED: frozenset[str] = frozenset({"EXPECTED_SPREAD_POINTS"})


def assignments_of(source: str, name: str) -> list[ast.AST]:
    """Every value assigned to `name`, at any depth."""
    values: list[ast.AST] = []
    for node in runtime_tree(source).nodes:
        if isinstance(node, ast.Assign):
            if any(name in _target_names(target) for target in node.targets):
                values.append(node.value)
        elif isinstance(node, ast.AnnAssign | ast.AugAssign):
            if name in _target_names(node.target) and node.value is not None:
                values.append(node.value)
    return values


def _is_decimal_of_string_constant(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Call)
        and dotted_name(node.func) in {"Decimal", "decimal.Decimal"}
        and len(node.args) == 1
        and not node.keywords
        and isinstance(node.args[0], ast.Constant)
        and isinstance(node.args[0].value, str)
    )


def literal_assignment(
    source: str, names: Iterable[str] = EXPECTATION_NAMES
) -> list[tuple[int, str]]:
    """Each expectation name assigned from anything but a literal."""
    found: list[tuple[int, str]] = []
    for name in names:
        for value in assignments_of(source, name):
            if isinstance(value, ast.Constant):
                continue
            if name in DECIMAL_CALL_PERMITTED and _is_decimal_of_string_constant(value):
                continue
            found.append((getattr(value, "lineno", 0), name))
    return found


# --- state_assignments (NFR4.7, SD7) ------------------------------------------------

SETTLE_SITE: tuple[str, str] = ("meaninggate/verification/report.py", "settle")
STATE_DERIVATION = "derive_check_state"
ROW_CONSTRUCTOR = "CheckResult"
STATE_ENUMERATION = "CheckState"


def _names_state_member(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name | ast.Attribute)
        and dotted_name(node.value).split(".")[-1] == STATE_ENUMERATION
    )


def state_assignments(source: str, relative_path: str) -> list[tuple[int, str]]:
    """State chosen anywhere but `report.settle`.

    Flags any `derive_check_state` call or `CheckResult(` construction outside the
    top-level function `settle` of `meaninggate/verification/report.py`, and any
    `IfExp` or `BoolOp` choosing between `CheckState` members, anywhere.
    """
    walked = runtime_tree(source)
    settle_module, settle_function = SETTLE_SITE
    found: list[tuple[int, str]] = []
    for node in walked.nodes:
        if isinstance(node, ast.Call):
            callee = dotted_name(node.func).split(".")[-1]
            if callee not in {STATE_DERIVATION, ROW_CONSTRUCTOR}:
                continue
            function = walked.function_of(node)
            inside_settle = (
                relative_path == settle_module
                and function is not None
                and function.name == settle_function
                and walked.parent(function) is walked.tree
            )
            if not inside_settle:
                found.append((node.lineno, callee))
        elif isinstance(node, ast.IfExp):
            if _names_state_member(node.body) or _names_state_member(node.orelse):
                found.append((node.lineno, "IfExp over CheckState"))
        elif isinstance(node, ast.BoolOp):
            if any(_names_state_member(value) for value in node.values):
                found.append((node.lineno, "BoolOp over CheckState"))
    return found


# --- reference_mentions (BR8.2, NFR13.4) --------------------------------------------

DYNAMIC_IMPORT_CALLEES: frozenset[str] = frozenset(
    {
        "import_module",
        "__import__",
        "run_path",
        "run_module",
        "spec_from_file_location",
        "SourceFileLoader",
    }
)


@dataclass(frozen=True, slots=True)
class ReferenceNames:
    """Every spelling by which code could name either reference path."""

    module_names: frozenset[str] = field(default_factory=frozenset)
    stems: frozenset[str] = field(default_factory=frozenset)


def reference_names(
    pinned: PinnedReferenceOutput = PINNED_REFERENCE_OUTPUT,
) -> ReferenceNames:
    """Dotted module names and bare stems, hyphens and underscores both."""
    stems: set[str] = set()
    dotted: set[str] = set()
    for relative in pinned.reference_paths:
        stem = PurePosixPath(relative).stem
        stems |= {stem, stem.replace("-", "_")}
        name, _ = module_name_for(relative)
        dotted |= {name, name.replace("-", "_")}
    return ReferenceNames(frozenset(dotted), frozenset(stems))


def _names_reference(text: str, names: ReferenceNames) -> bool:
    """Whether a module name or a path literal designates a reference file."""
    candidate = text.strip().replace("\\", "/")
    if candidate.endswith(".py"):
        candidate = candidate[: -len(".py")]
    last = candidate.split("/")[-1].split(".")[-1]
    return (
        candidate in names.module_names
        or candidate.replace("/", ".") in names.module_names
        or last in names.stems
        or last.replace("-", "_") in names.stems
    )


def _string_constants(node: ast.AST) -> Iterator[str]:
    for inner in ast.walk(node):
        if isinstance(inner, ast.Constant) and isinstance(inner.value, str):
            yield inner.value


def reference_mentions(
    source: str,
    module_name: str = "",
    is_package: bool = False,
    pinned: PinnedReferenceOutput = PINNED_REFERENCE_OUTPUT,
) -> list[tuple[int, str]]:
    """Imports of either reference name, and `importlib`/`runpy` calls naming one."""
    names = reference_names(pinned)
    found: list[tuple[int, str]] = []
    for imported in runtime_imports(source, module_name, is_package):
        candidates = [imported.module]
        if imported.is_from:
            candidates += [f"{imported.module}.{name}" for name in imported.names]
            candidates += list(imported.names)
        matched = [c for c in candidates if c and _names_reference(c, names)]
        if matched:
            found.append((imported.lineno, f"import of {matched[0]}"))
    for node in runtime_tree(source).nodes:
        if not isinstance(node, ast.Call):
            continue
        callee = dotted_name(node.func).split(".")[-1]
        if callee not in DYNAMIC_IMPORT_CALLEES:
            continue
        arguments = [*node.args, *(keyword.value for keyword in node.keywords)]
        if any(
            _names_reference(text, names)
            for argument in arguments
            for text in _string_constants(argument)
        ):
            found.append((node.lineno, f"{callee} naming the reference"))
    return found


# --- subprocess_call_sites (NFR9.3, NFR13.7) ----------------------------------------


def subprocess_call_sites(source: str) -> list[tuple[int, str]]:
    """Every call into the `subprocess` module, however it was imported."""
    walked = runtime_tree(source)
    aliases = _alias_table(walked)
    found: list[tuple[int, str]] = []
    for node in walked.nodes:
        if isinstance(node, ast.Call):
            callee = qualified_callee(node, aliases)
            if callee.split(".")[0] == "subprocess" and "." in callee:
                found.append((node.lineno, callee))
    return found
