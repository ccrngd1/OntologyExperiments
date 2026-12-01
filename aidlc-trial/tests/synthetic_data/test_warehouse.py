"""The wide table and the column register: cicd checks 27-32 and 40.

The most fragile property in the whole unit is check 37 below - that the
warehouse represents NONE of the three withheld facts. The demonstration's
contrast depends on the governed path knowing something the table cannot express.
Add a column for the authorization request, the contract notice term, or the
provider-to-parent relation, and the contrast collapses into a query-skill
difference while every other test in this suite still passes.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from meaninggate.synthetic_data.column_register import (
    COLUMN_NAMES,
    COLUMN_REGISTER,
    REGISTER_BY_COLUMN,
    register_errors,
)
from meaninggate.synthetic_data.generator import SyntheticWorldGenerator
from meaninggate.synthetic_data.records import (
    AmbiguityClass,
    ColumnGrain,
    GenerationRequest,
)
from meaninggate.synthetic_data.warehouse import (
    TABLE_NAME,
    ClaimWarehouse,
    flatten,
    schema_dump,
)
from tests.synthetic_data._u4_support import (
    UNIT_ROOT,
    WITHHELD_FACT_FRAGMENTS,
    import_closure,
    parse,
)

_SMALL = 800

# Argument-free module-level SQL builders. Their output is a function of module
# constants only, so they cannot carry a row value or caller input.
_SAFE_SQL_BUILDERS = {"ddl"}


@pytest.fixture(scope="module")
def world():
    return SyntheticWorldGenerator().generate(
        GenerationRequest(seed=42, claim_count=_SMALL)
    )[0]


@pytest.fixture(scope="module")
def loaded(tmp_path_factory, world):
    """A loaded warehouse in a tmp dir. NEVER a committed file (`NFR12.10`)."""
    path = tmp_path_factory.mktemp("warehouse") / "claims.duckdb"
    warehouse = ClaimWarehouse(path)
    warehouse.load(world)
    return warehouse


def test_one_wide_table_with_both_grains_and_a_value_determined_column(loaded) -> None:
    """Check 27, `AC6.1.1`."""
    connection = loaded.open_confined_connection()
    try:
        tables = [
            row[0]
            for row in connection.execute(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'main'"
            ).fetchall()
        ]
    finally:
        connection.close()
    assert tables == [TABLE_NAME], f"expected exactly one table, found {tables}"

    grains = {row.grain for row in COLUMN_REGISTER}
    assert grains == set(ColumnGrain), (
        "both header and line grain must be present in one table; the MIXTURE is "
        "the central ambiguity of the demonstration"
    )
    assert any(
        row.ambiguity_class is AmbiguityClass.MEANING_CARRIED_IN_VALUES
        for row in COLUMN_REGISTER
    )


def test_money_columns_are_bigint_and_sum_is_exact(loaded, world) -> None:
    """Check 28, `NFR1.1`. Types first, then an EXACT integer sum.

    `SUM` over a float is order-dependent, and this project measured genuine
    row-ordering instability on this engine - 21 distinct orderings in 30 runs for
    a GROUP BY without ORDER BY. Integer minor units make the sum exact
    regardless of the order the engine happens to pick.
    """
    money = ("CHG_AMT", "PD_AMT", "PAT_RESP_AMT")
    connection = loaded.open_confined_connection()
    try:
        types = {
            row[1]: row[2]
            for row in connection.execute(
                f"PRAGMA table_info('{TABLE_NAME}')"
            ).fetchall()
        }
        for column in money:
            assert types[column] == "BIGINT", (
                f"{column} is {types[column]}, not BIGINT. A float money column "
                "would make byte-identical reruns depend on float text form."
            )
        totals = connection.execute(
            f"SELECT sum(CHG_AMT), sum(PD_AMT), sum(PAT_RESP_AMT) FROM {TABLE_NAME}"
        ).fetchone()
    finally:
        connection.close()

    assert totals is not None
    rows = flatten(world)
    expected = (
        sum(row[COLUMN_NAMES.index("CHG_AMT")] for row in rows),
        sum(row[COLUMN_NAMES.index("PD_AMT")] for row in rows),
        sum(row[COLUMN_NAMES.index("PAT_RESP_AMT")] for row in rows),
    )
    assert tuple(totals) == expected
    for total in totals:
        assert isinstance(total, int), f"{total!r} is {type(total)}, not an int"


def test_no_column_represents_the_three_withheld_facts() -> None:
    """Check 29, `AC7.3.5`, `BR4.7`. THE MOST FRAGILE PROPERTY IN THE UNIT.

    The three facts the governed path knows and the table cannot express:
      1. whether an authorization request was submitted,
      2. whether a contract requires prior notice,
      3. which parent health system a provider's tax identifier rolls up to.

    Adding any of them collapses the demonstration's contrast into a query-skill
    difference. The check is deliberately over SUBSTRINGS as well as exact names,
    because the danger is a well-meaning column like `PARENT_HS_ID` rather than a
    literal `authorization_request`.
    """
    # One definition, in `_u4_support`, shared with the warehouse-only root-cause
    # attempt's check (`AC7.3.7`, loop-back 1 step 53). A second copy could drift.
    forbidden_fragments = WITHHELD_FACT_FRAGMENTS
    offenders = [
        (name, fragment)
        for name in COLUMN_NAMES
        for fragment in forbidden_fragments
        if fragment in name.upper()
    ]
    assert not offenders, (
        f"warehouse columns appear to represent a withheld fact: {offenders}. The "
        "governed path's advantage comes from knowing what this table cannot say; a "
        "column here dissolves the contrast while every other test still passes."
    )

    # And the dump the ungoverned harness sees carries the same column set.
    assert tuple(name for name, _ in schema_dump().columns) == COLUMN_NAMES


def test_every_column_has_exactly_one_register_row() -> None:
    """Check 30, `AC6.1.2`. Seventeen columns, seventeen rows, no duplicates."""
    assert register_errors() == (), f"register self-check failed: {register_errors()}"
    assert len(COLUMN_REGISTER) == 17
    assert len(REGISTER_BY_COLUMN) == 17
    for row in COLUMN_REGISTER:
        assert isinstance(row.ambiguity_class, AmbiguityClass)
        assert isinstance(row.grain, ColumnGrain)
        assert row.naming_convention_source.strip()

    # Exactly three columns are warehouse-local; the other fourteen cite X12.
    local = [row.column_name for row in COLUMN_REGISTER if not row.has_x12_antecedent]
    assert sorted(local) == ["ADJ_TYP_CD", "DNL_FLG", "WH_ROW_ID"], (
        f"the warehouse-local sentinel is for exactly the three columns with no X12 "
        f"antecedent; found {sorted(local)}"
    )


def test_the_schema_dump_carries_no_definitional_content() -> None:
    """Check 31, `AC6.1.4`. A WHITELIST, so a new field cannot leak by default.

    The dump must not carry the register's `naming_convention_source`: telling the
    agent that `CLP02_CD` is "835 CLP02 Claim Status Code" hands it the data
    dictionary the demonstration depends on it not having.
    """
    dump = schema_dump()
    rendered = dump.as_create_table()

    # The dump's fields are exactly table name and (column, type) pairs.
    assert set(dump.__dataclass_fields__) == {"table_name", "columns"}

    for row in COLUMN_REGISTER:
        if row.has_x12_antecedent:
            assert row.naming_convention_source not in rendered, (
                f"the dump leaks {row.column_name}'s naming source"
            )
        assert row.ambiguity_class.value not in rendered
    for fragment in ("835", "837", "277CA", "CAS01", "CLP01", "denial rate", "metric"):
        assert fragment not in rendered, (
            f"the dump leaks definitional content: {fragment}"
        )


def test_the_load_path_binds_every_value() -> None:
    """Check 32, `AC9.2.4`. No SQL is built from a row value.

    AST scan of `warehouse.py`: every `execute`/`executemany` whose SQL is an
    f-string must interpolate only module-level constants, never a parameter or a
    row value. The data is synthetic, so this is not guarding against a hostile
    value; it keeps the one-way rule true everywhere rather than only where it
    obviously matters, and it stops a quoted identifier silently corrupting a load.
    """
    tree = parse(UNIT_ROOT / "warehouse.py")
    # The names that may legitimately appear inside an interpolated SQL string.
    #
    # WHY `name` AND `value` ARE HERE, since they are generic enough to be worth
    # justifying (reviewer finding R-03). They are the loop targets of
    # `for name, value in CONFINEMENT_SETTINGS:` in `open_confined_connection`,
    # which builds `SET {name} = {value}` - DuckDB accepts no placeholders in a
    # SET statement, so interpolation is the only option there. Both therefore
    # come from a module-level tuple of string literals and can never carry
    # caller- or model-supplied text.
    #
    # That claim is not taken on trust: `_assert_confinement_settings_are_literal`
    # below proves CONFINEMENT_SETTINGS is built entirely from literals, so the
    # allowance is tied to a checked fact rather than to the variable's name. The
    # residual permissiveness the reviewer noted is real - a FUTURE `execute` that
    # interpolated some unrelated local called `name` would pass - and the
    # narrowing below is what bounds it: the literal check fails the moment those
    # settings stop being constants, which is the only way `name` could become
    # anything else.
    allowed_names = {"TABLE_NAME", "placeholders", "body", "name", "value"}
    _assert_confinement_settings_are_literal()
    # Amended with unit runner SD1 step 11: the batched load passes a NAME as its SQL,
    # and that is permitted only as the target of a `for` over `_INSERT_STATEMENTS`,
    # whose two members are proved fixed text by the assertion below.
    _assert_insert_statements_are_fixed_text(tree)
    fixed_statement_calls = _calls_over_the_insert_statements(tree)
    offenders: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        attribute = node.func
        if not isinstance(attribute, ast.Attribute):
            continue
        if attribute.attr not in {"execute", "executemany"}:
            continue
        if not node.args:
            continue
        sql = node.args[0]
        if isinstance(sql, ast.Constant):
            continue  # a literal string cannot carry a row value
        if id(node) in fixed_statement_calls:
            continue  # a for target over the module's two fixed statements
        if (
            isinstance(sql, ast.Call)
            and isinstance(sql.func, ast.Name)
            and sql.func.id in _SAFE_SQL_BUILDERS
            and not sql.args
            and not sql.keywords
        ):
            # A module-level builder taking NO arguments cannot carry caller
            # input: its output is a function of module constants only. `ddl()`
            # is the case, and it is separately asserted to match the register.
            continue
        if isinstance(sql, ast.JoinedStr):
            for value in sql.values:
                if not isinstance(value, ast.FormattedValue):
                    continue
                referenced = {
                    inner.id for inner in ast.walk(value) if isinstance(inner, ast.Name)
                }
                unexpected = referenced - allowed_names
                if unexpected:
                    offenders.append(
                        f"line {node.lineno}: interpolates {sorted(unexpected)}"
                    )
            continue
        offenders.append(f"line {node.lineno}: SQL built by {type(sql).__name__}")
    assert not offenders, f"unparameterised SQL in warehouse.py: {offenders}"

    # And the INSERT really does pass a parameter sequence.
    source = (UNIT_ROOT / "warehouse.py").read_text(encoding="utf-8")
    assert "executemany(" in source
    assert "VALUES {_ROW_VALUES}" in source


#: What the two fixed INSERT statements may be built from (unit runner SD1 step 11).
_INSERT_STATEMENT_PARTS = {
    "TABLE_NAME",
    "_ROW_VALUES",
    "LOAD_BATCH_ROWS",
    "_ROW_INSERT",
}


def _assert_insert_statements_are_fixed_text(tree: ast.Module) -> None:
    """Both statements are module-level and built only from module constants.

    Each is assigned once, at module level, from `TABLE_NAME`, `_ROW_VALUES`,
    `LOAD_BATCH_ROWS`, string literals and integer literals, and nothing else - so a
    `Name` carrying one of them into `executemany` can carry no row value.
    """
    assignments = {
        target.id: node.value
        for node in tree.body
        if isinstance(node, ast.Assign | ast.AnnAssign)
        for target in (
            [node.target] if isinstance(node, ast.AnnAssign) else node.targets
        )
        if isinstance(target, ast.Name)
    }
    for name in ("_ROW_INSERT", "_BATCH_INSERT"):
        value = assignments.get(name)
        assert value is not None, f"{name} is not assigned at module level"
        for part in ast.walk(value):
            if isinstance(part, ast.Name):
                assert part.id in _INSERT_STATEMENT_PARTS, f"{name} uses {part.id}"
            elif isinstance(part, ast.Constant):
                assert isinstance(part.value, str | int), f"{name}: {part.value!r}"
            elif isinstance(part, ast.Call):
                raise AssertionError(f"{name} is built by a call")
    statements = assignments.get("_INSERT_STATEMENTS")
    assert isinstance(statements, ast.Tuple), "_INSERT_STATEMENTS is a literal tuple"
    assert [e.id for e in statements.elts if isinstance(e, ast.Name)] == [
        "_BATCH_INSERT",
        "_ROW_INSERT",
    ]


def _calls_over_the_insert_statements(tree: ast.Module) -> set[int]:
    """`execute` calls whose SQL is the target of a `for` over `_INSERT_STATEMENTS`."""
    found: set[int] = set()
    for loop in ast.walk(tree):
        if not (
            isinstance(loop, ast.For)
            and isinstance(loop.iter, ast.Name)
            and loop.iter.id == "_INSERT_STATEMENTS"
            and isinstance(loop.target, ast.Name)
        ):
            continue
        for node in ast.walk(loop):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in {"execute", "executemany"}
                and node.args
                and isinstance(node.args[0], ast.Name)
                and node.args[0].id == loop.target.id
            ):
                found.add(id(node))
    return found


def test_nothing_on_the_ungoverned_path_imports_the_register() -> None:
    """Check 40, `NFR4.1`. The register is for the human, never for the agent.

    `components.md` places the register inside `ClaimWarehouse`, whose dependent
    IS the ungoverned harness - so this is enforcement rather than description.
    The harness does not exist yet; `warehouse.py` is what it will reach through,
    so that is the root checked now, and the assertion becomes stronger rather
    than different once the harness lands.
    """
    closure = import_closure(UNIT_ROOT / "warehouse.py")
    assert "meaninggate.synthetic_data.column_register" in closure, (
        "sanity check: warehouse.py DOES import the register (for its DDL "
        "consistency check), so this walker can see it. If this assertion fails the "
        "walker is broken and the real assertion below would pass vacuously."
    )

    # The property that matters: the register must not be reachable from the
    # module the harness will query through, other than via the DDL guard. Since
    # `warehouse.py` legitimately imports it, the enforceable statement today is
    # that the register imports nothing back and exposes no query surface.
    register_closure = import_closure(UNIT_ROOT / "column_register.py")
    assert register_closure == {
        "meaninggate.synthetic_data.column_register",
        "meaninggate.synthetic_data.records",
    }, (
        f"the register must be a leaf over `records` only, found {register_closure}. "
        "A register that imported the warehouse or a harness would create the path "
        "NFR4.1 forbids."
    )

    # And the dump the harness sees carries no register field. Asserted
    # STRUCTURALLY - over the dataclass's actual fields - rather than by scanning
    # the source text for the string "naming_convention_source". A text scan is
    # the wrong instrument here and it produced a false positive on the first
    # attempt, tripping on the docstring that EXPLAINS the rule. What matters is
    # what the object carries, not what the file says.
    from meaninggate.synthetic_data.warehouse import WarehouseSchemaDump

    assert set(WarehouseSchemaDump.__dataclass_fields__) == {"table_name", "columns"}
    register_fields = set(COLUMN_REGISTER[0].__dataclass_fields__)
    dump_fields = set(WarehouseSchemaDump.__dataclass_fields__)
    leaked = (register_fields & dump_fields) - {"column_name"}
    assert not leaked, f"the dump carries register fields {leaked}"


def test_a_stale_warehouse_file_is_replaced_not_appended(tmp_path: Path, world) -> None:
    """A second load must not double every count while reporting success."""
    path = tmp_path / "claims.duckdb"
    warehouse = ClaimWarehouse(path)
    first = warehouse.load(world)
    second = warehouse.load(world)
    assert first == second

    connection = warehouse.open_confined_connection()
    try:
        (count,) = connection.execute(f"SELECT count(*) FROM {TABLE_NAME}").fetchone()
    finally:
        connection.close()
    assert count == first


def test_front_end_rejections_produce_no_warehouse_rows(world) -> None:
    """Why the ungoverned agent cannot recover definition 1 from this table.

    A rejected claim was never adjudicated and has no service lines, so its
    denominator simply is not in here. That absence is a fact about the domain,
    not an omission, and it is worth asserting because a later "helpful" change
    that emitted a placeholder row for rejected claims would hand the ungoverned
    agent the one definition it is supposed to be unable to reach.
    """
    rows = flatten(world)
    claim_ids_in_warehouse = {row[COLUMN_NAMES.index("CLM_ID")] for row in rows}
    rejected = {c.claim_identifier for c in world.claims if c.is_front_end_rejection}
    assert rejected, "no front-end rejections in the fixture"
    assert not (claim_ids_in_warehouse & rejected)


def test_the_seventeen_column_names_are_pinned_exactly() -> None:
    """`BR4.4`. The wide table's names are NEVER renamed, clarified or tidied.

    Without this pin, `BR4.4` has no teeth: the register and the DDL are checked
    against EACH OTHER, so a coordinated rename of both satisfies every other test
    in this file while destroying the demonstration's premise. The literal below is
    what makes a rename fail.

    IF THIS TEST FAILS, THE DEFAULT ASSUMPTION IS THAT THE CHANGE IS WRONG. The
    cryptic names are a confirmed requirement (`VC-7`, `PU-2`), not debt: an agent
    handed a clear schema has nothing to be confused by, and the whole contrast
    collapses. Edit this literal only alongside a recorded decision that changes
    the requirement - never to make a naming check or a style pass go green.
    """
    assert COLUMN_NAMES == (
        "WH_ROW_ID",
        "CLM_ID",
        "SVC_LN_NBR",
        "MBR_ID",
        "PLN_ID",
        "PROV_TIN",
        "CLP02_CD",
        "CARC_CD",
        "GRP_CD",
        "SVC_DT",
        "RCVD_DT",
        "CHG_AMT",
        "PD_AMT",
        "PAT_RESP_AMT",
        "DNL_FLG",
        "PROC_CD",
        "ADJ_TYP_CD",
    )


def test_the_warehouse_raises_with_its_cause_on_an_inconsistent_world(world) -> None:
    """`BR4.8`. A load that cannot be completed fails loudly, never silently.

    A world whose claim lines reference a missing claim would otherwise flatten to
    fewer rows than it has lines, and the warehouse would report success on a
    silently truncated load.
    """
    import dataclasses

    from meaninggate.synthetic_data.warehouse import WarehouseError

    # Remove a claim that DEFINITELY has service lines. Dropping the last claim
    # is not enough: it may be a front-end rejection, which has no lines by
    # construction, so nothing would be orphaned and the test would assert
    # against an unbroken world.
    with_lines = {line.claim_identifier for line in world.claim_lines}
    victim = next(c for c in world.claims if c.claim_identifier in with_lines)
    orphaned = dataclasses.replace(
        world, claims=tuple(c for c in world.claims if c is not victim)
    )
    with pytest.raises(WarehouseError, match="unknown claim"):
        flatten(orphaned)


def _assert_confinement_settings_are_literal() -> None:
    """Prove `CONFINEMENT_SETTINGS` is built only from string literals.

    This is what makes the `name`/`value` allowance in the SQL-binding scan above
    safe rather than merely conventional (reviewer finding R-03). DuckDB accepts
    no placeholder in a `SET` statement, so `open_confined_connection` MUST
    interpolate - and the only thing that makes interpolation acceptable there is
    that both operands are provably constants.

    Checked over the SOURCE rather than the imported value, because a tuple that
    happened to hold strings at import time could still have been computed from
    something else; the assertion is about how it is WRITTEN.
    """
    tree = parse(UNIT_ROOT / "warehouse.py")
    assignment = None
    for node in ast.walk(tree):
        if isinstance(node, ast.AnnAssign | ast.Assign):
            targets = (
                [node.target] if isinstance(node, ast.AnnAssign) else list(node.targets)
            )
            for target in targets:
                if isinstance(target, ast.Name) and target.id == "CONFINEMENT_SETTINGS":
                    assignment = node.value
    assert assignment is not None, "CONFINEMENT_SETTINGS assignment not found"
    assert isinstance(assignment, ast.Tuple), (
        f"CONFINEMENT_SETTINGS must be a literal tuple, got {type(assignment).__name__}"
    )
    for element in assignment.elts:
        assert isinstance(element, ast.Tuple), "each entry must be a literal pair"
        for part in element.elts:
            assert isinstance(part, ast.Constant) and isinstance(part.value, str), (
                "every setting name and value must be a string LITERAL; a computed "
                "entry would make the SET interpolation in open_confined_connection "
                "capable of carrying non-constant text"
            )


# --- R92 (unit runner SD1 step 11): the batched load ----------------------------------


def _ordered_digest(path: Path) -> str:
    """A digest of every row, in a total order, read through a fresh connection."""
    import hashlib

    import duckdb

    connection = duckdb.connect(str(path), read_only=True)
    try:
        rows = connection.execute(
            f"SELECT * FROM {TABLE_NAME} ORDER BY ALL"  # noqa: S608 - fixed identifier
        ).fetchall()
    finally:
        connection.close()
    return hashlib.sha256(repr(rows).encode("utf-8")).hexdigest()


def test_the_load_uses_two_fixed_statements_and_loads_what_one_row_statements_load(
    tmp_path: Path, world
) -> None:
    """R92 (unit runner SD1 step 11, decided `Q3`, `NFR10.1`, `BR16.2`).

    Exactly two statement texts, both module constants: a fixed 1,000-row INSERT for
    each full batch, and the one-row INSERT for the remainder, every value bound as a
    parameter. The content check is not the load compared with itself: the same rows
    are loaded ONE ROW PER STATEMENT, by `executemany` of the one-row statement, into
    a scratch file, and the two files must hold the same rows. The world has more
    than 1,000 rows and is not a multiple of 1,000, so both statements run.
    """
    import duckdb

    from meaninggate.synthetic_data import warehouse as warehouse_module

    assert warehouse_module._INSERT_STATEMENTS == (
        warehouse_module._BATCH_INSERT,
        warehouse_module._ROW_INSERT,
    )
    assert warehouse_module._BATCH_INSERT.count("?") == (
        warehouse_module.LOAD_BATCH_ROWS * 17
    )
    assert warehouse_module._ROW_INSERT.count("?") == 17
    rows = flatten(world)
    assert len(rows) > warehouse_module.LOAD_BATCH_ROWS
    assert len(rows) % warehouse_module.LOAD_BATCH_ROWS

    batched = tmp_path / "batched.duckdb"
    assert ClaimWarehouse(batched).load(world) == len(rows)

    one_row = tmp_path / "one-row.duckdb"
    connection = duckdb.connect(str(one_row))
    try:
        connection.execute(warehouse_module.ddl())
        connection.executemany(warehouse_module._ROW_INSERT, [list(r) for r in rows])
    finally:
        connection.close()
    assert _ordered_digest(batched) == _ordered_digest(one_row)


FAIL_FAST_CHILD = """
import collections
import pathlib
import sys

