"""The flattened wide table, and the two connections that reach it.

ONE TABLE, SEVENTEEN COLUMNS, MIXED GRAIN (`AC6.1.1`). The warehouse is
deliberately the shape a real payor analytics table has after years of
flattening: header attributes repeated down every service line, money columns
whose X12 antecedents are claim-level sitting at line grain, and meaning carried
in code values with no lookup table to join to (`TC-9`).

MONEY IS `BIGINT` MINOR UNITS, never `DOUBLE` and never `DECIMAL`. A float would
make byte-identical reruns depend on a float's text form (`TC-7`), and the
project rule is that money is an integer in minor units.

TWO CONNECTIONS, AND THE ASYMMETRY IS DESIGNED (`logical-components.md` A4):

  - `open_confined_connection()` - what the UNGOVERNED harness gets.
    `read_only=True` AND `D4`'s five settings, in order, `lock_configuration`
    last. Both mechanisms are needed and neither is sufficient: the five settings
    block filesystem escape but a connection carrying all five still ACCEPTS
    `DROP TABLE` and `DELETE FROM`; `read_only` blocks that DML but leaves
    `COPY TO`, `read_csv`, `glob` and `INSTALL` open. The ungoverned harness runs
    at least twenty iterations against this table, so one model-authored `DROP` on
    iteration three would break iterations four through twenty - not a
    confidentiality breach, since the file is disposable, but a demonstration
    that fails for the wrong reason and looks like flakiness.

  - `open_governed_connection()` - NOT read-only, because the semantic compiler
    creates temporary views deterministically from typed metric requests. It never
    executes model-authored text, so read-only buys it nothing and would cost it
    the views. If these two are ever collapsed into one, THE CONFINED READ-ONLY
    ONE MUST BE THE SURVIVOR.
"""

from __future__ import annotations

import contextlib
import importlib.util
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from meaninggate.synthetic_data.column_register import COLUMN_NAMES
from meaninggate.synthetic_data.records import (
    AdjustmentGroupCode,
    ClaimRecord,
    ClaimStatusCode,
    GeneratedWorld,
)

if TYPE_CHECKING:  # pragma: no cover - typing only
    import duckdb

TABLE_NAME = "CLM_LN_FACT"

# `D4`'s five settings, in the order they are applied. `lock_configuration` is
# LAST and the ordering is load-bearing: it freezes whatever settings are in
# force when it runs, so locking first would freeze the DEFAULTS and leave the
# four restrictions unapplied - a connection that looks hardened and is not.
CONFINEMENT_SETTINGS: tuple[tuple[str, str], ...] = (
    ("autoinstall_known_extensions", "false"),
    ("autoload_known_extensions", "false"),
    ("allow_unsigned_extensions", "false"),
    ("enable_external_access", "false"),
    ("lock_configuration", "true"),
)

# The DDL. Column order matches `COLUMN_REGISTER`, and `_assert_ddl_matches_register`
# proves it rather than trusting that both lists were edited together.
_DDL_COLUMNS: tuple[tuple[str, str], ...] = (
    ("WH_ROW_ID", "BIGINT NOT NULL"),
    ("CLM_ID", "VARCHAR NOT NULL"),
    ("SVC_LN_NBR", "INTEGER NOT NULL"),
    ("MBR_ID", "VARCHAR NOT NULL"),
    ("PLN_ID", "VARCHAR NOT NULL"),
    ("PROV_TIN", "VARCHAR NOT NULL"),
    ("CLP02_CD", "VARCHAR NOT NULL"),
    ("CARC_CD", "VARCHAR"),
    ("GRP_CD", "VARCHAR"),
    ("SVC_DT", "DATE NOT NULL"),
    ("RCVD_DT", "DATE NOT NULL"),
    ("CHG_AMT", "BIGINT NOT NULL"),
    ("PD_AMT", "BIGINT NOT NULL"),
    ("PAT_RESP_AMT", "BIGINT NOT NULL"),
    ("DNL_FLG", "BOOLEAN NOT NULL"),
    ("PROC_CD", "VARCHAR NOT NULL"),
    ("ADJ_TYP_CD", "VARCHAR"),
)


