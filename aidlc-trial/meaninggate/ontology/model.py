"""The formal model: nine classes, the reason-code taxonomy, the disjointness axiom,
terminology mappings, and IRI minting.

IRIs ARE DERIVED, NEVER GENERATED (`NFR1.1`, `BR1.7`). Every instance IRI is a
deterministic function of the record identifier it represents. No counter, no `uuid4`,
and above all no built-in `hash()` - `hash()` over a `str` is randomised per process, so
an identity derived from it would break reproducibility INTERMITTENTLY and only across
process boundaries, which is the worst failure mode available.

Why that matters here and not only in `synthetic-data`: `VC-2` requires run-to-run
identity of the governed answer, and a `GraphPath` is part of that answer. Minted from a
counter, every path would differ between runs while describing the same traversal - and
no test of the numeric rate would notice.

THE DISJOINTNESS AXIOM IS DECLARED HERE AND ENFORCED BY A SHAPE, NOT BY A REASONER.
`owl:disjointWith` is asserted between `DenialClass` and `RejectionClass` because it is
the formal statement of `synthetic-data`'s `BR1.11`, and because `AC7.2.1` requires the
model to define it. But it is `shapes.ttl`'s `rejection_typed_as_denial` that DETECTS a
violation of it. Measured: `owlrl`'s OWL RL closure expands the graph by 121 triples and
produces ZERO `rdf:type owl:Nothing` assertions on the inconsistent instance, and
`pyshacl` with `inference='owlrl'` reports `Conforms: True`. The closure visibly does
work, which is exactly what makes that route dangerous.

The IRI base uses `example`, reserved by RFC 2606, so it cannot collide with a real
namespace - the right property for a synthetic demo.
"""

from __future__ import annotations

from dataclasses import dataclass

from rdflib import OWL, RDF, RDFS, Graph, Literal, Namespace, URIRef

from meaninggate.ontology.terms import NodeIri, SemanticRole

MG = Namespace("https://meaninggate.example/ontology#")
IRI_BASE = str(MG)


# --- IRI minting ------------------------------------------------------------


# Characters permitted in an IRI segment. Deliberately narrow: every generated record
# identifier in this project is alphanumeric with dashes or underscores, so anything
# outside this set means a caller passed prose where an identifier belongs.
_SAFE_SEGMENT = frozenset(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_."
)


def slug(text: str) -> str:
    """A deterministic, URI-safe segment for a human-readable term.

    For the terminology mappings, whose subjects are phrases like `advanced imaging`
    rather than identifiers. Lowercases, replaces each run of unsafe characters with a
    single dash, and strips leading and trailing dashes.

    COLLISIONS ARE POSSIBLE IN PRINCIPLE and acceptable here: the input set is the four
    procedure groups declared in this module, and `terminology_slug_errors` asserts they
    remain distinct. A general-purpose encoder would be the wrong tool - it would make
    unreadable IRIs to guard against inputs this unit never receives.
    """
    out: list[str] = []
    for character in text.lower():
        if character in _SAFE_SEGMENT:
            out.append(character)
        elif out and out[-1] != "-":
            out.append("-")
    return "".join(out).strip("-")


