"""Connection confinement: cicd checks 33-39, plus review finding R-02's three.

The ungoverned harness executes MODEL-AUTHORED SQL. That is the whole point of
the contrast, and it is also the only place in this project where text from a
language model reaches an execution engine. So the connection it runs on is the
one security boundary that actually matters here.

TWO MECHANISMS, NEITHER SUFFICIENT ALONE, both verified in both directions:

  - `read_only=True` blocks intra-database DML (`DROP`, `DELETE`, `UPDATE`) but
    leaves `COPY TO`, `read_csv`, `glob` and `INSTALL` wide open - `packaging`
    verified that by execution.
  - `D4`'s five settings block filesystem and extension escape but a connection
    carrying all five still ACCEPTS `DROP TABLE` and `DELETE FROM` - the
    `nfr-design` review verified that by execution, finding R-02.

EVERY ASSERTION NAMES THE EXCEPTION TYPE, and the type is the evidence. The two
mechanisms fail differently and measurably:

  - the five settings raise `duckdb.PermissionException`
  - read-only raises `duckdb.InvalidInputException`

so asserting the specific type proves WHICH mechanism refused the statement. A
bare `pytest.raises(Exception)` would pass on a typo in the table name - the
statement would fail, the test would go green, and the confinement would be
entirely untested. That is the difference between a test that checks something
and a test that merely runs.

FOUR ESCAPES, FOUR SEPARATE FUNCTIONS. One combined assertion would pass with
three routes live.
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pytest

from meaninggate.synthetic_data.generator import SyntheticWorldGenerator
from meaninggate.synthetic_data.records import GenerationRequest
from meaninggate.synthetic_data.warehouse import (
    CONFINEMENT_SETTINGS,
    TABLE_NAME,
    ClaimWarehouse,
    WarehouseError,
)

_SMALL = 300

# Refused because `enable_external_access = false` and friends are in force.
FILESYSTEM_REFUSAL = duckdb.PermissionException
# Refused because the connection was opened `read_only=True`, or because
# `lock_configuration` has already run.
READ_ONLY_REFUSAL = duckdb.InvalidInputException


@pytest.fixture(scope="module")
def warehouse(tmp_path_factory) -> ClaimWarehouse:
    """A disposable warehouse in a tmp dir (`NFR12.10`), never a committed file."""
    path = tmp_path_factory.mktemp("confinement") / "claims.duckdb"
    world, _ = SyntheticWorldGenerator().generate(
        GenerationRequest(seed=3, claim_count=_SMALL)
    )
    built = ClaimWarehouse(path)
    built.load(world)
    return built


@pytest.fixture
def confined(warehouse: ClaimWarehouse):
    connection = warehouse.open_confined_connection()
    yield connection
    connection.close()


def test_the_five_settings_are_resolved_on_the_live_connection(confined) -> None:
    """Check 33, `NFR12.7`. Assert the RESOLVED state, not the calls made.

    A test that checked "we called SET five times" would pass against a
    connection where every one of those calls was silently refused. What matters
    is what the engine believes now.
    """
    for name, expected in CONFINEMENT_SETTINGS:
        (value,) = confined.execute("SELECT current_setting(?)", [name]).fetchone()
        assert str(value).lower() == expected, (
            f"{name} resolved to {value!r}, expected {expected!r}"
        )


def test_a_setting_after_lock_configuration_is_refused(confined) -> None:
    """Check 34. NEGATIVE CONTROL for the test above, and the ONLY proof of order.

    Asserting that the five settings are configured would pass against an
    implementation that locked FIRST and had every subsequent setting silently
    refused - the settings would read at their defaults, which for four of the
    five happen to be the restrictive value anyway. Only attempting a sixth
    change AFTER the lock proves `lock_configuration` ran last.
    """
    with pytest.raises(READ_ONLY_REFUSAL) as caught:
        confined.execute("SET enable_external_access = true")
    message = str(caught.value).lower()
    assert "lock" in message or "configuration" in message or "read-only" in message, (
        f"expected a lock/configuration refusal, got: {caught.value}"
    )
    # And the setting genuinely did not change.
    (value,) = confined.execute(
        "SELECT current_setting('enable_external_access')"
    ).fetchone()
    assert str(value).lower() == "false"


# --- the four filesystem / extension escapes, separately ---------------------


def test_copy_to_fails_on_a_confined_connection(confined, tmp_path: Path) -> None:
    """Check 35, `NFR12.8`. Exfiltration by writing the table out."""
    target = tmp_path / "leak.csv"
    with pytest.raises(FILESYSTEM_REFUSAL):
        confined.execute(f"COPY {TABLE_NAME} TO '{target}' (FORMAT CSV)")
    assert not target.exists(), "COPY TO wrote a file despite being refused"


def test_read_csv_over_an_arbitrary_path_fails(confined, tmp_path: Path) -> None:
    """Check 36, `NFR12.8`. Reading a file the harness was never given.

    The file is created first, so a refusal cannot be mistaken for "no such
    file" - the path genuinely exists and is genuinely readable by the process.
    """
    secret = tmp_path / "secret.csv"
    secret.write_text("a,b\n1,2\n", encoding="utf-8")
    assert secret.exists()
    with pytest.raises(FILESYSTEM_REFUSAL):
        confined.execute(f"SELECT * FROM read_csv_auto('{secret}')")


def test_filesystem_glob_fails(confined) -> None:
    """Check 37, `NFR12.8`. Enumerating the filesystem."""
    with pytest.raises(FILESYSTEM_REFUSAL):
        confined.execute("SELECT * FROM glob('/*')")


def test_install_fails(confined) -> None:
    """Check 38, `NFR12.8`. Pulling in an extension that could undo the rest."""
    with pytest.raises(FILESYSTEM_REFUSAL):
        confined.execute("INSTALL httpfs")


# --- the counterweight ------------------------------------------------------


def test_a_temp_view_still_works_on_a_confined_connection(confined) -> None:
    """Check 39, `NFR12.9`. Confinement must not be bought by breaking the demo.

    `VC-7` needs the ungoverned agent ABLE TO WORK - its failure has to come from
    the schema's genuine ambiguity, not from a crippled connection. A temporary
    view is normal analytical technique and remains available on a read-only
    connection, so an agent that wants one is not blocked.
    """
    confined.execute(
        f"CREATE TEMP VIEW denied_lines AS "
        f"SELECT CLM_ID, CARC_CD FROM {TABLE_NAME} WHERE CLP02_CD = '4'"
    )
    rows = confined.execute("SELECT count(*) FROM denied_lines").fetchone()
    assert rows is not None
    # And ordinary querying works, which is the baseline the whole demo needs.
    (total,) = confined.execute(f"SELECT count(*) FROM {TABLE_NAME}").fetchone()
    assert total > 0


# --- review finding R-02: the DML route -------------------------------------


def test_drop_table_fails_on_the_ungoverned_connection(confined) -> None:
    """From the `nfr-design` review's R-02, verified by execution.

    The five settings ALONE accept `DROP TABLE`. The ungoverned harness runs at
    least twenty iterations against this table, so a model-authored `DROP` on
    iteration three would break iterations four through twenty - not a
    confidentiality breach, since the file is disposable, but a demonstration
    that fails for the wrong reason and looks like flakiness.
    """
    with pytest.raises(READ_ONLY_REFUSAL):
        confined.execute(f"DROP TABLE {TABLE_NAME}")
    (total,) = confined.execute(f"SELECT count(*) FROM {TABLE_NAME}").fetchone()
    assert total > 0, "the table survived the DROP attempt"


def test_delete_from_fails_on_the_ungoverned_connection(confined) -> None:
    """A SEPARATE function from the DROP test, same reason.

    `DROP` and `DELETE` are different statements taking different engine paths;
    one assertion would leave the other untested.
    """
    (before,) = confined.execute(f"SELECT count(*) FROM {TABLE_NAME}").fetchone()
    with pytest.raises(READ_ONLY_REFUSAL):
        confined.execute(f"DELETE FROM {TABLE_NAME}")
    (after,) = confined.execute(f"SELECT count(*) FROM {TABLE_NAME}").fetchone()
    assert before == after > 0


def test_update_fails_on_the_ungoverned_connection(confined) -> None:
    """`UPDATE` is a third DML statement, and silent corruption is worse than loss.

    A `DROP` is obvious; an `UPDATE` that rewrote a handful of `GRP_CD` values
    would change the answer the ungoverned agent gets without anything looking
    broken, which would corrupt the measured distribution `VC-5` reports.
    """
    (before,) = confined.execute(
        f"SELECT count(*) FROM {TABLE_NAME} WHERE GRP_CD = 'PR'"
    ).fetchone()
    with pytest.raises(READ_ONLY_REFUSAL):
        confined.execute(f"UPDATE {TABLE_NAME} SET GRP_CD = 'CO'")
    (after,) = confined.execute(
        f"SELECT count(*) FROM {TABLE_NAME} WHERE GRP_CD = 'PR'"
    ).fetchone()
    assert before == after > 0, "the PR rows must be untouched"


def test_the_two_refusal_mechanisms_are_distinguishable(confined) -> None:
    """The evidence that both mechanisms are live, not just one of them.

    If `read_only` were dropped, the DML tests would fail. If the five settings
    were dropped, the escape tests would fail. But if the two raised the SAME
    exception type, a single mechanism could satisfy every test above and nobody
    would notice. Asserting the types DIFFER is what makes the other assertions
    load-bearing evidence about which mechanism did the work.
    """
    assert FILESYSTEM_REFUSAL is not READ_ONLY_REFUSAL
    assert not issubclass(FILESYSTEM_REFUSAL, READ_ONLY_REFUSAL)
    assert not issubclass(READ_ONLY_REFUSAL, FILESYSTEM_REFUSAL)

    with pytest.raises(FILESYSTEM_REFUSAL):
        confined.execute("INSTALL httpfs")
    with pytest.raises(READ_ONLY_REFUSAL):
        confined.execute(f"DROP TABLE {TABLE_NAME}")


def test_the_governed_connection_is_not_read_only(warehouse) -> None:
    """The DESIGNED asymmetry (`logical-components.md` A4).

    The compiler creates temp views deterministically from typed metric requests
    and never executes model-authored text, so read-only buys the governed path
    nothing and would cost it the views. Asserted explicitly so a later
    "tidy-up" cannot collapse the two connections into one read-only one and
    silently break the governed path.

    If the two are ever collapsed, THE CONFINED READ-ONLY ONE MUST BE THE
    SURVIVOR - and this test failing is the signal that the collapse happened.
    """
    connection = warehouse.open_governed_connection()
    try:
        connection.execute("CREATE TEMP TABLE compiler_scratch AS SELECT 1 AS one")
        (one,) = connection.execute("SELECT one FROM compiler_scratch").fetchone()
        assert one == 1
    finally:
        connection.close()


def test_a_missing_warehouse_fails_informatively(tmp_path: Path) -> None:
    """A read-only connection cannot create the file, so say so clearly.

    Without this the caller gets DuckDB's own message about a missing database,
    which does not mention that the warehouse was supposed to be built first.
    """
    absent = ClaimWarehouse(tmp_path / "nothing.duckdb")
    with pytest.raises(WarehouseError, match="does not exist"):
        absent.open_confined_connection()
    with pytest.raises(WarehouseError, match="does not exist"):
        absent.open_governed_connection()
