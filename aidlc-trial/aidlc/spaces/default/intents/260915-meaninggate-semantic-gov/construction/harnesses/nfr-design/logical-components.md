# Logical Components — unit `harnesses`

The component-level view of where `SD1`–`SD10` apply. This unit is a `library`: there is no service,
no environment, no network listener and no deployment. "Failure domain" here means *what a fault
contaminates*, and "blast radius" means *what a change to this module can break* — which is the
meaningful reading for a demonstration whose product is the integrity of its own checks.

There are **three components**. The two harnesses share no parent, no module and no import edge
between them — that is the unit's defining property, and the first thing any change to this unit should
be checked against. The third is the **transport adapter** (`SD1`): the body of U2's model transport,
which U2's own source assigns to this unit. Neither harness imports it; it reaches them only inside the
`ModelClient` the runner hands to both.

---

## Component inventory

| Component | Kind | Reaches | Reachable from | Holds |
|---|---|---|---|---|
| `UngovernedQueryHarness` | in-process module | `ClaimWarehouse` (confined connection, injected), `ModelClient`, `RunRecordStore` | `DemonstrationRunner` **only** | the one general query tool, the schema dump |
| `GovernedToolHarness` | in-process module | `MetricDefinitionRegistry`, `MetricQueryExecutor`, `SemanticGraphTraversal`, `ModelClient`, `RunRecordStore` | `DemonstrationRunner`, `RefusalEvaluationSet` | four typed tools, the coercion site, `V1` |
| Transport adapter | in-process module implementing U2's `ModelTransport` | the provider SDK (`boto3`, already pinned), built with `BOTOCORE_RETRY_CONFIG` and the client's own `ModelInvocationConfiguration` | `ModelClient` only, via `transport_factory` wired by `DemonstrationRunner` | the wire request and response mapping, provider-error translation into U2's four classes |

Neither harness appears in the other's row, and neither imports the adapter. That is checkable: `W3`
asserts the harnesses share no import edge, and infrastructure design adds a check that neither
harness imports the adapter module.

## The four boundaries, and what each one confines

```
                    +---------------------------------------+
  HOST / NETWORK <--|  B1  model boundary (the ONLY egress) |
                    |  transport adapter lives HERE (SD1)   |
                    +---------------------------------------+
                                  ^            ^
                                  |            |
                          one call site    one call site
                                  |            |
       +--------------------------+---+   +----+---------------------------+
       |  UngovernedQueryHarness      |   |  GovernedToolHarness           |
       |                              |   |                                |
       |  B2 confined SQL boundary    |   |  B3 coercion boundary (in)     |
       |  model-authored text runs    |   |  strings -> enumerated types   |
       |  against ONE read-only,      |   |                                |
       |  externally-denied conn.     |   |  B4 validation gate V1 (out)   |
       |  (probed at construction)    |   |  5 checks, fatal               |
       +--------------+---------------+   +---------------+----------------+
                      |                                   |
                 ClaimWarehouse             U5 registry / executor / traversal
                 (wide table only)          (typed values, provenance attached)
                      |                                   |
                      +----------> RunRecordStore <-------+
                                 (U2 owns the format;
                                  append-only, single writer)
```

**Text fallback.** Four boundaries. `B1` is the model boundary, the only place data leaves the
machine, crossed by exactly one call site in each harness. `B2` is the confined SQL boundary, inside
the ungoverned harness only, where model-authored query text runs against a single read-only
connection with external access denied. `B3` is the coercion boundary, inside the governed harness
only, where the model's string arguments become enumerated types or are rejected back to the model.
`B4` is the validation gate `V1`, also governed-only, which fails the run rather than return an
answer whose figures do not resolve or do not equal their records. The ungoverned harness probes its
injected connection at construction and refuses to run if it is not confined (`SD2`). This unit's
transport adapter sits **on** `B1` — it is the egress body, which `SD1` assigns here because U2's own
source does. Both harnesses write through
`RunRecordStore`, which U2 owns.

---

## Failure domains

Five, and the important property is that **no fault crosses from a measurement domain into a
correctness domain**.

| Domain | Fault | Contaminates | Does **not** contaminate |
|---|---|---|---|
| `FD1` ungoverned iteration | a model call fails; a query errors; no rate is stated | that one iteration's record entry | other iterations, the governed answer, the manifest |
| `FD2` ungoverned run | a **fatal** error class | the whole run — it is abandoned by design | the warehouse, the manifest, any prior record entry |
| `FD3` governed run | `V1` fails; a claim cannot resolve four parts | that governed run, which fails | the ungoverned distribution, the warehouse |
| `FD4` warehouse | — | **nothing: structurally unreachable as a fault from here** | the generated world (`read_only`) |
| `FD5` host | — | **nothing: structurally unreachable** (`enable_external_access=false`) | the filesystem, the network |

