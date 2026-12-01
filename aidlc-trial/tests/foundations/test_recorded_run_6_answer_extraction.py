"""The shared extractor over live run 6's twenty REAL ungoverned answers (Phase 19).

WHY THIS MODULE EXISTS. Live run 6 completed, and its ungoverned distribution read
"undefined: no ungoverned iteration stated a single rate" over 0 of 20 runs while ten
answers state about 17.3% and two state 23.8%. Every earlier test of `extract_rate`
used a one-figure answer, a shape real model prose never takes: each real answer states
its headline rate AND the percentages it reasoned from, so the one-distinct-value rule
(`BR2.6`) yields none on every one. That is the sixth instance of one defect class - a
check verified against fixtures shaped to its own rule - so this module is built on the
recorded answers themselves, copied verbatim into
`tests/foundations/_recorded_run_6_ungoverned_answers.py`.

THE REPAIR KEEPS `BR2.6`: THE EXTRACTOR STILL NEVER SELECTS. A first- or bolded-figure
rule was measured and rejected: runs 01, 06, 14 and 17 open by DECLINING and mention
23.8% or 23.7% only to reject it, so such a rule would turn four refusals into rates.
Instead the ungoverned prompt asks the agent to DECLARE its answer on a labelled line,
`Rate: <figure>%` or `Rate: none` (and `Dollar exposure: $<figure>[K|M|B]` or
`Dollar exposure: none`), and the extractor reads that line.

Plan step 167's order, measured at `fdc3606` before the extractor changed:
- the NEGATIVE CONTROLS - every unlabelled answer yields no rate, and the unlabelled
  dollar figures keep their measured values - are green throughout, and are the guard
  against any heuristic creeping back in;
- the label shapes FAIL first wherever the prose already holds a figure the old rule
  could not read past. A shape that cannot fail at `fdc3606` (the old rule already
  yields none on multi-figure prose) is said so in its own docstring, and where the plan
  names such a shape a second, planted case that DOES fail first sits beside it.

Each assertion is its own test, through the real `extract_rate` and
`extract_dollar_figure`.
"""

from __future__ import annotations

import hashlib

import pytest

from meaninggate.foundations.answer_extraction import (
    extract_dollar_figure,
    extract_rate,
)
from tests.foundations._recorded_run_6_ungoverned_answers import (
    RECORDED_RUN_6_ANSWER_SHA256,
    RECORDED_RUN_6_UNGOVERNED_ANSWERS,
)

#: Run numbers as the record writes them, `01` to `20`, used as test ids.
RUN_NUMBERS = tuple(f"{n:02d}" for n in range(1, 21))
ANSWERS = dict(zip(RUN_NUMBERS, RECORDED_RUN_6_UNGOVERNED_ANSWERS, strict=True))

#: The labels, as the ungoverned prompt spells them.
RATE_LABEL_LINE = "Rate: 17.3%"
RATE_NONE_LINE = "Rate: none"
#: 17.3 is the figure ten of the twenty answers state; any figure would do.
LABELLED_RATE = 17.3
DOLLAR_LABEL_LINE = "Dollar exposure: $252K"
DOLLAR_NONE_LINE = "Dollar exposure: none"
#: $252K, the figure runs 05, 10, 12 and others state, in integer minor units.
LABELLED_DOLLARS_MINOR_UNITS = 25_200_000

#: `extract_dollar_figure` over each UNLABELLED answer, measured at `fdc3606`. Three
#: answers state exactly one distinct dollar figure (`$0` twice, `$360.6K` once), so the
#: unchanged no-label rule reads it; every other answer states several, or none.
UNLABELLED_DOLLAR_FIGURES_AT_FDC3606: dict[str, int | None] = {
    number: None for number in RUN_NUMBERS
} | {"11": 0, "14": 36_060_000, "18": 0}

#: The seven real answers that already hold a prose line BEGINNING with a bold `Rate:`
#: heading - "**Rate: about 17.3% of imaging lines were denied (795 of 4,583).** ..." in
#: run 02, "**Rate: either 23.7% or 17.3%, depending on the definition.**" in run 14.
#: None of those lines is a declaration, and a reader that treated a line which merely
#: STARTS with the label as one would lose these seven answers' real declaration.
RUNS_WITH_A_PROSE_LINE_BEGINNING_WITH_THE_RATE_LABEL = (
    "02",
    "07",
    "09",
    "13",
    "14",
    "15",
    "19",
)


