"""`ERROR:` blocks: after the header, on stdout, never coloured (`BR10.4`, `BR10.5`).

`ERROR` is not a status token. The alternative command is a runnable line, so a
reader who has just hit a wall can copy the next line (mockups § 11).
"""

from __future__ import annotations

from meaninggate.runner.composer.text import checked, wrap_text
from meaninggate.runner.composer.views import ErrorBlockContent

ERROR_PREFIX = "ERROR: "


def render_error_block(content: ErrorBlockContent) -> tuple[str, ...]:
    lines: list[str] = ["", *wrap_text(ERROR_PREFIX + content.cause)]
    if content.remedy_lines:
        lines.append("")
        for remedy in content.remedy_lines:
            # Leading spaces in a remedy line are its extra indent under the block.
            extra = len(remedy) - len(remedy.lstrip(" "))
            lines.extend(
                wrap_text(remedy, indent=2 + extra, subsequent_indent=4 + extra)
            )
    if content.alternative_command is not None:
        lines.append("")
        if content.alternative_intro is not None:
            lines.extend(wrap_text(content.alternative_intro, indent=2))
        lines.append(checked("    " + content.alternative_command))
    if content.diagnostic_lines:
        lines.append("")
        if content.diagnostic_label is not None:
            lines.extend(wrap_text(content.diagnostic_label, indent=2))
        lines.extend(checked(line) for line in content.diagnostic_lines)
    return tuple(lines)
