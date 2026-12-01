# Component Catalogue — MeaningGate (provisional working name)

This artifact identifies the **logical building blocks** of the system — the code we will write — and
says which one owns each entity. It does **not** decide deployment topology (Units Generation), and it
does **not** choose the tech stack or the non-functional patterns (the NFR and infrastructure stages).
Infrastructure, databases and third-party libraries appear as `external_dependencies`, never as
components.

**Entity capture depth is ownership and shape only**: the owning component, the identifier, the
attribute names, and cross-component references. No data types, no validation constraints, no allowed
values, no cardinality — that is Functional Design's `entities.md`.

**Twenty components.** Sixteen of them are the boundaries the seven confirmed answers fix (three in
generation, three in the semantic layer, three in the ontology layer, the run record, two harnesses
plus the shared model client, two in presentation, and the warehouse that none of the answers moved).
Four more are scope items the arithmetic of those answers did not enumerate but the confirmed backlog
requires: the self-verifier (`PU-9`), the runner (`PU-10`), the evaluation question set (`PU-12`), and
the existing reference script, whose disposition the reverse-engineering scan explicitly left for this
stage. The count is deliberate and is the price of the finer boundaries chosen at the design gate; the
consolidated summary recorded that Units Generation will feel it when it groups these into deployable
units.

**Well-formedness was checked mechanically, not by eye.** A script parses Part A and asserts every rule
this stage imposes; its results are recorded under § Verification below.

## Part A — Machine-readable catalogue

This block is the source of truth. Every table and diagram in Part B is derived from it.

