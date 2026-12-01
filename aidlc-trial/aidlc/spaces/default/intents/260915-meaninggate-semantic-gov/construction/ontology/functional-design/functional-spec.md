# Functional Specification — unit `ontology`

The formal model, the validation gate, and the graph traversal that concludes
something from what is **not** there. Eighteen entities, twenty-nine rules, five
workflows.

This unit is where the demonstration's central asymmetry is built. The warehouse
deliberately holds no column for an authorization request, a contract notice term, or
the provider-to-parent relation (`U3`'s `BR4.7`). Everything the governed path knows
that the ungoverned path cannot reach, it knows through this unit.

**Five design constraints in this specification were established by executing
`rdflib` 7.6.0, `pyshacl` 0.40.1 and `owlrl` 7.6.2 in this project's virtual
environment** — `BR2.2`, `BR2.5`, `BR2.7`, `BR2.10` and `BR2.12`. Three of the five
contradict what the natural design would have assumed, and two of those three would
have produced a guard that looks active while detecting nothing. They are marked
**[measured]** where they appear.

---

## W1 — Materialising a generated world as formal instances

**Actor.** `DomainOntologyModel`. **Trigger.** A `GeneratedWorld` from `U3`.

1. Load the formal model: the nine classes, the reason-code taxonomy, the
   disjointness axiom, and the terminology mappings (`FR5.1`).
2. For each generated record, mint an IRI as a deterministic function of the record's
   own identifier (`BR1.7`) and assert it as an instance of its class.
3. Assert the properties the shapes and traversals need: claim status, adjustment
   reason code, adjustment group, service date, coverage span dates, provider parent,
   cohort membership, and the notification expectation.
4. Return the in-memory graph.

**Materialisation lives here and nowhere else** (`BR1.2`). The gate and the traversal
consume this graph; neither builds one. Two loaders would drift, and the gate could
end up validating a graph shaped differently from the one the traversal walks.

**The graph is in-process throughout** (`BR1.3`, `FR6.4`, `TC-10`). No hosted graph
database, no network call. `LC-2`'s clone-and-run criterion fails the moment a graph
service is required.

**Why determinism matters here specifically.** `VC-2` requires run-to-run identity of
the governed answer, and a `GraphPath` is part of that answer. If IRIs were minted
from a counter or a `uuid4`, every path would differ between runs while describing the
same traversal.

---

## W2 — Running the validation gate

**Actor.** `SemanticValidationGate`. **Trigger.** A materialised graph and the shapes
graph. **Returns.** `GateOutcome` — `Conformant` | `NonConformant` | `ValidationError`.

1. Parse the shapes graph. **If the Turtle will not parse, return `ValidationError`
   naming the cause** — do not proceed.
2. Invoke `pyshacl` against the instance graph. **If the SHACL is semantically invalid,
   return `ValidationError`** — a different failure from step 1, and a different
   exception type. **[measured]**
3. If validation completed and conforms, return `Conformant` with exit status 0.
4. Otherwise extract each result's `sh:sourceShape`, take its IRI local name as the
   `violation_shape_name`, and return `NonConformant` with the names, the count, and
   exit status 1.

### The three outcomes, and why the third one is the whole point

| Outcome | Meaning | Exit | `outcome_kind` |
|---|---|---|---|
| `Conformant` | The data satisfies every shape | 0 | `conformant` |
| `NonConformant` | The **designed failure** `VC-4` tests for | 1 | `non_conformant` |
| `ValidationError` | The gate **could not run** | 1 | `validation_error` |

`U8` must distinguish the second from the third, and `outcome_kind` lets it do so
**without inspecting the type** (`C10`). A gate that reported a broken shapes file as
"no violations found" would make `VC-4` pass while the gate was entirely inert — which
is the failure this project keeps catching in other guises.

### Never a broad `except` (`BR2.3`)

The two failure modes are caught by **naming their exception types**, not by wrapping
the call:

| Failure | Raises | **[measured]** |
|---|---|---|
| Shapes text is not valid Turtle | `rdflib.plugins.parsers.notation3.BadSyntax` (a `SyntaxError`) | yes |
| SHACL parses but is invalid | `pyshacl.errors.ConstraintLoadError` | yes |

**Two different types from two different libraries.** A handler naming only one leaves
the other to crash the run unhandled, and `AC3.3.5` exercises only the first — so the
second is the more likely defect in practice, because a shapes file usually parses.

### Every shape is a named `NodeShape` (`BR2.2`) — **[measured]**

This is the finding most likely to have been got wrong. Authored the natural way — an
`sh:NodeShape` with an inline `sh:property` constraint — `pyshacl` reports
`sh:sourceShape` as a **blank node**. The observed value was
`n9d3923df257b41e6b1db38ed1721ad92b1`.

`C10` requires `violated_shape_names` and `AC3.3.1` requires the gate to **name** the
violated shape. A blank node identifier is not a name. The gate would have reported
violations it could not identify, and the test comparing its report against `U3`'s
injector oracle could never have passed.

Re-authored as a **named** `NodeShape` with the constraint in `sh:sparql`,
`sh:sourceShape` came back as an IRI whose local name was
`denied_line_without_reason_code` — exactly the required value. Hence the rule: no
shape is an inline blank property shape.

### The four shapes — the three `VC-4` shapes plus the disjointness shape

| `violation_shape_name` | Targets | Constraint intent | Expression |
|---|---|---|---|
| `denied_line_without_reason_code` | `ClaimLineClass` | A line denied at the header carries no adjustment reason code, so it is attributable to no denial category while still counting as a denial in the total | **node-level `sh:not`** |
| `patient_responsibility_typed_as_denial` | `ClaimLineClass` | A `PR`-group line stamped with the denied status conflates "the payor refused" with "the member owes" | **node-level `sh:not`** |
| `service_date_outside_coverage_span` | `ClaimClass` | A claim's service date falls outside its member's coverage span — a **relationship** defect no single row exhibits | `sh:sparql` |
| `rejection_typed_as_denial` | `ClaimLineClass` | An instance typed as both a denial and a rejection, which the disjointness axiom forbids (`AC7.2.2`). **Not a `VC-4` shape and nothing injects it** — see `BR2.11` | **node-level `sh:not`** |

**CORRECTED 2026-09-25.** This table originally specified `sh:sparql` for all three
`VC-4` shapes. The `nfr-requirements` stage measured the alternatives and
`../nfr-requirements/tech-stack-decisions.md` D1 records the decision: a node-level
`sh:not` over core constraints is **15.5× faster** and equally nameable, verified in
both directions by `../nfr-requirements/shacl-formulation-verification.py`.

The correction is applied here rather than left owed because leaving it would hand
code generation **two conflicting authoritative specifications**, and a generator
following the original text would emit blank-node `sh:sourceShape` values — making
`C10`'s `violated_shape_names` and `AC3.3.1`'s naming requirement unsatisfiable, and
failing `VC-4`. Reaching this file required a redo jump, taken deliberately.

**Why the coverage-span shape keeps `sh:sparql`.** Of the three properties it needs
— correct, nameable, fast — no formulation gives all three. The core alternative
requires denormalising the span's dates onto the claim and attaches with
`sh:property`, which reports a blank `sh:sourceShape` and so cannot be named.
Correctness and nameability are contractual; speed is not.

**`service_date_outside_coverage_span` requires `sh:sparql` and this was the open
implementability risk** (`BR2.7`). **[measured]** It compares a value on the claim
against two values on a coverage span reached through a property: no core SHACL
constraint component — `sh:minCount`, `sh:datatype`, `sh:lessThan` — expresses a
comparison across a path. Spiked in this venv, an `sh:sparql` constraint flagged the
out-of-span claim and passed the in-span one, **with `advanced=False`**. The gate
therefore needs no advanced-mode flag, which was the specific thing at risk.

### The inner shape of an `sh:not` states the VIOLATION condition (`BR2.12`) **[measured]**

`sh:not [X]` reports a violation when the focus node **conforms** to `X`, so `X` must
express the defect rather than the healthy state. This is not a subtlety worth
skipping: an inverted formulation was written during the NFR pass and **flagged
2,000 of 2,000 claims in a clean world**.

That formulation would have passed **all three** `VC-4` rejection tests, because a
gate that rejects everything rejects the dirty fixtures too. Only the clean control
(`AC3.3.4`) distinguished it from a working gate — which makes it the clearest
demonstration in this project so far of why a negative control is not optional.

### Tested in both directions, independently (`BR2.9`)

Three rejection tests, one per shape, each against a world carrying **only** that
violation — plus a clean control. One combined dirty fixture would pass even if two of
the three were never detected; and a gate that rejected everything would satisfy all
three rejection tests, which is what the clean control exists to rule out.

The invalid worlds come from `U3`'s injector (`AC3.3.6`), never from hand-written
fixtures, and the gate's report is compared against the injector's **own record** —
never against the gate's own view of itself, which would be circular (`U3`'s `BR3.3`).

