# Business Rules — unit `ontology`

Twenty-nine rules in three groups: the formal model (`BR1.x`, 7), the validation gate
(`BR2.x`, 12), and graph traversal with inference from absence (`BR3.x`, 10).

Five of these rules — `BR2.2`, `BR2.5`, `BR2.7`, `BR2.10` and `BR2.12` — were established by
**running `pyshacl`, `rdflib` and `owlrl` in this project's venv**, not by reading
their documentation. Three of the five contradict what a reasonable design would have
assumed, and two of those three would have produced a guard that looks active and
detects nothing: a gate reporting violations it cannot name (`BR2.2`), and a
disjointness axiom enforced by a reasoner that does not enforce it (`BR2.10`). The
third is `BR2.12`: an inverted `sh:not` that flagged every claim in a clean world.

```yaml
rules:

  # --- BR1.x — the formal model -------------------------------------------

  - id: BR1.1
    statement: >
      A denial and a front-end rejection are declared DISJOINT in the formal model, as an axiom
      rather than as a convention.
    category: constraint
    applies_to: DenialClass, RejectionClass
    trigger: loading the formal model
    logic: >
      IF the model is loaded THEN DenialClass and RejectionClass each carry disjoint_with_iri
      naming the other.
    violation_behaviour: >
      This is the formal statement of U3's BR1.11. Without the axiom, definition 1's union of
      denials and rejections reads as a modelling choice rather than the conflation the whole
      demonstration exists to expose.
    source: FR5.1, U3 BR1.11

  - id: BR1.2
    statement: >
      Materialisation of generated records into the instance graph lives in DomainOntologyModel and
      nowhere else.
    category: constraint
    applies_to: DomainOntologyModel
    trigger: loading a generated world
    logic: >
      IF instances are needed THEN they are produced here; the gate and the traversal consume the
      materialised graph and never build one.
    violation_behaviour: >
      Two loaders would drift, and the gate could validate a graph shaped differently from the one
      the traversal walks. It also keeps the gate runnable with no traversal module present.
    source: components.md DomainOntologyModel behaviour, FR5.6

  - id: BR1.3
    statement: >
      The ontology runs ENTIRELY IN PROCESS. No hosted graph database, no network service, no
      external endpoint.
    category: constraint
    applies_to: DomainOntologyModel, SemanticGraphTraversal
    trigger: any graph operation
    logic: >
      IF the graph is queried THEN it is an in-memory rdflib graph in this process.
    violation_behaviour: >
      LC-2's clone-and-run criterion fails the moment a graph service is required, and AC7.3.6
      asserts no external service is a dependency.
    source: FR6.4, TC-10, AC7.3.6, LC-2

  - id: BR1.4
    statement: >
      This unit's query language is SPARQL, and SPARQL is EXCLUDED from the SQL confinement scan.
    category: constraint
    applies_to: DomainOntologyModel, SemanticGraphTraversal
    trigger: the SQL-construction scan running over the package tree
    logic: >
      IF a scan looks for SQL construction outside the two permitted modules THEN SPARQL strings in
      this unit are not findings.
    violation_behaviour: >
      Conflating the two would either fail this unit for holding SPARQL or force the scan to be so
      loose it stops catching real SQL. AC9.2.2 scopes the scan to database-cursor execute calls,
      which is what makes the exclusion precise rather than an exemption.
    source: AC9.2.2, affirmed practice on free-form SQL

  - id: BR1.5
    statement: >
      No model-supplied text ever reaches a SPARQL string. Every query is built from enumerated
      values and IRIs the ontology itself minted.
    category: constraint
    applies_to: SemanticGraphTraversal
    trigger: constructing any SPARQL query
    logic: >
      IF a query is built THEN its variable parts come from a TraversalName, an ExpectedRelation, or
      an IRI this unit minted - never from a string a caller supplied.
    violation_behaviour: >
      SPARQL injection is a real class of defect, and the exclusion in BR1.4 would otherwise be a
      hole rather than a scoping decision. TC-8 forbids the model authoring queries on the governed
      path, and SPARQL is a query language.
    source: TC-8, AC9.2.3, BR1.4

  - id: BR1.6
    statement: >
      The reason-code taxonomy carries each code's semantic_role as DATA, so an authorization defect
      is distinguishable from a contractual reduction without a Python set membership test.
    category: derivation
    applies_to: AdjustmentReasonCodeTerm
    trigger: resolving what a CARC means
    logic: >
      IF a line carries CARC 197 THEN its term's semantic_role identifies it as an authorization
      defect and its parent_term_iri reaches the governing policy family.
    violation_behaviour: >
      This is the project's own thesis applied to itself: meaning lives in the data. It is also what
      makes FR6.1's traversal from line to policy possible at all - a frozenset cannot be traversed.
    source: FR5.1, FR6.1, affirmed practice on semantic literals

  - id: BR1.7
    statement: >
      Minted IRIs are deterministic functions of the record identifiers they represent.
    category: constraint
    applies_to: DomainOntologyModel
    trigger: materialising a record as an instance
    logic: >
      IF the same world is materialised twice THEN every instance carries the same IRI both times.
    violation_behaviour: >
      TC-7 requires byte-identical reruns. A graph whose node identities varied per run would make
      VC-2's run-to-run identity of the governed answer unprovable, and every GraphPath would differ
      between runs while describing the same traversal.
    source: TC-7, VC-2

  # --- BR2.x — the validation gate ---------------------------------------

  - id: BR2.1
    statement: >
      The gate reports EXACTLY THREE outcomes: conformant; non-conformant with the shapes it
      violated; or a validation error with its cause.
    category: validation
    applies_to: ValidationOutcome
    trigger: running the gate
    logic: >
      IF validation completes THEN the outcome is conformant or non-conformant ELSE it is a
      validation error naming what went wrong.
    violation_behaviour: >
      U8 must be able to tell a real semantic violation from a gate that could not run, and
      outcome_kind makes that possible without inspecting the type.
    source: FR5.6, C10, AC3.3.5

  - id: BR2.2
    statement: >
      EVERY validation shape is a NAMED NodeShape whose IRI local name is its violation_shape_name.
      No shape is an inline blank property shape.
    category: constraint
    applies_to: ValidationShape
    trigger: authoring the shapes graph
    logic: >
      IF a violation is reported THEN sh:sourceShape is an IRI whose local name is the
      violation_shape_name the gate reports.
    violation_behaviour: >
      ESTABLISHED BY EXECUTION, and it corrects an assumption that would have broken the contract.
      With the natural SHACL idiom - sh:property with an inline constraint - pyshacl returns
      sh:sourceShape as a BLANK NODE. Measured in this venv, the reported source shape was
      "n9d3923df257b41e6b1db38ed1721ad92b1". C10 requires violated_shape_names and AC3.3.1 requires
      the gate to NAME the violated shape; a blank node id is not a name, so the gate would have
      reported violations it could not identify. Re-run with a named NodeShape, sh:sourceShape came
      back as an IRI with local name "denied_line_without_reason_code" - exactly the required value.
      This rule is therefore a hard constraint on how the shapes graph is authored, not a style
      preference.
    source: C10, AC3.3.1, executed pyshacl 0.40.1 evidence

  - id: BR2.3
    statement: >
      The validation invocation is NEVER wrapped in a bare or broad except.
    category: constraint
    applies_to: SemanticValidationGate
    trigger: invoking pyshacl
    logic: >
      IF pyshacl raises THEN the specific exception types named in BR2.5 are caught and mapped to a
      validation error ELSE the exception propagates.
    violation_behaviour: >
      A gate that "fails" because its shapes file would not parse satisfies VC-4's letter while
      proving nothing. This is the single most important rule in the unit and the one most easily
      violated by a well-meaning try/except.
    source: AC3.3.5, FR5.6, affirmed practice

  - id: BR2.4
    statement: >
      A validation error is never reported as a caught semantic violation, and never as conformant.
    category: validation
    applies_to: ValidationOutcome
    trigger: the gate failing to run
    logic: >
      IF the gate could not run THEN outcome_kind is validation_error with a non-zero exit status
      and error_cause set.
    violation_behaviour: >
      Reporting a broken gate as "no violations found" is the failure mode that would make VC-4
      pass while the gate was inert. Reporting it as a violation would make a tooling fault look
      like a data defect.
    source: FR5.6, C10, AC3.3.5

  - id: BR2.5
    statement: >
      A shapes file that will not parse and a shapes file that parses but is invalid SHACL are TWO
      DISTINCT failures, and both map to validation_error.
    category: validation
    applies_to: SemanticValidationGate
    trigger: loading the shapes graph
    logic: >
      IF the shapes text is not valid Turtle THEN rdflib raises a parse error; ELSE IF the SHACL is
      semantically invalid THEN pyshacl raises a constraint-load error; either way the outcome is
      validation_error with its cause.
    violation_behaviour: >
      ESTABLISHED BY EXECUTION. Measured in this venv: unparseable Turtle raises
      rdflib.plugins.parsers.notation3.BadSyntax (a SyntaxError subclass); SHACL that parses but is
      invalid - sh:minCount given a non-integer - raises pyshacl.errors.ConstraintLoadError. Two
      different types from two different libraries, so a handler naming only one leaves the other
      to crash the run unhandled. AC3.3.5 exercises the first; the second is the more likely defect
      in practice because a shapes file usually parses.
    source: AC3.3.5, executed rdflib 7.6.0 / pyshacl 0.40.1 evidence

  - id: BR2.6
    statement: >
      The gate's violation_shape_name vocabulary is IDENTICAL to U3's ViolationShape members, and
      the agreement is asserted rather than assumed.
    category: constraint
    applies_to: ValidationShape
    trigger: a test comparing the injector's oracle against the gate's report
    logic: >
      IF U3 injects shape X THEN the gate that detects it reports violation_shape_name X.
    violation_behaviour: >
      VC-4's rejection tests compare the gate's report against the injector's own record (U3's
      BR3.3). If the two vocabularies drifted, every such test would fail confusingly, or worse,
      a test asserting only "some violation was found" would pass while the gate detected the wrong
      shape.
    source: VC-4, U3 BR3.2 and BR3.3, AC3.3.6

  - id: BR2.7
    statement: >
      The service-date-outside-coverage-span shape is expressed with sh:sparql, and requires no
      pyshacl advanced mode. It is the ONLY shape that needs sh:sparql: the other three are
      node-level core constraints, which are 15.5x faster and equally nameable (nfr-requirements D1).
    category: constraint
    applies_to: ValidationShape
    trigger: authoring the FR5.4 shape
    logic: >
      IF the shape must compare a value on the claim against two values on a related coverage span
      THEN it is a sh:sparql constraint, because that comparison spans a path and no core SHACL
      constraint component expresses it.
    violation_behaviour: >
      ESTABLISHED BY EXECUTION. FR5.4 is a RELATIONSHIP constraint, not a property constraint: no
      sh:minCount, sh:datatype or sh:lessThan over a single focus node can compare a claim's service
      date against the effective and termination dates of a span reached through a property. Spiked
      in this venv, a sh:sparql constraint flagged the out-of-span claim and passed the in-span one,
      with advanced=False - so the gate needs no advanced-mode flag, which was the open risk.
    source: FR5.4, AC3.3.3, executed pyshacl 0.40.1 evidence

  - id: BR2.8
    statement: >
      The gate is runnable STANDALONE. It requires the formal model and nothing from the graph
      traversal, the semantic layer, or either harness.
    category: constraint
    applies_to: SemanticValidationGate
    trigger: importing or invoking the gate
    logic: >
      IF the gate runs THEN its import closure reaches DomainOntologyModel and U3's records, and no
      traversal, semantic-layer or harness module.
    violation_behaviour: >
      US3.3 requires it, and it is what allows VC-4 to be proved without any of the governed answer
      machinery existing. It is also checkable by an import-graph assertion, as U3's equivalent was.
    source: US3.3, components.md SemanticValidationGate responsibilities

  - id: BR2.9
    statement: >
      Each of the three shapes is validated INDEPENDENTLY against a world carrying only that
      violation, and the clean world is asserted to pass.
    category: validation
    applies_to: SemanticValidationGate
    trigger: testing the gate
    logic: >
      IF shape X is tested THEN the fixture carries only violation X and the gate names X.
    violation_behaviour: >
      One combined dirty fixture would pass even if two of the three were never detected, and a gate
      that rejected everything would satisfy all three rejection tests. The clean control is what
      distinguishes a working gate from a stuck one.
    source: VC-4, AC3.3.1-AC3.3.4, U3 BR3.2

  - id: BR2.10
    statement: >
      The disjointness of a denial and a rejection is enforced by a NAMED SHACL SHAPE, not by OWL
      reasoning.
    category: validation
    applies_to: ValidationShape, DenialClass, RejectionClass
    trigger: an instance typed as both a denial and a rejection
    logic: >
      IF an instance carries both DenialClass and RejectionClass THEN the shape
      rejection_typed_as_denial reports it.
    violation_behaviour: >
      ESTABLISHED BY EXECUTION, and it closes a trap. AC7.2.2 requires the gate to DETECT data that
      types a rejection as a denial. The obvious route is owl:disjointWith plus a reasoner, and owlrl
      is already pinned in requirements.txt - so a reasonable implementer would reach for it.
      Measured in this venv, owlrl's OWL RL deductive closure expanded the graph from 5 triples to
      126 and produced ZERO owl:Nothing assertions: the inconsistency was NOT flagged. The closure
      visibly does work, which is what makes the failure dangerous - a guard that looks active and
      detects nothing. A named SHACL shape using sh:not with sh:class DID detect it, reporting
      rejection_typed_as_denial, and passed the clean case.
    source: AC7.2.2, FR5.1, executed owlrl 7.6.2 / pyshacl 0.40.1 evidence

  - id: BR2.11
    statement: >
      The shapes graph holds FOUR named shapes; ViolationShapeName has THREE members. The fourth
      shape is not a member.
    category: constraint
    applies_to: ValidationShape, ViolationShapeName
    trigger: authoring the shapes graph
    logic: >
      IF the shapes graph is loaded THEN it holds the three VC-4 shapes plus
      rejection_typed_as_denial; ViolationShapeName enumerates only the three.
    violation_behaviour: >
      The three-member set is ENUMERATED by VC-4 and AC3.3.1-AC3.3.3, and U3's injector produces
      exactly those three. Adding a fourth member to ViolationShapeName would break BR2.6's agreement
      assertion against U3 and would break the enumerated set rather than merely extending it - the
      failure mode the project already recorded on 2026-09-17. The disjointness shape is an
      additional gate CAPABILITY required by AC7.2.2, not a VC-4 violation shape, and nothing injects
      it.
    source: AC7.2.2, VC-4, AC3.3.1-AC3.3.3, BR2.6, project rule on enumerated sets

  - id: BR2.12
    statement: >
      Where a shape is expressed as sh:not, the INNER shape states the VIOLATION condition, never
      the healthy condition.
    category: constraint
    applies_to: ValidationShape
    trigger: authoring a shape as sh:not
    logic: >
      IF a shape is sh:not [ X ] THEN X describes the defect, so the gate reports a violation
      exactly when the defect is present.
    violation_behaviour: >
      ESTABLISHED BY EXECUTION, and the failure was realised rather than imagined. sh:not [X]
      reports a violation when the focus node CONFORMS to X. An inner shape stating the healthy
      condition - effective date <= service date <= termination date - inverted the gate and flagged
      2,000 of 2,000 claims in a CLEAN world. That formulation would have passed all three VC-4
      rejection tests, because a gate that rejects everything rejects the dirty fixtures too. Only
      the clean control (AC3.3.4) distinguished it from a working gate.
    source: AC3.3.4, VC-4, executed pyshacl 0.40.1 evidence

  # --- BR3.x — traversal and inference from absence -----------------------

  - id: BR3.1
    statement: >
      A traversal is requested by an ENUMERATED TraversalName plus an IRI, never by free text.
    category: constraint
    applies_to: TraversalQuery
    trigger: any traversal request
    logic: >
      IF a traversal is requested THEN its name is a TraversalName member and its start node is an
      IRI the ontology minted.
    violation_behaviour: >
      AC9.2.3 bars str parameters on a governed tool. A string traversal name is a free-text path
      into the graph in all but name, and the governed path's whole claim is that the model chooses
      among enumerated operations rather than composing queries.
    source: AC9.2.3, C9, TC-8

  - id: BR3.2
    statement: >
      An absence is reported as an explicit FINDING, never as an empty result, a None, or a
      zero-length collection.
    category: derivation
    applies_to: AbsenceFinding
    trigger: querying for an authorization request that does not exist
    logic: >
      IF no authorization request exists for a cohort member whose contract required one THEN an
      AbsenceFinding is returned carrying the conclusion and the accountable party.
    violation_behaviour: >
      An empty result is indistinguishable from "not looked for", and a caller cannot tell a
      meaningful absence from a failed query. AC7.3.2 requires the finding; this is the ontology's
      distinctive contribution to the governed answer.
    source: FR6.2, AC7.3.2, US7.3

  - id: BR3.3
    statement: >
      An AbsenceFinding carries the graph path that was traversed to ESTABLISH the absence.
    category: constraint
    applies_to: AbsenceFinding
    trigger: emitting an absence finding
    logic: >
      IF an absence is concluded THEN graph_path_identifier names the cohort-to-member-to-expected-
      request path that was walked.
    violation_behaviour: >
      Without the search path, "nothing is there" is an unfalsifiable claim. It is also what lets
      VC-6's four-part provenance hold for a conclusion drawn from absence, which would otherwise
      have no path to cite.
    source: AC7.3.2, VC-6, C9

  - id: BR3.4
    statement: >
      The root cause is attributed to the MISSING NOTIFICATION, never to provider behaviour.
    category: derivation
    applies_to: AbsenceFinding
    trigger: deriving the root cause
    logic: >
      IF the absence is established THEN accountable_party is the health system that failed to
      notify, and conclusion names the notification requirement.
    violation_behaviour: >
      AC7.3.3 requires it. Attributing the denials to provider behaviour would be a plausible and
      WRONG answer - which is precisely the kind of error the governed path exists to avoid, so
      getting it wrong here would undercut the demonstration from the inside.
    source: AC7.3.3, FR6.2

  - id: BR3.5
    statement: >
      Affected tax identifiers roll up to their parent health system through the graph, a
      many-to-one the flat warehouse cannot express.
    category: derivation
    applies_to: GraphPath
    trigger: rolling up affected providers
    logic: >
      IF affected tax identifiers are supplied THEN the traversal returns their parent health system.
    violation_behaviour: >
      FR6.3 and AC7.3.4. The warehouse deliberately holds no column for this relation (U3's BR4.7),
      so it is one of the three facts that make the governed path's advantage structural rather than
      a matter of query skill.
    source: FR6.3, AC7.3.4, U3 BR4.7

  - id: BR3.6
    statement: >
      A policy citation resolves to a document AND a section, not merely to a policy identifier.
    category: derivation
    applies_to: PolicyCitation
    trigger: resolving a citation for a governed claim
    logic: >
      IF a citation is requested THEN it carries the medical policy document, the section, the
      policy identifier, and the quoted span.
    violation_behaviour: >
      VC-6 part 3 requires a policy citation, and a bare policy identifier is not a citation - a
      reader cannot check it. The quoted span is what makes it verifiable.
    source: VC-6, FR6.1, ADR-015, C9

  - id: BR3.7
    statement: >
      Traversal results are returned as NAMED paths that other components cite by identifier.
    category: constraint
    applies_to: GraphPath
    trigger: returning any traversal result
    logic: >
      IF a path is returned THEN it carries a graph_path_identifier, its traversal_name, its
      endpoints and its edge sequence.
    violation_behaviour: >
      C11's metric result record cites a graph path by identifier. A path returned without one
      cannot be cited, and VC-6's provenance would have to be reconstructed at each call site.
    source: C9, C11, VC-6

  - id: BR3.8
    statement: >
      The warehouse-only best-effort attempt at the same question is recorded as a FAILED ATTEMPT,
      never as a proof of impossibility.
    category: constraint
    applies_to: AbsenceFinding
    trigger: reporting that the conclusion is not reachable from the warehouse alone
    logic: >
      IF the warehouse-only attempt is reported THEN it is labelled a recorded best-effort attempt
      with its query text, not a demonstration that no query could succeed.
    violation_behaviour: >
      AC7.3.7 is explicit that this is decidable only as a failed attempt. Claiming impossibility
      would be an unprovable negative and exactly the kind of overclaim this project's honesty
      criteria exist to prevent - the demonstration is strong enough without it.
    source: AC7.3.7, VC-7

  - id: BR3.9
    statement: >
      Errors surface at the graph boundary: a missing instance, an unresolvable IRI, or an empty
      traversal is raised with its cause, never silently returned as a default.
    category: validation
    applies_to: SemanticGraphTraversal
    trigger: a traversal that cannot complete
    logic: >
      IF a start node does not exist or a required edge is missing THEN the failure is raised naming
      the traversal and the node ELSE the path is returned.
    violation_behaviour: >
      A traversal that returned an empty path on a missing node would make BR3.2's meaningful
      absence indistinguishable from a lookup bug - the one confusion this unit must never permit.
    source: construction phase guardrails, FR6.1, BR3.2

  - id: BR3.10
    statement: >
      Traversal is DETERMINISTIC: the same query against the same world returns the same path,
      including the order of the edge sequence.
    category: constraint
    applies_to: GraphPath
    trigger: repeating a traversal
    logic: >
      IF the same TraversalQuery runs twice against the same materialised world THEN edge_sequence
      is identical, in the same order.
    violation_behaviour: >
      SPARQL results are UNORDERED unless ORDER BY is given - the same hazard this project measured
      in SQL, where GROUP BY without ORDER BY produced 21 distinct row orderings in 30 runs. VC-2
      requires run-to-run identity of the governed answer, and a graph path is part of that answer.
    source: VC-2, TC-7, project rule on explicit ordering
```

