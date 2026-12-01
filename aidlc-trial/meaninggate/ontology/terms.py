"""Minted-identifier types and the enumerations both the gate and the traversal need.

WHY THIS IS ITS OWN MODULE. `gate.py` and `traversal.py` both need these names, and
neither may import the other (`D5`, `BR2.8`): the gate's import closure must exclude
the traversal so `VC-4` can be proved before any governed-answer machinery exists. A
shared leaf is the only way to avoid either an import cycle or a duplicated definition
— and a duplicated `NewType` would be two *distinct* types that `mypy` treats as
incompatible, which would break the very check the aliases exist for.

THE ALIASES ARE THE ENFORCEMENT MECHANISM FOR `AC9.2.3`, and the history matters. `C9`
originally annotated four parameter fields as `str`, carrying the provenance claim in a
comment: `# an IRI the ontology minted, not model-supplied prose`. A comment is not a
type. Measured: `get_type_hints(TraversalQuery)['start_node_iri'] is str` evaluated
`True`, so a check written to `AC9.2.3`'s letter - "no parameter is annotated `str`" -
REJECTED the contract's own governed tools.

`C9` was amended on 2026-09-24 (human decision, recorded at
`construction/ontology/functional-design/functional-spec.md` § `OQ-U4-1`) to use the
`NewType` aliases below. `get_type_hints` then returns the alias rather than `str`, so
the mechanised check passes, and `mypy` rejects passing a bare `str` where a minted
identifier is required. That is what makes "this IRI came from the ontology" enforced
rather than asserted.

At run time each alias IS a `str`. The guarantee is static, which is the point: it
catches the mistake at type-check time rather than hoping a reviewer spots it.
"""

from __future__ import annotations

from enum import Enum, StrEnum
from typing import NewType

# --- Minted identifiers -----------------------------------------------------
# Produced by this unit from a record identifier it was given. Never supplied by a
# caller, never by a model. See `model.mint_iri`.

NodeIri = NewType("NodeIri", str)
CohortIdentifier = NewType("CohortIdentifier", str)
PolicyIdentifier = NewType("PolicyIdentifier", str)
SectionIdentifier = NewType("SectionIdentifier", str)


# --- Enumerations -----------------------------------------------------------


class TraversalName(StrEnum):
    """The traversals this unit supports, fixed at design time (`C9`).

    Enumerated rather than a string because a string traversal name would be a
    free-text path into the graph in all but name, and `AC9.2.3` bars a `str`
    parameter on a governed tool.
    """

    PROVIDER_TO_PARENT_HEALTH_SYSTEM = "provider_to_parent_health_system"
    CLAIM_TO_COVERAGE_SPAN = "claim_to_coverage_span"
    LINE_TO_POLICY = "line_to_policy"
    HEALTH_SYSTEM_TO_NOTIFICATION_COHORT = "health_system_to_notification_cohort"


class ExpectedRelation(StrEnum):
    """What an absence query asks about the ABSENCE of.

    One member today. Enumerated anyway, for the same reason as `TraversalName`: the
    parameter type is what `AC9.2.3` actually constrains.
    """

    AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER = "authorization_request_for_cohort_member"


class OutcomeKind(StrEnum):
    """The gate's three outcomes (`C10`, `D1`).

    A DISCRIMINATOR, not a convenience. `U8` must tell a real semantic violation from a
    gate that could not run, across a module boundary where the union's three members
    are not necessarily imported - and it must survive serialization, which `isinstance`
    does not. Callers branch on this field, never on the type.
    """

    CONFORMANT = "conformant"
    NON_CONFORMANT = "non_conformant"
    VALIDATION_ERROR = "validation_error"


class ViolationShapeName(StrEnum):
    """The three shapes `VC-4` requires the gate to reject.

    EXACTLY THREE MEMBERS, and the count is load-bearing (`BR2.11`). The shapes graph
    holds FOUR named shapes: these three plus `rejection_typed_as_denial`, which is a
    gate capability `AC7.2.2` requires and which nothing injects.

    Adding the fourth here would break two things at once: `BR2.6`'s asserted agreement
    with `synthetic-data`'s `ViolationShape` (a set-equality check), and the enumerated
    set of three that `AC3.3.1`-`AC3.3.3` name individually. The project already
    recorded that lesson on 2026-09-17 - adding to an enumerated set breaks the
    criterion, not just the design.
    """

    DENIED_LINE_WITHOUT_REASON_CODE = "denied_line_without_reason_code"
    PATIENT_RESPONSIBILITY_TYPED_AS_DENIAL = "patient_responsibility_typed_as_denial"
    SERVICE_DATE_OUTSIDE_COVERAGE_SPAN = "service_date_outside_coverage_span"


# The fourth named shape in `shapes.ttl`, deliberately NOT a `ViolationShapeName`.
# Named as a constant so the gate and its tests can refer to it without anyone being
# tempted to add it to the enumeration above.
DISJOINTNESS_SHAPE_NAME = "rejection_typed_as_denial"


class SemanticRole(Enum):
    """What an adjustment reason code MEANS, carried as data rather than as a set test.

    `BR1.6`: this is what lets the traversal reach a governing policy from a code. A
    `frozenset` membership test - which is how `synthetic-data`'s independent oracle
    does it - cannot be traversed. The duplication between the two is deliberate and
    argued in that unit: `VC-1`'s diff has no tolerance, so the two sides must be
    independent.
    """

    AUTHORIZATION_DEFECT = "authorization_defect"
    CONTRACTUAL_REDUCTION = "contractual_reduction"
    DUPLICATE_SERVICE = "duplicate_service"
    OTHER_DENIAL = "other_denial"
    PATIENT_RESPONSIBILITY = "patient_responsibility"