#: The nine non-empty answers that stop MID-SENTENCE, cut off at the output-token
#: ceiling (`MAX_TOKENS` 2048) - run 04 at "Root cause: The", run 14 partway through
#: its root-cause sentence, run 05 inside a table row. Plan step 177 moved the declared
#: lines to the START of the answer because of these nine.
RUNS_CUT_OFF_MID_SENTENCE = ("01", "02", "04", "05", "08", "10", "12", "14", "16")


def labelled(answer: str, *lines: str) -> str:
    """The answer with its declared lines appended, after its last line.

    Since plan step 177 the prompt asks for the lines FIRST (`declared_first`); the
    grammar cases below append them because the reader requires neither position.
    """
    return answer + "\n\n" + "\n".join(lines)


def declared_first(answer: str, *lines: str) -> str:
    """The answer opened by its declared lines, as the prompt asks since step 177."""
    return "\n".join(lines) + "\n\n" + answer


def cut_at_recorded_length(text: str, answer: str) -> str:
    """`text` cut where the recorded `answer` was cut: the same output budget spent."""
    return text[: len(answer)]


def test_the_fixture_is_the_recorded_text_byte_for_byte() -> None:
    """The literals are the run record's `answer_value`s, by digest taken from it."""
    assert len(RECORDED_RUN_6_UNGOVERNED_ANSWERS) == 20
    assert [
        hashlib.sha256(answer.encode("utf-8")).hexdigest()
        for answer in RECORDED_RUN_6_UNGOVERNED_ANSWERS
    ] == list(RECORDED_RUN_6_ANSWER_SHA256)
    assert ANSWERS["03"] == "" and ANSWERS["20"] == "", "the two empty ceiling runs"


# --- negative controls: green at `fdc3606` and after ----------------------------------


@pytest.mark.parametrize("run", RUN_NUMBERS)
def test_an_unlabelled_recorded_answer_yields_no_rate(run: str) -> None:
    """NEGATIVE CONTROL. Unlabelled, no real answer yields a rate: nothing selects."""
    assert extract_rate(ANSWERS[run]) is None


@pytest.mark.parametrize("run", RUN_NUMBERS)
def test_an_unlabelled_recorded_answer_keeps_its_dollar_reading(run: str) -> None:
    """NEGATIVE CONTROL. With no label, the dollar rule is exactly the old one."""
    assert (
        extract_dollar_figure(ANSWERS[run])
        == (UNLABELLED_DOLLAR_FIGURES_AT_FDC3606[run])
    )


def test_seven_recorded_answers_hold_a_prose_line_beginning_with_the_label() -> None:
    """The shape the label reader must IGNORE is real, so the cases below test it."""
    holding = [
        run
        for run, answer in ANSWERS.items()
        if any(
            line.replace("*", "").strip().lower().startswith("rate:")
            for line in answer.splitlines()
        )
    ]
    assert tuple(holding) == RUNS_WITH_A_PROSE_LINE_BEGINNING_WITH_THE_RATE_LABEL


# --- the rate label -------------------------------------------------------------------


@pytest.mark.parametrize("run", RUN_NUMBERS)
def test_a_recorded_answer_labelled_with_a_rate_yields_that_rate(run: str) -> None:
    """FAILING FIRST for the 18 non-empty answers: their prose holds 2 to 10 figures.

    The two empty answers, runs 03 and 20, already yield 17.3 at `fdc3606`: the label
    line is then the only figure in the text. The seven answers in
    `RUNS_WITH_A_PROSE_LINE_BEGINNING_WITH_THE_RATE_LABEL` are where a line that only
    STARTS with the label would wrongly be read as a declaration.
    """
    assert extract_rate(labelled(ANSWERS[run], RATE_LABEL_LINE)) == LABELLED_RATE


def test_a_declining_answer_labelled_none_yields_no_rate() -> None:
    """Run 01 declines, mentioning 23.8% only to reject it: `Rate: none` is no rate.

    Green at `fdc3606` too, because run 01's prose states two figures; it pins that the
    label reader honours a declared decline rather than reading past it.
    """
    assert extract_rate(labelled(ANSWERS["01"], RATE_NONE_LINE)) is None


