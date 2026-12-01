# Security Design — unit `ontology`

Seven design decisions translating this unit's 24 requirements into structure. The
unifying concern is narrower than "security": **this unit's job is to be a gate that
cannot pass while being broken**, and nearly every decision below exists to remove a
way the gate could look green while proving nothing.

That emphasis is earned rather than assumed. The `nfr-requirements` pass found three
separate formulations that would have produced exactly that failure, one of which was
live in a draft at the time. Each is closed structurally here rather than by a note
telling an implementer to be careful.

---

## D1 — Three outcomes as three types, discriminated without inspecting the type

**Decision.** The gate returns `Conformant | NonConformant | ValidationError` (`C10`),
each a frozen slotted dataclass carrying `outcome_kind` and `exit_status`. Callers
branch on `outcome_kind`, never on `isinstance`.

**Why a discriminator when the types already differ.** `U8` must distinguish a real
semantic violation from a gate that could not run, and it must do so across a module
boundary where the union's members are not necessarily imported. A discriminator field
makes that possible without `U8` importing three types to test against. It also
survives serialization, which `isinstance` does not — and `U8` reports outcomes.

**The failure it removes.** A gate that reported a broken shapes file as "no
violations found" would make `VC-4` pass while being entirely inert. With three
distinct outcomes and a discriminator, "could not run" has nowhere to hide: it is not
`Conformant`, and its `exit_status` is non-zero.

---

## D2 — Three library failures caught by name, one `try`, and a load-time pre-parse

**Decision.** The shapes file is **pre-parsed at load time**, and exactly one `try`
block wraps the load-and-validate sequence naming **three** exception types:

| Failure | Exception | Origin | Pinned |
|---|---|---|---|
| Shapes text is not valid Turtle | `rdflib.plugins.parsers.notation3.BadSyntax` | `rdflib` | `7.6.0` |
| SHACL parses but is invalid | `pyshacl.errors.ConstraintLoadError` | `pyshacl` | `0.40.1` |
| An `sh:select` body is not valid SPARQL | `pyparsing.exceptions.ParseException` | `pyparsing` | `3.3.3` |

All three map to `ValidationError` with `error_cause` set. Anything else propagates.

**The third type was found by testing the assumption that the first two were
exhaustive — and they were not.** An earlier revision of this decision named two types
and flagged the third case as untested in `A3`. Measured: a shapes file whose Turtle
parses cleanly but whose `sh:select` body is invalid SPARQL raises
`pyparsing.exceptions.ParseException`, which is **not** an instance of any
`pyshacl.errors` class and **not** a `SyntaxError`. Under the two-type design it
propagated uncaught, breaking `D1`'s three-outcome contract at precisely the "gate
could not run" case that `FR5.6` requires to be a `ValidationError`. Author and
reviewer confirmed it independently by execution.

**Naming a `pyparsing` type is defensible because `pyparsing==3.3.3` is pinned
directly** in `requirements.txt` rather than left as an unpinned transitive dependency
of `rdflib`. Unpinned, naming it would be reaching into another library's internals;
pinned, it is a declared dependency like the other two.

**Pre-parsing makes the failure attributable.** Every `sh:select` body is checked at
shapes-load time with `rdflib.plugins.sparql.prepareQuery` — measured: it accepts a
valid body and raises `ParseException` on an invalid one. That turns a late crash
somewhere inside validation into an early `ValidationError` naming **which shape** is
broken, which is what a reader needs and what the bare exception does not provide.

**Exhaustive over measured failures, not over all failures.** Three modes have now been
tested. A fourth, if one exists, propagates — and propagating is the right default,
because returning `ValidationError` for an unrecognised fault would claim the gate
understood something it did not. The named tuple is the contract; it grows when a new
mode is *measured*, never by widening to `except Exception`.

**Never a bare or broad `except`** (`BR2.3`, `NFR16.3`). This is the single most
important structural rule in the unit, and it is the one a well-meaning
`except Exception` would silently undo: a gate that "fails" because its shapes file
would not parse satisfies `VC-4`'s letter while proving nothing.

