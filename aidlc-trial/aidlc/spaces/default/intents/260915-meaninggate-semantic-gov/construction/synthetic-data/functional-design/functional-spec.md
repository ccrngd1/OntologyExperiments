# Functional Specification — unit `synthetic-data`

Ordered step sequences and lifecycle transitions for the four components of `synthetic-data`. This file is
the **source of truth for workflows and state machines**; its entity-relationship diagram and rules
summary are **derived views** (`entities.md` and `rules.md` carry the authoritative YAML).

The single most important sequencing fact in this unit: **`W1` and `W2` are one pass, not two.** The
manifest is built as the world is built, from facts the generator hands over as it creates them. Splitting
them into "generate, then measure" would make `VC-1`'s zero diff compare the system against itself.

---

## W1 — Generating the world, with the manifest built alongside it

Called by U9 at the start of a run, and by U8 for verification fixtures.

1. Receive a `GenerationRequest` (seed, claim count).
2. Construct the generator's **own** `random.Random` from the seed. Nothing touches the process-global
   stream (`BR1.2`).
3. Load `GeneratorParameters` — the probability ladder, front-end-rejection rate, line-count weights,
   CARC bag, claim count — **as data** (`BR1.9`), with `deliberately_differs_from_reference` set.
4. Open a manifest accumulator. **It is open for the whole of generation** and receives facts as they are
   created; it never reads anything back (`BR2.1`).
5. Generate the reference entities first, in dependency order: health systems, then providers rolling up
   to them (`BR1.6`), then plans, then members, then coverage spans.
6. Generate the policy layer: utilization-management policies, their medical-policy documents, the
   notification cohort **with exactly one member deliberately absent**, the authorization requests for
   every member **except** that one, and contract terms that **do** require notice for the absent one
   (`BR1.5`).
7. For each claim, in a stable order derived from its own identity (`BR1.3`):
   - decide front-end rejection versus adjudication from the parameters (`BR1.11`);
   - generate the claim header and its lines, each line's CARC, adjustment group code, amounts in
     minor units (`BR1.10`), reversal and duplicate flags;
   - **push each eligibility fact to the manifest accumulator as it is decided** — for every one of the
     six definitions, whether this line counts in its numerator and its denominator. The generator knows
     this because it just decided it.
8. Generate the remittance advice records for the adjudicated lines.
9. Assert the world is well-formed: every entity type present at or above its minimum, and none of the six
   denominators zero (`BR1.4`). Fail the run rather than emit a degenerate world.
10. Emit the manifest (see `W2`) and return the `GeneratedWorld` — every collection a tuple, nothing
    mutable (`C17`).

**Step 7's inner push is the whole design.** The alternative — generate the world, then compute the six
numerators by walking it — would be one implementation measuring another, and `VC-1` would still read as a
zero diff while proving far less. Here the manifest's numbers come from the *decisions*, and the semantic
layer's come from *SQL over the flattened table*; those are two genuinely independent routes.

**No wall clock is read at any step.** `generated_at_logical_time` is derived from the seed (`BR2.5`).

---

## W2 — Emitting the manifest

Called at the end of `W1`, from the accumulator `W1` step 4 opened.

1. Close the accumulator. No further facts are accepted.
2. For each of the six definitions, write a `DefinitionGroundTruth`: name, version, numerator,
   denominator, and `unrounded_value` as `repr(numerator / denominator)` — or `null` with an
   `undefined_reason` when the denominator is zero (`BR2.4`).
3. Write the four `FR1.4` values: the governed denial rate (the value of
   `first_pass_line_denial_rate v4.2`), the dollar figure in minor units, the root cause, the accountable
   party (`BR2.3`).
4. Write `generator_parameters`, `counts`, `field_count`, `seed`, `generated_at_logical_time`,
   `schema_version`.
5. Serialize with the pinned settings — `ensure_ascii`, `sort_keys`, fixed separators, `"\n"`, trailing
   newline — and **no JSON float anywhere** (`BR2.4`).

**`field_count` exists so that `AC3.1.1` can bite.** The verifier must fail not only on a non-zero
difference but also when it compared *fewer fields than the manifest carries* — otherwise a verifier that
silently skips a field it cannot parse passes. That check needs the manifest to state its own field count.

