"""Named value sets: codes with their code system and their INTENT (`BR1.2`).

The reference spike held these as module constants; here they are addressable data that
a metric definition cites by name. That is what makes `BR1.2` checkable - check 47
asserts no definition carries a bare code literal, and a definition can only avoid one
by naming a set declared here.

Carrying the INTENT as data rather than as a comment is this project's own thesis
applied to its own source: the comment is exactly what the ungoverned agent does not
get.
"""

from __future__ import annotations

from dataclasses import dataclass

from meaninggate.semantic_layer.terms import CodeSystem, ValueSetName


@dataclass(frozen=True, slots=True)
class NamedValueSet:
    """A set of codes from one code system, with why it exists in domain terms."""

    value_set_name: ValueSetName
    code_system: CodeSystem
    member_codes: tuple[str, ...]
    intent: str

    def __post_init__(self) -> None:
        if not self.member_codes:
            raise ValueError(
                f"value set {self.value_set_name!r} is empty; an empty value set is a "
                "definition error, not an empty population"
            )
        if len(set(self.member_codes)) != len(self.member_codes):
            raise ValueError(
                f"value set {self.value_set_name!r} repeats a code: {self.member_codes}"
            )


def _name(text: str) -> ValueSetName:
    return ValueSetName(text)


DENIAL_ADJUSTMENT_REASON_CODES = NamedValueSet(
    value_set_name=_name("denial_adjustment_reason_codes"),
    code_system=CodeSystem.ADJUSTMENT_REASON_CODE,
    member_codes=("16", "18", "27", "29", "50", "96", "197", "204"),
    intent=(
        "The CARC family the reference implementation treats as a denial. Exactly the "
        "eight "
        "codes synthetic-data's DENIAL_CARCS holds; check 46's sibling assertion "
        "compares "
        "the two sets across the units rather than assuming they agree."
    ),
)

AUTHORIZATION_DEFECT_REASON_CODES = NamedValueSet(
    value_set_name=_name("authorization_defect_reason_codes"),
    code_system=CodeSystem.ADJUSTMENT_REASON_CODE,
    member_codes=("197",),
    intent=(
        "CARC 197 is precertification or authorization absent - the slice definition 6 "
        "isolates, and the one the governed answer's root cause resolves to."
    ),
)

DUPLICATE_REASON_CODES = NamedValueSet(
    value_set_name=_name("duplicate_reason_codes"),
    code_system=CodeSystem.ADJUSTMENT_REASON_CODE,
    member_codes=("18",),
    intent=(
        "A duplicate is identified by its REASON code, never by the adjustment type "
        "code. "
        "MEASURED: reading ADJ_TYP_CD='D' as duplicate drives definitions 5 and 6 to "
        "numerator zero, because that value means DENIED."
    ),
)

REVERSAL_ADJUSTMENT_TYPE_CODES = NamedValueSet(
    value_set_name=_name("reversal_adjustment_type_codes"),
    code_system=CodeSystem.ADJUSTMENT_TYPE_CODE,
    member_codes=("R",),
    intent=(
        "A reversal is identified by the adjustment TYPE code. The same column's 'D' "
        "means "
        "denied and 'P' means patient responsibility - one character apart, opposite "
        "meanings about who owes the money."
    ),
)

PATIENT_RESPONSIBILITY_GROUP_CODES = NamedValueSet(
    value_set_name=_name("patient_responsibility_group_codes"),
    code_system=CodeSystem.ADJUSTMENT_GROUP_CODE,
    member_codes=("PR",),
    intent=(
        "X12 CAS01 group code PR. Counting patient responsibility as a denial is the "
        "single "
        "most common real-world error this project's thesis is about, which is why it "
        "is one "
        "of the six defensible definitions rather than a strawman."
    ),
)

DENIED_CLAIM_STATUS_CODES = NamedValueSet(
    value_set_name=_name("denied_claim_status_codes"),
    code_system=CodeSystem.CLAIM_STATUS_CODE,
    member_codes=("4",),
    intent=(
        "X12 CLP02 status 4, denied. Declared for completeness and used by NO "
        "line-grain "
        "definition: the warehouse row carries the CLAIM's status, so testing it at "
        "line "
        "grain inflates definition 3 from 191 to 403. MEASURED."
    ),
)

DENIED_ADJUSTMENT_TYPE_CODES = NamedValueSet(
    value_set_name=_name("denied_adjustment_type_codes"),
    code_system=CodeSystem.ADJUSTMENT_TYPE_CODE,
    member_codes=("D",),
    intent=(
        "The adjustment TYPE code's denial marker. Declared because it is the subject "
        "of this "
        "unit's most instructive trap, and used by NO definition: reading 'D' as the "
        "duplicate "
        "marker excludes every denied line and drives definitions 5 and 6 to numerator "
        "zero. "
        "The duplicate marker is a REASON code, 18. 'D' and 'P' are one character "
        "apart and "
        "mean opposite things about who owes the money."
    ),
)

ALL_VALUE_SETS: tuple[NamedValueSet, ...] = (
    DENIAL_ADJUSTMENT_REASON_CODES,
    AUTHORIZATION_DEFECT_REASON_CODES,
    DUPLICATE_REASON_CODES,
    REVERSAL_ADJUSTMENT_TYPE_CODES,
    PATIENT_RESPONSIBILITY_GROUP_CODES,
    DENIED_CLAIM_STATUS_CODES,
    DENIED_ADJUSTMENT_TYPE_CODES,
)

BY_NAME: dict[ValueSetName, NamedValueSet] = {
    value_set.value_set_name: value_set for value_set in ALL_VALUE_SETS
}


def resolve(value_set_name: ValueSetName) -> NamedValueSet:
    """Resolve a set by name, refusing an unknown one rather than returning empty."""
    try:
        return BY_NAME[value_set_name]
    except KeyError as error:
        raise KeyError(
            f"unknown value set {value_set_name!r}; expected one of {sorted(BY_NAME)}"
        ) from error
