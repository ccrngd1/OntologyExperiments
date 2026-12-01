"""Per-entity sub-seed derivation.

Randomness is OWNED, never global: generators draw from their own
`random.Random` instance and per-entity randomness derives from a stable
function of the root seed and the entity's own identity, so generation order and
newly added fields cannot perturb unrelated entities (BR1.2, BR1.3).

`hash()` IS FORBIDDEN HERE and the reason is not stylistic. `hash()` over a
`str` is randomised per process by PYTHONHASHSEED, so a sub-seed derived from it
would produce a DIFFERENT world on every run of the same seed - breaking TC-7
and NFR1 silently, intermittently, and only across process boundaries. A
determinism check inside one process passes straight over it.

Measured, and committed as `seed-stability-verification.py` in this unit's
nfr-requirements record directory: under two different PYTHONHASHSEED values,
`hash('claim-0001')` returned -3172991151209873675 and -794970058434345834,
while `blake2b` over the same input returned 11635067130330302063 both times.
"""

from __future__ import annotations

import hashlib
import random

# blake2b with an 8-byte digest gives a 64-bit integer, which is ample for
# seeding and cheap. sha256 would work identically; blake2b is faster and its
# digest_size is explicit rather than fixed.
_DIGEST_SIZE = 8


def derive_sub_seed(root_seed: int, entity_identity: str) -> int:
    """A deterministic sub-seed for one entity.

    Stable across processes, platforms and interpreter versions, because
    `hashlib` is specified to be. The canonical encoding is
    `f"{root_seed}:{entity_identity}"` so that the pair round-trips
    unambiguously - a separator that cannot appear in a numeric seed.
    """
    canonical = f"{root_seed}:{entity_identity}".encode()
    digest = hashlib.blake2b(canonical, digest_size=_DIGEST_SIZE).digest()
    return int.from_bytes(digest, "big")


def rng_for(root_seed: int, entity_identity: str) -> random.Random:
    """A `random.Random` instance private to one entity.

    Never the module-level `random` functions: a shared stream would make the
    suite order-dependent and make any later edit invalidate the whole manifest
    (BR1.2, AC9.3.2, AC9.3.5).
    """
    return random.Random(derive_sub_seed(root_seed, entity_identity))


def root_rng(root_seed: int) -> random.Random:
    """The generator's own top-level instance, for world-shaped decisions."""
    return random.Random(root_seed)


def logical_tick(root_seed: int, ordinal: int) -> int:
    """A monotonic logical time derived from the seed. NEVER a wall clock.

    `TC-7` requires byte-identical reruns, and a clock would break them by
    construction (BR2.5, C4).
    """
    return derive_sub_seed(root_seed, f"tick:{ordinal}") % 1_000_000_000
