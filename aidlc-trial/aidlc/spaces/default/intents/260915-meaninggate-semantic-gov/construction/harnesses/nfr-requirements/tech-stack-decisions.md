# Technology Stack Decisions — unit `harnesses`

**The headline decision is that this unit selects nothing new.** Every technology it needs is
already chosen, already pinned, and already built against: U2's model client, U3's confined DuckDB
connection, U5's semantic layer, U4's graph traversal. A harness is exactly the kind of component
where an agent framework gets adopted casually, so the decision not to adopt one is recorded here
as a decision rather than left as an absence.

| Decision | Choice | Alternative rejected |
|---|---|---|
| `D1` | No agent framework; the loop is written directly | LangChain, LlamaIndex, Strands, Bedrock Agents |
| `D2` | Model access through U2's existing `ModelClient` | A second client configured in this unit |
| `D3` | Warehouse access through U3's `open_confined_connection` | A connection opened here |
| `D4` | Governed tools as plain typed callables | A tool-registry abstraction or decorator framework |
| `D5` | Tool-argument coercion by hand at one site | `pydantic`, `attrs` validators, or JSON-schema validation |
| `D6` | Rate extraction by explicit parsing in U2 | An LLM-based extraction pass |
| `D7` | Progress to `stderr` via the pattern U4 established | `logging`, `rich`, `tqdm` |
| `D8` | Sequential iterations | `asyncio` or a thread pool |

---

## `D1` — No agent framework

**Chosen: write the agent loop directly against U2's client.**

The loop is genuinely small: send the question and the tool list, receive either prose or a tool
call, run the tool, send the result back, repeat to a ceiling. `W1` and `W2` specify it completely
in a dozen numbered steps.

Rejected: every agent framework. Four reasons, in descending force.

1. **`TC-2`/`TC-3` make each addition expensive and auditable.** Every dependency is pinned exactly
   and must be verified real and published. A framework brings a transitive tree, and the project's
   forbidden rule against fabricated or unverified package names applies to all of it.
2. **`NFR8.1` requires the default test command to make no live call and need no credentials.**
   Frameworks commonly resolve credentials or construct clients at import, and this project has
   already been bitten by module-level side effects at import once.
3. **A framework owns the retry and error semantics that `BR6.5` and `AC4.3.2`-`AC4.3.4` specify
   precisely.** U2's client already classifies errors into the retryable and fatal partitions that
   `BR2.3` now branches on, and it appends to the record as it goes. A framework's own retry layer
   would sit on top, multiply the attempt count, and make `retry_attempts` wrong — which is a
   recorded measurement, not a log line.
4. **`AC9.2.3` requires every governed tool parameter to resolve to an `Enum`, a `Literal`, or a
   dataclass of those, checked by `typing.get_type_hints`.** A framework that wraps tools in its own
   descriptors changes what that check sees.

The cost is real and should be stated: we write and test the loop, the ceiling, and the tool
dispatch ourselves, and a framework would have given us those. For a twenty-three-call demonstration
with two tool surfaces, that is a smaller cost than four constraints' worth of friction.

## `D2` — One model client, U2's

**Chosen: both harnesses take the same `ModelClient` instance.**

`TC-5` and `AC8.1.3` require identical model identifier and temperature on both sides, because
otherwise a divergence in the answers is attributable to the model rather than to semantics — which
would void the entire demonstration.

`BR3.3` makes this **structural rather than checked**, and it is the one rule in this unit that
review verified as genuinely structural: `ModelClient.invoke` takes no model or temperature
parameter, both are read off a single configuration, and `append_iteration` re-checks them against
the run header. Two temperatures are unrepresentable from one client.

Rejected: a client per harness, even with shared configuration. Shared configuration is a convention
someone can break; one instance is a shape that cannot express the error.

## `D3` — The confined connection, and only for the ungoverned side

**Chosen: `open_confined_connection` for the ungoverned harness; no connection at all for the
governed one.**

The governed harness reaches the warehouse only through U5's executor (`BR4.3`), so it holds no
connection and imports no database driver. The cursor-execute call and the driver import are
confined to U5, and that confinement is one of `AC9.2.2`'s two scans.

For the ungoverned side, `NFR12.2`'s measurement is the justification, and the negative control in
`security-requirements.md` is why the *confined* connection rather than merely a read-only one:
`read_only=True` alone still permits arbitrary file read and file write from model-authored SQL.
Both mechanisms are required and they cover disjoint threats.

## `D4` — Governed tools as plain typed callables

**Chosen: four ordinary functions with enumerated parameter types, enumerated as
`GovernedToolDescriptor` records.**

