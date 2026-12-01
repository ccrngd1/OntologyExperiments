# Code Generation Plan — unit `semantic-layer`

Eight source modules under `meaninggate/semantic_layer/` and six test modules under
`tests/semantic_layer/`, implementing **checks 2–80** of
`../infrastructure-design/cicd-pipeline.md`. Check 1 is
`../nfr-requirements/compiler-semantics-verification.py`, which already exists and **exits 0**
with 18 checks.

**This unit is where the project's thesis becomes machinery, and where a defect is hardest to
see.** All three of its components fail silently: a wrong exclusion, an unsafe predicate or a
missing provenance field each produce a confident wrong number rather than an error. Four
properties were established by **running** this project's own code rather than reading its
schema, and three of them contradict what a reasonable author would write first:

- A front-end rejection produces **no warehouse row** — 485 distinct claims against a true
  500 — so definition 1 is uncomputable from the warehouse and draws from the semantic graph.
- A bare `NOT IN` over a nullable coded column returned **26 rows where 826 is correct**,
  because `ADJ_TYP_CD` is null on 800 of 1,024 rows.
- `ADJ_TYP_CD = 'D'` means **denied**, not duplicate; reading it as duplicate drives
  definitions 5 and 6 to numerator zero.
- The row carries the **claim's** status code, not the line's, so a line-grain denial test
  against it inflates definition 3 from 191 to 403.

## Files this plan creates

| File | Role |
|---|---|
| `meaninggate/semantic_layer/__init__.py` | PEP 562 lazy public surface, literal `__all__` with a drift guard |
| `meaninggate/semantic_layer/terms.py` | The seven-member `MetricName`, `ResultKind`, `TimeAnchor`, `Grain`, `PopulationSource`, and the `NewType` identifier aliases |
| `meaninggate/semantic_layer/value_sets.py` | Named value sets with code system and intent; the denial family, the duplicate code, the reversal type, the responsibility groups |
| `meaninggate/semantic_layer/definitions.py` | The seven metric definitions as frozen records, each with all seven descriptive fields plus `population_source`, `shared_denominator_with` and `result_kind` |
| `meaninggate/semantic_layer/registry.py` | Resolution by name **and** version, the load-time refusals, the descriptor projection |
| `meaninggate/semantic_layer/predicates.py` | The null-safe predicate combinators and the grain-to-aggregation mapping |
| `meaninggate/semantic_layer/compiler.py` | SQL for the five warehouse definitions, SPARQL for the graph-sourced one, plus the parameter sequence |
| `meaninggate/semantic_layer/executor.py` | Engine invocation, division in Python, provenance resolution, record assembly, progress |
| `meaninggate/semantic_layer/result.py` | `MetricResultRecord`, its discriminator and its invariants |
| `tests/semantic_layer/__init__.py`, `_support.py` | AST helpers, import-closure walker with its non-vacuity assertion, `run_python`, the planted fixtures |
| `tests/semantic_layer/test_definitions.py` | Checks 41–53 — the registry, value sets, single-implementation, descriptors |
| `tests/semantic_layer/test_compiler.py` | Checks 10–26 — null safety, grain, the three mistake controls, ordering, binding |
| `tests/semantic_layer/test_correctness.py` | Checks 2–9 — the exact diff, its mutation control, the band, the ordering and spread |
| `tests/semantic_layer/test_record.py` | Checks 31–40, 78, 79 — provenance, the undefined, group selection, division, engine errors |
| `tests/semantic_layer/test_boundaries.py` | Checks 54–68, 80 — the type boundary, the four scans, the seams |
| `tests/semantic_layer/test_determinism.py` | Checks 27–30, 69–77 — cross-process identity, no clock, policy text, progress |

## Ordered steps

