"""Deterministic compilation of a typed request into a query (`BR2.1`-`BR2.10`, `D1`).

THE ONLY MODULE IN THIS UNIT THAT CONSTRUCTS QUERY TEXT, and it holds no database driver
- so it cannot execute what it builds. `executor.py` holds the driver and no text, so it
cannot alter what it runs. Checks 59 and 61 are two separate scans with two separate
allowlists, and the split is what makes both halves checkable.

`AC9.2.2` names "the semantic compiler" as a permitted location for cursor-execute call
sites. That is read at UNIT granularity: the criterion predates any module
decomposition, and `components.md` requires the executor to be "the only governed
component that talks to the warehouse". Read at module granularity the criterion would
forbid the split; read at unit granularity it is satisfied exactly, and the split
STRENGTHENS what it protects - one module of eight can reach the driver, and it holds no
SQL.

EVERY COMPILED QUERY CARRIES AN EXPLICIT `ORDER BY`, UNCONDITIONALLY (`BR2.9`,
`NFR2.2`). The contract's `mandatory_ordering` block states the rule with no qualifier
and names the enforcement as "the compiler emits ORDER BY unconditionally". An earlier
draft of this unit's design scoped it to multi-row queries and called the practice
satisfied vacuously; that would have permitted a compiler that never emits the clause,
and the first grouped metric added later would inherit the instability silently.
Measured on this engine: GROUP BY without ORDER BY produced 21, then 22, then 24
distinct row orderings across three separate 30-run measurements.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import StrEnum

from meaninggate.semantic_layer import predicates
from meaninggate.semantic_layer.definitions import MetricDefinition
from meaninggate.semantic_layer.terms import (
    CompiledQueryIdentifier,
    Grain,
    LineageIdentifier,
    MetricName,
    MetricVersion,
    PopulationSource,
    RequestIdentifier,
    ResultKind,
    TimeAnchor,
    WarehouseColumn,
)

TABLE_NAME = "CLM_LN_FACT"

#: The ordering clause. A scalar aggregate returns one row, so ordering by the first
#: output column is total - but it is emitted regardless, because the enforcement named
#: by the contract is unconditional emission rather than a judgement about which queries
#: need it.
ORDER_BY_CLAUSE = "ORDER BY 1"


def _already_ordered(statement: str) -> bool:
    """True when a statement already carries its own ordering clause.

    The graph path emits `ORDER BY ?total` on each of its statements because the alias
    is the only total ordering available there. Appending a second clause is a parse
    error, so the check is for presence rather than for a particular form - and check 19
    asserts every statement ends up with one either way.
    """
    return "ORDER BY" in statement.upper()


class CompilationError(Exception):
    """A request that cannot be compiled. Never caught broadly."""


@dataclass(frozen=True, slots=True)
class CompilerFaults:
    """TEST-ONLY seams that make the compiler build a KNOWN-WRONG query.

    They exist so checks 13, 15, 17 and 45 can prove their controls fire against the
    actual measured wrong answers rather than against a description of them. Every field
    defaults to the correct behaviour, and check 80 asserts these field names appear in
    no non-test file - a seam reachable from production is a way to compile the wrong
    query.
    """

    #: Count rows where the grain says count distinct claims. Measured consequence: the
    #: header-grain answer stops matching the oracle.
    force_line_grain_aggregation: bool = False
    #: Treat the adjustment TYPE code's duplicate marker as the duplicate test. Measured
    #: consequence: definitions 5 and 6 go to numerator 0, because 'D' means DENIED.
    read_type_code_as_duplicate: bool = False
    #: Add the CLAIM's status column to a line-grain numerator. Measured consequence:
    #: definition 3's numerator inflates from 191 to 403.
    add_claim_status_to_line_numerator: bool = False
    #: Compile the graph-sourced definition against the warehouse. Measured consequence:
    #: 110/485, a believable 22.7%, where the truth is 125/500.
    force_warehouse_for_graph_definition: bool = False
    #: Emit exclusions without their null clause. Measured consequence: 26 rows where
    #: 826 is correct.
    disable_null_safety: bool = False
    #: Omit the ordering clause, for the ordering scan's negative control.
    omit_order_by: bool = False


_NO_FAULTS = CompilerFaults()


@dataclass(frozen=True, slots=True)
class TypedMetricRequest:
    """What a caller - including the governed model - may ask for (`BR3.1`, `BR4.2`).

    Every field is an enumeration, a `NewType` identifier or a date. NO field is a bare
    `str`, no field is a query fragment, and no field is an arbitrary predicate. Check
    54 resolves these annotations to prove it, which mechanises the governance claim
    rather than leaving it to code review.
    """

    metric: MetricName
    version: MetricVersion
    time_anchor: TimeAnchor

    @property
    def request_identifier(self) -> RequestIdentifier:
        """Derived from the request's CONTENT - never a clock, counter or builtin hash.

        `hash()` over a string is per-process randomised, so an identifier derived from
        it would differ between runs while looking stable within one.
        """
        material = f"{self.metric.value}|{self.version}|{self.time_anchor.value}"
        digest = hashlib.blake2b(material.encode("ascii"), digest_size=8).hexdigest()
        return RequestIdentifier(f"req-{digest}")


class StatementShape(StrEnum):
    """How the executor reads a compiled query's statements.

    The SQL path is ONE statement returning numerator and denominator as two columns.
    The graph path is TWO statements each returning one count, because SPARQL has no
    equivalent of a filtered aggregate over the same pattern. Modelling that as a tuple
    plus a shape - rather than one string with a separator - is what lets the ordering
    clause be appended to EVERY statement and lets check 19 scan each one.
    """

    ONE_ROW_TWO_COLUMNS = "one_row_two_columns"
    TWO_STATEMENTS_ONE_COLUMN = "two_statements_one_column"


@dataclass(frozen=True, slots=True)
class CompiledMetricQuery:
    """Query statements plus the values to bind, in placeholder order."""

    compiled_query_identifier: CompiledQueryIdentifier
    request_identifier: RequestIdentifier
    metric: MetricName
    statements: tuple[str, ...]
    statement_shape: StatementShape
    parameter_sequence: tuple[object, ...]
    aggregation_grain: Grain
    population_source: PopulationSource
    result_kind: ResultKind
    lineage_identifier: LineageIdentifier
    shared_denominator_with: tuple[MetricName, ...] = field(default_factory=tuple)


class MetricQueryCompiler:
    """Turns a typed request plus its resolved definition into a deterministic query."""

    def __init__(self, *, faults: CompilerFaults | None = None) -> None:
        self._faults = faults or _NO_FAULTS

    def compile(
        self, request: TypedMetricRequest, definition: MetricDefinition
    ) -> CompiledMetricQuery:
        if definition.metric is not request.metric:
            raise CompilationError(
                f"request names {request.metric.value} but the definition is "
                f"{definition.metric.value}"
            )

        source = definition.population_source
        if (
            source is PopulationSource.SEMANTIC_GRAPH
            and self._faults.force_warehouse_for_graph_definition
        ):
            source = PopulationSource.WAREHOUSE

        if source is PopulationSource.SEMANTIC_GRAPH:
            statements, parameters, shape = self._compile_graph(definition)
        else:
            statements, parameters, shape = self._compile_warehouse(definition)

        # UNCONDITIONAL, and applied to EVERY statement rather than to a joined string.
        # An earlier draft appended once to the whole text, which for the two-statement
        # graph path produced `ORDER BY ?total ORDER BY 1` and failed to parse.
        # Per-statement is both correct and what makes the rule genuinely unconditional.
        if not self._faults.omit_order_by:
            statements = tuple(
                statement
                if _already_ordered(statement)
                else f"{statement} {ORDER_BY_CLAUSE}"
                for statement in statements
            )

        material = f"{request.request_identifier}|{statements}|{parameters}"
        digest = hashlib.blake2b(material.encode("utf-8"), digest_size=8).hexdigest()
        return CompiledMetricQuery(
            compiled_query_identifier=CompiledQueryIdentifier(f"cq-{digest}"),
            request_identifier=request.request_identifier,
            metric=definition.metric,
            statements=statements,
            statement_shape=shape,
            parameter_sequence=parameters,
            aggregation_grain=definition.grain,
            population_source=source,
            result_kind=definition.result_kind,
            lineage_identifier=LineageIdentifier(
                f"lin-{definition.metric.value}-{definition.version}-{digest}"
            ),
            shared_denominator_with=definition.shared_denominator_with,
        )

    # --- the warehouse path -------------------------------------------------

    def _compile_warehouse(
        self, definition: MetricDefinition
    ) -> tuple[tuple[str, ...], tuple[object, ...], StatementShape]:
        null_safe = not self._faults.disable_null_safety
        parameters: list[object] = []

        grain = definition.grain
        if self._faults.force_line_grain_aggregation:
            grain = Grain.SERVICE_LINE

        numerator_parts: list[str] = []
        emitted = predicates.emit_any_of(
            definition.numerator_any_of, null_safe=null_safe
        )
        numerator_parts.append(emitted.text)
        parameters.extend(emitted.parameters)

        if self._faults.add_claim_status_to_line_numerator:
            # The measured mistake: the row carries the CLAIM's status, so this inflates
            # a line-grain numerator. Definition 3 goes from 191 to 403.
            numerator_parts.insert(0, f"{WarehouseColumn.CLAIM_STATUS_CODE.value} = ?")
            parameters.insert(0, "4")

        numerator_condition = (
            numerator_parts[0]
            if len(numerator_parts) == 1
            else "(" + " OR ".join(numerator_parts) + ")"
        )

        if definition.numerator_none_of:
            negated = predicates.emit_none_of(
                definition.numerator_none_of, null_safe=null_safe
            )
            numerator_condition = f"{numerator_condition} AND {negated.text}"
            parameters.extend(negated.parameters)

        exclusions = definition.exclusions
        if self._faults.read_type_code_as_duplicate and exclusions:
            # The measured mistake: read ADJ_TYP_CD's 'D' as the duplicate marker.
            # Because that value means DENIED, every denied line leaves the population
            # and the numerator goes to zero.
            from meaninggate.semantic_layer.definitions import Predicate
            from meaninggate.semantic_layer.terms import Comparison, ValueSetName

            exclusions = exclusions + (
                Predicate(
                    column=WarehouseColumn.ADJUSTMENT_TYPE_CODE,
                    comparison=Comparison.IN_VALUE_SET,
                    value_set_name=ValueSetName("denied_adjustment_type_codes"),
                ),
            )

        eligible = predicates.emit_exclusions(exclusions, null_safe=null_safe)

        if eligible is None:
            if definition.result_kind is ResultKind.MONEY:
                numerator = predicates.sum_expression(
                    WarehouseColumn.CHARGE_AMOUNT, condition=numerator_condition
                )
            else:
                numerator = predicates.count_expression(
                    grain, condition=numerator_condition
                )
            denominator = predicates.count_expression(grain)
            text = f"SELECT {numerator}, {denominator} FROM {TABLE_NAME}"
            return (text,), tuple(parameters), StatementShape.ONE_ROW_TWO_COLUMNS

        # The eligible-population condition appears TWICE - once inside the numerator
        # and once in the denominator - so its parameters are bound twice, in
        # placeholder order.
        #
        # A MONEY definition SUMS a money column rather than counting rows. An earlier
        # draft counted for every definition, so dollars-at-risk returned a row count
        # (56) where an amount in minor units was required - a number in the right shape
        # and the wrong units, which is exactly the kind of defect this unit produces
        # instead of an error.
        if definition.result_kind is ResultKind.MONEY:
            numerator = predicates.sum_expression(
                WarehouseColumn.CHARGE_AMOUNT,
                condition=f"{numerator_condition} AND {eligible.text}",
            )
        else:
            numerator = predicates.count_expression(
                grain, condition=f"{numerator_condition} AND {eligible.text}"
            )
        denominator = predicates.count_expression(grain, condition=eligible.text)
        ordered = tuple(parameters) + eligible.parameters + eligible.parameters
        text = f"SELECT {numerator}, {denominator} FROM {TABLE_NAME}"
        return (text,), ordered, StatementShape.ONE_ROW_TWO_COLUMNS

    # --- the graph path -----------------------------------------------------

    def _compile_graph(
        self, definition: MetricDefinition
    ) -> tuple[tuple[str, ...], tuple[object, ...], StatementShape]:
        """SPARQL for the one definition the warehouse cannot express (`BR1.5`, `D4`).

        MEASURED: the warehouse holds no row for a front-end rejection - 485 distinct
        claims against a true 500 - so this definition's denominator is not in the
        table. The graph materialises all of them.

        SPARQL, not SQL: the SQL-confinement scan keys on cursor-execute call sites
        rather than keywords precisely so it never flags this (`BR2.8`, `AC9.2.2`). A
        keyword scan for SELECT would flag every graph query in the ontology unit too.

        No parameter binding here because there is nothing to bind: the query names only
        IRIs the ontology unit minted and one status literal from a value set. No caller
        or model text reaches it.
        """
        from meaninggate.ontology import model

        denied = "4"
        numerator = (
            f"SELECT (COUNT(DISTINCT ?claim) AS ?total) WHERE {{ "
            f"?claim a <{model.CLAIM_CLASS}> . "
            f"{{ ?claim a <{model.REJECTION_CLASS}> }} UNION "
            f'{{ ?claim <{model.CLP02}> "{denied}" }} }} ORDER BY ?total'
        )
        denominator = (
            f"SELECT (COUNT(DISTINCT ?claim) AS ?total) "
            f"WHERE {{ ?claim a <{model.CLAIM_CLASS}> }} ORDER BY ?total"
        )
        return (
            (numerator, denominator),
            (),
            StatementShape.TWO_STATEMENTS_ONE_COLUMN,
        )
