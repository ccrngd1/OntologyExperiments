# Code Generation Plan — unit `foundations`

Implements the three components `foundations` owns: `RunRecordStore` (the append-only run-record
format), `ModelClient` (the single model transport and credential boundary), and `OutputVocabulary`
(rendering primitives and the untrusted-text chokepoint).

**Nothing in this unit needs a credential to build or to test.** Two of the three components are
offline and deterministic; the third is exercised through an injected transport double. That is
deliberate and it is what keeps `NFR8.3` true.

## Files this plan creates

Application source at the workspace root, per the affirmed layer-shaped tree. Module names are
importable — lowercase, underscores, no hyphens — with `__init__.py` carrying only the public surface.

| Path | Holds |
|---|---|
| `meaninggate/foundations/__init__.py` | public surface only, no internal wiring |
| `meaninggate/foundations/run_record.py` | `RunRecord`, `RunIteration`, `RunCompletion`, the enums, `RunRecordStore` |
| `meaninggate/foundations/model_client.py` | `ModelInvocationConfiguration`, `ModelResponse`, `ToolCall`, `ModelInvocationOutcome`, the four error classes, `ModelClient` |
| `meaninggate/foundations/output_vocabulary.py` | `CheckState`, `OutputToken`, `TerminalCapabilityProfile`, `neutralise`, `render_untrusted`, the renderers |
| `tests/foundations/__init__.py` | package marker |
| `tests/foundations/test_run_record.py` | checks 7, 8, 9, 13, 14, 16 |
| `tests/foundations/test_model_client.py` | checks 6, 10, 11, 12, 15 |
| `tests/foundations/test_output_vocabulary.py` | checks 17, 18, 19, 20, 21, 22, 23, 24 |
| `tests/foundations/test_isolation.py` | checks 2, 3, 4, 5 |

`tests/` mirrors the package tree, per the affirmed file-organisation practice.

## Ordered steps

**Step 1 — Verify the runner before writing a test.** The venv, `pytest` and the `pyproject.toml`
configuration already exist from Bolt 1. Confirm the unit-scoped command runs and collects zero tests
in the new directory before adding any: `.venv/bin/python -m pytest tests/foundations -q`.

**Step 2 — `run_record.py`: the value types.** The six enums (`HarnessKind`, `RecordKind`,
`OutcomeKind`, `CommandName`, `ModelErrorClass`, `CheckState` lives in the vocabulary), then the three
frozen slotted dataclasses with the closed field sets from `entities.md`. No behaviour yet.

**Step 3 — `run_record.py`: `RunRecordStore`.** `open_run` (W1), `append_iteration` (W3),
`close_run` (W4), `read` (W5). The serializer is the explicit field-by-field builder of `D1` — never
`asdict()`, never `__dict__`. Distinctness refused at the append path (`BR1.3`).

**Step 4 — write and run `test_run_record.py`.** Six checks including the closed-key-set assertion and
its negative control, and the four read-failure shapes asserted independently.

**Step 5 — `model_client.py`: errors, config, payloads.** The four exception classes, the frozen
configuration, `ModelResponse`/`ToolCall`. `fatal_message(error_class, model_identifier, region)` per
`D2` — the caught exception is deliberately not a parameter.

**Step 6 — `model_client.py`: `ModelClient`.** Lazy construction (`D4`); the transport passed as a
constructor parameter so check 11 can inject a double; `retries={"max_attempts": 0, "mode": "standard"}`;
the retry loop that owns `retry_attempts`; classification into fatal versus retryable. No fallback
branch exists.

**Step 7 — write and run `test_model_client.py`.** Five checks including the sentinel-leak assertion and
the two-throttles-then-success retry accounting.

**Step 8 — `output_vocabulary.py`.** `CheckState` and the four tokens at fixed width 8;
`resolve_terminal_capability` for W6's four contexts; `neutralise` then `render_untrusted` in that
order (`D3`); the table, histogram and wrapping renderers.

**Step 9 — write and run `test_output_vocabulary.py`.** Eight checks including the three
control-character sources asserted separately and the neutralise-before-assert ordering control.

**Step 10 — `test_isolation.py`.** The four import-graph assertions: no database driver, no other
`meaninggate` unit, the vocabulary imports neither sibling, no non-stdlib package in a rendering module.

**Step 11 — `__init__.py` public surface**, then run the whole suite plus `ruff check`, `ruff format
--check` and `mypy`.

**Step 12 — `source-manifest.json`** listing every application-source path created or modified.

## Methodology note

The affirmed methodology is `custom`: implement a layer, then write and run its assertions before the
next layer begins. Steps 2–4, 5–7 and 8–9 are exactly that cadence, three times. No step writes a test
for code that does not yet exist, because none of this unit's expected values pre-exist — the
test-first exemptions in the contract below (the pinned spike output, the ground-truth manifest, the six
reference rates) all belong to other units.

## A conflict in the resolved contract, surfaced rather than resolved

