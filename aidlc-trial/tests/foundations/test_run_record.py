"""Assertions over the append-only run record.

Checks 7, 8, 9, 13, 14, 16 of the pipeline list, plus three for `BR1.x` rules
that list did not enumerate (BR1.7, BR1.9, BR1.13).

Two of these are NEGATIVE CONTROLS and must not be deleted as redundant:
`test_extra_attribute_on_the_source_produces_no_extra_key` proves the whitelist
serializer actually excludes, and
`test_distinct_provider_request_identifiers_are_accepted` proves the duplicate
gate is not simply refusing every second append.

Nothing here touches the committed `run-record.jsonl`; every test writes to a
temporary path (NFR12.4 - the real record is retained evidence).
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

from meaninggate.foundations.run_record import (
    ITERATION_LINE_KEYS,
    CommandName,
    DuplicateProviderRequestIdentifier,
    HarnessKind,
    ModelErrorClass,
    OutcomeKind,
    RunCompletion,
    RunIteration,
    RunRecord,
    RunRecordError,
    RunRecordMalformed,
    RunRecordNotFound,
    RunRecordStore,
    RunRecordVersionMismatch,
    _iteration_line,
    completed_run_invariant_errors,
)

HEADER = RunRecord(
    run_record_identifier="run-1",
    seed=42,
    question_text="What is the denial rate?",
    model_identifier="anthropic.claude-test",
    temperature="0.0",
    command_name=CommandName.FULL_RUN,
    expected_model_call_count=23,
    started_at="2026-09-24T00:00:00Z",
)


def _iteration(
    identifier: str,
    provider_identifier: str,
    *,
    outcome: OutcomeKind = OutcomeKind.ANSWERED,
    error_class: ModelErrorClass | None = None,
    harness: HarnessKind = HarnessKind.UNGOVERNED,
    retry_attempts: int = 0,
    model_identifier: str = HEADER.model_identifier,
    temperature: str = HEADER.temperature,
) -> RunIteration:
    return RunIteration(
        iteration_identifier=identifier,
        run_record_identifier=HEADER.run_record_identifier,
        harness_kind=harness,
        provider_request_identifier=provider_identifier,
        answer_value=None if outcome is OutcomeKind.ERROR else "12.8%",
        outcome_kind=outcome,
        model_identifier=model_identifier,
        temperature=temperature,
        invocation_timestamp="2026-09-24T00:00:01Z",
        token_usage=None if outcome is OutcomeKind.ERROR else 120,
        retry_attempts=retry_attempts,
        error_class=error_class,
        authored_query_text="SELECT 1" if harness is HarnessKind.UNGOVERNED else None,
    )


def _store(tmp_path: Path) -> RunRecordStore:
    store = RunRecordStore(tmp_path / "run-record.jsonl")
    store.open_run(HEADER)
    return store


# --- check 7 / NFR12.2 ------------------------------------------------------


def test_iteration_line_key_set_is_exactly_the_closed_set() -> None:
    """Equality, not containment: a superset must fail."""
    line = _iteration_line(_iteration("it-1", "prov-1"))
    assert set(line) == set(ITERATION_LINE_KEYS)


# --- check 8 / NEGATIVE CONTROL for check 7 --------------------------------


def test_extra_attribute_on_the_source_produces_no_extra_key() -> None:
    """NEGATIVE CONTROL. The whitelist must fail CLOSED.

    If the serializer were changed to dump `__dict__` or use `asdict()`, this
    test fails while the key-set test above might still pass. That is the whole
    point: a credential written into the record would be committed, published
    with the repository, and unrecoverable by deletion (NFR12.2 with NFR12.4).
    """

    class OutcomeWithASecret:
        """Shaped like an iteration, plus something that must never be written."""

        def __init__(self, base: RunIteration) -> None:
            for name in base.__slots__:
                setattr(self, name, getattr(base, name))
            self.secret_token = "AKIAEXAMPLESENTINEL"

    decorated = OutcomeWithASecret(_iteration("it-1", "prov-1"))
    line = _iteration_line(decorated)  # type: ignore[arg-type]
    assert "secret_token" not in line
    assert "AKIAEXAMPLESENTINEL" not in json.dumps(line)


# --- check 9 / NFR12.6 -----------------------------------------------------


def test_no_json_float_is_written(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.append_iteration(_iteration("it-1", "prov-1"), HEADER)
    for raw in store.path.read_text(encoding="utf-8").splitlines():
        for key, value in json.loads(raw).items():
            assert not isinstance(value, float), f"{key} was written as a JSON float"
    assert '"temperature":"0.0"' in store.path.read_text(encoding="utf-8")


# --- check 13 / NFR6.2 -----------------------------------------------------


def test_duplicate_provider_request_identifier_is_refused(tmp_path: Path) -> None:
    """The structural defence against one response becoming twenty iterations."""
    store = _store(tmp_path)
    store.append_iteration(_iteration("it-1", "prov-1"), HEADER)
    with pytest.raises(DuplicateProviderRequestIdentifier):
        store.append_iteration(_iteration("it-2", "prov-1"), HEADER)
    assert len(store.read().iterations) == 1


# --- check 14 / NEGATIVE CONTROL for check 13 ------------------------------


def test_distinct_provider_request_identifiers_are_accepted(tmp_path: Path) -> None:
    """NEGATIVE CONTROL. Without this, the test above would pass against a
    store that refused every second append for any reason."""
    store = _store(tmp_path)
    store.append_iteration(_iteration("it-1", "prov-1"), HEADER)
    store.append_iteration(_iteration("it-2", "prov-2"), HEADER)
    assert len(store.read().iterations) == 2


# --- check 16 / NFR12.7: four shapes, asserted INDEPENDENTLY ---------------
# One combined fixture would pass even if three of the four went undetected.


def test_read_fails_when_the_file_is_absent(tmp_path: Path) -> None:
    with pytest.raises(RunRecordNotFound) as caught:
        RunRecordStore(tmp_path / "missing.jsonl").read()
    assert "missing.jsonl" in str(caught.value)


def test_read_fails_on_an_unparseable_line(tmp_path: Path) -> None:
    store = _store(tmp_path)
    with store.path.open("a", encoding="utf-8") as handle:
        handle.write("{not json\n")
    with pytest.raises(RunRecordMalformed) as caught:
        store.read()
    assert str(store.path) in str(caught.value)


def test_read_fails_on_a_truncated_final_line(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.append_iteration(_iteration("it-1", "prov-1"), HEADER)
    text = store.path.read_text(encoding="utf-8")
    store.path.write_text(text[: -len(text) // 3], encoding="utf-8")
    with pytest.raises(RunRecordMalformed):
        store.read()


def test_read_fails_on_a_schema_version_mismatch(tmp_path: Path) -> None:
    path = tmp_path / "run-record.jsonl"
    payload = {"schema_version": 99, "record_kind": "run"}
    path.write_text(json.dumps(payload) + "\n", encoding="utf-8")
    with pytest.raises(RunRecordVersionMismatch) as caught:
        RunRecordStore(path).read()
    assert "99" in str(caught.value)


# --- BR1.7 / BR1.9 / BR1.13: rules the 24-check list did not enumerate -----


def test_a_crashed_run_is_well_formed_and_incomplete(tmp_path: Path) -> None:
    """BR1.7. The ABSENCE of the completion record is a signal, not corruption.

    A reader must be able to tell an interrupted run from a malformed file, and
    keeping the iterations already written is precisely why JSON Lines was
    chosen.
    """
    store = _store(tmp_path)
    store.append_iteration(_iteration("it-1", "prov-1"), HEADER)
    read = store.read()
    assert read.is_complete is False
    assert len(read.iterations) == 1
    assert completed_run_invariant_errors(read) == ()


def test_a_completed_run_carries_its_completion_record(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.append_iteration(_iteration("it-1", "prov-1"), HEADER)
    store.close_run(
        RunCompletion(
            run_record_identifier=HEADER.run_record_identifier,
            completed_at="2026-09-24T00:00:05Z",
            iteration_count=1,
        )
    )
    read = store.read()
    assert read.is_complete is True
    assert read.completion is not None
    assert read.completion.iteration_count == 1


def test_command_name_selects_the_completed_run_invariants(tmp_path: Path) -> None:
    """BR1.9. Completion alone does not choose the invariant set."""
    store = _store(tmp_path)
    store.append_iteration(_iteration("it-1", "prov-1"), HEADER)
    store.close_run(
        RunCompletion(
            run_record_identifier=HEADER.run_record_identifier,
            completed_at="2026-09-24T00:00:05Z",
            iteration_count=1,
        )
    )
    problems = completed_run_invariant_errors(store.read())
    # A full_run that recorded 1 iteration against an estimate of 23, with
    # fewer than 20 ungoverned calls, violates both of its invariants.
    assert len(problems) == 2
    assert any("expected 23" in p for p in problems)
    assert any("at least 20" in p for p in problems)


def test_model_free_writes_no_record_at_all(tmp_path: Path) -> None:
    """BR1.9, FR4.5. The credential-free path writes nothing."""
    store = RunRecordStore(tmp_path / "run-record.jsonl")
    model_free = RunRecord(
        run_record_identifier="run-2",
        seed=42,
        question_text="six rates",
        model_identifier="none",
        temperature="0.0",
        command_name=CommandName.MODEL_FREE,
        expected_model_call_count=0,
        started_at="2026-09-24T00:00:00Z",
    )
    with pytest.raises(RunRecordError):
        store.open_run(model_free)
    assert not store.path.exists()


def test_an_iteration_may_not_differ_from_the_header_model(tmp_path: Path) -> None:
    """BR1.13, TC-5. If the two harnesses could differ here, any divergence
    would be attributable to the model rather than to semantics."""
    store = _store(tmp_path)
    with pytest.raises(RunRecordMalformed):
        store.append_iteration(
            _iteration("it-1", "prov-1", model_identifier="a-different-model"), HEADER
        )
    with pytest.raises(RunRecordMalformed):
        store.append_iteration(_iteration("it-2", "prov-2", temperature="0.7"), HEADER)


def test_error_outcomes_are_distinguishable_from_successes(tmp_path: Path) -> None:
    """BR1.6, AC2.2.7. A statistic must be able to state its denominator."""
    store = _store(tmp_path)
    store.append_iteration(_iteration("it-1", "prov-1"), HEADER)
    store.append_iteration(
        _iteration(
            "it-2",
            "prov-2",
            outcome=OutcomeKind.ERROR,
            error_class=ModelErrorClass.THROTTLED,
        ),
        HEADER,
    )
    read = store.read()
    assert read.successful_iteration_count == 1
    assert read.error_outcome_count == 1


def test_a_turn_ceiling_without_answer_is_neither_a_success_nor_an_error(
    tmp_path: Path,
) -> None:
    """Phase 19: the closed outcome set is three, and the third round-trips.

    A loop that reached the turn ceiling with no prose keeps its real provider
    request identifier, its token usage and its verbatim empty text, and is counted
    in neither denominator. Control: the same line read back as `answered`, the
    pre-Phase-19 recording, is counted as a success.
    """
    assert [kind.value for kind in OutcomeKind] == [
        "answered",
        "error",
        "turn_ceiling_without_answer",
    ]
    ceiling = dataclasses.replace(
        _iteration("it-3", "prov-3"),
        answer_value="",
        outcome_kind=OutcomeKind.TURN_CEILING_WITHOUT_ANSWER,
    )
    store = _store(tmp_path)
    store.append_iteration(_iteration("it-1", "prov-1"), HEADER)
    store.append_iteration(ceiling, HEADER)
    read = store.read()
    assert read.iterations[1] == ceiling, "every field round-trips, the empty text too"
    assert (
        read.successful_iteration_count,
        read.error_outcome_count,
        read.turn_ceiling_without_answer_count,
    ) == (1, 0, 1)
    line = (tmp_path / "run-record.jsonl").read_text(encoding="utf-8").splitlines()[2]
    assert '"outcome_kind":"turn_ceiling_without_answer"' in line

    as_answered = RunRecordStore(tmp_path / "as-answered.jsonl")
    as_answered.open_run(HEADER)
    as_answered.append_iteration(
        dataclasses.replace(ceiling, outcome_kind=OutcomeKind.ANSWERED), HEADER
    )
    assert as_answered.read().successful_iteration_count == 1


def test_authored_query_text_round_trips(tmp_path: Path) -> None:
    """BR1.11 (review finding R-03).

    The field was carried by the serializer and the reader but no test wrote a
    non-None value and read it back, so the claim that it round-trips was
    untested. U8 groups iterations by this text to separate engine row-order
    noise from semantic disagreement, so a silent loss would conflate the two.
    """
    store = _store(tmp_path)
    store.append_iteration(_iteration("it-1", "prov-1"), HEADER)
    store.append_iteration(
        _iteration("it-2", "prov-2", harness=HarnessKind.GOVERNED), HEADER
    )
    ungoverned, governed = store.read().iterations
    assert ungoverned.authored_query_text == "SELECT 1"
    assert governed.authored_query_text is None
