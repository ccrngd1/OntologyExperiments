#!/usr/bin/env python3
"""Evidence for the ontology unit's SHACL formulation and performance requirements.

Run it:

    PYTHONPATH=. .venv/bin/python \\
      aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/\\
ontology/nfr-requirements/shacl-formulation-verification.py

WHY THIS EXISTS. Four requirements in `security-requirements.md` and
`tech-stack-decisions.md` rest on how `pyshacl` behaves, not on what its
documentation says, and three of the four contradict the formulation a reasonable
author would have reached for first. The project rule is that a verification claim
is unproven until the evidence is reproduced, so the evidence is a script rather
than a paragraph.

It exits non-zero if any checked property stops holding, which makes it a
regression guard on a library upgrade as well as a record of what was measured.

NOT COLLECTED BY PYTEST. It defines no `test_*` callable and is invoked directly,
matching the precedent set by `foundations`' transport-verification.py and
`synthetic-data`' seed-stability-verification.py. Wiring it into a gating run
belongs to the CI Pipeline stage.

THE FOUR PROPERTIES

  P1  A constraint attached with top-level `sh:property` reports `sh:sourceShape`
      as a BLANK NODE, so the violated shape cannot be named. A constraint
      attached at NODE level on a named `sh:NodeShape` reports an IRI.
  P2  `sh:not [ sh:and ( ... ) ]` reports a violation when the focus node
      CONFORMS to the inner shape. The inner shape must therefore express the
      VIOLATION condition, not the healthy condition. Getting this backwards
      flags almost every node - and only a clean control catches it.
  P3  Node-level core constraints are roughly an order of magnitude faster than
      an equivalent `sh:sparql` constraint, because `sh:sparql` re-runs its
      SELECT once per focus node.
  P4  The coverage-span rule cannot be expressed in core SHACL without
      denormalising the span's dates onto the claim, and the denormalised
      `sh:property` form is unnameable (P1). `sh:sparql` is therefore the only
      formulation that is both correct and nameable for that one shape.
"""

from __future__ import annotations

import sys
import time

import pyshacl
from rdflib import RDF, SH, Graph, Literal, Namespace, URIRef, XSD

from meaninggate.synthetic_data.records import ViolationShape
from meaninggate.synthetic_data.violations import ViolationInjector

MG = Namespace("https://meaninggate.example/ontology#")
P = str(MG)
SHAPES_HEADER = (
    "@prefix sh: <http://www.w3.org/ns/shacl#> .\n"
    "@prefix mg: <https://meaninggate.example/ontology#> .\n"
)
_Q = '"""'

# Kept small on purpose: AC3.3.4 says "a SMALL clean generated world", and the
# per-focus-node cost measured in P3 is exactly why that wording matters.
CLAIM_COUNT = 1200
SEED = 7

failures: list[str] = []


def check(label: str, ok: bool, detail: str) -> None:
    print(f"  [{'PASS' if ok else 'FAIL'}] {label}: {detail}", flush=True)
    if not ok:
        failures.append(label)


def materialise(world: object, *, denormalise_span: bool = False) -> Graph:
    """Generated records as formal instances. Mirrors what `DomainOntologyModel` does.

    `denormalise_span` copies the coverage span's dates onto the claim node, which
    is what a core-SHACL formulation of the coverage-span rule would require.
    """
    graph = Graph()
    add = graph.add
    spans = {s.member_identifier: s for s in world.coverage_spans}  # type: ignore[attr-defined]
    for claim in world.claims:  # type: ignore[attr-defined]
        subject = URIRef(MG[f"claim/{claim.claim_identifier}"])
        add((subject, RDF.type, MG.ClaimClass))
        add((subject, MG.serviceDate, Literal(claim.service_date, datatype=XSD.date)))
        span = spans.get(claim.member_identifier)
        if span is not None:
            add(
                (
                    subject,
                    MG.hasCoverageSpan,
                    URIRef(MG[f"span/{span.coverage_span_identifier}"]),
                )
            )
            if denormalise_span:
                add(
                    (
                        subject,
                        MG.coverageEffectiveDate,
                        Literal(span.effective_date, datatype=XSD.date),
                    )
                )
                add(
                    (
                        subject,
                        MG.coverageTerminationDate,
                        Literal(span.termination_date, datatype=XSD.date),
                    )
                )
    for span in world.coverage_spans:  # type: ignore[attr-defined]
        subject = URIRef(MG[f"span/{span.coverage_span_identifier}"])
        add((subject, RDF.type, MG.CoverageSpanClass))
        add(
            (subject, MG.effectiveDate, Literal(span.effective_date, datatype=XSD.date))
        )
        add(
            (
                subject,
                MG.terminationDate,
                Literal(span.termination_date, datatype=XSD.date),
            )
        )
    for line in world.claim_lines:  # type: ignore[attr-defined]
        subject = URIRef(MG[f"line/{line.claim_line_identifier}"])
        add((subject, RDF.type, MG.ClaimLineClass))
        add((subject, MG.clp02, Literal(line.clp02_claim_status_code.value)))
        if line.carc:
            add((subject, MG.adjustmentReasonCode, Literal(line.carc)))
        if line.adjustment_group_code:
            add(
                (
                    subject,
                    MG.adjustmentGroupCode,
                    Literal(line.adjustment_group_code.value),
                )
            )
    return graph