### Standalone (`BR2.8`)

The gate's import closure reaches `DomainOntologyModel` and `U3`'s records, and
nothing from the traversal, the semantic layer, or either harness. `VC-4` can
therefore be proved before any of the governed-answer machinery exists — and the
property is checkable by an import-graph assertion, as `U3`'s equivalent was.

---

## W3 — Traversing from a claim line to its governing policy

**Actor.** `SemanticGraphTraversal`. **Trigger.** A `TraversalQuery`.
**Returns.** `GraphPath`.

1. Accept an **enumerated** `TraversalName` and a start IRI (`BR3.1`). Never a string
   traversal name and never caller-supplied query text.
2. Build the SPARQL from the enumerated name and the minted IRI (`BR1.5`).
3. Walk line → adjustment reason code → reason-code term → governing
   utilization-management policy (`FR6.1`).
4. Return a named path with its identifier, endpoints, and **ordered** edge sequence.

**SPARQL results are unordered unless `ORDER BY` is given** (`BR3.10`). This is the
same hazard this project already measured in SQL, where `GROUP BY` without `ORDER BY`
produced 21 distinct row orderings in 30 runs. Every compiled traversal carries an
explicit ordering.

**This unit's query language is SPARQL, and SPARQL is excluded from the SQL
confinement scan** (`BR1.4`, `AC9.2.2`). The scan targets database-cursor `execute`
calls, which is what makes the exclusion a precise scoping decision rather than an
exemption. `BR1.5` is what stops it being a hole: no model-supplied text ever reaches
a SPARQL string.

