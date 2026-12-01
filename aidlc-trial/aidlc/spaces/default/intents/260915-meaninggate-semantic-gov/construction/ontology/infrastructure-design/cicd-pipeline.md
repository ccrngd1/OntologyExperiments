# CI/CD Pipeline — unit `ontology`

**There is no deployment and no environment** (`Q9`, `TC-10`). This project ships a
repository that runs from a clean clone; there is no service, no container, no
infrastructure-as-code and nothing to provision. So "pipeline" here means exactly one
thing: **the set of checks this unit contributes to the suite**, and which of them are
paired with a control proving they can fail.

That framing is not a shortcut. This unit's deliverable is a gate, and a gate's value
is entirely in its failing when something is wrong. The `nfr-requirements` and
`nfr-design` passes found **four** formulations that would have produced a gate that
looks green while detecting nothing — three of them contradicting what a reasonable
author would have written first, and one live in a draft at the time. Every one of
those four is a check below, and three of them carry a negative control.

**No check here gates a merge today.** Nothing does: there is no CI and no remote
(`team.md` § Deployment). These run locally under `pytest`, and adopting them as merge
gates belongs to the CI Pipeline stage.

## The checks this unit contributes

**48 checks, 9 of them negative controls.** 14 checks are explicitly paired to a control and 3 more are self-proving (see `A1`). The `#` column is this unit's numbering and
is independent of `synthetic-data`'s 43.

