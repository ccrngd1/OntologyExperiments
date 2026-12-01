"""Checks 18-28: the measurement - one loop, one iteration (`SD6`). N2: 22, 25, 26.

The iteration is the unit `C6` counts, so these checks are about what one RECORD
LINE means: one agent loop, its final provider identifier, its summed usage, its
visible retries, and one clock reading taken before its first round trip.
"""

from __future__ import annotations

import ast
import dataclasses
from pathlib import Path

import pytest

from meaninggate.foundations.model_client import (
    MissingProviderRequestIdentifier,
    ModelAccessDenied,
    ModelThrottled,
    ModelTimeout,
    classify,
)
from meaninggate.foundations.run_record import (
    DuplicateProviderRequestIdentifier,
    HarnessKind,
    ModelErrorClass,
    OutcomeKind,
    RunCompletion,
    completed_run_invariant_errors,
)
from meaninggate.harnesses.ungoverned import (
    UngovernedQueryHarness,
    UngovernedRunAbandoned,
)
from tests.harnesses._support import (
    CONFIGURATION,
    PLANTED_CLOCK_READ,
    FakeClock,
    ScriptedTransport,
    build_governed_world,
    canonical_governed_steps,
    confined_connection,
    dotted,
    empty_warehouse_file,
    header,
    open_store,
    parse,
    parse_source,
    scripted_client,
    text_response,
    tool_response,
    unit_module_paths,
)

QUERY = "SELECT COUNT(*) FROM CLM_LN_FACT"


@pytest.fixture
def connection(tmp_path: Path):
    handle = confined_connection(empty_warehouse_file(tmp_path))
    yield handle
    handle.close()


def _harness(connection, transport, store, *, iterations=1, clock=None):
    return UngovernedQueryHarness(
        connection=connection,
        model_client=scripted_client(transport),
        store=store,
        header=header(),
        clock=clock or FakeClock(),
        iteration_count=iterations,
    )


def three_round_trips(prefix: str, tokens=(10, 20, 30)) -> list:
    return [
        tool_response(f"{prefix}-a", "describe_schema", {}, tokens=tokens[0]),
        tool_response(f"{prefix}-b", "run_query", {"sql": QUERY}, tokens=tokens[1]),
        text_response(f"{prefix}-c", "The rate is 12.8%.", tokens=tokens[2]),
    ]


# --- checks 18 and 19 ----------------------------------------------------------------


def test_a_multi_round_trip_loop_records_one_iteration(connection, tmp_path) -> None:
    transport = ScriptedTransport(three_round_trips("p"))
    store = open_store(tmp_path)
    _harness(connection, transport, store).run()
    assert transport.calls == 3
    (iteration,) = store.read().iterations
    assert iteration.provider_request_identifier == "p-c", "the FINAL round trip's"
    assert iteration.token_usage == 60, "summed across the loop"
    assert iteration.authored_query_text == QUERY


def test_recording_per_round_trip_fails_the_completion_check(tmp_path) -> None:
    """The control for 18: U2's per-call recording, used per round trip."""
    transport = ScriptedTransport(
        [step for n in range(23) for step in three_round_trips(f"p{n}")]
    )
    client = scripted_client(transport)
    run_header = header()
    store = open_store(tmp_path, run_header)
    for n in range(23):
        kind = HarnessKind.UNGOVERNED if n < 20 else HarnessKind.GOVERNED
        for turn in range(3):
            client.invoke_and_record(
                "prompt",
                store=store,
                header=run_header,
                iteration_identifier=f"it-{n}-{turn}",
                harness_kind=kind,
                timestamp="2026-09-27T00:00:00Z",
            )
    store.close_run(
        RunCompletion(run_header.run_record_identifier, "2026-09-27T01:00:00Z", 69)
    )
    errors = completed_run_invariant_errors(store.read())
    assert errors == (
        "full_run recorded 69 iterations but its header expected 23 (AC4.1.3)",
    )


# --- check 20 ----------------------------------------------------------------------


def test_a_successful_loop_records_zero_retries(connection, tmp_path) -> None:
    store = open_store(tmp_path)
    _harness(connection, ScriptedTransport(three_round_trips("p")), store).run()
    assert store.read().iterations[0].retry_attempts == 0, "turns are not retries"

    # Control: one throttled round trip inside the loop is counted, once.
    steps = three_round_trips("q")
    steps.insert(1, ModelThrottled("slow down"))
    store_two = open_store(tmp_path / "two")
    _harness(connection, ScriptedTransport(steps), store_two).run()
    (iteration,) = store_two.read().iterations
    assert iteration.retry_attempts == 1
    assert iteration.outcome_kind is OutcomeKind.ANSWERED