def validate(graph: Graph, shapes_text: str) -> tuple[float, bool, list[str], int, set[str]]:
    """Returns (seconds, conforms, named source shapes, blank-node count, focus nodes)."""
    shapes = Graph().parse(data=SHAPES_HEADER + shapes_text, format="turtle")
    started = time.perf_counter()
    conforms, results_graph, _ = pyshacl.validate(
        graph, shacl_graph=shapes, inference="none"
    )
    elapsed = time.perf_counter() - started
    results = list(results_graph.subjects(RDF.type, SH.ValidationResult))
    named: list[str] = []
    blanks = 0
    for result in results:
        for source in results_graph.objects(result, SH.sourceShape):
            if isinstance(source, URIRef):
                named.append(str(source).rsplit("#", 1)[-1])
            else:
                blanks += 1
    focus = {
        str(node).rsplit("/", 1)[-1]
        for result in results
        for node in results_graph.objects(result, SH.focusNode)
    }
    return elapsed, conforms, sorted(set(named)), blanks, focus


# --- the shapes, in the two competing formulations --------------------------

# Node-level `sh:not` over the VIOLATION condition. Nameable and fast.
NODE_LEVEL_SHAPES = """
mg:denied_line_without_reason_code a sh:NodeShape ; sh:targetClass mg:ClaimLineClass ;
    sh:message "denied line carries no adjustment reason code" ;
    sh:not [ sh:and (
        [ sh:property [ sh:path mg:clp02 ; sh:hasValue "4" ] ]
        [ sh:property [ sh:path mg:adjustmentReasonCode ; sh:maxCount 0 ] ] ) ] .

mg:patient_responsibility_typed_as_denial a sh:NodeShape ; sh:targetClass mg:ClaimLineClass ;
    sh:message "line in the patient-responsibility group carries the denied status code" ;
    sh:not [ sh:and (
        [ sh:property [ sh:path mg:adjustmentGroupCode ; sh:hasValue "PR" ] ]
        [ sh:property [ sh:path mg:clp02 ; sh:hasValue "4" ] ] ) ] .

mg:rejection_typed_as_denial a sh:NodeShape ; sh:targetClass mg:ClaimLineClass ;
    sh:message "instance typed as both a denial and a rejection" ;
    sh:not [ sh:and (
        [ sh:property [ sh:path mg:clp02 ; sh:hasValue "4" ] ]
        [ sh:property [ sh:path mg:clp02 ; sh:hasValue "22" ] ] ) ] .
"""

# The coverage-span shape. `sh:sparql` because the comparison spans a path.
SPARQL_SPAN_SHAPE = (
    "\nmg:service_date_outside_coverage_span a sh:NodeShape ; "
    "sh:targetClass mg:ClaimClass ;\n"
    '  sh:sparql [ sh:message "claim service date falls outside the coverage span" ; '
    f"sh:select {_Q}"
    f"SELECT $this ?value WHERE {{ $this <{P}serviceDate> ?value . "
    f"$this <{P}hasCoverageSpan> ?span . "
    f"?span <{P}effectiveDate> ?effective . ?span <{P}terminationDate> ?termination . "
    f"FILTER (?value < ?effective || ?value > ?termination) }}"
    f"{_Q} ] .\n"
)

# The same rule attached with TOP-LEVEL sh:property. Fast, correct - and UNNAMEABLE.
PROPERTY_SPAN_SHAPE = """
mg:service_date_outside_coverage_span a sh:NodeShape ;
    sh:targetClass mg:ClaimClass ;
    sh:message "claim service date falls outside the coverage span" ;
    sh:property [ sh:path mg:coverageEffectiveDate ; sh:lessThanOrEquals mg:serviceDate ] ;
    sh:property [ sh:path mg:serviceDate ; sh:lessThanOrEquals mg:coverageTerminationDate ] .
"""

# The INVERTED node-level attempt: the inner shape states the HEALTHY condition.
# Kept because its failure is the point - see P2.
INVERTED_SPAN_SHAPE = """
mg:service_date_outside_coverage_span a sh:NodeShape ;
    sh:targetClass mg:ClaimClass ;
    sh:message "claim service date falls outside the coverage span" ;
    sh:not [ sh:and (
        [ sh:property [ sh:path mg:coverageEffectiveDate ; sh:lessThanOrEquals mg:serviceDate ] ]
        [ sh:property [ sh:path mg:serviceDate ; sh:lessThanOrEquals mg:coverageTerminationDate ] ]
    ) ] .
"""

