"""The result record: cicd checks 31-40, 78, 79.

THE RECORD EXISTS SO A CALLER CANNOT PUBLISH A ZERO IT DID NOT EARN. A bare float cannot
express an empty population, and a caller that cannot tell undefined from zero will
publish the zero - which is exactly the condition a governed denial-rate layer exists to
surface.

TWO INVARIANTS THAT ARE ORTHOGONAL, and the tests keep them apart:
  * SELECTION - `result_kind` picks the group; the other group is all null. *
  UNDEFINEDNESS - the selected group's value may be null with a reason. That is HONEST,
  not
    malformed. A money metric over an empty population is a valid record.
"""

from __future__ import annotations

import pytest

from meaninggate.semantic_layer import terms
from meaninggate.semantic_layer.executor import (
    EMPTY_POPULATION,
    ExecutionError,
    MetricQueryExecutor,
)
from meaninggate.semantic_layer.registry import MetricDefinitionRegistry
from meaninggate.semantic_layer.result import MalformedResult, MetricResultRecord
from tests.semantic_layer._support import (
    SMALL_WORLD_CLAIMS,
    build_world,
    load_warehouse,
)

SEED = 7

_PROVENANCE = dict(
    metric_result_identifier=terms.MetricResultIdentifier("mr-test"),
    metric_name=terms.MetricName.FIRST_PASS_LINE_DENIAL_RATE,
    metric_version=terms.MetricVersion("4.2"),
    graph_path_identifier="path:line_to_policy:LN0001",
    policy_citation_identifier="citation:UMP0000:1.0",
    lineage_identifier=terms.LineageIdentifier("lin-test"),
    compiled_query_identifier=terms.CompiledQueryIdentifier("cq-test"),
    shared_denominator_definitions=(terms.MetricName.AUTHORIZATION_DEFECT_SLICE,),
)


@pytest.fixture(scope="module")
def world():
    return build_world(SEED, SMALL_WORLD_CLAIMS)


@pytest.fixture(scope="module")
def graph(world):
    from meaninggate.ontology.materialise import materialise

    return materialise(world)


@pytest.fixture(scope="module")
def warehouse(world):
    connection = load_warehouse(world)
    yield connection
    connection.close()


@pytest.fixture(scope="module")
def executor(warehouse, graph) -> MetricQueryExecutor:
    return MetricQueryExecutor(warehouse=warehouse, graph=graph)


@pytest.fixture(scope="module")
def registry() -> MetricDefinitionRegistry:
    return MetricDefinitionRegistry()


def _ratio(**overrides) -> MetricResultRecord:
    fields = dict(
        _PROVENANCE,
        result_kind=terms.ResultKind.RATIO,
        numerator=56,
        denominator=530,
        unrounded_value=56 / 530,
    )
    fields.update(overrides)
    return MetricResultRecord(**fields)


# --- Provenance, checks 31-32 -----------------------------------------------


def test_every_record_carries_all_four_provenance_fields(executor, registry) -> None:
    """Check 31, `NFR4.1`, `AC7.1.10`, `AC2.3.2`, `BR3.5`.

    On a DEFINED and an UNDEFINED record both. An undefined result is still a governed
    claim and still has to be citable - satisfying the four-part provenance structurally
    rather than per call site is what makes it impossible to state a figure that cannot
    be cited.
    """
    for definition in registry.definitions:
        record = executor.compute(definition.metric, definition.version)
        assert record.metric_version.strip()
        assert record.graph_path_identifier.strip()
        assert record.policy_citation_identifier.strip()
        assert record.lineage_identifier.strip()
        assert record.compiled_query_identifier.strip()

    undefined = _ratio(
        numerator=0,
        denominator=0,
        unrounded_value=None,
        undefined_reason=EMPTY_POPULATION,
    )
    assert undefined.is_undefined
    for field in (
        "metric_version",
        "graph_path_identifier",
        "policy_citation_identifier",
        "lineage_identifier",
    ):
        assert str(getattr(undefined, field)).strip()


@pytest.mark.parametrize(
    "missing",
    [
        "metric_version",
        "graph_path_identifier",
        "policy_citation_identifier",
        "lineage_identifier",
        "compiled_query_identifier",
    ],
)
def test_a_record_missing_a_provenance_field_is_rejected(missing: str) -> None:
    """Check 32. NEGATIVE CONTROL for check 31, one case per field.

    Parametrised so each field is its own failure: one combined assertion would pass
    even if four of the five were never checked.
    """
    with pytest.raises(MalformedResult, match="provenance field"):
        _ratio(**{missing: ""})


# --- The explicit undefined, checks 33-35 -----------------------------------


