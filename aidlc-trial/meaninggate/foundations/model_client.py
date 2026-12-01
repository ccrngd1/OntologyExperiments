"""The single model transport, and the project's only credential boundary.

This is the one component that constructs a model client or reads a credential,
which makes TC-5's identical-model-and-temperature STRUCTURAL rather than a
claim about two configurations that could drift (FR7.4, AC8.1.3, BR2.4).

Three properties are load-bearing and easy to break by accident:

1.  Nothing is constructed at import time (BR2.6, NFR8.1). Importing this
    module with no credentials configured is safe, which is what lets the
    everyday test suite run with no credentials and no spend.
2.  There is NO fallback branch (BR2.3, FR7.7, AC4.3.4). A canned, stubbed or
    cached-as-if-live answer is never substituted for a live call. A silent
    fallback would make the whole contrast theatre.
3.  Fatal messages name the model identifier and the region and nothing else
    (NFR12.3). The caught exception is deliberately not a parameter of
    `fatal_message`, so it cannot be interpolated -- it is not in scope.

`max_attempts` is 0, not 1. Measured against boto3 1.42.3 / botocore 1.42.97:
the resolved value is `total_max_attempts = max_attempts + 1`, so 1 would leave
one SILENT retry inside every call and `retry_attempts` would under-report by
one on every throttled iteration. See `transport-verification.py` in the unit's
nfr-requirements record directory.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Any, Protocol

from meaninggate.foundations.run_record import (
    FATAL_ERROR_CLASSES,
    HarnessKind,
    ModelErrorClass,
    OutcomeKind,
    RunIteration,
    RunRecord,
    RunRecordStore,
)

# D1 of tech-stack-decisions: botocore must not retry for us, because its
# retries happen INSIDE one call and are therefore invisible to the caller.
BOTOCORE_RETRY_CONFIG: dict[str, Any] = {"max_attempts": 0, "mode": "standard"}

# A2 of the code-generation plan: nothing upstream fixed these, so they are
# named here rather than left unbounded. Worst case adds at most
# BACKOFF_CEILING_SECONDS * (MAX_ATTEMPTS - 1) per iteration.
MAX_ATTEMPTS = 3
BACKOFF_INITIAL_SECONDS = 0.5
BACKOFF_CEILING_SECONDS = 4.0

#: The one temperature value that means "send no temperature at all" (build-and-test
#: loop-back 1). The newest Claude models reject `inferenceConfig.temperature`
#: outright, so a run on one of them needs a way to SAY so rather than a fallback
#: that guesses: a guessed value would make the recorded temperature depend on a
#: provider's reply, and TC-5 compares the recorded strings.
TEMPERATURE_UNSET = "unset"

#: The decimal form a temperature may otherwise take. The runner's
#: `MODEL_TEMPERATURE_PATTERN` spells the same shape for the environment variable;
#: this copy is what lets the configuration refuse an unusable value at
#: CONSTRUCTION, for every caller, including one that never passed a preflight.
_TEMPERATURE_DECIMAL = re.compile(r"[0-9]+(\.[0-9]+)?")


class ModelAccessDenied(Exception):
    """Fatal. Credentials are present but refused."""


class ModelNotEnabled(Exception):
    """Fatal. The model is not enabled for this account and region."""


class ModelRequestRejected(Exception):
    """Fatal. Access was granted and the provider refused the REQUEST.

    Added by build-and-test loop-back 1: the live run was refused because it sent
    a parameter the model does not accept, which is not a model-access problem and
    must not be reported as one.
    """


class ModelThrottled(Exception):
    """Retryable with backoff."""


class ModelTimeout(Exception):
    """Retryable with backoff."""


_EXCEPTION_TO_ERROR_CLASS: dict[type[Exception], ModelErrorClass] = {
    ModelAccessDenied: ModelErrorClass.ACCESS_DENIED,
    ModelNotEnabled: ModelErrorClass.MODEL_NOT_ENABLED,
    ModelRequestRejected: ModelErrorClass.REQUEST_REJECTED,
    ModelThrottled: ModelErrorClass.THROTTLED,
    ModelTimeout: ModelErrorClass.TIMEOUT,
}


def classify(error: Exception) -> ModelErrorClass:
    """Map a raised exception to its recorded class.

    Returns an ENUM, never the exception. Only the enum crosses into message
    construction, which is what keeps `fatal_message` unable to leak.
    """
    return _EXCEPTION_TO_ERROR_CLASS.get(type(error), ModelErrorClass.OTHER)


_MODEL_FREE_ALTERNATIVE = "Or run the model-free command."

#: The advice each class gets, keyed by class and complete over the enum
#: (build-and-test loop-back 1, step 50). One message for every class told the
#: reader to configure model access when the provider had REFUSED the request,
#: which sent the diagnosis in the wrong direction. Every text is fixed, carries
#: nothing from the provider, and gives only the advice right for its own class.
#:
#: `access_denied` NAMES BOTH ITS CAUSES, credentials first (Phase 19, after live run
#: 6). The class covers an expired or unrecognised credential as well as a refused
#: one: `ExpiredTokenException`, `UnrecognizedClientException` and
#: `NoCredentialsError` all translate to it, and keep doing so, so no closed set
#: changes. Run 6's first attempt failed on an expired credential and was told to
#: configure model access, which sent the reader the wrong way, exactly as the one
#: message for every class did at loop-back 1. The advice is keyed by CLASS, the
#: governed harness composes it from the class alone, and `governed.py` is unchanged,
#: so one text names both remedies in the order to try them.
_FATAL_ADVICE: dict[ModelErrorClass, str] = {
    ModelErrorClass.ACCESS_DENIED: (
        "Check that your AWS credentials are current, then that model access is "
        "enabled for that model in that region."
    ),
    ModelErrorClass.MODEL_NOT_ENABLED: (
        "Configure model access for that model in that region."
    ),
    ModelErrorClass.REQUEST_REJECTED: (
        "The provider rejected the request for that model and region. Check the "
        "model's parameters; a model that does not accept a temperature needs "
        "MEANINGGATE_MODEL_TEMPERATURE=unset."
    ),
    ModelErrorClass.THROTTLED: (
        "The provider would not serve the request, after every retry. Try again later."
    ),
    ModelErrorClass.TIMEOUT: (
        "The provider did not respond in time, after every retry. Try again later."
    ),
    ModelErrorClass.OTHER: (
        "The cause is one this demo does not classify, so it has no specific "
        "remedy to offer."
    ),
}


def fatal_message(
    error_class: ModelErrorClass, model_identifier: str, region: str
) -> str:
    """Compose a fatal message (security-design D2).

    The caught exception is NOT a parameter. It cannot be interpolated because
    it is not in scope -- the same "unsafe value is unreachable" shape this
    project uses to confine SQL. A botocore exception's string form can carry
    request metadata, and this record is published (NFR12.4).

    The advice is per CLASS. A missing class raises `KeyError` here rather than
    silently falling back to another class's remedy, which is the defect
    build-and-test loop-back 1 found.
    """
    return (
        f"model call failed: {error_class.value} "
        f"(model={model_identifier}, region={region}). "
        f"{_FATAL_ADVICE[error_class]} {_MODEL_FREE_ALTERNATIVE}"
    )


class ModelTransport(Protocol):
    """The seam a test injects.

    Declared as a Protocol so this module does not import its provider at the
    call site, and so check 11 can prove retry accounting without a live call.
    A double injected by a test is NOT the forbidden production fallback: no
    branch here returns a substitute, and nothing reaches this seam on a real
    run except the real client.
    """

    def invoke(self, prompt: str, *, tools: tuple[str, ...]) -> dict[str, Any]:
        """Return the provider's raw response mapping, or raise."""
        ...


