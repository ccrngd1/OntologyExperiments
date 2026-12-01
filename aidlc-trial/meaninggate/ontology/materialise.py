"""Generated records as formal instances. THE SINGLE ENTRY POINT into the graph.

`BR1.2`, `D4`. The gate and the traversal consume a graph; neither constructs one. Two
loaders would drift, and the gate could end up validating a graph shaped differently
from the one the traversal walks — every cross-check between them would then be
comparing two worlds. It also keeps the gate runnable with no traversal module present,
which `US3.3` requires and `D5` asserts.

THIS IS ALSO THE ONLY ROUTE DATA CAN ENTER THE GRAPH, which is what makes `NFR12.1`'s
narrower, checkable claim true. `DC-1` itself holds on discipline — no code detects real
PHI introduced by hand — but the *mechanism* is closed: this module reads
`meaninggate.synthetic_data.records` and nothing else, opens no file, and touches no
network. An import-graph walk and an AST scan assert both.

NO MODULE-LEVEL STATE. Every call builds and returns its own graph, so no test can
inherit another's (`NFR13.1`). That is why the property is structural here rather than a
discipline the tests have to maintain.

The three facts the warehouse deliberately cannot express (`synthetic-data`'s `BR4.7`)
are all asserted here, and they are the whole reason this unit exists: the
authorization-request expectation, the contract notice term, and the
provider-to-parent-health-system relation.
"""

from __future__ import annotations

from rdflib import RDF, XSD, Graph, Literal, URIRef

from meaninggate.ontology import model
from meaninggate.ontology.model import MG, load_model, node
from meaninggate.synthetic_data.records import (
    AdjustmentGroupCode,
    ClaimStatusCode,
    GeneratedWorld,
)


class MaterialisationError(Exception):
    """The world could not be materialised. Fatal, never a silent partial graph.

    A graph missing instances would make the gate validate less than it was handed and
    report conformant, which is the failure mode this unit exists to prevent.
    """


