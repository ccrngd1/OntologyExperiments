"""This unit's enumerations for governed tool parameters, and their binding to U4.

WHY THIS UNIT NEEDS ITS OWN ENUMERATIONS. U4's `AbsenceQuery` and `PolicySubject`
take `CohortIdentifier` and `PolicyIdentifier`, which are `str` NewTypes minted from
generated record identifiers. Exposing them to the model would make a governed tool
parameter resolve to `str`, which `AC9.2.3` and `BR4.1` forbid - and it would let the
model type an identifier. So the model chooses from the small closed vocabularies
below, and the coercion site maps each member to U4's identifier FOR THE LOADED
WORLD through `GovernedTermBindings`. U4's `ExpectedRelation` and U5's `MetricName`
and `TimeAnchor` are already enumerations and are used directly.

THE VOCABULARY IS DELIBERATELY SMALL. It covers what the canonical question needs -
the outpatient-imaging notification cohort and its prior-notification policy - and
nothing else. A question about anything else is rejected back to the model by
`BR4.6`, which is the designed behaviour for `AC3.5.3`.

A BINDING MAY BE ABSENT, AND THAT IS STATED, NEVER DEFAULTED. The generated world
assigns procedure groups to policies from the seed, so a given world may hold no
advanced-imaging policy at all (seed 42 holds none) or, in principle, more than one.
Either way the member is left UNBOUND with its reason, and the governed tool returns
that reason to the model as a tool result. Choosing a neighbouring cohort instead
would silently answer a different question - the worst outcome on a governed path.

Imported only by `governed.py`.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

from meaninggate.ontology.terms import CohortIdentifier, PolicyIdentifier

if TYPE_CHECKING:  # pragma: no cover - typing only
    from meaninggate.synthetic_data.records import GeneratedWorld


class MetricListing(StrEnum):
    """Which metric descriptors `list_metrics` returns, by what they return."""

    ALL = "all"
    RATIO = "ratio"
    MONEY = "money"


class GovernedCohort(StrEnum):
    """The notification cohorts the governed model may ask about."""

    ADVANCED_IMAGING_NOTIFICATION_COHORT = "advanced_imaging_notification_cohort"


class GovernedPolicyTopic(StrEnum):
    """The utilization-management policies the governed model may cite."""

    ADVANCED_IMAGING_PRIOR_NOTIFICATION = "advanced_imaging_prior_notification"


#: The generated world's procedure group behind each member. Data, not a guess.
COHORT_PROCEDURE_GROUP: dict[GovernedCohort, str] = {
    GovernedCohort.ADVANCED_IMAGING_NOTIFICATION_COHORT: "advanced imaging",
}
POLICY_PROCEDURE_GROUP: dict[GovernedPolicyTopic, str] = {
    GovernedPolicyTopic.ADVANCED_IMAGING_PRIOR_NOTIFICATION: "advanced imaging",
}


class GovernedTermUnavailable(Exception):
    """A vocabulary member has no single counterpart in the loaded world.

    Raised by a governed tool and returned to the model as that tool's result, in
    the same way as an out-of-enum argument (`BR4.6`): the model may choose again.
    """


@dataclass(frozen=True, slots=True)
class GovernedTermBindings:
    """Each member's U4 identifier in the loaded world, or the reason it has none."""

    cohorts: tuple[tuple[GovernedCohort, CohortIdentifier | None, str], ...]
    policies: tuple[tuple[GovernedPolicyTopic, PolicyIdentifier | None, str], ...]

    def cohort_identifier(self, cohort: GovernedCohort) -> CohortIdentifier:
        for member, identifier, reason in self.cohorts:
            if member is cohort:
                if identifier is None:
                    raise GovernedTermUnavailable(reason)
                return identifier
        raise GovernedTermUnavailable(f"{cohort.value} has no binding in this world")

    def policy_identifier(self, topic: GovernedPolicyTopic) -> PolicyIdentifier:
        for member, identifier, reason in self.policies:
            if member is topic:
                if identifier is None:
                    raise GovernedTermUnavailable(reason)
                return identifier
        raise GovernedTermUnavailable(f"{topic.value} has no binding in this world")


def _policies_for_group(world: GeneratedWorld, group: str) -> tuple[str, ...]:
    return tuple(
        sorted(
            policy.utilization_management_policy_identifier
            for policy in world.utilization_management_policies
            if policy.procedure_group == group
        )
    )


def _exactly_one(identifiers: tuple[str, ...], what: str) -> tuple[str | None, str]:
    if len(identifiers) == 1:
        return identifiers[0], ""
    if not identifiers:
        return None, f"this generated world holds no {what}"
    return None, (
        f"this generated world holds {len(identifiers)} candidates for {what} "
        f"({', '.join(identifiers)}); choosing one would answer a different question"
    )


def bind_governed_terms(world: GeneratedWorld) -> GovernedTermBindings:
    """Bind every member to the loaded world. Deterministic; reads records only."""
    cohorts: tuple[tuple[GovernedCohort, CohortIdentifier | None, str], ...] = ()
    for cohort in GovernedCohort:
        group = COHORT_PROCEDURE_GROUP[cohort]
        policy, reason = _exactly_one(
            _policies_for_group(world, group), f"{group} policy"
        )
        identifier: CohortIdentifier | None = None
        if policy is not None:
            candidates = tuple(
                sorted(
                    c.notification_cohort_identifier
                    for c in world.notification_cohorts
                    if c.utilization_management_policy_identifier == policy
                )
            )
            found, reason = _exactly_one(candidates, f"{group} notification cohort")
            identifier = CohortIdentifier(found) if found is not None else None
        cohorts += ((cohort, identifier, reason),)

    policies: tuple[tuple[GovernedPolicyTopic, PolicyIdentifier | None, str], ...] = ()
    for topic in GovernedPolicyTopic:
        group = POLICY_PROCEDURE_GROUP[topic]
        found, reason = _exactly_one(
            _policies_for_group(world, group), f"{group} policy"
        )
        policies += (
            (topic, PolicyIdentifier(found) if found is not None else None, reason),
        )
    return GovernedTermBindings(cohorts=cohorts, policies=policies)
