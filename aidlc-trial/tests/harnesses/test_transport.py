"""Checks 10-17: the egress adapter (`B1`, `SD1`). Checks 10-14 carry repair N1.

Tested against botocore's `Stubber` and the client's own event hooks on the
ADAPTER'S EXPOSED CLIENT - never a hand-written fake boto3. No credentials, no
network, no spend: a stubbed call short-circuits before signing.
"""

from __future__ import annotations

import ast
import dataclasses
import importlib.metadata
import json
import re
import subprocess
import sys
import traceback
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from meaninggate.foundations.model_client import (
    ModelAccessDenied,
    ModelClient,
    ModelInvocationConfiguration,
    ModelNotEnabled,
    ModelRequestRejected,
    ModelThrottled,
    ModelTimeout,
    classify,
)
from meaninggate.foundations.run_record import ModelErrorClass
from meaninggate.harnesses import transport as transport_module
from meaninggate.harnesses.transport import (
    BedrockConverseTransport,
    ProviderCallFailed,
    build_model_client,
)
from tests.harnesses._support import (
    CONFIGURATION,
    PLANTED_MODULE_LEVEL_CLIENT,
    PLANTED_PRINT_IN_ADAPTER,
    PLANTED_UNPINNED_IMPORT,
    REPO_ROOT,
    UNIT_ROOT,
    dotted,
    parse,
    parse_source,
    unit_module_paths,
)

TRANSPORT_PATH = UNIT_ROOT / "transport.py"

CONVERSE_RESPONSE: dict[str, Any] = {
    "output": {"message": {"role": "assistant", "content": [{"text": "12.8%"}]}},
    "stopReason": "end_turn",
    "usage": {"inputTokens": 5, "outputTokens": 7, "totalTokens": 12},
    "metrics": {"latencyMs": 1},
    "ResponseMetadata": {"RequestId": "req-wire-1"},
}


def _resolved_adapter(client: ModelClient) -> BedrockConverseTransport:
    """The adapter the client actually uses, via U2's lazy resolution.

    `_resolve_transport` is U2's private seam; calling it here is what lets the
    test inspect the wiring the runner gets from `build_model_client`, rather than
    an adapter the test assembled itself.
    """
    adapter = client._resolve_transport()
    assert isinstance(adapter, BedrockConverseTransport)
    return adapter


def _capture_wire(adapter: BedrockConverseTransport) -> list[dict[str, Any]]:
    """Record every outgoing Converse request's parameters on the REAL client."""
    captured: list[dict[str, Any]] = []

    def capture(params: dict[str, Any], **_: Any) -> None:
        captured.extend([dict(params)])

    adapter.client.meta.events.register(
        "provide-client-params.bedrock-runtime.Converse", capture
    )
    return captured


def _stub(adapter: BedrockConverseTransport) -> Any:
    from botocore.stub import Stubber

    stubber = Stubber(adapter.client)
    stubber.activate()
    return stubber


def wire_mismatches(
    wire: dict[str, Any], configuration: ModelInvocationConfiguration
) -> list[str]:
    """What was SENT versus what the client RECORDS. Empty means they agree."""
    problems: list[str] = []
    if wire.get("modelId") != configuration.model_identifier:
        problems += [
            f"model sent {wire.get('modelId')!r}, recorded "
            f"{configuration.model_identifier!r}"
        ]
    sent = Decimal(str(wire.get("inferenceConfig", {}).get("temperature")))
    if sent != Decimal(configuration.temperature):
        problems += [f"temperature sent {sent}, recorded {configuration.temperature}"]
    return problems


# --- check 10 (N1) -------------------------------------------------------------


def test_wire_model_and_temperature_equal_the_client_configuration() -> None:
    client = build_model_client(CONFIGURATION)
    adapter = _resolved_adapter(client)
    captured = _capture_wire(adapter)
    stubber = _stub(adapter)
    stubber.add_response("converse", CONVERSE_RESPONSE)

    response, retries = client.invoke("question", tools=())

    assert len(captured) == 1, "the outgoing request was not captured"
    assert wire_mismatches(captured[0], client.configuration) == []
    # The record stamps the client's configuration: equal to the wire, per above.
    assert response.model_identifier == client.configuration.model_identifier
    assert response.provider_request_identifier == "req-wire-1"
    assert response.token_usage == 12
    assert retries == 0