---

## W4 — Concluding something from what is not there

**Actor.** `SemanticGraphTraversal`. **Trigger.** An `AbsenceQuery`.
**Returns.** `AbsenceFinding`. **This is the unit's distinctive contribution.**

1. Resolve the notification cohort for the policy.
2. Traverse cohort → expected member → authorization request.
3. Find that for exactly one member, **no** authorization request exists.
4. Confirm that member's contract **required** prior notice — this is what makes the
   absence a defect rather than a permissible gap.
5. Return an `AbsenceFinding` carrying the conclusion, the accountable party, and
   **the path that was traversed to establish the absence**.

**An absence is a finding, never an empty result** (`BR3.2`, `AC7.3.2`). Not `None`,
not a zero-length collection. An empty result is indistinguishable from "not looked
for", and a caller cannot tell a meaningful absence from a failed query.

**The finding carries its search path** (`BR3.3`). Without it, "nothing is there" is
an unfalsifiable claim. It is also what lets `VC-6`'s four-part provenance hold for a
conclusion drawn from absence, which would otherwise have no path to cite.

**The root cause is the missing notification, never provider behaviour** (`BR3.4`,
`AC7.3.3`). Attributing the denials to provider behaviour would be a plausible and
**wrong** answer — exactly the kind of error the governed path exists to avoid. Getting
it wrong here would undercut the demonstration from the inside.