| # | Check | How | Control? | Traces to |
|---|---|---|---|---|
| 1 | The four measured SHACL properties still hold | `python .../nfr-requirements/shacl-formulation-verification.py` | **No — a script** | `NFR16.1`, `NFR16.2`, `NFR16.4` |
| 2 | Materialising one world twice yields identical triple sets | materialise twice, compare sorted triples | Yes → 3 | `NFR1.1`, `BR1.7` |
| 3 | A different seed yields a different graph | **NEGATIVE CONTROL for 2** — materialise seeds 42 and 43, assert differ | — | `NFR1.1` |
| 4 | Minted IRIs are identical across a fresh interpreter | subprocess comparison | Yes → 3 | `NFR2.2`, `TC-7` |
| 5 | No `hash(`, `uuid`, `datetime.now`, `date.today`, `time.time` on any path | AST scan over `meaninggate/ontology/` | Yes → 6 | `NFR1.2`, `BR2.5` |
| 6 | The AST scan detects a planted clock read | **NEGATIVE CONTROL for 5** — scan a fixture containing `datetime.now()`, assert it is flagged | — | `NFR1.2` |
| 7 | Importing every module mutates no global random state | subprocess, `random.getstate()` before and after | Yes | `NFR13.1` |
| 8 | `gate.py`'s import closure excludes `traversal.py` and every U5/U7 module | AST import-graph walk, transitive | Yes → 9 | `BR2.8`, `US3.3` |
| 9 | That walk can see a known-present import | **NEGATIVE CONTROL for 8** — assert the closure contains `model.py`, or the check passes vacuously | — | `BR2.8` |
| 10 | No module here reaches `U3`'s `column_register` | the same walk, rooted at every module | Yes → 9 | `NFR4.4`, `BR4.3` |
| 11 | Importing the package loads no submodule eagerly | fresh subprocess, inspect `sys.modules` after `import meaninggate.ontology` | Yes | `D5` |
| 12 | The disjointness axiom is present and mutual | load the model, assert both classes carry `owl:disjointWith` naming the other | Yes | `BR1.1`, `AC7.2.1` |
| 13 | All four model parts load: classes, taxonomy, disjointness, terminology mappings | load and assert each | Yes | `AC7.2.1`, `FR5.1` |
| 14 | Every shape in `shapes.ttl` is a **named** `NodeShape` | parse the shapes graph, assert every `sh:NodeShape` subject is a `URIRef` | Yes → 15 | `NFR16.1`, `BR2.2` |
| 15 | A blank-node shape is detected as such | **NEGATIVE CONTROL for 14** — a fixture with an inline `sh:property` shape yields a blank `sh:sourceShape`, asserting the property the design forbids | — | `NFR16.1` |
| 16 | No shape attaches its constraint with a top-level `sh:property` | parse and assert | Yes → 15 | `NFR16.1`, `D3` |
| 17 | `denied_line_without_reason_code` is rejected **and named** | inject shape 1, assert non-conformant and the reported name | Yes → 20 | `AC3.3.1`, `NFR16.4` |
| 18 | `patient_responsibility_typed_as_denial` is rejected and named | inject shape 2, independently | Yes → 20 | `AC3.3.2` |
| 19 | `service_date_outside_coverage_span` is rejected and named | inject shape 3, independently | Yes → 20 | `AC3.3.3` |
| 20 | Clean data is **accepted** | **NEGATIVE CONTROL for 17–19** — clean world, assert conformant with zero results | — | `AC3.3.4` |
| 21 | Each reported focus node matches the injector's own record | compare against `InjectedViolation.subject_identifier`, never the gate's view | Yes | `AC9.7.2`, `BR3.3` |
| 22 | Exactly one violation per dirty world | assert `len(results) == 1` per shape | Yes | `BR3.2`, `AC9.7.2` |
| 23 | `rejection_typed_as_denial` is detected | assert the disjointness shape fires on a doubly-typed instance | Yes → 24 | `AC7.2.2`, `BR2.10` |
| 24 | `owlrl` does **not** detect it | **NEGATIVE CONTROL for 23** — run the OWL RL closure, assert zero `rdf:type owl:Nothing` on the instance, proving the shape is doing the work | — | `BR2.10` |
| 25 | `ViolationShapeName` has exactly three members; `shapes.ttl` has four named shapes | assert both counts | Yes | `BR2.11` |
| 26 | This unit's shape names equal `U3`'s `ViolationShape` values | set equality across the two units | Yes | `BR2.6`, `AC9.7.3` |
| 27 | An unparseable shapes file yields `ValidationError` | malformed Turtle fixture, assert `outcome_kind` | **Self-proving** | `AC3.3.5`, `NFR16.3` |
| 28 | Semantically invalid SHACL yields `ValidationError` | `sh:minCount "not-an-integer"` fixture | **Self-proving** | `NFR16.3`, `BR2.5` |
| 29 | An invalid `sh:select` body yields `ValidationError` naming the shape | invalid-SPARQL fixture, assert the cause names the shape | **Self-proving** | `NFR16.3`, `D2` |
| 30 | No bare or broad `except` wraps the validation call | AST scan of `gate.py` | Yes → 31 | `BR2.3`, `NFR16.3` |
| 31 | That scan detects a planted `except Exception` | **NEGATIVE CONTROL for 30** — scan a fixture, assert it is flagged | — | `BR2.3` |
| 32 | The three outcomes are distinguishable by `outcome_kind` alone | assert without `isinstance` | Yes | `C10`, `D1` |
| 33 | A `ValidationError` is never `Conformant` and never zero-exit | assert `exit_status` and `outcome_kind` | Yes | `BR2.4`, `FR5.6` |
| 34 | Line → reason code → governing policy traverses | assert the returned policy for the canonical cohort | Yes | `AC7.3.1`, `FR6.1` |
| 35 | The absence is returned as an `AbsenceFinding`, never empty or `None` | assert the type and that it carries a conclusion | Yes → 36 | `AC7.3.2`, `BR3.2` |
| 36 | A cohort with **no** missing member yields no finding | **NEGATIVE CONTROL for 35** — all members present, assert no finding is fabricated | — | `BR3.2` |
| 37 | The root cause names the missing notification, not provider behaviour | assert `accountable_party` and `conclusion` | Yes | `AC7.3.3`, `BR3.4` |
| 38 | Every traversal's edge sequence is identical across repeated runs and a fresh interpreter | in-process repeat plus subprocess | Yes | `NFR2.1`, `BR3.10`, `VC-2` |

