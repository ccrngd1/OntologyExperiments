# Logical Components — unit `semantic-layer`

Eight modules under `meaninggate/semantic_layer/`, arranged so that the unit's two
load-bearing boundaries are **import-graph facts** rather than conventions: only one module
can construct SQL, and nothing here can reach a model.

## The three components and their failure domains

The unit's three named components, and what a failure in each costs.

| Component | Failure mode | Cost | Detected by |
|---|---|---|---|
| `MetricDefinitionRegistry` | A definition's exclusion set is wrong | **A plausible wrong rate.** No error, no type failure. Every consumer reports it confidently. | Only the exact diff against the ground-truth manifest |
| `MetricQueryCompiler` | A predicate is unsafe, or the aggregation does not match the grain | **A plausible wrong rate**, same as above — measured at 26 rows where 826 is correct, and a numerator driven to 0 | The exact diff; the null-safe combinator makes the first class unrepresentable |
| `MetricQueryExecutor` | A record is assembled with a missing provenance field, or an empty population becomes a zero | A published figure that cannot be cited, or a zero where the honest answer is undefined | Record-shape assertions; the `None`-valued ratio has no bare-number accessor |

**All three failure modes are silent.** That is the defining property of this unit and the
reason its design pushes every check as early as possible — into the type boundary, the
combinator, and a load-time refusal — rather than relying on the diff, which is the last
line and belongs to another unit.

## Module decomposition

| Module | Holds | Must NOT hold |
|---|---|---|
| `terms.py` | The seven-member metric-name enumeration, `ResultKind`, `TimeAnchor`, grain and population-source enumerations, the `NewType` identifier aliases | Any logic, any query text |
| `value_sets.py` | The named value sets with their code systems and intents; the denial reason-code family, the duplicate code, the reversal type, the responsibility groups | Any predicate, any SQL |
| `definitions.py` | The seven metric definitions as frozen records, each with grain, numerator rule, exclusions, time anchor, owner, version, confusable neighbours, shared denominator, population source | Query text; a second copy of any eligibility rule |
| `registry.py` | Resolution by name **and** version, the load-time consistency refusals, the descriptor projection for the governed surface | Query text of any kind (`D1`) |
| `predicates.py` | The null-safe predicate combinators and the grain-to-aggregation mapping | Definition content; any hard-coded code literal |
| `compiler.py` | SQL construction for the five warehouse definitions and SPARQL construction for the graph-sourced one, plus the parameter sequence | The database driver; any caller-supplied or model-supplied text |
| `executor.py` | Engine invocation, the division in the host language, provenance resolution through the ontology unit's traversal, record assembly | Any query text of its own (`D1`) |
| `result.py` | The metric result record, its discriminator and its invariants | Any query, any engine import |

`__init__.py` carries a lazy public surface, as the `ontology` unit's does, so importing one
module does not drag the whole unit into `sys.modules`.

## Import direction, and the three asserted boundaries

```
terms ──────┐
value_sets ─┼──> definitions ──> registry ──┐
            │                               ├──> compiler ──> executor ──> result
            └──> predicates ────────────────┘                    │
                                                                 └──> (ontology traversal)
```

Text fallback: `terms` and `value_sets` depend on nothing. `definitions` depends on both.
`registry` depends on `definitions`. `predicates` depends on `terms` and `value_sets`.
`compiler` depends on `registry` and `predicates`. `executor` depends on `compiler`,
`result`, and the `ontology` unit's traversal. Nothing depends on `executor` inside this unit.

**Three boundaries are asserted, not documented** (boundary 2 is two scans, so four checks
in total):

1. **`registry.py` and `definitions.py` reach no query construction.** Their transitive import
   closure excludes `compiler` and `predicates`. This is what keeps SQL out of the
   highest-change-rate module (`D1`).
