"""The generator's parameter set, declared as DATA rather than inline literals.

`ADR-017` requires this, and the reason is subtle enough to be worth stating:
the per-rate band in `VC-3` compares the GENERATED world's rates against the
REFERENCE world's committed figures, and those two worlds are DELIBERATELY
DIFFERENT. So the band's centre is not the generated world's true value, which
demotes the band from an oracle to a shape sanity check - and `VC-1`'s exact diff
against the manifest is what actually carries correctness.

If the difference between the two parameter sets were implicit - a consequence
of whatever the new code happened to do - the band would look like an oracle
while being centred on the wrong value. Declaring it as data, with
`deliberately_differs_from_reference` set, is what keeps that honest (BR1.9).

The reference implementation's figures, for comparison rather than for copying:
25.7%, 22.8%, 20.3%, 15.8%, 12.8%, 7.6% over 5,904 rows across 4,000 claims,
spread ratio 3.38x.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

# The reference implementation's MEASURED figures, recorded as data so the band
# test cites one source rather than repeating literals. These were obtained by
# RUNNING `six-denial-rates.py`, not by copying the requirements document - the
# project rule is that a reference document's published figures are an inherited
# assertion until executed.
#
# Ordering is descending, which AC7.1.9 requires the generated world to preserve.
REFERENCE_RATES: tuple[tuple[str, float], ...] = (
    ("naive_header_with_front_end_rejections", 25.7),
    ("header_grain_with_duplicates_and_reversals", 22.8),
    ("line_grain_with_patient_responsibility_duplicates_and_reversals", 20.3),
    ("line_grain_excluding_reversals_and_duplicates", 15.8),
    ("first_pass_line_denial_rate", 12.8),
    ("authorization_defect_slice", 7.6),
)

# VC-3, as narrowed by the team practice of 2026-09-22: plus or minus ONE
# percentage point per rate, not two.
REFERENCE_BAND_POINTS = 1.0

# AC7.1.9's spread band. The reference spread is 25.7 / 7.6 = 3.38x.
SPREAD_RATIO_BAND: tuple[float, float] = (2.87, 4.05)


class LineOutcome(StrEnum):
    """The mutually exclusive adjudication outcomes for one service line.

    A line is EXACTLY ONE of these. Modelling them as independent flags let a
    line be a reversal and a duplicate and denied simultaneously, which X12
    adjudication does not produce, and made the six rates impossible to aim.
    """

    DUPLICATE = "duplicate"
    REVERSAL = "reversal"
    AUTHORIZATION_DEFECT = "authorization_defect"
    OTHER_DENIAL = "other_denial"
    PATIENT_RESPONSIBILITY = "patient_responsibility"
    CLEAN_PAID = "clean_paid"


# Fixed order, so the weighted draw is reproducible independent of dict order.
LINE_OUTCOMES: tuple[str, ...] = tuple(outcome.value for outcome in LineOutcome)


@dataclass(frozen=True, slots=True)
class Rational:
    """A probability as an exact integer pair, never a float.

    A float front-end-rejection rate would put a float in the manifest, and the
    no-JSON-float rule forbids that (BR1.10, BR2.4). It also makes the parameter
    exactly comparable between runs.
    """

    numerator: int
    denominator: int

    def __post_init__(self) -> None:
        if self.denominator <= 0:
            raise ValueError(f"denominator must be positive, got {self.denominator}")
        if not 0 <= self.numerator <= self.denominator:
            raise ValueError(
                f"numerator {self.numerator} must be within [0, {self.denominator}]"
            )

    def draws_true(self, roll: int) -> bool:
        """True when a roll in [0, denominator) falls below the numerator."""
        return roll < self.numerator

    def as_recorded(self) -> dict[str, int]:
        return {"numerator": self.numerator, "denominator": self.denominator}


# The denominator every line-outcome weight is expressed against. Integer
# weights over a fixed denominator make the draw exact and the parameter set
# recordable without a float (BR1.10).
LINE_OUTCOME_DENOMINATOR = 100_000


def _default_probability_ladder() -> dict[str, Rational]:
    """The header-grain ladder: front-end rejection and header denial.

    THESE TWO VALUES WERE SOLVED, NOT GUESSED, and that distinction matters
    enough to record here. An earlier version of this file carried invented
    round numbers (17% header denial, 7% rejection, and an independent line
    ladder). Running the generator showed what that produced: six rates of
    23.6 / 18.8 / 18.5 / 18.3 / 10.5 / 2.5 with a SPREAD OF 9.4x, three of the
    definitions collapsed into a half-point cluster, and the descending order
    wrong. `AC1.1.3` and `AC7.1.9` require each rate within +/-1 point of the
    reference figures and a spread inside [2.87, 4.05]; that world failed both.

    `ADR-017` says the generated world DIFFERS from the reference world, and
    that is still true - every parameter here differs from the spike's, the
    claim and line populations differ, and the band's centre is therefore not
    this world's own true value. But "deliberately different" was never licence
    for the band to FAIL. The band is a demoted oracle, not a waived one: it
    checks that the generated world has the reference world's SHAPE, and the
    exact diff against the manifest carries correctness.

    So these values are the closed-form solution of the six target rates:
      header_denied  h = 22.8%           (definition 2 IS h)
      rejection      r = (25.7 - h)/(1 - h) = 3.756%   (definition 1 = h(1-r)+r)
    """
    return {
        "header_denied": Rational(22_800, LINE_OUTCOME_DENOMINATOR),
    }


def _default_line_outcome_weights() -> dict[str, int]:
    """MUTUALLY EXCLUSIVE line outcomes, as integer weights out of 100,000.

    The previous design drew reversal, duplicate, patient responsibility and
    denial as four INDEPENDENT rolls, which was wrong twice over. A line can be
    a reversal AND a duplicate AND denied at once, which is not a state X12
    adjudication produces; and because the resulting marginals interact, no
    choice of the four probabilities lets the six rates be aimed at a target.
    One categorical draw fixes both: a line is exactly one of these.

    Solved against the reference figures, given that a DUPLICATE carries
    CARC 18 (a denial CARC, which is domain-correct: 18 is "exact duplicate
    claim/service") so it counts in definition 3 while being excluded from
    definitions 4-6, and a REVERSAL carries status 22 and no CARC so it counts
    in neither:

      p_dup   = (20.3 - 15.8 * (1 - p_rev)) / (1 - 15.8)   = 5.907%
      p_rev   = 3.0%                                        (chosen)
      non-excluded fraction                                = 91.093%
      p_auth  = 7.6%  of non-excluded                       = 6.923%
      p_den   = 12.8% of non-excluded                       = 11.660%
      p_other = p_den - p_auth                              = 4.737%
      p_pr    = (15.8 - 12.8)% of non-excluded              = 2.733%

    which reproduces all six rates to within 0.005 of a point and a spread of
    3.38x. See `tests/synthetic_data/test_world.py`.
    """
    return {
        "duplicate": 5_907,
        "reversal": 3_000,
        "authorization_defect": 6_923,
        "other_denial": 4_737,
        "patient_responsibility": 2_733,
        "clean_paid": 76_700,
    }


def _default_line_count_weights() -> dict[int, int]:
    """Relative weights for how many service lines a claim carries.

    Integer weights rather than probabilities, so the draw is exact.
    """
    return {1: 40, 2: 30, 3: 18, 4: 8, 5: 4}


def _default_other_denial_carc_bag() -> tuple[str, ...]:
    """The CARC bag for an ORDINARY denial. CARC codes are STRINGS, never ints.

    Recording them as ints would lose leading zeros and would invite arithmetic
    on a value that is an identifier.

    THIS BAG EXCLUDES 197, 18 AND 45, and each exclusion is load-bearing:
      - 197 is the authorization defect, which is its own outcome with its own
        solved weight. Leaving it in the bag would inflate definition 6 by an
        amount nothing accounts for.
      - 18 is the duplicate CARC, carried by the duplicate outcome.
      - 45 (contractual reduction) is NOT in `DENIAL_CARCS`, so a line drawing
        it would be classified NOT DENIED while having been generated as a
        denial. That silent disagreement between the generator and the
        eligibility module would show up only as a mysteriously low definition 5,
        and the earlier version of this bag contained it.
    """
    return ("16", "27", "29", "50", "96", "204")


@dataclass(frozen=True, slots=True)
class GeneratorParameters:
    """Configuration as data. Every magic number the generator obeys lives here."""

    # 20,000 claims, and the size is a VERIFICATION decision rather than a taste
    # one. The six rates are sample proportions, so their sampling error scales
    # as 1/sqrt(n). Measured across 60 seeds:
    #
    #    claims   worst |delta| vs reference   seeds failing the +/-1pp band
    #     4,000            1.79pp                     8 of 25   (32%)
    #    12,000            1.07pp                     1 of 25
    #    16,000            0.91pp                     0 of 60
    #    20,000            0.71pp                     0 of 60
    #
    # At the reference's own 4,000 claims, +/-1pp is only ~1.5 sigma for the two
    # header definitions (theoretical sd 0.66pp at p=0.228), so roughly a third
    # of seeds fail the band through sampling noise ALONE, with the ladder
    # perfectly centred. A band that a third of seeds fail, asserted on one seed
    # known to pass, is a check that passes by seed selection - the tautology the
    # project's own testing rule warns against. 20,000 claims makes the band
    # hold at every seed tested, with 0.29pp of margin.
    #
    # This also matches recorded intent rather than departing from it: the
    # practices evidence describes the generated world as "a much richer world
    # than the reference's 4,000-claim quarter", and BR1.4 requires only a
    # cardinality sufficient to make all six denominators meaningful. 4,000 is
    # where the REFERENCE figures were measured, not a requirement on this world.
    # Cost is 0.81s to generate ~39,000 lines.
    claim_count: int = 20_000
    front_end_rejection_rate: Rational = field(
        default_factory=lambda: Rational(3_756, LINE_OUTCOME_DENOMINATOR)
    )
    probability_ladder: dict[str, Rational] = field(
        default_factory=_default_probability_ladder
    )
    line_outcome_weights: dict[str, int] = field(
        default_factory=_default_line_outcome_weights
    )
    line_count_weights: dict[int, int] = field(
        default_factory=_default_line_count_weights
    )
    other_denial_carc_bag: tuple[str, ...] = field(
        default_factory=_default_other_denial_carc_bag
    )
    # Scaled with claim_count so the world stays coherent: ~4.4 claims per member
    # over a quarter, and 50 providers per health system so FR1.3's many-to-one
    # roll-up is emphatic rather than incidental. `entities.md` A3 deliberately
    # leaves exact cardinalities to this module.
    member_count: int = 4_500
    provider_count: int = 400
    health_system_count: int = 8
    plan_count: int = 6
    policy_count: int = 4
    synthetic_identifier_prefix: str = "SYN-"

    # ADR-017: recorded as data so the band's displaced centre is visible rather
    # than implicit. Asserted True; a generator that matched the reference
    # parameters would make the band look like an oracle.
    deliberately_differs_from_reference: bool = True

    def __post_init__(self) -> None:
        if not self.deliberately_differs_from_reference:
            raise ValueError(
                "deliberately_differs_from_reference must be True: ADR-017 requires "
                "the generated world to differ from the reference world, and the "
                "difference to be declared rather than implicit"
            )
        if self.claim_count <= 0:
            raise ValueError(f"claim_count must be positive, got {self.claim_count}")
        total = sum(self.line_outcome_weights.values())
        if total != LINE_OUTCOME_DENOMINATOR:
            raise ValueError(
                f"line_outcome_weights must sum to exactly "
                f"{LINE_OUTCOME_DENOMINATOR}, got {total}. The outcomes are mutually "
                "exclusive and exhaustive, so a sum that is short would leave a "
                "silent gap that the weighted draw would absorb into the last "
                "bucket, and a sum that is over would make the last buckets "
                "unreachable - either way the six rates would drift away from the "
                "solved values without any check failing here."
            )
        missing = sorted(set(LINE_OUTCOMES) - set(self.line_outcome_weights))
        if missing:
            raise ValueError(
                f"line_outcome_weights lacks required outcomes {missing}; every "
                f"outcome in {list(LINE_OUTCOMES)} must carry a weight, even a "
                "weight of zero, so that a dropped key cannot pass as a zero rate"
            )
        unknown = sorted(set(self.line_outcome_weights) - set(LINE_OUTCOMES))
        if unknown:
            raise ValueError(f"line_outcome_weights carries unknown outcomes {unknown}")

    def as_recorded(self) -> dict[str, object]:
        """The form the ground-truth manifest records. No floats anywhere."""
        return {
            "claim_count": self.claim_count,
            "front_end_rejection_rate": self.front_end_rejection_rate.as_recorded(),
            "probability_ladder": {
                name: value.as_recorded()
                for name, value in sorted(self.probability_ladder.items())
            },
            "line_outcome_weights": {
                name: weight
                for name, weight in sorted(self.line_outcome_weights.items())
            },
            "line_outcome_denominator": LINE_OUTCOME_DENOMINATOR,
            "line_count_weights": {
                str(count): weight
                for count, weight in sorted(self.line_count_weights.items())
            },
            "other_denial_carc_bag": list(self.other_denial_carc_bag),
            "member_count": self.member_count,
            "provider_count": self.provider_count,
            "health_system_count": self.health_system_count,
            "plan_count": self.plan_count,
            "policy_count": self.policy_count,
            "deliberately_differs_from_reference": (
                self.deliberately_differs_from_reference
            ),
        }
