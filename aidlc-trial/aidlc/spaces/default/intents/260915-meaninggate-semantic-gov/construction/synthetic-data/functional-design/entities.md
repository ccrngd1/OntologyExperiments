# Entities — unit `synthetic-data`

The entity model for the four components this unit owns: `SyntheticWorldGenerator` (the seeded world),
`GroundTruthManifestEmitter` (the correctness oracle), `ViolationInjector` (the deliberately invalid
worlds), and `ClaimWarehouse` (the flattened wide table and its column register).

The fenced block is the **source of truth**; the prose after it is a reading aid.

**This unit is the only permitted source of data in this repository** (`DC-1`, hard constraint). Nothing
here reads an external file, a network resource, or a fixture: every value below is generated from an
explicit seed.

**Two framings of the same domain, deliberately kept apart.** This unit owns the domain entities as
**generated records**; U4 owns them as **formal classes**. They are genuinely different things — a record
is a row the generator created and knows the truth about, a class is a definition with a taxonomy and
shapes attached — and naming them apart is what makes the one-owner-per-entity rule hold as a fact
rather than a caveat (`ADR-009`).

```yaml
value_sets:
  - name: ClaimStatusCode
    description: >
      X12 835 CLP02 Claim Status Code. An enumeration rather than inline literals, because the affirmed
      rule is that no semantic literal appears in a computation (BR2.6).
    allowed_values: ["1", "2", "3", "4", "19", "20", "22", "23"]
    note: "1 processed as primary, 2 as secondary, 3 as tertiary, 4 denied, 19-23 reversals and corrections"
  - name: AdjustmentGroupCode
    description: >
      X12 835 CAS01 Claim Adjustment Group Code. `CO` is contractual obligation (the payor's write-off);
      `PR` is patient responsibility. Confusing the two is one of the three seeded violation shapes.
    allowed_values: [CO, PR, OA, PI]
  - name: ViolationShape
    description: The three shapes the validation gate must detect, asserted independently (BR3.2).
    allowed_values:
      - denied_line_without_reason_code
      - patient_responsibility_typed_as_denial
      - service_date_outside_coverage_span
  - name: AmbiguityClass
    description: >
      Why a warehouse column is realistically ambiguous. The enumerated set AC6.1.2 checks against.
    allowed_values: [grain-underspecified, meaning-carried-in-values, abbreviation]
  - name: ColumnGrain
    description: Which grain a warehouse column is at. The mixture is the point (VC-7).
    allowed_values: [header, line]

entities:
  # ---- SyntheticWorldGenerator: the domain as GENERATED RECORDS -------------
  - name: MemberRecord
    owner: SyntheticWorldGenerator
    identifier: member_identifier
    attributes:
      - { name: subscriber_identifier, type: string, required: true }
      - { name: plan_identifier, type: string, required: true, references: PlanRecord }
      - { name: synthetic_identifier_prefix, type: string, required: true, constraint: "a recorded prefix marking the value as invented (BR4.1, US9.6)" }
      - { name: given_name, type: string, required: true }
      - { name: family_name, type: string, required: true }
      - { name: birth_date, type: date, required: true }
    entity_constraints:
      - "every identifier carries the synthetic prefix; no value is drawn from a format a real issuer assigns (AC9.6.1)"

  - name: CoverageSpanRecord
    owner: SyntheticWorldGenerator
    identifier: coverage_span_identifier
    attributes:
      - { name: member_identifier, type: string, required: true, references: MemberRecord }
      - { name: plan_identifier, type: string, required: true, references: PlanRecord }
      - { name: effective_date, type: date, required: true }
      - { name: termination_date, type: "date | null", required: false }
    entity_constraints:
      - "effective_date <= termination_date when both are present"
      - "the service_date_outside_coverage_span violation is produced by moving a claim line's date outside this span, never by corrupting the span itself"
    relationships: ["each CoverageSpanRecord covers one MemberRecord"]

  - name: PlanRecord
    owner: SyntheticWorldGenerator
    identifier: plan_identifier
    attributes:
      - { name: payor_name, type: string, required: true, constraint: "plainly invented (US9.6)" }
      - { name: plan_name, type: string, required: true }
      - { name: product_line, type: string, required: true }

  - name: ClaimRecord
    owner: SyntheticWorldGenerator
    identifier: claim_identifier
    attributes:
      - { name: member_identifier, type: string, required: true, references: MemberRecord }
      - { name: provider_tax_identifier, type: string, required: true, references: ProviderRecord }
      - { name: clp02_claim_status_code, type: enum(ClaimStatusCode), required: true }
      - { name: header_denied, type: boolean, required: true, note: "header-grain denial; collides with line-grain denial by design (VC-7)" }
      - { name: is_front_end_rejection, type: boolean, required: true, note: "a 277CA rejection, NOT a denial - the disjointness U4 formalises" }
      - { name: total_charge_amount, type: integer-minor-units, required: true }
      - { name: total_paid_amount, type: integer-minor-units, required: true }
      - { name: service_date, type: date, required: true }
      - { name: received_date, type: date, required: true }
    entity_constraints:
      - "money is an integer in minor units, never a float (BR2.4, C3 money_column_types)"
      - "a front-end rejection is disjoint from a denial; a record is never both"
    relationships:
      - "each ClaimRecord is submitted for one MemberRecord"
      - "each ClaimRecord is billed by one ProviderRecord"

  - name: ClaimLineRecord
    owner: SyntheticWorldGenerator
    identifier: claim_line_identifier
    attributes:
      - { name: claim_identifier, type: string, required: true, references: ClaimRecord }
      - { name: service_line_number, type: integer, required: true }
      - { name: procedure_code, type: string, required: true }
      - { name: charge_amount, type: integer-minor-units, required: true }
      - { name: paid_amount, type: integer-minor-units, required: true }
      - { name: patient_responsibility_amount, type: integer-minor-units, required: true }
      - { name: carc, type: "string | null", required: false, note: "X12 CARC; null on a line that was not adjusted" }
      - { name: adjustment_group_code, type: "enum(AdjustmentGroupCode) | null", required: false, note: "RENAMED from the spike's `Line.group`, which read as generic English and would collide with the metric layer's grouping vocabulary (Q6)" }
      - { name: clp02_claim_status_code, type: enum(ClaimStatusCode), required: true }
      - { name: service_date, type: date, required: true }
      - { name: is_reversal, type: boolean, required: true }
      - { name: is_duplicate, type: boolean, required: true }
    entity_constraints:
      - "a denied line carries a carc; the denied_line_without_reason_code violation is the deliberate breach of exactly this"
      - "patient responsibility is typed PR, never as a denial; the second violation shape is the deliberate breach"
    relationships: ["each ClaimLineRecord belongs to one ClaimRecord"]

  - name: RemittanceAdviceRecord
    owner: SyntheticWorldGenerator
    identifier: remittance_advice_identifier
    attributes:
      - { name: claim_identifier, type: string, required: true, references: ClaimRecord }
      - { name: claim_line_identifier, type: string, required: true, references: ClaimLineRecord }
      - { name: carc, type: "string | null", required: false }
      - { name: adjustment_group_code, type: "enum(AdjustmentGroupCode) | null", required: false }
      - { name: adjustment_amount, type: integer-minor-units, required: true }
      - { name: remittance_date, type: date, required: true }
    relationships: ["each RemittanceAdviceRecord reports the adjudication of one ClaimLineRecord"]

  - name: ProviderRecord
    owner: SyntheticWorldGenerator
    identifier: provider_tax_identifier
    attributes:
      - { name: national_provider_identifier, type: string, required: true, constraint: "must FAIL a real Luhn check-digit validation (AC9.6.2)" }
      - { name: provider_name, type: string, required: true, constraint: "from the curated invented list (AC9.6.3)" }
      - { name: parent_health_system_identifier, type: string, required: true, references: HealthSystemRecord }
      - { name: specialty_code, type: string, required: true }
    entity_constraints:
      - "several ProviderRecord tax identifiers roll up to one parent HealthSystemRecord (FR1.3, AC5.1.3)"
    relationships: ["many ProviderRecord roll up to one HealthSystemRecord"]

  - name: HealthSystemRecord
    owner: SyntheticWorldGenerator
    identifier: health_system_identifier
    attributes:
      - { name: health_system_name, type: string, required: true, constraint: "plainly invented" }
      - { name: region, type: string, required: true }

  - name: UtilizationManagementPolicyRecord
    owner: SyntheticWorldGenerator
    identifier: utilization_management_policy_identifier
    attributes:
      - { name: policy_name, type: string, required: true }
      - { name: effective_date, type: date, required: true }
      - { name: termination_date, type: "date | null", required: false }
      - { name: governed_carc_family, type: string, required: true, note: "the CARC 197 family for the authorization-defect slice" }
      - { name: requires_prior_notification, type: boolean, required: true }
      - { name: procedure_group, type: string, required: true }

  - name: MedicalPolicyDocumentRecord
    owner: SyntheticWorldGenerator
    identifier: medical_policy_document_identifier
    attributes:
      - { name: utilization_management_policy_identifier, type: string, required: true, references: UtilizationManagementPolicyRecord }
      - { name: title, type: string, required: true }
      - { name: section_identifiers, type: list(string), required: true }
      - { name: body_text, type: string, required: true, note: "the quotable prose a PolicyCitation points into" }
      - { name: published_date, type: date, required: true }
    relationships: ["each MedicalPolicyDocumentRecord is the prose behind one UtilizationManagementPolicyRecord"]

  - name: NotificationCohortRecord
    owner: SyntheticWorldGenerator
    identifier: notification_cohort_identifier
    attributes:
      - { name: utilization_management_policy_identifier, type: string, required: true, references: UtilizationManagementPolicyRecord }
      - { name: member_health_system_identifiers, type: list(string), required: true, references: HealthSystemRecord }
      - { name: notification_window_start, type: date, required: true }
      - { name: notification_window_end, type: date, required: true }
    entity_constraints:
      - "EXACTLY ONE health system that should be a member is deliberately ABSENT from this list (FR1.2, AC5.1.2). That absence is the fact the governed path concludes from and the warehouse cannot express."
    relationships: ["a NotificationCohortRecord lists the notified HealthSystemRecord members, with one deliberately missing"]

  - name: AuthorizationRequestRecord
    owner: SyntheticWorldGenerator
    identifier: authorization_request_identifier
    attributes:
      - { name: health_system_identifier, type: string, required: true, references: HealthSystemRecord }
      - { name: utilization_management_policy_identifier, type: string, required: true }
      - { name: notification_cohort_identifier, type: string, required: true, references: NotificationCohortRecord }
      - { name: submitted_date, type: date, required: true }
      - { name: outcome, type: string, required: true }
    entity_constraints:
      - "NO AuthorizationRequestRecord exists for the absent cohort member. The inference from absence (US7.3) is over this gap."
    relationships: ["each AuthorizationRequestRecord answers one NotificationCohortRecord notification"]

  - name: ContractTermRecord
    owner: SyntheticWorldGenerator
    identifier: contract_term_identifier
    attributes:
      - { name: health_system_identifier, type: string, required: true, references: HealthSystemRecord }
      - { name: notice_requirement, type: boolean, required: true }
      - { name: notice_days, type: integer, required: true }
      - { name: effective_date, type: date, required: true }
    entity_constraints:
      - "the absent cohort member's contract terms DO require prior notice - that is what makes the omission a defect rather than a permissible gap (FR1.2)"

  - name: GenerationRequest
    owner: SyntheticWorldGenerator
    identifier: "(none - a parameter object)"
    attributes:
      - { name: seed, type: integer, required: true }
      - { name: claim_count, type: integer, required: true, default: 4000 }
    entity_constraints:
      - "two runs with the same GenerationRequest produce byte-identical world and manifest (TC-7, AC5.1.5)"

  - name: GeneratedWorld
    owner: SyntheticWorldGenerator
    identifier: "(none - the in-memory world)"
    attributes:
      - { name: seed, type: integer, required: true }
      - { name: "<thirteen record collections>", type: "tuple of each record type above", required: true, note: "tuples, never lists; no consumer mutates what it receives (C17)" }

  - name: GeneratorParameters
    owner: SyntheticWorldGenerator
    identifier: "(none - configuration as data)"
    description: >
      The probability ladder, front-end-rejection rate, line-count weights, CARC bag and claim count,
      declared as DATA rather than inline literals (ADR-017). Deliberately NOT the reference spike's
      parameter set - that difference is what makes the per-rate band a shape check rather than an
      oracle, and it is recorded rather than implicit.
    attributes:
      - { name: probability_ladder, type: mapping, required: true }
      - { name: front_end_rejection_rate, type: "{numerator: integer, denominator: integer}", required: true, note: "a rational pair, not a float - BR2.4" }
      - { name: line_count_weights, type: mapping, required: true }
      - { name: carc_bag, type: list(string), required: true, note: "CARC codes are code-system STRINGS, never integers" }
      - { name: claim_count, type: integer, required: true }
      - { name: deliberately_differs_from_reference, type: boolean, required: true, constraint: "must be true, and the difference is recorded (ADR-017, assumption A3)" }

  # ---- GroundTruthManifestEmitter: the correctness oracle -------------------
  - name: GroundTruthManifest
    owner: GroundTruthManifestEmitter
    identifier: manifest_identifier
    description: >
      The oracle for VC-1's zero diff. Emitted in the SAME PASS that produces the data, from the
      generative process itself - it knows what it created as it created it. Never by querying the
      warehouse or the semantic layer.
    attributes:
      - { name: schema_version, type: integer, required: true }
      - { name: seed, type: integer, required: true }
      - { name: generated_at_logical_time, type: integer, required: true, constraint: "a LOGICAL tick derived from the seed, NEVER a wall clock - a clock would break TC-7" }
      - { name: field_count, type: integer, required: true, note: "what AC3.1.1 compares the verifier's compared-field count against" }
      - { name: governed_denial_rate, type: decimal-string, required: true, note: "FR1.4's singular correct rate = first_pass_line_denial_rate v4.2" }
      - { name: dollars_at_risk, type: integer-minor-units, required: true }
      - { name: root_cause, type: string, required: true }
      - { name: accountable_party, type: string, required: true }
      - { name: generator_parameters, type: GeneratorParameters, required: true }
      - { name: counts, type: "{claims: integer, lines: integer}", required: true }
    entity_constraints:
      - "no JSON float anywhere; counts are integers, money is minor units, exact values are decimal strings (BR2.4)"
      - "validated ON READ for internal consistency and COMPLETENESS - a manifest missing a definition fails loudly rather than letting a stale oracle pass a zero diff (C4)"

  - name: DefinitionGroundTruth
    owner: GroundTruthManifestEmitter
    identifier: definition_ground_truth_identifier
    attributes:
      - { name: manifest_identifier, type: string, required: true, references: GroundTruthManifest }
      - { name: definition_name, type: string, required: true }
      - { name: version, type: string, required: true }
      - { name: numerator, type: integer, required: true, note: "counted during generation, never recomputed" }
      - { name: denominator, type: integer, required: true }
      - { name: unrounded_value, type: "decimal-string | null", required: false, constraint: "null when denominator is 0; repr(n/0) raises" }
      - { name: undefined_reason, type: "string | null", required: false, constraint: "set iff unrounded_value is null" }
    entity_constraints:
      - "one entry per metric definition, and the set is COMPLETE for the definitions being verified (AC5.1.6)"
      - "unrounded_value == repr(numerator / denominator) for every non-zero denominator, checked on read"
    relationships: ["each DefinitionGroundTruth belongs to one GroundTruthManifest"]

  # ---- ViolationInjector ---------------------------------------------------
  - name: InjectedViolation
    owner: ViolationInjector
    identifier: injected_violation_identifier
    description: >
      The injector's OWN record of what it injected. This is the non-circular oracle for the gate's
      report: comparing the injector's record against the gate's findings avoids using the gate to
      certify its own fixture (AC9.7.2).
    attributes:
      - { name: violation_shape_name, type: enum(ViolationShape), required: true }
      - { name: seed, type: integer, required: true }
      - { name: target_record_identifier, type: string, required: true }
      - { name: target_entity_name, type: string, required: true }
      - { name: injected_at_logical_time, type: integer, required: true }
    entity_constraints:
      - "a world carries EXACTLY ONE violation shape, with exactly one member in its injected set (AC9.7.2). Three shapes are never combined."

  # ---- ClaimWarehouse ------------------------------------------------------
  - name: WideClaimRow
    owner: ClaimWarehouse
    identifier: WH_ROW_ID
    description: >
      One wide table, mixed header-and-line grain, meaning carried in coded VALUES rather than column
      LABELS. The column names are DELIBERATELY CRYPTIC and are NEVER renamed, clarified, linted for
      naming, or tidied by a style pass - that ambiguity is a confirmed success criterion (VC-7, PU-2),
      not debt. An agent handed a clear schema has nothing to be confused by.
    attributes:
      - { name: CLM_ID, type: string, grain: header }
      - { name: SVC_LN_NBR, type: integer, grain: line }
      - { name: MBR_ID, type: string, grain: header }
      - { name: PLN_ID, type: string, grain: header }
      - { name: PROV_TIN, type: string, grain: header }
      - { name: CLP02_CD, type: string, grain: header, note: "meaning carried in values" }
      - { name: CARC_CD, type: "string | null", grain: line, note: "meaning carried in values" }
      - { name: GRP_CD, type: "string | null", grain: line, note: "CO/PR - meaning carried in values" }
      - { name: SVC_DT, type: date, grain: line }
      - { name: RCVD_DT, type: date, grain: header }
      - { name: CHG_AMT, type: BIGINT-minor-units, grain: line }
      - { name: PD_AMT, type: BIGINT-minor-units, grain: line }
      - { name: PAT_RESP_AMT, type: BIGINT-minor-units, grain: line }
      - { name: DNL_FLG, type: boolean, grain: header, note: "header-grain denial flag that COLLIDES with line-grain denial - the central ambiguity" }
      - { name: PROC_CD, type: string, grain: line }
      - { name: ADJ_TYP_CD, type: "string | null", grain: line }
    entity_constraints:
      - "money columns are BIGINT minor units, never DOUBLE or DECIMAL: SUM over a float is order-dependent and the measured row-ordering instability is exactly what varies the order (C3)"
      - "one table only (AC6.1.1), both grains present, at least one value-determined column"
      - "NO column represents the authorization request, the contract notice term, or the tax-identifier-to-parent relation - which is what makes the graph's conclusion unreachable from the table (AC7.3.5)"
    relationships: ["each WideClaimRow flattens one ClaimLineRecord together with header fields from its ClaimRecord"]

  - name: ColumnRegisterEntry
    owner: ClaimWarehouse
    identifier: column_name
    description: >
      Pairs every column with the real-world element it is modelled on and its ambiguity class. Lives in
      the repository and the contract, NEVER inside the warehouse - and is unreachable from the
      ungoverned harness, because handing it over would give the agent the very meaning VC-7 requires it
      to lack.
    attributes:
      - { name: naming_convention_source, type: string, required: true, note: "the specific X12 element, or the warehouse-local sentinel" }
      - { name: ambiguity_class, type: enum(AmbiguityClass), required: true }
      - { name: grain, type: enum(ColumnGrain), required: true }
      - { name: coded_value_system, type: "string | null", required: false }
      - { name: human_signoff_recorded, type: boolean, required: true, note: "where AC6.1.3's sign-off lands" }
    entity_constraints:
      - "every column in the wide table has exactly one register row; no column is absent (AC6.1.2)"
      - "every ambiguity_class value is drawn from the enumerated set"
      - "no module reachable from UngovernedQueryHarness imports this register, and no register content enters the ungoverned prompt or the schema dump (C3)"

  - name: WarehouseSchemaDump
    owner: ClaimWarehouse
    identifier: schema_dump_identifier
    description: What the ungoverned harness is handed. Names and types only; it carries no meaning.
    attributes:
      - { name: table_name, type: string, required: true }
      - { name: column_names, type: list(string), required: true }
      - { name: column_types, type: list(string), required: true }
      - { name: row_count, type: integer, required: true }
    entity_constraints:
      - "contains NO metric definition, glossary, or descriptive metadata beyond names and types (FR2.3, TC-9, AC6.1.4)"
```