2. **Two DIFFERENT scans, with two different allowlists.** An earlier draft of this section
   conflated them and contradicted itself; they are separated here because they check
   different properties.
   - **SQL construction** lives in `compiler.py` and nowhere else in this unit. Allowlist
     across the codebase: this unit's `compiler.py` and the harnesses unit's ungoverned query
     tool.
   - **Cursor-execute call sites and the database driver import** live in `executor.py` and
     nowhere else in this unit. Allowlist across the codebase: this unit's `executor.py` and
     the harnesses unit's ungoverned query tool.

   Each allowlist is recorded so a new file cannot join it silently. The split is what makes
   both halves checkable: `compiler.py` provably holds no driver, so it cannot execute
   anything it builds, and `executor.py` provably holds no SQL, so it cannot alter anything
   it runs.
3. **No module in the unit reaches a model SDK, a credential path, or a network library**,
   transitively. One level is trivially defeated by a helper.

Each boundary walk needs a **sanity assertion that it resolved something** — a closure that
resolves nothing passes every exclusion trivially. This project has hit that exact vacuous
pass before, and the `ontology` unit's boundary tests carry the fix; this unit inherits it
rather than rediscovering it.

## Where the SQL confinement scan applies, and where it must not

`compiler.py` constructs **both** SQL and SPARQL. The confinement scan is about SQL: it
locates database-cursor `execute` call sites, not keyword matches. A keyword scan for
`SELECT` would flag every SPARQL query in this unit and in the `ontology` unit — the very
modules the constraint protects — and is defeated anyway by fragment assembly.

So the scan's subject is the **call site**, not a keyword.

**`AC9.2.2` names "the semantic compiler" as the permitted location, and that is read here at
UNIT granularity rather than module granularity.** The criterion was written at inception,
before any module decomposition existed, and it says execute call sites lie in "the semantic
compiler or the ungoverned harness" with no module outside those two importing the driver.
This unit splits that responsibility across `compiler.py` (builds text, no driver) and
`executor.py` (holds the driver, no text) — a split `components.md` requires, since it makes
`MetricQueryExecutor` "the only governed component that talks to the warehouse".

Read at module granularity the criterion would forbid that split; read at unit granularity it
is satisfied exactly, and the two documents agree. The interpretation is recorded rather than
assumed, because this project has already learned that a property established at one
granularity may be false at the next. **What the criterion actually protects — that no
module outside two named places can reach the driver — is strengthened by the split, not
weakened: within this unit only one module of eight can, and it holds no SQL to run.**

## The one runtime resource

The generated warehouse file, opened read-only through the generator's own loader. No second
file, no connection string composed here, no service, no daemon. The graph is an in-memory
structure produced by the `ontology` unit's materialisation and passed in, not loaded here.

A consequence worth stating for Infrastructure Design: **there is nothing to provision**. The
unit's entire runtime footprint is one process, one read-only file handle, and an in-memory
graph.

## Shared resources, and the one cost worth knowing

| Resource | Shared with | Nature |
|---|---|---|
| The warehouse file | harnesses, runner | Read-only. Concurrent readers are safe; nothing here writes. |
| The materialised graph | ontology (producer), harnesses | In-memory, passed by reference, never mutated here. |
| The generated world | every unit downstream of the generator | Immutable records. |

**MEASURED, and an earlier claim here was 32x wrong.** Loading the warehouse is the dominant
cost, not materialising the graph. At the production 20,000-claim world: generating the world
0.87 s, materialising the graph **2.44 s** (246,193 triples), loading the warehouse **79.02 s**
(39,605 rows), the Python oracle 0.10 s. The load is roughly 2 ms per row and scales linearly —
1.18 s at 300 claims, 7.98 s at 2,000. Chunked multi-row inserts bring 79 s down to 55 s, an
improvement rather than a fix.

Two consequences for anyone building or running this unit: **use a small world** for every test
that does not need the production one, and **load the warehouse once per session** rather than
per test. Graph materialisation needs no such care.

## Where each NFR pattern applies

| Pattern | Applied in | Requirement |
|---|---|---|
| Unrepresentable-defect (combinator) | `predicates.py` | `NFR5.2` |
| Load-time refusal | `registry.py` | `NFR4.4`; the version refusal is `BR1.6` |
| Type boundary as governance | `terms.py`, the governed surface | `NFR8.1` structural half |
| Discriminated record with explicit undefined | `result.py` | `NFR3.1`, `NFR4.1` |
| Unconditional ordering with a negative control | `compiler.py` | `NFR2.2`, `NFR2.3` |
| Content-derived identifiers, no clock or `hash()` | `compiler.py`, `executor.py` | `NFR1.1`, `NFR1.2` |
| Cross-process determinism assertion | tests | `NFR2.1`, `NFR13.2` |
| Import-closure boundary with a non-vacuity check | tests | `NFR12.2`, `NFR8.1` |
| Opt-in bounded progress | `executor.py` | `NFR15.1`–`NFR15.3` |

