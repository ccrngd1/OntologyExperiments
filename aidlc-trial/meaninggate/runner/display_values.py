"""The conversion from what other units returned to the composer's values (`SD2`).

Values flow one way. Every figure is U6's `present()` of a U5 record, or of a `C15`
money bound; an undefined record renders in words and `present()` is never called on
it (`BR5.7`). Every verdict word is the state of a `C15` row found by
`check_identifier`, never by position and never from a boolean (`BR5.5`). The one
ungoverned run shown is chosen by position, without reading its text (`BR6.2`). A
health system's name is looked up in the world's records, never computed (`BR5.4`).

Nothing here computes a statistic, a range, a ratio or a band membership.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from meaninggate.foundations.output_vocabulary import CheckState, render_undefined
from meaninggate.foundations.run_record import OutcomeKind
from meaninggate.harnesses.presentation import (
    MoneyFigure,
    figure_from_record,
    present,
)
from meaninggate.runner.composer.views import (
    BestEffortAbsenceValues,
    ClaimValue,
    DefinitionRow,
    GovernedCells,
    RowCounts,
    ShownRun,
    SixDefinitionsValues,
    UngovernedCells,
    VerdictCell,
)
from meaninggate.semantic_layer.terms import GOVERNED_METRIC

NO_DOLLAR_FIGURE = "no run stated a dollar figure"
NO_ROOT_CAUSE = "no root cause concluded by the governed graph"


def presented(record: Any) -> str:
    """U6's presentation of a U5 record, or the undefined words (`BR5.7`)."""
    figure = figure_from_record(record)
    if figure is None:
        return render_undefined()
    return present(figure)


def presented_money(amount_minor_units: int) -> str:
    return present(MoneyFigure(amount_minor_units=amount_minor_units))


def verdict_cell(row: Any) -> VerdictCell:
    """The row's own state and text; the reason of a SKIPPED row is its detail."""
    reason = row.details[0] if row.state is CheckState.SKIPPED else ""
    return VerdictCell(state=row.state, observed=row.observed, skipped_reason=reason)


def judged_check_count(rows: Sequence[Any]) -> int:
    """The rows the report judged, for stage 6's `done  N checks` (mockups 4.1).

    A `REPORTED` row is an item reported without a verdict, not a check, so it is
    not counted; the full tally stays in the VERIFICATION section.
    """
    return len([r for r in rows if r.state is not CheckState.REPORTED])


def row_counts(rows: Sequence[Any], failed_count: int) -> RowCounts:
    """P, S and R tallied from the rows' states; F is `C15`'s `failed_count`."""
    return RowCounts(
        passed=len([r for r in rows if r.state is CheckState.PASS]),
        failed=failed_count,
        skipped=len([r for r in rows if r.state is CheckState.SKIPPED]),
        reported=len([r for r in rows if r.state is CheckState.REPORTED]),
    )


def health_system_name(world: Any, identifier: str) -> str | None:
    for record in world.health_systems:
        if record.health_system_identifier == identifier:
            return str(record.health_system_name)
    return None


def root_cause_and_party(world: Any, finding: Any) -> tuple[str, str, str]:
    """(root cause, accountable party, graph path), from U4's finding (`BR5.4`)."""
    if finding is None:
        return NO_ROOT_CAUSE, NO_ROOT_CAUSE, "none"
    name = health_system_name(world, finding.accountable_party)
    party = (
        finding.accountable_party
        if name is None
        else f"{finding.accountable_party} ({name})"
    )
    return str(finding.conclusion), party, str(finding.graph_path_identifier)


def best_effort_absence_values(result: Any) -> BestEffortAbsenceValues:
    """U6's warehouse-only attempt, as the governed section shows it (`AC7.3.7`).

    The row count and the column names are READ off U6's result. Nothing here
    inspects a value or decides what the rows mean.
    """
    return BestEffortAbsenceValues(
        row_count=len(result.rows), column_names=tuple(result.column_names)
    )


def governed_cells(
    *,
    world: Any,
    records: Any,
    reproducible_row: Any,
    verifiable_row: Any,
) -> GovernedCells:
    root_cause, party, _ = root_cause_and_party(world, records.absence_finding)
    return GovernedCells(
        denial_rate=presented(records.governed_rate),
        dollars_at_risk=presented(records.dollars_at_risk),
        root_cause=root_cause,
        accountable_party=party,
        reproducible=verdict_cell(reproducible_row),
        verifiable=verdict_cell(verifiable_row),
    )