## The column register — `OQ1` RESOLVED

**The human accepted the proposed source and signed off `AC6.1.3` on 2026-09-24.** The cited source is
**public X12 837/835 implementation guides together with CMS and NUCC documentation**, with an explicit
`warehouse-local, no X12 antecedent` sentinel for the three columns that have no such antecedent.

That sentinel is not a loophole. A surrogate row key, a denormalised header denial flag and an
adjustment-type code are warehouse-isms; requiring all seventeen to cite an X12 element would have been
unsatisfiable, and an unsatisfiable obligation gets quietly ignored rather than met.

| Column | `naming_convention_source` | `ambiguity_class` | Grain |
|---|---|---|---|
| `WH_ROW_ID` | warehouse-local, no X12 antecedent | abbreviation | header |
| `CLM_ID` | 835 `CLP01` Claim Submitter's Identifier / 837 `CLM01` | abbreviation | header |
| `SVC_LN_NBR` | 837 `LX01` Assigned Number (service line) | abbreviation | line |
| `MBR_ID` | 837 `NM109` subscriber identifier, loop 2010BA | grain-underspecified | header |
| `PLN_ID` | 837 `SBR03` group or policy number | abbreviation | header |
| `PROV_TIN` | 837 `REF*EI` Tax Identification Number, billing provider loop 2010AA | grain-underspecified | header |
| `CLP02_CD` | 835 `CLP02` Claim Status Code | meaning-carried-in-values | header |
| `CARC_CD` | 835 `CAS02` Claim Adjustment Reason Code | meaning-carried-in-values | line |
| `GRP_CD` | 835 `CAS01` Claim Adjustment Group Code (`CO`/`PR`) | meaning-carried-in-values | line |
| `SVC_DT` | 837 `DTP*472` Service Date | grain-underspecified | line |
| `RCVD_DT` | 277CA claim-level received date | grain-underspecified | header |
| `CHG_AMT` | 835 `CLP03` Total Claim Charge Amount / 837 `CLM02` | grain-underspecified | line |
| `PD_AMT` | 835 `CLP04` Claim Payment Amount | grain-underspecified | line |
| `PAT_RESP_AMT` | 835 `CLP05` Patient Responsibility Amount | meaning-carried-in-values | line |
| `DNL_FLG` | warehouse-local, no X12 antecedent | grain-underspecified | header |
| `PROC_CD` | 837 `SV101-2` / 835 `SVC01-2` procedure code (HCPCS/CPT) | abbreviation | line |
| `ADJ_TYP_CD` | warehouse-local, no X12 antecedent | meaning-carried-in-values | line |

