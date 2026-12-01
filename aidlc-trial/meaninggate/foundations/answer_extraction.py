"""The ONE extractor of a rate and a dollar figure from an answer's prose.

WHY IT LIVES HERE, BESIDE THE RUN RECORD (unit `harnesses`, `BR2.11`, `SD10`).
`RunIteration` carries `answer_value` - the verbatim prose - and no numeric field,
so an extracted figure reaches no file. The verification unit is the only unit
permitted to compute the distribution and is forbidden from importing the
ungoverned harness, so it cannot reuse that harness's extractor. This module is the
one place both may reach. Because extraction is pure and deterministic over the
same prose, the harness's figure and the verifier's are ONE figure recovered twice,
not two measurements that happen to agree.

EXTRACTION NEVER SELECTS (`BR2.6`). Exactly one stated figure, or none. A tie-break
among several candidates that correlated with the governed answer would manufacture
the finding; one that correlated inversely would manufacture the spread. Both would
be invisible in the output. "One stated figure" means one distinct VALUE: prose that
repeats "12.8%" twice states one figure, while prose stating "12.8%" and "9.1%"
states two and yields none.

A DECLARED LABEL IS NOT A SELECTION (Phase 19, after live run 6). Real answers state
their headline rate together with every percentage they reasoned from - 2 to 10
distinct figures in each of run 6's eighteen non-empty answers - so the rule above
yields none on every answer that commits to a number. Choosing among those figures,
the first one or the bolded one, IS the selection this module forbids: four of run 6's
answers open by declining and mention 23.8% only to reject it. So the ungoverned
prompt asks the agent to OPEN its final answer with two labelled lines - first, so a
cut at the output-token ceiling cannot reach them (plan step 177) - and this module
reads them wherever they sit:

    Rate: <figure>%                     or   Rate: none
    Dollar exposure: $<figure>[K|M|B]   or   Dollar exposure: none

Reading a declared line is not choosing among candidates. Which figure is the answer
is decided by the agent being measured, in the place the prompt asked it to say so,
which makes the choice part of the measurement rather than an act of the instrument.
The instrument still chooses nothing: the declared lines are held to the same
one-distinct-value rule, so two different declared values yield none, a declared
`none` always yields none, and the prose is not consulted at all once a declaration
exists - a figure in the prose never outranks the agent's own `none`. Only an answer
with NO declared line is read by the prose rule above, unchanged.

WHAT COUNTS AS A DECLARED LINE. A whole line that, once Markdown emphasis and code
markers (`*`, `_`, a backtick) are removed and its ends trimmed, is exactly the label,
a colon, and either `none` or one figure in the same grammar the prose rule reads,
optionally ending in a full stop. The label and `none` are read in any letter case.
A line that merely BEGINS with the label is prose, not a declaration: seven of run 6's
answers hold a heading such as "**Rate: about 17.3% of imaging lines were denied (795
of 4,583).**", and a reader that took such a line for a declaration would lose the
answer's real one. A declaration carrying anything else - "about", a parenthesis, a
range - is not one either, so it falls back to the prose rule. Every such miss can only
yield none; none of them can produce a figure the agent did not declare.

NOTHING HERE ROUNDS TOWARDS A PLAUSIBLE VALUE. A dollar figure stated below a
cent's precision has no exact minor-unit form, so it yields none rather than a
rounded amount, whether it was declared or stated in prose.

Pure: no clock, no randomness, no environment, no I/O, nothing at import.
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

# ONE GRAMMAR FOR A FIGURE, read by the prose rule and by the declared line alike, so
# the two can never disagree about what a figure is.
#
# A percentage: digits, an optional fraction, then `%` or the word `percent`. The
# fraction must be digits, so `12.%` is not read as 12.
_RATE_FIGURE = r"(?P<figure>\d{1,3}(?:\.\d+)?)\s?(?:%|percent\b)"
# A dollar figure: `$`, digits with optional thousands separators and fraction,
# then an optional magnitude word or letter.
_DOLLAR_FIGURE = (
    r"\$\s?(?P<figure>\d[\d,]*(?:\.\d+)?)\s?"
    r"(?P<magnitude>thousand|million|billion|[KMB])?(?![\w])"
)

# The prose rule's patterns. The look-behind refuses a figure glued to a word or an
# identifier (`v4.2%` is not a rate).
_RATE_PATTERN = re.compile(r"(?<![\w.])" + _RATE_FIGURE, re.IGNORECASE)
_DOLLAR_PATTERN = re.compile(_DOLLAR_FIGURE, re.IGNORECASE)

# The declared lines (Phase 19). Matched with `fullmatch` against one whole line once
# `_LINE_MARKUP` is removed, so a heading that only BEGINS with a label is not one.
_RATE_DECLARATION = re.compile(
    r"rate:\s*(?:(?P<none>none)|" + _RATE_FIGURE + r")\.?", re.IGNORECASE
)
_DOLLAR_DECLARATION = re.compile(
    r"dollar\s+exposure:\s*(?:(?P<none>none)|" + _DOLLAR_FIGURE + r")\.?",
    re.IGNORECASE,
)
#: Markdown emphasis and inline-code characters a model wraps a line in. Removed only
#: to READ a line as a declaration; the prose rule never sees the result.
_LINE_MARKUP = str.maketrans("", "", "*_`")

_MAGNITUDES: dict[str, int] = {
    "": 1,
    "k": 1_000,
    "thousand": 1_000,
    "m": 1_000_000,
    "million": 1_000_000,
    "b": 1_000_000_000,
    "billion": 1_000_000_000,
}

_MINOR_UNITS_PER_MAJOR = 100


def _one_distinct(values: list[Decimal]) -> Decimal | None:
    """The single stated value, or None when none or several are stated."""
    distinct = set(values)
    if len(distinct) != 1:
        return None
    return next(iter(distinct))


def _declarations(
    answer_value: str, declaration: re.Pattern[str]
) -> list[re.Match[str]]:
    """Every whole line the agent wrote as a declaration of this label, in order."""
    found = []
    for line in answer_value.splitlines():
        match = declaration.fullmatch(line.translate(_LINE_MARKUP).strip())
        if match is not None:
            found.append(match)
    return found


def _stated(
    answer_value: str, declaration: re.Pattern[str], prose: re.Pattern[str]
) -> list[re.Match[str]] | None:
    """The figures the answer states: its declared ones if any, else its prose's.

    None when a declared line says `none`: a declared none is never overridden.
    """
    declared = _declarations(answer_value, declaration)
    if not declared:
        return list(prose.finditer(answer_value))
    if any(match.group("none") is not None for match in declared):
        return None
    return declared


def extract_rate(answer_value: str | None) -> float | None:
    """The one percentage the answer declares or, declaring none, states, or None.

    Returns a float because frozen contract `C16` types `extracted_rate` as
    `float | None`. It is in-process only and never persisted, which is the
    boundary the project's no-persisted-float rule draws.
    """
    if not answer_value:
        return None
    stated = _stated(answer_value, _RATE_DECLARATION, _RATE_PATTERN)
    if stated is None:
        return None
    values: list[Decimal] = []
    for match in stated:
        try:
            values.append(Decimal(match.group("figure")))
        except InvalidOperation:  # pragma: no cover - the pattern admits digits only
            return None
    chosen = _one_distinct(values)
    return float(chosen) if chosen is not None else None


def extract_dollar_figure(answer_value: str | None) -> int | None:
    """The one dollar figure the answer declares or states, in minor units, or None."""
    if not answer_value:
        return None
    stated = _stated(answer_value, _DOLLAR_DECLARATION, _DOLLAR_PATTERN)
    if stated is None:
        return None
    values: list[Decimal] = []
    for match in stated:
        digits = match.group("figure").replace(",", "")
        magnitude = _MAGNITUDES[(match.group("magnitude") or "").lower()]
        try:
            values.append(Decimal(digits) * magnitude * _MINOR_UNITS_PER_MAJOR)
        except InvalidOperation:  # pragma: no cover - the pattern admits digits only
            return None
    chosen = _one_distinct(values)
    if chosen is None or chosen != chosen.to_integral_value():
        return None
    return int(chosen)