`AC9.2.3` is checked by resolving type hints over the tool surface, and `AC8.1.5` renders the tool
names for a reader. Both want the surface to be *inspectable*: a list of callables whose annotations
mean what they say, and a parallel data structure that can be counted and printed.

Rejected: a registry or decorator abstraction. It would add indirection between the annotation and
the check, for four tools.

Worth noting against `C11`'s recorded correction: a decorator on an `Enum` parses and then raises at
execution, which is the kind of failure a framework-shaped tool surface invites and a plain callable
cannot have.

## `D5` — Coercion by hand, at exactly one site

**Chosen: one function that converts the model's string arguments to this unit's enumerated types,
rejecting anything outside an enum.**

This is `BR4.5` and `BR4.6`, and it exists because review found that `AC9.2.3`'s type-hint check
proves something about annotations and nothing about what the model sent. The built transport carries
tool arguments as `tuple[tuple[str, str], ...]` and its tool list as names only, with no schema —
so **every governed invocation begins as a pair of strings**, and the coercion site is where `TC-8`
actually holds.

Rejected: `pydantic` or JSON-schema validation. Three reasons:

- It is a new pinned dependency for a job that is `EnumType(value)` in a `try` block over four
  tools with a handful of parameters between them.
- `BR4.6` requires a rejection to be **returned to the model as a tool result** naming the legal
  values, not raised. A validation library's natural behaviour is to raise, and its error text is
  written for developers rather than for a model that must choose again.
- Confining coercion to one site is itself checkable by an AST scan (`W3`). A library's coercion
  happens wherever a model is declared, which is the opposite of one site.

## `D6` — Extraction by explicit parsing, in U2

**Chosen: one deterministic parsing function, living in U2 beside the run record.**

Two separate decisions, both forced.

**Why U2:** `RunIteration` carries `answer_value` — the verbatim prose — and no numeric field, so
the extracted rate reaches no file. U8 is the only unit permitted to compute the distribution and is
forbidden from importing the ungoverned harness (`AC9.2.1`), so it cannot reuse this unit's
extractor. U2 is the one place both units may reach. This was a human decision at review, taken in
preference to amending frozen `C6`.

**Why explicit parsing rather than a model:** an LLM extraction pass would add model calls that
`FR9.3`'s fixed 23-call default does not budget, would be non-deterministic against `TC-7` and
`NFR2`, and would put a second model's judgement inside the measurement of the first. `BR2.6`'s
"exactly one figure or none" rule is a few lines of regular expression over a percentage.

## `D7` — Progress to `stderr`, in U4's pattern

**Chosen: direct writes to `stderr`, silent by default, enabled explicitly.**

`NFR15` requires progress at each iteration boundary so no interval longer than one model call
passes without output — twenty sequential live calls being the longest silent stretch in the demo.
`NFR14.1` requires ASCII within eighty columns.

Rejected: `logging` (configuration a library should not impose on its host), `rich` and `tqdm` (new
dependencies, and both emit control sequences that `NFR14.1` forbids). U4's gate already established
this pattern with a progress width constant and silence by default; matching it is cheaper than
inventing a second convention, and `NFR15.3`'s silence-by-default is what keeps test output clean.

## `D8` — Sequential iterations

**Chosen: run the twenty ungoverned iterations one after another.**

Concurrency is tempting — twenty live calls at realistic latency is minutes of wall clock — and it
is **not** a free code-generation choice. Review established two obstacles:

- `RunRecordStore` is **not synchronised**. `_append` opens the file per call and its
  seen-identifier set is an unguarded `set`, so concurrent appends race on both the file and the
  distinct-provider-identifier invariant that `AC2.2.2` depends on.
- The record's line order would become completion order rather than ordinal order.

Identifier determinism would survive, because identifiers derive from the ordinal. The invariant
would not. Making this concurrent therefore requires a lock in U2's store — another unit's change —
and is recorded here as a deliberate decision rather than an oversight.

---

## Versions, for the record

Nothing here is new. This unit's entire stack:

| Component | Version | Owner | Why this unit touches it |
|---|---|---|---|
| Python | 3.11 floor; 3.12.13 verified | `TC-1`, `NFR10` | Both harnesses |
| `duckdb` | 1.5.5, exactly pinned | U3 | The confined connection only |
| Model provider SDK | as pinned by U2 | U2 | Through `ModelClient`, never directly |
| standard library | — | — | The loop, the coercion, the parsing |

`rdflib`, `pyshacl` and `owlrl` are **not** in this unit's stack: the governed harness reaches the
graph through U4's traversal rather than the triple store, and the ungoverned harness must not reach
it at all (`BR1.2`).

