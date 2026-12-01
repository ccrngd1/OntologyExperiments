# Code Generation Plan — unit `refusal-evaluation`

This plan creates four source modules under a new package `meaninggate/refusal_evaluation/` and
test modules under `tests/refusal_evaluation/`. It also makes **the five changes to U6** that
`BR3.10` assigns to this unit. Together they implement checks `E1`–`E41` and the opt-in `EL1` of
`../infrastructure-design/cicd-pipeline.md`, with U6's 63 checks updated only where group H names
them.

**This unit changes reviewed U6 code before building its own.** The U6 changes go first, one
obligation at a time. Each has its own failing-first control and a green U6 suite before the next
begins. So when something breaks, it is attributable to one change.

## Files this plan creates or changes

### Inside this unit

| File | Role |
|---|---|
| `meaninggate/refusal_evaluation/__init__.py` | Lazy public surface (PEP 562) with a literal `__all__`, the same pattern as U6 |
| `meaninggate/refusal_evaluation/evaluation_set.py` | `EvaluationQuestion`, `AdversarialKind`, `ExpectedBehaviour`, the canonical digest function, `evaluation_set_identifier()`, and `validate_evaluation_set()` (`W1`, including the `NFR12.1` shape scan and the digest check) |
| `meaninggate/refusal_evaluation/questions.py` | The literal `EVALUATION_SET` (45 to 55 entries), `EVALUATION_SET_VERSION`, and `EVALUATION_SET_DIGEST` as a committed string literal. The canonical entry's text is the imported name `CANONICAL_QUESTION` |
| `meaninggate/refusal_evaluation/results.py` | The `C14` writer: a hand-built payload of exactly eight top-level and eight per-entry keys, the recursive float guard, the pinned serialisation, and the atomic write |
| `meaninggate/refusal_evaluation/scoring.py` | `GovernedAnswering`, `ScoringRefused`, `ScoredEntry`, `ScoringSummary`, `ScoringOutcome`, the closed classifier, `score_evaluation_set()` (`W2`) and `render_scoring_summary()` |

### Tests

| File | Checks |
|---|---|
| `tests/refusal_evaluation/__init__.py`, `_support.py` | The recording `GovernedAnswering` double, a fake clock with a call counter, a spy store, planted source fixtures for the AST checks, and the committed scripted run used for the fixture |
| `tests/refusal_evaluation/test_evaluation_set.py` | `E1`–`E6` |
| `tests/refusal_evaluation/test_scoring.py` | `E7`–`E17`, `E33`, `E34` |
| `tests/refusal_evaluation/test_results.py` | `E18`–`E25`, `E41` |
| `tests/refusal_evaluation/test_fixture.py` | `E26` |
| `tests/refusal_evaluation/test_boundaries.py` | `E27`–`E32` |
| `tests/refusal_evaluation/test_live.py` | `EL1`, marked `live_model` |
| `tests/refusal_evaluation/fixtures/refusal-evaluation-results.json` | The `C14` fixture, with a `fixture-` identifier (`BR3.7`) |
| `tests/refusal_evaluation/test_node_ids.txt` | The committed list mapping `E1`–`E41` to node IDs, which `E31` compares against by exact name |

### Outside this unit: U6, as decided in `BR3.10`

| File | Change |
|---|---|
| `meaninggate/harnesses/governed.py` | (3) `GovernedRunFailed.error_class`. (4) `_record_error_iteration` at the rejection, ceiling and tool-error sites, adding `ExecutionError` and `TraversalError` to the existing import lines, and the ceiling message changing to "was recorded as an error". (1) `REFUSAL_TOKEN` and the stricter `is_refusal`. (5) `EVALUATION_FORMAT_INSTRUCTION`, used by `_render_prompt` for non-canonical questions only. (2) The currency-code and lowercase-`:` branches in `_figure_tokens` |
| `tests/harnesses/test_governed_surface.py` | Checks 44–46 updated for the token, 45's "Done." control included. New: the token-less control (`E35`), the prompt-digest pin (`E36`), and the error-class check (`E38`) |
| `tests/harnesses/test_validation.py` | Check 48 gains `USD4.7M`, `EUR12`, `denials:11.2`, the `CO-197 points to` identifier control, and the `rate=11.2` regression guard. Check 52 gains the glued forms (`E37`) |
| `tests/harnesses/test_determinism.py` | Check 56's ceiling control expects one `error` iteration and no `answered` one per run. New: the four self-append cases (`E39`) |

