"""The seven metric definitions, held as DATA (`BR1.1`, `BR1.3`, `AC7.1.1`).

Each definition carries what the reference spike carried as comments: grain, numerator,
exclusions, time anchor, owner, version, and confusable neighbours. That is the unit's
whole content, and it is why a reader and a governed model can both tell one definition
from its neighbour on stated grounds.

EVERY ELIGIBILITY RULE ON THE GOVERNED PATH EXISTS HERE EXACTLY ONCE (`BR1.1`,
`AC7.1.15`). No equivalent predicate is implemented as a filter elsewhere in the
package; check 49 scans for one. The deliberate exception is
`synthetic_data.eligibility`, which is the INDEPENDENT ORACLE on the other side of the
exact diff - two derivations of one rule is what makes a zero diff mean something, and
that exception is argued in that module's own docstring.

No code literal appears below: every code is named through `value_sets` (`BR1.2`, check
47).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from meaninggate.semantic_layer import value_sets
from meaninggate.semantic_layer.terms import (
    Comparison,
    Grain,
    MetricName,
    MetricVersion,
    PopulationSource,
    ResultKind,
    TimeAnchor,
    ValueSetName,
    WarehouseColumn,
)


@dataclass(frozen=True, slots=True)
class Predicate:
    """One column compared against one named value set, or a boolean column tested.

    A declaration, not SQL. `predicates.py` turns it into null-safe text; nothing here
    knows what the emitted form looks like, which is what keeps the null-safety a
    property of the emitter rather than of whoever wrote the definition (`D2`).
    """

    column: WarehouseColumn
    comparison: Comparison
    value_set_name: ValueSetName | None = None

    def __post_init__(self) -> None:
        needs_set = self.comparison is not Comparison.IS_TRUE
        if needs_set and self.value_set_name is None:
            raise ValueError(
                f"{self.comparison.value} over {self.column.value} needs a value set; "
                f"a "
                "predicate with no named set would have to carry a code literal"
            )
        if not needs_set and self.value_set_name is not None:
            raise ValueError(
                f"{self.comparison.value} over {self.column.value} takes no value set"
            )
        if self.value_set_name is not None:
            value_sets.resolve(self.value_set_name)  # refuses an unknown name at import


@dataclass(frozen=True, slots=True)
class MetricDefinition:
    """One named metric, with all seven descriptive fields plus its compilation "
    "inputs."""

    metric: MetricName
    version: MetricVersion
    grain: Grain
    population_source: PopulationSource
    result_kind: ResultKind
    time_anchor: TimeAnchor
    owner: str
    numerator_description: str
    numerator_any_of: tuple[Predicate, ...]
    exclusions: tuple[Predicate, ...]
    numerator_none_of: tuple[Predicate, ...] = ()
    confusable_neighbours: tuple[MetricName, ...] = ()
    shared_denominator_with: tuple[MetricName, ...] = ()
    exclusion_descriptions: tuple[str, ...] = field(default_factory=tuple)
    #: `components.md` declares both of these as MetricDefinition attributes. An earlier
    #: draft of this module omitted them and the executor guessed instead, which failed
    #: on the first end-to-end run: an arbitrary claim line reaches no policy.
    #: Provenance is DEFINITION DATA, not a guess (`NFR4.1`, `VC-6`).
    #:
    #: The reason code whose governing policy this definition cites. The generated world
    #: governs exactly ONE code - CARC 197, the authorization defect - so every
    #: definition resolves to that policy today. That is a property of the generated
    #: world, not a claim that every denial-rate definition is authorization-governed,
    #: and it is recorded here rather than hidden: a richer world would give each
    #: definition its own citation.
    policy_reason_code_value_set: ValueSetName | None = None
    #: The traversal whose resolved path the result record carries.
    graph_path_traversal: str = "line_to_policy"

    def __post_init__(self) -> None:
        if self.metric in self.confusable_neighbours:
            raise ValueError(
                f"{self.metric.value} names itself as a confusable neighbour"
            )
        if self.metric in self.shared_denominator_with:
            raise ValueError(
                f"{self.metric.value} names itself as sharing its own denominator"
            )
        if self.result_kind is ResultKind.RATIO and not self.numerator_any_of:
            raise ValueError(
                f"{self.metric.value} is a ratio with no numerator predicate"
            )


