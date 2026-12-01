# Security and Quality Requirements — unit `ontology`

Twenty-four requirements across ten NFR groups — nine from the inception register
(`NFR1`, `NFR2`, `NFR4`, `NFR9`, `NFR10`, `NFR11`, `NFR12`, `NFR13`, `NFR15`) plus
`NFR16`, a new group for gate integrity (see `A1`).

This unit is where the demonstration's asymmetry lives: everything the governed
path knows that the ungoverned path cannot reach, it knows through the formal
model, the validation gate, or the graph traversal. Two consequences shape this
document.

**The gate is the beat most easily satisfied dishonestly.** `VC-4` is proved by a
*passing* test whose subject is the gate, so a gate that cannot name what it
rejected, or that rejects everything, or that reports a broken shapes file as
"no violations found", satisfies the criterion's letter while proving nothing.
Four requirements below exist only to close those routes, and each rests on
measurement rather than on documentation.

**SPARQL is this unit's query language, and the SQL confinement scan does not
apply to it** (`AC9.2.2`). That exclusion is correct but it is also the one place
where a scan that protects the rest of the codebase is deliberately blind, so
this unit must close the hole itself rather than inherit the protection.

`./shacl-formulation-verification.py` is the executable evidence for `NFR16.1`
through `NFR16.4`. It exits non-zero if any measured property stops holding, so
it is a regression guard on a library upgrade as well as a record.

---

## NFR12 — Data confidentiality (`DC-1`, forbidden rule)

| ID | Requirement | How it is checked |
|---|---|---|
| NFR12.1 | Zero real protected health information or personally identifiable information enters the instance graph. Every instance is materialised from `U3`'s generated records and from nothing else. | An import-graph assertion that `DomainOntologyModel` reaches `meaninggate.synthetic_data` and no file-reading or network path; plus an AST scan for `open(`, `socket`, `urllib`, `requests`. |
| NFR12.2 | No IRI, label, or literal in the graph is fetched from a remote namespace at runtime. The ontology is authored locally and loaded from the package. | `rdflib` is never given a URL to `parse()`; the AST scan above covers it. `NFR9.2` is the operational consequence. |
| NFR12.3 | The graph is held in memory for the life of the process and is never persisted to a committed file. | No writer on this unit's path; any serialization in tests goes to `tmp_path`. |
| NFR12.4 | Quoted policy text in a `PolicyCitation` is lifted from a generated `MedicalPolicyDocumentRecord`, never from a real payor document. | The only source of document text is `U3`'s generator, which `NFR12.1`'s import assertion already bounds. |

**`NFR12.1` inherits `DC-1`'s standing limitation rather than closing it.** As in
`foundations` and `synthetic-data`, no code detects real data introduced by hand;
all three mechanical enforcement options were declined upstream. What this unit
adds is that the **only** route data can enter the graph is materialisation from
generated records, which is narrower than the constraint and is checkable.

---

## NFR4 — Auditability (`VC-6`), and this unit owns two of its four parts

`VC-6` requires every governed claim to resolve to a metric version, **a graph
path**, **a policy citation**, and a lineage identifier. Two of those four are
this unit's to produce, which makes them a correctness obligation rather than a
reporting nicety.

| ID | Requirement | How it is checked |
|---|---|---|
| NFR4.1 | Every traversal result carries a `graph_path_identifier`, its `traversal_name`, both endpoints, and an ordered edge sequence. A path that cannot be cited by identifier is not a valid result. | A test asserting every returned `GraphPath` has a non-empty identifier and a non-empty edge sequence. |
| NFR4.2 | Every `AbsenceFinding` carries the graph path that was traversed to **establish** the absence. | A test asserting `graph_path_identifier` is populated and resolves to a real path. |
| NFR4.3 | Every `PolicyCitation` resolves to a document, a section, a policy identifier, and a quoted span. A bare policy identifier is not a citation. | A test asserting all four fields are populated and that the quoted span appears in the named document's body. |
| NFR4.4 | The column register is unreachable from anything on the ungoverned path, and nothing in this unit re-exports it. | `U3` already asserts the register is a leaf over `records`; this unit adds that its own import closure does not reach it. |

**`NFR4.2` is the one a reader may think redundant.** An absence reported without
its search path is an unfalsifiable claim: "nothing is there" becomes
indistinguishable from "nothing was looked for". It is also the only way `VC-6`'s
four-part provenance can hold for a conclusion drawn from absence, which would
otherwise have no path to cite.

---

## NFR16 — Gate integrity (new group; the unit's central requirement)

These four are the reason this stage ran a measurement pass. Each was established
by executing `pyshacl` 0.40.1 and `rdflib` 7.6.0 in the project venv, and three of
the four contradict the formulation a reasonable author would have written first.

