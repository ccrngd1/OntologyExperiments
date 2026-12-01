"""Seeded violation fixtures: cicd checks 41-43.

`VC-4` requires the validation gate tested in BOTH DIRECTIONS. This module tests
the FIXTURES rather than the gate - the gate lives in U6 and does not exist yet.
That distinction matters: if the fixtures do not actually carry the defects they
claim, then U6's gate tests will pass or fail for reasons that have nothing to do
with the gate.

THREE SHAPES, THREE SEPARATE FUNCTIONS, THREE SEPARATE WORLDS. One combined dirty
fixture would pass even if two of the three were never produced (`BR3.2`).
"""

from __future__ import annotations

import pytest

from meaninggate.synthetic_data.records import (
    AdjustmentGroupCode,
    ClaimStatusCode,
    ViolationShape,
)
from meaninggate.synthetic_data.violations import ViolationInjector

_SMALL = 900
_SEED = 7


@pytest.fixture(scope="module")
def injector() -> ViolationInjector:
    return ViolationInjector()


def _clean(injector: ViolationInjector):
    return injector.clean_world(_SEED, claim_count=_SMALL)


def _dirty(injector: ViolationInjector, shape: ViolationShape):
    return injector.world_with(shape, _SEED, claim_count=_SMALL)


def test_denied_line_without_reason_code_is_injected_alone(injector) -> None:
    """Check 41, `AC9.7.1`. Shape one, in a world where it is the only defect."""
    clean = _clean(injector)
    dirty, oracle = _dirty(injector, ViolationShape.DENIED_LINE_WITHOUT_REASON_CODE)

    assert oracle.shape is ViolationShape.DENIED_LINE_WITHOUT_REASON_CODE
    broken = next(
        line
        for line in dirty.claim_lines
        if line.claim_line_identifier == oracle.subject_identifier
    )
    assert broken.clp02_claim_status_code is ClaimStatusCode.DENIED
    assert broken.carc is None, "the defect IS the missing reason code"

    # And it is the ONLY line differing from the clean world.
    differences = _differing_lines(clean, dirty)
    assert differences == [oracle.subject_identifier]


def test_patient_responsibility_typed_as_denial_is_injected_alone(injector) -> None:
    """Check 41, `AC9.7.1`. Shape two: the error this whole project is about."""
    clean = _clean(injector)
    dirty, oracle = _dirty(
        injector, ViolationShape.PATIENT_RESPONSIBILITY_TYPED_AS_DENIAL
    )

    assert oracle.shape is ViolationShape.PATIENT_RESPONSIBILITY_TYPED_AS_DENIAL
    broken = next(
        line
        for line in dirty.claim_lines
        if line.claim_line_identifier == oracle.subject_identifier
    )
    assert broken.adjustment_group_code is AdjustmentGroupCode.PATIENT_RESPONSIBILITY
    assert broken.clp02_claim_status_code is ClaimStatusCode.DENIED, (
        "the defect is a PR-group line carrying the denied status code"
    )
    assert _differing_lines(clean, dirty) == [oracle.subject_identifier]


def test_service_date_outside_coverage_span_is_injected_alone(injector) -> None:
    """Check 41, `AC9.7.1`. Shape three: a RELATIONSHIP defect, not a field one.

    No single row is malformed here. Only a rule that traverses claim to member to
    coverage span can see it, which is what makes this shape the one that proves
    the gate reasons over the graph rather than validating rows in isolation.
    """
    clean = _clean(injector)
    dirty, oracle = _dirty(injector, ViolationShape.SERVICE_DATE_OUTSIDE_COVERAGE_SPAN)

    assert oracle.shape is ViolationShape.SERVICE_DATE_OUTSIDE_COVERAGE_SPAN
    broken = next(
        claim
        for claim in dirty.claims
        if claim.claim_identifier == oracle.subject_identifier
    )
    span = next(
        s
        for s in dirty.coverage_spans
        if s.member_identifier == broken.member_identifier
    )
    assert not (span.effective_date <= broken.service_date <= span.termination_date), (
        f"service date {broken.service_date} must fall OUTSIDE "
        f"[{span.effective_date}, {span.termination_date}]"
    )
    # Every claim line is untouched: the defect is at the claim.
    assert _differing_lines(clean, dirty) == []


