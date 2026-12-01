# Logical Components — unit `foundations`

A component-level view of where this unit's NFR patterns apply, bridging `../nfr-design/security-design.md`
to Infrastructure Design. **There is no infrastructure**: no deployed service, no environment, no network
topology (`Q9`). So "component" here means an in-process module boundary, and "blast radius" means what
else in the package stops working — not what else goes down.

That reframing is the honest one, and it is not empty: this unit has three genuinely different failure
domains, and one of them can take the whole run with it.

## The three components and their failure domains

| Component | Owns | Failure domain | Blast radius when it fails |
|---|---|---|---|
| `RunRecordStore` | the append-only record format, its read path | local file I/O | **Wide.** U6 cannot append, U8 cannot report the distribution, U9 cannot check the header estimate. A read failure is fatal by design (`C6`). |
| `ModelClient` | the one transport, the retry policy, the credential boundary | the network and the provider | **Wide, and the only one that can spend money.** Both harnesses stop. Fatal classes fail the run; retryable classes degrade it into a slower run. |
| `OutputVocabulary` | tokens, terminal capability, the untrusted-text chokepoint, the renderers | pure computation | **Narrow but visible.** Nothing computes wrongly; the reader sees the wrong thing, which for this project is its own kind of severe. |

**The isolation that matters most is between `ModelClient` and the other two.** It is the only component
that touches the network or reads a credential. `RunRecordStore` and `OutputVocabulary` are offline and
deterministic, which is precisely what lets the everyday test suite exercise two thirds of this unit with no
credentials and no spend (`NFR8.3`).

## Shared resources

| Resource | Shared by | Contention | Design response |
|---|---|---|---|
| `run-record.jsonl` | `RunRecordStore` writes; U6, U8, U9 read | One writer, one process, no concurrency (`OC-3`). No locking designed, and none needed. | Append-only; the writer never seeks. If concurrency ever arrived, this is the first thing that would break — recorded rather than pre-solved. |
| `ModelInvocationConfiguration` | both harnesses, through `ModelClient` | None — read-only after construction, frozen | This *is* `TC-5`: sharing it is the mechanism, not a cost. |
| `TerminalCapabilityProfile` | `OutputVocabulary`, consumed by U9 | None — resolved once at run start, frozen | One terminal decision drives both colour and progress mode (`BR3.5`). |
| the terminal (stdout) | `OutputVocabulary` renderers, U9's progress lines | Interleaving between progress updates and section output | U9 sequences; this unit provides the primitives. The in-place/append mode is resolved once so the two cannot disagree. |

**The one real shared-resource risk is the terminal**, and it is the reason `D3`'s chokepoint exists: two
writers to one stream, one of them relaying text a model wrote.

## Where each NFR pattern applies

| Pattern | Component | Requirement |
|---|---|---|
| Whitelist serialization | `RunRecordStore` | `NFR12.2`, `NFR12.5`, `NFR12.6` |
| Typed fail-closed reads | `RunRecordStore` | `NFR12.7` |
| Distinctness invariant at the write path | `RunRecordStore` | `NFR6.2`, `NFR6.3` |
| Lazy construction, no import-time credential read | `ModelClient` | `NFR8.1`, `NFR8.2` |
| Retry owned in-process, botocore retry disabled | `ModelClient` | `NFR6.1` |
| Message builder without the exception in scope | `ModelClient` | `NFR12.3` |
| Untrusted-text chokepoint | `OutputVocabulary` | `NFR14.1`–`NFR14.3` |
| Four-state tokens, colour strictly redundant | `OutputVocabulary` | `NFR14.4`, and `BR3.1`, `BR3.2`, `BR3.4` |
| No database driver imported | whole unit | `NFR12.8` |

## Component isolation strategy

Three assertions, each checkable over the package tree rather than by reading code:

1. **`foundations` imports no database driver** (`NFR12.8`) — so stored model-authored SQL has no execution
   path here.
2. **`foundations` imports no other `meaninggate` unit.** It is the bottom of the dependency graph; only
   U2's own three components live here. This is what makes it buildable and testable first.
