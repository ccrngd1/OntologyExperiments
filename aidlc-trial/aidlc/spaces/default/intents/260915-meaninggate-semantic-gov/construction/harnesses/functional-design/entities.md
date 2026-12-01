# Entities — unit `harnesses`

This unit owns two components that share no parent, no import and no state:
`UngovernedQueryHarness` and `GovernedToolHarness`. They share exactly one thing — U2's
`ModelClient`, at one model identifier and one temperature (`TC-5`, `AC8.1.3`).

Every entity below is **declared upstream** and reproduced here against that declaration rather
than composed in parallel: `components.md` names the attribute sets, and frozen contract `C16`
fixes the field types. Where this unit needs a concept upstream did not declare, it is marked
`unit-local` and its absence upstream is stated.

```yaml
entities:

  - name: UngovernedAnswer
    description: >
      One iteration of the ungoverned agent's attempt at the canonical question. Produced once per
      model call, never aggregated here: the distribution is U8's DistributionObservation, and a
      single UngovernedAnswer is never the ungoverned result (FR8.8, VC-5, AC2.2.4).
    identifier: ungoverned_answer_identifier
    owned_by: UngovernedQueryHarness
    declared_in: components.md, contract C16
    attributes:
      - name: ungoverned_answer_identifier
        logical_type: string
        required: true
        unique: true
        constraints: >
          Derived deterministically from the run record identifier and the iteration ordinal, so a
          rerun of the same seed produces the same identifiers. Never a freshly minted uuid4 - the
          provider's own request identifier is the anti-replay evidence (AC2.2.2), and a locally
          minted value would satisfy a naive uniqueness check while one response was reused.
      - name: iteration_identifier
        logical_type: string
        required: true
        references: RunIteration.iteration_identifier
        constraints: The join back to U2's record; this unit does not own the record's format.
      - name: answer_text
        logical_type: string
        required: true
        constraints: >
          The model's verbatim prose. Never edited, never truncated, never normalised. It is the
          primary evidence for a reader who disbelieves the extracted figures.
      - name: extracted_rate
        logical_type: decimal or absent
        required: false
        min: 0
        max: 100
        constraints: >
          A percentage. ABSENT is a first-class outcome, not a failure: a call that succeeded and
          answered without stating a parseable rate is recorded ANSWERED with this attribute absent
          (BR2.5). IN-PROCESS ONLY, AND IT REACHES NO FILE. RunIteration carries answer_value - the
          verbatim prose - and no numeric field at all, and its serializer whitelists fields, so a
          field nobody declared cannot reach the record. The verification unit therefore recovers this
          figure by calling U2's single extraction function over answer_value (BR2.11) rather than
          reading it. Extraction is deterministic over the same prose, so this is one figure recovered
          twice, not two measurements that happen to agree.
      - name: extracted_dollar_figure
        logical_type: integer, minor units
        required: false
        constraints: >
          Minor units, never a float. In-process only, on the same terms and by the same route as
          extracted_rate: the record has no field for it either.
      - name: root_cause_statement
        logical_type: string or absent
        required: false
        constraints: >
          What the agent blamed, in its own words. Absent where it offered none. Never inferred,
          never summarised by this unit - inferring it would put this unit's judgement inside the
          measurement.
      - name: authored_query_text
        logical_type: string
        required: true
        constraints: >
          The SQL the model wrote, kept whether or not it ran and whether or not it was valid. This
          is the only place in the system where model-authored query text is retained, and it is
          what makes VC-7's claim auditable: a reader can see the agent reasoning about a genuinely
          ambiguous schema rather than falling into a trap. An iteration whose query failed to
          execute still records the text it attempted.
    entity_constraints:
      - Exactly one UngovernedAnswer per recorded RunIteration of harness kind ungoverned.
      - >
        No attribute of this entity is ever read by a governed, semantic, ontology, graph or
        verification module. The runner is the only permitted importer (ADR-011), and the verification
        unit reads the run record rather than this entity. That is exactly why the extracted figures
        need U2's shared extraction function (BR2.11): the verification unit is the only unit permitted
        to compute the distribution, may not import this harness (AC9.2.1), and the record carries no
        numeric field - so without one shared extractor there is no route at all from the figure this
        unit measured to the unit that must count it.

  - name: GovernedAnswer
    description: >
      One of the three governed runs per invocation (FR8.2), each a distinct model call. Three exist
      so the claim set can be compared for identity across runs; identity itself is asserted in U8.
    identifier: governed_answer_identifier
    owned_by: GovernedToolHarness
    declared_in: components.md, contract C16
    attributes:
      - name: governed_answer_identifier
        logical_type: string
        required: true
        unique: true
      - name: iteration_identifier
        logical_type: string
        required: true
        references: RunIteration.iteration_identifier
      - name: prose
        logical_type: string
        required: true
        constraints: >
          Every numeric, percentage and currency token in it is immediately followed by a reference
          marker (AC2.3.3). The harness does not merely hope for this: it is checked before the
          answer is returned, and a violation is a fatal error rather than a warning (BR5.1).
      - name: claim_set
        logical_type: ordered collection of GovernedClaim
        required: true
        min: 1
        constraints: >
          Ordered by first appearance of the claim's marker in the prose, which makes the ordering a
          total order over a unique key and lets U8 compare two runs' claim sets without sorting.
      - name: reference_block_entries
        logical_type: ordered collection of string
        required: true
        constraints: >
          One rendered entry per claim, in marker order. Derived from claim_set, never authored
          separately - two sources for the same reference would let the block and the claims drift.
      - name: prose_rendering_digest
        logical_type: string
        required: true
        constraints: >
          A digest over the rendered prose and its reference block. Lets U8 assert run-to-run
          identity of the governed answer without diffing text (VC-2), and makes a difference
          impossible to overlook.
    entity_constraints:
      - Exactly three GovernedAnswer instances per full run (FR8.2).
      - Every marker appearing in prose resolves to exactly one member of claim_set, and vice versa.

  - name: GovernedClaim
    description: >
      One claim with all four VC-6 parts attached individually. VC-6 is satisfied per claim, not per
      answer - which is why every part lives here rather than on GovernedAnswer.
    identifier: governed_claim_identifier
    owned_by: GovernedToolHarness
    declared_in: components.md, contract C16
    attributes:
      - name: governed_claim_identifier
        logical_type: string
        required: true
        unique: true
      - name: governed_answer_identifier
        logical_type: string
        required: true
        references: GovernedAnswer.governed_answer_identifier
      - name: claim_text
        logical_type: string
        required: true
      - name: reference_marker
        logical_type: string
        required: true
        unique: true
        constraints: Unique within one GovernedAnswer. The per-claim footnote marker of FR9.5.
      - name: metric_version
        logical_type: string
        required: true
        constraints: >
          Read off U5's MetricResultRecord, never composed here. The same applies to the three
          attributes below: this unit reports provenance, it does not manufacture it.
      - name: graph_path_identifier
        logical_type: string
        required: true
      - name: policy_citation_identifier
        logical_type: string
        required: true
      - name: lineage_identifier
        logical_type: string
        required: true
    entity_constraints:
      - >
        All four provenance attributes are required on every claim. A claim that cannot resolve all
        four is not emitted with blanks - the run fails (BR5.4). A blank provenance field is worse
        than a missing claim, because it looks like provenance.

  - name: GovernedToolDescriptor
    description: >
      One entry in the governed tool surface, and the source of the reader-visible tool line that
      AC8.1.5 requires. It exists so the surface can be enumerated and asserted rather than
      described.
    identifier: tool_name
    owned_by: GovernedToolHarness
    declared_in: components.md, contract C16
    attributes:
      - name: tool_name
        logical_type: string
        required: true
        unique: true
        allowed_values: [list_metrics, query_metric, traverse_graph, search_policy]
        constraints: >
          The set is closed. query_metric, traverse_graph and search_policy are the names the
          approved mockup renders on the tool line a reader compares the output against;
          list_metrics comes from frozen contract C12. Recorded as a reconciliation in the
          assumptions section of functional-spec.md.
      - name: enumerated_parameter_types
        logical_type: ordered collection of string
        required: true
        constraints: >
          Each names an Enum subclass, a Literal, or a dataclass composed only of those. No entry
          names str (AC9.2.3, AC8.2.1).
      - name: backing_component_name
        logical_type: string
        required: true
        allowed_values:
          [MetricDefinitionRegistry, MetricQueryExecutor, SemanticGraphTraversal]
        constraints: >
          Every governed tool is backed by a governed component. No tool is backed by the warehouse
          directly, which is what keeps the governed path from reaching around the semantic layer.
      - name: returns
        logical_type: string
        required: true

  - name: UngovernedToolDescriptor
    description: >
      unit-local. The ungoverned side of the same enumeration, so AC8.1.1's "exactly one general
      query tool plus a schema dump" is a counted fact rather than a reading of the source, and so
      AC8.1.5's two opening lines are generated from one shape on both sides rather than written
      twice.
    identifier: tool_name
    owned_by: UngovernedQueryHarness
    declared_in: >
      NOT declared upstream. components.md declares GovernedToolDescriptor and gives the ungoverned
      harness no equivalent, so its tool surface had no enumerable form. Recorded as a unit-local
      addition rather than presented as planned.
    attributes:
      - name: tool_name
        logical_type: string
        required: true
        unique: true
        allowed_values: [run_query, describe_schema]
        constraints: >
          Exactly these two, and the count is asserted (AC8.1.1). run_query is the one general
          query tool; describe_schema is the schema dump.
      - name: accepts_free_text
        logical_type: boolean
        required: true
        constraints: >
          True for run_query. This is the one place in the system where that is legitimate, and
          stating it as data rather than as an exemption keeps the governed scan's allowlist honest.
      - name: returns
        logical_type: string
        required: true

  - name: HarnessCapabilityLine
    description: >
      unit-local. The one-line statement of what a harness had: its tools and the definitions
      available to it. AC8.1.5 makes this pair of lines the experiment for a reader who never opens
      the source, so it is an entity rather than a format string - it is generated from the two tool
      descriptor sets, which is what makes the two lines differ in exactly the way the experiment
      intends rather than in the way a writer remembered.
    identifier: harness_kind
    owned_by: both harnesses, rendered by U9
    declared_in: >
      NOT declared upstream. components.md and C16 give no entity for AC8.1.5's opening lines, and
      TerminalCapabilityProfile in C16 is U9's terminal-capability concept, unrelated. Recorded as a
      unit-local addition.
    attributes:
      - name: harness_kind
        logical_type: enumeration
        required: true
        allowed_values: [ungoverned, governed]
      - name: model_identifier
        logical_type: string
        required: true
        constraints: Identical across both instances (TC-5, AC8.1.3) - asserted, not assumed.
      - name: temperature
        logical_type: decimal
        required: true
        constraints: Identical across both instances (TC-5, AC8.1.3).
      - name: tool_names
        logical_type: ordered collection of string
        required: true
      - name: definitions_available
        logical_type: string
        required: true
        constraints: >
          For the ungoverned harness this states that no metric definitions, semantic layer,
          ontology or graph were reachable. For the governed harness it names the semantic layer and
          the count of metric definitions. The two values differ; the model and temperature values
          do not.

relationships:
  - from: UngovernedAnswer
    to: RunIteration
    cardinality: one-to-one
    direction: UngovernedAnswer references RunIteration
    note: U2 owns RunIteration. This unit appends through the store and never writes the format.
  - from: GovernedAnswer
    to: RunIteration
    cardinality: one-to-one
    direction: GovernedAnswer references RunIteration
  - from: GovernedClaim
    to: GovernedAnswer
    cardinality: many-to-one
    direction: GovernedClaim references GovernedAnswer
  - from: GovernedClaim
    to: MetricResultRecord
    cardinality: many-to-one
    direction: each numeric GovernedClaim resolves to one MetricResultRecord
    note: >
      Owned by U5's MetricQueryExecutor. This is where all four provenance values come from, and
      the direction matters: the claim reads the record, the record never knows about the claim.
  - from: GovernedToolDescriptor
    to: GovernedToolHarness
    cardinality: many-to-one
    direction: the harness exposes its descriptors
  - from: UngovernedToolDescriptor
    to: UngovernedQueryHarness
    cardinality: many-to-one
    direction: the harness exposes its descriptors
    note: >
      Declared after review iteration 1, which found the diagram carried this edge while the YAML did
      not. The YAML is the source of truth, so the omission was here rather than in the diagram.
  - from: HarnessCapabilityLine
    to: GovernedToolDescriptor
    cardinality: one-to-many
    direction: the governed line is generated from the governed descriptor set
  - from: HarnessCapabilityLine
    to: UngovernedToolDescriptor
    cardinality: one-to-many
    direction: the ungoverned line is generated from the ungoverned descriptor set
```