# --- check 11 (N1): the control for 10 -------------------------------------------


def test_an_adapter_built_from_another_configuration_is_detected() -> None:
    other = dataclasses.replace(CONFIGURATION, temperature="0.2")
    mismatched = BedrockConverseTransport.from_configuration(other)
    # Paired by hand, BYPASSING the exported constructor - the wiring defect.
    client = ModelClient(
        CONFIGURATION, transport_factory=lambda: mismatched, sleep=lambda _: None
    )
    captured = _capture_wire(mismatched)
    stubber = _stub(mismatched)
    stubber.add_response("converse", CONVERSE_RESPONSE)

    response, _ = client.invoke("question", tools=())

    problems = wire_mismatches(captured[0], client.configuration)
    assert problems == ["temperature sent 0.2, recorded 0.7"]
    # Without check 10's wire capture this defect is invisible: the record still
    # says 0.7, because U2 stamps the client's configuration, not the wire's.
    assert response.temperature == "0.7"


# --- check 12 (N1) ----------------------------------------------------------------

SINGLE_ATTEMPT = {"mode": "standard", "total_max_attempts": 1}


def retries_are_single_attempt(retries: dict[str, Any]) -> bool:
    """EXACT equality. A missing key is never defaulted to 1."""
    return retries == SINGLE_ATTEMPT


def test_adapter_client_makes_exactly_one_attempt() -> None:
    import boto3
    from botocore.config import Config

    adapter = _resolved_adapter(build_model_client(CONFIGURATION))
    assert retries_are_single_attempt(adapter.client.meta.config.retries)

    default = boto3.client("bedrock-runtime", region_name="us-east-1")
    one = boto3.client(
        "bedrock-runtime",
        region_name="us-east-1",
        config=Config(retries={"max_attempts": 1}),
    )
    assert default.meta.config.retries == {"mode": "legacy"}
    assert one.meta.config.retries["total_max_attempts"] == 2
    assert not retries_are_single_attempt(default.meta.config.retries)
    assert not retries_are_single_attempt(one.meta.config.retries)
    # The trap the exact equality avoids: defaulting the missing key passes the
    # very client this check exists to reject.
    assert default.meta.config.retries.get("total_max_attempts", 1) == 1


# --- checks 13 and 14 (N1) --------------------------------------------------------


def _raise_on_call(adapter: BedrockConverseTransport, error: Exception) -> None:
    """Make the REAL client raise `error` from its call pipeline."""

    def boom(**_: Any) -> None:
        raise error

    adapter.client.meta.events.register("before-call.bedrock-runtime.Converse", boom)


#: `SD1`'s translation table (nfr-design/security-design.md), WRITTEN OUT HERE as an
#: independent literal. Iterating the implementation's own tables would make this
#: check compare the adapter with itself: review F1 deleted four codes from those
#: tables and the old form of this check still passed.
SD1_CLIENT_ERROR_ROWS: tuple[tuple[str, type[Exception]], ...] = (
    ("ThrottlingException", ModelThrottled),
    ("ServiceUnavailableException", ModelThrottled),
    ("ModelNotReadyException", ModelThrottled),
    ("ServiceQuotaExceededException", ModelThrottled),
    ("InternalServerException", ModelThrottled),
    ("ModelTimeoutException", ModelTimeout),
    ("AccessDeniedException", ModelAccessDenied),
    ("UnrecognizedClientException", ModelAccessDenied),
    ("ExpiredTokenException", ModelAccessDenied),
    ("ResourceNotFoundException", ModelNotEnabled),
    # Loop-back 1 step 50: `ValidationException` left the catch-all and became its
    # own fatal class. It is the code the newest Claude models answer with when a
    # request carries a parameter they reject, and "configure model access" was the
    # wrong advice for it.
    ("ValidationException", ModelRequestRejected),
    # "anything else": other, fatal. The catch-all needs a code of its own now.
    # This one is deliberately no provider's: the row asserts what happens to a
    # code the table does NOT name.
    ("AnExceptionTheTableDoesNotName", ProviderCallFailed),
)
#: `SD1`'s rows for botocore failures that are NOT `ClientError`s, by class name.
SD1_NON_CLIENT_ERROR_ROWS: tuple[tuple[str, type[Exception]], ...] = (
    ("ReadTimeoutError", ModelTimeout),
    ("ConnectTimeoutError", ModelTimeout),
    ("EndpointConnectionError", ModelTimeout),
    ("ConnectionClosedError", ModelTimeout),
    ("NoCredentialsError", ModelAccessDenied),
)


