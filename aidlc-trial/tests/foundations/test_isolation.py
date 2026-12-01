"""Import-graph assertions over the `foundations` package tree.

Checks 2-5 of `infrastructure-design/cicd-pipeline.md`. These are cheap, fast,
and the ones most likely to be quietly broken by a later edit - which is why
they are collected tests rather than a note in a document.

Imports are collected from the full syntax tree, so a FUNCTION-LOCAL import is
caught. `model_client` deliberately imports boto3 inside a function to keep
module import credential-free (BR2.6), and a regex over the top of the file
would miss exactly that.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[2] / "meaninggate" / "foundations"

DATABASE_DRIVERS = {"duckdb", "sqlite3", "psycopg2", "pymysql", "asyncpg"}


def _module_paths() -> list[Path]:
    return sorted(PACKAGE.glob("*.py"))


def _imported_names(path: Path) -> set[str]:
    """Every module name imported anywhere in the file, including in a function."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                names.add(node.module)
    return names


def _root(name: str) -> str:
    return name.split(".")[0]


def test_the_package_has_modules_to_inspect() -> None:
    """Guard against the four assertions below passing over an empty set."""
    paths = _module_paths()
    assert len(paths) >= 4, f"expected the foundations modules, found {paths}"


def test_no_database_driver_is_reachable() -> None:
    """Check 2, NFR12.8.

    `authored_query_text` stores model-authored SQL verbatim so U8 can attribute
    variance. The guarantee that it is never EXECUTED here is negative and
    structural: this unit imports no driver, so no execution path exists.
    """
    for path in _module_paths():
        offenders = {n for n in _imported_names(path) if _root(n) in DATABASE_DRIVERS}
        assert not offenders, (
            f"{path.name} imports a database driver {offenders}; foundations stores "
            "model-authored SQL and must have no path that executes it (NFR12.8)"
        )


def test_no_other_meaninggate_unit_is_imported() -> None:
    """Check 3. This unit sits at the bottom of the dependency graph."""
    for path in _module_paths():
        for name in _imported_names(path):
            if _root(name) == "meaninggate":
                assert name.startswith("meaninggate.foundations"), (
                    f"{path.name} imports {name}; foundations must depend on no other "
                    "unit, which is what makes it buildable and testable first"
                )


def test_output_vocabulary_imports_neither_sibling() -> None:
    """Check 4, BR3.8.

    The vocabulary renders values handed to it. Keeping the record store and the
    model client out is what makes the three accessibility properties testable
    against this component alone.
    """
    names = _imported_names(PACKAGE / "output_vocabulary.py")
    for sibling in ("run_record", "model_client"):
        assert not any(sibling in name for name in names), (
            f"output_vocabulary imports {sibling}; it must hold no knowledge of the "
            "record or the transport (BR3.8)"
        )


def test_no_third_party_package_in_a_rendering_module() -> None:
    """Check 5, NFR14.4.

    Stdlib-only emission is what makes "the only escapes in the output are ours,
    and there are none in untrusted text" assertable. A library that emits its
    own escapes would make that assertion have to distinguish its escapes from
    the model's.
    """
    names = _imported_names(PACKAGE / "output_vocabulary.py")
    for name in names:
        root = _root(name)
        if root == "meaninggate":
            continue
        assert root in sys.stdlib_module_names, (
            f"output_vocabulary imports non-stdlib package {name!r}; rendering must "
            "be stdlib-only (NFR14.4, tech-stack D2)"
        )
