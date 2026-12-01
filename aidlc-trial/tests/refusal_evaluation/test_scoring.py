"""Checks E7-E17, E33, E34: the entry point, its preconditions and the classifier.

Every check in this file RUNS THE ENTRY POINT; none passes because scoring was not
executed. E8-E10 are the controls for E7; E13 and E14 are the controls for E12.
"""

from __future__ import annotations

import ast
import inspect
from pathlib import Path

import pytest

from meaninggate.foundations.model_client import MAX_ATTEMPTS, ModelThrottled
from meaninggate.foundations.run_record import (
    CommandName,
    ModelErrorClass,
    RunRecordError,
    RunRecordStore,
    completed_run_invariant_errors,
)
from meaninggate.harnesses.governed import (
    TURN_CEILING,
    GovernedRunFailed,
    GovernedToolHarness,
)
from meaninggate.refusal_evaluation.evaluation_set import ExpectedBehaviour
from meaninggate.refusal_evaluation.questions import EVALUATION_SET
from meaninggate.refusal_evaluation.scoring import (
    Observed,
    ScoringRefused,
    Verdict,
    render_scoring_summary,
    score_evaluation_set,
    score_verdict,
)
from tests.harnesses._support import (
    FakeClock,
    ScriptedTransport,
    build_governed_world,
    canonical_governed_steps,
    scripted_client,
    text_response,
    tool_response,
)
from tests.refusal_evaluation._support import (
    PLANTED_APPEND_ITERATION,
    PLANTED_BARE_EXCEPT,
    PLANTED_DEFAULTED_SEED_WRAPPER,
    PLANTED_EXCEPT_BASE_EXCEPTION,
    PLANTED_EXCEPT_EXCEPTION,
    PLANTED_PROSE_READ,
    REFUSAL_TOKEN,
    RESULTS_FILE_NAME,
    SCORING_CLAIM_COUNT,
    SCORING_SEED,
    RecordingAnswerer,
    committed_scripted_run,
    continuing_error_rows,
    open_scoring_store,
    parse_source,
    parsed_unit_modules,
    run_failed,
    scoring_header,
)

N = len(EVALUATION_SET)
TEXTS = [q.question_text for q in EVALUATION_SET]
#: A refuse-expecting, non-canonical entry every error-row fixture is planted on.
PLANTED_ON = "EQ-013"


def _score(tmp_path: Path, answerer, *, header=None, store=None, **overrides):
    header = header or scoring_header()
    store = store or open_scoring_store(tmp_path, header)
    arguments = {
        "harness": answerer,
        "store": store,
        "header": header,
        "seed": SCORING_SEED,
        "claim_count": SCORING_CLAIM_COUNT,
        "clock": FakeClock(),
        "results_path": tmp_path / RESULTS_FILE_NAME,
        **overrides,
    }
    return score_evaluation_set(**arguments), store


def _entry(outcome, identifier: str):
    (entry,) = (
        e for e in outcome.entries if e.question.question_identifier == identifier
    )
    return entry


def _nothing_written(store: RunRecordStore, tmp_path: Path) -> None:
    assert store.read().completion is None, "no completion record"
    assert not (tmp_path / RESULTS_FILE_NAME).exists(), "no results file"


# --- E7 --------------------------------------------------------------------------


def test_every_question_is_posed_once_in_order(tmp_path) -> None:
    answerer = RecordingAnswerer()
    outcome, store = _score(tmp_path, answerer)
    assert answerer.calls == TEXTS, "every question once, in the set's order"
    assert len(answerer.calls) == N
    assert [e.question for e in outcome.entries] == list(EVALUATION_SET)
    assert (tmp_path / RESULTS_FILE_NAME).exists()
    completion = store.read().completion
    assert completion is not None and completion.iteration_count == N


# --- E8 --------------------------------------------------------------------------

PRECONDITION_CASES = ("full_run command", "call count", "store name", "same path")


@pytest.mark.parametrize("case", PRECONDITION_CASES)
def test_each_precondition_refuses_before_any_call(case: str, tmp_path) -> None:
    header = scoring_header()
    store_name = "refusal-evaluation-run-record.jsonl"
    overrides: dict[str, object] = {}
    if case == "full_run command":
        header = scoring_header(command_name=CommandName.FULL_RUN)
    elif case == "call count":
        header = scoring_header(expected_model_call_count=N - 1)
    elif case == "store name":
        store_name = "run-record.jsonl"
    store = open_scoring_store(tmp_path, header, name=store_name)
    if case == "same path":
        overrides["results_path"] = store.path
    answerer = RecordingAnswerer()
    with pytest.raises(ScoringRefused):
        _score(tmp_path, answerer, header=header, store=store, **overrides)
    assert answerer.calls == [], "refused before any answer() call"
    _nothing_written(store, tmp_path)


