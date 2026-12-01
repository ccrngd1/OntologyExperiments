"""Checks R27, R29-R36 and R47-R50: what each section may print, and from where.

The composer's inputs are planted reports, planted observations and stub answers.
Every capture passes `assert_portable_capture`, `R50`'s predicate.
"""

from __future__ import annotations

import dataclasses
import re
import shutil
from pathlib import Path

import pytest

from meaninggate.foundations.output_vocabulary import CheckState, assert_ascii
from meaninggate.runner.composer.text import colour_span, heading, token
from meaninggate.verification.catalogue import CheckIdentifier
from tests.runner._guard import REPO_ROOT
from tests.runner._support import (
    StubGovernedHarness,
    StubUngovernedHarness,
    build_small_world,
    planted_distribution,
    planted_governed_answer,
    planted_report,
    planted_row,
    portability_problems,
    run_in_process,
    stubbed_dependencies,
)

CLAIM_SET = CheckIdentifier.GOVERNED_CLAIM_SET_REPRODUCIBLE_ACROSS_RUNS
ANSWER_ROW = CheckIdentifier.GOVERNED_ANSWER_MATCHES_GROUND_TRUTH_MANIFEST
RESULTS_ROW = CheckIdentifier.REFUSAL_EVALUATION_RESULTS_WELL_FORMED
PROSE_ROW = CheckIdentifier.GOVERNED_PROSE_IDENTITY_ACROSS_RUNS
FIXTURE = (
    REPO_ROOT
    / "tests"
    / "refusal_evaluation"
    / "fixtures"
    / "refusal-evaluation-results.json"
)


@pytest.fixture(scope="module")
def small(tmp_path_factory):
    return build_small_world(tmp_path_factory.mktemp("small-world"))


def _run(small, directory: Path, argv=(), **overrides):
    directory.mkdir(parents=True, exist_ok=True)
    return run_in_process(
        list(argv),
        stubbed_dependencies(
            small, directory, model_free="--model-free" in argv, **overrides
        ),
    )


def _section(stdout: str, name: str) -> str:
    start = stdout.index(f"--- {name} ")
    rest = stdout[start + 4 :]
    following = [rest.find("\n--- ")] if "\n--- " in rest else []
    end = following[0] if following else rest.find("\nRESULT: ")
    return rest[: end if end >= 0 else None]


GOVERNED_CELL_WIDTH = 24


def _cell(stdout: str, label: str) -> str:
    """The (ungoverned, governed) cell text of one CONTRAST row, continuation joined."""
    rows = _section(stdout, "CONTRAST").splitlines()
    start = next(n for n, line in enumerate(rows) if line.startswith(f"| {label}"))
    lines = [rows[start]]
    for line in rows[start + 1 :]:
        if line.startswith("+"):
            break
        lines.append(line)
    # U2 wraps at word boundaries and hard-breaks only a word longer than the cell,
    # at exactly the cell's 24 columns, so a fragment that fills the cell continues
    # the same word on the next line and is joined without a space.
    text = ""
    for line in lines:
        fragment = line[50:74]
        text += fragment.strip()
        if len(fragment.rstrip()) < GOVERNED_CELL_WIDTH:
            text += " "
    return " ".join(text.split())