`FD1` is deliberately wide and deliberately harmless: an ungoverned iteration failing *is* the
measurement, so contaminating its own record entry is the correct outcome and contaminating nothing
else is what keeps the distribution honest. `FD3` is the opposite — a governed failure is a bug, so it
fails loudly rather than being recorded as a result.

`FD4` and `FD5` are the two domains this unit could plausibly have and does not. They are empty
because of `SD2`'s two independent mechanisms, and they are empty **by measurement** rather than by
intent: eleven escape probes, each verified to fail when its own mechanism is removed.

**With one honest qualification about what ships.** The eleven positive probes are committed in
`../nfr-requirements/confinement-verification.py` and run green. The **discrimination** behind them —
re-running each probe against a connection missing its own mechanism — was performed at review and is
**not committed anywhere**: the script only ever opens the confined connection. So the positive result
is reproducible from this repository and the evidence that the probes are not vacuous is not. Three
variant connections and a mechanism column on the probe tuples would commit it.

## Blast radius — what a change here can break

Ordered by severity, because this is the table a future editor of this unit should read first.

| Change | Breaks | Detected by |
|---|---|---|
| Opening a connection in this unit instead of receiving one | The confinement guard tests the factory, not the caller — so the guard would pass while the harness used something else | **Now guarded**: `SD2` requires a confinement probe on the injected connection at construction, and the harness refuses to run if it fails. It reads `access_mode`, `enable_external_access` and `lock_configuration`, so it refuses a `read_only`-only connection, a read-write connection with external access off, and an unlocked one |
| Building the adapter from its own configuration copy | `TC-5` between record and wire: one model is sent, another recorded, every header check passes | Outgoing-request test: the wire model and temperature equal the client's configuration, with a mismatched-configuration negative control (`SD1`) |
| Building the adapter's boto3 client without `BOTOCORE_RETRY_CONFIG` | Retries become invisible inside one call; the resolved-attempts check still passes against a client no longer used | Exact equality on the adapter's `meta.config.retries` (`SD1`) |
| Not translating a provider error | A botocore throttle classifies as fatal `OTHER`; the first throttle abandons a live run | One fixture per provider error shape, asserting its class (`SD1`) |
| Adding logging to the adapter, or letting provider text into a translated exception | `NFR12.3` — the one module where credential, region and prompt meet starts leaking | A planted credential-shaped provider message asserted absent from the translated exception's formatted traceback (`SD1`) |
| Sending tool schemas with legal enum values | Nothing breaks, but `SD3`'s rejection rate changes, and with it the unrecorded round-trip volume | Not a defect to detect: a design choice recorded in `SD1` and `SD3` |
| Weakening `BR1.2` to module granularity over the whole register | Nothing at first — then the check fails on its own first run, and the cheapest fix is to weaken it further | The symbol-granularity scan, plus this document |
| Giving the ungoverned harness a third tool | `AC8.1.1`'s count, and the attribution of its failure to missing definitions rather than to a handicap | Descriptor-count assertion with a non-vacuity floor |
| Adding a `str` parameter to a governed tool | `TC-8`, `AC8.2.1`, `AC9.2.3` | `get_type_hints` scan, plus the one-entry allowlist assertion |
| Adding a second coercion site | `TC-8` at runtime, silently, while every static check still passes | AST scan for one site (`W3`) |
| Making `V1` a warning | `VC-6` — an untraceable figure reaches the reader | Negative control: a planted unmarked figure must fail the run |
| Retrying until twenty iterations succeed | `VC-5` — the distribution becomes the caller's, not the agent's | Negative control on the error-outcome path |
| Re-prompting when no rate is stated | `VC-5` by selection bias | `BR2.5`'s two answered states |
| Parallelising the iterations | `AC2.2.2`'s distinct-identifier invariant, by racing U2's unguarded set | **No current check.** `SD6` records it as a specification |
| Recording one entry per round trip | `C6`'s completion invariant, on a perfectly good run | U2's completed-run check |
| Deriving the provider request identifier | `AC2.2.2`'s anti-replay evidence, while *improving* apparent determinism | `SD5`; a test asserts the value is read from the response |

**One row has no current check**, and it is named rather than glossed: the sequential-iteration
specification. Its honest mitigation is a lock in U2's store, so a defensive check here could detect a
race but not prevent one.

The injected-connection row **was** the second, and review iteration 1 refuted the reason given for
leaving it open. A probe on the injected object that reads the three confinement settings
discriminates every wrong shape — including a read-write connection with external access off, which a
glob-only probe would accept — and it guards the **wiring**, which U3's factory guard structurally
cannot. `SD2` now requires it. The lesson generalises past this unit: "the mitigation lives
in another unit" is a reason only when the other unit's check covers the same proposition, and here it
did not.

