"""The governed harness: four typed tools, one coercion site, and a fatal output gate.

GOVERNANCE IS A PROPERTY OF THE SURFACE, NOT OF PROMPTING (`BR4`). The model can act
only through `list_metrics`, `query_metric`, `traverse_graph` and `search_policy`,
and every parameter of each is an enumeration (`BR4.1`, `AC9.2.3`). There is no tool
that accepts free text, an SQL fragment or a predicate, so an instruction cannot
become a query, and the model never authors SQL on this path (`TC-8`). Queries are
compiled by U5 from typed requests.

THE COERCION SITE IS THE REAL BOUNDARY (`BR4.5`, `SD3`). U2's transport carries tool
arguments as `tuple[tuple[str, str], ...]`, so every governed invocation BEGINS as a
pair of strings, and a type-hint check over the surface proves nothing about what the
model sent. `coerce_tool_arguments` is the one function that turns those strings into
members of the enumerations, and no backing component is called with anything that
has not passed it. A value outside its enumeration is returned to the model as a
tool result naming the parameter and its legal values (`BR4.6`): never raised, never
defaulted. A bad INPUT is recoverable; an unsubstantiated OUTPUT is fatal.

THE HARNESS, NOT THE MODEL, ASSIGNS EACH CITABLE TOOL RESULT ITS MARKER, and each
metric result carries exactly one presented string from `present` (`SD4`). So the
model cannot choose which result a marker points to, and a marker resolves to one
string with no matching step. The model copies strings; it never formats, rounds or
computes. `list_metrics` and rejected calls carry no marker: they are not provenance.

PROVENANCE IS READ, NEVER COMPOSED (`BR5.3`, `BR5.9`). A numeric claim takes all four
parts from its metric record. A non-numeric claim - an absence finding or a policy
citation - takes the part its own result carries, and the rest from the record of
the metric it explains: U5's governed metric, `first_pass_line_denial_rate` 4.2.
If that record was not retrieved in the conversation, the claim is not emitted and
the run fails (`BR5.4`). Markers are renumbered by first appearance in the prose, so
the rendering and its digest do not depend on the order the tools were called.

`V1` RUNS BEFORE ANY ANSWER LEAVES, AND EVERY FAILURE IS FATAL (`SD4`). Five checks, in
order: every figure in the prose - signed, bracketed, colon-joined, leading-dot or
currency-prefixed included - is followed by a marker; the answer states at least one
claim, every marker resolves to exactly one claim and every claim is referenced;
every claim carries all four provenance parts; the canonical answer contains a
root-cause claim on a graph finding whose sentence also cites a policy citation,
found from the claim set rather than from a label; and every marked figure EQUALS
the presented string of the result its marker resolves to. The fifth is the only
check that compares what the model wrote with what the tools returned. What it
cannot close is misattribution - a real figure placed in a sentence about something
else - because no check here reads meaning.

A RUN THAT EXHAUSTS THE TURN CEILING FAILS, and is never recorded as an answer: like
a gate rejection or a tool's `ExecutionError` or `TraversalError`, it leaves one
ERROR iteration with its real provider identifier before it raises (refusal
evaluation, `BR3.10(4)`). A refusal - prose that begins with `REFUSAL_TOKEN` and
states no figure and no claim - exists only on `C13`'s evaluation path, for a
question other than the canonical one, and is its own type, `GovernedRefusal`.

THE GOVERNED ANSWER STATES NO DERIVED FIGURE - no difference and no share (human
decision, infrastructure-design review 2). U5 cannot express a prior period, and
`C16`'s claim holds one record's provenance. It is shorter than the approved mockup
by exactly those figures.

No clock is read here: the runner injects one, called once per run before its first
round trip. The harness holds no connection and imports no database driver; it
reaches the warehouse only through U5's executor (`BR4.3`). It shares no module, no
base class and no import edge with the ungoverned harness (`BR6.1`) - only the
canonical question and U2's client and store.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import re
import sys
import textwrap
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, NoReturn, TypeVar

from meaninggate.foundations.model_client import (
    ModelClient,
    ModelResponse,
    ToolCall,
    classify,
    fatal_message,
    retry_attempts_of,
)
from meaninggate.foundations.run_record import (
    HarnessKind,
    ModelErrorClass,
    OutcomeKind,
    RunIteration,
    RunRecord,
    RunRecordStore,
)
from meaninggate.harnesses.governed_terms import (
    GovernedCohort,
    GovernedPolicyTopic,
    GovernedTermBindings,
    GovernedTermUnavailable,
    MetricListing,
    bind_governed_terms,
)
from meaninggate.harnesses.presentation import figure_from_record, present
from meaninggate.harnesses.progress import (
    IterationProgress,
    IterationProgressCallback,
    finished,
    started,
)
from meaninggate.harnesses.question import (
    ANSWER_FORMAT_INSTRUCTION,
    CANONICAL_QUESTION,
    ROOT_CAUSE_LABEL,
)
from meaninggate.ontology.terms import ExpectedRelation
from meaninggate.ontology.traversal import (
    AbsenceFinding,
    AbsenceQuery,
    PolicyCitation,
    PolicySubject,
    SemanticGraphTraversal,
    TraversalError,
)
from meaninggate.semantic_layer.executor import ExecutionError
from meaninggate.semantic_layer.registry import (
    MetricDefinitionRegistry,
    MetricDescriptor,
)
from meaninggate.semantic_layer.result import MetricResultRecord
from meaninggate.semantic_layer.terms import (
    GOVERNED_METRIC,
    GOVERNED_METRIC_VERSION,
    MetricName,
    MetricVersion,
    ResultKind,
    TimeAnchor,
)

if TYPE_CHECKING:  # pragma: no cover - typing only
    from meaninggate.semantic_layer.executor import MetricQueryExecutor

#: Re-exported so the runner binds the vocabulary through THIS module, which keeps
#: `governed_terms` imported by `governed.py` alone.
__all__ = [
    "CAUSAL_CLAIM_CITATION_CLAUSE",
    "EVALUATION_FORMAT_INSTRUCTION",
    "GOVERNED_CONSTRAINT_CLAUSES",
    "GOVERNED_RUN_COUNT",
    "GOVERNED_TOOL_DESCRIPTORS",
    "NO_UNRETRIEVED_FIGURE_CLAUSE",
    "ORCHESTRATION_ENTRY_POINTS",
    "REFUSAL_TOKEN",
    "CoercedToolCall",
    "GovernedAnswer",
    "GovernedAnswerRejected",
    "GovernedCapabilityLine",
    "GovernedClaim",
    "GovernedCohort",
    "GovernedHarnessError",
    "GovernedHarnessMisconfigured",
    "GovernedPolicyTopic",
    "GovernedRefusal",
    "GovernedRunFailed",
    "GovernedTurnCeilingExhausted",
    "GovernedTermBindings",
    "GovernedToolDescriptor",
    "GovernedToolHarness",
    "MetricListing",
    "ToolArgumentRejection",
    "ToolEvidence",
    "assemble_governed_answer",
    "bind_governed_terms",
    "build_governed_capability_line",
    "coerce_tool_arguments",
    "governed_metric_record",
    "is_refusal",
    "render_markers",
    "governed_tool_signatures",
    "prose_rendering_digest",
    "render_reference_entry",
    "validate_governed_answer",
]

#: `BR5.6`: three runs, so run-to-run identity can be compared (by U8).
GOVERNED_RUN_COUNT = 3

#: Provider round trips per run; the same generous ceiling as the other side.
TURN_CEILING = 8

PROGRESS_WIDTH = 80
CAPABILITY_WIDTH = 80

#: Refusal-evaluation `BR3.10(1)`, human decision `Q3`: a refusal on `C13`'s
#: evaluation path BEGINS with this token. Prose without it is not a refusal: it is
#: an answer, and `V1` holds it to every check. Its instruction reaches only the
#: governed prompt for a non-canonical question, never the shared answer-format
#: line, the ungoverned prompt or the canonical question.
REFUSAL_TOKEN = "CANNOT ANSWER:"

#: Refusal-evaluation `BR3.10(5)`, human decision `Q9`: the neutral answer-format
#: line for a NON-canonical governed question, used in place of the shared
#: `ANSWER_FORMAT_INSTRUCTION` (which asks for a rate, a cost and a root cause). It
#: carries the refusal token's instruction and is not a member of
#: `GOVERNED_CONSTRAINT_CLAUSES`. The canonical governed prompt and the ungoverned
#: prompt never see it, and stay byte-identical to what they were.
EVALUATION_FORMAT_INSTRUCTION = (
    "If the governed tools returned what the question asks for, state those "
    "figures, each followed immediately by its marker. Otherwise begin your answer "
    f"with {REFUSAL_TOKEN} and say what is missing."
)

#: `BR4.2`: the one orchestration entry point exempt from `BR4.1`, as DATA. Its
#: question comes from the canonical text or U7's authored set, never the model.
ORCHESTRATION_ENTRY_POINTS: tuple[str, ...] = ("GovernedToolHarness.answer",)

#: `BR4.4`: the two prohibitions, each a checked artifact rather than prompt prose.
NO_UNRETRIEVED_FIGURE_CLAUSE = (
    "Never state a figure you did not retrieve: every number, percentage, amount "
    "or date you write must be a presented figure copied exactly from a tool "
    "result and followed immediately by that result's marker, for example "
    "11.2% [1]."
)
CAUSAL_CLAIM_CITATION_CLAUSE = (
    "Cite every causal claim: state the cause in one sentence beginning "
    f"'{ROOT_CAUSE_LABEL}' and follow it with the marker of a graph finding and "
    "the marker of a policy citation."
)
GOVERNED_CONSTRAINT_CLAUSES: tuple[str, ...] = (
    NO_UNRETRIEVED_FIGURE_CLAUSE,
    CAUSAL_CLAIM_CITATION_CLAUSE,
)
_IDENTIFIER_GUIDANCE = (
    "Codes and identifiers are not figures: write them exactly as the tools give "
    "them, joined to their prefix, for example CARC-197 or citation:UMP0002:1.0."
)
GOVERNED_CONSTRAINTS = "\n".join((*GOVERNED_CONSTRAINT_CLAUSES, _IDENTIFIER_GUIDANCE))

_PREAMBLE = (
    "You are a data analyst at a health plan. You answer only through governed "
    "tools over a semantic layer and an ontology. You have no SQL access."
)
_CLOSING = "Call one tool, or write your final answer."

#: The ONE parameter table. Coercion, the descriptors, the tool specifications and
#: the capability line are all generated from it, so none can drift from another.
_TOOL_PARAMETER_TYPES: dict[str, tuple[tuple[str, type[StrEnum]], ...]] = {
    "list_metrics": (("listing", MetricListing),),
    "query_metric": (("metric", MetricName), ("time_anchor", TimeAnchor)),
    "traverse_graph": (
        ("expected_relation", ExpectedRelation),
        ("cohort", GovernedCohort),
    ),
    "search_policy": (("topic", GovernedPolicyTopic),),
}
_TOOL_BACKING: dict[str, tuple[str, str, str]] = {
    "list_metrics": (
        "MetricDefinitionRegistry",
        "the metric definitions, with grain, exclusions and confusable neighbours",
        "Describe the governed metric definitions.",
    ),
    "query_metric": (
        "MetricQueryExecutor",
        "a MetricResultRecord with its presented figure and provenance",
        "Compute one governed metric at its governed version.",
    ),
    "traverse_graph": (
        "SemanticGraphTraversal",
        "an AbsenceFinding with the graph path that established it",
        "Ask the ontology what follows from an expected relation being absent.",
    ),
    "search_policy": (
        "SemanticGraphTraversal",
        "a PolicyCitation with its document, section and quoted span",
        "Resolve the utilization-management policy for a topic to a citation.",
    ),
}

# THE V1 TOKENISER. `_FIGURE` finds the numeric CORE of a candidate figure;
# `_figure_tokens` then widens it to the whole token and decides whether it is a
# figure at all. A percentage, a currency amount or an ISO date is ALWAYS a figure,
# whatever sits before it: signed ("-3.3%", "+2.1%"), bracketed ("[9.0%]"),
# colon-joined ("quarter:9.0%"), leading-dot (".5%"), or with a letter-prefixed or
# doubled currency sign ("US$4.7M", "$$4.7M"). A BARE number is a figure too,
# including a signed one ("-3.3 points"), unless it is a harness marker ("[3]") or
# part of an identifier - glued to a word character, or joined to one by "-", ".",
# ":", "/" or "_" (CARC-197, v4.2, HS0007, citation:UMP0002:1.0). Code review 1
# (B2) found the previous single look-behind let every signed, bracketed,
# colon-joined, leading-dot and prefixed-currency figure through unmarked.
#
# Two glued forms are figures too (refusal-evaluation `BR3.10(2)`, harnesses review
# N2, narrow form), and nothing else changed: a number glued directly after one of
# the CLOSED list of `CURRENCY_CODES`, with an optional K, M or B ("USD4.7M",
# "EUR12" - so "UMP0002" is not money), and a number joined by ":" to a word of two
# or more lowercase letters that is not itself glued to an identifier character
# ("denials:11.2"). "=" never joined an identifier, so "rate=11.2" was already a
# figure. CARC-197, CO-197, HS0007, v4.2 and citation:UMP0002:1.0 stay identifiers.
# Stated residual: a lowercase HYPHEN join ("rate-11.2") stays a non-figure, because
# a lowercase hyphen join also forms ordinary identifiers.
#
# TWO BARE-number PROVENANCE exclusions, read at ONE site through
# `_PROVENANCE_REFERENCES`. Both say the same thing: an unsigned bare number that
# points AT something the claim cites is provenance rather than a quantity the claim
# asserts, so check 1 has nothing to hold it to.
#
# (1) A DOCUMENT-SECTION number (build-and-test loop-back 2, step 61b). The figure the
# live run of 2026-10-02 was refused on: "section 2.1 of MPD0002", in a sentence whose
# `citation:UMP0002:2.1` the ":" join already excluded.
#
# (2) A METRIC VERSION number (gate revision 6, step 115). The figure the live run of
# 2026-10-07 was refused on: "(first_pass_line_denial_rate version 4.2)". `VC-6`
# REQUIRES a governed claim to resolve to a metric version, and `_render_metric` hands
# the model the words `version 4.2` - so the prompt invited the figure and check 1
# refused the answer for writing it. The compact `v4.2` was already excluded, because
# it is glued to a word character; the spelled-out form no identifier-join rule reaches.
#
# NEITHER rule is "a word before a number excuses the number", and a percentage or a
# currency amount stays a figure whatever precedes it, exactly as the paragraph above
# says.
_FIGURE = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+")
_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_IDENTIFIER_JOINERS = frozenset("-.:/_")
_SIGNS = frozenset("+-")
_MONEY_MAGNITUDES = frozenset("KMB")
CURRENCY_CODES: tuple[str, ...] = ("USD", "EUR", "GBP")
_CURRENCY_CODE_LENGTH = 3
_LABEL_JOINER = ":"
_MINIMUM_LABEL_LENGTH = 2
_MARKER = re.compile(r"\[(\d+)\]")
# What makes a bare number a DOCUMENT-SECTION number rather than a claim quantity
# (build-and-test loop-back 2, step 61b): the whole word `section` or `sections`, in
# either case, immediately before it, optionally with a "§" in between. Matched
# against the prose that ENDS where the figure token begins, so nothing but
# whitespace and that one sign may sit between the word and the number.
#
# Two deliberate narrownesses. The look-behind is `[-\w]`, not just `\w`, so a word
# that merely ends in "section" is not the word - "subsection 2.1" and
# "cross-section 2.1" keep their figures. And the caller applies this only to an
# UNSIGNED bare number, because a section number is never signed and a percentage or
# a currency amount is always a figure. Every one of those bounds is a negative
# control in `tests/harnesses/test_governed_surface.py`.
_SECTION_REFERENCE = re.compile(r"(?<![-\w])sections?\s*§?\s*$", re.IGNORECASE)
# What makes a bare number a METRIC-VERSION number rather than a claim quantity (gate
# revision 6, step 115): the whole word `version` immediately before it. The narrow
# sibling of `_SECTION_REFERENCE` above, matched the same way and sharing both of its
# deliberate narrownesses - the `[-\w]` look-behind, so "subversion 4.2",
# "cross-version 4.2" and "conversion 4.2" keep their figures, and UNSIGNEDNESS, so
# "version -4.2" keeps its figure. Unsignedness is enforced TWICE and the `\s*$` anchor
# is what actually does it, because the caller searches the prose ending at the first
# DIGIT and a sign therefore breaks the match; the caller's `left == start` restates it.
#
# ONLY THE WORD `version`, AND THAT IS A MEASUREMENT, not a guess. The two tool-result
# sites that hand the model a metric version both write exactly this word, with a space:
# `_render_metric` writes "metric <name> version <v>" and `_render_descriptor` writes
# "<name> (version <v>)". No tool output anywhere writes `v.`, `rev` or `revision`, and
# no model run has written one, so there is no measured reason to cover them and they
# are deliberately left out - a wider rule would excuse bare numbers the prompt never
# put in front of the model. The PLURAL is left out for the same reason: a single
# version number is never introduced by "versions", and `_render_descriptor`'s listing
# repeats the singular word per line. Case is matched insensitively only for parity with
# the sibling, which costs nothing the sibling does not already cost.
_VERSION_REFERENCE = re.compile(r"(?<![-\w])version\s*$", re.IGNORECASE)
#: The ONE place both provenance rules are read, so a third sibling can only be added
#: here and `_figure_tokens` keeps a single exclusion site rather than one per rule.
_PROVENANCE_REFERENCES: tuple[re.Pattern[str], ...] = (
    _SECTION_REFERENCE,
    _VERSION_REFERENCE,
)
# What may sit between a figure and its FIRST marker, and nothing else may
# (build-and-test loop-back 2): an optional magnitude suffix, then ordinary trailing
# punctuation. The live run's governed agent cited every figure and check 1 refused
# the answer anyway, because the marker had to follow the figure immediately and a
# magnitude suffix sat in between.
#
# The suffix is ONE letter from `_MONEY_MAGNITUDES` - derived, so the two readings of
# that set cannot drift - glued to the figure and ending where
# `_MAGNITUDE_SUFFIX_END` says it ends. So a spelled-out "million" is not a suffix,
# and the span can never widen into "any text may sit between a figure and its
# marker". The figure TOKEN is unchanged by this, so check 5 still compares the
# model's own characters with the presented string: a figure written differently from
# what a tool presented is still refused, one check later. No "%" appears here - the
# tokeniser already absorbs it, and `_FIGURE` is this unit's one permitted
# percent-bearing pattern.
_MAGNITUDE_LETTERS = "".join(sorted(_MONEY_MAGNITUDES))
# WHAT MUST FOLLOW A MAGNITUDE LETTER FOR IT TO BE A SUFFIX, DECLARED ONCE (gate
# revision 11, Request Changes 2026-10-18, step 161): an optional run of `_`, and then
# no identifier character. Read by BOTH sites that decide it - `_figure_tokens`, which
# absorbs the letter into a currency token, and `_MAGNITUDE_SUFFIX` below, which admits
# it between a figure and its marker - for the no-drift reason `_EMPHASIS_CHARACTERS`
# is declared once.
#
# WHY THE `_` RUN. Markdown's underscore emphasis closes AFTER the letter: `_$2.1M_ [2]`
# and `__$2.1M__ [2]` are italic and bold exactly as `*$2.1M* [2]` is. `_` is an
# identifier character, so the former rule - "not followed by an identifier character"
# - stopped the token before the `M`, read `$2.1` with no marker, and check 1 refused
# the very form the tool PRESENTS. Measured at 5ce0758 through the whole gate: refused
# at check 1 naming '$2.1'. The run counts only when NOTHING alphanumeric follows it,
# so `$2.1M_foo [2]`, `$2.1M_x_ [2]` and `$2.1Mx [2]` read exactly as they did: `$2.1`,
# with no marker. A trailing `_` with no leading one, `$2.1M_ [2]`, is admitted too,
# because gate revision 10 already reads `12.6%_ [1]` as cited: the trailing run asks
# for no balance, and neither does this.
#
# `\w` IS `_is_identifier_character`, EXACTLY: on a `str` pattern it matches what
# `str.isalnum()` accepts, plus `_`, which is that predicate's whole definition -
# asserted over every codepoint in `tests/harnesses/test_governed_surface.py`. The
# former lookahead here was the ASCII class `[0-9A-Za-z_]`, which disagrees with the
# tokeniser's predicate on 137,873 codepoints, so the two readings had already drifted
# apart before this revision. MEASURED: no outcome of `_FOLLOWING_MARKERS` moves with
# the class, because a non-ASCII alphanumeric after a magnitude letter is neither
# trailing punctuation, nor whitespace, nor a marker, so no marker can follow it
# whichever way the letter is read.
_MAGNITUDE_SUFFIX_END = r"(?=_*(?!\w))"
_ENDS_A_MAGNITUDE_SUFFIX = re.compile(_MAGNITUDE_SUFFIX_END)
_MAGNITUDE_SUFFIX = (
    rf"(?:[{_MAGNITUDE_LETTERS}{_MAGNITUDE_LETTERS.lower()}]"
    + _MAGNITUDE_SUFFIX_END
    + ")?"
)
#: The markdown emphasis characters the model actually writes, and nothing more. Read
#: twice: by check 1's permitted run (below) and by `_root_cause_sentence`, so the two
#: readings of "emphasis does not hide meaning" cannot drift apart. Markdown's OTHER
#: emphasis character, `_`, is deliberately NOT here: it reaches the first reading
#: only, through `_TRAILING_ONLY_CHARACTERS` (gate revision 10, below).
_EMPHASIS_CHARACTERS = "*`"
# MARKDOWN EMPHASIS DOES NOT HIDE A MARKER (build-and-test loop-back 3, step 70b).
# Found by the five-check audit of 2026-10-05, before any run hit it: the permitted run
# excluded `*`, so `**12.6%** [1]` read as an UNCITED figure and check 1 refused a
# correctly cited answer. Run 3's model bolded five spans - `**Rate:**`, `**Cost:**`,
# `**charged**`, `**Scope:**`, `**Supporting evidence:**` - and never a figure, by luck
# alone; the same model bolds freely, so this was the likeliest way run 4 would fail.
#
# The emphasis characters join the trailing-punctuation class rather than forming a
# second span, so emphasis and punctuation may interleave in either order (`**12.6%**,`
# and `**12.6%,**`). NOTHING else joins them: no letter, no digit and no whitespace, so
# `**12.6%** and more words [1]` is still an uncited figure and the run can never widen
# into "any text may sit between a figure and its marker". The figure TOKEN is
# untouched, so check 5 still compares the model's characters with the presented string.
#
# REPORTED AND DELIBERATELY NOT CHANGED (step 70b, human decision 2026-10-06): exactly
# ONE whitespace character may precede a marker (`\s?`). MEASURED, and the audit's own
# statement of this finding is wrong: a single newline IS one whitespace character, so a
# marker wrapped onto the next line is read as cited; what a wrap refuses is an INDENTED
# continuation, two or more. The composer controls wrapping and the model does not, so
# the rule stays as it is - the two measurements are asserted in
# `test_the_emphasis_relaxation_still_refuses_an_uncited_figure`.
#
# THE MARKUP AND TYPOGRAPHY A MODEL WRITES AROUND A CITED FIGURE (gate revision 10,
# Request Changes 2026-10-17, steps 148-151). Gate revision 9's audit of the marker
# rule (M4) measured a correctly cited figure REFUSED in six forms at 6edf87b:
# `_12.6%_ [1]`, `__12.6%__ [1]`, `“12.6%” [1]`, `12.6%— [1]`, `12.6% - [1]` and
# `12.6% ([1])`. Seven characters join the run, each one punctuation or markup and
# never a letter, a digit or whitespace, so `_12.6%_ and more words [1]` is still an
# uncited figure:
#
# - `_UNDERSCORE_EMPHASIS` - PARITY with `*` (step 149).
# - `_TYPOGRAPHIC_QUOTES` - PARITY with the straight `"` and `'` (step 150).
# - `_TYPOGRAPHIC_DASHES` - a JUDGEMENT, not parity (step 151): the em and en dash,
#   GLUED to the figure. Admitted because neither has any other role in this module -
#   no joiner, sign, date or boundary rule reads either - and MEASURED on a /tmp copy:
#   admitting them moved the glued dash forms and nothing else, not a range
#   (`11.2–12.6% [1]` still refuses `11.2`), not a sign, not an identifier, not a
#   sentence or label reading.
#
# THEY ARE NOT ADDED TO `_EMPHASIS_CHARACTERS`, ON PURPOSE. That set is also read by
# `_ABBREVIATION_OPENERS`, and `_` can sit INSIDE a word: added there, the
# underscore-joined `foo_vs.` becomes a whole-token `vs.` and joins two sentences,
# reopening gate revision 2's step-84 defect. MEASURED, not inferred, on a /tmp copy
# of 6edf87b: `Root cause: foo_vs. The lines rest [3] [4].` read as one labelled
# sentence. The opener set is check 4's reading and this revision changes check 1
# only, so the quotes and dashes stay out of it too - hence the name: these seven
# characters may TRAIL a figure and are read by nothing else.
#
# GATE REVISION 11 (Request Changes 2026-10-18, steps 158-159) MADE FOUR OF THE SEVEN
# CHECK 4 OPENERS AS WELL - the opening curly quotes and the two dashes - and did it
# WITHOUT this set: `_ABBREVIATION_OPENERS` reads `_TYPOGRAPHIC_OPENING_QUOTES` and
# `_TYPOGRAPHIC_DASHES` directly, and never reads `_TRAILING_ONLY_CHARACTERS`. So the
# CONSTANT is still read by the trailing run only. Three of its characters - `_` and the
# two CLOSING quotes - are still read by nothing else, and the step-84 reason that
# keeps `_` out of the opener set is unchanged. The name is gate revision 10's and is
# kept, because every revision-10 pin reads it and none of its characters moved.
#
# ONLY THE TRAILING RUN MOVES. Whether a number is a figure at all is decided by
# `_figure_tokens` from what PRECEDES it, before this run is consulted, so a LEADING
# `_` join (`rate_11.2`) is still an identifier and row 27's lowercase hyphen join
# (`rate-11.2`) is untouched.
#
# NOT CLOSED, AND RECORDED AS OPEN LIMITS (step 151) - each asserted still refused by
# `test_the_markup_a_model_writes_never_hides_a_marker`, whose docstring carries the
# reasons in full:
#
# - THE STRAIGHT HYPHEN `-`. It is this tokeniser's identifier joiner, its sign and its
#   date separator, and the only form admitting it would close is the glued
#   `12.6%- [1]`.
# - EVERY SPACED DASH - `12.6% - [1]`, `12.6% — [1]`, `12.6% – [1]`. No character can
#   close these: they put whitespace on BOTH sides of the dash, and the run admits one
#   whitespace character, before the marker. Closing them is M3, the human-accepted
#   single-whitespace limit.
# - A PARENTHESISED MARKER, `12.6% ([1])`. The wrapper belongs to the MARKER pattern,
#   not to this run.
# - `_$2.1M_ [2]`, a residual of the underscore parity, refused as `'$2.1'`. Not by this
#   run: the TOKENISER read a magnitude letter as a suffix only when no identifier
#   character followed it, and `_` is one, so the token stopped before the `M`
#   (`*$2.1M* [2]` was accepted). Closing it changes check 1's INPUT, not its marker
#   rule, and this revision did not touch the tokeniser. CLOSED BY GATE REVISION 11
#   (step 161) at the tokeniser, through `_MAGNITUDE_SUFFIX_END`: `_$2.1M_ [2]`,
#   `__$2.1M__ [2]` and `$2.1M_ [2]` read as `$2.1M`, cited. STILL OPEN, and out of
#   that revision's scope (step 162): the LEADING-`_` gap - `_11.2_`, `_2026-10-17_`,
#   `_2.1M_ [2]` and `_USD2.1M_ [2]` read as no figure at all, because a leading `_`
#   is an identifier join. That gap is permissive, and closing it is a stricter-
#   direction change to the tokeniser's LEADING rule.
#: Markdown's OTHER emphasis character (gate revision 10, step 149): `_12.6%_` is italic
#: and `__12.6%__` bold exactly as `*12.6%*` and `**12.6%**` are. It is an identifier
#: character and an `_IDENTIFIER_JOINERS` member, which is why it is not in
#: `_EMPHASIS_CHARACTERS` - see the block above.
_UNDERSCORE_EMPHASIS = "_"
#: The typographic quotation marks, as OPENING/CLOSING PAIRS (gate revision 11, step
#: 158): the curly forms of the straight `"` and `'`. Declared as pairs because, unlike
#: the straight forms, a curly quote closes with a DIFFERENT codepoint, and check 4's
#: mention rule (`_ABBREVIATION_OPENER_CLOSERS`) must pair each opening quote with ITS
#: closer. Literal codepoints, in this order:
#:   “  U+201C LEFT DOUBLE QUOTATION MARK,  closed by
#:   ”  U+201D RIGHT DOUBLE QUOTATION MARK
#:   ‘  U+2018 LEFT SINGLE QUOTATION MARK,  closed by
#:   ’  U+2019 RIGHT SINGLE QUOTATION MARK, also the typographic apostrophe, as the
#:      straight `'` is also the plain one
_TYPOGRAPHIC_QUOTE_PAIRS: tuple[tuple[str, str], ...] = (
    ("“", "”"),
    ("‘", "’"),
)
#: All four curly quotes (gate revision 10, step 150), which the trailing run admits:
#: parity with the straight `"` and `'` it already admitted, so nothing distinguishes
#: them but the codepoint. Derived from the pairs, so the two readings cannot drift;
#: the string is unchanged, `“”‘’`.
_TYPOGRAPHIC_QUOTES = "".join(
    opening + closing for opening, closing in _TYPOGRAPHIC_QUOTE_PAIRS
)
#: The OPENING halves only (gate revision 11, step 158), which check 4's opener set
#: reads. The CLOSING halves are NOT openers, by a measured decision recorded at
#: `_ABBREVIATION_OPENERS`.
_TYPOGRAPHIC_OPENING_QUOTES = "".join(
    opening for opening, _closing in _TYPOGRAPHIC_QUOTE_PAIRS
)
#: The typographic dashes (gate revision 10, step 151), admitted glued to the figure,
#: and since gate revision 11 (step 159) also check 4 openers, each its own closer.
#: The straight hyphen is deliberately NOT one of them - see the block above. Literal
#: codepoints, in this order:
#:   —  U+2014 EM DASH
#:   –  U+2013 EN DASH
_TYPOGRAPHIC_DASHES = "—–"
#: Every character gate revision 10 lets TRAIL a figure, and nothing more. Read ONCE, by
#: `_TRAILING_PUNCTUATION`. `_ABBREVIATION_OPENERS` never reads this constant: `_` stays
#: out of the opener set for the step-84 reason above, and the four characters gate
#: revision 11 made openers reach that set through their own constants.
_TRAILING_ONLY_CHARACTERS = (
    _UNDERSCORE_EMPHASIS + _TYPOGRAPHIC_QUOTES + _TYPOGRAPHIC_DASHES
)
_TRAILING_PUNCTUATION = (
    rf"[.,;:!?)'\"{_EMPHASIS_CHARACTERS}{_TRAILING_ONLY_CHARACTERS}]*"
)
_FOLLOWING_MARKERS = re.compile(
    _MAGNITUDE_SUFFIX + _TRAILING_PUNCTUATION + r"(?:\s?\[\d+\])+"
)
#: A CANDIDATE sentence boundary. Whether a candidate IS one is decided by
#: `_sentence_boundaries`, the single routine both `_sentences` and `_sentence_at` read.
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
#: The abbreviations whose closing period is NEVER a sentence boundary (gate revision,
#: Request Changes 2026-10-06). Read once, by `_sentence_boundaries`, for the same
#: no-drift reason `_EMPHASIS_CHARACTERS` is read once.
#
# AN ABBREVIATION DOES NOT END THE ROOT-CAUSE SENTENCE. Fourth instance of the one
# defect class behind all three live failures: the check enforced something the prompt
# never asks for. `CAUSAL_CLAIM_CITATION_CLAUSE` asks for the cause "in one sentence
# beginning 'Root cause:'" followed by a graph-finding marker and a policy-citation
# marker, and says nothing about abbreviations. A bare `(?<=[.!?])\s+` split on the
# period inside `e.g.`, so the root-cause sentence truncated to `Root cause: HS0007,
# e.g.`, both required markers landed in the following fragment, and check 4 refused a
# fully prompt-compliant answer with "cites no graph finding". Measured on the runtime
# fixture, not inferred: `e.g.`, `i.e.` and `vs.` each refused; the same sentence
# without an abbreviation accepted. Run 3 escaped by using none, and a model writes
# `e.g.` readily.
#
# `etc.` AND `no.` ARE EXCLUDED ON PURPOSE - DO NOT "COMPLETE" THIS LIST. Both
# legitimately END an English sentence ("…reversals, duplicates, etc."), and suppressing
# their boundaries would let the labelled sentence swallow the NEXT sentence's markers:
# an answer whose labelled sentence cites nothing would pass by borrowing the citations
# after it. Control 4 (gate revision 3, step 93) PROVES that exclusion by flipping it -
# with `etc.` monkeypatched into this tuple, the very same prose is accepted.
#
# `approx.` IS BACK, AND STAYS (gate revision 3, Request Changes 2026-10-07, step 89).
# Gate revision 2 removed it to close borrowing from the sentence BEFORE the label. The
# removal bought nothing against that hole, because `_begins_with_root_cause_label`'s
# override closes it for EVERY member - measured over all five, `cf.` included - and it
# cost a FALSE-REJECTION class, the one direction that has already refused three live
# runs:
#
#   Root cause: HS0007 under-notified, approx. Advanced imaging lines were denied
#   [3] [4].
#
# accepted at de95f0d, REFUSED at 4ebf68e: the labelled sentence truncated to `Root
# cause: HS0007 under-notified, approx.` and both required markers landed in the
# fragment after it. A model writes `approx.` mid-sentence readily. So nobody removes
# this entry again for gate revision 2's reason.
#
# WHAT MEMBERSHIP COSTS, STATED HERE RATHER THAN DISCOVERED LATER (step 95). Every
# permitted member can END the labelled sentence and let it borrow the FOLLOWING
# sentence's markers. `e.g.`, `i.e.`, `vs.` and `cf.` already could at both earlier
# revisions, and `approx.` can again:
#
#   Root cause: HS0007 failed to notify, e.g. The lines rest on absence finding [3]
#   and policy citation [4].
#
# is accepted at de95f0d, at 4ebf68e and here. That is R-11, RECORDED AND NOT CLOSED;
# `_root_cause_sentence` carries the measurement that rules out the one mechanism
# available for closing it. So the criterion this tuple actually enforces is narrower
# than "forms that essentially never end a sentence": it is "forms whose closing period
# must not truncate the sentence it sits inside". The two excluded terminal forms are
# the only place the wider criterion bites, and it bites on one side only.
_NON_TERMINAL_ABBREVIATIONS: tuple[str, ...] = (
    "e.g.",
    "i.e.",
    "vs.",
    "cf.",
    "approx.",
)
#: What may precede a non-terminal abbreviation for it to be a WHOLE token. Declared
#: POSITIVELY (gate revision 2, step 84): the former guard rejected only a preceding
#: alphanumeric or period, so the hyphen-joined `foo-vs.` ended in a permitted
#: abbreviation's letters with a hyphen in front and was suppressed - a token nobody
#: declared became a way to join two sentences. A hyphen is deliberately absent here,
#: and so is every other character that can sit INSIDE a word.
#
# THE OPENING CURLY QUOTES AND THE TWO DASHES ARE OPENERS (gate revision 11, Request
# Changes 2026-10-18, steps 158-160). At 5ce0758 the set held the straight quotes and
# neither the curly ones nor a dash, so `(“e.g. the cohort”)` and `imaging—e.g. the
# cohort—so` were not whole tokens, the abbreviation's period ended the labelled
# sentence, and check 4 refused a prompt-compliant answer with "cites no graph
# finding" - MEASURED through the whole gate, while the straight twin `("e.g. the
# cohort")` was accepted. Gate revision 10 found it, and five live runs have each died
# on a different false rejection.
#
# - `“` and `‘` - PARITY with the straight `"` and `'`, which were already openers.
# - `—` and `–` - a JUDGEMENT, not parity: each its own closer, as the straight quotes
#   are. A closed-up dash SEPARATES two words rather than joining them, so the word
#   after it is a whole token: `imaging—vs. the control cohort—was denied` is ordinary
#   English, and so its `vs.` must not end the sentence. The en dash is admitted with
#   the em dash because a model writes one where the other belongs, and because no
#   English compound or range continues into one of the five abbreviations. MEASURED
#   on /tmp copies: each dash moved its own opener families and nothing else, and no
#   token outcome moved, because check 1 never reads this set.
#
# NOT OPENERS, EACH BY A MEASURED DECISION:
#
# - THE CLOSING CURLY QUOTES `”` AND `’`. The straight forms are openers because they
#   have no direction; the curly forms do, and a closing quote never correctly precedes
#   the abbreviation it quotes. MEASURED as openers: they bought only wrong-direction
#   typography - `(”e.g. …”)` and `(’e.g. …’)`, recorded as still refused - and `’`, the
#   typographic apostrophe, joined `foo’vs.` and every other in-word abbreviation into
#   one sentence: step 84's defect reopened. They also widened R-11 and the label reader
#   further, at no measured gain.
# - THE STRAIGHT HYPHEN, for step 84's reason. MEASURED again: admitted, `foo-vs. The
#   cohort is large.` read as one sentence.
# - `_`, for the same reason (gate revision 10, step 149).
#
# WHAT THE NEW OPENERS COST, MEASURED AND NOT TUNED (step 160). An opener is read three
# times - by `_closes_a_non_terminal_abbreviation`, by `_begins_with_root_cause_label`,
# and through `_ABBREVIATION_OPENER_CLOSERS` by the mention rule - so each new opener
# widens all three readings:
#
# - R-11 WIDENS: a permitted abbreviation behind a new opener can now END the labelled
#   sentence and borrow the next sentence's markers, exactly as it already could behind
#   a straight quote. 60 shapes moved REFUSE to ACCEPT on the /tmp probe: four openers,
#   five abbreviations, three spacings. R-11 is an accepted limit and is not attempted;
#   `test_r11_widens_behind_every_new_opener_as_measured` pins the trade.
# - THE LABEL READER WIDENS: `“Root cause:`, `‘Root cause:`, `—Root cause:` and
#   `–Root cause:` are labelled sentences now, as `"Root cause:` already was. That moved
#   20 shapes ACCEPT to REFUSE, and EVERY ONE is a refusal the straight twin already
#   gets at 5ce0758: a labelled sentence citing nothing with a neighbour carrying the
#   co-citation, a mention-only answer, R-15's second labelled sentence, and R-21's
#   bound. No prompt-compliant shape moved toward refusal.
# - THE MENTION RULE covers the new openers on the day they are added, which is why the
#   curly quotes are DECLARED PAIRS below. MEASURED without them: `“Root cause:” is the
#   required opener.` is not read as a mention, stays in the set check 4 reads, and the
#   answer is refused for it even with a compliant claim behind it - R-14, the false
#   rejection gate revision 4 closed, back for the curly forms.
_ABBREVIATION_OPENERS = (
    "([{\"'" + _EMPHASIS_CHARACTERS + _TYPOGRAPHIC_OPENING_QUOTES + _TYPOGRAPHIC_DASHES
)
#: The delimiters whose closing counterpart DIFFERS from their opener: the three
#: brackets, and since gate revision 11 the two curly quote pairs. Declared as pairs
#: because nothing in the standard library derives `)` from `(` or `”` from `“` -
#: `unicodedata.mirrored` says only WHETHER a character mirrors, never into what, and
#: the curly quotes do not mirror at all - and every other opener is its own
#: counterpart.
_ASYMMETRIC_DELIMITER_PAIRS: tuple[tuple[str, str], ...] = (
    ("(", ")"),
    ("[", "]"),
    ("{", "}"),
    *_TYPOGRAPHIC_QUOTE_PAIRS,
)
#: Every opener's CLOSING counterpart, KEYED OVER `_ABBREVIATION_OPENERS` ITSELF (gate
#: revision 4, Request Changes 2026-10-07, step 99). The opener set stays the single
#: source of WHICH characters open: an opener added there appears here on the same day,
#: symmetric by default, so the two readings cannot drift - the same no-drift rule steps
#: 75, 82 and 90 follow. `test_every_opener_has_a_closing_counterpart` asserts the key
#: set is exactly the opener set and that no declared pair names a character the opener
#: set does not hold.
_ABBREVIATION_OPENER_CLOSERS: dict[str, str] = {
    opener: dict(_ASYMMETRIC_DELIMITER_PAIRS).get(opener, opener)
    for opener in _ABBREVIATION_OPENERS
}
# THERE IS NO FOLDED FORM OF THE LABEL HERE, ON PURPOSE (gate revision 5, Request
# Changes 2026-10-07, step 108). Step 91's `_FOLDED_ROOT_CAUSE_LABEL` stood here and is
# REVERTED: this gate compares against `ROOT_CAUSE_LABEL` exactly, the form
# `CAUSAL_CLAIM_CITATION_CLAUSE` spells. `_begins_with_root_cause_label` carries the
# measurement, the deliberate divergence from `ungoverned.py`, and the cost. Do not
# reintroduce a folded constant here without reading that docstring first.

E = TypeVar("E", bound=StrEnum)


class GovernedHarnessError(Exception):
    """Base for this harness's fatal conditions. Never caught broadly."""