def money_bounds(distribution: Any) -> tuple[str | None, str | None]:
    low = distribution.observed_dollar_range_low_minor_units
    high = distribution.observed_dollar_range_high_minor_units
    if low is None or high is None:
        return None, None
    return presented_money(low), presented_money(high)


def ungoverned_cells(distribution: Any) -> UngovernedCells:
    """The ungoverned column from `C15` only: never one run's value (`BR5.3`)."""
    runs = distribution.ungoverned_iteration_count
    if distribution.statistics_undefined_reason is not None:
        rate = f"undefined: {distribution.statistics_undefined_reason}"
    else:
        rate = (
            f"{distribution.observed_range_low}-{distribution.observed_range_high}% "
            f"({distribution.rated_run_count} rated of {runs} runs)"
        )
    low, high = money_bounds(distribution)
    if low is None or high is None:
        dollars = NO_DOLLAR_FIGURE
    else:
        dollars = (
            f"{low}-{high} ({distribution.dollar_figure_stated_count} of {runs} runs)"
        )
    reproducible = (
        f"{distribution.observed_distinct_value_count} distinct values across "
        f"{distribution.rated_run_count} rated runs"
    )
    return UngovernedCells(
        denial_rate=rate, dollars_at_risk=dollars, reproducible=reproducible
    )


def shown_run(outcome: Any) -> ShownRun | None:
    """The lowest-numbered answered iteration, by position, never by content."""
    for position, iteration in enumerate(outcome.iterations, start=1):
        if iteration.outcome_kind is OutcomeKind.ANSWERED:
            for answer in outcome.answers:
                if answer.iteration_identifier == iteration.iteration_identifier:
                    return ShownRun(ordinal=position, answer_text=answer.answer_text)
    return None


def claim_value(label: str, record: Any) -> ClaimValue:
    return ClaimValue(
        label=label,
        presented=presented(record),
        metric_version=str(record.metric_version),
        graph_path_identifier=str(record.graph_path_identifier),
        policy_citation_identifier=str(record.policy_citation_identifier),
        lineage_identifier=str(record.lineage_identifier),
    )


def definition_rows(six: Sequence[Any], registry: Any) -> tuple[DefinitionRow, ...]:
    """Each row's identifier, version and grain, from the definition data (`BR9.3`)."""
    grains = {d.metric: d.grain for d in registry.definitions}
    return tuple(
        DefinitionRow(
            identifier=record.metric_name.value,
            version=str(record.metric_version),
            grain=grains[record.metric_name].value,
            governed=record.metric_name is GOVERNED_METRIC,
            rate=presented(record),
            denominator=(
                "undefined" if record.denominator is None else f"{record.denominator:,}"
            ),
        )
        for record in six
    )


def shared_denominator_lines(six: Sequence[Any]) -> tuple[str, ...]:
    """From U5's `shared_denominator_with` data and the records' own denominators."""
    numbers = {record.metric_name: number for number, record in enumerate(six, 1)}
    lines: list[str] = []
    seen: set[frozenset[int]] = set()
    for record in six:
        for other in record.shared_denominator_definitions:
            if other not in numbers or record.denominator is None:
                continue
            pair = frozenset({numbers[record.metric_name], numbers[other]})
            if pair in seen:
                continue
            seen.add(pair)
            first, second = sorted(pair)
            lines.append(
                f"Definitions {first} and {second} share the denominator "
                f"{record.denominator:,}."
            )
    return tuple(lines)


def six_definitions_values(
    six: Sequence[Any], registry: Any, reading: Any, seed: int
) -> SixDefinitionsValues:
    by_name = {record.metric_name: record for record in six}
    lowest = (
        "undefined" if reading.lowest is None else presented(by_name[reading.lowest])
    )
    highest = (
        "undefined" if reading.highest is None else presented(by_name[reading.highest])
    )
    return SixDefinitionsValues(
        rows=definition_rows(six, registry),
        shared_denominator_lines=shared_denominator_lines(six),
        lowest_rate=lowest,
        highest_rate=highest,
        ratio_text=reading.ratio_text,
        band_low=reading.band_low,
        band_high=reading.band_high,
        position=reading.position,
        seed=seed,
    )