**Step 4 depends on a fact the warehouse does not hold.** `AuthorizationRequestClass`
carries `expected_presence_property`, sourced from the absent health system's
`ContractTermRecord.notice_requirement`. Both that expectation and the cohort
membership are among the three facts `U3`'s `BR4.7` deliberately keeps out of the wide
table.

### The warehouse-only comparison is a failed attempt, not a proof (`BR3.8`)

`AC7.3.7` is explicit: the recorded best-effort warehouse-only query for the same
question is decidable only as a **recorded failed attempt**, never as a proof of
impossibility. Claiming that no query could succeed would be an unprovable negative
and precisely the overclaim this project's honesty criteria exist to prevent. The
demonstration is strong enough without it.

---

## W5 — Rolling up, and resolving a citation

**Actor.** `SemanticGraphTraversal`.

**Roll-up** (`FR6.3`, `AC7.3.4`, `BR3.5`). Affected provider tax identifiers roll up
to their parent health system through the graph. The warehouse holds no column for
this relation, so it is one of the three facts making the governed path's advantage
structural rather than a matter of query skill.

**Citation** (`FR6.1`, `VC-6`, `BR3.6`). A `PolicySubject` resolves to a
`PolicyCitation` carrying the medical policy document, the section, the policy
identifier, and the quoted span. A bare policy identifier is not a citation — a reader
cannot check it; the quoted span is what makes it verifiable. Resolved here rather
than by a separate policy component (`ADR-015`), because a citation is the end of a
traversal rather than a separate retrieval concern.

---

## State machine — the validation gate

```mermaid
stateDiagram-v2
    [*] --> ParsingShapes
    ParsingShapes --> ValidationError: Turtle will not parse
    ParsingShapes --> Validating: shapes parsed
    Validating --> ValidationError: SHACL invalid
    Validating --> Conformant: conforms
    Validating --> NonConformant: violations found
    Conformant --> [*]: exit 0
    NonConformant --> [*]: exit 1
    ValidationError --> [*]: exit 1
```

Text fallback: the gate starts by parsing the shapes graph. Unparseable Turtle goes
straight to `ValidationError`. Otherwise validation runs; semantically invalid SHACL
also yields `ValidationError`. A completed validation yields `Conformant` (exit 0) or
`NonConformant` (exit 1). All three are terminal, and the two error-shaped outcomes
are distinguishable by `outcome_kind` rather than by exit status, which they share.

## State machine — an absence conclusion

```mermaid
stateDiagram-v2
    [*] --> ResolvingCohort
    ResolvingCohort --> TraversalFailed: cohort IRI unknown
    ResolvingCohort --> CheckingMembers: cohort resolved
    CheckingMembers --> AllPresent: every member has a request
    CheckingMembers --> MemberMissing: a member has none
    MemberMissing --> PermissibleGap: contract requires no notice
    MemberMissing --> AbsenceFinding: contract requires notice
    AllPresent --> [*]
    PermissibleGap --> [*]
    AbsenceFinding --> [*]
    TraversalFailed --> [*]
```

Text fallback: resolving an unknown cohort IRI raises rather than returning empty
(`BR3.9`). With the cohort resolved, members are checked for authorization requests.
If all are present, there is nothing to conclude. If one is missing, the contract
decides: without a notice requirement the omission is a **permissible gap** and no
finding is emitted; with one, it is a defect and an `AbsenceFinding` is returned. That
branch is why `expected_presence_property` exists.

## Entity-relationship view (derived from `entities.md`)

