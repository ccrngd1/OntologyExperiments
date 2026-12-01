**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Iteration:** 1

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-1 | Major | aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/verification/infrastructure-design/cicd-pipeline.md > ## Sources | The upstream-coverage sensor confirms that `inception/domain-design/components.md` is a consumed artifact for this stage but is not cited in the `## Sources` section. The artifact does reference component paths and module counts derived from the 20-component catalogue (e.g., the 44-module count in V20, `meaninggate/runner/`, `meaninggate/harnesses/`), but traces them only to `nfr-design/logical-components.md`. The original logical component catalogue from domain-design is unreferenced, breaking traceability from checks back to the inception boundary decisions. | Add `<record>/inception/domain-design/components.md` to the `## Sources` section, noting which checks (V20 at minimum — the 44-module count and the import-boundary assertions) depend on the component catalogue's boundaries. | New |
| R-2 | Minor | aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/verification/infrastructure-design/cicd-pipeline.md > ## The budget > How it is measured at code generation | The measurement method subtracts two full-suite runs that both include check 61 (T1 − T2 = U8's share without check 61), then compares the difference to 240 s. The 240 s budget was stated as U8's share inclusive of one check-61 re-run. Since neither V74 nor V79 re-runs check 61 (V74 deselects it; V79 covers only `tests/verification/`), the check-61 re-run that motivated 240 s never occurs. The correct comparison for the difference is 120 s, not 240 s. If U8's own tests grow to 130–239 s the measurement will pass the 240 s check while violating the 120 s budget. The current estimate is 85 s, well under both, so no budget breach exists today — this is a methodology gap that matters only if the budget drifts. | At code generation, compare the measured difference against 120 s (the U8-only budget), not 240 s. Reserve the 240 s comparison for a metric that sums the difference with a measured check-61 wall time, if that sum is meaningful to track. | New |

### Evidence

**R-1 — sensor confirmation and sources check.**
The upstream-coverage sensor flag is confirmed. The `## Sources` section of `cicd-pipeline.md` (lines 494–535) cites:
- `../nfr-design/security-design.md` (SD1–SD14), `logical-components.md`, `nfr-design-questions.md`
- `../nfr-requirements/security-requirements.md`, `tech-stack-decisions.md`, `nfr-requirements-questions.md`
- `../functional-design/rules.md`, `functional-spec.md`, `entities.md`, `functional-design-questions.md`
- `<record>/inception/contract-design/contract-summary.md`: C4, C15, C6, C14
- Memory files

The file `aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/inception/domain-design/components.md` exists and defines the 20-component catalogue that sets the package boundary referenced by V20 (44 modules), V22 (`meaninggate/foundations/__init__.py`'s eager imports), V26 (SQL role allowlist by module), and the overall import-graph assertions. The component catalogue from `nfr-design/logical-components.md` is cited, but `inception/domain-design/components.md` — which is an upstream consumed artifact for this construction stage — is not.

**R-2 — time budget logic.**
`cicd-pipeline.md` (budget section): "U8's share of one default pass is at most 120 s, and at most 240 s once check 61's re-run is included." The measurement subtracts two runs both including check 61 once, yielding U8's own contribution (~85 s) without any check-61 re-run. V74 (`register_child_argv`) explicitly deselects check 61 (`--deselect <check-61-id>`), confirmed in V74's description. V79 covers only `tests/verification/test_*.py` by construction. No U8 mechanism re-runs check 61. Therefore the difference metric never includes a check-61 re-run, and the 240 s comparison is the wrong ceiling for the quantity measured.

**Prior NFR-design review advisories — disposition.**
- R-1 (prior): Check-61 node ID literal applied in group N — the register table reads "Check 61 | `tests/harnesses/test_determinism.py::test_default_selection_needs_no_credentials_or_network`, by exact node ID (R-1)". Resolved.
- R-2 (prior): V22 now includes a set-equality assertion against a committed literal of modules with `model_client` in their static closure, with the prediction stated and the scope limit made visible. Resolved.
- R-3 (prior): V28 is headed "R-3. A single string `Constant` is fixed text, not a construction site" and explicitly explains why adjacent string literals in `CONFINEMENT_PROBE_QUERY` compile to one `Constant` with zero construction sites. Resolved.

**V7 SKIPPED-to-PASS transition — design is sound.**
The skip condition ("the pin commit is not yet in history, and the file is pristine") is backed by V8's three FAIL cases (file modified before pin, pin and change in one commit, working-tree change with no pin). The PASS condition after commit 1 is verified by re-running `test_reference_pin.py` before any commit-2 edit. The design calls for stopping if V7 is still SKIPPED after the commit ("Stop and ask the human"). The transition is unambiguous and has meaningful negative controls.

**V35 — mutation non-vacuity guard.**
The two-step structure ("First assert that the mutated executor's numerator or denominator differs from the unmutated one; a mutation that changes nothing fails here, loudly") correctly prevents a mutation that changes nothing from passing vacuously. This satisfies the project rule "Before trusting an assertion, ask what would make it fail."

**U5's `_support.py` `__pycache__` residue — acknowledged and handled.**
`tests/semantic_layer/_support.py`'s `run_python` builds its child environment from scratch (`env={"PYTHONPATH": ..., "PATH": ...}`), omitting `PYTHONDONTWRITEBYTECODE`. The artifact confirms this empirically: "The scratch copy also reproduced U5's `__pycache__` residue under a parent that set `PYTHONDONTWRITEBYTECODE=1`." The stop-point condition 5 names the expected residue directories and states "Code generation removes them." The fix is listed in "What other units must change" as a U5 hygiene item. The stop-point design is therefore correct given the procedural removal step.

**Check counts and coverage.**
Group count table sums to 91 (verified: 9+2+8+6+3+4+7+6+2+4+6+6+7+5+7+1+8 = 91). All 61 sub-requirements are mapped per `traceability.json`. Exception class count 45 → 47 after U8's two additions is consistent with the NFR-design review's confirmed 45.

### Summary

The design is implementable and its negative-control discipline is strong throughout. One Major finding: `inception/domain-design/components.md` is not cited in Sources despite being a consumed upstream artifact. One Minor finding: the time-budget measurement compares the check-61-excluded difference against the check-61-inclusive ceiling (240 s instead of 120 s). The three advisories from NFR-design review-01 (R-1, R-2, R-3) are all resolved. The verdict is READY because 0 Critical and 1 Major (≤ 2 Major threshold).