def test_every_provider_failure_is_translated() -> None:
    from botocore import exceptions as be

    expected_class = {
        ModelThrottled: ModelErrorClass.THROTTLED,
        ModelTimeout: ModelErrorClass.TIMEOUT,
        ModelAccessDenied: ModelErrorClass.ACCESS_DENIED,
        ModelNotEnabled: ModelErrorClass.MODEL_NOT_ENABLED,
        ModelRequestRejected: ModelErrorClass.REQUEST_REJECTED,
        ProviderCallFailed: ModelErrorClass.OTHER,
    }
    # 12, not 11: loop-back 1 step 50 split `ValidationException` out of the
    # catch-all, so the catch-all row carries an unnamed code of its own.
    assert len(SD1_CLIENT_ERROR_ROWS) == 12 and len(SD1_NON_CLIENT_ERROR_ROWS) == 5
    for code, expected in SD1_CLIENT_ERROR_ROWS:
        adapter = BedrockConverseTransport.from_configuration(CONFIGURATION)
        stubber = _stub(adapter)
        stubber.add_client_error(
            "converse", service_error_code=code, http_status_code=400
        )
        with pytest.raises(expected) as raised:
            adapter.invoke("question", tools=())
        assert classify(raised.value) is expected_class[expected], code

    for name, expected in SD1_NON_CLIENT_ERROR_ROWS:
        error_class = getattr(be, name)
        error = (
            error_class()
            if name == "NoCredentialsError"
            else error_class(endpoint_url="https://x")
        )
        assert not isinstance(error, be.ClientError), name
        adapter = BedrockConverseTransport.from_configuration(CONFIGURATION)
        _raise_on_call(adapter, error)
        with pytest.raises(expected) as raised:
            adapter.invoke("question", tools=())
        assert classify(raised.value) is expected_class[expected], name

    # Negative control: UNTRANSLATED, the throttle and its sibling are fatal OTHER.
    throttle = be.ClientError(
        {"Error": {"Code": "ThrottlingException", "Message": "x"}}, "Converse"
    )
    assert classify(throttle) is ModelErrorClass.OTHER
    assert classify(be.ReadTimeoutError(endpoint_url="https://x")) is (
        ModelErrorClass.OTHER
    )


PLANTED_SECRET = "AKIAPLANTEDSECRET00000"


def test_no_provider_text_survives_in_the_traceback() -> None:
    from botocore.exceptions import ClientError

    adapter = BedrockConverseTransport.from_configuration(CONFIGURATION)
    stubber = _stub(adapter)
    stubber.add_client_error(
        "converse",
        service_error_code="ThrottlingException",
        service_message=f"rate exceeded for key {PLANTED_SECRET}",
        http_status_code=429,
    )
    with pytest.raises(ModelThrottled) as raised:
        adapter.invoke("question", tools=())
    formatted = "".join(traceback.format_exception(raised.value))
    assert PLANTED_SECRET not in formatted
    assert PLANTED_SECRET not in str(raised.value)
    assert PLANTED_SECRET not in repr(raised.value)
    assert raised.value.__suppress_context__ is True

    # Negative control, measured: the SAME translation without `from None` leaks.
    stubber.add_client_error(
        "converse",
        service_error_code="ThrottlingException",
        service_message=f"rate exceeded for key {PLANTED_SECRET}",
        http_status_code=429,
    )
    try:
        try:
            adapter.client.converse(**adapter.build_request("question", ()))
        except ClientError as error:
            raise transport_module._translate(error)  # noqa: B904 - the defect
    except ModelThrottled as leaked:
        assert PLANTED_SECRET in "".join(traceback.format_exception(leaked))
    else:  # pragma: no cover - the stub always raises
        pytest.fail("the stubbed error was not raised")