```mermaid
erDiagram
    ClaimClass ||--o{ ClaimLineClass : "has lines"
    ClaimClass }o--|| CoverageSpanClass : "covered by"
    ClaimLineClass }o--|| AdjustmentReasonCodeTerm : "carries"
    AdjustmentReasonCodeTerm }o--|| UtilizationManagementPolicyClass : "governed by"
    ProviderClass }o--|| HealthSystemClass : "rolls up to"
    HealthSystemClass ||--o{ AuthorizationRequestClass : "submits"
    ProcedureCodeTerm ||--|| TerminologyMapping : "mapped by"
    TerminologyMapping ||--|| ProcedureGroupTerm : "into"
    DenialClass }|..|{ RejectionClass : "DISJOINT WITH"
    ValidationShape }o--|| ClaimLineClass : "targets"
    AbsenceFinding }o--|| AuthorizationRequestClass : "records absence of"
    GraphPath ||--o{ AbsenceFinding : "establishes"
```

Text fallback: claims have lines and are covered by a coverage span. A line carries an
adjustment reason code, whose term is governed by a utilization-management policy —
that chain is `W3`. Providers roll up to a health system, which submits authorization
requests; the **missing** one is `W4`. Procedure codes map into procedure groups
through terminology mappings. `DenialClass` and `RejectionClass` are declared
**disjoint**, which is the formal form of `U3`'s `BR1.11`. Shapes target classes,
mostly `ClaimLineClass`. An `AbsenceFinding` records the absence of an authorization
request and cites the graph path that established it.

## Rules summary (derived from `rules.md`)

| Group | Count | Concern |
|---|---|---|
| `BR1.x` | 7 | Formal model: disjointness axiom, single materialisation point, in-process, SPARQL confinement, deterministic IRIs |
| `BR2.x` | 12 | Gate: three outcomes, named shapes **[measured]**, two exception types **[measured]**, `sh:sparql` **[measured]**, disjointness by shape not by reasoner **[measured]**, four shapes against three enumerated names, no broad `except`, standalone, independent shape tests |
| `BR3.x` | 10 | Traversal: enumerated queries, absence as a finding with its search path, root cause attribution, roll-up, citations, explicit ordering |
| **Total** | **29** | |

## What this unit deliberately does NOT do

- **It holds no metric definitions and constructs no SQL.** Those are `U5`'s. This
  unit's query language is SPARQL over an in-process graph.
- **It does not compute a denial rate.** It supplies the graph path, the absence
  finding, and the policy citation that a metric record cites; the rate itself is
  `U5`'s.
- **It does not read the warehouse.** It reads generated records. The warehouse is a
  flattening of the same records for the *ungoverned* path to query.
- **It does not import the ungoverned harness**, and no ungoverned-path module imports
  it. That is the structural reason the contrast is not a query-skill difference.
- **It does not prove the warehouse cannot answer the question** (`BR3.8`). It records
  a failed best-effort attempt, which is what `AC7.3.7` says is decidable.
- **It does not require a graph database.** Nothing to install, nothing to run.

## Sources

- `../../../inception/requirements-analysis/requirements.md` — `FR5.1`–`FR5.6`
  (ontology and gate), `FR6.1`–`FR6.4` (traversal and absence)
- `../../../inception/user-stories/stories.md` — `US3.3` with `AC3.3.1`–`AC3.3.6`;
  `US7.3` with `AC7.3.1`–`AC7.3.7`; `AC9.2.2` (scan scope), `AC9.2.3` (no `str`
  parameters on a governed tool)
- `../../../inception/contract-design/contract-summary.md` — `C9` (traversal payloads
  and their enumerated parameters), `C10` (the three-outcome union), `C11` (the metric
  record that cites a graph path)
- `../../../inception/domain-design/components.md` — `DomainOntologyModel`,
  `SemanticValidationGate`, `SemanticGraphTraversal`, their behaviour and all eighteen
  entities; `ADR-015` (citation resolved in the traversal)
- `../../../inception/units-generation/unit-of-work.md` § `U4 — ontology` — ownership,
  boundary, the `TC-4` mandate, the three-outcome requirement, the no-broad-except
  rule, and the `Q6` entity split
