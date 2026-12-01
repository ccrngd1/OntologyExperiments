"""U8 - the self-verification suite's runtime: the checks U9 runs once per run.

U9 hands `verify_full_run` or `verify_model_free` one `VerificationRequest` and gets
back one `C15` `VerificationReport`: every row in catalogue order, the ungoverned
distribution, and the thesis outcome. No public callable here returns a single
ungoverned run, or a single answer, as the result (`NFR7.6`).

THE RE-EXPORTS ARE LAZY (PEP 562), for the same reason as every other package in
`meaninggate`: importing any submodule executes this file first, so an eager import
here would pull every verification module into the import closure of each one of
them. `__getattr__` imports only the submodule that defines the name asked for.

`__all__` is a literal list, so a reader and a static tool see the surface without
executing anything, and a drift guard below refuses an `__all__` that disagrees with
the export mapping. This file never imports a submodule eagerly, and it names no
module that is run rather than imported.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover - type checkers resolve these statically
    from meaninggate.verification.catalogue import CheckIdentifier, ThesisOutcome
    from meaninggate.verification.distribution import DistributionObservation
    from meaninggate.verification.evaluation_results import (
        FIXTURE_IDENTIFIER_PREFIX,
        EvaluationResults,
        EvaluationResultsMalformed,
        read_evaluation_results,
    )
    from meaninggate.verification.provenance import ClaimProvenance, ClaimSetSignature
    from meaninggate.verification.reference_output import (
        PINNED_REFERENCE_OUTPUT,
        PinnedReferenceOutput,
    )
    from meaninggate.verification.reference_shape import SpreadReading, read_spread
    from meaninggate.verification.report import (
        CheckResult,
        CheckResultRefused,
        VerificationReport,
    )
    from meaninggate.verification.request import (
        GovernedAnswerView,
        GovernedClaimPathHandles,
        GovernedClaimView,
        VerificationRequest,
    )
    from meaninggate.verification.verifier import verify_full_run, verify_model_free

# Public name -> the submodule that defines it. A mapping rather than a chain of
# `if` statements, so a name can never resolve to the wrong module.
_EXPORTS: dict[str, str] = {
    "CheckIdentifier": "catalogue",
    "CheckResult": "report",
    "CheckResultRefused": "report",
    "ClaimProvenance": "provenance",
    "ClaimSetSignature": "provenance",
    "DistributionObservation": "distribution",
    "EvaluationResults": "evaluation_results",
    "EvaluationResultsMalformed": "evaluation_results",
    "FIXTURE_IDENTIFIER_PREFIX": "evaluation_results",
    "GovernedAnswerView": "request",
    "GovernedClaimPathHandles": "request",
    "GovernedClaimView": "request",
    "PINNED_REFERENCE_OUTPUT": "reference_output",
    "PinnedReferenceOutput": "reference_output",
    "SpreadReading": "reference_shape",
    "ThesisOutcome": "catalogue",
    "VerificationReport": "report",
    "VerificationRequest": "request",
    "read_evaluation_results": "evaluation_results",
    "read_spread": "reference_shape",
    "verify_full_run": "verifier",
    "verify_model_free": "verifier",
}


def __getattr__(name: str) -> Any:
    """Resolve a public name by importing only the submodule that defines it."""
    module_name = _EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    import importlib

    module = importlib.import_module(f"{__name__}.{module_name}")
    return getattr(module, name)


def __dir__() -> list[str]:
    return sorted(_EXPORTS)


__all__ = [
    "CheckIdentifier",
    "CheckResult",
    "CheckResultRefused",
    "ClaimProvenance",
    "ClaimSetSignature",
    "DistributionObservation",
    "EvaluationResults",
    "EvaluationResultsMalformed",
    "FIXTURE_IDENTIFIER_PREFIX",
    "GovernedAnswerView",
    "GovernedClaimPathHandles",
    "GovernedClaimView",
    "PINNED_REFERENCE_OUTPUT",
    "PinnedReferenceOutput",
    "SpreadReading",
    "ThesisOutcome",
    "VerificationReport",
    "VerificationRequest",
    "read_evaluation_results",
    "read_spread",
    "verify_full_run",
    "verify_model_free",
]

# Drift guard: the literal surface and the export mapping name the same set.
if sorted(__all__) != sorted(_EXPORTS):
    raise ImportError(
        f"{__name__}.__all__ {sorted(__all__)} disagrees with its export mapping "
        f"{sorted(_EXPORTS)}"
    )
