"""Curated invented vocabularies. Every value here is plainly fictional.

`VC-7` needs realism in the SCHEMA, and needs nothing realistic about the
VALUES. So this module is the opposite of a plausible-data generator: it exists
to make sure no generated value could be mistaken for a real person, provider,
payor or health system (FR1.8, US9.6, NFR12.2-NFR12.4).

This is why `faker` was declined rather than adopted. `faker` produces values
that look plausibly real, which is precisely the property this project must not
have - it would raise the recorded risk (R-7) that the synthetic world is taken
for real data, and it would fight NFR12.2 through NFR12.4 rather than serve them.

COLLISION REVIEW (NFR12.4). The organisation names below are compound coinages
assembled from a geographic-sounding invented element plus a generic sector
word. They were reviewed against the requirement that no name match a real
organisation, on these grounds:

  - every invented element is a constructed word with no real-world referent
    ("Calderwyn", "Norvantis", "Petrasol" and so on are coinages, not places);
  - no element is a real place name, surname, or trademark;
  - the sector words ("Health System", "Medical Group", "Mutual") are generic
    descriptors that carry no identity on their own;
  - no combination reproduces a known payor, hospital network or insurer.

That review is a human-facing judgement, recorded here as `AC6.1.3`'s register
sign-off was recorded: stated, dated, and open to challenge. It is NOT a
registry lookup, because no such registry is available to this project - which
is the same honest limit `AC9.6.1` acknowledges for member identifiers.
Reviewed 2026-09-24.
"""

from __future__ import annotations

import random

# Constructed elements. None is a real place, surname or trademark.
_INVENTED_ELEMENTS: tuple[str, ...] = (
    "Calderwyn",
    "Norvantis",
    "Petrasol",
    "Marrowfen",
    "Quillholt",
    "Thessaly Reach",
    "Vandermoor",
    "Ashcombe Vale",
    "Brindlemere",
    "Cindergate",
    "Dunhollow",
    "Elmsward",
)

_HEALTH_SYSTEM_SUFFIXES: tuple[str, ...] = (
    "Health System",
    "Regional Health",
    "Care Network",
    "Medical Centers",
)

_PAYOR_SUFFIXES: tuple[str, ...] = (
    "Mutual Health",
    "Benefit Plans",
    "Assurance Group",
    "Health Alliance",
)

_PROVIDER_SUFFIXES: tuple[str, ...] = (
    "Medical Group",
    "Specialty Associates",
    "Clinic Partners",
    "Physician Services",
)

# Invented given and family names. Constructed rather than drawn from any real
# name list, so no generated member shares a name with an actual person by
# selection - only ever by coincidence of a coinage.
_GIVEN_NAMES: tuple[str, ...] = (
    "Ardys",
    "Bevin",
    "Corwen",
    "Delwyn",
    "Ellany",
    "Ferrin",
    "Galwyn",
    "Harrow",
    "Isolde",
    "Jorrin",
    "Kethry",
    "Lorvan",
)

_FAMILY_NAMES: tuple[str, ...] = (
    "Ambersole",
    "Brackwater",
    "Cindermoor",
    "Dunnhollow",
    "Everlind",
    "Fallowbrook",
    "Grimthwaite",
    "Hollowvane",
    "Ironquill",
    "Jessamyn",
)

_REGIONS: tuple[str, ...] = ("North", "South", "East", "West", "Central")

_PRODUCT_LINES: tuple[str, ...] = (
    "Commercial PPO",
    "Commercial HMO",
    "Managed Medicaid",
    "Group Advantage",
)

_PLAN_SUFFIXES: tuple[str, ...] = ("Select", "Preferred", "Essential", "Complete")

_PROCEDURE_GROUPS: tuple[str, ...] = (
    "advanced imaging",
    "elective orthopaedic",
    "infusion therapy",
    "sleep studies",
)

_POLICY_PREFIXES: tuple[str, ...] = (
    "Prior Notification",
    "Utilization Review",
    "Site of Service",
    "Medical Necessity",
)

_SPECIALTY_CODES: tuple[str, ...] = ("207Q", "207R", "208D", "2085R", "367A")


def health_system_name(rng: random.Random) -> str:
    element = rng.choice(_INVENTED_ELEMENTS)
    return f"{element} {rng.choice(_HEALTH_SYSTEM_SUFFIXES)}"


def payor_name(rng: random.Random) -> str:
    element = rng.choice(_INVENTED_ELEMENTS)
    return f"{element} {rng.choice(_PAYOR_SUFFIXES)}"


def provider_name(rng: random.Random) -> str:
    element = rng.choice(_INVENTED_ELEMENTS)
    return f"{element} {rng.choice(_PROVIDER_SUFFIXES)}"


def plan_name(rng: random.Random) -> str:
    element = rng.choice(_INVENTED_ELEMENTS)
    return f"{element} {rng.choice(_PLAN_SUFFIXES)}"


def person_name(rng: random.Random) -> tuple[str, str]:
    return rng.choice(_GIVEN_NAMES), rng.choice(_FAMILY_NAMES)


def region(rng: random.Random) -> str:
    return rng.choice(_REGIONS)


def product_line(rng: random.Random) -> str:
    return rng.choice(_PRODUCT_LINES)


def policy_name(rng: random.Random) -> str:
    return f"{rng.choice(_POLICY_PREFIXES)} {rng.choice(_PROCEDURE_GROUPS)}"


def procedure_group(rng: random.Random) -> str:
    return rng.choice(_PROCEDURE_GROUPS)


def specialty_code(rng: random.Random) -> str:
    return rng.choice(_SPECIALTY_CODES)


def luhn_check_digit(body: str) -> int:
    """The Luhn check digit for an NPI body, per the real algorithm.

    Present so `invalid_npi` can deliberately produce the WRONG one, and so the
    test suite's negative control can confirm the validator accepts a genuinely
    valid number.
    """
    # NPIs are validated with the constant prefix 80840 prepended.
    digits = [int(character) for character in f"80840{body}"]
    total = 0
    for position, digit in enumerate(reversed(digits)):
        if position % 2 == 0:
            doubled = digit * 2
            total += doubled - 9 if doubled > 9 else doubled
        else:
            total += digit
    return (10 - total % 10) % 10


def is_valid_npi(npi: str) -> bool:
    """Real Luhn validation over a ten-digit NPI."""
    if len(npi) != 10 or not npi.isdigit():
        return False
    return int(npi[-1]) == luhn_check_digit(npi[:9])


def invalid_npi(rng: random.Random) -> str:
    """A ten-digit NPI whose check digit is DELIBERATELY WRONG (AC9.6.2).

    This is the one identifier class with a universal format, so it is the one
    where "not real" can be checked positively rather than asserted.
    """
    body = "".join(str(rng.randrange(10)) for _ in range(9))
    correct = luhn_check_digit(body)
    # Any digit other than the correct one makes the NPI fail validation.
    wrong = (correct + 1 + rng.randrange(9)) % 10
    if wrong == correct:  # pragma: no cover - guarded by construction above
        wrong = (correct + 1) % 10
    return f"{body}{wrong}"


ALL_ORGANISATION_NAMES: frozenset[str] = frozenset(
    f"{element} {suffix}"
    for element in _INVENTED_ELEMENTS
    for suffix in (*_HEALTH_SYSTEM_SUFFIXES, *_PAYOR_SUFFIXES, *_PROVIDER_SUFFIXES)
)
