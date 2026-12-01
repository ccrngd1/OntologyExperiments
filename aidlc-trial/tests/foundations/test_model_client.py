"""Assertions over the single model transport and credential boundary.

Checks 6, 10, 11, 12, 15 of the pipeline list, plus `test_a_failed_call_is_
recorded_as_an_error_outcome` which the `infrastructure-design` review added as
finding R-03: BR1.5 had no check, and check 11 exercised only the happy-retried
path where the transport eventually succeeds.

NO CREDENTIALS, NO SPEND, NO NETWORK. The retry tests inject a transport double
from outside; client construction (checks 6 and 12) is entirely offline.

The double is not the forbidden canned answer. FR7.7 / AC4.3.4 / BR2.3 bind the
PRODUCTION path: `ModelClient.invoke` has exactly two terminal branches, a real
provider response or a raise, and no branch returns a substitute. A double
injected by a test process adds no production branch.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from meaninggate.foundations.model_client import (
    MAX_ATTEMPTS,
    MissingProviderRequestIdentifier,
    ModelAccessDenied,
    ModelClient,
    ModelInvocationConfiguration,
    ModelNotEnabled,
    ModelThrottled,
    ModelTimeout,
    classify,
    fatal_message,
    resolved_total_max_attempts,
)
from meaninggate.foundations.run_record import (
    FATAL_ERROR_CLASSES,
    CommandName,
    DuplicateProviderRequestIdentifier,
    HarnessKind,
    ModelErrorClass,
    OutcomeKind,
    RunRecord,
    RunRecordStore,
)

ROOT = Path(__file__).resolve().parents[2]

CONFIGURATION = ModelInvocationConfiguration(
    configuration_identifier="cfg-1",
    model_identifier="anthropic.claude-test",
    temperature="0.0",
    region="us-east-1",
    max_tokens=1024,
)

HEADER = RunRecord(
    run_record_identifier="run-1",
    seed=42,
    question_text="What is the denial rate?",
    model_identifier=CONFIGURATION.model_identifier,
    temperature=CONFIGURATION.temperature,
    command_name=CommandName.FULL_RUN,
    expected_model_call_count=23,
    started_at="2026-09-24T00:00:00Z",
)

GOOD_RESPONSE: dict[str, Any] = {
    "provider_request_identifier": "prov-1",
    "text": "12.8%",
    "token_usage": 120,
}


class ScriptedTransport:
    """Raises each queued exception in turn, then returns the response."""

    def __init__(self, failures: list[Exception], response: dict[str, Any]) -> None:
        self._failures = list(failures)
        self._response = response
        self.calls = 0

    def invoke(self, prompt: str, *, tools: tuple[str, ...]) -> dict[str, Any]:
        self.calls += 1
        if self._failures:
            raise self._failures.pop(0)
        return dict(self._response)


def _client(transport: ScriptedTransport) -> ModelClient:
    return ModelClient(
        CONFIGURATION, transport_factory=lambda: transport, sleep=lambda _: None
    )


def _store(tmp_path: Path) -> RunRecordStore:
    store = RunRecordStore(tmp_path / "run-record.jsonl")
    store.open_run(HEADER)
    return store


# --- check 6 / NFR8.1: import reads no credential, builds no client --------


def test_importing_every_module_reads_no_credential_and_builds_no_client() -> None:
    """Runs in a SUBPROCESS with the credential chain poisoned.

    A subprocess is required: an in-process import cannot prove the absence of a
    side effect that an earlier test in the same process may already have
    triggered.
    """
    programme = (
        "import sys;"
        "import meaninggate.foundations as f;"
        "assert f.ModelClient is not None;"
        "mods=[m for m in sys.modules if m.split('.')[0]=='boto3'];"
        "assert not mods, mods;"
        "print('clean')"
    )
    completed = subprocess.run(
        [sys.executable, "-c", programme],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env={
            "PATH": "/usr/bin:/bin",
            "HOME": "/nonexistent",
            "AWS_PROFILE": "does-not-exist-profile",
            "AWS_CONFIG_FILE": "/nonexistent/config",
            "AWS_SHARED_CREDENTIALS_FILE": "/nonexistent/credentials",
            "AWS_EC2_METADATA_DISABLED": "true",
            "PYTHONPATH": str(ROOT),
        },
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert "clean" in completed.stdout


# --- check 12 / NFR6.1: the RESOLVED value, not the requested one ----------


def test_resolved_total_max_attempts_is_exactly_one() -> None:
    """`max_attempts=0` resolves to `total_max_attempts=1`.

    Asserted on the CONSTRUCTED client. Checking the requested config would pass
    against the wrong value - and `max_attempts=1` resolves to 2, leaving one
    silent retry that would make `retry_attempts` under-report on every
    throttled iteration. That defect was caught before shipping.
    """
    assert resolved_total_max_attempts(CONFIGURATION) == 1


# --- check 11 / NFR6.1, AC2.2.5: retries counted, not hidden ---------------


def test_two_throttles_then_success_yields_one_iteration_with_two_retries(
    tmp_path: Path,
) -> None:
    transport = ScriptedTransport(
        [ModelThrottled("slow down"), ModelThrottled("slow down")], GOOD_RESPONSE
    )
    store = _store(tmp_path)
    client = _client(transport)
    client.invoke_and_record(
        "question",
        store=store,
        header=HEADER,
        iteration_identifier="it-1",
        harness_kind=HarnessKind.UNGOVERNED,
        timestamp="2026-09-24T00:00:01Z",
    )
    iterations = store.read().iterations
    assert len(iterations) == 1, "a retry must not become another iteration (BR1.4)"
    assert iterations[0].retry_attempts == 2
    assert iterations[0].outcome_kind is OutcomeKind.ANSWERED
    assert transport.calls == 3


# --- R-03 / BR1.5: the failure branch reaches the record -------------------


def test_a_failed_call_is_recorded_as_an_error_outcome(tmp_path: Path) -> None:
    """Added by the infrastructure-design review (finding R-03).

    Check 11 exercised only the path where the transport eventually succeeds.
    This is the path where retries are exhausted: exactly one iteration must be
    appended, carrying `outcome_kind=error` and its `error_class`, and the call
    must still raise. Discarding a failed iteration would bias the distribution
    in the demo's favour - the dishonesty VC-5 and VC-7 exist to prevent.
    """
    transport = ScriptedTransport(
        [ModelThrottled("slow down")] * (MAX_ATTEMPTS + 2), GOOD_RESPONSE
    )
    store = _store(tmp_path)
    client = _client(transport)
    with pytest.raises(ModelThrottled):
        client.invoke_and_record(
            "question",
            store=store,
            header=HEADER,
            iteration_identifier="it-1",
            harness_kind=HarnessKind.UNGOVERNED,
            timestamp="2026-09-24T00:00:01Z",
        )
    iterations = store.read().iterations
    assert len(iterations) == 1, "a failed call is recorded, never dropped (BR1.5)"
    assert iterations[0].outcome_kind is OutcomeKind.ERROR
    assert iterations[0].error_class is ModelErrorClass.THROTTLED
    assert iterations[0].answer_value is None
    assert iterations[0].retry_attempts == MAX_ATTEMPTS - 1
    assert transport.calls == MAX_ATTEMPTS
    # The synthetic identifier is load-bearing: it is the ONLY place this unit
    # mints one, and the `error:` prefix is what stops it colliding with a
    # provider-issued identifier under BR1.3 (review finding R-02).
    assert iterations[0].provider_request_identifier == "error:it-1"


def test_two_failed_calls_may_not_reuse_one_iteration_identifier(
    tmp_path: Path,
) -> None:
    """The error identifier scheme inherits BR1.3's distinctness refusal.

    Two failures sharing an iteration_identifier would mint the same synthetic
    provider identifier, and the store refuses it rather than recording two
    iterations that look like one replayed response (review finding R-02).
    """
    store = _store(tmp_path)
    for expected in (ModelThrottled, DuplicateProviderRequestIdentifier):
        transport = ScriptedTransport(
            [ModelThrottled("slow down")] * (MAX_ATTEMPTS + 2), GOOD_RESPONSE
        )
        client = _client(transport)
        with pytest.raises(expected):
            client.invoke_and_record(
                "question",
                store=store,
                header=HEADER,
                iteration_identifier="it-same",
                harness_kind=HarnessKind.UNGOVERNED,
                timestamp="2026-09-24T00:00:01Z",
            )
    assert len(store.read().iterations) == 1


# --- check 10 / NFR12.3: fatal messages name the model and region only -----


def test_fatal_message_names_the_model_and_region_and_nothing_else() -> None:
    """The caught exception is not a parameter, so it cannot be interpolated."""
    sentinel = "AKIAEXAMPLESENTINEL"
    for error, expected in (
        (ModelAccessDenied(f"denied for {sentinel}"), ModelErrorClass.ACCESS_DENIED),
        (ModelNotEnabled(f"not enabled {sentinel}"), ModelErrorClass.MODEL_NOT_ENABLED),
    ):
        error_class = classify(error)
        assert error_class is expected
        message = fatal_message(
            error_class, CONFIGURATION.model_identifier, CONFIGURATION.region
        )
        assert CONFIGURATION.model_identifier in message
        assert CONFIGURATION.region in message
        assert sentinel not in message


# --- BR2.1: fatal classes do not retry ------------------------------------


def test_fatal_classes_do_not_retry(tmp_path: Path) -> None:
    for error in (ModelAccessDenied("denied"), ModelNotEnabled("not enabled")):
        transport = ScriptedTransport([error], GOOD_RESPONSE)
        client = _client(transport)
        with pytest.raises((ModelAccessDenied, ModelNotEnabled)):
            client.invoke("question")
        assert transport.calls == 1, "a fatal class must fail fast (BR2.1)"


def test_retryable_classes_are_classified_as_retryable() -> None:
    assert classify(ModelThrottled("x")) is ModelErrorClass.THROTTLED
    assert classify(ModelTimeout("x")) is ModelErrorClass.TIMEOUT
    assert classify(RuntimeError("x")) is ModelErrorClass.OTHER


# --- check 15 / NFR6.3: no locally minted substitute identifier -----------


def test_a_response_without_a_provider_request_identifier_is_an_error() -> None:
    """A local uuid4() would satisfy the distinctness invariant while the
    harness called the model once and reused the response twenty times."""
    transport = ScriptedTransport([], {"text": "12.8%"})
    client = _client(transport)
    with pytest.raises(MissingProviderRequestIdentifier):
        client.invoke("question")


# --- BR2.3 / FR7.7: no substituted answer exists at all -------------------


def test_no_canned_answer_path_exists() -> None:
    """A transport that always fails yields no answer, ever."""
    transport = ScriptedTransport([ModelAccessDenied("denied")] * 10, GOOD_RESPONSE)
    client = _client(transport)
    with pytest.raises(ModelAccessDenied):
        client.invoke("question")


def test_no_caller_may_override_the_model_or_temperature() -> None:
    """BR2.4, TC-5. The signature does not permit it."""
    import inspect

    parameters = set(inspect.signature(ModelClient.invoke).parameters)
    assert "model_identifier" not in parameters
    assert "temperature" not in parameters
    assert parameters == {"self", "prompt", "tools"}


# --- unit `harnesses` SD6 / N2: the retry count travels with the failure -----


def test_the_raised_exception_carries_its_retries_with_its_type_unchanged() -> None:
    """Two throttles then a timeout: the TIMEOUT is raised, carrying 2.

    The count is attached to the ORIGINAL exception. A wrapper type would make
    `classify` return OTHER - fatal - which the last assertion rules out.
    """
    from meaninggate.foundations.model_client import retry_attempts_of

    timeout = ModelTimeout("slow")
    transport = ScriptedTransport(
        [ModelThrottled("a"), ModelThrottled("b"), timeout], GOOD_RESPONSE
    )
    with pytest.raises(ModelTimeout) as raised:
        _client(transport).invoke("question")
    assert raised.value is timeout, "the original exception, not a wrapper"
    assert type(raised.value) is ModelTimeout
    assert retry_attempts_of(raised.value) == 2
    assert classify(raised.value) is ModelErrorClass.TIMEOUT


def test_a_fatal_first_failure_carries_zero_retries() -> None:
    from meaninggate.foundations.model_client import retry_attempts_of

    transport = ScriptedTransport([ModelAccessDenied("denied")], GOOD_RESPONSE)
    with pytest.raises(ModelAccessDenied) as raised:
        _client(transport).invoke("question")
    assert retry_attempts_of(raised.value) == 0


def test_a_missing_identifier_carries_the_retries_it_followed() -> None:
    """The second raise path: `_to_response`, outside the retry loop."""
    from meaninggate.foundations.model_client import retry_attempts_of

    transport = ScriptedTransport([ModelThrottled("a")], {"text": "12.8%"})
    with pytest.raises(MissingProviderRequestIdentifier) as raised:
        _client(transport).invoke("question")
    assert type(raised.value) is MissingProviderRequestIdentifier
    assert retry_attempts_of(raised.value) == 1


def test_an_exception_from_elsewhere_carries_no_count() -> None:
    """The reader never invents a count for an exception `invoke` did not raise."""
    from meaninggate.foundations.model_client import retry_attempts_of

    assert retry_attempts_of(RuntimeError("elsewhere")) is None


# --- loop-back 1 step 48: the configuration validates its own temperature ----


def _configuration_with(temperature: str) -> ModelInvocationConfiguration:
    """The one configuration, differing only in its temperature."""
    return ModelInvocationConfiguration(
        configuration_identifier="cfg-temperature",
        model_identifier="anthropic.claude-test",
        temperature=temperature,
        region="us-east-1",
        max_tokens=1024,
    )


def test_the_configuration_accepts_a_decimal_or_unset_and_refuses_the_rest() -> None:
    """Loop-back 1 step 48. An unusable temperature fails where it is MADE.

    Before this, an invalid value travelled as far as U6's wire, where
    `float(Decimal(...))` raised OUTSIDE the transport's `try`. There it was
    classified `other` and the reader was told to configure model access, which
    sent the diagnosis in the wrong direction (build-and-test loop-back 1).

    The refusals come first deliberately: on the tree before this step the
    construction simply succeeds, so the observed failure is `DID NOT RAISE`,
    which is the stated reason - nothing is refused - rather than an import error.
    """
    for refused in ("Unset", "none", "", "nan"):
        with pytest.raises(ValueError) as raised:
            _configuration_with(refused)
        message = str(raised.value)
        assert repr(refused) in message, f"the refused value is named: {refused!r}"
        assert "unset" in message, "the accepted alternative is named"

    from meaninggate.foundations.model_client import TEMPERATURE_UNSET

    assert TEMPERATURE_UNSET == "unset"
    assert _configuration_with(TEMPERATURE_UNSET).temperature == TEMPERATURE_UNSET
    for decimal_string in ("0", "0.7", "1.0"):
        assert _configuration_with(decimal_string).temperature == decimal_string


# --- loop-back 1 step 50: a rejected request is its own fatal class ------------


def test_a_rejected_request_is_its_own_fatal_class_with_its_own_advice() -> None:
    """Loop-back 1 step 50. `request_rejected`, and advice that fits its class.

    The live run that triggered this loop-back was refused by the provider -
    access was granted - and the reader was told to configure model access. One
    message for every class sent the diagnosis in the wrong direction, so the
    advice is now per class: only `access_denied` and `model_not_enabled` say to
    configure access, only `request_rejected` names the temperature setting, and
    `other` says plainly that it is a cause this demo does not classify.

    Phase 19 (plan step 171): `access_denied` now names its credential cause
    first, then model access, because live run 6's expired credential reached it.
    `model_not_enabled` keeps "Configure model access" as its own.

    The `other` assertion comes first deliberately: it is the one behaviour
    observable on the tree before this step, so the observed failure is the
    stated one rather than a missing name.

    Every text is fixed and names the model and the region only. The sentinel is
    the control: a caught exception is not a parameter of `fatal_message`, so no
    provider text can reach it (`NFR12.3`).
    """
    model = CONFIGURATION.model_identifier
    region = CONFIGURATION.region

    other = fatal_message(ModelErrorClass.OTHER, model, region)
    assert "Configure model access" not in other
    assert "does not classify" in other

    from meaninggate.foundations.model_client import ModelRequestRejected

    rejected = ModelRequestRejected("rejected")
    assert classify(rejected) is ModelErrorClass.REQUEST_REJECTED
    assert ModelErrorClass.REQUEST_REJECTED in FATAL_ERROR_CLASSES

    # A fatal class fails fast: one attempt and no retry (BR2.1).
    transport = ScriptedTransport([rejected], GOOD_RESPONSE)
    with pytest.raises(ModelRequestRejected):
        _client(transport).invoke("question")
    assert transport.calls == 1, "a fatal class must fail fast (BR2.1)"

    sentinel = "AKIAEXAMPLESENTINEL"
    advice = {
        ModelErrorClass.ACCESS_DENIED: "Check that your AWS credentials are current",
        ModelErrorClass.MODEL_NOT_ENABLED: "Configure model access",
        ModelErrorClass.REQUEST_REJECTED: "MEANINGGATE_MODEL_TEMPERATURE=unset",
        ModelErrorClass.THROTTLED: "would not serve",
        ModelErrorClass.TIMEOUT: "did not respond in time",
        ModelErrorClass.OTHER: "does not classify",
    }
    assert set(advice) == set(ModelErrorClass), "every class has its own advice"
    for error_class, marker in advice.items():
        message = fatal_message(error_class, model, region)
        assert marker in message, error_class
        assert error_class.value in message, error_class
        assert model in message and region in message
        assert sentinel not in message
        for other_marker in set(advice.values()) - {marker}:
            assert other_marker not in message, (
                f"{error_class} carries another class's advice: {other_marker}"
            )