**Three libraries, three types, and `AC3.3.5` exercises only the first.** That
asymmetry is the design risk, and it is what let the original two-type design look
complete: a handler naming only `BadSyntax` passes the criterion's test and still
crashes the run on a shapes file that parses — which is the **more likely** defect in
practice, because a shapes file usually parses. All three are named and each gets its
own test.

**The general lesson, since this is the second time this project has hit it:** an
exhaustiveness claim over exception types spanning several libraries is exactly the
kind that looks complete and is not. Each library contributes its own error
vocabulary, and a dependency can contribute one nobody declared — here `pyparsing`,
reached through `rdflib`'s SPARQL parser.

**An AST check, not a code-review promise.** The absence of a broad `except` around
the validation call is asserted by scanning the module's syntax tree, as `U3` asserts
its own structural properties. A rule this easy to violate by accident needs a
mechanical guard.

---

## D3 — Shapes are data, named, and constrained at node level

**Decision.** The shapes graph is a Turtle file shipped in the package. Every shape is
a named `sh:NodeShape` whose IRI local name is its `violation_shape_name`, and every
constraint attaches at **node level** — `sh:not`, `sh:and`, `sh:or` or `sh:sparql`.
No shape attaches its constraint with a top-level `sh:property`.

**This is a correctness constraint, not a style rule** (`NFR16.1`). Measured: with a
top-level `sh:property`, `pyshacl` reports `sh:sourceShape` as a **blank node**. `C10`
requires `violated_shape_names` and `AC3.3.1` requires the gate to *name* the violated
shape; a blank-node identifier is not a name. The natural idiom yields a gate that
reports violations it cannot identify.

**The inner shape of an `sh:not` states the VIOLATION condition** (`BR2.12`,
`NFR16.2`). `sh:not [X]` reports when the focus node *conforms* to `X`. An inverted
formulation flagged **2,000 of 2,000 claims in a clean world** and would have passed
all three `VC-4` rejection tests. Only the clean control caught it.

**Shapes as a data file rather than as constructed strings** keeps the gate's rules
reviewable by someone who reads SHACL and not Python, and it means the
`ValidationError` path has something real to fail on — an unparseable *file*, which is
what `AC3.3.5` tests.

---

## D4 — Materialisation is the single entry point, and IRIs are derived

**Decision.** `DomainOntologyModel` owns record-to-instance materialisation.
The gate and the traversal consume a graph; neither constructs one.

**One loader, because two would drift** (`BR1.2`). With two, the gate could validate a
graph shaped differently from the one the traversal walks, and every cross-check
between them would be comparing two worlds. It also keeps the gate runnable with no
traversal module present, which `US3.3` requires and `D5` enforces.

**IRIs are deterministic functions of the record identifiers they represent**
(`NFR1.1`). No counter, no `uuid4`, no built-in `hash()` — `hash()` over a `str` is
per-process randomised, so a sub-seed derived from it would break reproducibility
*intermittently and only across process boundaries*, which is the worst failure mode
available. `U3` already carries an AST scan for `hash(`; this unit extends it to cover
`datetime.now`, `date.today`, `time.time` and `uuid`.

**Why determinism matters here rather than only in `U3`.** `VC-2` requires run-to-run
identity of the governed answer, and a `GraphPath` is part of that answer. Minted from
a counter, every path would differ between runs while describing the same traversal —
and no test of the numeric rate would notice.

---

## D5 — The gate's import closure excludes the traversal, and the register excludes everything

**Decision.** Two import boundaries, both asserted by an import-graph walk over the
package tree rather than described:

| Boundary | Asserted property |
|---|---|
| Gate standalone (`BR2.8`, `NFR8`) | The gate reaches `DomainOntologyModel` and `U3`'s records, and **no** traversal, semantic-layer or harness module |
| Register unreachable (`NFR4.4`) | Nothing in this unit re-exports `U3`'s `column_register`, and this unit's closure does not reach it |

**The gate boundary buys a real capability**: `VC-4` can be proved before any
governed-answer machinery exists. It also bounds what a gate failure can implicate.