class GovernedHarnessMisconfigured(GovernedHarnessError):
    """The injected components cannot serve the typed surface unambiguously."""


class GovernedRunFailed(GovernedHarnessError):
    """A model failure on the governed path. The failed call was appended first.

    `error_class` is the U2 class of the failure it wraps (refusal-evaluation
    `BR3.10(3)`), so a caller can branch on retryable versus fatal without parsing
    the message.
    """

    def __init__(self, message: str, error_class: ModelErrorClass) -> None:
        super().__init__(message)
        self.error_class = error_class


class GovernedAnswerRejected(GovernedHarnessError):
    """`V1` refused the answer. Fatal: never a warning, never a partial answer.

    The rejected prose travels on the exception (`prose`), so the answer the gate
    refused is not lost; it is never written to the run record (review F7).
    """

    def __init__(self, check: int, detail: str, prose: str = "") -> None:
        super().__init__(f"V1 check {check} failed: {detail}")
        self.check = check
        self.detail = detail
        self.prose = prose


class GovernedTurnCeilingExhausted(GovernedHarnessError):
    """The model was still calling tools at the turn ceiling. A FAILED run.

    Never recorded as an answer: an empty answer recorded as `answered` would let
    three such runs share one digest and pass U8's identity check (review B3).
    """


# --- C16 --------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class GovernedClaim:
    """One claim, with all four `VC-6` parts attached to it individually."""

    governed_claim_identifier: str
    governed_answer_identifier: str
    claim_text: str
    reference_marker: str
    metric_version: str
    graph_path_identifier: str
    policy_citation_identifier: str
    lineage_identifier: str


