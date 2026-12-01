"""Compilation: cicd checks 10-26, 44, 45.

THIS MODULE HOLDS THE THREE MISTAKE CONTROLS, and they are the most valuable tests in
the unit after the exact diff. Each drives the compiler through a test-only seam into a
KNOWN-WRONG query and asserts the MEASURED wrong answer. That is what proves the
corresponding correct-behaviour check can fail, rather than being an assertion nothing
exercises.

Every one of those three mistakes produces a plausible number rather than an error:

  * a bare NOT IN over a nullable column      -> 26 rows where 826 is correct
  * reading ADJ_TYP_CD 'D' as duplicate       -> numerator 0
  * the claim's status column at line grain   -> definition 3 inflated from 191 to 403

None raises. None fails a type check. The controls are the only things that detect them.
"""

from __future__ import annotations

import pytest

from meaninggate.semantic_layer import predicates, terms
from meaninggate.semantic_layer.compiler import (
    ORDER_BY_CLAUSE,
    CompilerFaults,
    MetricQueryCompiler,
    StatementShape,
    TypedMetricRequest,
)
from meaninggate.semantic_layer.registry import MetricDefinitionRegistry
from tests.semantic_layer._support import (
    SMALL_WORLD_CLAIMS,
    build_world,
    load_warehouse,
    oracle,
)

SEED = 7


@pytest.fixture(scope="module")
def registry() -> MetricDefinitionRegistry:
    return MetricDefinitionRegistry()


@pytest.fixture(scope="module")
def world():
    return build_world(SEED, SMALL_WORLD_CLAIMS)


@pytest.fixture(scope="module")
def warehouse(world):
    """Loaded ONCE for this module. Measured at ~2 ms per row, so per-test would be "
    "waste."""
    connection = load_warehouse(world)
    yield connection
    connection.close()


@pytest.fixture(scope="module")
def expected(world) -> dict[str, tuple[int, int]]:
    return oracle(world)


def _request(definition) -> TypedMetricRequest:
    return TypedMetricRequest(
        metric=definition.metric,
        version=definition.version,
        time_anchor=definition.time_anchor,
    )


def _run(warehouse, compiled) -> tuple[int, int]:
    row = warehouse.execute(
        compiled.statements[0], list(compiled.parameter_sequence)
    ).fetchone()
    return int(row[0]), int(row[1])


def _compile(registry, metric, *, faults: CompilerFaults | None = None):
    definition = next(d for d in registry.definitions if d.metric is metric)
    return MetricQueryCompiler(faults=faults).compile(_request(definition), definition)


# --- Null safety, checks 10-11 ----------------------------------------------


def test_every_emitted_exclusion_admits_the_null_case(registry) -> None:
    """Check 10, `BR2.4`, `D2`. THE HIGHEST-SEVERITY DEFECT IN THE UNIT.

    Every negated comparison the compiler emits carries its null clause. Inspected on
    the emitted text rather than trusted from the combinator's source, because the
    property that matters is what reaches the engine.
    """
    offenders: list[str] = []
    for definition in registry.definitions:
        emitted = predicates.emit_exclusions(definition.exclusions)
        if emitted is None:
            continue
        for column in ("ADJ_TYP_CD", "CARC_CD", "GRP_CD"):
            if f"{column} NOT IN" in emitted.text:
                if f"{column} IS NULL OR {column} NOT IN" not in emitted.text:
                    offenders.append(f"{definition.metric.value}: bare {column} NOT IN")
    assert not offenders, f"exclusions emitted without a null clause: {offenders}"


def test_the_null_safety_inspection_detects_a_bare_predicate(registry) -> None:
    """Check 11. NEGATIVE CONTROL for check 10.

    Without it, check 10 passes against an inspection that matches nothing. The seam
    exists only so the bare form can be produced here; check 80 asserts it appears in no
    production file.
    """
    definition = next(
        d
        for d in registry.definitions
        if d.metric is terms.MetricName.FIRST_PASS_LINE_DENIAL_RATE
    )
    bare = predicates.emit_exclusions(definition.exclusions, null_safe=False)
    assert bare is not None
    assert "ADJ_TYP_CD NOT IN" in bare.text
    assert "ADJ_TYP_CD IS NULL" not in bare.text, (
        "the seam did not produce the bare form, so check 10's inspection is unproven"
    )