def test_an_empty_population_yields_an_explicit_undefined(executor) -> None:
    """Check 33, `AC7.1.11`, `BR3.3`.

    The spike's `pct()` returns a well-formatted `0.0` here, which is the condition a
    governed layer exists to surface dressed up as a publishable number. This unit does
    not inherit it.

    Driven through the record rather than through a contrived world: the invariant is
    what the record refuses, and it refuses a value on a zero denominator outright.
    """
    undefined = _ratio(
        numerator=0,
        denominator=0,
        unrounded_value=None,
        undefined_reason=EMPTY_POPULATION,
    )
    assert undefined.is_undefined
    assert undefined.unrounded_value is None
    assert undefined.undefined_reason == EMPTY_POPULATION
    assert undefined.numerator == 0 and undefined.denominator == 0

    with pytest.raises(MalformedResult, match="empty population carries a value"):
        _ratio(numerator=0, denominator=0, unrounded_value=0.0)


def test_the_undefined_record_has_no_bare_number_accessor() -> None:
    """Check 34. NEGATIVE CONTROL for check 33.

    There is deliberately no accessor returning a number, so a caller cannot extract a
    figure without deciding what to render for the undefined case. If one is ever added,
    this fails.
    """
    undefined = _ratio(
        numerator=0,
        denominator=0,
        unrounded_value=None,
        undefined_reason=EMPTY_POPULATION,
    )
    numeric_attributes = [
        name
        for name in dir(undefined)
        if not name.startswith("_")
        and isinstance(getattr(undefined, name, None), (int, float))
        and not isinstance(getattr(undefined, name, None), bool)
    ]
    assert set(numeric_attributes) <= {"numerator", "denominator"}, (
        f"the undefined record exposes numeric attributes {numeric_attributes}; a "
        f"caller "
        "could read a figure without handling the undefined case"
    )
    assert undefined.unrounded_value is None
    assert undefined.amount_minor_units is None


def test_a_money_result_over_an_empty_population_is_valid_not_malformed() -> None:
    """Check 35, `BR3.4`. SELF-PROVING: the naive invariant rejects this record.

    An earlier contract draft read "exactly one group is populated; a record with both
    or neither is malformed", which conflated WHICH group is selected with WHETHER its
    value is present. Under that reading a dollars-at-risk metric over an empty
    population - every quantity null - would be malformed in exactly the case the
    never-a-zero rule exists to surface.
    """
    money_undefined = MetricResultRecord(
        **_PROVENANCE,
        result_kind=terms.ResultKind.MONEY,
        undefined_reason=EMPTY_POPULATION,
    )
    assert money_undefined.is_undefined
    assert money_undefined.amount_minor_units is None
    assert money_undefined.numerator is None and money_undefined.denominator is None


# --- Group selection, checks 36-37 ------------------------------------------


def test_the_non_selected_quantity_group_is_all_null(executor, registry) -> None:
    """Check 36, `BR3.4`, `C11`."""
    for definition in registry.definitions:
        record = executor.compute(definition.metric, definition.version)
        if record.result_kind is terms.ResultKind.RATIO:
            assert record.amount_minor_units is None
            assert record.numerator is not None and record.denominator is not None
        else:
            assert record.numerator is None
            assert record.denominator is None
            assert record.unrounded_value is None


@pytest.mark.parametrize(
    "kind,extra",
    [
        (terms.ResultKind.RATIO, {"amount_minor_units": 5}),
        (
            terms.ResultKind.MONEY,
            {"numerator": 1, "denominator": 2, "unrounded_value": 0.5},
        ),
    ],
)
def test_a_record_with_both_groups_populated_is_malformed(kind, extra) -> None:
    """Check 37. NEGATIVE CONTROL for check 36, in both directions."""
    fields = dict(_PROVENANCE, result_kind=kind)
    if kind is terms.ResultKind.RATIO:
        fields.update(numerator=1, denominator=2, unrounded_value=0.5)
    else:
        fields.update(amount_minor_units=7)
    fields.update(extra)
    with pytest.raises(MalformedResult, match="non-selected group"):
        MetricResultRecord(**fields)


# --- Shared denominator, check 38 -------------------------------------------


def test_definitions_five_and_six_share_a_denominator_on_every_record(executor) -> None:
    """Check 38, `AC7.1.13`, `NFR4.2`, `BR1.4`. SELF-PROVING.

    Equal denominators with an empty field is the failure: the sharing has to be STATED,
    not inferred by a reader who happens to notice two numbers match.
    """
    five = executor.compute(
        terms.MetricName.FIRST_PASS_LINE_DENIAL_RATE, terms.MetricVersion("4.2")
    )
    six = executor.compute(
        terms.MetricName.AUTHORIZATION_DEFECT_SLICE, terms.MetricVersion("1.0")
    )
    assert five.denominator == six.denominator
    assert six.metric_name in five.shared_denominator_definitions
    assert five.metric_name in six.shared_denominator_definitions


# --- The division, checks 39-40 ---------------------------------------------