**`U3` established the pattern and one of its traps.** An eager `__init__.py`
re-exporting the public surface put `warehouse` into the manifest's import closure and
broke `AC9.1.1`/`AC9.1.2`, because importing any submodule executes the package's
`__init__`. This unit's `__init__.py` uses the same PEP 562 lazy `__getattr__`, for the
same reason: a package that eagerly imports its own gate cannot have a gate with a
narrow closure.

---

## D6 — Traversal parameters are enumerated or minted, and SPARQL is built from neither caller nor model text

**Decision.** Every traversal takes an enumerated `TraversalName` or `ExpectedRelation`
plus a minted identifier typed as a `NewType` alias. No traversal signature accepts a
free-text query, a query fragment, or an arbitrary predicate.

**The `NewType` aliases are the enforcement mechanism** (`C9`, amended 2026-09-24).
`NodeIri`, `CohortIdentifier`, `PolicyIdentifier` and `SectionIdentifier` are
`NewType` over `str`, so `mypy` rejects passing a bare `str` where a minted identifier
is required. That is what makes "this IRI came from the ontology" *enforced* rather
than commented — the original `C9` carried exactly that claim as a comment beside a
`str` annotation.

**This unit sits in the SQL scan's blind spot and must close it itself** (`BR1.4`,
`BR1.5`, `D6`). `AC9.2.2` states the SQL confinement scan "is never applied to
SPARQL", and that scoping is right: a keyword grep for `SELECT` would flag every
governed graph query. But it means the protection the rest of the codebase gets from
that scan does not extend here, so the protection is **replaced** rather than
inherited — enumerated parameters, minted IRIs, and no database driver imported at all.

**SPARQL injection is the threat this closes**, and it is not hypothetical: the
governed path exists to demonstrate that a model chooses among enumerated operations
instead of composing queries. A free-text traversal parameter would make that claim
false while every other test passed.

---

## D7 — Long validation passes report progress

**Decision.** A gate run emits a progress line at each stage boundary — shapes loaded,
graph materialised, validation started, outcome — on the `foundations` render path.

**Measured, and this is why it is a design decision rather than a nicety.** The adopted
four-shape gate costs 3.66 s at 500 claims, 8.83 s at 1,200 and 14.76 s at 2,000, and
roughly 148 s at the default 20,000-claim world. `NFR15` requires that no interval
longer than one model call passes without output; a silent two-minute validation pass
violates that and, worse, **reads as a hang** in a demo whose entire claim is rigour.

**It also routes through `foundations` rather than printing directly**, so the ASCII
assertion and the terminal-capability resolution already built there apply. This unit
renders nothing itself (`NFR14` is `N/A` here) — it hands values to a renderer.

---

## Defence in depth

The gate's integrity does not rest on any single mechanism, and the layers fail
independently:

