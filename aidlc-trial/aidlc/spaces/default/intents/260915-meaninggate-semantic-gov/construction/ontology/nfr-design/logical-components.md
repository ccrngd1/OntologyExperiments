# Logical Components — unit `ontology`

Three components from `components.md`, realised as seven modules under
`meaninggate/ontology/`. The module split follows the **import boundaries** the
security design has to assert, not the component count — a boundary that must be
checkable by an import-graph walk needs its own module to be the thing walked.

## The three components and their failure domains

| Component | Fails how | Blast radius |
|---|---|---|
| `DomainOntologyModel` | A malformed model, or materialisation that drops or mis-types instances | **Total for this unit.** Both dependents consume its graph; a wrong graph makes the gate and the traversal both wrong while both report success |
| `SemanticValidationGate` | Reports the wrong outcome, cannot name a violation, or crashes on a tooling fault | `VC-4` and `U8`'s verification report. Does **not** reach the governed answer — the gate is a check, not a computation |
| `SemanticGraphTraversal` | A wrong path, a missed absence, or an unordered edge sequence | The governed answer's provenance (`VC-6`) and its root cause (`AC7.3.3`). A wrong absence conclusion is the **worst** failure in the unit, because it is plausible and wrong |

**The asymmetry worth noting**: the gate failing is loud by construction — it has three
outcomes and every one of them is asserted. The traversal failing can be **quiet**: a
path that is subtly wrong still renders as `node -> node -> node`, and an absence
conclusion that attributes the cause to provider behaviour instead of the missing
notification reads perfectly well. `BR3.4` and `AC7.3.3` exist because that failure has
no natural symptom.

## Module decomposition

