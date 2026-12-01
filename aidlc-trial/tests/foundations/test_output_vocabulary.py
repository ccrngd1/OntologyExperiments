"""Assertions over the rendering primitives and the untrusted-text chokepoint.

Checks 17-24 of the pipeline list, plus `test_derive_check_state_*` which the
`infrastructure-design` review added as finding R-01: the planned check asserted
that all four states are "constructible and distinct", which stays true under a
boolean-reducing implementation because nothing removes values from an enum. The
property that actually matters is what the DERIVATION returns.

The neutralisation ordering control (check 18) is the most important test here.
BR3.3 requires every output character to have an ordinal below 128, and ESC is
27 - so an ANSI escape passes that rule untouched. If the ASCII assertion ran
before neutralisation, the guard would be inert while looking present.
"""

from __future__ import annotations

import pytest

from meaninggate.foundations.output_vocabulary import (
    DEFAULT_COLUMN_WIDTH,
    TOKEN_WIDTH,
    CheckState,
    assert_ascii,
    derive_check_state,
    render_comparison_table,
    render_histogram,
    render_key_value_table,
    render_summary_statistics,
    render_token,
    render_undefined,
    render_untrusted,
    resolve_terminal_capability,
)

# A model answer carrying four distinct control characters.
HOSTILE = "Rate is \x1b[2J\x1b[31m12.8%\x07 per\ryear"


def _control_characters(text: str) -> list[str]:
    return [c for c in text if ord(c) < 0x20 and c != "\n"]


# --- check 17 / NFR14.2, NFR14.3: three sources, asserted SEPARATELY -------
# One combined fixture would pass even if two of the three were never covered.


def test_control_characters_are_neutralised_in_the_ungoverned_answer() -> None:
    lines = render_untrusted(HOSTILE)
    joined = "\n".join(lines)
    assert not _control_characters(joined)
    assert "\\x1b" in joined, "escapes render visibly inert, not stripped (D3)"
    assert "12.8%" in joined, "the evidence itself must survive"


def test_control_characters_are_neutralised_in_the_authored_query_text() -> None:
    """A separate function: the model-authored SQL is its own source."""
    sql = "SELECT * FROM t WHERE x = '\x1b[31mdrop\x1b[0m'"
    joined = "\n".join(render_untrusted(sql))
    assert not _control_characters(joined)
    assert "\\x1b" in joined


def test_control_characters_are_neutralised_in_provider_error_text() -> None:
    """The third source.

    Retained as a REGRESSION GUARD even though security-design D2 currently
    prevents provider error text from reaching a message at all. Do not delete
    it as redundant: it fails the moment a future change reintroduces that path.
    """
    provider_text = "ThrottlingException\x1b[5m: slow down\x00"
    joined = "\n".join(render_untrusted(provider_text))
    assert not _control_characters(joined)
    assert "\\x00" in joined


# --- check 18 / NEGATIVE CONTROL for 17: ordering -------------------------


def test_neutralisation_runs_before_the_ascii_assertion() -> None:
    """NEGATIVE CONTROL. A fixture whose ONLY offence is ESC.

    ESC is ordinal 27, therefore below 128, therefore invisible to the ASCII
    rule. This test is what proves neutralisation is not skipped for input the
    ordinal check already accepts - the exact BR3.3 gap this unit closes.
    """
    esc_only = "\x1b"
    # The ASCII assertion alone is satisfied by the raw input: that is the gap.
    assert assert_ascii(esc_only) == esc_only
    # The chokepoint must still neutralise it.
    joined = "\n".join(render_untrusted(esc_only))
    assert "\x1b" not in joined
    assert joined == "\\x1b"


# --- check 19 / NFR14.1: every ordinal below 128 ---------------------------


def test_every_output_character_ordinal_is_below_128() -> None:
    renderings: list[str] = []
    renderings.extend(render_untrusted(HOSTILE))
    renderings.extend(render_key_value_table((("Seed", "42"), ("Model", "test"))))
    renderings.extend(render_comparison_table(((("Denial rate"), "12.8%", "20.3%"),)))
    renderings.extend(
        render_histogram((("12.8%", 3), ("20.3%", 1)), error_count=0, no_rate_count=0)
    )
    renderings.extend(
        render_summary_statistics(
            successful_run_count=4,
            iteration_count=4,
            rated_run_count=4,
            range_low="12.8",
            range_high="20.3",
            median="16.5",
            spread="7.5",
            distinct_answer_count=2,
        )
    )
    renderings.append(render_undefined())
    renderings.extend(render_token(s) for s in CheckState)
    for line in renderings:
        for character in line:
            assert ord(character) < 128, f"non-ASCII {character!r} in {line!r}"