- `./entities.md`, `./rules.md` — this stage's own entity set and rules
- `../../synthetic-data/functional-design/rules.md` — `BR1.11`, `BR3.2`, `BR3.3`,
  `BR4.7`
- `aidlc/spaces/default/memory/team.md`, `project.md` — affirmed practices on
  free-form SQL, semantic literals as data, boundary error handling, negative
  controls, and explicit ordering
- **Executed evidence**, `rdflib` 7.6.0 and `pyshacl` 0.40.1 in the project venv:
  blank-node `sh:sourceShape` under the `sh:property` idiom versus an IRI under a
  named `NodeShape`; `BadSyntax` versus `ConstraintLoadError`; `sh:sparql` succeeding
  with `advanced=False`

## Assumptions & Open Questions

### `OQ-U4-1` — `C9`'s parameter types fail a mechanised `AC9.2.3`. **RESOLVED 2026-09-24.**

**The human chose option 1 combined with option 2: adopt `NewType` for minted
identifiers, and read `AC9.2.3`'s no-`str` clause as binding the tool signature and any
free-text-shaped field rather than forbidding an identifier. No confirmed criterion is
amended.**

**The DIRECTION is settled; the SATISFACTION is not.** `AC9.2.3` is recorded as
`Deferred` in `traceability.json`, not `OK`, and the distinction matters. A first
revision marked it `OK` and the reviewer rejected that as a Major finding: `C9` still
annotates four fields as `str`, and **code generation follows frozen contracts** — so
until the amendment below lands, a generator following `C9` emits `str` and the
criterion's letter fails. Marking it `OK` while this same section recorded that
outstanding obligation would have given the status and the prose opposite signals,
which is the identical false-OK that `AC7.3.5` had just been corrected for one entry
earlier in the same file.

**What this means for the code**, and the reviewer's finding R-02 corrected an earlier
claim here. An earlier version of this section said "`C9` itself needs no change under
options 1 or 2". That was **wrong** for option 1: the runtime behaviour is unchanged
because a `NewType` over `str` *is* a `str` at run time, but the **annotations change**,
and `mypy` enforcement is exactly the point of choosing it. `C9`'s Python block must
have its four `str` annotations sharpened, or the contract text and the implementation
will silently disagree:

| Type | Field | Was | Becomes |
|---|---|---|---|
| `TraversalQuery` | `start_node_iri` | `str` | `NodeIri` |
| `AbsenceQuery` | `cohort_identifier` | `str` | `CohortIdentifier` |
| `PolicySubject` | `utilization_management_policy_identifier` | `str` | `PolicyIdentifier` |
| `PolicySubject` | `section_identifier` | `str \| None` | `SectionIdentifier \| None` |

Sharpening `C9`'s block is an amendment to a **frozen contract** and needs its own
change request — the same route the `C5` amendment took in `synthetic-data`. It is
recorded here as an obligation rather than applied, because this stage cannot edit
`contract-summary.md`.

The reasoning that led here is kept below, because the conflict is subtle and a future
reader will need it.

---

It was not a judgement call to make alone: it is a direct conflict between a frozen
contract and a confirmed acceptance criterion, and it changes what code gets written.

`AC9.2.3` requires that for every public governed tool, `typing.get_type_hints`
resolves every parameter to "an `Enum` subclass, a `Literal`, or a dataclass composed
**only of those**, and **no parameter is annotated `str`**". It is described upstream
as "the single highest-leverage new check in the set because it mechanises `TC-8`".

`C9` declares:

| Type | Field | Annotation |
|---|---|---|
| `TraversalQuery` | `start_node_iri` | `str` |
| `AbsenceQuery` | `cohort_identifier` | `str` |
| `PolicySubject` | `utilization_management_policy_identifier` | `str` |
| `PolicySubject` | `section_identifier` | `str \| None` |