| 39 | Every `GraphPath` carries a non-empty identifier, both endpoints and a non-empty ordered edge sequence | assert over every traversal the unit supports | Yes | `NFR4.1`, `C9` |
| 40 | Every `AbsenceFinding` carries a `graph_path_identifier` that resolves to a real path | assert the field and resolve it | Yes | `NFR4.2` |
| 41 | Every `PolicyCitation` carries all four fields, and its quoted span appears in the named document's body | assert the four fields, then substring-match the span | Yes → 42 | `NFR4.3`, `BR3.6` |
| 42 | A citation whose span is absent from the document is rejected | **NEGATIVE CONTROL for 41** — planted mismatched span, assert the check fails | — | `NFR4.3` |
| 43 | No graph-store client, server or driver is importable from this unit | AST scan plus a `requirements.txt` assertion | Yes | `NFR9.1`, `AC7.3.6` |
| 44 | Every gate test fixture uses a small world, not the default claim count | assert `claim_count` is passed and below a stated ceiling in each gate test | Yes | `NFR9.2`, `AC3.3.4` |
| 45 | No URL **literal** is passed to `Graph.parse`, and the shapes file is loaded as a package resource | AST scan for a string-literal argument matching a URL scheme, plus an assertion that the shapes load goes through `importlib.resources`. **Heuristic** — see `A6` | Yes | `NFR12.2` |
| 46 | No module here opens a file for writing with a **literal** mode, and no `Graph.serialize` targets a path | AST scan for a literal write mode and for `serialize(destination=...)`. **Heuristic** — see `A6` | Yes | `NFR12.3` |
| 47 | Quoted policy text traces to a generated `MedicalPolicyDocumentRecord` | assert the span is a substring of some generated document body | Yes | `NFR12.4` |
| 48 | No SDK, credential read or network import anywhere in the unit | AST scan for `boto3`, `botocore`, `socket`, `urllib`, `requests`, `http` | Yes | `NFR13.2` |

## Which component each check defends

`components.md` declares three components for this unit, and the checks divide along
that boundary rather than along the module split — because a component is what a
reviewer reasons about and a module is an implementation detail of it:

| Component (`components.md`) | Checks | What the checks defend |
|---|---|---|
| `DomainOntologyModel` | 2–7, 11–13, 43, 45–48 | Determinism of minted IRIs, the four model parts loading, materialisation as the single entry point, and every confidentiality boundary — because this component is the **only** route data takes into the graph |
| `SemanticValidationGate` | 1, 8–10, 14–33, 44 | That the gate can name what it rejected, distinguishes its three outcomes, is standalone, and is bounded to a small working set |
| `SemanticGraphTraversal` | 34–42 | That a traversal resolves, that an absence is a finding with its search path, that the root cause is attributed correctly, and that edge sequences are ordered |

**The gate takes 25 of the 48 checks**, which is the right distribution: it is the
component whose failure mode is *passing while broken*, and `components.md` gives it
the narrowest dependency (`DomainOntologyModel` alone) precisely so that can be
asserted. `SemanticGraphTraversal`'s nine are fewer but cover the failure the
failure-domain table calls the worst in the unit — a wrong absence conclusion, which is
plausible and reads perfectly well.

## The four checks that matter most, and why

**Check 20 — the clean control — is the single most valuable check in this unit.**
Three of the six defence layers enumerated in `nfr-design` would have passed the
inverted-`sh:not` formulation that flagged 2,000 of 2,000 clean claims. Only this one
failed it. Checks 17, 18 and 19 are each individually satisfied by a gate that rejects
*everything*, and without check 20 nothing distinguishes that gate from a working one.

**Check 24 is a negative control over a negative result**, which is unusual enough to
explain. It asserts that `owlrl` does **not** flag the disjointness violation. That
looks like asserting a library's bug, and it is not: it is what proves check 23's
SHACL shape is doing the work rather than riding on reasoning that happens to be
enabled. Without it, a later change that removed the shape could leave check 23 passing
for the wrong reason — or, more likely, someone could "simplify" by deleting the shape
and turning on `inference='owlrl'`, and check 23 would go green while detecting
nothing. Measured: the closure expands the graph by 121 triples and asserts zero
`owl:Nothing`, so the failure would be invisible.

**Check 29 exists because an assumption was tested and broke.** `D2` originally named
two exception types and flagged the invalid-`sh:select` case as untested. It was then
tested: it raises `pyparsing.exceptions.ParseException`, which neither named type
caught, so it propagated and broke the three-outcome contract at exactly the
"gate could not run" case `FR5.6` requires to be a `ValidationError`. The check now
pins the third type *and* the attribution — the error must name the offending shape.