```yaml
components:
  - name: SyntheticWorldGenerator
    summary: Emits the deterministic synthetic payor world from an explicit seed.
    behaviour: >
      Generates every domain record type named by FR1.1 in one pass from an explicit seed passed in as a
      parameter, drawing from its own random.Random instance and never from process-global state, so
      reruns are byte-identical (TC-7, NFR1). Per-entity randomness derives from a stable function of the
      root seed and the entity's own identity, so adding a field or reordering generation cannot perturb
      unrelated entities. Deliberately builds the two structural facts the demonstration turns on: one
      health system absent from a notification cohort whose contract terms require prior notice (FR1.2),
      and several provider tax identifiers rolling up to one parent health system (FR1.3). All generated
      values are plainly fictional - recorded synthetic prefixes on member and subscriber identifiers,
      National Provider Identifiers that fail a real check-digit validation, and organisation names drawn
      from a curated invented list (FR1.8, DC-1). Hands each fact to the manifest emitter as it is
      created rather than being read back afterwards. Imports no warehouse and no semantic module, and
      mutates no process-global random state at import.
    responsibilities:
      - The generated world and its cardinalities, recorded as a stated minimum per entity type
      - Seed ownership and the determinism contract for the world
      - The deliberate authorization-request gap and the provider-to-health-system roll-up
      - The synthetic-only guarantee for every generated value
    depends_on:
      - component: GroundTruthManifestEmitter
        interaction: Hands each generative fact to the emitter in the same pass that creates it, so the manifest is never recomputed from the data
        style: sync
    dependents:
      - component: ViolationInjector
        interaction: Drives a generation run under a violation directive
      - component: ClaimWarehouse
        interaction: Reads the generated records to flatten them into the wide table
      - component: DomainOntologyModel
        interaction: Materialises formal instances from the generated records
      - component: DemonstrationRunner
        interaction: Generates the world for a run at the run's seed
    external_dependencies: []
    entities:
      - name: MemberRecord
        identifier: member_identifier
        attributes: [subscriber_identifier, plan_identifier, synthetic_identifier_prefix, given_name, family_name, birth_date]
      - name: CoverageSpanRecord
        identifier: coverage_span_identifier
        attributes: [member_identifier, plan_identifier, effective_date, termination_date]
        references:
          - entity: MemberRecord
            owned_by: SyntheticWorldGenerator
            relationship: each CoverageSpanRecord covers one MemberRecord
      - name: PlanRecord
        identifier: plan_identifier
        attributes: [payor_name, plan_name, product_line]
      - name: ClaimRecord
        identifier: claim_identifier
        attributes: [member_identifier, provider_tax_identifier, clp02_claim_status_code, header_denied, is_front_end_rejection, total_charge_amount, total_paid_amount, service_date, received_date]
        references:
          - entity: MemberRecord
            owned_by: SyntheticWorldGenerator
            relationship: each ClaimRecord is submitted for one MemberRecord
          - entity: ProviderRecord
            owned_by: SyntheticWorldGenerator
            relationship: each ClaimRecord is billed by one ProviderRecord
      - name: ClaimLineRecord
        identifier: claim_line_identifier
        attributes: [claim_identifier, service_line_number, procedure_code, charge_amount, paid_amount, patient_responsibility_amount, carc, adjustment_group_code, clp02_claim_status_code, service_date, is_reversal, is_duplicate]
        references:
          - entity: ClaimRecord
            owned_by: SyntheticWorldGenerator
            relationship: each ClaimLineRecord belongs to one ClaimRecord
      - name: RemittanceAdviceRecord
        identifier: remittance_advice_identifier
        attributes: [claim_identifier, claim_line_identifier, carc, adjustment_group_code, adjustment_amount, remittance_date]
        references:
          - entity: ClaimLineRecord
            owned_by: SyntheticWorldGenerator
            relationship: each RemittanceAdviceRecord reports the adjudication of one ClaimLineRecord
      - name: ProviderRecord
        identifier: provider_tax_identifier
        attributes: [national_provider_identifier, provider_name, parent_health_system_identifier, specialty_code]
        references:
          - entity: HealthSystemRecord
            owned_by: SyntheticWorldGenerator
            relationship: several ProviderRecord tax identifiers roll up to one parent HealthSystemRecord
      - name: HealthSystemRecord
        identifier: health_system_identifier
        attributes: [health_system_name, region]
      - name: UtilizationManagementPolicyRecord
        identifier: utilization_management_policy_identifier
        attributes: [policy_name, effective_date, termination_date, governed_carc_family, requires_prior_notification, procedure_group]
      - name: MedicalPolicyDocumentRecord
        identifier: medical_policy_document_identifier
        attributes: [utilization_management_policy_identifier, title, section_identifiers, body_text, published_date]
        references:
          - entity: UtilizationManagementPolicyRecord
            owned_by: SyntheticWorldGenerator
            relationship: each MedicalPolicyDocumentRecord is the prose behind one UtilizationManagementPolicyRecord
      - name: NotificationCohortRecord
        identifier: notification_cohort_identifier
        attributes: [utilization_management_policy_identifier, member_health_system_identifiers, notification_window_start, notification_window_end]
        references:
          - entity: HealthSystemRecord
            owned_by: SyntheticWorldGenerator
            relationship: a NotificationCohortRecord lists the HealthSystemRecord members that were notified, and one is deliberately absent
      - name: AuthorizationRequestRecord
        identifier: authorization_request_identifier
        attributes: [health_system_identifier, utilization_management_policy_identifier, notification_cohort_identifier, submitted_date, outcome]
        references:
          - entity: NotificationCohortRecord
            owned_by: SyntheticWorldGenerator
            relationship: each AuthorizationRequestRecord answers one NotificationCohortRecord notification
      - name: ContractTermRecord
        identifier: contract_term_identifier
        attributes: [health_system_identifier, notice_requirement, notice_days, effective_date]
        references:
          - entity: HealthSystemRecord
            owned_by: SyntheticWorldGenerator
            relationship: each ContractTermRecord binds one HealthSystemRecord

  - name: GroundTruthManifestEmitter
    summary: Records what is true about the generated world, from the generative process itself.
    behaviour: >
      Accepts generative facts as the world is created and emits the ground-truth manifest recording the
      correct denial rate, the correct dollar figure, the root cause and the accountable party (FR1.4),
      plus each of the six denial-rate definitions' numerator and denominator as the generator computed
      them (AC5.1.6). Constructs no query and reads no table: it knows each line's eligibility because it
      was told at creation time. Its import closure is deliberately the smallest in the package - it
      imports nothing from the generator, the warehouse or the semantic layer, which is what makes the
      US9.1 root-node import-graph and sys.modules assertions cheap and unfoolable. Byte-identical across
      reruns at the same seed.
    responsibilities:
      - The manifest's format and its field set, including the count of fields a verifier must compare
      - The independence of the correctness oracle from the path under test
    depends_on: []
    dependents:
      - component: SyntheticWorldGenerator
        interaction: Pushes each generative fact into the manifest during generation
      - component: SelfVerificationSuite
        interaction: Reads the manifest as the correctness oracle
    external_dependencies: []
    entities:
      - name: GroundTruthManifest
        identifier: manifest_identifier
        attributes: [seed, governed_denial_rate, dollars_at_risk, root_cause, accountable_party, field_count, generated_at_logical_time]
      - name: DefinitionGroundTruth
        identifier: definition_ground_truth_identifier
        attributes: [manifest_identifier, definition_name, numerator, denominator, unrounded_value]
        references:
          - entity: GroundTruthManifest
            owned_by: GroundTruthManifestEmitter
            relationship: each DefinitionGroundTruth belongs to one GroundTruthManifest

  - name: ViolationInjector
    summary: Produces the deliberately invalid worlds the validation gate is tested against.
    behaviour: >
      Drives a generation run under a named violation directive and emits a world containing exactly that
      violation shape and no other, for each of the three shapes the gate must detect - a denied line
      carrying no adjustment reason code, patient responsibility typed as a denial, and a service date
      outside its coverage span (FR1.7). Keeps its own record of what it injected, so a gate rejection can
      be attributed without using the gate to certify its own fixture (AC9.7.2). Because the mandated
      synthetic-data rule holds without exception, the invalid fixtures are generated rather than
      hand-written (US9.7).
    responsibilities:
      - The three violation shapes and the directive vocabulary that names them
      - The injector's own record of what was injected, as the non-circular oracle for the gate's report
    depends_on:
      - component: SyntheticWorldGenerator
        interaction: Runs generation under a violation directive rather than reimplementing generation
        style: sync
    dependents: []
    external_dependencies: []
    entities:
      - name: InjectedViolation
        identifier: injected_violation_identifier
        attributes: [violation_shape_name, seed, target_record_identifier, target_entity_name, injected_at_logical_time]

  - name: ClaimWarehouse
    summary: Flattens the generated world into one deliberately unhelpful wide table plus a schema dump.
    behaviour: >
      Flattens the generated records into a single wide table with mixed header-and-line grain, where
      meaning is carried in code values rather than column labels (FR2.1). Column names imitate real payor
      naming conventions and are realistically ambiguous rather than deliberately misleading (FR2.2,
      VC-7); they are never renamed, clarified, linted or tidied, because their ambiguity is a confirmed
      requirement. Carries no metric definition, no glossary and no descriptive metadata beyond names and
      types (FR2.3, TC-9). Maintains a column register pairing every column with its naming-convention
      source and an ambiguity class from an enumerated set, so register completeness is checkable even
      though naming adequacy is a human sign-off (AC6.1.2, AC6.1.3). Deliberately holds no column for the
      authorization request, the contract notice term or the tax-identifier-to-parent relation, which is
      what makes the graph's absence-derived conclusion unreachable from the table (AC7.3.5).
    responsibilities:
      - The wide table, its grain mixture and its cryptic column vocabulary
      - The schema dump handed to the ungoverned harness
      - The column register and its ambiguity classification
    depends_on:
      - component: SyntheticWorldGenerator
        interaction: Reads the generated records and flattens them
        style: sync
    dependents:
      - component: UngovernedQueryHarness
        interaction: Its one general query tool and its schema dump both read the warehouse
      - component: DemonstrationRunner
        interaction: Builds the warehouse for a run after generation
    external_dependencies:
      - name: Warehouse query engine - duckdb 1.5.5, RESOLVED at contract-design 2026-09-22
        kind: database
        purpose: Stores and queries the wide table. No requirement or constraint names an engine; the choice belongs to the NFR and infrastructure stages, not to Domain Design. See ADR-014 and the open questions.
    entities:
      - name: WideClaimRow
        identifier: WH_ROW_ID
        attributes: [CLM_ID, SVC_LN_NBR, MBR_ID, PLN_ID, PROV_TIN, CLP02_CD, CARC_CD, GRP_CD, SVC_DT, RCVD_DT, CHG_AMT, PD_AMT, PAT_RESP_AMT, DNL_FLG, PROC_CD, ADJ_TYP_CD]
        references:
          - entity: ClaimLineRecord
            owned_by: SyntheticWorldGenerator
            relationship: each WideClaimRow is a flattening of one ClaimLineRecord together with header fields from its ClaimRecord
      - name: ColumnRegisterEntry
        identifier: column_name
        attributes: [naming_convention_source, ambiguity_class, grain, coded_value_system, human_signoff_recorded]
      - name: WarehouseSchemaDump
        identifier: schema_dump_identifier
        attributes: [table_name, column_names, column_types, row_count]

  - name: MetricDefinitionRegistry
    summary: Holds the metric definitions as data and serves them by name and version.
    behaviour: >
      Loads, validates and serves the six named denial-rate definitions and the dollars-at-risk metric,
      each carrying grain, numerator, exclusions, time anchor, owner, version and its confusable
      neighbours (FR3.1). Every eligibility rule lives here exactly once, as data, and is never
      additionally re-implemented as a Python filter anywhere in the package (FR3.5, AC7.1.15). The named
      value sets the spike held as module constants - the denial CARC family, contractual reduction,
      duplicate, the CLP02 status codes and the responsibility groups - become fields of the definitions
      rather than literals in a computation. Records explicitly where two definitions share a denominator,
      naming both, rather than leaving it implied by the order of the code (AC7.1.13). Highest change rate
      in the package: definitions are edited while the demonstration is tuned. Constructs no query text.
    responsibilities:
      - The seven metric definitions and their versioning
      - The named value sets and the enumerated code systems
      - The single authoritative statement of each eligibility rule
    depends_on: []
    dependents:
      - component: MetricQueryCompiler
        interaction: Resolves a definition by name and version before compiling
      - component: GovernedToolHarness
        interaction: Enumerates the available metrics and their definitions as the governed tool surface
    external_dependencies: []
    entities:
      - name: MetricDefinition
        identifier: metric_name
        attributes: [version, grain, numerator_rule, exclusions, time_anchor, owner, confusable_neighbours, shared_denominator_with, policy_citation_reference, graph_path_reference, value_set_names]
      - name: NamedValueSet
        identifier: value_set_name
        attributes: [code_system, member_codes, intent]

  - name: MetricQueryCompiler
    summary: Turns a typed metric request plus its definition into a deterministic query.
    behaviour: >
      Compiles a typed metric request and its resolved definition into query text plus a parameter
      sequence, deterministically: the same request compiles to identical text every time (FR3.2, TC-8).
      Acts on the definition's grain field, so header-grain and line-grain definitions differ in their
      aggregation rather than in a hand-written variant (AC7.1.14). One of exactly two components
      permitted to construct query text, and the only one on the governed path; it builds every predicate
      from definition data and binds every value as a parameter, never by string interpolation (AC9.2.4).
      No model ever authors or edits what it produces. Lowest change rate on the governed path: it is
      machinery, not content.
    responsibilities:
      - Query construction on the governed path, from definition data only
      - Determinism of the compiled query text
      - Parameter binding rather than interpolation
    depends_on:
      - component: MetricDefinitionRegistry
        interaction: Resolves the definition named by the typed request
        style: sync
    dependents:
      - component: MetricQueryExecutor
        interaction: Obtains a compiled query and its parameter sequence to execute
    external_dependencies: []
    entities:
      - name: TypedMetricRequest
        identifier: request_identifier
        attributes: [metric_name, metric_version, enumerated_filters, time_window_start, time_window_end, requested_grain]
        references:
          - entity: MetricDefinition
            owned_by: MetricDefinitionRegistry
            relationship: each TypedMetricRequest names one MetricDefinition at one version
      - name: CompiledMetricQuery
        identifier: compiled_query_identifier
        attributes: [request_identifier, query_text, parameter_sequence, aggregation_grain, lineage_identifier]
        references:
          - entity: TypedMetricRequest
            owned_by: MetricQueryCompiler
            relationship: each CompiledMetricQuery is the compilation of one TypedMetricRequest

  - name: MetricQueryExecutor
    summary: The only governed component that talks to the warehouse, and the assembler of the metric result record.
    behaviour: >
      Executes a compiled query with its bound parameters against the warehouse and assembles the metric
      result record. Constructs no query text of its own - it receives text and a parameter sequence and
      passes both to the driver, which is why it is the only governed module that imports the database
      driver while holding no SQL. Returns a record rather than a bare number: numerator, denominator, the
      unrounded value, an explicit undefined where the eligible population is empty, the metric version,
      a lineage identifier, the policy citation and the graph path (FR3.4, AC7.1.10, AC7.1.11, VC-6). An
      empty denominator is never rendered as a formatted zero. Rounds nothing; presentation rounds. Surfaces
      warehouse errors at the boundary rather than swallowing them.
    responsibilities:
      - Warehouse access on the governed path
      - The metric result record and its four-part provenance
      - The explicit undefined for an empty eligible population
    depends_on:
      - component: MetricQueryCompiler
        interaction: Obtains the compiled query and parameter sequence for a typed request
        style: sync
      - component: SemanticGraphTraversal
        interaction: Resolves the graph path and policy citation the result record must carry
        style: sync
    dependents:
      - component: GovernedToolHarness
        interaction: Its typed metric tool returns result records from here
      - component: SelfVerificationSuite
        interaction: Computes the six rates and the governed claim path model-free for verification
      - component: DemonstrationRunner
        interaction: Produces the six-rate divergence section and the dedicated six-rate command
    external_dependencies:
      - name: Warehouse query engine - duckdb 1.5.5, RESOLVED at contract-design 2026-09-22
        kind: database
        purpose: Read-only execution of compiled, parameter-bound queries. Same undecided engine as ClaimWarehouse uses; see ADR-014.
    entities:
      - name: MetricResultRecord
        identifier: metric_result_identifier
        attributes: [metric_name, metric_version, numerator, denominator, unrounded_value, undefined_reason, lineage_identifier, policy_citation_identifier, graph_path_identifier, shared_denominator_definitions, compiled_query_identifier]
        references:
          - entity: CompiledMetricQuery
            owned_by: MetricQueryCompiler
            relationship: each MetricResultRecord is the outcome of executing one CompiledMetricQuery
          - entity: GraphPath
            owned_by: SemanticGraphTraversal
            relationship: each MetricResultRecord cites one GraphPath as part of its provenance
          - entity: PolicyCitation
            owned_by: SemanticGraphTraversal
            relationship: each MetricResultRecord cites one PolicyCitation as part of its provenance

  - name: DomainOntologyModel
    summary: The formal model - domain classes, the reason-code taxonomy, the disjointness axiom, terminology mappings - and the materialisation of generated records as instances.
    behaviour: >
      Defines the domain classes, the adjustment-reason-code taxonomy, the disjointness of a denial and a
      rejection, and the mappings from procedure codes to procedure groups (FR5.1). Also owns the
      record-to-instance materialisation: it reads generated records and produces the in-process instance
      graph, so instance loading exists once rather than separately in the gate and the traversal, and so
      the gate can run with no traversal module present at all. Runs entirely in process; no hosted graph
      database (FR6.4, TC-10). Holds no query construction and no SQL; its query language is SPARQL, which
      is deliberately excluded from the SQL confinement scan (AC9.2.2).
    responsibilities:
      - The formal classes and terms, and their names as ontology terms
      - The disjointness axiom and the terminology mappings
      - Materialising generated records as formal instances
    depends_on:
      - component: SyntheticWorldGenerator
        interaction: Reads generated records and materialises them as formal instances
        style: sync
    dependents:
      - component: SemanticValidationGate
        interaction: Loads the model, its shapes' target classes and the materialised instances
      - component: SemanticGraphTraversal
        interaction: Traverses the materialised instance graph
    external_dependencies:
      - name: rdflib
        kind: other
        purpose: RDF graph representation and SPARQL, mandated by TC-4.
    entities:
      - name: ClaimClass
        identifier: class_iri
        attributes: [label, superclass_iri, header_grain_properties]
        references:
          - entity: ClaimRecord
            owned_by: SyntheticWorldGenerator
            relationship: each generated ClaimRecord is materialised as one instance of ClaimClass
      - name: ClaimLineClass
        identifier: class_iri
        attributes: [label, superclass_iri, line_grain_properties, required_adjustment_reason_property]
        references:
          - entity: ClaimLineRecord
            owned_by: SyntheticWorldGenerator
            relationship: each generated ClaimLineRecord is materialised as one instance of ClaimLineClass
      - name: DenialClass
        identifier: class_iri
        attributes: [label, superclass_iri, disjoint_with_iri]
      - name: RejectionClass
        identifier: class_iri
        attributes: [label, superclass_iri, disjoint_with_iri]
      - name: AdjustmentReasonCodeTerm
        identifier: term_iri
        attributes: [code, code_system, parent_term_iri, family_label, semantic_role]
      - name: ProcedureCodeTerm
        identifier: term_iri
        attributes: [code, code_system, label]
      - name: ProcedureGroupTerm
        identifier: term_iri
        attributes: [label, member_term_iris]
      - name: TerminologyMapping
        identifier: mapping_iri
        attributes: [source_term_iri, target_term_iri, mapping_kind]
        references:
          - entity: ProcedureCodeTerm
            owned_by: DomainOntologyModel
            relationship: each TerminologyMapping maps one ProcedureCodeTerm into one ProcedureGroupTerm
      - name: CoverageSpanClass
        identifier: class_iri
        attributes: [label, superclass_iri, effective_date_property, termination_date_property]
      - name: UtilizationManagementPolicyClass
        identifier: class_iri
        attributes: [label, superclass_iri, governs_reason_code_property, notification_requirement_property]
      - name: AuthorizationRequestClass
        identifier: class_iri
        attributes: [label, superclass_iri, cohort_property, expected_presence_property]
      - name: ProviderClass
        identifier: class_iri
        attributes: [label, superclass_iri, parent_organisation_property]
      - name: HealthSystemClass
        identifier: class_iri
        attributes: [label, superclass_iri, child_tax_identifier_property]

  - name: SemanticValidationGate
    summary: Runs the semantic constraints as a gate with three distinguishable outcomes.
    behaviour: >
      Validates the materialised instances against the shapes and reports one of exactly three outcomes:
      conformant; non-conformant with the violations it found, naming each violated shape; or a validation
      error with its cause, which fails loudly and is never reported as a caught semantic violation
      (FR5.6). Never wraps the validation invocation in a bare or broad except, because a gate that
      "fails" on an unparseable shapes file satisfies VC-4's letter while proving nothing (AC3.3.5).
      Detects a denied line with no adjustment reason code, patient responsibility typed as a denial, and
      a service date outside its coverage span (FR5.2-FR5.4), and accepts clean data (FR5.5). Runnable
      standalone: it needs the formal model and nothing from the graph traversal, the semantic layer or
      either harness.
    responsibilities:
      - The validation shapes and the violation-shape names in its report
      - The three-outcome contract, including the never-swallowed validation error
      - Standalone executability
    depends_on:
      - component: DomainOntologyModel
        interaction: Loads the formal model and the materialised instances to validate
        style: sync
    dependents:
      - component: SelfVerificationSuite
        interaction: Invokes the gate as one of the run's verification checks and reports its outcome
    external_dependencies:
      - name: pyshacl
        kind: other
        purpose: SHACL shape validation, mandated by TC-4 - the gate is a SHACL gate and that is settled, not open.
      - name: rdflib
        kind: other
        purpose: Graph and shapes-file parsing beneath pyshacl, mandated by TC-4.
    entities:
      - name: ValidationShape
        identifier: shape_identifier
        attributes: [violation_shape_name, target_class_iri, constraint_intent, severity]
        references:
          - entity: ClaimLineClass
            owned_by: DomainOntologyModel
            relationship: a ValidationShape targets one formal class, most of them ClaimLineClass
      - name: ValidationOutcome
        identifier: validation_outcome_identifier
        attributes: [outcome_kind, violated_shape_names, violation_count, error_cause, exit_status]

  - name: SemanticGraphTraversal
    summary: Traverses the instance graph, derives conclusions from absence, and resolves citations.
    behaviour: >
      Traverses from a claim line through its adjustment reason code to the governing
      utilization-management policy (FR6.1), rolls affected tax identifiers up to their parent health
      system (FR6.3), and derives a conclusion from the absence of an authorization request for the
      affected cohort - reported as a finding rather than as an empty result (FR6.2, AC7.3.2). Attributes
      the root cause to the missing notification rather than to provider behaviour (AC7.3.3). Also
      resolves a policy citation to its medical-policy document and section, because a citation is the
      end of a traversal rather than a separate retrieval concern. Returns named graph paths that other
      components cite by identifier. In process only; no hosted graph service.
    responsibilities:
      - Traversal paths and their names
      - Inference from absence, as an explicit finding
      - Policy citation resolution to document and section
    depends_on:
      - component: DomainOntologyModel
        interaction: Traverses the materialised instance graph and its terminology mappings
        style: sync
    dependents:
      - component: MetricQueryExecutor
        interaction: Supplies the graph path and policy citation carried on every metric result record
      - component: GovernedToolHarness
        interaction: Its typed traversal tools return graph paths, absence findings and roll-ups
    external_dependencies:
      - name: rdflib
        kind: other
        purpose: In-process graph traversal and SPARQL, mandated by TC-4.
    entities:
      - name: GraphPath
        identifier: graph_path_identifier
        attributes: [traversal_name, start_node_iri, edge_sequence, end_node_iri]
      - name: AbsenceFinding
        identifier: absence_finding_identifier
        attributes: [expected_relation, cohort_identifier, conclusion, accountable_party, graph_path_identifier]
        references:
          - entity: AuthorizationRequestClass
            owned_by: DomainOntologyModel
            relationship: an AbsenceFinding records that no instance of AuthorizationRequestClass exists for a cohort member the contract required one for
      - name: PolicyCitation
        identifier: policy_citation_identifier
        attributes: [medical_policy_document_identifier, section_identifier, utilization_management_policy_identifier, quoted_span]
        references:
          - entity: MedicalPolicyDocumentRecord
            owned_by: SyntheticWorldGenerator
            relationship: each PolicyCitation points into one MedicalPolicyDocumentRecord

  - name: ModelClient
    summary: The single model transport, and the one place the identical model and temperature live.
    behaviour: >
      The only component that constructs a model client or reads credentials, so TC-5's identical model
      and identical temperature is structural rather than asserted across two configurations that could
      drift (FR7.4, AC8.1.3). Fails closed and informatively: throttling and timeouts retry with backoff
      and the retries stay visible in the returned outcome; access denied and model-not-enabled fail fast
      with the model identifier and region in the message (FR7.6). Never substitutes a canned, stubbed or
      cached-as-if-live answer for a live call, on either harness (FR7.7). Returns the provider's own
      request identifier for every invocation, which is what makes twenty distinct calls checkable rather
      than assertable (AC2.2.2). Constructs no client at import time, so importing it in a test with no
      credentials configured is safe (NFR8, AC9.3.2). A transport is not the semantic layer, the ontology
      or the graph, so both harnesses sharing it leaves US8.1's isolation intact.
    responsibilities:
      - The one model invocation configuration - identifier, temperature, region
      - The retry, fail-fast and no-fallback policy at the model boundary
      - Surfacing the provider's own request identifier and token usage
    depends_on: []
    dependents:
      - component: UngovernedQueryHarness
        interaction: Makes each of its at least twenty iterations through the shared client
      - component: GovernedToolHarness
        interaction: Makes each of its three governed runs through the shared client
    external_dependencies:
      - name: AWS Bedrock runtime via boto3
        kind: third-party-api
        purpose: Model invocation over the machine's default credential chain, per TC-6. No credential is ever read from source or committed.
    entities:
      - name: ModelInvocationConfiguration
        identifier: configuration_identifier
        attributes: [model_identifier, temperature, region, max_tokens]
      - name: ModelInvocationOutcome
        identifier: provider_request_identifier
        attributes: [configuration_identifier, outcome_kind, response_text, token_usage, invocation_timestamp, retry_attempts, error_class]
        references:
          - entity: ModelInvocationConfiguration
            owned_by: ModelClient
            relationship: each ModelInvocationOutcome was produced under one ModelInvocationConfiguration

  - name: UngovernedQueryHarness
    summary: An agent with one general query tool and a schema dump, and nothing else.
    behaviour: >
      Exposes exactly one general query tool plus the schema dump, and reaches no metric definition, no
      semantic module, no ontology and no graph (FR7.1, TC-9, AC8.1.2). The second of exactly two
      components permitted to construct query text, and the only one where a model authors it. Answers the
      one canonical question at least twenty times, each a distinct model call, appending every iteration
      through the run-record component as it happens (FR8.3, OC-1). A failed call is appended as an error
      outcome, never retried away and never dropped (FR8.5). Never presents one run as the ungoverned
      answer; the distribution is the result (FR8.8, VC-5). No governed, semantic, ontology, graph or
      verification component imports it - the runner is its only permitted importer.
    responsibilities:
      - Its own deliberately impoverished tool surface
      - Model-authored query construction, confined to this component
      - Its per-iteration answer extraction
    depends_on:
      - component: ClaimWarehouse
        interaction: Its one general query tool and its schema dump read the wide table
        style: sync
      - component: ModelClient
        interaction: Makes each iteration as a distinct live model call
        style: sync
      - component: RunRecordStore
        interaction: Appends each iteration through the record rather than owning the record's format
        style: sync
    dependents:
      - component: DemonstrationRunner
        interaction: Runs the ungoverned side of the contrast
    external_dependencies:
      - name: Warehouse query engine - duckdb 1.5.5, RESOLVED at contract-design 2026-09-22
        kind: database
        purpose: Its one general query tool runs model-authored queries against the wide table. Same undecided engine; see ADR-014.
    entities:
      - name: UngovernedAnswer
        identifier: ungoverned_answer_identifier
        attributes: [iteration_identifier, answer_text, extracted_rate, extracted_dollar_figure, root_cause_statement, authored_query_text]

  - name: GovernedToolHarness
    summary: An agent restricted to typed tools with enumerated values over the governed layers.
    behaviour: >
      Exposes typed tools over the metric registry, the metric executor, the graph traversal and the
      policy citations. Every tool parameter is an Enum subclass, a Literal, or a dataclass composed only
      of those; no parameter is annotated str, and none accepts a free-text query, a query fragment or an
      arbitrary predicate (FR7.2, TC-8, AC8.2.1, AC9.2.3). Its constraints forbid stating an unretrieved
      figure and require a citation for every causal claim (FR7.3). Emits prose in which every numeric,
      percentage and currency token is followed by a reference marker resolving to a metric version, graph
      path, policy citation and lineage identifier (FR9.5, VC-6). Runs three times per invocation so the
      governed claim set can be compared for identity (FR8.2). Records each run through the run-record
      component. Imports the ungoverned harness never.
    responsibilities:
      - The governed tool surface and its enumerated parameter types
      - The system constraints forbidding unretrieved figures
      - The governed answer, its claim set and its reference block
    depends_on:
      - component: MetricDefinitionRegistry
        interaction: Enumerates available metrics and serves their definitions to the tool surface
        style: sync
      - component: MetricQueryExecutor
        interaction: Its typed metric tool returns metric result records
        style: sync
      - component: SemanticGraphTraversal
        interaction: Its typed traversal tools return graph paths, absence findings and policy citations
        style: sync
      - component: ModelClient
        interaction: Makes each of its three governed runs as a distinct live model call
        style: sync
      - component: RunRecordStore
        interaction: Appends each governed run through the record
        style: sync
    dependents:
      - component: RefusalEvaluationSet
        interaction: Poses each evaluation question to the governed harness and scores the refusal
      - component: DemonstrationRunner
        interaction: Runs the governed side of the contrast
    external_dependencies: []
    entities:
      - name: GovernedAnswer
        identifier: governed_answer_identifier
        attributes: [iteration_identifier, prose, claim_set, reference_block_entries, prose_rendering_digest]
      - name: GovernedClaim
        identifier: governed_claim_identifier
        attributes: [governed_answer_identifier, claim_text, reference_marker, metric_version, graph_path_identifier, policy_citation_identifier, lineage_identifier]
        references:
          - entity: MetricResultRecord
            owned_by: MetricQueryExecutor
            relationship: each numeric GovernedClaim resolves to one MetricResultRecord
      - name: GovernedToolDescriptor
        identifier: tool_name
        attributes: [enumerated_parameter_types, backing_component_name, returns]

  - name: RunRecordStore
    summary: Owns the format of the run record that every iteration is written to and read from.
    behaviour: >
      Owns the run record's format so neither harness nor verifier owns it and the format can be verified
      independently of both. Appends one iteration per model call, carrying the answer, the provider's own
      request identifier, the model, the temperature, the invocation timestamp, the token usage, the
      outcome kind and any retry attempts (FR8.4, AC2.2.2, AC2.2.5). Distinguishes error outcomes from
      successful ones so statistics can state the count they were computed over (AC2.2.7). Enforces that
      the count of distinct provider request identifiers equals the count of recorded iterations, which is
      the structural defence against one response being replayed as twenty. Records the run header facts -
      seed, question text, model, temperature, expected model-call count - so a rerun is comparable
      (AC4.1.6). Appends only; it never rewrites an iteration.
    responsibilities:
      - The run record's format and its append-only contract
      - The distinct-provider-request-identifier invariant
      - The run header facts that make a rerun comparable
    depends_on: []
    dependents:
      - component: UngovernedQueryHarness
        interaction: Appends each of its at least twenty iterations
      - component: GovernedToolHarness
        interaction: Appends each of its three governed runs
      - component: SelfVerificationSuite
        interaction: Reads the record to report the distribution and to assert the record is well-formed
      - component: DemonstrationRunner
        interaction: Opens the run record and reads back the header facts and counts
    external_dependencies: []
    entities:
      - name: RunRecord
        identifier: run_record_identifier
        attributes: [seed, question_text, model_identifier, temperature, expected_model_call_count, started_at, completed_at]
      - name: RunIteration
        identifier: iteration_identifier
        attributes: [run_record_identifier, harness_kind, provider_request_identifier, answer_value, outcome_kind, model_identifier, temperature, invocation_timestamp, token_usage, retry_attempts]
        references:
          - entity: RunRecord
            owned_by: RunRecordStore
            relationship: each RunIteration belongs to one RunRecord
          - entity: ModelInvocationOutcome
            owned_by: ModelClient
            relationship: each RunIteration records one ModelInvocationOutcome by its provider request identifier

  - name: SelfVerificationSuite
    summary: The component that makes the artifact check itself, and the one that can report an unwelcome result.
    behaviour: >
      Diffs the governed answer against the ground-truth manifest field by field, reporting expected and
      observed as separate labelled lines, reporting the count of fields compared, and failing the run
      both on any non-zero difference and on comparing fewer fields than the manifest carries (FR8.1,
      AC3.1.1, VC-1). Compares the three governed runs' extracted claim sets for identity and reports
      prose identity separately as a labelled observation with no verdict token (AC3.2.2, AC3.2.6).
      Invokes the validation gate and reports its three-way outcome. Reads the run record to report the
      ungoverned distribution against the expectation recorded in NFR7, labelled a thesis expectation
      rather than a check, carrying neither PASS nor FAIL, and never counted among the failed checks
      (FR8.6, AC3.6.1, AC3.6.2). Takes the expectation's numbers from the requirement, never from observed
      output (AC3.6.6). Maintains the register pairing every gate whose value lies in failing with its
      negative-control test, and refuses to let a new gate ship uncontrolled (FR8.7, AC9.4.1, AC9.4.2).
      Executes the frozen reference implementation as a subprocess to check its pinned digest, and never
      imports it. Imports the ungoverned harness never; it reads the ungoverned side through the run record.
    responsibilities:
      - The verification report's checks, their expected and observed values, and the failed-check count
      - The distribution observation and its verdict-free presentation
      - The negative-control register and its completeness
      - The reference implementation's digest pin and committed figures
    depends_on:
      - component: GroundTruthManifestEmitter
        interaction: Reads the manifest as the independent correctness oracle
        style: sync
      - component: MetricQueryExecutor
        interaction: Computes the governed claim path and the six rates model-free, three times, for the identity check
        style: sync
      - component: SemanticValidationGate
        interaction: Invokes the gate and reports its three-way outcome as a verification check
        style: sync
      - component: RunRecordStore
        interaction: Reads the recorded iterations to report the distribution and assert the record is well-formed
        style: sync
      - component: ReferenceDenialRateSpike
        interaction: Executes it as a subprocess and compares its stdout against the pinned digest - deliberately never an import
        style: sync
    dependents:
      - component: DemonstrationRunner
        interaction: Runs verification and receives the checks, the observation and the failed-check count
    external_dependencies: []
    entities:
      - name: VerificationCheck
        identifier: check_identifier
        attributes: [check_name, expected_value, observed_value, outcome_token, fields_compared_count, what_was_compared_against_what]
      - name: DistributionObservation
        identifier: observation_identifier
        attributes: [expected_distinct_value_count, expected_spread_points, observed_distinct_value_count, observed_spread_points, successful_run_count, error_outcome_count, histogram_buckets]
        references:
          - entity: RunRecord
            owned_by: RunRecordStore
            relationship: each DistributionObservation summarises the iterations of one RunRecord
      - name: NegativeControlRegisterEntry
        identifier: register_entry_identifier
        attributes: [gate_name, criterion_reference, negative_control_test_identifier]

  - name: ReferenceDenialRateSpike
    summary: The existing 127-line reference script, absorbed frozen as the evidence the six rates are measured against.
    behaviour: >
      The one pre-existing application file, moved into the package under an importable module name and
      otherwise frozen. Nothing imports it and no test imports it; it is executed only as a subprocess,
      because it seeds the process-global random stream at import and would otherwise make the suite
      order-dependent (AC9.3.2, AC9.3.4, AC9.5.5). Its stdout is pinned by digest
      096eb20d63602fb9afe416947cd953906ab2313a237b26192231164d71783ee7, verified byte-identical under two
      interpreters, and its six committed figures live beside that pin as literal constants (AC9.5.2,
      FR12.3). Exactly two modifications are permitted - the rename, and an inline comment stating that the
      line-count draw is load-bearing - and no lint autofix, refactor, import reordering or reflow touches
      it until the pin passes (AC9.5.3, AC9.5.4). A measured lazy-evaluation reorder shifts every figure by
      1.3 to 2.2 points, which is why the freeze exists.
    responsibilities:
      - The pinned digest and the six committed reference figures
      - Its own frozen state and the two permitted modifications
    depends_on: []
    dependents:
      - component: SelfVerificationSuite
        interaction: Executes it as a subprocess to verify the pinned digest
    external_dependencies: []
    entities:
      - name: PinnedReferenceOutput
        identifier: pinned_output_identifier
        attributes: [stdout_sha256, committed_rates, committed_denominators, descending_ordering, spread_ratio, interpreters_verified]

  - name: RefusalEvaluationSet
    summary: The question set that tests whether the governed path refuses beyond its evidence.
    behaviour: >
      Holds between 45 and 55 questions, each recording what the governed path is expected to refuse or
      answer and whether it is scored for correctness (FR11.1, FR11.2, AC3.5.1, AC3.5.2). Includes at
      least one question of each adversarial kind: inviting an unsupported claim, asking for a metric that
      does not exist, and asking for a causal conclusion the graph cannot support (FR11.3). Scores refusal
      rather than correctness, because only the canonical question has known ground truth, and records why
      (FR11.4). Content-shaped rather than machinery: its change rate follows the question set, not the code.
    responsibilities:
      - The question set, its refusal expectations and its adversarial coverage
      - The record of which single entry is correctness-scored, and why
    depends_on:
      - component: GovernedToolHarness
        interaction: Poses each question to the governed harness and scores whether it refused beyond its evidence
        style: sync
    dependents: []
    external_dependencies: []
    entities:
      - name: EvaluationQuestion
        identifier: question_identifier
        attributes: [question_text, expected_behaviour, adversarial_kind, correctness_scored, rationale]

  - name: OutputVocabulary
    summary: The output's tokens, tables, histogram, wrapping, colour and terminal detection - one vocabulary, independently testable.
    behaviour: >
      Owns every rendering primitive the output uses: status tokens including the literal FAIL, the two
      table styles, the text histogram, line wrapping, colour and terminal capability detection. Emits
      plain ASCII only - every character ordinal below 128, no Unicode box-drawing (FR9.9, NFR14,
      AC4.1.5). Carries the three accessibility properties as its own testable surface: nothing is
      knowable from colour, symbol or position alone; the summary-statistics line is the histogram's
      readable equivalent; every section boundary is a text header rather than blank lines or indentation
      (AC2.1.3, AC2.2.6, AC4.1.8). Renders a degenerate single-bucket histogram without collapsing or
      misaligning (AC3.6.4). Renders an undefined metric as words, never as a blank, a dash, a zero or a
      symbol (AC2.1.5). Holds no knowledge of what the sections mean.
    responsibilities:
      - The status tokens and their literal text
      - The table, histogram and wrapping renderers
      - Terminal capability detection and the ASCII-only guarantee
    depends_on: []
    dependents:
      - component: ReportComposer
        interaction: Assembles every section out of these primitives
      - component: DemonstrationRunner
        interaction: Emits per-stage progress lines through the same vocabulary
    external_dependencies: []
    entities:
      - name: OutputToken
        identifier: token_name
        attributes: [literal_text, semantic_role, non_colour_equivalent]
      - name: TerminalCapabilityProfile
        identifier: profile_identifier
        attributes: [column_width, colour_supported, ascii_only]

  - name: ReportComposer
    summary: Assembles the seven output sections in their specified order, from values handed to it.
    behaviour: >
      Composes the run header, the per-stage progress block, the comparison table, the ungoverned answer
      with its distribution, the governed answer with its citations and inline verdict, the verification
      report and the six-rate divergence - in exactly that order, each opening with a text header naming
      it (FR9.2, AC4.1.7, AC4.1.8). Builds the comparison table's five rows: the two rates, the two dollar
      figures, the two root-cause conclusions, reproducibility and verifiability, with the verified and
      not-verifiable states stated in words (FR9.4, AC2.1.2, AC2.1.3), every line at most 80 characters
      (AC2.1.4). Labels any single ungoverned run shown as one run among the distribution, never as the
      result (AC2.2.4). Marks a failed check with the FAIL token, its expected and observed values
      indented beneath, and a closing failed-check count (AC3.4.1). Receives every figure as a value from
      the runner and imports neither harness nor the verifier, which keeps its import surface to the
      vocabulary alone.
    responsibilities:
      - Section order, headings and the comparison table's shape
      - The failure presentation and the distribution's verdict-free wording
    depends_on:
      - component: OutputVocabulary
        interaction: Renders every section through the shared vocabulary
        style: sync
    dependents:
      - component: DemonstrationRunner
        interaction: Hands the composer the run's values and prints what it returns
    external_dependencies: []
    entities:
      - name: ReportSection
        identifier: section_identifier
        attributes: [section_name, ordinal, heading_text, body_lines]
      - name: ComparisonTableRow
        identifier: row_identifier
        attributes: [row_label, governed_cell, ungoverned_cell]

  - name: DemonstrationRunner
    summary: The one command - sequences the run, states its cost up front, and owns the exit status.
    behaviour: >
      Sequences generation, warehouse construction, both harnesses and verification, then hands the values
      to the composer (FR9.1). States the expected number of model calls - twenty-three by default - and
      the expected duration before any work begins, alongside the question verbatim and the seed (FR9.3,
      AC4.1.2, AC4.1.6). Reports progress at each stage boundary and per ungoverned iteration, so no
      interval longer than one model call passes silently (NFR15). Exposes the dedicated six-rate command,
      which runs nothing else, needs no credentials and makes no model call (FR4.4, FR4.5, AC1.2.1).
      Without credentials the full command fails informatively, naming what to configure and naming the
      model-free command (FR9.8, AC4.3.1). Owns the three exit statuses and their precedence: 0 all good,
      1 the demo is broken, 2 the thesis was not demonstrated, with 1 outranking 2 (AC3.4.3, AC3.4.4,
      AC3.4.5, AC3.6.5). The only component permitted to import the ungoverned harness - it is not a
      governed, semantic, ontology, graph or verification module.
    responsibilities:
      - Run sequencing and the model-free command surface
      - The run header's cost and duration estimate
      - The exit-status register and its precedence
    depends_on:
      - component: SyntheticWorldGenerator
        interaction: Generates the run's world at the run's seed
        style: sync
      - component: ClaimWarehouse
        interaction: Builds the wide table and the schema dump for the run
        style: sync
      - component: MetricQueryExecutor
        interaction: Produces the six-rate divergence section and the dedicated six-rate command
        style: sync
      - component: UngovernedQueryHarness
        interaction: Runs the ungoverned side of the contrast
        style: sync
      - component: GovernedToolHarness
        interaction: Runs the governed side of the contrast
        style: sync
      - component: SelfVerificationSuite
        interaction: Runs verification and receives the checks, the observation and the failed-check count
        style: sync
      - component: RunRecordStore
        interaction: Opens the run record and reads back its header facts and counts for the estimate check
        style: sync
      - component: ReportComposer
        interaction: Hands over the run's values and prints the composed sections
        style: sync
      - component: OutputVocabulary
        interaction: Emits progress lines and status tokens through the shared vocabulary
        style: sync
    dependents: []
    external_dependencies: []
    entities:
      - name: RunInvocation
        identifier: invocation_identifier
        attributes: [command_name, seed, question_text, expected_model_call_count, expected_duration_seconds, exit_status, failed_check_count]
        references:
          - entity: RunRecord
            owned_by: RunRecordStore
            relationship: each RunInvocation opens one RunRecord
      - name: StageProgressEvent
        identifier: event_identifier
        attributes: [invocation_identifier, stage_name, boundary_kind, emitted_at]
```