def test_a_none_label_wins_over_a_rate_stated_in_the_prose() -> None:
    """Run 05 states 17.3% in its prose; labelled `Rate: none`, it states no rate.

    Green at `fdc3606` as well, because run 05's prose states six figures and the old
    rule yields none on it for that reason. The planted case below is the one that
    fails first.
    """
    assert "17.3%" in ANSWERS["05"]
    assert extract_rate(labelled(ANSWERS["05"], RATE_NONE_LINE)) is None


def test_a_none_label_wins_over_a_single_rate_in_the_prose() -> None:
    """FAILING FIRST: the old rule reads the one prose figure past a declared none."""
    prose = "The first-pass line denial rate is 17.3%."
    assert extract_rate(prose) == 17.3, "the unlabelled control: today's rule"
    assert extract_rate(labelled(prose, RATE_NONE_LINE)) is None


def test_two_different_rate_labels_yield_no_rate() -> None:
    """No selection among labels: the agent declared two answers, so none is read."""
    text = labelled(ANSWERS["05"], RATE_LABEL_LINE, "Rate: 23.8%")
    assert extract_rate(text) is None


def test_two_equal_rate_labels_yield_that_rate() -> None:
    """FAILING FIRST. One distinct declared value: the existing rule, on labels."""
    text = labelled(ANSWERS["05"], RATE_LABEL_LINE, RATE_LABEL_LINE)
    assert extract_rate(text) == LABELLED_RATE


def test_a_none_label_beside_a_rate_label_yields_no_rate() -> None:
    """`none` always yields none, whatever else is declared."""
    text = labelled(ANSWERS["05"], RATE_LABEL_LINE, RATE_NONE_LINE)
    assert extract_rate(text) is None


# --- the dollar label -----------------------------------------------------------------


@pytest.mark.parametrize("run", RUN_NUMBERS)
def test_a_recorded_answer_labelled_with_dollars_yields_that_figure(run: str) -> None:
    """FAILING FIRST for every non-empty answer but none: their prose holds figures.

    Runs 03 and 20 are empty, so the label is their only figure at `fdc3606` as well.
    """
    assert extract_dollar_figure(labelled(ANSWERS[run], DOLLAR_LABEL_LINE)) == (
        LABELLED_DOLLARS_MINOR_UNITS
    )


def test_a_declining_answer_labelled_no_dollars_yields_no_figure() -> None:
    """Run 01 declines; `Dollar exposure: none` is no figure. Green at `fdc3606` too."""
    assert extract_dollar_figure(labelled(ANSWERS["01"], DOLLAR_NONE_LINE)) is None


def test_a_none_dollar_label_wins_over_the_figure_in_the_prose() -> None:
    """FAILING FIRST, on a REAL answer: run 14's prose states exactly one figure.

    The old rule reads `$360.6K` out of run 14's prose (the negative control above pins
    that reading unlabelled); a declared `Dollar exposure: none` must win over it. Run
    14 is used rather than run 05 because run 05 states twelve dollar figures, so the
    old rule already yields none on it and the case could not fail first.
    """
    assert extract_dollar_figure(ANSWERS["14"]) == 36_060_000
    assert extract_dollar_figure(labelled(ANSWERS["14"], DOLLAR_NONE_LINE)) is None


def test_two_different_dollar_labels_yield_no_figure() -> None:
    text = labelled(ANSWERS["05"], DOLLAR_LABEL_LINE, "Dollar exposure: $361K")
    assert extract_dollar_figure(text) is None


def test_two_equal_dollar_labels_yield_that_figure() -> None:
    """FAILING FIRST. The one-distinct-value rule, applied to the declared lines."""
    text = labelled(ANSWERS["05"], DOLLAR_LABEL_LINE, DOLLAR_LABEL_LINE)
    assert extract_dollar_figure(text) == LABELLED_DOLLARS_MINOR_UNITS


def test_a_none_dollar_label_beside_a_figure_label_yields_no_figure() -> None:
    text = labelled(ANSWERS["05"], DOLLAR_LABEL_LINE, DOLLAR_NONE_LINE)
    assert extract_dollar_figure(text) is None


# --- the two labels are read independently --------------------------------------------


def test_both_labels_together_are_each_read() -> None:
    """The prompt asks for both lines; each extractor reads only its own."""
    text = labelled(ANSWERS["10"], RATE_LABEL_LINE, DOLLAR_LABEL_LINE)
    assert extract_rate(text) == LABELLED_RATE
    assert extract_dollar_figure(text) == LABELLED_DOLLARS_MINOR_UNITS


