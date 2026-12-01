"""Shared foundations: the run-record format, the model transport, the
output vocabulary.

Transport and format, never policy. Nothing here decides what a run MEANS -
that belongs to the verification unit - and nothing here knows which report
section it is rendering into.

This `__init__` carries only the package's public surface, never internal
wiring, per the affirmed file-organisation practice.
"""

from __future__ import annotations

from meaninggate.foundations.model_client import (
    MAX_ATTEMPTS,
    TEMPERATURE_UNSET,
    MissingProviderRequestIdentifier,
    ModelAccessDenied,
    ModelClient,
    ModelInvocationConfiguration,
    ModelInvocationOutcome,
    ModelNotEnabled,
    ModelRequestRejected,
    ModelResponse,
    ModelThrottled,
    ModelTimeout,
    ModelTransport,
    ToolCall,
    classify,
    fatal_message,
)
from meaninggate.foundations.output_vocabulary import (
    CheckState,
    OutputToken,
    TerminalCapabilityProfile,
    derive_check_state,
    neutralise,
    render_comparison_table,
    render_histogram,
    render_summary_statistics,
    render_token,
    render_undefined,
    render_untrusted,
    resolve_terminal_capability,
)
from meaninggate.foundations.run_record import (
    CommandName,
    DuplicateProviderRequestIdentifier,
    HarnessKind,
    ModelErrorClass,
    OutcomeKind,
    ReadRunRecord,
    RunCompletion,
    RunIteration,
    RunRecord,
    RunRecordError,
    RunRecordMalformed,
    RunRecordNotFound,
    RunRecordStore,
    RunRecordVersionMismatch,
    completed_run_invariant_errors,
)

__all__: list[str] = [
    # run record
    "CommandName",
    "DuplicateProviderRequestIdentifier",
    "HarnessKind",
    "ModelErrorClass",
    "OutcomeKind",
    "ReadRunRecord",
    "RunCompletion",
    "RunIteration",
    "RunRecord",
    "RunRecordError",
    "RunRecordMalformed",
    "RunRecordNotFound",
    "RunRecordStore",
    "RunRecordVersionMismatch",
    "completed_run_invariant_errors",
    # model client
    "MAX_ATTEMPTS",
    "TEMPERATURE_UNSET",
    "MissingProviderRequestIdentifier",
    "ModelAccessDenied",
    "ModelClient",
    "ModelInvocationConfiguration",
    "ModelInvocationOutcome",
    "ModelNotEnabled",
    "ModelRequestRejected",
    "ModelResponse",
    "ModelThrottled",
    "ModelTimeout",
    "ModelTransport",
    "ToolCall",
    "classify",
    "fatal_message",
    # output vocabulary
    "CheckState",
    "OutputToken",
    "TerminalCapabilityProfile",
    "derive_check_state",
    "neutralise",
    "render_comparison_table",
    "render_histogram",
    "render_summary_statistics",
    "render_token",
    "render_undefined",
    "render_untrusted",
    "resolve_terminal_capability",
]