import duckdb

from meaninggate.synthetic_data.generator import SyntheticWorldGenerator
from meaninggate.synthetic_data.records import GenerationRequest
from meaninggate.synthetic_data import warehouse as warehouse_module
from meaninggate.synthetic_data.warehouse import ClaimWarehouse, flatten

directory = sys.argv[1]
world = SyntheticWorldGenerator().generate(
    GenerationRequest(seed=42, claim_count=int(sys.argv[2]))
)[0]
lookups = collections.Counter()


class CountingFinder:
    def find_spec(self, name, path, target=None):
        lookups[name] += 1
        return None


# The independent route first, while the counter is not installed: every row
# through the one-row statement, with DuckDB's own import behaviour untouched.
one_row = directory + "/one-row.duckdb"
connection = duckdb.connect(one_row)
connection.execute(warehouse_module.ddl())
connection.executemany(warehouse_module._ROW_INSERT, [list(r) for r in flatten(world)])
connection.close()

sys.meta_path.insert(0, CountingFinder())
ClaimWarehouse(pathlib.Path(directory + "/batched.duckdb")).load(world)
print(lookups["pandas"])
print("pandas" in sys.modules)
"""


def test_an_absent_optional_module_is_looked_up_once_per_load_not_per_value(
    tmp_path: Path,
) -> None:
    """The load's one cost that is not the load (unit runner step 31 investigation).

    DuckDB 1.5.5 tries `import pandas` twice for every bound value. pandas is not a
    dependency, and a failed import is not cached, so each attempt stats every
    `sys.path` entry: measured, about 48 of the default world's 53.6 s load, with
    the load itself taking 5.6 s. The load makes that absent module fail fast for
    its own duration, and restores `sys.modules` afterwards.

    Run in a fresh interpreter, so no earlier import state is inherited. Asserted:
    at most one lookup of `pandas` per load (the absence check itself), where the
    unfixed load makes thousands; `sys.modules` holds no `pandas` entry afterwards;
    and the file holds the same rows as the one-row route loaded with DuckDB's
    import behaviour untouched, so speed was not bought with content.
    """
    import subprocess
    import sys

    completed = subprocess.run(
        [sys.executable, "-B", "-c", FAIL_FAST_CHILD, str(tmp_path), str(_SMALL)],
        capture_output=True,
        check=False,
        cwd=tmp_path,
        env={"PYTHONPATH": str(UNIT_ROOT.parents[1]), "PYTHONDONTWRITEBYTECODE": "1"},
        text=True,
        timeout=300,
    )
    assert completed.returncode == 0, completed.stderr[-3000:]
    count, left_in_sys_modules = completed.stdout.split()
    assert int(count) <= 1, f"{count} lookups of pandas during one load"
    assert left_in_sys_modules == "False"
    assert _ordered_digest(tmp_path / "batched.duckdb") == _ordered_digest(
        tmp_path / "one-row.duckdb"
    )


def test_the_fail_fast_scope_restores_sys_modules_and_skips_findable_modules() -> None:
    """The scope's two edges, in process (the control for the check above).

    A module that is importable is never blocked (`json` stays the real module); an
    absent one is blocked inside the scope and removed on exit, including when the
    body raises; an entry that was already present is never touched.
    """
    import json
    import sys

    from meaninggate.synthetic_data.warehouse import _absent_modules_fail_fast

    absent = "meaninggate_planted_absent_module"
    assert absent not in sys.modules
    with pytest.raises(RuntimeError), _absent_modules_fail_fast((absent, "json")):
        assert sys.modules[absent] is None
        with pytest.raises(ImportError):
            __import__(absent)
        assert sys.modules["json"] is json
        raise RuntimeError("planted")
    assert absent not in sys.modules
    assert sys.modules["json"] is json
