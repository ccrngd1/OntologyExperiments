"""UNGOVERNED: capability lines, one run by position, the distribution (`BR6`).

Every number here comes from `C15` or from U6. The one run shown is the lowest-numbered
answered iteration, chosen in the runner without reading its text, and it is labelled
as not the result. The histogram's errors and no-rate rows always print; the summary
block is never dropped as redundant beside the bars.

The turn-ceiling line always prints as well (Phase 19). A loop that reached the turn
ceiling with no prose is neither a successful run nor an error outcome, so without its
own line the counts above it would not sum to the iterations, and the reader could not
see why.
"""

from __future__ import annotations

from meaninggate.foundations.output_vocabulary import (
    render_histogram,
    render_summary_statistics,
)
from meaninggate.runner.composer.text import (
    SECTION_INDENT,
    quoted_untrusted,
    section,
    wrap_text,
)
from meaninggate.runner.composer.views import UngovernedValues

MODEL_FREE_LINE = (
    "No ungoverned runs were made: this run had no model access. The README says "
    "what to configure."
)
RECORD_FIELDS_SENTENCE = (
    "Each iteration carries: answer, provider request id, model, temperature, "
    "invocation timestamp, token usage, retries and error class."
)


def optional(value: float | None) -> str:
    """A `C15` float as U8 holds it: `str()`, never re-rounded (`SD2`)."""
    return "undefined" if value is None else str(value)


def render_ungoverned_section(
    values: UngovernedValues, *, colour: bool
) -> tuple[str, ...]:
    distribution = values.distribution
    total = values.iteration_count
    lines = [*values.capability_lines, ""]
    if values.shown_run is None:
        lines.extend(
            wrap_text(
                f"No run among {total} answered, so no run is shown. Every iteration "
                "is an error outcome or reached the turn ceiling without an answer, "
                "counted below."
            )
        )
    else:
        run = values.shown_run
        lines.extend(
            wrap_text(
                f"One run among {total} (run {run.ordinal} of {total}). This is not "
                "the ungoverned result:"
            )
        )
        lines.extend(quoted_untrusted(run.answer_text, indent=SECTION_INDENT))
    lines.append("")
    lines.extend(
        wrap_text(f"Distribution of the denial-rate answer across {total} runs:")
    )
    lines.extend(
        render_histogram(
            tuple(distribution.histogram_buckets),
            error_count=distribution.error_outcome_count,
            no_rate_count=distribution.no_rate_stated_count,
            indent=SECTION_INDENT,
        )
    )
    lines.append("")
    lines.extend(
        render_summary_statistics(
            successful_run_count=distribution.successful_run_count,
            iteration_count=distribution.ungoverned_iteration_count,
            rated_run_count=distribution.rated_run_count,
            range_low=optional(distribution.observed_range_low),
            range_high=optional(distribution.observed_range_high),
            median=optional(distribution.observed_median),
            spread=optional(distribution.observed_spread_points),
            distinct_answer_count=distribution.observed_distinct_value_count,
            undefined_reason=distribution.statistics_undefined_reason,
            indent=SECTION_INDENT,
        )
    )
    lines.extend(
        wrap_text(
            f"{distribution.turn_ceiling_without_answer_count} of "
            f"{distribution.ungoverned_iteration_count} reached the turn ceiling "
            "without an answer.",
            indent=SECTION_INDENT,
        )
    )
    if distribution.error_outcome_count:
        breakdown = ", ".join(
            f"{count} {name}"
            for name, count in distribution.error_outcome_counts_by_class
        )
        lines.extend(wrap_text(f"Error outcomes: {breakdown}.", indent=SECTION_INDENT))
    lines.append("")
    lines.extend(
        wrap_text(
            f"Per-iteration record: {values.record_path}",
            indent=SECTION_INDENT,
            subsequent_indent=4,
        )
    )
    lines.extend(
        wrap_text(
            f"{distribution.ungoverned_iteration_count} iterations, "
            f"{distribution.distinct_provider_request_identifier_count} distinct "
            f"provider request ids, {distribution.retry_attempt_total} retries.",
            indent=4,
        )
    )
    lines.extend(wrap_text(RECORD_FIELDS_SENTENCE, indent=4))
    return section("UNGOVERNED", lines, colour=colour)


def render_model_free_ungoverned_section(*, colour: bool) -> tuple[str, ...]:
    return section("UNGOVERNED", wrap_text(MODEL_FREE_LINE), colour=colour)
