# Functional Specification — unit `semantic-layer`

The source of truth for this unit's **workflows** and the **result lifecycle**. The
entity-relationship diagram and rules summary below are *derived* views:
`entities.md` and `rules.md` carry the authoritative YAML.

This unit is where the project's thesis becomes machinery. Six defensible definitions of one
business metric, held as data, compiled deterministically, each producing a number that can
be cited. Everything here is subordinate to one obligation: **the governed answer must be
verifiable against a ground truth the governed path did not produce.**

## What this stage established by execution

Four properties were found by running this project's own code, not by reading its documents.
Each changes the design, and three would otherwise have produced a metric layer that returns
a confident wrong number.

| Finding | Measured | Consequence |
|---|---|---|
| The warehouse holds no row for a front-end rejection | 485 distinct claim identifiers against a true population of 500, at seed 7 | Definition 1 draws its population from the semantic graph (`BR1.5`) |
| A bare `NOT IN` over a nullable coded column drops most of the population | `ADJ_TYP_CD` null on 800 of 1,024 rows; 26 rows returned where 826 is correct | Every exclusion is null-safe (`BR2.4`) |
| `ADJ_TYP_CD = 'D'` means denied, not duplicate | Reading it as duplicate drove definitions 5 and 6 to numerator 0 | Reversal by type code, duplicate by reason code (`BR2.5`) |
| The line's own status code is absent; only the claim's is stored | Adding `CLP02_CD = '4'` to definition 3's numerator inflated it from 191 to 403; the bare column matches 248 rows where only 165 lines are denied at line level | Line denial recovered from the reason code (`BR2.6`) |

**All six definitions then reproduced the independent oracle exactly**, at three world sizes:

| Definition | Grain | Source | 20,000-claim world | Rate | Reference | Δ |
|---|---|---|---|---|---|---|
| 1 `naive_header_with_front_end_rejections` | header | graph | 5087 / 20000 | 25.4% | 25.7% | 0.3 |
| 2 `header_grain_with_duplicates_and_reversals` | header | warehouse | 4338 / 19251 | 22.5% | 22.8% | 0.3 |
| 3 `line_grain_with_patient_responsibility_duplicates_and_reversals` | line | warehouse | 8021 / 39605 | 20.3% | 20.3% | 0.0 |
| 4 `line_grain_excluding_reversals_and_duplicates` | line | warehouse | 5675 / 36087 | 15.7% | 15.8% | 0.1 |
| 5 `first_pass_line_denial_rate` (governed, v4.2) | line | warehouse | 4657 / 36087 | 12.9% | 12.8% | 0.1 |
| 6 `authorization_defect_slice` | line | warehouse | 2789 / 36087 | 7.7% | 7.6% | 0.1 |

Every rate is inside the plus-or-minus-1-point band, the descending order holds, and the
spread is **3.29×** computed from the unrounded rates — 3.30× if computed from the rounded
figures in the table above, which is why the check divides the unrounded values — inside
the confirmed 2.87–4.05 band. Definitions 5 and 6 share the
denominator 36,087, which is what makes the shared-denominator field a fact rather than a
formality.

**These are measurements, not the correctness oracle.** The band checks that the generated
world has the reference world's shape and ordering; the correctness oracle is the exact,
zero-tolerance diff against the ground-truth manifest, which the verification unit owns.

## Workflow 1 — Compute one metric

The governed path's only substantive operation. Steps are ordered and every one is a
requirement.

1. A caller submits a **typed metric request**: a metric named from the seven-member
   enumeration, a version, a time anchor, an optional window, and zero or more enumerated
   filters. No field admits free text (`BR4.2`).
2. The registry resolves the `(name, version)` pair. **An absent version is refused with both
   values named, and nothing is compiled** (`BR1.6`). Serving a neighbouring version would
   make the version field on the result a lie.
3. The registry returns the definition, including its `population_source`, `grain`,
   `numerator_rule`, `exclusions`, and the value sets those cite. The registry constructs no
   query text (`BR1.8`).
4. The compiler reads `population_source` and selects the engine: the warehouse for six
   definitions, the semantic graph for definition 1 (`BR1.5`).
5. The compiler reads `grain` and selects the aggregation — distinct claims for header grain,
   rows for line grain (`BR2.2`).
6. The compiler builds the numerator and denominator predicates from the definition's
   declared value sets. Every exclusion is emitted in its null-safe form (`BR2.4`).
   Reversals test the adjustment type code; duplicates test the reason code (`BR2.5`).
   Line-level denial tests the reason code, never the status column (`BR2.6`).
7. Every value goes into the **parameter sequence**; the text carries placeholders only
   (`BR2.3`). The query carries an explicit `ORDER BY` **unconditionally**, with a key set
   that is a unique key of the result (`BR2.9`). Compiling the same request again produces
   byte-identical text and an identical sequence (`BR2.1`).