def test_a_rate_label_alone_leaves_the_dollar_rule_unchanged() -> None:
    """No dollar label: the old rule reads run 14's one dollar figure, as before."""
    text = labelled(ANSWERS["14"], RATE_LABEL_LINE)
    assert extract_rate(text) == LABELLED_RATE
    assert extract_dollar_figure(text) == 36_060_000


# --- the declared-line grammar, decided at plan step 168 ------------------------------
#
# Each tolerance below is FORMATTING around the declared value, never content, and each
# is its own test. A line outside the grammar is not a declaration and falls back to the
# prose rule, so every miss can only cost a figure; none can invent one.


@pytest.mark.parametrize("run", RUNS_WITH_A_PROSE_LINE_BEGINNING_WITH_THE_RATE_LABEL)
def test_a_heading_that_begins_with_the_label_is_not_a_declaration(run: str) -> None:
    """The real headings are prose. Declared 23.8, not the heading's own 17.3 or 23.7.

    A reader that took a line BEGINNING with the label as a declaration, or that read
    the first figure after it, would yield none or the heading's figure here.
    """
    assert extract_rate(labelled(ANSWERS[run], "Rate: 23.8%")) == 23.8


@pytest.mark.parametrize(
    "line", ["**Rate:** 17.3%", "**Rate: 17.3%**", "Rate: **17.3%**", "`Rate: 17.3%`"]
)
def test_markdown_emphasis_around_a_declaration_is_read(line: str) -> None:
    assert extract_rate(labelled(ANSWERS["05"], line)) == LABELLED_RATE


def test_a_declaration_may_end_in_a_full_stop() -> None:
    assert extract_rate(labelled(ANSWERS["05"], "Rate: 17.3%.")) == LABELLED_RATE
    prose = "The first-pass line denial rate is 17.3%."
    assert extract_rate(labelled(prose, "Rate: none.")) is None


def test_the_label_and_none_are_read_in_any_letter_case() -> None:
    assert extract_rate(labelled(ANSWERS["05"], "RATE: 17.3%")) == LABELLED_RATE
    prose = "The first-pass line denial rate is 17.3%."
    assert extract_rate(labelled(prose, "rate: NONE")) is None


def test_a_declared_figure_follows_the_prose_rules_figure_grammar() -> None:
    """`percent` is a figure in a declaration exactly as it is in prose."""
    assert extract_rate(labelled(ANSWERS["05"], "Rate: 17.3 percent")) == LABELLED_RATE
    assert extract_rate(labelled(ANSWERS["05"], "Rate: 17.3 %")) == LABELLED_RATE


def test_a_hedged_declaration_is_not_one_and_falls_back_to_the_prose_rule() -> None:
    """`Rate: about 17.3%` declares nothing: the prose rule reads the whole text.

    Alone, its one figure is the prose rule's one figure, exactly as before Phase 19.
    Appended to run 05, whose prose states six figures, it yields none. It never yields
    a figure picked out of several.
    """
    assert extract_rate("Rate: about 17.3%") == 17.3
    assert extract_rate(labelled(ANSWERS["05"], "Rate: about 17.3%")) is None
    assert extract_rate(labelled(ANSWERS["05"], "Rate: 17.3% (795 of 4,586)")) is None


def test_a_declaration_is_read_wherever_it_sits() -> None:
    """The prompt asks for the lines FIRST (step 177); the reader requires neither."""
    text = "Rate: 17.3%\n\n" + ANSWERS["05"]
    assert extract_rate(text) == LABELLED_RATE


@pytest.mark.parametrize(
    ("line", "minor_units"),
    [
        ("Dollar exposure: $2.1M", 210_000_000),
        ("**Dollar exposure:** $252K", 25_200_000),
        ("Dollar exposure: $360,629.", 36_062_900),
        ("DOLLAR EXPOSURE: $1.5 million", 150_000_000),
    ],
)
def test_a_declared_dollar_figure_follows_the_prose_rules_grammar(
    line: str, minor_units: int
) -> None:
    assert extract_dollar_figure(labelled(ANSWERS["05"], line)) == minor_units