def test_the_query_returns_integers_and_the_division_happens_in_python(
    executor, warehouse, registry
) -> None:
    """Check 39, `BR3.2`.

    The compiled query returns integer counts; the quotient is computed outside it. That
    is what lets an empty population reach the record as an undefined rather than as a
    value the engine invented.
    """
    from meaninggate.semantic_layer.compiler import (
        MetricQueryCompiler,
        TypedMetricRequest,
    )

    definition = registry.resolve(
        terms.MetricName.FIRST_PASS_LINE_DENIAL_RATE, terms.MetricVersion("4.2")
    )
    compiled = MetricQueryCompiler().compile(
        TypedMetricRequest(
            metric=definition.metric,
            version=definition.version,
            time_anchor=definition.time_anchor,
        ),
        definition,
    )
    row = warehouse.execute(
        compiled.statements[0], list(compiled.parameter_sequence)
    ).fetchone()
    assert all(isinstance(value, int) for value in row), (
        f"the query returned {[type(v).__name__ for v in row]}; integer counts only"
    )
    assert "/" not in compiled.statements[0], "the query performs a division"

    record = executor.compute(definition.metric, definition.version)
    assert record.unrounded_value == record.numerator / record.denominator


def test_dividing_in_the_query_over_an_empty_population_is_non_numeric(
    warehouse,
) -> None:
    """Check 40. NEGATIVE CONTROL for check 39, and it measures the engine's behaviour.

    The engine does NOT raise on division by zero: it returns infinity, and zero over
    zero returns not-a-number. Both format as text and survive arithmetic, which is why
    a rate computed in the query over an empty population is worse than useless - it is
    publishable.
    """
    import math

    over_zero = warehouse.execute("SELECT 1.0 / 0").fetchone()[0]
    zero_over_zero = warehouse.execute("SELECT 0.0 / 0").fetchone()[0]
    assert (
        over_zero is None or math.isinf(float(over_zero)) or over_zero != over_zero
    ), f"expected infinity or NULL from n/0, got {over_zero!r}"
    assert (
        zero_over_zero is None
        or (isinstance(zero_over_zero, float) and math.isnan(zero_over_zero))
        or zero_over_zero != zero_over_zero
    ), f"expected not-a-number or NULL from 0/0, got {zero_over_zero!r}"


# --- Engine errors, checks 78-79 --------------------------------------------


def test_an_engine_failure_propagates_with_its_cause(graph) -> None:
    """Check 78, `BR3.8`.

    The failure names the metric and the population source, so a reader knows what could
    not be asked rather than seeing an empty answer.
    """

    class BrokenWarehouse:
        def execute(self, *_args, **_kwargs):
            raise RuntimeError(
                "Catalog Error: Table with name CLM_LN_FACT does not exist"
            )

    executor = MetricQueryExecutor(warehouse=BrokenWarehouse(), graph=graph)
    with pytest.raises(ExecutionError) as raised:
        executor.compute(
            terms.MetricName.FIRST_PASS_LINE_DENIAL_RATE, terms.MetricVersion("4.2")
        )
    message = str(raised.value)
    assert "first_pass_line_denial_rate" in message
    assert "warehouse" in message
    assert "Catalog Error" in message, "the underlying cause was swallowed"


def test_an_engine_failure_is_never_an_undefined_result(graph) -> None:
    """Check 79. NEGATIVE CONTROL for check 78.

    An engine failure rendered as an undefined result would be indistinguishable from
    the ONE honest case the undefined is reserved for - a correctly asked question over
    an empty population. Distinguished by TYPE, so a caller cannot mistake one for the
    other.
    """

    class BrokenWarehouse:
        def execute(self, *_args, **_kwargs):
            raise RuntimeError("disk I/O error")

    executor = MetricQueryExecutor(warehouse=BrokenWarehouse(), graph=graph)
    try:
        record = executor.compute(
            terms.MetricName.FIRST_PASS_LINE_DENIAL_RATE, terms.MetricVersion("4.2")
        )
    except ExecutionError as error:
        assert not isinstance(error, MetricResultRecord)
        assert EMPTY_POPULATION not in str(error), (
            "the failure was described as an empty population"
        )
        return
    pytest.fail(
        f"an engine failure produced a record instead of raising: {record!r}. An "
        f"undefined "
        "result and a failed query must not be the same thing."
    )


def test_a_ratio_whose_value_disagrees_with_its_integers_is_malformed() -> None:
    """NEGATIVE CONTROL for the integers-are-primary invariant, added after review.

    The reviewer constructed `MetricResultRecord(numerator=56, denominator=530,
    unrounded_value=99.99)` and it built without error: correct integers, a wrong float,
    every other invariant satisfied. The executor always computes the quotient
    correctly, so nothing in the current architecture produces such a record - but the
    executor is not the only construction site. A `dataclasses.replace` mutating one of
    the three ratio fields produces exactly this, silently, and the result is a figure
    that cannot be reconciled with its own provenance.

    Asserted in BOTH directions: a disagreeing value is refused, and the exact quotient
    is accepted. Without the second half this test would pass against a record that
    refuses every value.
    """
    with pytest.raises(MalformedResult, match="disagrees with"):
        _ratio(unrounded_value=99.99)
    with pytest.raises(MalformedResult, match="disagrees with"):
        _ratio(numerator=57)  # integers changed, value left stale

    exact = _ratio(numerator=56, denominator=530, unrounded_value=56 / 530)
    assert exact.unrounded_value == 56 / 530
