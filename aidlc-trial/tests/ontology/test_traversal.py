"""Traversal, absence inference and citations: cicd checks 34-42.

THE ABSENCE INFERENCE IS THE UNIT'S DISTINCTIVE CONTRIBUTION, and its failure mode is
QUIET. The gate failing is loud — three outcomes, every one asserted. A traversal
failing can pass unnoticed: a path that is subtly wrong still renders as `node -> node
-> node`, and a root-cause conclusion that blames provider behaviour instead of the
missing notification reads perfectly well. `BR3.4` and `AC7.3.3` exist because that
failure has no natural symptom.
"""

from __future__ import annotations

import pytest
from rdflib import Graph, URIRef

from meaninggate.ontology.materialise import materialise
from meaninggate.ontology.model import mint_iri
from meaninggate.ontology.terms import (
    CohortIdentifier,
    ExpectedRelation,
    NodeIri,
    PolicyIdentifier,
    SectionIdentifier,
    TraversalName,
)
from meaninggate.ontology.traversal import (
    AbsenceQuery,
    PolicySubject,
    SemanticGraphTraversal,
    TraversalError,
    TraversalQuery,
)
from meaninggate.synthetic_data.violations import ViolationInjector
from tests.ontology._support import SMALL_WORLD_CLAIMS, run_python

SEED = 7


@pytest.fixture(scope="module")
def world():
    return ViolationInjector().clean_world(SEED, claim_count=SMALL_WORLD_CLAIMS)


@pytest.fixture(scope="module")
def graph(world) -> Graph:
    return materialise(world)


@pytest.fixture(scope="module")
def traversal(graph: Graph) -> SemanticGraphTraversal:
    return SemanticGraphTraversal(graph)


def test_line_to_reason_code_to_governing_policy_traverses(
    world, traversal: SemanticGraphTraversal
) -> None:
    """Check 34, `AC7.3.1`, `FR6.1`.

    Possible only because `semantic_role` and the parent family are DATA on the term
    (`BR1.6`) — a frozenset cannot be traversed.
    """
    line = next(line for line in world.claim_lines if line.carc == "197")
    path = traversal.resolve_path(
        TraversalQuery(
            TraversalName.LINE_TO_POLICY,
            mint_iri("claim-line", line.claim_line_identifier),
        )
    )
    assert path.end_node_iri
    assert "policy" in path.end_node_iri
    assert "reasonCodeTerm" in " ".join(path.edge_sequence)


def test_provider_rolls_up_to_its_parent_health_system(
    world, traversal: SemanticGraphTraversal
) -> None:
    """`FR6.3`, `AC7.3.4`. The many-to-one the flat warehouse cannot express."""
    provider = world.providers[0]
    path = traversal.resolve_path(
        TraversalQuery(
            TraversalName.PROVIDER_TO_PARENT_HEALTH_SYSTEM,
            mint_iri("provider", provider.provider_tax_identifier),
        )
    )
    assert provider.parent_health_system_identifier in path.end_node_iri


def test_the_absence_is_returned_as_a_finding(
    world, traversal: SemanticGraphTraversal
) -> None:
    """Check 35, `AC7.3.2`, `BR3.2`. A finding, never an empty result.

    Not `None`, not a zero-length collection. An empty result is indistinguishable from
    "not looked for", and a caller cannot tell a meaningful absence from a failed query.
    """
    cohort = world.notification_cohorts[0]
    finding = traversal.conclude_from_absence(
        AbsenceQuery(
            ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER,
            CohortIdentifier(cohort.notification_cohort_identifier),
        )
    )
    assert finding is not None
    assert finding.conclusion
    assert finding.accountable_party


