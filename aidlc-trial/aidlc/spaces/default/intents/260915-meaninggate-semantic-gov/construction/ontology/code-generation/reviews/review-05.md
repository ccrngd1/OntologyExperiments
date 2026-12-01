**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Iteration:** 1
**Date:** 2026-10-05T20:05:27Z

### Scope and method

Review of unit U4 `ontology` at loop-back 2 (commit `0fbc483 loopback-section-reference` on top of `9f29370`). No source file in `meaninggate/ontology/` or `tests/ontology/` changed in loop-back 2. The only workspace changes are `meaninggate/harnesses/governed.py` (check-1 relaxation: magnitude-suffix tolerance and section-reference exclusion in `_figures_with_markers`) and two test files. All execution ran in the workspace using the workspace `.venv/bin/python`, `PYTHONDONTWRITEBYTECODE=1`, `RUFF_NO_CACHE=true`, `-p no:cacheprovider`, mypy `--cache-dir /tmp/rv3-u345-mypy`.

**Live citation (from the live run) — what U4 produced and what changed around it:**

The live run's governed agent cited `citation:UMP0002:2.1, section 2.1 of MPD0002`. The citation object comes from U4's `resolve_policy_citation` at `traversal.py:332`. The live failure was that check 1 in the harness (`governed.py:_figures_with_markers`) treated the bare `2.1` in the prose "section 2.1 of MPD0002" as an uncited figure. Loop-back 2 adds the `_SECTION_REFERENCE` exclusion to check 1 (a whole-word `section(s)` lookahead) and the magnitude-suffix tolerance. Both changes are entirely within `meaninggate/harnesses/governed.py`. U4 produces the `PolicyCitation` object; the harness parses the agent's prose. These are orthogonal: U4's output is unchanged and correct.

**Absence finding still reaches the report:**

`meaninggate/ontology/traversal.py:260` defines `conclude_from_absence`; `meaninggate/runner/verification_stage.py:163` calls it and stores the `AbsenceFinding` in `GovernedRecords`. No change in loop-back 2 touches this path. Intact.

**Check-1 relaxation impact on U4:**

U4 has no import of `meaninggate.harnesses` in any source or test file (verified: grep returned no output). The change to `governed.py` is structurally unreachable from U4. U4 makes no assertion about how the harness parses prose.

**R-5 re-check (body[:160] span mutation):**

Applied `span = body[:160]` at `/tmp/rv3-u345/meaninggate/ontology/traversal.py:392` (replacing `span = _section_span(body, labelled, section)`) and ran all 73 ontology tests. Result: 73 passed. The mutation still survives. The fixture policy document (UMP0000) has one body section starting at offset 0, so `body[:160]` and `_section_span` return equivalent text for the first and only section. The delivered code at `traversal.py:392` is correct; only the test coverage is incomplete. Finding remains an open Minor.

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-1 | Major | `meaninggate/ontology/traversal.py` (`conclude_from_absence`) | The absence query ignored its cohort. | Fixed in review-03: cohort filtering and unknown-cohort raise added; mutations killed. | Resolved |
| R-2 | Major | `meaninggate/ontology/traversal.py` (`resolve_policy_citation`) | Section and span chosen independently. | Fixed in review-03: section derived from first labelled section; span extracted from that section's text. | Resolved |
| R-3 | Minor | `meaninggate/ontology/traversal.py:180` (`resolve_path`) | Start node interpolated into SPARQL text. | Fixed in review-03: `initBindings` used instead. | Resolved |
| R-4 | Minor | `meaninggate/ontology/gate.py:174` (`validate` docstring) | Docstring said "The single `try` in this module" after the module grew three. | Fixed in review-03: docstring updated. | Resolved |
| R-5 | Minor | `tests/ontology/test_traversal.py:537` (`test_a_citation_quotes_the_section_it_names`) | The `body[:160]` span mutation survives all 73 ontology tests. Re-confirmed this iteration in `/tmp/rv3-u345`: mutation applied, 73 passed. Fixture policy document has one section at offset 0, so the two expressions are equivalent on every existing test case. The delivered code is correct; only the test coverage is incomplete. | Add a test case calling `resolve_policy_citation` with a non-first `section_identifier` and asserting the returned span belongs to that section's text, not the beginning of the document body. | Unresolved |

### Validation tool results

| Tool | Result | Interpretation |
|---|---|---|
| `pytest tests/ontology/ -p no:cacheprovider` (73 tests, workspace) | PASS: 73 passed, 37.32 s | All tests green after loop-back 2 |
| `ruff check --no-cache meaninggate/ontology/ tests/ontology/` | PASS | No lint issues |
| `ruff format --no-cache --check meaninggate/ontology/ tests/ontology/` | PASS | No format drift |
| `mypy --cache-dir /tmp/rv3-u345-mypy meaninggate/ontology/` | PASS | No type errors |
| R-5 `body[:160]` span mutation (/tmp/rv3-u345) | SURVIVED: 73 passed | Still a test-coverage gap, not a defect; code is correct |
| Check-1 relaxation (governed.py loop-back 2) | No impact | No import of meaninggate.harnesses in U4; change structurally unreachable |
| Absence finding path | INTACT | `conclude_from_absence` → `verification_stage.py:163` → `GovernedRecords`; unchanged by loop-back 2 |
| Live citation origin | CONFIRMED orthogonal | U4 produced the `PolicyCitation` object correctly; the harness's check-1 failure was in parsing the model's prose, not in the citation object |

### Summary

No source changed in U4 for loop-back 2. All 73 tests pass; lint and types clean. The check-1 relaxation in governed.py is structurally unreachable from U4 — U4 produces citation objects; the harness parses the agent's prose. The live run's citation (`citation:UMP0002:2.1, section 2.1 of MPD0002`) was produced correctly by U4; the failure was in the harness's check-1 tokeniser treating "section 2.1" as an uncited figure, which is a U6 concern. The absence finding path is intact. R-5 remains an open Minor (test-coverage gap on the body[:160] span mutation); the defect is in the test fixture, not the code.
