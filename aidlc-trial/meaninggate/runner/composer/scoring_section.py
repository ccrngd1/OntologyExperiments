"""REFUSAL EVALUATION: the scoring command's own section (`BR11.5`).

U7's `render_scoring_summary` lines are printed verbatim: the split by expectation,
with gate catches counted apart, is U7's, because `C14` carries no reason field. This
is an eighth heading literal, used by the scoring command only; a completed full run
still prints exactly seven.
"""

from __future__ import annotations

from meaninggate.runner.composer.text import section, wrap_text
from meaninggate.runner.composer.verification_section import REFUSAL_TOKEN_LIMIT
from meaninggate.runner.composer.views import ScoringValues

SECTION_NAME = "REFUSAL EVALUATION"
CANONICAL_NOTE = (
    "The canonical entry's correctness is verified only by a full run over the same "
    "seed and claim count."
)


def render_scoring_section(values: ScoringValues, *, colour: bool) -> tuple[str, ...]:
    lines = list(values.summary_lines)
    lines.append("")
    lines.extend(
        wrap_text(f"Results: {values.results_path}", indent=2, subsequent_indent=4)
    )
    lines.extend(
        wrap_text(
            f"Scoring record: {values.record_path} (run "
            f"{values.run_record_identifier})",
            indent=2,
            subsequent_indent=4,
        )
    )
    lines.append("")
    lines.extend(wrap_text(REFUSAL_TOKEN_LIMIT, indent=2))
    lines.extend(wrap_text(CANONICAL_NOTE, indent=2))
    return section(SECTION_NAME, lines, colour=colour)
