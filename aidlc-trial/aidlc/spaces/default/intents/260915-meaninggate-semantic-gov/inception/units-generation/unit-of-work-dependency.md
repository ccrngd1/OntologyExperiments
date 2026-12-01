# Unit Dependency Topology — MeaningGate

This artifact describes **topology only** — what can depend on what. It deliberately does not pick a
recommended build order and does not identify a critical path. Those are economic decisions taken at
Delivery Planning, using this graph as input. Where the confirmed bottom-up sequencing declines an
option this graph permits, that is recorded below as a *forgone opportunity* rather than removed from the
graph, so Delivery Planning sees the options it is choosing between.

## One correction to the approved plan

The plan approved at this stage's gate listed U6 `harnesses` as depending on U2, U3 and U5. It also
depends on **U4 `ontology`**: `GovernedToolHarness` depends on `SemanticGraphTraversal`, which U4 owns.
This is a fact read off `../domain-design/components.md`, not a change of boundary — no unit moved and no
component was reassigned. The edge is included below.

## Edge block

```yaml
units:
  - name: packaging
    kind: packaging
    depends_on: []
  - name: foundations
    kind: library
    depends_on: [packaging]
  - name: synthetic-data
    kind: library
    depends_on: [packaging]
  - name: ontology
    kind: library
    depends_on: [packaging, synthetic-data]
  - name: semantic-layer
    kind: library
    depends_on: [packaging, synthetic-data, ontology]
  - name: harnesses
    kind: library
    depends_on: [packaging, foundations, synthetic-data, ontology, semantic-layer]
  - name: refusal-evaluation
    kind: library
    depends_on: [packaging, harnesses]
  - name: verification
    kind: library
    depends_on: [packaging, foundations, synthetic-data, ontology, semantic-layer, refusal-evaluation]
  - name: runner
    kind: library
    depends_on: [packaging, foundations, synthetic-data, semantic-layer, harnesses, refusal-evaluation, verification]
```

Nine units, nine names, twenty-seven edges, cycle-free — verified by parsing this block rather than by
reading it. Every name in a `depends_on` list is a declared unit and no unit depends on itself. The graph
is a single chain of eight depths with one fork: `foundations` and `synthetic-data` both sit at depth 1
and are the only two units at the same depth.

**Every unit declares `packaging`**, including the six that reach it transitively. An earlier draft listed
only `foundations` and `synthetic-data` as its dependents, which was inconsistent: U4 through U9 each
consume `requirements.txt` and `pyproject.toml` directly, and the stated rule for keeping redundant edges
is that each one is a named integration surface. Nothing was unbuildable — transitive reach to `packaging`
was intact from everywhere — but downstream tooling reads this block, not the prose around it.

Eighteen of those twenty-seven edges are transitively implied — `verification` reaches `semantic-layer`
through `refusal-evaluation` and `harnesses`, for instance — so the transitive reduction is exactly nine
edges, one per step of the chain. They are listed anyway because each is a **real integration point**
where one unit reads a named artifact or calls a named surface of another. A reduction would hide
integration surfaces that Contract Design has to specify.

The derivation rule, stated precisely, because "derived from the component-level edges" is not quite true
of every edge:

1. **Component-derived (the majority).** `../domain-design/components.md`'s 33 component edges project
   onto 16 distinct cross-unit pairs, and every one of those 16 appears here.
2. **Plus the transitive reach of `packaging`**, which has no component edges at all — it delivers files,
   not modules.
3. **Plus three edges with no component edge behind them**, each declared rather than derived:
   - `semantic-layer` → `synthetic-data`. `MetricQueryExecutor`'s warehouse access is modelled in
     `components.md` as an `external_dependencies` entry (the undecided query engine), not as a
     `depends_on` edge to `ClaimWarehouse`. The edge is right in substance — assumption A1 calls it the
     busiest edge in the graph — but the *kind* of contract differs and Contract Design needs to know:
     this is a **schema-and-engine contract, not a module call**.
   - `verification` → `refusal-evaluation` and `runner` → `refusal-evaluation`, both created by the R-01
     resolution. See A2 and A3.

## Diagram

