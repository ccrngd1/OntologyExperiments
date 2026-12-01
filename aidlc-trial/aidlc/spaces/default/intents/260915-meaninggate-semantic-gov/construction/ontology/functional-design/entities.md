# Entities — unit `ontology`

Eighteen entities across three components, plus four value sets. This unit holds the
domain **as a formal model**: classes, a reason-code taxonomy, a disjointness axiom,
terminology mappings, the shapes that validate instances, and the traversals that
draw conclusions from the instance graph — including from what the graph does *not*
contain.

## The ownership split with `synthetic-data`, and why the names differ

`U3` owns each domain concept **as a generated record**; this unit owns the same
concept **as a formal class**. Domain Design `Q6` settled that split, and it is
implemented under distinct names — `ClaimRecord` versus `ClaimClass` — so the
one-owner-per-entity rule holds rather than the same name appearing in two units'
entity sets.

That is not cosmetic renaming. The two carry different information:

| | `U3` record | `U4` class |
|---|---|---|
| Identity | a generated identifier (`CLM0000123`) | an IRI the ontology mints |
| Purpose | what the generator created | what may be asserted and inferred about it |
| Carries | field values | superclass, disjointness, required properties |
| Fails how | a malformed world | a non-conformant instance |

**The direction of dependence is one-way.** `DomainOntologyModel` reads generated
records and materialises them as instances; nothing in `U3` imports anything here.
That matters for `VC-1`: `U3`'s ground-truth manifest must stay independent of every
path that could be used to compute the governed answer.

## Value sets

| Value set | Members | Why enumerated |
|---|---|---|
| `TraversalName` | `provider_to_parent_health_system`, `claim_to_coverage_span`, `line_to_policy`, `health_system_to_notification_cohort` | `AC9.2.3` bars a `str` parameter on a governed tool. A string traversal name would be a free-text path into the graph in all but name. |
| `ExpectedRelation` | `authorization_request_for_cohort_member` | The one relation whose *absence* carries a conclusion. Enumerated for the same reason. |
| `OutcomeKind` | `conformant`, `non_conformant`, `validation_error` | Lets `U8` tell a real violation from a broken gate **without inspecting the type**. |
| `ViolationShapeName` | `denied_line_without_reason_code`, `patient_responsibility_typed_as_denial`, `service_date_outside_coverage_span` | The three shapes `VC-4` names. These strings are the local names of the shape IRIs — see `BR2.2`. |

`ViolationShapeName`'s members are deliberately identical to `U3`'s `ViolationShape`
members. They are the *same three shapes* named from two sides: `U3` injects them,
`U4` detects them. A test that compares the injector's record against the gate's
report needs the two vocabularies to agree, and `BR2.6` makes that agreement
checkable rather than coincidental.

---

## `DomainOntologyModel` — thirteen entities

The formal model, and the materialisation of generated records as instances.
Materialisation lives **here rather than in the gate or the traversal** so instance
loading exists once — and so the gate can run with no traversal module present at
all, which is what `US3.3`'s standalone-executability requirement needs.

### Classes

| Entity | Identifier | Attributes |
|---|---|---|
| `ClaimClass` | `class_iri` | `label`, `superclass_iri`, `header_grain_properties` |
| `ClaimLineClass` | `class_iri` | `label`, `superclass_iri`, `line_grain_properties`, `required_adjustment_reason_property` |
| `DenialClass` | `class_iri` | `label`, `superclass_iri`, `disjoint_with_iri` |
| `RejectionClass` | `class_iri` | `label`, `superclass_iri`, `disjoint_with_iri` |
| `CoverageSpanClass` | `class_iri` | `label`, `superclass_iri`, `effective_date_property`, `termination_date_property` |
| `UtilizationManagementPolicyClass` | `class_iri` | `label`, `superclass_iri`, `governs_reason_code_property`, `notification_requirement_property` |
| `AuthorizationRequestClass` | `class_iri` | `label`, `superclass_iri`, `cohort_property`, `expected_presence_property` |
| `ProviderClass` | `class_iri` | `label`, `superclass_iri`, `parent_organisation_property` |
| `HealthSystemClass` | `class_iri` | `label`, `superclass_iri`, `child_tax_identifier_property` |