These are dataclasses, but they are **not composed only of enums and literals**.
Measured in this venv: `get_type_hints(TraversalQuery)['start_node_iri'] is str`
evaluates **`True`**, so a check written to the criterion's letter rejects `C9`'s own
governed tools. `contract-summary.md` notes that "`AC9.2.3` bars `str` parameters on a
governed tool, so the input types are where that criterion actually bites" — and then
declares four of them, relying on the comment `# an IRI the ontology minted, not
model-supplied prose` to carry the distinction. A comment is not a type.

The tension is real rather than pedantic: **an IRI is fundamentally a string**, so no
design that accepts an IRI can satisfy the criterion read strictly. The options are
not equivalent:

1. **`NewType`.** `NodeIri = NewType("NodeIri", str)`. Measured: `get_type_hints`
   returns the `NewType` object, so `ann is str` is `False` and the check passes, while
   `NodeIri.__supertype__` is still `str`. This is **not** merely cosmetic — `mypy`
   rejects passing a bare `str` where `NodeIri` is expected, so provenance becomes
   statically enforced. But a checker that accepts a `NewType` over `str` while
   rejecting `str` is drawing a line only the type checker enforces, and a reader could
   fairly call it a loophole.
2. **Read the criterion as scoping to the tool's own parameters**, which here are
   dataclasses, without recursing into every field. `C9` then passes as written and the
   criterion still bites where it was aimed — barring a free-text query, an SQL
   fragment, or an arbitrary predicate as a parameter. This is the reading most
   faithful to the criterion's stated *purpose* and least faithful to its wording.
3. **Amend `AC9.2.3`** to carve out a minted-identifier type explicitly, making the
   intent unambiguous at the cost of changing a confirmed criterion.

**The recommendation was 1 combined with 2, and it is what the human chose**: express
minted identifiers as `NewType` aliases so `mypy` enforces that an IRI came from the
ontology rather than from a caller, and read the "no `str`" clause as binding the tool
signature and any free-text-shaped field — not as forbidding an identifier. That keeps
the check executable, keeps it meaningful, and amends no confirmed criterion.

The decision was escalated rather than taken here because option 3 touches `AC9.2.3`
and options 1 and 2 both affect `U7`'s governed tools as much as this unit's — so
whichever was chosen, it binds a unit this stage does not own.

### Other assumptions

**A1 — `BR2.2` is a constraint on how the shapes graph is authored**, which is
arguably an implementation decision rather than a functional rule. It is recorded here
because the contract obligation it protects — `C10`'s `violated_shape_names` and
`AC3.3.1`'s "names the violated shape" — is **unsatisfiable** without it. An author
who reached for the ordinary `sh:property` idiom would produce a gate that runs and
reports unusable names.

**A2 — The IRI base is not fixed upstream.** The spike used
`https://meaninggate.example/ontology#`. `example` is reserved by RFC 2606 and so
cannot collide with a real namespace. Recorded rather than silently chosen; it binds
nothing outside this unit.

**A3 — `sh:Violation` is assumed as the severity for all three shapes** (`rules.md`
`A4`). All three are violations `VC-4` requires the gate to reject, so no other
severity is defensible, but nothing upstream states it.

**A4 — `ValidationOutcome` is one entity in `components.md` and three dataclasses in
`C10`.** Not a conflict: the contract is the implementable form. Code generation
follows `C10`.

**A5 — Whether the ungoverned harness's best-effort warehouse-only query is authored
here or in `U7` is unresolved.** `BR3.8` constrains how its result is *described*
wherever it lives. This unit supplies the contrast; `AC7.3.7`'s recorded attempt most
naturally belongs with the harness that produced it.

**A6 — `AdjustmentReasonCodeTerm.semantic_role` duplicates a distinction `U3`'s
`eligibility.py` holds as frozensets.** Deliberate, with the same justification as
`U3`'s inline eligibility logic: the two sides of `VC-1`'s zero-tolerance diff must be
independent. Flagged because a reader who has not seen that argument will read it as
redundancy.