The Testing Contract below carries, under `obligations.scope_floor`:

> "Meet an 80% line-coverage floor."

That comes from the `mvp` scope default. It **contradicts the affirmed team posture**, which records
under § Testing Posture:

> "**No numeric coverage floor** (`Q7`). The confirmed verification criteria (`VC-1` through `VC-7`) are
> our bar instead … Line coverage may be reported as a number; it is not a gate."

This stage's own Critical Rules forbid relaxing a defined target to make a step pass, and require the
gap be surfaced instead. So this plan does **not** silently drop the floor and does not silently adopt
it either:

- Line coverage **will be measured and reported** as a number for this unit.
- Whether it **gates** is a decision the human owns, because the two layers genuinely disagree and the
  org rule that scope floors are additive sits against an affirmed team decision that was taken with
  stated reasoning.
- Nothing in this plan is shaped to hit 80%. The twenty-four checks come from the requirements, not
  from a percentage.

Recorded as open question `A1`. If the answer is that the floor gates, this plan needs a coverage
measurement step and possibly more tests; that is a plan revision, not a quiet adjustment.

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

- `../functional-design/entities.md` — the closed field sets and six value sets Step 2 implements.
- `../functional-design/rules.md` — `BR1.1`–`BR1.14`, `BR2.1`–`BR2.8`, `BR3.1`–`BR3.8`.
- `../functional-design/functional-spec.md` — `W1`–`W7`, the two state machines.
- `../nfr-design/security-design.md` — `D1`–`D6`, which Steps 3, 5, 6 and 8 implement directly.
- `../nfr-design/logical-components.md` — the isolation assertions Step 10 encodes.
- `../nfr-requirements/security-requirements.md` — the twenty-two `NFRx.y`.
- `../nfr-requirements/tech-stack-decisions.md` — the verified `max_attempts: 0`, stdlib-only output.
- `../infrastructure-design/cicd-pipeline.md` — the twenty-four checks and the injectable-seam constraint.
- `../../../inception/contract-design/contract-summary.md` — `C6`, `C7`, `C8`.
- `../../../inception/units-generation/unit-of-work.md` §U2 — the unit's boundary and full surface.
- `aidlc/spaces/default/memory/team.md` — the affirmed code style, naming, and testing posture.

## Assumptions & Open Questions

- **A1 — the 80% line-coverage floor conflicts with the affirmed no-numeric-floor posture.** Surfaced
  above rather than resolved. Coverage is reported; whether it gates is the human's call.
- **A2 — RESOLVED here: the retry ceiling is 3 attempts per iteration** (the initial call plus at most
  two retries), with exponential backoff starting at 0.5s and capped at 4s. The `nfr-design` review
  (finding R-03) correctly observed that the earlier phrasing deferred to a "run-duration estimate the
  header promises" which **exists in no reviewed artifact** — `FR9.3` and `AC4.1.2` fix the model-call
  count at twenty-three but no artifact states an expected duration or a time budget. Rather than cite a
  non-existent bound, this plan names a concrete ceiling: worst case adds at most 2 x 4s per iteration,
  which over twenty-three iterations is a bounded and statable overhead. Recorded in `code-summary.md` as
  a decision taken at this stage because nothing upstream fixed it.
- **A2b — explicit API constraint on the vocabulary, from `nfr-design` review finding R-02.** `D3`'s
  routing guarantee does not come from the language: in Python a separate function name cannot prevent a
  caller invoking the wrong one. So Step 8 carries a hard API rule: **no function in
  `output_vocabulary.py` other than `render_untrusted` accepts a raw `str` of external text content.**
  Renderers take already-neutralised values or project-authored literals. Combined with the
  three-fixture assertions (check 17) and `D2` closing the provider-error path, routing correctness rests
  on a stated API shape plus tests rather than on a claim about structure. This is the constraint the
  review asked be made explicit for Code Generation, and it binds Step 8.
- **A2c — carried correction to a frozen artifact.** `nfr-design` review finding R-01 is correct: the
  defence-in-depth table in `../nfr-design/security-design.md` lists three "layers" for threat T2 that
  are all sub-properties of `D3`, so bypassing `D3` defeats all three at once. The honest count is one
  structural layer, as that document states plainly for T4. `security-design.md` is review-frozen with a
  recorded READY verdict, so the correction is recorded here and in `code-summary.md` rather than edited
  there. It changes no code.
- **A3 — the histogram and table renderers are specified only at the level of their constraints**
  (`BR3.7`, `BR3.1`, `BR3.4`) because `functional-spec.md` does not carry workflows for them; that is
  R-01 of the `functional-design` review and is pending revision. Step 8 implements them to the
  constraints that exist. If the revision changes their shape, Step 8 is revisited.
- **A4 — `foundations` is the bottom of the dependency graph**, so nothing here can be integration-tested
  against a real consumer yet. The contracts it must satisfy are `C6`, `C7` and `C8`; U6, U8 and U9 will
  exercise them for real later.
