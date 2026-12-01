"""The seeded synthetic payor world, and the manifest built alongside it.

`W1` and `W2` are ONE PASS, not two. The manifest accumulator is opened before
generation begins and receives each eligibility decision as it is made. The
alternative - generate, then walk the world and count - would be one
implementation measuring another, and VC-1's zero diff would read identically
while proving far less (BR2.1).

Randomness is owned: this module draws from `random.Random` instances derived
from the root seed and each entity's own identity, never from the module-level
`random` functions, and it mutates no process-global state at import (BR1.2,
BR1.3, AC9.3.2).

Two structural facts are built DELIBERATELY rather than emerging:
one health system absent from the notification cohort whose contract terms
require prior notice (FR1.2), and several provider tax identifiers rolling up to
one parent health system (FR1.3). Those two are what the governed path concludes
from and what the warehouse cannot express.
"""

from __future__ import annotations

import random
from dataclasses import replace
from datetime import date, timedelta

from meaninggate.synthetic_data import eligibility, names
from meaninggate.synthetic_data.manifest import (
    GroundTruthManifest,
    ManifestAccumulator,
)
from meaninggate.synthetic_data.parameters import (
    LINE_OUTCOME_DENOMINATOR,
    LINE_OUTCOMES,
    GeneratorParameters,
    LineOutcome,
)
from meaninggate.synthetic_data.records import (
    AdjustmentGroupCode,
    AuthorizationRequestRecord,
    ClaimLineRecord,
    ClaimRecord,
    ClaimStatusCode,
    ContractTermRecord,
    CoverageSpanRecord,
    GeneratedWorld,
    GenerationRequest,
    HealthSystemRecord,
    MedicalPolicyDocumentRecord,
    MemberRecord,
    NotificationCohortRecord,
    PlanRecord,
    ProviderRecord,
    RemittanceAdviceRecord,
    UtilizationManagementPolicyRecord,
)
from meaninggate.synthetic_data.seeding import (
    derive_sub_seed,
    logical_tick,
    rng_for,
    root_rng,
)

# A fixed epoch, expressed as a literal rather than read from a clock. TC-7
# forbids a wall clock anywhere on this path.
_EPOCH = date(2025, 1, 1)

# The relation whose absence the root cause is (U8 SD2). Spelled HERE, never imported
# from the ontology: U8's drift guard compares it with U4's `ExpectedRelation` member,
# and an imported value would make that comparison a tautology.
ROOT_CAUSE_RELATION = "authorization_request_for_cohort_member"

DEFINITION_VERSIONS: dict[str, str] = {
    "naive_header_with_front_end_rejections": "1.0",
    "header_grain_with_duplicates_and_reversals": "1.0",
    "line_grain_with_patient_responsibility_duplicates_and_reversals": "1.0",
    "line_grain_excluding_reversals_and_duplicates": "1.0",
    "first_pass_line_denial_rate": eligibility.GOVERNED_DEFINITION_VERSION,
    "authorization_defect_slice": "1.0",
}


class DegenerateWorldError(Exception):
    """A generated world whose denominators would make the six rates meaningless.

    `AC5.1.1` was rewritten precisely because "non-zero cardinality" is
    satisfied by one of each, which would leave all six denominators empty while
    the generator reported success. Failing loudly is the designed behaviour
    (BR1.4).
    """


def _date(day_offset: int) -> str:
    """A deterministic ISO date, `day_offset` days into the fixed epoch.

    REAL DATE ARITHMETIC, and it has to be. The first version of this function
    computed `month = (day_offset // 28) % 12 + 1` and `day = day_offset % 28 + 1`,
    which is not monotonic: it wraps at offset 336, so `_date(359)` is
    `2025-01-24` while `_date(59)` is `2025-03-04`. Coverage spans run
    `start .. start + 300` with `start` in [0, 60), so about a fifth of all spans
    came out with a termination date BEFORE their own effective date - an
    impossible span that every date comparison downstream would read as "this
    claim is outside coverage".

    `datetime.date` arithmetic is deterministic and reads no clock, so it costs
    `TC-7` nothing. `TC-7` forbids reading a wall clock on the generation path,
    not using the date type; the epoch below is a fixed literal.
    """
    return (_EPOCH + timedelta(days=day_offset)).isoformat()