SPARQL_DENIED_LINE = (
    "\nmg:denied_line_without_reason_code a sh:NodeShape ; "
    "sh:targetClass mg:ClaimLineClass ;\n"
    '  sh:sparql [ sh:message "denied line carries no adjustment reason code" ; '
    f"sh:select {_Q}"
    f'SELECT $this WHERE {{ $this <{P}clp02> "4" . '
    f"FILTER NOT EXISTS {{ $this <{P}adjustmentReasonCode> ?code . }} }}"
    f"{_Q} ] .\n"
)


def main() -> int:
    injector = ViolationInjector()
    clean = injector.clean_world(SEED, claim_count=CLAIM_COUNT)
    dirty = {
        shape: injector.world_with(shape, SEED, claim_count=CLAIM_COUNT)
        for shape in ViolationShape
    }
    clean_graph = materialise(clean)
    print(
        f"World: {len(clean.claims)} claims, {len(clean.claim_lines)} lines, "
        f"{len(clean_graph)} triples\n",
        flush=True
    )

    # --- P1: sh:property yields a blank sourceShape; node level yields an IRI ---
    print("P1 - can the violated shape be NAMED?", flush=True)
    span_world, span_oracle = dirty[ViolationShape.SERVICE_DATE_OUTSIDE_COVERAGE_SPAN]
    _, _, named, blanks, _ = validate(
        materialise(span_world, denormalise_span=True), PROPERTY_SPAN_SHAPE
    )
    check(
        "top-level sh:property is UNNAMEABLE",
        blanks > 0 and not named,
        f"named={named} blank_sourceShapes={blanks} - a blank node is not a name, so "
        "C10's violated_shape_names and AC3.3.1 cannot be satisfied this way",
    )
    _, _, named, blanks, _ = validate(materialise(span_world), SPARQL_SPAN_SHAPE)
    check(
        "node-level constraint IS nameable",
        named == ["service_date_outside_coverage_span"] and blanks == 0,
        f"named={named} blank_sourceShapes={blanks}",
    )

    # --- P2: sh:not fires when the INNER shape holds -------------------------
    print("\nP2 - sh:not reports when the inner shape CONFORMS", flush=True)
    _, conforms, named, _, _ = validate(
        materialise(clean, denormalise_span=True), INVERTED_SPAN_SHAPE
    )
    check(
        "an inverted sh:not flags CLEAN data",
        not conforms,
        f"clean world conforms={conforms} - the inner shape stated the HEALTHY "
        "condition, so the gate flags every in-span claim. Only a clean control "
        "catches this; all three rejection tests would still pass",
    )

    # --- P3: node-level core constraints are much faster than sh:sparql ------
    print("\nP3 - cost of sh:sparql versus a node-level core constraint", flush=True)
    sparql_seconds, _, _, _, _ = validate(clean_graph, SPARQL_DENIED_LINE)
    core_seconds, _, _, _, _ = validate(
        clean_graph, NODE_LEVEL_SHAPES.split("mg:patient_responsibility")[0]
    )
    speedup = sparql_seconds / core_seconds if core_seconds else float("inf")
    check(
        "core is at least 5x faster than sh:sparql",
        speedup >= 5.0,
        f"sh:sparql={sparql_seconds:.2f}s core={core_seconds:.2f}s "
        f"speedup={speedup:.1f}x (sh:sparql re-runs its SELECT per focus node)",
    )

    # --- P4: the adopted four-shape gate, in both directions -----------------
    print("\nP4 - the adopted gate: three core shapes plus one sh:sparql", flush=True)
    adopted = NODE_LEVEL_SHAPES + SPARQL_SPAN_SHAPE
    seconds, conforms, named, blanks, _ = validate(clean_graph, adopted)
    check(
        "clean data is ACCEPTED",
        conforms and not named and blanks == 0,
        f"{seconds:.2f}s conforms={conforms} results_named={named}",
    )
    for shape, (world, oracle) in dirty.items():
        seconds, conforms, named, blanks, focus = validate(materialise(world), adopted)
        ok = (
            not conforms
            and named == [shape.value]
            and blanks == 0
            and oracle.subject_identifier in focus
        )
        check(
            f"{shape.value} is rejected and named",
            ok,
            f"{seconds:.2f}s named={named} blanks={blanks} "
            f"oracle_match={oracle.subject_identifier in focus}",
        )

    print()
    if failures:
        print(f"FAILED: {len(failures)} propert{'y' if len(failures) == 1 else 'ies'} "
              f"no longer hold: {failures}")
        return 1
    print("All checked properties hold.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
