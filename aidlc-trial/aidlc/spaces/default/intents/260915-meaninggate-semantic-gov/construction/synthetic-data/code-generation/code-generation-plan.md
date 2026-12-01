# Code Generation Plan — unit `synthetic-data`

Implements the four components this unit owns: `SyntheticWorldGenerator` (the seeded world),
`GroundTruthManifestEmitter` (`VC-1`'s correctness oracle), `ViolationInjector` (the three invalid worlds
plus a clean control), and `ClaimWarehouse` (the deliberately cryptic wide table, its column register, and
the meaning-free schema dump).

**This is the largest unit in the project and four of the five confirmed success criteria route through it.**
It is also entirely offline: no credential, no network, no spend, at any point.

## Files this plan creates

Application source at the workspace root, layer-shaped per the affirmed practice. Module names are
importable — lowercase, underscores, no hyphens.

| Path | Holds |
|---|---|
| `meaninggate/synthetic_data/__init__.py` | public surface only |
| `meaninggate/synthetic_data/records.py` | the thirteen generated record types, the value-set enums, `GeneratedWorld`, `GenerationRequest` |
| `meaninggate/synthetic_data/parameters.py` | `GeneratorParameters` as data, including `deliberately_differs_from_reference` |
| `meaninggate/synthetic_data/seeding.py` | the `hashlib` sub-seed derivation (`D3`) |
| `meaninggate/synthetic_data/eligibility.py` | **the six definitions' membership rules as INLINE logic** (`D2`) |
| `meaninggate/synthetic_data/generator.py` | `SyntheticWorldGenerator` |
| `meaninggate/synthetic_data/manifest.py` | the push-only accumulator, `GroundTruthManifest`, `DefinitionGroundTruth`, the reader with its completeness check |
| `meaninggate/synthetic_data/violations.py` | `ViolationInjector`, `InjectedViolation` |
| `meaninggate/synthetic_data/warehouse.py` | `ClaimWarehouse`, the DDL, the parameterised load, the confined connection, `WarehouseSchemaDump` |
| `meaninggate/synthetic_data/column_register.py` | the seventeen register rows with their X12 citations — **imported by nothing on the ungoverned path** |
| `tests/synthetic_data/` (6 modules) | the 43 checks of `../infrastructure-design/cicd-pipeline.md`, minus check 1 (a script) and check 10 (deferred to Bolt 6) |

**`eligibility.py` is a separate module on purpose.** `D2` requires the generator to evaluate the six
definitions with its own inline logic and to import nothing from U5. Putting that logic in its own module
makes the import-graph assertion (check 9) precise: the assertion is that `eligibility.py` and its importers
reach no U5 module.

**`column_register.py` is separate for the mirror-image reason** — so check 40 can assert that nothing
reachable from the ungoverned harness imports it.

## Ordered steps

**Step 1 — Verify the runner.** The venv, `pytest` and `pyproject.toml` exist from Bolt 1. Confirm
`.venv/bin/python -m pytest tests/synthetic_data -q` collects zero tests before any are added.

**Step 2 — `records.py`: the value types.** Five enums (`ClaimStatusCode`, `AdjustmentGroupCode`,
`ViolationShape`, `AmbiguityClass`, `ColumnGrain`), then the thirteen frozen slotted record dataclasses with
tuples never lists, money as integer minor units. Then `GenerationRequest` and `GeneratedWorld`.

**Step 3 — `parameters.py` and `seeding.py`.** `GeneratorParameters` with the probability ladder,
front-end-rejection rate as a rational pair, line-count weights, CARC bag, claim count, and
`deliberately_differs_from_reference = True`. Then the `blake2b` sub-seed function — **no `hash()`**.

**Step 4 — write and run the determinism tests** (checks 2–6). These come before the generator's body
because their expected values are properties rather than figures, and because getting `seeding.py` wrong is
the single most expensive mistake available here.

**Step 5 — `eligibility.py`: the six definitions as inline logic.** Each definition is a predicate pair
(in-numerator, in-denominator) over a `ClaimLineRecord` and its parent `ClaimRecord`. Imports nothing
outside this unit.

**Step 6 — `manifest.py`: the push-only accumulator.** `record_definition_membership`, `record_dollar`,
`record_root_cause`, `close()`. No reader, no query method, no reference to the world (`D1`). Then the
manifest reader with its **completeness** check and the `repr()` consistency validation.

**Step 7 — `generator.py`.** `W1` in order: reference entities, policy layer with the deliberately absent
cohort member, then per-claim generation pushing eligibility facts as they are decided. Then the
`Degenerate` guard: fail the run if any of the six denominators would be zero.

**Step 8 — write and run the world and manifest tests** (checks 7, 8, 11–21, 24–26).

**Step 9 — `violations.py`.** Three shapes, one per world, plus `clean_world`. Each returns the world
**and** the `InjectedViolation` record — see the contract note below.

**Step 10 — write and run the violation tests** (checks 41–43).

**Step 11 — `warehouse.py` and `column_register.py`.** The seventeen-column DDL with `BIGINT` money, the
parameterised load, the confined connection, and the whitelist schema dump.

**The ungoverned connection is opened `read_only=True` AND with the five settings, in order,
`lock_configuration` last.** This is a refinement the `nfr-design` review produced (finding R-02) and it
closes a real gap: the five settings block *filesystem* escape, but the reviewer verified by execution that
a connection carrying all five still **accepts `DROP TABLE` and `DELETE FROM`** on the warehouse's own
tables. The ungoverned harness runs at least twenty iterations against that table, so a single model-authored
`DROP` on iteration three would break iterations four to twenty — not a confidentiality breach, since the
file is disposable, but a demonstration that fails for the wrong reason and would look like flakiness.