def test_a_complete_cohort_yields_no_finding(graph: Graph) -> None:
    """Check 36. NEGATIVE CONTROL for the test above.

    Without it, that test passes against a traversal that ALWAYS reports an absence —
    which would be a governed path that manufactures its own headline conclusion.

    Built by giving every expecting health system a submitted request, so the graph is
    genuinely complete rather than merely empty.
    """
    from rdflib import RDF

    from meaninggate.ontology import model

    complete = Graph()
    for triple in graph:
        complete.add(triple)
    for subject, _, _ in graph.triples(
        (None, model.EXPECTED_AUTHORIZATION_REQUEST, None)
    ):
        filler = model.node("authorization-request", "AUTHBACKFILL")
        complete.add((filler, RDF.type, model.AUTHORIZATION_REQUEST_CLASS))
        complete.add((subject, model.SUBMITTED_AUTHORIZATION_REQUEST, filler))
        # The backfill answers the cohort queried below; a request that answered no
        # cohort would not complete it (review finding R-1).
        complete.add((filler, model.REQUEST_FOR_COHORT, model.node("cohort", "NC0000")))

    finding = SemanticGraphTraversal(complete).conclude_from_absence(
        AbsenceQuery(
            ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER,
            CohortIdentifier("NC0000"),
        )
    )
    assert finding is None, (
        f"a complete cohort produced a finding anyway: {finding}. A traversal that "
        "always reports an absence would pass check 35 while fabricating the "
        "conclusion."
    )


def test_the_root_cause_names_the_missing_notification(
    world, traversal: SemanticGraphTraversal
) -> None:
    """Check 37, `AC7.3.3`, `BR3.4`.

    Attributing the cause to provider behaviour would be plausible and WRONG — the exact
    error class the governed path exists to avoid. Getting it wrong here would undercut
    the demonstration from the inside.
    """
    cohort = world.notification_cohorts[0]
    finding = traversal.conclude_from_absence(
        AbsenceQuery(
            ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER,
            CohortIdentifier(cohort.notification_cohort_identifier),
        )
    )
    assert finding is not None
    assert "notification" in finding.conclusion.lower()
    assert "provider" not in finding.conclusion.lower(), (
        f"the conclusion blames providers: {finding.conclusion!r}"
    )
    # The accountable party is the health system absent from the cohort.
    all_systems = {s.health_system_identifier for s in world.health_systems}
    absent = all_systems - set(cohort.member_health_system_identifiers)
    assert finding.accountable_party in absent


def test_every_graph_path_carries_its_identifier_endpoints_and_ordered_edges(
    world, traversal: SemanticGraphTraversal
) -> None:
    """Check 39, `NFR4.1`, `C9`. A path that cannot be cited is not a valid result."""
    line = next(line for line in world.claim_lines if line.carc == "197")
    path = traversal.resolve_path(
        TraversalQuery(
            TraversalName.LINE_TO_POLICY,
            mint_iri("claim-line", line.claim_line_identifier),
        )
    )
    assert path.graph_path_identifier
    assert path.start_node_iri and path.end_node_iri
    assert len(path.edge_sequence) >= 1
    assert " -> " in path.render()


def test_every_absence_finding_carries_a_resolvable_graph_path(
    world, traversal: SemanticGraphTraversal
) -> None:
    """Check 40, `NFR4.2`, `BR3.3`.

    Without the search path, "nothing is there" is an unfalsifiable claim — and `VC-6`'s
    four-part provenance would have no path to cite for a conclusion drawn from absence.
    """
    cohort = world.notification_cohorts[0]
    finding = traversal.conclude_from_absence(
        AbsenceQuery(
            ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER,
            CohortIdentifier(cohort.notification_cohort_identifier),
        )
    )
    assert finding is not None
    assert finding.graph_path_identifier
    # It names the relation, the cohort and the accountable party, so a reader can
    # reconstruct what was searched.
    assert finding.expected_relation.value in finding.graph_path_identifier
    assert finding.cohort_identifier in finding.graph_path_identifier
    assert finding.accountable_party in finding.graph_path_identifier


