# Technology Stack Decisions — unit `ontology`

**This unit adds no dependency.** `rdflib`, `pyshacl` and `owlrl` are already
pinned in `requirements.txt` and were installed and exercised during this stage:

| Package | Pin | Role | Verified |
|---|---|---|---|
| `rdflib` | `7.6.0` | In-process RDF graph and SPARQL (`TC-4`) | imported and executed |
| `pyshacl` | `0.40.1` | SHACL validation — the gate *is* a SHACL gate (`TC-4`) | imported and executed |
| `owlrl` | `7.6.2` | OWL RL reasoning | imported and executed — **and found not to do the job it was presumed to do**, see D2 |

`TC-4` settled `rdflib` and `pyshacl` at intent capture; neither was ever an open
decision. What *was* open, and is settled here by measurement, is **how the shapes
are written** — which turns out to matter more than which library validates them.

---

## D1 — Shapes are node-level core constraints, except one

**Decision.** Three of the four named shapes are expressed as node-level
`sh:not [ sh:and ( … ) ]` over core SHACL constraints. The coverage-span shape is
expressed as `sh:sparql`. No shape attaches its constraint with a top-level
`sh:property`.

**Measured, on a 1,200-claim world (2,428 lines, 22,882 triples):**

| Formulation | Time | Names the shape? | Correct? |
|---|---|---|---|
| `sh:sparql` (denied-line rule) | 9.26 s | yes — IRI | yes |
| node-level core (same rule) | 0.60 s | yes — IRI | yes |
| top-level `sh:property` (span rule, denormalised) | 0.12 s | **no — blank node** | yes |
| node-level core with the inner shape inverted | fast | yes | **no — flags clean data** |

**The speedup is 15.5×** and it is not a micro-optimisation. `sh:sparql` re-runs
its `SELECT` once per focus node, so its cost tracks the number of targeted
instances rather than the size of the graph. That is visible in the scaling: from
500 to 2,000 claims the triple count grew 1.7× while validation time grew 4.0×.

**Why the coverage-span shape stays `sh:sparql`.** It compares a value on the claim
against two values on a coverage span reached through a property, and no core SHACL
constraint component expresses a comparison across a path — `sh:lessThanOrEquals`
compares two properties of the *same* focus node. Expressing it in core SHACL
requires denormalising the span's dates onto the claim, and the denormalised form
attaches with `sh:property`, which makes the violated shape unnameable (D3). Of the
three properties this shape needs — correct, nameable, fast — `sh:sparql` gives the
first two and no formulation gives all three. Correctness and nameability are
contractual (`C10`, `AC3.3.1`); speed is not.

**Consequence.** This supersedes the frozen `functional-design/functional-spec.md`
shape table, which lists `sh:sparql` for all three `VC-4` shapes. That artifact is
frozen, so the correction is owed rather than applied; this decision and its
evidence are the record of which one is right.

---

## D2 — The disjointness axiom is enforced by a shape, not by `owlrl`

**Decision.** `AC7.2.2`'s requirement that the gate detect data typing a rejection
as a denial is met by a named SHACL shape, not by OWL reasoning.

**Measured.** `owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(graph)` on a
graph asserting an instance as both `DenialClass` and `RejectionClass`, with
`owl:disjointWith` declared between them, expanded the graph from 5 triples to 126
and produced **zero `rdf:type owl:Nothing` assertions on the instance**. `pyshacl`
with `inference='owlrl'` reported `Conforms: True`. The reviewer reproduced this
independently and added the detail that the three `owl:Nothing` triples a first
scan appeared to find are structural meta-axioms about `owl:Nothing` itself, not
type assertions.

**Why this matters more than it looks.** `owlrl` is pinned, so it is the obvious
tool to reach for, and **the closure visibly does work** — 121 new triples. An
implementer would reasonably conclude the reasoner was enforcing the axiom. It is
not. A named shape using `sh:not` with `sh:class` does detect it and reports
`rejection_typed_as_denial` as an IRI.

**`owlrl` is therefore retained as a pin but has no load-bearing role in this
unit.** It is left in `requirements.txt` because removing a pin is a change to a
`TC-2`-governed file for no benefit, and because a later unit may want RDFS
entailment. Nothing in this unit's gate depends on it. Recorded so a reader does
not infer from its presence that reasoning is doing work here.

---

## D3 — `sh:sourceShape` nameability is an authoring constraint