### On the reverse-engineered stack baseline, which is now stale

`aidlc/spaces/default/codekb/aidlc-trial/technology-stack.md` is this stage's brownfield input, and
it must be read with its own warning in mind rather than as current state. It was scanned at commit
`ace5e59` and records, accurately for that commit: Python **3.9.25** as the only interpreter, **zero
third-party libraries**, no test framework, and the intended stack as "decided but not adopted —
zero of it exists today".

**All three of those facts have since changed**, and this unit plans against the current reality
rather than that snapshot:

| Baseline at `ace5e59` | Now |
|---|---|
| Python 3.9.25, the only interpreter | 3.12.13 in the project virtual environment, `TC-1`'s 3.11 floor met |
| Zero third-party libraries | `duckdb`, `rdflib`, `pyshacl`, `owlrl`, `pyparsing` exactly pinned |
| No test framework | `pytest` pinned, with a suite of 293 passing tests |
| Intended stack not adopted | Five units built against it |

The baseline is cited here rather than ignored because it is what makes `D1`'s cost argument
concrete: this project began with **zero** third-party dependencies and has added five deliberately,
each pinned and justified. Adding a sixth for an agent loop that `W1` specifies in a dozen steps
would be the first addition not forced by a constraint. The codekb file is not edited here — it is a
scan artifact of a specific commit, and rewriting it would destroy the baseline it exists to be.

## Sources

- `../functional-design/rules.md` — `BR1.2`, `BR1.4`, `BR2.3`, `BR2.6`, `BR2.9`, `BR2.11`, `BR3.3`,
  `BR4.1`, `BR4.3`, `BR4.5`, `BR4.6`, `BR6.5`, `BR6.8`; `../functional-design/functional-spec.md` —
  `W1`, `W2`, `W3`, `S1`, `S2`; `../functional-design/entities.md`.
- `./security-requirements.md` — `NFR8.1`, `NFR10.1`, `NFR11.1`, `NFR12.2`, `NFR14.1`, `NFR15.1`–
  `NFR15.3`, and the measured confinement tables `D3` rests on.
- `./confinement-verification.py` — executed, 18 checks, exit 0.
- `<record>/inception/requirements-analysis/requirements.md` — `FR9.3`'s 23-call default, `NFR8`,
  `NFR10`–`NFR15`.
- `<record>/inception/contract-design/contract-summary.md` — `C6` (the record's format and its
  definition of a retry), `C11` (the decorator-on-`Enum` correction), `C12`, `C13`, `C16`.
- `<record>/ideation/feasibility/constraint-register.md` — `TC-1`, `TC-2`, `TC-3`, `TC-5`, `TC-7`,
  `TC-8`, `TC-9`, `OC-1`, `VC-2`.
- `aidlc/spaces/default/memory/project.md`, `team.md` — exact pins, verified-published packages,
  model access failing closed, no cached response, owned randomness.
- **Read from the built source**: `meaninggate/foundations/model_client.py`
  (`ModelClient.invoke`'s signature, `ToolCall.arguments`, the error classification and retry
  ceiling), `meaninggate/foundations/run_record.py` (`RunIteration`'s fields, `_append`'s per-call
  open, the unguarded seen-identifier set), `meaninggate/synthetic_data/warehouse.py`
  (`CONFINEMENT_SETTINGS`, the two connection factories).

## Assumptions & Open Questions

- **`D1` is the decision most likely to be revisited during code generation**, because writing a
  correct agent loop is more work than it looks and a framework would supply one. The four
  constraints above are the argument; if a framework is adopted later it must be pinned exactly,
  verified published, shown to construct no client at import, and shown not to wrap governed tools
  in a way that defeats `AC9.2.3`'s check.
- **`D5`'s rejection list assumes the governed parameter set stays small.** Four tools with
  enumerated parameters is hand-codeable. If the tool surface grew substantially, a schema-driven
  approach would become the better trade — but `BR4.6`'s return-to-model behaviour would still have
  to be preserved.
- **`D7` assumes U4's progress pattern is the right one to copy.** It is the only such pattern in
  the codebase, so consistency and correctness point the same way here; if U9's runner establishes a
  different terminal convention, this unit should follow the runner rather than the gate.
- **The provider SDK version is U2's to state, not this unit's.** It is referenced rather than
  quoted here deliberately, so the two documents cannot disagree about a pin.
- **`D8` is a specification, not a preference.** Anything concurrent needs the U2 lock first; a code
  generator that parallelises the loop without it produces a race on the one invariant that proves
  twenty distinct calls happened.
