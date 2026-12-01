"""Null-safe predicate emission and the grain-to-aggregation mapping (`D2`, `D3`).

THIS MODULE EXISTS TO MAKE THE HIGHEST-SEVERITY DEFECT IN THE UNIT UNREPRESENTABLE.

MEASURED: `ADJ_TYP_CD` is null on 800 of 1,024 rows at seed 7, so `WHERE ADJ_TYP_CD NOT
IN ('R','D')` returned 26 rows where 826 is correct - a 97% loss of the eligible
population, surfacing as a rate that looks unremarkable. There is no error, no type
failure, and nothing to notice on review. A convention would have to be re-applied for
every exclusion in every future definition; a combinator cannot emit the bare form at
all.

EVERY VALUE IS BOUND, NEVER INTERPOLATED (`BR2.3`, `AC9.2.4`). Emission returns text
carrying only placeholders, plus the parameter sequence in the order the placeholders
appear. Check 25 asserts no bound value appears anywhere in the text, which is checkable
in a way that "we reviewed it" is not.
"""

from __future__ import annotations

from dataclasses import dataclass

from meaninggate.semantic_layer import value_sets
from meaninggate.semantic_layer.definitions import Predicate
from meaninggate.semantic_layer.terms import Comparison, Grain, WarehouseColumn


class PredicateError(Exception):
    """A predicate that cannot be emitted. Never caught broadly."""


@dataclass(frozen=True, slots=True)
class EmittedPredicate:
    """Text with placeholders, and the values to bind in placeholder order."""

    text: str
    parameters: tuple[object, ...]


def emit(predicate: Predicate, *, null_safe: bool = True) -> EmittedPredicate:
    """Emit one predicate.

    `null_safe=False` is a TEST-ONLY seam for check 11's negative control, which needs
    the bare form to exist somewhere in order to prove the inspection detects it. Check
    80 asserts the keyword appears in no non-test file, and nothing in this package
    passes it.
    """
    column = predicate.column.value

    if predicate.comparison is Comparison.IS_TRUE:
        # A boolean column. `DNL_FLG` is NOT NULL in the DDL, so there is no null case
        # to admit - but the emitted form says so explicitly rather than relying on the
        # reader knowing the schema.
        return EmittedPredicate(text=f"{column} IS TRUE", parameters=())

    if predicate.value_set_name is None:  # pragma: no cover - refused at construction
        raise PredicateError(
            f"{predicate.comparison.value} over {column} reached emission with no "
            f"value set"
        )

    value_set = value_sets.resolve(predicate.value_set_name)
    codes = value_set.member_codes
    placeholders = ", ".join("?" for _ in codes)

    if predicate.comparison is Comparison.IN_VALUE_SET:
        # A null column is not IN any set, which is what we want, so the positive form
        # needs no null clause. Stated because the asymmetry with the negative form is
        # the whole finding.
        return EmittedPredicate(
            text=f"{column} IN ({placeholders})", parameters=tuple(codes)
        )

    if predicate.comparison is Comparison.NOT_IN_VALUE_SET:
        if not null_safe:
            return EmittedPredicate(
                text=f"{column} NOT IN ({placeholders})", parameters=tuple(codes)
            )
        # THE LOAD-BEARING FORM. `NULL NOT IN (...)` is NULL, not TRUE, so a bare NOT IN
        # silently drops every null row. Measured: 26 rows returned where 826 is
        # correct.
        return EmittedPredicate(
            text=f"({column} IS NULL OR {column} NOT IN ({placeholders}))",
            parameters=tuple(codes),
        )

    if predicate.comparison is Comparison.EQUALS:
        return EmittedPredicate(text=f"{column} = ?", parameters=(codes[0],))

    if predicate.comparison is Comparison.NOT_EQUALS:
        if not null_safe:
            return EmittedPredicate(text=f"{column} <> ?", parameters=(codes[0],))
        return EmittedPredicate(
            text=f"({column} IS NULL OR {column} <> ?)", parameters=(codes[0],)
        )

    raise PredicateError(f"unhandled comparison {predicate.comparison!r}")


def emit_any_of(
    predicates: tuple[Predicate, ...], *, null_safe: bool = True
) -> EmittedPredicate:
    """Disjunction. An empty tuple is a programming error, not an empty condition."""
    if not predicates:
        raise PredicateError("emit_any_of received no predicates")
    parts = [emit(predicate, null_safe=null_safe) for predicate in predicates]
    text = " OR ".join(part.text for part in parts)
    if len(parts) > 1:
        text = f"({text})"
    return EmittedPredicate(
        text=text, parameters=tuple(v for part in parts for v in part.parameters)
    )