## The entity set in plain terms

Four entities are **declared upstream and reproduced unchanged**: `UngovernedAnswer`,
`GovernedAnswer`, `GovernedClaim` and `GovernedToolDescriptor`. Their attribute sets come from
`components.md` and their field types from frozen contract `C16`. Nothing here renames, widens or
re-shapes them.

Two are **unit-local additions**, each because an acceptance criterion needs an enumerable shape
that upstream did not declare:

- `UngovernedToolDescriptor` exists so `AC8.1.1`'s "exactly one general query tool plus a schema
  dump" can be **counted**. Upstream declared the governed tool surface as data and left the
  ungoverned surface as prose, which would have made the asymmetry a code-review claim on one side
  and a checked fact on the other.
- `HarnessCapabilityLine` exists because `AC8.1.5` makes the two opening lines the experiment for a
  reader who never opens the source. Generating both from the two descriptor sets is what makes them
  "differ in exactly the way the experiment intends"; writing them as two prose strings would let
  them drift from the surfaces they describe.

**What this unit deliberately does not model.** The distribution and its statistics
(`DistributionObservation`) are U8's, computed there and handed to U9 — frozen contract `C16` says
so explicitly, and warns that two implementations of `AC2.2.7`'s denominator could diverge. The run
record's format is U2's. This unit produces one answer per model call and appends it; it counts
nothing and renders nothing.

