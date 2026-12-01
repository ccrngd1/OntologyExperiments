# Entity Model — unit `semantic-layer`

Six entities. `MetricDefinition` and `NamedValueSet` are the unit's **content** — the thing
this project's thesis is about, since a metric definition held as data is what makes the
governed answer explicable. `TypedMetricRequest`, `CompiledMetricQuery` and
`MetricResultRecord` are the **machinery** that turns a request into a cited number.
`DefinitionPopulationSource` is small and load-bearing: it is the field that resolves a
structural problem found by execution during this stage — one of the six definitions
cannot be computed from the warehouse at all.

```yaml
entities:

  - name: MetricDefinition
    description: >
      One named metric, held as data. Carries everything the reference spike carried as
      comments (grain, numerator, exclusions, time anchor, owner, version, confusable
      neighbours) so a reader and a model can both tell it from its neighbours on stated
      grounds. This is the single authoritative statement of each eligibility rule on the
      governed path; no predicate it declares is additionally implemented as a Python
      filter.
    identifier: metric_name
    attributes:
      - name: metric_name
        logical_type: enumerated
        required: true
        unique: true
        allowed_values:
          - naive_header_with_front_end_rejections
          - header_grain_with_duplicates_and_reversals
          - line_grain_with_patient_responsibility_duplicates_and_reversals
          - line_grain_excluding_reversals_and_duplicates
          - first_pass_line_denial_rate
          - authorization_defect_slice
          - dollars_at_risk
        constraints: >
          SEVEN members, not six. The six denial-rate names are byte-identical to
          `synthetic-data`'s `DEFINITION_NAMES` tuple, because they are the domain's names
          and the ground-truth manifest keys its recorded figures by them; the seventh is
          the dollars-at-risk metric. A six-member enumeration would make the governed
          path structurally unable to produce the dollar figure the contrast table needs.
      - name: version
        logical_type: string
        required: true
        constraints: >
          The governed definition is `first_pass_line_denial_rate` at version `4.2`, which
          is what `synthetic-data`'s `GOVERNED_DEFINITION_VERSION` records and what the
          manifest's `governed_denial_rate` is the ground truth for.
      - name: grain
        logical_type: enumerated
        required: true
        allowed_values: [claim_header, service_line]
        constraints: >
          The compiler ACTS on this field: it selects the aggregation, so two definitions
          differing only here compile to queries that differ in their aggregation rather
          than in a hand-written variant. Definitions 1 and 2 are claim_header; 3 through 6
          are service_line.
      - name: numerator_rule
        logical_type: predicate declaration
        required: true
        description: >
          The inclusion condition, declared as a composition of named value sets and
          enumerated column references. Never free text, never an SQL fragment.
      - name: exclusions
        logical_type: list of predicate declarations
        required: true
        description: >
          The conditions removing a row from the eligible population. Each is declared in
          the same vocabulary as numerator_rule. An empty list is legitimate and means the
          definition excludes nothing (definitions 1 and 3).
      - name: time_anchor
        logical_type: enumerated
        required: true
        allowed_values: [service_date, received_date]
        constraints: >
          Names which date column bounds the definition's window. Both are present in the
          warehouse and they differ in grain: service date is line grain, received date is
          claim grain, so the choice is not cosmetic.
      - name: owner
        logical_type: string
        required: true
      - name: confusable_neighbours
        logical_type: list of metric_name
        required: true
        constraints: >
          Must name only other members of metric_name, and must never name the definition
          itself. This is the field that lets the governed model choose between two
          plausible definitions on stated grounds, which is the whole point of a semantic
          layer.
      - name: shared_denominator_with
        logical_type: list of metric_name
        required: true
        description: >
          Explicit, not implied by the order of the code. Only one group is non-empty:
          first_pass_line_denial_rate and authorization_defect_slice share their eligible
          population.
      - name: population_source
        logical_type: enumerated
        required: true
        allowed_values: [warehouse, semantic_graph]
        constraints: >
          RESOLVES A STRUCTURAL PROBLEM FOUND BY EXECUTION IN THIS STAGE, not a
          convenience. See functional-spec.md and rule BR1.5. Definition 1 is
          semantic_graph; the other six are warehouse.
      - name: result_kind
        logical_type: enumerated
        required: true
        allowed_values: [ratio, money]
        constraints: >
          Six definitions are ratio; dollars_at_risk is money. This is the discriminator a
          consumer branches on, and it decides which group of quantity fields the result
          record populates.
      - name: policy_citation_reference
        logical_type: reference
        required: true
        description: Names the policy the definition is governed by, resolved through the graph.
      - name: graph_path_reference
        logical_type: reference
        required: true
        description: Names the traversal whose resolved path the result record must carry.
      - name: value_set_names
        logical_type: list of value_set_name
        required: true
    entity_constraints:
      - Exactly seven instances exist, one per metric_name member.
      - >
        Every code appearing in any numerator_rule or exclusion resolves through a
        NamedValueSet. No definition carries a bare code literal, because a literal in a
        computation is the thing this unit exists to remove.
      - >
        confusable_neighbours is symmetric in intent but NOT asserted symmetric: a narrow
        slice may name its parent without the parent naming every slice.
      - >
        A definition whose grain is claim_header may not declare an exclusion over a
        service-line-grain column, because the exclusion would silently change the
        aggregation's meaning rather than the population.
    relationships:
      - MetricDefinition references many NamedValueSet (many-to-many, via value_set_names)
      - MetricDefinition is named by many TypedMetricRequest (one-to-many)

  - name: NamedValueSet
    description: >
      A named set of codes from one code system, carrying its intent. The spike held these
      as module constants; here they are fields of the definitions, so no eligibility
      decision cites a literal.
    identifier: value_set_name
    attributes:
      - name: value_set_name
        logical_type: string
        required: true
        unique: true
      - name: code_system
        logical_type: enumerated
        required: true
        allowed_values:
          - adjustment_reason_code
          - claim_status_code
          - adjustment_group_code
          - adjustment_type_code
        constraints: >
          Four real X12 or warehouse-local systems. adjustment_type_code is
          warehouse-local with no X12 antecedent and is the most misleading of the four —
          see rules BR2.4 and BR2.5.
      - name: member_codes
        logical_type: list of string
        required: true
        min: 1
        constraints: An empty value set is a definition error, not an empty population.
      - name: intent
        logical_type: string
        required: true
        description: >
          Why this set exists in domain terms. Carried as data rather than as a comment,
          because the comment is what the ungoverned agent does not get.
    entity_constraints:
      - >
        Every member_code must be a legal value of its code_system. This is checkable
        against the enumerations `synthetic-data` already declares.
      - >
        denial_adjustment_reason_codes must contain exactly the eight codes
        `synthetic-data`'s DENIAL_CARCS holds. Set equality is asserted across the two
        units rather than assumed, for the same reason the violation-shape vocabularies are.

  - name: TypedMetricRequest
    description: >
      What a caller — including the governed model — is permitted to ask for. Every field
      is an enumerated type or a date; no field admits free text, a query fragment or an
      arbitrary predicate.
    identifier: request_identifier
    attributes:
      - name: request_identifier
        logical_type: string
        required: true
        unique: true
      - name: metric_name
        logical_type: enumerated
        required: true
        references: MetricDefinition
      - name: metric_version
        logical_type: string
        required: true
      - name: time_anchor
        logical_type: enumerated
        required: true
        allowed_values: [service_date, received_date]
      - name: time_window_start
        logical_type: date
        required: false
      - name: time_window_end
        logical_type: date
        required: false
      - name: enumerated_filters
        logical_type: list of enumerated filter declarations
        required: true
        description: >
          Each names a column from a fixed set and a value from that column's value set.
          An empty list is the normal case and means no additional narrowing.
    entity_constraints:
      - >
        NO attribute is a free-text string, an SQL fragment, or a predicate expression.
        This is the entity-level statement of the constraint that makes the governed path
        governed, and it is mechanically checkable by resolving the type annotations.
      - >
        request_identifier is derived deterministically from the request's own content, not
        from a clock or a counter, so the same request yields the same identifier in a
        fresh process.
      - A request naming a version the registry does not hold is refused, never silently served.
      - >
        time_window_end, when both bounds are present, must not precede time_window_start;
        an inverted window is a caller error and is refused rather than returning an empty
        population, which would be indistinguishable from an honest empty result.
    relationships:
      - TypedMetricRequest names one MetricDefinition at one version (many-to-one)
      - TypedMetricRequest compiles to one CompiledMetricQuery (one-to-one)

  - name: CompiledMetricQuery
    description: >
      The deterministic compilation of one typed request: query text plus the parameter
      sequence bound into it. One of exactly two places in the codebase that constructs
      query text, and the only one on the governed path.
    identifier: compiled_query_identifier
    attributes:
      - name: compiled_query_identifier
        logical_type: string
        required: true
        unique: true
      - name: request_identifier
        logical_type: string
        required: true
        references: TypedMetricRequest
      - name: numerator_query_text
        logical_type: string
        required: true
      - name: parameter_sequence
        logical_type: ordered list of scalar values
        required: true
        description: >
          Every value the query needs, in the order its placeholders appear. Values are
          BOUND, never interpolated.
      - name: aggregation_grain
        logical_type: enumerated
        required: true
        allowed_values: [claim_header, service_line]
        description: Copied from the definition's grain, and the reason the text differs between grains.
      - name: population_source
        logical_type: enumerated
        required: true
        allowed_values: [warehouse, semantic_graph]
      - name: lineage_identifier
        logical_type: string
        required: true
    entity_constraints:
      - >
        Compiling the same request twice yields identical text and an identical parameter
        sequence. This is asserted, not described.
      - >
        No element of parameter_sequence appears anywhere in the query text. If it does,
        the value was interpolated rather than bound, and the whole guarantee is void.
      - >
        The query text contains no value drawn from a model, a caller string, or any source
        other than the resolved definition and the enumerated request fields.
      - >
        A query whose population_source is semantic_graph carries graph query text, not
        SQL, and is never counted by the SQL-construction scan.
    relationships:
      - CompiledMetricQuery is the compilation of one TypedMetricRequest (one-to-one)
      - CompiledMetricQuery produces one MetricResultRecord when executed (one-to-one)

  - name: MetricResultRecord
    description: >
      What a governed caller gets instead of a number. Carries the four provenance parts
      structurally, so a caller cannot read a figure out of it without also having the
      means to cite that figure — and cannot read one at all without deciding what to do
      about an undefined population.
    identifier: metric_result_identifier
    attributes:
      - name: metric_result_identifier
        logical_type: string
        required: true
        unique: true
      - name: metric_name
        logical_type: enumerated
        required: true
      - name: metric_version
        logical_type: string
        required: true
        description: Provenance part 1.
      - name: graph_path_identifier
        logical_type: string
        required: true
        description: Provenance part 2.
      - name: policy_citation_identifier
        logical_type: string
        required: true
        description: Provenance part 3.
      - name: lineage_identifier
        logical_type: string
        required: true
        description: Provenance part 4.
      - name: compiled_query_identifier
        logical_type: string
        required: true
      - name: shared_denominator_definitions
        logical_type: list of metric_name
        required: true
      - name: result_kind
        logical_type: enumerated
        required: true
        allowed_values: [ratio, money]
        description: >
          The discriminator. A consumer selects behaviour from this field without
          inspecting the type, and the discriminator survives serialization where a type
          check does not.
      - name: numerator
        logical_type: integer
        required: false
        description: Present iff result_kind is ratio.
      - name: denominator
        logical_type: integer
        required: false
        description: Present iff result_kind is ratio.
      - name: unrounded_value
        logical_type: exact quotient
        required: false
        description: >
          Present iff result_kind is ratio AND the population is non-empty. Null here IS
          the explicit undefined. Never rounded; presentation rounds.
      - name: amount_minor_units
        logical_type: integer
        required: false
        description: Present iff result_kind is money.
      - name: undefined_reason
        logical_type: string
        required: false
        description: >
          Set whenever the selected group's value is absent. Orthogonal to which group is
          selected: an empty population is undefined, not malformed.
    entity_constraints:
      - >
        The group matching result_kind is the selected group; every field of the other
        group is null. A record whose non-selected group carries a value is malformed.
      - >
        UNDEFINEDNESS IS ORTHOGONAL TO SELECTION. The selected group's value may still be
        null — that is the explicit undefined, not malformedness — and undefined_reason is
        set whenever it is. A ratio over an empty population carries numerator and
        denominator with a null unrounded_value and a reason; a money result over an empty
        population carries a null amount and a reason. Treating either as malformed would
        make the honest case indistinguishable from a bug, which is exactly the condition
        a governed metric layer exists to surface.
      - >
        All four provenance fields are required on every record, including an undefined
        one. An undefined result is still a governed claim and still has to be citable.
      - >
        A ratio record's unrounded_value, when present, must equal numerator divided by
        denominator. The integers are primary; the value is the secondary check, and if
        they disagree the run fails loudly.
      - >
        denominator equal to zero and unrounded_value non-null cannot coexist. This is the
        never-a-zero rule stated as a shape rather than as a convention.
    relationships:
      - MetricResultRecord is the outcome of executing one CompiledMetricQuery (one-to-one)
      - MetricResultRecord cites one GraphPath, owned by the `ontology` unit (many-to-one)
      - MetricResultRecord cites one PolicyCitation, owned by the `ontology` unit (many-to-one)

  - name: DefinitionPopulationSource
    description: >
      The resolution of a structural problem, held as data. One of the six denial-rate
      definitions cannot be computed from the warehouse, and this entity records where each
      definition's population comes from and why, so the answer is inspectable rather than
      buried in the compiler.
    identifier: metric_name
    attributes:
      - name: metric_name
        logical_type: enumerated
        required: true
        unique: true
      - name: source
        logical_type: enumerated
        required: true
        allowed_values: [warehouse, semantic_graph]
      - name: reason
        logical_type: string
        required: true
        description: >
          Why this source and not the other, in domain terms. For the one graph-sourced
          definition the reason is that front-end rejections are absent from the warehouse
          by design.
    entity_constraints:
      - Exactly one row per metric_name, so no definition has an unstated source.
      - >
        Exactly one definition may declare semantic_graph, and it is
        naive_header_with_front_end_rejections. A second graph-sourced definition means
        either the warehouse contract changed or a mistake was made, and both deserve a
        failure rather than a silent accommodation.
    relationships:
      - DefinitionPopulationSource describes one MetricDefinition (one-to-one)
```

