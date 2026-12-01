# Code Generation Plan — unit `ontology`

Seven source modules plus one data file under `meaninggate/ontology/`, and six test
modules under `tests/ontology/`, implementing the 29 rules, 24 NFR sub-requirements and
48 checks the design stages settled.

**The unifying obligation is narrower than "build the ontology": this unit must be a
gate that cannot pass while being broken.** The design passes found five properties by
executing `rdflib`, `pyshacl` and `owlrl` rather than reading them, and three of the
five contradict the formulation a reasonable author would reach for first. Two would
have produced a guard that looks active and detects nothing. Every one of the five is
already verified by `../nfr-requirements/shacl-formulation-verification.py`, which exits
0 today — so this plan's job is to build code that keeps those properties true, not to
rediscover them.

## Files this plan creates

Application source at the workspace root, layer-shaped per the affirmed practice, module
names importable — lowercase, underscores, no hyphens.

| Path | Holds |
|---|---|
| `meaninggate/ontology/__init__.py` | lazy public surface via PEP 562 `__getattr__` |
| `meaninggate/ontology/terms.py` | the four `NewType` aliases, `TraversalName`, `ExpectedRelation`, `OutcomeKind`, `ViolationShapeName` |
| `meaninggate/ontology/model.py` | the nine formal classes, the reason-code taxonomy, the disjointness axiom, terminology mappings, IRI minting |
| `meaninggate/ontology/materialise.py` | record-to-instance materialisation — the single entry point |
| `meaninggate/ontology/shapes.ttl` | the four named shapes, as **data** |
| `meaninggate/ontology/gate.py` | `SemanticValidationGate`, the three outcomes, three named exception handlers, the load-time `sh:select` pre-parse |
| `meaninggate/ontology/traversal.py` | `SemanticGraphTraversal` — four traversals, absence inference, citation resolution |
| `tests/ontology/` (6 modules + `_support.py`) | the 48 checks of `../infrastructure-design/cicd-pipeline.md`, minus check 1 (a script) |

**Seven modules for three components is deliberate** and `../nfr-design/logical-components.md`
A1 argues it: `terms.py` exists because `gate.py` and `traversal.py` both need the
enumerations and neither may import the other, and `materialise.py` exists because `D5`
must assert `gate.py`'s closure excludes `traversal.py` — a boundary checkable by an
import-graph walk needs the walk to have something to walk.

## Ordered steps

**Step 1 — Verify the runner and the shapes-loading mechanism.** Confirm
`.venv/bin/python -m pytest tests/ontology -q` collects zero tests, and settle
`nfr-design` A2 / `cicd-pipeline` A5 by **executing** it: build a throwaway package
resource and load it with `importlib.resources.files(...).joinpath(...).read_text()`.
Checks 14–29 all load `shapes.ttl`, so if this mechanism does not work from the package,
sixteen checks fail at collection rather than on their merits. This is the highest-
leverage open detail and it is resolved first.

**Step 2 — `terms.py`.** The four `NewType` aliases exactly as `C9` now declares them
(`NodeIri`, `CohortIdentifier`, `PolicyIdentifier`, `SectionIdentifier`), then
`TraversalName` (4 members), `ExpectedRelation` (1), `OutcomeKind` (3),
`ViolationShapeName` (3 — **not** four; the disjointness shape is not a member, per
`BR2.11`).

**Step 3 — `model.py`.** The nine classes with their IRIs, `owl:disjointWith` between
`DenialClass` and `RejectionClass`, `AdjustmentReasonCodeTerm` with `semantic_role` and
`parent_term_iri` as data, the procedure-code-to-group mappings, and `mint_iri` deriving
every IRI from the record identifier it represents. IRI base
`https://meaninggate.example/ontology#` — `example` is RFC 2606 reserved so it cannot
collide with a real namespace.

**Step 4 — write and run the determinism and boundary tests** (checks 2–11). These come
before materialisation's body because their expected values are *properties* rather than
figures, and because a non-deterministic IRI would invalidate every later check while
looking fine in a single run. Includes the two AST scans and their controls (6, 31) and
the import-graph walks with their sanity assertion (9).

**Step 5 — `materialise.py`.** A `GeneratedWorld` in, an `rdflib.Graph` out. Asserts the
properties the shapes and traversals need: claim status, adjustment reason code,
adjustment group, service date, the claim-to-coverage-span edge, provider parent, cohort
membership, and the notification expectation. No module-level state, so each call is
independent (check 7, `NFR13.1`).