@dataclass(frozen=True, slots=True)
class ToolCall:
    """One tool invocation the model asked for.

    A transport record of the request. Enforcing that governed tool parameters
    are enumerated types belongs to the governed tool surface, not here.
    """

    tool_name: str
    arguments: tuple[tuple[str, str], ...]


@dataclass(frozen=True, slots=True)
class ModelResponse:
    """The return payload of one live call (C7)."""

    provider_request_identifier: str
    text: str
    tool_calls: tuple[ToolCall, ...]
    token_usage: int | None
    model_identifier: str
    temperature: str


@dataclass(frozen=True, slots=True)
class ModelInvocationConfiguration:
    """The ONE configuration. Both harnesses draw model and temperature here."""

    configuration_identifier: str
    model_identifier: str
    temperature: str  # decimal string or TEMPERATURE_UNSET, never a float (BR2.7)
    region: str
    max_tokens: int

    def __post_init__(self) -> None:
        """Refuse an unusable temperature HERE, where the configuration is made.

        Before build-and-test loop-back 1 an invalid value travelled as far as
        U6's wire, where `float(Decimal(...))` raised OUTSIDE the transport's
        `try`. There it was classified `other`, and the reader was told to
        configure model access - which sent the diagnosis in the wrong direction.
        """
        if self.temperature == TEMPERATURE_UNSET:
            return
        if _TEMPERATURE_DECIMAL.fullmatch(self.temperature) is None:
            raise ValueError(
                f"the temperature {self.temperature!r} is neither a decimal "
                f"string nor the literal {TEMPERATURE_UNSET!r}"
            )


