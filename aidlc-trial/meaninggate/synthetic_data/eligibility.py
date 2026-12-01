"""The six denial-rate definitions, as INLINE logic over generated records.

WHY THIS MODULE EXISTS SEPARATELY, and why it must never import the semantic
layer (security-design D2, answering the functional-design review's finding
R-02):

VC-1 proves the governed answer correct by diffing it against the ground-truth
manifest for a ZERO diff. That only means something if the two sides are
genuinely independent. The manifest's numbers come from HERE - decisions this
module makes about records the generator has just created. The semantic layer's
numbers come from SQL compiled from metric definitions authored as data in U5.

If this module imported U5's definitions and evaluated them, both sides would
derive from the same data and the zero diff would reduce to "Python evaluation
of U5's definitions agrees with SQL compilation of U5's definitions" - a useful
cross-check, but NOT an independent oracle, and not what the affirmed
correctness posture requires.

So: this module imports nothing outside `meaninggate.synthetic_data`, and an
import-graph assertion rooted here enforces it.

THE DELIBERATE DUPLICATION. The six membership rules exist twice in this
project: once here as Python, once in U5 as definition data. `team.md` § Code
Style says each eligibility rule has exactly one implementation, "never
additionally re-implemented as a Python filter", because "two divergent versions
of the same exclusion would let VC-3's tolerance quietly absorb the difference".

That reasoning holds for the GOVERNED path, where a tolerance could hide a
divergence. It INVERTS for the oracle: VC-1's diff has NO tolerance, so any
divergence is loud and immediate - which is exactly what an oracle is for. The
two rules apply to different sides of the same comparison. This exception is
argued rather than assumed; if a reviewer disagrees, the resolution is a
`team.md` clarification through the learnings ritual, not a silent removal of
this module.

The negative control that this design makes possible: change one definition's
rule in U5 ALONE, and the diff must go non-zero. That check is deferred to
Bolt 6 because U5 does not exist yet, and it is the negative control for the
whole of VC-1.
"""

from __future__ import annotations

from dataclasses import dataclass

from meaninggate.synthetic_data.records import (
    AdjustmentGroupCode,
    ClaimLineRecord,
    ClaimRecord,
    ClaimStatusCode,
)

# The CARC family the reference implementation treats as a denial. A named value
# set rather than an inline literal (BR2.6).
DENIAL_CARCS: frozenset[str] = frozenset(
    {"16", "18", "27", "29", "50", "96", "197", "204"}
)

# CARC 197 is "precertification/authorization absent" - the authorization-defect
# slice definition 6 isolates.
AUTHORIZATION_DEFECT_CARCS: frozenset[str] = frozenset({"197"})

CONTRACTUAL_REDUCTION_CARCS: frozenset[str] = frozenset({"45"})
DUPLICATE_CARCS: frozenset[str] = frozenset({"18"})

REVERSAL_STATUS_CODES: frozenset[ClaimStatusCode] = frozenset(
    {ClaimStatusCode.REVERSAL_OF_PREVIOUS_PAYMENT}
)


@dataclass(frozen=True, slots=True)
class DefinitionMembership:
    """Whether one line counts toward one definition's numerator/denominator."""

    in_numerator: bool
    in_denominator: bool


# --- The six definitions ----------------------------------------------------
# Named in domain terms rather than by number (Q6). The names are the same ones
# U5's registry will use, because they are the domain's names - but the LOGIC
# below is this module's own.

DEFINITION_NAMES: tuple[str, ...] = (
    "naive_header_with_front_end_rejections",
    "header_grain_with_duplicates_and_reversals",
    "line_grain_with_patient_responsibility_duplicates_and_reversals",
    "line_grain_excluding_reversals_and_duplicates",
    "first_pass_line_denial_rate",
    "authorization_defect_slice",
)

GOVERNED_DEFINITION_NAME = "first_pass_line_denial_rate"
GOVERNED_DEFINITION_VERSION = "4.2"


def _line_is_denied(line: ClaimLineRecord) -> bool:
    """A line is denied if its status says so or its CARC is in the denial set."""
    if line.clp02_claim_status_code is ClaimStatusCode.DENIED:
        return True
    return line.carc is not None and line.carc in DENIAL_CARCS


def _is_patient_responsibility(line: ClaimLineRecord) -> bool:
    return line.adjustment_group_code is AdjustmentGroupCode.PATIENT_RESPONSIBILITY


def naive_header_with_front_end_rejections(
    claim: ClaimRecord, line: ClaimLineRecord | None
) -> DefinitionMembership:
    """Definition 1 - header grain, front-end rejections unioned in.

    The widest definition, and the reason it is widest is the union: a
    front-end rejection is not a denial (BR1.11), but this definition counts it
    anyway. That is the confusion the demonstration exists to surface.

    Evaluated once per CLAIM, so `line` is unused and must be None.
    """
    del line
    return DefinitionMembership(
        in_numerator=claim.header_denied or claim.is_front_end_rejection,
        in_denominator=True,
    )