def test_every_policy_citation_has_four_fields_and_a_span_in_the_document(
    world, traversal: SemanticGraphTraversal
) -> None:
    """Check 41, `NFR4.3`, `BR3.6`, `VC-6` part 3.

    A bare policy identifier is not a citation — a reader cannot check it. The quoted
    span
    is what makes it verifiable, so it must really appear in the named document's body.
    """
    policy = world.utilization_management_policies[0]
    citation = traversal.resolve_policy_citation(
        PolicySubject(
            PolicyIdentifier(policy.utilization_management_policy_identifier), None
        )
    )
    assert citation.policy_citation_identifier
    assert citation.medical_policy_document_identifier
    assert citation.section_identifier
    assert citation.utilization_management_policy_identifier
    assert citation.quoted_span

    body = next(
        document.body_text
        for document in world.medical_policy_documents
        if document.utilization_management_policy_identifier
        == policy.utilization_management_policy_identifier
    )
    assert citation.quoted_span in body, (
        "the quoted span does not appear in the document it cites, so a reader "
        "checking the citation would not find it"
    )


def test_a_citation_whose_span_is_absent_is_rejected(
    world, traversal: SemanticGraphTraversal
) -> None:
    """Check 42. NEGATIVE CONTROL for the test above.

    Without it, that test passes against an assertion that never compares anything — so
    this constructs a span that is NOT in the document and confirms the comparison
    fails.
    """
    policy = world.utilization_management_policies[0]
    citation = traversal.resolve_policy_citation(
        PolicySubject(
            PolicyIdentifier(policy.utilization_management_policy_identifier), None
        )
    )
    body = next(
        document.body_text
        for document in world.medical_policy_documents
        if document.utilization_management_policy_identifier
        == policy.utilization_management_policy_identifier
    )
    fabricated = citation.quoted_span + " THIS SENTENCE IS NOT IN THE DOCUMENT"
    assert fabricated not in body, (
        "the substring comparison used by check 41 does not discriminate, so that "
        "check would pass for any span at all"
    )


def test_edge_sequences_are_identical_across_runs_and_a_fresh_interpreter(
    world, traversal: SemanticGraphTraversal
) -> None:
    """Check 38, `NFR2.1`, `BR3.10`, `VC-2`.

    Every compiled traversal carries an explicit `ORDER BY`. Measured on rdflib, SPARQL
    order was STABLE — so this is a guard against a property the standard leaves
    unspecified rather than a response to observed instability. Nobody should cite it as
    the latter.
    """
    line = next(line for line in world.claim_lines if line.carc == "197")
    query = TraversalQuery(
        TraversalName.LINE_TO_POLICY,
        mint_iri("claim-line", line.claim_line_identifier),
    )
    first = traversal.resolve_path(query)
    second = traversal.resolve_path(query)
    assert first == second

    remote = run_python(
        "from meaninggate.ontology.materialise import materialise\n"
        "from meaninggate.ontology.model import mint_iri\n"
        "from meaninggate.ontology.terms import TraversalName\n"
        "from meaninggate.ontology.traversal import ("
        "SemanticGraphTraversal, TraversalQuery)\n"
        "from meaninggate.synthetic_data.violations import ViolationInjector\n"
        f"w = ViolationInjector().clean_world({SEED}, "
        f"claim_count={SMALL_WORLD_CLAIMS})\n"
        "line = next(l for l in w.claim_lines if l.carc == '197')\n"
        "t = SemanticGraphTraversal(materialise(w))\n"
        "p = t.resolve_path(TraversalQuery(TraversalName.LINE_TO_POLICY,"
        " mint_iri('claim-line', line.claim_line_identifier)))\n"
        "print(p.end_node_iri)\n"
        "print('|'.join(p.edge_sequence))\n"
    )
    end, edges = remote.splitlines()
    assert first.end_node_iri == end
    assert list(first.edge_sequence) == edges.split("|")