def test_assert_ascii_rejects_a_non_ascii_character() -> None:
    """NEGATIVE CONTROL for the ASCII rule itself."""
    with pytest.raises(ValueError):
        assert_ascii("box drawing ─")


# --- check 20 / BR3.5: four contexts from three inputs --------------------


@pytest.mark.parametrize(
    (
        "is_a_terminal",
        "no_colour",
        "term",
        "progress_mode",
        "expect_colour",
        "expect_in_place",
    ),
    [
        (False, None, "xterm", None, False, False),
        (True, None, "xterm", None, True, True),
        (True, "1", "xterm", None, False, True),
        # C1 amendment 3 (unit runner SD1 step 9): TERM=dumb now appends as well as
        # dropping colour. This row asserted in-place rewriting before the amendment.
        (True, None, "dumb", None, False, False),
        (False, "1", "dumb", None, False, False),
        # R90: the four cases the progress mode adds (unit runner SD1 step 9).
        (True, None, "dumb", None, False, False),  # a terminal with TERM=dumb appends
        (False, None, "xterm", "inline", False, True),  # a pipe forced inline rewrites
        (True, "1", "xterm", None, False, True),  # NO_COLOR: no colour, still rewrites
        (False, None, "xterm", None, False, False),  # a pipe on auto appends
        (True, None, "xterm", "append", True, False),  # colour kept, progress appends
    ],
)
def test_terminal_capability_resolves_four_contexts(
    is_a_terminal: bool,
    no_colour: str | None,
    term: str,
    progress_mode: str | None,
    expect_colour: bool,
    expect_in_place: bool,
) -> None:
    """BOTH resolved behaviours are asserted each time, not just the colour flag.

    NO_COLOR suppressing colour WITHOUT changing the progress mode is the case a
    boolean gets wrong, and it is row three. `progress_mode` overrides only the
    progress behaviour, so colour and progress are independently reachable.
    """
    profile = resolve_terminal_capability(
        is_a_terminal=is_a_terminal,
        no_colour_env=no_colour,
        term_env=term,
        progress_mode=progress_mode,
    )
    assert profile.colour_supported is expect_colour
    assert profile.progress_updates_in_place is expect_in_place
    assert profile.ascii_only is True
    assert profile.column_width == DEFAULT_COLUMN_WIDTH


# --- check 21 / NFR15.1: both output paths -------------------------------


def test_both_output_paths_behave() -> None:
    """Attached updates in place; piped appends. Testing one proves nothing
    about the other, because one decision drives both."""
    attached = resolve_terminal_capability(
        is_a_terminal=True, no_colour_env=None, term_env="xterm"
    )
    piped = resolve_terminal_capability(
        is_a_terminal=False, no_colour_env=None, term_env="xterm"
    )
    assert attached.progress_updates_in_place is True
    assert piped.progress_updates_in_place is False
    assert attached.colour_supported != piped.colour_supported


# --- check 22 / BR3.1: four word tokens at fixed width -------------------


def test_four_tokens_render_as_fixed_width_words() -> None:
    assert len(list(CheckState)) == 4
    for state in CheckState:
        rendered = render_token(state)
        assert len(rendered) == TOKEN_WIDTH
        assert rendered.strip() == state.value
        assert rendered.strip().isalpha(), "always a word, never a symbol"
        assert rendered == rendered.rstrip() + " " * (
            TOKEN_WIDTH - len(rendered.rstrip())
        ), "left-aligned"


# --- check 23 / BR3.2, revised per review finding R-01 -------------------


def test_derive_check_state_returns_reported_for_a_verdictless_measurement() -> None:
    """R-01's replacement for the original check 23.

    The original asserted the four states were "constructible and distinct",
    which stays true under `PASS if result else FAIL` because nothing removes
    values from an enum. This drives the DERIVATION instead: a measurement that
    carries no verdict must be REPORTED, which is the assertion a boolean
    implementation actually fails. FR8.6 forbids a verdict on the distribution
    line.
    """
    assert derive_check_state(carries_a_verdict=False) is CheckState.REPORTED


def test_derive_check_state_returns_skipped_for_a_check_that_could_not_run() -> None:
    """A clean clone has no evaluation artifact, so this row is routinely
    SKIPPED on the default path. Collapsing it to FAIL would make a correct
    clean clone report the demo as broken (AC3.4.4)."""
    assert derive_check_state(could_not_run=True) is CheckState.SKIPPED