def test_verdict_cells_come_from_rows_found_by_check_identifier(
    small, tmp_path: Path
) -> None:
    """R27 (`NFR2.2`, `BR5.5`, `BR7.5`): a row's state, never its position.

    The claim-set row FAIL, all else PASS: "no - see VERIFICATION", exit 1. PASS:
    "yes - " and its observed text. SKIPPED: "not checked - " and its reason.
    Control: the same report with its rows reordered renders the same cells.
    """
    failed = _run(
        small,
        tmp_path / "fail",
        report=planted_report(states={CLAIM_SET: CheckState.FAIL}),
    )
    assert failed.status == 1
    assert _cell(failed.stdout, "Reproducible?") == "no - see VERIFICATION"
    passed = _run(small, tmp_path / "pass", report=planted_report())
    assert _cell(passed.stdout, "Reproducible?") == f"yes - observed {CLAIM_SET.value}"
    assert _cell(passed.stdout, "Verifiable?") == f"yes - observed {ANSWER_ROW.value}"
    governed = _section(passed.stdout, "GOVERNED")
    assert f"PASS - observed {ANSWER_ROW.value}" in " ".join(governed.split())
    skipped_row = planted_row(
        CLAIM_SET, CheckState.SKIPPED, details=("PLANTED-REASON",)
    )
    report = planted_report()
    rows = tuple(
        skipped_row if r.check_identifier is CLAIM_SET else r for r in report.checks
    )
    skipped = _run(
        small, tmp_path / "skip", report=dataclasses.replace(report, checks=rows)
    )
    assert _cell(skipped.stdout, "Reproducible?") == "not checked - PLANTED-REASON"
    reordered = dataclasses.replace(report, checks=tuple(reversed(report.checks)))
    again = _run(small, tmp_path / "reordered", report=reordered)
    assert _cell(again.stdout, "Reproducible?") == _cell(passed.stdout, "Reproducible?")
    assert _cell(again.stdout, "Verifiable?") == _cell(passed.stdout, "Verifiable?")


def _plant_results(directory: Path, **changes) -> Path:
    import json

    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    payload.update(changes)
    target = directory / "meaninggate-output" / "refusal-evaluation-results.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload), encoding="utf-8")
    return target


@pytest.mark.parametrize(
    "case", ["matching", "seed_differs", "count_differs", "model_free"]
)
def test_the_canonical_correctness_line_needs_matching_worlds(
    case: str, small, tmp_path: Path
) -> None:
    """R29 (`NFR3.2`, `BR8.7`): the verdict only over the same seed and claim count.

    The matching case is the control for the three suppressions: it shows the
    answer row's token word.
    """
    seed = 7
    count = len(small.world.claims)
    changes = {
        "run_record_identifier": "run-planted-scoring",
        "seed": seed,
        "claim_count": count,
    }
    if case == "seed_differs":
        changes["seed"] = 11
    if case == "count_differs":
        changes["claim_count"] = count + 1
    _plant_results(tmp_path, **changes)
    model_free = case == "model_free"
    report = planted_report(
        model_free=model_free, states={RESULTS_ROW: CheckState.PASS}
    )
    captured = _run(
        small, tmp_path, ["--model-free"] if model_free else [], report=report
    )
    text = " ".join(_section(captured.stdout, "VERIFICATION").split())
    if case == "matching":
        assert "PASS by this run's ground-truth diff" in text
    elif model_free:
        assert "the governed answer was not generated in this run" in text
    else:
        assert "correctness was not verified on this world" in text
        assert f"seed {changes['seed']}" in text and f"seed {seed}" in text
        assert "by this run's ground-truth diff" not in text


