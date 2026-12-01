"""Typed stops: the one tuple of `BR2.9`'s errors, and the block each prints (`SD6`).

A typed error stops the run where it is raised. No completion is appended, the
verifier is not called, and the error block and trailer print; the status is 1,
`could_not_complete`. Nothing is retried, caught to continue, turned into a row, or
replaced by an answer (`BR2.9`).

`typed_stage_errors()` builds its tuple when called, not at import, so the six-rate
command - which never reaches a harness - imports none unless one of its own stages
raises. A handler that uses it evaluates it only when an exception reaches it.

U4's gate reports its outcome as a value, not an exception, so a non-conformant world
or a validation error is raised here as `GateStopped`, naming what the gate said. The
gate call itself is never wrapped in a handler (`BR2.4`).
"""

from __future__ import annotations

from meaninggate.runner.composer.text import untrusted_inline, untrusted_lines
from meaninggate.runner.composer.views import ErrorBlockContent
from meaninggate.runner.refusals import MODEL_FREE_COMMAND, alternative_intro

REJECTED_PROSE_LABEL = "Rejected governed prose, not recorded, shown for diagnosis:"


class GateStopped(Exception):
    """U4's gate did not return `Conformant`: its shapes, or its validation error."""

    def __init__(self, cause: str, *, validation_error: bool) -> None:
        super().__init__(cause)
        self.cause = cause
        self.validation_error = validation_error


def typed_stage_errors() -> tuple[type[BaseException], ...]:
    """`BR2.9`'s classes, plus `GateStopped` for the gate's non-conformant outcomes."""
    from meaninggate.foundations.run_record import RunRecordError
    from meaninggate.harnesses.governed import (
        GovernedAnswerRejected,
        GovernedRunFailed,
        GovernedTurnCeilingExhausted,
    )
    from meaninggate.harnesses.ungoverned import UngovernedRunAbandoned
    from meaninggate.ontology.traversal import TraversalError
    from meaninggate.refusal_evaluation.evaluation_set import EvaluationSetInvalid
    from meaninggate.refusal_evaluation.scoring import ScoringRefused
    from meaninggate.semantic_layer.executor import ExecutionError
    from meaninggate.synthetic_data.manifest import ManifestError
    from meaninggate.synthetic_data.warehouse import WarehouseError
    from meaninggate.verification.evaluation_results import (
        EvaluationResultsMalformed,
    )

    return (
        ManifestError,
        WarehouseError,
        GateStopped,
        TraversalError,
        ExecutionError,
        GovernedRunFailed,
        GovernedAnswerRejected,
        GovernedTurnCeilingExhausted,
        UngovernedRunAbandoned,
        RunRecordError,
        ScoringRefused,
        EvaluationSetInvalid,
        EvaluationResultsMalformed,
    )


def error_block_for(error: BaseException, stage: str) -> ErrorBlockContent:
    """The cause and the stage; the model and region for a model failure (`BR10.4`)."""
    if isinstance(error, GateStopped):
        kind = (
            "a validation ERROR, not a semantic rejection"
            if error.validation_error
            else "a semantic rejection: the world violates the named shapes"
        )
        return ErrorBlockContent(
            cause=(
                f"the ontology gate stopped the run at {stage}: "
                f"{untrusted_inline(error.cause)}. This is {kind}."
            ),
            remedy_lines=(
                "No conclusion about this world is available from this run.",
            ),
        )
    from meaninggate.harnesses.governed import (
        GovernedAnswerRejected,
        GovernedRunFailed,
    )
    from meaninggate.harnesses.ungoverned import UngovernedRunAbandoned

    if isinstance(error, GovernedAnswerRejected):
        return ErrorBlockContent(
            cause=(
                f"the governed answer was rejected at {stage} by output check "
                f"{error.check}: {untrusted_inline(error.detail)}"
            ),
            remedy_lines=(
                "The rejected answer was recorded as an error iteration, without its "
                "prose. No verification was run.",
            ),
            diagnostic_label=REJECTED_PROSE_LABEL,
            diagnostic_lines=untrusted_lines(error.prose, indent=4),
        )
    if isinstance(error, GovernedRunFailed | UngovernedRunAbandoned):
        return ErrorBlockContent(
            cause=f"{stage} stopped. {untrusted_inline(str(error))}",
            remedy_lines=(
                "The failed call was recorded as an error iteration, and the run "
                "record ends without a completion: that is the record that the run "
                "stopped.",
            ),
            alternative_intro=alternative_intro(),
            alternative_command=MODEL_FREE_COMMAND,
        )
    return ErrorBlockContent(
        cause=(
            f"{stage} stopped with {type(error).__name__}: "
            f"{untrusted_inline(str(error))}"
        ),
        remedy_lines=("No completion was appended and no verification was run.",),
    )
