"""The Bedrock transport adapter: the body of U2's `ModelTransport` (`SD1`).

THIS IS THE PROJECT'S ONLY EGRESS BODY. U2 owns the model-call CONTRACT (`C7`) and
the retry loop; its own live transport raises `NotImplementedError` saying the
request/response mapping belongs here. So this module is where a reader looks for
what actually goes on the wire, and it is reached by nothing but `ModelClient`,
through U2's `transport_factory` seam. Neither harness imports it (check 63).

THREE RESPONSIBILITIES MOVE HERE WITH THE FACTORY, because a `transport_factory`
bypasses U2's `_build_bedrock_transport` entirely:

1.  ONE CONFIGURATION, NOT TWO. `ModelTransport.invoke` carries only the prompt and
    the tools, so the model identifier, the temperature and the token ceiling are
    put on the wire here - read from the SAME `ModelInvocationConfiguration`
    instance the client holds. `build_model_client` is the one exported
    constructor and it closes the factory over that instance, so the runner cannot
    pair a client with an adapter built from a copy. Checks 10 and 11.
2.  RETRIES STAY VISIBLE. The boto3 client is built with U2's
    `BOTOCORE_RETRY_CONFIG`, which resolves to exactly one attempt, and is exposed
    through `client` so check 12 can read what is actually in force. A default
    client would retry silently inside one call, and U2's `retry_attempts` would
    under-report.
3.  PROVIDER ERRORS ARE TRANSLATED, WITH NO PROVIDER TEXT. U2's `classify` knows
    only its own four exception types; an untranslated botocore throttle is `OTHER`,
    which is FATAL, so the first throttle would abandon a live run. The translated
    exception carries fixed text only and is raised `from None`: raised inside the
    `except` without it, the provider exception rides on `__context__` and its
    message - which can carry request metadata - appears in the formatted
    traceback. Checks 13 and 14.

IT LOGS NOTHING AND PRINTS NOTHING (`NFR12.3`, check 15): this is the one module
where a credential, a region and the full prompt meet. It constructs nothing at
import (`SD7`, check 16): boto3 is imported and the client built only when U2
first resolves the transport, and credentials resolve at call time inside boto3.

TOOL SCHEMAS TRAVEL INSIDE `tools: tuple[str, ...]`. U2's protocol has no schema
parameter, so each element is a JSON-encoded tool specification - name,
description and each parameter's legal values - which this adapter decodes into
Bedrock's `toolConfig`. It needs no tool table of its own, which is why it imports
neither harness. Because the enumerated values travel in the specification, the
governed model is shown them, which lowers how often `BR4.6` must reject.

EACH CALL IS STATELESS. A harness renders its whole conversation so far into the
single prompt string on every round trip; this adapter sends it as one user
message. No message history is kept here.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from meaninggate.foundations.model_client import (
    BOTOCORE_RETRY_CONFIG,
    TEMPERATURE_UNSET,
    ModelAccessDenied,
    ModelClient,
    ModelInvocationConfiguration,
    ModelNotEnabled,
    ModelRequestRejected,
    ModelThrottled,
    ModelTimeout,
    ModelTransport,
)

#: `SD1`'s translation table, by provider error code. Codes absent here are OTHER.
THROTTLED_ERROR_CODES: frozenset[str] = frozenset(
    {
        "ThrottlingException",
        "ServiceUnavailableException",
        "ModelNotReadyException",
        "ServiceQuotaExceededException",
        "InternalServerException",
    }
)
TIMEOUT_ERROR_CODES: frozenset[str] = frozenset({"ModelTimeoutException"})
ACCESS_DENIED_ERROR_CODES: frozenset[str] = frozenset(
    {"AccessDeniedException", "UnrecognizedClientException", "ExpiredTokenException"}
)
MODEL_NOT_ENABLED_ERROR_CODES: frozenset[str] = frozenset({"ResourceNotFoundException"})
#: Build-and-test loop-back 1: the provider answers `ValidationException` when it
#: accepts the credential and refuses the REQUEST - the newest Claude models answer
#: it for a request carrying a temperature. Untranslated it fell through to `other`,
#: whose advice was to configure model access, which was wrong.
REQUEST_REJECTED_ERROR_CODES: frozenset[str] = frozenset({"ValidationException"})

#: The botocore failures that are not `ClientError`s. Each name is resolved to the
#: imported botocore class and matched with `isinstance`, so a subclass is covered.
TIMEOUT_EXCEPTION_NAMES: tuple[str, ...] = (
    "ReadTimeoutError",
    "ConnectTimeoutError",
    "EndpointConnectionError",
    "ConnectionClosedError",
)
ACCESS_DENIED_EXCEPTION_NAMES: tuple[str, ...] = ("NoCredentialsError",)

#: The fixed texts a translated exception carries. No provider text, ever.
_THROTTLED_TEXT = "the model provider throttled or could not serve the request"
_TIMEOUT_TEXT = "the model provider did not respond in time"
_ACCESS_DENIED_TEXT = "the model provider refused access"
_MODEL_NOT_ENABLED_TEXT = "the model is not available to this account and region"
_REQUEST_REJECTED_TEXT = "the model provider rejected the request"
_OTHER_TEXT = "the model provider call failed"


class ProviderCallFailed(Exception):
    """A provider failure outside `SD1`'s table. U2 classifies it `OTHER`: fatal."""