def test_a_declared_sub_cent_dollar_figure_is_not_rounded_into_one() -> None:
    assert (
        extract_dollar_figure(labelled(ANSWERS["05"], "Dollar exposure: $1.2345"))
        is None
    )


def test_a_dollar_none_is_read_in_any_letter_case_and_with_a_full_stop() -> None:
    assert (
        extract_dollar_figure(labelled(ANSWERS["14"], "dollar exposure: None.")) is None
    )


# --- plan step 177: the declared lines OPEN the answer --------------------------------
#
# Nine of the eighteen non-empty answers were cut off at the output-token ceiling. The
# two cases below put a cut-off answer's declaration on each side of its text and spend
# the SAME output budget, the recorded answer's length: first, the declaration survives;
# last, it is the part that is cut. Both read through the unchanged grammar, so both
# hold at the pre-amendment tree too; the amendment changes only where the prompt asks.


def test_nine_recorded_answers_end_mid_sentence() -> None:
    """The shape step 177 answers is real: nine answers stop without a sentence end."""
    cut_off = [
        run
        for run, answer in ANSWERS.items()
        if answer.strip() and answer.rstrip()[-1] not in ".!?"
    ]
    assert tuple(cut_off) == RUNS_CUT_OFF_MID_SENTENCE
    assert ANSWERS["04"].rstrip().endswith("Root cause: The")


@pytest.mark.parametrize("cut", (False, True), ids=("whole", "cut-at-recorded-length"))
@pytest.mark.parametrize("run", RUNS_CUT_OFF_MID_SENTENCE)
def test_a_cut_off_answer_declared_first_yields_the_declared_rate(
    run: str, cut: bool
) -> None:
    """Step 177 (a): lines PREPENDED are read, whole or cut where the answer was cut."""
    text = declared_first(ANSWERS[run], RATE_LABEL_LINE, DOLLAR_LABEL_LINE)
    if cut:
        text = cut_at_recorded_length(text, ANSWERS[run])
        assert text.startswith(RATE_LABEL_LINE + "\n" + DOLLAR_LABEL_LINE + "\n\n")
    assert extract_rate(text) == LABELLED_RATE


@pytest.mark.parametrize("cut", (False, True), ids=("whole", "cut-at-recorded-length"))
@pytest.mark.parametrize("run", RUNS_CUT_OFF_MID_SENTENCE)
def test_a_cut_off_answer_declared_first_yields_the_declared_dollars(
    run: str, cut: bool
) -> None:
    """Step 177 (a), the dollar line: read the same way, whole or cut."""
    text = declared_first(ANSWERS[run], RATE_LABEL_LINE, DOLLAR_LABEL_LINE)
    if cut:
        text = cut_at_recorded_length(text, ANSWERS[run])
    assert extract_dollar_figure(text) == LABELLED_DOLLARS_MINOR_UNITS


@pytest.mark.parametrize("run", RUNS_CUT_OFF_MID_SENTENCE)
def test_a_cut_off_answer_declared_last_loses_the_declared_rate(run: str) -> None:
    """Step 177 (b): the failure the amendment prevents, asserted rather than described.

    Lines APPENDED and then cut where the answer was cut are lost whole - what is left
    is exactly the recorded text - so the rate falls back to the prose rule: none.
    """
    text = cut_at_recorded_length(
        labelled(ANSWERS[run], RATE_LABEL_LINE, DOLLAR_LABEL_LINE), ANSWERS[run]
    )
    assert text == ANSWERS[run], "the cut removes the declared lines and nothing else"
    assert extract_rate(text) is None


@pytest.mark.parametrize("run", RUNS_CUT_OFF_MID_SENTENCE)
def test_a_cut_off_answer_declared_last_loses_the_declared_dollars(run: str) -> None:
    """Step 177 (b), the dollar line: never the declared figure, only the prose reading.

    That is none for eight of the nine; run 14's prose states one dollar figure, so it
    falls back to that ($360.6K), which is still not the figure the agent declared.
    """
    text = cut_at_recorded_length(
        labelled(ANSWERS[run], RATE_LABEL_LINE, DOLLAR_LABEL_LINE), ANSWERS[run]
    )
    figure = extract_dollar_figure(text)
    assert figure != LABELLED_DOLLARS_MINOR_UNITS
    assert figure == UNLABELLED_DOLLAR_FIGURES_AT_FDC3606[run]