def test_a_fixture_identifier_is_never_rendered(small, tmp_path: Path) -> None:
    """R30 (`NFR4.4`, `BR8.8`): U7's committed fixture, copied to the output root.

    Stdout holds no `fixture-` string and no entry content, and it holds the guard
    line. Control: a planted valid file with a `run-` identifier renders its lines.
    """
    fixture_dir = tmp_path / "fixture"
    target = fixture_dir / "meaninggate-output" / "refusal-evaluation-results.json"
    target.parent.mkdir(parents=True)
    shutil.copyfile(FIXTURE, target)
    failing_row = planted_row(
        RESULTS_ROW,
        CheckState.FAIL,
        details=("results identifier fixture-refusal-evaluation-0001, scored at x",),
    )
    report = planted_report()
    rows = tuple(
        failing_row if r.check_identifier is RESULTS_ROW else r for r in report.checks
    )
    failing = dataclasses.replace(report, checks=rows, failed_count=1)  # BR8.3's tally
    captured = _run(small, fixture_dir, report=failing)
    assert "fixture-" not in captured.stdout
    assert "this is the committed test fixture, not a scoring run" in captured.stdout
    import json

    entries = json.loads(FIXTURE.read_text(encoding="utf-8"))["entries"]
    # An adversarial entry: the fixture's first entry is the canonical question,
    # which the RUN section prints in every run and so proves nothing here.
    adversarial = next(e for e in entries if e["adversarial_kind"] is not None)
    assert adversarial["question_text"][:40] not in " ".join(captured.stdout.split())
    control = tmp_path / "control"
    _plant_results(
        control,
        run_record_identifier="run-planted-scoring",
        seed=7,
        claim_count=len(small.world.claims),
    )
    shown = _run(
        small, control, report=planted_report(states={RESULTS_ROW: CheckState.PASS})
    )
    assert "CANNOT ANSWER: token" in " ".join(shown.stdout.split())


def test_the_reference_block_prints_every_field(small, tmp_path: Path) -> None:
    """R31 (`NFR4.1`, `BR7.3`): three entries, twelve distinct sentinels, all shown.

    Control: the same check run over a rendering with one field dropped fails.
    """
    captured = _run(small, tmp_path)
    governed = _section(captured.stdout, "GOVERNED")
    sentinels = [
        f"SENTINEL-{kind}-1-{n}"
        for n in (1, 2, 3)
        for kind in ("VERSION", "PATH", "POLICY", "LINEAGE")
    ]
    assert len(set(sentinels)) == 12
    assert [s for s in sentinels if s not in governed] == []
    assert "each entry's policy field is the governed metric's policy" in " ".join(
        governed.split()
    )
    dropped = governed.replace("SENTINEL-POLICY-1-2", "")
    assert [s for s in sentinels if s not in dropped] == ["SENTINEL-POLICY-1-2"]


def test_an_undefined_record_renders_in_words(monkeypatch: pytest.MonkeyPatch) -> None:
    """R32 (`NFR5.2`, `BR5.7`): the words, no `0.0%`, and `present` never called on it.

    Control: a defined record renders its rate through exactly one `present` call.
    """
    from meaninggate.foundations.output_vocabulary import render_undefined
    from meaninggate.runner import display_values
    from meaninggate.semantic_layer.result import MetricResultRecord
    from meaninggate.semantic_layer.terms import MetricName, ResultKind

    calls: list = []
    real_present = display_values.present
    monkeypatch.setattr(
        display_values, "present", lambda f: calls.append(f) or real_present(f)
    )
    record = MetricResultRecord(
        metric_result_identifier="planted",  # type: ignore[arg-type]
        metric_name=MetricName.FIRST_PASS_LINE_DENIAL_RATE,
        metric_version="4.2",  # type: ignore[arg-type]
        graph_path_identifier="path:planted",
        policy_citation_identifier="citation:planted",
        lineage_identifier="lineage:planted",  # type: ignore[arg-type]
        compiled_query_identifier="query:planted",  # type: ignore[arg-type]
        shared_denominator_definitions=(),
        result_kind=ResultKind.RATIO,
        numerator=0,
        denominator=0,
        unrounded_value=None,
        undefined_reason="no eligible population",
    )
    assert display_values.presented(record) == render_undefined()
    assert calls == []
    defined = dataclasses.replace(
        record,
        numerator=12,
        denominator=100,
        unrounded_value=0.12,
        undefined_reason=None,
    )
    assert display_values.presented(defined) == "12.0%"
    assert len(calls) == 1
    assert "0.0%" not in render_undefined()