**Step 6 — `shapes.ttl`.** Four **named** `sh:NodeShape`s, constraints at node level
only:

| Shape | Form |
|---|---|
| `denied_line_without_reason_code` | `sh:not [ sh:and ( … ) ]` over core constraints |
| `patient_responsibility_typed_as_denial` | `sh:not [ sh:and ( … ) ]` |
| `rejection_typed_as_denial` | `sh:not [ sh:and ( … ) ]` |
| `service_date_outside_coverage_span` | `sh:sparql` — the only one, because it spans a path |

**The inner shape of every `sh:not` states the VIOLATION condition** (`BR2.12`). An
inverted formulation flagged 2,000 of 2,000 clean claims and would have passed all three
`VC-4` rejection tests; only the clean control caught it.

**Step 7 — `gate.py`.** Load shapes → pre-parse every `sh:select` body with
`rdflib.plugins.sparql.prepareQuery` → validate → map to one of three outcomes. Exactly
one `try`, naming three types:

| Failure | Exception |
|---|---|
| Shapes text not valid Turtle | `rdflib.plugins.parsers.notation3.BadSyntax` |
| SHACL parses but invalid | `pyshacl.errors.ConstraintLoadError` |
| `sh:select` body not valid SPARQL | `pyparsing.exceptions.ParseException` |

Anything else **propagates** — including the known fourth mode (valid SPARQL with an
undeclared prefix) which raises a bare `Exception` and therefore *cannot* be named
without the broad `except` `BR2.3` forbids. Progress is emitted at each stage boundary
through `foundations`' render path (`D7`).

**Step 8 — write and run the gate tests** (checks 14–33). Three shape rejections
independently, the clean control, the oracle comparison against `U3`'s
`InjectedViolation`, the three `ValidationError` paths, and the broad-`except` scan with
its control.

**Step 9 — `traversal.py`.** Four traversals, each built from an enumerated
`TraversalName` plus a minted IRI and each carrying an explicit `ORDER BY`. Absence
inference returns an `AbsenceFinding` with its search path, its conclusion, and the
accountable party — never an empty result. Citation resolution returns all four fields
with a quoted span.

**Step 10 — write and run the traversal tests** (checks 34–42), including the
no-fabricated-finding control (36) and the citation-mismatch control (42).

**Step 11 — `__init__.py`** with the lazy surface, then the remaining confidentiality
and auditability checks (43–48).

**Step 12 — the whole suite plus `ruff check`, `ruff format --check`, `mypy`.**

**Step 13 — `source-manifest.json`, `code-summary.md`, `traceability.json`.**

## Methodology

The affirmed methodology is `custom`: implement a layer, then write and run its
assertions before the next begins. Steps 2–4, 5–8 and 9–10 are that cadence three times.
Step 4 is deliberately test-early because the determinism and boundary properties are
knowable before materialisation exists, which is the contract's stated exemption. Step 1
is test-early for a different reason: it settles an open mechanism that sixteen checks
depend on.

## Three things this plan deliberately does NOT do

**It does not reach a line-coverage floor as a gate.** The human settled this on
2026-09-24: no numeric floor; `VC-1`–`VC-7` are the bar and coverage may be reported,
never gated. No test below was chosen to move a percentage.

**It does not implement the `VC-1` zero diff, the `AC9.2.3` sweep across all governed
tools, the ungoverned-path register walk, or `AC7.3.7`'s warehouse-only query.** All four
need `U5` or `U7`. They are recorded as obligations in
`../infrastructure-design/traceability.json`, not silently skipped.

**It does not add a fourth member to `ViolationShapeName`.** The disjointness shape is a
gate capability `AC7.2.2` requires, not a `VC-4` violation shape, and nothing injects it.
Adding it would break `BR2.6`'s cross-unit agreement and the enumerated set of three.

## Two carried corrections this plan resolves in code

`../nfr-design/security-design.md` is frozen with two Minor prose defects: a stale "two
exception types" count in its defence-in-depth table, and D2 overclaiming that
pre-parsing always names the broken shape. **The code follows the corrected statement**,
recorded on the `NFR16.3` row of `../nfr-design/traceability.json`: three named types,
and attribution for syntax-invalid bodies only. This plan is the operative instruction
where the frozen document and the live record disagree.

