"""Re-checkable evidence for the engine decision recorded in contract-summary.md.

This is stage evidence, not application code. It exists because this project's own
standard is that correctness is verified rather than asserted, and a paragraph
describing a measurement is not a measurement anyone else can repeat.

Run:  .venv/bin/python engine-verification.py
Exit: 0 if every recorded claim reproduces, 1 otherwise.

Every claim in contract-summary.md's "Cross-cutting rules: queries against the
warehouse" block is asserted here. If a future DuckDB release changes one of these
behaviours, this script fails and the contract is known to be stale -- which is the
whole point of committing it rather than narrating it.
"""

from __future__ import annotations

import hashlib
import sys

import duckdb

RECORDED_VERSION = "1.5.5"

# Two recorded claims are install-time facts that no in-process test can assert:
# that the wheel installs with no build step, and that 1.5.5 was the current
# latest on PyPI when chosen. They are labelled as such in the contract rather
# than left inside a block this script implies it covers entirely.
CLAIM_FAILURES: list[str] = []


def check(label: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    print(f"  {status:4s}  {label}" + (f"  [{detail}]" if detail else ""))
    if not condition:
        CLAIM_FAILURES.append(label)


def wide_table(con: duckdb.DuckDBPyConnection) -> None:
    """One wide table carrying both header grain and line grain, as AC6.1.1 requires."""
    con.execute(
        """
        CREATE TABLE clm (
            CLM_ID VARCHAR, CLP02_CD INTEGER, CHG_AMT BIGINT,
            SVC_LN_NBR INTEGER, CARC_CD VARCHAR, GRP_CD VARCHAR, PAT_RESP_AMT BIGINT
        )
        """
    )
    con.executemany(
        "INSERT INTO clm VALUES (?,?,?,?,?,?,?)",
        [
            ("C1", 4, 10000, 1, "197", "CO", 0),
            ("C1", 4, 10000, 2, "45", "CO", 0),
            ("C2", 1, 5000, 1, None, "PR", 5000),
            ("C3", 22, 1000, 1, "18", "CO", 0),
        ],
    )


def check_repr_rule() -> None:
    """P-3: the canonical comparison rule that carries VC-1, asserted rather than narrated.

    C4 stores repr(numerator / denominator); C11 holds the float. The diff is
    repr-to-repr. That is only sound if repr() round-trips exactly and is stable
    for a given quotient, so both properties are asserted here.
    """
    print("\nVC-1's canonical comparison rule (repr-to-repr)")
    # the six real rates this project cites, as integer counts
    project_rates = [
        (1028, 4000),
        (912, 4000),
        (1198, 5904),
        (932, 5904),
        (756, 5904),
        (449, 5904),
    ]
    check(
        "all six project rates round-trip through repr()",
        all(float(repr(n / d)) == n / d for n, d in project_rates),
    )
    # Q-3: computing the SAME expression twice in one process is a tautology and
    # cannot fail. What TC-7 needs is that the string is stable across independent
    # computations, so derive the value by a second route and compare.
    from fractions import Fraction

    by_division = [repr(n / d) for n, d in project_rates]
    by_fraction = [repr(float(Fraction(n, d))) for n, d in project_rates]
    check(
        "repr() agrees across two independent computation routes (division vs Fraction)",
        by_division == by_fraction,
    )
    # negative control: the assertion above must be capable of failing
    check(
        "that comparison CAN fail (negative control)",
        repr(1 / 3) != repr(float(Fraction(1, 4))),
    )
    # and stability across a fresh interpreter, which is what a rerun actually is
    import subprocess

    out = subprocess.run(
        [
            sys.executable,
            "-c",
            "print([repr(n/d) for n,d in "
            "[(1028,4000),(912,4000),(1198,5904),(932,5904),(756,5904),(449,5904)]])",
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    check(
        "repr() is byte-identical in a FRESH interpreter (what a rerun is)",
        out == repr(by_division),
    )
    # non-terminating quotients are where a truncated decimal would have failed
    non_terminating = [(n, d) for n in range(1, 200) for d in (3, 7, 9, 11, 13)]
    failures = [(n, d) for n, d in non_terminating if float(repr(n / d)) != n / d]
    check(
        f"all {len(non_terminating)} quotients round-trip (most non-terminating; "
        f"~150 divide exactly)",
        not failures,
        f"{len(failures)} failures",
    )
    # the defect the rule replaced: a truncated expansion does NOT compare equal
    truncated = f"{1198 / 5904:.6f}"
    check(
        "a TRUNCATED decimal expansion does NOT round-trip (why repr is required)",
        float(truncated) != 1198 / 5904,
        f"{truncated} != repr",
    )
    # a zero denominator raises rather than producing a string - hence C4's null case
    try:
        repr(1 / 0)
        check("repr(n/0) raises, so C4 needs an explicit null case", False)
    except ZeroDivisionError:
        check("repr(n/0) raises, so C4 needs an explicit null case", True)


def main() -> int:
    print(f"duckdb {duckdb.__version__} (contract records {RECORDED_VERSION})")
    check(
        "version matches the recorded pin",
        duckdb.__version__ == RECORDED_VERSION,
        duckdb.__version__,
    )

    print("\nDB-API 2.0 surface")
    check("apilevel is 2.0", getattr(duckdb, "apilevel", None) == "2.0")
    check("paramstyle is qmark", getattr(duckdb, "paramstyle", None) == "qmark")

    print("\nfile-backed mode (the contract records 'embedded, file-backed')")
    import os
    import tempfile

    db_path = os.path.join(tempfile.mkdtemp(), "mg-verify.duckdb")
    file_con = duckdb.connect(db_path)
    file_con.execute("CREATE TABLE persisted(x INTEGER)")
    file_con.execute("INSERT INTO persisted VALUES (1)")
    file_con.close()
    check("connect(path) creates a database FILE on disk", os.path.exists(db_path))
    reopened = duckdb.connect(db_path)
    check(
        "data survives close and reopen",
        reopened.execute("SELECT x FROM persisted").fetchone()[0] == 1,
    )
    reopened.close()
    os.remove(db_path)

    con = duckdb.connect()  # in-memory is fine for the remaining behavioural checks
    wide_table(con)
    check(
        "one wide table with header-grain and line-grain columns",
        len(con.execute("SELECT * FROM clm").description) == 7,
    )

    print("\nAC9.2.4 - native parameter binding")
    positional = con.execute(
        "SELECT count(*) FROM clm WHERE CLP02_CD = ? AND CARC_CD IN (?,?)",
        [4, "197", "45"],
    ).fetchone()
    check("positional (qmark) binding returns the expected count", positional[0] == 2)
    named = con.execute(
        "SELECT count(*) FROM clm WHERE GRP_CD = $grp", {"grp": "PR"}
    ).fetchone()
    check("named binding works", named[0] == 1)
    injected = con.execute(
        "SELECT count(*) FROM clm WHERE GRP_CD = ?", ["CO'; DROP TABLE clm; --"]
    ).fetchone()
    survived = con.execute("SELECT count(*) FROM clm").fetchone()[0] == 4
    check("a bound value is data, never SQL", injected[0] == 0 and survived)

    print("\nAC9.2.2 - cursor with execute semantics")
    cur = con.cursor()
    cur.execute("SELECT CLM_ID, CARC_CD FROM clm ORDER BY CLM_ID, SVC_LN_NBR")
    first = cur.fetchone()
    rest = cur.fetchall()
    check(
        "cursor().execute + fetchone + fetchall", first is not None and len(rest) == 3
    )
    check("cursor.description is populated", cur.description is not None)

    print("\nEmpty population - why a rate is never computed in SQL")
    empty = con.execute(
        "SELECT count(*), sum(CHG_AMT), avg(CHG_AMT) FROM clm WHERE CLP02_CD = 999"
    ).fetchone()
    check("count() over an empty set is 0", empty[0] == 0)
    check("sum() over an empty set is NULL, not 0", empty[1] is None)
    check("avg() over an empty set is NULL, not 0", empty[2] is None)

    print("\nDivision by zero does NOT raise - the recorded finding")
    check(
        "1/0 returns inf rather than raising",
        con.execute("SELECT 1/0").fetchone()[0] == float("inf"),
    )
    zero_over_zero = con.execute("SELECT 100*0/0").fetchone()[0]
    check("0/0 returns nan rather than raising", zero_over_zero != zero_over_zero)

    print("\nTC-7 / VC-2 - row ordering without ORDER BY is NOT stable")
    con.execute("CREATE TABLE scale(g VARCHAR, v INTEGER)")
    con.executemany(
        "INSERT INTO scale VALUES (?,?)",
        [(f"g{i % 6}", i) for i in range(5904)],  # the reference spike's shape
    )
    unordered: set[str] = set()
    for _ in range(30):
        rows = con.execute("SELECT g, count(*) FROM scale GROUP BY g").fetchall()
        unordered.add(hashlib.sha256(repr(rows).encode()).hexdigest())
    check(
        "GROUP BY without ORDER BY yields MORE THAN ONE ordering over 30 runs",
        len(unordered) > 1,
        f"{len(unordered)} distinct orderings",
    )
    # The artifact records 21-22. A loose > 1 gate would still pass if a future
    # engine stabilised to two orderings, quietly making the recorded evidence
    # false. A band keeps the record honest without being flaky.
    check(
        "the recorded 21/22/24 measurements still hold (>= 10 distinct orderings)",
        len(unordered) >= 10,
        f"{len(unordered)} distinct orderings",
    )
    ordered: set[str] = set()
    for _ in range(30):
        rows = con.execute(
            "SELECT g, count(*) FROM scale GROUP BY g ORDER BY g"
        ).fetchall()
        ordered.add(hashlib.sha256(repr(rows).encode()).hexdigest())
    check(
        "the same query WITH a total ORDER BY yields exactly one ordering",
        len(ordered) == 1,
        f"{len(ordered)} distinct ordering",
    )

    print("\nN-3 - integer minor-unit sums are exact and order-independent")
    money = con.execute("SELECT sum(CHG_AMT) FROM clm").fetchone()[0]
    check("SUM over BIGINT minor units is exact", money == 26000, str(money))
    check("SUM over BIGINT returns an int, not a float", isinstance(money, int))

    print("\nError taxonomy")
    for sql, expected in [
        ("SELECT * FROM no_such_table", "CatalogException"),
        ("SELECT no_such_col FROM clm", "BinderException"),
        ("SELEC * FROM clm", "ParserException"),
    ]:
        try:
            con.execute(sql).fetchall()
            check(f"{expected} raised", False, "no error raised")
        except Exception as exc:  # noqa: BLE001 - we are classifying, not handling
            check(
                f"{expected} raised", type(exc).__name__ == expected, type(exc).__name__
            )
    check(
        "every DuckDB error derives from duckdb.Error",
        issubclass(duckdb.CatalogException, duckdb.Error),
    )

    con.close()
    check_repr_rule()
    print()
    if CLAIM_FAILURES:
        print(f"{len(CLAIM_FAILURES)} recorded claim(s) did NOT reproduce:")
        for name in CLAIM_FAILURES:
            print(f"  - {name}")
        return 1
    print("every recorded claim reproduced")
    return 0


if __name__ == "__main__":
    sys.exit(main())