**Why these names are realistically ambiguous rather than rigged**, which is the judgement `AC6.1.3`
asked a person to make:

- **Three of the four `*_AMT` columns are recorded at line grain while their X12 antecedents are
  claim-level** (`CLP03`, `CLP04`). That is a real and extremely common warehouse flattening artefact,
  not a trap: a reader cannot tell from the label whether `CHG_AMT` is the claim total or the line
  charge, and neither can an agent.
- **`DNL_FLG` at header grain collides with line-grain denial** carried in `CARC_CD`/`CLP02_CD`. This is
  the central ambiguity of the whole demonstration, and it is exactly the collision real payor warehouses
  have.
- **Meaning is in the values** for `CLP02_CD`, `CARC_CD`, `GRP_CD` and `ADJ_TYP_CD` — real code systems,
  no lookup table in the warehouse (`TC-9`).
- **Nothing is misleading.** No column is named the opposite of what it holds, and no name was chosen to
  induce a specific wrong answer. The ambiguity is *underspecification*, which is what real schemas
  suffer from, and it is the harder road `VC-7` deliberately chose.

## The entity set, in prose

**Twenty-one entities across four components**, plus five value sets.

- **Thirteen generated record types** are the domain as the generator created it. Two structural facts
  are built deliberately rather than emerging: one health system absent from a notification cohort whose
  contract terms require notice (`FR1.2`), and several provider tax identifiers rolling up to one parent
  (`FR1.3`). Those two are what the governed path concludes from and the warehouse cannot express.
