# Code Generation Plan — unit `harnesses`

Seven source modules under `meaninggate/harnesses/`, eight test modules under `tests/harnesses/`,
and **three changes outside this unit** that the design stages made unavoidable. Together they
implement **checks 1–63** and the opt-in observations `L1`–`L2` of
`../infrastructure-design/cicd-pipeline.md`.

**This unit is where the demonstration either earns its claim or cheats**, and it holds the
project's only egress and its only execution of model-authored code. Every design stage for it ended
with a blocking finding that its own previous repair had introduced. So this plan names what it
resolves itself, instead of leaving those points to the developer.

## Files this plan creates or changes

### Inside this unit

| File | Role |
|---|---|
| `meaninggate/harnesses/__init__.py` | PEP 562 lazy public surface, literal `__all__` with a drift guard. Importing it loads no submodule |
| `meaninggate/harnesses/question.py` | The canonical question text, defined once and read by both harnesses (`BR3.1`, `BR3.2`) |
| `meaninggate/harnesses/transport.py` | The Bedrock transport adapter (`SD1`): request and response mapping, the translation table, `from None`, the exposed client, and `build_model_client(configuration)`, the **one exported constructor** |
| `meaninggate/harnesses/ungoverned.py` | `UngovernedQueryHarness`: the construction probe, `run_query` and `describe_schema`, its own agent loop, per-iteration recording and error branching |
| `meaninggate/harnesses/presentation.py` | `present`: one rule per figure kind, half-even over the exact value. The **only** allowlisted site for scan `A1` |
| `meaninggate/harnesses/governed.py` | `GovernedToolHarness`: four typed tools, the single coercion site, harness-assigned markers, its own agent loop, `V1`'s five checks, the digest |
| `meaninggate/harnesses/governed_terms.py` | This unit's enumerations for governed tool parameters (`GovernedCohort`, `GovernedPolicyTopic`), and their mapping to U4's identifier types |

`presentation.py` and `governed_terms.py` are imported **only** by `governed.py`. The two harness
modules share no module (`BR6.1`). Each harness therefore carries its own small copy of the loop and
the error-recording branch; a shared helper would be exactly the shared module the design forbids.

### Tests

| File | Checks |
|---|---|
| `tests/harnesses/__init__.py`, `_support.py` | scripted transport, fake clock with call counter, confined empty-warehouse builder, AST and import-closure helpers with non-vacuity assertions, planted fixtures |
| `tests/harnesses/test_confinement_probe.py` | 2–9 |
| `tests/harnesses/test_transport.py` | 10–17 |
| `tests/harnesses/test_measurement.py` | 18–28 |
| `tests/harnesses/test_ungoverned_surface.py` | 29–40 |
| `tests/harnesses/test_governed_surface.py` | 41–46 |
| `tests/harnesses/test_validation.py` | 47–55 |
| `tests/harnesses/test_determinism.py` | 56–63 |
| `tests/harnesses/test_live.py` | `L1`, `L2`, all marked `live_model` |

### Outside this unit — each already accepted by the human at a design review

| Unit | File | Change |
|---|---|---|
| U2 | `meaninggate/foundations/model_client.py` | Attach `retry_attempts` as an attribute on the **original** exception `invoke` raises, re-raised with its type unchanged, and on the `MissingProviderRequestIdentifier` path. No wrapper type: `classify` looks up exact types, and U2's own `pytest.raises` tests would break |
| U2 | `meaninggate/foundations/answer_extraction.py` (new) | `extract_rate(answer_value)` and `extract_dollar_figure(answer_value)`: pure, deterministic, exactly one figure or none (`BR2.6`, `BR2.11`) |
| U2 | `tests/foundations/test_model_client.py`, `tests/foundations/test_answer_extraction.py` (new) | The attribute on both raise paths with the type preserved; the extractor's one, none and several-figure cases |
| U1 | `pyproject.toml` | Register the `live_model` marker and exclude it by default: `addopts = "-ra -m 'not live_model'"` |

**U2's existing suite must stay green after its change.** That is asserted by step 3, before this
unit depends on it.

## Two design points this plan resolves from the built source

