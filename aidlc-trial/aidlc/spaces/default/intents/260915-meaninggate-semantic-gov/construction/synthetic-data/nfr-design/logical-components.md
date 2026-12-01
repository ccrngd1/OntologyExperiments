# Logical Components — unit `synthetic-data`

Where this unit's NFR patterns apply, at component level, bridging
`../nfr-design/security-design.md` to Infrastructure Design.

**There is no infrastructure** (`Q9`): no deployed service, no environment, no network topology. So
"component" means an in-process module boundary and "blast radius" means what else in the package stops
working. That reframing is inherited from `foundations` and is the honest analysis for this project rather
than a dodge — but this unit does introduce the project's **one real runtime resource**, so the reframing
bends further here than anywhere else.

## The four components and their failure domains

| Component | Owns | Failure domain | Blast radius when it fails |
|---|---|---|---|
| `SyntheticWorldGenerator` | the seeded world, the two structural facts, the parameter set | pure computation | **Total.** Nothing downstream has data. Every unit except `packaging` and `foundations` depends on it. |
| `GroundTruthManifestEmitter` | the correctness oracle | pure computation | **`VC-1` specifically.** The demo still runs; its central correctness claim becomes unverifiable. |
| `ViolationInjector` | the three invalid worlds plus the clean control | pure computation | **`VC-4` specifically.** Off the demonstration path entirely; only U4's gate tests and U8's negative controls stop. |
| `ClaimWarehouse` | the wide table, the register, the schema dump, **the DuckDB file** | **local file I/O plus a query engine** | **Wide, and the only component here with a real resource.** U5's executor, U6's ungoverned tool and U9 all stop. |

**Three of the four are pure computation, and that is a genuine asset.** They have no I/O, no network, no
credentials, and no clock. That is why the largest unit in the project is also one of the cheapest to test:
`NFR8` is satisfied by construction rather than by arrangement.

**`ClaimWarehouse` is the exception and it is where every real risk concentrates** — the file, the engine,
the confinement, and the one boundary model-authored SQL crosses.

## The one runtime resource

| Property | Value | Why |
|---|---|---|
| Kind | an embedded DuckDB database in a file | `C3`; no server, no hosted engine |
| Lifetime | created per run, discarded after | `NFR12.10` — a warehouse mutated by model-authored SQL must not persist |
| Location | undecided: system temporary directory or a repository-local path | `packaging`'s `.gitignore` excludes it by path either way, which is why that exclusion was written before the decision |
| Access from the ungoverned path | confined: five settings, `lock_configuration` last | `D4` |
| Size | bounded by the claim count | 4,000 claims over 5,904 rows in the reference shape |

**This file is the whole of the project's infrastructure**, and naming it as such rather than omitting it is
the point: it has a lifecycle, an access policy and a failure mode, and it is the only one.

## Shared resources

| Resource | Shared by | Contention | Design response |
|---|---|---|---|
| the DuckDB file | `ClaimWarehouse` writes; U5's executor and U6's ungoverned tool read | One process, one operator, no concurrency (`OC-3`) | No locking designed and none needed. **The ungoverned tool's connection is confined; the governed executor's is not** — different connections, different policies, same file |
| `GeneratorParameters` | the generator; recorded into the manifest | None — frozen after construction | Declared as data (`BR1.9`), so the manifest can record exactly what produced the world |
| the manifest accumulator | the generator writes; nothing reads until `close()` | None — single writer, write-only until closed | `D1`: it has no reader at all, which is what makes the push design enforceable |
| the six eligibility rules | **duplicated on purpose**: inline in the generator, as data in U5 | **This is the one deliberate divergence in the project** | `D2`. Not a shared resource so much as a deliberately *unshared* one — see below |

**The last row is the important one.** Every other entry in this table is about avoiding divergence. That
one is about *requiring* it: if the generator and U5 shared an implementation of the six rules, `VC-1`'s zero
diff would compare code against itself. The affirmed one-implementation practice is suspended for exactly
this pair and for exactly this reason, argued in `D2`.

## Where each NFR pattern applies

| Pattern | Component | Requirement |
|---|---|---|
| Push-only manifest accumulator | `GroundTruthManifestEmitter` | `NFR3.1`, `NFR3.3` |
| Inline eligibility logic, no U5 import | `SyntheticWorldGenerator` | `NFR3.1` (via `D2`) |
| `hashlib` sub-seed derivation | `SyntheticWorldGenerator` | `NFR1.3`, `NFR1.4` |
| Ordered confinement, `lock_configuration` last | `ClaimWarehouse` | `NFR12.7`–`NFR12.9` |
| Whitelist schema dump, register unreachable | `ClaimWarehouse` | `NFR4.1`–`NFR4.3` |
| Three invented-value vocabularies | `SyntheticWorldGenerator` | `NFR12.2`–`NFR12.5` |
| Parameterised load, no interpolated SQL | `ClaimWarehouse` | `NFR12.11`, `NFR1.2` |
| BIGINT minor units | `ClaimWarehouse` | `NFR1.1` |
| One violation shape per world | `ViolationInjector` | `BR3.2` |