- **`GenerationRequest`, `GeneratedWorld` and `GeneratorParameters`** make the generation contract
  explicit. `GeneratorParameters` carries `deliberately_differs_from_reference: true` — recording as data
  the difference that `ADR-017` requires, and which is why the per-rate band is a shape check rather
  than an oracle.
- **`GroundTruthManifest` and `DefinitionGroundTruth`** are the correctness oracle. Their independence
  from the path they validate is the property `VC-1` rests on, and it is structural: the emitter's import
  closure reaches neither the warehouse nor the semantic layer.
- **`InjectedViolation`** is the injector's own record — the non-circular oracle that stops the gate
  certifying its own fixture.
- **`WideClaimRow`, `ColumnRegisterEntry`, `WarehouseSchemaDump`** are the deliberately unhelpful table,
  its now-signed-off naming provenance, and the meaning-free dump the ungoverned agent is handed.

**Deviation from the component catalogue, recorded.** `GeneratorParameters` is a new entity not in
`components.md`; `ADR-017` requires the parameter set declared as data and `C4` carries it inside the
manifest, so it needs a name. `GenerationRequest` and `GeneratedWorld` come from `C17`.

## Sources

- `../../../inception/domain-design/components.md` — the four components and their declared entities,
  attributes and ownership; `ADR-003`, `ADR-009`, `ADR-017`.