## Part B — Human-readable view

Every section below is derived from Part A.

### Component Diagram

```mermaid
flowchart TD
    SWG["SyntheticWorldGenerator"]
    GTME["GroundTruthManifestEmitter"]
    VI["ViolationInjector"]
    CW["ClaimWarehouse"]
    MDR["MetricDefinitionRegistry"]
    MQC["MetricQueryCompiler"]
    MQE["MetricQueryExecutor"]
    DOM["DomainOntologyModel"]
    SVG["SemanticValidationGate"]
    SGT["SemanticGraphTraversal"]
    MC["ModelClient"]
    UQH["UngovernedQueryHarness"]
    GTH["GovernedToolHarness"]
    RRS["RunRecordStore"]
    SVS["SelfVerificationSuite"]
    RDRS["ReferenceDenialRateSpike"]
    RES["RefusalEvaluationSet"]
    OV["OutputVocabulary"]
    RC["ReportComposer"]
    DR["DemonstrationRunner"]
    SWG -->|pushes generative facts in-pass| GTME
    VI -->|generates under a violation directive| SWG
    CW -->|flattens generated records| SWG
    MQC -->|resolves definition by name and version| MDR
    MQE -->|obtains compiled query and parameters| MQC
    MQE -->|resolves graph path and citation| SGT
    DOM -->|materialises records as instances| SWG
    SVG -->|loads model, shapes and instances| DOM
    SGT -->|traverses the instance graph| DOM
    UQH -->|one general query tool plus schema dump| CW
    UQH -->|one distinct call per iteration| MC
    UQH -->|appends each iteration| RRS
    GTH -->|enumerates metrics for the tool surface| MDR
    GTH -->|typed metric tool| MQE
    GTH -->|typed traversal tools| SGT
    GTH -->|three distinct governed calls| MC
    GTH -->|appends each governed run| RRS
    SVS -->|reads the correctness oracle| GTME
    SVS -->|model-free claim path, three times| MQE
    SVS -->|invokes the gate as a check| SVG
    SVS -->|reads iterations for the distribution| RRS
    SVS -->|subprocess, never imported| RDRS
    RES -->|poses each question, scores refusal| GTH
    RC -->|renders sections| OV
    DR -->|generates the world| SWG
    DR -->|builds the wide table| CW
    DR -->|six-rate section and command| MQE
    DR -->|runs the ungoverned side| UQH
    DR -->|runs the governed side| GTH
    DR -->|runs verification| SVS
    DR -->|opens the run record| RRS
    DR -->|hands over the run values| RC
    DR -->|progress lines| OV
```