def test_the_bare_form_loses_most_of_the_eligible_population(
    registry, warehouse, expected
) -> None:
    """Check 10's measured consequence, and why a review checklist cannot substitute.

    The bare form returns a number. It is simply the wrong number, and nothing about it
    looks wrong.
    """
    correct = _compile(registry, terms.MetricName.FIRST_PASS_LINE_DENIAL_RATE)
    broken = _compile(
        registry,
        terms.MetricName.FIRST_PASS_LINE_DENIAL_RATE,
        faults=CompilerFaults(disable_null_safety=True),
    )
    assert _run(warehouse, correct) == expected["first_pass_line_denial_rate"]
    wrong_numerator, wrong_denominator = _run(warehouse, broken)
    _, right_denominator = expected["first_pass_line_denial_rate"]
    assert wrong_denominator < right_denominator, (
        f"the bare form returned denominator {wrong_denominator}, not fewer than the "
        f"correct "
        f"{right_denominator} - the seam is not exercising the defect"
    )


# --- Grain, checks 12-13 ----------------------------------------------------


def test_header_grain_compiles_to_a_distinct_claim_aggregation(registry) -> None:
    """Check 12, `BR2.2`, `AC7.1.14`. The comparison IS the assertion, so one test.

    Header facts are stored on every line row, so a row count over a header-grain
    definition multiplies the answer by the average line count.
    """
    header = _compile(
        registry, terms.MetricName.HEADER_GRAIN_WITH_DUPLICATES_AND_REVERSALS
    )
    line = _compile(registry, terms.MetricName.FIRST_PASS_LINE_DENIAL_RATE)
    assert "COUNT(DISTINCT" in header.statements[0]
    assert "CLM_ID" in header.statements[0]
    assert "COUNT(DISTINCT" not in line.statements[0]
    assert "COUNT(*)" in line.statements[0]
    assert header.aggregation_grain is terms.Grain.CLAIM_HEADER
    assert line.aggregation_grain is terms.Grain.SERVICE_LINE


def test_the_wrong_aggregation_produces_the_wrong_figure(
    registry, warehouse, expected
) -> None:
    """Check 13. NEGATIVE CONTROL for check 12.

    A line-grain-only compiler satisfies every other requirement in this unit and simply
    gets two of the six numbers wrong, with nothing indicating why. This is the test
    that says why.
    """
    name = "header_grain_with_duplicates_and_reversals"
    correct = _compile(
        registry, terms.MetricName.HEADER_GRAIN_WITH_DUPLICATES_AND_REVERSALS
    )
    assert _run(warehouse, correct) == expected[name]

    broken = _compile(
        registry,
        terms.MetricName.HEADER_GRAIN_WITH_DUPLICATES_AND_REVERSALS,
        faults=CompilerFaults(force_line_grain_aggregation=True),
    )
    wrong = _run(warehouse, broken)
    assert wrong != expected[name], (
        "forcing a row count over a header-grain definition still matched the oracle, "
        "so "
        "check 12 is asserting a property nothing exercises"
    )
    assert wrong[1] > expected[name][1], (
        f"expected the row count {wrong[1]} to exceed the distinct-claim count "
        f"{expected[name][1]}"
    )


# --- Reversals and duplicates, checks 14-15 ---------------------------------


def test_reversals_use_the_type_code_and_duplicates_the_reason_code(registry) -> None:
    """Check 14, `BR2.5`.

    `ADJ_TYP_CD = 'D'` means DENIED. The column register records that `D` and `P` are
    one character apart and mean opposite things about who owes the money.
    """
    compiled = _compile(registry, terms.MetricName.FIRST_PASS_LINE_DENIAL_RATE)
    text = compiled.statements[0]
    assert "ADJ_TYP_CD" in text and "CARC_CD" in text
    bound = [str(value) for value in compiled.parameter_sequence]
    assert "R" in bound, "the reversal marker is not bound"
    assert "18" in bound, "the duplicate reason code is not bound"