- `../../../inception/contract-design/contract-summary.md` — `C3` (the wide table, the money-column
  types, the column register and its unreachability), `C4` (the manifest and its completeness check),
  `C5` (violation fixtures), `C17` (`GenerationRequest`, `GeneratedWorld`).
- `../../../inception/units-generation/unit-of-work.md` § U3 — the unit boundary and the
  never-rename prohibition.
- `../../../inception/requirements-analysis/requirements.md` — `FR1.1`–`FR1.8`, `FR2.1`–`FR2.3`, `NFR1`.
- `../../../inception/user-stories/stories.md` — `AC5.1.1`–`AC5.1.6`, `AC6.1.1`–`AC6.1.4`,
  `AC9.1.1`–`AC9.1.2`, `AC9.3.1`–`AC9.3.5`, `AC9.6.1`–`AC9.6.3`, `AC9.7.1`–`AC9.7.3`, `AC7.3.5`.
- `../../../../ideation/feasibility/constraint-register.md` — `DC-1`, `TC-7`, `TC-9`, `VC-1`, `VC-7`.
- `aidlc/spaces/default/memory/team.md` and `project.md` — the naming rule and its single exception, the
  owned-randomness rule, the no-JSON-float rule.
- **The human's `OQ1` answer of 2026-09-24**, which accepted the X12 837/835 plus CMS/NUCC source and
  recorded the `AC6.1.3` sign-off.