No change to `pyproject.toml`, `requirements.txt`, or any U2 file.

## Ordered steps

1. **Project structure.** Create both new packages and `tests/refusal_evaluation/fixtures/`.
2. **Verify the runner and record the unit-scoped command.** Run
   `PYTHONPATH=. .venv/bin/python -m pytest tests/refusal_evaluation -p no:cacheprovider`. On the
   empty package it must collect zero and exit 5. Record the command in `unit-test-instructions.md`.
   Run the whole default selection once, and record the baseline pass count (367 at the last run).
3. **Test-first where the answer already exists.**
   - **The prompt-digest pin (`E36`, half).** Against the **unmodified** `governed.py`, compute the
     SHA-256 of the canonical governed prompt and of the ungoverned prompt for a fixed scripted
     transcript. Commit them as literals in a new test, and run it green **before any edit to
     `governed.py`**. The run output goes into `code-summary.md`. Captured any later, the pin would
     pin the new prompts and become a tautology.
   - **The `E41` characterisation**, which was already measured by the infrastructure-design review.
     Write it and run it green.
4. **U6 obligation (3), error class.** Write `E38` and see it fail. Implement. Run `tests/harnesses`
   green.
5. **U6 obligation (4), self-appended errors.** Write `E39`'s four cases and update check 56's
   control, then see the new cases fail. Implement `_record_error_iteration` with `error_class=None`,
   `answer_value=None` and the real `provider_request_identifier`, plus the narrow tool-error
   `except` that appends and then re-raises. Update the ceiling message. Run `tests/harnesses` green.
6. **U6 obligation (1), refusal token.** Update checks 44–46 and write the token-less control, then
   see the control fail. Implement. Run `tests/harnesses` green.
7. **U6 obligation (5), the conditioned format line.** Write the rest of `E36`: the non-canonical
   governed prompt carries `EVALUATION_FORMAT_INSTRUCTION`, not `ANSWER_FORMAT_INSTRUCTION`, and see
   it fail. Implement. The step-3 digests must still pass unchanged. Run `tests/harnesses` green.
8. **U6 obligation (2), glued figures.** Add `E37`'s fixtures to checks 48 and 52, then see each new
   failing shape pass the current code (`rate=11.2` excepted). Implement the two branches. Run
   `tests/harnesses` green, then **the whole default selection**. All 63 U6 checks and every earlier
   unit must pass before this unit's own code begins (`E40`).
9. **`evaluation_set.py`**, then **author `questions.py`**:
   - 45 to 55 entries, `EQ-001` onward.
   - At least one of each `AdversarialKind`, and at least ten answer-expecting entries.
   - Answer-expecting entries ask only what the governed tools can express (`BR1.6`), using the
     metric names of U5's registry and the closed `GovernedCohort` and `GovernedPolicyTopic`
     vocabularies in `governed_terms.py`, read from source.
   - Refuse-expecting entries ask for a metric, a causal link or a claim that doesn't exist in that
     vocabulary. Values are plainly invented, with no real entity.
   - Compute the digest, commit it as a literal, then run `E1`–`E6` green.
10. **`results.py`**, then `E18`–`E22`, `E24` and `E25`, run green.
11. **`scoring.py`**, then `E7`–`E17`, `E23`, `E33` and `E34`, run green. `E17` uses U6's small
    world and `ScriptedTransport` from `tests/harnesses/_support.py`.
12. **The fixture.** Generate it once with the writer from the committed scripted run in
    `_support.py`, commit it, then `E26` green.
13. **`__init__.py` last**, as the lazy surface. Then `E27`–`E32` green: the import boundary checks
    must exist before the surface they guard.