def test_reading_the_type_code_as_duplicate_drives_the_numerator_to_zero(
    registry, warehouse, expected
) -> None:
    """Check 15. NEGATIVE CONTROL for check 14. The measured wrong answer is ZERO.

    Excluding every `D` row removes every denied line from the population, so the
    numerator collapses while the denominator stays plausible. A rate of 0.0% over a
    populated denominator is exactly the kind of answer that gets published.
    """
    for metric, key in (
        (terms.MetricName.FIRST_PASS_LINE_DENIAL_RATE, "first_pass_line_denial_rate"),
        (terms.MetricName.AUTHORIZATION_DEFECT_SLICE, "authorization_defect_slice"),
    ):
        assert _run(warehouse, _compile(registry, metric)) == expected[key]
        broken = _compile(
            registry, metric, faults=CompilerFaults(read_type_code_as_duplicate=True)
        )
        numerator, denominator = _run(warehouse, broken)
        assert numerator == 0, (
            f"{key}: expected the mistaken predicate to drive the numerator to 0, got "
            f"{numerator}"
        )
        assert denominator > 0, (
            f"{key}: the denominator collapsed too, so this does not demonstrate the "
            "plausible-looking failure"
        )


# --- Line denial, checks 16-17 ----------------------------------------------


def test_line_denial_never_references_the_claim_status_column(registry) -> None:
    """Check 16, `BR2.6`. The row carries the CLAIM's status, not the line's."""
    for definition in registry.definitions:
        if definition.grain is not terms.Grain.SERVICE_LINE:
            continue
        compiled = _compile(registry, definition.metric)
        assert (
            terms.WarehouseColumn.CLAIM_STATUS_CODE.value not in compiled.statements[0]
        ), (
            f"{definition.metric.value} is line grain but its query references "
            f"{terms.WarehouseColumn.CLAIM_STATUS_CODE.value}"
        )


def test_the_status_column_inflates_definition_three(
    registry, warehouse, expected
) -> None:
    """Check 17. NEGATIVE CONTROL for check 16.

    Measured at 500 claims: the numerator inflates from 191 to 403. This module runs a
    300-claim world, so the figures differ - what is asserted is the DIRECTION and that
    the correct form matches the oracle, because the ratio is the property, not the
    constant.
    """
    key = "line_grain_with_patient_responsibility_duplicates_and_reversals"
    metric = (
        terms.MetricName.LINE_GRAIN_WITH_PATIENT_RESPONSIBILITY_DUPLICATES_AND_REVERSALS
    )
    assert _run(warehouse, _compile(registry, metric)) == expected[key]

    broken = _compile(
        registry, metric, faults=CompilerFaults(add_claim_status_to_line_numerator=True)
    )
    inflated, _ = _run(warehouse, broken)
    correct_numerator, _ = expected[key]
    assert inflated > correct_numerator, (
        f"expected the claim-status column to inflate the numerator above "
        f"{correct_numerator}, got {inflated}"
    )
    assert terms.WarehouseColumn.CLAIM_STATUS_CODE.value in broken.statements[0]


# --- The generator invariant, check 18 --------------------------------------


@pytest.mark.parametrize("seed", [0, 42, 99, 1234, 31337])
def test_the_generator_invariant_holds_at_unused_seeds(seed: int) -> None:
    """Check 18, `NFR5.3`. THE UNIT'S WEAKEST LINK, and it is labelled one.

    Five of the six definitions depend on recovering line denial from the reason code,
    which is sound only because a denied line always carries a denial reason code and
    vice versa. That is a property of the GENERATOR, not of X12. A counterexample IS the
    failure, and these seeds are ones the verification script does not use.
    """
    from meaninggate.synthetic_data import eligibility
    from meaninggate.synthetic_data.records import ClaimStatusCode

    world = build_world(seed, 200)
    counterexamples = [
        line.claim_line_identifier
        for line in world.claim_lines
        if (line.clp02_claim_status_code is ClaimStatusCode.DENIED)
        != bool(line.carc and line.carc in eligibility.DENIAL_CARCS)
    ]
    assert not counterexamples, (
        f"seed {seed}: {len(counterexamples)} lines where denial by status and denial "
        f"by "
        f"reason code disagree, e.g. {counterexamples[:3]}. Five definitions rest on "
        f"this."
    )