_LINE_FIRST_PASS_EXCLUSIONS: tuple[Predicate, ...] = (
    Predicate(
        column=WarehouseColumn.ADJUSTMENT_TYPE_CODE,
        comparison=Comparison.IN_VALUE_SET,
        value_set_name=value_sets.REVERSAL_ADJUSTMENT_TYPE_CODES.value_set_name,
    ),
    Predicate(
        column=WarehouseColumn.ADJUSTMENT_REASON_CODE,
        comparison=Comparison.IN_VALUE_SET,
        value_set_name=value_sets.DUPLICATE_REASON_CODES.value_set_name,
    ),
)
_FIRST_PASS_DESCRIPTIONS = (
    "reversals, identified by the adjustment type code",
    "duplicates, identified by the adjustment reason code",
)

_DENIED_LINE = Predicate(
    column=WarehouseColumn.ADJUSTMENT_REASON_CODE,
    comparison=Comparison.IN_VALUE_SET,
    value_set_name=value_sets.DENIAL_ADJUSTMENT_REASON_CODES.value_set_name,
)
_PATIENT_RESPONSIBILITY = Predicate(
    column=WarehouseColumn.ADJUSTMENT_GROUP_CODE,
    comparison=Comparison.IN_VALUE_SET,
    value_set_name=value_sets.PATIENT_RESPONSIBILITY_GROUP_CODES.value_set_name,
)

DEFINITION_ONE = MetricDefinition(
    metric=MetricName.NAIVE_HEADER_WITH_FRONT_END_REJECTIONS,
    version=MetricVersion("1.0"),
    grain=Grain.CLAIM_HEADER,
    # MEASURED: the warehouse holds no row for a front-end rejection - 485 distinct
    # claims against a true 500 - so this definition's denominator is not in the table
    # at all. The graph carries all of them. A warehouse-sourced version returns a
    # believable 22.7% where the truth is 25.0%, and every other criterion still passes
    # (`BR1.5`, `D4`).
    population_source=PopulationSource.SEMANTIC_GRAPH,
    result_kind=ResultKind.RATIO,
    time_anchor=TimeAnchor.RECEIVED_DATE,
    owner="Revenue Integrity",
    numerator_description=(
        "Claims denied at header level UNIONED with front-end rejections. The widest "
        "definition, and the union is why: a front-end rejection is not a denial, but "
        "this "
        "definition counts it anyway. That conflation is what the demonstration "
        "exposes."
    ),
    numerator_any_of=(
        Predicate(
            column=WarehouseColumn.HEADER_DENIAL_FLAG, comparison=Comparison.IS_TRUE
        ),
    ),
    exclusions=(),
    exclusion_descriptions=("nothing; every submitted claim is in the denominator",),
    confusable_neighbours=(MetricName.HEADER_GRAIN_WITH_DUPLICATES_AND_REVERSALS,),
    policy_reason_code_value_set=value_sets.AUTHORIZATION_DEFECT_REASON_CODES.value_set_name,
)

DEFINITION_TWO = MetricDefinition(
    metric=MetricName.HEADER_GRAIN_WITH_DUPLICATES_AND_REVERSALS,
    version=MetricVersion("1.0"),
    grain=Grain.CLAIM_HEADER,
    population_source=PopulationSource.WAREHOUSE,
    result_kind=ResultKind.RATIO,
    time_anchor=TimeAnchor.RECEIVED_DATE,
    owner="Revenue Integrity",
    # The neighbour is named, NOT numbered (gate revision 8, row 29). An ordinal makes
    # this string hand a model reading `list_metrics` a bare `1` with no marker, which
    # check 1 then refuses; the metric's own name carries more meaning and no figure.
    numerator_description=(
        "Claims denied at header level, adjudicated claims only. Excludes front-end "
        "rejections from the denominator, which is why its denominator is smaller than "
        "that of naive_header_with_front_end_rejections."
    ),
    numerator_any_of=(
        Predicate(
            column=WarehouseColumn.HEADER_DENIAL_FLAG, comparison=Comparison.IS_TRUE
        ),
    ),
    exclusions=(),
    exclusion_descriptions=(
        "front-end rejections, which are absent from the warehouse by construction",
    ),
    confusable_neighbours=(MetricName.NAIVE_HEADER_WITH_FRONT_END_REJECTIONS,),
    policy_reason_code_value_set=value_sets.AUTHORIZATION_DEFECT_REASON_CODES.value_set_name,
)

