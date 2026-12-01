"""Stages 1-3, shared by all four commands (`SD2`, `W1`-`W4`).

Generate and bind before any write: a seed whose world binds no governed term is a
refusal, and a refusal writes nothing, so the binding comes before the run directory
is claimed and the manifest is written (`NFR9.5`). The manifest is written by U3's
own writer and never re-serialised here (`NFR1.1`). The warehouse is loaded fresh
into the path this invocation claimed. The gate is never wrapped in a handler: a
non-conformant outcome, or a validation error, is raised as `GateStopped`.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from meaninggate.runner.dependencies import RunnerDependencies
from meaninggate.runner.refusals import StartRefused, seed_binds_no_governed_term
from meaninggate.runner.stops import GateStopped


@dataclass(frozen=True, slots=True)
class BoundTerms:
    """The governed cohort and policy for this world, from U6's binding."""

    bindings: Any
    cohort_identifier: str
    policy_identifier: str


def generate_world(
    dependencies: RunnerDependencies, seed: int, claim_count: int | None
) -> tuple[Any, Any]:
    """U3's world and its manifest, from `GenerationRequest(seed, claim_count)`."""
    from meaninggate.synthetic_data.records import GenerationRequest

    return dependencies.generate(GenerationRequest(seed, claim_count))


def bind_terms(
    dependencies: RunnerDependencies, world: Any, *, seed: int, default_seed: int
) -> BoundTerms:
    """Both governed terms, through U6's binding, or a refusal (`BR1.4`)."""
    from meaninggate.harnesses.governed import (
        GovernedCohort,
        GovernedPolicyTopic,
        GovernedTermUnavailable,
    )

    bindings = dependencies.bind_governed_terms(world)
    try:
        cohort = bindings.cohort_identifier(
            GovernedCohort.ADVANCED_IMAGING_NOTIFICATION_COHORT
        )
        policy = bindings.policy_identifier(
            GovernedPolicyTopic.ADVANCED_IMAGING_PRIOR_NOTIFICATION
        )
    except GovernedTermUnavailable as unavailable:
        raise StartRefused(
            seed_binds_no_governed_term(seed, str(unavailable), default_seed)
        ) from None
    return BoundTerms(bindings, cohort, policy)


def write_manifest(dependencies: RunnerDependencies, manifest: Any, path: Path) -> None:
    dependencies.write_manifest(manifest, path)


def load_warehouse(
    dependencies: RunnerDependencies, world: Any, path: Path
) -> tuple[Any, int]:
    """U3's batched, parameter-bound load into the claimed path. Returns rows."""
    warehouse = dependencies.warehouse(path)
    return warehouse, warehouse.load(world)


def materialise_graph(dependencies: RunnerDependencies, world: Any) -> Any:
    return dependencies.materialise(world)


def gate_world(dependencies: RunnerDependencies, graph: Any) -> int:
    """U4's gate over this run's world. Returns the violation count, 0 when conformant.

    The call is unwrapped. A `NonConformant` or `ValidationError` outcome stops the
    run as `GateStopped`, naming the shapes or the cause (`BR2.4`).
    """
    from meaninggate.ontology.gate import Conformant, NonConformant

    outcome = dependencies.gate().validate(graph)
    if isinstance(outcome, Conformant):
        return 0
    if isinstance(outcome, NonConformant):
        shapes = ", ".join(outcome.violated_shape_names)
        raise GateStopped(
            f"{outcome.violation_count} violations of {shapes}",
            validation_error=False,
        )
    raise GateStopped(f"validation error: {outcome.error_cause}", validation_error=True)