## Testing Contract

```json
{
  "version": 1,
  "methodology": "custom",
  "source": "team",
  "ordering": "For each layer in the confirmed build order we implement the layer and then write and run its own assertions before the next layer begins, except where the expected answer already exists — the reference spike's pinned output, the ground-truth manifest that is the oracle for the governed answer, and the six already-measured reference rates — in which case we write that check first, and the cross-cutting self-verification suite is written last as scope item 6.",
  "scope": "mvp",
  "test_strategy": "standard",
  "project_type": "brownfield",
  "applicable_notes": [
    {
      "layer": "org",
      "text": "We treat tests as a first-class deliverable in every Bolt. The specific\nmethodology (TDD, BDD, ATDD, or classic test-after) is affirmed at\npractices-discovery and recorded in `team.md` under this heading with explicit\n`Methodology` and `Ordering` fields; Code Generation resolves those fields\nindependently from coverage, tooling, and scope notes.\n\nWhen no posture has been affirmed, our default per scope is:\n- **Methodology**: test-after\n- **Ordering**: implement each applicable testable layer, then write and run\n  that layer's tests.\n- `mvp`, `enterprise`, `feature`, `infra`, `classic` add an 80% line-coverage\n  floor and CI execution before merge.\n- `bugfix`, `security-patch` add a targeted regression for the specific\n  bug/vulnerability and require the existing suite to remain green.\n- `express` uses the Minimal strategy: requirement-driven unit tests (one per\n  requirement, with a happy-path floor per component); existing tests remain\n  green.\n- `poc`, `refactor`, `workshop` add no extra new-test floor and require the\n  existing suite to remain green.\n\nThe active `Test Strategy` still applies in every scope and determines test\nvolume/types. Scope floors are additive; they never reduce or replace the\nselected strategy.\n\nBuild and Test verifies defined coverage floors and affirmed quality targets;\nthey may not be weakened to make a step pass.\n\nAffirm a stricter posture in `team.md` if the team commits to one."
    },
    {
      "layer": "team",
      "text": "- **Methodology**: custom\n- **Ordering**: For each layer in the confirmed build order we implement the layer and then write and run its own assertions before the next layer begins, except where the expected answer already exists — the reference spike's pinned output, the ground-truth manifest that is the oracle for the governed answer, and the six already-measured reference rates — in which case we write that check first, and the cross-cutting self-verification suite is written last as scope item 6.\n\n`custom` is the honest value, and it is what the human affirmed (`Q3`): the\ncadence genuinely differs by layer. Most layers are test-after. Some are\ntest-first at no extra cost because their expected values exist before the code\nthat produces them — `VC-1`'s ground-truth manifest is delivered in layer 1, long\nbefore the governed path in layers 3 and 5, and `VC-3`'s tolerance is set against\nfigures the reference implementation produces today. `VC-4` specifies the\nvalidation gate's behaviour in both directions before the gate exists, which is\nspecification-first in shape. Recording `test-after` would misdescribe all three.\n\n- **No numeric coverage floor** (`Q7`). The confirmed verification criteria\n  (`VC-1` through `VC-7`) are our bar instead: they are stronger and far more\n  specific than a percentage. This project's verification risk is not concentrated\n  in unexecuted lines but in four properties — byte-identical reruns, a gate that\n  bites in both directions, a zero diff that is not a tautology, and run-to-run\n  identity of the governed answer. A suite could reach 90% line coverage while\n  getting every one of those wrong. Line coverage may be reported as a number; it\n  is not a gate.\n- **Per-layer assertions are the definition of done.** No layer counts as\n  delivered until its own assertions pass. The validation gate's two-direction\n  behaviour belongs to layer 4's definition of done specifically.\n- **Every gate gets a negative control.** Any check whose value lies in failing\n  when something is wrong is paired with a test proving that it does fail: the\n  validation gate is asserted to reject each seeded violation shape and to accept\n  clean data; the self-verifier is asserted to produce a non-zero diff when fed a\n  deliberately wrong metric definition. A gate with no negative control is\n  unproven however green the suite looks.\n- **A test that asserts a failure is itself a passing test.** We satisfy\n  `VC-4` with a green test whose subject under test is the gate: the gate exits\n  non-zero on a violation fixture and the report names the expected violated\n  shape; it exits zero on a clean fixture. We never satisfy a fail-on-violation\n  requirement by leaving the suite red.\n- **Three violation shapes, asserted independently, plus one clean control.** The\n  register names a denied line with no reason code, patient responsibility typed\n  as a denial, and a service date outside the coverage span. One combined dirty\n  fixture would pass even if two of the three were never detected.\n- **Correctness is verified, never asserted** (`VC-1`), and the diff compares two\n  independent paths. The ground-truth manifest is emitted by the generator from\n  the generative process — it knows what it created as it created it — and never\n  by querying the warehouse through the semantic layer. A manifest produced by the\n  path under test would make the zero diff prove that code equals itself.\n- **Determinism is checked, not described.** Reruns are byte-identical (`TC-7`);\n  the governed answer is identical across repeated runs, asserted in tests\n  (`VC-2`). The reference spike's stdout is pinned by digest, which is what makes\n  it safe to touch that file at all.\n- **Tests are independent and order-free.** No test may depend on being the first\n  to draw from a shared random stream. Until the generator takes its seed\n  per-call, a check over the reference spike runs it as a subprocess rather than\n  importing it, because a fresh interpreter gets a fresh stream.\n- **Tolerance for the six-rate reproduction** (`VC-3`): each rate within plus or\n  minus 2 percentage points of the reference implementation's committed figures,\n  with the descending ordering of the six definitions holding and the spread ratio\n  inside its confirmed band, each asserted separately rather than as one combined\n  check.\n- **Every one of the at least 20 ungoverned iterations is a distinct model call**\n  (`Q4`, `OC-1`). A cache may replay a recorded set of distinct runs for someone\n  who cannot make live calls; it may never manufacture variance that was not\n  observed. Replaying one cached response twenty times is a distribution produced\n  by the cache, not a finding about the agent.\n- **The ungoverned result is a measurement, not an assertion** (`VC-5`, `OC-1`).\n  Each run's answer, run identifier, model, and temperature are recorded to an\n  artifact, and the suite asserts that artifact is well-formed and covers at least\n  the required number of runs. Whether the distribution is non-degenerate is a\n  separately labelled thesis expectation, reported as a finding rather than\n  triaged as a defect — so a well-behaved ungoverned agent yields an honest\n  negative result instead of a red build, and instead of pressure to rig the\n  schema (`VC-7`).\n- **A failed model call is recorded as an error outcome in the distribution, never\n  silently retried away and never dropped.** Discarding failed iterations biases\n  the distribution in the demo's favour, which is exactly the dishonesty `VC-5`\n  and `VC-7` exist to prevent. Retries, where used, are visible in the record.\n- **The everyday test run needs no model access, no credentials, and no\n  spend.** That follows from `LC-2` together with `Q4`: clone-and-run is a\n  confirmed success criterion, and if the default test command made live calls a\n  prospective customer would need their own model access and their own budget to\n  see a green result. The live runs that produce the ungoverned distribution are a\n  separate opt-in, marker-gated command.\n- **Every governed claim resolves to a metric version, a graph path, a policy\n  citation, and a lineage identifier** (`VC-6`) — auditability is a test target,\n  not a narrative.\n- **The ungoverned failure must emerge from a realistically ambiguous schema\n  modelled on real payor naming, never from a rigged trap** (`VC-7`). This is the\n  constraint most easily satisfied dishonestly, and it is deliberately the harder\n  road.\n- **Tooling: `pytest`, pinned exactly** (`Q7`, `TC-2`), configured in\n  `pyproject.toml`. Nothing exists yet: `pytest` is importable only under the\n  ambient Python 3.9.25 and is absent under the Python 3.12.13 interpreter this\n  project targets, and no virtual environment exists. Runner and environment are\n  both created from zero before any test runs.\n- **The active `Test Strategy` is `Standard`** and governs volume and types\n  independently of the methodology above. The pyramid is deliberately flatter here\n  than usual: most of the confirmed success criteria are cross-layer\n  verifications, so the load-bearing tests are integration-shaped by nature.\n  Nobody should later \"correct\" that shape, and Standard volume is not licence to\n  pad with shallow unit tests while the hard assertions go unwritten.\n- **There is no test baseline to protect.** Nothing imports, tests, or references\n  the existing spike, so the brownfield Test Baseline safeguard has no suite to run\n  before changes — which is precisely why the digest pin over that file comes\n  early.\n\n- The six-rate reproduction band is plus or minus 1 percentage point per rate, narrowing the plus-or-minus-2 figure recorded earlier under this heading and in constraint VC-3. The band is a shape sanity check subordinate to the exact diff against the ground-truth manifest, not the correctness oracle: it compares the generated world's rates against the reference world's committed figures, and those two worlds are deliberately different, so the band's centre is not the generated world's true value. (learned 2026-09-22)"
    },
    {
      "layer": "project",
      "text": "- Before trusting an assertion, ask what would make it fail. Comparing one expression against itself in a single process is a tautology however important the property it names. Derive the two sides by independent routes, and where the property is about stability across runs, compare across a fresh interpreter rather than within one. (learned 2026-09-22)"
    }
  ],
  "obligations": {
    "strategy": "standard",
    "strategy_volume": [
      "Five to eight tests per component.",
      "Unit tests plus integration tests for key boundaries.",
      "Add E2E, performance, or security tests when requirements demand them."
    ],
    "scope_floor": [
      "Meet an 80% line-coverage floor.",
      "Run the selected tests in CI before merge."
    ],
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other, and a targeted scope regression may add the narrowest necessary test type beyond the strategy default."
  },
  "plan_profile": {
    "methodology": "custom",
    "runner_step": "Verify the existing test runner/configuration and record the exact unit-scoped command.",
    "runner_ready_before_first_test": true,
    "testable_layers": [
      "Data model / database behavior",
      "Repository / data access",
      "Business logic",
      "API / endpoint",
      "Frontend behavior"
    ],
    "steps": [
      "Project structure and production configuration skeleton.",
      "Verify the existing test runner/configuration and record the exact unit-scoped command.",
      "Custom ordering - For each layer in the confirmed build order we implement the layer and then write and run its own assertions before the next layer begins, except where the expected answer already exists — the reference spike's pinned output, the ground-truth manifest that is the oracle for the governed answer, and the six already-measured reference rates — in which case we write that check first, and the cross-cutting self-verification suite is written last as scope item 6.",
      "Implementation and tests - preserve that exact ordering; do not convert it to layer-local TDD.",
      "Environment/build configuration.",
      "Documentation and traceability."
    ]
  },
  "input_sha256": "sha256:3a0af0b1dfe371cb282db81ba92504628a9ab7bd1b03c2d26a227e4642aaa597",
  "contract_sha256": "sha256:f644255a8d1bf18a3e3865d17ca60ffbe6f0cd73dbdddf1ec8265e123e5bb9d9"
}
```

