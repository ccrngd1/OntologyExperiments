# Technology Stack Decisions — unit `semantic-layer`

**This unit introduces no new dependency.** Every library it needs is already pinned and
already executed in this project's virtual environment, so nothing here has to be confirmed
real and published — it has been run. Seven decisions, `D1` through `D7`, all of them about
how to use what is already there.

## D1 — The query engine is `duckdb`, already pinned at `1.5.5`

**Decision.** Compile to DuckDB SQL and execute in-process against the generated warehouse
file. No second engine, no ORM, no query builder library.

**Why.** The warehouse is already a DuckDB file produced by the generator, and the contract
that carries it to this unit is fixed. An ORM would put a second query-construction
mechanism on the governed path, where the affirmed practice allows exactly two in the whole
codebase. A query-builder library would make the compiled text a function of that library's
version rather than of the definition data, which `NFR1.1` forbids.

**Consequences.** Money columns are `BIGINT` minor units, so a sum is exact and
order-independent — a float sum would be order-dependent and the measured row-ordering
instability is exactly the condition that varies the order. And DuckDB does **not** raise on
division by zero: it returns infinity, and zero over zero returns not-a-number. That
behaviour is why `NFR3.1` keeps the division outside the query.

**Rejected.** SQLite (the warehouse is not a SQLite file); pandas (would load the whole
table into memory and move the eligibility logic back into Python, which `BR1.1` forbids);
SQLAlchemy Core (a second construction mechanism for no gain).

## D2 — Definition 1 is compiled to SPARQL against the materialised graph

**Decision.** Five of the six denial-rate definitions compile to SQL against the warehouse.
`naive_header_with_front_end_rejections` compiles to SPARQL against the ontology unit's
materialised graph.

**Why.** Established by execution, not chosen for elegance. A front-end rejection was never
adjudicated and has no service lines, so the generator's loader emits **no warehouse row**
for it: measured 485 distinct claim identifiers against a true population of 500. Definition
1's denominator is every submitted claim. The warehouse is fixed at **one table** by an
acceptance criterion, so a second table is not available. The graph materialises all 500
claims including the 15 rejections and yields 125/500, matching the independent oracle
exactly.

**Consequences.** This unit constructs two kinds of query text. That is consistent with the
affirmed two-places-only rule, which is about **SQL** construction: the SQL-confinement scan
is explicitly never applied to SPARQL, precisely because a keyword scan would flag every
graph query in the ontology unit. Definition 1 pays the graph materialisation, **measured at
2.44 s** for 246,193 triples at the production world — cheap, and far from the slowest step.
The expensive step is loading the warehouse the other five definitions query: **79.02 s** for
39,605 rows. An earlier draft of these artifacts had that the wrong way round by a factor of 32.

**Rejected.** Amending the frozen warehouse contract to add a claim-header table — a redo
jump, and it would change the ungoverned harness's trap that a confirmed success criterion
depends on. Computing definition 1 in Python from the generated records — that is the
oracle's job, and using it here would make the exact diff compare code against itself.
Silently sourcing definition 1 from the warehouse — returns a believable 110/485 where the
truth is 125/500, and every other criterion would still pass.

## D3 — Definitions are data in the host language, not a separate file format

**Decision.** The seven metric definitions are declared as frozen dataclasses in Python,
composing enumerated column references and named value sets. Not YAML, not JSON, not a DSL.

**Why.** The definitions are the unit's content and have the highest change rate in the
package, so they need the strongest checking available. In-language declaration gets the type
checker, the enumerations, and the import graph for free: a definition citing a value set
that does not exist fails at import rather than at query time. A YAML file would need a
schema, a loader, and a validation layer to reach the same place, and the loader would be
new code on the governed path.

**Consequences.** "Definitions as data" means *data structures*, not *a data file*. Anyone
reading the requirement as promising an external file will not find one; that reading is
addressed here rather than left to be discovered.

**Rejected.** YAML or TOML definitions (a loader plus a schema to re-earn what the type
checker already gives); a small expression DSL (a parser is exactly the kind of free-text
path the governance constraint exists to remove).

## D4 — Predicates are emitted null-safe by construction, not by review

**Decision.** The compiler emits every exclusion in an explicitly null-admitting form. The
null-safety is a property of the emitter, not a convention the author remembers.

**Why.** Measured: `ADJ_TYP_CD` is null on **800 of 1,024 rows**, so a bare
`NOT IN ('R','D')` returned 26 rows where 826 is correct — a 97% loss of the eligible
population, expressed as a rate that is not obviously wrong on inspection. A convention
would have to be re-remembered for every exclusion in every future definition.

**Consequences.** The emitted SQL is more verbose than hand-written SQL would be. That is
the correct trade: the verbosity is mechanical and the silent wrong answer is not
recoverable.

**Rejected.** A review checklist (the defect is invisible on inspection — that is the whole
finding); coalescing nulls to a sentinel value at load time (would change the warehouse the
ungoverned harness sees, and that warehouse is a confirmed requirement).

