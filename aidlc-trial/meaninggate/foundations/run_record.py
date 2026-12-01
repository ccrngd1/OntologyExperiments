"""The append-only run record: its format, its writer, and its reader.

`RunRecordStore` owns the format so that neither harness nor the verifier does,
which is what makes the honesty invariants properties of the RECORD rather than
claims by the component they constrain (ADR-007).

Three line shapes, one per `RecordKind`:

    line 0      RunRecord       the header
    lines 1..n  RunIteration    one logical model call each
    line last   RunCompletion   appended when a run ends normally

The ABSENCE of the completion record is meaningful: it marks a run that crashed
or was interrupted. Such a file is well-formed and INCOMPLETE, which are
different things (BR1.7).

Serialization is deliberately field-by-field (security-design D1). Never
`asdict()`, never `__dict__`, never `repr()` of a provider object or exception:
a whitelist fails CLOSED, so a field nobody wrote into the builder cannot reach
a file that ships with the repository.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1

# JSON settings pinned by contract C6. `separators` is explicit because
# json.dump and json.dumps disagree on their defaults, which is exactly the
# kind of difference that produces a diff nobody can explain.
_JSON_KWARGS: dict[str, Any] = {
    "ensure_ascii": True,
    "sort_keys": True,
    "separators": (",", ":"),
}


class HarnessKind(Enum):
    """Which harness produced an iteration. A tag on the record, not behaviour."""

    UNGOVERNED = "ungoverned"
    GOVERNED = "governed"


class RecordKind(Enum):
    """Discriminator for the three line shapes."""

    RUN = "run"
    ITERATION = "iteration"
    COMPLETION = "completion"


class OutcomeKind(Enum):
    """Whether one model call answered, errored, or ran out of turns unanswered.

    An errored call is RECORDED, never dropped (BR1.5). Discarding failures
    would bias the distribution in the demo's favour, which is precisely the
    dishonesty VC-5 and VC-7 exist to prevent.

    TURN_CEILING_WITHOUT_ANSWER (Phase 19, after live run 6): an ungoverned loop
    reached its turn ceiling still calling tools, and the final round trip carried
    no prose. Runs 03 and 20 of live run 6 did exactly that and were counted as
    answered runs that stated no rate. A ceiling run that DID write prose is still
    ANSWERED, because the ceiling's prose is the answer (harnesses `BR2.7`).

    It is an outcome and NOT a `ModelErrorClass`, because nothing failed: every
    round trip succeeded, and the iteration carries its real provider request
    identifier and its real token usage, which an ERROR iteration does not. The error
    classes classify a RAISED model-boundary exception and decide whether the
    transport retries it; a class here would be retried as a non-fatal one, and
    `team.md` reserves "error outcome" for a failed model call. It is recorded,
    never dropped, exactly as an error is.

    The governed harness never records it. Its own ceiling is a FAILED run that it
    raises on, recorded as ERROR with no class, and `governed.py` is unchanged.
    """

    ANSWERED = "answered"
    ERROR = "error"
    TURN_CEILING_WITHOUT_ANSWER = "turn_ceiling_without_answer"


class CommandName(Enum):
    """Which command opened the run.

    This selects which completed-run invariants apply (BR1.9). Completion alone
    does not: a completed scoring run makes 45-55 governed calls and no
    ungoverned ones, and a model-free run writes no file at all.
    """

    FULL_RUN = "full_run"
    MODEL_FREE = "model_free"
    SCORING_RUN = "scoring_run"


class ModelErrorClass(Enum):
    """Classification of a model-boundary failure.

    Defined here rather than in `model_client` because the record format owns
    its own vocabulary (ADR-007). `model_client` imports it; the dependency
    runs one way only.
    """

    ACCESS_DENIED = "access_denied"
    MODEL_NOT_ENABLED = "model_not_enabled"
    #: The provider accepted the credential and REFUSED the request itself, which
    #: is a different remedy from configuring access (build-and-test loop-back 1).
    #: Declared beside the other two fatal named classes, so the declaration order
    #: the distribution counts by keeps `other` last.
    REQUEST_REJECTED = "request_rejected"
    THROTTLED = "throttled"
    TIMEOUT = "timeout"
    OTHER = "other"


RETRYABLE_ERROR_CLASSES = frozenset(
    {ModelErrorClass.THROTTLED, ModelErrorClass.TIMEOUT}
)
FATAL_ERROR_CLASSES = frozenset(
    {
        ModelErrorClass.ACCESS_DENIED,
        ModelErrorClass.MODEL_NOT_ENABLED,
        ModelErrorClass.REQUEST_REJECTED,
        ModelErrorClass.OTHER,
    }
)


class RunRecordError(Exception):
    """Base for every fatal run-record condition.

    Every subclass names the file and the cause. None of these is ever caught
    broadly and continued (C6 read-failure policy, BR1.2).
    """


class RunRecordNotFound(RunRecordError):
    """The record file is absent. Fatal: the distribution has no source."""


class RunRecordMalformed(RunRecordError):
    """A line does not parse, or lacks a required field."""


class RunRecordVersionMismatch(RunRecordError):
    """A line's schema_version is not the version this reader understands."""