# --- check 21 ----------------------------------------------------------------------


@pytest.fixture(scope="module")
def governed_world():
    return build_governed_world()


def _governed_figure(governed_world) -> str:
    from meaninggate.harnesses.presentation import figure_from_record, present
    from meaninggate.semantic_layer.terms import (
        GOVERNED_METRIC,
        GOVERNED_METRIC_VERSION,
    )

    record = governed_world.executor.compute(GOVERNED_METRIC, GOVERNED_METRIC_VERSION)
    figure = figure_from_record(record)
    assert figure is not None
    return present(figure)


def governed_steps(run: int, figure: str) -> list:
    """A canonical governed conversation that passes V1 (rate, finding, citation)."""
    return canonical_governed_steps(run, figure)


def test_a_full_scripted_run_passes_the_completed_run_invariants(
    connection, tmp_path, governed_world
) -> None:
    from meaninggate.harnesses.governed import GovernedToolHarness

    figure = _governed_figure(governed_world)
    steps = [s for n in range(20) for s in three_round_trips(f"u{n}")]
    steps += [s for run in range(3) for s in governed_steps(run, figure)]
    transport = ScriptedTransport(steps)
    client = scripted_client(transport)
    run_header = header(expected_model_call_count=23)
    store = open_store(tmp_path, run_header)
    clock = FakeClock()
    UngovernedQueryHarness(
        connection=connection,
        model_client=client,
        store=store,
        header=run_header,
        clock=clock,
    ).run()
    answers = GovernedToolHarness(
        model_client=client,
        store=store,
        header=run_header,
        clock=clock,
        registry=governed_world.registry,
        executor=governed_world.executor,
        traversal=governed_world.traversal,
        term_bindings=governed_world.bindings,
    ).run()
    assert len(answers) == 3
    store.close_run(
        RunCompletion(run_header.run_record_identifier, "2026-09-27T02:00:00Z", 23)
    )
    read = store.read()
    assert completed_run_invariant_errors(read) == ()
    ungoverned = [
        i for i in read.iterations if i.harness_kind is HarnessKind.UNGOVERNED
    ]
    assert len(ungoverned) == 20
    assert len({i.provider_request_identifier for i in ungoverned}) == 20

    # Control: a transport that repeats one identifier is refused by U2's store.
    repeat = ScriptedTransport(
        [text_response("same", "12.8%"), text_response("same", "9%")]
    )
    store_two = open_store(tmp_path / "repeat")
    with pytest.raises(DuplicateProviderRequestIdentifier):
        _harness(connection, repeat, store_two, iterations=2).run()


# --- check 22 (N2) -------------------------------------------------------------------


def test_error_iteration_carries_the_real_retry_count(connection, tmp_path) -> None:
    timeout = ModelTimeout("slow")
    steps = [
        ModelThrottled("a"),
        ModelThrottled("b"),
        timeout,
        text_response("p-2", "9%"),
    ]
    store = open_store(tmp_path)
    _harness(connection, ScriptedTransport(steps), store, iterations=2).run()
    failed, answered = store.read().iterations
    assert failed.outcome_kind is OutcomeKind.ERROR
    assert failed.error_class is ModelErrorClass.TIMEOUT
    assert failed.retry_attempts == 2, "read from the attribute U2 attaches"
    assert failed.provider_request_identifier == f"error:{failed.iteration_identifier}"
    assert answered.outcome_kind is OutcomeKind.ANSWERED
    # The attribute rides on the ORIGINAL exception, whose type is unchanged...
    assert timeout.retry_attempts == 2  # type: ignore[attr-defined]
    assert classify(timeout) is ModelErrorClass.TIMEOUT

    # ...because a wrapper type would classify as OTHER - fatal. Measured here:
    class RetriedModelCall(Exception):
        def __init__(self, original: Exception) -> None:
            super().__init__(str(original))
            self.original = original

    assert classify(RetriedModelCall(timeout)) is ModelErrorClass.OTHER

    # The second raise path: a missing provider identifier after one throttle.
    steps_two = [ModelThrottled("a"), {"text": "no identifier"}]
    store_two = open_store(tmp_path / "missing")
    with pytest.raises(UngovernedRunAbandoned):
        _harness(connection, ScriptedTransport(steps_two), store_two).run()
    (missing,) = store_two.read().iterations
    assert missing.retry_attempts == 1
    assert missing.error_class is ModelErrorClass.OTHER


# --- checks 23 and 24 ----------------------------------------------------------------