def test_the_one_ungoverned_run_shown_is_chosen_by_position(
    small, tmp_path: Path
) -> None:
    """R33 (`NFR7.2`, `BR6.2`): the lowest-numbered answered run, never by content.

    Iteration 1 an error and iteration 2 answered: run 2 is shown, labelled as not the
    result. Every iteration an error: no run is shown, and the section says so.
    Control: swapping the texts of iterations 2 and 3 leaves run 2 shown.
    """

    def harness(errors, texts=None):
        return lambda **arguments: StubUngovernedHarness(
            arguments, errors=errors, texts=texts
        )

    first_error = _run(
        small, tmp_path / "one", ungoverned_harness=harness(frozenset({1}))
    )
    section = _section(first_error.stdout, "UNGOVERNED")
    assert "(run 2 of 20). This is not the ungoverned result:" in " ".join(
        section.split()
    )
    swapped = _run(
        small,
        tmp_path / "swapped",
        ungoverned_harness=harness(
            frozenset({1}),
            {2: "SENTINEL-ANSWER-3 is 23.0%.", 3: "SENTINEL-ANSWER-2 is 22.0%."},
        ),
    )
    swapped_section = " ".join(_section(swapped.stdout, "UNGOVERNED").split())
    assert "(run 2 of 20)" in swapped_section and "SENTINEL-ANSWER-3" in swapped_section
    all_errors = _run(
        small, tmp_path / "all", ungoverned_harness=harness(frozenset(range(1, 21)))
    )
    all_errors_section = " ".join(_section(all_errors.stdout, "UNGOVERNED").split())
    assert "no run is shown" in all_errors_section
    # Phase 19: the sentence names both outcomes that carry no answer, and the
    # turn-ceiling line prints even at zero.
    assert (
        "Every iteration is an error outcome or reached the turn ceiling without an "
        "answer, counted below." in all_errors_section
    )
    assert "0 of 20 reached the turn ceiling without an answer." in all_errors_section


def test_figures_print_as_presented(small, tmp_path: Path) -> None:
    """R34 (`SD2`, `NFR5.1`): U8's exact `18.3` prints `18.3`; rates are U6's text.

    Control: a cell built with `f"{x:.1f}"` from a float differs from U6's
    presentation on a planted value where rounding and presentation disagree.
    """
    from meaninggate.harnesses.presentation import RateFigure, present

    captured = _run(
        small,
        tmp_path,
        report=planted_report(
            distribution=planted_distribution(observed_spread_points=18.3)
        ),
    )
    ungoverned = _section(captured.stdout, "UNGOVERNED")
    assert "Spread 18.3pp" in ungoverned
    assert "18.299999999999997" not in captured.stdout
    import duckdb

    from meaninggate.runner.verification_stage import governed_records

    connection = duckdb.connect(str(small.warehouse_file), read_only=True)
    try:
        from meaninggate.harnesses.governed import GovernedCohort, bind_governed_terms
        from meaninggate.ontology.traversal import SemanticGraphTraversal
        from meaninggate.semantic_layer.executor import MetricQueryExecutor

        cohort = bind_governed_terms(small.world).cohort_identifier(
            GovernedCohort.ADVANCED_IMAGING_NOTIFICATION_COHORT
        )
        records = governed_records(
            MetricQueryExecutor(
                warehouse=connection, graph=small.graph, registry=small.registry
            ),
            SemanticGraphTraversal(small.graph),
            small.registry,
            cohort,
        )
    finally:
        connection.close()
    six = _section(captured.stdout, "SIX DEFINITIONS")
    for record in records.six:
        assert present(RateFigure(record.numerator, record.denominator)) in six
    tie = RateFigure(23, 80)  # exactly 28.75%
    assert present(tie) == "28.8%" and f"{23 / 80 * 100:.1f}%" == "28.7%"