1. **How tool schemas reach the model.** U2's protocol is `ModelTransport.invoke(prompt: str, *, tools:
   tuple[str, ...])`. It has no message history and no schema parameter. The resolution: **each
   element of `tools` is a JSON-encoded tool specification** — name, description, and the enumerated
   legal values of every parameter — not a bare name. The adapter decodes these into Bedrock's
   `toolConfig`. It needs no tool table of its own, so it imports neither harness (check 63). Each
   harness renders its conversation so far into the single `prompt` string on every round trip, so
   the adapter stays stateless. Because the legal enum values travel in the specification, the model
   sees them, which answers the design's open question of whether the model is shown them. That
   lowers the rate at which `BR4.6` has to reject arguments.
2. **Enumerated parameters for traversal and policy tools.** U4's `TraversalQuery`, `AbsenceQuery`
   and `PolicySubject` take `NodeIri`, `CohortIdentifier` and `PolicyIdentifier`, which are `str`
   NewTypes. Passing them through to the model would fail `AC9.2.3`. This unit's own enums
   (`GovernedCohort`, `GovernedPolicyTopic`) are what the model chooses from. Inside the coercion
   site, `governed_terms.py` maps each member to U4's identifier for the loaded world. U4's
   `TraversalName` and `ExpectedRelation`, and U5's `MetricName` and `TimeAnchor`, are used directly;
   the metric version is not a tool parameter at all.

## Ordered steps

1. **Project structure and configuration.** Create `meaninggate/harnesses/` and `tests/harnesses/`.
   Apply U1's `pyproject.toml` change.
2. **Verify the test runner and record the unit-scoped command.** Run
   `PYTHONPATH=. .venv/bin/python -m pytest tests/harnesses -p no:cacheprovider`. On the empty
   package it must collect zero and exit 5. Record the command in `unit-test-instructions.md`.
3. **U2's two changes, then U2's whole suite.** First the exception attribute on both raise paths,
   then `answer_extraction.py`, then their tests. Run `tests/foundations`; it must be green before
   this unit depends on it.
4. **Test-first where the answer already exists.** Following the team's custom ordering, write
   check 53's figures before `present`: "11.2%", "9.2%", "28.8%" and the rest are already fixed.
   Write check 1 as it is: `../nfr-requirements/confinement-verification.py` already exists, and
   must still exit 0 with 17 checks.
5. **`presentation.py`**, then run `test_validation.py::` check 53. It must pass under half-even
   and fail for the float and half-up variants, which the test builds as its own controls.
6. **`question.py`.**
7. **`transport.py`**: the adapter, the translation table (every row, including the non-`ClientError`
   botocore exceptions), `from None`, the exposed client built with `BOTOCORE_RETRY_CONFIG`, and
   `build_model_client`. It resolves credentials at call time and logs nothing.
8. **`test_transport.py`**: checks 10–17. Run it. Checks 10–14 carry repair N1.
9. **`ungoverned.py`**: the probe first, reading `access_mode`, `enable_external_access` and
   `lock_configuration` and raising a named exception at construction. Then the two tools, the loop
   (one iteration per loop, the final provider request identifier, summed token usage, the clock read
   once per iteration before the first round trip), and the error branching (retryable-exhausted
   continues; fatal appends then abandons), with retries read from U2's exception attribute.
10. **`test_confinement_probe.py`** (2–9), **`test_ungoverned_surface.py`** (29–40) and
    **`test_measurement.py`** (18–28). Run each.
11. **`governed_terms.py`**, then **`governed.py`**: the four tools with enumerated parameters, and
    the single coercion site returning out-of-enum values to the model as a tool result. Each tool
    result gets a harness-assigned marker and carries exactly one presented string. Then the answer
    assembly: the claim set ordered by first marker appearance, and the reference block derived from
    the claim set. Then `V1`'s five checks, all fatal, and the digest. **No derived figures**: no
    difference and no share (human decision, infrastructure-design review 2).
12. **`test_governed_surface.py`** (41–46) and **`test_validation.py`** (47–55). Run each.
13. **`test_determinism.py`**: checks 56–63, including 61's no-credential, no-network child run and
    62's reverse-order run, each deselecting both by node ID. Run it.
14. **`__init__.py` last**, as the lazy surface. It comes last because an eager surface defeats the
    import-boundary checks, and those checks must already exist to catch it.
15. **`test_live.py`**: `L1` and `L2`, marked `live_model`. Not run by default. It is written here so
    that `L1` exists as the one command a human runs to measure the distribution.
16. **The whole repository suite plus `ruff check`, `ruff format --check` and `mypy`**, with caches
    kept outside the workspace. Report line coverage for `meaninggate/harnesses/` as a number.
17. **Re-run check 1** against the shipped harness wiring.
18. **Write `code-summary.md`, `source-manifest.json` and `traceability.json`**, with every tally
    computed from the files rather than typed in.

## Methodology

The Testing Contract below records **`custom`**. Applied here:

- **Test-first where the expected value already exists.** Check 53's presentation figures are fixed
  by the approved mockup and the measured ties. Check 1's confinement result is already measured and
  committed.
- **Test-after, layer by layer, for everything else**, in the order above: each module's own checks
  run green before the next module begins.

**No numeric coverage floor, per `team.md`.** The scope's 80% line-coverage floor appears in the
contract's obligations, and `team.md`'s affirmed posture sets it aside explicitly: "Line coverage may
be reported as a number; it is not a gate". The semantic-layer unit's approved plan applied the same
rule. The 63 checks are the bar. Step 16 reports the coverage figure without gating on it.

**Standard volume** is met by the checks themselves: eight modules at five to ten checks each. As
`team.md` warns, the load-bearing tests here are integration-shaped by nature: scripted
conversations through real records, a real confined warehouse, and real subprocesses.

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

**On the 80% line-coverage floor in `obligations.scope_floor`.** The contract carries it from the
`mvp` scope. `team.md`'s affirmed posture sets it aside explicitly ("No numeric coverage floor … Line
coverage may be reported as a number; it is not a gate"), and the semantic-layer unit's approved plan
applied the same reading. Step 16 reports the figure for this unit without gating on it. "CI execution
before merge" has no target here, because the project has no CI (`team.md` § Deployment); the checks
run locally.

## Story-to-step traceability

| Story | Steps |
|---|---|
| `US2.2` The ungoverned answer as a distribution | 3, 9, 10, 15 |
| `US2.3` The governed answer, with its provenance | 4, 5, 11, 12 |
| `US3.5` Holding up beyond the one question (`AC3.5.4` only) | 11, 12 |
| `US4.3` Being told plainly what is missing (`AC4.3.2`–`AC4.3.4`) | 3, 7, 8, 9 |
| `US8.1` An agent with nothing but the data | 6, 9, 10 |
| `US8.2` An agent with governed tools only | 11, 12 |
| `US9.2` Free-form queries are structurally confined | 9, 10, 13 |

## Sources

- `../infrastructure-design/cicd-pipeline.md` — checks 1–63 and `L1`–`L2`, and the cross-unit table
  this plan's second file table implements.
- `../nfr-design/security-design.md` — `SD1`–`SD10`, including the in-place N1–N4 repairs and the
  withdrawal of derived figures; `../nfr-design/logical-components.md`.
- `../nfr-requirements/security-requirements.md`, `tech-stack-decisions.md`,
  `confinement-verification.py`.
- `../functional-design/functional-spec.md`, `rules.md` (41 `BRx.y`), `entities.md`.
- `<record>/inception/contract-design/contract-summary.md` — `C6`, `C7`, `C12`, `C13`, `C16`.
- `<record>/inception/refined-mockups/mockups.md` § 7 — `present`'s figures.
- `aidlc/spaces/default/memory/team.md` — the custom ordering, no coverage gate, and no live call in
  the default run.
- **Read from the built source**: `meaninggate/foundations/model_client.py`
  (`ModelTransport.invoke(prompt, *, tools: tuple[str, ...])`, `transport_factory`, `classify`, the
  two raise paths), `meaninggate/ontology/traversal.py` (`TraversalQuery`, `AbsenceQuery` and
  `PolicySubject` over `str` NewTypes), `meaninggate/semantic_layer/executor.py`
  (`MetricQueryExecutor.compute(metric, version, *, time_anchor)`), `semantic_layer/compiler.py`
  (`TypedMetricRequest` has no period field).

## Assumptions & Open Questions

- **JSON-encoded tool specifications inside `tools: tuple[str, ...]`** are this plan's reading of an
  underspecified protocol. The alternative is a U2 protocol change, and it was avoided because it
  would be a fifth cross-unit change.
- **Each harness renders its whole conversation into one prompt string per round trip.** The token
  cost grows with loop length, and `SD6` sums it into the record. The loop ceiling bounds it at eight
  round trips per iteration. That value is chosen here, generously, so that the ungoverned agent's
  confusion belongs to the agent rather than to the ceiling (`VC-7`).
- **`GovernedCohort` and `GovernedPolicyTopic` must cover what the canonical question needs**:
  outpatient imaging in Ohio, and the authorization policy. That makes them a closed and deliberately
  small vocabulary. U7's evaluation questions that ask about anything else are rejected back to the
  model by `BR4.6`, which is the designed behaviour for `AC3.5.3`.
- **The governed answer is shorter than the approved mockup** by the two derived figures, per the
  human decision. It is stated here so that the first live governed run is not mistaken for a
  regression.
- **Code generation stops if U2's suite goes red at step 3.** Every later step depends on that change.