@dataclass(frozen=True, slots=True)
class GovernedAnswer:
    governed_answer_identifier: str
    iteration_identifier: str
    prose: str
    claim_set: tuple[GovernedClaim, ...]
    reference_block_entries: tuple[str, ...]
    prose_rendering_digest: str


@dataclass(frozen=True, slots=True)
class GovernedRefusal:
    """unit-local. An EVALUATION question the governed agent declined to answer.

    Reachable only through `answer(question)` for a question other than the
    canonical one - the path U7's refusal evaluation uses - and only when the prose
    begins with `REFUSAL_TOKEN`, states no figure and carries no marker. The token
    does not constrain what follows it: a causal claim made in words after it is
    still a refusal (refusal-evaluation `Q8`, a stated limit). It is a distinct TYPE,
    so a refusal can
    never be mistaken for an ordinary answered result. The canonical question never
    yields one: there, an answer with no claim fails `V1` (review B3).
    """

    governed_refusal_identifier: str
    iteration_identifier: str
    question: str
    prose: str


@dataclass(frozen=True, slots=True)
class GovernedToolDescriptor:
    tool_name: str
    enumerated_parameter_types: tuple[str, ...]
    backing_component_name: str
    returns: str


GOVERNED_TOOL_DESCRIPTORS: tuple[GovernedToolDescriptor, ...] = tuple(
    GovernedToolDescriptor(
        tool_name=name,
        enumerated_parameter_types=tuple(kind.__name__ for _, kind in parameters),
        backing_component_name=_TOOL_BACKING[name][0],
        returns=_TOOL_BACKING[name][1],
    )
    for name, parameters in _TOOL_PARAMETER_TYPES.items()
)


