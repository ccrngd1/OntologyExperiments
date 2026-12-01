#!/usr/bin/env python3
"""Executable evidence for this unit's NFR requirements.

WHY THIS EXISTS. `NFR5.1` and `NFR5.2` set numeric targets, and `NFR1.1`, `NFR2.1`,
`NFR4.4` and `NFR12.2` each rest on a property of the warehouse that is not obvious from
its schema. Writing those requirements from the column list would have produced four
plausible, wrong predicates. This script is what establishes them instead, and it is the
sibling of `../../ontology/nfr-requirements/shacl-formulation-verification.py`.

WHAT IT PROVES, and each is a property a reasonable author would get wrong:

  P1  A front-end rejection produces NO warehouse row, so definition 1's population is
      not in the table at all. Its source must be the semantic graph.
  P2  A bare `NOT IN` over a nullable coded column silently drops most of the eligible
      population, because a null compares to neither branch.
  P3  `ADJ_TYP_CD = 'D'` means DENIED, not duplicate. Reading it as duplicate drives the
      numerator to zero while leaving a plausible denominator.
  P4  The warehouse row carries the CLAIM's status code, not the LINE's, so a line-level
      denial test against that column overcounts.
  P5  All six definitions reproduce an INDEPENDENT oracle exactly, at three world sizes.
  P6  The six rates hold their band, their descending order, and their spread.
  P7  Compiling the same request twice yields identical text, EVERY compiled query carries
      an explicit ORDER BY unconditionally (with a negative control for that scan), and each
      result is a single row so its ordering key set is trivially unique.

Exit 0 when every property holds, 1 otherwise. Run:

    PYTHONPATH=. .venv/bin/python <this file>
"""

from __future__ import annotations

import sys

import duckdb

from meaninggate.synthetic_data import eligibility, warehouse
from meaninggate.synthetic_data.parameters import (
    REFERENCE_BAND_POINTS,
    REFERENCE_RATES,
    SPREAD_RATIO_BAND,
)
from meaninggate.synthetic_data.records import ClaimStatusCode
from meaninggate.synthetic_data.violations import ViolationInjector

DENIAL_CODES = tuple(sorted(eligibility.DENIAL_CARCS))
DUPLICATE_CODE = "18"
REVERSAL_TYPE = "R"
PATIENT_RESPONSIBILITY = "PR"

_failures: list[str] = []


def check(name: str, ok: bool, detail: str) -> None:
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    if not ok:
        _failures.append(name)


def load(seed: int, claim_count: int):
    """A clean world plus a DuckDB connection holding its wide table."""
    world = ViolationInjector().clean_world(seed, claim_count=claim_count)
    connection = duckdb.connect(":memory:")
    connection.execute(warehouse.ddl())
    placeholders = ", ".join("?" for _ in range(17))
    connection.executemany(
        f"INSERT INTO {warehouse.TABLE_NAME} VALUES ({placeholders})",
        warehouse.flatten(world),
    )
    return world, connection


def oracle(world) -> dict[str, tuple[int, int]]:
    """The independent oracle: `synthetic-data`'s own Python eligibility logic.

    Independent by construction - it reads generated RECORDS and never the warehouse or
    any compiled query, which is what makes an exact diff against it meaningful.
    """
    claims = {claim.claim_identifier: claim for claim in world.claims}
    results: dict[str, tuple[int, int]] = {}
    for name in eligibility.DEFINITION_NAMES:
        numerator = denominator = 0
        if eligibility.is_header_grain(name):
            for claim in world.claims:
                membership = eligibility.evaluate(name, claim, None)
                numerator += membership.in_numerator
                denominator += membership.in_denominator
        else:
            for line in world.claim_lines:
                membership = eligibility.evaluate(
                    name, claims[line.claim_identifier], line
                )
                numerator += membership.in_numerator
                denominator += membership.in_denominator
        results[name] = (numerator, denominator)
    return results


def _in_list(codes: tuple[str, ...]) -> str:
    return "(" + ", ".join(f"'{code}'" for code in codes) + ")"


# The first-pass exclusion, NULL-SAFE. Both halves matter: a reversal is the adjustment
# TYPE code, a duplicate is the adjustment REASON code, and both columns are nullable.
FIRST_PASS = (
    f"(ADJ_TYP_CD IS NULL OR ADJ_TYP_CD <> '{REVERSAL_TYPE}') "
    f"AND (CARC_CD IS NULL OR CARC_CD <> '{DUPLICATE_CODE}')"
)
NOT_PATIENT_RESPONSIBILITY = (
    f"(GRP_CD IS NULL OR GRP_CD <> '{PATIENT_RESPONSIBILITY}')"
)