def mint_iri(kind: str, record_identifier: str) -> NodeIri:
    """Derive a stable IRI from a record's own identifier.

    The ONLY way an instance IRI is produced in this unit. `kind` segments the
    namespace so a claim and a line with colliding identifiers cannot collide as nodes.

    Deterministic by construction: same inputs, same output, in any process. There is
    nothing to seed and nothing to remember.

    IT REJECTS AN UNSAFE SEGMENT RATHER THAN ENCODING IT, and that choice was made
    after rdflib warned about it. An identifier containing a space produces an IRI that
    rdflib accepts in memory and then fails to serialize -
    `"... does not look like a valid URI, trying to serialize this will break"` - so the
    defect surfaces far from its cause, at whatever later step first writes the graph
    out. Silently percent-encoding would hide a caller passing prose where an identifier
    belongs; raising names it at the call site. Use `slug()` deliberately for a
    human-readable term.
    """
    if not kind or not record_identifier:
        raise ValueError(
            f"mint_iri needs a non-empty kind and record identifier, got "
            f"{kind!r} and {record_identifier!r}; an empty one would produce a node "
            "that silently aliases every other empty one"
        )
    for label, segment in (("kind", kind), ("record identifier", record_identifier)):
        unsafe = sorted({c for c in segment if c not in _SAFE_SEGMENT})
        if unsafe:
            raise ValueError(
                f"mint_iri received an unsafe {label} {segment!r}: the character(s) "
                f"{unsafe} cannot appear in an IRI segment. rdflib would accept the "
                "resulting node in memory and then fail to serialize it, so the defect "
                "would surface far from here. Pass slug(...) for a human-readable term."
            )
    return NodeIri(f"{IRI_BASE}{kind}/{record_identifier}")


def node(kind: str, record_identifier: str) -> URIRef:
    """`mint_iri` as an rdflib term."""
    return URIRef(mint_iri(kind, record_identifier))


# --- The nine formal classes -------------------------------------------------

CLAIM_CLASS = URIRef(MG.ClaimClass)
CLAIM_LINE_CLASS = URIRef(MG.ClaimLineClass)
DENIAL_CLASS = URIRef(MG.DenialClass)
REJECTION_CLASS = URIRef(MG.RejectionClass)
COVERAGE_SPAN_CLASS = URIRef(MG.CoverageSpanClass)
UTILIZATION_MANAGEMENT_POLICY_CLASS = URIRef(MG.UtilizationManagementPolicyClass)
AUTHORIZATION_REQUEST_CLASS = URIRef(MG.AuthorizationRequestClass)
PROVIDER_CLASS = URIRef(MG.ProviderClass)
HEALTH_SYSTEM_CLASS = URIRef(MG.HealthSystemClass)

FORMAL_CLASSES: tuple[URIRef, ...] = (
    CLAIM_CLASS,
    CLAIM_LINE_CLASS,
    DENIAL_CLASS,
    REJECTION_CLASS,
    COVERAGE_SPAN_CLASS,
    UTILIZATION_MANAGEMENT_POLICY_CLASS,
    AUTHORIZATION_REQUEST_CLASS,
    PROVIDER_CLASS,
    HEALTH_SYSTEM_CLASS,
)

# --- Properties the shapes and traversals traverse ---------------------------

CLP02 = URIRef(MG.clp02ClaimStatusCode)
ADJUSTMENT_REASON_CODE = URIRef(MG.adjustmentReasonCode)
ADJUSTMENT_GROUP_CODE = URIRef(MG.adjustmentGroupCode)
SERVICE_DATE = URIRef(MG.serviceDate)
HAS_COVERAGE_SPAN = URIRef(MG.hasCoverageSpan)
EFFECTIVE_DATE = URIRef(MG.effectiveDate)
TERMINATION_DATE = URIRef(MG.terminationDate)
HAS_LINE = URIRef(MG.hasClaimLine)
PARENT_HEALTH_SYSTEM = URIRef(MG.parentHealthSystem)
GOVERNED_BY_POLICY = URIRef(MG.governedByPolicy)
GOVERNS_REASON_CODE = URIRef(MG.governsReasonCode)
NOTIFICATION_REQUIRED = URIRef(MG.notificationRequired)
COHORT_MEMBER = URIRef(MG.cohortMember)
EXPECTED_AUTHORIZATION_REQUEST = URIRef(MG.expectedAuthorizationRequest)
SUBMITTED_AUTHORIZATION_REQUEST = URIRef(MG.submittedAuthorizationRequest)
REQUEST_FOR_COHORT = URIRef(MG.requestForCohort)
SEMANTIC_ROLE = URIRef(MG.semanticRole)
PARENT_TERM = URIRef(MG.parentTerm)
PROCEDURE_GROUP = URIRef(MG.procedureGroup)
POLICY_DOCUMENT = URIRef(MG.policyDocument)
DOCUMENT_BODY = URIRef(MG.documentBody)
DOCUMENT_SECTION = URIRef(MG.documentSection)