**What this workflow must never contain**, stated as a non-step because a prohibition inside an ordered
sequence is otherwise inferred from absence: *there is no step that queries the warehouse, executes SQL,
or calls the semantic layer.* `BR2.1` and `BR2.2`, enforced by an import-graph assertion and a
`sys.modules` check in a fresh subprocess.

---

## W3 — Injecting a violation

Called by U4's tests and U8's negative controls. Never on the demonstration path.

1. Receive a `ViolationShape` and a seed.
2. Run `W1` normally to produce a conformant world.
3. Apply **exactly one** mutation, chosen by shape:
   - `denied_line_without_reason_code` — clear the `carc` on one line that is denied;
   - `patient_responsibility_typed_as_denial` — retype one `PR` line's adjustment group as a denial;
   - `service_date_outside_coverage_span` — move one line's `service_date` outside its member's coverage
     span. **The span is never corrupted; the date moves** (`entities.md`, `CoverageSpanRecord`).
4. Record an `InjectedViolation` naming the shape, the target record and entity, and the logical time
   (`BR3.3`).
5. Return the world **and** that record. The record is the oracle a caller compares the gate's report
   against — never the gate inspecting its own fixture.

**One shape per world, always** (`BR3.2`). A `clean_world` entry point returns step 2's output with no
mutation and an empty injected set: that is the clean control, and without it the gate's acceptance
direction is untested.

---

## W4 — Flattening into the warehouse

Called by U9 after generation.

1. Receive the `GeneratedWorld`.
2. Create **one** table with the seventeen columns of `entities.md`, money columns typed `BIGINT` in minor
   units (`BR4.6`).
3. For each `ClaimLineRecord`, emit one `WideClaimRow`: the line's own fields at line grain, plus its
   parent claim's fields at header grain — including `DNL_FLG`, which collides with line-grain denial by
   design.
4. **Omit** any column for the authorization request, the contract notice term, or the
   tax-identifier-to-parent relation (`BR4.7`). This omission is what makes the graph's conclusion
   unreachable from the table rather than merely awkward to query.
5. Load the rows. Surface any failure with its cause (`BR4.8`).
6. Build the `WarehouseSchemaDump`: table name, column names, column types, row count — and **nothing
   else** (`BR4.2`).

**Step 4 is a deliberate absence and the most fragile thing in this unit.** A later contributor adding a
`AUTH_REQ_ID` column "for completeness" would collapse the demonstration's central contrast into a
query-skill difference, and every existing test would still pass. It is recorded in `BR4.7` and asserted
by a test that the column set contains none of the three.

---

## W5 — Serving the column register

Called by the human sign-off check and by U8's completeness assertion. **Never by the ungoverned harness.**

1. Return one `ColumnRegisterEntry` per warehouse column — seventeen rows, no column absent (`BR4.5`).
2. Each row carries its `naming_convention_source` (the specific X12 element, or
   `warehouse-local, no X12 antecedent`), its `ambiguity_class` from the enumerated set, its grain, its
   coded value system, and `human_signoff_recorded`.

**The register is unreachable from the ungoverned path** (`BR4.3`), enforced by an import-graph assertion
mirroring `AC9.2.1` in reverse plus a scan of the ungoverned prompt. This matters because
`components.md` places the register *inside* `ClaimWarehouse`, whose dependent **is** the ungoverned
harness — so without the assertion the register is in-process reachable from exactly the component that
must not have it.

`human_signoff_recorded` is `true` as of 2026-09-24: the human accepted public X12 837/835 plus CMS and
NUCC documentation as the source and signed off `AC6.1.3`.

---

## State machine — a generation run

```mermaid
stateDiagram-v2
    [*] --> Seeded: W1 receives a GenerationRequest
    Seeded --> Building: own RNG constructed, manifest accumulator open
    Building --> Building: entity generated, facts pushed to the accumulator
    Building --> Degenerate: a denominator would be zero
    Building --> Complete: W2 emits the manifest
    Degenerate --> [*]: run fails loudly
    Complete --> Flattened: W4 loads the wide table
    Complete --> Injected: W3 applies one violation shape
    Flattened --> [*]
    Injected --> [*]
    Complete --> [*]
```

