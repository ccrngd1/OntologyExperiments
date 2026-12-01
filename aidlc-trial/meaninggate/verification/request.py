"""What U9 hands this unit: the request, the claim-path handles, and the protocols.

Every governed answer (`C16`) is read through a `Protocol` declared HERE, so reading
one imports nothing from `meaninggate.harnesses` (`SD4`, `BR9.3`). The claim-path
handles are typed as protocols too: U5's executor and U4's traversal satisfy them
structurally, and a test can hand a stub or a counting wrapper with no subclassing.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from meaninggate.foundations.run_record import CommandName

if TYPE_CHECKING:  # pragma: no cover - typing only
    from meaninggate.ontology.terms import CohortIdentifier, PolicyIdentifier
    from meaninggate.ontology.traversal import (
        AbsenceFinding,
        AbsenceQuery,
        PolicyCitation,
        PolicySubject,
    )
    from meaninggate.semantic_layer.result import MetricResultRecord
    from meaninggate.semantic_layer.terms import MetricName, MetricVersion, TimeAnchor
    from meaninggate.synthetic_data.records import GenerationRequest


class MetricExecutor(Protocol):
    """U5's `MetricQueryExecutor`, as the claim path uses it."""

    def compute(
        self,
        metric: MetricName,
        version: MetricVersion,
        *,
        time_anchor: TimeAnchor | None = None,
    ) -> MetricResultRecord: ...


class ClaimPathTraversal(Protocol):
    """U4's `SemanticGraphTraversal`, as the claim path uses it."""

    def conclude_from_absence(self, query: AbsenceQuery) -> AbsenceFinding | None: ...

    def resolve_policy_citation(self, subject: PolicySubject) -> PolicyCitation: ...


class GovernedClaimView(Protocol):
    """One `C16` `GovernedClaim`, read-only."""

    @property
    def reference_marker(self) -> str: ...

    @property
    def metric_version(self) -> str: ...

    @property
    def graph_path_identifier(self) -> str: ...

    @property
    def policy_citation_identifier(self) -> str: ...

    @property
    def lineage_identifier(self) -> str: ...


class GovernedAnswerView(Protocol):
    """One `C16` `GovernedAnswer`, read-only. The prose is deliberately absent."""

    @property
    def iteration_identifier(self) -> str: ...

    @property
    def claim_set(self) -> Sequence[GovernedClaimView]: ...

    @property
    def reference_block_entries(self) -> Sequence[str]: ...

    @property
    def prose_rendering_digest(self) -> str: ...


@dataclass(frozen=True, slots=True)
class GovernedClaimPathHandles:
    """What the model-free claim path needs, grouped so the request stays flat.

    `governed_policy_identifier` is the fourth handle, approved by the human on
    2026-09-28: `BR1.3` resolves the governed policy citation, and the policy is the
    subject of that resolution. U9 binds it through U6's term binding, as it binds
    the cohort (owed to U9).
    """

    metric_executor: MetricExecutor
    graph_traversal: ClaimPathTraversal
    governed_cohort_identifier: CohortIdentifier
    governed_policy_identifier: PolicyIdentifier


@dataclass(frozen=True, slots=True)
class VerificationRequest:
    """One verification, handed over by U9 once per run. In-process only."""

    command_name: CommandName
    manifest_path: Path
    generation_request: GenerationRequest
    governed_claim_path: GovernedClaimPathHandles
    run_record_path: Path | None
    governed_answers: tuple[GovernedAnswerView, ...]
    gate_fixture_seed: int
    scoring_results_path: Path
    scoring_record_path: Path

    def __post_init__(self) -> None:
        if self.command_name is CommandName.SCORING_RUN:
            raise ValueError("a scoring_run never produces a verification report")
        model_free = self.command_name is CommandName.MODEL_FREE
        if model_free and self.run_record_path is not None:
            raise ValueError("a model_free run writes no run record (C6)")
        if not model_free and self.run_record_path is None:
            raise ValueError("a full_run verification needs its run record path")
        if model_free and self.governed_answers:
            raise ValueError("a model_free run has no governed answers")
        if len(self.governed_answers) > 3:
            raise ValueError("a full run hands over at most three governed answers")
