"""Determinism and seed hygiene: cicd checks 2-6.

These come FIRST, before the generator's own behaviour is tested, because
`TC-7`'s byte-identical rerun is the property everything else in this unit
depends on. `VC-1`'s zero diff compares a manifest against a governed answer; if
the world is not reproducible, the manifest is not an oracle and the diff means
nothing. Getting `seeding.py` wrong is the single most expensive mistake
available here.
"""

from __future__ import annotations

import ast
import random

from meaninggate.synthetic_data.generator import SyntheticWorldGenerator
from meaninggate.synthetic_data.manifest import serialize
from meaninggate.synthetic_data.records import GenerationRequest
from tests.synthetic_data._u4_support import (
    parse,
    run_python,
    unit_module_paths,
    world_fingerprint,
)

_SMALL = 600  # enough for every denominator; small enough to run repeatedly


def _generate(seed: int, claim_count: int = _SMALL):
    return SyntheticWorldGenerator().generate(
        GenerationRequest(seed=seed, claim_count=claim_count)
    )


def test_two_generations_at_one_seed_are_byte_identical() -> None:
    """Check 2, `AC5.1.5`. Subject is the world and the manifest."""
    first_world, first_manifest = _generate(42)
    second_world, second_manifest = _generate(42)

    assert world_fingerprint(first_world) == world_fingerprint(second_world)
    assert serialize(first_manifest) == serialize(second_manifest)


def test_a_different_seed_produces_a_different_world() -> None:
    """Check 5. NEGATIVE CONTROL for the test above.

    Without this, the byte-equality test passes against a generator that ignores
    its seed entirely and returns a constant world - which is the most
    comprehensively deterministic generator possible and completely useless.
    """
    world_42, manifest_42 = _generate(42)
    world_43, manifest_43 = _generate(43)

    assert world_fingerprint(world_42) != world_fingerprint(world_43)
    assert serialize(manifest_42) != serialize(manifest_43)


def test_byte_identical_after_a_thousand_global_draws() -> None:
    """Check 3, `AC9.3.5`. Disturb the global stream, then compare to a fresh one.

    THIS IS THE REAL CONTENT OF THE CONSTRAINT. A fresh-process-only check passes
    against a generator that draws from the module-level `random` stream, because
    a fresh process has a fresh stream. Only by perturbing the global stream in
    THIS process and still matching a pristine subprocess does the assertion
    show that the generator never touches it.
    """
    for _ in range(1000):
        random.random()

    disturbed_world, disturbed_manifest = _generate(42)

    pristine = run_python(
        "from meaninggate.synthetic_data.generator import SyntheticWorldGenerator\n"
        "from meaninggate.synthetic_data.records import GenerationRequest\n"
        "from meaninggate.synthetic_data.manifest import serialize\n"
        "import dataclasses\n"
        f"w, m = SyntheticWorldGenerator().generate("
        f"GenerationRequest(seed=42, claim_count={_SMALL}))\n"
        "print(repr(dataclasses.astuple(w)))\n"
        "print(serialize(m))\n"
    )
    pristine_world, pristine_manifest = pristine.split("\n", 1)

    assert world_fingerprint(disturbed_world).decode() == pristine_world
    assert serialize(disturbed_manifest).strip() == pristine_manifest.strip()


def test_no_builtin_hash_on_any_generation_path() -> None:
    """Check 4, `NFR1.4`. AST scan for a `hash(` call in this unit.

    `hash()` over a `str` is randomised per process, so a sub-seed derived from
    it would break `TC-7` INTERMITTENTLY and only across process boundaries -
    the worst possible failure mode, invisible to every in-process test.
    """
    offenders: list[str] = []
    for path in unit_module_paths():
        for node in ast.walk(parse(path)):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "hash"
            ):
                offenders.append(f"{path.name}:{node.lineno}")
    assert not offenders, (
        f"built-in hash() called at {offenders}. It is per-process randomised over "
        "str, so a seed derived from it breaks byte-identical reruns across "
        "processes. Use seeding.derive_sub_seed, which uses blake2b."
    )


def test_importing_every_module_mutates_no_global_random_state() -> None:
    """Check 6, `AC9.3.2`. In a SUBPROCESS, because state must start pristine.

    The existing reference spike seeds the global RNG at import time, which makes
    any suite importing it order-dependent. This asserts this unit does not.
    """
    result = run_python(
        "import random\n"
        "before = random.getstate()\n"
        "import importlib, pkgutil\n"
        "import meaninggate.synthetic_data as pkg\n"
        "for info in pkgutil.iter_modules(pkg.__path__):\n"
        "    importlib.import_module(f'{pkg.__name__}.{info.name}')\n"
        "after = random.getstate()\n"
        "print('IDENTICAL' if before == after else 'MUTATED')\n"
    )
    assert result == "IDENTICAL", (
        "importing this unit's modules changed the global random state. A module "
        "with an import-time side effect on process-global state makes every "
        "suite that imports it order-dependent."
    )