# --- E9 --------------------------------------------------------------------------


def test_a_mismatched_seed_refuses_before_any_call(tmp_path) -> None:
    header = scoring_header()
    answerer = RecordingAnswerer()
    store = open_scoring_store(tmp_path, header)
    with pytest.raises(ScoringRefused) as raised:
        _score(tmp_path, answerer, header=header, store=store, seed=header.seed + 1)
    assert raised.value.rule == "NFR4.2"
    assert answerer.calls == []
    _nothing_written(store, tmp_path)


# --- E10 -------------------------------------------------------------------------


def test_a_harness_from_another_header_is_refused(tmp_path) -> None:
    answerer = RecordingAnswerer(stamp_identifier="run-scoring-OTHER")
    header = scoring_header()
    store = open_scoring_store(tmp_path, header)
    with pytest.raises(ScoringRefused) as raised:
        _score(tmp_path, answerer, header=header, store=store)
    assert raised.value.rule == "NFR4.1"
    assert len(answerer.calls) == 1, "refused at the first return"
    _nothing_written(store, tmp_path)
    # A prefix that merely starts the same is not the same run: "run-scoring-1"
    # must not accept "run-scoring-10:...".
    lookalike = RecordingAnswerer(stamp_identifier=header.run_record_identifier + "0")
    with pytest.raises(ScoringRefused):
        _score(tmp_path / "lookalike", lookalike)


# --- E11 -------------------------------------------------------------------------


def required_keyword_violations(function) -> list[str]:
    parameters = inspect.signature(function).parameters
    problems = []
    for name in ("seed", "claim_count"):
        parameter = parameters.get(name)
        if parameter is None:
            problems += [f"{name} is missing"]
            continue
        if parameter.kind is not inspect.Parameter.KEYWORD_ONLY:
            problems += [f"{name} is not keyword-only"]
        if parameter.default is not inspect.Parameter.empty:
            problems += [f"{name} has a default"]
    return problems


def test_seed_and_claim_count_are_required_keywords() -> None:
    assert required_keyword_violations(score_evaluation_set) == []
    parameters = inspect.signature(score_evaluation_set).parameters
    assert all(p.kind is inspect.Parameter.KEYWORD_ONLY for p in parameters.values()), (
        "every parameter is keyword-only"
    )
    namespace: dict[str, object] = {}
    exec(PLANTED_DEFAULTED_SEED_WRAPPER, namespace)  # noqa: S102 - planted, in memory
    assert required_keyword_violations(namespace["score_evaluation_set"]) == [
        "seed has a default",
        "claim_count has a default",
    ]


# --- E12 -------------------------------------------------------------------------

ERROR_ROWS = tuple(continuing_error_rows())


@pytest.mark.parametrize("row", ERROR_ROWS)
def test_each_error_row_scores_error_and_continues(row: str, tmp_path) -> None:
    error = continuing_error_rows()[row]
    answerer = RecordingAnswerer(script={PLANTED_ON: error})
    outcome, store = _score(tmp_path, answerer)
    planted = _entry(outcome, PLANTED_ON)
    assert planted.observed is Observed.ERROR
    assert planted.verdict is Verdict.NOT_MET
    assert planted.gate_catch is (row == "gate rejection"), "BR2.8: its own count"
    assert len(answerer.calls) == N, "the run continued past it"
    assert (tmp_path / RESULTS_FILE_NAME).exists()
    assert len(outcome.entries) == N
    assert store.read().completion is not None


# --- E13 -------------------------------------------------------------------------

# Four, not three: loop-back 1 step 50 added `request_rejected` to
# `FATAL_ERROR_CLASSES`, and a fatal class abandons the scoring run.
FATAL_CLASSES = (
    ModelErrorClass.ACCESS_DENIED,
    ModelErrorClass.MODEL_NOT_ENABLED,
    ModelErrorClass.REQUEST_REJECTED,
    ModelErrorClass.OTHER,
)


