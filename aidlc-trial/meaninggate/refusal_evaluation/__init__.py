"""U7 - the refusal evaluation: the authored set, its scoring, and `C14`'s writer.

A LAZY PUBLIC SURFACE (PEP 562), the same pattern as the harnesses package. Importing
this package loads NO submodule, so importing one name never pulls in another's
dependencies. `__all__` IS A LITERAL, so the linter can resolve it; a drift guard
(`E27`) asserts it equals the export mapping.

This unit is a library that U9's opt-in scoring command calls once
(`score_evaluation_set`). It never imports the ungoverned harness or the transport
adapter, and nothing here runs at import.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

_EXPORTS: dict[str, str] = {
    "EVALUATION_SET": "questions",
    "ScoringOutcome": "scoring",
    "ScoringRefused": "scoring",
    "evaluation_set_identifier": "evaluation_set",
    "render_scoring_summary": "scoring",
    "score_evaluation_set": "scoring",
    "validate_evaluation_set": "evaluation_set",
}

__all__ = [
    "EVALUATION_SET",
    "ScoringOutcome",
    "ScoringRefused",
    "evaluation_set_identifier",
    "render_scoring_summary",
    "score_evaluation_set",
    "validate_evaluation_set",
]

if TYPE_CHECKING:  # pragma: no cover - type-only, never executed at run time
    from meaninggate.refusal_evaluation.evaluation_set import (
        evaluation_set_identifier,
        validate_evaluation_set,
    )
    from meaninggate.refusal_evaluation.questions import EVALUATION_SET
    from meaninggate.refusal_evaluation.scoring import (
        ScoringOutcome,
        ScoringRefused,
        render_scoring_summary,
        score_evaluation_set,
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