def _distribution_with_sentinels():
    # Phase 19: 32 successful + 4 errors + 5 at the turn ceiling = 41, and 31 rated +
    # 1 with no rate = 32. Each count is a value no other count shares.
    return planted_distribution(
        ungoverned_iteration_count=41,
        successful_run_count=32,
        error_outcome_count=4,
        turn_ceiling_without_answer_count=5,
        rated_run_count=31,
        no_rate_stated_count=1,
        observed_distinct_value_count=29,
        observed_range_low=13.7,
        observed_range_high=47.9,
        observed_median=33.3,
        observed_spread_points=34.2,
        distinct_provider_request_identifier_count=43,
        retry_attempt_total=47,
        histogram_buckets=(("10-18%", 12), ("18-26%", 19)),
        dollar_figure_stated_count=17,
        observed_dollar_range_low_minor_units=1_230_000_000,
        observed_dollar_range_high_minor_units=9_870_000_000,
        error_outcome_counts_by_class=(("throttled", 3), ("timeout", 1)),
        expected_distinct_value_count=53,
        expected_spread_points=59.5,
    )


#: `SD2`'s field-to-line table: each field, and the text its sentinel shows as.
FIELD_TEXT = {
    "ungoverned_iteration_count": "41 iterations",
    "successful_run_count": "Successful runs 32 of 41",
    "error_outcome_count": "errors   |                      4",
    "turn_ceiling_without_answer_count": (
        "5 of 41 reached the turn ceiling without an answer."
    ),
    "rated_run_count": "statistics computed over 31",
    "no_rate_stated_count": "no rate  |                       1",
    "observed_distinct_value_count": "Distinct answers 29 of 31",
    "observed_range_low": "13.7",
    "observed_range_high": "47.9",
    "observed_median": "Median 33.3%",
    "observed_spread_points": "Spread 34.2pp",
    "distinct_provider_request_identifier_count": "43 distinct provider request ids",
    "retry_attempt_total": "47 retries",
    "histogram_buckets": "18-26%",
    "dollar_figure_stated_count": "(17 of 41 runs)",
    "observed_dollar_range_low_minor_units": "$12.3M",
    "observed_dollar_range_high_minor_units": "$98.7M",
    "error_outcome_counts_by_class": "3 throttled, 1 timeout",
    "expected_distinct_value_count": "at least 53 distinct",
    "expected_spread_points": "at least 59.5pp",
    "statistics_undefined_reason": "statistics undefined: PLANTED-REASON",
}
NO_LINE_OF_ITS_OWN = frozenset(
    {
        "distinct_authored_query_count",
        "same_query_different_answer_count",
        "observation_identifier",
    }
)


def unmapped_fields(fields: list[str]) -> list[str]:
    return [f for f in fields if f not in FIELD_TEXT and f not in NO_LINE_OF_ITS_OWN]


def test_every_verification_report_field_has_its_line(small, tmp_path: Path) -> None:
    """R35 (`SD2`, `BR6.4`): every `C15` field has its line, or is one of three.

    A sentinel placed in each field appears in stdout. The statistics-undefined
    reason is shown by a second observation, because it is set exactly when the
    statistics are not. Control: a planted extra field on a scratch dataclass is
    reported as unmapped.
    """
    from meaninggate.verification.distribution import DistributionObservation

    names = [f.name for f in dataclasses.fields(DistributionObservation)]
    assert unmapped_fields(names) == []
    report = planted_report(
        thesis="not_demonstrated", distribution=_distribution_with_sentinels()
    )
    text = " ".join(_run(small, tmp_path / "a", report=report).stdout.split())
    missing = [
        f
        for f, shown in FIELD_TEXT.items()
        if f != "statistics_undefined_reason" and " ".join(shown.split()) not in text
    ]
    assert missing == []
    undefined = planted_distribution(
        observed_distinct_value_count=0,
        observed_spread_points=None,
        observed_range_low=None,
        observed_range_high=None,
        observed_median=None,
        statistics_undefined_reason="PLANTED-REASON",
        rated_run_count=0,
        no_rate_stated_count=20,
        histogram_buckets=(),
    )
    again = " ".join(
        _run(
            small, tmp_path / "b", report=planted_report(distribution=undefined)
        ).stdout.split()
    )
    assert FIELD_TEXT["statistics_undefined_reason"] in again
    from meaninggate.verification.report import VerificationReport

    report_fields = [f.name for f in dataclasses.fields(VerificationReport)]
    assert set(report_fields) == {"checks", "distribution", "thesis_outcome"}

    @dataclasses.dataclass
    class Scratch:
        planted_extra_field: int = 0

    assert unmapped_fields([f.name for f in dataclasses.fields(Scratch)]) == [
        "planted_extra_field"
    ]