@dataclass(frozen=True, slots=True)
class ModelInvocationOutcome:
    """The client's own record of one invocation, keyed by the provider's id."""

    provider_request_identifier: str
    configuration_identifier: str
    outcome_kind_is_error: bool
    response_text: str | None
    token_usage: int | None
    invocation_timestamp: str
    retry_attempts: int
    error_class: ModelErrorClass | None


class MissingProviderRequestIdentifier(Exception):
    """A response arrived without the provider's own request identifier.

    Fatal, and never papered over with a locally minted substitute: a local
    uuid4() would satisfy the distinctness invariant BR1.3 while the harness
    called the model once and reused the response twenty times (NFR6.3).
    """


#: The attribute `ModelClient.invoke` sets on every exception it raises. A named
#: constant, so the writer and the reader below cannot disagree on its spelling.
RETRY_ATTEMPTS_ATTRIBUTE = "retry_attempts"


def _attach_retry_attempts(error: BaseException, retry_attempts: int) -> None:
    """Attach the visible retry count to the ORIGINAL exception, in place."""
    setattr(error, RETRY_ATTEMPTS_ATTRIBUTE, retry_attempts)


def retry_attempts_of(error: BaseException) -> int | None:
    """The retries that happened before `error` was raised by `invoke`.

    `None` means the exception did not come from `ModelClient.invoke`, and the
    caller must not substitute a number for it: recording zero there would hide
    exactly the retries BR1.5 and the team rule require to be visible.
    """
    value = getattr(error, RETRY_ATTEMPTS_ATTRIBUTE, None)
    return value if isinstance(value, int) else None