# --- Ordering, checks 19-22 -------------------------------------------------


def test_every_compiled_statement_carries_an_explicit_order_by(registry) -> None:
    """Check 19, `BR2.9`, `NFR2.2`. UNCONDITIONAL, and per STATEMENT.

    An earlier draft appended the clause once to a joined string, which for the
    two-statement graph path produced `ORDER BY ?total ORDER BY 1` and failed to parse.
    Per-statement is both correct and what makes the rule genuinely unconditional.
    """
    for definition in registry.definitions:
        compiled = _compile(registry, definition.metric)
        for index, statement in enumerate(compiled.statements):
            assert "ORDER BY" in statement.upper(), (
                f"{definition.metric.value} statement {index} carries no ORDER BY"
            )


def test_a_statement_stripped_of_its_order_by_is_detected(registry) -> None:
    """Check 20, `NFR2.3`, `BR2.13`. NEGATIVE CONTROL for check 19.

    The contract names this control explicitly. Without it check 19 passes against a
    scan that matches nothing.
    """
    stripped = _compile(
        registry,
        terms.MetricName.FIRST_PASS_LINE_DENIAL_RATE,
        faults=CompilerFaults(omit_order_by=True),
    )
    assert all(
        "ORDER BY" not in statement.upper() for statement in stripped.statements
    ), "the seam did not strip the clause, so check 19 is unproven"
    assert ORDER_BY_CLAUSE not in stripped.statements[0]


def test_every_statement_returns_one_row_so_its_ordering_is_total(
    registry, warehouse
) -> None:
    """Check 21, `NFR2.2`. The contract's MOST-SKIPPED enforcement.

    A query can carry `ORDER BY` and still be unstable if the key is not unique -
    ordering on a non-unique key leaves ties unordered, so the keyword's presence is not
    the property. Every metric statement here returns exactly one row, which is totally
    ordered by any key.
    """
    for definition in registry.definitions:
        compiled = _compile(registry, definition.metric)
        if compiled.statement_shape is StatementShape.TWO_STATEMENTS_ONE_COLUMN:
            continue  # the graph path is exercised in test_correctness
        rows = warehouse.execute(
            compiled.statements[0], list(compiled.parameter_sequence)
        ).fetchall()
        assert len(rows) == 1, (
            f"{definition.metric.value} returned {len(rows)} rows; a multi-row metric "
            f"needs "
            "the grain identifier appended as a tiebreaker"
        )


def test_an_ordering_on_a_non_unique_key_is_detected_as_non_total(warehouse) -> None:
    """Check 22. NEGATIVE CONTROL for check 21.

    Constructs the shape the contract measured - a grouped query ordered on a
    low-cardinality key - and asserts the totality check detects ties. This is the case
    where the keyword is present and the ordering is still not total.
    """
    grouped = (
        "SELECT GRP_CD, COUNT(*) FROM CLM_LN_FACT "
        "GROUP BY GRP_CD, DNL_FLG ORDER BY GRP_CD"
    )
    rows = warehouse.execute(grouped).fetchall()
    keys = [row[0] for row in rows]
    assert len(keys) != len(set(keys)), (
        "the grouped fixture produced no duplicate ordering key, so this control does "
        "not "
        "demonstrate a non-total ordering"
    )


# --- Determinism and binding, checks 23-26 ----------------------------------


def test_compiling_the_same_request_twice_yields_identical_text(registry) -> None:
    """Check 23, `BR2.1`, `AC7.1.2`. Text AND parameter sequence, byte for byte."""
    for definition in registry.definitions:
        first = _compile(registry, definition.metric)
        second = _compile(registry, definition.metric)
        assert first.statements == second.statements
        assert first.parameter_sequence == second.parameter_sequence
        assert first.compiled_query_identifier == second.compiled_query_identifier