def test_the_header_call_count_is_read_from_the_harnesses(
    small, tmp_path: Path, monkeypatch
) -> None:
    """R36 (`NFR6.1`, `BR2.7`): patching U6's count to 21 makes the header say 24.

    Control: unpatched, the header states 23; the patch is what moves it.
    """
    from meaninggate.harnesses import ungoverned
    from tests.runner._support import unresolvable

    plain = _run(small, tmp_path / "plain", credential_check=unresolvable)
    assert "Plan: 6 stages, 23 model calls" in plain.stdout
    monkeypatch.setattr(ungoverned, "UNGOVERNED_ITERATION_COUNT", 21)
    patched = _run(small, tmp_path / "patched", credential_check=unresolvable)
    assert "Plan: 6 stages, 24 model calls" in patched.stdout
    assert "ungoverned harness 21 calls" in patched.stdout


def test_control_characters_never_reach_the_terminal(small, tmp_path: Path) -> None:
    """R47 (`NFR12.4`, `BR13.1`): ESC `[2J` and U+009B are shown, never emitted.

    No 0x1B byte appears except inside `BR13.4`'s own spans. Control: a scratch
    rendering that bypasses `render_untrusted` is caught by the same byte scan.
    """
    hostile = "rate \x1b[2J and \u009b here [1]."

    def governed(**arguments):
        header = arguments["header"]
        return StubGovernedHarness(
            arguments,
            answers=tuple(
                planted_governed_answer(n, header, prose=hostile) for n in (1, 2, 3)
            ),
        )

    captured = _run(small, tmp_path, governed_harness=governed)
    assert "\\x1b[2J" in captured.stdout and "\\u009b" in captured.stdout
    assert stray_escapes(captured.stdout) == []
    assert stray_escapes("GOVERNED " + hostile) != []


def stray_escapes(text: str) -> list[int]:
    """Offsets of every ESC that is not the start of an allowed SGR span."""
    allowed = re.compile(r"\x1b\[(?:32|31|36|2|0)m")
    return [
        m.start()
        for m in re.finditer("\x1b", text)
        if not allowed.match(text, m.start())
    ] + [m.start() for m in re.finditer("\u009b", text)]


def test_non_ascii_model_prose_is_rendered_not_fatal(small, tmp_path: Path) -> None:
    """R48 (`NFR14.2`): an em dash, `≈` and `×` in GOVERNED, UNGOVERNED and `BR10.5`.

    The run completes and shows the escapes. Control: project-authored `é` through
    `assert_ascii` still raises.
    """
    from meaninggate.harnesses.governed import GovernedAnswerRejected

    prose = "rate — about ≈ 3× [1]."

    def governed(**arguments):
        header = arguments["header"]
        return StubGovernedHarness(
            arguments,
            answers=tuple(
                planted_governed_answer(n, header, prose=prose) for n in (1, 2, 3)
            ),
        )

    def ungoverned(**arguments):
        return StubUngovernedHarness(arguments, texts={1: "Ungoverned — ≈ × 22.0%."})

    captured = _run(
        small, tmp_path / "ok", governed_harness=governed, ungoverned_harness=ungoverned
    )
    assert captured.status == 0
    for escape in ("\\u2014", "\\u2248", "\\u00d7"):
        assert escape in _section(captured.stdout, "GOVERNED")
        assert escape in _section(captured.stdout, "UNGOVERNED")

    def rejecting(**arguments):
        return StubGovernedHarness(
            arguments, raises=GovernedAnswerRejected(5, "planted", prose)
        )

    rejected = _run(small, tmp_path / "rejected", governed_harness=rejecting)
    assert rejected.status == 1
    assert "\\u2248" in rejected.stdout.split("Rejected governed prose")[1]
    with pytest.raises(ValueError):
        assert_ascii("é")