def test_a_missing_start_node_raises_rather_than_returning_empty(
    traversal: SemanticGraphTraversal,
) -> None:
    """`BR3.9`. The one confusion this unit must never permit.

    A traversal that returned an empty path on a missing node would make `BR3.2`'s
    meaningful absence indistinguishable from a lookup bug.
    """
    with pytest.raises(TraversalError, match="reached no end node"):
        traversal.resolve_path(
            TraversalQuery(
                TraversalName.LINE_TO_POLICY, mint_iri("claim-line", "LNDOESNOTEXIST")
            )
        )


def test_an_absence_query_with_no_expectation_in_the_graph_raises() -> None:
    """`BR3.9` again, and the sharper half of it.

    The EXPECTATION is what makes an omission a defect rather than a permissible gap. A
    graph carrying none cannot answer the question, and returning `None` there would be
    indistinguishable from "every member complied" — the opposite conclusion.
    """
    from meaninggate.ontology import model as ontology_model
    from meaninggate.ontology.model import load_model

    # The cohort is present so that THIS refusal is the one under test. Review finding
    # R-1 added a separate refusal for a cohort the graph does not carry, and without a
    # cohort here that one would fire first and this branch would go unexercised.
    graph = load_model()
    graph.add(
        (
            URIRef(mint_iri("cohort", "NC0000")),
            ontology_model.COHORT_MEMBER,
            URIRef(mint_iri("health-system", "HS0000")),
        )
    )

    with pytest.raises(TraversalError, match="expectation"):
        SemanticGraphTraversal(graph).conclude_from_absence(
            AbsenceQuery(
                ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER,
                CohortIdentifier("NC0000"),
            )
        )


def test_every_compiled_query_carries_an_explicit_order_by() -> None:
    """`NFR2.1` and the project rule, asserted STRUCTURALLY rather than behaviourally.

    `test_edge_sequences_are_identical_across_runs_and_a_fresh_interpreter` shows the
    order is stable TODAY. It cannot show that a future query is safe: rdflib was
    measured stable, so an added query with no `ORDER BY` would pass that test and still
    be unspecified. The project rule exists because `GROUP BY` without `ORDER BY`
    produced 21 distinct orderings in 30 runs on this project's SQL engine —
    intermittent instability passes in a small test and fails at scale.

    Counting `SELECT` against `ORDER BY` would not do: two `ORDER BY` clauses in one
    query and none in another gives the same totals. Each query is checked on its own.
    """
    import ast

    from tests.ontology._support import UNIT_ROOT

    source = (UNIT_ROOT / "traversal.py").read_text(encoding="utf-8")

    def whole_strings(tree: ast.AST) -> list[tuple[int, str]]:
        """Every string literal, with each f-string reassembled from its fragments.

        An f-string is an `ast.JoinedStr` whose literal text is split at every `{...}`
        placeholder, so a naive `ast.Constant` sweep sees `SELECT ?end WHERE {` and
        `ORDER BY ?end` as SEPARATE nodes — and would report every templated query as
        missing its `ORDER BY`. Reassembling is what makes the check correct.
        """
        found: list[tuple[int, str]] = []
        # `ast.walk` yields an f-string's fragments as Constants in their own right, so
        # they must be excluded or each templated query is counted twice: once whole and
        # once as the fragment that holds `SELECT` but not the trailing `ORDER BY`.
        inner = {
            id(value)
            for node in ast.walk(tree)
            if isinstance(node, ast.JoinedStr)
            for value in node.values
        }
        for node in ast.walk(tree):
            if isinstance(node, ast.JoinedStr):
                parts = [
                    v.value
                    for v in node.values
                    if isinstance(v, ast.Constant) and isinstance(v.value, str)
                ]
                found.append((node.lineno, "".join(parts)))
            elif (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and id(node) not in inner
            ):
                found.append((node.lineno, node.value))
        return found

    selects = [
        (lineno, text)
        for lineno, text in whole_strings(ast.parse(source))
        if "SELECT" in text.upper()
    ]
    # An AST sweep over every string literal rather than the registry: the registry
    # holds the traversal templates, but the absence and citation queries are built
    # elsewhere in the module and are equally subject to the rule.
    #
    # The non-vacuity floor is keyed to the REGISTRY rather than to a literal count. A
    # bare `>= 5` was wrong twice over: there are four real queries, and the fifth match
    # was this module's own docstring mentioning SELECT — so the floor was satisfied by
    # prose and would have silently dropped to 4 if that prose were reworded. Counting
    # the registry ties the floor to the thing it is guarding.
    from meaninggate.ontology import traversal as module

    floor = len(module._TRAVERSAL_QUERIES)
    assert floor >= 4, f"the query registry holds only {floor} entries"
    assert len(selects) >= floor, (
        f"found only {len(selects)} SELECT literal(s) for {floor} registered "
        "traversals; the sweep is not reaching the module's queries and would pass "
        "vacuously"
    )
    missing = [lineno for lineno, text in selects if "ORDER BY" not in text.upper()]
    assert not missing, f"SELECT literals with no explicit ORDER BY at lines {missing}"


