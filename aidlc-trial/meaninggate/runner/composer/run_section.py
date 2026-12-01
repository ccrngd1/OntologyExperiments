"""RUN: printed and flushed before any work (`BR3.1`-`BR3.5`, mockups § 3)."""

from __future__ import annotations

from meaninggate.runner.composer.text import (
    SECTION_INDENT,
    quoted_untrusted,
    section,
)
from meaninggate.runner.composer.views import RunSectionValues

PRODUCT_LINE = "MeaningGate (provisional working name)"
#: The itemised plan's columns (mockups § 3): the label, then the count.
_LABEL_WIDTH = 18
_COUNT_WIDTH = 2


def render_run_section(values: RunSectionValues, *, colour: bool) -> tuple[str, ...]:
    low, high = values.duration_range_minutes
    lines = [
        PRODUCT_LINE,
        "",
        f"Seed: {values.seed}",
        values.question_label,
        *quoted_untrusted(values.question_text, indent=SECTION_INDENT),
        "",
        f"Plan: {values.stage_count} stages, {values.total_call_count} model calls, "
        f"est. {low}-{high} min",
    ]
    for item in values.planned_calls:
        lines.append(
            f"  {item.harness_label.ljust(_LABEL_WIDTH)} "
            f"{str(item.call_count).rjust(_COUNT_WIDTH)} calls  ({item.purpose})"
        )
    if values.model_line is not None:
        model = values.model_line
        lines.append(
            f"Model: {model.model_identifier}   Temperature: {model.temperature}   "
            f"Region: {model.region}"
        )
    return section("RUN", lines, colour=colour)