3. **`OutputVocabulary` imports neither `RunRecordStore` nor `ModelClient`** — it renders values handed to
   it. Combined with `BR3.8` (no section knowledge), this is what keeps the three accessibility properties
   testable against the vocabulary alone rather than only through composed output.

## The rendering surface, stated because it is incompletely specified upstream

`unit-of-work.md` §U2 assigns this unit the status tokens, **the two table styles, the text histogram,
wrapping**, colour and terminal detection. `../functional-design/functional-spec.md` specifies the tokens
(W7) and terminal resolution (W6) but **not** the histogram, the tables or the wrapping; `C8`'s Protocol
exposes only `token()` and `capabilities()`.

That gap is the `functional-design` review's R-01 finding and is pending that stage's revision. It is
recorded here because this is the artifact Infrastructure Design reads for a component-level view, and a
reader should not conclude the rendering surface is only two methods. What is *already* settled and does not
depend on the revision:

- every renderer is a **pure function over values U9 supplies** — no renderer reaches into a record, a
  model, or a section;
- `ComparisonTableRow` and `ReportSection` are **U9's entities** (`components.md`), so no new entity is owed
  here;
- all untrusted text passes `D3`'s chokepoint before any renderer sees it, so the neutralisation guarantee
  is independent of how the renderers are eventually shaped.

## Considered and not applicable

| Area | Why |
|---|---|
| Service boundaries, failure domains as deployment units | Nothing is deployed. The boundaries above are module boundaries. |
| Circuit breakers, bulkheads | One process, one operator, one call at a time. A circuit breaker needs a call volume this project does not have; `BR2.1`'s fail-fast is the correct pattern at this scale. |
| Load balancing, partitioning, auto-scaling | Fixed workload, no concurrency, no service. |
| Health checks | Nothing runs unattended to be checked. The run either completes or fails informatively. |
| Replication, failover, backup | The record is irreproducible evidence (`OC-1` forbids a cache replacing live calls) and is retained by being committed — that is the whole strategy. The generated world needs no backup because it regenerates from its seed. |
| Caching tiers | A response cache is `OQ4`, still open, and would belong to `RunRecordStore` rather than `ModelClient` if it existed (`components.md`) — because `ModelClient` must not hold a path that substitutes a cached answer for a live call. |

## Sources

- `../../../inception/units-generation/unit-of-work.md` §U2 — the three components and the full rendering
  surface assigned to this unit.
- `../../../inception/domain-design/components.md` — component boundaries, entity ownership, and the
  pre-assignment of a replay cache to `RunRecordStore` rather than `ModelClient`.
- `../nfr-design/security-design.md` — `D1`–`D6`, the defence-in-depth table, the T2 re-rating.
- `../nfr-requirements/security-requirements.md` and `../nfr-requirements/tech-stack-decisions.md` — the
  twenty-two requirements and the four stack decisions these components carry.
- `../functional-design/rules.md` and `functional-spec.md` — `BR3.1`–`BR3.8`, `W6`, `W7`.
- `../../../inception/contract-design/contract-summary.md` — `C6`, `C7`, `C8`, `C15`.

## Assumptions & Open Questions

- **A1 — the rendering surface is incompletely specified upstream**, per R-01 of the `functional-design`
  review and pending that stage's revision. What is settled is recorded above; Infrastructure Design should
  not treat `C8`'s two-method Protocol as the whole surface.
- **A2 — no concurrency is designed for, anywhere.** One operator, one process, one call at a time. The
  append-only record has no lock. If this project ever ran two harnesses in parallel, the record is the
  first thing that would need revisiting.
- **A3 — `OQ4` (replay cache) is open.** Its component home is pre-assigned to `RunRecordStore`; nothing is
  built.
- **A4 — "blast radius" is reinterpreted** as in-package impact rather than infrastructure impact, because
  this project has no infrastructure. Stated so the reframing is visible rather than looking like the
  conventional analysis was skipped.
