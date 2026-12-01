"""Graph traversal, inference from absence, and citation resolution.

THE ABSENCE INFERENCE IS THIS UNIT'S DISTINCTIVE CONTRIBUTION (`US7.3`, `FR6.2`). The
warehouse deliberately holds no column for the authorization request, the contract
notice term, or the provider-to-parent relation (`synthetic-data`'s `BR4.7`), so
everything the governed path concludes here is unreachable from the table — which is
what makes the demonstration's contrast structural rather than a difference in query
skill.

AN ABSENCE IS A FINDING, NEVER AN EMPTY RESULT (`BR3.2`). Not `None`, not a zero-length
collection. An empty result is indistinguishable from "not looked for", and a caller
cannot tell a meaningful absence from a failed query.

AND THE FINDING CARRIES THE PATH THAT ESTABLISHED IT (`BR3.3`, `NFR4.2`). Without it,
"nothing is there" is an unfalsifiable claim. It is also the only way `VC-6`'s four-part
provenance can hold for a conclusion drawn from absence, which otherwise has no path to
cite.

EVERY QUERY CARRIES AN EXPLICIT `ORDER BY` (`BR3.10`, `NFR2.1`), and the reason is worth
stating precisely because it changed. The rule was first justified by analogy to the SQL
instability this project measured on DuckDB — 21 distinct row orderings in 30 runs. That
analogy was then TESTED against rdflib and did not hold: SPARQL order was stable, 1
ordering across 30 runs and across 10 fresh graph builds. The rule survives on different
grounds — result order is unspecified by the SPARQL standard, and rdflib's stability
most likely comes from its dict-backed store's insertion order, which a version bump
could change without notice. Nobody should cite `NFR2.1` as measured instability.

NO FREE TEXT REACHES A SPARQL STRING (`BR1.5`). Every query is built from an enumerated
`TraversalName` or `ExpectedRelation` plus an IRI this unit minted. `AC9.2.2` excludes
SPARQL from the SQL confinement scan, which is correct — a keyword grep for `SELECT`
would flag every governed graph query — but it means the protection the rest of the
codebase gets from that scan does not extend here, so this module replaces it rather
than inheriting it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from rdflib import Graph, URIRef

from meaninggate.ontology import model
from meaninggate.ontology.model import IRI_BASE
from meaninggate.ontology.terms import (
    CohortIdentifier,
    ExpectedRelation,
    NodeIri,
    PolicyIdentifier,
    SectionIdentifier,
    TraversalName,
)

P = IRI_BASE


class TraversalError(Exception):
    """A traversal could not complete. Raised, never returned as an empty path.

    `BR3.9`. A traversal that returned an empty path on a missing node would make
    `BR3.2`'s meaningful absence indistinguishable from a lookup bug — the one confusion
    this unit must never permit.
    """


# --- Payload types (`C9`) ----------------------------------------------------


@dataclass(frozen=True, slots=True)
class GraphPath:
    """`VC-6` part 2. Renders as node -> node -> node."""

    graph_path_identifier: str
    traversal_name: TraversalName
    start_node_iri: NodeIri
    edge_sequence: tuple[str, ...]
    end_node_iri: NodeIri

    def render(self) -> str:
        parts = [self.start_node_iri.rsplit("/", 1)[-1]]
        parts.extend(edge.rsplit("#", 1)[-1] for edge in self.edge_sequence)
        parts.append(self.end_node_iri.rsplit("/", 1)[-1])
        return " -> ".join(parts)


@dataclass(frozen=True, slots=True)
class AbsenceFinding:
    """What follows from a fact NOT being in the graph."""

    absence_finding_identifier: str
    expected_relation: ExpectedRelation
    cohort_identifier: CohortIdentifier
    conclusion: str
    accountable_party: str
    graph_path_identifier: str


@dataclass(frozen=True, slots=True)
class PolicyCitation:
    """`VC-6` part 3. Resolved here because a citation is the END of a traversal."""

    policy_citation_identifier: str
    medical_policy_document_identifier: str
    section_identifier: SectionIdentifier
    utilization_management_policy_identifier: PolicyIdentifier
    quoted_span: str


@dataclass(frozen=True, slots=True)
class TraversalQuery:
    """Enumerated in, never free text (`AC9.2.3`)."""

    traversal: TraversalName
    start_node_iri: NodeIri


@dataclass(frozen=True, slots=True)
class AbsenceQuery:
    expected_relation: ExpectedRelation
    cohort_identifier: CohortIdentifier


@dataclass(frozen=True, slots=True)
class PolicySubject:
    utilization_management_policy_identifier: PolicyIdentifier
    section_identifier: SectionIdentifier | None


# The SPARQL for each traversal, keyed by the ENUMERATED name. Building the query by
# looking a member up in this mapping is what makes `BR1.5` structural: there is no code
# path that composes a query from a caller's string.
_TRAVERSAL_QUERIES: dict[TraversalName, tuple[str, tuple[str, ...]]] = {
    TraversalName.LINE_TO_POLICY: (
        f"""
        SELECT ?end WHERE {{
            ?start <{P}reasonCodeTerm> ?term .
            ?term <{P}governedByPolicy> ?end .
        }} ORDER BY ?end
        """,
        (f"{P}reasonCodeTerm", f"{P}governedByPolicy"),
    ),
    TraversalName.PROVIDER_TO_PARENT_HEALTH_SYSTEM: (
        f"""
        SELECT ?end WHERE {{
            ?start <{P}parentHealthSystem> ?end .
        }} ORDER BY ?end
        """,
        (f"{P}parentHealthSystem",),
    ),
    TraversalName.CLAIM_TO_COVERAGE_SPAN: (
        f"""
        SELECT ?end WHERE {{
            ?start <{P}hasCoverageSpan> ?end .
        }} ORDER BY ?end
        """,
        (f"{P}hasCoverageSpan",),
    ),
    TraversalName.HEALTH_SYSTEM_TO_NOTIFICATION_COHORT: (
        f"""
        SELECT ?end WHERE {{
            ?end <{P}cohortMember> ?start .
        }} ORDER BY ?end
        """,
        (f"{P}cohortMember",),
    ),
}


#: The longest span a citation quotes. A reader needs enough text to recognise the
#: rule, not the whole section.
_SPAN_LIMIT = 160

#: A section label as it appears inside a document body: "Section 2.1: ...". The
#: identifier is what `DOCUMENT_SECTION` declares, so the two can be compared.
_SECTION_LABEL = re.compile(r"Section\s+(?P<identifier>[0-9]+(?:\.[0-9]+)*)\s*:")


def _labelled_sections(body: str) -> tuple[tuple[str, int], ...]:
    """Every section label the body carries, as (identifier, offset), in order."""
    return tuple(
        (match.group("identifier"), match.start())
        for match in _SECTION_LABEL.finditer(body)
    )


def _section_span(
    body: str, labelled: tuple[tuple[str, int], ...], section: str
) -> str:
    """The cited section's own text, truncated on a word boundary.

    A section the body does not label has no text of its own to quote, so this raises
    rather than quoting a neighbour's.
    """
    starts = [offset for identifier, offset in labelled if identifier == section]
    if not starts:
        raise TraversalError(
            f"section {section!r} is declared by the document but its body carries no "
            "text under that label, so there is nothing to quote for it. Quoting "
            "another section's text would misattribute the rule."
        )
    start = starts[0]
    later = [offset for _, offset in labelled if offset > start]
    text = body[start : later[0] if later else len(body)].strip()
    if len(text) <= _SPAN_LIMIT:
        return text
    cut = text.rfind(" ", 0, _SPAN_LIMIT + 1)
    return text[: cut if cut > 0 else _SPAN_LIMIT].rstrip()


class SemanticGraphTraversal:
    """Traverses a materialised instance graph.

    Consumes a graph; never builds one (`BR1.2`). Holds no state beyond the graph.
    """

    def __init__(self, graph: Graph) -> None:
        self._graph = graph

    def resolve_path(self, query: TraversalQuery) -> GraphPath:
        """Walk an enumerated traversal from a minted IRI (`FR6.1`, `AC7.3.1`)."""
        template, edges = _TRAVERSAL_QUERIES[query.traversal]
        if not query.start_node_iri.startswith(IRI_BASE):
            raise TraversalError(
                f"traversal {query.traversal.value!r} was given start node "
                f"{query.start_node_iri!r}, which this unit did not mint. A start node "
                "must be an IRI under the unit's own namespace."
            )
        # The start node is BOUND, never interpolated, so no value a caller passes can
        # change the query's text (BR1.5, review finding R-3).
        result = self._graph.query(
            template, initBindings={"start": URIRef(query.start_node_iri)}
        )
        # Extract the ?end binding by NAME via getattr rather than by subscript.
        # rdflib's ResultRow is typed as a tuple, so mypy rejects a string subscript
        # even though it works at run time - and a positional read would break silently
        # if a query ever selected a second variable. getattr is both typed and
        # position-independent.
        ends = [
            str(value)
            for row in result
            if (value := getattr(row, "end", None)) is not None
        ]
        if not ends:
            raise TraversalError(
                f"traversal {query.traversal.value!r} from {query.start_node_iri!r} "
                "reached no end node. Raised rather than returning an empty path: an "
                "empty path would be indistinguishable from a meaningful absence, and "
                "BR3.2 reserves absence for a finding."
            )
        end = ends[0]
        return GraphPath(
            graph_path_identifier=f"path:{query.traversal.value}:"
            f"{query.start_node_iri.rsplit('/', 1)[-1]}",
            traversal_name=query.traversal,
            start_node_iri=query.start_node_iri,
            edge_sequence=edges,
            end_node_iri=NodeIri(end),
        )

    def conclude_from_absence(self, query: AbsenceQuery) -> AbsenceFinding | None:
        """Derive a conclusion from a missing authorization request (`FR6.2`).

        Returns `None` **only** when there is genuinely nothing to conclude — every
        expecting health system submitted a request. That is not the same as returning
        an empty result for a real absence: when a defect exists, a full
        `AbsenceFinding` comes back with its conclusion, its accountable party and its
        search path.

        The distinction matters for the negative control: a traversal that always
        reported an absence would pass the positive test, so a complete cohort must
        yield nothing.
        """
        cohort = URIRef(f"{IRI_BASE}cohort/{query.cohort_identifier}")
        if (cohort, None, None) not in self._graph:
            raise TraversalError(
                f"cohort {query.cohort_identifier!r} is not in the graph, so "
                f"{query.expected_relation.value!r} cannot be evaluated over it. "
                "Concluding anyway would name an accountable party for a population "
                "nobody asked about, which is provenance for a question never posed."
            )
        expecting = {
            subject
            for subject, _, _ in self._graph.triples(
                (None, model.EXPECTED_AUTHORIZATION_REQUEST, None)
            )
        }
        if not expecting:
            raise TraversalError(
                "no health system in the graph carries an expectation of an "
                f"authorization request, so {query.expected_relation.value!r} "
                "cannot be evaluated. The expectation is what makes an omission a "
                "DEFECT rather than a permissible gap; without it there is nothing "
                "to conclude from."
            )
        # Only a request that answers THIS cohort counts. A request for another
        # policy's notification leaves this one unanswered (review finding R-1).
        submitted = {
            subject
            for subject, _, request in self._graph.triples(
                (None, model.SUBMITTED_AUTHORIZATION_REQUEST, None)
            )
            if (request, model.REQUEST_FOR_COHORT, cohort) in self._graph
        }
        defaulting = sorted(expecting - submitted, key=str)
        if not defaulting:
            return None

        party = str(defaulting[0])
        party_identifier = party.rsplit("/", 1)[-1]
        # The path traversed to ESTABLISH the absence, not a path to the missing thing —
        # there is no node to point at. This is BR3.3's requirement.
        path_identifier = (
            f"path:{ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER.value}:"
            f"{query.cohort_identifier}:{party_identifier}"
        )
        return AbsenceFinding(
            absence_finding_identifier=f"absence:{query.cohort_identifier}",
            expected_relation=query.expected_relation,
            cohort_identifier=query.cohort_identifier,
            # BR3.4 / AC7.3.3: the cause is the MISSING NOTIFICATION, never provider
            # behaviour. Attributing it to providers would be plausible and WRONG - the
            # exact error class the governed path exists to avoid.
            conclusion=(
                "the prior-notification requirement was not met: this health system's "
                "contract requires notice and no authorization request was submitted "
                "for the governed cohort"
            ),
            accountable_party=party_identifier,
            graph_path_identifier=path_identifier,
        )

    def resolve_policy_citation(self, subject: PolicySubject) -> PolicyCitation:
        """Resolve a citation to its document, section and quoted span (`VC-6` part 3).

        A bare policy identifier is not a citation — a reader cannot check it. The
        quoted span is what makes it verifiable, and `NFR4.3`'s test asserts the span
        really appears in the named document's body.
        """
        policy = URIRef(
            f"{IRI_BASE}policy/{subject.utilization_management_policy_identifier}"
        )
        documents = list(self._graph.objects(policy, model.POLICY_DOCUMENT))
        if not documents:
            raise TraversalError(
                f"policy {subject.utilization_management_policy_identifier!r} has no "
                "medical policy document, so no citation can be resolved. Returning a "
                "bare policy identifier instead would be a citation a reader cannot "
                "check."
            )
        document = documents[0]
        bodies = list(self._graph.objects(document, model.DOCUMENT_BODY))
        body = str(bodies[0]) if bodies else ""
        sections = sorted(
            str(s) for s in self._graph.objects(document, model.DOCUMENT_SECTION)
        )
        if not sections:
            raise TraversalError(
                f"medical policy document {str(document).rsplit('/', 1)[-1]!r} carries "
                "no section identifiers, so there is no section to cite. Inventing one "
                "would send a reader to a section the document does not have."
            )
        if not body:
            raise TraversalError(
                f"medical policy document {str(document).rsplit('/', 1)[-1]!r} has an "
                "empty body, so no span can be quoted. An empty quote is not a "
                "citation a reader can check."
            )
        # The section and the span must describe the SAME text. Choosing them
        # independently let a citation name section 1.0 while quoting text that
        # announces itself as section 2.1, and a reader following it would open the
        # wrong section (review finding R-2).
        labelled = _labelled_sections(body)
        if subject.section_identifier is not None:
            if subject.section_identifier not in sections:
                raise TraversalError(
                    f"section {subject.section_identifier!r} is not carried by medical "
                    f"policy document {str(document).rsplit('/', 1)[-1]!r}, whose "
                    f"sections are {', '.join(sections)}. Echoing the requested "
                    "identifier back would cite a section that does not exist."
                )
            section = SectionIdentifier(subject.section_identifier)
        elif labelled:
            section = SectionIdentifier(labelled[0][0])
        else:
            raise TraversalError(
                f"medical policy document {str(document).rsplit('/', 1)[-1]!r} labels "
                "no section in its body, so no section can be cited with its own text. "
                f"Its declared sections are {', '.join(sections)}."
            )
        # The span is lifted from the cited section's own text inside the document
        # body, so NFR4.3's substring assertion holds by construction.
        span = _section_span(body, labelled, section)
        return PolicyCitation(
            policy_citation_identifier=(
                f"citation:{subject.utilization_management_policy_identifier}:{section}"
            ),
            medical_policy_document_identifier=str(document).rsplit("/", 1)[-1],
            section_identifier=SectionIdentifier(section),
            utilization_management_policy_identifier=(
                subject.utilization_management_policy_identifier
            ),
            quoted_span=span,
        )