| ID | Requirement | How it is checked |
|---|---|---|
| NFR16.1 | Every validation shape is a **named** `sh:NodeShape` and its constraint is attached at **node level** — `sh:not`, `sh:and`, `sh:or`, or `sh:sparql`. No shape attaches its constraint with a top-level `sh:property`. | `shacl-formulation-verification.py` P1. Measured: a top-level `sh:property` reports `sh:sourceShape` as a **blank node** (`blank_sourceShapes=1, named=[]`); a node-level constraint reports the IRI. |
| NFR16.2 | Where a shape is expressed as `sh:not [ … ]`, the inner shape states the **violation** condition, never the healthy condition. | `shacl-formulation-verification.py` P2, which keeps the inverted form and asserts that it flags CLEAN data. |
| NFR16.3 | The gate reports exactly three outcomes, and a validation error is never reported as a caught semantic violation. The two library failure modes are caught by naming their exception types, never by a bare or broad `except`. | Two independent tests: an unparseable shapes file (`rdflib…BadSyntax`) and semantically invalid SHACL (`pyshacl.errors.ConstraintLoadError`). An AST scan asserts no bare `except` wraps the validation call. |
| NFR16.4 | For each of the three seeded violation shapes the gate rejects the world and **names that shape**, and its reported focus node matches the injector's own record. Clean data is accepted. | `shacl-formulation-verification.py` P4, all four directions. |

**`NFR16.2` is the requirement whose absence would have been most dangerous.**
`sh:not [X]` reports a violation when the focus node *conforms* to `X`, so `X`
must express the defect. An inverted formulation was written during this stage and
**flagged 2,000 of 2,000 claims in a clean world** — and would have passed all
three `VC-4` rejection tests, because a gate that rejects everything rejects the
dirty fixtures too. Only the clean control (`AC3.3.4`) caught it. That is the
clearest demonstration in this project so far of why a negative control is not
optional.

**`NFR16.1` is what makes `C10` satisfiable at all.** `C10` requires
`violated_shape_names` and `AC3.3.1` requires the gate to *name* the violated
shape. A blank-node identifier such as `n9d3923df257b41e6b1db38ed1721ad92b1` is
not a name, so the natural SHACL idiom produces a gate that reports violations it
cannot identify — and the test comparing its report against `U3`'s injector oracle
could never have passed.

---

## NFR1 and NFR2 — Determinism of the graph and the governed answer

| ID | Requirement | How it is checked |
|---|---|---|
| NFR1.1 | Minted IRIs are deterministic functions of the record identifiers they represent. Materialising the same world twice yields identical IRIs. | A test materialising twice and comparing the sorted triple sets. |
| NFR1.2 | No wall clock, no `uuid4`, and no `hash()` on any materialisation or traversal path. | An AST scan for `datetime.now`, `date.today`, `time.time`, `uuid`, and `hash(`, mirroring the scans `synthetic-data` already carries. |
| NFR2.1 | Every compiled traversal carries an explicit `ORDER BY` over a total ordering of its output, so an edge sequence is reproducible. | A test running the same `TraversalQuery` twice and asserting the edge sequences are identical in order. |
| NFR2.2 | Repeated traversals within one process and across a fresh interpreter return the same `GraphPath`. | A subprocess comparison, as `synthetic-data`'s determinism tests do. |

**`NFR2.1` is inherited by analogy and the analogy is sound but unmeasured here.**
SPARQL results are unordered unless `ORDER BY` is given, exactly as SQL's are, and
this project measured 21 distinct row orderings in 30 runs for a `GROUP BY`
without `ORDER BY` on its SQL engine. The SPARQL equivalent has **not** been
measured on `rdflib`, so `NFR2.1` is a precaution whose cost is near zero rather
than a response to an observed failure. Recorded plainly so nobody cites it as
measured. See `A3`.

---

## NFR9, NFR10, NFR11 — Runtime, interpreter, dependencies

| ID | Requirement | How it is checked |
|---|---|---|
| NFR9.1 | The graph runs entirely in process. No hosted graph database, no network service, no external endpoint. | `requirements.txt` contains no graph-store client; `AC7.3.6` asserts no external service is required. |
| NFR9.2 | The gate's working set is a **small** generated world, not the default 20,000-claim world. | `AC3.3.4`'s own wording ("a **small** clean generated world"); the per-focus-node cost in `tech-stack-decisions.md` is why. |
| NFR9.3 | No step in this unit's default test path takes longer than the slowest `synthetic-data` test by more than an order of magnitude. | Measured, adopted formulation: 3.66 s at 500 claims, 8.83 s at 1,200, 14.76 s at 2,000. |
| NFR10.1 | No syntax or stdlib API above the Python 3.11 floor. | `mypy` at `python_version = "3.12"`; the suite runs on 3.12.13. |
| NFR11.1 | `rdflib`, `pyshacl` and `owlrl` are pinned to exact versions and are real, published packages. | Already pinned: `rdflib==7.6.0`, `pyshacl==0.40.1`, `owlrl==7.6.2`, all three installed and imported during this stage's measurements. This unit adds **no new dependency**. |

---

## NFR13 and NFR15 — Test independence and observability