## The entity set in plain terms

A caller builds a **`TypedMetricRequest`**: a metric named from a seven-member enumeration,
a version, a time anchor, an optional window, and zero or more filters whose columns and
values both come from fixed sets. Nothing in it is free text, which is what makes the
governed tool surface governed rather than merely well-behaved.

The registry resolves that name and version to a **`MetricDefinition`** — the unit's real
content. A definition states its grain, what its numerator includes, what its exclusions
remove, which date bounds it, who owns it, which definitions it is confusable with, and
which definitions share its denominator. Every code it mentions resolves through a
**`NamedValueSet`** carrying that set's intent, so no eligibility decision anywhere cites a
bare literal.

The compiler turns the definition and the request into a **`CompiledMetricQuery`**: text
plus a parameter sequence. It acts on the grain field, so a header-grain and a line-grain
definition produce genuinely different aggregations rather than two hand-written variants.

Executing that query yields a **`MetricResultRecord`**, which is a record rather than a
number. It carries the four provenance parts on every instance, and it distinguishes three
states that a float cannot: a defined ratio, an undefined ratio over an empty population,
and a money amount. A caller cannot extract a figure without deciding what to render for
the undefined case.

**`DefinitionPopulationSource`** exists because of something this stage found by running the
code rather than reading it: the warehouse deliberately holds no row for a front-end
rejection, so definition 1's denominator — every submitted claim — is not in the table at
all. Measured at seed 7 over 500 claims, the warehouse holds 485 distinct claim identifiers
against a true population of 500. The warehouse is fixed at one table by an acceptance
criterion, so the resolution is not a second table; it is that definition 1 draws its
population from the semantic graph, which materialises all 500 claims including the 15
rejections. Verified: the graph yields 125/500, matching the independent oracle exactly.
Holding that decision as a field rather than as a branch in the compiler is the same move
the rest of this unit makes — the thing that varies between definitions belongs in the
definition.

