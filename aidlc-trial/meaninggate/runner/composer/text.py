"""Line discipline for every section: width, wrapping, colour and ASCII (`SD8`).

Content is 76 columns and the hard limit is 80 (`BR13.2`). Detail lines wrap to 76
at indent 14. A single token longer than the room left may run to 80, and a token
that would pass 80 is split at 80, so no character is ever dropped.

`colour_span` is the ONLY function in the runner that emits `\\x1b[`. Colour is
eight-colour SGR on the four status tokens and the section rules only, reset after
every span, and applied only when the resolved profile has colour on (`BR13.4`).
Stripping the spans leaves exactly the colourless bytes, which is what makes the
terminal path and the piped path comparable.

Text from outside the project reaches a line only through U2's `render_untrusted`,
the one neutraliser (`BR13.1`). Project-authored text is asserted ASCII.
"""

from __future__ import annotations

from meaninggate.foundations.output_vocabulary import (
    CheckState,
    assert_ascii,
    render_token,
    render_untrusted,
)

CONTENT_WIDTH = 76
HARD_LIMIT = 80
SECTION_INDENT = 2
DETAIL_INDENT = 14
HEADING_PREFIX = "--- "

#: `BR13.4`'s palette: PASS 32, FAIL 31, REPORTED 36, SKIPPED and rules 2.
_SGR_BY_KIND: dict[str, int] = {
    CheckState.PASS.value: 32,
    CheckState.FAIL.value: 31,
    CheckState.REPORTED.value: 36,
    CheckState.SKIPPED.value: 2,
    "rule": 2,
}
_RESET = "\x1b[0m"


def colour_span(kind: str, text: str, colour: bool) -> str:
    """`text` wrapped in its SGR span when colour is on, and reset after it."""
    if not colour:
        return text
    return f"\x1b[{_SGR_BY_KIND[kind]}m{text}{_RESET}"


def without_colour(line: str) -> str:
    """`line` with every span `colour_span` emitted removed: the colourless bytes."""
    for sgr in sorted(set(_SGR_BY_KIND.values())):
        line = line.replace(f"\x1b[{sgr}m", "")
    return line.replace(_RESET, "")


def checked(line: str) -> str:
    """One output line: ASCII, at most 80 columns, no trailing whitespace."""
    assert_ascii(line)
    if len(line) > HARD_LIMIT:
        raise ValueError(f"line of {len(line)} columns exceeds {HARD_LIMIT}: {line!r}")
    if line != line.rstrip():
        raise ValueError(f"trailing whitespace: {line!r}")
    return line


def heading(name: str, colour: bool) -> str:
    """`--- NAME ` then hyphens to exactly 76 characters, coloured as a rule."""
    text = f"{HEADING_PREFIX}{name} "
    rule = checked(text + "-" * (CONTENT_WIDTH - len(text)))
    return colour_span("rule", rule, colour)


def section(
    name: str, body: tuple[str, ...] | list[str], *, colour: bool
) -> tuple[str, ...]:
    """A heading, then body lines, each body line checked (headings may carry SGR)."""
    return (heading(name, colour), *(checked(line) for line in body))


def token(state: CheckState, colour: bool) -> str:
    """The row token, padded to 8, with colour on the word itself only."""
    padded = render_token(state)
    word = padded.rstrip()
    return colour_span(state.value, word, colour) + padded[len(word) :]


def _split_long(word: str, room: int) -> list[str]:
    """A token longer than the hard limit, split so that no piece passes 80."""
    pieces = []
    while len(word) > room:
        pieces.append(word[:room])
        word = word[room:]
    pieces.append(word)
    return pieces


def wrap_words(
    words: list[str], *, indent: int, subsequent_indent: int | None = None
) -> tuple[str, ...]:
    """Greedy wrap to 76; an overlong token runs to 80, then is split at 80."""
    later = indent if subsequent_indent is None else subsequent_indent
    lines: list[str] = []
    current = ""
    current_indent = indent
    for word in words:
        candidate = word if not current else f"{current} {word}"
        if current_indent + len(candidate) <= CONTENT_WIDTH:
            current = candidate
            continue
        if current:
            lines.append(" " * current_indent + current)
            current_indent = later
        if current_indent + len(word) <= HARD_LIMIT:
            current = word
            continue
        pieces = _split_long(word, HARD_LIMIT - current_indent)
        for piece in pieces[:-1]:
            lines.append(" " * current_indent + piece)
            current_indent = later
        current = pieces[-1]
    if current:
        lines.append(" " * current_indent + current)
    return tuple(checked(line) for line in lines)


def wrap_text(
    text: str, *, indent: int = 0, subsequent_indent: int | None = None
) -> tuple[str, ...]:
    """Project-authored text, asserted ASCII, wrapped to 76 at `indent`."""
    return wrap_words(
        assert_ascii(text).split(), indent=indent, subsequent_indent=subsequent_indent
    )


def untrusted_lines(
    text: str, *, indent: int = 0, subsequent_indent: int | None = None
) -> tuple[str, ...]:
    """Text from outside the project: neutralised by U2, then wrapped here.

    Each paragraph (a newline in the source) stays a paragraph; an empty paragraph
    stays a blank line, so a model's own layout is not silently reflowed away.
    """
    later = indent if subsequent_indent is None else subsequent_indent
    lines: list[str] = []
    for paragraph in render_untrusted(text, width=10 * len(text) + HARD_LIMIT):
        if not paragraph:
            lines.append("")
            continue
        lines.extend(
            wrap_words(paragraph.split(), indent=indent, subsequent_indent=later)
        )
    return tuple(lines)


def untrusted_inline(text: str) -> str:
    """Text from outside the project, neutralised by U2, on one line of its own.

    Whitespace runs collapse to one space, which is U2's own rendering; an empty
    or all-whitespace value renders as a word rather than as nothing.
    """
    rendered = " ".join(render_untrusted(text, width=10 * len(text) + HARD_LIMIT))
    return rendered if rendered.strip() else "(empty)"


def quoted_untrusted(text: str, *, indent: int = SECTION_INDENT) -> tuple[str, ...]:
    """Untrusted text in quotation marks: first line at `indent`, the rest one more.

    The printed copy is never shortened: rejoined with single spaces, the lines
    give back the text, which is what `BR3.4` checks for the question.
    """
    body = untrusted_lines(text, indent=indent + 1)
    if not body:
        return (checked(" " * indent + '""'),)
    first = " " * indent + '"' + body[0][indent + 1 :]
    lines = [first, *body[1:]]
    if len(lines[-1]) + 1 > HARD_LIMIT:
        lines.append(" " * (indent + 1) + '"')
    else:
        lines[-1] = lines[-1] + '"'
    return tuple(checked(line) for line in lines)


def detail_lines(text: str) -> tuple[str, ...]:
    """One detail at indent 14, wrapped to 76 (`BR8.1`)."""
    return wrap_text(text, indent=DETAIL_INDENT)