def header_grain_with_duplicates_and_reversals(
    claim: ClaimRecord, line: ClaimLineRecord | None
) -> DefinitionMembership:
    """Definition 2 - header grain, adjudicated claims only.

    Excludes front-end rejections from the denominator, which is why its
    denominator is smaller than definition 1's.
    """
    del line
    return DefinitionMembership(
        in_numerator=claim.header_denied and not claim.is_front_end_rejection,
        in_denominator=not claim.is_front_end_rejection,
    )


def line_grain_with_patient_responsibility_duplicates_and_reversals(
    claim: ClaimRecord, line: ClaimLineRecord | None
) -> DefinitionMembership:
    """Definition 3 - line grain, counting patient responsibility as a denial.

    Miscounting `PR` as a denial is the single most common real-world error this
    project's thesis is about, so it is one of the six defensible definitions
    rather than a strawman.
    """
    if line is None or claim.is_front_end_rejection:
        return DefinitionMembership(False, False)
    denied = _line_is_denied(line) or _is_patient_responsibility(line)
    return DefinitionMembership(in_numerator=denied, in_denominator=True)


def line_grain_excluding_reversals_and_duplicates(
    claim: ClaimRecord, line: ClaimLineRecord | None
) -> DefinitionMembership:
    """Definition 4 - line grain, reversals and duplicates removed, PR kept."""
    if line is None or claim.is_front_end_rejection:
        return DefinitionMembership(False, False)
    if line.is_reversal or line.is_duplicate:
        return DefinitionMembership(False, False)
    denied = _line_is_denied(line) or _is_patient_responsibility(line)
    return DefinitionMembership(in_numerator=denied, in_denominator=True)


def first_pass_line_denial_rate(
    claim: ClaimRecord, line: ClaimLineRecord | None
) -> DefinitionMembership:
    """Definition 5 - THE GOVERNED DEFINITION, v4.2.

    Line grain, reversals and duplicates excluded, and patient responsibility
    correctly NOT counted as a denial. This is the one the governed path
    computes and the one `governed_denial_rate` in the manifest records.
    """
    if line is None or claim.is_front_end_rejection:
        return DefinitionMembership(False, False)
    if line.is_reversal or line.is_duplicate:
        return DefinitionMembership(False, False)
    if _is_patient_responsibility(line):
        # Eligible population, but NOT a denial. This single exclusion is most
        # of the gap between definitions 4 and 5.
        return DefinitionMembership(in_numerator=False, in_denominator=True)
    return DefinitionMembership(in_numerator=_line_is_denied(line), in_denominator=True)


def authorization_defect_slice(
    claim: ClaimRecord, line: ClaimLineRecord | None
) -> DefinitionMembership:
    """Definition 6 - the CARC 197 authorization-defect slice.

    SHARES ITS DENOMINATOR with definition 5: the same eligible population,
    a narrower numerator. That sharing is explicit on the metric record rather
    than implied by the order of the code (AC7.1.13).
    """
    if line is None or claim.is_front_end_rejection:
        return DefinitionMembership(False, False)
    if line.is_reversal or line.is_duplicate:
        return DefinitionMembership(False, False)
    if _is_patient_responsibility(line):
        return DefinitionMembership(in_numerator=False, in_denominator=True)
    authorization_defect = (
        line.carc is not None and line.carc in AUTHORIZATION_DEFECT_CARCS
    )
    return DefinitionMembership(in_numerator=authorization_defect, in_denominator=True)


# Definitions 1 and 2 are HEADER grain: evaluated once per claim, with no line.
# Definitions 3 to 6 are LINE grain: evaluated once per line.
HEADER_GRAIN_DEFINITIONS: tuple[str, ...] = (
    "naive_header_with_front_end_rejections",
    "header_grain_with_duplicates_and_reversals",
)

_EVALUATORS = {
    "naive_header_with_front_end_rejections": naive_header_with_front_end_rejections,
    "header_grain_with_duplicates_and_reversals": (
        header_grain_with_duplicates_and_reversals
    ),
    "line_grain_with_patient_responsibility_duplicates_and_reversals": (
        line_grain_with_patient_responsibility_duplicates_and_reversals
    ),
    "line_grain_excluding_reversals_and_duplicates": (
        line_grain_excluding_reversals_and_duplicates
    ),
    "first_pass_line_denial_rate": first_pass_line_denial_rate,
    "authorization_defect_slice": authorization_defect_slice,
}

SHARED_DENOMINATOR_GROUPS: tuple[tuple[str, ...], ...] = (
    ("first_pass_line_denial_rate", "authorization_defect_slice"),
)


def evaluate(
    definition_name: str, claim: ClaimRecord, line: ClaimLineRecord | None
) -> DefinitionMembership:
    """Evaluate one definition's membership for one claim or line."""
    try:
        evaluator = _EVALUATORS[definition_name]
    except KeyError as error:
        raise KeyError(
            f"unknown definition {definition_name!r}; expected one of "
            f"{sorted(_EVALUATORS)}"
        ) from error
    return evaluator(claim, line)


def is_header_grain(definition_name: str) -> bool:
    return definition_name in HEADER_GRAIN_DEFINITIONS