def emit_none_of(
    predicates: tuple[Predicate, ...], *, null_safe: bool = True
) -> EmittedPredicate:
    """Negated disjunction, null-safe.

    `NOT (a OR b)` over nullable columns is NULL when any operand is NULL, so the
    negation is expressed by inverting each operand rather than by wrapping the
    disjunction in NOT. That is the same trap as the bare NOT IN, one level up.
    """
    if not predicates:
        raise PredicateError("emit_none_of received no predicates")
    inverted: list[EmittedPredicate] = []
    for predicate in predicates:
        if predicate.comparison is Comparison.IN_VALUE_SET:
            flipped = Predicate(
                column=predicate.column,
                comparison=Comparison.NOT_IN_VALUE_SET,
                value_set_name=predicate.value_set_name,
            )
        elif predicate.comparison is Comparison.EQUALS:
            flipped = Predicate(
                column=predicate.column,
                comparison=Comparison.NOT_EQUALS,
                value_set_name=predicate.value_set_name,
            )
        else:
            raise PredicateError(
                f"cannot invert {predicate.comparison.value} over "
                f"{predicate.column.value}"
            )
        inverted.append(emit(flipped, null_safe=null_safe))
    text = " AND ".join(part.text for part in inverted)
    if len(inverted) > 1:
        text = f"({text})"
    return EmittedPredicate(
        text=text, parameters=tuple(v for part in inverted for v in part.parameters)
    )


def emit_exclusions(
    predicates: tuple[Predicate, ...], *, null_safe: bool = True
) -> EmittedPredicate | None:
    """The eligible-population condition: NONE of the exclusions hold.

    `None` when there are no exclusions, which is legitimate - definitions 1 and 3
    exclude nothing - and distinct from an exclusion that admits everything.
    """
    if not predicates:
        return None
    return emit_none_of(predicates, null_safe=null_safe)


#: The aggregation each grain counts (`BR2.2`, `AC7.1.14`). The compiler ACTS on the
#: definition's grain field rather than inferring it, so two definitions differing only
#: in grain compile to genuinely different aggregations.
#:
#: MEASURED: header facts are stored on EVERY line row - `DNL_FLG` and `CLP02_CD` are
#: both header grain in a line-grain table - so a row count over a header-grain
#: definition multiplies the answer by the average line count. A line-grain-only
#: compiler would satisfy every other requirement and get two of the six numbers wrong
#: with nothing saying why.
_GRAIN_SUBJECT: dict[Grain, str] = {
    Grain.CLAIM_HEADER: f"DISTINCT {WarehouseColumn.CLAIM_IDENTIFIER.value}",
    Grain.SERVICE_LINE: "*",
}


def sum_expression(column: WarehouseColumn, *, condition: str) -> str:
    """A filtered SUM over a money column, for a MONEY result (`C3`).

    The column is `BIGINT` holding MINOR UNITS, never a float: SUM over a float column
    is order-dependent because floating-point addition is not associative, and the
    measured row-ordering instability is exactly the condition that varies the order.
    Verified upstream that SUM over BIGINT returns an int and is exact.

    `COALESCE` to zero because SUM over no rows returns NULL, and a money metric over an
    empty population must reach the record as an explicit undefined decided by the
    DENOMINATOR - not as a null amount the executor cannot distinguish from a failure.
    """
    return f"COALESCE(SUM({column.value}) FILTER (WHERE {condition}), 0)"


def count_expression(grain: Grain, *, condition: str | None = None) -> str:
    """The COUNT for this grain, optionally filtered."""
    subject = _GRAIN_SUBJECT[grain]
    if condition is None:
        return f"COUNT({subject})"
    if grain is Grain.CLAIM_HEADER:
        # A distinct count cannot take a FILTER and still be conditional per claim, so
        # the condition moves inside via CASE. FILTER with DISTINCT counts claims having
        # ANY qualifying row, which is the same thing here and less obvious to read.
        return (
            f"COUNT(DISTINCT CASE WHEN {condition} THEN "
            f"{WarehouseColumn.CLAIM_IDENTIFIER.value} END)"
        )
    return f"COUNT(*) FILTER (WHERE {condition})"