```mermaid
graph TD
    U1[U1 packaging]
    U2[U2 foundations]
    U3[U3 synthetic-data]
    U4[U4 ontology]
    U5[U5 semantic-layer]
    U6[U6 harnesses]
    U7[U7 refusal-evaluation]
    U8[U8 verification]
    U9[U9 runner]
    U1 --> U2
    U1 --> U3
    U1 --> U4
    U1 --> U5
    U1 --> U6
    U1 --> U7
    U1 --> U8
    U1 --> U9
    U3 --> U4
    U3 --> U5
    U4 --> U5
    U2 --> U6
    U3 --> U6
    U4 --> U6
    U5 --> U6
    U6 --> U7
    U2 --> U8
    U3 --> U8
    U4 --> U8
    U5 --> U8
    U7 --> U8
    U2 --> U9
    U3 --> U9
    U5 --> U9
    U6 --> U9
    U7 --> U9
    U8 --> U9
```

**Text fallback.** An arrow reads "is depended on by". `packaging` is depended on by **every other unit**.
`synthetic-data` is depended on by `ontology`, `semantic-layer`, `harnesses`,
`verification` and `runner`. `ontology` is depended on by `semantic-layer`, `harnesses` and
`verification`. `semantic-layer` is depended on by `harnesses`, `verification` and `runner`.
`foundations` is depended on by `harnesses`, `verification` and `runner`. `harnesses` is depended on by
`refusal-evaluation` and `runner`. `refusal-evaluation` is depended on by `verification` and `runner`.
`verification` is depended on by `runner`. `runner` is depended on by nothing — it is the single sink.
`packaging` depends on nothing — it is the single source.

## Integration points

Each row is a surface Contract Design has to specify. The unit on the left owns the contract.

**Two rows were missing from an earlier version of this table** and were caught at Contract Design: the
`U6 → U9` surface carrying the two answers, and the `U3 → U9` run invocation. Both edges are declared in
the block above and drawn in the diagram, so the omission was in this table alone — but because Contract
Design derives its contract inventory from this table, the gap propagated and the most provenance-critical
payload in the demo was briefly left without a contract. They are rows 11 and 12 below.

| Owner | Consumer(s) | Surface | Shape |
|---|---|---|---|
| U1 `packaging` | all eight | `requirements.txt`, `pyproject.toml` | Exact pins; `ruff`/`mypy`/`pytest` configuration. Shared data (files on disk), not an API. Includes the lint/type exclusion protecting the reference implementation at **both** its pre- and post-rename paths until U8's pin lands. |
| U2 `foundations` | U6, U8, U9 | Run-record append and read | Per-iteration answer, run identifier, model, temperature, and an **error outcome** for a failed call. Append-only; a failed call is never dropped or silently retried away. |
| U2 `foundations` | U6 | Model call | Single client, single configuration. `TC-5`'s identical model and temperature is enforced *here*, which is the whole reason this unit exists. Fatal versus retryable classification is part of the contract. |
| U2 `foundations` | U9 | Output vocabulary | `PASS`, `FAIL`, `REPORTED`, `SKIPPED` as fixed-width words; two table styles; histogram; wrapping at 80 columns; colour and terminal detection. |
| U3 `synthetic-data` | U5 (engine-mediated), U6, U9 | The warehouse table | One wide table, mixed grain, deliberately cryptic names. **The schema is the contract** — and it is a contract that must not be clarified (`VC-7`). **Corrected 2026-09-22:** this row previously read "U4, U5, U6, U8, U9" and "Eighty columns". `ClaimWarehouse` has two component-level dependents — `UngovernedQueryHarness` (U6) and `DemonstrationRunner` (U9) — plus U5 through `MetricQueryExecutor`'s engine entry; U4 consumes the generated world and U8 the manifest, so neither reads the table. And no requirement fixes a column count: `AC6.1.1` requires one wide table with both grains and at least one value-determined column. See `../contract-design/contract-summary.md` `C3`. |
| U3 `synthetic-data` | U8 | Ground-truth manifest | The oracle for `VC-1`'s zero diff. Emitted in the generative pass. U8 reads it; **no unit on the governed path may reach the emitter**, enforced by import-graph assertion (`US9.1`). |
| U3 `synthetic-data` | U4 | Violation fixtures | Three violation shapes, independently addressable, plus one clean control. U4's gate is tested against each separately. |
| U4 `ontology` | U5, U6 | Graph traversal | Path results including the inference from absence. Enumerated queries, not free text. |
| U4 `ontology` | U8 | Gate outcome | **Three** distinguishable outcomes: conformant; non-conformant with violations; validation error with cause. U8 must be able to tell the third from the second — a gate that "fails" because its shapes would not parse proves nothing. |
| U5 `semantic-layer` | U6, U8, U9 | Metric record | Numerator, denominator, explicit undefined for an empty population, metric version, lineage identifier, policy citation, graph path. Unrounded. Satisfies `VC-6` structurally. |
| U5 `semantic-layer` | U6 | Governed tool surface | Enumerated parameter types only. **No signature accepts a free-text query, an SQL fragment, or an arbitrary predicate** (`TC-8`). |
| U6 `harnesses` | U7 | Governed harness invocation | `AC3.5.4` only — the other evaluation criteria need no harness. Reached **only** from U7's separate opt-in, marker-gated scoring command, never from the default run: `FR9.3` fixes the default at twenty-three model calls and scoring 45–55 questions would take it to roughly 68–78. |
| U6 `harnesses` | U9 | **The two answers** | `UngovernedAnswer` and `GovernedAnswer` with its `GovernedClaim` set. Each claim carries all four `VC-6` parts individually plus `FR9.5`'s per-claim footnote marker, so provenance is per claim rather than per answer. `ADR-011` makes `DemonstrationRunner` the single permitted importer of `UngovernedQueryHarness`, so this is the one sanctioned crossing of that boundary. Contract `C16`. |
| U3 `synthetic-data` | U9 | Run invocation | `RunInvocation` (seed, claim count) in, generated world out. Deterministic from the seed: two runs with the same invocation produce byte-identical world and manifest (`TC-7`, `AC5.1.5`). Contract `C17`. |
| U7 `refusal-evaluation` | U8, U9 | Scored-result artifact | Per-question expectation, observed behaviour, refusal verdict, the single correctness-scored entry, **and a run identifier and date**. **This artifact is the resolution of finding R-01** and did not exist before this stage. Both consumers must handle its **absence**: U8 reports `SKIPPED`, U9 states that no evaluation run is recorded. It is absent in a clean clone by design, since producing it needs credentials. |
| U8 `verification` | U9 | Check results | Per-check token and expected/observed values; the distribution report; the failed-check count. U9 turns these into exit status and output — it never re-derives a verdict. |