#: The batched load's two statement texts (unit runner SD1 step 11, decided Q3), both
#: MODULE CONSTANTS built only from `TABLE_NAME`, `_ROW_VALUES`, string literals and
#: `LOAD_BATCH_ROWS`, so the load still executes fixed text only (U8's `V26`) and every
#: value is still bound as a parameter. A full batch goes through the 1,000-row
#: statement; the remainder through the one-row statement. Measured at seed 7:
#: 53.0 s against 84.5 s row by row, with an identical `ORDER BY ALL` digest. Most
#: of those 53 s were DuckDB's failed `import pandas` per bound value; inside
#: `_absent_modules_fail_fast` the same load measured 5.65 s, same digest.
LOAD_BATCH_ROWS = 1_000
_ROW_VALUES = "(" + ", ".join("?" for _ in _DDL_COLUMNS) + ")"
_ROW_INSERT = f"INSERT INTO {TABLE_NAME} VALUES {_ROW_VALUES}"
_BATCH_INSERT = _ROW_INSERT + (", " + _ROW_VALUES) * (LOAD_BATCH_ROWS - 1)
_INSERT_STATEMENTS: tuple[str, ...] = (_BATCH_INSERT, _ROW_INSERT)


class WarehouseError(Exception):
    """Base for every fatal warehouse condition. Never caught broadly."""


class WarehouseSchemaDrift(WarehouseError):
    """The DDL and the column register disagree.

    Fatal at construction rather than at query time. The register is the
    provenance evidence for `VC-7`; a DDL that has drifted from it means the
    evidence describes a table that does not exist.
    """


def ddl() -> str:
    """The `CREATE TABLE` statement. No interpolation of caller-supplied text."""
    body = ",\n  ".join(f"{name} {kind}" for name, kind in _DDL_COLUMNS)
    return f"CREATE TABLE {TABLE_NAME} (\n  {body}\n)"


def _assert_ddl_matches_register() -> None:
    ddl_names = tuple(name for name, _ in _DDL_COLUMNS)
    if ddl_names != COLUMN_NAMES:
        raise WarehouseSchemaDrift(
            f"the DDL's columns {ddl_names} do not match the column register's "
            f"{COLUMN_NAMES}. The register is VC-7's provenance evidence and must "
            "describe the table that actually exists."
        )


@dataclass(frozen=True, slots=True)
class WarehouseSchemaDump:
    """What the ungoverned harness is allowed to learn about the schema.

    AN EXPLICIT WHITELIST, not a filtered dump (`D1`). The distinction matters:
    a filter removes what it knows to remove and passes anything new through, so
    a field added later leaks by default. This carries the table name, the column
    names and their SQL types - and nothing else. Notably NOT the register's
    `naming_convention_source`, which would tell the agent what each cryptic
    column means and dissolve the ambiguity the demonstration rests on.
    """

    table_name: str
    columns: tuple[tuple[str, str], ...]

    def as_create_table(self) -> str:
        """A `CREATE TABLE` rendering, which is how a payor DBA would show it."""
        body = ",\n  ".join(f"{name} {kind}" for name, kind in self.columns)
        return f"CREATE TABLE {self.table_name} (\n  {body}\n)"


def schema_dump() -> WarehouseSchemaDump:
    return WarehouseSchemaDump(table_name=TABLE_NAME, columns=_DDL_COLUMNS)


def _adjustment_type_code(
    line_status: ClaimStatusCode, group: AdjustmentGroupCode | None
) -> str | None:
    """`ADJ_TYP_CD`: a warehouse-local code whose meaning is in its VALUES.

    This is the column that most rewards the governed path and most misleads the
    ungoverned one. `D` and `P` are one character apart and mean opposite things
    about who owes the money.
    """
    if group is AdjustmentGroupCode.PATIENT_RESPONSIBILITY:
        return "P"
    if line_status is ClaimStatusCode.DENIED:
        return "D"
    if line_status is ClaimStatusCode.REVERSAL_OF_PREVIOUS_PAYMENT:
        return "R"
    return None


