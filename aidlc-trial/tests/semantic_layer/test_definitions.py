"""The definition registry: cicd checks 41-53.

THE REGISTRY'S FAILURE MODE IS THE QUIETEST IN THE UNIT. A wrong exclusion set produces
a plausible rate that every consumer reports confidently - no error, no type failure,
nothing to notice. Only the exact diff catches it, and the diff is one test in another
module. So the refusals here fire at CONSTRUCTION, while someone is looking.

CHECK 46 IS THE ONE THAT COULD SILENTLY BECOME A TAUTOLOGY. It compares this unit's own
literal names against the generator's constant. If `terms.py` ever imported that
constant, the assertion would compare a value against itself and could never detect
drift - so this module asserts the independence as well as the equality.
"""

from __future__ import annotations

import ast
from dataclasses import replace

import pytest

from meaninggate.semantic_layer import definitions as definition_module
from meaninggate.semantic_layer import terms, value_sets
from meaninggate.semantic_layer.registry import (
    DefinitionNotFound,
    DefinitionSetInvalid,
    MetricDefinitionRegistry,
)
from meaninggate.synthetic_data import eligibility
from tests.semantic_layer._support import (
    PLANTED_PYTHON_FILTER,
    UNIT_ROOT,
    parse,
    unit_module_paths,
)


@pytest.fixture(scope="module")
def registry() -> MetricDefinitionRegistry:
    return MetricDefinitionRegistry()


def test_the_registry_refuses_a_version_it_does_not_hold(
    registry: MetricDefinitionRegistry,
) -> None:
    """Check 41, `BR1.6`. Both the name and the version appear in the refusal.

    Serving a neighbouring version would make `metric_version` on the result record a
    lie, and that field is one of `VC-6`'s four provenance parts.
    """
    with pytest.raises(DefinitionNotFound) as raised:
        registry.resolve(terms.GOVERNED_METRIC, terms.MetricVersion("9.9"))
    message = str(raised.value)
    assert terms.GOVERNED_METRIC.value in message
    assert "9.9" in message


def test_the_registry_serves_a_version_it_holds(
    registry: MetricDefinitionRegistry,
) -> None:
    """Check 42. NEGATIVE CONTROL for check 41.

    Without it, check 41 passes against a registry that refuses everything - which would
    be a semantic layer that serves no metric at all.
    """
    definition = registry.resolve(terms.GOVERNED_METRIC, terms.GOVERNED_METRIC_VERSION)
    assert definition.metric is terms.GOVERNED_METRIC
    assert definition.version == terms.GOVERNED_METRIC_VERSION


def test_the_registry_refuses_more_than_one_graph_sourced_definition() -> None:
    """Check 43, `D4`. The load-time failure IS the assertion.

    Nobody required this refusal. It exists so a later mistake fails while someone is
    looking rather than quietly putting a second query language on the governed path.
    """
    doubled = tuple(
        replace(definition, population_source=terms.PopulationSource.SEMANTIC_GRAPH)
        if definition.metric
        in (
            definition_module.DEFINITION_ONE.metric,
            definition_module.DEFINITION_TWO.metric,
        )
        else definition
        for definition in definition_module.ALL_DEFINITIONS
    )
    with pytest.raises(DefinitionSetInvalid, match="semantic graph"):
        MetricDefinitionRegistry(doubled)


def test_exactly_one_definition_declares_the_graph_source(
    registry: MetricDefinitionRegistry,
) -> None:
    """Check 43's paired positive. Without it, check 43 passes against a registry that
    refuses ANY graph-sourced definition, which would make definition 1 uncomputable."""
    graph_sourced = [
        definition.metric
        for definition in registry.definitions
        if definition.population_source is terms.PopulationSource.SEMANTIC_GRAPH
    ]
    assert graph_sourced == [terms.MetricName.NAIVE_HEADER_WITH_FRONT_END_REJECTIONS]


def test_the_six_names_equal_the_generators_definition_names(
    registry: MetricDefinitionRegistry,
) -> None:
    """Check 46, `BR1.7`, `NFR3.2`. SET EQUALITY ACROSS TWO UNITS — and independence.

    The manifest keys its recorded figures by these strings, so drift means the exact
    diff has nothing to match against.

    THE SECOND HALF IS WHAT KEEPS THIS TEST HONEST. If `terms.py` imported
    `synthetic_data`'s `DEFINITION_NAMES` to declare these members, the equality below
    would compare a value against itself and could never fail. Asserting the absence of
    that import is what makes the comparison a real cross-unit check.
    """
    mine = registry.metric_names() - {terms.MetricName.DOLLARS_AT_RISK.value}
    assert mine == frozenset(eligibility.DEFINITION_NAMES)

    terms_source = (UNIT_ROOT / "terms.py").read_text(encoding="utf-8")
    imported: list[str] = []
    for node in ast.walk(ast.parse(terms_source)):
        if isinstance(node, ast.ImportFrom) and node.module:
            imported.append(node.module)
        elif isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
    offending = [name for name in imported if "synthetic_data" in name]
    assert not offending, (
        f"terms.py imports {offending}; the six names must be this unit's own literals "
        f"or "
        "the equality above is a tautology that can never detect drift"
    )