## Sources

- `<record>/inception/units-generation/unit-of-work.md` — the `U5` definition: the three
  components, the eight-field record, the deliberate-difference note on the parameter set.
- `<record>/inception/units-generation/unit-of-work-story-map.md` — `U5` is primary for
  `US1.1`, `US1.2`, `US7.1` and spans `US2.3`, `US3.2`, `US7.3`, `US8.2`, `US9.2`.
- `<record>/inception/user-stories/stories.md` — the 49 acceptance criteria this unit
  carries, including `AC7.1.1`'s seven definition fields and `AC7.1.10`'s eight record fields.
- `<record>/inception/domain-design/components.md` — `MetricDefinitionRegistry`,
  `MetricQueryCompiler`, `MetricQueryExecutor` and their declared entities.
- `<record>/inception/contract-design/contract-summary.md` — `C3` (the one warehouse table
  and its column list), `C9` (graph traversal), `C11` (`MetricResultRecord`, `ResultKind`
  and the selection/undefinedness split), `C12` (`MetricName`, `MetricDescriptor`,
  `GovernedTools`).
- `meaninggate/synthetic_data/eligibility.py` — executed: the six definition names, the
  denial CARC set, the shared-denominator group, and the header/line grain split.
- `meaninggate/synthetic_data/warehouse.py` and `column_register.py` — executed: the 17
  columns with their types and grains, and `_adjustment_type_code`'s value mapping.
- `meaninggate/synthetic_data/manifest.py` — executed: `DefinitionGroundTruth`'s six fields,
  which are what `AC7.1.3`–`AC7.1.8` diff against.

## Assumptions & Open Questions

- **`AC7.1.10`'s eight fields describe a ratio result, and the money shape is owed a
  wording amendment.** `C11` recorded this and so does this artifact rather than quietly
  adding a shape the criterion's enumerated list does not describe. Unchanged by this stage.
- **`DefinitionPopulationSource` is a new entity not present in `components.md`.** It is not
  a new component: it is data the registry holds. It exists because the alternative — a
  branch in the compiler — would hide a decision that a reader needs to see. Recorded as an
  addition rather than presented as inherited.
- **The `MetricName` enum identifiers are this stage's to choose** and are chosen as the six
  names `synthetic-data` already uses, because the manifest keys its ground truth by those
  strings and a second spelling would need a mapping table nothing else needs.
- **`dollars_at_risk` has no acceptance criterion assigning it a figure.** Its definition
  fields are specified here, and the manifest records a `dollars_at_risk` integer in minor
  units, but no criterion states its expected value the way `AC7.1.3`–`AC7.1.8` do for the
  six rates. Flagged rather than invented.