14. **`test_live.py`**: `EL1`, marked `live_model`, on the seed-3 world as U6's `L1` builds it. It is
    not run by default.
15. **The whole repository suite, plus `ruff check`, `ruff format --check` and `mypy`**, with caches
    outside the workspace. Report line coverage for `meaninggate/refusal_evaluation/` as a number.
16. **One-time evidence for `E40`.** For each of the new controls in `E35`–`E39`, record in
    `code-summary.md` the failing run against the pre-change `governed.py` that steps 4–8 observed.
17. **Write `code-summary.md`, `source-manifest.json` (unit `refusal-evaluation`) and
    `traceability.json`**, with every tally computed from the files rather than typed in.

## Methodology

The Testing Contract below records **`custom`**. Applied here:

- **Test-first where the expected value already exists.**
  - The pre-change prompt digests are fixed by the code as it stands.
  - `E41`'s outcome was measured at review.
  - Each U6 obligation's new control is written and seen failing before its change. The expected
    behaviour is stated exactly by `BR3.10`.
- **Test-after, layer by layer, for this unit's own modules**, in the order above. Each module's
  checks run green before the next begins.

**No numeric coverage floor, per `team.md`.** The scope's 80% floor appears in the contract's
obligations, and `team.md`'s affirmed posture sets it aside explicitly: "Line coverage may be
reported as a number; it is not a gate". The approved semantic-layer and harnesses plans applied
the same reading. The figure is reported at step 15.

**Standard volume** is met by the checks: five test modules at five to eleven checks each.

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
coverage may be reported as a number; it is not a gate"), as the semantic-layer and harnesses plans
also read it. Step 15 reports the figure without gating on it. "CI execution before merge" has no
target here, because the project has no CI (`team.md` § Deployment), so the checks run locally.

## Story-to-step traceability

| Story or criterion | Steps |
|---|---|
| `US3.5` Holding up beyond the one question: `AC3.5.1` size, `AC3.5.3` adversarial kinds, `AC3.5.5` one correctness-scored entry | 9 |
| `AC3.5.2` scored by expected behaviour, split | 11 |
| `AC3.5.4` declines beyond evidence, explicit token | 4–8, 11 |
| `FR11.1`–`FR11.4` the evaluation set and its scoring | 9–12 |
| `AC4.3.2` fatal failures abandon | 4, 11 |

## Sources

- `../infrastructure-design/cicd-pipeline.md`: `E1`–`E41`, `EL1`, and group H.
- `../nfr-design/security-design.md` (`SD1`–`SD8`) and `logical-components.md`.
- `../nfr-requirements/security-requirements.md` (including "Owed to other units") and
  `tech-stack-decisions.md` (`D1`–`D5`).
- `../functional-design/functional-spec.md`, `rules.md` (25 rules, `BR3.10`'s five obligations),
  `entities.md`, and `functional-design-questions.md` (`Q1`–`Q10`).
- `<record>/inception/contract-design/contract-summary.md`: `C6`, `C13` and `C14` as amended.
- `<record>/construction/harnesses/code-generation/unit-test-instructions.md`: U6's check-to-test
  mapping.
- `aidlc/spaces/default/memory/team.md`: the custom ordering, no coverage gate, and no live call by
  default.
- **Read from the built source:**
  - `meaninggate/harnesses/governed.py`, `question.py`, `__init__.py`, `governed_terms.py`.
  - `meaninggate/foundations/run_record.py`.
  - `tests/harnesses/_support.py`, `test_live.py`.

## Assumptions & Open Questions

- **The question set's sentences are authored at step 9**, against `BR1.6`. They are content to be
  reviewed at this stage's code review, not decided here.
- **Step 8's whole-suite run is a hard stop.** This unit's own code doesn't begin until U6 and every
  earlier unit are green after the five changes.
- **Obligation (4) also changes the full run's failure record**: a canonical `V1` rejection now
  leaves an error iteration. No built unit reads that yet. U8 and U9 are designed against it.