| ID | Requirement | How it is checked |
|---|---|---|
| NFR13.1 | No test in this unit depends on being first to materialise a graph or on another test's graph state. Each builds its own. | The suite passes under `-p no:randomly` and in reverse order. |
| NFR13.2 | The gate's tests need no model access, no credentials, and no network. | This unit imports no SDK; `NFR12.2` already bars a remote namespace fetch. |
| NFR15.1 | A gate run that takes more than a few seconds reports progress at its stage boundaries, so no long silent interval passes. | Measured: 8.83 s for four shapes at 1,200 claims, and ~148 s estimated at 20,000. `NFR15`'s "no interval longer than one model call without output" would be violated by a silent validation pass. |

---

## Threat considerations

| | Threat | Severity | Mitigation |
|---|---|---|---|
| T1 | Real PHI or PII enters the graph through this unit | **High** | `NFR12.1`–`NFR12.4`. Mitigated for *materialised* values; **not** detected if introduced by hand — the standing `DC-1` limitation. |
| T2 | A gate that cannot name what it rejected, so `VC-4` passes while proving nothing | **High** | `NFR16.1`, `NFR16.4`. Measured, not assumed. |
| T3 | A gate that rejects everything, so all three rejection tests pass | **High** | `NFR16.2` plus the clean control. This threat was *realised* during this stage and caught. |
| T4 | A broken shapes file reported as "no violations found" | **High** | `NFR16.3`, with both library exception types named. |
| T5 | Model-supplied text reaching a SPARQL string, in a scan blind spot | **Medium** | Traversals take an enumerated `TraversalName` plus a minted IRI; no free-text parameter exists. `AC9.2.2` deliberately excludes SPARQL from the SQL scan, so this unit closes it rather than inheriting it. |
| T6 | A silent multi-minute validation pass read as a hang | **Low** | `NFR15.1`, `NFR9.2`. Not a security issue; it is a credibility one for a demo. |

---

## Sources

- `../functional-design/functional-spec.md`, `../functional-design/rules.md` — the
  five workflows and the 28 rules this document adds quality constraints to;
  `BR2.2`, `BR2.5`, `BR2.7` and `BR2.10` are the measured rules these requirements
  operationalise
- `../../../inception/requirements-analysis/requirements.md` — the NFR register:
  `NFR1`, `NFR2`, `NFR4`, `NFR9`–`NFR13`, `NFR15`
- `../../../inception/user-stories/stories.md` — `AC3.3.1`–`AC3.3.6` (the gate in
  both directions, and the "**small**" clean world), `AC7.3.6`, `AC9.2.2`,
  `AC9.2.3`
- `../../../inception/contract-design/contract-summary.md` — `C9`, `C10`
- `../../synthetic-data/nfr-requirements/security-requirements.md` — the sibling
  unit's `NFR12` treatment and its `DC-1` limitation, inherited here unchanged
- `aidlc/spaces/default/memory/team.md`, `project.md` — the affirmed practices on
  negative controls, boundary error handling, explicit ordering, and never
  wrapping the validation invocation in a broad `except`
- `./shacl-formulation-verification.py` — executable evidence for `NFR16.1`–`NFR16.4`,
  exit 0 with all seven checks passing against `rdflib` 7.6.0 / `pyshacl` 0.40.1

## Assumptions & Open Questions

**A1 — `NFR16` is a new NFR group, not in the inception register.** The register's
fifteen groups have no home for "the gate must be able to name what it rejected",
which is this unit's central quality property and the one most easily lost. Adding
a group is additive and traces to `VC-4`, `C10` and `AC3.3.1`; it amends nothing.

**A2 — `NFR9.2` reads `AC3.3.4`'s word "small" as a requirement rather than
incidental phrasing.** The criterion says "a **small** clean generated world", and
the measured per-focus-node cost makes that reading the useful one. If the gate is
later required to validate the full default world, the figures in
`tech-stack-decisions.md` are the budget to plan against — roughly 150 s — not a
reason to weaken the gate.

**A3 — `NFR2.1`'s SPARQL ordering instability is assumed, not measured.** The SQL
equivalent was measured on this project's engine; the SPARQL case was not. An
explicit `ORDER BY` costs almost nothing and an intermittent ordering failure is
expensive, so the precaution stands on its cost asymmetry rather than on evidence.
Flagged so it is not cited as measured.

**A4 — `NFR16.1` supersedes part of the frozen `functional-spec.md` shape table**,
which lists `sh:sparql` for all three `VC-4` shapes. Measurement showed three of
them are better expressed as node-level core constraints — 15.5× faster, equally
nameable, verified in both directions. The functional-spec's table is frozen, so
this is recorded as an owed correction rather than applied, and
`tech-stack-decisions.md` carries the decision with its evidence.

**A5 — No requirement fixes what the gate does with a world that is both dirty and
unparseable.** The three outcomes are exhaustive over the cases that can arise, and
a shapes file either parses or does not, independently of the data. Stated because
the combination is the sort of thing a reviewer reasonably asks about.