def test_no_definition_carries_a_bare_code_literal(
    registry: MetricDefinitionRegistry,
) -> None:
    """Check 47, `BR1.2`, `AC7.1.15`. Every code resolves through a named value set."""
    for definition in registry.definitions:
        predicates = (
            definition.numerator_any_of
            + definition.numerator_none_of
            + definition.exclusions
        )
        for predicate in predicates:
            if predicate.comparison is terms.Comparison.IS_TRUE:
                assert predicate.value_set_name is None
                continue
            assert predicate.value_set_name is not None, (
                f"{definition.metric.value} has a predicate over "
                f"{predicate.column.value} with no named value set"
            )
            value_sets.resolve(predicate.value_set_name)


def test_a_definition_with_a_bare_literal_is_detected() -> None:
    """Check 48. NEGATIVE CONTROL for check 47.

    The `Predicate` shape makes a bare literal UNREPRESENTABLE rather than merely
    detected: there is no field to put one in, and a comparison needing a set refuses
    construction without one. That is stronger than a scan, and this test proves the
    refusal fires.
    """
    with pytest.raises(ValueError, match="needs a value set"):
        definition_module.Predicate(
            column=terms.WarehouseColumn.ADJUSTMENT_REASON_CODE,
            comparison=terms.Comparison.IN_VALUE_SET,
        )
    with pytest.raises(KeyError, match="unknown value set"):
        definition_module.Predicate(
            column=terms.WarehouseColumn.ADJUSTMENT_REASON_CODE,
            comparison=terms.Comparison.IN_VALUE_SET,
            value_set_name=terms.ValueSetName("not_a_real_set"),
        )


def test_no_eligibility_predicate_exists_outside_a_definition() -> None:
    """Check 49, `BR1.1`, `AC7.1.15`.

    Two divergent implementations of one exclusion would let the plus-or-minus-1-point
    band quietly absorb the difference - which is the failure the band's narrowing
    exists to close.

    Scanned as a comparison against a CODE LITERAL in this unit's modules: the
    definitions name value sets, so any module comparing a column to a raw code string
    is re-implementing an eligibility rule. `value_sets.py` is where the codes
    legitimately live.
    """
    codes = {
        code
        for value_set in value_sets.ALL_VALUE_SETS
        for code in value_set.member_codes
    }
    offenders: list[str] = []
    for path in unit_module_paths():
        if path.name == "value_sets.py":
            continue
        for node in ast.walk(parse(path)):
            if isinstance(node, ast.Compare):
                for operand in [node.left, *node.comparators]:
                    if (
                        isinstance(operand, ast.Constant)
                        and isinstance(operand.value, str)
                        and operand.value in codes
                    ):
                        offenders.append(f"{path.name}:{node.lineno} {operand.value!r}")
    assert not offenders, (
        f"eligibility comparisons against code literals outside value_sets.py: "
        f"{offenders}"
    )


def test_the_predicate_scan_detects_a_planted_python_filter() -> None:
    """Check 50. NEGATIVE CONTROL for check 49.

    Without it, check 49 passes against a scan that matches nothing - and it currently
    finds nothing, so the control is the only thing proving the scan works at all.
    """
    codes = {
        code
        for value_set in value_sets.ALL_VALUE_SETS
        for code in value_set.member_codes
    }
    found: list[str] = []
    for node in ast.walk(ast.parse(PLANTED_PYTHON_FILTER)):
        if isinstance(node, ast.Compare):
            for operand in [node.left, *node.comparators]:
                if isinstance(operand, ast.Constant) and operand.value in codes:
                    found.append(str(operand.value))
                if isinstance(operand, ast.Tuple):
                    for element in operand.elts:
                        if isinstance(element, ast.Constant) and element.value in codes:
                            found.append(str(element.value))
    assert found, (
        "the scan failed to detect a planted Python filter re-implementing an exclusion"
    )


def test_every_definition_carries_all_seven_descriptive_fields(
    registry: MetricDefinitionRegistry,
) -> None:
    """Check 51, `BR1.3`, `BR4.3`, `AC7.1.1`.

    Without `confusable_neighbours` in particular the governed model cannot choose
    between two defensible definitions on stated grounds, and the semantic layer is just
    a query builder.
    """
    for descriptor in registry.list_descriptors():
        assert descriptor.grain in set(terms.Grain)
        assert descriptor.numerator_description.strip()
        assert descriptor.exclusions, (
            f"{descriptor.metric.value} describes no exclusions"
        )
        assert descriptor.time_anchor in set(terms.TimeAnchor)
        assert descriptor.owner.strip()
        assert descriptor.version.strip()
        assert descriptor.returns in set(terms.ResultKind)
        assert descriptor.confusable_neighbours, (
            f"{descriptor.metric.value} names no confusable neighbour; the field is "
            f"what "
            "lets the model choose on stated grounds"
        )
        assert descriptor.metric not in descriptor.confusable_neighbours