**Check 9 is a control over a control's own validity.** An import-graph walk that
resolves nothing passes trivially, which is how a boundary assertion becomes decoration.
`U3` hit exactly this and had to add a sanity assertion to its register walk; checks 8
and 10 inherit the fix rather than rediscovering it.

## Checks deliberately NOT in this unit

| Not checked here | Why | Whose |
|---|---|---|
| The `VC-1` zero diff | needs `U5`'s compiled query; this unit computes no rate | `U8`, obligation carried from `U3` |
| That nothing on the **ungoverned path** reaches the register | `U7` does not exist, so the walk has no target | `U7` |
| The warehouse-only best-effort query returning no row | `AC7.3.7`'s other half belongs to the harness | `U7` |
| Every governed tool's parameters resolve to enums, literals or `NewType` | `AC9.2.3`'s mechanised check spans all governed tools, not this unit's alone | `U7`, with `C9` now amended to make it passable |
| A register pairing every gate with its control identifier | `AC9.4.1`/`AC9.4.2` need the test identifiers, which exist only after code generation | this unit's **code-generation** stage |
| Line coverage as a threshold | **no numeric floor** — the affirmed practice is explicit that `VC-1`–`VC-7` are the bar and coverage may be reported, never gated | — |
| The gate on the full 20,000-claim world | ~148 s per run × four runs; `NFR9.2` fixes the working set to a small world | — |

**None of these is a gap being waved through.** Each names its owner, and the four that
belong to `U7` or `U8` are the same obligations `U3` recorded — this unit adds no new
deferral of its own beyond `AC9.4.1`/`AC9.4.2`, which are structurally impossible before
the tests exist.

## What must never be in this unit's checks

- **A check that asserts the gate found "some violation".** It must name the shape and
  match the injector's record (check 21), or a gate detecting the wrong defect passes.
- **A combined dirty fixture** for the three shapes. Checks 17–19 are independent
  because a combined one passes even if two of the three are never detected.
- **The gate certifying its own fixture.** The oracle is `U3`'s `InjectedViolation`
  record. Using the gate to establish what the gate should find is the circularity
  `BR3.3` forbids.
- **A broad `except` anywhere near the validation call**, including a re-raising one —
  check 30's AST scan cannot distinguish re-raise from swallow without dataflow
  analysis, and the three named types need no exemption.
- **Line coverage as a gate.** Settled by the human on 2026-09-24.
- **Any check that renames a warehouse column** to satisfy a naming rule. `BR4.4`; the
  check would be wrong and the table right.
- **A check requiring model access, credentials, or network.** This unit needs none and
  the everyday suite must run without them.

## What `ontology` must ship for these to be runnable

| Needed | For checks |
|---|---|
| `meaninggate/ontology/` with the seven modules of `logical-components.md` | all |
| `shapes.ttl` as packaged data, loadable via `importlib.resources` | 14–29 |
| A materialisation entry point taking a `GeneratedWorld` | 2–4, 12–13, 17–26, 34–38 |
| AST-scan helpers, reusable from `U3`'s `tests/synthetic_data/_u4_support.py` pattern | 5, 8, 10, 16, 30 |
| Fixture shapes files: malformed Turtle, invalid SHACL, invalid `sh:select`, blank-node shape, planted `except` | 15, 27–29, 31 |
| `tests/ontology/` mirroring the package tree | all |

**Three of the five fixture files exist to make a check able to fail**, which is the
same reason `U3` ships violation worlds rather than describing them.

## Sources

- `../nfr-design/security-design.md` — D1–D7, the six defence layers, and the
  considered-and-rejected list these checks operationalise
- `../nfr-design/logical-components.md` — the seven modules, the two asserted import
  boundaries, the measured runtime figures behind `NFR9.2`
- `../nfr-requirements/security-requirements.md` — the 24 requirements, `NFR16`
- `../nfr-requirements/tech-stack-decisions.md` — D1–D6 and the measured timings
- `../nfr-requirements/shacl-formulation-verification.py` — check 1; exits 0 with seven
  properties passing