# --- The adjustment-reason-code taxonomy, as DATA ----------------------------


@dataclass(frozen=True, slots=True)
class ReasonCodeTerm:
    """One CARC, with its meaning carried as a field rather than as set membership.

    `BR1.6`. `semantic_role` is what distinguishes CARC 197 (an authorization defect)
    from CARC 45 (a contractual reduction that is not a denial at all), and
    `parent_term_family` is what the traversal follows to reach a governing policy.
    """

    code: str
    code_system: str
    semantic_role: SemanticRole
    parent_term_family: str
    family_label: str


REASON_CODE_TAXONOMY: tuple[ReasonCodeTerm, ...] = (
    ReasonCodeTerm(
        "197",
        "CARC",
        SemanticRole.AUTHORIZATION_DEFECT,
        "authorization",
        "Precertification or authorization absent",
    ),
    ReasonCodeTerm(
        "18",
        "CARC",
        SemanticRole.DUPLICATE_SERVICE,
        "duplicate",
        "Exact duplicate claim or service",
    ),
    ReasonCodeTerm(
        "45",
        "CARC",
        SemanticRole.CONTRACTUAL_REDUCTION,
        "contractual",
        "Charge exceeds fee schedule or contracted amount",
    ),
    ReasonCodeTerm(
        "2",
        "CARC",
        SemanticRole.PATIENT_RESPONSIBILITY,
        "member_liability",
        "Coinsurance amount",
    ),
    ReasonCodeTerm(
        "16",
        "CARC",
        SemanticRole.OTHER_DENIAL,
        "information",
        "Claim or service lacks information",
    ),
    ReasonCodeTerm(
        "27",
        "CARC",
        SemanticRole.OTHER_DENIAL,
        "eligibility",
        "Expenses incurred after coverage terminated",
    ),
    ReasonCodeTerm(
        "29",
        "CARC",
        SemanticRole.OTHER_DENIAL,
        "timeliness",
        "Time limit for filing has expired",
    ),
    ReasonCodeTerm(
        "50",
        "CARC",
        SemanticRole.OTHER_DENIAL,
        "medical_necessity",
        "Not deemed a medical necessity",
    ),
    ReasonCodeTerm(
        "96", "CARC", SemanticRole.OTHER_DENIAL, "coverage", "Non-covered charge"
    ),
    ReasonCodeTerm(
        "204",
        "CARC",
        SemanticRole.OTHER_DENIAL,
        "coverage",
        "Not covered under the patient's current benefit plan",
    ),
)

TAXONOMY_BY_CODE: dict[str, ReasonCodeTerm] = {
    term.code: term for term in REASON_CODE_TAXONOMY
}

# --- Terminology mappings: procedure code -> procedure group -----------------

PROCEDURE_GROUP_MAPPINGS: tuple[tuple[str, str], ...] = (
    ("advanced imaging", "advanced imaging"),
    ("elective orthopaedic", "elective orthopaedic"),
    ("infusion therapy", "infusion therapy"),
    ("sleep studies", "sleep studies"),
)