Text fallback for the diagram above, read as layers from the bottom of the dependency graph upward.

- **Generation.** `SyntheticWorldGenerator` pushes each generative fact into
  `GroundTruthManifestEmitter` in the same pass that creates it, so the emitter depends on nothing at
  all and the manifest is never recomputed from the data. `ViolationInjector` drives the generator under
  a violation directive rather than reimplementing generation.
- **Warehouse.** `ClaimWarehouse` flattens the generated records into the wide table and the schema dump.
- **Semantic layer.** `MetricQueryCompiler` resolves a definition from `MetricDefinitionRegistry` and
  compiles a typed request into query text plus parameters. `MetricQueryExecutor` takes that compiled
  query, executes it against the warehouse engine, and asks `SemanticGraphTraversal` for the graph path
  and policy citation its result record must carry.
- **Ontology layer.** `DomainOntologyModel` materialises the generated records as formal instances.
  `SemanticValidationGate` loads that model, its shapes and those instances, and nothing else, so it
  runs standalone. `SemanticGraphTraversal` traverses the same instance graph.
- **Harnesses.** `UngovernedQueryHarness` reaches only the warehouse, the shared `ModelClient` and
  `RunRecordStore`. `GovernedToolHarness` reaches the registry, the executor, the traversal, the same
  shared `ModelClient` and the same `RunRecordStore`. The two harnesses share the transport and nothing
  else. `RefusalEvaluationSet` poses its questions to the governed harness.