class ToolSpecificationError(Exception):
    """A tool specification handed to the adapter is not the agreed JSON shape.

    A programming error in a harness, raised before anything leaves the machine.
    """


def _translate(error: Exception) -> Exception:
    """Map a botocore failure onto U2's classes, carrying no provider text."""
    from botocore import exceptions as botocore_exceptions

    if isinstance(error, botocore_exceptions.ClientError):
        code = str(error.response.get("Error", {}).get("Code", ""))
        if code in THROTTLED_ERROR_CODES:
            return ModelThrottled(_THROTTLED_TEXT)
        if code in TIMEOUT_ERROR_CODES:
            return ModelTimeout(_TIMEOUT_TEXT)
        if code in ACCESS_DENIED_ERROR_CODES:
            return ModelAccessDenied(_ACCESS_DENIED_TEXT)
        if code in MODEL_NOT_ENABLED_ERROR_CODES:
            return ModelNotEnabled(_MODEL_NOT_ENABLED_TEXT)
        if code in REQUEST_REJECTED_ERROR_CODES:
            return ModelRequestRejected(_REQUEST_REJECTED_TEXT)
        return ProviderCallFailed(_OTHER_TEXT)
    timeout_classes = tuple(
        getattr(botocore_exceptions, name) for name in TIMEOUT_EXCEPTION_NAMES
    )
    if isinstance(error, timeout_classes):
        return ModelTimeout(_TIMEOUT_TEXT)
    denied_classes = tuple(
        getattr(botocore_exceptions, name) for name in ACCESS_DENIED_EXCEPTION_NAMES
    )
    if isinstance(error, denied_classes):
        return ModelAccessDenied(_ACCESS_DENIED_TEXT)
    return ProviderCallFailed(_OTHER_TEXT)


def _decode_tool_specification(encoded: str) -> dict[str, Any]:
    """One harness tool specification, as Bedrock's `toolSpec`."""
    try:
        specification = json.loads(encoded)
        name = specification["name"]
        description = specification["description"]
        parameters = specification.get("parameters", {})
        required = specification.get("required", [])
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise ToolSpecificationError(
            f"a tool specification is not the agreed JSON shape: {error}"
        ) from error
    properties = {
        parameter_name: {
            "type": "string",
            "description": str(parameter.get("description", "")),
            **({"enum": list(parameter["enum"])} if "enum" in parameter else {}),
        }
        for parameter_name, parameter in parameters.items()
    }
    return {
        "toolSpec": {
            "name": str(name),
            "description": str(description),
            "inputSchema": {
                "json": {
                    "type": "object",
                    "properties": properties,
                    "required": list(required),
                }
            },
        }
    }


def _to_raw_response(response: dict[str, Any]) -> dict[str, Any]:
    """The Converse response as the raw mapping U2's `_to_response` reads.

    The request identifier is READ from the response metadata, never generated
    (`NFR2.5`). When it is absent the mapping carries none, and U2 refuses the
    response rather than minting a substitute.
    """
    metadata = response.get("ResponseMetadata", {}) or {}
    content = ((response.get("output") or {}).get("message") or {}).get("content", [])
    text = "".join(str(block["text"]) for block in content if "text" in block)
    tool_calls = [
        {
            "tool_name": str(block["toolUse"].get("name", "")),
            "arguments": dict(block["toolUse"].get("input") or {}),
        }
        for block in content
        if "toolUse" in block
    ]
    usage = response.get("usage") or {}
    return {
        "provider_request_identifier": metadata.get("RequestId"),
        "text": text,
        "tool_calls": tool_calls,
        "token_usage": usage.get("totalTokens"),
    }