1. **RESOLVED BY EXECUTION, and the answer corrects this plan's own premise.** The open
   mechanism was how the executor is handed a graph, asked on the assumption that
   materialisation dominated the cost. Measured at the production 20,000-claim world:
   generating the world 0.87 s, **materialising the graph 2.44 s**, **loading the warehouse
   79.02 s**, the Python oracle 0.10 s. Graph materialisation is cheap and the warehouse load is
   the whole cost — the reverse of the assumption, by a factor of 32.

   The executor still **accepts a pre-materialised graph** rather than materialising on demand,
   because that keeps its dependency explicit and lets one graph serve many metric calls. But it
   is no longer a performance decision, and nothing in the test design should treat
   materialisation as expensive.

   What the measurement DOES decide: every test uses a **small world** unless it specifically
   needs the production one, and the warehouse is loaded **once per session**. The load is ~2 ms
   per row and linear — 1.18 s at 300 claims, 7.98 s at 2,000, 79 s at 20,000. Chunked multi-row
   inserts reach 55 s, an improvement rather than a fix.
2. **`terms.py`.** `MetricName` with **seven** members — the six denial-rate names spelled
   **as this unit's own literals**, never imported from `synthetic_data`, plus
   `DOLLARS_AT_RISK`. See the note under Methodology: importing them would make check 46 a
   tautology.
3. **`value_sets.py`.** The named sets, each with its code system and stated intent.
4. **`definitions.py`.** The seven definitions. Every code reference resolves through a value
   set; no bare literal anywhere.
5. **`registry.py`.** Resolution by name and version; the refusal for an absent version naming
   both; the refusal to load when more than one definition declares the graph source; the
   descriptor projection.
6. **`test_definitions.py`** — checks 41–53. Run it.
7. **`predicates.py`.** The null-safe combinators and the grain-to-aggregation mapping. This
   is the module that makes the highest-severity defect in the unit unrepresentable.
8. **`compiler.py`.** SQL for five definitions, SPARQL for definition 1, parameter binding,
   `ORDER BY` emitted **unconditionally**. The test seams for checks 13, 15, 17 and 45 are
   **test-only constructor arguments**, never module-level switches.
9. **`test_compiler.py`** — checks 10–26. Run it. This is where the three mistake controls
   live, and each must fail for the right reason.
10. **`result.py`** then **`executor.py`.** The record and its invariants first, because the
    executor assembles them. Division in Python; the explicit undefined; engine errors
    surfacing with their cause; progress off by default and bounded.
11. **`test_record.py`** — checks 31–40, 78, 79. Run it.
12. **`test_correctness.py`** — checks 2–9. **The exact diff and its mutation control.** Run
    it. Check 3 is the most important check in the unit and the easiest to write badly: the
    mutation must change an eligibility **outcome** for at least one row, and a mutation that
    changes nothing makes the check fail loudly rather than pass.
13. **`test_boundaries.py`** — checks 54–68, 80. Run it. Every closure walk carries its
    non-vacuity assertion.
14. **`test_determinism.py`** — checks 27–30, 69–77. Run it.
15. **`__init__.py`** last, as the lazy surface, with the `__all__` drift guard. Written last
    because the `ontology` unit found that an eager surface defeats the import-boundary
    checks, and the boundary tests must already exist to catch a regression here.
16. **Run the whole repository suite plus `ruff check`, `ruff format --check` and `mypy`.**
17. **Re-run check 1** to confirm the shipped compiler agrees with the script's independent
    SQL. The script builds its own queries; if the two disagree, one of them is wrong and the
    disagreement is the finding.
18. **Write `code-summary.md` and `traceability.json`**, with every tally computed from the
    artifacts rather than hand-written.

## Methodology

`team.md` records **`custom`** methodology with a per-layer ordering: implement a layer, then
write and run its assertions, except where the expected answer already exists — in which case
the check comes first.

Applied here, three things are **test-first** because their expected values exist already:

- The **exact diff** (check 2) has its oracle in the ground-truth manifest, delivered by the
  generator in layer 1. The diff can be written before the compiler produces anything.
- The **six reference rates** are measured and recorded in `REFERENCE_RATES`.
- The **three mistake controls** (13, 15, 17) have their wrong answers already measured —
  numerator 0, and 191 inflating to 403. Those figures are the assertions.