## Component isolation strategy

Modules are isolated by **what they are permitted to import**, not by process or interface
indirection. There is one process and no network, so a runtime isolation boundary would be
fiction. The import graph is the real boundary and it is checkable.

The one place indirection earns its cost is the ontology traversal: the executor depends on
an interface it does not own, so provenance resolution is a call into another unit rather
than a re-implementation here. Re-implementing it would put a second graph-walking path in
the codebase and make the four-part provenance two different things.

## The ordering hazard, stated where Infrastructure Design will read it

Every compiled query carries an explicit `ORDER BY` **unconditionally**. Today's seven
metrics are scalar aggregates, so their results are single rows and ordering is trivially
total — but the clause is emitted regardless, because the enforcement the contract names is
unconditional emission, and because the measured instability is intermittent: 21, then 22,
then 24 distinct orderings across three separate 30-run measurements at this project's scale,
versus 2 in 30 for a small case.

**The next person to add a grouped metric inherits this.** Where the grouping key is not
unique, the grain identifier is appended as a tiebreaker, because an ordering on a non-unique
key leaves ties unordered and the keyword's presence is not the property that matters. The CI
check asserts the key set is a unique key of each query's result, not merely that the keyword
appears, and a negative control proves that check can fail.

## Considered and not applicable

**Rate limiting, circuit breaking, retry with backoff.** No network call and no external
service on this path. A retry would be retrying a local file read.

**Caching.** Compilation is cheap and the warehouse is read-only within a run. A cache keyed
on less than the full request is a determinism hazard for no measured gain.

**Authentication and authorization.** There is no service boundary, no caller identity, and
no multi-tenancy. The governance this unit implements is about what a *tool surface* permits,
not about who is calling.

**Horizontal scaling, connection pooling, load shedding.** One process, one reader, a fixed
20,000-claim world.

**Structured logging and tracing.** The unit's observability requirement is progress at
definition boundaries so a long pass does not read as a hang. A tracing framework would be a
dependency for a demo with no distributed calls.

## Sources

- `./security-design.md` — `D1`–`D8`, which this decomposition implements.
- `../nfr-requirements/security-requirements.md` — the 32 sub-requirements and six threats.
- `../nfr-requirements/tech-stack-decisions.md` — the engine and the two query languages.
- `../nfr-requirements/compiler-semantics-verification.py` — exit 0, 18 checks; the timing and
  null-loss measurements cited here.
- `../functional-design/entities.md`, `rules.md`, `functional-spec.md` — the six entities, 34
  rules, and the three workflows.
- `<record>/inception/domain-design/components.md` — the three named components, their
  declared behaviour and their dependents.
- `<record>/inception/contract-design/contract-summary.md` — `C3`, `C9`, `C11`, `C12`, and the
  `mandatory_ordering` block.
- `meaninggate/ontology/` — the sibling unit's lazy surface and boundary tests, whose
  non-vacuity fix this unit inherits.

## Assumptions & Open Questions

- **Eight modules is more than the three components the catalogue names.** `terms`,
  `value_sets`, `predicates`, `result` and `__init__` are not new components: they are where
  the three components' data and shapes live, split out so the import boundaries can be
  asserted. Splitting `predicates` out of `compiler` is what lets a test assert the registry
  reaches no predicate construction.
- **The decomposition is not yet built**, so the import graph above is a design intent rather
  than a measured fact. The `ontology` unit's equivalent was asserted by test once built, and
  this one must be too — a documented import direction that nothing checks is the kind of
  guard this project has found inert before.
- **Materialising the graph is the slowest step and its cost is unmeasured at the production
  world here.** It is measured in the `ontology` unit's own requirements; whether the
  six-rate command fits its 60-second bound is the runner unit's measurement.