# --- check 15 --------------------------------------------------------------------

FORBIDDEN_OUTPUT_MODULES = frozenset({"logging", "warnings"})
FORBIDDEN_OUTPUT_ATTRIBUTES = frozenset({"sys.stderr", "sys.stdout"})


def output_sites(tree: ast.AST) -> tuple[list[str], int]:
    """Every logging, printing or stream-writing site, and the nodes visited."""
    sites: list[str] = []
    visited = 0
    for node in ast.walk(tree):
        visited += 1
        if isinstance(node, ast.Import | ast.ImportFrom):
            modules = (
                [alias.name for alias in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
            )
            sites += [
                f"import {m}"
                for m in modules
                if m.split(".")[0] in FORBIDDEN_OUTPUT_MODULES
            ]
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id == "print":
                sites += [f"print at line {node.lineno}"]
        elif (
            isinstance(node, ast.Attribute)
            and dotted(node) in FORBIDDEN_OUTPUT_ATTRIBUTES
        ):
            sites += [f"{dotted(node)} at line {node.lineno}"]
    return sites, visited


def test_adapter_logs_and_prints_nothing() -> None:
    sites, visited = output_sites(parse(TRANSPORT_PATH))
    assert visited > 200, "the scan visited too little of the adapter to mean anything"
    assert sites == []
    planted, _ = output_sites(parse_source(PLANTED_PRINT_IN_ADAPTER))
    assert planted == ["print at line 3"]


# --- check 16 --------------------------------------------------------------------

POISONED_IMPORT = """
import sys
import boto3

def _refuse(*args, **kwargs):
    raise RuntimeError("POISONED: a client or session was constructed")

boto3.client = _refuse
boto3.Session = _refuse
for name in {modules!r}:
    __import__(name)
print("clean")
"""

REQUIRED_IMPORT_PURE_MODULES = (
    "meaninggate.harnesses.transport",
    "meaninggate.harnesses.ungoverned",
    "meaninggate.harnesses.governed",
)


def _run_poisoned(modules: list[str], extra_path: Path | None = None) -> Any:
    python_path = str(REPO_ROOT) + (f":{extra_path}" if extra_path else "")
    return subprocess.run(
        [sys.executable, "-c", POISONED_IMPORT.format(modules=modules)],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        env={
            "PATH": "/usr/bin:/bin",
            "PYTHONPATH": python_path,
            "PYTHONDONTWRITEBYTECODE": "1",
            "HOME": "/nonexistent",
            "AWS_CONFIG_FILE": "/nonexistent/config",
            "AWS_SHARED_CREDENTIALS_FILE": "/nonexistent/credentials",
            "AWS_EC2_METADATA_DISABLED": "true",
        },
        timeout=120,
        check=False,
    )


def test_importing_the_unit_constructs_no_client(tmp_path: Path) -> None:
    modules = sorted(
        f"meaninggate.harnesses.{path.stem}"
        for path in unit_module_paths()
        if path.stem != "__init__"
    )
    assert set(REQUIRED_IMPORT_PURE_MODULES) <= set(modules)
    completed = _run_poisoned(["meaninggate.harnesses", *modules])
    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.strip() == "clean"

    # The package surface is LAZY: importing it loads no submodule, and its literal
    # `__all__` cannot drift from the export mapping.
    lazy = _run_poisoned([])
    assert lazy.returncode == 0, lazy.stderr
    probe = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys, meaninggate.harnesses as h;"
            "print(sorted(m for m in sys.modules"
            " if m.startswith('meaninggate.harnesses.')))",
        ],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        env={
            "PATH": "/usr/bin:/bin",
            "PYTHONPATH": str(REPO_ROOT),
            "PYTHONDONTWRITEBYTECODE": "1",
        },
        timeout=120,
        check=False,
    )
    assert probe.returncode == 0, probe.stderr
    assert probe.stdout.strip() == "[]"
    import meaninggate.harnesses as package

    assert set(package.__all__) == set(package._EXPORTS)
    assert len(package.__all__) == len(set(package.__all__))
    for name in package.__all__:
        assert getattr(package, name) is not None

    # Negative control: a module that builds a client at import is caught.
    (tmp_path / "planted_client.py").write_text(PLANTED_MODULE_LEVEL_CLIENT)
    planted = _run_poisoned(["planted_client"], extra_path=tmp_path)
    assert planted.returncode != 0
    assert "POISONED" in planted.stderr


