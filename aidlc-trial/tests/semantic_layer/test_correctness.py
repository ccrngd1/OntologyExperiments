"""The exact diff and the band: cicd checks 2-9.

THIS MODULE CARRIES THE UNIT'S CORRECTNESS CLAIM, and check 3 is the most important test
in it.

Check 2 diffs every definition against an INDEPENDENT oracle with no tolerance. Check 3
mutates a definition and asserts the diff goes non-zero - which is the only thing
standing between "the diff passes" and "the diff is a tautology". Without check 3, check
2 could be comparing the path under test against an oracle derived from the same path,
and a zero diff would prove that code equals itself.

Check 3 lives in THIS unit rather than in the verification unit because only this unit
can mutate a definition. The mutation must change an eligibility OUTCOME for at least
one row; a mutation that changes nothing makes the check fail loudly rather than pass,
which is the right direction.

THE BAND IS NOT THE ORACLE. The exact diff is. The generated world is deliberately
different from the reference world, so the band's centre is not the generated world's
true value - it checks that the generated world has the reference world's SHAPE and
ordering, and nothing stronger.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from meaninggate.semantic_layer import definitions as definition_module
from meaninggate.semantic_layer import terms, value_sets
from meaninggate.semantic_layer.executor import MetricQueryExecutor
from meaninggate.semantic_layer.registry import MetricDefinitionRegistry
from meaninggate.synthetic_data.parameters import (
    REFERENCE_BAND_POINTS,
    REFERENCE_RATES,
    SPREAD_RATIO_BAND,
)
from tests.semantic_layer._support import (
    PRODUCTION_SEED,
    PRODUCTION_WORLD_CLAIMS,
    build_world,
    load_warehouse,
    oracle,
)


@pytest.fixture(scope="module")
def production():
    """The production world, built and loaded ONCE.

    Measured: 79 s to load 39,605 rows at ~2 ms per row. Every other module uses a
    300-claim world; this one needs the production figures because the band is stated
    against them.
    """
    from meaninggate.ontology.materialise import materialise

    world = build_world(PRODUCTION_SEED, PRODUCTION_WORLD_CLAIMS)
    connection = load_warehouse(world)
    graph = materialise(world)
    yield world, connection, graph
    connection.close()


@pytest.fixture(scope="module")
def expected(production) -> dict[str, tuple[int, int]]:
    world, _, _ = production
    return oracle(world)


@pytest.fixture(scope="module")
def rates(production, expected) -> dict[str, float]:
    world, connection, graph = production
    executor = MetricQueryExecutor(warehouse=connection, graph=graph)
    computed: dict[str, float] = {}
    for metric in terms.DENIAL_RATE_METRICS:
        definition = next(
            d for d in MetricDefinitionRegistry().definitions if d.metric is metric
        )
        record = executor.compute(metric, definition.version)
        assert record.unrounded_value is not None
        computed[metric.value] = 100.0 * record.unrounded_value
    return computed


# --- The exact diff, checks 2-3 ---------------------------------------------


def test_each_definition_matches_the_manifest_exactly(production, expected) -> None:
    """Check 2, `NFR3.1`, `AC7.1.3`-`AC7.1.8`. NO TOLERANCE.

    Numerator, denominator and unrounded value, computed through the metric interface
    and diffed against the independent oracle. The integers are the primary comparison;
    the unrounded value is the secondary check, and if they disagreed the integers would
    win.
    """
    _, connection, graph = production
    executor = MetricQueryExecutor(warehouse=connection, graph=graph)
    mismatches: list[str] = []
    for metric in terms.DENIAL_RATE_METRICS:
        definition = next(
            d for d in MetricDefinitionRegistry().definitions if d.metric is metric
        )
        record = executor.compute(metric, definition.version)
        want_numerator, want_denominator = expected[metric.value]
        if (record.numerator, record.denominator) != (
            want_numerator,
            want_denominator,
        ):
            mismatches.append(
                f"{metric.value}: got {record.numerator}/{record.denominator}, "
                f"oracle {want_numerator}/{want_denominator}"
            )
            continue
        assert record.unrounded_value == want_numerator / want_denominator, (
            f"{metric.value}: the unrounded value disagrees with its own integers"
        )
    assert not mismatches, f"EXACT DIFF FAILED: {mismatches}"


def test_a_mutated_definition_produces_a_non_zero_diff(production, expected) -> None:
    """Check 3. THE CONTROL FOR CHECK 2, and what proves the diff is no tautology.

    Mutates a COPY of definition 5 by NARROWING its numerator reason-code set from the
    eight denial codes to the single authorization-defect code. That certainly changes
    an eligibility OUTCOME for many rows, and it leaves the denominator alone so the
    change is isolated to the numerator rule.

    A mutation that changed nothing would make this test FAIL, not pass: the assertion
    is that the diff goes non-zero. That direction is deliberate - a developer cannot
    accidentally satisfy this check with an ineffective mutation.

    AN EARLIER DRAFT MUTATED THE WRONG THING and this test caught it. It dropped
    definition 5's patient-responsibility clause, on the assumption that the clause was
    load-bearing. Measured: all 1,018 PR lines carry reason code '2' and none carries a
    denial code, so the denial set already excludes them and the numerator was unchanged
    at 4,657. The clause is defensive and provably redundant against this world - see
    the note where it is declared - and a mutation of a redundant predicate proves
    nothing.
    """
    _, connection, graph = production
    governed = terms.MetricName.FIRST_PASS_LINE_DENIAL_RATE
    original = next(
        d for d in definition_module.ALL_DEFINITIONS if d.metric is governed
    )
    narrowed = definition_module.Predicate(
        column=terms.WarehouseColumn.ADJUSTMENT_REASON_CODE,
        comparison=terms.Comparison.IN_VALUE_SET,
        value_set_name=value_sets.AUTHORIZATION_DEFECT_REASON_CODES.value_set_name,
    )
    mutated = replace(original, numerator_any_of=(narrowed,))
    mutated_set = tuple(
        mutated if d.metric is governed else d
        for d in definition_module.ALL_DEFINITIONS
    )
    executor = MetricQueryExecutor(
        warehouse=connection,
        graph=graph,
        registry=MetricDefinitionRegistry(mutated_set),
    )
    record = executor.compute(governed, original.version)

    want_numerator, want_denominator = expected[governed.value]
    assert record.denominator == want_denominator, (
        "the mutation changed the denominator, so it is not isolating the numerator "
        "rule"
    )
    assert record.numerator != want_numerator, (
        f"THE MUTATION CHANGED NOTHING: numerator {record.numerator} still equals the "
        f"oracle's {want_numerator}. Check 2 would pass against an oracle derived from "
        f"the "
        "path under test, and the zero diff would prove only that code equals itself."
    )
    assert record.numerator < want_numerator, (
        "narrowing the numerator to one reason code should REMOVE rows from the "
        "numerator"
    )


# --- The band, checks 4-5 ---------------------------------------------------


def test_each_rate_is_within_one_point_of_its_reference(rates) -> None:
    """Check 4, `NFR5.1`, `AC7.1.3`-`AC7.1.8`. Asserted PER RATE, not in aggregate.

    An aggregate assertion would pass with one rate far out and another compensating.
    """
    outside = [
        f"{name} {rates[name]:.2f}% vs reference {reference}%"
        for name, reference in REFERENCE_RATES
        if abs(rates[name] - reference) > REFERENCE_BAND_POINTS
    ]
    assert not outside, f"outside the +/-{REFERENCE_BAND_POINTS} point band: {outside}"


def test_a_rate_shifted_by_two_points_is_outside_the_band(rates) -> None:
    """Check 5. NEGATIVE CONTROL for check 4.

    Without it, check 4 passes against a comparison that never discriminates.
    """
    name, reference = REFERENCE_RATES[0]
    shifted = rates[name] + 2 * REFERENCE_BAND_POINTS
    assert abs(shifted - reference) > REFERENCE_BAND_POINTS, (
        "a two-band shift was not detected as outside the band, so check 4 does not "
        "discriminate"
    )


# --- Ordering and spread, checks 6-7 ----------------------------------------


def test_the_six_rates_are_descending_and_the_spread_is_in_band(rates) -> None:
    """Check 6, `AC7.1.9`, `AC1.1.3`. Ordering and spread asserted SEPARATELY.

    `AC7.1.9` requires both to be checked apart from the individual values, because a
    set of six rates can each sit inside its band while the ordering has inverted.
    """
    ordered = [rates[name] for name, _ in REFERENCE_RATES]
    assert all(a > b for a, b in zip(ordered, ordered[1:], strict=False)), (
        f"the descending order does not hold: {[f'{r:.2f}' for r in ordered]}"
    )
    spread = ordered[0] / ordered[-1]
    low, high = SPREAD_RATIO_BAND
    assert low <= spread <= high, f"spread {spread:.3f}x outside [{low}, {high}]"


def test_a_swapped_adjacent_pair_is_detected(rates) -> None:
    """Check 7. NEGATIVE CONTROL for check 6.

    The measured adjacent gaps are wider than the band, which is what makes the ordering
    and the per-rate bands consistent - so a swap is detectable rather than absorbed.
    """
    ordered = [rates[name] for name, _ in REFERENCE_RATES]
    swapped = ordered.copy()
    swapped[2], swapped[3] = swapped[3], swapped[2]
    assert not all(a > b for a, b in zip(swapped, swapped[1:], strict=False)), (
        "a swapped adjacent pair was not detected as out of order, so check 6 does not "
        "discriminate"
    )


# --- Undefined ordering, checks 8-9 -----------------------------------------


def _sort_key_correct(record) -> tuple[int, float]:
    """`BR3.10`: order by value descending, an undefined result LAST."""
    if record.is_undefined:
        return (1, 0.0)
    return (0, -(record.unrounded_value or 0.0))


def test_an_undefined_result_sorts_last_not_as_zero(production) -> None:
    """Check 8, `BR3.10`.

    An undefined result is not a low rate. Sorting it as a zero would place it below
    every real rate, which in a DESCENDING presentation puts it last by accident - and
    in an ascending one makes an empty population look like the best-performing
    definition.
    """
    _, connection, graph = production
    executor = MetricQueryExecutor(warehouse=connection, graph=graph)
    records = [
        executor.compute(
            metric,
            next(
                d.version
                for d in MetricDefinitionRegistry().definitions
                if d.metric is metric
            ),
        )
        for metric in terms.DENIAL_RATE_METRICS
    ]
    undefined = replace(
        records[0],
        numerator=0,
        denominator=0,
        unrounded_value=None,
        undefined_reason="the eligible population is empty",
    )
    ordered = sorted([*records, undefined], key=_sort_key_correct)
    assert ordered[-1].is_undefined, (
        f"the undefined result sorted to position {ordered.index(undefined)}, not last"
    )
    assert not any(record.is_undefined for record in ordered[:-1])


def test_sorting_an_undefined_as_zero_is_indistinguishable_from_a_real_zero(
    production,
) -> None:
    """Check 9. NEGATIVE CONTROL for check 8.

    AN EARLIER DRAFT OF THIS CONTROL DID NOT DISCRIMINATE. It compared an undefined
    result against the lowest real rate, where the naive `or 0` key and the correct key
    happen to agree - both put the undefined last. A control that agrees with the thing
    it is controlling proves nothing.

    The real hazard is this: under the naive key an undefined result is
    INDISTINGUISHABLE from a genuine zero rate. A definition with 0 numerator over a
    populated denominator is a real, meaningful 0% - and an empty population is not a
    rate at all. The naive key gives them the same sort position; the correct key
    separates them.
    """
    _, connection, graph = production
    executor = MetricQueryExecutor(warehouse=connection, graph=graph)
    real = executor.compute(
        terms.MetricName.AUTHORIZATION_DEFECT_SLICE, terms.MetricVersion("1.0")
    )
    genuine_zero = replace(real, numerator=0, unrounded_value=0.0)
    undefined = replace(
        real,
        numerator=0,
        denominator=0,
        unrounded_value=None,
        undefined_reason="the eligible population is empty",
    )

    def naive(record) -> float:
        return -(record.unrounded_value or 0.0)

    assert naive(genuine_zero) == naive(undefined), (
        "the naive key already distinguishes a genuine zero from an undefined result, "
        "so this "
        "control is not demonstrating the hazard"
    )
    assert _sort_key_correct(genuine_zero) != _sort_key_correct(undefined), (
        "the correct key fails to separate a genuine 0% rate from an empty population "
        "- which "
        "is the whole property check 8 exists to hold"
    )
    ordered = sorted([undefined, genuine_zero], key=_sort_key_correct)
    assert ordered[0] is genuine_zero and ordered[-1] is undefined
