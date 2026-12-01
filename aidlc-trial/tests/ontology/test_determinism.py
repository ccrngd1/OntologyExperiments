"""Determinism of the graph: cicd checks 2-7.

These come first because a non-deterministic IRI would invalidate every later check
while looking fine in a single run. `VC-2` requires run-to-run identity of the governed
answer and a `GraphPath` is part of that answer, so an identity minted from a counter
would make every path differ between runs while describing the same traversal — and no
test of the numeric rate would notice.
"""

from __future__ import annotations

import ast
import random

from meaninggate.ontology.materialise import materialise
from meaninggate.synthetic_data.violations import ViolationInjector
from tests.ontology._support import (
    PLANTED_CLOCK_READ,
    SMALL_WORLD_CLAIMS,
    parse,
    run_python,
    unit_module_paths,
)

# Calls that read a wall clock or generate a non-derived identity.
FORBIDDEN_CALLS: frozenset[tuple[str, str]] = frozenset(
    {
        ("datetime", "now"),
        ("datetime", "today"),
        ("datetime", "utcnow"),
        ("date", "today"),
        ("time", "time"),
        ("time", "monotonic"),
        ("time", "perf_counter"),
        ("time", "time_ns"),
        ("uuid", "uuid1"),
        ("uuid", "uuid4"),
    }
)


def _clock_and_identity_offenders(tree: ast.Module, label: str) -> list[str]:
    """Every wall-clock read, uuid call or builtin `hash()` in a syntax tree."""
    offenders: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Name) and func.id == "hash":
            offenders.append(f"{label}:{node.lineno} calls hash()")
        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
            if (func.value.id, func.attr) in FORBIDDEN_CALLS:
                offenders.append(
                    f"{label}:{node.lineno} calls {func.value.id}.{func.attr}()"
                )
    return offenders


def test_materialising_one_world_twice_yields_identical_triples() -> None:
    """Check 2, `NFR1.1`. Same world in, same triple set out."""
    injector = ViolationInjector()
    first = materialise(injector.clean_world(42, claim_count=SMALL_WORLD_CLAIMS))
    second = materialise(injector.clean_world(42, claim_count=SMALL_WORLD_CLAIMS))
    assert set(first) == set(second)
    assert len(first) == len(second)


def test_a_different_seed_yields_a_different_graph() -> None:
    """Check 3. NEGATIVE CONTROL for the test above.

    Without this, the identity test passes against a materialiser that ignores its input
    and returns a constant graph — the most comprehensively deterministic materialiser
    possible, and completely useless.
    """
    injector = ViolationInjector()
    forty_two = materialise(injector.clean_world(42, claim_count=SMALL_WORLD_CLAIMS))
    forty_three = materialise(injector.clean_world(43, claim_count=SMALL_WORLD_CLAIMS))
    assert set(forty_two) != set(forty_three)


def test_minted_iris_are_identical_across_a_fresh_interpreter() -> None:
    """Check 4, `NFR2.2`, `TC-7`. The check an in-process test cannot make.

    An in-process comparison passes against an identity derived from `hash()`, because
    `hash()` over a `str` is stable WITHIN a process and randomised BETWEEN processes.
    Only a fresh interpreter observes that.
    """
    here = sorted(
        str(subject)
        for subject in set(
            materialise(ViolationInjector().clean_world(42, claim_count=120)).subjects()
        )
    )
    there = run_python(
        "from meaninggate.ontology.materialise import materialise\n"
        "from meaninggate.synthetic_data.violations import ViolationInjector\n"
        "g = materialise(ViolationInjector().clean_world(42, claim_count=120))\n"
        "print(chr(10).join(sorted(str(s) for s in set(g.subjects()))))\n"
    )
    assert here == there.splitlines()


def test_no_clock_uuid_or_builtin_hash_on_any_path() -> None:
    """Check 5, `NFR1.2`. AST scan over every module in the unit.

    `hash()` is the dangerous one: per-process randomised over `str`, so an identity
    derived from it breaks reproducibility intermittently and only across process
    boundaries. `model.py` deliberately imports nothing from `datetime`; this asserts
    nothing else sneaks one in either.
    """
    offenders: list[str] = []
    for path in unit_module_paths():
        offenders.extend(_clock_and_identity_offenders(parse(path), path.name))
    assert not offenders, (
        f"wall-clock reads, uuid calls or hash() on the graph path: {offenders}"
    )


def test_the_clock_scan_detects_a_planted_call() -> None:
    """Check 6. NEGATIVE CONTROL for the scan above.

    Without it, the scan passes against a scanner that finds nothing ever — which is
    what an AST scan silently becomes if its node matching is wrong.
    """
    planted = _clock_and_identity_offenders(
        ast.parse(PLANTED_CLOCK_READ), "planted-fixture"
    )
    assert planted, "the scan failed to detect a planted datetime.now() call"
    assert any("datetime.now" in offender for offender in planted)


def test_importing_every_module_mutates_no_global_random_state() -> None:
    """Check 7, `NFR13.1`. In a SUBPROCESS, because the state must start pristine.

    A module with an import-time side effect on process-global state makes every suite
    that imports it order-dependent — the defect `synthetic-data`'s own rules call
    out in the reference spike.
    """
    # Disturb the local stream first, so a false pass cannot come from both snapshots
    # happening to be the initial state.
    for _ in range(50):
        random.random()

    result = run_python(
        "import random\n"
        "before = random.getstate()\n"
        "import importlib, pkgutil\n"
        "import meaninggate.ontology as pkg\n"
        "for info in pkgutil.iter_modules(pkg.__path__):\n"
        "    importlib.import_module(f'{pkg.__name__}.{info.name}')\n"
        "after = random.getstate()\n"
        "print('IDENTICAL' if before == after else 'MUTATED')\n"
    )
    assert result == "IDENTICAL", (
        "importing this unit's modules changed the global random state"
    )