**Decision.** Every shape is a named `sh:NodeShape` whose constraint is attached at
node level. This is `NFR16.1`.

**Measured.** With a top-level `sh:property`, `pyshacl` reports `sh:sourceShape` as
a **blank node** — observed value `n9d3923df257b41e6b1db38ed1721ad92b1`. With a
node-level constraint on a named shape it reports the IRI, whose local name is
exactly the `violation_shape_name` the gate must report.

`C10` requires `violated_shape_names`; `AC3.3.1` requires the gate to *name* the
violated shape. A blank-node identifier is not a name, so the natural idiom
produces a gate that reports violations it cannot identify — and the test comparing
its report against `U3`'s injector oracle could never have passed. This is an
authoring constraint rather than a style preference.

---

## D4 — `sh:not` takes the violation condition, and only a clean control catches it otherwise

**Decision.** Where a shape is `sh:not [ … ]`, the inner shape states the
**violation** condition. This is `NFR16.2`.

**Measured, and the failure was realised during this stage rather than imagined.**
An inner shape stating the *healthy* condition — "effective date ≤ service date ≤
termination date" — inverts the gate: `sh:not [X]` reports a violation when the
focus node *conforms* to `X`, so the gate flagged **2,000 of 2,000 claims in a
clean world**.

That formulation would have passed **all three** `VC-4` rejection tests, because a
gate that rejects everything rejects the dirty fixtures too. Only the clean control
(`AC3.3.4`) distinguished it from a working gate. This is the clearest evidence in
this project so far for the affirmed practice that every gate gets a negative
control.

---

## D5 — The gate's working set is a small world

**Decision.** The gate validates a small generated world in its tests and in the
demo path, not the default 20,000-claim world. This is `NFR9.2`.

**Measured — the ADOPTED formulation (three core shapes plus one `sh:sparql`), one
consistent series: same materialisation, same four shapes, clean world:**

| Claims | Lines | Triples | Four-shape gate |
|---|---|---|---|
| 500 | 1,024 | 17,430 | **3.66 s** |
| 1,200 | 2,428 | 22,882 | **8.83 s** |
| 2,000 | 3,998 | 29,004 | **14.76 s** |
| 20,000 | 39,609 | ~253,000 | **~148 s** (estimated — see `A2`) |

Linear in claims: 500 → 2,000 is 4.0× the claims and 4.03× the time.

**These figures supersede an earlier draft of this table**, which mixed runs taken
under two different materialisation shapes and so read non-monotonically — 500
claims appearing *slower* than 1,200. Two series were being presented as one. The
table above is a single series; the comparison below is the other one, kept
separate rather than interleaved.

**For contrast, the all-`sh:sparql` baseline** — the formulation the frozen
functional-spec's shape table implies — costs **46.2 s at 2,000 claims**, against
14.76 s for the adopted mix. Per-shape costs there are **additive**: the four
measured individually summed to 46.23 s versus 46.16 s measured together, so there
is no batching benefit to find and the saving has to come from the formulation.

`AC3.3.4` already says "a **small** clean generated world", and these figures are
why that wording is load-bearing rather than incidental. `VC-4` needs four gate
runs (three dirty fixtures plus the clean control); at the default world size that
is minutes per run and the everyday suite would become unusable, which pressures
exactly the wrong thing — the suite would get trimmed rather than the world.

**If the gate is ever required to validate the full default world**, the budget is
roughly 150 s with the adopted formulation, and `NFR15.1` then requires progress
output so a long silent pass is not read as a hang. That is a planning figure, not
a reason to weaken the gate.

---

## D6 — SPARQL is excluded from the SQL scan, and this unit closes the hole itself

`AC9.2.2` states the SQL confinement scan "is about SQL and is never applied to
SPARQL", and scopes itself to database-cursor `execute` call sites. That is the
right scoping — a keyword grep for `SELECT` would flag every governed graph query,
which is the module the constraint exists to protect.

But it leaves this unit outside the protection the scan gives the rest of the
codebase, so the protection is replaced rather than assumed: every traversal takes
an enumerated `TraversalName` plus an IRI the ontology minted, and no traversal
signature accepts a free-text query, a query fragment, or an arbitrary predicate.
This unit imports no database driver at all.

**One consequence of the human's `OQ-U4-1` decision lands here.** Minted
identifiers become `NewType` aliases over `str`, so `mypy` rejects passing a bare
`str` where an IRI is required. That is the mechanism by which "the IRI came from
the ontology" is enforced rather than commented. It is pending the `C9` amendment.