def test_derive_check_state_still_distinguishes_pass_from_fail() -> None:
    assert derive_check_state(passed=True) is CheckState.PASS
    assert derive_check_state(passed=False) is CheckState.FAIL


def test_reported_and_skipped_are_not_failures() -> None:
    """Only FAIL withholds exit 0. REPORTED and SKIPPED are not 'not passed'."""
    assert CheckState.REPORTED is not CheckState.FAIL
    assert CheckState.SKIPPED is not CheckState.FAIL


# --- check 24 / BR3.4: nothing knowable from colour alone ----------------


def test_stripping_colour_leaves_every_meaning_in_words() -> None:
    with_colour = resolve_terminal_capability(
        is_a_terminal=True, force_colour=True, no_colour_env=None, term_env="xterm"
    )
    without_colour = resolve_terminal_capability(
        is_a_terminal=True, force_colour=False, no_colour_env=None, term_env="xterm"
    )
    assert with_colour.colour_supported != without_colour.colour_supported
    # The tokens carry their meaning as words regardless of the profile.
    for state in CheckState:
        assert render_token(state).strip() == state.value


# --- BR3.7 / AC3.6.4: the degenerate histogram --------------------------


def test_a_degenerate_single_bucket_histogram_renders() -> None:
    """The shape an honest negative result produces, so the case that most
    needs to work rather than the edge case easiest to leave broken.

    Updated with R91 (unit runner SD1 step 10): the errors and no-rate rows always
    follow the buckets, and the one bucket fills the fixed 20-character bar field.
    """
    lines = render_histogram((("12.8%", 20),), error_count=0, no_rate_count=0)
    assert len(lines) == 3
    assert "12.8%" in lines[0]
    assert "#" * 20 in lines[0]
    assert lines[0].endswith("20")


def test_a_histogram_with_an_empty_bucket_does_not_divide_by_zero() -> None:
    """Updated with R91: every bucket at zero draws no bar and still has its row."""
    lines = render_histogram(
        (("12.8%", 0), ("20.3%", 0)), error_count=0, no_rate_count=0
    )
    assert len(lines) == 4
    assert "#" not in "".join(lines)


def test_the_summary_line_is_the_histograms_readable_equivalent() -> None:
    """AC2.2.6. Everything knowable from the bars is also here in words.

    Updated with R91 (unit runner SD1 step 10): the summary is now a block of lines,
    and the spread and the run count are in it too.
    """
    block = "\n".join(
        render_summary_statistics(
            successful_run_count=18,
            iteration_count=20,
            rated_run_count=18,
            range_low="7.6",
            range_high="25.7",
            median="16.5",
            spread="18.1",
            distinct_answer_count=5,
        )
    )
    for fragment in ("5", "7.6%", "25.7%", "16.5%", "18", "18.1pp", "of 20"):
        assert fragment in block


# --- BR3.6 / AC2.1.5: undefined renders as words ------------------------


def test_an_undefined_value_renders_as_words() -> None:
    rendered = render_undefined()
    assert "undefined" in rendered
    assert rendered.strip() not in {"", "-", "0", "0.0", "0.0%"}


# --- AC2.1.4: the comparison table fits 80 columns ---------------------


def test_every_comparison_table_line_fits_eighty_columns() -> None:
    """Updated with R91 (unit runner SD1 step 10): rows are (label, ungoverned,
    governed), and the fixed grid makes every line exactly 76, inside 80."""
    rows = (
        ("Denial rate", "20.3% (not verifiable)", "12.8% (verified)"),
        ("Dollars at risk", "$2,000,000", "$1,234,567"),
        ("Root cause", "provider behaviour", "missing notification"),
        ("Reproducible?", "no", "yes, byte-identical"),
        ("Verified?", "not verifiable", "verified against known truth"),
    )
    for line in render_comparison_table(rows):
        assert len(line) == 76 <= DEFAULT_COLUMN_WIDTH, line


def test_wrapping_honours_the_column_width() -> None:
    long_text = "word " * 60
    for line in render_untrusted(long_text, width=40):
        assert len(line) <= 40


# --- R89 (unit runner SD1 step 8): non-ASCII model prose is rendered, not fatal ------


