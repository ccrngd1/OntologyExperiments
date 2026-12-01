"""Seeded semantic violations, and the record that says where each one is.

`VC-4` requires the validation gate tested IN BOTH DIRECTIONS as the subject
under test: it rejects each seeded violation shape, and accepts clean data. This
module supplies both sides.

ONE SHAPE PER WORLD (BR3.2). The three shapes are injected into three separate
worlds rather than one combined dirty fixture, because a combined fixture passes
even if two of the three are never detected - the gate reports "non-conformant"
and the test is satisfied while two detections are silently missing.

`InjectedViolation` IS THE ORACLE, AND IT IS NOT CIRCULAR (BR3.3). The injector
knows what it broke because it broke it: the record carries the shape, the
identifier of the row, and the field. A test asserting "the gate found a
violation" proves nothing about WHICH violation; a test asserting the gate
found THIS row and THIS shape cannot pass against a gate that reports a
different defect, or a gate that reports every row.

This is why `world_with()` returns a PAIR. `C5` types it as returning
`GeneratedWorld` alone, and `GeneratedWorld` carries no violation record (`C17`),
so a caller holding only the world cannot reach the oracle - the
`functional-design` review's finding R-01. The pair return is the amendment that
review recommended, taken deliberately and recorded in the code-generation plan.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from meaninggate.synthetic_data.generator import SyntheticWorldGenerator
from meaninggate.synthetic_data.records import (
    AdjustmentGroupCode,
    ClaimStatusCode,
    GeneratedWorld,
    GenerationRequest,
    ViolationShape,
)


class ViolationInjectionError(Exception):
    """A violation could not be injected into the world it was handed.

    Fatal rather than a warning. A fixture that quietly came back CLEAN when it
    was asked for a dirty one would make the gate's rejection test pass for the
    wrong reason - or fail mysteriously - and the whole of `VC-4` rests on these
    fixtures actually carrying the defect they claim.
    """


@dataclass(frozen=True, slots=True)
class InjectedViolation:
    """What was broken, where. The gate's findings are compared against this."""

    shape: ViolationShape
    # The row the defect was written into. For a line-level shape this is the
    # claim line identifier; for the coverage-span shape it is the claim
    # identifier, because the defect is a relationship between a claim's service
    # date and its member's coverage span rather than a property of one row.
    subject_identifier: str
    field_name: str
    # Human-readable, and deliberately NOT the gate's own wording. If this string
    # were copied from the validation shapes file, a test comparing the two would
    # be comparing the gate against itself.
    description: str


def _inject_denied_line_without_reason_code(
    world: GeneratedWorld,
) -> tuple[GeneratedWorld, InjectedViolation]:
    """A line denied at the header with NO CARC explaining why.

    Semantically invalid: X12 adjudication that denies a service line carries an
    adjustment reason. A warehouse row in this state cannot be attributed to any
    denial category, so it silently drops out of every reason-coded rate while
    still counting as a denial in the total - which is exactly the class of
    defect a semantic gate exists to catch before an answer is published.
    """
    for index, line in enumerate(world.claim_lines):
        if line.clp02_claim_status_code is ClaimStatusCode.DENIED and line.carc:
            broken = replace(line, carc=None, adjustment_group_code=None)
            lines = (
                world.claim_lines[:index] + (broken,) + world.claim_lines[index + 1 :]
            )
            return (
                replace(world, claim_lines=lines),
                InjectedViolation(
                    shape=ViolationShape.DENIED_LINE_WITHOUT_REASON_CODE,
                    subject_identifier=line.claim_line_identifier,
                    field_name="carc",
                    description=(
                        "service line denied with no claim adjustment reason code"
                    ),
                ),
            )
    raise ViolationInjectionError(
        "no denied line carrying a CARC was found, so the "
        "denied-line-without-reason-code shape could not be injected. The world "
        "must contain at least one ordinary denial for this fixture to exist."
    )


def _inject_patient_responsibility_typed_as_denial(
    world: GeneratedWorld,
) -> tuple[GeneratedWorld, InjectedViolation]:
    """A `PR`-group line stamped with the DENIED status code.

    This is THE error the whole project is about, injected as a data defect
    rather than a query mistake. Patient responsibility is the member's share of
    an ADJUDICATED and largely PAID claim; typing it as a denial conflates "the
    payor refused" with "the member owes", and the two have different owners,
    different remedies and different dollar consequences.
    """
    for index, line in enumerate(world.claim_lines):
        if (
            line.adjustment_group_code is AdjustmentGroupCode.PATIENT_RESPONSIBILITY
            and line.clp02_claim_status_code is not ClaimStatusCode.DENIED
        ):
            broken = replace(line, clp02_claim_status_code=ClaimStatusCode.DENIED)
            lines = (
                world.claim_lines[:index] + (broken,) + world.claim_lines[index + 1 :]
            )
            return (
                replace(world, claim_lines=lines),
                InjectedViolation(
                    shape=ViolationShape.PATIENT_RESPONSIBILITY_TYPED_AS_DENIAL,
                    subject_identifier=line.claim_line_identifier,
                    field_name="clp02_claim_status_code",
                    description=(
                        "line in the patient-responsibility adjustment group carries "
                        "the denied claim status code"
                    ),
                ),
            )
    raise ViolationInjectionError(
        "no non-denied patient-responsibility line was found, so the "
        "patient-responsibility-typed-as-denial shape could not be injected."
    )