class DuplicateProviderRequestIdentifier(RunRecordError):
    """Refused: one provider response may not be recorded as two iterations.

    This is the structural defence against one model response being replayed as
    twenty (BR1.3, AC2.2.2, OC-1).
    """


@dataclass(frozen=True, slots=True)
class RunRecord:
    """The header line. Written once, never rewritten (BR1.1)."""

    run_record_identifier: str
    seed: int
    question_text: str
    model_identifier: str
    temperature: str  # decimal string, never a float (BR1.10, BR2.7)
    command_name: CommandName
    expected_model_call_count: int
    started_at: str  # ISO 8601


@dataclass(frozen=True, slots=True)
class RunIteration:
    """One logical model call.

    A retry is an additional provider round trip INSIDE one iteration, counted
    in `retry_attempts` and never as another iteration (BR1.4). Counting a
    retry as an iteration would fail AC4.1.3's estimate comparison on a
    perfectly good run.
    """

    iteration_identifier: str
    run_record_identifier: str
    harness_kind: HarnessKind
    provider_request_identifier: str
    answer_value: str | None
    outcome_kind: OutcomeKind
    model_identifier: str
    temperature: str
    invocation_timestamp: str
    token_usage: int | None
    retry_attempts: int
    error_class: ModelErrorClass | None
    authored_query_text: str | None


@dataclass(frozen=True, slots=True)
class RunCompletion:
    """The terminal line. Appended, never an update to line 0 (BR1.7)."""

    run_record_identifier: str
    completed_at: str
    iteration_count: int


@dataclass(frozen=True, slots=True)
class ReadRunRecord:
    """What the reader returns.

    `is_complete` is False for a crashed run. That file is well-formed; only
    the completed-run invariants do not apply to it.
    """

    header: RunRecord
    iterations: tuple[RunIteration, ...]
    completion: RunCompletion | None

    @property
    def is_complete(self) -> bool:
        return self.completion is not None

    @property
    def successful_iteration_count(self) -> int:
        """The denominator any statistic must state (BR1.6, AC2.2.7)."""
        return sum(1 for i in self.iterations if i.outcome_kind is OutcomeKind.ANSWERED)

    @property
    def error_outcome_count(self) -> int:
        return sum(1 for i in self.iterations if i.outcome_kind is OutcomeKind.ERROR)

    @property
    def turn_ceiling_without_answer_count(self) -> int:
        """Loops that ran out of turns with no prose: neither answers nor errors."""
        return sum(
            1
            for i in self.iterations
            if i.outcome_kind is OutcomeKind.TURN_CEILING_WITHOUT_ANSWER
        )


def _header_line(record: RunRecord) -> dict[str, Any]:
    """Explicit construction. Every key is named here or it does not exist."""
    return {
        "schema_version": SCHEMA_VERSION,
        "record_kind": RecordKind.RUN.value,
        "run_record_identifier": record.run_record_identifier,
        "seed": record.seed,
        "question_text": record.question_text,
        "model_identifier": record.model_identifier,
        "temperature": record.temperature,
        "command_name": record.command_name.value,
        "expected_model_call_count": record.expected_model_call_count,
        "started_at": record.started_at,
    }


def _iteration_line(iteration: RunIteration) -> dict[str, Any]:
    """Explicit construction -- the whitelist of security-design D1.

    An unknown field cannot appear here, so a future provider-SDK change that
    starts returning extra metadata cannot leak it into a published file.
    `error_class` carries the ENUM VALUE, never the exception, whose string
    form can include request metadata.
    """
    return {
        "schema_version": SCHEMA_VERSION,
        "record_kind": RecordKind.ITERATION.value,
        "iteration_identifier": iteration.iteration_identifier,
        "run_record_identifier": iteration.run_record_identifier,
        "harness_kind": iteration.harness_kind.value,
        "provider_request_identifier": iteration.provider_request_identifier,
        "answer_value": iteration.answer_value,
        "outcome_kind": iteration.outcome_kind.value,
        "model_identifier": iteration.model_identifier,
        "temperature": iteration.temperature,
        "invocation_timestamp": iteration.invocation_timestamp,
        "token_usage": iteration.token_usage,
        "retry_attempts": iteration.retry_attempts,
        "error_class": (
            iteration.error_class.value if iteration.error_class is not None else None
        ),
        "authored_query_text": iteration.authored_query_text,
    }