DEFINITION_THREE = MetricDefinition(
    metric=MetricName.LINE_GRAIN_WITH_PATIENT_RESPONSIBILITY_DUPLICATES_AND_REVERSALS,
    version=MetricVersion("1.0"),
    grain=Grain.SERVICE_LINE,
    population_source=PopulationSource.WAREHOUSE,
    result_kind=ResultKind.RATIO,
    time_anchor=TimeAnchor.SERVICE_DATE,
    owner="Revenue Cycle Analytics",
    numerator_description=(
        "Service lines denied OR carrying patient responsibility, counting reversals "
        "and "
        "duplicates. Miscounting PR as a denial is the most common real-world error "
        "this "
        "project's thesis is about."
    ),
    numerator_any_of=(_DENIED_LINE, _PATIENT_RESPONSIBILITY),
    exclusions=(),
    exclusion_descriptions=("nothing at line level",),
    confusable_neighbours=(
        MetricName.LINE_GRAIN_EXCLUDING_REVERSALS_AND_DUPLICATES,
        MetricName.FIRST_PASS_LINE_DENIAL_RATE,
    ),
    policy_reason_code_value_set=value_sets.AUTHORIZATION_DEFECT_REASON_CODES.value_set_name,
)

DEFINITION_FOUR = MetricDefinition(
    metric=MetricName.LINE_GRAIN_EXCLUDING_REVERSALS_AND_DUPLICATES,
    version=MetricVersion("1.0"),
    grain=Grain.SERVICE_LINE,
    population_source=PopulationSource.WAREHOUSE,
    result_kind=ResultKind.RATIO,
    time_anchor=TimeAnchor.SERVICE_DATE,
    owner="Revenue Cycle Analytics",
    # Named, not numbered - see DEFINITION_TWO's note (gate revision 8, row 29).
    numerator_description=(
        "Service lines denied OR carrying patient responsibility, first-pass only. "
        "Still "
        "counts PR as a denial, which is the whole gap between this and "
        "first_pass_line_denial_rate."
    ),
    numerator_any_of=(_DENIED_LINE, _PATIENT_RESPONSIBILITY),
    exclusions=_LINE_FIRST_PASS_EXCLUSIONS,
    exclusion_descriptions=_FIRST_PASS_DESCRIPTIONS,
    confusable_neighbours=(MetricName.FIRST_PASS_LINE_DENIAL_RATE,),
    policy_reason_code_value_set=value_sets.AUTHORIZATION_DEFECT_REASON_CODES.value_set_name,
)

DEFINITION_FIVE = MetricDefinition(
    metric=MetricName.FIRST_PASS_LINE_DENIAL_RATE,
    version=MetricVersion("4.2"),
    grain=Grain.SERVICE_LINE,
    population_source=PopulationSource.WAREHOUSE,
    result_kind=ResultKind.RATIO,
    time_anchor=TimeAnchor.SERVICE_DATE,
    owner="Revenue Integrity",
    numerator_description=(
        "THE GOVERNED DEFINITION. First-pass service lines denied, with patient "
        "responsibility correctly NOT counted as a denial. This is the one the "
        "governed path "
        "computes and the one the manifest's governed_denial_rate records."
    ),
    numerator_any_of=(_DENIED_LINE,),
    # DEFENSIVE AND PROVABLY REDUNDANT AGAINST THIS GENERATED WORLD, and kept
    # deliberately. Measured at 20,000 claims: all 1,018 patient-responsibility lines
    # carry reason code '2', and NONE carries a denial code - so `CARC_CD IN denial`
    # already excludes every one of them and dropping this clause changes the numerator
    # by zero.
    #
    # It stays because it states the SEMANTIC rule this definition exists to embody:
    # patient responsibility is not a denial. The redundancy is a property of the
    # generator, not of X12, and if a PR line ever carried a denial code the clause is
    # the only thing that would keep definition 5 correct.
    # `test_patient_responsibility_lines_carry_no_denial_code` asserts the redundancy as
    # a KNOWN fact so nobody removes the clause believing it is dead.
    numerator_none_of=(_PATIENT_RESPONSIBILITY,),
    exclusions=_LINE_FIRST_PASS_EXCLUSIONS,
    exclusion_descriptions=_FIRST_PASS_DESCRIPTIONS,
    confusable_neighbours=(
        MetricName.LINE_GRAIN_EXCLUDING_REVERSALS_AND_DUPLICATES,
        MetricName.AUTHORIZATION_DEFECT_SLICE,
    ),
    policy_reason_code_value_set=value_sets.AUTHORIZATION_DEFECT_REASON_CODES.value_set_name,
    shared_denominator_with=(MetricName.AUTHORIZATION_DEFECT_SLICE,),
)