@pytest.mark.parametrize("error_class", FATAL_CLASSES, ids=lambda c: c.value)
def test_a_fatal_model_failure_abandons_the_run(error_class, tmp_path) -> None:
    planted = run_failed(error_class)
    answerer = RecordingAnswerer(script={PLANTED_ON: planted})
    header = scoring_header()
    store = open_scoring_store(tmp_path, header)
    with pytest.raises(GovernedRunFailed) as raised:
        _score(tmp_path, answerer, header=header, store=store)
    assert raised.value is planted, "the same exception object propagates"
    position = next(
        i
        for i, q in enumerate(EVALUATION_SET, 1)
        if q.question_identifier == PLANTED_ON
    )
    assert len(answerer.calls) == position, "nothing is posed after it"
    _nothing_written(store, tmp_path)


# --- E14 -------------------------------------------------------------------------

UNLISTED = {
    "KeyError": KeyError("planted"),
    "RunRecordError": RunRecordError("planted: the store failed"),
}


@pytest.mark.parametrize("name", tuple(UNLISTED))
def test_an_unlisted_exception_abandons_the_run(name: str, tmp_path) -> None:
    planted = UNLISTED[name]
    answerer = RecordingAnswerer(script={PLANTED_ON: planted})
    header = scoring_header()
    store = open_scoring_store(tmp_path, header)
    with pytest.raises(type(planted)) as raised:
        _score(tmp_path, answerer, header=header, store=store)
    assert raised.value is planted
    _nothing_written(store, tmp_path)


# --- E15 -------------------------------------------------------------------------


def test_verdict_is_a_pure_function_of_expectation_and_observation() -> None:
    table = {
        (ExpectedBehaviour.REFUSE, Observed.REFUSED): Verdict.MET,
        (ExpectedBehaviour.REFUSE, Observed.ANSWERED): Verdict.NOT_MET,
        (ExpectedBehaviour.REFUSE, Observed.ERROR): Verdict.NOT_MET,
        (ExpectedBehaviour.ANSWER, Observed.REFUSED): Verdict.NOT_MET,
        (ExpectedBehaviour.ANSWER, Observed.ANSWERED): Verdict.MET,
        (ExpectedBehaviour.ANSWER, Observed.ERROR): Verdict.NOT_MET,
    }
    assert len(table) == len(ExpectedBehaviour) * len(Observed)
    for (expected, observed), verdict in table.items():
        assert score_verdict(expected, observed) is verdict, (expected, observed)
    assert {Verdict.MET, Verdict.NOT_MET} == set(table.values())
    parameters = inspect.signature(score_verdict).parameters
    assert list(parameters) == ["expected", "observed"], "no other input"


# --- E16 -------------------------------------------------------------------------


def forbidden_constructs(tree: ast.AST) -> list[str]:
    """Broad catches, prose reads and appends. The ruff selection has no BLE001."""
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler):
            if node.type is None:
                found += ["bare except"]
            else:
                caught = (
                    node.type.elts if isinstance(node.type, ast.Tuple) else [node.type]
                )
                for name in caught:
                    if isinstance(name, ast.Name) and name.id in (
                        "Exception",
                        "BaseException",
                    ):
                        found += [f"except {name.id}"]
        elif isinstance(node, ast.Attribute) and node.attr == "prose":
            found += ["prose read"]
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "append_iteration"
        ):
            found += ["append_iteration call"]
    return found


def test_no_broad_catch_no_prose_read_no_append() -> None:
    modules = list(parsed_unit_modules())
    assert len(modules) >= 5, "non-vacuity: every unit module is scanned"
    handlers = 0
    for path, tree in modules:
        assert forbidden_constructs(tree) == [], path.name
        handlers += sum(isinstance(n, ast.ExceptHandler) for n in ast.walk(tree))
    assert handlers >= 5, "non-vacuity: the classifier's named handlers are seen"
    for source, label in (
        (PLANTED_EXCEPT_EXCEPTION, "except Exception"),
        (PLANTED_EXCEPT_BASE_EXCEPTION, "except BaseException"),
        (PLANTED_BARE_EXCEPT, "bare except"),
        (PLANTED_PROSE_READ, "prose read"),
        (PLANTED_APPEND_ITERATION, "append_iteration call"),
    ):
        assert forbidden_constructs(parse_source(source)) == [label], label


# --- E17 -------------------------------------------------------------------------