class BedrockConverseTransport:
    """Implements U2's `ModelTransport` over Bedrock's Converse API."""

    def __init__(
        self, configuration: ModelInvocationConfiguration, client: Any
    ) -> None:
        self._configuration = configuration
        self._client = client

    @classmethod
    def from_configuration(
        cls, configuration: ModelInvocationConfiguration
    ) -> BedrockConverseTransport:
        """Build the boto3 client with U2's retry configuration. Called lazily."""
        import boto3
        from botocore.config import Config

        client = boto3.client(
            "bedrock-runtime",
            region_name=configuration.region,
            config=Config(retries=dict(BOTOCORE_RETRY_CONFIG)),
        )
        return cls(configuration, client)

    @property
    def client(self) -> Any:
        """The boto3 client actually in use, so its retries can be read (check 12)."""
        return self._client

    @property
    def configuration(self) -> ModelInvocationConfiguration:
        return self._configuration

    def build_request(self, prompt: str, tools: tuple[str, ...]) -> dict[str, Any]:
        """The wire request. Model, temperature and ceiling from ONE configuration."""
        inference_config: dict[str, Any] = {
            "maxTokens": self._configuration.max_tokens,
        }
        if self._configuration.temperature != TEMPERATURE_UNSET:
            # A float on the WIRE only; the configuration and every persisted
            # record keep the decimal string.
            inference_config["temperature"] = float(
                Decimal(self._configuration.temperature)
            )
        # `TEMPERATURE_UNSET` sends NO temperature key (build-and-test loop-back 1):
        # the newest Claude models reject the parameter outright. The ceiling stays.
        request: dict[str, Any] = {
            "modelId": self._configuration.model_identifier,
            "messages": [{"role": "user", "content": [{"text": prompt}]}],
            "inferenceConfig": inference_config,
        }
        if tools:
            request["toolConfig"] = {
                "tools": [_decode_tool_specification(tool) for tool in tools]
            }
        return request

    def invoke(self, prompt: str, *, tools: tuple[str, ...]) -> dict[str, Any]:
        """One provider round trip. Returns U2's raw mapping, or raises translated."""
        from botocore.exceptions import BotoCoreError, ClientError

        request = self.build_request(prompt, tools)
        try:
            response = self._client.converse(**request)
        except (ClientError, BotoCoreError) as error:
            # `from None` is load-bearing: see the module docstring, point 3.
            raise _translate(error) from None
        return _to_raw_response(response)


def build_model_client(configuration: ModelInvocationConfiguration) -> ModelClient:
    """THE ONE EXPORTED CONSTRUCTOR: a client whose adapter shares its configuration.

    The factory closes over the SAME instance the client holds, so what is sent on
    the wire and what `_to_response` stamps into the record cannot diverge. Nothing
    is constructed here; the boto3 client is built on the first call.
    """

    def transport_factory() -> ModelTransport:
        return BedrockConverseTransport.from_configuration(configuration)

    return ModelClient(configuration, transport_factory=transport_factory)


#: `CredentialSource.unresolvable_because` when the chain resolves nothing.
NO_CREDENTIAL_SOURCE = "no credential source resolved through the standard AWS chain"


@dataclass(frozen=True, slots=True)
class CredentialSource:
    """Whether the standard AWS chain resolves, and how. Carries NO credential.

    Exactly one of `method` (botocore's own name for the source, for example `env`)
    and `unresolvable_because` is set. `error_class_name` names a botocore failure by
    its class only, so no exception message - which can carry a profile name or a
    path - reaches the runner's output (unit runner `SD10`, `NFR12.2`).
    """

    method: str | None
    unresolvable_because: str | None
    error_class_name: str | None = None

    def __post_init__(self) -> None:
        if (self.method is None) == (self.unresolvable_because is None):
            raise ValueError("exactly one of method and unresolvable_because is set")


def resolve_credential_source(region: str) -> CredentialSource:
    """The runner's preflight (unit runner `SD1` step 4, `BR1.6`, `NFR8.3`).

    Resolves the standard chain through a boto3 SESSION and constructs NO client, so
    no model is called and nothing leaves the machine except what botocore's own
    providers do - instance metadata among them, which is why every test of this
    function runs with `AWS_EC2_METADATA_DISABLED=true`. boto3 is imported here, not
    at module level, so importing this module still constructs nothing (check 16).
    """
    import boto3
    from botocore.exceptions import BotoCoreError

    try:
        credentials = boto3.session.Session(region_name=region).get_credentials()
    except BotoCoreError as error:
        name = type(error).__name__
        return CredentialSource(
            method=None,
            unresolvable_because=f"the AWS credential chain raised {name}",
            error_class_name=name,
        )
    if credentials is None:
        return CredentialSource(method=None, unresolvable_because=NO_CREDENTIAL_SOURCE)
    return CredentialSource(method=str(credentials.method), unresolvable_because=None)