def load_model() -> Graph:
    """The formal model as a graph, with all four parts `AC7.2.1` requires.

    Returns a fresh graph every call and holds no module-level state, so no caller can
    be affected by another's use of it (`NFR13.1`).
    """
    graph = Graph()
    graph.bind("mg", MG)
    graph.bind("owl", OWL)

    for formal_class in FORMAL_CLASSES:
        graph.add((formal_class, RDF.type, OWL.Class))

    # Part 1 of AC7.2.1's four: the class hierarchy.
    graph.add((DENIAL_CLASS, RDFS.subClassOf, CLAIM_LINE_CLASS))

    # Part 2: the DISJOINTNESS AXIOM, asserted in BOTH directions. `owl:disjointWith`
    # is symmetric in OWL semantics, but this unit does no OWL reasoning (see the module
    # docstring), so a check asking whether each class names the other must find both
    # triples present rather than inferring one from the other.
    graph.add((DENIAL_CLASS, OWL.disjointWith, REJECTION_CLASS))
    graph.add((REJECTION_CLASS, OWL.disjointWith, DENIAL_CLASS))

    # Part 3: the adjustment-reason-code taxonomy, as data.
    for term in REASON_CODE_TAXONOMY:
        term_node = node("reason-code", term.code)
        graph.add((term_node, RDF.type, URIRef(MG.AdjustmentReasonCodeTerm)))
        graph.add((term_node, URIRef(MG.code), Literal(term.code)))
        graph.add((term_node, URIRef(MG.codeSystem), Literal(term.code_system)))
        graph.add((term_node, SEMANTIC_ROLE, Literal(term.semantic_role.value)))
        graph.add(
            (term_node, PARENT_TERM, node("reason-family", term.parent_term_family))
        )
        graph.add((term_node, RDFS.label, Literal(term.family_label)))

    # Part 4: terminology mappings from procedure code to procedure group.
    for source, target in PROCEDURE_GROUP_MAPPINGS:
        mapping = node("mapping", slug(source))
        graph.add((mapping, RDF.type, URIRef(MG.TerminologyMapping)))
        graph.add(
            (mapping, URIRef(MG.sourceTerm), node("procedure-group", slug(source)))
        )
        graph.add(
            (mapping, URIRef(MG.targetTerm), node("procedure-group", slug(target)))
        )
        graph.add((mapping, URIRef(MG.mappingKind), Literal("exact")))
        # The human-readable form is kept as a LABEL rather than smuggled into the IRI.
        graph.add((node("procedure-group", slug(source)), RDFS.label, Literal(source)))

    return graph


def model_part_errors(graph: Graph) -> tuple[str, ...]:
    """Self-check over the four parts. Returns problems; empty means sound.

    Returns findings rather than raising so a test can report every missing part at
    once instead of stopping at the first.
    """
    problems: list[str] = []
    missing = [c for c in FORMAL_CLASSES if (c, RDF.type, OWL.Class) not in graph]
    if missing:
        problems.append(f"classes absent from the model: {[str(c) for c in missing]}")
    if (DENIAL_CLASS, OWL.disjointWith, REJECTION_CLASS) not in graph:
        problems.append("DenialClass does not declare disjointness with RejectionClass")
    if (REJECTION_CLASS, OWL.disjointWith, DENIAL_CLASS) not in graph:
        problems.append("RejectionClass does not declare disjointness with DenialClass")
    if not any(graph.triples((None, SEMANTIC_ROLE, None))):
        problems.append("the reason-code taxonomy carries no semantic_role")
    if not any(graph.triples((None, RDF.type, URIRef(MG.TerminologyMapping)))):
        problems.append("no terminology mappings are present")
    problems.extend(terminology_slug_errors())
    return tuple(problems)


def terminology_slug_errors() -> tuple[str, ...]:
    """Assert the procedure-group slugs stay distinct.

    `slug` is lossy, so two different phrases could in principle collapse to one IRI and
    silently merge two nodes. The input set is fixed and small, so the honest guard
    is to check it rather than to reach for a general-purpose encoder.
    """
    seen: dict[str, str] = {}
    problems: list[str] = []
    for source, _ in PROCEDURE_GROUP_MAPPINGS:
        key = slug(source)
        if key in seen and seen[key] != source:
            problems.append(
                f"procedure groups {seen[key]!r} and {source!r} both slug to {key!r}, "
                "so they would merge into one graph node"
            )
        seen[key] = source
    return tuple(problems)