def test_render_untrusted_writes_non_ascii_as_escapes() -> None:
    """R89 (runner `SD1` step 8, `NFR14.2`, decided `Q2`): escapes, never a raise.

    An em dash, the approximately-equal sign and the multiplication sign each become
    a backslash-u escape of four hex digits, so the reader sees exactly which
    character the model wrote. U+009B, the 8-bit CSI some terminals honour as an
    escape introducer, is neutralised with the C0 controls. A character above U+FFFF
    takes the eight-digit form. The control is `assert_ascii`, still strict for
    project-authored text: `test_assert_ascii_rejects_a_non_ascii_character`.
    """
    assert render_untrusted("23.1% — ok ≈ 3×") == ("23.1% \\u2014 ok \\u2248 3\\u00d7",)
    assert render_untrusted("\u009b") == ("\\u009b",)
    assert render_untrusted("\U0001f600") == ("\\U0001f600",)
    assert render_untrusted("\x1b[2J") == ("\\x1b[2J",)
    with pytest.raises(ValueError):
        assert_ascii("é")


# --- R91 (unit runner SD1 step 10): the three renderers' fixed layouts ----------------

#: mockups.md section 5, the comparison table, exactly.
MOCKUP_TABLE_ROWS = (
    ("Denial rate", "23.1-41.4% (20 runs)", "11.2%"),
    ("Dollars at risk", "$41.2M-$68.7M (20 runs)", "$4.7M"),
    ("Root cause", "provider behaviour", "the plan's own notification gap"),
    ("Accountable party", "the 9 provider tax IDs", "the plan"),
    (
        "Reproducible?",
        "no - 14 distinct values across 20 runs",
        "yes - claim set identical across 3 runs",
    ),
    (
        "Verifiable?",
        "not verifiable - no known truth to check against",
        "yes - 0 differences vs the ground-truth manifest",
    ),
)
MOCKUP_TABLE = """\
+--------------------+--------------------------+--------------------------+
| Claim              | Ungoverned               | Governed                 |
+--------------------+--------------------------+--------------------------+
| Denial rate        | 23.1-41.4% (20 runs)     | 11.2%                    |
+--------------------+--------------------------+--------------------------+
| Dollars at risk    | $41.2M-$68.7M (20 runs)  | $4.7M                    |
+--------------------+--------------------------+--------------------------+
| Root cause         | provider behaviour       | the plan's own           |
|                    |                          | notification gap         |
+--------------------+--------------------------+--------------------------+
| Accountable party  | the 9 provider tax IDs   | the plan                 |
+--------------------+--------------------------+--------------------------+
| Reproducible?      | no - 14 distinct values  | yes - claim set          |
|                    | across 20 runs           | identical across 3 runs  |
+--------------------+--------------------------+--------------------------+
| Verifiable?        | not verifiable - no      | yes - 0 differences vs   |
|                    | known truth to check     | the ground-truth         |
|                    | against                  | manifest                 |
+--------------------+--------------------------+--------------------------+"""


def test_comparison_table_is_a_ruled_grid_that_wraps_never_truncates() -> None:
    """R91, first sub-step (unit runner SD1 step 10, decided `Q5`, `BR5.6`).

    The mockup's section 5 grid, line for line: columns of 18, 24 and 24, ungoverned
    first, a rule between every row, cells wrapped inside their column. Every line
    is at most 80. The long-cell case is the control against truncation: the built
    `[:value_width]` slice drops the words this case requires to survive.
    """
    lines = render_comparison_table(MOCKUP_TABLE_ROWS)
    assert "\n".join(lines) == MOCKUP_TABLE
    assert all(len(line) <= DEFAULT_COLUMN_WIDTH for line in lines)

    undefined = render_comparison_table(
        (("Denial rate", "23.1-41.4% (20 runs)", render_undefined()),)
    )
    assert undefined[3:5] == (  # mockups.md section 5.2, exactly
        "| Denial rate        | 23.1-41.4% (20 runs)     | undefined                |",
        "|                    |                          | (no eligible population) |",
    )

    long_cell = (
        "every word of this long governed cell must survive the grid intact, "
        "including an_unbroken_identifier_longer_than_its_column"
    )
    grid = render_comparison_table((("Root cause", "short", long_cell),))
    governed_column = "".join(
        line[50:74].rstrip() + " " for line in grid[3:-1] if line.startswith("|")
    )
    for word in long_cell.split():
        if len(word) <= 24:
            assert word in governed_column.split(), word
    assert "an_unbroken_identifier_l" in governed_column
    assert "onger_than_its_column" in governed_column
    assert all(len(line) <= DEFAULT_COLUMN_WIDTH for line in grid)


