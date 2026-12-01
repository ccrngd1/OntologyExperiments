"""The formal model: cicd checks 12-13, plus the taxonomy-as-data property.

`AC7.2.1` requires four things present and loadable: the domain classes, the
adjustment-reason-code taxonomy, the disjointness of denial and rejection, and the
mappings from procedure codes to procedure groups. They are asserted separately because
"the axiom exists" and "the model loads" are different failures and one combined
assertion would let either hide behind the other.
"""

from __future__ import annotations

import pytest
from rdflib import OWL, RDF, RDFS, Graph, URIRef

from meaninggate.ontology import model
from meaninggate.ontology.model import (
    MG,
    TAXONOMY_BY_CODE,
    load_model,
    mint_iri,
    model_part_errors,
    slug,
    terminology_slug_errors,
)
from meaninggate.ontology.terms import SemanticRole


@pytest.fixture(scope="module")
def graph() -> Graph:
    return load_model()


def test_the_disjointness_axiom_is_present_and_mutual(graph: Graph) -> None:
    """Check 12, `BR1.1`, `AC7.2.1`.

    Asserted in BOTH directions. `owl:disjointWith` is symmetric in OWL semantics, but
    this unit does no OWL reasoning — deliberately, because `owlrl` was measured NOT to
    flag a violation of it — so a check asking whether each class names the other must
    find both triples rather than inferring one.
    """
    assert (model.DENIAL_CLASS, OWL.disjointWith, model.REJECTION_CLASS) in graph
    assert (model.REJECTION_CLASS, OWL.disjointWith, model.DENIAL_CLASS) in graph


def test_all_four_model_parts_load(graph: Graph) -> None:
    """Check 13, `AC7.2.1`. A SEPARATE function from the axiom test above."""
    assert model_part_errors(graph) == ()
    for formal_class in model.FORMAL_CLASSES:
        assert (formal_class, RDF.type, OWL.Class) in graph
    assert len(model.FORMAL_CLASSES) == 9
    assert any(graph.triples((None, model.SEMANTIC_ROLE, None)))
    assert any(graph.triples((None, RDF.type, URIRef(MG.TerminologyMapping))))


def test_the_reason_code_taxonomy_carries_semantic_role_as_data(graph: Graph) -> None:
    """`BR1.6`. What makes `FR6.1`'s line-to-policy traversal possible at all.

    A `frozenset` membership test — which is how `synthetic-data`'s independent oracle
    decides the same question — cannot be traversed. The duplication between the two
    units
    is deliberate: `VC-1`'s diff has no tolerance, so the two sides must be independent.
    """
    authorization = TAXONOMY_BY_CODE["197"]
    assert authorization.semantic_role is SemanticRole.AUTHORIZATION_DEFECT

    # CARC 45 is a contractual reduction and NOT a denial. Getting this wrong would
    # inflate every denial rate while looking entirely reasonable.
    contractual = TAXONOMY_BY_CODE["45"]
    assert contractual.semantic_role is SemanticRole.CONTRACTUAL_REDUCTION
    assert contractual.semantic_role is not SemanticRole.OTHER_DENIAL

    # The role is in the graph as data, not only in the Python dataclass.
    term = model.node("reason-code", "197")
    roles = [str(o) for o in graph.objects(term, model.SEMANTIC_ROLE)]
    assert roles == [SemanticRole.AUTHORIZATION_DEFECT.value]


def test_minting_refuses_an_unsafe_segment() -> None:
    """`NFR1.1`'s sharp edge, found by rdflib warning about it.

    An identifier containing a space produces an IRI that rdflib accepts in memory and
    then FAILS TO SERIALIZE — so the defect surfaces at whatever later step first writes
    the graph out, far from its cause. Raising at the call site is the fix; silently
    percent-encoding would hide a caller passing prose where an identifier belongs.
    """
    for unsafe in ("advanced imaging", "a/b", "x?y", "n#frag"):
        with pytest.raises(ValueError, match="unsafe"):
            mint_iri("procedure-group", unsafe)
    with pytest.raises(ValueError):
        mint_iri("", "CLM1")


def test_the_model_graph_serializes() -> None:
    """The property `test_minting_refuses_an_unsafe_segment` protects.

    Without this, an invalid IRI could sit in the graph indefinitely: rdflib only
    complains when asked to write it out. This is the check that would have caught the
    space-in-IRI defect had the warning been missed.
    """
    text = load_model().serialize(format="turtle")
    assert len(text) > 0
    assert "does not look like a valid URI" not in text


def test_procedure_group_slugs_stay_distinct() -> None:
    """`slug` is lossy, so two phrases could collapse to one node and silently merge.

    The input set is fixed and small, so checking it is the honest guard — a
    general-purpose encoder would make unreadable IRIs to defend against inputs this
    unit never receives.
    """
    assert terminology_slug_errors() == ()
    assert slug("advanced imaging") == "advanced-imaging"
    assert slug("  Mixed CASE & punctuation!  ") == "mixed-case-punctuation"


def test_every_taxonomy_term_is_reachable_by_its_code(graph: Graph) -> None:
    """Every declared term must be in the graph, or the traversal silently misses it."""
    for code in TAXONOMY_BY_CODE:
        term = model.node("reason-code", code)
        assert (term, RDF.type, URIRef(MG.AdjustmentReasonCodeTerm)) in graph
        assert any(graph.objects(term, RDFS.label))