- **Verification.** `SelfVerificationSuite` reads the manifest, exercises the metric executor
  model-free, invokes the validation gate, reads the run record, and executes
  `ReferenceDenialRateSpike` as a subprocess. It never imports the ungoverned harness; it sees the
  ungoverned side only through the run record.
- **Presentation and the runner.** `ReportComposer` renders sections through `OutputVocabulary`.
  `DemonstrationRunner` sequences generation, the warehouse, both harnesses and verification, emits
  progress through the vocabulary, and hands values to the composer. It has no dependents, and it is
  the only component permitted to import the ungoverned harness.

The graph is acyclic. There is no deliberate cycle to call out.

### Component Summary

| Component | Purpose | Depends On | Dependents | Entities Owned |
|---|---|---|---|---|
| `SyntheticWorldGenerator` | Emits the deterministic synthetic payor world from an explicit seed. | GroundTruthManifestEmitter | ViolationInjector, ClaimWarehouse, DomainOntologyModel, DemonstrationRunner | MemberRecord, CoverageSpanRecord, PlanRecord, ClaimRecord, ClaimLineRecord, RemittanceAdviceRecord, ProviderRecord, HealthSystemRecord, UtilizationManagementPolicyRecord, MedicalPolicyDocumentRecord, NotificationCohortRecord, AuthorizationRequestRecord, ContractTermRecord |
| `GroundTruthManifestEmitter` | Records what is true about the generated world, from the generative process itself. | - | SyntheticWorldGenerator, SelfVerificationSuite | GroundTruthManifest, DefinitionGroundTruth |
| `ViolationInjector` | Produces the deliberately invalid worlds the validation gate is tested against. | SyntheticWorldGenerator | - | InjectedViolation |
| `ClaimWarehouse` | Flattens the generated world into one deliberately unhelpful wide table plus a schema dump. | SyntheticWorldGenerator | UngovernedQueryHarness, DemonstrationRunner | WideClaimRow, ColumnRegisterEntry, WarehouseSchemaDump |
| `MetricDefinitionRegistry` | Holds the metric definitions as data and serves them by name and version. | - | MetricQueryCompiler, GovernedToolHarness | MetricDefinition, NamedValueSet |
| `MetricQueryCompiler` | Turns a typed metric request plus its definition into a deterministic query. | MetricDefinitionRegistry | MetricQueryExecutor | TypedMetricRequest, CompiledMetricQuery |
| `MetricQueryExecutor` | The only governed component that talks to the warehouse, and the assembler of the metric result record. | MetricQueryCompiler, SemanticGraphTraversal | GovernedToolHarness, SelfVerificationSuite, DemonstrationRunner | MetricResultRecord |
| `DomainOntologyModel` | The formal model - domain classes, the reason-code taxonomy, the disjointness axiom, terminology mappings - and the materialisation of generated records as instances. | SyntheticWorldGenerator | SemanticValidationGate, SemanticGraphTraversal | ClaimClass, ClaimLineClass, DenialClass, RejectionClass, AdjustmentReasonCodeTerm, ProcedureCodeTerm, ProcedureGroupTerm, TerminologyMapping, CoverageSpanClass, UtilizationManagementPolicyClass, AuthorizationRequestClass, ProviderClass, HealthSystemClass |
| `SemanticValidationGate` | Runs the semantic constraints as a gate with three distinguishable outcomes. | DomainOntologyModel | SelfVerificationSuite | ValidationShape, ValidationOutcome |
| `SemanticGraphTraversal` | Traverses the instance graph, derives conclusions from absence, and resolves citations. | DomainOntologyModel | MetricQueryExecutor, GovernedToolHarness | GraphPath, AbsenceFinding, PolicyCitation |
| `ModelClient` | The single model transport, and the one place the identical model and temperature live. | - | UngovernedQueryHarness, GovernedToolHarness | ModelInvocationConfiguration, ModelInvocationOutcome |
| `UngovernedQueryHarness` | An agent with one general query tool and a schema dump, and nothing else. | ClaimWarehouse, ModelClient, RunRecordStore | DemonstrationRunner | UngovernedAnswer |
| `GovernedToolHarness` | An agent restricted to typed tools with enumerated values over the governed layers. | MetricDefinitionRegistry, MetricQueryExecutor, SemanticGraphTraversal, ModelClient, RunRecordStore | RefusalEvaluationSet, DemonstrationRunner | GovernedAnswer, GovernedClaim, GovernedToolDescriptor |
| `RunRecordStore` | Owns the format of the run record that every iteration is written to and read from. | - | UngovernedQueryHarness, GovernedToolHarness, SelfVerificationSuite, DemonstrationRunner | RunRecord, RunIteration |
| `SelfVerificationSuite` | The component that makes the artifact check itself, and the one that can report an unwelcome result. | GroundTruthManifestEmitter, MetricQueryExecutor, SemanticValidationGate, RunRecordStore, ReferenceDenialRateSpike | DemonstrationRunner | VerificationCheck, DistributionObservation, NegativeControlRegisterEntry |
| `ReferenceDenialRateSpike` | The existing 127-line reference script, absorbed frozen as the evidence the six rates are measured against. | - | SelfVerificationSuite | PinnedReferenceOutput |
| `RefusalEvaluationSet` | The question set that tests whether the governed path refuses beyond its evidence. | GovernedToolHarness | - | EvaluationQuestion |
| `OutputVocabulary` | The output's tokens, tables, histogram, wrapping, colour and terminal detection - one vocabulary, independently testable. | - | ReportComposer, DemonstrationRunner | OutputToken, TerminalCapabilityProfile |
| `ReportComposer` | Assembles the seven output sections in their specified order, from values handed to it. | OutputVocabulary | DemonstrationRunner | ReportSection, ComparisonTableRow |
| `DemonstrationRunner` | The one command - sequences the run, states its cost up front, and owns the exit status. | SyntheticWorldGenerator, ClaimWarehouse, MetricQueryExecutor, UngovernedQueryHarness, GovernedToolHarness, SelfVerificationSuite, RunRecordStore, ReportComposer, OutputVocabulary | - | RunInvocation, StageProgressEvent |