- `../functional-design/rules.md` — `BR1.1`–`BR1.7`, `BR2.1`–`BR2.12`, `BR3.1`–`BR3.10`
- `../functional-design/functional-spec.md` — the five workflows and the corrected
  four-shape table
- `../../../inception/user-stories/stories.md` — `AC3.3.1`–`AC3.3.6`, `AC7.2.1`,
  `AC7.2.2`, `AC7.3.1`–`AC7.3.7`, `AC9.2.3`, `AC9.4.1`, `AC9.4.2`, `AC9.7.2`, `AC9.7.3`
- `../../../inception/domain-design/components.md` — the three components, their declared
  dependencies and the eighteen entities; the check-to-component division above
- `../../../inception/contract-design/contract-summary.md` — `C9` as amended, `C10`
- `../../synthetic-data/infrastructure-design/cicd-pipeline.md` — the 43-check
  precedent, its negative-control pairing convention, and its deferred check 10
- `aidlc/spaces/default/memory/team.md` — no numeric coverage floor; every gate gets a
  negative control; no CI gates a merge today

## Assumptions & Open Questions

**A1 — 48 checks with 9 controls is a ratio, not a target.** The 9 controls are
3, 6, 9, 15, 20, 24, 31, 36, 42, and 14 checks point at one of them. Three further checks —
27, 28, 29 — are marked **self-proving** rather than paired, and that distinction was a
reviewer correction worth keeping visible: an earlier draft routed them through control
20, which is a **category error**. Control 20 runs clean data against a *valid* shapes
file, so it cannot detect a gate that silently returns `Conformant` on a *malformed*
one. Checks 27–29 need no control because each injects a specific broken fixture and
asserts a specific outcome — a gate that swallowed the error would fail them directly.

Checks whose value lies in *succeeding* — that a traversal returns the right policy,
that the model loads, that the three outcomes are distinguishable — need no control, and
pairing one would be ceremony. The reviewer separately confirmed that checks 21, 22, 26,
32, 33, 37 and 38 are correctly unpaired, and that check 26's potential vacuousness is
pre-empted by check 25's count assertion.

Every figure in this paragraph was computed from the table rather than written by hand,
after two earlier drafts stated it wrong.

**A2 — Checks 27–29 all assert `ValidationError`, and only 29 asserts attribution.**
That asymmetry is deliberate and measured: pre-parsing names the offending shape for a
syntax-invalid `sh:select` body, and a malformed Turtle file has no shape to name. A
fourth mode — valid SPARQL with an undeclared prefix — raises a bare `Exception` and
propagates, which cannot be checked without the broad `except` `BR2.3` forbids. It is
recorded in `../nfr-design/traceability.json` rather than given a check here.

**A3 — Check 24's assertion is over a third-party library's behaviour and could break
on an upgrade.** That is a feature: if a future `owlrl` *did* flag the disjointness,
this check would fail and force a decision about whether the shape is still needed —
which is better than silently having two mechanisms where the design says one.

**A4 — No check verifies the progress output of `D7`.** `NFR15.1` is satisfied by
routing through `foundations`' render path, and that path has its own tests. A check
asserting "progress was printed" would test the renderer, not this unit. Flagged because
its absence from the list is a choice rather than an oversight.

**A5 — `shapes.ttl`'s packaging mechanism is still open** (`nfr-design` A2). Checks
14–29 all load it, so whichever mechanism code generation picks must work from a clean
clone or every one of those checks fails at collection — which makes this the highest-
leverage open detail going into code generation.

**A6 — Checks 45 and 46 are heuristics, and an earlier draft overstated them.** A plain
AST scan catches a URL string literal and a literal write mode. It **cannot** decide
whether a variable reaching `Graph.parse` or `open` holds a package resource or a remote
path — that needs data-flow analysis, which is disproportionate here. What closes the
residual risk is not the scan but the structure: the shapes file is the only thing this
unit parses, it is loaded once through `importlib.resources`, and check 48 independently
bars every network import so a URL could not be fetched even if one were constructed.
The scans are worth having as cheap tripwires; they are not proofs, and calling them
proofs was the overstatement.