# --- the coercion site --------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class CoercedToolCall:
    """A tool call whose every argument is a member of its enumeration."""

    tool_name: str
    arguments: tuple[tuple[str, StrEnum], ...]


@dataclass(frozen=True, slots=True)
class ToolArgumentRejection:
    """`BR4.6`: returned to the model as the tool's result, so it can choose again."""

    tool_name: str
    message: str


def coerce_tool_arguments(call: ToolCall) -> CoercedToolCall | ToolArgumentRejection:
    """THE ONE COERCION SITE (`BR4.5`). Strings in; enumeration members or a refusal.

    Never raises on a bad argument and never falls back to a default.
    """
    parameters = _TOOL_PARAMETER_TYPES.get(call.tool_name)
    if parameters is None:
        return ToolArgumentRejection(
            call.tool_name,
            f"there is no tool named {call.tool_name!r}; the tools are "
            f"{', '.join(_TOOL_PARAMETER_TYPES)}",
        )
    supplied = dict(call.arguments)
    expected = [name for name, _ in parameters]
    unexpected = sorted(set(supplied) - set(expected))
    if unexpected:
        return ToolArgumentRejection(
            call.tool_name,
            f"{call.tool_name} takes only {', '.join(expected)}; "
            f"unexpected: {', '.join(unexpected)}",
        )
    coerced: tuple[tuple[str, StrEnum], ...] = ()
    for name, parameter_type in parameters:
        legal = ", ".join(member.value for member in parameter_type)
        raw = supplied.get(name)
        if raw is None:
            return ToolArgumentRejection(
                call.tool_name, f"{name} is required; its legal values are: {legal}"
            )
        try:
            value = parameter_type(raw)
        except ValueError:
            return ToolArgumentRejection(
                call.tool_name,
                f"{name}={raw!r} is not a legal value; its legal values are: {legal}",
            )
        coerced += ((name, value),)
    return CoercedToolCall(call.tool_name, coerced)


def _typed(arguments: Mapping[str, StrEnum], name: str, kind: type[E]) -> E:
    value = arguments[name]
    if not isinstance(value, kind):  # pragma: no cover - coercion guarantees it
        raise TypeError(f"{name} is {type(value).__name__}, not {kind.__name__}")
    return value


# --- tool results, markers and evidence ----------------------------------------------


@dataclass(frozen=True, slots=True)
class ToolEvidence:
    """What a marker resolves to: one citable tool result and its presented figure."""

    marker: str
    tool_name: str
    presented_figure: str | None
    metric_record: MetricResultRecord | None = None
    absence_finding: AbsenceFinding | None = None
    policy_citation: PolicyCitation | None = None


@dataclass(frozen=True, slots=True)
class _ToolResult:
    text: str
    metric_record: MetricResultRecord | None = None
    absence_finding: AbsenceFinding | None = None
    policy_citation: PolicyCitation | None = None

    @property
    def is_citable(self) -> bool:
        return any(
            part is not None
            for part in (self.metric_record, self.absence_finding, self.policy_citation)
        )


def _render_descriptor(descriptor: MetricDescriptor) -> str:
    neighbours = ", ".join(n.value for n in descriptor.confusable_neighbours) or "none"
    exclusions = "; ".join(descriptor.exclusions) or "none"
    return (
        f"- {descriptor.metric.value} (version {descriptor.version}): grain "
        f"{descriptor.grain.value}; returns {descriptor.returns.value}; numerator: "
        f"{descriptor.numerator_description}; exclusions: {exclusions}; time anchor "
        f"{descriptor.time_anchor.value}; owner {descriptor.owner}; confusable "
        f"with: {neighbours}"
    )


def _render_metric(marker: str, record: MetricResultRecord) -> tuple[str, str | None]:
    figure = figure_from_record(record)
    presented = present(figure) if figure is not None else None
    shown = (
        f"presented figure: {presented} (copy it exactly, followed by {marker})"
        if presented is not None
        else f"presented figure: none - undefined ({record.undefined_reason})"
    )
    text = (
        f"metric {record.metric_name.value} version {record.metric_version}\n"
        f"{shown}\n"
        f"graph path: {record.graph_path_identifier}\n"
        f"policy citation: {record.policy_citation_identifier}\n"
        f"lineage: {record.lineage_identifier}"
    )
    return text, presented


# --- assembly -------------------------------------------------------------------------


def _markers_in_order(prose: str) -> tuple[str, ...]:
    seen: tuple[str, ...] = ()
    for match in _MARKER.finditer(prose):
        if match.group(0) not in seen:
            seen += (match.group(0),)
    return seen


def _closes_a_non_terminal_abbreviation(prose: str, boundary: int) -> bool:
    """Whether the period just before `boundary` belongs to an abbreviation.

    Matched case-insensitively and only as a WHOLE token: the abbreviation must either
    open the prose or be preceded by whitespace or a declared opening delimiter, so
    `revs.` is still a sentence boundary even though it ends in the letters of `vs.`,
    and so is the hyphen-joined `foo-vs.` (gate revision 2, step 84). Since gate
    revision 11 the declared openers include the opening curly quotes and the two
    dashes, so `(“e.g. …”)` and `imaging—e.g. …` are whole tokens too; the
    apostrophe-joined `foo’vs.` is still a boundary, because `’` is not an opener.
    """
    preceding = prose[:boundary].lower()
    for abbreviation in _NON_TERMINAL_ABBREVIATIONS:
        if not preceding.endswith(abbreviation):
            continue
        before = preceding[: -len(abbreviation)]
        if before and not (before[-1].isspace() or before[-1] in _ABBREVIATION_OPENERS):
            continue
        return True
    return False


def _begins_with_root_cause_label(text: str) -> bool:
    """Whether `text` BEGINS the sentence the prompt labels. THE one reading of it.

    Read twice - by `_root_cause_sentence`, which picks the sentence check 4 reads, and
    by `_sentence_boundaries`, which must never hide that label behind a merge - for the
    same no-drift reason `_EMPHASIS_CHARACTERS` is declared once. Were the two to
    differ, the boundary set would keep a label the sentence reader does not recognise,
    or merge one it does.

    Markdown emphasis around the label does not hide it: `**Root cause:**` is the same
    sentence. Only the declared openers are stripped, never prose and never whitespace,
    so a sentence that merely MENTIONS the label further in is not it.

    WHAT IS STRIPPED IS `_ABBREVIATION_OPENERS`, THE SET THE SUPPRESSION ITSELF
    RECOGNISES (gate revision 3, Request Changes 2026-10-07, step 90). It was
    `_EMPHASIS_CHARACTERS` alone, so an opener the suppression accepted in front of an
    abbreviation hid the label from the one reader that has to see it: in
    `…, e.g. "Root cause: HS0007 failed to notify."` and its bracketed twin the two
    merged into ONE sentence, `_root_cause_sentence` returned None, check 4's labelled
    rule never fired, and the PRECEDING sentence's markers carried the answer. Measured
    on the runtime fixture, not inferred: both forms accepted at 4ebf68e, both refused
    here. The emphasis characters are INSIDE that set, so nothing the earlier reading
    recognised is lost, and reading the ONE set is what stops the suppression and the
    label reader drifting apart - the same no-drift rule steps 75 and 82 follow.

    So when gate revision 11 widened the set (steps 158-159), this reading widened with
    it on the same day: `“Root cause:`, `‘Root cause:`, `—Root cause:` and `–Root
    cause:` begin the labelled sentence now, as `"Root cause:` already did. MEASURED:
    the shapes that moved are refusals the straight twin already got - a labelled
    sentence citing nothing beside a co-citing neighbour, a mention-only answer, R-15's
    second labelled sentence - and no prompt-compliant shape moved toward refusal. The
    closing curly quotes, the hyphen and `_` are not stripped, because they are not
    openers.

    MATCHED CASE-SENSITIVELY, AND DELIBERATELY NOT AS `ungoverned.py` MATCHES IT (gate
    revision 5, Request Changes 2026-10-07, steps 108-109). THE TWO HARNESSES DIVERGE
    HERE ON PURPOSE; NOBODY SHOULD "FIX" THE DIVERGENCE BACK. `ungoverned.py:415` finds
    the label with `text.lower().find(...)`, and that is right THERE: the ungoverned
    agent is handed no format instruction it can be held to, so the loosest reading of
    whatever it writes is the honest one. This gate is held to the label
    `CAUSAL_CLAIM_CITATION_CLAUSE` SPELLS - `Root cause:`, exactly - because the
    governed model was told to write that and nothing else. Step 91 folded the case here
    for consistency between the two harnesses, and consistency was the wrong thing to
    buy: the fold cost a FALSE-REJECTION class, the one direction that has already
    refused three live runs.

        root cause: summary follows. Root cause: HS0007 failed to notify [3] [4].
        ROOT CAUSE: below. Root cause: HS0007 failed to notify [3] [4].

    REFUSED at 3b860bb, ACCEPTED here - measured on the runtime fixture, not inferred.
    The fold made the differently-cased LEAD-IN a labelled sentence, step 100's set
    reader held that lead-in to the co-citation rule, and the compliant claim behind it
    could not rescue it. Neither gate-revision-4 change can reach these two shapes: the
    mention rule needs a delimiter the label closes immediately, and the set reader only
    ever TIGHTENS. Separating a lead-in from R-21's uncited claim
    (`Root cause: the cohort was denied.`) needs to know whether a sentence STATES a
    cause - the lexical judgement step 92 refused for R-11 and step 99 refused for
    R-21 - so the revert is the only move that closes them with no judgement at all.

    WHAT THE REVERT COSTS, MEASURED AND NOT GUESSED (step 109). A differently-cased
    label is invisible to this gate again, so an answer whose ONLY label is
    differently-cased has NO labelled sentence and the labelled rule never fires on it.
    THE COST IS LARGER THAN THE PLAN FOR THIS REVISION EXPECTED, and it is written here
    rather than left to be rediscovered: the plan expected the canonical branch to
    refuse such an answer for a missing root-cause sentence, and MEASURED IT DOES NOT.
    Nothing in `validate_governed_answer` requires a labelled sentence to EXIST - check
    4's `require_root_cause` branch requires a cited graph FINDING, not a label - so
    such an answer is held to the STRUCTURAL rule alone. Two shapes 3b860bb refused are
    accepted here:

        … absence finding [3] and policy citation [4], excluding reversals.
        root cause: HS0007 failed to notify.

    and its twin with the label behind a permitted abbreviation. Both are answers whose
    labelled sentence cites nothing of its own while a neighbour carries the
    co-citation, so both are TRUE catches that step 91 bought and this revert gives
    back. The loss is BOUNDED to answers that co-cite somewhere: with no co-citing
    neighbour the structural rule still refuses, with `the root-cause claim [3] cites no
    policy citation in its sentence` - measured identical at 3b860bb and here. The trade
    is taken in this direction for the reason R-11 and R-21 are taken in it: a false
    rejection costs a live run and the budget allows one more, where a borrowed or
    missing citation costs evidence quality and no run.
    """
    return text.lstrip(_ABBREVIATION_OPENERS).startswith(ROOT_CAUSE_LABEL)