def test_the_injector_record_has_exactly_one_member_and_names_the_shape(
    injector,
) -> None:
    """Check 42, `AC9.7.2`. Asserted against the INJECTOR'S OWN record.

    Never against the gate's view. Using the gate to certify its own fixture is
    the circularity `BR3.3` forbids: a gate that reported "one violation" for
    every world would satisfy such a test while detecting nothing.
    """
    produced = injector.all_shapes(_SEED, claim_count=_SMALL)
    assert len(produced) == len(ViolationShape)

    shapes = [oracle.shape for _, oracle in produced]
    assert shapes == list(ViolationShape), "one world per shape, in declared order"
    assert len(set(shapes)) == len(shapes), "each shape appears exactly once"

    for _, oracle in produced:
        assert oracle.subject_identifier
        assert oracle.field_name
        assert oracle.description


def test_the_clean_world_carries_an_empty_injected_set(injector) -> None:
    """Check 43. NEGATIVE CONTROL / clean control.

    Without this, the gate's ACCEPTANCE direction is untested and `VC-4` is only
    half proved: a gate that rejects everything passes all three rejection tests.

    The clean world is asserted to have none of the three defects, checked
    positively rather than by the absence of an injector call.
    """
    clean = injector.clean_world(_SEED, claim_count=_SMALL)

    denied_without_reason = [
        line.claim_line_identifier
        for line in clean.claim_lines
        if line.clp02_claim_status_code is ClaimStatusCode.DENIED and line.carc is None
    ]
    assert not denied_without_reason, (
        f"the clean world already contains shape 1 at {denied_without_reason[:3]}; "
        "the acceptance test would then be asserting the gate accepts dirty data"
    )

    pr_typed_as_denial = [
        line.claim_line_identifier
        for line in clean.claim_lines
        if line.adjustment_group_code is AdjustmentGroupCode.PATIENT_RESPONSIBILITY
        and line.clp02_claim_status_code is ClaimStatusCode.DENIED
    ]
    assert not pr_typed_as_denial, (
        f"the clean world already contains shape 2 at {pr_typed_as_denial[:3]}"
    )

    spans = {span.member_identifier: span for span in clean.coverage_spans}
    outside = [
        claim.claim_identifier
        for claim in clean.claims
        if claim.member_identifier in spans
        and not (
            spans[claim.member_identifier].effective_date
            <= claim.service_date
            <= spans[claim.member_identifier].termination_date
        )
    ]
    assert not outside, f"the clean world already contains shape 3 at {outside[:3]}"


def test_the_service_date_violation_moves_the_date_not_the_span(injector) -> None:
    """The coverage span is never corrupted; only the claim's date moves.

    Corrupting the span would make the violation a DIFFERENT defect from the one
    the oracle names - and it would move every claim for that member out of
    coverage at once, so the "exactly one violation" claim would be false while
    the gate still reported a violation.
    """
    clean = injector.clean_world(_SEED, claim_count=_SMALL)
    dirty, oracle = _dirty(injector, ViolationShape.SERVICE_DATE_OUTSIDE_COVERAGE_SPAN)

    assert clean.coverage_spans == dirty.coverage_spans, (
        "the coverage spans must be byte-identical between the clean and dirty worlds"
    )
    assert oracle.field_name == "service_date"

    # strict=True: the injector must not add or drop a claim, only alter one.
    # A length change would make the positional comparison below meaningless.
    differing = [
        claim.claim_identifier
        for clean_claim, claim in zip(clean.claims, dirty.claims, strict=True)
        if clean_claim != claim
    ]
    assert differing == [oracle.subject_identifier], (
        f"exactly one claim must differ, got {differing}"
    )


def test_an_unknown_shape_is_refused(injector) -> None:
    """A fixture that silently came back CLEAN would be worse than an error.

    `VC-4` rests entirely on these fixtures carrying the defect they claim, so a
    request the injector cannot satisfy fails loudly rather than returning the
    world unchanged.
    """
    from meaninggate.synthetic_data.violations import ViolationInjectionError

    class NotAShape:
        pass

    with pytest.raises(ViolationInjectionError):
        injector.world_with(NotAShape(), _SEED, claim_count=_SMALL)  # type: ignore[arg-type]


def _differing_lines(clean, dirty) -> list[str]:
    """Identifiers of claim lines that differ between two worlds."""
    assert len(clean.claim_lines) == len(dirty.claim_lines)
    return [
        dirty_line.claim_line_identifier
        for clean_line, dirty_line in zip(
            clean.claim_lines, dirty.claim_lines, strict=True
        )
        if clean_line != dirty_line
    ]