8. The executor runs the compiled text with its bound parameters. It constructs no text of its
   own (`BR3.1`). The query returns **integer counts only** (`BR3.2`).
9. The executor resolves the definition's graph path and policy citation through the
   `ontology` unit's traversal.
10. The executor divides in the host language, never in the query (`BR3.2`). **If the
    denominator is zero it does not divide**: it sets the value to undefined with a reason
    (`BR3.3`).
11. The executor assembles the **metric result record**: the selected quantity group, all four
    provenance parts, the compiled-query identifier, and the shared-denominator list
    (`BR3.5`, `BR1.4`). The value is unrounded (`BR3.6`).
12. Any engine or graph failure propagates with its cause and the metric named. **It is never
    converted into an empty population** (`BR3.8`), because that is indistinguishable from the
    one case the undefined is reserved for.

## Workflow 2 — Enumerate the metrics

What the governed model is told the metrics *are*, and the reason it can choose between
confusable neighbours on stated grounds rather than by guessing.

1. The caller requests the descriptor list. No parameters.
2. The surface returns one descriptor per metric — seven, not six (`BR4.4`).
3. Each descriptor carries grain, numerator description, exclusions, time anchor, owner,
   version, confusable neighbours, and whether it returns a ratio or money (`BR4.3`).
4. The descriptor is **derived from the same definition data** the compiler uses. There is no
   second, human-written description that could drift from what the query actually does.

## Workflow 3 — The six-rate comparison

The first minute of the demo, and the only part that needs no credentials.

1. The caller requests all six denial-rate definitions over one generated world.
2. Each is computed through Workflow 1 — **through the metric interface, not by a shortcut**.
   This is what makes the printed figures the same numbers the governed path produces.
3. The six records are ordered descending by unrounded value, with an undefined result
   sorting last rather than as a zero (`BR3.10`). The ordering is a postcondition of the
   set, not a property of how a caller prints it.
4. The output names each definition in domain terms — its grain, and what it includes or
   excludes — rather than by number alone.
5. The spread ratio of highest to lowest is computed and **printed explicitly**, so a reader
   does not have to divide.
6. No model client is constructed and no socket is opened to a model provider on this path.
7. Rounding happens here and only here (`BR3.6`).

Presentation and exit status belong to the runner unit; this unit supplies the records and
the ordering.

## The result lifecycle

A metric result reaches exactly one of three terminal states. The distinction is the point of
the record's existence: a bare number cannot express the middle state at all, and a caller
that cannot tell the middle state from the first will publish a zero.

```mermaid
stateDiagram-v2
    [*] --> Requested
    Requested --> Refused: version not held
    Requested --> Resolved: definition found
    Resolved --> Compiled: text and parameters built
    Compiled --> Executed: counts returned
    Executed --> Defined: denominator greater than zero
    Executed --> Undefined: denominator is zero
    Compiled --> Failed: engine or graph error
    Executed --> Failed: engine or graph error
    Defined --> [*]
    Undefined --> [*]
    Failed --> [*]
    Refused --> [*]
```

Text fallback, in case the diagram does not render: a request is either **Refused** (the
version is not held) or **Resolved**. A resolved request is **Compiled**, then **Executed**.
Execution reaches **Defined** when the denominator is greater than zero, and **Undefined**
when it is zero. Compilation or execution can instead reach **Failed** on an engine or graph
error. Defined, Undefined, Failed and Refused are all terminal.

**Undefined is not Failed, and Failed is never reported as Undefined** (`BR3.3`, `BR3.8`).
Undefined means the question was asked correctly and the population was empty — an honest
answer, and the condition a governed metric layer exists to surface. Failed means the
question could not be asked. Collapsing them would let a broken warehouse look like an empty
one.

## Entity relationships (derived view)

Authoritative source: `entities.md`.

```mermaid
erDiagram
    MetricDefinition ||--o{ TypedMetricRequest : "is named by"
    MetricDefinition }o--o{ NamedValueSet : "cites"
    MetricDefinition ||--|| DefinitionPopulationSource : "declares"
    TypedMetricRequest ||--|| CompiledMetricQuery : "compiles to"
    CompiledMetricQuery ||--|| MetricResultRecord : "produces"
    MetricResultRecord }o--|| GraphPath : "cites"
    MetricResultRecord }o--|| PolicyCitation : "cites"
```

Text fallback: one `MetricDefinition` is named by many `TypedMetricRequest`; definitions and
`NamedValueSet` are many-to-many; each definition has exactly one
`DefinitionPopulationSource`; each request compiles to exactly one `CompiledMetricQuery`,
which produces exactly one `MetricResultRecord`; many records cite one `GraphPath` and one
`PolicyCitation`, both owned by the `ontology` unit.