---

## The consumed codebase snapshot is a pre-Construction baseline, and it is stale

This stage consumes `aidlc/spaces/default/codekb/aidlc-trial/technology-stack.md`.
It is the **brownfield scan taken before Construction began**, and almost every
fact in it about the stack has since been superseded by this project's own work.
Recorded explicitly, because citing a stale input as though it informed a decision
would be worse than not citing it:

| What the snapshot records | State now |
|---|---|
| Python **3.9.25**, "the **only** interpreter available" | A dedicated venv on **3.12.13**; `TC-1`'s 3.11 floor is met |
| Dependency manifest: "**none anywhere in the repository**" | `requirements.txt` with 27 exact pins, including this unit's three |
| Virtual environment: "**none** in the repository — verified absent" | `.venv/` exists and is what every measurement in this document ran in |
| Packaging: "**none** — no package, no `__init__.py`" | `meaninggate/` with per-unit subpackages |
| Libraries in use: `random`, `dataclasses` only | `rdflib`, `pyshacl`, `owlrl`, `duckdb`, `pytest`, `ruff`, `mypy` and more |
| `pytest`: "**No test exists to run**" | 131 tests passing repo-wide before this unit |

**What the snapshot is still good for** is exactly one thing, and it is the thing
that mattered here: it establishes that **none of this existed at the start**, so
`rdflib`, `pyshacl` and `owlrl` were introduced deliberately under `TC-4` rather
than inherited. That is why `NFR11.1` can assert this unit adds no dependency — the
three pins were added by an earlier Construction stage, not found in place.

Its Python 3.9.25 line is also a standing reminder that the **ambient** interpreter
is not the project's: anything run outside the venv gets 3.9, where none of these
three packages is importable. Every figure in this document was measured inside the
venv on 3.12.13.

## Sources

- `../functional-design/rules.md` — `BR1.4`, `BR1.5`, `BR2.2`, `BR2.5`, `BR2.7`,
  `BR2.10`, `BR2.11`, `BR3.10`
- `../functional-design/functional-spec.md` — the shape table this document's `D1`
  supersedes, and `OQ-U4-1`'s resolution
- `../../../inception/units-generation/unit-of-work.md` § `U4` — the `TC-4` mandate
  and the note that `pyshacl` was never an open decision
- `../../../inception/user-stories/stories.md` — `AC3.3.4` ("a **small** clean
  generated world"), `AC7.2.2`, `AC9.2.2`, `AC9.2.3`
- `../../../inception/requirements-analysis/requirements.md` — `NFR9`, `NFR11`,
  `NFR15`
- `requirements.txt` — the three pins, unchanged by this unit
- `aidlc/spaces/default/codekb/aidlc-trial/technology-stack.md` — the
  pre-Construction brownfield snapshot; see the section above for which of its
  recorded facts no longer hold and the one thing it still establishes
- `./shacl-formulation-verification.py` — executable evidence for D1 through D4;
  exit 0, seven checks passing
- Measurements taken in the project venv on Python 3.12.13 against `rdflib` 7.6.0,
  `pyshacl` 0.40.1 and `owlrl` 7.6.2

## Assumptions & Open Questions

**A1 — The timing figures are single-run on one machine, not a benchmark.** They
are accurate to roughly the nearest second and the *ratios* are the load-bearing
part (15.5× for formulation, linear in focus nodes). A different machine will shift
the absolute numbers; it will not change which formulation to choose.

**A2 — The 20,000-claim figure for four shapes is extrapolated, not measured.** One
`sh:sparql` shape was measured at 151 s; the four-shape run exceeded a 600-second
limit and was stopped. Since per-shape costs are additive and linear in focus
nodes, ~150 s is the estimate for the adopted formulation (three cheap core shapes
plus the one `sh:sparql`). Labelled an estimate rather than presented as measured.

**A3 — `owlrl` is retained as an unused pin.** Justified in D2, but a reviewer may
reasonably prefer removing it. Removing a pin touches a `TC-2`-governed file and
gains nothing, so it stays with its role documented as "not load-bearing here".

**A4 — D1 supersedes a frozen artifact's shape table.** Recorded as an owed
correction against `functional-design/functional-spec.md` rather than applied.

**A5 — Whether the demo's single documented run command invokes the gate on the
full world is unresolved** and belongs to `U9`'s runner. D5 gives it the budget it
needs to decide; nothing here forces the choice.