`ClaimClass` references `ClaimRecord` (owned by `SyntheticWorldGenerator`): each
generated `ClaimRecord` is materialised as one instance of `ClaimClass`.
`ClaimLineClass` stands in the same relation to `ClaimLineRecord`.

**`DenialClass` and `RejectionClass` carry `disjoint_with_iri` pointing at each
other.** That axiom is the formal statement of `BR1.11` from `U3` — a front-end
rejection is not a denial — and it is the one piece of the model that makes
definition 1's union *visibly* a conflation rather than a modelling choice.

**`AuthorizationRequestClass.expected_presence_property` is the load-bearing
attribute of the whole unit.** It is what makes an absent instance a *defect* rather
than a permissible gap: without a recorded expectation, "no authorization request
exists" is simply a fact about an empty set, and `FR6.2`'s conclusion could not be
drawn from it. The generator supplies the expectation as the absent health system's
`ContractTermRecord.notice_requirement`.

### Taxonomy and terminology

| Entity | Identifier | Attributes |
|---|---|---|
| `AdjustmentReasonCodeTerm` | `term_iri` | `code`, `code_system`, `parent_term_iri`, `family_label`, `semantic_role` |
| `ProcedureCodeTerm` | `term_iri` | `code`, `code_system`, `label` |
| `ProcedureGroupTerm` | `term_iri` | `label`, `member_term_iris` |
| `TerminologyMapping` | `mapping_iri` | `source_term_iri`, `target_term_iri`, `mapping_kind` |

`TerminologyMapping` references `ProcedureCodeTerm`: each mapping maps one
`ProcedureCodeTerm` into one `ProcedureGroupTerm`.

`AdjustmentReasonCodeTerm.semantic_role` is what distinguishes CARC 197 (an
authorization defect) from CARC 45 (a contractual reduction that is not a denial at
all) **as data rather than as a Python set membership test**. `U3`'s
`eligibility.py` holds those sets as frozensets because it is the independent
oracle; here the same distinction is a property of the term, which is what lets the
traversal reach the governing policy from the code.

---

## `SemanticValidationGate` — two entities

| Entity | Identifier | Attributes |
|---|---|---|
| `ValidationShape` | `shape_identifier` | `violation_shape_name`, `target_class_iri`, `constraint_intent`, `severity` |
| `ValidationOutcome` | `validation_outcome_identifier` | `outcome_kind`, `violated_shape_names`, `violation_count`, `error_cause`, `exit_status` |

`ValidationShape` references `ClaimLineClass`: a shape targets one formal class,
most of them `ClaimLineClass`.

**`shape_identifier` is an IRI, and `violation_shape_name` is its local name.** That
identity is not a convention — it is forced by how SHACL reports violations, and
verified by execution. See `BR2.2`.

**`ValidationOutcome` is one entity covering three cases, discriminated by
`outcome_kind`.** `violated_shape_names` and `violation_count` are meaningful only
for `non_conformant`; `error_cause` only for `validation_error`. `C10` models this as
a union of three frozen dataclasses, which is the better shape in code; recorded here
as one entity because `components.md` declares it as one.

---

## `SemanticGraphTraversal` — three entities

| Entity | Identifier | Attributes |
|---|---|---|
| `GraphPath` | `graph_path_identifier` | `traversal_name`, `start_node_iri`, `edge_sequence`, `end_node_iri` |
| `AbsenceFinding` | `absence_finding_identifier` | `expected_relation`, `cohort_identifier`, `conclusion`, `accountable_party`, `graph_path_identifier` |
| `PolicyCitation` | `policy_citation_identifier` | `medical_policy_document_identifier`, `section_identifier`, `utilization_management_policy_identifier`, `quoted_span` |