def _completion_line(completion: RunCompletion) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "record_kind": RecordKind.COMPLETION.value,
        "run_record_identifier": completion.run_record_identifier,
        "completed_at": completion.completed_at,
        "iteration_count": completion.iteration_count,
    }


ITERATION_LINE_KEYS = frozenset(
    {
        "schema_version",
        "record_kind",
        "iteration_identifier",
        "run_record_identifier",
        "harness_kind",
        "provider_request_identifier",
        "answer_value",
        "outcome_kind",
        "model_identifier",
        "temperature",
        "invocation_timestamp",
        "token_usage",
        "retry_attempts",
        "error_class",
        "authored_query_text",
    }
)


class RunRecordStore:
    """Append-only writer and fail-closed reader for one run record file."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._seen_provider_request_identifiers: set[str] = set()

    @property
    def path(self) -> Path:
        return self._path

    def open_run(self, record: RunRecord) -> str:
        """W1. Writes line 0 and returns the run record identifier.

        A model-free run must not reach this method at all: it writes no file
        (BR1.9, FR4.5).
        """
        if record.command_name is CommandName.MODEL_FREE:
            raise RunRecordError(
                "a model_free run writes no run record file at all (BR1.9)"
            )
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._append(_header_line(record))
        return record.run_record_identifier

    def append_iteration(self, iteration: RunIteration, header: RunRecord) -> None:
        """W3. Refuses a duplicate provider request identifier."""
        if iteration.provider_request_identifier in (
            self._seen_provider_request_identifiers
        ):
            raise DuplicateProviderRequestIdentifier(
                f"{self._path}: provider_request_identifier "
                f"{iteration.provider_request_identifier!r} is already recorded; "
                "one provider response may not become two iterations (BR1.3)"
            )
        if (
            iteration.model_identifier != header.model_identifier
            or iteration.temperature != header.temperature
        ):
            raise RunRecordMalformed(
                f"{self._path}: iteration model/temperature "
                f"({iteration.model_identifier}, {iteration.temperature}) differ from "
                f"the header's ({header.model_identifier}, {header.temperature}); "
                "TC-5 requires them identical (BR1.13)"
            )
        self._seen_provider_request_identifiers.add(
            iteration.provider_request_identifier
        )
        self._append(_iteration_line(iteration))

    def close_run(self, completion: RunCompletion) -> None:
        """W4. Appends the terminal record. Never updates line 0."""
        self._append(_completion_line(completion))

    def _append(self, payload: dict[str, Any]) -> None:
        line = json.dumps(payload, **_JSON_KWARGS)
        with self._path.open("a", encoding="utf-8", newline="") as handle:
            handle.write(line + "\n")

    def read(self) -> ReadRunRecord:
        """W5. Fail-closed, in a fixed order, with typed causes."""
        if not self._path.exists():
            raise RunRecordNotFound(
                f"{self._path}: run record is absent; the distribution cannot be "
                "reported from a file that is not there"
            )
        header: RunRecord | None = None
        iterations: list[RunIteration] = []
        completion: RunCompletion | None = None
        seen: set[str] = set()

        for number, raw in enumerate(
            self._path.read_text(encoding="utf-8").splitlines(), start=1
        ):
            if not raw.strip():
                continue
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError as error:
                raise RunRecordMalformed(
                    f"{self._path}: line {number} does not parse as JSON: {error.msg}"
                ) from error
            if not isinstance(payload, dict):
                raise RunRecordMalformed(
                    f"{self._path}: line {number} is not a JSON object"
                )
            self._check_envelope(payload, number)
            kind = payload["record_kind"]
            if kind == RecordKind.RUN.value:
                header = self._read_header(payload, number)
            elif kind == RecordKind.ITERATION.value:
                iteration = self._read_iteration(payload, number)
                if iteration.provider_request_identifier in seen:
                    raise RunRecordMalformed(
                        f"{self._path}: line {number} repeats "
                        f"provider_request_identifier "
                        f"{iteration.provider_request_identifier!r}; the distinct-call "
                        "invariant is broken (BR1.3)"
                    )
                seen.add(iteration.provider_request_identifier)
                iterations.append(iteration)
            elif kind == RecordKind.COMPLETION.value:
                completion = self._read_completion(payload, number)
            else:
                raise RunRecordMalformed(
                    f"{self._path}: line {number} has unknown record_kind {kind!r}"
                )

        if header is None:
            raise RunRecordMalformed(
                f"{self._path}: no header record; line 0 must be the run header"
            )
        return ReadRunRecord(
            header=header, iterations=tuple(iterations), completion=completion
        )

    def _check_envelope(self, payload: dict[str, Any], number: int) -> None:
        for field in ("schema_version", "record_kind"):
            if field not in payload:
                raise RunRecordMalformed(
                    f"{self._path}: line {number} lacks required field {field!r}"
                )
        if payload["schema_version"] != SCHEMA_VERSION:
            raise RunRecordVersionMismatch(
                f"{self._path}: line {number} has schema_version "
                f"{payload['schema_version']!r}; this reader understands "
                f"{SCHEMA_VERSION!r}"
            )

    def _require(self, payload: dict[str, Any], field: str, number: int) -> Any:
        if field not in payload:
            raise RunRecordMalformed(
                f"{self._path}: line {number} lacks required field {field!r}"
            )
        return payload[field]

    def _read_header(self, payload: dict[str, Any], number: int) -> RunRecord:
        return RunRecord(
            run_record_identifier=self._require(
                payload, "run_record_identifier", number
            ),
            seed=self._require(payload, "seed", number),
            question_text=self._require(payload, "question_text", number),
            model_identifier=self._require(payload, "model_identifier", number),
            temperature=self._require(payload, "temperature", number),
            command_name=CommandName(self._require(payload, "command_name", number)),
            expected_model_call_count=self._require(
                payload, "expected_model_call_count", number
            ),
            started_at=self._require(payload, "started_at", number),
        )

    def _read_iteration(self, payload: dict[str, Any], number: int) -> RunIteration:
        error_class = payload.get("error_class")
        return RunIteration(
            iteration_identifier=self._require(payload, "iteration_identifier", number),
            run_record_identifier=self._require(
                payload, "run_record_identifier", number
            ),
            harness_kind=HarnessKind(self._require(payload, "harness_kind", number)),
            provider_request_identifier=self._require(
                payload, "provider_request_identifier", number
            ),
            answer_value=payload.get("answer_value"),
            outcome_kind=OutcomeKind(self._require(payload, "outcome_kind", number)),
            model_identifier=self._require(payload, "model_identifier", number),
            temperature=self._require(payload, "temperature", number),
            invocation_timestamp=self._require(payload, "invocation_timestamp", number),
            token_usage=payload.get("token_usage"),
            retry_attempts=self._require(payload, "retry_attempts", number),
            error_class=(
                ModelErrorClass(error_class) if error_class is not None else None
            ),
            authored_query_text=payload.get("authored_query_text"),
        )

    def _read_completion(self, payload: dict[str, Any], number: int) -> RunCompletion:
        return RunCompletion(
            run_record_identifier=self._require(
                payload, "run_record_identifier", number
            ),
            completed_at=self._require(payload, "completed_at", number),
            iteration_count=self._require(payload, "iteration_count", number),
        )


def completed_run_invariant_errors(read: ReadRunRecord) -> tuple[str, ...]:
    """The completed-run invariants, selected by `command_name` (BR1.9).

    Returns the violations rather than raising, so a caller can report them all
    at once. An INCOMPLETE record is not checked against these: a crashed run
    necessarily violates the iteration count, and keeping its iterations is
    precisely why JSON Lines was chosen.
    """
    if not read.is_complete:
        return ()
    problems: list[str] = []
    command = read.header.command_name
    count = len(read.iterations)
    if command is CommandName.FULL_RUN:
        if count != read.header.expected_model_call_count:
            problems.append(
                f"full_run recorded {count} iterations but its header expected "
                f"{read.header.expected_model_call_count} (AC4.1.3)"
            )
        ungoverned = sum(
            1 for i in read.iterations if i.harness_kind is HarnessKind.UNGOVERNED
        )
        if ungoverned < 20:
            problems.append(
                f"full_run recorded {ungoverned} ungoverned iterations; OC-1 requires "
                "at least 20 distinct model calls"
            )
    elif command is CommandName.SCORING_RUN:
        if not 45 <= count <= 55:
            problems.append(
                f"scoring_run recorded {count} iterations; AC3.5.1 requires 45 to 55"
            )
        if any(i.harness_kind is HarnessKind.UNGOVERNED for i in read.iterations):
            problems.append("scoring_run recorded an ungoverned iteration")
    return tuple(problems)