def test_the_order_by_sweep_detects_a_planted_query() -> None:
    """NEGATIVE CONTROL for the sweep above.

    Measured before this control existed: a naive `ast.Constant` sweep reported all four
    templated queries as missing their `ORDER BY`, because an f-string's literal text is
    split at every placeholder. The opposite error is the dangerous one — a sweep that
    reassembles wrongly, or that silently matches nothing, passes while checking
    nothing.
    """
    import ast

    from tests.ontology._support import UNIT_ROOT

    module_source = (UNIT_ROOT / "traversal.py").read_text(encoding="utf-8")
    planted = (
        module_source + '\n_UNORDERED = f"SELECT ?x WHERE {{ ?x a <{P}Thing> }}"\n'
    )

    def offenders(source: str) -> list[int]:
        tree = ast.parse(source)
        inner = {
            id(value)
            for node in ast.walk(tree)
            if isinstance(node, ast.JoinedStr)
            for value in node.values
        }
        found: list[tuple[int, str]] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.JoinedStr):
                found.append(
                    (
                        node.lineno,
                        "".join(
                            v.value
                            for v in node.values
                            if isinstance(v, ast.Constant) and isinstance(v.value, str)
                        ),
                    )
                )
            elif (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and id(node) not in inner
            ):
                found.append((node.lineno, node.value))
        return [
            lineno
            for lineno, text in found
            if "SELECT" in text.upper() and "ORDER BY" not in text.upper()
        ]

    assert offenders(module_source) == [], "the real module should be clean"
    assert offenders(planted), "the sweep failed to detect a planted unordered SELECT"


def test_an_unknown_cohort_is_refused_rather_than_blamed_on_a_health_system(
    traversal: SemanticGraphTraversal,
) -> None:
    """Review finding R-1. The cohort is part of the question, so it must be resolved.

    The absence query names a cohort. If that cohort is not in the graph there is no
    population to reason about, and returning a finding anyway would blame a real
    health system for an omission nobody asked about. The conclusion this unit hands
    the governed path would then be provenance for a question never posed.
    """
    for unknown in ("NC9999", "not-a-cohort"):
        with pytest.raises(TraversalError) as raised:
            traversal.conclude_from_absence(
                AbsenceQuery(
                    ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER,
                    CohortIdentifier(unknown),
                )
            )
        assert unknown in str(raised.value), (
            "the refusal must name the cohort it could not resolve"
        )


def test_a_citation_quotes_the_section_it_names(
    world, traversal: SemanticGraphTraversal
) -> None:
    """Review finding R-2. The section and the span must describe the same text.

    The section identifier and the quoted span were chosen independently, so a
    citation could name section 1.0 while quoting text that announces itself as
    section 2.1. A reader following the citation would open the wrong section, which
    is exactly the unverifiable citation a bare policy identifier would have been.
    """
    policy = world.utilization_management_policies[0]
    citation = traversal.resolve_policy_citation(
        PolicySubject(
            PolicyIdentifier(policy.utilization_management_policy_identifier), None
        )
    )
    assert citation.quoted_span.startswith(f"Section {citation.section_identifier}:"), (
        "the span must be the cited section's own text, not another section's"
    )
    assert not citation.quoted_span.endswith("-"), "truncation must not split a word"