## D5 — Values are bound; the query text holds only placeholders

**Decision.** Every value reaches the engine through a parameter sequence. The compiler never
interpolates a value into text.

**Why.** It is the affirmed practice, and it is checkable in a way that "we reviewed it" is
not: no element of the parameter sequence may appear anywhere in the query text.

**Consequences.** The compiled text is a pure function of the definition and the request
shape, not of the values, which is part of what makes `NFR1.1`'s identical-text claim
meaningful.

## D6 — The metric result is a frozen record with a discriminator, not a float

**Decision.** Return a frozen dataclass carrying the quantity group selected by an explicit
`result_kind` discriminator, the four provenance parts, and an `undefined_reason`. `ResultKind`
is a **plain enumeration with no decorator**.

**Why.** A bare float cannot express an undefined population, and a caller that cannot tell
undefined from zero will publish a zero — the exact condition a governed metric layer exists
to surface. The discriminator lets a consumer branch without importing the union's members
and survives serialization where a type check does not.

**The no-decorator part is a correction to a frozen contract.** `C11` declares
`@dataclass(frozen=True, slots=True)` on `class ResultKind(Enum)`. Executed, that raises
`AttributeError: 'dict' object has no attribute '_member_names'` — a dataclass decorator
cannot be applied to an enumeration. It parses, so a compile check would have passed it.
Everything else `C11` says about the field is adopted unchanged.

**Rejected.** Returning a float with a separate out-of-band undefined flag (two values that
can disagree); raising on an empty population (an empty population is an honest answer, not
an error, and raising would make it indistinguishable from a broken engine).

## D7 — Progress reporting is opt-in and routed through the existing renderer

**Decision.** Reuse the `foundations` unit's ASCII renderer, imported lazily, and report at
each definition boundary. Off by default.

**Why.** Materialising the graph for definition 1 at the production world is the slowest step
on this path, and a silent multi-second pass reads as a hang in a demo whose claim is rigour.
Lazily importing keeps this unit's import closure narrow. Off by default keeps the default
test output clean and keeps this unit's chatter out of the runner's rendering.

**Consequences.** Both directions need asserting — that progress appears when asked for, and
that **nothing** is printed when it is not — because a reporter that prints unconditionally
passes the first test and ruins every other one.

## Stack summary

| Concern | Choice | Status |
|---|---|---|
| Warehouse query engine | `duckdb==1.5.5` | Already pinned, already executed |
| Graph query engine | `rdflib==7.6.0` (via the ontology unit's traversal) | Already pinned, already executed |
| Definition declaration | Frozen dataclasses and enumerations, standard library | No dependency |
| Type checking | `mypy` over `meaninggate/` | Already configured |
| Lint and format | `ruff` at 88 columns | Already configured |
| Tests | `pytest` | Already configured |
| New dependencies | **none** | — |

## Sources

- `<record>/construction/semantic-layer/functional-design/rules.md` and
  `functional-spec.md` — the 34 rules and three workflows these decisions serve.
- `<record>/construction/semantic-layer/nfr-requirements/security-requirements.md` — the 32
  sub-requirements, and the verification script that measured `D1`, `D2` and `D4`.
- `<record>/inception/contract-design/contract-summary.md` — `C3` (one table, `BIGINT` minor
  units), `C9`, `C11` (the `ResultKind` defect), `C12`.
- `<record>/inception/units-generation/unit-of-work.md` — the `U5` notes and `ADR-014` on the
  resolved engine, `ADR-017` on the band.
- `aidlc/spaces/default/codekb/aidlc-trial/technology-stack.md` — the pinned stack.
- `requirements.txt` — the exact pins, all of which this unit reuses.
- **`./compiler-semantics-verification.py`** — executed 2026-09-25, exit 0. `D1`'s
  division-by-zero behaviour, `D2`'s missing-rows measurement and `D4`'s null-loss
  measurement all come from it or from the runs it reproduces.

## Assumptions & Open Questions

- **`D3` reads "definitions as data" as data structures rather than a data file.** The
  requirement's wording admits either. The reading is stated rather than assumed, because
  someone expecting an external definition file will not find one. If a later requirement
  needs definitions editable without a code change, this is the decision to revisit.
- **`D2` puts two query languages in one unit.** That is consistent with the affirmed rule,
  which governs SQL construction and explicitly exempts SPARQL, but it is worth flagging: a
  future reader counting query languages rather than SQL construction sites will think the
  rule is broken.
- **`C11`'s `ResultKind` remains wrong on disk.** The contract is frozen; the correction
  lives in `D6` and in the functional design. Anyone copying the snippet from `C11` gets a
  runtime error.
- **`D7` depends on the `foundations` unit's renderer**, which is complete. The lazy import
  degrades to silence if the renderer is unavailable, which is right for progress output and
  would be wrong for anything load-bearing — so nothing load-bearing uses that path.