## Component isolation strategy

Four assertions over the package tree, each checkable rather than read:

1. **The emitter reaches neither the warehouse nor the semantic layer** — statically and via `sys.modules`
   in a fresh subprocess (`AC9.1.1`, `AC9.1.2`).
2. **The generator imports nothing from U5** — the second root node, added by `D2`. Without this the
   oracle could be built from the same data it validates.
3. **Nothing on the ungoverned path imports the column register** — mirroring `AC9.2.1` in reverse
   (`NFR4.1`).
4. **No module in this unit mutates process-global random state at import** (`AC9.3.2`).

Assertions 2 and 3 exist because the *default* is unsafe: U5's definitions are importable, and
`components.md` places the register inside the very component the ungoverned harness depends on.

## The blocked dependency, stated where Infrastructure Design will read it

**U4 cannot currently reach the violation oracle.** `C5`'s `ViolationFixtureSource.world_with()` is typed
to return `GeneratedWorld` only, and `InjectedViolation` — which `BR3.3` designates as the non-circular
oracle for gate attribution — is neither returned nor embedded in `GeneratedWorld` (`C17` lists thirteen
record collections, none of them violations).

So U4's gate tests, written against `C5` alone, have no way to compare the gate's report against what was
actually injected, and `AC9.7.2` would have to be satisfied by inspecting the world **with the gate** —
which is the circularity `BR3.3` exists to forbid.

This is `functional-design` review finding **R-01 (Major)**. It needs a `C5` amendment and
`contract-summary.md` is review-frozen, so it is recorded rather than applied. **It blocks U4, not this
unit**, which is why it is surfaced here rather than left in an assumptions list.

## Considered and not applicable

| Area | Why |
|---|---|
| Service boundaries as deployment units | Nothing is deployed |
| Circuit breakers, bulkheads, retries | One process, one operator, no network on three of four components. The warehouse's failures are local I/O and surface immediately (`BR4.8`) |
| Load balancing, partitioning, auto-scaling | Fixed workload; 4,000 claims |
| Health checks | Nothing runs unattended |
| Replication, failover | The world regenerates from its seed (`TC-7`); that is the entire recovery strategy and it is stronger than a backup |
| Backup of the warehouse | It is deliberately disposable (`NFR12.10`) |
| Caching | `OQ4` is open and any cache belongs to `RunRecordStore`, not here (`components.md`) |

**"Regenerates from its seed" deserves emphasis**: for this unit, byte-identical reproducibility *is* the
disaster-recovery design. That is only true because `TC-7` holds, which is only true because `D3` avoided
the `hash()` trap.

## Sources

- `../../../inception/units-generation/unit-of-work.md` §U3 — the four components and the unit boundary.
- `../../../inception/domain-design/components.md` — component boundaries, entity ownership, the
  pre-assignment of any replay cache to `RunRecordStore`.
- `../nfr-design/security-design.md` — `D1`–`D6`, the defence-in-depth table, the T5 threat.
- `../nfr-requirements/security-requirements.md` and `tech-stack-decisions.md` — the twenty-three
  requirements and the four stack decisions.
- `../functional-design/rules.md`, `functional-spec.md`, `entities.md`.
- **the `functional-design` adversarial review of this unit** — findings R-01 (the blocked U4 dependency)
  and R-02 (which `D2` answers).
- `../../../inception/contract-design/contract-summary.md` — `C3`, `C5`, `C17`.
- `../../foundations/nfr-design/logical-components.md` — the blast-radius reframing this inherits.

## Assumptions & Open Questions

- **A1 — R-01 blocks U4 and needs a `C5` amendment.** Recorded above and in the corrections register.
  `world_with()` must return `(GeneratedWorld, InjectedViolation)` or gain a `last_injected_violation()`
  accessor. Worth settling before Bolt 5 rather than discovering it there.
- **A2 — the warehouse file's location is still undecided**, and `packaging` already excludes both
  candidates by path. Code Generation's call.
- **A3 — no concurrency is designed for anywhere.** One process, one operator. The warehouse has no lock.
- **A4 — the two connections to one file are a designed asymmetry**, not an oversight: the ungoverned
  tool's connection is confined and the governed executor's is not, because the governed path compiles its
  own SQL deterministically and needs temp views. If that asymmetry is ever collapsed to one connection, the
  confinement must be the one that survives.
- **A5 — one platform.** Linux, CPython 3.12.13.