| Module | Holds | Imports |
|---|---|---|
| `terms.py` | `NodeIri`, `CohortIdentifier`, `PolicyIdentifier`, `SectionIdentifier`; `TraversalName`, `ExpectedRelation`, `OutcomeKind` | nothing in this unit |
| `model.py` | the nine formal classes, the reason-code taxonomy, the disjointness axiom, terminology mappings; IRI minting | `terms`, `U3`'s `records` |
| `materialise.py` | record-to-instance materialisation (`D4`'s single entry point) | `terms`, `model`, `U3`'s `records` |
| `shapes.ttl` | the four named shapes as **data** (`D3`) | — (not a module) |
| `gate.py` | `SemanticValidationGate`, the three outcomes, the three named exception handlers, the load-time `sh:select` pre-parse | `terms`, `model`, `materialise` |
| `traversal.py` | `SemanticGraphTraversal`, the four traversals, absence inference, citation resolution | `terms`, `model` |
| `__init__.py` | lazy public surface via PEP 562 `__getattr__` (`D5`) | nothing at import time |

**`terms.py` exists as its own module for one reason**: both `gate.py` and
`traversal.py` need the enumerations and the `NewType` aliases, and neither may import
the other. A shared leaf is the only way to avoid either a cycle or a duplicated
definition — and `AC9.2.3`'s mechanised check resolves type hints, so a duplicated
alias would be two distinct types that `mypy` treats as incompatible.

**`materialise.py` is split from `model.py`** even though `components.md` assigns both
to `DomainOntologyModel`. The component boundary is unchanged; the module split exists
because `D5` must assert that `gate.py`'s closure excludes `traversal.py`, and a single
large module makes the closure coarser than the property being asserted.

**`shapes.ttl` is data, not code**, which is what lets `AC3.3.5` have something real to
fail on. A shapes graph built by string concatenation could not be malformed in the way
the criterion tests.

## Import direction, and the two asserted boundaries

```mermaid
graph TD
    terms["terms.py"]
    records["U3 records.py"]
    model["model.py"]
    mat["materialise.py"]
    gate["gate.py"]
    trav["traversal.py"]
    shapes["shapes.ttl (data)"]

    terms --> model
    records --> model
    terms --> mat
    model --> mat
    records --> mat
    terms --> gate
    model --> gate
    mat --> gate
    shapes -.reads.-> gate
    terms --> trav
    model --> trav
```

Text fallback: `terms.py` is a leaf that everything depends on. `model.py` depends on
`terms` and `U3`'s records. `materialise.py` depends on `terms`, `model` and records.
`gate.py` depends on `terms`, `model` and `materialise`, and reads `shapes.ttl` as
data. `traversal.py` depends on `terms` and `model` only. **`gate.py` and
`traversal.py` never import each other**, and nothing imports `gate.py` from inside this
unit.

Two properties are asserted by walking this graph, not by describing it:

1. **`gate.py`'s transitive closure excludes `traversal.py`** and every semantic-layer
   or harness module (`BR2.8`, `D5`). This is what makes the gate standalone and lets
   `VC-4` be proved before the governed path exists.
2. **No module here reaches `U3`'s `column_register`** (`NFR4.4`, `D5`).

Both walks must **also** assert they can see a known-present import, or they pass
vacuously — the trap `U3` documented when its own register walk needed a sanity
assertion.

## The one runtime resource

**An in-memory `rdflib.Graph`.** No file, no socket, no service, no persisted state
(`BR1.3`, `NFR9.1`, `AC7.3.6`). Its lifetime is the process; its size is the world's.

| Property | Value | Source |
|---|---|---|
| Triples at 1,200 claims | ~22,900 | measured |
| Triples at 20,000 claims | ~253,000 | measured |
| Materialisation cost | 2.82 s at 20,000 claims | measured |
| Four-shape validation | 8.83 s at 1,200; ~148 s at 20,000 | measured / estimated |
| Slowest `synthetic-data` test, for comparison | **7.48 s** | measured |

**The graph is the only shared mutable-ish resource**, and it is shared read-only: the
gate and the traversal both consume it and neither mutates it. That is why `D4`'s
single-materialisation rule is sufficient — there is no second writer to coordinate
with.

## Shared resources

| Resource | Shared with | Contention |
|---|---|---|
| `U3`'s `GeneratedWorld` | `U3`, `U5`, `U8` | None — frozen dataclasses, read-only |
| `foundations`' render path | every unit | None — stateless renderers |
| The `shapes.ttl` file | nothing | Read once per gate run |

**No warehouse connection appears here at all.** This unit reads generated *records*,
not the flattened table. That is not an efficiency choice: it is what keeps
`VC-1`'s two sides independent, and it is why `NFR3` is `N/A` for this unit.

## Where each NFR pattern applies

| Pattern | Applied in | Requirement |
|---|---|---|
| Discriminated union | `gate.py`'s three outcomes | `C10`, `D1` |
| Named-exception boundary handler | `gate.py`, one `try`, three types, plus a load-time pre-parse | `NFR16.3`, `D2` |
| Constraint-as-data | `shapes.ttl` | `NFR16.1`, `D3` |
| Derived identity | `model.py`'s IRI minting | `NFR1.1`, `D4` |
| Single entry point | `materialise.py` | `BR1.2`, `D4` |
| Lazy package surface | `__init__.py` | `D5` |
| Newtype-enforced provenance | `terms.py` | `AC9.2.3`, `D6` |
| Explicit total ordering | every SPARQL in `traversal.py` | `NFR2.1`, `BR3.10` |
| Progress at stage boundaries | `gate.py` | `NFR15.1`, `D7` |

## Component isolation strategy

**Isolation is by import graph, not by process.** Everything runs in one process
(`BR1.3`), so there is no network, no serialization boundary and no separate failure
domain in the operational sense. What "isolation" means here is exactly the two
asserted closures above — and that is the only kind available to an in-process library.

**This is worth stating plainly** because "component isolation" usually implies
something stronger. For this unit it means: a defect in `traversal.py` cannot make the
gate wrong, because the gate cannot reach it. It does **not** mean a defect in
`model.py` is contained — that one is total for the unit, as the failure-domain table
says.

## The ordering hazard, stated where Infrastructure Design will read it

Every SPARQL query carries an explicit `ORDER BY` over a total ordering (`NFR2.1`,
`BR3.10`). The basis for this rule **changed during the NFR pass and the change is
worth carrying forward honestly**: it was originally asserted by analogy to the SQL
instability this project measured (21 distinct row orderings in 30 runs on DuckDB), and
the analogy was then tested. Measured on `rdflib`: **1 distinct ordering across 30 runs,
and 1 across 10 fresh graph builds.** SPARQL result order was *stable*.

The requirement stands anyway, on two grounds that are not the original one: result
order is unspecified by the SPARQL standard, and `rdflib`'s observed stability most
likely comes from its dict-backed store's insertion order, which a version bump could
change without notice. The cost of `ORDER BY` here is negligible; the cost of an
intermittent ordering failure is a `VC-2` violation that passes in a small test.

**Nobody should later cite `NFR2.1` as measured instability.** It is a cheap guard
against an unspecified property, and the measurement says the property currently holds.

## Considered and not applicable

| Pattern | Why not |
|---|---|
| Retry with backoff | No network and no external call on this path. `foundations` owns the one retrying boundary |
| Circuit breaker | Nothing to break the circuit to |
| Caching | The graph *is* the cache; materialisation runs once per world |
| Connection pooling | No connection |
| Rate limiting | No caller boundary, no quota |
| Bulkheading by process | In-process library (`TC-10`); `BR1.3` forbids a service |
| Idempotency keys | Every operation is a pure read over an immutable graph |
| Batching SHACL shapes into one pass | **Measured: no benefit.** Per-shape costs are additive — four shapes measured individually summed to 46.23 s against 46.16 s measured together |

## Sources

- `./security-design.md` — D1 through D7, which this document realises as modules
- `../nfr-requirements/security-requirements.md` — the 24 requirements; `NFR16`
- `../nfr-requirements/tech-stack-decisions.md` — the measured formulation and timing
  figures quoted in the runtime-resource and hazard sections
- `../functional-design/functional-spec.md`, `../functional-design/rules.md` — the five
  workflows, the four-shape table, `BR1.2`–`BR1.5`, `BR1.7`, `BR2.8`, `BR3.10`
- `../../../inception/domain-design/components.md` — the three components, their
  declared dependencies and dependents
- `../../../inception/contract-design/contract-summary.md` — `C9` as amended, `C10`
- `../../synthetic-data/nfr-design/logical-components.md` — the sibling's failure-domain
  and shared-resource treatment, and its import-boundary assertions
- Measurements taken in the project venv on Python 3.12.13 against `rdflib` 7.6.0 and
  `pyshacl` 0.40.1

## Assumptions & Open Questions

**A1 — Seven modules for three components may read as over-decomposition.** The split
is driven by the two import boundaries `D5` must assert: a boundary checkable by an
import-graph walk needs the walk to have something to walk. `terms.py` and
`materialise.py` are the two that exist for that reason rather than for cohesion, and
both are small.

**A2 — `shapes.ttl` as packaged data assumes `importlib.resources`** or an equivalent,
so a clean clone finds it (`LC-2`). The mechanism is left to code generation; the
*decision* that shapes are data rather than constructed strings is made here, because
`AC3.3.5` depends on it.

**A3 — The failure-domain table calls a `model.py` defect "total for this unit" and
that is not mitigated**, only stated. Both dependents consume its graph, so a wrong
graph makes both wrong while both report success. The mitigation that exists is
indirect: `VC-1`'s zero diff compares the governed answer against `U3`'s manifest by an
independent route, so a materialisation defect that changed the answer would surface
there — but not in this unit's own tests.

**A4 — `NFR2.1`'s justification changed and the artifacts now disagree in emphasis.**
`../nfr-requirements/security-requirements.md` A3 records it as assumed-by-analogy
and not measured; the measurement has since been taken and says the analogy did not
hold. This document carries the corrected basis. The earlier file is frozen behind a
final review, so its A3 is stale in that one respect — recorded here rather than left
for a reader to discover.

**A5 — No module here is named for the ungoverned harness's blocked dependency**,
because the harness does not exist. The prohibition (`no governed, semantic, ontology,
graph or verification module imports the ungoverned harness`) is asserted from the
other side today; when `U7` lands, the walk gains a real target.