Everything else is test-after, per layer, as the ordered steps above sequence it.

**No numeric coverage floor**, per `team.md`. The 80 checks are the bar.

### One requirement on this plan that is not a preference

**The registry must declare its six denial-rate names as its own literals.** Check 46 asserts
set equality against `synthetic_data`'s `DEFINITION_NAMES`; if this unit imports that constant
to populate the registry, the assertion compares a value against itself and can never detect
drift. The infrastructure-design review raised this, and it is the same tautology class this
project has caught repeatedly. Spelling the names twice is the point.

## Three things this plan deliberately does NOT do

- **It does not compute the whole-system zero diff.** Check 2 diffs this unit's six
  definitions. `VC-1`'s full proof, and its negative control across the governed answer,
  belong to the verification unit — an oracle computed inside the path under test proves that
  code equals itself.
- **It does not implement `dollars_at_risk`'s expected value.** Its shape is specified and its
  record is built, but no criterion states its figure. Flagged, not invented.
- **It does not add a line-coverage gate.** No numeric floor is affirmed.

## Two carried corrections this plan resolves in code

- **`C11`'s `ResultKind` is wrong on disk.** The frozen contract declares
  `@dataclass(frozen=True, slots=True)` on an `Enum`, which parses and then raises
  `AttributeError: 'dict' object has no attribute '_member_names'`. `ResultKind` here is a
  **plain enumeration with no decorator**; everything else `C11` specifies is adopted.
- **The ordering rule is unconditional.** `BR2.9` and `NFR2.2` were both drafted scoping it to
  multi-row queries and were corrected against `contract-summary.md`'s `mandatory_ordering`
  block. The compiler emits `ORDER BY` on every query, and three tests discharge the
  contract's three enforcements: presence, unique-key totality, and a negative control.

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

- `../infrastructure-design/cicd-pipeline.md` — the 80 checks, 32 negative controls, 13
  self-proving, 2 heuristic.
- `../nfr-design/security-design.md` (`D1`–`D8`) and `logical-components.md` — the eight
  modules, the four boundary scans, the failure domains.
- `../nfr-requirements/security-requirements.md` — the 32 sub-requirements;
  `tech-stack-decisions.md` — its own `D1`–`D7`;
  `compiler-semantics-verification.py` — check 1, exit 0, 18 checks.
- `../functional-design/entities.md` (6 entities), `rules.md` (34 rules),
  `functional-spec.md` (3 workflows, the result lifecycle), `traceability.json` (49 criteria).
- `<record>/inception/contract-design/contract-summary.md` — `C3`, `C9`, `C11`, `C12`,
  `mandatory_ordering`.
- `meaninggate/synthetic_data/` and `meaninggate/ontology/` — both complete, 197 tests
  passing, and the source of every measured figure above.
- `aidlc/spaces/default/memory/team.md` and `project.md`.

## Assumptions & Open Questions

- **Step 1 is a real open mechanism, not a formality.** How the executor obtains a graph
  decides whether definition 1 costs ~120 seconds per call or once per run. Nine checks depend
  on it, so it is resolved by execution before anything is built on it.
- **Check 3 is the most important check and the easiest to write badly.** A mutation changing
  no eligibility outcome would prove nothing. The plan requires the mutation to change an
  outcome for at least one row, and the reviewer confirmed the check fails loudly rather than
  passing on a vacuous mutation.
- **The test seams are a real risk**, which is why check 80 exists: an AST scan asserting the
  override parameters appear in no non-test file.
- **`NFR5.3`'s generator invariant is sampled, not proved.** Eight seeds now show zero
  counterexamples, but it is a property of the generator rather than of X12, and it is the
  first thing to re-check if generator parameters move.
- **Check 1's ~120 seconds is the warehouse load, not graph materialisation** — measured, and
  the reverse of what this plan originally assumed. See step 1. The three design artifacts that
  carried the wrong claim are corrected. `code-generation-questions.md` is **not** corrected,
  because it carries the approval fingerprint the human answered against and editing it would
  invalidate that record; the correction was reported to the human directly instead.