## Parallel development opportunities

Sets of units with no dependency between them, so multiple valid topological orderings exist.

1. **`foundations` ‖ `synthetic-data`** — both depend only on `packaging` and on nothing else. Fully
   independent; no shared surface at all.
2. **`ontology` ‖ `foundations`** — `ontology` needs only `synthetic-data`; `foundations` needs only
   `packaging`. Independent of each other throughout.
3. **`semantic-layer` ‖ `foundations`** — same reasoning; `semantic-layer` never touches `foundations`.
4. **Within U8: `ReferenceDenialRateSpike` ‖ everything from U2 onward.** This component has an empty
   dependency list. Its work — pinning the reference spike's six figures, their ordering, the spread
   ratio and the stdout digest — is unblocked the moment `packaging` exists, even though it sits in the
   last-but-one unit.
5. **Within U7: authoring ‖ `harnesses`.** `AC3.5.1` to `AC3.5.3` are properties of the authored
   question set and need no harness, no model and no credentials. Only `AC3.5.4` requires U6.

Opportunity 4 deserves emphasis because it cuts against the topology, and it is **a constraint rather
than an opportunity**. The unit-level graph is coarser than the component-level graph, and here the
coarsening hides something binding: `AC9.5.1` requires the pin's commit to be **an ancestor of every
commit that modifies the reference implementation**. That is a property of the repository history, not a
preference — so the pin's early position is not something Delivery Planning can trade away on economic
grounds, and stating it as advice would understate it. Two further criteria tighten it: `AC9.5.4` exempts
exactly two modifications from the freeze (the rename to an importable name under `FR12.1`, and the
comment `AC9.5.3` requires), and both are commits that modify the file, so both must follow the pin.
`AC9.5.5` confirms the pin needs neither, since the file is never imported and the check runs it as a
subprocess by path.

Reading the unit DAG alone would place that pin behind seven other units. It has no such dependency, and
U1's lint and type configuration must exclude the file — at both its pre- and post-rename paths — until
the pin lands.

## Forgone opportunities

Recorded because the confirmed sequencing declines options this graph permits, and the reason should not
have to be rediscovered.

- **Every parallel opportunity above is forgone by sequencing, not by structure.** The scope document
  confirms a strictly bottom-up build order, and the team affirmed **no walking-skeleton ceremony** — the
  active scope file declares `skeleton: on` and the human resolved that conflict against it, on the
  grounds that nothing before the two harnesses is showable and that an early thin slice through the
  riskiest end was offered and declined. Reversing the sequencing to exploit parallelism would undo an
  approved decision.