## Rules summary

| Group | Rules | Concern |
|---|---|---|
| `BR1.x` | 7 | The formal model: axioms, materialisation, in-process, SPARQL confinement, determinism |
| `BR2.x` | 12 | The validation gate: three outcomes, named shapes, no broad except, independence, disjointness by shape not by reasoner |
| `BR3.x` | 10 | Traversal, inference from absence, citations, ordering |
| **Total** | **29** | |

**Five rules rest on executed evidence rather than documentation**: `BR2.2` (named
shapes, because blank nodes are unnameable), `BR2.5` (two distinct exception types from
two libraries), `BR2.7` (`sh:sparql` needed for the coverage-span shape, advanced mode
not needed), `BR2.10` (`owlrl` does NOT flag the disjointness, so the axiom must be
enforced by a shape), and `BR2.12` (an inverted `sh:not` flags clean data). Three of the
five contradict what the natural design would have assumed, and two of those three would
have produced a guard that looks active while detecting nothing.

## Sources

- `../../../inception/requirements-analysis/requirements.md` — `FR5.1`–`FR5.6`,
  `FR6.1`–`FR6.4`
- `../../../inception/user-stories/stories.md` — `AC3.3.1`–`AC3.3.6`,
  `AC7.3.1`–`AC7.3.7`, `AC9.2.2`, `AC9.2.3`
