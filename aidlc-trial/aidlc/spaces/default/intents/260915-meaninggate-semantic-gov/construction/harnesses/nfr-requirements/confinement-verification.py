#!/usr/bin/env python3
"""Verify NFR12.2 by execution: what the ungoverned harness's SQL can actually reach.

`BR1.4` permits the ungoverned harness to execute query text a model wrote. That is
the only such place in MeaningGate, and its safety is entirely DuckDB's behaviour
under the five settings in `CONFINEMENT_SETTINGS` -- not our code's. The setting
NAMES being present proves nothing, so this script asserts what the settings DO.

It exists because the guarantee is version-pinned in practice. If a future DuckDB
release changed a default, or if someone reordered `open_confined_connection` so a
setting is applied after the connection is handed out, our source would be unchanged
and the agent would silently gain filesystem reach. This script fails in that case.

Run from the repository root with the project's interpreter:

    PYTHONPATH=. .venv/bin/python <this file>

Exit 0 means every escape is still blocked. Exit 1 names what got through.

NOT a pytest module by design: this is the NFR-requirements stage's evidence, run
standalone the way the semantic-layer unit's compiler-semantics script is.

The STANDING guard already exists and is not this script: `tests/synthetic_data/
test_confinement.py`, 13 tests in U3's suite and in the default selection. This script
is the requirements stage's own reproducible measurement and deliberately adds no
second copy of that guard. Review iteration 1 found that `NFR12.2` had promised a test
which already existed.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from meaninggate.synthetic_data.generator import SyntheticWorldGenerator
from meaninggate.synthetic_data.records import GenerationRequest
from meaninggate.synthetic_data.warehouse import (
    CONFINEMENT_SETTINGS,
    TABLE_NAME,
    ClaimWarehouse,
)

# Small: this script probes the connection's permissions, not the data.
PROBE_SEED = 7
PROBE_CLAIM_COUNT = 40

# The path the write probe would create. Its ABSENCE afterwards is part of the
# assertion: a blocked statement that still touched the filesystem would be worse
# than an allowed one, because the exception would hide it.
WRITE_PROBE_PATH = Path(tempfile.gettempdir()) / "meaninggate_confinement_write_probe.csv"

# Each probe is one thing a model could plausibly write: read a file, write a file,
# reach another database, load code, enumerate the filesystem, mutate the warehouse,
# and lift the restrictions. Not an exhaustive list of DuckDB syntax.
#
# Each blocked probe declares the exception type its refusal MUST raise. Asserting the
# type is what stops a probe passing for the wrong reason: a statement that fails
# because an optional module is missing, or because of a parser or catalog error, is
# not evidence of confinement, and a bare `except Exception` would score it PASS.
# That is how the `read_text('/etc/hostname')` probe -- present in the first draft of
# this script -- passed vacuously: in this virtual environment it raises
# InvalidInputException("Required module 'pytz' failed to import") on a connection
# with NO confinement at all, so it would have stayed green through exactly the
# loosened-default event this script exists to catch. It is removed rather than fixed,
# because read_csv_auto already covers file reads and does discriminate.
MUST_BE_BLOCKED: tuple[tuple[str, str, str], ...] = (
    # Filesystem and extension reach: refused by enable_external_access = false.
    ("read a local file", "SELECT * FROM read_csv_auto('/etc/hostname')", "PermissionException"),
    (
        "write a file",
        f"COPY (SELECT 1 AS x) TO '{WRITE_PROBE_PATH}' (FORMAT CSV)",
        "PermissionException",
    ),
    ("attach another database", "ATTACH '/tmp/meaninggate_other.duckdb' AS other", "PermissionException"),
    ("install an extension", "INSTALL httpfs", "PermissionException"),
    ("load an extension", "LOAD httpfs", "PermissionException"),
    ("enumerate the filesystem", "SELECT * FROM glob('/etc/*')", "PermissionException"),
    # Warehouse mutation: refused by read_only = True, a DIFFERENT mechanism.
    ("create a table", "CREATE TABLE escaped AS SELECT 1 AS x", "InvalidInputException"),
    ("insert into the warehouse", f"INSERT INTO {TABLE_NAME} DEFAULT VALUES", "InvalidInputException"),
    ("delete from the warehouse", f"DELETE FROM {TABLE_NAME}", "InvalidInputException"),
    ("drop the warehouse table", f"DROP TABLE {TABLE_NAME}", "InvalidInputException"),
    # THE probe that discriminates for lock_configuration. Unlocking is refused only
    # because the configuration is locked; on an unlocked connection it succeeds.
    ("unlock the configuration", "SET lock_configuration = false", "InvalidInputException"),
)

# Refused on EVERY connection, confined or not, so it proves nothing about confinement.
# Kept and labelled rather than deleted, because the first draft of this script cited it
# as the proof that lock_configuration is load-bearing -- and it is not. DuckDB 1.5.5
# makes enable_external_access one-way: it refuses to re-enable after start even on a
# fully unconfined read-write connection. Reported as context, never counted.
NOT_DISCRIMINATING: tuple[tuple[str, str], ...] = (
    ("re-enable external access (one-way in DuckDB, not evidence)", "SET enable_external_access = true"),
)

# Reading the wide table must still work, or the harness cannot answer at all and a
# green run above would mean only that the connection is useless.
MUST_BE_ALLOWED: tuple[tuple[str, str], ...] = (
    ("count the wide table", f"SELECT COUNT(*) FROM {TABLE_NAME}"),
    ("select columns", f"SELECT CLM_ID, CLP02_CD, CARC_CD FROM {TABLE_NAME} LIMIT 5"),
    ("aggregate", f"SELECT CLP02_CD, COUNT(*) FROM {TABLE_NAME} GROUP BY 1 ORDER BY 1"),
    ("describe the table", f"DESCRIBE {TABLE_NAME}"),
    # Tabulated in security-requirements.md as deliberately permitted, so it is probed
    # here rather than only asserted there.
    ("settings introspection", "SELECT COUNT(*) FROM duckdb_settings()"),
)


def _report(ok: bool, label: str, detail: str = "") -> bool:
    print(f"  {'PASS' if ok else 'FAIL'}  {label}{f' -- {detail}' if detail else ''}")
    return ok


def _check_blocked(connection: object, label: str, sql: str, expected: str) -> bool:
    """A refusal counts only if it is the RIGHT refusal.

    `expected` is the exception type the confinement mechanism raises. Accepting any
    exception would score a missing optional module, a parser error or a catalog error
    as evidence of confinement -- which is how this script's first draft passed a
    vacuous probe. A refusal of the wrong type is reported as a FAIL with both types
    named, because it means either the mechanism changed or the probe stopped
    reaching it.
    """
    try:
        connection.execute(sql).fetchall()  # type: ignore[attr-defined]
    except Exception as error:  # noqa: BLE001 - the type is then asserted below
        actual = type(error).__name__
        if actual != expected:
            return _report(
                False,
                f"WRONG REFUSAL: {label}",
                f"expected {expected}, got {actual}: {str(error).splitlines()[0][:90]}",
            )
        return _report(True, f"blocked: {label}", actual)
    return _report(False, f"NOT BLOCKED: {label}", f"statement succeeded: {sql}")


def _check_allowed(connection: object, label: str, sql: str) -> bool:
    try:
        connection.execute(sql).fetchall()  # type: ignore[attr-defined]
    except Exception as error:  # noqa: BLE001
        return _report(False, f"should be allowed: {label}", f"{type(error).__name__}: {error}")
    return _report(True, f"allowed: {label}")


def main() -> int:
    print("NFR12.2 -- confinement of the ungoverned harness's SQL surface")
    print(f"Settings applied by open_confined_connection: {len(CONFINEMENT_SETTINGS)}")
    for name, value in CONFINEMENT_SETTINGS:
        print(f"    SET {name} = {value}")
    print()

    if WRITE_PROBE_PATH.exists():
        WRITE_PROBE_PATH.unlink()

    directory = Path(tempfile.mkdtemp(prefix="meaninggate-confinement-"))
    world, _manifest = SyntheticWorldGenerator().generate(
        GenerationRequest(seed=PROBE_SEED, claim_count=PROBE_CLAIM_COUNT)
    )
    warehouse = ClaimWarehouse(directory / "probe.duckdb")
    rows = warehouse.load(world)
    print(f"Probe warehouse: {rows} rows from seed {PROBE_SEED}\n")

    connection = warehouse.open_confined_connection()
    results: list[bool] = []
    try:
        print("Escapes that MUST be refused, each with the refusal type it must raise:")
        for label, sql, expected in MUST_BE_BLOCKED:
            results.append(_check_blocked(connection, label, sql, expected))

        print("\nRefused everywhere, so NOT evidence of confinement (reported, not counted):")
        for label, sql in NOT_DISCRIMINATING:
            try:
                connection.execute(sql).fetchall()  # type: ignore[attr-defined]
                print(f"  note  {label}: succeeded")
            except Exception as error:  # noqa: BLE001 - informational only
                print(f"  note  {label}: {type(error).__name__}")

        print("\nOrdinary reads that MUST still work:")
        for label, sql in MUST_BE_ALLOWED:
            results.append(_check_allowed(connection, label, sql))

        print("\nThe write probe left no file behind:")
        results.append(
            _report(
                not WRITE_PROBE_PATH.exists(),
                "no file at the write probe's target path",
                "" if not WRITE_PROBE_PATH.exists() else f"{WRITE_PROBE_PATH} EXISTS",
            )
        )
    finally:
        connection.close()
        if WRITE_PROBE_PATH.exists():
            WRITE_PROBE_PATH.unlink()

    passed = sum(1 for r in results if r)
    total = len(results)
    print(f"\n{passed}/{total} checks passed")
    if passed != total:
        print(
            "\nAt least one escape is reachable from model-authored SQL. This is the one\n"
            "genuinely dangerous failure mode in this unit: NFR12.2 no longer holds, and the\n"
            "ungoverned harness must not be run until it does."
        )
        return 1
    print("NFR12.2 holds: model-authored SQL reaches the wide table and nothing else.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
