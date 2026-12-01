"""Import boundaries: cicd checks 8-11.

THE GATE'S CLOSURE IS THE LOAD-BEARING ONE. `BR2.8` requires it to exclude the traversal
so that `VC-4` can be proved before any governed-answer machinery exists — a real
capability, not a tidiness rule. It also bounds what a gate failure can implicate.

Check 9 is a control over a control's own validity: an import-graph walk that resolves
nothing passes trivially, which is how a boundary assertion becomes decoration.
`synthetic-data` hit exactly that and had to add a sanity assertion to its register
walk; this unit inherits the fix rather than rediscovering it.
"""

from __future__ import annotations

from tests.ontology._support import UNIT_ROOT, import_closure, run_python

# Fragments that must never appear in this unit's import closure. `traversal` is the one
# the gate specifically must not reach.
FORBIDDEN_FOR_GATE = ("traversal", "semantic_layer", "harness", "verification")


def test_the_gate_closure_excludes_the_traversal() -> None:
    """Check 8, `BR2.8`, `US3.3`. Transitive: one level is trivially defeated."""
    closure = import_closure(UNIT_ROOT / "gate.py")
    offenders = sorted(
        name
        for name in closure
        if any(fragment in name for fragment in FORBIDDEN_FOR_GATE)
    )
    assert not offenders, (
        f"gate.py transitively imports {offenders}. BR2.8 requires the gate to be "
        "runnable with no traversal module present, which is what lets VC-4 be proved "
        "before the governed path exists."
    )


def test_the_import_walk_sees_a_known_present_import() -> None:
    """Check 9. NEGATIVE CONTROL for checks 8 and 10.

    `gate.py` really does import `model` (through `terms` and its own use of the graph),
    so a walk that cannot see that is broken — and a broken walk makes the two boundary
    assertions pass vacuously.
    """
    closure = import_closure(UNIT_ROOT / "gate.py")
    assert "meaninggate.ontology.terms" in closure, (
        f"the import walk resolved nothing useful from gate.py: {sorted(closure)}. "
        "If this fails the walk is broken and checks 8 and 10 are decoration."
    )
    assert len(closure) > 1


def test_no_module_reaches_the_column_register() -> None:
    """Check 10, `NFR4.4`, `BR4.3`. Rooted at EVERY module in the unit.

    The register is `synthetic-data`'s human-facing evidence for `VC-7`; handing it to
    anything on the ungoverned path would dissolve the schema ambiguity the
    demonstration depends on. The full property needs `U6` to exist as a walk target;
    this is the half that can be asserted today.
    """
    closure = import_closure(*(UNIT_ROOT.glob("*.py")))
    assert "meaninggate.synthetic_data.column_register" not in closure, (
        "a module in this unit reaches synthetic-data's column_register"
    )


def test_importing_the_package_loads_no_submodule() -> None:
    """Check 11, `D5`. The check that keeps the lazy surface honest.

    An eager `__init__.py` is what broke the equivalent property in `synthetic-data`:
    importing any submodule executes the package's `__init__` first, so eager re-exports
    put `gate` and `traversal` into `sys.modules` the instant anything imported `model`.

    Must run in a fresh interpreter — this test module has already imported the
    submodules, so an in-process check could not observe the property.
    """
    loaded = run_python(
        "import meaninggate.ontology, sys\n"
        "print(' '.join(sorted(n for n in sys.modules "
        "if n.startswith('meaninggate.ontology.'))))\n"
    )
    assert loaded == "", (
        f"importing the package eagerly loaded {loaded.split()}. PEP 562 "
        "__getattr__ is what keeps the gate's closure narrow; an eager re-export "
        "forfeits it."
    )


def test_one_attribute_access_loads_only_its_own_module() -> None:
    """`D5`, the other half: the lazy surface must actually WORK, not merely be absent.

    Without this, check 11 passes against an `__init__.py` that exports nothing at all.
    """
    loaded = run_python(
        "import meaninggate.ontology as pkg, sys\n"
        "_ = pkg.TraversalName\n"
        "print(' '.join(sorted(n for n in sys.modules "
        "if n.startswith('meaninggate.ontology.'))))\n"
    )
    assert loaded.split() == ["meaninggate.ontology.terms"], (
        f"one attribute access loaded {loaded.split()}; expected only the module that "
        "defines the name"
    )


def test_every_public_name_resolves_and_matches_the_export_map() -> None:
    """The drift guard on the literal `__all__`.

    `__all__` is a literal rather than `sorted(_EXPORTS)` because ruff cannot statically
    resolve a computed one and reports all 27 `TYPE_CHECKING` imports as unused. The
    cost of the literal is that it can drift, so this asserts it does not.
    """
    import meaninggate.ontology as package

    assert sorted(package.__all__) == sorted(package._EXPORTS), (
        "__all__ and _EXPORTS disagree; a name in one and not the other either "
        "fails to resolve or is invisible to a star-import"
    )
    for name in package.__all__:
        assert getattr(package, name) is not None