def _twenty_with_failure_at_five(failure: list) -> list:
    steps: list = []
    for n in range(1, 21):
        steps += failure if n == 5 else [text_response(f"p-{n}", f"{n}.0%")]
    return steps


def test_a_retryable_failure_continues_the_run(connection, tmp_path) -> None:
    steps = _twenty_with_failure_at_five([ModelThrottled("x")] * 3)
    store = open_store(tmp_path)
    outcome = _harness(connection, ScriptedTransport(steps), store, iterations=20).run()
    iterations = store.read().iterations
    assert len(iterations) == 20
    errors = [i for i in iterations if i.outcome_kind is OutcomeKind.ERROR]
    assert [i.iteration_identifier for i in errors] == ["run-harnesses-1:ungoverned:05"]
    assert errors[0].retry_attempts == 2
    assert len(outcome.iterations) == 20 and len(outcome.answers) == 19


def test_a_fatal_failure_abandons_the_run(connection, tmp_path) -> None:
    steps = _twenty_with_failure_at_five([ModelAccessDenied("denied")])
    store = open_store(tmp_path)
    with pytest.raises(UngovernedRunAbandoned) as raised:
        _harness(connection, ScriptedTransport(steps), store, iterations=20).run()
    iterations = store.read().iterations
    assert len(iterations) == 5, "abandoned at the fatal iteration, which is recorded"
    assert iterations[-1].error_class is ModelErrorClass.ACCESS_DENIED
    assert CONFIGURATION.model_identifier in str(raised.value)
    assert CONFIGURATION.region in str(raised.value)
    assert "denied" not in str(raised.value).split("model call failed")[0]


# --- checks 25 and 26 (N2) ------------------------------------------------------------


def timestamps_are_per_iteration(
    timestamps: list[str], issued: list[str], clock_calls: int
) -> bool:
    """Each iteration's own time: distinct, ordered, the clock's, one call each."""
    return (
        len(set(timestamps)) == len(timestamps)
        and timestamps == sorted(timestamps)
        and timestamps == issued
        and clock_calls == len(timestamps)
    )


def test_each_iteration_takes_one_clock_reading(connection, tmp_path) -> None:
    clock = FakeClock()
    steps = [s for n in range(3) for s in three_round_trips(f"p{n}")]
    store = open_store(tmp_path)
    _harness(
        connection, ScriptedTransport(steps), store, iterations=3, clock=clock
    ).run()
    timestamps = [i.invocation_timestamp for i in store.read().iterations]
    assert len(set(timestamps)) == 3
    assert clock.calls == 3, "once per ITERATION, not per round trip"
    assert timestamps_are_per_iteration(timestamps, clock.issued, clock.calls)
    # Controls: a header-derived constant, and a per-round-trip clock.
    constant = [header().started_at] * 3
    assert not timestamps_are_per_iteration(constant, constant, 3)
    assert not timestamps_are_per_iteration(timestamps, clock.issued, 9)


def test_a_failed_iteration_keeps_its_pre_loop_timestamp(connection, tmp_path) -> None:
    clock = FakeClock()
    steps = [
        tool_response("p-a", "run_query", {"sql": QUERY}),
        ModelThrottled("1"),
        ModelThrottled("2"),
        ModelThrottled("3"),
        text_response("p-b", "9%"),
    ]
    store = open_store(tmp_path)
    _harness(
        connection, ScriptedTransport(steps), store, iterations=2, clock=clock
    ).run()
    failed, answered = store.read().iterations
    assert failed.outcome_kind is OutcomeKind.ERROR
    assert failed.invocation_timestamp == clock.issued[0]
    assert failed.authored_query_text == QUERY
    assert answered.invocation_timestamp == clock.issued[1]
    assert clock.calls == 2
    # Control: an error branch that called the clock again would exceed the count.
    assert not timestamps_are_per_iteration(
        [failed.invocation_timestamp, answered.invocation_timestamp], clock.issued, 3
    )


# --- check 27 ----------------------------------------------------------------------

FORBIDDEN_CALLS = frozenset(
    {
        "time.time",
        "time.time_ns",
        "time.monotonic",
        "time.perf_counter",
        "datetime.now",
        "datetime.utcnow",
        "datetime.today",
        "date.today",
        "datetime.datetime.now",
        "datetime.datetime.utcnow",
        "datetime.date.today",
        "uuid.uuid1",
        "uuid.uuid4",
        "os.getenv",
        "os.urandom",
    }
)
FORBIDDEN_NAMES = frozenset({"hash", "uuid4", "uuid1", "getenv"})
FORBIDDEN_MODULES = frozenset({"random", "secrets", "uuid"})
FORBIDDEN_ATTRIBUTES = frozenset({"os.environ"})