def flatten(world: GeneratedWorld) -> tuple[tuple[Any, ...], ...]:
    """Flatten the world into wide-table rows, in a FIXED order.

    Row order is claim order then service-line order, which is deterministic
    because both collections are tuples built in a deterministic sequence. The
    `WH_ROW_ID` surrogate key is the row's position, so the flattening is
    reproducible and a row can be named in a violation report.

    FRONT-END REJECTIONS PRODUCE NO ROWS, because a rejected claim was never
    adjudicated and has no service lines. That absence is precisely why the
    ungoverned agent cannot recover definition 1 from this table alone - the
    4,000-claim denominator it would need is not in here. Which is the point.
    """
    members = {member.member_identifier: member for member in world.members}
    claims: dict[str, ClaimRecord] = {
        claim.claim_identifier: claim for claim in world.claims
    }
    rows: list[tuple[Any, ...]] = []
    for line in world.claim_lines:
        claim = claims.get(line.claim_identifier)
        if claim is None:
            raise WarehouseError(
                f"claim line {line.claim_line_identifier} references unknown claim "
                f"{line.claim_identifier}; the world is not internally consistent "
                "and loading it would produce a warehouse that silently lost rows"
            )
        member = members.get(claim.member_identifier)
        if member is None:
            raise WarehouseError(
                f"claim {claim.claim_identifier} references unknown member "
                f"{claim.member_identifier}"
            )
        rows.append(
            (
                len(rows),
                claim.claim_identifier,
                line.service_line_number,
                member.member_identifier,
                member.plan_identifier,
                claim.provider_tax_identifier,
                claim.clp02_claim_status_code.value,
                line.carc,
                line.adjustment_group_code.value
                if line.adjustment_group_code is not None
                else None,
                line.service_date,
                claim.received_date,
                line.charge_amount,
                line.paid_amount,
                line.patient_responsibility_amount,
                claim.header_denied,
                line.procedure_code,
                _adjustment_type_code(
                    line.clp02_claim_status_code, line.adjustment_group_code
                ),
            )
        )
    return tuple(rows)


#: Optional modules DuckDB's parameter conversion tries to import. None is a
#: dependency of this project.
_OPTIONAL_CONVERSION_MODULES: tuple[str, ...] = ("pandas",)


@contextlib.contextmanager
def _absent_modules_fail_fast(names: tuple[str, ...]) -> Iterator[None]:
    """For the scope's duration, make each ABSENT module's import fail at once.

    DuckDB 1.5.5 tries `import pandas` twice for every bound value, and a failed
    import is not cached: each attempt stats every `sys.path` entry. Measured on the
    default world, that is about 48 s of a 53.6 s load, with the load itself taking
    5.6 s. A `None` entry in `sys.modules` makes that import raise `ImportError`
    immediately, which DuckDB already treats as "pandas is not installed", so the
    loaded rows are the same (`test_warehouse.py` compares them with the one-row
    route, loaded with DuckDB's import behaviour untouched).

    Only a module that cannot be found is blocked, and only an entry this scope
    added is removed on exit, on every exit path, so `sys.modules` is left exactly
    as it was found. Nothing happens at import time.
    """
    blocked = [
        name
        for name in names
        if name not in sys.modules and importlib.util.find_spec(name) is None
    ]
    for name in blocked:
        sys.modules[name] = None  # type: ignore[assignment]
    try:
        yield
    finally:
        for name in blocked:
            if name in sys.modules and sys.modules[name] is None:
                del sys.modules[name]