def test_a_descriptor_missing_confusable_neighbours_is_rejected() -> None:
    """Check 52. NEGATIVE CONTROL for check 51.

    A definition naming a neighbour the set does not hold is refused at construction, so
    a descriptor cannot advertise a metric that does not exist.
    """
    dangling = tuple(
        replace(
            definition,
            confusable_neighbours=(terms.MetricName.DOLLARS_AT_RISK,),
        )
        if definition.metric is definition_module.DEFINITION_ONE.metric
        else definition
        for definition in definition_module.ALL_DEFINITIONS
        if definition.metric is not terms.MetricName.DOLLARS_AT_RISK
    )
    with pytest.raises(DefinitionSetInvalid, match="confusable neighbour"):
        MetricDefinitionRegistry(dangling)

    with pytest.raises(ValueError, match="names itself"):
        replace(
            definition_module.DEFINITION_ONE,
            confusable_neighbours=(definition_module.DEFINITION_ONE.metric,),
        )


def test_the_metric_name_enumeration_has_exactly_seven_members() -> None:
    """Check 53, `BR4.4`, `C12`. A six-member enumeration IS the failure.

    With this enumeration the only way the governed model can name a metric, six members
    would make the governed path structurally unable to produce the dollar figure the
    contrast table requires.
    """
    assert len(list(terms.MetricName)) == 7
    assert terms.MetricName.DOLLARS_AT_RISK in set(terms.MetricName)
    assert len(terms.DENIAL_RATE_METRICS) == 6
    assert terms.MetricName.DOLLARS_AT_RISK not in terms.DENIAL_RATE_METRICS


def test_definitions_five_and_six_declare_each_other_as_sharing_a_denominator(
    registry: MetricDefinitionRegistry,
) -> None:
    """Check 38's definition half, `BR1.4`, `AC7.1.13`.

    Declared on BOTH, and the registry refuses an asymmetric declaration - so a reader
    never reconstructs the sharing from the order of the code.
    """
    five = registry.resolve(
        terms.MetricName.FIRST_PASS_LINE_DENIAL_RATE, terms.MetricVersion("4.2")
    )
    six = registry.resolve(
        terms.MetricName.AUTHORIZATION_DEFECT_SLICE, terms.MetricVersion("1.0")
    )
    assert six.metric in five.shared_denominator_with
    assert five.metric in six.shared_denominator_with

    asymmetric = tuple(
        replace(definition, shared_denominator_with=())
        if definition.metric is six.metric
        else definition
        for definition in definition_module.ALL_DEFINITIONS
    )
    with pytest.raises(DefinitionSetInvalid, match="the reverse is not declared"):
        MetricDefinitionRegistry(asymmetric)


def test_patient_responsibility_lines_carry_no_denial_code() -> None:
    """Definition 5's patient-responsibility clause is redundant: a KNOWN fact.

    MEASURED at 20,000 claims: all 1,018 patient-responsibility lines carry reason code
    '2' and NONE carries a denial code. So `CARC_CD IN denial` already excludes every
    one of them, and definition 5's `numerator_none_of` clause changes the numerator by
    zero.

    THE CLAUSE STAYS, and this test is why that is safe rather than sloppy. It states
    the semantic rule the definition exists to embody - patient responsibility is not a
    denial - and the redundancy is a property of the GENERATOR, not of X12. If a PR line
    ever carried a denial code, this test fails and the clause becomes the only thing
    keeping definition 5 correct.

    Without this test the clause looks dead and someone removes it, and definition 5
    silently starts counting patient responsibility as a denial the moment the generator
    changes. It was written after an earlier draft of the exact diff's mutation control
    mutated this very clause and found the numerator unchanged.
    """
    from meaninggate.synthetic_data.records import AdjustmentGroupCode
    from tests.semantic_layer._support import build_world

    world = build_world(7, 2000)
    responsibility = [
        line
        for line in world.claim_lines
        if line.adjustment_group_code is AdjustmentGroupCode.PATIENT_RESPONSIBILITY
    ]
    assert responsibility, "the world holds no patient-responsibility lines to check"
    carrying_denial = [
        line.claim_line_identifier
        for line in responsibility
        if line.carc and line.carc in eligibility.DENIAL_CARCS
    ]
    assert not carrying_denial, (
        f"{len(carrying_denial)} patient-responsibility lines carry a denial reason "
        f"code, e.g. "
        f"{carrying_denial[:3]}. Definition 5's numerator_none_of clause is no longer "
        f"redundant "
        "- it is now load-bearing, and the exact diff's mutation control must stop "
        "treating it "
        "as a no-op."
    )