def nondeterminism_sites(tree: ast.AST) -> tuple[list[str], int]:
    sites, calls = [], 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            calls += 1
            name = dotted(node.func)
            if name in FORBIDDEN_CALLS or name in FORBIDDEN_NAMES:
                sites += [f"{name}() at line {node.lineno}"]
        elif isinstance(node, ast.Import):
            sites += [
                f"import {a.name}" for a in node.names if a.name in FORBIDDEN_MODULES
            ]
        elif isinstance(node, ast.ImportFrom) and node.module in FORBIDDEN_MODULES:
            sites += [f"from {node.module} import"]
        elif isinstance(node, ast.Attribute) and dotted(node) in FORBIDDEN_ATTRIBUTES:
            sites += [f"{dotted(node)} at line {node.lineno}"]
    return sites, calls


def test_no_clock_uuid_hash_random_or_environment_read() -> None:
    total_calls = 0
    for path in unit_module_paths():
        sites, calls = nondeterminism_sites(parse(path))
        total_calls += calls
        assert sites == [], path.name
    assert total_calls > 100, "non-vacuity"
    planted, _ = nondeterminism_sites(parse_source(PLANTED_CLOCK_READ))
    assert planted == ["time.time() at line 5"]


# --- check 28 ----------------------------------------------------------------------


def test_provider_identifier_is_read_from_the_response(connection, tmp_path) -> None:
    identifiers = ["prov-7f3a", "prov-91c2", "prov-0d44"]
    steps = [text_response(identifier, "12.8%") for identifier in identifiers]
    store = open_store(tmp_path)
    _harness(connection, ScriptedTransport(steps), store, iterations=3).run()
    recorded = [i.provider_request_identifier for i in store.read().iterations]
    assert recorded == identifiers
    # Control: a response with no identifier is refused by U2, never substituted.
    client = scripted_client(ScriptedTransport([{"text": "12.8%"}]))
    with pytest.raises(MissingProviderRequestIdentifier):
        client.invoke("question")
    assert dataclasses.is_dataclass(store.read().iterations[0])


# --- R86 (unit runner SD1 step 5): the progress callback ----------------------------


class EventRecordingTransport(ScriptedTransport):
    """Records, at every invoke, how many progress events had been reported."""

    def __init__(self, steps: list, events: list) -> None:
        super().__init__(steps)
        self._events = events
        self.events_at_call: list[tuple] = []

    def invoke(self, prompt: str, *, tools: tuple[str, ...]) -> dict:
        self.events_at_call += [tuple(self._events)]
        return super().invoke(prompt, tools=tools)


def test_ungoverned_progress_events_precede_their_calls(connection, tmp_path) -> None:
    """R86 (runner `SD1` step 5, `NFR15.3`, `BR16.2`): events precede their calls.

    Each started event is reported before its iteration's first `invoke`, and each
    finished event after the iteration is appended. Iteration 2 is throttled once
    and finishes with `retry_attempts` 1. Iteration 3 fails fatally, and its finished
    event is reported before `UngovernedRunAbandoned` propagates. The control: the
    same run with no callback reports no event at all.
    """
    events: list = []
    steps = [
        text_response("p-1", "The rate is 12.8%."),
        ModelThrottled("slow"),
        text_response("p-2", "No single figure."),
        ModelAccessDenied("denied"),
    ]
    transport = EventRecordingTransport(steps, events)
    store = open_store(tmp_path)
    harness = UngovernedQueryHarness(
        connection=connection,
        model_client=scripted_client(transport),
        store=store,
        header=header(),
        clock=FakeClock(),
        iteration_count=3,
        progress_callback=events.append,
    )
    with pytest.raises(UngovernedRunAbandoned):
        harness.run()
    from meaninggate.harnesses.progress import IterationProgress

    assert all(isinstance(event, IterationProgress) for event in events)
    kinds = [(e.ordinal, e.boundary_kind) for e in events]
    assert kinds == [
        (1, "started"),
        (1, "finished"),
        (2, "started"),
        (2, "finished"),
        (3, "started"),
        (3, "finished"),
    ]
    # At each iteration's FIRST invoke, its started event is the latest reported.
    first_calls = [transport.events_at_call[0], transport.events_at_call[1]]
    first_calls.append(transport.events_at_call[3])
    for ordinal, seen in zip((1, 2, 3), first_calls, strict=True):
        assert (seen[-1].ordinal, seen[-1].boundary_kind) == (ordinal, "started")
    one, two, three = (e for e in events if e.boundary_kind == "finished")
    assert (one.outcome_kind, one.presented_rate, one.retry_attempts) == (
        OutcomeKind.ANSWERED,
        "12.8%",
        0,
    )
    assert (two.presented_rate, two.retry_attempts) == (None, 1)
    assert three.outcome_kind is OutcomeKind.ERROR
    assert three.error_class is ModelErrorClass.ACCESS_DENIED
    assert {e.total for e in events} == {3}
    assert {e.harness_kind for e in events} == {HarnessKind.UNGOVERNED}
    assert len(store.read().iterations) == 3, "each finished event follows its append"

    silent: list = []
    quiet = EventRecordingTransport([text_response("q-1", "12.8%")], silent)
    UngovernedQueryHarness(
        connection=connection,
        model_client=scripted_client(quiet),
        store=open_store(tmp_path / "quiet"),
        header=header(),
        clock=FakeClock(),
        iteration_count=1,
    ).run()
    assert silent == []