def materialise(world: GeneratedWorld) -> Graph:
    """A `GeneratedWorld` in, an instance graph out, with the formal model included.

    The model is loaded into the same graph rather than kept separate because the gate's
    shapes target the model's classes and `pyshacl` needs both reachable from one graph.
    """
    graph = load_model()
    add = graph.add

    claims = {claim.claim_identifier: claim for claim in world.claims}
    members = {member.member_identifier: member for member in world.members}
    spans_by_member = {span.member_identifier: span for span in world.coverage_spans}

    # --- Providers rolling up to health systems (BR4.7 fact 3) ---------------
    for system in world.health_systems:
        system_node = node("health-system", system.health_system_identifier)
        add((system_node, RDF.type, model.HEALTH_SYSTEM_CLASS))
        add((system_node, URIRef(MG.label), Literal(system.health_system_name)))

    for provider in world.providers:
        provider_node = node("provider", provider.provider_tax_identifier)
        add((provider_node, RDF.type, model.PROVIDER_CLASS))
        add(
            (
                provider_node,
                model.PARENT_HEALTH_SYSTEM,
                node("health-system", provider.parent_health_system_identifier),
            )
        )

    # --- Coverage spans -------------------------------------------------------
    for span in world.coverage_spans:
        span_node = node("coverage-span", span.coverage_span_identifier)
        add((span_node, RDF.type, model.COVERAGE_SPAN_CLASS))
        add(
            (
                span_node,
                model.EFFECTIVE_DATE,
                Literal(span.effective_date, datatype=XSD.date),
            )
        )
        add(
            (
                span_node,
                model.TERMINATION_DATE,
                Literal(span.termination_date, datatype=XSD.date),
            )
        )

    # --- Policies and their documents ----------------------------------------
    documents_by_policy = {
        document.utilization_management_policy_identifier: document
        for document in world.medical_policy_documents
    }
    for policy in world.utilization_management_policies:
        policy_node = node("policy", policy.utilization_management_policy_identifier)
        add((policy_node, RDF.type, model.UTILIZATION_MANAGEMENT_POLICY_CLASS))
        add(
            (
                policy_node,
                model.GOVERNS_REASON_CODE,
                Literal(policy.governed_carc_family),
            )
        )
        add(
            (
                policy_node,
                model.NOTIFICATION_REQUIRED,
                Literal(policy.requires_prior_notification),
            )
        )
        document = documents_by_policy.get(
            policy.utilization_management_policy_identifier
        )
        if document is not None:
            document_node = node(
                "document", document.medical_policy_document_identifier
            )
            add((policy_node, model.POLICY_DOCUMENT, document_node))
            add((document_node, model.DOCUMENT_BODY, Literal(document.body_text)))
            for section in document.section_identifiers:
                add((document_node, model.DOCUMENT_SECTION, Literal(section)))

    # --- Cohorts, and the EXPECTATION that makes an absence a defect ---------
    # BR4.7 facts 1 and 2. Without the expectation, "no authorization request
    # exists" is a fact about an empty set rather than a defect, and FR6.2's
    # conclusion could not be drawn from it.
    notice_required = {
        term.health_system_identifier
        for term in world.contract_terms
        if term.notice_requirement
    }
    for cohort in world.notification_cohorts:
        cohort_node = node("cohort", cohort.notification_cohort_identifier)
        add((cohort_node, RDF.type, URIRef(MG.NotificationCohortClass)))
        add(
            (
                cohort_node,
                URIRef(MG.forPolicy),
                node("policy", cohort.utilization_management_policy_identifier),
            )
        )
        for identifier in cohort.member_health_system_identifiers:
            add((cohort_node, model.COHORT_MEMBER, node("health-system", identifier)))

    for system in world.health_systems:
        system_node = node("health-system", system.health_system_identifier)
        if system.health_system_identifier in notice_required:
            add((system_node, model.EXPECTED_AUTHORIZATION_REQUEST, Literal(True)))

    for request in world.authorization_requests:
        request_node = node(
            "authorization-request", request.authorization_request_identifier
        )
        add((request_node, RDF.type, model.AUTHORIZATION_REQUEST_CLASS))
        add(
            (
                node("health-system", request.health_system_identifier),
                model.SUBMITTED_AUTHORIZATION_REQUEST,
                request_node,
            )
        )
        # The cohort the request answers. Without it a request for one policy would
        # read as compliance with every other, and the absence query could not be
        # scoped to the cohort it is asked about (review finding R-1).
        add(
            (
                request_node,
                model.REQUEST_FOR_COHORT,
                node("cohort", request.notification_cohort_identifier),
            )
        )

    # --- Claims and lines ----------------------------------------------------
    for claim in world.claims:
        claim_node = node("claim", claim.claim_identifier)
        add((claim_node, RDF.type, model.CLAIM_CLASS))
        add((claim_node, model.CLP02, Literal(claim.clp02_claim_status_code.value)))
        add(
            (
                claim_node,
                model.SERVICE_DATE,
                Literal(claim.service_date, datatype=XSD.date),
            )
        )
        if claim.is_front_end_rejection:
            add((claim_node, RDF.type, model.REJECTION_CLASS))
        member = members.get(claim.member_identifier)
        if member is None:
            raise MaterialisationError(
                f"claim {claim.claim_identifier} references unknown member "
                f"{claim.member_identifier}; materialising it would produce a claim "
                "with no coverage span, which the coverage-span shape would then "
                "report as a violation of the data rather than of the world"
            )
        claim_span = spans_by_member.get(claim.member_identifier)
        if claim_span is not None:
            add(
                (
                    claim_node,
                    model.HAS_COVERAGE_SPAN,
                    node("coverage-span", claim_span.coverage_span_identifier),
                )
            )

    for line in world.claim_lines:
        if line.claim_identifier not in claims:
            raise MaterialisationError(
                f"claim line {line.claim_line_identifier} references unknown claim "
                f"{line.claim_identifier}; the world is not internally consistent"
            )
        line_node = node("claim-line", line.claim_line_identifier)
        add((line_node, RDF.type, model.CLAIM_LINE_CLASS))
        add((node("claim", line.claim_identifier), model.HAS_LINE, line_node))
        add((line_node, model.CLP02, Literal(line.clp02_claim_status_code.value)))
        if line.clp02_claim_status_code is ClaimStatusCode.DENIED:
            add((line_node, RDF.type, model.DENIAL_CLASS))
        if line.carc is not None:
            add((line_node, model.ADJUSTMENT_REASON_CODE, Literal(line.carc)))
            # The edge that makes FR6.1's line-to-policy traversal possible: the
            # line reaches its reason-code TERM, whose semantic_role and parent
            # family are data on the term rather than a set test in Python.
            add((line_node, URIRef(MG.reasonCodeTerm), node("reason-code", line.carc)))
        if line.adjustment_group_code is not None:
            add(
                (
                    line_node,
                    model.ADJUSTMENT_GROUP_CODE,
                    Literal(line.adjustment_group_code.value),
                )
            )
            if line.adjustment_group_code is AdjustmentGroupCode.PATIENT_RESPONSIBILITY:
                add((line_node, URIRef(MG.patientResponsibility), Literal(True)))

    # --- The reason-code-to-policy edge --------------------------------------
    # Each policy governs a CARC family; each term declares its family. Joining
    # them here is what lets a traversal reach a policy from a line's code.
    for policy in world.utilization_management_policies:
        policy_node = node("policy", policy.utilization_management_policy_identifier)
        term = model.TAXONOMY_BY_CODE.get(policy.governed_carc_family)
        if term is not None:
            add((node("reason-code", term.code), model.GOVERNED_BY_POLICY, policy_node))

    return graph