## Rules summary (derived view)

Authoritative source: `rules.md`. Thirty-four rules: registry `BR1.x` (8), compilation
`BR2.x` (11), execution and record `BR3.x` (10), governed surface `BR4.x` (5).

The seven resting on execution rather than on documents are `BR1.5`, `BR2.2`, `BR2.4`,
`BR2.5`, `BR2.6`, `BR3.2` and `BR3.7`.

## A defect in a frozen contract, surfaced rather than worked around

`C11` declares:

```python
@dataclass(frozen=True, slots=True)
class ResultKind(Enum):
    RATIO = "ratio"
    MONEY = "money"
```

**This parses and then fails at execution.** Executed in this project's venv:
`AttributeError: 'dict' object has no attribute '_member_names'`. A dataclass decorator
cannot be applied to an enumeration.

`ResultKind` in this unit is therefore a **plain enumeration with no decorator**. Everything
`C11` says about the field — that it is the discriminator, that a consumer selects behaviour
from it without inspecting the type, that it survives serialization where a type check does
not — is unaffected and is adopted in full. Only the decorator is dropped.

This is recorded here rather than by editing `C11`, which is frozen. It is also the second
time this project has caught a snippet that parses but does not run, which is why the
recorded practice is to execute a snippet into a namespace rather than merely compile it.

## What this unit does not do

- **It does not verify itself.** The exact diff against the ground-truth manifest, and the
  negative control that proves the diff is not a tautology, belong to the verification unit.
  This unit's job is to produce a record that diff can be run against.
- **It does not render.** Rounding, column widths, the printed spread and the exit status are
  the runner's.
- **It does not call a model.** Nothing on this path constructs a model client.
- **It does not hold the ungoverned query tool.** That is the harnesses unit's, and no module
  here reaches it (`BR4.5`).

## Sources

- `<record>/inception/units-generation/unit-of-work.md` — the `U5` definition: three
  components, the eight-field record, the shape-not-oracle note on the band.
- `<record>/inception/units-generation/unit-of-work-story-map.md` — primary for `US1.1`,
  `US1.2`, `US7.1`; spans `US2.3`, `US3.2`, `US7.3`, `US8.2`, `US9.2`.
- `<record>/inception/user-stories/stories.md` — 49 criteria, including `AC7.1.3`–`AC7.1.8`'s
  worked figures and `AC7.1.9`'s ordering and spread band.
- `<record>/inception/requirements-analysis/requirements.md` — `FR3`, `FR3.1`–`FR3.5`, `FR4`,
  `FR9.4`.
- `<record>/inception/domain-design/components.md` — the three components' behaviour.
- `<record>/inception/contract-design/contract-summary.md` — `C3`, `C9`, `C11`, `C12`.
- `./entities.md` and `./rules.md` — the authoritative entity and rule YAML.
- **Executed on 2026-09-25 in this project's venv**: the generator, eligibility oracle,
  warehouse loader, column register, ontology materialisation, and `duckdb` over the
  generated table at seeds 7, 11 and 3 (500, 2,000 and 20,000 claims). Every figure in the
  two tables above is a measurement from those runs. The `C11` defect was established by
  executing the snippet into a namespace.

## Assumptions & Open Questions

- **Definition 1's graph source is a decision made here, not inherited.** No upstream artifact
  noticed that the warehouse cannot supply it. The alternative is amending the frozen
  warehouse contract to add a claim-header table, which would also change the ungoverned
  harness's trap that `VC-7` depends on. The decision is recorded in `BR1.5` and as a field
  on the definition so it is inspectable rather than buried.
- **`BR2.6`'s recovery rests on a generator invariant**, not on X12: a denied line always
  carries a denial reason code and vice versa. Zero counterexamples at seed 7, but it belongs
  in an assertion, and it is the rule that breaks first and most quietly if generator
  parameters change.
- **`dollars_at_risk` has no worked expected value.** The six rates each have one; the money
  metric does not, in any criterion. Its rules are specified; its verification target is
  owed.
- **`AC7.1.10`'s eight fields describe a ratio result**; the money shape is owed a wording
  amendment, carried from `C11` unchanged.
- **The band is not the oracle**, and nothing in this unit should be read as claiming
  otherwise. The measured agreement above is a shape check. Correctness is the verification
  unit's zero-tolerance diff.
- **`BR2.9` was corrected after review.** It now states the ordering obligation
  unconditionally, matching `contract-summary.md`'s `mandatory_ordering` block and
  `project.md`. The earlier draft scoped it to multi-row queries and called the practice
  satisfied vacuously, which would have permitted a compiler that never emits the clause.
  `BR2.13` adds the negative control the contract names.