`AbsenceFinding` references `AuthorizationRequestClass`: it records that **no**
instance of that class exists for a cohort member whose contract required one.

**`AbsenceFinding` carries a `graph_path_identifier` even though it reports an
absence.** That is deliberate and `AC7.3.2` depends on it: the finding must show the
path that was *traversed to establish* the absence — cohort to member to expected
authorization request — otherwise "nothing is there" is indistinguishable from
"nothing was looked for". An absence reported without its search path is an
unfalsifiable claim.

**`PolicyCitation` is resolved here rather than by a separate policy component**
(`ADR-015`), because a citation is the end of a traversal rather than a separate
retrieval concern. `quoted_span` is text lifted from a generated
`MedicalPolicyDocumentRecord` — synthetic prose, so quoting it carries no licensing
or `DC-1` exposure.

---

## Entity ownership summary

| Component | Entities |
|---|---|
| `DomainOntologyModel` | 13 |
| `SemanticValidationGate` | 2 |
| `SemanticGraphTraversal` | 3 |
| **Total** | **18** |

Every entity above is declared by `components.md` for this unit. No entity is
invented here and none is dropped.

## Sources

- `../../../inception/domain-design/components.md` — the three components, their
  behaviour, dependencies, and all eighteen entities with their attributes
- `../../../inception/units-generation/unit-of-work.md` § `U4 — ontology` — what this
  unit owns, delivers, and is bounded by; the `Q6` entity-ownership split
- `../../../inception/contract-design/contract-summary.md` — `C9` (graph traversal:
  `GraphPath`, `AbsenceFinding`, `PolicyCitation`, `TraversalQuery`, `AbsenceQuery`,
  `PolicySubject`, `TraversalName`, `ExpectedRelation`) and `C10` (`GateOutcome` as
  `Conformant` | `NonConformant` | `ValidationError`)
- `../../../inception/requirements-analysis/requirements.md` — `FR5.1`–`FR5.6`,
  `FR6.1`–`FR6.4`
- `../../../inception/user-stories/stories.md` — `US3.3` (`AC3.3.1`–`AC3.3.6`),
  `US7.3` (`AC7.3.1`–`AC7.3.7`), `AC9.2.2`, `AC9.2.3`
- `../../synthetic-data/functional-design/entities.md` — the record types this unit
  materialises, and the `ViolationShape` members its vocabulary must match
- Executed evidence: `pyshacl` 0.40.1 and `rdflib` 7.6.0 in the project venv, spiked
  directly — see `rules.md` `BR2.2` and `BR2.5`

## Assumptions & Open Questions

**A1 — `ViolationShapeName` is declared here as a value set, though `components.md`
lists no such entity.** It is the enumeration of `ValidationShape.violation_shape_name`,
and `U3` already has the matching `ViolationShape`. Naming it explicitly is what lets
`BR2.6` assert the two vocabularies agree; leaving it implicit would make the
cross-unit agreement a matter of two string literals happening to match.

**A2 — `ValidationOutcome` is recorded as one entity with three cases, matching
`components.md`, while `C10` declares three separate frozen dataclasses.** These are
not in conflict: the contract is the implementable form and this file records the
declared entity. Code generation follows `C10`.

**A3 — The IRI base for minted identifiers is not fixed by any upstream artifact.**
This unit will need one (`https://meaninggate.example/ontology#` was used in the
spike). `example` is reserved by RFC 2606 and so cannot collide with a real
namespace, which is the right property for a synthetic demo. Recorded rather than
silently chosen; it binds nothing outside this unit.

**A4 — `AdjustmentReasonCodeTerm.semantic_role` duplicates a distinction that `U3`'s
`eligibility.py` holds as frozensets.** That duplication is deliberate and has the
same justification as `U3`'s inline eligibility logic: the two sides of `VC-1`'s
zero-tolerance diff must be independent. It is flagged because a reader who has not
seen that argument will read it as redundancy.