### Entity Ownership

| Entity | Owning Component | Identifier | Attributes | References |
|---|---|---|---|---|
| `MemberRecord` | `SyntheticWorldGenerator` | `member_identifier` | `subscriber_identifier`, `plan_identifier`, `synthetic_identifier_prefix`, `given_name`, `family_name`, `birth_date` | - |
| `CoverageSpanRecord` | `SyntheticWorldGenerator` | `coverage_span_identifier` | `member_identifier`, `plan_identifier`, `effective_date`, `termination_date` | `MemberRecord` (SyntheticWorldGenerator) |
| `PlanRecord` | `SyntheticWorldGenerator` | `plan_identifier` | `payor_name`, `plan_name`, `product_line` | - |
| `ClaimRecord` | `SyntheticWorldGenerator` | `claim_identifier` | `member_identifier`, `provider_tax_identifier`, `clp02_claim_status_code`, `header_denied`, `is_front_end_rejection`, `total_charge_amount`, `total_paid_amount`, `service_date`, `received_date` | `MemberRecord` (SyntheticWorldGenerator); `ProviderRecord` (SyntheticWorldGenerator) |
| `ClaimLineRecord` | `SyntheticWorldGenerator` | `claim_line_identifier` | `claim_identifier`, `service_line_number`, `procedure_code`, `charge_amount`, `paid_amount`, `patient_responsibility_amount`, `carc`, `adjustment_group_code`, `clp02_claim_status_code`, `service_date`, `is_reversal`, `is_duplicate` | `ClaimRecord` (SyntheticWorldGenerator) |
| `RemittanceAdviceRecord` | `SyntheticWorldGenerator` | `remittance_advice_identifier` | `claim_identifier`, `claim_line_identifier`, `carc`, `adjustment_group_code`, `adjustment_amount`, `remittance_date` | `ClaimLineRecord` (SyntheticWorldGenerator) |
| `ProviderRecord` | `SyntheticWorldGenerator` | `provider_tax_identifier` | `national_provider_identifier`, `provider_name`, `parent_health_system_identifier`, `specialty_code` | `HealthSystemRecord` (SyntheticWorldGenerator) |
| `HealthSystemRecord` | `SyntheticWorldGenerator` | `health_system_identifier` | `health_system_name`, `region` | - |
| `UtilizationManagementPolicyRecord` | `SyntheticWorldGenerator` | `utilization_management_policy_identifier` | `policy_name`, `effective_date`, `termination_date`, `governed_carc_family`, `requires_prior_notification`, `procedure_group` | - |
| `MedicalPolicyDocumentRecord` | `SyntheticWorldGenerator` | `medical_policy_document_identifier` | `utilization_management_policy_identifier`, `title`, `section_identifiers`, `body_text`, `published_date` | `UtilizationManagementPolicyRecord` (SyntheticWorldGenerator) |
| `NotificationCohortRecord` | `SyntheticWorldGenerator` | `notification_cohort_identifier` | `utilization_management_policy_identifier`, `member_health_system_identifiers`, `notification_window_start`, `notification_window_end` | `HealthSystemRecord` (SyntheticWorldGenerator) |
| `AuthorizationRequestRecord` | `SyntheticWorldGenerator` | `authorization_request_identifier` | `health_system_identifier`, `utilization_management_policy_identifier`, `notification_cohort_identifier`, `submitted_date`, `outcome` | `NotificationCohortRecord` (SyntheticWorldGenerator) |
| `ContractTermRecord` | `SyntheticWorldGenerator` | `contract_term_identifier` | `health_system_identifier`, `notice_requirement`, `notice_days`, `effective_date` | `HealthSystemRecord` (SyntheticWorldGenerator) |
| `GroundTruthManifest` | `GroundTruthManifestEmitter` | `manifest_identifier` | `seed`, `governed_denial_rate`, `dollars_at_risk`, `root_cause`, `accountable_party`, `field_count`, `generated_at_logical_time` | - |
| `DefinitionGroundTruth` | `GroundTruthManifestEmitter` | `definition_ground_truth_identifier` | `manifest_identifier`, `definition_name`, `numerator`, `denominator`, `unrounded_value` | `GroundTruthManifest` (GroundTruthManifestEmitter) |
| `InjectedViolation` | `ViolationInjector` | `injected_violation_identifier` | `violation_shape_name`, `seed`, `target_record_identifier`, `target_entity_name`, `injected_at_logical_time` | - |
| `WideClaimRow` | `ClaimWarehouse` | `WH_ROW_ID` | `CLM_ID`, `SVC_LN_NBR`, `MBR_ID`, `PLN_ID`, `PROV_TIN`, `CLP02_CD`, `CARC_CD`, `GRP_CD`, `SVC_DT`, `RCVD_DT`, `CHG_AMT`, `PD_AMT`, `PAT_RESP_AMT`, `DNL_FLG`, `PROC_CD`, `ADJ_TYP_CD` | `ClaimLineRecord` (SyntheticWorldGenerator) |
| `ColumnRegisterEntry` | `ClaimWarehouse` | `column_name` | `naming_convention_source`, `ambiguity_class`, `grain`, `coded_value_system`, `human_signoff_recorded` | - |
| `WarehouseSchemaDump` | `ClaimWarehouse` | `schema_dump_identifier` | `table_name`, `column_names`, `column_types`, `row_count` | - |
| `MetricDefinition` | `MetricDefinitionRegistry` | `metric_name` | `version`, `grain`, `numerator_rule`, `exclusions`, `time_anchor`, `owner`, `confusable_neighbours`, `shared_denominator_with`, `policy_citation_reference`, `graph_path_reference`, `value_set_names` | - |
| `NamedValueSet` | `MetricDefinitionRegistry` | `value_set_name` | `code_system`, `member_codes`, `intent` | - |
| `TypedMetricRequest` | `MetricQueryCompiler` | `request_identifier` | `metric_name`, `metric_version`, `enumerated_filters`, `time_window_start`, `time_window_end`, `requested_grain` | `MetricDefinition` (MetricDefinitionRegistry) |
| `CompiledMetricQuery` | `MetricQueryCompiler` | `compiled_query_identifier` | `request_identifier`, `query_text`, `parameter_sequence`, `aggregation_grain`, `lineage_identifier` | `TypedMetricRequest` (MetricQueryCompiler) |
| `MetricResultRecord` | `MetricQueryExecutor` | `metric_result_identifier` | `metric_name`, `metric_version`, `numerator`, `denominator`, `unrounded_value`, `undefined_reason`, `lineage_identifier`, `policy_citation_identifier`, `graph_path_identifier`, `shared_denominator_definitions`, `compiled_query_identifier` | `CompiledMetricQuery` (MetricQueryCompiler); `GraphPath` (SemanticGraphTraversal); `PolicyCitation` (SemanticGraphTraversal) |
| `ClaimClass` | `DomainOntologyModel` | `class_iri` | `label`, `superclass_iri`, `header_grain_properties` | `ClaimRecord` (SyntheticWorldGenerator) |
| `ClaimLineClass` | `DomainOntologyModel` | `class_iri` | `label`, `superclass_iri`, `line_grain_properties`, `required_adjustment_reason_property` | `ClaimLineRecord` (SyntheticWorldGenerator) |
| `DenialClass` | `DomainOntologyModel` | `class_iri` | `label`, `superclass_iri`, `disjoint_with_iri` | - |
| `RejectionClass` | `DomainOntologyModel` | `class_iri` | `label`, `superclass_iri`, `disjoint_with_iri` | - |
| `AdjustmentReasonCodeTerm` | `DomainOntologyModel` | `term_iri` | `code`, `code_system`, `parent_term_iri`, `family_label`, `semantic_role` | - |
| `ProcedureCodeTerm` | `DomainOntologyModel` | `term_iri` | `code`, `code_system`, `label` | - |
| `ProcedureGroupTerm` | `DomainOntologyModel` | `term_iri` | `label`, `member_term_iris` | - |
| `TerminologyMapping` | `DomainOntologyModel` | `mapping_iri` | `source_term_iri`, `target_term_iri`, `mapping_kind` | `ProcedureCodeTerm` (DomainOntologyModel) |
| `CoverageSpanClass` | `DomainOntologyModel` | `class_iri` | `label`, `superclass_iri`, `effective_date_property`, `termination_date_property` | - |
| `UtilizationManagementPolicyClass` | `DomainOntologyModel` | `class_iri` | `label`, `superclass_iri`, `governs_reason_code_property`, `notification_requirement_property` | - |
| `AuthorizationRequestClass` | `DomainOntologyModel` | `class_iri` | `label`, `superclass_iri`, `cohort_property`, `expected_presence_property` | - |
| `ProviderClass` | `DomainOntologyModel` | `class_iri` | `label`, `superclass_iri`, `parent_organisation_property` | - |
| `HealthSystemClass` | `DomainOntologyModel` | `class_iri` | `label`, `superclass_iri`, `child_tax_identifier_property` | - |
| `ValidationShape` | `SemanticValidationGate` | `shape_identifier` | `violation_shape_name`, `target_class_iri`, `constraint_intent`, `severity` | `ClaimLineClass` (DomainOntologyModel) |
| `ValidationOutcome` | `SemanticValidationGate` | `validation_outcome_identifier` | `outcome_kind`, `violated_shape_names`, `violation_count`, `error_cause`, `exit_status` | - |
| `GraphPath` | `SemanticGraphTraversal` | `graph_path_identifier` | `traversal_name`, `start_node_iri`, `edge_sequence`, `end_node_iri` | - |
| `AbsenceFinding` | `SemanticGraphTraversal` | `absence_finding_identifier` | `expected_relation`, `cohort_identifier`, `conclusion`, `accountable_party`, `graph_path_identifier` | `AuthorizationRequestClass` (DomainOntologyModel) |
| `PolicyCitation` | `SemanticGraphTraversal` | `policy_citation_identifier` | `medical_policy_document_identifier`, `section_identifier`, `utilization_management_policy_identifier`, `quoted_span` | `MedicalPolicyDocumentRecord` (SyntheticWorldGenerator) |
| `ModelInvocationConfiguration` | `ModelClient` | `configuration_identifier` | `model_identifier`, `temperature`, `region`, `max_tokens` | - |
| `ModelInvocationOutcome` | `ModelClient` | `provider_request_identifier` | `configuration_identifier`, `outcome_kind`, `response_text`, `token_usage`, `invocation_timestamp`, `retry_attempts`, `error_class` | `ModelInvocationConfiguration` (ModelClient) |
| `UngovernedAnswer` | `UngovernedQueryHarness` | `ungoverned_answer_identifier` | `iteration_identifier`, `answer_text`, `extracted_rate`, `extracted_dollar_figure`, `root_cause_statement`, `authored_query_text` | - |
| `GovernedAnswer` | `GovernedToolHarness` | `governed_answer_identifier` | `iteration_identifier`, `prose`, `claim_set`, `reference_block_entries`, `prose_rendering_digest` | - |
| `GovernedClaim` | `GovernedToolHarness` | `governed_claim_identifier` | `governed_answer_identifier`, `claim_text`, `reference_marker`, `metric_version`, `graph_path_identifier`, `policy_citation_identifier`, `lineage_identifier` | `MetricResultRecord` (MetricQueryExecutor) |
| `GovernedToolDescriptor` | `GovernedToolHarness` | `tool_name` | `enumerated_parameter_types`, `backing_component_name`, `returns` | - |
| `RunRecord` | `RunRecordStore` | `run_record_identifier` | `seed`, `question_text`, `model_identifier`, `temperature`, `expected_model_call_count`, `started_at`, `completed_at` | - |
| `RunIteration` | `RunRecordStore` | `iteration_identifier` | `run_record_identifier`, `harness_kind`, `provider_request_identifier`, `answer_value`, `outcome_kind`, `model_identifier`, `temperature`, `invocation_timestamp`, `token_usage`, `retry_attempts` | `RunRecord` (RunRecordStore); `ModelInvocationOutcome` (ModelClient) |
| `VerificationCheck` | `SelfVerificationSuite` | `check_identifier` | `check_name`, `expected_value`, `observed_value`, `outcome_token`, `fields_compared_count`, `what_was_compared_against_what` | - |
| `DistributionObservation` | `SelfVerificationSuite` | `observation_identifier` | `expected_distinct_value_count`, `expected_spread_points`, `observed_distinct_value_count`, `observed_spread_points`, `successful_run_count`, `error_outcome_count`, `histogram_buckets` | `RunRecord` (RunRecordStore) |
| `NegativeControlRegisterEntry` | `SelfVerificationSuite` | `register_entry_identifier` | `gate_name`, `criterion_reference`, `negative_control_test_identifier` | - |
| `PinnedReferenceOutput` | `ReferenceDenialRateSpike` | `pinned_output_identifier` | `stdout_sha256`, `committed_rates`, `committed_denominators`, `descending_ordering`, `spread_ratio`, `interpreters_verified` | - |
| `EvaluationQuestion` | `RefusalEvaluationSet` | `question_identifier` | `question_text`, `expected_behaviour`, `adversarial_kind`, `correctness_scored`, `rationale` | - |
| `OutputToken` | `OutputVocabulary` | `token_name` | `literal_text`, `semantic_role`, `non_colour_equivalent` | - |
| `TerminalCapabilityProfile` | `OutputVocabulary` | `profile_identifier` | `column_width`, `colour_supported`, `ascii_only` | - |
| `ReportSection` | `ReportComposer` | `section_identifier` | `section_name`, `ordinal`, `heading_text`, `body_lines` | - |
| `ComparisonTableRow` | `ReportComposer` | `row_identifier` | `row_label`, `governed_cell`, `ungoverned_cell` | - |
| `RunInvocation` | `DemonstrationRunner` | `invocation_identifier` | `command_name`, `seed`, `question_text`, `expected_model_call_count`, `expected_duration_seconds`, `exit_status`, `failed_check_count` | `RunRecord` (RunRecordStore) |
| `StageProgressEvent` | `DemonstrationRunner` | `event_identifier` | `invocation_identifier`, `stage_name`, `boundary_kind`, `emitted_at` | - |

