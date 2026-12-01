"""U6 - the two harnesses: the ungoverned agent, the governed agent, and the egress.

A LAZY PUBLIC SURFACE (PEP 562). Importing this package loads NO submodule. That is a
correctness requirement, not an optimisation: importing any submodule executes this
file first, so eager re-exports would put BOTH harnesses and the transport adapter
into every importer's closure the instant anything imported one of them - and this
unit's defining property, checked by import-graph walks, is that the ungoverned
harness reaches nothing governed and that neither harness imports the adapter.
`synthetic_data`, `ontology` and `semantic_layer` each learned this; this unit
inherits it rather than rediscovering it.

`__all__` IS A LITERAL, so the linter can resolve it. A drift guard asserts it equals
the export mapping.

`DemonstrationRunner` is the only permitted importer of the ungoverned harness
(`ADR-011`). Its names are listed here because the runner is the caller; nothing
governed may resolve them.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

_EXPORTS: dict[str, str] = {
    # the one egress
    "BedrockConverseTransport": "transport",
    "CredentialSource": "transport",
    "ProviderCallFailed": "transport",
    "build_model_client": "transport",
    "resolve_credential_source": "transport",
    # the canonical question
    "CANONICAL_QUESTION": "question",
    # the iteration progress event (runner SD1 step 5)
    "IterationProgress": "progress",
    "IterationProgressCallback": "progress",
    # the ungoverned harness
    "UNGOVERNED_TOOL_DESCRIPTORS": "ungoverned",
    "UnconfinedConnectionRefused": "ungoverned",
    "UngovernedAnswer": "ungoverned",
    "UngovernedCapabilityLine": "ungoverned",
    "UngovernedQueryHarness": "ungoverned",
    "UngovernedRunAbandoned": "ungoverned",
    "UngovernedRunOutcome": "ungoverned",
    "UngovernedToolDescriptor": "ungoverned",
    # the governed harness (its vocabulary is re-exported through it)
    "GOVERNED_TOOL_DESCRIPTORS": "governed",
    "ORCHESTRATION_ENTRY_POINTS": "governed",
    "GovernedAnswer": "governed",
    "GovernedAnswerRejected": "governed",
    "GovernedCapabilityLine": "governed",
    "GovernedClaim": "governed",
    "GovernedCohort": "governed",
    "GovernedPolicyTopic": "governed",
    "GovernedRefusal": "governed",
    "GovernedRunFailed": "governed",
    "GovernedTurnCeilingExhausted": "governed",
    "GovernedTermBindings": "governed",
    "GovernedToolDescriptor": "governed",
    "GovernedToolHarness": "governed",
    "MetricListing": "governed",
    "bind_governed_terms": "governed",
}

__all__ = [
    "CANONICAL_QUESTION",
    "GOVERNED_TOOL_DESCRIPTORS",
    "ORCHESTRATION_ENTRY_POINTS",
    "UNGOVERNED_TOOL_DESCRIPTORS",
    "BedrockConverseTransport",
    "CredentialSource",
    "GovernedAnswer",
    "GovernedAnswerRejected",
    "GovernedCapabilityLine",
    "GovernedClaim",
    "GovernedCohort",
    "GovernedPolicyTopic",
    "GovernedRefusal",
    "GovernedRunFailed",
    "GovernedTermBindings",
    "GovernedToolDescriptor",
    "GovernedToolHarness",
    "GovernedTurnCeilingExhausted",
    "IterationProgress",
    "IterationProgressCallback",
    "MetricListing",
    "ProviderCallFailed",
    "UnconfinedConnectionRefused",
    "UngovernedAnswer",
    "UngovernedCapabilityLine",
    "UngovernedQueryHarness",
    "UngovernedRunAbandoned",
    "UngovernedRunOutcome",
    "UngovernedToolDescriptor",
    "bind_governed_terms",
    "build_model_client",
    "resolve_credential_source",
]

if TYPE_CHECKING:  # pragma: no cover - type-only, never executed at run time
    from meaninggate.harnesses.governed import (
        GOVERNED_TOOL_DESCRIPTORS,
        ORCHESTRATION_ENTRY_POINTS,
        GovernedAnswer,
        GovernedAnswerRejected,
        GovernedCapabilityLine,
        GovernedClaim,
        GovernedCohort,
        GovernedPolicyTopic,
        GovernedRefusal,
        GovernedRunFailed,
        GovernedTermBindings,
        GovernedToolDescriptor,
        GovernedToolHarness,
        GovernedTurnCeilingExhausted,
        MetricListing,
        bind_governed_terms,
    )
    from meaninggate.harnesses.progress import (
        IterationProgress,
        IterationProgressCallback,
    )
    from meaninggate.harnesses.question import CANONICAL_QUESTION
    from meaninggate.harnesses.transport import (
        BedrockConverseTransport,
        CredentialSource,
        ProviderCallFailed,
        build_model_client,
        resolve_credential_source,
    )
    from meaninggate.harnesses.ungoverned import (
        UNGOVERNED_TOOL_DESCRIPTORS,
        UnconfinedConnectionRefused,
        UngovernedAnswer,
        UngovernedCapabilityLine,
        UngovernedQueryHarness,
        UngovernedRunAbandoned,
        UngovernedRunOutcome,
        UngovernedToolDescriptor,
    )


def __getattr__(name: str) -> Any:
    """Resolve a public name by importing only the module that defines it."""
    module_name = _EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    module = import_module(f"{__name__}.{module_name}")
    return getattr(module, name)


def __dir__() -> list[str]:
    return sorted(__all__)
