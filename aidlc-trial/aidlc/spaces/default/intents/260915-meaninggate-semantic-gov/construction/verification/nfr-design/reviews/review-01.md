**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Iteration:** 1

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-1 | Minor | aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/verification/nfr-requirements/security-requirements.md > NFR13.6 | The requirement says "check 61's node ID, matched exactly" and "It is an explicit list, not an AST inference" — the structural specification is present, but the actual pytest node ID literal (`tests/harnesses/test_determinism.py::test_default_selection_needs_no_credentials_or_network`, confirmed at tests/harnesses/test_determinism.py:394) is not written out in either security-requirements.md or security-design.md. A developer implementing SUITE_SPAWNING_NODE_IDS must infer the literal from the `# --- check 61 ---` comment in the test file. The post-verdict edit added the "exact" and "explicit list" language, which is the substantive fix; not embedding the literal leaves a small look-up step. | Either embed the literal node ID in the requirements or in the design's SUITE_SPAWNING_NODE_IDS description, so the committed constant's value is unambiguous without reading the test file. | New |
| R-2 | Minor | aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/verification/nfr-design/security-design.md > SD3 > scope of BR9.3 | The design correctly scopes the static half of BR9.3 to this unit's own trees because `meaninggate/foundations/__init__.py` eagerly imports `model_client`, which imports `time` at module level (model_client.py:28), putting `time` into every module's closure that imports `run_record` or `output_vocabulary`. The design says the runtime check (SD4 NFR8.3) compensates by proving nothing is constructed. This is sound but the design's statement "A closure-scoped scan would fail every verification module" is unverified here — not confirmed which verification modules import foundations. Minor because the split static/runtime approach is architecturally correct and the design explicitly acknowledges the limitation. | No action required; advisory only. If code generation reveals that no verification module imports foundations directly, the static scope restriction can be dropped. | New |
| R-3 | Minor | aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/verification/nfr-design/security-design.md > SD5 > what a site is | `meaninggate/harnesses/ungoverned.py:120–127` contains `CONFINEMENT_PROBE_QUERY` built from adjacent string literals (a compile-time Python `Constant`, not a `JoinedStr` or `BinOp`). The design says ungoverned.py has 0 construction sites (measured), and adjacent-literal concatenation is correctly not a construction site under SD5's AST definition. However, the design does not explicitly address this constant or explain why it is not a site. A developer implementing the scanner might wonder whether to flag it. | Add a one-sentence note in SD5 stating that adjacent string literals compile to a single `Constant` node and are not construction sites under this definition, with `CONFINEMENT_PROBE_QUERY` as the example. | New |

### Evidence

**SD2 — one breaking test confirmed.** `tests/synthetic_data/test_manifest.py:166` is the sole caller of `record_root_cause` with two positional arguments. `grep -rn record_root_cause tests/` found no other call site. Current `record_root_cause` signature (manifest.py:190): `def record_root_cause(self, root_cause: str, accountable_party: str) -> None:`. Design claim of exactly one breaking test is correct.

**SD2 — field count confirmed.** `MANIFEST_TOP_LEVEL_FIELDS` currently has 11 entries (verified by import). `manifest_identifier` is absent from the tuple. All three SD2 additions (`root_cause_relation`, `accountable_party_identifier`, `manifest_identifier`) are absent from manifest.py. The designed change to 14 is consistent with the current 11 and C4's declared field list.

**SD2 — claim_count mismatch confirmed.** A 400-claim generation records `generator_parameters.claim_count` as 20000 (the default), not 400. The design cites this as `generator.py:189`. The current `close()` call at generator.py:189 uses `parameters.as_recorded()` without replacement, confirming the mismatch. Decided Q2 option A (`replace(parameters, claim_count=claim_count).as_recorded()`) correctly fixes it.

**SD5 — construction list correct.** Prototype AST scan confirmed: predicates.py holds 2 SQL construction sites (lines 193, 209), ungoverned.py holds 0 (CONFINEMENT_PROBE_QUERY is a compile-time Constant). The Q1 answer (option A) correctly records `semantic_layer/predicates.py` in the construction role and removes `harnesses/ungoverned.py`.

**SD5 — local-name resolution, warehouse.py lines 287–296.** The CONFINEMENT_SETTINGS loop `for name, value in CONFINEMENT_SETTINGS: connection.execute(f"SET {name} = {value}")` uses `name` and `value` bound by a `for` target over `CONFINEMENT_SETTINGS`, a module-level name. The design's resolution rule traces: `name` → in `scope.local_bindings` → loop's iterable is `CONFINEMENT_SETTINGS` → `CONFINEMENT_SETTINGS` is in `scope.module_names` → True. The real warehouse loop is correctly not flagged.

**SD6 — 45 exception classes confirmed.** Mechanical AST enumeration over `meaninggate/**/*.py` (excluding reference) found exactly 45 classes deriving from exception base types, matching the design's measured figure. List reproduced in the run output.

**Post-verdict edits — status:**
- `BR9.2` in functional-design/rules.md: DONE. Measured construction list present (`semantic_layer/compiler.py`, `semantic_layer/predicates.py`, `synthetic_data/warehouse.py`); local-name resolution wording present ("names that resolve, through local assignment or a `for` target, only to module-level literals").
- `BR1.6` in functional-design/rules.md: DONE. `manifest_identifier` listed as envelope with reason "provenance of the manifest itself; U3 writes it per NFR-requirements Q2".
- C4 dated note in contract-summary.md: DONE. Note says "field_count rises from 11 to 14" and "generator_parameters.claim_count records the claim count actually generated, not the default."
- NFR13.6 in security-requirements.md: DONE for substance. Text now says "matched exactly" and "It is an explicit list, not an AST inference." The actual node ID literal is not embedded (see R-1).

**Traceability.** All 61 NFR IDs in `upstream_ids` have a corresponding coverage entry with status OK. No gap.

**Check 61 node ID.** Confirmed at `tests/harnesses/test_determinism.py:394`: function `test_default_selection_needs_no_credentials_or_network`. Pytest node ID: `tests/harnesses/test_determinism.py::test_default_selection_needs_no_credentials_or_network`.

### Summary

The design is sound and implementable. All 61 NFR sub-requirements are covered. Every critical claim was confirmed against the built source: the 45 exception class count, the single breaking test for SD2, the SQL construction site measurement, and the warehouse local-name resolution. The post-verdict edits to BR9.2, BR1.6, and C4 are complete and correct. Three minor advisories are noted, none blocking.