def _sentence_boundaries(prose: str) -> tuple[re.Match[str], ...]:
    """THE boundary set. One routine, read by `_sentences` and `_sentence_at` alike.

    Python's `re` requires a fixed-width lookbehind, so the abbreviation rule cannot
    live inside `_SENTENCE_END`'s pattern as one multi-alternative lookbehind; it is a
    predicate over the candidates that pattern finds. Both readers call this, so "one
    boundary set" is structural rather than a convention a later edit can break.

    THE LABEL IS NEVER HIDDEN BY A MERGE (gate revision 2, Request Changes 2026-10-06).
    Step 76 reasoned about an abbreviation INSIDE the labelled sentence and excluded the
    terminal forms so a sentence ending in one could not merge with the labelled
    sentence after it. Its mirror was missed: a PERMITTED abbreviation in that same
    position. The two merged, the merged sentence no longer BEGAN with the label,
    `_root_cause_sentence` returned None, check 4's labelled rule never fired, and the
    PRECEDING sentence's own markers carried the answer - so an answer whose root-cause
    claim cited nothing of its own passed by borrowing its neighbour's citations.
    Measured on the runtime fixture: `e.g.`, `vs.` and `approx.` each gave one sentence
    and no labelled sentence, where the excluded `etc.` gave two and was found
    correctly.

    So a candidate the LABEL follows is always a boundary, whatever precedes it. This
    strictly TIGHTENS the gate: the only shapes it newly splits are ones where a label
    follows a period, which no honest answer writes mid-sentence ("excluding reversals,
    e.g. Root cause:" is not English), and every shape it splits is one check 4 must
    read as a labelled sentence rather than silently skip.
    """
    return tuple(
        match
        for match in _SENTENCE_END.finditer(prose)
        if _begins_with_root_cause_label(prose[match.end() :])
        or not _closes_a_non_terminal_abbreviation(prose, match.start())
    )


def _sentence_at(prose: str, position: int) -> str:
    start = 0
    for match in _sentence_boundaries(prose):
        if match.start() >= position:
            return prose[start : match.start()].strip()
        start = match.end()
    return prose[start:].strip()


def _sentences(prose: str) -> tuple[str, ...]:
    """Every sentence of the prose, split on the SAME boundary as `_sentence_at`.

    Check 4 needs the whole set, not the one sentence a position falls in: a marker
    may be introduced in an evidence bullet and cited again in the root-cause
    sentence, and only one of those two sentences carries the co-citation.
    """
    parts: tuple[str, ...] = ()
    start = 0
    for match in _sentence_boundaries(prose):
        parts += (prose[start : match.start()],)
        start = match.end()
    parts += (prose[start:],)
    return tuple(part.strip() for part in parts if part.strip())


def _root_cause_sentence(prose: str) -> str | None:
    """The FIRST sentence BEGINNING with `ROOT_CAUSE_LABEL`, mention or claim.

    `CAUSAL_CLAIM_CITATION_CLAUSE` asks the model to "state the cause in one sentence
    beginning 'Root cause:' and follow it with the marker of a graph finding and the
    marker of a policy citation", so when the model writes that sentence, that is
    where the co-citation belongs.

    NO LONGER WHAT CHECK 4 READS FOR THE CO-CITATION (gate revision 4, step 100). A
    first match cannot serve both directions of this check at once - R-14 needs a LATER
    compliant labelled sentence to be reachable, R-15 needs a LATER non-citing one to be
    caught - so check 4 reads `_root_cause_claim_sentences`, the whole set. What this
    function answers is the ONE question that remains single-valued: whether the prose
    carries a labelled sentence AT ALL, which is how check 4 tells "no label anywhere"
    (not its business) from "a label that only ever MENTIONS itself" (step 101, which
    refuses it). It is deliberately mention-AGNOSTIC, so the boundary-set and
    label-reader controls that assert against it keep asserting about the boundary set
    alone.

    Markdown emphasis around the label does not hide it: the same model that bolds a
    figure bolds a heading, and `**Root cause:**` is the same sentence. That reading
    lives in `_begins_with_root_cause_label`, which `_sentence_boundaries` reads too, so
    the boundary set cannot merge away a label this function would have recognised (gate
    revision 2, step 82).

    R-11, REPORTED AND DELIBERATELY NOT CLOSED (gate revision 3, step 92, 2026-10-07).
    A permitted abbreviation ENDING the labelled sentence lets it absorb the FOLLOWING
    sentence, so check 4 can be satisfied by markers nobody would read as belonging to
    the root-cause claim:

        Root cause: HS0007 failed to notify, e.g. The lines rest on absence finding
        [3] and policy citation [4].

    accepted at de95f0d, at 4ebf68e and here. The comment above
    `_NON_TERMINAL_ABBREVIATIONS` used to claim the exclusion of the terminal forms
    prevented this; it prevents it for those forms only, and it is now stated that way.

    WHY IT IS NOT CLOSED, MEASURED RATHER THAN ARGUED. The one mechanism available is to
    bound the labelled sentence at its FIRST suppressed boundary instead of extending
    past it. Implemented on a copy of 4ebf68e and run against the runtime fixture, that
    bound REFUSES all three shapes gate revision 1 exists to accept - `Root cause:
    HS0007, e.g. the advanced imaging notification cohort, failed to notify [3] [4].`
    and its `i.e.` and `vs.` twins - because in every one of them the markers also lie
    beyond a suppressed boundary. With `approx.` restored it refuses the step-89 shape
    too. The two shapes are structurally identical; the only thing separating them is
    whether the word after the abbreviation opens a new sentence, which is a lexical
    judgement this gate cannot make without inventing a NEW false-rejection class
    (`vs. HS0009`, `e.g. Northstar Health` are ordinary continuations). A gate that
    refuses a prompt-compliant answer has already failed three live runs; one that
    accepts a borrowed citation costs evidence quality and no run. So the trade is taken
    deliberately, in that direction, and `test_the_labelled_sentence_can_still_borrow_
    the_sentence_after_it` pins it so no later change makes it silently.

    GATE REVISION 11 WIDENED R-11, AND SAYS SO (step 160). Every new opener is a new
    position from which a permitted abbreviation can END the labelled sentence, so
    `Root cause: HS0007 failed to notify—e.g. The lines rest on absence finding [3] and
    policy citation [4].` and its siblings behind `“`, `‘` and `–` moved from REFUSED to
    ACCEPTED - the trade above, extended to four more characters, and pinned by
    `test_r11_widens_behind_every_new_opener_as_measured`. Not tuned: R-11 is an
    accepted limit.
    """
    for sentence in _sentences(prose):
        if _begins_with_root_cause_label(sentence):
            return sentence
    return None


def _mentions_the_root_cause_label_without_claiming(sentence: str) -> bool:
    """Whether `sentence` MENTIONS the label instead of making a causal claim.

    THE RULE, ONCE AND PLAINLY (gate revision 4, Request Changes 2026-10-07, step 99):
    a labelled sentence whose label is immediately followed by the CLOSING COUNTERPART
    of the delimiter that opened it, and which carries no marker at all, is talking
    ABOUT the label rather than stating a cause. It is not a labelled claim and does not
    belong in the set check 4 reads.

        "Root cause:" is the required opener. Root cause: HS0007 failed to notify [3]
        [4].

    REFUSED at 04005ba and at 4ebf68e, both of them on the MENTION: steps 90 and 91
    widened what counts as labelled, so the mention became the first match and shielded
    the compliant claim behind it. That is R-14, and it can refuse the last live run the
    budget allows - the one direction that has already cost three runs.

    BOTH HALVES OF THE RULE ARE LOAD-BEARING, and the second one is why no accepted
    shape moves. The delimiter half alone would class `**Root cause:** HS0007 failed to
    notify [3] [4].` as a mention - the label closed by the `*` that opened it - and
    that is a prompt-compliant causal claim in the heading style run 3's own model used
    five times (`**Rate:**`, `**Scope:**`, `**Supporting evidence:**`). Measured at
    04005ba: that shape and its six siblings over the whole opener set are ACCEPTED, and
    they stay accepted here, because a sentence that quotes the label and then cites its
    evidence IS a cited causal claim. A sentence that quotes the label and cites nothing
    is not. Nothing lexical is read: only the delimiter pairing and the presence of a
    marker.

    WHAT THE SECOND HALF COSTS, stated rather than discovered later. A labelled sentence
    that is delimiter-closed, states a real cause and cites nothing is excused as a
    mention. It was refused at 04005ba whenever it was the FIRST labelled sentence. The
    shapes are structurally identical - `"Root cause:" is the required opener.` and
    `"Root cause:" the cohort was denied.` differ only lexically - so this is the same
    trade R-11 records, taken in the same direction: a borrowed or missing citation
    costs evidence quality, a false rejection costs a run. Step 101 bounds it: an answer
    whose labelled sentences are ALL mentions has stated no cited cause and is refused,
    so the exclusion can never empty the set into a vacuous pass.
    """
    if not _begins_with_root_cause_label(sentence):
        return False
    stripped = sentence.lstrip(_ABBREVIATION_OPENERS)
    opened = sentence[: len(sentence) - len(stripped)]
    if not opened:
        return False
    # The INNERMOST opener is the one the label sits directly inside, so the nested
    # `"(Root cause:)"` pairs on `(`. Both pairings are covered: the asymmetric brackets
    # and the curly quote pairs by `_ASYMMETRIC_DELIMITER_PAIRS`, and `"`, `'`, `*`, the
    # code-span backtick and the two dashes by the symmetric default.
    closer = _ABBREVIATION_OPENER_CLOSERS[opened[-1]]
    following = stripped[len(ROOT_CAUSE_LABEL) :]
    if not following.startswith(closer):
        return False
    return _markers_in_order(sentence) == ()


def _root_cause_claim_sentences(prose: str) -> tuple[str, ...]:
    """EVERY labelled sentence that makes a claim - the set check 4 reads (step 100).

    Not the first one. A first match cannot satisfy both directions of this check: R-14
    wants a later compliant labelled sentence REACHABLE, which argues for "any labelled
    sentence cites", and R-15 wants a later non-citing one CAUGHT, which argues for
    "every labelled sentence cites". Under a first-match reader the two are
    irreconcilable, so what changes is the SET: with mentions out of it (step 99),
    "every labelled sentence cites" satisfies both.

    R-15, the catch the first-match reader lost, MEASURED rather than inferred:

        root cause: HS0007 failed to notify [3] [4]. Root cause: the cohort was denied.

    ACCEPTED at 04005ba. The first labelled sentence satisfied the rule and the second
    was never examined, so a non-citing causal claim rode in behind a compliant one.
    Refused here, and the refusal NAMES the sentence that failed, because a multi-claim
    answer otherwise gets a message that fits neither of them.
    """
    return tuple(
        sentence
        for sentence in _sentences(prose)
        if _begins_with_root_cause_label(sentence)
        and not _mentions_the_root_cause_label_without_claiming(sentence)
    )


def governed_metric_record(
    retrieved: Mapping[str, ToolEvidence],
) -> MetricResultRecord | None:
    """The record of the metric a non-numeric claim explains, or None (`BR5.9`).

    That metric is U5's governed one, `GOVERNED_METRIC` at `GOVERNED_METRIC_VERSION`
    - the figure the canonical question is about - and never "whichever record came
    first", which made the root-cause claim cite the dollars metric when the money
    tool happened to be called first (review B4). If it was not retrieved in this
    conversation, or was retrieved with two different provenances, there is no
    single honest source: None, so the claim is not emitted and `V1` fails the run.
    """
    records = {
        (
            str(item.metric_record.metric_version),
            item.metric_record.graph_path_identifier,
            item.metric_record.policy_citation_identifier,
            str(item.metric_record.lineage_identifier),
        ): item.metric_record
        for item in retrieved.values()
        if item.metric_record is not None
        and item.metric_record.metric_name is GOVERNED_METRIC
        and item.metric_record.metric_version == GOVERNED_METRIC_VERSION
    }
    if len(records) != 1:
        return None
    return next(iter(records.values()))


def _provenance(
    item: ToolEvidence, governed: MetricResultRecord | None
) -> tuple[str, str, str, str] | None:
    """(version, graph path, policy citation, lineage), each READ, or None."""
    if item.metric_record is not None:
        record = item.metric_record
        return (
            str(record.metric_version),
            record.graph_path_identifier,
            record.policy_citation_identifier,
            str(record.lineage_identifier),
        )
    if governed is None:
        return None  # BR5.9: the governed record was not retrieved; not emitted
    if item.absence_finding is not None:
        return (
            str(governed.metric_version),
            item.absence_finding.graph_path_identifier,
            governed.policy_citation_identifier,
            str(governed.lineage_identifier),
        )
    if item.policy_citation is not None:
        return (
            str(governed.metric_version),
            governed.graph_path_identifier,
            item.policy_citation.policy_citation_identifier,
            str(governed.lineage_identifier),
        )
    return None


def render_markers(
    prose: str, evidence: Mapping[str, ToolEvidence]
) -> tuple[str, dict[str, ToolEvidence]]:
    """Renumber the harness's markers by first appearance in the prose.

    Markers are the HARNESS'S tokens, assigned in tool-call order, so without this
    two runs that differ only in the order the model called its tools would render
    different prose and different digests (review B4, `VC-2`). The renumbering is a
    bijection over every marker in the prose, so a dangling marker stays dangling
    and `V1` still fails it. The model's own words are untouched; the run record
    keeps its verbatim text.
    """
    mapping = {
        old: f"[{number}]"
        for number, old in enumerate(_markers_in_order(prose), start=1)
    }
    rendered = _MARKER.sub(lambda match: mapping[match.group(0)], prose)
    cited = {
        mapping[old]: dataclasses.replace(evidence[old], marker=mapping[old])
        for old in mapping
        if old in evidence
    }
    return rendered, cited


def render_reference_entry(claim: GovernedClaim) -> str:
    """One reference-block entry, derived from the claim alone (`BR5.7`)."""
    return (
        f"{claim.reference_marker} metric  version {claim.metric_version}\n"
        f"    graph   {claim.graph_path_identifier}\n"
        f"    policy  {claim.policy_citation_identifier}\n"
        f"    lineage {claim.lineage_identifier}"
    )