def test_a_section_the_document_does_not_carry_is_refused(
    world, traversal: SemanticGraphTraversal
) -> None:
    """Review finding R-2, NEGATIVE CONTROL.

    Without this, the consistency test above would pass against an implementation
    that accepted any section identifier at all and simply echoed it back.
    """
    policy = world.utilization_management_policies[0]
    with pytest.raises(TraversalError) as raised:
        traversal.resolve_policy_citation(
            PolicySubject(
                PolicyIdentifier(policy.utilization_management_policy_identifier),
                SectionIdentifier("99.9"),
            )
        )
    assert "99.9" in str(raised.value), "the refusal must name the unknown section"


def test_a_request_for_another_cohort_does_not_answer_this_one(
    world, graph: Graph
) -> None:
    """Review finding R-1. Absence is concluded over the COHORT asked about.

    A health system that answered a different policy's notification has still not
    answered this one. Counting any request as compliance would make the finding's
    cohort a label rather than a scope, and every cohort would get the same answer.
    """
    from rdflib import RDF

    from meaninggate.ontology import model

    asked, other = world.notification_cohorts[0], world.notification_cohorts[1]
    before = SemanticGraphTraversal(graph).conclude_from_absence(
        AbsenceQuery(
            ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER,
            CohortIdentifier(asked.notification_cohort_identifier),
        )
    )
    assert before is not None
    defaulting = model.node("health-system", before.accountable_party)

    elsewhere = Graph()
    for triple in graph:
        elsewhere.add(triple)
    request = model.node("authorization-request", "AUTHOTHERCOHORT")
    elsewhere.add((request, RDF.type, model.AUTHORIZATION_REQUEST_CLASS))
    elsewhere.add((defaulting, model.SUBMITTED_AUTHORIZATION_REQUEST, request))
    elsewhere.add(
        (
            request,
            model.REQUEST_FOR_COHORT,
            model.node("cohort", other.notification_cohort_identifier),
        )
    )

    after = SemanticGraphTraversal(elsewhere).conclude_from_absence(
        AbsenceQuery(
            ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER,
            CohortIdentifier(asked.notification_cohort_identifier),
        )
    )
    assert after is not None, (
        f"{before.accountable_party}'s request for "
        f"{other.notification_cohort_identifier} was counted as answering "
        f"{asked.notification_cohort_identifier}"
    )
    assert after.accountable_party == before.accountable_party


def test_every_materialised_request_names_the_cohort_it_answers(
    world, graph: Graph
) -> None:
    """Review finding R-1. The link the scoped absence query walks is present."""
    from meaninggate.ontology import model

    for record in world.authorization_requests:
        request = model.node(
            "authorization-request", record.authorization_request_identifier
        )
        assert list(graph.objects(request, model.REQUEST_FOR_COHORT)) == [
            model.node("cohort", record.notification_cohort_identifier)
        ]


@pytest.mark.parametrize(
    "start",
    [
        "not an iri",
        "https://elsewhere.example/claim-line/LN0",
        "> } SELECT ?end WHERE { ?end ?p ?o",
    ],
    ids=["malformed", "foreign_namespace", "query_text"],
)
def test_a_start_node_this_unit_did_not_mint_is_refused(
    traversal: SemanticGraphTraversal, start: str
) -> None:
    """Review finding R-3, `BR1.5`, `BR3.9`. Refused by name, never parsed as SPARQL."""
    with pytest.raises(TraversalError, match="did not mint"):
        traversal.resolve_path(
            TraversalQuery(TraversalName.LINE_TO_POLICY, NodeIri(start))
        )
