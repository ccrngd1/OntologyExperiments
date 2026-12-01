"""The domain as GENERATED RECORDS, plus the value sets they draw on.

This unit owns the domain entities as records the generator created and knows
the truth about. U4 owns the same domain as FORMAL CLASSES, under distinct
names (`ClaimLineRecord` here, `ClaimLineClass` there), which is what makes the
one-owner-per-entity rule hold as a fact rather than a caveat (ADR-009).

Every record is a frozen slotted dataclass and every collection is a tuple.
No consumer mutates what it receives, so no defensive copy is needed anywhere.

Money is an integer count of MINOR UNITS (cents), never a float. Floating-point
addition is not associative, so a SUM over a float column is order-dependent -
and the measured row-ordering instability at this project's scale is exactly the
condition that varies the order. That makes float money a TC-7 and VC-2
exposure on the dollar figure specifically (C3, BR1.10).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

# --- Value sets -------------------------------------------------------------
# Enumerated rather than inline literals, because the affirmed rule is that no
# semantic literal appears in a computation (BR2.6). The spike carries
# DENIAL_CARCS and CONTRACTUAL_REDUCTION as constants but leaves its clp02
# codes and the PR literal inline; enumerating them makes the remaining
# literals unrepresentable.


class ClaimStatusCode(Enum):
    """X12 835 CLP02 Claim Status Code.

    Meaning is carried in the VALUE, not the name - which is one of the three
    ambiguity classes the warehouse's column register records, and part of what
    VC-7 needs the ungoverned agent to be confused by.
    """

    PROCESSED_AS_PRIMARY = "1"
    PROCESSED_AS_SECONDARY = "2"
    PROCESSED_AS_TERTIARY = "3"
    DENIED = "4"
    PROCESSED_AS_PRIMARY_FORWARDED = "19"
    PROCESSED_AS_SECONDARY_FORWARDED = "20"
    REVERSAL_OF_PREVIOUS_PAYMENT = "22"
    NOT_OUR_CLAIM_FORWARDED = "23"


class AdjustmentGroupCode(Enum):
    """X12 835 CAS01 Claim Adjustment Group Code.

    CONTRACTUAL_OBLIGATION is the payor's write-off; PATIENT_RESPONSIBILITY is
    the member's. Confusing the two is one of the three seeded violation shapes,
    and the distinction is invisible from the column name `GRP_CD` alone.
    """

    CONTRACTUAL_OBLIGATION = "CO"
    PATIENT_RESPONSIBILITY = "PR"
    OTHER_ADJUSTMENT = "OA"
    PAYOR_INITIATED_REDUCTION = "PI"


class ViolationShape(Enum):
    """The three shapes the validation gate must detect, asserted independently.

    One combined dirty fixture would pass even if two of the three were never
    detected (BR3.2), which is why the injector produces exactly one per world.
    """

    DENIED_LINE_WITHOUT_REASON_CODE = "denied_line_without_reason_code"
    PATIENT_RESPONSIBILITY_TYPED_AS_DENIAL = "patient_responsibility_typed_as_denial"
    SERVICE_DATE_OUTSIDE_COVERAGE_SPAN = "service_date_outside_coverage_span"


class AmbiguityClass(Enum):
    """Why a warehouse column is realistically ambiguous (AC6.1.2)."""

    GRAIN_UNDERSPECIFIED = "grain-underspecified"
    MEANING_CARRIED_IN_VALUES = "meaning-carried-in-values"
    ABBREVIATION = "abbreviation"


class ColumnGrain(Enum):
    """Which grain a warehouse column sits at. The MIXTURE is the point."""

    HEADER = "header"
    LINE = "line"


# --- Generated records ------------------------------------------------------


@dataclass(frozen=True, slots=True)
class PlanRecord:
    plan_identifier: str
    payor_name: str
    plan_name: str
    product_line: str


@dataclass(frozen=True, slots=True)
class MemberRecord:
    member_identifier: str
    subscriber_identifier: str
    plan_identifier: str
    synthetic_identifier_prefix: str
    given_name: str
    family_name: str
    birth_date: str  # ISO 8601 date


@dataclass(frozen=True, slots=True)
class CoverageSpanRecord:
    coverage_span_identifier: str
    member_identifier: str
    plan_identifier: str
    effective_date: str
    termination_date: str | None


@dataclass(frozen=True, slots=True)
class HealthSystemRecord:
    health_system_identifier: str
    health_system_name: str
    region: str


@dataclass(frozen=True, slots=True)
class ProviderRecord:
    provider_tax_identifier: str
    national_provider_identifier: str
    provider_name: str
    parent_health_system_identifier: str
    specialty_code: str


@dataclass(frozen=True, slots=True)
class ClaimRecord:
    """One claim header.

    `header_denied` is a header-grain denial that DELIBERATELY coexists with
    line-grain denial carried in the lines' CARC and status codes. That
    collision is the central ambiguity of the whole demonstration (VC-7).

    `is_front_end_rejection` is DISJOINT from denial (BR1.11): a claim is never
    both. That disjointness is the axiom U4 formalises, so a generator that
    conflated them would make U4's axiom unfalsifiable.
    """

    claim_identifier: str
    member_identifier: str
    provider_tax_identifier: str
    clp02_claim_status_code: ClaimStatusCode
    header_denied: bool
    is_front_end_rejection: bool
    total_charge_amount: int  # minor units
    total_paid_amount: int  # minor units
    service_date: str
    received_date: str


@dataclass(frozen=True, slots=True)
class ClaimLineRecord:
    """One adjudicated service line.

    `adjustment_group_code` is named for the X12 Claim Adjustment Group Code
    rather than the spike's `Line.group`, which read as generic English
    "grouping" and would collide with the grain and grouping vocabulary the
    metric definitions need (Q6).
    """

    claim_line_identifier: str
    claim_identifier: str
    service_line_number: int
    procedure_code: str
    charge_amount: int  # minor units
    paid_amount: int  # minor units
    patient_responsibility_amount: int  # minor units
    carc: str | None
    adjustment_group_code: AdjustmentGroupCode | None
    clp02_claim_status_code: ClaimStatusCode
    service_date: str
    is_reversal: bool
    is_duplicate: bool


@dataclass(frozen=True, slots=True)
class RemittanceAdviceRecord:
    remittance_advice_identifier: str
    claim_identifier: str
    claim_line_identifier: str
    carc: str | None
    adjustment_group_code: AdjustmentGroupCode | None
    adjustment_amount: int  # minor units
    remittance_date: str


@dataclass(frozen=True, slots=True)
class UtilizationManagementPolicyRecord:
    utilization_management_policy_identifier: str
    policy_name: str
    effective_date: str
    termination_date: str | None
    governed_carc_family: str
    requires_prior_notification: bool
    procedure_group: str


@dataclass(frozen=True, slots=True)
class MedicalPolicyDocumentRecord:
    medical_policy_document_identifier: str
    utilization_management_policy_identifier: str
    title: str
    section_identifiers: tuple[str, ...]
    body_text: str
    published_date: str


@dataclass(frozen=True, slots=True)
class NotificationCohortRecord:
    """The cohort notified about a policy.

    EXACTLY ONE health system that should be a member is deliberately ABSENT
    from `member_health_system_identifiers` (FR1.2, AC5.1.2). That absence is
    the fact the governed path concludes from and the warehouse cannot express.
    """

    notification_cohort_identifier: str
    utilization_management_policy_identifier: str
    member_health_system_identifiers: tuple[str, ...]
    notification_window_start: str
    notification_window_end: str


@dataclass(frozen=True, slots=True)
class AuthorizationRequestRecord:
    """A cohort member's response to a notification.

    NO record exists for the absent cohort member. The inference from absence
    (US7.3) is over precisely that gap.
    """

    authorization_request_identifier: str
    health_system_identifier: str
    utilization_management_policy_identifier: str
    notification_cohort_identifier: str
    submitted_date: str
    outcome: str


@dataclass(frozen=True, slots=True)
class ContractTermRecord:
    """Contract terms binding one health system.

    The absent cohort member's terms DO require prior notice - that is what
    makes the omission a defect rather than a permissible gap, and therefore
    what makes the governed root-cause conclusion correct rather than merely
    unsupported (FR1.2).
    """

    contract_term_identifier: str
    health_system_identifier: str
    notice_requirement: bool
    notice_days: int
    effective_date: str


# --- Generation request and the world --------------------------------------


@dataclass(frozen=True, slots=True)
class GenerationRequest:
    """Two runs with the same request produce byte-identical output (TC-7)."""

    seed: int
    # None means "use the generator's configured claim_count". It is deliberately
    # NOT a number: carrying a default here as well as on GeneratorParameters
    # gave the same value two sources of truth, and because the generator
    # resolves `request.claim_count or parameters.claim_count`, the request's
    # default silently won - so raising the parameter had no effect at all on
    # any caller that did not pass the count explicitly.
    claim_count: int | None = None


@dataclass(frozen=True, slots=True)
class GeneratedWorld:
    """The in-memory world. Every collection is a tuple, never a list (C17)."""

    seed: int
    plans: tuple[PlanRecord, ...]
    members: tuple[MemberRecord, ...]
    coverage_spans: tuple[CoverageSpanRecord, ...]
    health_systems: tuple[HealthSystemRecord, ...]
    providers: tuple[ProviderRecord, ...]
    claims: tuple[ClaimRecord, ...]
    claim_lines: tuple[ClaimLineRecord, ...]
    remittance_advices: tuple[RemittanceAdviceRecord, ...]
    utilization_management_policies: tuple[UtilizationManagementPolicyRecord, ...]
    medical_policy_documents: tuple[MedicalPolicyDocumentRecord, ...]
    notification_cohorts: tuple[NotificationCohortRecord, ...]
    authorization_requests: tuple[AuthorizationRequestRecord, ...]
    contract_terms: tuple[ContractTermRecord, ...]

    def lines_by_claim(self) -> dict[str, tuple[ClaimLineRecord, ...]]:
        """Group lines under their claim, for flattening and eligibility."""
        grouped: dict[str, list[ClaimLineRecord]] = {}
        for line in self.claim_lines:
            grouped.setdefault(line.claim_identifier, []).append(line)
        return {key: tuple(value) for key, value in grouped.items()}

    def claims_by_identifier(self) -> dict[str, ClaimRecord]:
        return {claim.claim_identifier: claim for claim in self.claims}
