"""Re-checkable evidence for the decisions in this unit's NFR Requirements pass.

Companion to inception/contract-design/engine-verification.py, and written for the
same reason: this project's standard is that a verification claim is unproven until
the evidence is reproduced. An earlier draft of tech-stack-decisions.md asserted six
verifications with no reproduction path, which the adversarial review correctly
called out -- the strongest claim in it (pyshacl validating in both directions) was
reproducible only because a scratch /tmp directory happened to survive.

Run:  .venv/bin/python stack-verification.py
Exit: 0 if every recorded claim reproduces, 1 otherwise.

Covers:
  * the mandated libraries work, and the validation gate bites in BOTH directions
  * the ungoverned harness's SQL confinement, including the reach a plain
    read-only connection does NOT block
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile

import duckdb
import pyshacl
import rdflib

EXPECTED = {
    "duckdb": "1.5.5",
    "rdflib": "7.6.0",
    "pyshacl": "0.40.1",
}
FAILURES: list[str] = []


def check(label: str, condition: bool, detail: str = "") -> None:
    print(
        f"  {'PASS' if condition else 'FAIL':4s}  {label}"
        + (f"  [{detail}]" if detail else "")
    )
    if not condition:
        FAILURES.append(label)


def check_versions() -> None:
    print("Pinned versions (TC-2, TC-3)")
    for mod, want in EXPECTED.items():
        got = (
            sys.modules[mod].__version__
            if mod in sys.modules
            else __import__(mod).__version__
        )
        check(f"{mod} is {want}", got == want, got)
    for tool in ("ruff", "mypy"):
        try:
            out = subprocess.run(
                [os.path.join(os.path.dirname(sys.executable), tool), "--version"],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()
            check(f"{tool} runs", True, out)
        except Exception as exc:  # noqa: BLE001 - reporting availability, not handling
            check(f"{tool} runs", False, type(exc).__name__)


def check_ontology_stack() -> None:
    """TC-4's two mandated libraries, and VC-4's both-directions property."""
    print("\nrdflib parses (TC-4)")
    graph = rdflib.Graph()
    graph.parse(data='<http://ex.org/a> <http://ex.org/b> "v" .', format="ntriples")
    check("a graph parses to one triple", len(graph) == 1)

    print("\npyshacl validates in BOTH directions (VC-4's required shape)")
    shapes_src = """
    @prefix sh: <http://www.w3.org/ns/shacl#> .
    @prefix ex: <http://ex.org/> .
    ex:ClaimShape a sh:NodeShape ;
        sh:targetClass ex:Claim ;
        sh:property [ sh:path ex:reasonCode ; sh:minCount 1 ] .
    """
    conformant = (
        '@prefix ex: <http://ex.org/> . ex:c1 a ex:Claim ; ex:reasonCode "197" .'
    )
    violating = "@prefix ex: <http://ex.org/> . ex:c2 a ex:Claim ."

    for label, src, expected in (
        ("accepts clean data", conformant, True),
        ("rejects a violation", violating, False),
    ):
        data = rdflib.Graph()
        data.parse(data=src, format="turtle")
        shapes = rdflib.Graph()
        shapes.parse(data=shapes_src, format="turtle")
        conforms, _, text = pyshacl.validate(data, shacl_graph=shapes, inference="none")
        check(f"the gate {label}", conforms is expected, f"conforms={conforms}")
        if not expected:
            # VC-4 also requires the report to NAME the violated shape, not just fail
            check(
                "the report names the violated shape",
                "ClaimShape" in text or "reasonCode" in text,
            )


def check_sql_confinement() -> None:
    """SR-3. The ungoverned harness runs model-authored SQL with no binding, so this
    is the only place untrusted text reaches an executor. read_only=True alone is NOT
    confinement -- that is the finding this section exists to keep true."""
    db = os.path.join(tempfile.mkdtemp(), "w.duckdb")
    seed = duckdb.connect(db)
    seed.execute("CREATE TABLE t(x INT)")
    seed.execute("INSERT INTO t VALUES (1)")
    seed.close()

    victim = os.path.join(tempfile.mkdtemp(), "victim.txt")
    with open(victim, "w", encoding="utf-8") as handle:
        handle.write("SENTINEL")

    def blocked(con: duckdb.DuckDBPyConnection, sql: str) -> bool:
        try:
            con.execute(sql).fetchall()
            return False
        except Exception:  # noqa: BLE001 - classifying reachability, not handling
            return True

    print("\nread_only=True ALONE does not confine (the review's C-1)")
    naive = duckdb.connect(db, read_only=True)
    check("it does block DROP on the database", blocked(naive, "DROP TABLE t"))
    check(
        "but COPY TO an arbitrary file is REACHABLE",
        not blocked(naive, f"COPY (SELECT 'PWNED') TO '{victim}'"),
    )
    check(
        "and arbitrary local file read is REACHABLE",
        not blocked(
            naive,
            "SELECT count(*) FROM read_csv('/etc/passwd', "
            "header=false, columns={'l':'VARCHAR'})",
        ),
    )
    naive.close()
    with open(victim, encoding="utf-8") as handle:
        check(
            "the sentinel file was in fact overwritten",
            handle.read().strip() != "SENTINEL",
        )

    with open(victim, "w", encoding="utf-8") as handle:
        handle.write("SENTINEL")

    print("\nread_only + external access disabled + configuration locked DOES confine")
    con = duckdb.connect(db, read_only=True)
    for setting in (
        "SET autoinstall_known_extensions=false",
        "SET autoload_known_extensions=false",
        "SET allow_unsigned_extensions=false",
        "SET enable_external_access=false",
        "SET lock_configuration=true",
    ):
        con.execute(setting)

    check("SELECT still works", not blocked(con, "SELECT count(*) FROM t"))
    check(
        "CREATE TEMP VIEW still works (VC-7: the agent keeps its reach)",
        not blocked(con, "CREATE TEMP VIEW v AS SELECT 1"),
    )
    check("COPY TO is blocked", blocked(con, f"COPY (SELECT 'X') TO '{victim}'"))
    check(
        "read_csv is blocked",
        blocked(
            con,
            "SELECT count(*) FROM read_csv('/etc/passwd', "
            "header=false, columns={'l':'VARCHAR'})",
        ),
    )
    check("glob is blocked", blocked(con, "SELECT count(*) FROM glob('/tmp/*')"))
    check("INSTALL is blocked", blocked(con, "INSTALL httpfs"))
    check(
        "the model cannot re-enable external access",
        blocked(con, "SET enable_external_access=true"),
    )
    con.close()
    with open(victim, encoding="utf-8") as handle:
        check("the sentinel file survived", handle.read().strip() == "SENTINEL")


def main() -> int:
    check_versions()
    check_ontology_stack()
    check_sql_confinement()
    print()
    if FAILURES:
        print(f"{len(FAILURES)} recorded claim(s) did NOT reproduce:")
        for name in FAILURES:
            print(f"  - {name}")
        return 1
    print("every recorded claim reproduced")
    return 0


if __name__ == "__main__":
    sys.exit(main())