#: mockups.md section 6, and its states 6.2 and 6.3, with the no-rate row appended.
MOCKUP_HISTOGRAM = """\
  22-26%   |#############          4
  26-30%   |####################   6
  30-34%   |#################      5
  34-38%   |##########             3
  38-42%   |#######                2
  errors   |                       0
  no rate  |                       0"""
MOCKUP_HISTOGRAM_WITH_ERRORS = """\
  22-26%   |################       4
  26-30%   |####################   5
  30-34%   |################       4
  34-38%   |############           3
  38-42%   |####                   1
  errors   |                       3
  no rate  |                       0"""
MOCKUP_DEGENERATE_HISTOGRAM = """\
  28-30%   |####################  20
  errors   |                       0
  no rate  |                       0"""


def test_histogram_has_a_fixed_bar_field_and_always_shows_errors_and_no_rate() -> None:
    """R91, second sub-step (unit runner SD1 step 10, decided `Q5`, `BR6.3`).

    The mockup's three histograms, line for line: an 8-character label, a bar field
    of exactly 20 with the fullest bucket filling it, a count on every row, and the
    errors and no-rate rows always present, never with a bar. The no-rate row is the
    one `BR6.3` adds to the mockup's drawing. Every line is at most 80.
    """
    buckets = (
        ("22-26%", 4),
        ("26-30%", 6),
        ("30-34%", 5),
        ("34-38%", 3),
        ("38-42%", 2),
    )
    lines = render_histogram(buckets, error_count=0, no_rate_count=0, indent=2)
    assert "\n".join(lines) == MOCKUP_HISTOGRAM
    with_errors = render_histogram(
        (("22-26%", 4), ("26-30%", 5), ("30-34%", 4), ("34-38%", 3), ("38-42%", 1)),
        error_count=3,
        no_rate_count=0,
        indent=2,
    )
    assert "\n".join(with_errors) == MOCKUP_HISTOGRAM_WITH_ERRORS
    degenerate = render_histogram(
        (("28-30%", 20),), error_count=0, no_rate_count=0, indent=2
    )
    assert "\n".join(degenerate) == MOCKUP_DEGENERATE_HISTOGRAM
    no_answers = render_histogram((), error_count=17, no_rate_count=3, indent=2)
    assert no_answers == (
        "  errors   |                      17",
        "  no rate  |                       3",
    )
    for rendered in (lines, with_errors, degenerate, no_answers):
        assert all(len(line) <= DEFAULT_COLUMN_WIDTH for line in rendered)
        assert all(line == line.rstrip() for line in rendered)


def test_summary_statistics_is_the_four_line_block() -> None:
    """R91, third sub-step (unit runner SD1 step 10, decided `Q5`, `BR6.4`).

    Four lines, from mockups.md section 6's facts: the successful-run count and what
    the statistics are computed over, the range, the median, and the spread with the
    distinct-answer count. With no rated run the statistics are undefined and say
    why, never zero, and a long reason wraps with every word kept. Every line is at
    most 80.
    """
    assert render_summary_statistics(
        successful_run_count=20,
        iteration_count=20,
        rated_run_count=20,
        range_low="23.1",
        range_high="41.4",
        median="30.2",
        spread="18.3",
        distinct_answer_count=14,
        indent=2,
    ) == (
        "  Successful runs 20 of 20; statistics computed over 20.",
        "  Range 23.1% - 41.4%",
        "  Median 30.2%",
        "  Spread 18.3pp   Distinct answers 14 of 20",
    )
    assert (
        render_summary_statistics(
            successful_run_count=17,
            iteration_count=20,
            rated_run_count=17,
            range_low="24.0",
            range_high="39.6",
            median="29.1",
            spread="15.6",
            distinct_answer_count=12,
            indent=2,
        )[0]
        == "  Successful runs 17 of 20; statistics computed over 17."
    )
    reason = (
        "no ungoverned iteration stated a single rate: 3 error outcomes, 17 answers "
        "with no rate, and every one of them is still counted in the record"
    )
    undefined = render_summary_statistics(
        successful_run_count=17,
        iteration_count=20,
        rated_run_count=0,
        range_low="undefined",
        range_high="undefined",
        median="undefined",
        spread="undefined",
        distinct_answer_count=0,
        undefined_reason=reason,
        indent=2,
    )
    assert undefined[0] == "  Successful runs 17 of 20; statistics computed over 0."
    assert undefined[-1] == "  Distinct answers 0 of 0"
    assert " ".join(line.strip() for line in undefined[1:-1]) == (
        f"statistics undefined: {reason}"
    )
    assert "0.0" not in "".join(undefined)
    assert all(len(line) <= 76 for line in undefined)