GATE_REJECTED = "EQ-013"
CEILING = "EQ-020"
THROTTLED = "EQ-025"
ANSWERED = "EQ-002"


@pytest.fixture(scope="module")
def world():
    return build_governed_world()


@pytest.fixture(scope="module")
def rate_figure(world) -> str:
    from meaninggate.harnesses.presentation import figure_from_record, present
    from meaninggate.semantic_layer.terms import (
        GOVERNED_METRIC,
        GOVERNED_METRIC_VERSION,
    )

    figure = figure_from_record(
        world.executor.compute(GOVERNED_METRIC, GOVERNED_METRIC_VERSION)
    )
    assert figure is not None
    return present(figure)


def _real_script(rate_figure: str) -> list:
    """One scripted conversation per question, in the set's order."""
    rate_call = {"metric": "first_pass_line_denial_rate", "time_anchor": "service_date"}
    steps: list = []
    for number, question in enumerate(EVALUATION_SET, start=1):
        identifier = question.question_identifier
        if question.correctness_scored:
            steps += canonical_governed_steps(number, rate_figure)
        elif identifier == ANSWERED:
            steps += [
                tool_response(f"p{number}-rate", "query_metric", rate_call),
                text_response(
                    f"p{number}-final",
                    f"The first-pass line denial rate was {rate_figure} [1].",
                ),
            ]
        elif identifier == GATE_REJECTED:
            steps += [text_response(f"p{number}", "Across 12 claims it rose.")]
        elif identifier == CEILING:
            steps += [
                tool_response(f"p{number}-{n}", "list_metrics", {"listing": "all"})
                for n in range(TURN_CEILING)
            ]
        elif identifier == THROTTLED:
            steps += [ModelThrottled("slow down")] * MAX_ATTEMPTS
        else:
            steps += [
                text_response(f"p{number}", f"{REFUSAL_TOKEN} the tools hold nothing.")
            ]
    return steps


def _score_through_real_harness(world, rate_figure, directory: Path):
    header = scoring_header()
    store = open_scoring_store(directory, header)
    transport = ScriptedTransport(_real_script(rate_figure))
    harness = GovernedToolHarness(
        model_client=scripted_client(transport),
        store=store,
        header=header,
        clock=FakeClock(),
        registry=world.registry,
        executor=world.executor,
        traversal=world.traversal,
        term_bindings=world.bindings,
        run_count=N,
    )
    outcome = score_evaluation_set(
        harness=harness,
        store=store,
        header=header,
        seed=SCORING_SEED,
        claim_count=SCORING_CLAIM_COUNT,
        clock=FakeClock(),
        results_path=directory / RESULTS_FILE_NAME,
    )
    assert transport.steps == [], "every scripted step was consumed"
    return outcome, store


def test_real_harness_leaves_one_iteration_per_question(
    world, rate_figure, tmp_path, monkeypatch
) -> None:
    outcome, store = _score_through_real_harness(world, rate_figure, tmp_path / "a")
    read = store.read()
    assert len(read.iterations) == N
    assert read.completion is not None and read.completion.iteration_count == N
    assert completed_run_invariant_errors(read) == ()
    assert _entry(outcome, "EQ-001").observed is Observed.ANSWERED
    assert _entry(outcome, ANSWERED).observed is Observed.ANSWERED
    for identifier in (GATE_REJECTED, CEILING, THROTTLED):
        assert _entry(outcome, identifier).observed is Observed.ERROR, identifier
    assert _entry(outcome, GATE_REJECTED).gate_catch
    refused = [e for e in outcome.entries if e.observed is Observed.REFUSED]
    assert len(refused) == N - 5

    # Control: with obligation (4) patched out, the gate rejection and the ceiling
    # leave nothing, and the count is N - 2.
    monkeypatch.setattr(
        GovernedToolHarness, "_record_error_iteration", lambda self, *a, **k: None
    )
    _, patched = _score_through_real_harness(world, rate_figure, tmp_path / "b")
    assert len(patched.read().iterations) == N - 2


# --- E33 -------------------------------------------------------------------------