**Text fallback.** A run begins `Seeded`. It moves to `Building` once the generator's own RNG exists and
the manifest accumulator is open, and stays there while entities are generated and their eligibility facts
are pushed across. From `Building` it reaches `Degenerate` if any of the six denominators would be zero —
a terminal failure, because a world whose denominators are empty cannot support the demonstration. Otherwise
it reaches `Complete` when the manifest is emitted. From `Complete` a world may be `Flattened` into the
warehouse, or `Injected` with exactly one violation shape, or simply returned. There is **no transition
from `Complete` back to `Building`**: the manifest is closed and the world is immutable.

**`Degenerate` is a designed state, not an error path bolted on.** `AC5.1.1` was rewritten precisely
because "non-zero cardinality" is satisfied by one of each, which would leave all six denominators
meaningless while the generator reported success.

---

## State machine — a claim's adjudication

```mermaid
stateDiagram-v2
    [*] --> Drawn: claim identity fixed, sub-seed derived
    Drawn --> FrontEndRejected: rejection draw hits
    Drawn --> Adjudicated: rejection draw misses
    Adjudicated --> HeaderDenied: header status is denied
    Adjudicated --> HeaderPaid: header status is paid
    HeaderDenied --> LinesGenerated: lines generated with CARC and group codes
    HeaderPaid --> LinesGenerated: lines generated with CARC and group codes
    FrontEndRejected --> Recorded: no lines adjudicated
    LinesGenerated --> Recorded: eligibility facts pushed per definition
    Recorded --> [*]
```

**Text fallback.** Each claim starts `Drawn` once its identity and sub-seed are fixed. The
front-end-rejection draw sends it to `FrontEndRejected` or `Adjudicated`; those two are **disjoint** and a
claim is never both (`BR1.11`), which is the axiom U4 formalises. An adjudicated claim is `HeaderDenied` or
`HeaderPaid` — a header-grain fact that deliberately coexists with line-grain denial. Both header states
lead to `LinesGenerated`. Every path converges on `Recorded`, at which point the claim's contribution to
each of the six definitions has been pushed to the manifest accumulator.

**A front-end-rejected claim reaches `Recorded` without lines.** That asymmetry is exactly what makes
definition 1 (naive header grain with rejections unioned in) differ from the rest, and it is the reason the
six definitions spread as widely as they do.

---

## Entity-relationship view (derived from `entities.md`)

```mermaid
erDiagram
    MemberRecord ||--o{ CoverageSpanRecord : "covered by"
    PlanRecord ||--o{ MemberRecord : "enrols"
    MemberRecord ||--o{ ClaimRecord : "submits"
    ProviderRecord ||--o{ ClaimRecord : "bills"
    HealthSystemRecord ||--o{ ProviderRecord : "parents"
    ClaimRecord ||--o{ ClaimLineRecord : "contains"
    ClaimLineRecord ||--o{ RemittanceAdviceRecord : "adjudicated by"
    ClaimLineRecord ||--|| WideClaimRow : "flattened into"
    UtilizationManagementPolicyRecord ||--o{ MedicalPolicyDocumentRecord : "documented by"
    UtilizationManagementPolicyRecord ||--o{ NotificationCohortRecord : "notified through"
    NotificationCohortRecord ||--o{ AuthorizationRequestRecord : "answered by"
    HealthSystemRecord ||--o{ ContractTermRecord : "bound by"
    GroundTruthManifest ||--o{ DefinitionGroundTruth : "records"
    WideClaimRow }o--|| ColumnRegisterEntry : "described by"
```

**Text fallback.** A plan enrols members; each member has coverage spans and submits claims; each claim is
billed by a provider, and providers roll up to a parent health system. A claim contains lines; each line is
adjudicated by remittance advice and is flattened into exactly one wide-table row. Separately, a
utilization-management policy is documented by medical-policy documents and notified through a notification
cohort, whose members answer with authorization requests — **except the one deliberately absent member**,
which has none. Health systems are bound by contract terms. The ground-truth manifest records one
per-definition entry each. Every wide-table column is described by one register row.

---

## Rules summary (derived from `rules.md`)