def _weighted_choice(weights: dict[int, int], roll: int) -> int:
    """Pick a key from integer weights using an exact integer roll."""
    total = sum(weights.values())
    position = roll % total
    for value, weight in sorted(weights.items()):
        if position < weight:
            return value
        position -= weight
    return max(weights)


class SyntheticWorldGenerator:
    """Emits the deterministic world and its ground-truth manifest in one pass."""

    def __init__(self, parameters: GeneratorParameters | None = None) -> None:
        self._parameters = parameters or GeneratorParameters()

    @property
    def parameters(self) -> GeneratorParameters:
        return self._parameters

    def generate(
        self, request: GenerationRequest
    ) -> tuple[GeneratedWorld, GroundTruthManifest]:
        """W1 and W2 in one pass. Returns the world and its oracle."""
        parameters = self._parameters
        claim_count = (
            parameters.claim_count
            if request.claim_count is None
            else request.claim_count
        )
        if claim_count <= 0:
            raise ValueError(
                f"claim_count must be positive, got {claim_count}. `or` was NOT used "
                "to resolve this: a request asking for 0 claims is a caller error and "
                "must not be silently replaced by the configured default."
            )
        seed = request.seed
        top = root_rng(seed)

        accumulator = ManifestAccumulator(seed, DEFINITION_VERSIONS)
        accumulator.record_logical_time(logical_tick(seed, 0))

        health_systems = self._health_systems(seed, parameters)
        providers = self._providers(seed, parameters, health_systems)
        plans = self._plans(seed, parameters)
        members = self._members(seed, parameters, plans)
        coverage_spans, coverage_windows = self._coverage_spans(seed, members)
        policies = self._policies(seed, parameters)
        documents = self._documents(seed, policies)

        # The two deliberate structural facts (BR1.5, BR1.6).
        cohorts, absent_health_system = self._cohorts(seed, policies, health_systems)
        authorization_requests = self._authorization_requests(
            seed, cohorts, health_systems, absent_health_system
        )
        contract_terms = self._contract_terms(
            seed, health_systems, absent_health_system
        )

        claims, claim_lines, remittances = self._claims(
            seed,
            parameters,
            claim_count,
            members,
            providers,
            coverage_windows,
            top,
            accumulator,
        )

        accumulator.record_count("claims", len(claims))
        accumulator.record_count("lines", len(claim_lines))
        accumulator.record_root_cause(
            root_cause=(
                "prior-notification requirement not met for the cohort member absent "
                "from the notification list"
            ),
            accountable_party=absent_health_system.health_system_name,
            root_cause_relation=ROOT_CAUSE_RELATION,
            accountable_party_identifier=absent_health_system.health_system_identifier,
        )

        manifest = accumulator.close(
            governed_definition_name=eligibility.GOVERNED_DEFINITION_NAME,
            # The claim count actually generated, not the configured default
            # (decided Q2): a 400-claim request used to record 20000 here.
            generator_parameters=replace(
                parameters, claim_count=claim_count
            ).as_recorded(),
        )
        self._guard_against_degeneracy(manifest)

        world = GeneratedWorld(
            seed=seed,
            plans=plans,
            members=members,
            coverage_spans=coverage_spans,
            health_systems=health_systems,
            providers=providers,
            claims=claims,
            claim_lines=claim_lines,
            remittance_advices=remittances,
            utilization_management_policies=policies,
            medical_policy_documents=documents,
            notification_cohorts=cohorts,
            authorization_requests=authorization_requests,
            contract_terms=contract_terms,
        )
        return world, manifest

    @staticmethod
    def _guard_against_degeneracy(manifest: GroundTruthManifest) -> None:
        """The single place a degenerate world is refused.

        Runs against the FINISHED manifest, so it can name every empty
        denominator at once instead of stopping at the first. `manifest.close()`
        deliberately does not raise on an empty governed population - it
        represents it per `C4` and leaves this judgement here, where the whole
        picture is visible.
        """
        empty = [d.definition_name for d in manifest.definitions if d.denominator == 0]
        if empty:
            raise DegenerateWorldError(
                f"the generated world leaves these denominators empty: {empty}. "
                "AC5.1.1 requires every one of the six denominators to be non-empty, "
                "because a world whose denominators are empty cannot support the "
                "demonstration."
            )
        if manifest.governed_denial_rate is None:
            raise DegenerateWorldError(
                "the governed definition has no value; FR1.4 requires the manifest "
                "to carry a correct denial rate and an undefined one cannot be "
                "diffed against the governed answer"
            )

    # --- reference entities ------------------------------------------------

    def _health_systems(
        self, seed: int, parameters: GeneratorParameters
    ) -> tuple[HealthSystemRecord, ...]:
        out = []
        for index in range(parameters.health_system_count):
            identity = f"health-system-{index:03d}"
            rng = rng_for(seed, identity)
            out.append(
                HealthSystemRecord(
                    health_system_identifier=f"HS{index:04d}",
                    health_system_name=names.health_system_name(rng),
                    region=names.region(rng),
                )
            )
        return tuple(out)

    def _providers(
        self,
        seed: int,
        parameters: GeneratorParameters,
        health_systems: tuple[HealthSystemRecord, ...],
    ) -> tuple[ProviderRecord, ...]:
        out = []
        for index in range(parameters.provider_count):
            identity = f"provider-{index:04d}"
            rng = rng_for(seed, identity)
            # Deterministic round-robin parenting guarantees FR1.3's roll-up:
            # with more providers than health systems, every parent has several
            # children.
            parent = health_systems[index % len(health_systems)]
            out.append(
                ProviderRecord(
                    provider_tax_identifier=f"TIN{index:06d}",
                    national_provider_identifier=names.invalid_npi(rng),
                    provider_name=names.provider_name(rng),
                    parent_health_system_identifier=parent.health_system_identifier,
                    specialty_code=names.specialty_code(rng),
                )
            )
        return tuple(out)

    def _plans(
        self, seed: int, parameters: GeneratorParameters
    ) -> tuple[PlanRecord, ...]:
        out = []
        for index in range(parameters.plan_count):
            rng = rng_for(seed, f"plan-{index:03d}")
            out.append(
                PlanRecord(
                    plan_identifier=f"PLN{index:04d}",
                    payor_name=names.payor_name(rng),
                    plan_name=names.plan_name(rng),
                    product_line=names.product_line(rng),
                )
            )
        return tuple(out)

    def _members(
        self,
        seed: int,
        parameters: GeneratorParameters,
        plans: tuple[PlanRecord, ...],
    ) -> tuple[MemberRecord, ...]:
        prefix = parameters.synthetic_identifier_prefix
        out = []
        for index in range(parameters.member_count):
            rng = rng_for(seed, f"member-{index:06d}")
            given, family = names.person_name(rng)
            out.append(
                MemberRecord(
                    member_identifier=f"{prefix}M{index:07d}",
                    subscriber_identifier=f"{prefix}S{index:07d}",
                    plan_identifier=plans[index % len(plans)].plan_identifier,
                    synthetic_identifier_prefix=prefix,
                    given_name=given,
                    family_name=family,
                    birth_date=_date(rng.randrange(0, 336)),
                )
            )
        return tuple(out)

    def _coverage_spans(
        self, seed: int, members: tuple[MemberRecord, ...]
    ) -> tuple[tuple[CoverageSpanRecord, ...], dict[str, tuple[int, int]]]:
        """Spans, AND the day-offset window each one covers.

        The offsets are returned alongside the records because `_claims` needs
        them: a claim's service date must fall INSIDE its member's coverage span,
        and reconstructing the window by parsing the record's date strings would
        be a second implementation of the same fact.
        """
        out = []
        windows: dict[str, tuple[int, int]] = {}
        for index, member in enumerate(members):
            rng = rng_for(seed, f"coverage-{member.member_identifier}")
            start = rng.randrange(0, 60)
            end = start + 300
            windows[member.member_identifier] = (start, end)
            out.append(
                CoverageSpanRecord(
                    coverage_span_identifier=f"CVG{index:07d}",
                    member_identifier=member.member_identifier,
                    plan_identifier=member.plan_identifier,
                    effective_date=_date(start),
                    termination_date=_date(end),
                )
            )
        return tuple(out), windows

    def _policies(
        self, seed: int, parameters: GeneratorParameters
    ) -> tuple[UtilizationManagementPolicyRecord, ...]:
        out = []
        for index in range(parameters.policy_count):
            rng = rng_for(seed, f"policy-{index:03d}")
            out.append(
                UtilizationManagementPolicyRecord(
                    utilization_management_policy_identifier=f"UMP{index:04d}",
                    policy_name=names.policy_name(rng),
                    effective_date=_date(0),
                    termination_date=None,
                    governed_carc_family="197",
                    requires_prior_notification=True,
                    procedure_group=names.procedure_group(rng),
                )
            )
        return tuple(out)

    def _documents(
        self, seed: int, policies: tuple[UtilizationManagementPolicyRecord, ...]
    ) -> tuple[MedicalPolicyDocumentRecord, ...]:
        out = []
        for index, policy in enumerate(policies):
            out.append(
                MedicalPolicyDocumentRecord(
                    medical_policy_document_identifier=f"MPD{index:04d}",
                    utilization_management_policy_identifier=(
                        policy.utilization_management_policy_identifier
                    ),
                    title=f"{policy.policy_name} medical policy",
                    section_identifiers=("1.0", "2.0", "2.1", "3.0"),
                    # THE REASON CODE IS HYPHEN-JOINED TO ITS PREFIX, DELIBERATELY
                    # (gate revision 7, step 124). `search_policy` hands the governed
                    # model this span verbatim, and the governed prompt's identifier
                    # guidance tells the model codes come "joined to their prefix, for
                    # example CARC-197". Written `CARC 197`, the span invited a model
                    # quoting its own citation to write a bare `197`, which output
                    # check 1 then refused for having no marker - the prompt asking for
                    # one thing and the gate enforcing another. Both recorded live runs
                    # wrote `CARC-197` of their own accord and escaped it by luck.
                    # The repair is HERE, at the text's source, rather than a seventh
                    # exclusion in the tokeniser.
                    #
                    # This is a literal f-string and draws nothing from the RNG, so the
                    # seeded stream is untouched (`TC-7`); the substitution is also one
                    # character for one, so the quoted span's length is unchanged.
                    body_text=(
                        "Section 2.1: prior notification is required for procedures "
                        f"in the {policy.procedure_group} group. A claim adjudicated "
                        "under CARC-197 indicates the notification was absent."
                    ),
                    published_date=_date(1),
                )
            )
        return tuple(out)

    def _cohorts(
        self,
        seed: int,
        policies: tuple[UtilizationManagementPolicyRecord, ...],
        health_systems: tuple[HealthSystemRecord, ...],
    ) -> tuple[tuple[NotificationCohortRecord, ...], HealthSystemRecord]:
        """Build cohorts with EXACTLY ONE member deliberately absent (BR1.5)."""
        absent = health_systems[-1]
        members = tuple(
            hs.health_system_identifier for hs in health_systems if hs != absent
        )
        out = []
        for index, policy in enumerate(policies):
            out.append(
                NotificationCohortRecord(
                    notification_cohort_identifier=f"NC{index:04d}",
                    utilization_management_policy_identifier=(
                        policy.utilization_management_policy_identifier
                    ),
                    member_health_system_identifiers=members,
                    notification_window_start=_date(2),
                    notification_window_end=_date(30),
                )
            )
        return tuple(out), absent

    def _authorization_requests(
        self,
        seed: int,
        cohorts: tuple[NotificationCohortRecord, ...],
        health_systems: tuple[HealthSystemRecord, ...],
        absent: HealthSystemRecord,
    ) -> tuple[AuthorizationRequestRecord, ...]:
        """One request per notified member. NONE for the absent one (BR1.5)."""
        out = []
        counter = 0
        for cohort in cohorts:
            for identifier in cohort.member_health_system_identifiers:
                if identifier == absent.health_system_identifier:
                    continue  # unreachable by construction; explicit for the reader
                out.append(
                    AuthorizationRequestRecord(
                        authorization_request_identifier=f"AUTH{counter:06d}",
                        health_system_identifier=identifier,
                        utilization_management_policy_identifier=(
                            cohort.utilization_management_policy_identifier
                        ),
                        notification_cohort_identifier=(
                            cohort.notification_cohort_identifier
                        ),
                        submitted_date=_date(10),
                        outcome="approved",
                    )
                )
                counter += 1
        return tuple(out)

    def _contract_terms(
        self,
        seed: int,
        health_systems: tuple[HealthSystemRecord, ...],
        absent: HealthSystemRecord,
    ) -> tuple[ContractTermRecord, ...]:
        """Every health system has terms; the ABSENT one's require notice (BR1.5).

        Without that requirement the omission would be a permissible gap rather
        than a defect, and the governed root-cause conclusion would be WRONG
        rather than merely unsupported.
        """
        out = []
        for index, system in enumerate(health_systems):
            requires = (
                system.health_system_identifier == absent.health_system_identifier
            )
            out.append(
                ContractTermRecord(
                    contract_term_identifier=f"CT{index:04d}",
                    health_system_identifier=system.health_system_identifier,
                    notice_requirement=requires or index % 2 == 0,
                    notice_days=30 if requires else 14,
                    effective_date=_date(0),
                )
            )
        return tuple(out)

    # --- claims, and the manifest pushed alongside them --------------------

    def _claims(
        self,
        seed: int,
        parameters: GeneratorParameters,
        claim_count: int,
        members: tuple[MemberRecord, ...],
        providers: tuple[ProviderRecord, ...],
        coverage_windows: dict[str, tuple[int, int]],
        top: random.Random,
        accumulator: ManifestAccumulator,
    ) -> tuple[
        tuple[ClaimRecord, ...],
        tuple[ClaimLineRecord, ...],
        tuple[RemittanceAdviceRecord, ...],
    ]:
        del top  # per-claim randomness is derived, not drawn from a shared stream
        ladder = parameters.probability_ladder
        claims: list[ClaimRecord] = []
        lines: list[ClaimLineRecord] = []
        remittances: list[RemittanceAdviceRecord] = []

        for index in range(claim_count):
            claim_identity = f"claim-{index:07d}"
            rng = rng_for(seed, claim_identity)
            member = members[index % len(members)]
            provider = providers[index % len(providers)]

            rejected = parameters.front_end_rejection_rate.draws_true(
                rng.randrange(parameters.front_end_rejection_rate.denominator)
            )
            header_denied = not rejected and ladder["header_denied"].draws_true(
                rng.randrange(ladder["header_denied"].denominator)
            )
            # The line-count draw happens for EVERY claim, including rejected
            # ones. This mirrors the reference implementation's load-bearing
            # draw: taking it unconditionally keeps the per-claim stream shape
            # uniform. Here it is safe either way because each claim has its own
            # stream, but keeping it unconditional makes the parallel explicit.
            line_count = _weighted_choice(
                parameters.line_count_weights, rng.randrange(10_000)
            )

            # THE SERVICE DATE IS DRAWN INSIDE THE MEMBER'S COVERAGE SPAN, and
            # this coupling is required rather than decorative. An independent
            # draw over [0, 280) put a large share of claims outside their
            # member's span, which IS violation shape 3 - so the "clean" fixture
            # carried the very defect the gate's acceptance test asserts is
            # absent, and U6's gate would have had to be broken for that test to
            # pass. The clean control in `test_violations.py` is what caught it.
            #
            # A margin is left at both ends so the injector has room to move a
            # date clearly outside the span without landing on a boundary.
            window_start, window_end = coverage_windows[member.member_identifier]
            service_day = rng.randrange(window_start + 5, window_end - 5)
            charge = rng.randrange(5_000, 400_000)

            claim = ClaimRecord(
                claim_identifier=f"CLM{index:07d}",
                member_identifier=member.member_identifier,
                provider_tax_identifier=provider.provider_tax_identifier,
                clp02_claim_status_code=(
                    ClaimStatusCode.DENIED
                    if header_denied
                    else ClaimStatusCode.PROCESSED_AS_PRIMARY
                ),
                header_denied=header_denied,
                is_front_end_rejection=rejected,
                total_charge_amount=charge,
                total_paid_amount=0 if header_denied or rejected else charge * 7 // 10,
                service_date=_date(service_day),
                received_date=_date(service_day + 5),
            )
            claims.append(claim)

            # Header-grain definitions are evaluated ONCE PER CLAIM.
            for name in eligibility.HEADER_GRAIN_DEFINITIONS:
                membership = eligibility.evaluate(name, claim, None)
                accumulator.record_definition_membership(
                    name,
                    in_numerator=membership.in_numerator,
                    in_denominator=membership.in_denominator,
                )

            if rejected:
                # A rejected claim is never adjudicated, so it has no lines.
                # That asymmetry is exactly what makes definition 1 differ from
                # the rest.
                continue

            for line_number in range(1, line_count + 1):
                line_identity = f"{claim_identity}-line-{line_number:02d}"
                line_rng = rng_for(seed, line_identity)
                line = self._line(
                    parameters, claim, line_number, line_identity, line_rng
                )
                lines.append(line)

                for name in eligibility.DEFINITION_NAMES:
                    if eligibility.is_header_grain(name):
                        continue
                    membership = eligibility.evaluate(name, claim, line)
                    accumulator.record_definition_membership(
                        name,
                        in_numerator=membership.in_numerator,
                        in_denominator=membership.in_denominator,
                    )
                    # Dollars at risk: the charge on every line in the governed
                    # definition's NUMERATOR - the first-pass denied population,
                    # patient responsibility not counted, the first-pass exclusions
                    # applied. Decided by the human on 2026-09-28 (U8 code
                    # generation, option A): the earlier rule summed
                    # authorization-defect lines only, which disagreed with the
                    # dollars-at-risk metric's population. Decided here from this
                    # unit's own eligibility rules, never from the semantic layer.
                    if (
                        name == eligibility.GOVERNED_DEFINITION_NAME
                        and membership.in_numerator
                    ):
                        accumulator.record_dollars_at_risk(line.charge_amount)

                if line.carc is not None:
                    remittances.append(
                        RemittanceAdviceRecord(
                            remittance_advice_identifier=f"RA{len(remittances):08d}",
                            claim_identifier=claim.claim_identifier,
                            claim_line_identifier=line.claim_line_identifier,
                            carc=line.carc,
                            adjustment_group_code=line.adjustment_group_code,
                            adjustment_amount=line.charge_amount - line.paid_amount,
                            remittance_date=_date(service_day + 12),
                        )
                    )

        return tuple(claims), tuple(lines), tuple(remittances)

    @staticmethod
    def _draw_line_outcome(weights: dict[str, int], roll: int) -> LineOutcome:
        """Pick one mutually exclusive outcome from integer weights.

        Iterates `LINE_OUTCOMES` in its declared order rather than the dict's,
        so the mapping from roll to outcome is fixed by the module and cannot
        shift if a caller builds the weights dict in a different order.
        """
        position = roll
        for name in LINE_OUTCOMES:
            weight = weights[name]
            if position < weight:
                return LineOutcome(name)
            position -= weight
        # Unreachable: __post_init__ asserts the weights sum to the denominator
        # and the roll is drawn from [0, denominator).
        raise AssertionError(
            f"roll {roll} exceeded the summed line-outcome weights; "
            "GeneratorParameters.__post_init__ should have made this impossible"
        )

    def _line(
        self,
        parameters: GeneratorParameters,
        claim: ClaimRecord,
        line_number: int,
        line_identity: str,
        rng: random.Random,
    ) -> ClaimLineRecord:
        outcome = self._draw_line_outcome(
            parameters.line_outcome_weights, rng.randrange(LINE_OUTCOME_DENOMINATOR)
        )

        is_reversal = outcome is LineOutcome.REVERSAL
        is_duplicate = outcome is LineOutcome.DUPLICATE
        is_patient_responsibility = outcome is LineOutcome.PATIENT_RESPONSIBILITY

        charge = rng.randrange(2_000, 90_000)

        # Each outcome's X12 representation. Every branch is reached by the
        # default weights, and the CARC each one carries is what makes the
        # eligibility module classify the line the way this outcome intends -
        # the two must agree, and `test_outcome_classification` asserts they do
        # rather than leaving the agreement to inspection.
        carc: str | None = None
        group: AdjustmentGroupCode | None = None
        status = ClaimStatusCode.PROCESSED_AS_PRIMARY
        if outcome is LineOutcome.AUTHORIZATION_DEFECT:
            carc = "197"  # precertification/authorization absent
            group = AdjustmentGroupCode.CONTRACTUAL_OBLIGATION
            status = ClaimStatusCode.DENIED
        elif outcome is LineOutcome.OTHER_DENIAL:
            bag = parameters.other_denial_carc_bag
            carc = bag[rng.randrange(len(bag))]
            group = AdjustmentGroupCode.CONTRACTUAL_OBLIGATION
            status = ClaimStatusCode.DENIED
        elif outcome is LineOutcome.DUPLICATE:
            # CARC 18 is "exact duplicate claim/service". A duplicate IS denied
            # at the line, which is why definition 3 counts it - and definitions
            # 4 to 6 exclude it because counting the same service twice inflates
            # the rate. That asymmetry is the whole point of the pair.
            carc = "18"
            group = AdjustmentGroupCode.CONTRACTUAL_OBLIGATION
            status = ClaimStatusCode.DENIED
        elif outcome is LineOutcome.REVERSAL:
            # Status 22 with no CARC: a reversal is not an adjudication outcome
            # at all, so it counts in NEITHER numerator nor denominator once
            # reversals are excluded.
            status = ClaimStatusCode.REVERSAL_OF_PREVIOUS_PAYMENT
        elif outcome is LineOutcome.PATIENT_RESPONSIBILITY:
            # CARC 2 is coinsurance, group PR. This is the line the ungoverned
            # agent miscounts as a denial.
            carc = "2"
            group = AdjustmentGroupCode.PATIENT_RESPONSIBILITY

        denied = status is ClaimStatusCode.DENIED
        paid = 0 if (denied or is_patient_responsibility) else charge * 7 // 10
        responsibility = charge - paid if is_patient_responsibility else 0

        return ClaimLineRecord(
            claim_line_identifier=f"LN{abs(hash_free_id(line_identity)):012d}",
            claim_identifier=claim.claim_identifier,
            service_line_number=line_number,
            procedure_code=f"{rng.randrange(10000, 99999)}",
            charge_amount=charge,
            paid_amount=paid,
            patient_responsibility_amount=responsibility,
            carc=carc,
            adjustment_group_code=group,
            clp02_claim_status_code=status,
            service_date=claim.service_date,
            is_reversal=is_reversal,
            is_duplicate=is_duplicate,
        )


def hash_free_id(identity: str) -> int:
    """A stable numeric identifier from a string, WITHOUT built-in `hash()`.

    `hash()` is per-process randomised, so using it here would make claim line
    identifiers differ between runs of the same seed and break TC-7. Named
    explicitly so the prohibition is visible at the point of temptation.
    """
    return derive_sub_seed(0, identity) % 1_000_000_000_000