def _inject_service_date_outside_coverage_span(
    world: GeneratedWorld,
) -> tuple[GeneratedWorld, InjectedViolation]:
    """A claim whose service date falls outside its member's coverage span.

    Chosen as the third shape because it is a RELATIONSHIP defect rather than a
    field-level one: no single row is malformed, and only a rule that traverses
    claim to member to coverage span can see it. A gate that only validates rows
    in isolation would pass this world, so this shape is what proves the gate
    reasons over the graph.

    The date used is deliberately far outside the epoch rather than one day past
    the boundary. An off-by-one would be a fair test of the gate's boundary
    arithmetic, but it would ALSO fail for a gate whose comparison is merely
    inclusive-vs-exclusive, which is a different defect. Keeping the two apart
    means a failure here indicts the traversal, not the boundary.
    """
    spans = {span.member_identifier: span for span in world.coverage_spans}
    for index, claim in enumerate(world.claims):
        if claim.member_identifier not in spans:
            continue
        broken = replace(claim, service_date="1900-01-01")
        claims = world.claims[:index] + (broken,) + world.claims[index + 1 :]
        return (
            replace(world, claims=claims),
            InjectedViolation(
                shape=ViolationShape.SERVICE_DATE_OUTSIDE_COVERAGE_SPAN,
                subject_identifier=claim.claim_identifier,
                field_name="service_date",
                description=(
                    "claim service date falls outside the member's coverage span"
                ),
            ),
        )
    raise ViolationInjectionError(
        "no claim with a matching coverage span was found, so the "
        "service-date-outside-coverage-span shape could not be injected."
    )


_INJECTORS = {
    ViolationShape.DENIED_LINE_WITHOUT_REASON_CODE: (
        _inject_denied_line_without_reason_code
    ),
    ViolationShape.PATIENT_RESPONSIBILITY_TYPED_AS_DENIAL: (
        _inject_patient_responsibility_typed_as_denial
    ),
    ViolationShape.SERVICE_DATE_OUTSIDE_COVERAGE_SPAN: (
        _inject_service_date_outside_coverage_span
    ),
}


class ViolationInjector:
    """Produces the clean fixture and the three single-shape dirty fixtures.

    The injector MUTATES NOTHING: every record is frozen, so each shape is
    applied with `dataclasses.replace` and a fresh world is returned. A fixture
    that modified a shared world in place would make the three violation tests
    order-dependent, which the affirmed practice forbids.
    """

    def __init__(self, generator: SyntheticWorldGenerator | None = None) -> None:
        self._generator = generator or SyntheticWorldGenerator()

    def clean_world(
        self, seed: int, *, claim_count: int | None = None
    ) -> GeneratedWorld:
        """The negative control: a world with NO injected violation.

        `VC-4` needs this as much as it needs the dirty fixtures. A gate that
        rejects everything passes all three rejection tests and is useless; only
        an acceptance test on clean data distinguishes a working gate from a
        stuck one.
        """
        world, _ = self._generator.generate(
            GenerationRequest(seed=seed, claim_count=claim_count)
        )
        return world

    def world_with(
        self, shape: ViolationShape, seed: int, *, claim_count: int | None = None
    ) -> tuple[GeneratedWorld, InjectedViolation]:
        """A world carrying EXACTLY ONE violation, with its oracle.

        Returns a PAIR rather than `C5`'s bare `GeneratedWorld`. See this
        module's docstring: the bare return leaves the oracle unreachable.
        """
        if shape not in _INJECTORS:
            raise ViolationInjectionError(
                f"no injector for shape {shape!r}; expected one of "
                f"{[s.value for s in _INJECTORS]}"
            )
        world, _ = self._generator.generate(
            GenerationRequest(seed=seed, claim_count=claim_count)
        )
        return _INJECTORS[shape](world)

    def all_shapes(
        self, seed: int, *, claim_count: int | None = None
    ) -> tuple[tuple[GeneratedWorld, InjectedViolation], ...]:
        """One world per shape, in the enum's declared order.

        Deliberately three worlds and not one. A test iterating this tuple
        asserts each shape against a world where it is the ONLY defect, so a
        gate that detects shape 1 and misses shapes 2 and 3 fails two tests
        rather than passing one.
        """
        return tuple(
            self.world_with(shape, seed, claim_count=claim_count)
            for shape in ViolationShape
        )