class ClaimWarehouse:
    """Builds the DuckDB file and hands out the two kinds of connection."""

    def __init__(self, path: Path) -> None:
        _assert_ddl_matches_register()
        self._path = path

    @property
    def path(self) -> Path:
        return self._path

    def load(self, world: GeneratedWorld) -> int:
        """Create the table and load the world. Returns the row count.

        THE LOAD IS PARAMETERISED. Every value goes through `executemany`'s
        placeholders; no row value is ever formatted into the SQL text. The data
        is synthetic, so this is not guarding against a hostile value - it is
        guarding against a date or an identifier containing a quote and silently
        corrupting the load, and it keeps the one-way rule ("governed SQL is
        built with parameter binding") true everywhere rather than only where it
        obviously matters.

        THE LOAD IS BATCHED, WITH TWO FIXED STATEMENTS: full batches of
        `LOAD_BATCH_ROWS` rows through `_BATCH_INSERT`, the remainder one row at a
        time through `_ROW_INSERT`. The rows are sliced, never `itertools.batched`,
        which is Python 3.12 and later (`NFR10.1`).
        """
        import duckdb

        rows = flatten(world)
        full = len(rows) - len(rows) % LOAD_BATCH_ROWS
        parameter_sets: dict[str, list[list[Any]]] = {
            _BATCH_INSERT: [
                [
                    value
                    for row in rows[start : start + LOAD_BATCH_ROWS]
                    for value in row
                ]
                for start in range(0, full, LOAD_BATCH_ROWS)
            ],
            _ROW_INSERT: [list(row) for row in rows[full:]],
        }
        self._path.parent.mkdir(parents=True, exist_ok=True)
        if self._path.exists():
            # A stale file would be appended to, doubling every count while the
            # load reported success.
            self._path.unlink()
        connection = duckdb.connect(str(self._path))
        try:
            connection.execute(ddl())
            with _absent_modules_fail_fast(_OPTIONAL_CONVERSION_MODULES):
                for statement in _INSERT_STATEMENTS:  # a for over a module tuple
                    if parameter_sets[statement]:
                        connection.executemany(statement, parameter_sets[statement])
            loaded = connection.execute(
                f"SELECT count(*) FROM {TABLE_NAME}"  # noqa: S608 - fixed identifier
            ).fetchone()
            if loaded is None or loaded[0] != len(rows):
                raise WarehouseError(
                    f"loaded {loaded[0] if loaded else 'no'} rows but flattened "
                    f"{len(rows)}; the warehouse does not match the world"
                )
        finally:
            connection.close()
        return len(rows)

    def open_confined_connection(self) -> duckdb.DuckDBPyConnection:
        """The UNGOVERNED harness's connection: read-only AND confined.

        Both mechanisms, applied in `D4`'s order. See the module docstring for
        why neither alone is enough.
        """
        import duckdb

        if not self._path.exists():
            raise WarehouseError(
                f"{self._path}: the warehouse does not exist. A read-only "
                "connection cannot create it, and DuckDB would fail with a less "
                "obvious message."
            )
        connection = duckdb.connect(str(self._path), read_only=True)
        try:
            for name, value in CONFINEMENT_SETTINGS:
                # Setting names and values come from this module's own tuple of
                # literals, never from a caller, so the interpolation here cannot
                # carry model-supplied text. DuckDB does not accept placeholders
                # in SET statements.
                connection.execute(f"SET {name} = {value}")  # noqa: S608
        except Exception:
            # A connection that failed part-way through confinement is MORE
            # dangerous than no connection: it is open, usable, and missing an
            # unknown subset of its restrictions. Close it before re-raising.
            connection.close()
            raise
        return connection

    def open_governed_connection(self) -> duckdb.DuckDBPyConnection:
        """The governed executor's connection: writable, for temporary views.

        Deliberately NOT read-only. The compiler creates temp views from typed
        metric requests and never executes model-authored text.
        """
        import duckdb

        if not self._path.exists():
            raise WarehouseError(f"{self._path}: the warehouse does not exist")
        return duckdb.connect(str(self._path))