## Sources

- `<record>/inception/domain-design/components.md` — the `UngovernedQueryHarness` and
  `GovernedToolHarness` declarations, their `entities:` blocks, and the `RunRecordStore` declaration
  this unit appends through.
- `<record>/inception/contract-design/contract-summary.md` — `C12` (the governed tool protocol and
  its forbidden parameter shapes), `C13` (the governed harness entry point), `C16` (the frozen field
  types for all four declared entities), and the `DistributionObservation` declaration that places
  the statistics in U8.
- `<record>/inception/user-stories/stories.md` — `AC2.2.1`–`AC2.2.8`, `AC2.3.1`–`AC2.3.4`,
  `AC3.5.1`–`AC3.5.5`, `AC4.3.1`–`AC4.3.4`,
  `AC8.1.1`–`AC8.1.5`, `AC8.2.1`–`AC8.2.3`, `AC9.2.1`–`AC9.2.4`.
- `<record>/inception/requirements-analysis/requirements.md` — `FR7.1`–`FR7.5`, `FR8.2`–`FR8.5`,
  `FR8.8`, `FR9.5`.
- `<record>/inception/refined-mockups/mockups.md` § 7 — the reader-visible tool line whose names
  `GovernedToolDescriptor.tool_name` reconciles against `C12`.