| Group | Component | Rules | What they govern |
|---|---|---|---|
| `BR1.x` | `SyntheticWorldGenerator` | BR1.1–BR1.11 | determinism, owned randomness, the two structural facts, fictional values, sole-data-source, parameters as data, minor units, rejection/denial disjointness |
| `BR2.x` | `GroundTruthManifestEmitter` | BR2.1–BR2.6 | same-pass emission, proven import independence, the four values, no JSON float, logical time, no semantic literals |
| `BR3.x` | `ViolationInjector` | BR3.1–BR3.3 | generated not hand-written, one shape per world, the non-circular oracle |
| `BR4.x` | `ClaimWarehouse` | BR4.1–BR4.8 | one mixed-grain table, no definitions, register unreachability, the naming freeze, the register's completeness, BIGINT money, the three deliberate omissions, error surfacing |

Twenty-eight rules. The authoritative statements are in `rules.md`.

---

## What this unit deliberately does NOT do

| Not here | Where it belongs | Why |
|---|---|---|
| Computing any rate | U5's semantic layer | The manifest records numerators and denominators; division happens in Python at the metric layer, never in SQL |
| Defining what a metric means | U5's registry | This unit records what it generated, not what it signifies |
| Validating the world against shapes | U4's gate | The injector produces invalid worlds; it does not judge them |
| Diffing anything | U8 | This unit produces one side of the diff and must never see the other |
| Any SQL beyond DDL and a parameterised load | U5's compiler, U6's ungoverned tool | Free-form SQL exists in exactly two places, neither of them here |
| Reading the column register on the ungoverned path | nowhere — it is forbidden | `BR4.3`; the register carries the meaning `VC-7` withholds |

---

## Sources

- `../../../inception/domain-design/components.md` — the four components' behaviour blocks, entity
  ownership, and the `ADR-003` direction of the generator-to-emitter edge.
- `../../../inception/contract-design/contract-summary.md` — `C3`, `C4`, `C5`, `C17`.
- `../../../inception/units-generation/unit-of-work.md` § U3 and
  `unit-of-work-story-map.md` — the unit's six primary stories and its intra-unit ordering (generator and
  manifest in one pass, then flattening, then injection).
- `../../../inception/requirements-analysis/requirements.md` — `FR1.1`–`FR1.8`, `FR2.1`–`FR2.3`, `NFR1`.
- `../../../inception/user-stories/stories.md` — `AC3.1.1`, `AC3.1.2`, `AC5.1.1`–`AC5.1.6`,
  `AC6.1.1`–`AC6.1.4`, `AC7.3.5`, `AC9.1.1`–`AC9.1.2`, `AC9.3.*`, `AC9.6.*`, `AC9.7.*`.
- `entities.md` and `rules.md` in this directory — the authoritative blocks the derived views summarise.
- **The human's `OQ1` answer of 2026-09-24** — `W5`'s recorded sign-off.

## Assumptions & Open Questions

- **A1 — the sub-seed derivation function is unspecified** (`BR1.3`). The property is fixed: stable in the
  root seed and the entity's own identity, independent of generation order. The concrete function is Code
  Generation's and must be stable across interpreter runs, which rules out `hash()`.
- **A2 — `W4`'s table name and the warehouse file's location are not decided here.** `C3` names the
  entity; whether the DuckDB file sits in the system temporary directory or inside the repository is
  this unit's Code Generation decision, and `packaging`'s `.gitignore` already excludes it by path either
  way (recorded as `A3` of `packaging`'s infrastructure specification).
- **A3 — the six definitions' eligibility logic is U5's, not this unit's.** `W1` step 7 pushes "whether
  this line counts" per definition, which means the generator must know the six definitions' membership
  rules. That is a genuine coupling: the definitions are authored as data in U5, and this unit consumes
  them to decide what to record. Flagged because it is the one place the strict bottom-up layering bends —
  and it is unavoidable, since a manifest that did not know the definitions could not be their oracle.
- **A4 — `OQ3` is open**: manifest committed or regenerated. `C4`'s completeness check catches a stale
  oracle either way.
- **A5 — the seventeen columns include `WH_ROW_ID`**, the surrogate identifier. `C3` lists sixteen
  attributes plus that identifier; "eighty columns" was never a requirement and `AC6.1.1` fixes no count.
