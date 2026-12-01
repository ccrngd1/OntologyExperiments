"""GOVERNED: capability lines, run 1's prose, the reference block (`BR7`).

The prose shown is governed run 1's, by position, through `render_untrusted` with its
markers intact. The reference block prints every entry verbatim with all four fields,
then the policy note. The three inline lines are `C15` rows' own words; nothing here
counts or parses anything out of them.
"""

from __future__ import annotations

from meaninggate.foundations.output_vocabulary import CheckState
from meaninggate.runner.composer.text import (
    SECTION_INDENT,
    checked,
    quoted_untrusted,
    section,
    wrap_text,
)
from meaninggate.runner.composer.views import (
    BestEffortAbsenceValues,
    GovernedValues,
    ModelFreeGovernedValues,
    VerdictCell,
)

POLICY_NOTE = (
    "Note: each entry's policy field is the governed metric's policy citation, which "
    "can differ from a policy cited alongside it in the same sentence."
)
ROOT_CAUSE_LIMIT = (
    "The checks prove every figure is cited and a cited root cause exists. They "
    "cannot prove that the root-cause sentence is the only causal statement in the "
    "prose."
)
NO_PROSE_LINE = "No model prose was generated in this run: it had no model access."
OBSERVATION_LABEL = "Observation, no verdict:"
#: `AC7.3.7`'s second line. It is the whole point of showing the attempt: a reader
#: who sees an empty-handed query must not read it as a proof of impossibility.
WAREHOUSE_ONLY_LIMIT = (
    "One recorded attempt, not a proof that no warehouse query could find it."
)


def _inline_verdict(label: str, cell: VerdictCell) -> str:
    """ "<label>: <TOKEN word> - <observed>"; the word is the row's own state."""
    if cell.state is CheckState.SKIPPED:
        return f"{label}: {cell.state.value} - {cell.skipped_reason}"
    return f"{label}: {cell.state.value} - {cell.observed}"


def lineage_line(lineages: tuple[str, ...]) -> str:
    distinct = sorted(set(lineages))
    if len(distinct) == 1:
        return f"Lineage for every citation below: {distinct[0]}"
    return "Lineage: each citation below names its own."


def render_best_effort_absence(values: BestEffortAbsenceValues) -> tuple[str, ...]:
    """`AC7.3.7`'s two lines, beside the governed traversal's own finding.

    The first states what the warehouse-only attempt returned; the second states
    what that does and does not prove. Both wrap to the section's width.
    """
    columns = ", ".join(values.column_names)
    lines = list(
        wrap_text(
            f"Warehouse-only attempt at the same question: {values.row_count} rows, "
            f"returning {columns}. No row names a missing notification as the cause.",
            indent=2,
            subsequent_indent=4,
        )
    )
    lines.extend(wrap_text(WAREHOUSE_ONLY_LIMIT, indent=2, subsequent_indent=4))
    return tuple(lines)


def render_reference_block(values: GovernedValues) -> tuple[str, ...]:
    lines = list(wrap_text(lineage_line(values.lineage_identifiers), indent=2))
    lines.append("")
    for entry in values.reference_entries:
        for text in entry.text.splitlines():
            if len(text) + SECTION_INDENT <= 80:
                lines.append(checked(" " * SECTION_INDENT + text))
            else:
                extra = len(text) - len(text.lstrip(" "))
                lines.extend(
                    wrap_text(
                        text,
                        indent=SECTION_INDENT + extra,
                        subsequent_indent=SECTION_INDENT + extra + 8,
                    )
                )
    lines.append("")
    lines.extend(wrap_text(POLICY_NOTE, indent=2))
    return tuple(lines)


def render_governed_section(values: GovernedValues, *, colour: bool) -> tuple[str, ...]:
    lines = [*values.capability_lines, ""]
    lines.extend(
        wrap_text(
            f"Governed run 1 of {values.governed_run_count}; the "
            f"{values.governed_run_count} claim sets are compared in VERIFICATION:"
        )
    )
    lines.extend(quoted_untrusted(values.prose, indent=SECTION_INDENT))
    lines.append("")
    lines.extend(render_reference_block(values))
    lines.append("")
    lines.extend(wrap_text(ROOT_CAUSE_LIMIT, indent=2))
    lines.append("")
    lines.extend(render_best_effort_absence(values.absence_attempt))
    lines.append("")
    lines.extend(
        wrap_text(
            _inline_verdict("Verified against ground truth", values.answer_verdict),
            indent=2,
            subsequent_indent=4,
        )
    )
    lines.extend(
        wrap_text(
            _inline_verdict(
                f"Claim set across {values.governed_run_count} governed runs",
                values.claim_set_verdict,
            ),
            indent=2,
            subsequent_indent=4,
        )
    )
    lines.extend(
        wrap_text(
            f"{OBSERVATION_LABEL} {values.prose_identity_observed}",
            indent=2,
            subsequent_indent=4,
        )
    )
    return section("GOVERNED", lines, colour=colour)


def render_model_free_governed_section(
    values: ModelFreeGovernedValues, *, colour: bool
) -> tuple[str, ...]:
    lines = list(
        wrap_text(
            "Governed claim values, computed without a model by the semantic layer, "
            "each with its four provenance parts:"
        )
    )
    lines.append("")
    for claim in values.claim_values:
        lines.extend(wrap_text(f"{claim.label}  {claim.presented}", indent=2))
        lines.extend(wrap_text(f"metric  version {claim.metric_version}", indent=6))
        lines.extend(
            wrap_text(
                f"graph   {claim.graph_path_identifier}", indent=6, subsequent_indent=14
            )
        )
        lines.extend(
            wrap_text(
                f"policy  {claim.policy_citation_identifier}",
                indent=6,
                subsequent_indent=14,
            )
        )
        lines.extend(
            wrap_text(
                f"lineage {claim.lineage_identifier}", indent=6, subsequent_indent=14
            )
        )
    lines.append("")
    lines.extend(
        wrap_text(
            f"Root cause: {values.root_cause} (graph {values.root_cause_graph_path}). "
            f"Accountable party: {values.accountable_party}.",
            indent=2,
            subsequent_indent=4,
        )
    )
    lines.append("")
    lines.extend(render_best_effort_absence(values.absence_attempt))
    lines.append("")
    lines.extend(wrap_text(NO_PROSE_LINE))
    return section("GOVERNED", lines, colour=colour)