class ModelClient:
    """One live call per `invoke`, with visible retries and no fallback."""

    def __init__(
        self,
        configuration: ModelInvocationConfiguration,
        transport_factory: Any = None,
        *,
        sleep: Any = time.sleep,
    ) -> None:
        """Nothing is constructed here (BR2.6).

        `transport_factory` is a zero-argument callable returning a
        `ModelTransport`. It is resolved lazily on first use; when omitted, the
        real boto3-backed transport is built.
        """
        self._configuration = configuration
        self._transport_factory = transport_factory
        self._transport: ModelTransport | None = None
        self._sleep = sleep
        # Retries observed on the most recent invoke, so the failure branch can
        # record them: BR2.2 requires retries to stay VISIBLE even when the
        # call ultimately failed.
        self._last_retry_attempts = 0

    @property
    def configuration(self) -> ModelInvocationConfiguration:
        return self._configuration

    def _resolve_transport(self) -> ModelTransport:
        if self._transport is None:
            if self._transport_factory is None:
                self._transport = _build_bedrock_transport(self._configuration)
            else:
                self._transport = self._transport_factory()
        return self._transport

    def invoke(
        self, prompt: str, *, tools: tuple[str, ...] = ()
    ) -> tuple[ModelResponse, int]:
        """W2. Returns the response and the retry count for this iteration.

        Model and temperature come from this client's single configuration; no
        caller supplies or overrides either (BR2.4) -- the signature does not
        permit it.

        Raises on failure. There is no third branch: this method returns a real
        provider response or it raises (BR2.3).

        EVERY EXCEPTION THIS METHOD RAISES CARRIES `retry_attempts`, the retries
        that actually happened before it (unit `harnesses`, `SD6`, human decision
        at its NFR-design review 2). The count is attached to the ORIGINAL
        exception, which is re-raised with its TYPE UNCHANGED. A wrapper type is
        not a compatible alternative: `classify` looks up the exact type, so a
        wrapper would turn every class into `OTHER` - fatal - and break every
        `pytest.raises(ModelThrottled)` in this unit's own suite. Read it with
        `retry_attempts_of`.
        """
        self._last_retry_attempts = 0
        try:
            transport = self._resolve_transport()
        except Exception as error:
            # No attempt was made, so zero is the true count, not a default.
            _attach_retry_attempts(error, 0)
            raise
        retry_attempts = 0
        delay = BACKOFF_INITIAL_SECONDS

        while True:
            try:
                raw = transport.invoke(prompt, tools=tools)
            except Exception as error:
                error_class = classify(error)
                retryable = error_class not in FATAL_ERROR_CLASSES
                if retryable and retry_attempts + 1 < MAX_ATTEMPTS:
                    retry_attempts += 1
                    self._last_retry_attempts = retry_attempts
                    self._sleep(delay)
                    delay = min(delay * 2, BACKOFF_CEILING_SECONDS)
                    continue
                _attach_retry_attempts(error, retry_attempts)
                raise
            self._last_retry_attempts = retry_attempts
            try:
                response = self._to_response(raw)
            except MissingProviderRequestIdentifier as error:
                # Raised outside the retry loop, after any retries it followed.
                _attach_retry_attempts(error, retry_attempts)
                raise
            return response, retry_attempts

    def _to_response(self, raw: dict[str, Any]) -> ModelResponse:
        identifier = raw.get("provider_request_identifier")
        if not identifier:
            raise MissingProviderRequestIdentifier(
                "the provider response carried no request identifier; refusing to "
                "mint a local substitute (NFR6.3, AC2.2.2)"
            )
        calls = tuple(
            ToolCall(
                tool_name=str(call["tool_name"]),
                arguments=tuple(
                    (str(k), str(v)) for k, v in dict(call.get("arguments", {})).items()
                ),
            )
            for call in raw.get("tool_calls", ())
        )
        return ModelResponse(
            provider_request_identifier=str(identifier),
            text=str(raw.get("text", "")),
            tool_calls=calls,
            token_usage=raw.get("token_usage"),
            model_identifier=self._configuration.model_identifier,
            temperature=self._configuration.temperature,
        )

    def retry_ceiling(self) -> int:
        return MAX_ATTEMPTS

    def invoke_and_record(
        self,
        prompt: str,
        *,
        store: RunRecordStore,
        header: RunRecord,
        iteration_identifier: str,
        harness_kind: HarnessKind,
        timestamp: str,
        authored_query_text: str | None = None,
        tools: tuple[str, ...] = (),
    ) -> ModelResponse:
        """W2 in full, including its failure branch.

        BOTH terminal branches reach the record (BR1.5): a failed call is
        appended as `outcome_kind=error` with its `error_class`, and only then
        re-raised. It is never dropped and never silently retried away.

        This matters more than it looks. Discarding failed iterations biases the
        distribution in the demo's favour, which is exactly the dishonesty VC-5
        and VC-7 exist to prevent. An earlier draft of this client raised
        without recording, which left BR1.5 with no implementation at all.

        A failed call still consumes a `provider_request_identifier` slot; when
        the provider gave us none, a synthetic error identifier is recorded so
        the iteration is visible. That identifier is prefixed `error:` so it can
        never be mistaken for a provider-issued one, and it is the only place
        this unit mints an identifier - permitted precisely because there is no
        answer being attributed to a live call.
        """
        try:
            response, retry_attempts = self.invoke(prompt, tools=tools)
        except Exception as error:
            error_class = classify(error)
            store.append_iteration(
                RunIteration(
                    iteration_identifier=iteration_identifier,
                    run_record_identifier=header.run_record_identifier,
                    harness_kind=harness_kind,
                    provider_request_identifier=f"error:{iteration_identifier}",
                    answer_value=None,
                    outcome_kind=OutcomeKind.ERROR,
                    model_identifier=self._configuration.model_identifier,
                    temperature=self._configuration.temperature,
                    invocation_timestamp=timestamp,
                    token_usage=None,
                    retry_attempts=self._last_retry_attempts,
                    error_class=error_class,
                    authored_query_text=authored_query_text,
                ),
                header,
            )
            raise

        store.append_iteration(
            RunIteration(
                iteration_identifier=iteration_identifier,
                run_record_identifier=header.run_record_identifier,
                harness_kind=harness_kind,
                provider_request_identifier=response.provider_request_identifier,
                answer_value=response.text,
                outcome_kind=OutcomeKind.ANSWERED,
                model_identifier=response.model_identifier,
                temperature=response.temperature,
                invocation_timestamp=timestamp,
                token_usage=response.token_usage,
                retry_attempts=retry_attempts,
                error_class=None,
                authored_query_text=authored_query_text,
            ),
            header,
        )
        return response