- `../../../inception/contract-design/contract-summary.md` — `C9`, `C10`, `C11`
- `../../../inception/domain-design/components.md` — the three components' declared
  behaviour and responsibilities
- `../../../inception/units-generation/unit-of-work.md` § `U4` — the implementation
  notes, including the three-outcome requirement and the no-broad-except rule
- `../../synthetic-data/functional-design/rules.md` — `BR1.11` (denial/rejection
  disjointness), `BR3.2` and `BR3.3` (one shape per world, the injector's oracle),
  `BR4.7` (the three withheld facts)
- `aidlc/spaces/default/memory/team.md` — the affirmed practices on free-form SQL,
  semantic literals, error handling at boundaries, and negative controls
- `aidlc/spaces/default/memory/project.md` — the explicit-ordering rule measured on
  this project's engine
- Executed evidence in the project venv (`rdflib` 7.6.0, `pyshacl` 0.40.1): the
  blank-node source shape, the two exception types, and the `sh:sparql` constraint
  working with `advanced=False`

## Assumptions & Open Questions

**A1 — `BR2.2` constrains how the shapes graph is authored, which is arguably an
implementation decision.** It is recorded as a rule because the contract obligation it
protects (`C10`'s `violated_shape_names`, `AC3.3.1`'s "names the violated shape") is
unsatisfiable without it. A downstream author who chose the ordinary `sh:property`
idiom would produce a gate that works and reports unusable names.

**A2 — `BR3.10` assumes a graph path's edge sequence is part of the governed answer
for `VC-2` purposes.** If `VC-2` is later read as covering only the numeric rate, the
rule is still worth keeping but its source weakens to `TC-7`. Flagged because the
cost of an explicit `ORDER BY` in SPARQL is near zero and the cost of intermittent
ordering instability is high.

**A3 — `BR3.8` records a constraint on how a result is *described* rather than on
what the code computes.** It is here because `AC7.3.7` makes the distinction a success
criterion, and because the tempting overclaim ("the warehouse cannot answer this") is
both unprovable and unnecessary.

**A4 — No rule fixes the SHACL severity level for the three shapes.**
`ValidationShape.severity` is a declared attribute; `sh:Violation` is the obvious
choice since all three are violations `VC-4` requires the gate to reject, but nothing
upstream states it. Defaulting to `sh:Violation` at code generation unless a reviewer
objects.