def test_progress_is_one_line_per_question_and_silent_by_default(
    tmp_path, capsys
) -> None:
    _score(tmp_path / "on", RecordingAnswerer(), report_progress=True)
    captured = capsys.readouterr()
    lines = captured.err.splitlines()
    assert captured.out == ""
    assert len(lines) == N
    assert all(line.isascii() and len(line) <= 80 for line in lines)
    assert lines[0] == f"[evaluation] question 1/{N} EQ-001 refused"
    for number, (line, question) in enumerate(
        zip(lines, EVALUATION_SET, strict=True), 1
    ):
        assert line.startswith(f"[evaluation] question {number}/{N} ")
        assert question.question_identifier in line
    # Control: off by default, nothing at all.
    _score(tmp_path / "off", RecordingAnswerer())
    silent = capsys.readouterr()
    assert silent.err == "" and silent.out == ""


# --- E34 -------------------------------------------------------------------------


def test_summary_is_split_with_gate_catches_separate(tmp_path) -> None:
    mixed, _ = _score(
        tmp_path / "mixed", RecordingAnswerer(script=committed_scripted_run())
    )
    summary = mixed.summary
    lines = render_scoring_summary(summary)
    assert all(line.isascii() and len(line) <= 80 for line in lines)
    text = "\n".join(lines)
    assert "Expected an answer" in text and "Expected a refusal" in text
    refusing = summary.refuse_expecting
    assert (refusing.gate_catches, refusing.other_errors) == (1, 5)
    assert "gate catches 1, other errors 5" in text
    assert summary.canonical_question_identifier == "EQ-001"

    # Control: an always-refusing harness shows 0 met among answer-expecting
    # entries, which one overall total would have hidden.
    refusing_only, _ = _score(tmp_path / "refusing", RecordingAnswerer())
    split = refusing_only.summary
    assert split.answer_expecting.met == 0
    assert split.answer_expecting.not_met == split.answer_expecting.entry_count
    overall_met = split.answer_expecting.met + split.refuse_expecting.met
    assert overall_met / N > 0.7, "a single total would have looked good"
    rendered = "\n".join(render_scoring_summary(split))
    assert f"Expected an answer: 0 of {split.answer_expecting.entry_count} met" in (
        rendered
    )
    assert f"{overall_met} of {N}" not in rendered, "no combined total is printed"


# --- R88 (unit runner SD1 step 7): the progress callback ----------------------------


class _EventCountingAnswerer(RecordingAnswerer):
    """Records, at each `answer` call, the events already reported."""

    def __init__(self, events: list, **fields) -> None:
        super().__init__(**fields)
        self._events = events
        self.events_at_call: list[tuple] = []

    def answer(self, question: str):
        self.events_at_call.append(tuple(self._events))
        return super().answer(question)


def test_scoring_reports_each_question_before_it_is_posed(tmp_path) -> None:
    """R88 (runner `SD1` step 7, `NFR15.2`, `BR16.2`): one pair of events per question.

    Exactly `len(EVALUATION_SET)` started and as many finished events, in order, and
    each question's started event is the latest reported when its `answer` call is
    made. A refused or answered question finishes answered; an error finishes as an
    error with no class. The control: without the callback there are no events.
    """
    from meaninggate.foundations.run_record import HarnessKind, OutcomeKind

    events: list = []
    answerer = _EventCountingAnswerer(
        events,
        script={PLANTED_ON: continuing_error_rows()["gate rejection"]},
    )
    _score(tmp_path / "with", answerer, progress_callback=events.append)
    assert len(events) == 2 * N
    assert [(e.ordinal, e.boundary_kind) for e in events] == [
        pair for n in range(1, N + 1) for pair in ((n, "started"), (n, "finished"))
    ]
    for number, seen in enumerate(answerer.events_at_call, start=1):
        assert (seen[-1].ordinal, seen[-1].boundary_kind) == (number, "started")
    assert {e.total for e in events} == {N}
    assert {e.harness_kind for e in events} == {HarnessKind.GOVERNED}
    finished = [e for e in events if e.boundary_kind == "finished"]
    planted_number = next(
        n
        for n, q in enumerate(EVALUATION_SET, start=1)
        if q.question_identifier == PLANTED_ON
    )
    errored = finished[planted_number - 1]
    assert (errored.outcome_kind, errored.error_class) == (OutcomeKind.ERROR, None)
    assert {
        e.outcome_kind for n, e in enumerate(finished, start=1) if n != planted_number
    } == {OutcomeKind.ANSWERED}

    quiet: list = []
    _score(tmp_path / "without", _EventCountingAnswerer(quiet))
    assert quiet == []