def _build_bedrock_transport(
    configuration: ModelInvocationConfiguration,
) -> ModelTransport:
    """Build the real transport. Imported lazily so import stays credential-free."""
    import boto3  # noqa: PLC0415 - deliberate: see BR2.6
    from botocore.config import Config  # noqa: PLC0415

    client = boto3.client(
        "bedrock-runtime",
        region_name=configuration.region,
        config=Config(retries=dict(BOTOCORE_RETRY_CONFIG)),
    )

    class _BedrockTransport:
        def invoke(self, prompt: str, *, tools: tuple[str, ...]) -> dict[str, Any]:
            raise NotImplementedError(
                "the Bedrock request/response mapping belongs to the harnesses "
                "unit (U6); foundations supplies the transport boundary only"
            )

        @property
        def client(self) -> Any:
            return client

    return _BedrockTransport()


def resolved_total_max_attempts(configuration: ModelInvocationConfiguration) -> int:
    """Inspect the CONSTRUCTED client's resolved retry setting.

    Asserted on the constructed client rather than on the requested config
    because the two differ: `max_attempts=0` resolves to
    `total_max_attempts=1`. Checking the request would pass against the wrong
    value, which is exactly the defect this project caught before shipping.
    """
    import boto3  # noqa: PLC0415
    from botocore.config import Config  # noqa: PLC0415

    client = boto3.client(
        "bedrock-runtime",
        region_name=configuration.region,
        config=Config(retries=dict(BOTOCORE_RETRY_CONFIG)),
    )
    total: int = client.meta.config.retries["total_max_attempts"]
    return total