## Sources

- `../functional-design/functional-spec.md`, `rules.md`, `entities.md` — 5 workflows,
  29 rules, 18 entities, the corrected four-shape table
- `../nfr-requirements/security-requirements.md`, `tech-stack-decisions.md` — 24
  requirements, the measured formulation and performance decisions
- `../nfr-requirements/shacl-formulation-verification.py` — the five measured properties,
  exit 0
- `../nfr-design/security-design.md`, `logical-components.md` — D1–D7, the seven modules,
  the two asserted import boundaries
- `../infrastructure-design/cicd-pipeline.md` — the 48 checks and their control pairing
- `../../../inception/contract-design/contract-summary.md` — `C9` **as amended**, `C10`
- `../../../inception/units-generation/unit-of-work.md` § `U4`,
  `../../../inception/requirements-analysis/requirements.md` — `FR5`, `FR6`
- `../../synthetic-data/` — the sibling's records, injector and test-support patterns

## Assumptions & Open Questions

**A1 — `shapes.ttl` packaging is settled in step 1 by execution**, not assumed. If
`importlib.resources` cannot load it from the package, sixteen checks fail at collection,
so it is resolved before anything depends on it.

**A2 — The fourth exception mode stays unhandled, deliberately.** Valid SPARQL with an
undeclared prefix raises a bare `Exception`; naming it needs the broad `except` `BR2.3`
forbids, so propagation is *forced* by the library rather than chosen. No check asserts
it.

**A3 — `foundations`' render path is a dependency of `D7`'s progress output.** If it is
unavailable the progress degrades to silence rather than a crash, which means `NFR15.1` is
satisfied by a dependency rather than by this unit alone.

**A4 — Test count is not fixed here.** The 48 checks map to tests, but some checks need
more than one test function (the three `ValidationError` paths, the four traversals).
Instructions are in `unit-test-instructions.md`; the count will be reported in
`code-summary.md` after collection rather than predicted.