| Layer | What it catches | Would survive if the others failed? |
|---|---|---|
| Named node-level shapes (`D3`) | A violation that cannot be named | Yes — structural, in the shapes file |
| Clean control (`AC3.3.4`) | A gate that rejects everything | Yes — it is a separate test with the opposite expectation |
| Per-shape independent tests | A gate that detects one shape and misses two | Yes — three separate tests |
| Oracle comparison (`U3`'s `BR3.3`) | A gate that reports the *wrong* shape | Yes — compares against the injector's own record, not the gate's view |
| Two named exception types (`D2`) | A gate that crashes, or that swallows a tooling fault | Yes — two independent tests |
| AST scan for broad `except` | A later edit re-introducing `except Exception` | Yes — mechanical, runs on every suite |

**The clean control is the load-bearing one.** Three of the six layers above would
have passed the inverted-`sh:not` formulation; only the clean control failed it.

---

## Considered and rejected

**OWL reasoning to enforce the disjointness axiom.** `owlrl` is pinned and is the
obvious tool. Measured: its OWL RL closure expanded a graph from 5 to 126 triples and
produced **zero** `rdf:type owl:Nothing` assertions on the inconsistent instance, and
`pyshacl` with `inference='owlrl'` reported `Conforms: True`. The closure visibly does
work, which is what makes the route dangerous — an implementer would believe the axiom
was enforced. `AC7.2.2` is met by a named SHACL shape instead. `owlrl` stays pinned
with no load-bearing role, disclosed so its presence is not read as reasoning.

**Core SHACL for the coverage-span shape.** 97× faster, and **unnameable**: it requires
denormalising the span's dates onto the claim and attaches with `sh:property`, which
reports a blank `sh:sourceShape`. Correctness and nameability are contractual; speed is
not. That shape keeps `sh:sparql`.

**A single combined dirty fixture** for the three shapes. Rejected by `BR3.2` upstream
and by arithmetic: a combined fixture passes even if two of the three are never
detected.

**Validating the full 20,000-claim world in the test suite.** ~148 s per gate run × four
runs is not a suite anyone keeps. `AC3.3.4`'s own word "small" is the requirement, and
the pressure a slow suite creates falls on the suite rather than on the world — which
is the wrong thing to give way.

**A broad `except` with re-raise for logging.** Tempting and wrong: it changes which
exceptions are *observed* as caught, and the AST scan cannot distinguish a re-raising
handler from a swallowing one without dataflow analysis. The two named types cost
nothing and need no exemption.

---

## Sources

- `../nfr-requirements/security-requirements.md` — the 24 requirements across 10 NFR
  groups, including `NFR16` (gate integrity) which these decisions implement
- `../nfr-requirements/tech-stack-decisions.md` — D1 through D6, the measured
  formulation and performance decisions this design carries into structure
- `../nfr-requirements/shacl-formulation-verification.py` — the executable evidence
  behind `D3`'s two constraints and the rejected OWL-reasoning route
- `../functional-design/functional-spec.md` — the five workflows, the corrected
  four-shape table, `OQ-U4-1`
- `../functional-design/rules.md` — `BR1.2`–`BR1.5`, `BR1.7`, `BR2.1`–`BR2.12`,
  `BR3.1`, `BR3.10`
- `../../../inception/contract-design/contract-summary.md` — `C9` **as amended
  2026-09-24** (the four `NewType` aliases), `C10`
- `../../synthetic-data/nfr-design/security-design.md` — the lazy `__init__.py` pattern
  and the import-closure assertions this unit reuses, including the trap `U3` hit
- `aidlc/spaces/default/memory/team.md` — the affirmed practices on never wrapping the
  validation invocation in a broad `except`, on negative controls, and on errors
  surfacing at integration boundaries

## Assumptions & Open Questions

**A1 — `D7`'s progress output depends on `foundations`' render path**, which exists and
is tested (`output_vocabulary`, 4 renderers, ASCII asserted). If a later change makes
that path unavailable, `D7` degrades to silence rather than to a crash — acceptable,
but it means `NFR15.1` is satisfied by a dependency rather than by this unit alone.

**A2 — The shapes file's location inside the package is not fixed here.** It must be
importable data rather than a path resolved at runtime, so that `LC-2`'s clean-clone
run finds it; `importlib.resources` is the obvious mechanism. Left to code generation
because it is a packaging detail, not a security boundary.

**A3 — `D2`'s exhaustiveness was tested after the first revision, and the test found a
third type.** The earlier text flagged an invalid-SPARQL `sh:select` body as untested
and predicted it would propagate. It does, as `pyparsing.exceptions.ParseException`,
and `D2` now names it and pre-parses to make it attributable. The residual claim is
narrower and honest: the outcome set is exhaustive over **three measured** failure
modes, and an unmeasured fourth would propagate rather than be mislabelled. Left as an
assumption because "no fourth mode exists" is not something this stage can establish.

**A4 — `D5`'s register-unreachability assertion is weaker here than it will be in
`U7`.** The ungoverned harness does not exist, so what can be asserted now is that
this unit does not reach `U3`'s register. The full property — that nothing on the
ungoverned path reaches it — remains an obligation on the unit that builds the harness,
as `../functional-design/traceability.json` records under `BR4.3` and `NFR4.1`.

**A5 — No decision here fixes how the gate is invoked by `U8`.** `C10`'s outcome union
is the contract; whether `U8` calls the gate directly or through a runner is `U8`'s
design. Stated because `AC9.4.1`'s register of gates-with-controls will need to name
the invocation, and that naming is not this stage's.