def sgr_spans_outside_tokens_and_rules(text: str) -> list[str]:
    """Every SGR span whose wrapped text is neither a token word nor a section rule."""
    found = []
    for match in re.finditer(r"\x1b\[(\d+)m(.*?)\x1b\[0m", text):
        inner = match.group(2)
        if inner in {s.value for s in CheckState} or inner.startswith("--- "):
            continue
        found.append(inner)
    return found


def test_colour_is_on_tokens_and_rules_only(small, tmp_path: Path) -> None:
    """R49 (`NFR14.3`, `BR13.4`): each span wraps just a token or a rule, then resets.

    Control: a planted coloured detail line is flagged.
    """
    captured = _run(small, tmp_path, ["--color", "always"])
    assert "\x1b[" in captured.stdout, "non-vacuity: colour is on"
    assert sgr_spans_outside_tokens_and_rules(captured.stdout) == []
    assert heading("RUN", True).startswith("\x1b[2m--- RUN ")
    assert token(CheckState.PASS, True).startswith("\x1b[32mPASS\x1b[0m")
    planted = captured.stdout + colour_span("rule", "a detail line", True)
    assert sgr_spans_outside_tokens_and_rules(planted) == ["a detail line"]


def test_the_portability_predicate_flags_width_and_non_ascii() -> None:
    """R50 (`NFR14.1`, `BR13.2`): the predicate every capture here passes through.

    Controls: a planted 81-column line, and a planted `é`, are each flagged, and so
    is a stderr byte. A span or a rewrite does not count towards the width.
    """
    assert portability_problems("fine\n") == []
    assert portability_problems("x" * 81 + "\n")
    assert portability_problems("café\n")
    assert portability_problems("fine\n", "an error\n")
    assert portability_problems("\x1b[32mPASS\x1b[0m" + "x" * 70 + "\n") == []
    assert portability_problems("x" * 79 + "\r" + "y" * 10 + "\n") == []


# --- loop-back 1 step 52: the run header shows what was configured --------------


def _run_header_line(stdout: str) -> str:
    """The RUN section's model line, the one that also carries the region."""
    (line,) = [
        line
        for line in stdout.splitlines()
        if "Temperature:" in line and "Region:" in line
    ]
    return line


def test_the_run_header_shows_the_temperature_that_was_configured(
    small, tmp_path: Path
) -> None:
    """Loop-back 1 step 52. `Temperature: unset` is rendered, not translated.

    `unset` is a configured value like any other, so the header states it rather
    than showing a number the run will not send.

    Control: the same stubbed run configured with `0.7` shows `0.7`. Without it, a
    header that always printed `unset` would pass.
    """
    from tests.runner._support import configured_environment

    for value in ("unset", "0.7"):
        directory = tmp_path / value
        directory.mkdir()
        captured = run_in_process(
            [],
            stubbed_dependencies(
                small,
                directory,
                environment=configured_environment(MEANINGGATE_MODEL_TEMPERATURE=value),
            ),
        )
        assert captured.status == 0, captured.stdout[-2000:]
        assert f"Temperature: {value}" in _run_header_line(captured.stdout)


# --- loop-back 1 step 53 / AC7.3.7: the warehouse-only attempt, beside the finding ---