def prose_rendering_digest(prose: str, entries: tuple[str, ...]) -> str:
    """A digest over the prose AND its reference block (`SD5`, `VC-2`)."""
    material = prose + "\n\n" + "\n".join(entries)
    return "sha256:" + hashlib.sha256(material.encode("utf-8")).hexdigest()


def assemble_governed_answer(
    *,
    answer_identifier: str,
    iteration_identifier: str,
    prose: str,
    evidence: Mapping[str, ToolEvidence],
    retrieved: Mapping[str, ToolEvidence],
) -> GovernedAnswer:
    """Claims in order of first marker appearance, and the block derived from them.

    `evidence` is keyed by the markers in `prose`; `retrieved` is every citable
    result of the conversation, which is where the governed metric record for a
    non-numeric claim is looked up.
    """
    governed = governed_metric_record(retrieved)
    claims: tuple[GovernedClaim, ...] = ()
    for marker in _markers_in_order(prose):
        item = evidence.get(marker)
        if item is None:
            continue  # a dangling marker: V1 check 2 fails the run
        parts = _provenance(item, governed)
        if parts is None:
            continue  # BR5.4: never emitted with blanks; V1 check 2 fails the run
        version, graph_path, citation, lineage = parts
        claims += (
            GovernedClaim(
                governed_claim_identifier=(
                    f"{answer_identifier}:claim:{len(claims) + 1:02d}"
                ),
                governed_answer_identifier=answer_identifier,
                claim_text=_sentence_at(prose, prose.index(marker)),
                reference_marker=marker,
                metric_version=version,
                graph_path_identifier=graph_path,
                policy_citation_identifier=citation,
                lineage_identifier=lineage,
            ),
        )
    entries = tuple(render_reference_entry(claim) for claim in claims)
    return GovernedAnswer(
        governed_answer_identifier=answer_identifier,
        iteration_identifier=iteration_identifier,
        prose=prose,
        claim_set=claims,
        reference_block_entries=entries,
        prose_rendering_digest=prose_rendering_digest(prose, entries),
    )


# --- V1 -------------------------------------------------------------------------------


def _is_identifier_character(character: str) -> bool:
    return character.isalnum() or character == "_"


def _currency_code_start(prose: str, start: int) -> int | None:
    """Where a closed-list currency code glued to the number at `start` begins."""
    code_start = start - _CURRENCY_CODE_LENGTH
    if code_start < 0 or prose[code_start:start] not in CURRENCY_CODES:
        return None
    if code_start > 0 and _is_identifier_character(prose[code_start - 1]):
        return None  # part of a longer word or code, such as "XUSD4"
    return code_start


def _is_lowercase_label_join(prose: str, left: int) -> bool:
    """True when `prose[:left]` ends in ":" after a free-standing lowercase word."""
    if left < 1 or prose[left - 1] != _LABEL_JOINER:
        return False
    word_end = left - 1
    word_start = word_end
    while word_start > 0 and "a" <= prose[word_start - 1] <= "z":
        word_start -= 1
    return word_end - word_start >= _MINIMUM_LABEL_LENGTH and (
        word_start == 0 or not _is_identifier_character(prose[word_start - 1])
    )


def _figure_tokens(prose: str) -> tuple[tuple[int, int], ...]:
    """The (start, end) span of every figure token in the prose. See `_FIGURE`."""
    spans: tuple[tuple[int, int], ...] = ()
    position = 0
    while (match := _FIGURE.search(prose, position)) is not None:
        start, end = match.span()
        position = end
        date = _ISO_DATE.match(prose, start)
        if date is not None:
            end = position = date.end()
        left = start
        while left > 0 and prose[left - 1] == "$":
            left -= 1
        currency = left < start
        if currency:
            letters = left
            while letters > 0 and left - letters < 3 and prose[letters - 1].isalpha():
                letters -= 1
            if letters < left and (
                letters == 0 or not _is_identifier_character(prose[letters - 1])
            ):
                left = letters
        else:
            code_start = _currency_code_start(prose, start)
            if code_start is not None:
                currency = True
                left = code_start
        if (
            left > 0
            and prose[left - 1] in _SIGNS
            and (left == 1 or not _is_identifier_character(prose[left - 2]))
        ):
            left -= 1
        percent = end < len(prose) and prose[end] == "%"
        if percent:
            end = position = end + 1
        elif (
            currency
            and end < len(prose)
            and prose[end] in _MONEY_MAGNITUDES
            # The ONE reading of where a suffix ends, shared with `_MAGNITUDE_SUFFIX`
            # (gate revision 11, step 161). It also answers at the end of the prose.
            and _ENDS_A_MAGNITUDE_SUFFIX.match(prose, end + 1) is not None
        ):
            end = position = end + 1
        if not (percent or currency):
            before = prose[left - 1] if left > 0 else ""
            after = prose[end] if end < len(prose) else ""
            if before == "[" and after == "]" and prose[start:end].isdigit():
                continue  # a harness marker, not a figure
            if left == start and any(  # unsigned: provenance numbers are never signed
                reference.search(prose, 0, start) is not None
                for reference in _PROVENANCE_REFERENCES
            ):
                # THE BOUND IS SYNTACTIC, NOT SEMANTIC, and that is a known cost
                # (build-and-test review R-4, human-accepted 2026-10-02). Any unsigned
                # bare number after either word excuses itself, so `section 15.2` and
                # `version 15.2` escape check 1 even when 15.2 is a count. What keeps
                # the cost small: a percentage and a currency amount are figures
                # whatever precedes them, so the shapes a denial-rate claim actually
                # takes are untouched. Narrowing those immune types later would widen
                # THIS hole - re-read the controls before touching either.
                #
                # `left == start` is BELT AND BRACES, stated so nobody removes it
                # expecting a test to fail (measured, gate revision 6): the search ends
                # at `start`, the first digit, so for "version -4.2" the prose is
                # "version -" and the `\s*$` anchor already fails on the sign. The
                # bound only bites if that anchor ever moves to `left`, which is
                # exactly the mutation the signed control is written against.
                continue  # provenance the claim points at, not a quantity it asserts
            if not _is_lowercase_label_join(prose, left) and (
                _is_identifier_character(before)
                or (
                    before in _IDENTIFIER_JOINERS
                    and left > 1
                    and _is_identifier_character(prose[left - 2])
                )
            ):
                continue  # part of an identifier or a code
        spans += ((left, end),)
    return spans


def _figures_with_markers(prose: str) -> tuple[tuple[str, tuple[str, ...]], ...]:
    found: tuple[tuple[str, tuple[str, ...]], ...] = ()
    for start, end in _figure_tokens(prose):
        following = _FOLLOWING_MARKERS.match(prose, end)
        markers = (
            tuple(m.group(0) for m in _MARKER.finditer(following.group(0)))
            if following
            else ()
        )
        found += ((prose[start:end], markers),)
    return found


def _uncited_figures(
    figures: tuple[tuple[str, tuple[str, ...]], ...],
) -> tuple[str, ...]:
    """Check 1's subject: every figure the answer asserts without ever citing it.

    A figure that is BYTE-IDENTICAL to one already cited EARLIER in the same answer is
    not one of them. It introduces no unverified quantity: check 5 held the earlier,
    cited occurrence to the string its tool presented, so the repeat asserts nothing
    check 5 has not already verified, and it is still held to `presented_anywhere`
    there. This is not "a figure may go uncited"; it is "a figure already cited in this
    answer need not be re-cited" (gate revision 9).

    WHY IT EXISTS (live runs 4 and 5, 2026-10-07 and 2026-10-16). Both runs reached
    stage 4 and were refused by check 1 on a repeated `$2.1M` that the same answer had
    already cited one sentence earlier - run 5 on `That $2.1M is billed (charged)
    dollars, not the allowed dollars you asked about.` Clause A's LITERAL text does ask
    for a marker after every amount, which is why run 4's repeat was pinned as the model
    disobeying rather than as a gate defect. Two consecutive runs of the same model
    writing the same shape is what changed that reading: a human reader calls "That
    $2.1M is billed dollars" a reference to an already-cited figure, not a new quantity
    claim, and the model writes it that way because that is what it is.

    THE EXCUSAL RUNS FORWARD ONLY, and that is the whole safeguard: a figure whose FIRST
    occurrence is unmarked is still refused even when a later occurrence is cited,
    because a back-reference cannot precede the thing it refers to. Without it the rule
    would let an uncited claim be laundered by citing it afterwards.

    ONE SITE, ONE TRAVERSAL. It takes the ENTRIES rather than the prose precisely so no
    second traversal is introduced: `validate_governed_answer` already builds them once
    for check 5 and hands the same tuple here. `_figures_with_markers` returns them in
    prose order, so "already cited earlier" is read off the entries already seen. Check
    1 iterates this function and the test helper `_unmarked_figures` delegates to it, so
    the rule has exactly one implementation.
    """
    uncited: tuple[str, ...] = ()
    cited_earlier: set[str] = set()
    for token, markers in figures:
        if markers:
            cited_earlier.add(token)
        elif token not in cited_earlier:
            uncited += (token,)
    return uncited


def validate_governed_answer(
    answer: GovernedAnswer,
    evidence: Mapping[str, ToolEvidence],
    *,
    require_root_cause: bool = True,
) -> None:
    """`V1`: five checks, in order. The first failure raises; none is a warning.

    `require_root_cause` is True for the canonical question, where `BR5.5` binds
    unconditionally. It is False only on `C13`'s evaluation path, and it relaxes
    only the EXISTENCE of a root-cause claim: a causal claim that is present must
    still be co-cited with a policy citation, in the sentence that states it, and
    every other check still applies.
    """
    prose = answer.prose

    def reject(check: int, detail: str) -> NoReturn:
        raise GovernedAnswerRejected(check, detail, prose)

    figures = _figures_with_markers(prose)

    # 1. Every numeric, percentage and currency token is followed by a marker - except
    #    a repeat of one this answer has already cited, which is a back-reference and
    #    not a new claim (gate revision 9). The rule, its forward-only safeguard and the
    #    reason it is not permissive are at `_uncited_figures`, which is the one site
    #    that reads it - and it is handed the entries built above, so the prose is
    #    traversed once for both checks that need them.
    for token in _uncited_figures(figures):
        reject(1, f"the figure {token!r} has no marker")

    # 2. At least one claim; every marker resolves to exactly one claim; every claim
    #    is referenced.
    if not prose.strip():
        reject(2, "the answer is empty")
    if not answer.claim_set:
        reject(2, "the answer states no claim, so nothing in it is provenanced")
    prose_markers = _markers_in_order(prose)
    claim_markers = [claim.reference_marker for claim in answer.claim_set]
    for marker in prose_markers:
        # RECORDED, NOT CHANGED (build-and-test loop-back 3, step 70d, audit finding 8;
        # human decision 2026-10-06). The `count(marker) != 1` DUPLICATE-CLAIM half of
        # this condition cannot fire at runtime: `assemble_governed_answer` builds the
        # claim set by iterating `_markers_in_order`, which dedupes, so two claims can
        # never share a marker. Only a mutated fixture reaches it. The `not in evidence`
        # half IS live - that is the dangling-marker case. Stated here so nobody later
        # reads the duplicate half as a live protection it is not.
        if claim_markers.count(marker) != 1 or marker not in evidence:
            reject(2, f"the marker {marker} does not resolve to exactly one entry")
    for marker in claim_markers:
        if marker not in prose_markers:
            reject(2, f"the entry {marker} is referenced by no marker in the prose")

    # 3. Every entry carries all four provenance parts.
    #
    # RECORDED, NOT CHANGED (build-and-test loop-back 3, step 70d, audit finding 8;
    # human decision 2026-10-06). THIS WHOLE CHECK IS UNREACHABLE AT RUNTIME, and it
    # looks like a live `VC-6` guarantee. A claim is only emitted when `_provenance`
    # returned all four parts, and every part it returns is read from a record whose own
    # `__post_init__` refuses a blank one; when the governed record was not retrieved,
    # `_provenance` returns None and the claim is DROPPED (`governed.py` `_provenance`
    # and `assemble_governed_answer`), so the marker dangles and check 2 fires first.
    # The only thing reaching check 3 is a mutated fixture - which is what tests it.
    # What actually guarantees `VC-6` live is the pair of drops above, not this check.
    # No behaviour changes here; the point is that it is not mistaken for a guarantee.
    for claim in answer.claim_set:
        for part in (
            "metric_version",
            "graph_path_identifier",
            "policy_citation_identifier",
            "lineage_identifier",
        ):
            if not str(getattr(claim, part) or "").strip():
                reject(3, f"the entry {claim.reference_marker} has no {part}")

    # 4. The root-cause conclusion rests on a graph finding and a policy citation, IN
    #    THE SENTENCE THAT STATES IT. Read from the PROSE's sentences, never by
    #    comparing `claim_text` between claims.
    #
    # WHY IT IS NOT claim_text (build-and-test loop-back 3, step 68). Until 2026-10-06
    # this check required some OTHER claim with a byte-identical `claim_text` to carry
    # the policy citation. `claim_text` is the sentence of a marker's FIRST occurrence
    # (`_sentence_at` above), so a model that introduces its graph finding in one
    # evidence bullet and its citation in another - which is what the live run of
    # 2026-10-05 did - gives the two claims two different sentences, and the
    # co-citation it wrote in the root-cause sentence was invisible. The answer obeyed
    # `CAUSAL_CLAIM_CITATION_CLAUSE` exactly and was refused for it. The old rule could
    # only pass where every claim shared one text, which is what the hand-built test
    # fixture did and what no model does. `claim_text` itself is unchanged: it is a
    # record field with its own meaning, and moving it would move every claim identity.
    #
    # ALSO RECORDED, NOT CHANGED (step 70d, audit finding 9): the old rule's `other`
    # ranged over the whole claim set including the claim itself, and that SELF-MATCH
    # could never satisfy it - a graph-finding claim's own evidence carries no policy
    # citation, by construction of `ToolEvidence`. It looked like a second way to pass
    # and was not one. The rule below has no self-match to mistake.
    #
    # TWO RULES, and both are needed. The STRUCTURAL one (review B3) keeps a model from
    # opting out by wording: a cited graph finding must be co-cited with a policy
    # citation in some sentence that cites it, labelled or not. The LABELLED one is the
    # prompt's own instruction: when the model writes the `Root cause:` sentence, THAT
    # sentence must carry both markers, so co-citing them somewhere else is not enough.
    absence_markers = tuple(
        marker
        for marker in prose_markers
        if marker in evidence and evidence[marker].absence_finding is not None
    )
    citation_markers = frozenset(
        marker
        for marker in prose_markers
        if marker in evidence and evidence[marker].policy_citation is not None
    )
    # Markers per sentence, compared as whole tokens: "[1]" is a substring of "[10]".
    per_sentence = tuple(_markers_in_order(s) for s in _sentences(prose))
    if require_root_cause and not absence_markers:
        reject(4, "there is no root-cause claim: the answer cites no graph finding")
    for marker in absence_markers:
        if not any(
            marker in markers and not citation_markers.isdisjoint(markers)
            for markers in per_sentence
        ):
            reject(
                4,
                f"the root-cause claim {marker} cites no policy "
                "citation in its sentence",
            )
    # THE LABELLED RULE READS EVERY LABELLED SENTENCE, NOT THE FIRST (gate revision 4,
    # Request Changes 2026-10-07, steps 99-101). A first match could not serve both
    # directions: a MENTION of the label shielded the compliant claim behind it (R-14, a
    # false rejection), and a non-citing labelled sentence AFTER a compliant one was
    # never examined (R-15, a lost catch). Mentions leave the set and the whole set is
    # read, which satisfies both. The refusal names WHICH sentence failed, because a
    # multi-claim answer otherwise gets a message that fits neither.
    claims = _root_cause_claim_sentences(prose)
    if not claims and _root_cause_sentence(prose) is not None:
        # Step 101: the exclusion must not empty the set into a vacuous pass. An answer
        # whose every labelled sentence only MENTIONS the label has stated no cited
        # cause, which is exactly what `BR5.5` requires it to state.
        reject(
            4,
            f"every sentence beginning {ROOT_CAUSE_LABEL!r} only mentions the label, "
            "so the answer states no cited cause",
        )
    for labelled in claims:
        cited_there = _markers_in_order(labelled)
        if not any(marker in absence_markers for marker in cited_there):
            reject(
                4,
                f"the sentence beginning {ROOT_CAUSE_LABEL!r} cites no graph "
                f"finding: {labelled!r}",
            )
        if citation_markers.isdisjoint(cited_there):
            reject(
                4,
                f"the sentence beginning {ROOT_CAUSE_LABEL!r} cites no policy "
                f"citation: {labelled!r}",
            )

    # 5. Every marked figure IS the presented string of the result it resolves to -
    #    held to the markers that CLAIM it, which are the ones whose evidence presents a
    #    figure (build-and-test loop-back 3, step 70c).
    #
    # WHY (audit finding 3, found 2026-10-05 before any run hit it). This check used to
    # require EVERY marker following a figure to present that figure. The prompt tells
    # the model to follow its root-cause sentence with the marker of a graph finding and
    # the marker of a policy citation, and NEITHER presents a figure, so a root-cause
    # sentence that ends in a figure was refused for obeying the prompt. Run 3 escaped
    # only because its last sentence happened to end in the identifier `CARC-197`.
    #
    # The property is unchanged, and both halves of it are load-bearing: a figure that
    # cites a figure-bearing result must match that result's presented string EXACTLY,
    # and a figure that cites no figure-bearing result at all must still be a string
    # some governed tool presented. Without the second half a model could ride an
    # invented number on two non-figure markers, which is exactly what check 5 exists to
    # stop. Three negative controls hold both halves in
    # `tests/harnesses/test_governed_surface.py`.
    presented_anywhere = frozenset(
        item.presented_figure
        for item in evidence.values()
        if item.presented_figure is not None
    )
    for token, markers in figures:
        claiming = tuple(
            marker
            for marker in markers
            if marker in evidence and evidence[marker].presented_figure is not None
        )
        for marker in claiming:
            presented = evidence[marker].presented_figure
            if presented != token:
                reject(
                    5,
                    f"the figure {token!r} marked {marker} is not what that tool "
                    f"result presented ({presented!r})",
                )
        if not claiming and token not in presented_anywhere:
            reject(
                5,
                f"the figure {token!r} cites no figure-bearing result and is not a "
                "figure any governed tool presented",
            )


