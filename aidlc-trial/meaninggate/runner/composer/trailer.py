"""The `RESULT:` sentence: last, after one blank line, on every path (`BR10.3`).

One sentence, wrapped to 76, continuation lines not indented. No rule, no colour, and
never the status number (mockups § 10).
"""

from __future__ import annotations

from meaninggate.runner.composer.text import wrap_text

TRAILER_PREFIX = "RESULT: "


def render_trailer(sentence: str) -> tuple[str, ...]:
    """A blank line, then the sentence. `sentence` excludes the prefix."""
    return ("", *wrap_text(TRAILER_PREFIX + sentence))