DEFINITION_SIX = MetricDefinition(
    metric=MetricName.AUTHORIZATION_DEFECT_SLICE,
    version=MetricVersion("1.0"),
    grain=Grain.SERVICE_LINE,
    population_source=PopulationSource.WAREHOUSE,
    result_kind=ResultKind.RATIO,
    time_anchor=TimeAnchor.SERVICE_DATE,
    owner="Utilization Management",
    # Named, not numbered - see DEFINITION_TWO's note (gate revision 8, row 29).
    numerator_description=(
        "First-pass service lines denied for an authorization defect specifically. "
        "SHARES "
        "ITS DENOMINATOR with first_pass_line_denial_rate: the same eligible "
        "population, a narrower numerator."
    ),
    numerator_any_of=(
        Predicate(
            column=WarehouseColumn.ADJUSTMENT_REASON_CODE,
            comparison=Comparison.IN_VALUE_SET,
            value_set_name=value_sets.AUTHORIZATION_DEFECT_REASON_CODES.value_set_name,
        ),
    ),
    numerator_none_of=(_PATIENT_RESPONSIBILITY,),
    exclusions=_LINE_FIRST_PASS_EXCLUSIONS,
    exclusion_descriptions=_FIRST_PASS_DESCRIPTIONS,
    confusable_neighbours=(MetricName.FIRST_PASS_LINE_DENIAL_RATE,),
    policy_reason_code_value_set=value_sets.AUTHORIZATION_DEFECT_REASON_CODES.value_set_name,
    shared_denominator_with=(MetricName.FIRST_PASS_LINE_DENIAL_RATE,),
)

DOLLARS_AT_RISK = MetricDefinition(
    metric=MetricName.DOLLARS_AT_RISK,
    version=MetricVersion("1.0"),
    grain=Grain.SERVICE_LINE,
    population_source=PopulationSource.WAREHOUSE,
    result_kind=ResultKind.MONEY,
    time_anchor=TimeAnchor.SERVICE_DATE,
    owner="Revenue Integrity",
    numerator_description=(
        "Charged amount on first-pass denied service lines, in minor units. A MONEY "
        "result: "
        "it carries an amount and the four provenance fields, not a numerator and "
        "denominator. No acceptance criterion states its expected figure - that target "
        "is "
        "owed by the verification unit."
    ),
    numerator_any_of=(_DENIED_LINE,),
    numerator_none_of=(_PATIENT_RESPONSIBILITY,),
    exclusions=_LINE_FIRST_PASS_EXCLUSIONS,
    exclusion_descriptions=_FIRST_PASS_DESCRIPTIONS,
    confusable_neighbours=(MetricName.FIRST_PASS_LINE_DENIAL_RATE,),
    policy_reason_code_value_set=value_sets.AUTHORIZATION_DEFECT_REASON_CODES.value_set_name,
)

ALL_DEFINITIONS: tuple[MetricDefinition, ...] = (
    DEFINITION_ONE,
    DEFINITION_TWO,
    DEFINITION_THREE,
    DEFINITION_FOUR,
    DEFINITION_FIVE,
    DEFINITION_SIX,
    DOLLARS_AT_RISK,
)