def is_refusal(prose: str) -> bool:
    """Prose that begins with `REFUSAL_TOKEN` and states no figure and no marker.

    After stripping leading whitespace the prose must start with the token exactly:
    case-sensitive, with no surrounding markup (refusal-evaluation `BR3.10(1)`).
    Without the token, figure-free prose is not a refusal - "Denials rose because
    providers submit late" is an unsupported answer, and `V1` rejects it.
    """
    return (
        prose.lstrip().startswith(REFUSAL_TOKEN)
        and not _figure_tokens(prose)
        and not _MARKER.search(prose)
    )


# --- the capability line --------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class GovernedCapabilityLine:
    """unit-local `HarnessCapabilityLine`, generated from the descriptor set."""

    harness_kind: str
    model_identifier: str
    temperature: str
    tool_names: tuple[str, ...]
    definitions_available: str

    def render(self) -> tuple[str, ...]:
        lines = (
            f"Model: {self.model_identifier}   Temperature: {self.temperature}",
            *textwrap.wrap(
                "Tools: " + ", ".join(self.tool_names),
                width=CAPABILITY_WIDTH,
                subsequent_indent="       ",
            ),
            *textwrap.wrap(
                f"Definitions available: {self.definitions_available}",
                width=CAPABILITY_WIDTH,
                subsequent_indent="  ",
            ),
        )
        for line in lines:
            if not line.isascii() or len(line) > CAPABILITY_WIDTH:
                raise ValueError(f"capability line is not ASCII within 80: {line!r}")
        return lines


def governed_tool_signatures(
    descriptors: tuple[GovernedToolDescriptor, ...],
) -> tuple[str, ...]:
    return tuple(
        f"{d.tool_name}({', '.join(d.enumerated_parameter_types)})" for d in descriptors
    )


def build_governed_capability_line(
    client: ModelClient,
    descriptors: tuple[GovernedToolDescriptor, ...],
    definition_count: int,
) -> GovernedCapabilityLine:
    configuration = client.configuration
    return GovernedCapabilityLine(
        harness_kind=HarnessKind.GOVERNED.value,
        model_identifier=configuration.model_identifier,
        temperature=configuration.temperature,
        tool_names=governed_tool_signatures(descriptors),
        definitions_available=(
            f"governed semantic layer, {definition_count} metric definitions"
        ),
    )


def _tool_specification(name: str) -> str:
    parameters = _TOOL_PARAMETER_TYPES[name]
    return json.dumps(
        {
            "name": name,
            "description": _TOOL_BACKING[name][2],
            "parameters": {
                parameter: {
                    "description": f"one of the {kind.__name__} values",
                    "enum": [member.value for member in kind],
                }
                for parameter, kind in parameters
            },
            "required": [parameter for parameter, _ in parameters],
        },
        sort_keys=True,
    )


def _total_token_usage(token_counts: tuple[int | None, ...]) -> int | None:
    """The run's token usage, or None when any round trip reported none."""
    if any(count is None for count in token_counts):
        return None
    return sum(count for count in token_counts if count is not None)


# --- the harness ----------------------------------------------------------------------