## Assumptions & Open Questions

- **A1 — `OQ1` is RESOLVED and `AC6.1.3` is SIGNED OFF** by the human on 2026-09-24, on the X12 837/835
  plus CMS/NUCC source with the `warehouse-local` sentinel for three columns. The specific element per
  column is tabled above. This was the open question `VC-7`'s credibility rested on.
- **A2 — the element citations are from domain knowledge, not from a fetched document.** No X12
  implementation guide was retrieved and parsed during this stage; the mappings above are asserted from
  knowledge of the standard. They are checkable by anyone with a copy of the guides, and the register
  records them so that checking is possible — which is the honest position, and better than implying a
  document was consulted when none was.
- **A3 — the generator's exact cardinalities are not fixed here.** `AC5.1.1` requires a stated minimum
  per entity type sufficient for all six denominators to be non-empty; the reference shape is 4,000
  claims over 5,904 lines. The precise per-entity minima are Code Generation's, bounded by that
  criterion.
- **A4 — `OQ3` remains open**: whether the manifest is committed or regenerated each run. It determines
  whether a stale-oracle read is even possible. `C4`'s completeness check is designed to catch it either
  way, so nothing here blocks on it.
- **A5 — logical types only.** `integer-minor-units`, `decimal-string`, `BIGINT-minor-units` and
  `date` are logical; the concrete Python and DuckDB types are Code Generation's, bound by `C3`.
