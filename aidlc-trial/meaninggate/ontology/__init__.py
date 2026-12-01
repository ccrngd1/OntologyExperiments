"""U4 — the formal model, the validation gate, and the graph traversal.

This unit holds the domain as a FORMAL MODEL: classes, a reason-code taxonomy, a
disjointness axiom, terminology mappings, the shapes that validate instances, and the
traversals that draw conclusions from the instance graph — including from what the graph
does NOT contain.

THE RE-EXPORTS ARE LAZY, AND THAT IS A CORRECTNESS REQUIREMENT RATHER THAN AN
OPTIMISATION. Importing any submodule of a package executes the package's `__init__.py`
first. An eager `__init__.py` here would put `gate` and `traversal` into `sys.modules`
the instant anything imported `model` — and `BR2.8` requires the gate's import
closure to EXCLUDE the traversal, so that `VC-4` can be proved before any
governed-answer machinery exists.

`synthetic-data` learned this the hard way: an eager version of its `__init__.py` pulled
`warehouse` into the ground-truth manifest's import closure and broke `AC9.1.1` and
`AC9.1.2` immediately. The property is unachievable with eager re-exports, so PEP 562's
module `__getattr__` is how a package keeps a public surface without forfeiting it.

`shapes.ttl` is deliberately NOT re-exported. It is package data read through
`importlib.resources` by the gate, not a name a caller should reach for.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover - type checkers resolve these statically
    from meaninggate.ontology.gate import (
        Conformant,
        GateOutcome,
        NonConformant,
        SemanticValidationGate,
        ValidationError,
    )
    from meaninggate.ontology.materialise import MaterialisationError, materialise
    from meaninggate.ontology.model import load_model, mint_iri, slug
    from meaninggate.ontology.terms import (
        CohortIdentifier,
        ExpectedRelation,
        NodeIri,
        OutcomeKind,
        PolicyIdentifier,
        SectionIdentifier,
        SemanticRole,
        TraversalName,
        ViolationShapeName,
    )
    from meaninggate.ontology.traversal import (
        AbsenceFinding,
        AbsenceQuery,
        GraphPath,
        PolicyCitation,
        PolicySubject,
        SemanticGraphTraversal,
        TraversalError,
        TraversalQuery,
    )

# Public name -> defining submodule. A mapping rather than a chain of conditionals, so a
# name can never resolve to the wrong module.
_EXPORTS: dict[str, str] = {
    "AbsenceFinding": "traversal",
    "AbsenceQuery": "traversal",
    "CohortIdentifier": "terms",
    "Conformant": "gate",
    "ExpectedRelation": "terms",
    "GateOutcome": "gate",
    "GraphPath": "traversal",
    "MaterialisationError": "materialise",
    "NodeIri": "terms",
    "NonConformant": "gate",
    "OutcomeKind": "terms",
    "PolicyCitation": "traversal",
    "PolicyIdentifier": "terms",
    "PolicySubject": "traversal",
    "SectionIdentifier": "terms",
    "SemanticGraphTraversal": "traversal",
    "SemanticRole": "terms",
    "SemanticValidationGate": "gate",
    "TraversalError": "traversal",
    "TraversalName": "terms",
    "TraversalQuery": "traversal",
    "ValidationError": "gate",
    "ViolationShapeName": "terms",
    "load_model": "model",
    "materialise": "materialise",
    "mint_iri": "model",
    "slug": "model",
}


def __getattr__(name: str) -> Any:
    """Resolve a public name by importing only the submodule that defines it."""
    module_name = _EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    import importlib

    module = importlib.import_module(f"{__name__}.{module_name}")
    return getattr(module, name)


def __dir__() -> list[str]:
    return sorted(_EXPORTS)


# A LITERAL list rather than `sorted(_EXPORTS)`. ruff cannot statically resolve a
# computed __all__, so it reports every name in the TYPE_CHECKING block above as an
# unused import - 27 findings for code that is correct. The literal is the cost of
# keeping the lint signal honest, and the drift guard is that every entry must also
# appear in _EXPORTS, which __getattr__ would fail loudly on otherwise.
__all__ = [
    "AbsenceFinding",
    "AbsenceQuery",
    "CohortIdentifier",
    "Conformant",
    "ExpectedRelation",
    "GateOutcome",
    "GraphPath",
    "MaterialisationError",
    "NodeIri",
    "NonConformant",
    "OutcomeKind",
    "PolicyCitation",
    "PolicyIdentifier",
    "PolicySubject",
    "SectionIdentifier",
    "SemanticGraphTraversal",
    "SemanticRole",
    "SemanticValidationGate",
    "TraversalError",
    "TraversalName",
    "TraversalQuery",
    "ValidationError",
    "ViolationShapeName",
    "load_model",
    "materialise",
    "mint_iri",
    "slug",
]