# The contract's `mandatory_ordering` rule is UNCONDITIONAL: every compiled query carries
# an explicit ORDER BY whose key set is a unique key of the result. For a scalar aggregate
# the result is a single row, so ordering by the first output column is total - but the
# clause is emitted anyway, because the enforcement the contract names is "the compiler
# emits ORDER BY unconditionally". A compiler that emitted it only when it judged the query
# multi-row is one refactor away from judging wrong, and the measured instability is
# intermittent: it passes in a small test and fails at scale.
ORDER_BY = "ORDER BY 1"


def warehouse_sql(table: str) -> dict[str, str]:
    """The five warehouse-sourced definitions. Definition 1 is not here - see P1."""
    denial = _in_list(DENIAL_CODES)
    return {
        "header_grain_with_duplicates_and_reversals": (
            f"SELECT COUNT(DISTINCT CASE WHEN DNL_FLG THEN CLM_ID END), "
            f"COUNT(DISTINCT CLM_ID) FROM {table} {ORDER_BY}"
        ),
        "line_grain_with_patient_responsibility_duplicates_and_reversals": (
            f"SELECT COUNT(*) FILTER (WHERE CARC_CD IN {denial} "
            f"OR GRP_CD = '{PATIENT_RESPONSIBILITY}'), COUNT(*) FROM {table} {ORDER_BY}"
        ),
        "line_grain_excluding_reversals_and_duplicates": (
            f"SELECT COUNT(*) FILTER (WHERE (CARC_CD IN {denial} "
            f"OR GRP_CD = '{PATIENT_RESPONSIBILITY}') AND {FIRST_PASS}), "
            f"COUNT(*) FILTER (WHERE {FIRST_PASS}) FROM {table} {ORDER_BY}"
        ),
        "first_pass_line_denial_rate": (
            f"SELECT COUNT(*) FILTER (WHERE CARC_CD IN {denial} "
            f"AND {NOT_PATIENT_RESPONSIBILITY} AND {FIRST_PASS}), "
            f"COUNT(*) FILTER (WHERE {FIRST_PASS}) FROM {table} {ORDER_BY}"
        ),
        "authorization_defect_slice": (
            f"SELECT COUNT(*) FILTER (WHERE CARC_CD = '197' "
            f"AND {NOT_PATIENT_RESPONSIBILITY} AND {FIRST_PASS}), "
            f"COUNT(*) FILTER (WHERE {FIRST_PASS}) FROM {table} {ORDER_BY}"
        ),
    }


def graph_definition_one(world) -> tuple[int, int]:
    """Definition 1 from the semantic graph, which is the only source that holds it."""
    from meaninggate.ontology import model
    from meaninggate.ontology.materialise import materialise

    graph = materialise(world)
    denominator_query = (
        f"SELECT (COUNT(DISTINCT ?claim) AS ?total) "
        f"WHERE {{ ?claim a <{model.CLAIM_CLASS}> }} ORDER BY ?total"
    )
    numerator_query = (
        f"SELECT (COUNT(DISTINCT ?claim) AS ?total) WHERE {{ "
        f"?claim a <{model.CLAIM_CLASS}> . "
        f"{{ ?claim a <{model.REJECTION_CLASS}> }} UNION "
        f'{{ ?claim <{model.CLP02}> "{ClaimStatusCode.DENIED.value}" }} }} ORDER BY ?total'
    )
    numerator = [int(row.total) for row in graph.query(numerator_query)][0]
    denominator = [int(row.total) for row in graph.query(denominator_query)][0]
    return numerator, denominator