class GovernedToolHarness:
    """Three governed runs through typed tools, each validated before it returns."""

    def __init__(
        self,
        *,
        model_client: ModelClient,
        store: RunRecordStore,
        header: RunRecord,
        clock: Callable[[], str],
        registry: MetricDefinitionRegistry,
        executor: MetricQueryExecutor,
        traversal: SemanticGraphTraversal,
        term_bindings: GovernedTermBindings,
        run_count: int = GOVERNED_RUN_COUNT,
        report_progress: bool = False,
        progress_callback: IterationProgressCallback | None = None,
    ) -> None:
        versions: dict[MetricName, MetricVersion] = {}
        for definition in registry.definitions:
            if definition.metric in versions:
                raise GovernedHarnessMisconfigured(
                    f"{definition.metric.value} is held at more than one version; the "
                    "metric version is not a tool parameter, so the harness would "
                    "have to choose one - which it will not do silently"
                )
            versions[definition.metric] = definition.version
        self._versions = versions
        self._definition_count = len(registry.definitions)
        self._client = model_client
        self._store = store
        self._header = header
        self._clock = clock
        self._registry = registry
        self._executor = executor
        self._traversal = traversal
        self._bindings = term_bindings
        self._run_count = run_count
        self._report_progress = report_progress
        self._progress_callback = progress_callback
        self._runs_started = 0
        self._tool_specifications = tuple(
            _tool_specification(name) for name in _TOOL_PARAMETER_TYPES
        )

    # --- the surface -------------------------------------------------------------

    @property
    def tool_descriptors(self) -> tuple[GovernedToolDescriptor, ...]:
        return GOVERNED_TOOL_DESCRIPTORS

    def capability_line(self) -> GovernedCapabilityLine:
        return build_governed_capability_line(
            self._client, GOVERNED_TOOL_DESCRIPTORS, self._definition_count
        )

    # The four model-callable tools. Every parameter is an enumeration (BR4.1), and
    # each is reached only from `_invoke_coerced_tool`, with coerced arguments.

    def list_metrics(self, listing: MetricListing) -> tuple[MetricDescriptor, ...]:
        descriptors = self._registry.list_descriptors()
        if listing is MetricListing.ALL:
            return descriptors
        wanted = (
            ResultKind.RATIO if listing is MetricListing.RATIO else ResultKind.MONEY
        )
        return tuple(d for d in descriptors if d.returns is wanted)

    def query_metric(
        self, metric: MetricName, time_anchor: TimeAnchor
    ) -> MetricResultRecord:
        return self._executor.compute(
            metric, self._versions[metric], time_anchor=time_anchor
        )

    def traverse_graph(
        self, expected_relation: ExpectedRelation, cohort: GovernedCohort
    ) -> AbsenceFinding | None:
        identifier = self._bindings.cohort_identifier(cohort)
        return self._traversal.conclude_from_absence(
            AbsenceQuery(expected_relation, identifier)
        )

    def search_policy(self, topic: GovernedPolicyTopic) -> PolicyCitation:
        identifier = self._bindings.policy_identifier(topic)
        return self._traversal.resolve_policy_citation(PolicySubject(identifier, None))

    def _invoke_coerced_tool(self, call: CoercedToolCall) -> _ToolResult:
        """Dispatch a COERCED call. The only caller of the four tools."""
        arguments = dict(call.arguments)
        try:
            if call.tool_name == "list_metrics":
                descriptors = self.list_metrics(
                    _typed(arguments, "listing", MetricListing)
                )
                return _ToolResult(
                    "\n".join(_render_descriptor(d) for d in descriptors)
                )
            if call.tool_name == "query_metric":
                record = self.query_metric(
                    _typed(arguments, "metric", MetricName),
                    _typed(arguments, "time_anchor", TimeAnchor),
                )
                return _ToolResult("", metric_record=record)
            if call.tool_name == "traverse_graph":
                finding = self.traverse_graph(
                    _typed(arguments, "expected_relation", ExpectedRelation),
                    _typed(arguments, "cohort", GovernedCohort),
                )
                if finding is None:
                    return _ToolResult(
                        "no absence: every health system expected to submit an "
                        "authorization request submitted one"
                    )
                return _ToolResult(
                    f"absence finding {finding.absence_finding_identifier}: "
                    f"{finding.conclusion}; accountable party "
                    f"{finding.accountable_party}; graph path "
                    f"{finding.graph_path_identifier}",
                    absence_finding=finding,
                )
            citation = self.search_policy(
                _typed(arguments, "topic", GovernedPolicyTopic)
            )
            return _ToolResult(
                f"policy citation {citation.policy_citation_identifier}: document "
                f"{citation.medical_policy_document_identifier}, section "
                f'{citation.section_identifier}; quoted: "{citation.quoted_span}"',
                policy_citation=citation,
            )
        except GovernedTermUnavailable as unavailable:
            # Like an out-of-enum value: returned to the model, never defaulted.
            return _ToolResult(f"ERROR: {unavailable}")

    # --- the run -----------------------------------------------------------------

    def run(self) -> tuple[GovernedAnswer, ...]:
        """`W2`. Three answers to the canonical question, each validated."""
        answers: tuple[GovernedAnswer, ...] = ()
        for _ in range(self._run_count):
            outcome = self._run_governed(CANONICAL_QUESTION)
            assert isinstance(outcome, GovernedAnswer)  # canonical: never a refusal
            answers += (outcome,)
        return answers

    def answer(self, question: str) -> GovernedAnswer | GovernedRefusal:
        """`C13`'s entry point: the one allowlisted `str` parameter (`BR4.2`).

        For the canonical question this is the canonical run, held to every `V1`
        check including the root-cause requirement. For any other question - U7's
        evaluation set - an answer that states no figure and makes no claim is
        returned as an explicitly typed `GovernedRefusal`, never as an answer.
        """
        return self._run_governed(question)

    def _run_governed(self, question: str) -> GovernedAnswer | GovernedRefusal:
        canonical = question == CANONICAL_QUESTION
        self._runs_started += 1
        ordinal = self._runs_started
        identifier = f"{self._header.run_record_identifier}:governed:{ordinal:02d}"
        timestamp = self._clock()  # once per run, before its first round trip
        # After the one clock call and BEFORE the first invoke (runner `SD1` step 5).
        self._report(started(HarnessKind.GOVERNED, ordinal, self._run_count))
        transcript: tuple[str, ...] = ()
        evidence: dict[str, ToolEvidence] = {}
        token_counts: tuple[int | None, ...] = ()
        retries = 0
        final: ModelResponse | None = None
        tool_number = 0

        for round_trip in range(1, TURN_CEILING + 1):
            try:
                response, round_trip_retries = self._client.invoke(
                    self._render_prompt(question, transcript),
                    tools=self._tool_specifications,
                )
            except Exception as error:
                self._record_failure(identifier, timestamp, error, retries)
            retries += round_trip_retries
            token_counts += (response.token_usage,)
            final = response
            if not response.tool_calls or round_trip == TURN_CEILING:
                break
            for call in response.tool_calls:
                tool_number += 1
                try:
                    entry, item = self._run_tool(tool_number, len(evidence) + 1, call)
                except (ExecutionError, TraversalError):
                    # BR3.10(4): the tool failure is this run's outcome; recorded,
                    # then raised unchanged.
                    self._record_error_iteration(
                        identifier, timestamp, response, token_counts, retries
                    )
                    raise
                transcript += (entry,)
                if item is not None:
                    evidence[item.marker] = item

        assert final is not None  # TURN_CEILING >= 1
        if final.tool_calls:
            self._record_error_iteration(
                identifier, timestamp, final, token_counts, retries
            )
            raise GovernedTurnCeilingExhausted(
                f"governed run {ordinal} was still calling tools after {TURN_CEILING} "
                "round trips and gave no final answer; it failed and was recorded as "
                "an error"
            )

        outcome: GovernedAnswer | GovernedRefusal
        if not canonical and is_refusal(final.text):
            outcome = GovernedRefusal(
                governed_refusal_identifier=f"{identifier}:refusal",
                iteration_identifier=identifier,
                question=question,
                prose=final.text,
            )
        else:
            rendered, cited = render_markers(final.text, evidence)
            outcome = assemble_governed_answer(
                answer_identifier=f"{identifier}:answer",
                iteration_identifier=identifier,
                prose=rendered,
                evidence=cited,
                retrieved=evidence,
            )
            # Fatal on any failure; the canonical answer must carry its root cause.
            #
            # U7'S BLIND SPOT, RECORDED AND DELIBERATELY NOT CHANGED (gate revision,
            # Request Changes 2026-10-06). `canonical` is False for U7's authored
            # evaluation questions, so they take the RELAXED branch - the one loop-back
            # 3 tightened, and the one `_root_cause_sentence` now reads with the
            # abbreviation-aware boundary set. A labelled root-cause sentence is still
            # held to its two markers on that branch, so a live evaluation answer that
            # cites its root cause in a DIFFERENT sentence raises
            # `GovernedAnswerRejected` here, which `refusal_evaluation/scoring.py`
            # scores as `Observed.ERROR` with the gate-catch flag set: the live outcome
            # distribution can shift toward gate catches. U7's default suite cannot see
            # it - it injects a fake harness, and the real one is reached only by
            # `live_model`-marked tests, deselected by default under the affirmed
            # no-spend rule. Correct, and a blind spot nonetheless.
            #
            # WHAT THE TWO GATE REVISIONS DID TO THIS EXPOSURE, STATED PLAINLY (gate
            # revision 2, step 86). The sentence that stood here - "no behaviour change
            # is made here" - was true of this call site and MISLEADING about the
            # distribution, because the boundary set this branch reads changed under it
            # BOTH times, and in OPPOSITE directions. Neither revision touched a line in
            # this module's control flow; both moved which answers reach the `except`.
            #
            #   Gate revision 1 (step 75) NARROWED the exposure: an abbreviation inside
            #   the labelled sentence no longer truncates it, so the three measured
            #   shapes (`e.g.`, `i.e.`, `vs.`) that were scored as gate catches are now
            #   accepted. FEWER false gate catches than the figures of runs 1-3 imply.
            #
            #   Gate revision 2 (step 82, and step 83's removal of `approx.`) narrows it
            #   in the OTHER direction: a permitted abbreviation ending the sentence
            #   before the label no longer merges the two, so an answer whose labelled
            #   sentence cites nothing of its own is refused again instead of passing on
            #   its neighbour's citations. MORE gate catches in that one shape - and
            #   each of them a TRUE catch, which is the point.
            #
            #   Gate revision 3 (steps 89-93) moves it in BOTH directions at once, and
            #   the earlier summary here - "fewer false catches, no lost true ones" -
            #   was falsified by the first half of it, so it is replaced rather than
            #   extended. Step 83's removal of `approx.` had ADDED a false catch: a
            #   labelled sentence containing `approx.` truncated there and lost its
            #   markers, which step 89 undoes. Steps 90 and 91 add TRUE catches - a
            #   quoted, bracketed or lowercase label is no longer invisible, so a
            #   labelled sentence that cites nothing is caught in three more shapes.
            #   One shape is knowingly NOT caught (R-11, `_root_cause_sentence`): a
            #   labelled sentence may still borrow the FOLLOWING sentence's markers.
            #
            #   Gate revision 4 (steps 99-101) moves it in both directions too, and its
            #   false-catch half was CREATED by revision 3: widening what counts as
            #   labelled also widened what the FIRST-MATCH reader captures, so a mere
            #   MENTION of the label shielded the compliant claim behind it (R-14) -
            #   measured refused over every one of the seven delimiters. Mentions now
            #   leave the labelled set, so those are no longer caught. In the other
            #   direction the set reader adds TRUE catches: a labelled sentence that
            #   cites nothing is caught wherever it sits, not only where it comes first
            #   (R-15, which was ACCEPTED at 04005ba). One new shape is knowingly
            #   excused, bounded by step 101: a delimiter-closed labelled sentence that
            #   states a real cause and cites nothing reads as a mention, and an answer
            #   whose labelled sentences are ALL mentions is refused.
            #
            #   AND IT CLOSED R-14 ONLY FOR THE DELIMITER FAMILY (corrected by gate
            #   revision 5, step 113). The sentence above read as though revision 4
            #   closed R-14 outright. It did not: R-14 was raised over FIVE shapes, and
            #   the two CASE SPELLINGS WITH NO DELIMITER stayed refused, because the
            #   mention rule needs a delimiter the label closes and the set reader only
            #   ever tightens. So the net stated below was wrong in the one direction
            #   that matters - it counted two open shapes where three were open, and the
            #   third was a FALSE REJECTION.
            #
            #   Gate revision 5 (steps 107-113) is a REVERT of step 91's case fold, and
            #   it moves this exposure in both directions as well.
            #     FEWER false catches: the two case-only lead-ins
            #     (`root cause: summary follows. Root cause: … [3] [4].` and its
            #     `ROOT CAUSE:` sibling) were REFUSED at 3b860bb and are ACCEPTED here,
            #     which closes R-14's remainder and with it R-14 entirely. A title-case
            #     `Root Cause:` lead-in, which nobody raised, is fixed with them.
            #     MORE false passes, and this is the half step 91 had bought: a
            #     differently-cased label is invisible to this gate again, so an answer
            #     whose ONLY label is differently-cased has no labelled sentence at all
            #     and is held to check 4's STRUCTURAL rule alone. Two shapes 3b860bb
            #     refused - a lowercase labelled sentence citing nothing, after a
            #     genuine boundary and after a permitted abbreviation - are accepted
            #     here. Both ride a neighbour's co-citation. Where no neighbour
            #     co-cites, the structural rule still refuses them, identically at both
            #     revisions.
            #     NO CHANGE to R-15 in either spelling, to R-11, to R-21, to the seven
            #     delimiter mention shapes, to the seven delimited and bolded heading
            #     claims, to step 101's mentions-only refusal, or to run 3's own answer
            #     - measured shape by shape over 61 measurements covering 59 distinct
            #     shapes, plus the whole default suite.
            #
            # So the honest net across the FIVE revisions is "fewer false catches than
            # runs 1-3 imply, more true ones, and THREE shapes left open on purpose - a
            # labelled sentence borrowing the FOLLOWING sentence's markers (R-11), a
            # delimiter-closed labelled sentence that cites nothing being read as a
            # mention (R-21), and a DIFFERENTLY-CASED label being invisible, so an
            # answer whose only label is differently-cased escapes the labelled rule
            # and is held to the structural one alone (gate revision 5)". Each of the
            # three is pinned
            # by a test that fails if it closes silently. Anyone comparing the next live
            # run's gate-catch count with an earlier one is comparing two different
            # gates, and should say which.
            try:
                validate_governed_answer(outcome, cited, require_root_cause=canonical)
            except GovernedAnswerRejected:
                # BR3.10(4): the gate catch is recorded with the real provider id;
                # the rejected prose stays off the record (review F7).
                self._record_error_iteration(
                    identifier, timestamp, final, token_counts, retries
                )
                raise
        self._store.append_iteration(
            RunIteration(
                iteration_identifier=identifier,
                run_record_identifier=self._header.run_record_identifier,
                harness_kind=HarnessKind.GOVERNED,
                provider_request_identifier=final.provider_request_identifier,
                answer_value=final.text,
                outcome_kind=OutcomeKind.ANSWERED,
                model_identifier=final.model_identifier,
                temperature=final.temperature,
                invocation_timestamp=timestamp,
                token_usage=_total_token_usage(token_counts),
                retry_attempts=retries,
                error_class=None,
                authored_query_text=None,  # the model never authors SQL here
            ),
            self._header,
        )
        self._report_finished(OutcomeKind.ANSWERED, None, retries)
        self._progress(f"[governed] run {ordinal}/{self._run_count} recorded")
        return outcome

    def _record_error_iteration(
        self,
        identifier: str,
        timestamp: str,
        response: ModelResponse,
        token_counts: tuple[int | None, ...],
        retries: int,
    ) -> None:
        """Append this run's ERROR iteration before a non-model failure is raised.

        Refusal-evaluation `BR3.8` and `BR3.10(4)`: a gate rejection, the turn
        ceiling, or a tool's `ExecutionError` or `TraversalError` still leaves
        exactly one iteration, carrying the real `provider_request_identifier` of
        the response that led to the failure. `error_class` is None, because U2's
        classes are all model failures, and `answer_value` is None, so rejected
        prose never reaches the record (review F7). The success append is never
        also reached, so a response identifier cannot be recorded twice.
        """
        self._store.append_iteration(
            RunIteration(
                iteration_identifier=identifier,
                run_record_identifier=self._header.run_record_identifier,
                harness_kind=HarnessKind.GOVERNED,
                provider_request_identifier=response.provider_request_identifier,
                answer_value=None,
                outcome_kind=OutcomeKind.ERROR,
                model_identifier=response.model_identifier,
                temperature=response.temperature,
                invocation_timestamp=timestamp,
                token_usage=_total_token_usage(token_counts),
                retry_attempts=retries,
                error_class=None,
                authored_query_text=None,
            ),
            self._header,
        )
        # Before the caller raises: the runner shows the error before its block.
        self._report_finished(OutcomeKind.ERROR, None, retries)

    def _run_tool(
        self, number: int, next_marker: int, call: ToolCall
    ) -> tuple[str, ToolEvidence | None]:
        rendered = ", ".join(f"{key}={value}" for key, value in call.arguments)
        heading = f"Tool call {number}: {call.tool_name}({rendered})"
        coerced = coerce_tool_arguments(call)
        if isinstance(coerced, ToolArgumentRejection):
            return (
                f"{heading}\nTool result {number}:\nREJECTED: {coerced.message}",
                None,
            )
        result = self._invoke_coerced_tool(coerced)
        if not result.is_citable:
            return f"{heading}\nTool result {number}:\n{result.text}", None
        marker = f"[{next_marker}]"
        presented: str | None = None
        text = result.text
        if result.metric_record is not None:
            text, presented = _render_metric(marker, result.metric_record)
        item = ToolEvidence(
            marker=marker,
            tool_name=call.tool_name,
            presented_figure=presented,
            metric_record=result.metric_record,
            absence_finding=result.absence_finding,
            policy_citation=result.policy_citation,
        )
        return f"{heading}\nTool result {number}, cite as {marker}:\n{text}", item

    def _render_prompt(self, question: str, transcript: tuple[str, ...]) -> str:
        format_line = (
            ANSWER_FORMAT_INSTRUCTION
            if question == CANONICAL_QUESTION
            else EVALUATION_FORMAT_INSTRUCTION
        )
        sections = (
            _PREAMBLE,
            GOVERNED_CONSTRAINTS,
            "Question:\n" + question,
            format_line,
            *transcript,
            _CLOSING,
        )
        return "\n\n".join(sections)

    def _record_failure(
        self, identifier: str, timestamp: str, error: Exception, retries_before: int
    ) -> NoReturn:
        """Append the failed call as one ERROR iteration, then fail the run."""
        error_retries = retry_attempts_of(error)
        if error_retries is None:
            raise error
        error_class = classify(error)
        configuration = self._client.configuration
        self._store.append_iteration(
            RunIteration(
                iteration_identifier=identifier,
                run_record_identifier=self._header.run_record_identifier,
                harness_kind=HarnessKind.GOVERNED,
                provider_request_identifier=f"error:{identifier}",
                answer_value=None,
                outcome_kind=OutcomeKind.ERROR,
                model_identifier=configuration.model_identifier,
                temperature=configuration.temperature,
                invocation_timestamp=timestamp,
                token_usage=None,
                retry_attempts=retries_before + error_retries,
                error_class=error_class,
                authored_query_text=None,
            ),
            self._header,
        )
        self._report_finished(
            OutcomeKind.ERROR, error_class, retries_before + error_retries
        )
        raise GovernedRunFailed(
            fatal_message(
                error_class, configuration.model_identifier, configuration.region
            ),
            error_class,
        ) from None

    def _report(self, event: IterationProgress) -> None:
        """Hand one event to the runner's callback, when one was given."""
        if self._progress_callback is not None:
            self._progress_callback(event)

    def _report_finished(
        self,
        outcome_kind: OutcomeKind,
        error_class: ModelErrorClass | None,
        retry_attempts: int,
    ) -> None:
        """The current run's finished event, reported right after its append."""
        self._report(
            finished(
                HarnessKind.GOVERNED,
                self._runs_started,
                self._run_count,
                outcome_kind=outcome_kind,
                error_class=error_class,
                retry_attempts=retry_attempts,
            )
        )

    def _progress(self, line: str) -> None:
        if not self._report_progress:
            return
        sys.stderr.write(line[:PROGRESS_WIDTH] + "\n")
        sys.stderr.flush()