# --- Phase 19: a loop that reaches the turn ceiling with no prose --------------------


def _ceiling_steps(prefix: str, final_text: str) -> list:
    """`TURN_CEILING` round trips, all calling a tool; the last says `final_text`."""
    from meaninggate.harnesses.ungoverned import TURN_CEILING

    steps = [
        tool_response(f"{prefix}-{n}", "run_query", {"sql": QUERY}, tokens=n)
        for n in range(1, TURN_CEILING)
    ]
    steps.append(
        tool_response(
            f"{prefix}-{TURN_CEILING}",
            "run_query",
            {"sql": QUERY},
            tokens=TURN_CEILING,
            text=final_text,
        )
    )
    return steps


def test_a_ceiling_loop_with_no_prose_is_its_own_outcome(connection, tmp_path) -> None:
    """Live run 6's runs 03 and 20: eight turns, still calling tools, no prose.

    Recorded as `TURN_CEILING_WITHOUT_ANSWER`, with the REAL final provider request
    identifier, the loop's summed tokens and its authored query, no error class, and
    no `UngovernedAnswer`. The run goes on: the next iteration answers normally.
    Whitespace alone is no prose. NEGATIVE CONTROL: none of these loops reaches
    "Successful runs" in the record's own count.
    """
    from meaninggate.harnesses.progress import FINISHED

    events: list = []
    transport = ScriptedTransport(
        _ceiling_steps("c", "")
        + _ceiling_steps("w", "  \n ")
        + [text_response("ok", "The rate is 12.8%.")]
    )
    store = open_store(tmp_path)
    outcome = UngovernedQueryHarness(
        connection=connection,
        model_client=scripted_client(transport),
        store=store,
        header=header(),
        clock=FakeClock(),
        iteration_count=3,
        progress_callback=events.append,
    ).run()
    empty, blank, answered = store.read().iterations
    for iteration, prefix, text in ((empty, "c", ""), (blank, "w", "  \n ")):
        assert iteration.outcome_kind is OutcomeKind.TURN_CEILING_WITHOUT_ANSWER
        assert iteration.provider_request_identifier == f"{prefix}-8", "not minted"
        assert iteration.token_usage == sum(range(1, 9))
        assert iteration.error_class is None
        assert iteration.answer_value == text, "the final text, verbatim"
        assert iteration.authored_query_text == QUERY
    assert answered.outcome_kind is OutcomeKind.ANSWERED
    assert [answer.iteration_identifier for answer in outcome.answers] == [
        answered.iteration_identifier
    ]
    finished_kinds = [e.outcome_kind for e in events if e.boundary_kind == FINISHED]
    assert finished_kinds == [
        OutcomeKind.TURN_CEILING_WITHOUT_ANSWER,
        OutcomeKind.TURN_CEILING_WITHOUT_ANSWER,
        OutcomeKind.ANSWERED,
    ]
    read = store.read()
    assert (
        read.successful_iteration_count,
        read.error_outcome_count,
        read.turn_ceiling_without_answer_count,
    ) == (1, 0, 2)


def test_a_ceiling_loop_that_wrote_prose_is_still_answered(
    connection, tmp_path
) -> None:
    """`BR2.7` stays: at the ceiling, whatever prose exists IS the answer."""
    transport = ScriptedTransport(_ceiling_steps("p", "The rate is 12.8%."))
    store = open_store(tmp_path)
    outcome = _harness(connection, transport, store).run()
    (iteration,) = store.read().iterations
    assert iteration.outcome_kind is OutcomeKind.ANSWERED
    assert iteration.provider_request_identifier == "p-8"
    (answer,) = outcome.answers
    assert answer.extracted_rate == 12.8