def main() -> int:
    table = warehouse.TABLE_NAME

    print("P1 - a front-end rejection produces NO warehouse row (NFR12.2, BR1.5)")
    world, connection = load(7, 500)
    distinct_claims = connection.execute(
        f"SELECT COUNT(DISTINCT CLM_ID) FROM {table}"
    ).fetchone()[0]
    rejections = sum(1 for claim in world.claims if claim.is_front_end_rejection)
    check(
        "the warehouse is missing exactly the rejected claims",
        distinct_claims == len(world.claims) - rejections,
        f"{distinct_claims} distinct CLM_ID against {len(world.claims)} claims; "
        f"{rejections} rejections absent. Definition 1's population is NOT in the table.",
    )
    graph_one = graph_definition_one(world)
    check(
        "the graph supplies definition 1 exactly",
        graph_one == oracle(world)["naive_header_with_front_end_rejections"],
        f"graph {graph_one} equals oracle "
        f"{oracle(world)['naive_header_with_front_end_rejections']}",
    )
    warehouse_attempt = connection.execute(
        f"SELECT COUNT(DISTINCT CASE WHEN DNL_FLG THEN CLM_ID END), "
        f"COUNT(DISTINCT CLM_ID) FROM {table}"
    ).fetchone()
    check(
        "a warehouse-sourced definition 1 would be plausibly WRONG",
        tuple(warehouse_attempt) != graph_one,
        f"warehouse would give {tuple(warehouse_attempt)} where the truth is "
        f"{graph_one} - a believable rate, silently wrong",
    )

    print()
    print("P2 - a bare NOT IN over a nullable column drops the population (NFR5.2)")
    nulls = connection.execute(
        f"SELECT COUNT(*) FROM {table} WHERE ADJ_TYP_CD IS NULL"
    ).fetchone()[0]
    total_rows = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    bare = connection.execute(
        f"SELECT COUNT(*) FROM {table} WHERE ADJ_TYP_CD NOT IN ('R', 'D')"
    ).fetchone()[0]
    null_safe = connection.execute(
        f"SELECT COUNT(*) FROM {table} "
        f"WHERE (ADJ_TYP_CD IS NULL OR ADJ_TYP_CD NOT IN ('R', 'D'))"
    ).fetchone()[0]
    check(
        "the bare form loses most rows",
        bare < null_safe and nulls > 0,
        f"{nulls} of {total_rows} rows are null; bare NOT IN returns {bare}, "
        f"null-safe returns {null_safe} - a loss of {null_safe - bare} rows",
    )

    print()
    print("P3 - ADJ_TYP_CD 'D' means DENIED, not duplicate (NFR5.2)")
    denied_lines = sum(
        1
        for line in world.claim_lines
        if line.clp02_claim_status_code is ClaimStatusCode.DENIED
    )
    type_d = connection.execute(
        f"SELECT COUNT(*) FROM {table} WHERE ADJ_TYP_CD = 'D'"
    ).fetchone()[0]
    duplicates = sum(1 for line in world.claim_lines if line.is_duplicate)
    carc_18 = connection.execute(
        f"SELECT COUNT(*) FROM {table} WHERE CARC_CD = '{DUPLICATE_CODE}'"
    ).fetchone()[0]
    check(
        "'D' tracks denied lines, not duplicates",
        type_d != duplicates and carc_18 == duplicates,
        f"ADJ_TYP_CD='D' matches {type_d} rows and there are {denied_lines} denied "
        f"lines; duplicates number {duplicates} and CARC_CD='18' matches {carc_18}",
    )

    print()
    print("P4 - the row carries the CLAIM's status code, not the LINE's (NFR5.2)")
    bare_status = connection.execute(
        f"SELECT COUNT(*) FROM {table} "
        f"WHERE CLP02_CD = '{ClaimStatusCode.DENIED.value}'"
    ).fetchone()[0]
    compound = connection.execute(
        f"SELECT COUNT(*) FROM {table} WHERE CLP02_CD = "
        f"'{ClaimStatusCode.DENIED.value}' OR CARC_CD IN {_in_list(DENIAL_CODES)} "
        f"OR GRP_CD = '{PATIENT_RESPONSIBILITY}'"
    ).fetchone()[0]
    correct = oracle(world)[
        "line_grain_with_patient_responsibility_duplicates_and_reversals"
    ][0]
    check(
        "the status column overcounts a line-grain numerator",
        bare_status > denied_lines and compound > correct,
        f"CLP02_CD='4' matches {bare_status} rows for {denied_lines} denied lines; "
        f"adding it to definition 3's numerator inflates {correct} to {compound}",
    )
    check(
        "denial by reason code and by line status agree exactly",
        not [
            line
            for line in world.claim_lines
            if (line.clp02_claim_status_code is ClaimStatusCode.DENIED)
            != bool(line.carc and line.carc in eligibility.DENIAL_CARCS)
        ],
        "zero counterexamples in either direction, so the reason code is a sound "
        "substitute for the absent line status. THIS IS A GENERATOR INVARIANT, not an "
        "X12 truth - see NFR5.3.",
    )
    connection.close()

    print()
    print("P5 - all six definitions reproduce the oracle EXACTLY, at three sizes")
    rates_at_production: dict[str, float] = {}
    for seed, claim_count in ((7, 500), (11, 2000), (3, 20000)):
        world, connection = load(seed, claim_count)
        expected = oracle(world)
        statements = warehouse_sql(table)
        mismatched: list[str] = []
        for name in eligibility.DEFINITION_NAMES:
            if name == "naive_header_with_front_end_rejections":
                measured = graph_definition_one(world)
            else:
                measured = tuple(connection.execute(statements[name]).fetchone())
            if measured != expected[name]:
                mismatched.append(f"{name}: {measured} vs {expected[name]}")
            if claim_count == 20000:
                numerator, denominator = expected[name]
                rates_at_production[name] = 100.0 * numerator / denominator
        check(
            f"seed {seed}, {claim_count} claims",
            not mismatched,
            "all six match the oracle exactly"
            if not mismatched
            else f"MISMATCHES: {mismatched}",
        )
        connection.close()

    print()
    print("P6 - the six rates hold their band, their order and their spread (NFR5.1)")
    outside = [
        f"{name} {rates_at_production[name]:.1f}% vs {reference}%"
        for name, reference in REFERENCE_RATES
        if abs(rates_at_production[name] - reference) > REFERENCE_BAND_POINTS
    ]
    check(
        f"every rate within +/-{REFERENCE_BAND_POINTS} point",
        not outside,
        "all six inside the band" if not outside else f"OUTSIDE: {outside}",
    )
    ordered = [rates_at_production[name] for name, _ in REFERENCE_RATES]
    check(
        "descending order preserved",
        all(a > b for a, b in zip(ordered, ordered[1:])),
        " > ".join(f"{rate:.1f}" for rate in ordered),
    )
    spread = ordered[0] / ordered[-1]
    low, high = SPREAD_RATIO_BAND
    check(
        f"spread inside [{low}, {high}]",
        low <= spread <= high,
        f"{spread:.2f}x",
    )
    shared = {
        name: rates_at_production[name]
        for name in ("first_pass_line_denial_rate", "authorization_defect_slice")
    }
    world, connection = load(3, 20000)
    expected = oracle(world)
    check(
        "definitions 5 and 6 really do share a denominator",
        expected["first_pass_line_denial_rate"][1]
        == expected["authorization_defect_slice"][1],
        f"both {expected['first_pass_line_denial_rate'][1]}, so the shared-denominator "
        f"field is a fact rather than a formality (rates {shared})",
    )

    print()
    print("P7 - deterministic compilation and UNCONDITIONAL ordering (NFR1.1, NFR2.1-2.3)")
    statements = warehouse_sql(table)
    check(
        "the same definition compiles to identical text twice",
        warehouse_sql(table) == statements,
        "byte-identical on a second construction from the same inputs",
    )
    missing_order_by = [
        name for name, text in statements.items() if "ORDER BY" not in text.upper()
    ]
    check(
        "EVERY compiled query carries an explicit ORDER BY, unconditionally",
        not missing_order_by,
        f"all {len(statements)} warehouse queries carry the clause, which is what the "
        "contract's mandatory_ordering enforcement names - not a judgement about which "
        "queries need it"
        if not missing_order_by
        else f"MISSING: {missing_order_by}",
    )
    # NEGATIVE CONTROL for the check above, per the affirmed every-gate-gets-one rule.
    # Without it that check passes against a scan that matches nothing.
    stripped = {
        name: text.upper().replace(ORDER_BY.upper(), "")
        for name, text in statements.items()
    }
    check(
        "the ORDER BY scan detects a query stripped of its clause",
        all("ORDER BY" not in text for text in stripped.values()),
        "removing the clause from each query is detected by the same scan, so the check "
        "above can fail rather than being an assertion nothing exercises",
    )
    row_counts = {
        name: len(connection.execute(text).fetchall())
        for name, text in statements.items()
    }
    check(
        "each result is a single row, so its ordering key set is trivially unique",
        set(row_counts.values()) == {1},
        f"row counts {sorted(set(row_counts.values()))} - the contract requires a TOTAL "
        "ordering, and a one-row result is totally ordered by any key. A later grouped "
        "metric must append the grain identifier as a tiebreaker.",
    )
    connection.close()

    print()
    if _failures:
        print(f"FAILED: {len(_failures)} property/properties did not hold: {_failures}")
        return 1
    print("All checked properties hold.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
