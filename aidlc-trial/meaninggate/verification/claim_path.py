"""One model-free evaluation of the governed claim path (`SD9`, `SD10`, `BR1.3`).

U5's executor computes the governed rate, dollars at risk and the six definitions
over this run's warehouse and graph; U4's traversal concludes from absence for the
bound governed cohort and resolves the governed policy citation. No model client is
constructed, and every value comes from a U5 record or a U4 result: this unit
produces none of them (`BR11.5`).

Each evaluation calls the executor afresh, so three evaluations are three executions
against the engine, and their comparison detects engine row-order instability rather
than comparing one expression with itself (`BR2.5`).

The verified provenances follow U6's documented rule (`BR1.5`): a numeric claim takes
its record's four parts; the absence claim takes the finding's graph path with the
governed record's other three; the policy claim takes the citation's identifier with
the governed record's other three.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from meaninggate.ontology.terms import ExpectedRelation
from meaninggate.ontology.traversal import AbsenceQuery, PolicySubject
from meaninggate.semantic_layer.terms import MetricName, MetricVersion
from meaninggate.verification.provenance import ClaimProvenance
from meaninggate.verification.report import Finding

if TYPE_CHECKING:  # pragma: no cover - typing only
    from meaninggate.ontology.traversal import AbsenceFinding, PolicyCitation
    from meaninggate.semantic_layer.result import MetricResultRecord
    from meaninggate.verification.request import GovernedClaimPathHandles

#: The versions this unit verifies, spelled here. A registry that does not hold one
#: of them refuses it, and that error is fatal (`BR1.3`).
METRIC_VERSIONS: dict[str, str] = {
    "naive_header_with_front_end_rejections": "1.0",
    "header_grain_with_duplicates_and_reversals": "1.0",
    "line_grain_with_patient_responsibility_duplicates_and_reversals": "1.0",
    "line_grain_excluding_reversals_and_duplicates": "1.0",
    "first_pass_line_denial_rate": "4.2",
    "authorization_defect_slice": "1.0",
    "dollars_at_risk": "1.0",
}
SIX_DEFINITION_NAMES: tuple[str, ...] = tuple(METRIC_VERSIONS)[:6]
GOVERNED_METRIC_NAME = "first_pass_line_denial_rate"
DOLLARS_METRIC_NAME = "dollars_at_risk"
EVALUATION_COUNT = 3


def record_provenance(record: MetricResultRecord) -> ClaimProvenance:
    return ClaimProvenance(
        metric_version=str(record.metric_version),
        graph_path_identifier=record.graph_path_identifier,
        policy_citation_identifier=record.policy_citation_identifier,
        lineage_identifier=str(record.lineage_identifier),
    )


@dataclass(frozen=True, slots=True)
class GovernedClaimPathEvaluation:
    """One evaluation. Holds U5 and U4 results; this unit produces none of them."""

    governed_rate_record: MetricResultRecord
    dollars_at_risk_record: MetricResultRecord
    six_definition_records: tuple[MetricResultRecord, ...]
    absence_finding: AbsenceFinding | None
    policy_citation: PolicyCitation

    @property
    def absence_provenance(self) -> ClaimProvenance | None:
        if self.absence_finding is None:
            return None
        return dataclasses.replace(
            record_provenance(self.governed_rate_record),
            graph_path_identifier=self.absence_finding.graph_path_identifier,
        )

    @property
    def policy_provenance(self) -> ClaimProvenance:
        return dataclasses.replace(
            record_provenance(self.governed_rate_record),
            policy_citation_identifier=self.policy_citation.policy_citation_identifier,
        )

    @property
    def verified_provenances(self) -> frozenset[ClaimProvenance]:
        provenances = {
            record_provenance(record)
            for record in (
                self.governed_rate_record,
                self.dollars_at_risk_record,
                *self.six_definition_records,
            )
        }
        provenances.add(self.policy_provenance)
        if self.absence_provenance is not None:
            provenances.add(self.absence_provenance)
        return frozenset(provenances)

    @property
    def field_provenances(self) -> dict[str, ClaimProvenance]:
        """Which verified provenance carries each manifest answer field."""
        fields = {
            "governed_denial_rate": record_provenance(self.governed_rate_record),
            "dollars_at_risk": record_provenance(self.dollars_at_risk_record),
        }
        if self.absence_provenance is not None:
            fields["root_cause_relation"] = self.absence_provenance
            fields["accountable_party_identifier"] = self.absence_provenance
        return fields


def evaluate_claim_path(
    handles: GovernedClaimPathHandles,
) -> GovernedClaimPathEvaluation:
    """One evaluation, with no model. `ExecutionError`/`TraversalError` are fatal."""
    executor = handles.metric_executor

    def compute(name: str) -> MetricResultRecord:
        return executor.compute(MetricName(name), MetricVersion(METRIC_VERSIONS[name]))

    six = tuple(compute(name) for name in SIX_DEFINITION_NAMES)
    governed = next(r for r in six if r.metric_name.value == GOVERNED_METRIC_NAME)
    dollars = compute(DOLLARS_METRIC_NAME)
    traversal = handles.graph_traversal
    finding = traversal.conclude_from_absence(
        AbsenceQuery(
            ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER,
            handles.governed_cohort_identifier,
        )
    )
    citation = traversal.resolve_policy_citation(
        PolicySubject(handles.governed_policy_identifier, None)
    )
    return GovernedClaimPathEvaluation(
        governed_rate_record=governed,
        dollars_at_risk_record=dollars,
        six_definition_records=six,
        absence_finding=finding,
        policy_citation=citation,
    )


def _fields_of(label: str, value: Any) -> list[tuple[str, Any]]:
    if value is None or not dataclasses.is_dataclass(value):
        return [(label, value)]
    return [
        (f"{label}.{item.name}", getattr(value, item.name))
        for item in dataclasses.fields(value)
    ]


def _comparable_fields(
    evaluation: GovernedClaimPathEvaluation,
) -> list[tuple[str, Any]]:
    fields = _fields_of("governed_rate_record", evaluation.governed_rate_record)
    fields += _fields_of("dollars_at_risk_record", evaluation.dollars_at_risk_record)
    for record in evaluation.six_definition_records:
        fields += _fields_of(
            f"six_definition_records[{record.metric_name.value}]", record
        )
    fields += _fields_of("absence_finding", evaluation.absence_finding)
    fields += _fields_of("policy_citation", evaluation.policy_citation)
    return fields


def first_differing_field(
    first: GovernedClaimPathEvaluation, other: GovernedClaimPathEvaluation
) -> str | None:
    """The first field, in a fixed order, whose value differs, or `None`."""
    left, right = _comparable_fields(first), _comparable_fields(other)
    for (name, value), (other_name, other_value) in zip(left, right, strict=False):
        if name != other_name or value != other_value:
            return name
    if len(left) != len(right):
        return "record count"
    return None


def evaluations_reproducibility_finding(
    evaluations: Sequence[GovernedClaimPathEvaluation],
) -> Finding:
    """`BR2.5`: three evaluations identical in every field of every record."""
    details = [
        f"{len(evaluations)} model-free evaluations of the governed claim path (U5 "
        "executor, U4 traversal), each re-executed, compared field by field"
    ]
    differences: list[str] = []
    for number, other in enumerate(evaluations[1:], start=2):
        differing = first_differing_field(evaluations[0], other)
        if differing is not None:
            differences.append(f"evaluation {number}: {differing}")
            details.append(
                f"evaluation {number} differs from evaluation 1 at {differing}"
            )
    if len(evaluations) != EVALUATION_COUNT:
        differences.append(f"{len(evaluations)} evaluations, not {EVALUATION_COUNT}")
    if not differences:
        details.append(
            f"{len(evaluations)} of {len(evaluations)} evaluations identical in every "
            "field"
        )
    return Finding(
        expected=f"{EVALUATION_COUNT} identical evaluations",
        observed=(
            f"{len(evaluations) - len(differences)} of {len(evaluations)} identical"
        ),
        details=tuple(details),
        differences=tuple(differences),
    )
