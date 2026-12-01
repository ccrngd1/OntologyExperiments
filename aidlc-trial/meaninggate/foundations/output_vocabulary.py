"""Rendering primitives, and the chokepoint for untrusted text.

This module holds no knowledge of what a report section MEANS (BR3.8). Section
order and placement belong to the runner; keeping them out is what makes the
three accessibility properties testable against this component alone rather
than only through composed output.

The load-bearing decision here is `render_untrusted`. `BR3.3` requires every
emitted character to have an ordinal below 128 -- and ESC is 27. So ANSI escape
sequences in a model's answer satisfy that rule completely while still being
able to clear the reader's screen or recolour the verification block. Since the
demonstration's whole claim rests on the reader believing what the terminal
showed them, and the ungoverned agent's output is untrusted text produced by a
model deliberately handed an ambiguous schema, that gap is real.

Two rules follow, and their ORDER matters:

    1. neutralise C0 control characters (keep only the terminating newline)
    2. THEN assert every remaining ordinal is below 128

Reversed, the assertion would pass on ESC and the neutralisation could be
skipped entirely.

Control characters are rendered VISIBLY INERT rather than stripped: VC-5 makes
the ungoverned output a measurement, and silently deleting bytes the model
actually emitted would edit that measurement.

API constraint (nfr-design review R-02): no function in this module other than
`render_untrusted` accepts a raw `str` of EXTERNAL text content. Renderers take
already-neutralised values or project-authored literals. Routing correctness
rests on that stated shape plus the three-source assertions, not on a claim
that a function name prevents misuse.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from enum import Enum

DEFAULT_COLUMN_WIDTH = 80
TOKEN_WIDTH = 8


class CheckState(Enum):
    """The four status tokens.

    NEVER derived from a boolean (BR3.2). `REPORTED` carries a measurement with
    no verdict (FR8.6); `SKIPPED` marks a check that could not run. Neither is
    "not passed", and only `FAIL` withholds exit 0.
    """

    PASS = "PASS"
    FAIL = "FAIL"
    REPORTED = "REPORTED"
    SKIPPED = "SKIPPED"


@dataclass(frozen=True, slots=True)
class OutputToken:
    """A renderable status token. The literal text is authoritative."""

    token_name: str
    literal_text: str
    semantic_role: str
    non_colour_equivalent: str


TOKENS: dict[CheckState, OutputToken] = {
    CheckState.PASS: OutputToken(
        token_name="PASS",
        literal_text="PASS",
        semantic_role="the check passed",
        non_colour_equivalent="the word PASS",
    ),
    CheckState.FAIL: OutputToken(
        token_name="FAIL",
        literal_text="FAIL",
        semantic_role="the check failed; this alone withholds exit 0",
        non_colour_equivalent="the word FAIL",
    ),
    CheckState.REPORTED: OutputToken(
        token_name="REPORTED",
        literal_text="REPORTED",
        semantic_role="a measurement carrying no verdict",
        non_colour_equivalent="the word REPORTED",
    ),
    CheckState.SKIPPED: OutputToken(
        token_name="SKIPPED",
        literal_text="SKIPPED",
        semantic_role="the check could not run; visibly absent",
        non_colour_equivalent="the word SKIPPED",
    ),
}


@dataclass(frozen=True, slots=True)
class TerminalCapabilityProfile:
    """Resolved terminal capabilities.

    NOT a boolean: four contexts resolve from three inputs, and NO_COLOR
    suppresses colour WITHOUT changing whether progress updates in place
    (BR3.5). A boolean gets exactly that case wrong.
    """

    profile_identifier: str
    column_width: int
    colour_supported: bool
    ascii_only: bool
    progress_updates_in_place: bool


def resolve_terminal_capability(
    *,
    is_a_terminal: bool | None = None,
    no_colour_env: str | None = None,
    term_env: str | None = None,
    force_colour: bool | None = None,
    progress_mode: str | None = None,
    column_width: int = DEFAULT_COLUMN_WIDTH,
) -> TerminalCapabilityProfile:
    """W6. One decision, two behaviours (BR3.5).

    `progress_mode` is `"inline"`, `"append"`, or None for auto (unit runner `SD1`
    step 9, `C1` amendment 3). On auto, progress rewrites in place only on a
    terminal whose `TERM` is not `dumb`. Colour and progress stay independently
    reachable: `NO_COLOR` turns colour off without changing progress, and a forced
    progress mode leaves colour alone.
    """
    if progress_mode not in (None, "inline", "append"):
        raise ValueError(f"progress_mode is {progress_mode!r}")
    if is_a_terminal is None:
        is_a_terminal = sys.stdout.isatty()
    if no_colour_env is None:
        no_colour_env = os.environ.get("NO_COLOR")
    if term_env is None:
        term_env = os.environ.get("TERM")

    colour = is_a_terminal
    if no_colour_env is not None and no_colour_env != "":
        colour = False
    if term_env == "dumb":
        colour = False
    if force_colour is not None:
        colour = force_colour

    # NO_COLOR suppresses colour but does NOT change the progress mode; being
    # detached from a terminal does, and so does TERM=dumb (C1 amendment 3).
    in_place = is_a_terminal and term_env != "dumb"
    if progress_mode is not None:
        in_place = progress_mode == "inline"
    return TerminalCapabilityProfile(
        profile_identifier="stdout",
        column_width=column_width,
        colour_supported=colour,
        ascii_only=True,
        progress_updates_in_place=in_place,
    )


def render_token(state: CheckState) -> str:
    """W7. The literal word, padded to exactly 8, left-aligned, never a symbol."""
    return TOKENS[state].literal_text.ljust(TOKEN_WIDTH)


def derive_check_state(
    *, could_not_run: bool = False, carries_a_verdict: bool = True, passed: bool = False
) -> CheckState:
    """Select a state from what is KNOWN about a check.

    Deliberately not a boolean reduction (BR3.2). A measurement that carries no
    verdict is REPORTED, not FAIL; a check that could not run is SKIPPED, not
    FAIL. Collapsing these would put a verdict on the distribution line that
    FR8.6 forbids, and would make a correct clean clone report itself broken.
    """
    if could_not_run:
        return CheckState.SKIPPED
    if not carries_a_verdict:
        return CheckState.REPORTED
    return CheckState.PASS if passed else CheckState.FAIL


_C0_ALLOWED = frozenset({"\n"})


def neutralise(text: str) -> str:
    """Render control characters, and every character at or above 128, visibly inert.

    Keeps the evidence of what the model actually emitted (VC-5) while making
    it unable to act on the terminal. Runs BEFORE the ASCII assertion.

    C0 controls and DEL become `\\xNN`. Every character at or above 128 becomes
    `\\uXXXX`, or `\\UXXXXXXXX` above U+FFFF (unit runner `SD1` step 8, decided
    `Q2`), so model prose is rendered rather than fatal, the reader sees exactly
    which character was written, and the C1 controls - U+009B among them, the 8-bit
    CSI some terminals honour - are neutralised with the C0 ones.
    """
    out: list[str] = []
    for character in text:
        ordinal = ord(character)
        if character in _C0_ALLOWED:
            out.append(character)
        elif ordinal < 0x20 or ordinal == 0x7F:
            out.append(f"\\x{ordinal:02x}")
        elif ordinal > 0xFFFF:
            out.append(f"\\U{ordinal:08x}")
        elif ordinal >= 0x80:
            out.append(f"\\u{ordinal:04x}")
        else:
            out.append(character)
    return "".join(out)


def assert_ascii(text: str) -> str:
    """Every character ordinal below 128 (BR3.3, NFR14.1, AC4.1.5)."""
    for character in text:
        if ord(character) >= 128:
            raise ValueError(
                f"non-ASCII character {character!r} (ordinal {ord(character)}) in "
                "output; NFR14 requires plain ASCII only"
            )
    return text


def wrap(
    text: str, *, width: int = DEFAULT_COLUMN_WIDTH, indent: int = 0
) -> tuple[str, ...]:
    """Wrap already-neutralised text to `width`, honouring an indent."""
    limit = max(1, width - indent)
    pad = " " * indent
    lines: list[str] = []
    for paragraph in text.split("\n"):
        if not paragraph:
            lines.append("")
            continue
        current = ""
        for word in paragraph.split():
            candidate = word if not current else f"{current} {word}"
            if len(candidate) <= limit:
                current = candidate
            else:
                if current:
                    lines.append(pad + current)
                current = word
        if current:
            lines.append(pad + current)
    return tuple(lines)


def render_untrusted(
    text: str, *, width: int = DEFAULT_COLUMN_WIDTH, indent: int = 0
) -> tuple[str, ...]:
    """THE ONLY entry point for text that came from outside the project.

    Order is load-bearing: neutralise, then assert, then wrap.
    """
    return wrap(assert_ascii(neutralise(text)), width=width, indent=indent)


def render_undefined() -> str:
    """An undefined value renders as WORDS (BR3.6, AC2.1.5).

    Never a blank, a dash, a zero or a symbol -- rendering a zero is the exact
    failure the never-a-zero rule exists to prevent, arriving one layer late.
    """
    return "undefined (no eligible population)"


def render_key_value_table(
    rows: tuple[tuple[str, str], ...], *, width: int = DEFAULT_COLUMN_WIDTH
) -> tuple[str, ...]:
    """Table style 1: a label column and one value column.

    Takes project-authored labels and already-rendered values; it never accepts
    raw external text (see the module API constraint).
    """
    if not rows:
        return ()
    label_width = max(len(label) for label, _ in rows)
    out: list[str] = []
    for label, value in rows:
        line = f"{label.ljust(label_width)}  {value}"
        out.append(assert_ascii(line[:width]))
    return tuple(out)


#: The comparison table's fixed layout (mockups § 5, decided `Q5`): a label column of
#: 18 and two value columns of 24, ungoverned first, 76 characters wide in all.
COMPARISON_COLUMN_WIDTHS: tuple[int, int, int] = (18, 24, 24)
COMPARISON_HEADERS: tuple[str, str, str] = ("Claim", "Ungoverned", "Governed")


def _cell_units(text: str, width: int) -> list[str]:
    """Words, with a parenthesised group kept as one unit when it fits the column.

    So "undefined (no eligible population)" wraps as the mockup draws it, with the
    whole parenthetical on its own line (mockups § 5.2), rather than splitting it.
    """
    units: list[str] = []
    group: list[str] = []
    for word in text.split():
        if group:
            group.append(word)
            if word.endswith(")"):
                joined = " ".join(group)
                units.extend([joined] if len(joined) <= width else group)
                group = []
        elif word.startswith("(") and not word.endswith(")"):
            group = [word]
        else:
            units.append(word)
    units.extend(group)
    return units


def _cell_lines(text: str, width: int) -> list[str]:
    """A cell's words wrapped to its column. NEVER truncated: a word longer than the
    column is split across lines, so every character survives (unit runner `R91`)."""
    lines: list[str] = []
    current = ""
    for word in _cell_units(text, width):
        while len(word) > width:
            if current:
                lines.append(current)
                current = ""
            lines.append(word[:width])
            word = word[width:]
        candidate = word if not current else f"{current} {word}"
        if len(candidate) <= width:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current or not lines:
        lines.append(current)
    return lines


def render_comparison_table(
    rows: tuple[tuple[str, str, str], ...],
    *,
    headers: tuple[str, str, str] = COMPARISON_HEADERS,
) -> tuple[str, ...]:
    """Table style 2: a ruled grid of a label column and two value columns.

    Each row is (label, ungoverned, governed), in that order. A rule line separates
    EVERY row, so a wrapped row's continuation lines are never attributed by
    position alone; cell text wraps inside its column and is never truncated. Every
    line is exactly 76 characters (AC2.1.4). Takes already-rendered values, never raw
    external text (see the module API constraint).
    """
    if not rows:
        return ()
    widths = COMPARISON_COLUMN_WIDTHS
    rule = "+" + "+".join("-" * (width + 2) for width in widths) + "+"
    out: list[str] = [rule]
    for row in (headers, *rows):
        cells = [
            _cell_lines(text, width) for text, width in zip(row, widths, strict=True)
        ]
        height = max(len(cell) for cell in cells)
        for index in range(height):
            parts = [
                (cell[index] if index < len(cell) else "").ljust(width)
                for cell, width in zip(cells, widths, strict=True)
            ]
            out.append("| " + " | ".join(parts) + " |")
        out.append(rule)
    return tuple(assert_ascii(line) for line in out)


#: The histogram's fixed layout (mockups § 6, decided `Q5`): an 8-character label,
#: " |", a bar field of exactly 20, two spaces, and the count right-aligned in 2.
HISTOGRAM_LABEL_WIDTH = 8
HISTOGRAM_BAR_WIDTH = 20
HISTOGRAM_ERRORS_LABEL = "errors"
HISTOGRAM_NO_RATE_LABEL = "no rate"


def _histogram_row(label: str, bar: str, count: int, indent: int) -> str:
    return (
        f"{' ' * indent}{label.ljust(HISTOGRAM_LABEL_WIDTH)} |"
        f"{bar.ljust(HISTOGRAM_BAR_WIDTH)}  {str(count).rjust(2)}"
    )


def render_histogram(
    buckets: tuple[tuple[str, int], ...],
    *,
    error_count: int,
    no_rate_count: int,
    indent: int = 0,
    bar_character: str = "#",
) -> tuple[str, ...]:
    """A text histogram in plain ASCII, with its errors and no-rate rows.

    The bar field is always exactly 20 characters and the fullest bucket fills it,
    so a degenerate single-bucket distribution renders without collapsing or
    misaligning (BR3.7, AC3.6.4): bar length is `round(count / max * 20)`, at least 1
    for any non-zero count. The count numeral on every row is the bar's text
    equivalent. The errors row and the no-rate row ALWAYS print, even at zero, and
    never draw a bar: they sit outside the numeric axis (AC2.2.7).
    """
    highest = max((count for _, count in buckets), default=0)
    out: list[str] = []
    for label, count in buckets:
        length = 0
        if count and highest:
            length = max(1, round(count / highest * HISTOGRAM_BAR_WIDTH))
        out.append(_histogram_row(label, bar_character * length, count, indent))
    out.append(_histogram_row(HISTOGRAM_ERRORS_LABEL, "", error_count, indent))
    out.append(_histogram_row(HISTOGRAM_NO_RATE_LABEL, "", no_rate_count, indent))
    return tuple(assert_ascii(line) for line in out)


def render_summary_statistics(
    *,
    successful_run_count: int,
    iteration_count: int,
    rated_run_count: int,
    range_low: str,
    range_high: str,
    median: str,
    spread: str,
    distinct_answer_count: int,
    undefined_reason: str | None = None,
    indent: int = 0,
    width: int = 76,
) -> tuple[str, ...]:
    """The histogram's readable equivalent: the four-line block of `BR6.4` (AC2.2.6).

    Everything knowable from the bars is also here in words, so that nothing is
    knowable only from bar shapes. The first line says how many runs the statistics
    are over, so a median over the rated runs is never read beside a header saying
    twenty (AC2.2.7). The figures are passed in already rendered; with no rated run
    the statistics are undefined and say why, never zero. Wrapped to `width`.
    """
    pad = " " * indent
    lines = [
        f"{pad}Successful runs {successful_run_count} of {iteration_count}; "
        f"statistics computed over {rated_run_count}.",
    ]
    if undefined_reason is not None:
        lines.extend(
            wrap(
                f"statistics undefined: {undefined_reason}", width=width, indent=indent
            )
        )
    else:
        lines.append(f"{pad}Range {range_low}% - {range_high}%")
        lines.append(f"{pad}Median {median}%")
        lines.append(
            f"{pad}Spread {spread}pp   Distinct answers {distinct_answer_count} of "
            f"{rated_run_count}"
        )
        return tuple(assert_ascii(line) for line in lines)
    lines.append(f"{pad}Distinct answers {distinct_answer_count} of {rated_run_count}")
    return tuple(assert_ascii(line) for line in lines)