- `./functional-design-questions.md` — the four confirmed answers, in particular `Q3` (the
  absent-rate outcome) and `Q4` (the canonical question's wording).
- **Read from the built source, not assumed**: `meaninggate/foundations/run_record.py`
  (`OutcomeKind` has exactly `ANSWERED` and `ERROR`; `RunIteration`'s field set),
  `meaninggate/foundations/model_client.py` (`ModelClient.invoke_and_record`,
  `MissingProviderRequestIdentifier`), `meaninggate/synthetic_data/warehouse.py`
  (`open_confined_connection`, `schema_dump`, the seventeen-column register).

## Assumptions & Open Questions

- **`OQ4` is resolved as of this stage** — no replay cache is inside this boundary — so `AC2.2.8` is
  void and no entity here models a cache. Two disclosures the reviewer was right to require:
  - **The cache's boundary was already pre-assigned elsewhere.** `components.md` places it on U2's
    `RunRecordStore` and explicitly never on `ModelClient`, so it was never inside U6 to begin with.
    `Q1` asked whether it was "inside this unit's boundary", which invited a broader answer than the
    question's own subject; the human's answer is authoritative and stands, but what it voided is a
    criterion assigned to **another unit's component**, and that is what is recorded.
  - **Frozen `C6` carries a now-dead `cache_policy` block** with its own `checkable_form`. That block
    belongs to U2 and U8. A reader of `C6` who does not know `OQ4` was resolved will implement it.
  Upstream artifacts still carrying conditional wording: `personas.md`, `stories.md`, `mockups.md`,
  `components.md` and `contract-summary.md` (`C6`). All are approved and none is edited here.
- **`extracted_rate` never reaches a file, and review iteration 1 corrected this entry.** It
  previously claimed the persisted form was a decimal string handed to U2's record. There is no such
  field: `RunIteration` carries `answer_value`, `outcome_kind`, `retry_attempts`, `error_class`,
  `authored_query_text` and the call metadata, and nothing numeric. The project rule against persisted
  floats is therefore satisfied trivially here rather than by a conversion. `BR2.11` supplies the real
  route: one extraction function in U2, called by this unit when recording and by the verification unit
  when reading.
- **`DistributionObservation` cannot currently express the `Q3` decision.** It has
  `successful_run_count` and `error_outcome_count` and no count of runs that answered without
  stating a rate. Under `Q3`, the statistics are computed over rate-bearing runs only, so
  `AC2.2.7`'s "number of successful runs the statistics were computed over" is not
  `20 − error_outcome_count`. **This is an obligation on U8**, recorded here rather than resolved
  here, because `C16` is frozen and this unit does not own that entity. U6's part is to make the
  distinction recordable: `ANSWERED` with `extracted_rate` absent.
- **`AC9.2.3`'s scope is settled by `Q2` and the check is owed by U8**, which owns the structural
  scans. U6 supplies the allowlist as data — exactly one orchestration entry point — rather than
  leaving it to the scan's author to discover.
