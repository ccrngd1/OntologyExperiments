"""The three gate rows: U4's gate as a verification check (`BR3.1`-`BR3.3`).

Three small single-shape worlds and one small clean world are built through U3's
injector and materialised, and the gate runs once on each. Each shape is asserted
INDEPENDENTLY - non-conformant, naming exactly its own shape - because one combined
dirty world would pass a gate that detects one shape of three.

The branch is on `outcome_kind` only: never on the outcome's type, never inside a
`try`. A validation error is its own `FAIL` row and is never read as a semantic
rejection; the two gate rows are then `SKIPPED`. Anything the gate raises propagates.
U3's injector is permitted here: it builds the gate's fixture worlds, which are never
compared with the manifest (`BR1.2`).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from meaninggate.ontology.terms import OutcomeKind
from meaninggate.synthetic_data.records import ViolationShape
from meaninggate.verification.catalogue import CheckIdentifier
from meaninggate.verification.report import Finding, skipped

#: `AC3.3.4`'s small claim count for the gate's fixture worlds.
GATE_FIXTURE_CLAIM_COUNT = 300
VALIDATION_ERROR_SENTENCE = (
    "This is a validation ERROR, not a semantic rejection. No conclusion about the "
    "data is available from this run"
)
GATE_COULD_NOT_RUN = "the gate could not run"


class ValidationGate(Protocol):
    """U4's `SemanticValidationGate`, as this unit uses it."""

    def validate(self, instances: Any, outcome_identifier: str = ...) -> Any: ...


@dataclass(frozen=True, slots=True)
class GateFixtureWorlds:
    """The materialised clean world and one materialised world per shape."""

    clean: Any
    single_shape: tuple[tuple[ViolationShape, Any], ...]


def build_gate_fixture_worlds(
    seed: int, claim_count: int = GATE_FIXTURE_CLAIM_COUNT
) -> GateFixtureWorlds:
    """Four small worlds through U3's injector, each materialised by U4."""
    from meaninggate.ontology.materialise import materialise
    from meaninggate.synthetic_data.violations import ViolationInjector

    injector = ViolationInjector()
    clean = materialise(injector.clean_world(seed, claim_count=claim_count))
    shapes = tuple(
        (shape, materialise(world))
        for shape, (world, _) in zip(
            ViolationShape,
            injector.all_shapes(seed, claim_count=claim_count),
            strict=True,
        )
    )
    return GateFixtureWorlds(clean=clean, single_shape=shapes)


def _names(outcome: Any) -> tuple[str, ...]:
    return tuple(getattr(outcome, "violated_shape_names", ()))


def gate_findings(
    gate: ValidationGate, worlds: GateFixtureWorlds
) -> tuple[tuple[CheckIdentifier, Finding], ...]:
    """Run the gate four times and return the gate rows' findings, in order."""
    shape_outcomes = [
        (shape, gate.validate(graph, f"gate-{shape.value}"))
        for shape, graph in worlds.single_shape
    ]
    clean_outcome = gate.validate(worlds.clean, "gate-clean")
    outcomes: Sequence[tuple[str, Any]] = [
        (shape.value, outcome) for shape, outcome in shape_outcomes
    ] + [("clean", clean_outcome)]

    errors = [
        (label, outcome)
        for label, outcome in outcomes
        if outcome.outcome_kind is OutcomeKind.VALIDATION_ERROR
    ]
    if errors:
        details = [
            f"{label}: {getattr(outcome, 'error_cause', '')}"
            for label, outcome in errors
        ]
        details.append(VALIDATION_ERROR_SENTENCE)
        return (
            (
                CheckIdentifier.VALIDATION_GATE_COULD_NOT_RUN,
                Finding(
                    expected="the gate runs on every fixture world",
                    observed=f"{len(errors)} of 4 gate runs returned validation errors",
                    details=tuple(details),
                    differences=tuple(label for label, _ in errors),
                ),
            ),
            (
                CheckIdentifier.VALIDATION_GATE_REJECTS_EACH_SEEDED_VIOLATION,
                skipped(GATE_COULD_NOT_RUN),
            ),
            (
                CheckIdentifier.VALIDATION_GATE_ACCEPTS_CLEAN_DATA,
                skipped(GATE_COULD_NOT_RUN),
            ),
        )

    rejection_details = [
        "U4's gate on three small generated worlds, each carrying exactly one seeded "
        "violation shape (U3 injector)"
    ]
    rejection_differences: list[str] = []
    for shape, outcome in shape_outcomes:
        named = _names(outcome)
        alone = outcome.outcome_kind is OutcomeKind.NON_CONFORMANT and set(named) == {
            shape.value
        }
        rejection_details.append(
            f"{shape.value}: {outcome.outcome_kind.value}, naming "
            f"{', '.join(named) or 'no shape'} "
            f"({'rejected alone' if alone else 'not rejected alone'})"
        )
        if not alone:
            rejection_differences.append(shape.value)
    clean_accepted = clean_outcome.outcome_kind is OutcomeKind.CONFORMANT
    clean_names = ", ".join(_names(clean_outcome)) or "no shape"
    return (
        (
            CheckIdentifier.VALIDATION_GATE_REJECTS_EACH_SEEDED_VIOLATION,
            Finding(
                expected="each of 3 shapes rejected, naming only itself",
                observed=f"{3 - len(rejection_differences)} of 3 rejected alone",
                details=tuple(rejection_details),
                differences=tuple(rejection_differences),
            ),
        ),
        (
            CheckIdentifier.VALIDATION_GATE_ACCEPTS_CLEAN_DATA,
            Finding(
                expected="conformant",
                observed=clean_outcome.outcome_kind.value,
                details=(
                    "U4's gate on one small clean generated world (U3 injector): "
                    f"{clean_outcome.outcome_kind.value}, naming {clean_names}",
                ),
                differences=() if clean_accepted else ("clean world rejected",),
            ),
        ),
    )