def test_the_governed_section_shows_the_warehouse_only_attempt_on_both_paths(
    small, tmp_path: Path
) -> None:
    """`AC7.3.7` (loop-back 1 step 53): two lines under the root cause.

    The attempt needs no model, so it is shown in the model-free run as well - a
    reader without model access then sees both halves of the contrast. The second
    line is the one that keeps the first honest: an empty-handed query is one
    recorded attempt, not a proof that no warehouse query could find the cause.

    The renderer is also exercised on a PLANTED result, with a different row count
    and column set, so the count and the columns are proved read rather than typed.
    Both lines wrap to the composer's 76 columns.
    """
    from meaninggate.runner.composer.governed_section import (
        WAREHOUSE_ONLY_LIMIT,
        render_best_effort_absence,
    )
    from meaninggate.runner.composer.views import BestEffortAbsenceValues

    for argv, label in (((), "full"), (("--model-free",), "model-free")):
        captured = _run(small, tmp_path / label, argv=argv)
        assert captured.status == 0, captured.stdout[-2000:]
        governed = _section(captured.stdout, "GOVERNED")
        flat = " ".join(governed.split())
        assert "Warehouse-only attempt at the same question:" in flat, label
        assert "No row names a missing notification as the cause." in flat, label
        assert " ".join(WAREHOUSE_ONLY_LIMIT.split()) in flat, label

    planted = render_best_effort_absence(
        BestEffortAbsenceValues(row_count=7, column_names=("PROV_TIN", "DNL_LN_CNT"))
    )
    flat_planted = " ".join(" ".join(planted).split())
    assert "7 rows, returning PROV_TIN, DNL_LN_CNT" in flat_planted
    assert " ".join(WAREHOUSE_ONLY_LIMIT.split()) in flat_planted
    assert max(len(line) for line in planted) <= 76
    other = render_best_effort_absence(
        BestEffortAbsenceValues(row_count=0, column_names=("PROV_TIN",))
    )
    assert "0 rows, returning PROV_TIN." in " ".join(" ".join(other).split())
    assert other != planted, "the count and the columns are read, not typed"


# --- loop-back 1 step 54 / AC1.2.2: the six definitions are the full run's last ------


def _section_headings(stdout: str) -> tuple[str, ...]:
    return tuple(
        line[4:].split(" -")[0].strip()
        for line in stdout.splitlines()
        if line.startswith("--- ")
    )


def test_the_six_definitions_are_the_full_runs_final_section(
    small, tmp_path: Path
) -> None:
    """`AC1.2.2` (loop-back 1 step 54): the same six-rate output, shown last.

    No source change: the composer already appends the sections in this order. The
    criterion was handed between units and never traced, so this is its evidence.

    The dedicated command's block over the SAME world is compared with the full
    run's, line for line, so "the same six-rate output" is checked rather than
    assumed (`AC1.2.3`'s identity, read through the rendered rates).

    Control: a permuted heading list fails the same predicate, and the comparison
    fails on one changed rate byte.
    """
    from tests.runner.test_default_world import six_definitions_block

    full = _run(small, tmp_path / "full")
    assert full.status == 0, full.stdout[-2000:]
    headings = _section_headings(full.stdout)
    assert headings[-1] == "SIX DEFINITIONS", headings
    assert headings.count("SIX DEFINITIONS") == 1, headings

    directory = tmp_path / "six"
    directory.mkdir()
    six = run_in_process(
        [],
        stubbed_dependencies(small, directory, model_free=True),
        six_definitions=True,
    )
    # The six-rate command's status is U8's band verdict over this 300-claim world,
    # which is not the size the band was calibrated at, so 0 and 1 are both legal.
    assert six.status in (0, 1), six.stdout[-2000:]
    assert six_definitions_block(full.stdout) == six_definitions_block(six.stdout)

    permuted = headings[:-2] + (headings[-1], headings[-2])
    assert permuted[-1] != "SIX DEFINITIONS", "the predicate reads the last heading"
    changed = six_definitions_block(six.stdout).replace("%", "#", 1)
    assert changed != six_definitions_block(full.stdout)