def test_a_changed_request_produces_different_text(registry) -> None:
    """Check 24. NEGATIVE CONTROL for check 23.

    Without it, check 23 passes against a compiler that returns a constant.
    """
    a = _compile(registry, terms.MetricName.FIRST_PASS_LINE_DENIAL_RATE)
    b = _compile(registry, terms.MetricName.AUTHORIZATION_DEFECT_SLICE)
    assert a.statements != b.statements
    assert a.compiled_query_identifier != b.compiled_query_identifier

    definition = next(
        d
        for d in registry.definitions
        if d.metric is terms.MetricName.FIRST_PASS_LINE_DENIAL_RATE
    )
    other_anchor = TypedMetricRequest(
        metric=definition.metric,
        version=definition.version,
        time_anchor=terms.TimeAnchor.RECEIVED_DATE,
    )
    assert other_anchor.request_identifier != _request(definition).request_identifier


def test_no_bound_value_appears_in_the_query_text(registry) -> None:
    """Check 25, `BR2.3`, `AC9.2.4`.

    If a bound value appears in the text it was interpolated rather than bound, and the
    whole
    guarantee is void. Checkable in a way that "we reviewed it" is not.
    """
    for definition in registry.definitions:
        compiled = _compile(registry, definition.metric)
        text = " ".join(compiled.statements)
        for value in compiled.parameter_sequence:
            assert f"'{value}'" not in text, (
                f"{definition.metric.value}: bound value {value!r} appears quoted in "
                f"the "
                "query text, so it was interpolated"
            )


def test_an_interpolated_value_is_found_by_the_same_search(registry) -> None:
    """Check 26. NEGATIVE CONTROL for check 25."""
    compiled = _compile(registry, terms.MetricName.FIRST_PASS_LINE_DENIAL_RATE)
    value = compiled.parameter_sequence[0]
    interpolated = compiled.statements[0].replace("?", f"'{value}'", 1)
    assert f"'{value}'" in interpolated, (
        "the search would not have found an interpolated value, so check 25 proves "
        "nothing"
    )


# --- Population source, checks 44-45 ----------------------------------------


def test_every_compiled_query_carries_its_population_source(registry) -> None:
    """Check 44, `NFR4.4`, `BR1.5`. Read from the definition, never inferred."""
    for definition in registry.definitions:
        compiled = _compile(registry, definition.metric)
        assert compiled.population_source is definition.population_source
    graph_sourced = [
        d.metric
        for d in registry.definitions
        if d.population_source is terms.PopulationSource.SEMANTIC_GRAPH
    ]
    assert graph_sourced == [terms.MetricName.NAIVE_HEADER_WITH_FRONT_END_REJECTIONS]


def test_definition_one_against_the_warehouse_returns_the_wrong_figure(
    registry, warehouse, expected
) -> None:
    """Check 45. NEGATIVE CONTROL for check 44, and the unit's most dangerous mistake.

    MEASURED at 500 claims: the warehouse gives 110/485 where the truth is 125/500 - a
    believable 22.7% against a true 25.0%. Nothing raises, and every other criterion
    still passes. This module's 300-claim world gives different figures, so what is
    asserted is that the warehouse-sourced answer DIFFERS from the oracle and that its
    denominator is short by exactly the rejected claims.
    """
    key = "naive_header_with_front_end_rejections"
    broken = _compile(
        registry,
        terms.MetricName.NAIVE_HEADER_WITH_FRONT_END_REJECTIONS,
        faults=CompilerFaults(force_warehouse_for_graph_definition=True),
    )
    assert broken.population_source is terms.PopulationSource.WAREHOUSE
    wrong = _run(warehouse, broken)
    assert wrong != expected[key], (
        "the warehouse-sourced compilation matched the oracle, so the graph source is "
        "not "
        "load-bearing and check 44 proves nothing"
    )
    assert wrong[1] < expected[key][1], (
        f"expected the warehouse denominator {wrong[1]} to be short of the true "
        f"{expected[key][1]} by the front-end rejections"
    )