### External Dependencies

| Component | Dependency | Kind | Purpose |
|---|---|---|---|
| `ClaimWarehouse` | duckdb 1.5.5 | `database` | Stores and queries the wide table. **RESOLVED at contract-design 2026-09-22**, against ADR-014's routing, because three consumer contracts could not be written without naming the engine; verified by execution (see `../contract-design/engine-verification.py`). Money columns are pinned to BIGINT minor units because SUM over a float column is order-dependent. NFR Requirements and Infrastructure Design inherit a named engine and may still revisit it. |
| `MetricQueryExecutor` | duckdb 1.5.5 | `database` | Read-only execution of compiled, parameter-bound queries. Every compiled query carries an ORDER BY whose key set is a unique key of the result: ordering without one was measured unstable (21-22 distinct orderings in 30 runs at 5,904 rows over 6 groups), which would break TC-7 and VC-2. SQL returns integer counts and integer minor-unit sums only; every division happens in Python. |
| `DomainOntologyModel` | rdflib | `other` | RDF graph representation and SPARQL, mandated by TC-4. |
| `SemanticValidationGate` | pyshacl | `other` | SHACL shape validation, mandated by TC-4 - the gate is a SHACL gate and that is settled, not open. |
| `SemanticValidationGate` | rdflib | `other` | Graph and shapes-file parsing beneath pyshacl, mandated by TC-4. |
| `SemanticGraphTraversal` | rdflib | `other` | In-process graph traversal and SPARQL, mandated by TC-4. |
| `ModelClient` | AWS Bedrock runtime via boto3 | `third-party-api` | Model invocation over the machine's default credential chain, per TC-6. No credential is ever read from source or committed. |
| `UngovernedQueryHarness` | duckdb 1.5.5 | `database` | Its one general query tool runs model-authored queries against the wide table. The ORDER BY and counts-only rules bind the governed compiler, not this tool: the ungoverned agent writes whatever SQL it writes, which is the point. |

### Rationale

Why each of the twenty is a separate building block. The tests applied are distinct concern, distinct
data ownership, distinct lifecycle and distinct change rate; only what applies is claimed.

| Component | Why it is a separate building block | Test that applies |
|---|---|---|
| `SyntheticWorldGenerator` | It is the only source of data in this repository under `DC-1`, and the only holder of the seed and determinism contract. Everything downstream reads what it produced. | Distinct data ownership |
| `GroundTruthManifestEmitter` | Its whole value is that its import closure is provably disjoint from the path it validates. Fused into the generator there would be no root node to anchor `US9.1`'s assertion at, and the oracle's independence would rest on a reading of the code rather than on a check. | Distinct concern |
| `ViolationInjector` | Ships in the package but never runs on the demonstration path; it exists to produce fixtures, and its own record of what it injected is the non-circular oracle for the gate's report. | Distinct lifecycle |
| `ClaimWarehouse` | It owns the one naming vocabulary that is deliberately cryptic and exempt from the project's naming rule. A boundary around it turns that exemption into a place rather than a codebase-wide caveat, which is what stops a later style pass destroying `VC-7`. | Distinct data ownership |
| `MetricDefinitionRegistry` | Highest change rate in the package: definitions are edited while the demonstration is tuned. It is also the single home of each eligibility rule, which is what makes "exactly one implementation" checkable. | Distinct change rate |
| `MetricQueryCompiler` | Lowest change rate on the governed path — machinery, not content — and one of exactly two permitted query-construction sites. The confinement assertion needs that site to be a module boundary. | Distinct change rate |
| `MetricQueryExecutor` | Warehouse access is a distinct failure domain from query construction. Isolated, exactly one governed module imports the database driver, and it holds no query text of its own. | Distinct concern |
| `DomainOntologyModel` | Formal semantics are a different concern from generated records, and the formal classes are its own data. It is also the single record-to-instance materialisation point, so loading exists once. | Distinct concern and data ownership |
| `SemanticValidationGate` | It must be runnable entirely on its own. A gate fused with traversal cannot be, and the confirmed build order completes the gate before traversal exists. | Distinct lifecycle |
| `SemanticGraphTraversal` | Inference from absence is the system's most distinctive and least obvious behaviour, and it is the resolver of the provenance every governed claim carries. | Distinct concern |
| `ModelClient` | The single place a model client is constructed and credentials are read, which makes `TC-5`'s identical model and temperature structural. Also the single credential boundary and the single retry policy. | Distinct concern |
| `UngovernedQueryHarness` | The one place a model authors queries, and the one component nothing governed, semantic, ontological, graph-related or verifying may import. The constraint is only checkable if it is its own module. | Distinct concern |
| `GovernedToolHarness` | Governance is a property of a tool surface rather than of prompting; that surface is this component. Its parameter types are the mechanised form of `TC-8`. | Distinct concern |
| `RunRecordStore` | Neither the writer nor the reader owns the format, so the format can be verified independently of both — which is what makes the distinct-call invariant a property of the record rather than a claim by the harness. | Distinct data ownership |
| `SelfVerificationSuite` | Verification is the product here rather than a phase of it, and this is the only component whose job includes reporting an unwelcome result. | Distinct concern |
| `ReferenceDenialRateSpike` | Frozen. Zero outbound dependencies, no importers at all, two permitted edits, and a digest pin. Nothing else in the package has that lifecycle. | Distinct lifecycle |
| `RefusalEvaluationSet` | Content that changes as questions are added, distinct from the harness it exercises and from the code that would otherwise absorb it. | Distinct change rate |
| `OutputVocabulary` | The three accessibility properties are testable against this component alone. Fused into the composer they would only be observable through composed output. | Distinct concern |
| `ReportComposer` | Section order and meaning are a different concern from rendering primitives. It holds no primitives and reaches no domain component; it receives values. | Distinct concern |
| `DemonstrationRunner` | Sequencing, the cost estimate and the exit-status register are orchestration, not presentation. It is also the only permitted importer of the ungoverned harness, which is a boundary worth naming. | Distinct concern |