## Shared resources, and why each is shared

| Resource | Shared by | Why it must be shared |
|---|---|---|
| `ModelClient` | both harnesses | `TC-5`: one instance means the two harnesses cannot be configured with different temperatures |
| Transport adapter | both harnesses, inside `ModelClient` | the one egress body; built from the client's configuration so record and wire agree (`SD1`) |
| Injected clock | both harnesses | `AC2.2.2`: each iteration's own invocation time, read outside this unit's code, fake under test (`SD6`) |
| `RunRecordStore` | both harnesses, U8, U9 | `ADR-007`: the format must be verifiable independently of either harness |
| The extraction function (U2) | this unit and U8 | U8 may not import this harness; one implementation means one figure recovered twice |
| The canonical question text | both harnesses | `AC8.1.4`: byte-identical, defined once, read by both |

Six resources, each with its reason. A seventh appearing without one is the signal that the isolation is
eroding.

**Nothing else is shared, and the ungoverned harness shares nothing with the governed layers at
all** — no registry, no executor, no traversal, no graph, no register provenance.

## Isolation strategy

- **No shared base class and no shared module between the harnesses.** They are two files. An
  abstraction factored out of both would make one change alter both sides of an experiment whose whole
  value is that the sides differ in exactly one controlled way.
- **Collaborators are injected, never constructed.** The client, the connection and the store all
  arrive from the caller. This is what keeps `SD7`'s import purity true and what lets the confinement
  be guarded where it is created.
- **`DemonstrationRunner` is the only permitted importer of the ungoverned harness** (`ADR-011`), so
  the reachability claim is one import-graph assertion in each direction: nothing governed reaches it,
  and it reaches nothing governed.
- **The governed harness holds no connection and imports no database driver.** Cursor-execute and the
  driver import belong to U5's executor alone.

## Sources

- `./security-design.md` — `SD1`–`SD10`, and the three requirement repairs.
- `../nfr-requirements/security-requirements.md` — the 42 sub-requirements and the measured
  confinement and `read_only` tables this document's `FD4`/`FD5` rows rest on;
  `../nfr-requirements/tech-stack-decisions.md` — `D1`–`D8`.
- `../functional-design/functional-spec.md` — `W1`, `W2`, `W3`'s ten structural assertions, `V1`,
  `S1`, `S2`; `../functional-design/rules.md` — `BR1.1`–`BR1.4`, `BR2.1`–`BR2.11`, `BR3.1`–`BR3.3`,
  `BR4.1`–`BR4.6`, `BR5.1`–`BR5.9`, `BR6.1`–`BR6.8`; `../functional-design/entities.md`.
- `<record>/inception/domain-design/components.md` — the two harness declarations, their `depends_on`
  and `dependents` lists, and `RunRecordStore`; `decisions.md` — `ADR-007`, `ADR-011`.
- `<record>/inception/contract-design/contract-summary.md` — `C6`, `C12`, `C13`, `C16`.
- `<record>/ideation/feasibility/constraint-register.md` — `TC-5`, `TC-8`, `TC-9`, `OC-1`, `VC-2`,
  `VC-5`, `VC-6`, `VC-7`.
- **Read from the built source**: `meaninggate/synthetic_data/warehouse.py` (the two connection
  factories), `meaninggate/foundations/run_record.py` (`_append`, the unguarded seen-identifier set),
  `meaninggate/foundations/model_client.py`, `tests/synthetic_data/test_confinement.py`.

## Assumptions & Open Questions

- **One blast-radius row is still unguarded: sequential execution** is a specification with no
  runtime enforcement, and its real mitigation is a lock in U2's store. The injected connection used to
  be the second such row; `SD2` now probes it at construction, reading `access_mode`, `enable_external_access` and `lock_configuration`, because a glob-only probe passes a read-write connection with external
  access disabled.
- **`FD4` and `FD5` are claimed empty on the strength of a measurement, not a proof.** They are empty
  on DuckDB 1.5.5 under five settings. `tests/synthetic_data/test_confinement.py` is what keeps them
  empty across an upgrade; without it the claim would decay silently because no source file would
  change.
- **"Blast radius" and "failure domain" are used in their in-process senses throughout.** For a
  `library` unit with no deployment they have no infrastructural meaning, and stretching them to one
  would produce a document that looked like a service design and described nothing real.
- **The isolation between the harnesses is asserted structurally but they do share six resources.**
  Every one is listed above with its reason. A seventh shared resource appearing without a reason is the
  signal that the isolation is eroding, which is why the table is exhaustive rather than illustrative.