# --- check 17 --------------------------------------------------------------------


def _pinned_distributions() -> set[str]:
    pins = set()
    for line in (REPO_ROOT / "requirements.txt").read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        if "==" in line:
            pins.add(re.sub(r"[-_.]+", "-", line.split("==")[0]).lower())
    return pins


def unresolved_imports(tree: ast.AST) -> list[str]:
    """Top-level imports that are neither stdlib, `meaninggate`, nor pinned."""
    pinned = _pinned_distributions()
    distributions = importlib.metadata.packages_distributions()
    offenders: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            tops = [alias.name.split(".")[0] for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and not node.level:
            tops = [(node.module or "").split(".")[0]]
        else:
            continue
        for top in tops:
            if top in sys.stdlib_module_names or top in {"meaninggate", "__future__"}:
                continue
            owners = {
                re.sub(r"[-_.]+", "-", d).lower() for d in distributions.get(top, [])
            }
            if not owners or not owners <= pinned:
                offenders += [top]
    return offenders


def test_unit_adds_no_third_party_dependency() -> None:
    paths = unit_module_paths()
    assert paths, "no unit module found"
    third_party_seen = set()
    for path in paths:
        tree = parse(path)
        assert unresolved_imports(tree) == [], path.name
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                third_party_seen |= {a.name.split(".")[0] for a in node.names}
    # Non-vacuity: the adapter's lazy boto3 import was seen and resolved as pinned.
    assert "boto3" in third_party_seen
    assert unresolved_imports(parse_source(PLANTED_UNPINNED_IMPORT)) == ["pip"]


# --- R85 (unit runner SD1 step 4): the credential check ------------------------------

#: A `sitecustomize` that RECORDS every connect before refusing it. A guard that only
#: raised would be blind here: botocore swallows a refused instance-metadata
#: connect and returns None, which looks exactly like "no credentials" (runner
#: `SD6`, measured). Construction is not recorded, because urllib3's IPv6 probe
#: constructs a socket at import and never connects it.
RECORDING_CONNECT_GUARD = """
import os
import socket


def _record_then_refuse(self, address):
    with open(os.environ["MEANINGGATE_GUARD_REPORT"], "a", encoding="ascii") as report:
        report.write(f"connect {address!r}\\n")
    raise OSError("MEANINGGATE-CONNECT-GUARD")


socket.socket.connect = _record_then_refuse
socket.socket.connect_ex = _record_then_refuse
socket.create_connection = lambda address, *a, **k: _record_then_refuse(None, address)
"""

CREDENTIAL_PROBE = """
import json

from meaninggate.harnesses import resolve_credential_source

source = resolve_credential_source("us-east-1")
print(json.dumps([source.method, source.unresolvable_because, source.error_class_name]))
"""


def _credential_environment(tmp_path: Path, **extra: str) -> dict[str, str]:
    """Runner `SD6`'s environment, built from nothing, metadata disabled."""
    guard = tmp_path / "guard"
    guard.mkdir(exist_ok=True)
    (guard / "sitecustomize.py").write_text(RECORDING_CONNECT_GUARD, encoding="ascii")
    empty = tmp_path / "empty-aws-file"
    empty.write_text("", encoding="ascii")
    return {
        "PATH": "/usr/bin:/bin",
        "HOME": str(tmp_path),
        "PYTHONPATH": f"{guard}:{REPO_ROOT}",
        "PYTHONDONTWRITEBYTECODE": "1",
        "AWS_CONFIG_FILE": str(empty),
        "AWS_SHARED_CREDENTIALS_FILE": str(empty),
        "AWS_EC2_METADATA_DISABLED": "true",
        "MEANINGGATE_GUARD_REPORT": str(tmp_path / "guard-report.txt"),
        **extra,
    }


def _resolve_in_child(tmp_path: Path, **extra: str) -> tuple[list, str]:
    tmp_path.mkdir(parents=True, exist_ok=True)
    completed = subprocess.run(
        [sys.executable, "-B", "-c", CREDENTIAL_PROBE],
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env=_credential_environment(tmp_path, **extra),
        timeout=120,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    report = tmp_path / "guard-report.txt"
    recorded = report.read_text(encoding="ascii") if report.exists() else ""
    return json.loads(completed.stdout), recorded


def test_credential_source_resolves_without_a_client_or_a_connect(tmp_path) -> None:
    """R85 (runner `SD1` step 4, `NFR8.3`, `BR16.2`): a check that builds nothing.

    Under an environment built from nothing, with instance metadata disabled and a
    recording `connect`: the chain is unresolvable and no connect is recorded. The
    sentinel-key case is the control for "unresolvable": it resolves `env`, again
    with no connect. A missing `AWS_PROFILE` names `ProfileNotFound`, the class only.
    AST: the one handler names `BotoCoreError` and nothing broader.
    """
    from meaninggate.harnesses import CredentialSource, resolve_credential_source

    assert CredentialSource and resolve_credential_source

    nothing, recorded = _resolve_in_child(tmp_path / "nothing")
    assert nothing[0] is None and nothing[1] and nothing[2] is None
    assert recorded == ""

    key = "".join(("ASIA", "SENTINEL", "0" * 8))
    sentinel, recorded = _resolve_in_child(
        tmp_path / "sentinel",
        AWS_ACCESS_KEY_ID=key,
        AWS_SECRET_ACCESS_KEY="-".join(("sentinel", "secret", "value")),
    )
    assert sentinel == ["env", None, None]
    assert recorded == ""

    missing, recorded = _resolve_in_child(tmp_path / "profile", AWS_PROFILE="nosuch")
    assert missing[0] is None and missing[2] == "ProfileNotFound"
    assert "nosuch" not in json.dumps(missing), "the class only, never the message"
    assert recorded == ""

    tree = parse(TRANSPORT_PATH)
    (function,) = (
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef)
        and node.name == "resolve_credential_source"
    )
    handlers = [n for n in ast.walk(function) if isinstance(n, ast.ExceptHandler)]
    assert [dotted(h.type) for h in handlers if h.type is not None] == ["BotoCoreError"]
    assert all(h.type is not None for h in handlers)


# --- loop-back 1 step 49: an `unset` temperature sends no temperature key ------


def _inference_config(temperature: str) -> dict[str, Any]:
    """The `inferenceConfig` the adapter would send for this temperature.

    `build_request` touches no client, so the adapter is constructed directly
    with a sentinel: nothing is built and nothing leaves the machine.
    """
    configuration = dataclasses.replace(CONFIGURATION, temperature=temperature)
    adapter = BedrockConverseTransport(configuration, object())
    request = adapter.build_request("question", ())
    config: dict[str, Any] = request["inferenceConfig"]
    return config


def test_an_unset_temperature_sends_no_temperature_and_keeps_the_ceiling() -> None:
    """Loop-back 1 step 49. `TEMPERATURE_UNSET` omits the key from the wire.

    The newest Claude models answer `ValidationException: temperature is
    deprecated for this model`, so a run on one of them must be able to send no
    temperature at all. `maxTokens` is unaffected: it is the one ceiling both
    harnesses share (`TC-5`).

    Negative control: with `0.7` the key IS present and equals `0.7`. Without it,
    an adapter that never sent a temperature at all would pass.
    """
    from meaninggate.foundations.model_client import TEMPERATURE_UNSET

    unset = _inference_config(TEMPERATURE_UNSET)
    assert "temperature" not in unset
    assert unset["maxTokens"] == CONFIGURATION.max_tokens

    present = _inference_config("0.7")
    assert Decimal(str(present["temperature"])) == Decimal("0.7")
    assert present["maxTokens"] == CONFIGURATION.max_tokens


# --- Phase 19, plan step 171: the advice for an expired credential -------------------

#: The advice live run 6's first attempt should have had: it failed on an EXPIRED
#: credential and was told to configure model access. Written out as a literal here,
#: not read from U2's table, so this check does not compare U2 with itself.
EXPIRED_CREDENTIAL_ADVICE = (
    "Check that your AWS credentials are current, then that model access is "
    "enabled for that model in that region."
)


def _fatal_provider_refusal(code: str) -> tuple[Exception, int, str]:
    """The REAL adapter refuses with `code`, inside U2's client and retry loop.

    Returns what U2 raised, how many Converse attempts reached the wire, and the
    message `fatal_message` composes for it - which is what a harness shows.
    """
    from meaninggate.foundations.model_client import MAX_ATTEMPTS, fatal_message

    adapter = BedrockConverseTransport.from_configuration(CONFIGURATION)
    attempts = _capture_wire(adapter)  # one entry per Converse call made
    stubber = _stub(adapter)
    for _ in range(MAX_ATTEMPTS):  # enough for every attempt U2 could ever make
        stubber.add_client_error(
            "converse",
            service_error_code=code,
            service_message=f"denied for key {PLANTED_SECRET}",
            http_status_code=403,
        )
    client = ModelClient(
        CONFIGURATION, transport_factory=lambda: adapter, sleep=lambda _: None
    )
    with pytest.raises(ModelAccessDenied) as raised:
        client.invoke("question", tools=())
    message = fatal_message(
        classify(raised.value), CONFIGURATION.model_identifier, CONFIGURATION.region
    )
    return raised.value, len(attempts), message


def test_an_expired_credential_is_advised_to_check_the_credentials_first() -> None:
    """`ExpiredTokenException` KEEPS its class, `access_denied`; its advice names both.

    No closed set changes: the code stays in `ACCESS_DENIED_ERROR_CODES` and still
    translates to `ModelAccessDenied`. The fixed advice names the credential first,
    then model access, and carries no provider text (`NFR12`).
    """
    error, attempts, message = _fatal_provider_refusal("ExpiredTokenException")
    assert classify(error) is ModelErrorClass.ACCESS_DENIED
    assert "ExpiredTokenException" in transport_module.ACCESS_DENIED_ERROR_CODES
    assert attempts == 1, "a fatal class fails fast"
    assert message == (
        f"model call failed: access_denied (model={CONFIGURATION.model_identifier}, "
        f"region={CONFIGURATION.region}). {EXPIRED_CREDENTIAL_ADVICE} "
        "Or run the model-free command."
    )
    assert PLANTED_SECRET not in message and PLANTED_SECRET not in str(error)


def test_access_denied_keeps_its_class_its_fast_failure_and_its_message_shape() -> None:
    """`AccessDeniedException`'s behaviour is unchanged by step 171.

    Same class, fatal, one attempt, no provider text, and the same message as an
    expired credential: the advice is per CLASS, so a refused credential is now told
    to check its credentials first as well, then model access. Only the advice
    sentence moved, and it moved for every `access_denied` failure alike.
    Control: `model_not_enabled` keeps "Configure model access" unchanged.
    """
    from meaninggate.foundations.model_client import FATAL_ERROR_CLASSES, fatal_message

    error, attempts, message = _fatal_provider_refusal("AccessDeniedException")
    assert type(error) is ModelAccessDenied
    assert classify(error) is ModelErrorClass.ACCESS_DENIED
    assert ModelErrorClass.ACCESS_DENIED in FATAL_ERROR_CLASSES
    assert attempts == 1, "a fatal class fails fast"
    assert PLANTED_SECRET not in message and PLANTED_SECRET not in str(error)
    _, _, expired = _fatal_provider_refusal("ExpiredTokenException")
    assert message == expired
    not_enabled = fatal_message(
        ModelErrorClass.MODEL_NOT_ENABLED,
        CONFIGURATION.model_identifier,
        CONFIGURATION.region,
    )
    assert "Configure model access for that model in that region." in not_enabled
    assert EXPIRED_CREDENTIAL_ADVICE not in not_enabled