- **There is also no second person to parallelise onto.** The team is one operator (`OC-3`), so these
  opportunities are real in the graph and currently unusable in practice. They are recorded because that
  could change, and because a topology that hides them would misdescribe the system.
- **Opportunity 4 is not among the forgone ones**, because it is not an economic option to decline:
  `AC9.5.1` makes the pin's commit an ancestor of every commit modifying the reference implementation, so
  its position is fixed by a confirmed acceptance criterion rather than chosen by sequencing. It is listed
  under parallel opportunities because that is where the graph-versus-criterion mismatch is visible, not
  because it is a recommendation.

## Assumptions & Open Questions

- **A1 — RESOLVED at Contract Design: the engine on the `synthetic-data` → `semantic-layer` edge is
  DuckDB 1.5.5**, embedded and file-backed, accessed over Python DB-API 2.0. The four stories that gated on
  the decision are unblocked. See `../contract-design/contract-summary.md` `C3` and its cross-cutting
  query rules.

  **Correction to an earlier version of this entry.** A previous draft cited contract `C5` — which is the
  violation-fixtures contract, not an engine contract — and credited it with "the asymmetric error policy
  and the empty-population behaviour discovered by executing the engine rather than by reading about it".
  No execution had taken place: the package was not installed and no virtual environment existed. The
  engine has since actually been exercised, and what execution found is recorded in `C3`. Two of those
  findings change the contract rather than merely describing it: row ordering without an explicit
  `ORDER BY` is unstable, and division by zero returns `inf` instead of raising.

  This edge is also **not** the busiest in the graph, as that earlier draft implied. `ClaimWarehouse` has
  two component-level dependents (`UngovernedQueryHarness` in U6 and `DemonstrationRunner` in U9) plus U5
  through `MetricQueryExecutor`'s engine entry — three consumer units, not five. See `C3`'s corrected
  consumer list.
- **A2 — U8's edge to U7 is new**, created by resolving R-01. It is **one of the three declared edges**
  that do not appear in `../domain-design/components.md` — the others being `runner` →
  `refusal-evaluation` and `semantic-layer` → `synthetic-data` — and the eight `packaging` edges have no
  component edge behind them either, since that unit delivers files rather than modules. See rule items 2
  and 3 above.
- **A3 — U9's edge to U7 is also new**, and the scored results render **inside the existing `VERIFICATION`
  section**. An earlier draft made them an eighth section, which would have failed `AC4.1.7` (whose
  pass/fail condition is the seven headings in order), `FR9.2` (which enumerates those seven) and
  `interaction-spec.md` (which types the header as one of seven literals). Folding them in needs no new
  literal and no amendment to three confirmed artifacts. The subsection's layout belongs to Functional
  Design.
- **A4 — The edge list is not transitively reduced**, by choice. Eighteen of the twenty-seven edges are
  transitively implied; the transitive reduction is exactly nine edges, one per unit-to-unit step of the
  chain. Any downstream tool computing a fan-out from this block should treat it as a dependency graph and
  not assume minimality. The redundancy is deliberate — each redundant edge is a named integration surface
  in the table above, and a reduced graph would leave Contract Design with nothing to specify for them.
- **A5 — Nothing enforces `DC-1`.** No edge in this graph carries a check that real protected health
  information has not entered the repository; all three enforcement mechanisms were declined. The
  constraint holds on discipline.

## Sources

- `../domain-design/components.md` — the component-level edges **sixteen of the twenty-seven** unit edges
  here are derived from, including the `GovernedToolHarness` → `SemanticGraphTraversal` edge that corrects
  the approved plan. The remaining eleven are the eight `packaging` edges and the three declared edges of
  rule item 3; none of those is component-derived.
- `../domain-design/decisions.md`
- `../requirements-analysis/requirements.md`
- `../user-stories/stories.md` — `AC3.5.1`–`AC3.5.4`, `US9.1`, `US9.2`, `US9.3`, `US9.5`.
- `../refined-mockups/interaction-spec.md` — the seven specified output sections.
- `../../ideation/scope-definition/scope-document.md` — the confirmed strictly-bottom-up build order.
- `../../ideation/feasibility/constraint-register.md` — `TC-5`, `TC-8`, `VC-1`, `VC-6`, `VC-7`, `OC-3`,
  `DC-1`.
- `aidlc/spaces/default/memory/team.md` — the walking-skeleton resolution, the reference-spike freeze,
  and the one-operator constraint.
- `units-generation-questions.md` `Q6` — record all parallelism and note what the sequencing forgoes.
- `unit-of-work.md` — the unit definitions these edges connect.