`read_only` alone is **not** confinement — `packaging` verified that in both directions, finding `COPY TO`,
`read_csv`, `glob` and `INSTALL` all open. The two mechanisms are complementary and both are needed:
`read_only` stops intra-database DML, the five settings stop filesystem escape. `NFR12.9`'s temp-view check
still holds, because temporary views are permitted on a read-only connection.

**The governed executor's connection is separate and is NOT read-only**, because the compiler creates temp
views deterministically from typed requests. That asymmetry is designed (`logical-components.md` A4); if the
two connections are ever collapsed into one, the confined read-only one must be the survivor.

**Step 12 — write and run the warehouse and confinement tests** (checks 27–40).

**Step 13 — `__init__.py` public surface**, then the whole suite plus `ruff check`, `ruff format --check`
and `mypy`.

**Step 14 — `source-manifest.json`.**

## Methodology

The affirmed methodology is `custom`: implement a layer, then write and run its assertions before the next
begins. Steps 2–4, 5–8, 9–10 and 11–12 are that cadence four times. Step 4 is deliberately test-early
because the determinism properties are knowable before the generator exists, which is the contract's stated
exemption.

## Two things this plan deliberately does NOT do

**It does not reach the 80% line-coverage floor as a gate.** The human settled this on 2026-09-24: no
numeric coverage floor; `VC-1`–`VC-7` are the bar and line coverage may be reported but never gates. No test
below was chosen to move a percentage.

**It does not implement check 10**, the `VC-1` negative control, because U5 does not exist. It is a recorded
obligation on Bolt 6, carried in `../infrastructure-design/traceability.json`. Listing it as implemented
here would be the "guard present but inert" failure this project keeps catching.

## A contract gap this plan works around, and the workaround is visible

`C5`'s `ViolationFixtureSource.world_with()` is typed to return `GeneratedWorld` only, but `BR3.3` makes
`InjectedViolation` the non-circular oracle and `GeneratedWorld` carries no violation record (`C17`). U4's
gate tests written against `C5` alone therefore cannot reach the oracle — the `functional-design` review's
finding **R-01 (Major)**.

This plan implements `world_with()` returning **`(GeneratedWorld, InjectedViolation)`**, which is the
amendment the review recommended. That is a **deliberate divergence from a frozen contract**, taken because
the alternative is shipping an unreachable oracle, and it is recorded here rather than left for U4 to
discover. `contract-summary.md` still needs amending; until it is, this unit's code and the contract
disagree and **this plan is the record of which one is right**.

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

- `../functional-design/entities.md`, `rules.md` (28 rules), `functional-spec.md` (`W1`–`W5`).
- `../nfr-requirements/security-requirements.md` (23 `NFRx.y`), `tech-stack-decisions.md`,
  `seed-stability-verification.py`.
- `../nfr-design/security-design.md` (`D1`–`D6`), `logical-components.md`.
- `../infrastructure-design/cicd-pipeline.md` — the 43 checks this plan realises.
- `../../../inception/contract-design/contract-summary.md` — `C3`, `C4`, `C5`, `C17`.
- `../../../inception/units-generation/unit-of-work.md` §U3.
- `aidlc/spaces/default/memory/team.md` and `project.md` — the affirmed code style, naming, owned
  randomness, no-semantic-literal and no-JSON-float rules.
- **the human's decisions of 2026-09-24** — the `OQ1`/`AC6.1.3` sign-off and the coverage-floor resolution.

## Assumptions & Open Questions

- **A1 — `world_with()` diverges from `C5` deliberately**, returning `(GeneratedWorld, InjectedViolation)`.
  Recorded above. The contract amendment is owed and is a human decision; this plan states which side is
  correct so U4 is not blocked by an unreachable oracle.
- **A2 — check 10 is not implemented here** and is a recorded obligation on Bolt 6. `D2` is what makes it
  possible; without `eligibility.py` being independent of U5 there would be nothing to diverge.
- **A3 — the curated invented-name list is authored in this pass.** `NFR12.4` requires it recorded as
  reviewed for collisions with real organisations. The list will be plainly invented by construction
  (compound coinages, no real payor or health-system names), and the collision review is a **human
  judgement** of the same kind `AC6.1.3` required — flagged now rather than discovered at the gate.
- **A4 — the per-entity minimum cardinalities are chosen here**, bounded by `AC5.1.1`'s requirement that all
  six denominators be non-empty. The reference shape is 4,000 claims over 5,904 lines and this plan targets
  the same order of magnitude so the six-rate band remains meaningful.
- **A5 — `PAT_RESP_AMT`'s `ambiguity_class` is implemented as signed off** (`meaning-carried-in-values`),
  not as the review's R-04 suggests (`grain-underspecified`). Amending a register the human signed off needs
  a fresh sign-off, so the signed-off value ships and the correction stays owed.
- **A6 — the warehouse file goes to the system temporary directory**, not inside the repository. Both were
  permitted; the temporary directory is chosen because `NFR12.10` requires the file to be disposable and a
  repository-local path invites accidental commits despite the `.gitignore` entry.
- **A7 — one platform.** Linux, CPython 3.12.13.