**Entity ownership was split by concern, with distinct names.** The generator owns the domain entities as
generated records (`ClaimLineRecord`, `ProviderRecord`, and so on); the ontology owns them as formal
classes (`ClaimLineClass`, `ProviderClass`, and so on). These are genuinely different things that would
otherwise share names: a generated record is a row the generator created and knows the truth about, while
a formal class is a definition with a taxonomy, a disjointness axiom and shapes attached. Naming them
apart is what makes the exactly-one-owner-per-entity rule hold as a fact rather than as a caveat, and
the `references` blocks record the materialisation relationship between each pair.

**Alternatives rejected.** Every boundary above had at least one other viable decomposition, and each was
put to the human at the design gate with its trade-off. The rejected options are recorded in full, one
Architecture Decision Record each, in `decisions.md` — see `ADR-002` (generation), `ADR-004` (semantic
layer), `ADR-005` (ontology), `ADR-007` (the run record), `ADR-008` (the harnesses), `ADR-009` (entity
ownership) and `ADR-010` (presentation). Four further boundary calls that were not part of the seven
questions are recorded there too: `ADR-003` (the direction of the generator-to-emitter edge), `ADR-006`
(where instance materialisation lives), `ADR-015` (no separate policy-document component) and `ADR-016`
(the evaluation set as its own component).

### Verification

The following checks were run mechanically over Part A rather than asserted by reading it. All passed.

| Check | Result |
|---|---|
| Component names unique | PASS - 20 unique names |
| Every `component:` and `owned_by` named anywhere is a declared component | PASS |
| No component depends on itself | PASS |
| `depends_on` and `dependents` symmetric in both directions | PASS - 33 edges, no asymmetry |
| Every entity owned by exactly one component | PASS - 61 entities, no shared names |
| Every entity carries an identifier and at least one attribute | PASS |
| Every `references.entity` is declared under its stated `owned_by` | PASS - 29 references |
| Dependency graph acyclic | PASS - depth-first search found no cycle; no deliberate cycle exists |
| Every `depends_on` carries an interaction and a legal `style` | PASS |
| Every `external_dependencies.kind` is from the schema's enumeration | PASS - 8 rows |

## Sources

- `<record>/inception/requirements-analysis/requirements.md` — the `FR` and `NFR` identifiers cited
  throughout, the constraint clarifications, and the open questions carried forward
- `<record>/inception/user-stories/stories.md` — the 28 items and 144 acceptance criteria; every
  `AC` reference in a `behaviour` block is to that file, and the cross-stage items it assigned to
  **Domain Design** are answered in `decisions.md` (`ADR-014` and `ADR-017`)
- `<record>/inception/domain-design/domain-design-questions.md` — the seven confirmed answers, which fix
  sixteen of the twenty boundaries
- `<record>/inception/practices-discovery/team-practices.md` § Code Style — the layer-shaped package
  tree, the structural confinement of query construction, the owned-randomness rule, the
  no-semantic-literal rule, and the three error-handling policies
- `aidlc/spaces/default/codekb/aidlc-trial/architecture.md` and `component-inventory.md` — the brownfield
  scan: one 127-line reference script is the only existing application code, and its disposition was
  explicitly left to this stage. Its "Explicitly Not Components" section is respected: `.claude/`,
  `aidlc/`, `.gitignore` and `.mcp.json` appear nowhere in this catalogue
- `<record>/ideation/feasibility/constraint-register.md` — `TC-1` through `TC-10`, `DC-1`, `DC-2`,
  `OC-1`, `LC-1`, `LC-2`, `VC-1` through `VC-7`
- `<record>/ideation/scope-definition/intent-backlog.md` — the twelve proto-Units the twenty components
  map onto
- `aidlc/spaces/default/memory/project.md` — the 17 mandated and 7 forbidden rules

## Assumptions & Open Questions

- **The warehouse query engine is not chosen here, and this stage said so plainly rather than picking
  one.** It appeared three times in `external_dependencies`, used by `ClaimWarehouse`,
  `MetricQueryExecutor` and `UngovernedQueryHarness`. No requirement or constraint names an engine; only
  the reference documents do, as an intention. `stories.md` assigned the decision to Domain Design; this
  stage's judgement was that a storage-engine choice is a tech-stack decision belonging to the NFR and
  infrastructure stages, so the ownership was reassigned there explicitly rather than left unowned. See
  `ADR-014`, which also records what the choice must preserve.

  **RESOLVED at Contract Design, 2026-09-22: `duckdb` 1.5.5.** Settled there rather than at the two
  stages named above, because three consumer contracts could not be written without naming what is on the
  other side of the boundary. The three `external_dependencies` entries above now carry it. Verified by
  execution rather than asserted — `../contract-design/engine-verification.py` re-checks every recorded
  claim and exits non-zero if one stops reproducing. `ADR-014`'s four obligations all hold. Two behaviours
  that execution found now bind the design and are **engine-independent**, so a later revisit cannot
  discard them as DuckDB trivia: every compiled query must carry an `ORDER BY` whose key set is a unique
  key of the result (ordering without one was measured unstable — 21 to 22 distinct orderings in 30 runs
  at 5,904 rows over 6 groups, which would break `TC-7` and `VC-2`); and SQL must return integer counts
  and integer minor-unit sums only, because division by zero returns `inf` rather than raising and float
  addition is not associative. **NFR Requirements and Infrastructure Design inherit a named, verified
  engine rather than an open choice, and may still revisit it.**
- **The validation gate is settled, not open.** `TC-4` mandates `rdflib` and `pyshacl`, and `pyshacl` is
  a SHACL implementation, so the second of the two technology decisions `stories.md` assigned to Domain
  Design was already closed three stages earlier. Recorded as settled in `ADR-014` with its three
  consequences: two pinned dependencies, the performance reason behind `AC3.3.4`'s deliberately small
  clean world, and the SPARQL-versus-SQL keyword collision that `AC9.2.2` already guards against.
- **`OQ1` is unresolved and the wide table's column names are provisional.** No source for real payor
  column-naming conventions exists in this workspace. The attribute names listed under `WideClaimRow`
  are placeholders in the right shape — abbreviated, mixed-grain, meaning carried in coded values — and
  the final set awaits `OQ1`. Once set they are frozen: never renamed, clarified or linted.
  `ColumnRegisterEntry` carries the per-column naming-convention source that `AC6.1.2` checks and the
  human sign-off that `AC6.1.3` requires. **Owner: the `OQ1` owner in `requirements.md`.**
- **Assumption `A3` is answered structurally, and the answer costs the band its authority.**
  `stories.md` assigned `A3` to Domain Design. `ADR-017` records the decision: the generated world
  deliberately differs from the reference world, the difference is declared data on the generator rather
  than an implicit consequence of new code, and therefore the per-rate band is a shape sanity check while
  the exact diff against `DefinitionGroundTruth` carries correctness. Nothing about that removes the need
  for the generator to record its declared parameter difference — that is Functional Design's to specify.
- **Corrections owed to the NFR Requirements stage, carried forward unchanged.** None is repaired here.
  (1) The per-rate tolerance is `plus or minus 2` points in `NFR5` and `VC-3` and `plus or minus 1` point
  in `stories.md`; the narrower figure is the human-settled one and the requirement text still carries
  the wider. (2) `NFR2` says three governed runs are identical "character for character" while
  `AC3.2.2` narrows identity to the governed claim set and `AC3.2.6` reports prose identity as an
  observation. (3) There is **no requirement covering the model-free run mode** as a mode: `FR4.5` and
  `NFR8` cover the six-rate command and the test command, and `AC4.3.1` names a model-free command, but
  nothing states what the model-free surface is or what it guarantees — and it is the first thing the
  audience is told to run. (4) The exit statuses were stretched from two to three (`0`, `1`, `2`) at
  `[Q9]` with the precedence rule in `AC3.4.5`, and no requirement or NFR carries them; the catalogue
  assigns them to `DemonstrationRunner` so they have an owner. (5) Screen-reader accessibility of the
  text surface still has no NFR; the three properties are assigned to `OutputVocabulary` here so they
  have an owning component, which is not the same as having a requirement. (6) `NFR14` scopes the
  80-column guarantee to the comparison table only. (7) `FR10.1` omits cost from the README.
- **One new correction, found here.** `AC9.2.2` requires every database-cursor `execute` call site to lie
  in "the semantic compiler or the ungoverned harness", and compares the set against a recorded
  allowlist. Under the confirmed three-way split of the semantic layer, construction lives in
  `MetricQueryCompiler` and execution lives in `MetricQueryExecutor`, so the recorded allowlist must be
  `{MetricQueryCompiler, MetricQueryExecutor, UngovernedQueryHarness}` for execution and
  `{MetricQueryCompiler, UngovernedQueryHarness}` for construction. The criterion's intent is untouched —
  no free-form or model-authored SQL outside two places — but its wording needs the executor added.
  `ADR-011` records the resolution. **Owner: NFR Requirements**, with the same queue as above.
- **Tests are not components, and some load-bearing checks live only in tests.** The import-graph
  assertions (`AC9.1.1`, `AC9.2.1`), the `sys.modules` assertion (`AC9.1.2`), the type-boundary assertion
  (`AC9.2.3`), the SQL-site scan (`AC9.2.2`) and the negative controls all live in `tests/` mirroring the
  package tree. The register that pairs each gate with its control is owned by `SelfVerificationSuite`
  (`NegativeControlRegisterEntry`), so the pairing is auditable even though the tests are not components.
- **Packaging artifacts are deliberately not components.** `requirements.txt`, `pyproject.toml`, the
  `meaninggate/` tree itself, the README, the Apache-2.0 licence file and the `master`-to-`main` trunk
  rename are repository artifacts rather than code with business logic. `stories.md` already records that
  nothing owns Construction's first act. **Owner: Delivery Planning**, to sequence.
- **`OQ4` is open, so the replay cache has no component — but its boundary is pre-assigned.** If a replay
  cache turns out to be inside the boundary, it belongs to `RunRecordStore` (replaying a recorded set of
  distinct iterations is a property of the record's format) and never to `ModelClient`, which must not
  hold a path that substitutes a cached answer for a live call. Recorded now so the decision does not
  land in the wrong component later. **Owner: the `OQ4` owner in `requirements.md`.**
- **Deployment topology is not decided here.** Twenty components with a strictly bottom-up dependency
  graph will group into far fewer deployable units, and that grouping is Units Generation's call.
- **Independently verified before the gate.** The seven well-formedness rules were checked by script
  against Part A rather than by eye, and separately re-checked by the orchestrator: 20 unique component
  names; every `component:` and `owned_by` reference declared; no self-dependency; 33 `depends_on` edges
  symmetric with `dependents`; 61 entities each owned by exactly one component and carrying an
  identifier; all 29 `references.entity` declared under their stated owner; no cycle in the dependency
  graph. `traceability.json` was likewise re-checked: all 28 `USx.y` declared, none missing or extra,
  every `OK` target resolving to a declared component or entity. Recorded because a catalogue whose
  invariants are asserted rather than checked is exactly the kind of claim this project does not make
  elsewhere.
